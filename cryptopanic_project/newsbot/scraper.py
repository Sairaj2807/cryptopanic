# newsbot/scraper.py
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
import time
import re

def _extract_source_link(title: str) -> str:
    """
    Extract the last word in the title if it's a domain (like decrypt.co) 
    and convert to full https:// link.
    """
    parts = title.strip().split()
    if not parts:
        return ""

    last_word = parts[-1].lower()
    # crude domain detection: contains a dot, no spaces
    if "." in last_word and len(last_word) > 3:
        # sanitize (remove punctuation around)
        domain = re.sub(r"[^a-z0-9\.\-]", "", last_word)
        return f"https://{domain}"
    return ""

def fetch_news(max_items: int = 2):
    """
    Scrape top headlines from CryptoPanic homepage.
    We only need the title, time, and source link.
    """
    driver_path = r"C:\webdrivers\chromedriver.exe"  # <-- adjust for your server if needed
    service = Service(driver_path)
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1280,2000")
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_page_load_timeout(60)

    driver.get("https://cryptopanic.com/")
    for _ in range(4):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2.5)

    news_data = []
    items = driver.find_elements(By.CSS_SELECTOR, ".news-row-link")
    for item in items:
        if len(news_data) >= max_items:
            break
        try:
            title_el = item.find_element(By.XPATH, ".//a//span[contains(@class, 'title-text')]")
            time_el = item.find_element(By.XPATH, ".//a//time")
            title_text = title_el.text.strip()
            source_link = _extract_source_link(title_text)
            news = {
                "title": title_text,
                "time": time_el.text.strip(),
                "link": source_link,
            }
            if news["title"]:
                news_data.append(news)
        except Exception:
            continue

    driver.quit()
    return news_data
