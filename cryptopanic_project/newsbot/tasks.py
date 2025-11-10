# newsbot/tasks.py
import json
import os
from typing import List, Dict

from .scraper import fetch_news

from .telegram_utils import (
    send_headline_and_summary_to_group,
    send_biased_details_to_biased_group,
)
from .deepseek import get_structured_analysis

DATA_FILE = 'old_news.json'

# Map a bunch of possible mentions to normalized asset names
ASSET_KEYWORDS_MAP = {
    'BTCUSD': 'Bitcoin', 'bitcoin': 'Bitcoin', 'btc': 'Bitcoin',
    'ETHUSD': 'Ethereum', 'ethereum': 'Ethereum', 'eth': 'Ethereum',
    'LTCUSD': 'Litecoin', 'litecoin': 'Litecoin', 'ltc': 'Litecoin',
    'AVXUSD': 'Avalanche', 'avalanche': 'Avalanche', 'avax': 'Avalanche',
    'BNBUSD': 'Binance', 'binance': 'Binance', 'bnb': 'Binance',
    'SOLUSD': 'Solana', 'solana': 'Solana', 'sol': 'Solana',
    'DOTUSD': 'Polkadot', 'polkadot': 'Polkadot', 'dot': 'Polkadot',
    'LNKUSD': 'Link', 'link': 'Link', 'chainlink': 'Link',
    'ADAUSD': 'Cardano', 'cardano': 'Cardano', 'ada': 'Cardano',
    'DOGUSD': 'Dogecoin', 'dogecoin': 'Dogecoin', 'doge': 'Dogecoin',
    'XRPUSD': 'Ripple', 'ripple': 'Ripple', 'xrp': 'Ripple',
    'TRXUSD': 'Tron', 'tron': 'Tron', 'trx': 'Tron',
    'XLMUSD': 'Stellar', 'stellar': 'Stellar', 'xlm': 'Stellar',
}
STANDARD_ASSETS = sorted(set(ASSET_KEYWORDS_MAP.values()))

def _detect_assets_from_title(title: str) -> List[str]:
    t = title.lower()
    hits = set()
    for k, std in ASSET_KEYWORDS_MAP.items():
        if k.lower() in t:
            hits.add(std)
    return sorted(hits)

def _is_relevant(title: str) -> bool:
    return len(_detect_assets_from_title(title)) > 0

def _load_old() -> List[Dict]:
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def _save_all(news_list: List[Dict]):
    # Keep last 100
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(news_list[:100], f, indent=2, ensure_ascii=False)

def check_and_send_news():
    print("🔄 Running CryptoPanic Check...")
    latest = fetch_news(max_items=12)
    if not latest:
        print("✅ No news scraped.")
        return

    old = _load_old()
    old_titles = {n.get("title", "") for n in old}

    # Deduplicate + relevance filter
    fresh = [n for n in latest if n.get("title") and n["title"] not in old_titles and _is_relevant(n["title"])]

    if not fresh:
        print("✅ No new relevant news.")
        return

    for item in fresh:
        title = item["title"]
        assets = _detect_assets_from_title(title)
        # Resolve link via Google custom search
        # Link is already extracted in scraper.py
        link = item.get("link", "")
        item["link"] = link

        print(f"📰 Processing: {title} | assets={assets} | link={link}")

        # Get structured analysis
        analysis = get_structured_analysis(title, assets or STANDARD_ASSETS, link if isinstance(link, str) else "")

        # Extract fields robustly
        summary = (analysis.get("summary") or "").strip()
        bias_info = analysis.get("bias_check") or {}
        is_biased = str(bias_info.get("is_biased", "No")).strip().lower() == "yes"
        affected_assets = bias_info.get("affected_assets") or []

        # Normalize asset names in affected_assets
        affected_assets_norm = []
        for a in affected_assets:
            # map back to our standard list by case-insensitive match
            std = next((s for s in STANDARD_ASSETS if s.lower() == str(a).lower()), None)
            affected_assets_norm.append(std or "Bitcoin")

        # headline+summary go to:
        # - If biased: both groups, by (affected_assets if present else detected assets)
        # - If unbiased: unbiased group only, by detected assets
        route_assets = (affected_assets_norm or assets or ["Bitcoin"])

        if is_biased:
            # send to both groups
            #  send_headline_and_summary_to_group(item, summary, group="biased", assets=route_assets)
            send_headline_and_summary_to_group(item, summary, group="unbiased", assets=route_assets)
            # plus send detailed biased analysis to biased group, per-asset
            biased_article = (analysis.get("biased_analysis", {}) or {}).get("article", "")
            biased_conclusion = (analysis.get("biased_analysis", {}) or {}).get("conclusion", "")
            forecasted_impact = analysis.get("forecasted_impact") or []
            send_biased_details_to_biased_group(biased_article, biased_conclusion, forecasted_impact)
        else:
            # unbiased → only unbiased group
            send_headline_and_summary_to_group(item, summary, group="unbiased", assets=route_assets)

    # Update memory
    updated = fresh + old
    _save_all(updated)
    print("✅ Dispatch complete.")
