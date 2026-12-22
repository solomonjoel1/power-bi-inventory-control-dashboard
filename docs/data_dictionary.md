# Data dictionary

## shopify_inventory_dataset.csv (one row per SKU)
| Column | Description |
|---|---|
| Product ID | Product identifier (shared by variants) |
| Product Title | Product name |
| Variant | Size/colour option, or "Default" |
| SKU | Unique stock code |
| Category | One of 10 categories |
| Price / Cost | Selling price and unit cost |
| Stock Qty | Units on hand |
| Reorder Level | Stock level that triggers a reorder |
| Sales 90 Days | Units sold in the last 90 days |
| Supplier | Supplier name (8 suppliers) |
| Lead Time Days | Supplier delivery time |
| Last Restock Date | Most recent restock |
| Status | Active or Archived |

## sales_log.csv
Date, SKU, Units Sold, Unit Price, Revenue

## stock_in_log.csv
Date, SKU, Units Received, Unit Cost, Purchase Cost

Note: sales_log totals for the last 90 days match Sales 90 Days.
