# newsbot/telegram_utils.py
import requests
from typing import Optional, Iterable

# --- QUICK TESTING CONSTANTS (move to env vars for production) ---
TELEGRAM_TOKEN = "7727934479:AAFRPDbB9tYS4tNoHF_mdMWoTbVKXbsOjzw"

# Two groups (forums enabled for biased group only)
BIASED_GROUP_ID = -1002589776402     # <-- REPLACE
UNBIASED_GROUP_ID = -1003014580565   # <-- REPLACE

# --- Biased group has per-asset topics ---
BIASED_TOPIC_IDS = {
    "Bitcoin": 5,
    "Ethereum": 10,
    "Litecoin": 55,
    "Avalanche": 53,
    "Binance": 49,
    "Solana": 11,
    "Polkadot": 56,
    "Link": 57,
    "Cardano": 59,
    "Dogecoin": 6,
    "Ripple": 60,
    "Tron": 48,
    "Stellar": 63,
}

def _post_text(chat_id, text, parse_mode="Markdown", message_thread_id: Optional[int] = None):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    data = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": parse_mode,
        "disable_web_page_preview": False,
    }
    if message_thread_id is not None:
        data["message_thread_id"] = message_thread_id
    r = requests.post(url, data=data, timeout=20)
    if r.status_code != 200:
        print("Telegram error:", r.text)
    return r

def format_headline_block(item: dict) -> str:
    title = item.get("title", "")
    link = item.get("link", "")
    time_str = item.get("time", "")
    parts = [f"📰 *{title}*"]
    if link:
        parts.append(f"🔗 {link}")
    if time_str:
        parts.append(f"🕒 {time_str}")
    return "\n".join(parts)

def format_summary_block(summary: str) -> str:
    return f"🧾 *Summary:*\n{summary}" if summary else "🧾 *Summary:* _Not available_"

def format_biased_analysis_block(article: str, conclusion: str) -> str:
    msg = "📊 *Biased Analysis:*\n"
    if article:
        msg += f"{article}\n"
    if conclusion:
        msg += f"\n*Conclusion:* {conclusion}"
    return msg

def format_forecast_list(forecasted_impact: Iterable[dict]) -> str:
    if not forecasted_impact:
        return ""
    lines = ["🧭 *Forecasted Impact:*"]
    for row in forecasted_impact:
        asset = row.get("asset", "")
        impact = row.get("impact", "")
        reasoning = row.get("reasoning", "")
        lines.append(f"• *{asset}*: _{impact}_ — {reasoning}")
    return "\n".join(lines)

def send_headline_and_summary_to_group(item: dict, summary: str, group: str, assets: list[str]):
    """
    Send headline + link + summary to the right group.
    - Biased group → uses asset topics
    - Unbiased group → posts in main chat (no topics)
    """
    if group not in {"biased", "unbiased"}:
        return

    if group == "biased":
        chat_id = BIASED_GROUP_ID
        topic_map = BIASED_TOPIC_IDS

        for asset in assets or ["Bitcoin"]:
            topic_id = topic_map.get(asset)
            if not topic_id:
                print(f"⚠️ No topic for {asset} in {group} group. Posting to main chat.")
                _post_text(chat_id, format_headline_block(item))
                _post_text(chat_id, format_summary_block(summary))
                continue

            _post_text(chat_id, format_headline_block(item), message_thread_id=topic_id)
            _post_text(chat_id, format_summary_block(summary), message_thread_id=topic_id)

    elif group == "unbiased":
        chat_id = UNBIASED_GROUP_ID
        # Unbiased posts go to main chat (no topics)
        _post_text(chat_id, format_headline_block(item))
        _post_text(chat_id, format_summary_block(summary))

def send_biased_details_to_biased_group(analysis_article: str, conclusion: str,
                                        forecasted_impact: Iterable[dict]):
    """
    Send the biased article + forecast list to the Biased group per asset topics.
    Forecast rows are routed per their 'asset' field.
    """
    if not forecasted_impact:
        # If no detailed rows, send single block in main
        _post_text(BIASED_GROUP_ID, format_biased_analysis_block(analysis_article, conclusion))
        return

    for row in forecasted_impact:
        asset = row.get("asset", "Bitcoin")
        topic_id = BIASED_TOPIC_IDS.get(asset)
        text = format_biased_analysis_block(analysis_article, conclusion)
        _post_text(BIASED_GROUP_ID, text, message_thread_id=topic_id)
        single_list = [row]
        _post_text(BIASED_GROUP_ID, format_forecast_list(single_list), message_thread_id=topic_id)
