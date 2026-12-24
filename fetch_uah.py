import json
import re
import urllib.request
from datetime import datetime, timezone

BASE = "https://uah.sodexomyway.com/en-us/locations/"

SODEXO_PAGES = {
    "Charger Café": BASE + "charger-cafe",
    "The Den": BASE + "the-den",
    "Mein Bowl": BASE + "mein-bowl",
    "Burrito Bowl": BASE + "burrito-bowl",
    "Chick-fil-A": BASE + "chick-fil-a",
    "Papa John's": BASE + "papa-john%27s",
    "Dunkin' Donuts": BASE + "dunkin-donuts",
    "Blue's Brews": BASE + "blues-brews",
    "Charger Brew": BASE + "charger-brew",
    "Beast Mode Food Truck": BASE + "beast-mode-food-truck",
}

FALLBACK_STAPLES = [
    {"location": "The Den", "item": "Cheeseburger (no egg, light sauce or Thousand Island on the side), small fries, and diet soda"},
    {"location": "Burrito Bowl", "item": "Seasoned beef or chicken bowl with cheese, black beans, salsa, and crunchy lettuce"},
    {"location": "Charger Café", "item": "Burger patty with melted cheese plus crisp cucumbers and Thousand Island dressing"},
    {"location": "Mein Bowl", "item": "Savory teriyaki or bourbon chicken over half rice (skip egg fried rice)"},
    {"location": "Chick-fil-A", "item": "Spicy or regular chicken sandwich (or nuggets) with diet soda"},
    {"location": "Papa John's", "item": "Pepperoni or cheese slice paired with chicken poppers"},
]

SKIP_WORDS = (
    "egg", "omelet", "frittata", "quiche", "cookie", "privacy", "copyright",
    "sign in", "hours of operation", "accessibility", "allergen", "sodexo",
    "my way", "nutrition", "javascript", "campus dining", "menu",
    "university of alabama", "conference training center", "charger union",
    "charger village",
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
}

def fetch_text(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status, resp.read().decode("utf-8", errors="ignore")

items = []
debug = {}

for location, url in SODEXO_PAGES.items():
    found = set()
    try:
        status, html = fetch_text(url)
        candidates = re.findall(
            r'"(?:formalName|menuItemName)"\s*:\s*"([^"\\]{4,80})"',
            html,
        )
        for raw in candidates:
            clean = " ".join(raw.split())
            low = clean.lower()
            if any(w in low for w in SKIP_WORDS) or clean in found:
                continue
            if not re.search(r"[a-zA-Z]{3,}", clean):
                continue
            found.add(clean)
            items.append({"location": location, "item": clean})
            if len(found) >= 20:
                break
        debug[location] = f"HTTP {status}, matched {len(found)}"
    except Exception as exc:
        debug[location] = f"error: {type(exc).__name__} ({exc})"

source = "live" if items else "fallback"
if not items:
    items = FALLBACK_STAPLES

payload = {
    "updated_at": datetime.now(timezone.utc).isoformat(),
    "source": source,
    "debug": debug,
    "items": items,
}

with open("today-menu.json", "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=2, ensure_ascii=False)
