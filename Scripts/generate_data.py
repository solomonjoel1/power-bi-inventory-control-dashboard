"""
generate_data.py

Generates the synthetic e-commerce data used by the Power BI Inventory
Control Dashboard. No real store or customer data is involved.

Outputs (written to ../data relative to this script):
  - shopify_inventory_dataset.csv   one row per SKU (stock snapshot)
  - sales_log.csv                   daily sales, Jun 1 - Dec 14, 2026
  - stock_in_log.csv                restock history

Usage (from the repo root):  python scripts/generate_data.py
Requires only the Python standard library (3.8+).
"""
import csv
import random
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

# ---------------- Configuration ----------------
INVENTORY_SEED = 42
LOG_SEED = 7
DATA_END = date(2026, 12, 14)   # last day of data
LOG_START = date(2026, 6, 1)    # first day of the logs
WINDOW_DAYS = 90                # "Sales 90 Days" window

try:
    BASE_DIR = Path(__file__).resolve().parent.parent
except NameError:               # notebook / Colab
    BASE_DIR = Path.cwd()
DATA_DIR = BASE_DIR / "data"

INVENTORY_FILE = DATA_DIR / "shopify_inventory_dataset.csv"
SALES_FILE = DATA_DIR / "sales_log.csv"
STOCK_IN_FILE = DATA_DIR / "stock_in_log.csv"

# Supplier -> lead time in days
SUPPLIER_LEAD_DAYS = {
    "Lagos Prime Supplies": 7,
    "Shenzhen Direct Trading": 21,
    "Accra Wholesale Hub": 10,
    "Guangzhou Source Co": 25,
    "Kano Home Traders": 5,
    "Dubai Global Imports": 14,
    "Istanbul Textile Group": 18,
    "Ibadan Fresh Goods": 6,
}
S = list(SUPPLIER_LEAD_DAYS)

# category: (SKU code, product types, modifiers, price range, suppliers, variants)
CATEGORIES = {
    "Apparel": ("APP", ["T-Shirt", "Hoodie", "Joggers", "Cap", "Jacket", "Polo Shirt"],
                ["Classic", "Premium"], (12, 60), [S[6], S[0], S[3]], ["S", "M", "L"]),
    "Footwear": ("FTW", ["Sneakers", "Slides", "Loafers", "Sandals", "Running Shoes", "Boots"],
                 ["Everyday", "Sport"], (25, 110), [S[3], S[6]], ["Size 40", "Size 42", "Size 44"]),
    "Bags & Accessories": ("BAG", ["Backpack", "Tote Bag", "Wallet", "Belt", "Sunglasses", "Crossbody Bag"],
                           ["Urban", "Signature"], (10, 85), [S[1], S[5], S[0]], ["Black", "Brown", "Navy"]),
    "Home Decor": ("HOM", ["Throw Pillow", "Wall Clock", "Table Lamp", "Candle Set", "Photo Frame", "Area Rug"],
                   ["Modern", "Rustic"], (8, 120), [S[4], S[5], S[2]], ["Small", "Large"]),
    "Kitchen & Dining": ("KIT", ["Mug Set", "Cutting Board", "Knife Set", "Water Bottle", "Lunch Box", "Spice Rack"],
                         ["Classic", "Deluxe"], (6, 70), [S[4], S[2], S[1]], ["Standard", "Large"]),
    "Beauty & Skincare": ("BTY", ["Face Serum", "Body Lotion", "Lip Balm", "Hair Oil", "Face Mask", "Sunscreen"],
                          ["Natural", "Advanced"], (6, 45), [S[7], S[0], S[5]], ["50ml", "100ml", "200ml"]),
    "Health & Wellness": ("HLT", ["Vitamin C", "Herbal Tea", "Protein Powder", "Yoga Mat", "Massage Roller", "Sleep Mask"],
                          ["Premium", "Daily"], (7, 60), [S[7], S[2], S[0]], ["Standard", "Large"]),
    "Electronics Accessories": ("ELC", ["Phone Case", "USB-C Cable", "Power Bank", "Earbuds", "Screen Protector", "Wall Charger"],
                                ["Basic", "Pro"], (5, 70), [S[1], S[3]], ["Black", "White"]),
    "Fitness": ("FIT", ["Resistance Bands", "Dumbbell Set", "Jump Rope", "Gym Gloves", "Foam Roller", "Shaker Bottle"],
                ["Starter", "Pro"], (8, 90), [S[1], S[5], S[4]], ["Light", "Heavy"]),
    "Stationery & Gifts": ("STA", ["Notebook", "Gift Box", "Desk Organizer", "Pen Set", "Planner", "Greeting Card Pack"],
                           ["Classic", "Deluxe"], (4, 40), [S[4], S[2], S[7]], ["A5", "A4"]),
}

INVENTORY_HEADER = [
    "Product ID", "Product Title", "Variant", "SKU", "Category", "Price", "Cost",
    "Stock Qty", "Reorder Level", "Sales 90 Days", "Supplier", "Lead Time Days",
    "Last Restock Date", "Status",
]


# ---------------- Helpers ----------------
def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def day_weight(d):
    """Weekends sell more; November (Black Friday) and December get a boost."""
    weekend = 1.25 if d.weekday() >= 5 else 1.0
    return weekend * {11: 1.35, 12: 1.15}.get(d.month, 1.0)


# ---------------- Step 1: inventory snapshot ----------------
def generate_inventory():
    random.seed(INVENTORY_SEED)

    # Demand profiles: fast sellers, normal, slow, dead stock
    profiles = ["fast"] * 18 + ["normal"] * 60 + ["slow"] * 30 + ["dead"] * 12
    random.shuffle(profiles)

    rows, product_id, k = [], 1000, 0
    for category, (code, nouns, modifiers, (lo, hi), supplier_pool, variants) in CATEGORIES.items():
        for noun in nouns:
            for modifier in modifiers:
                profile = profiles[k]
                product_id += 1
                price = round(round(random.uniform(lo, hi)) - 0.01, 2)
                cost = round(price * random.uniform(0.35, 0.65), 2)
                supplier = random.choice(supplier_pool)
                lead = SUPPLIER_LEAD_DAYS[supplier]
                n_variants = 2 if k % 4 else 1

                for v in range(n_variants):
                    # All four draws are made on purpose, so the random
                    # sequence matches the published dataset exactly.
                    base = {
                        "fast": random.randint(120, 260),
                        "normal": random.randint(35, 110),
                        "slow": random.randint(6, 30),
                        "dead": random.randint(0, 4),
                    }[profile]
                    sales_90 = int(base * random.uniform(0.8, 1.2))
                    reorder = max(5, round(sales_90 / 90 * lead * 1.5))

                    if profile == "fast":
                        stock = random.choice([
                            0,
                            random.randint(0, reorder),
                            random.randint(reorder, reorder * 2),
                        ])
                    elif profile == "normal":
                        stock = random.randint(int(reorder * 0.7), reorder * 3)
                    elif profile == "slow":
                        stock = random.randint(reorder * 3, reorder * 6)
                    else:
                        stock = random.randint(60, 250)

                    status = "Archived" if profile == "dead" and random.random() < 0.35 else "Active"
                    last_restock = DATA_END - timedelta(days=random.randint(5, 120))

                    rows.append([
                        product_id,
                        f"{modifier} {noun}",
                        variants[v] if n_variants > 1 else "Default",
                        f"{code}-{product_id}-{v + 1:02d}",
                        category, price, cost, stock, reorder, sales_90,
                        supplier, lead, last_restock.isoformat(), status,
                    ])
                k += 1

    write_csv(INVENTORY_FILE, INVENTORY_HEADER, rows)
    return rows


# ---------------- Step 2: sales and stock-in logs ----------------
def generate_logs():
    random.seed(LOG_SEED)

    days = [LOG_START + timedelta(days=i) for i in range((DATA_END - LOG_START).days + 1)]
    cutoff = DATA_END - timedelta(days=WINDOW_DAYS - 1)
    recent = [d for d in days if d >= cutoff]
    prior = [d for d in days if d < cutoff]
    recent_w = [day_weight(d) for d in recent]
    prior_w = [day_weight(d) for d in prior]

    with open(INVENTORY_FILE, encoding="utf-8") as f:
        inventory = list(csv.DictReader(f))

    sales, stock_in = [], []
    for r in inventory:
        sku = r["SKU"]
        price, cost = float(r["Price"]), float(r["Cost"])
        sales_90, reorder = int(r["Sales 90 Days"]), int(r["Reorder Level"])

        counts = Counter()
        if sales_90 > 0:
            # Last 90 days: exactly "Sales 90 Days" units, so the log reconciles
            for d in random.choices(recent, weights=recent_w, k=sales_90):
                counts[d] += 1
            # Earlier months: slightly lower demand
            n_prior = int(sales_90 / 90 * len(prior) * random.uniform(0.7, 1.05))
            if n_prior > 0:
                for d in random.choices(prior, weights=prior_w, k=n_prior):
                    counts[d] += 1
        for d in sorted(counts):
            q = counts[d]
            sales.append([d.isoformat(), sku, q, price, round(q * price, 2)])

        # Restocks: walk back from the last restock date every 25-45 days
        qty = max(reorder * 2, int(sales_90 / 90 * 45) + 1)
        d = date.fromisoformat(r["Last Restock Date"])
        while d >= LOG_START:
            stock_in.append([d.isoformat(), sku, qty, cost, round(qty * cost, 2)])
            d -= timedelta(days=random.randint(25, 45))

    write_csv(SALES_FILE, ["Date", "SKU", "Units Sold", "Unit Price", "Revenue"], sales)
    write_csv(STOCK_IN_FILE, ["Date", "SKU", "Units Received", "Unit Cost", "Purchase Cost"], stock_in)
    return inventory, sales, stock_in


# ---------------- Step 3: validation ----------------
def validate(inventory, sales):
    cutoff = DATA_END - timedelta(days=WINDOW_DAYS - 1)
    totals = defaultdict(int)
    for day, sku, qty, *_ in sales:
        if date.fromisoformat(day) >= cutoff:
            totals[sku] += qty
    bad = [r["SKU"] for r in inventory if totals[r["SKU"]] != int(r["Sales 90 Days"])]
    return bad


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    inventory_rows = generate_inventory()
    inventory, sales, stock_in = generate_logs()
    mismatches = validate(inventory, sales)

    out_of_stock = sum(1 for r in inventory_rows if r[7] <= 0 and r[13] == "Active")
    print(f"Inventory rows : {len(inventory_rows)}")
    print(f"Sales log rows : {len(sales)}")
    print(f"Stock-in rows  : {len(stock_in)}")
    print(f"Out-of-stock (active): {out_of_stock}")
    print("Reconciliation: " + ("OK, last-90-day sales match the inventory file"
                                if not mismatches else f"{len(mismatches)} SKUs do not match"))
    print(f"Files written to: {DATA_DIR}")


if __name__ == "__main__":
    main()
