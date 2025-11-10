# newsbot/deepseek.py
import requests
import json
import re

# === DeepSeek Configuration ===
DEEPSEEK_API_KEY = "sk-2073e40be19b4848a6c94310d8259069"  # <-- your DeepSeek API key
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-reasoner"
DEEPSEEK_URL = f"{DEEPSEEK_BASE_URL}/v1/chat/completions"

PROMPT_TEMPLATE = """
You are a financial news analyst. I will provide:

* A news headline
* A set of related assets
* The source link

Your tasks:

1. Summarize the news in 3–5 lines.
2. Always generate a *biased version* of the news with forecast + reasoning.

   * Provide a *forecast of the likely impact* of this news on each given asset (Positive/Negative/Neutral).
   * *Justify the forecast* using fundamentals, sentiment, supply-demand, or historical patterns.
   * *Conclude with an assertive short-term statement* on the overall expected market reaction.

Return everything in the following JSON structure:

{
  "headline": "<news title>",
  "news_source": "<news link>",
  "summary": "<3–5 line summary>",
  "biased_analysis": {
    "article": "<biased forecast article with reasoning>",
    "conclusion": "<assertive short-term impact statement>"
  },
  "forecasted_impact": [
    {
      "asset": "<asset name>",
      "impact": "Positive/Negative/Neutral",
      "reasoning": "<detailed explanation>"
    }
  ]
}

Only return valid JSON. Do NOT include code fences or commentary.
"""

def _coerce_json(text: str):
    """Attempts to safely extract JSON from model output, even if wrapped in markdown/code fences."""
    try:
        return json.loads(text)
    except Exception:
        pass

    # Try to extract JSON object from text
    m = re.search(r'\{.*\}', text, flags=re.DOTALL)
    if m:
        candidate = m.group(0)
        try:
            return json.loads(candidate)
        except Exception:
            pass

    # Remove possible ```json fences
    stripped = text.strip()
    stripped = re.sub(r'^```(?:json)?\s*', '', stripped)
    stripped = re.sub(r'\s*```$', '', stripped)
    try:
        return json.loads(stripped)
    except Exception:
        return None


def get_structured_analysis(headline: str, assets: list[str], link: str) -> dict:
    """
    Sends a structured analysis request to DeepSeek Reasoner API and returns parsed JSON.
    """
    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You analyze crypto/forex/macroeconomic news and return only valid JSON."
            },
            {"role": "user", "content": PROMPT_TEMPLATE},
            {
                "role": "user",
                "content": json.dumps({
                    "headline": headline,
                    "assets": assets,
                    "news_source": link
                })
            }
        ]
    }

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(DEEPSEEK_URL, headers=headers, data=json.dumps(payload), timeout=600)
        print("🔍 DeepSeek Status:", resp.status_code)

        if resp.status_code == 200:
            data = resp.json()
            # DeepSeek typical output structure
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            if not content:
                content = data.get("choices", [{}])[0].get("text", "") or ""

            parsed = _coerce_json(content)
            if isinstance(parsed, dict):
                return parsed
            else:
                print("⚠️ DeepSeek returned non-JSON content; fallback used.")
                print(content[:500])
        else:
            print("❌ DeepSeek Error:", resp.text)

    except Exception as e:
        print("❌ DeepSeek Exception:", e)

    # Return fallback if API fails
    return {
        "headline": headline,
        "news_source": link,
        "summary": "",
        "biased_analysis": {"article": "", "conclusion": ""},
        "forecasted_impact": []
    }
