# Business rules
- Stock status: Out (0), Low (at or below reorder level), Overstocked (above 3x reorder level), otherwise OK.
- Days of cover = Stock Qty / (Sales 90 Days / 90).
- Suggested order = daily demand x (lead time + 30 days) - stock on hand, minimum 0.
- Urgent restock: days of cover is less than supplier lead time.
- Dead stock: 5 or fewer units sold in 90 days with stock on hand.
- Best seller at risk: top 10% by 90-day sales and at or below reorder level.
- Weekly revenue at risk: 7 days of demand x price, for active products at or below reorder level.
