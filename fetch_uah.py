import io
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pypdf import PdfReader

BASE = "https://uah.sodexomyway.com/en-us/locations/"

PDF_LOCATIONS = {
    "The Den": BASE + "the-den",
    "Mein Bowl": BASE + "mein-bowl",
}

CHARGER_CAFE_PAGE = BASE + "charger-cafe"

STATIC_CAMPUS_ITEMS = {
    "Charger Café": [
        "Burger patty with melted cheese plus crisp cucumbers and Thousand Island dressing",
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
    "The Den": [
        "Cheeseburger (no egg, Thousand Island on the side), small fries, and diet soda",
    ],
    "Mein Bowl": [
        "Beef and Broccoli (8 oz) — 360 cal, 18g carbs, 25g protein, 21g fat, 1750mg sodium, 2g fiber",
        "Black Pepper Beef (8 oz) — 360 cal, 20g carbs, 24g protein, 20g fat, 1860mg sodium, 2g fiber",
        "5 Spice Teriyaki Chicken Salad Bowl (1 Bowl) — 350 cal, 36g carbs, 23g protein, 14g fat, 1090mg sodium, 8g fiber",
    ],
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}

ROW_RE = re.compile(
    r"^(?P<head>.+?)\s+"
    r"(?P<cal>\d+(?:\.\d+)?)\s+"
    r"(?P<carbs>\d+(?:\.\d+)?)\s+"
    r"(?P<prot>\d+(?:\.\d+)?)\s+"
    r"(?P<fat>\d+(?:\.\d+)?)\s+"
    r"(?P<sat>\d+(?:\.\d+)?)\s+"
    r"(?P<sod>\d+(?:\.\d+)?)\s+"
    r"(?P<fib>\d+(?:\.\d+)?)$"
)

def fetch_bytes(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read()

items = []
debug = {}

for location, url in PDF_LOCATIONS.items():
    loc_items = []
    seen = set()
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
                text = page.extract_text(extraction_mode="layout") or ""
                for raw in text.splitlines():
                    line = " ".join(raw.split())
                    low = line.lower()
                    if len(line) < 10 or "egg" in low or "nutrition information" in low:
                        continue
                    match = ROW_RE.match(line)
                    if not match:
                        continue
                    head = match.group("head").strip()
                    if head in seen:
                        continue
                    seen.add(head)
                    formatted = (
                        f"{head} — {match.group('cal')} cal, "
                        f"{match.group('carbs')}g carbs, "
                        f"{match.group('prot')}g protein, "
                        f"{match.group('fat')}g fat, "
                        f"{match.group('sod')}mg sodium, "
                        f"{match.group('fib')}g fiber"
                    )
                    loc_items.append({"location": location, "item": formatted})
                    if len(loc_items) >= 25:
                        break
                if len(loc_items) >= 25:
                    break

        debug[location] = f"pdf_rows={len(loc_items)}"
    except Exception as exc:
        debug[location] = f"pdf_error: {type(exc).__name__}"

    if not loc_items:
        loc_items = [{"location": location, "item": x} for x in STATIC_CAMPUS_ITEMS[location]]
    items.extend(loc_items)

cafe_items = []
try:
    cafe_html = fetch_bytes(CHARGER_CAFE_PAGE).decode("utf-8", errors="ignore")
    menu_links = re.findall(
        r'href=["\']([^"\']*(?:menu|dining|sodexo)[^"\']*)["\']',
        cafe_html,
        flags=re.I,
    )
    for href in menu_links[:2]:
        target = urllib.parse.urljoin(CHARGER_CAFE_PAGE, href)
        if target == CHARGER_CAFE_PAGE:
            continue
        menu_html = fetch_bytes(target).decode("utf-8", errors="ignore")
        for dish in re.findall(r'"(?:formalName|menuItemName)"\s*:\s*"([^"\\]{4,80})"', menu_html):
            clean = " ".join(dish.split())
            if "egg" not in clean.lower():
                cafe_items.append({"location": "Charger Café", "item": clean})
            if len(cafe_items) >= 20:
                break
    debug["Charger Café"] = f"linked_rows={len(cafe_items)}"
except Exception as exc:
    debug["Charger Café"] = f"link_error: {type(exc).__name__}"

if not cafe_items:
    cafe_items = [{"location": "Charger Café", "item": x} for x in STATIC_CAMPUS_ITEMS["Charger Café"]]
items.extend(cafe_items)

for loc in (
    "Burrito Bowl",
    "Chick-fil-A",
    "Dunkin' Donuts",
    "Charger Brew",
    "Papa John's",
    "Blue's Brews",
    "Beast Mode Food Truck",
):
    debug[loc] = "curated_menu"
    for entry in STATIC_CAMPUS_ITEMS[loc]:
        items.append({"location": loc, "item": entry})

payload = {
    "updated_at": datetime.now(timezone.utc).isoformat(),
    "debug": debug,
    "items": items,
}

with open("today-menu.json", "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=2, ensure_ascii=False)
