# POS Customization

A customized point-of-sale solution for retail and showroom businesses: fast checkout, flexible discounts, multiple payment methods, printable receipts and clear daily sales reporting.

## Overview
Built for shops that need a POS tailored to their workflow instead of a generic cashier screen. Product lookup, cart, tax, discount and payment are handled in one clean flow, with totals always visible.

## Features
- Product catalog with barcode / SKU lookup and categories
- Cart with quantity editing, line discounts and order discount
- Tax (VAT) calculation and rounding
- Cash, card and split payments with change calculation
- Receipt generation (print-ready text layout)
- Daily sales summary: orders, revenue, tax, payment breakdown
- Low-stock warnings after each sale

## Tech Stack
- Python 3 (core POS engine in `pos.py`, no external dependencies)
- Designed to plug into Odoo POS, a web frontend, or a desktop cashier app

## Project Structure
```
pos.py      # Catalog, cart, checkout, receipt and reporting engine
README.md
```

## Getting Started
```bash
git clone https://github.com/alhusseineldaw/pos-customization.git
cd pos-customization
python3 pos.py
```
The demo runs a sample sale and prints the receipt plus the daily summary.

## Customization Points
- Receipt header/footer, logo text and tax rate
- Discount rules and approval limits
- Payment methods and currencies (OMR by default)
- Product fields (size, color, warranty, serial number)

## Roadmap
- Barcode scanner and thermal printer integration
- Offline mode with sync
- Customer loyalty points

## Author
Alhussein Eldaw — Rawabi Systems, Muscat, Oman
GitHub: https://github.com/alhusseineldaw
