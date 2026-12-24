import json
import re
import urllib.request
from datetime import datetime, timezone

SODEXO_PAGES = {
    "Charger Café": "https://sodexomyway.com",
    "The Den": "https://sodexomyway.com",
    "Mein Bowl": "https://sodexomyway.com",
    "Burrito Bowl": "https://sodexomyway.com",
    "Chick-fil-A": "https://sodexomyway.com",
    "Papa John's": "https://sodexomyway.com",
    "Dunkin'": "https://sodexomyway.com",
    "Blue's Brews": "https://sodexomyway.com",
    "Charger Brew": "https://sodexomyway.com",
    "Beast Mode Food Truck": "https://sodexomyway.com",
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
    "sign in", "hours of operation", "accessibility", "allergen", "menu",
)

items = []
for location, url in SODEXO_PAGES.items():
    found = set()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="ignore")
        for match in re.findall(r'"(?:formalName|menuItemName|name)"\s*:\s*"([^"]{4,80})"', html):
            clean = " ".join(match.split())
            low = clean.lower()
            if any(w in low for w in SKIP_WORDS) or clean in found:
                continue
            found.add(clean)
            items.append({"location": location, "item": clean})
            if len(found) >= 20:
                break
    except Exception:
        pass

if not items:
    items = FALLBACK_STAPLES

payload = {
    "updated_at": datetime.now(timezone.utc).isoformat(),
    "source": "live" if items is not FALLBACK_STAPLES else "fallback",
    "items": items,
}

with open("today-menu.json", "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=2, ensure_ascii=False)
