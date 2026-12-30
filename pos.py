"""POS Customization - core point-of-sale engine.
Catalog, cart, discounts, VAT, split payments, receipts, daily report.
Author: Alhussein Eldaw, Rawabi Systems, Muscat, Oman.
"""
from dataclasses import dataclass, field

VAT_RATE = 0.05  # Oman VAT
CURRENCY = "OMR"

@dataclass
class Product:
    sku: str
    name: str
    price: float
    stock: int
    category: str = "General"

@dataclass
class CartLine:
    product: Product
    qty: int = 1
    discount_pct: float = 0.0
    @property
    def total(self):
        return round(self.product.price * self.qty * (1 - self.discount_pct / 100), 3)

@dataclass
class POS:
    catalog: dict = field(default_factory=dict)
    cart: list = field(default_factory=list)
    sales: list = field(default_factory=list)
    shop_name: str = "Rawabi Systems"

    def add_product(self, product):
        self.catalog[product.sku] = product

    def scan(self, sku, qty=1, discount_pct=0.0):
        product = self.catalog[sku]
        if product.stock < qty:
            raise ValueError(f"Only {product.stock} left of {product.name}")
        self.cart.append(CartLine(product, qty, discount_pct))

    @property
    def subtotal(self):
        return round(sum(line.total for line in self.cart), 3)

    @property
    def tax(self):
        return round(self.subtotal * VAT_RATE, 3)

    @property
    def total(self):
        return round(self.subtotal + self.tax, 3)

    def checkout(self, payments):
        """payments: dict like {'cash': 20.0, 'card': 5.5}"""
        paid = round(sum(payments.values()), 3)
        if paid < self.total:
            raise ValueError(f"Paid {paid} but total is {self.total}")
        for line in self.cart:
            line.product.stock -= line.qty
        sale = {"lines": list(self.cart), "total": self.total, "tax": self.tax,
                "payments": payments, "change": round(paid - self.total, 3)}
        self.sales.append(sale)
        receipt = self.receipt(sale)
        self.cart.clear()
        return receipt

    def receipt(self, sale):
        rows = [self.shop_name.center(36), "-" * 36]
        for line in sale["lines"]:
            rows.append(f"{line.product.name[:20]:20} x{line.qty}  {line.total:8.3f}")
        rows += ["-" * 36, f"VAT (5%){sale['tax']:28.3f}",
                 f"TOTAL {CURRENCY}{sale['total']:24.3f}",
                 f"Change{sale['change']:30.3f}", "Thank you!".center(36)]
        return "\n".join(rows)

    def daily_summary(self):
        return {"orders": len(self.sales),
                "revenue": round(sum(s["total"] for s in self.sales), 3),
                "tax": round(sum(s["tax"] for s in self.sales), 3)}

if __name__ == "__main__":
    pos = POS()
    pos.add_product(Product("CAM-4MP", "ColorVu Camera 4MP", 18.500, 25, "CCTV"))
    pos.add_product(Product("NVR-16", "NVR 16 Channel", 65.000, 8, "CCTV"))
    pos.scan("CAM-4MP", qty=4, discount_pct=10)
    pos.scan("NVR-16")
    print(pos.checkout({"cash": 150.0}))
    print(pos.daily_summary())
