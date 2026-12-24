import io
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pypdf import PdfReader

BASE = "".join(["https://", "uah.", "sodexomyway.com", "/en-us/locations/"])
MEIN_BOWL_PAGE = BASE + "mein-bowl"

STATIC_CAMPUS_ITEMS = {
    "Charger Café": [
        "Burger patty with melted cheese plus crisp cucumbers and Thousand Island dressing",
    ],
    "The Den": [
        "Den Burger with cheese (no egg, Thousand Island on the side), small fries, and diet soda",
        "Double Den Burger with cheese (wrapped in lettuce or half bun) and diet soda",
        "Cali Chicken Sandwich (no egg) with side salad or small fries",
        "Bacon Cheeseburger (no egg) with crisp side salad",
    ],
    "Burrito Bowl": [
        "Seasoned beef or chicken bowl with cheese, black beans, salsa, and crunchy lettuce",
        "Steak or chicken fajita bowl with guacamole, pico, cheese, and half rice",
    ],
    "Chick-fil-A": [
        "Spicy or regular chicken sandwich (no egg) with diet soda",
        "Chick-fil-A Nuggets (8 or 12 ct) with side salad or waffle fries",
        "Grilled Nuggets (12 ct) with Zesty Buffalo or Garden Herb Ranch",
    ],
    "Dunkin' Donuts": [
        "Iced Caramel Swirl Latte (extra caramel drizzle, half swirl pumps + sugar-free vanilla if you want less spike, milk base for protein)",
        "Frozen or Iced Butter Pecan / Caramel Craze-style coffee with caramel drizzle (pair with a savory protein bite)",
    ],
    "Charger Brew": [
        "Starbucks Iced Caramel Macchiato upside down (extra caramel drizzle, 2 pumps caramel + 2 pumps toffee nut or vanilla, 2% milk)",
        "Starbucks Iced White Mocha with caramel drizzle and light ice (rich dessert-style, pair with savory protein)",
    ],
    "Papa John's": [
        "Pepperoni or cheese slice paired with chicken poppers",
    ],
    "Blue's Brews": [
        "Grab-and-go chicken wrap, cheese snack box, or edamame cup (check label for egg)",
    ],
    "Beast Mode Food Truck": [
        "Daily board grilled or seasoned meat option with crunchy veggie side (verify egg-free)",
    ],
    "Mein Bowl": [
        "Beef and Broccoli",
        "Black Pepper Beef",
        "5 Spice Teriyaki Chicken Salad Bowl",
    ],
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}

ROW_RE = re.compile(
    r"^(?P<head>.+?)\s+"
    r"\d+(?:\.\d+)?\s+"
    r"\d+(?:\.\d+)?\s+"
    r"\d+(?:\.\d+)?\s+"
    r"\d+(?:\.\d+)?\s+"
    r"\d+(?:\.\d+)?\s+"
    r"\d+(?:\.\d+)?\s+"
    r"\d+(?:\.\d+)?$"
)

PORTION_RE = re.compile(
    r"\s+(?:\d+(?:/\d+)?\s*(?:oz|fl\s*oz|cup|cups|bowl|ladle|portion|pc|pcs|sl|slice|slices|pot\s*stickers?)\b.*)$",
    flags=re.I,
)

SKIP_WORDS = (
    "egg",
    "nutrition information",
    "sauce",
    "ladle",
    "dressing",
    "vinaigrette",
    "syrup",
    "salsa",
    "sour cream",
    "fried shallots",
    "ginger onion mix",
    "add cheese",
    "american cheese",
    "pepper jack",
    "swiss cheese",
    "extra cheese",
    "customer's choice",
)

def fetch_bytes(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read()

items = []
debug = {}

mein_items = []
seen = set()
try:
    html = fetch_bytes(MEIN_BOWL_PAGE).decode("utf-8", errors="ignore")
    pdf_hrefs = re.findall(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', html, flags=re.I)
    if pdf_hrefs:
        pdf_url = urllib.parse.urljoin(MEIN_BOWL_PAGE, pdf_hrefs[0])
        reader = PdfReader(io.BytesIO(fetch_bytes(pdf_url)))
        for page in reader.pages:
            text = page.extract_text(extraction_mode="layout") or ""
            for raw in text.splitlines():
                line = " ".join(raw.split())
                low = line.lower()
                if len(line) < 10 or any(w in low for w in SKIP_WORDS):
                    continue
                match = ROW_RE.match(line)
                if not match:
                    continue
                name = PORTION_RE.sub("", match.group("head")).strip(" -–—")
                if not name or name in seen:
                    continue
                seen.add(name)
                mein_items.append({"location": "Mein Bowl", "item": name})
    debug["Mein Bowl"] = f"pdf_rows={len(mein_items)}"
except Exception as exc:
    debug["Mein Bowl"] = f"fallback ({type(exc).__name__})"

if not mein_items:
    mein_items = [{"location": "Mein Bowl", "item": x} for x in STATIC_CAMPUS_ITEMS["Mein Bowl"]]
items.extend(mein_items)

for loc, entries in STATIC_CAMPUS_ITEMS.items():
    if loc == "Mein Bowl":
        continue
    debug[loc] = "curated_menu"
    for entry in entries:
        items.append({"location": loc, "item": entry})

payload = {
    "updated_at": datetime.now(timezone.utc).isoformat(),
    "debug": debug,
    "items": items,
}

with open("today-menu.json", "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=2, ensure_ascii=False)
