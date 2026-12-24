import io
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pypdf import PdfReader

BASE = "https://uah.sodexomyway.com/en-us/locations/"

SODEXO_PAGES = {
    "Charger Café": BASE + "charger-cafe",
    "The Den": BASE + "the-den",
    "Mein Bowl": BASE + "mein-bowl",
    "Burrito Bowl": BASE + "burrito-bowl",
    "Chick-fil-A": BASE + "chick-fil-a",
    "Papa John's": BASE + "papa-johns",
    "Dunkin' Donuts": BASE + "dunkin-donuts",
    "Blue's Brews": BASE + "blues-brews",
    "Charger Brew": BASE + "charger-brew",
    "Beast Mode Food Truck": BASE + "beast-mode-food-truck",
}

FALLBACK_STAPLES = [
    {"location": "The Den", "item": "Cheeseburger (no egg, light sauce or Thousand Island on the side), small fries, and diet soda"},
    {"location": "Burrito Bowl", "item": "Seasoned beef or chicken bowl with cheese, black beans, salsa, and crunchy lettuce"},
    {"location": "Charger Café", "item": "Burger patty with melted cheese plus crisp cucumbers and Thousand Island dressing"},
    {"location": "Mein Bowl", "item": "Beef and Broccoli (25g protein, 18g carbs, 2g fiber) or 5 Spice Teriyaki Chicken Salad Bowl (23g protein, 8g fiber)"},
    {"location": "Chick-fil-A", "item": "Spicy or regular chicken sandwich (or nuggets) with diet soda"},
    {"location": "Papa John's", "item": "Pepperoni or cheese slice paired with chicken poppers"},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}

def fetch_bytes(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read()

items = []
debug = {}

for location, url in SODEXO_PAGES.items():
    found = set()
    try:
        html = fetch_bytes(url).decode("utf-8", errors="ignore")
        pdf_hrefs = re.findall(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', html, flags=re.I)
        seen_pdfs = []
        for href in pdf_hrefs:
            full = urllib.parse.urljoin(url, href)
            if full not in seen_pdfs:
                seen_pdfs.append(full)

        for pdf_url in seen_pdfs[:2]:
            reader = PdfReader(io.BytesIO(fetch_bytes(pdf_url)))
            for page in reader.pages:
                for raw in (page.extract_text() or "").splitlines():
                    line = " ".join(raw.split())
                    low = line.lower()
                    if len(line) < 12 or "egg" in low or "nutrition information" in low:
                        continue
                    if re.search(r"\d+\s*(?:oz|cup|bowl|slice|piece|portion|ladle|g)", low) and line not in found:
                        found.add(line)
                        items.append({"location": location, "item": line})
                    if len(found) >= 35:
                        break

        debug[location] = f"pdfs={len(seen_pdfs)}, matched={len(found)}"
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
