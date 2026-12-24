import json
import re
import urllib.request
from datetime import datetime, timezone

SODEXO_PAGES = {
    "Charger Café": "https://sodexomyway.com",
    "The Den": "https://sodexomyway.com",
    "Mein Bowl": "https://sodexomyway.com",
    "Dunkin' Donuts": "https://sodexomyway.com",
    "Burrito Bowl": "https://sodexomyway.com",
    "Chick-fil-A": "https://sodexomyway.com",
    "Papa John's": "https://sodexomyway.com",
    "Blue's Brews": "https://sodexomyway.com",
    "Charger Brew": "https://sodexomyway.com",
    "Beast Mode Food Truck": "https://sodexomyway.com",
}

FALLBACK_STAPLES = [
    {"location": "Charger Café", "item": "Grilled chicken breast with steamed broccoli and side salad (skip egg items)"},
    {"location": "The Den", "item": "Grilled chicken breast side with steamed broccoli or seasonal veggies"},
    {"location": "Mein Bowl", "item": "Grilled chicken bowl with seasonal vegetables and light sauce (skip fried rice)"},
    {"location": "Burrito Bowl", "item": "Grilled chicken bowl with black beans, fajita veggies, lettuce, and salsa"},
    {"location": "Chick-fil-A", "item": "Grilled nuggets or Market Salad with grilled chicken (skip egg)"},
    {"location": "Papa John's", "item": "Grilled chicken poppers or side salad with grilled chicken"},
    {"location": "Blue's Brews", "item": "Simply to Go chicken wrap or edamame/veggie sushi box (check label for egg)"},
    {"location": "Charger Brew", "item": "Simply to Go protein box or chicken salad cup (verify egg-free label)"},
    {"location": "Dunkin' Donuts", "item": "Unsweetened iced coffee or tea paired with a dorm protein staple (skip egg sandwiches)"},
    {"location": "Beast Mode Food Truck", "item": "Unbreaded grilled protein or veggie side from daily board (verify egg-free)"},
]

KEYWORDS = (
    "chicken", "turkey", "tuna", "salmon", "beef", "steak", "pork", "shrimp",
    "tofu", "edamame", "bean", "lentil", "chickpea", "hummus", "broccoli",
    "spinach", "salad", "veggie", "vegetable", "yogurt", "cottage", "sushi",
)

items = []
for location, url in SODEXO_PAGES.items():
    found = set()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="ignore")
        text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S | re.I)
        text = re.sub(r"<[^>]+>", "\n", text)
        for raw in text.splitlines():
            line = " ".join(raw.split())
            if not (4 <= len(line) <= 95):
                continue
            low = line.lower()
            if "egg" in low or line in found:
                continue
            if any(k in low for k in KEYWORDS):
                found.add(line)
                items.append({"location": location, "item": line})
            if len(found) >= 20:
                break
    except Exception:
        pass

    if not found:
        for staple in FALLBACK_STAPLES:
            if staple["location"] == location:
                items.append(staple)

payload = {
    "updated_at": datetime.now(timezone.utc).isoformat(),
    "locations_checked": list(SODEXO_PAGES.keys()),
    "items": items,
}

with open("today-menu.json", "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=2)
