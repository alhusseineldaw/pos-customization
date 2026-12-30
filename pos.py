"""POS Customization - professional point-of-sale engine (v2.0).
Catalogue with barcodes, cart, line/order discounts, promotions
(buy-X-get-Y), Oman VAT 5%, split payments and change, loyalty points,
held orders, refunds, cashier shifts, printed-style receipts, Z-report,
low-stock alerts, JSON export, self-tests.
Author: Alhussein Eldaw, Rawabi Systems, Muscat, Oman.
Run: python pos.py  |  python pos.py --test
"""
import argparse, json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
VAT_RATE=0.05; CURRENCY='OMR'; PAYMENT_METHODS=('cash','card','transfer','wallet')
@dataclass
class Product:
    sku: str; name: str; price: float; stock: int; category: str='General'; barcode: str=''
    def __post_init__(self):
        if self.price<0 or self.stock<0: raise ValueError('price/stock >= 0')
        self.barcode=self.barcode or self.sku
@dataclass
class CartLine:
    product: Product; qty: int=1; discount_pct: float=0.0
    @property
    def gross(self): return round(self.product.price*self.qty,3)
    @property
    def total(self): return round(self.gross*(1-self.discount_pct/100),3)
@dataclass
class Receipt:
    number: int; lines: list; subtotal: float; discount: float; vat: float; total: float
    payments: dict; change: float; customer: str='Walk-in'; refunded: bool=False
    at: str=field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    def render(self,shop='Rawabi Store'):
        out=['='*36,shop.center(36),('Receipt #'+str(self.number)).center(36),'-'*36]
        for l in self.lines:
            out.append(l['name'][:22].ljust(22)+('x'+str(l['qty'])).rjust(5)+format(l['total'],'9.3f'))
        out+=['-'*36,'Subtotal'.ljust(27)+format(self.subtotal,'9.3f'),
              'Discount'.ljust(27)+format(-self.discount,'9.3f'),
              'VAT 5%'.ljust(27)+format(self.vat,'9.3f'),
              'TOTAL OMR'.ljust(27)+format(self.total,'9.3f')]
        for m,a in self.payments.items(): out.append(m.title().ljust(27)+format(a,'9.3f'))
        out+=['Change'.ljust(27)+format(self.change,'9.3f'),'='*36,'Thank you!'.center(36)]
        return '\n'.join(out)
class POS:
    def __init__(self,shop='Rawabi Store'):
        self.shop=shop; self.products={}; self.barcodes={}; self.cart={}; self.receipts=[]
        self.held={}; self.loyalty=defaultdict(int); self.shift=None; self._next=1
        self.promotions={}  # sku -> (buy, free)
    def add_product(self,p):
        if p.sku in self.products: raise ValueError('duplicate SKU')
        self.products[p.sku]=p; self.barcodes[p.barcode]=p; return p
    def open_shift(self,cashier,opening_cash=50.0):
        if self.shift: raise ValueError('shift already open')
        self.shift={'cashier':cashier,'opening_cash':opening_cash,'sales':0}; return self.shift
    def scan(self,barcode,qty=1):
        return self.add(self.barcodes[barcode].sku,qty)
    def add(self,sku,qty=1,discount_pct=0.0):
        p=self.products[sku]
        if qty<=0: raise ValueError('qty > 0')
        current=self.cart[sku].qty if sku in self.cart else 0
        if current+qty>p.stock: raise ValueError('not enough stock: '+p.name)
        if sku in self.cart: self.cart[sku].qty+=qty
        else: self.cart[sku]=CartLine(p,qty,discount_pct)
        return self.cart[sku]
    def set_qty(self,sku,qty):
        if qty<=0: self.cart.pop(sku,None)
        else:
            if qty>self.products[sku].stock: raise ValueError('not enough stock')
            self.cart[sku].qty=qty
    def promotion_discount(self):
        total=0.0
        for sku,(buy,free) in self.promotions.items():
            if sku in self.cart:
                groups=self.cart[sku].qty//(buy+free)
                total+=groups*free*self.products[sku].price
        return round(total,3)
    def totals(self,order_discount_pct=0.0):
        subtotal=round(sum(l.gross for l in self.cart.values()),3)
        line_discount=round(subtotal-sum(l.total for l in self.cart.values()),3)
        promo=self.promotion_discount()
        after=round(subtotal-line_discount-promo,3)
        order_discount=round(after*order_discount_pct/100,3)
        taxable=round(after-order_discount,3); vat=round(taxable*VAT_RATE,3)
        return {'subtotal':subtotal,'discount':round(line_discount+promo+order_discount,3),
                'vat':vat,'total':round(taxable+vat,3)}
    def hold_order(self,name):
        if not self.cart: raise ValueError('cart empty')
        self.held[name]=self.cart; self.cart={}; return name
    def recall_order(self,name):
        self.cart=self.held.pop(name); return len(self.cart)
    def checkout(self,payments,customer='Walk-in',order_discount_pct=0.0,use_points=0):
        if not self.cart: raise ValueError('cart empty')
        for m in payments:
            if m not in PAYMENT_METHODS: raise ValueError('bad payment method '+m)
        t=self.totals(order_discount_pct)
        points_value=round(min(use_points,self.loyalty[customer])*0.01,3)
        due=round(t['total']-points_value,3); paid=round(sum(payments.values()),3)
        if paid<due: raise ValueError('underpaid: due '+str(due)+' paid '+str(paid))
        lines=[]
        for sku,l in self.cart.items():
            l.product.stock-=l.qty
            lines.append({'sku':sku,'name':l.product.name,'qty':l.qty,'total':l.total})
        self.loyalty[customer]-=int(points_value/0.01) if points_value else 0
        earned=int(due); self.loyalty[customer]+=earned
        receipt=Receipt(self._next,lines,t['subtotal'],round(t['discount']+points_value,3),
                        t['vat'],due,dict(payments),round(paid-due,3),customer)
        self._next+=1; self.receipts.append(receipt); self.cart={}
        if self.shift: self.shift['sales']+=1
        return receipt
    def refund(self,number):
        r=next(x for x in self.receipts if x.number==number)
        if r.refunded: raise ValueError('already refunded')
        for l in r.lines: self.products[l['sku']].stock+=l['qty']
        r.refunded=True; return r
    def low_stock(self,threshold=3):
        return [p.sku for p in self.products.values() if p.stock<=threshold]
    def z_report(self):
        live=[r for r in self.receipts if not r.refunded]
        by_method=Counter()
        for r in live:
            for m,a in r.payments.items(): by_method[m]+=a
        cash_expected=None
        if self.shift:
            cash_expected=round(self.shift['opening_cash']+by_method.get('cash',0)
                                -sum(r.change for r in live),3)
        return {'shop':self.shop,'receipts':len(live),'refunds':sum(r.refunded for r in self.receipts),
          'sales_omr':round(sum(r.total for r in live),3),'vat_omr':round(sum(r.vat for r in live),3),
          'discounts_omr':round(sum(r.discount for r in live),3),
          'by_payment_method':{k:round(v,3) for k,v in by_method.items()},
          'expected_cash_omr':cash_expected,'low_stock':self.low_stock(),'shift':self.shift}
    def close_shift(self,counted_cash):
        report=self.z_report(); expected=report['expected_cash_omr']
        result=dict(report,counted_cash_omr=counted_cash,
                    cash_difference_omr=round(counted_cash-expected,3) if expected is not None else None)
        self.shift=None; return result
def build_demo():
    pos=POS(); pos.open_shift('Hussein',50)
    pos.add_product(Product('CAM-4MP','ColorVu Camera 4MP',18.5,20,'CCTV','629100001'))
    pos.add_product(Product('CABLE-100','Cat6 Cable 100m',12.0,10,'Networking','629100002'))
    pos.add_product(Product('MOUSE-01','Wireless Mouse',4.5,3,'Accessories','629100003'))
    pos.promotions['MOUSE-01']=(2,1)
    return pos
def demo():
    pos=build_demo(); pos.scan('629100001',2); pos.add('MOUSE-01',3)
    receipt=pos.checkout({'cash':50},customer='Ahmed')
    print(receipt.render(pos.shop)); print(json.dumps(pos.z_report(),indent=2))
def self_test():
    pos=build_demo(); pos.scan('629100001',2); pos.add('MOUSE-01',3)
    t=pos.totals(); assert t['subtotal']==50.5 and t['discount']==4.5, t
    receipt=pos.checkout({'cash':30,'card':20},customer='Ahmed')
    assert receipt.change==round(50-receipt.total,3) and pos.loyalty['Ahmed']>0
    assert pos.products['CAM-4MP'].stock==18
    pos.add('CABLE-100',1); pos.hold_order('later'); assert not pos.cart
    pos.recall_order('later'); pos.checkout({'card':20})
    pos.refund(2); assert pos.products['CABLE-100'].stock==10
    z=pos.z_report(); assert z['receipts']==1 and z['refunds']==1
    try:
        pos.add('CAM-4MP',999); raise AssertionError('stock check failed')
    except ValueError: pass
    print('ALL TESTS PASSED: pos-customization')
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--test',action='store_true'); a=ap.parse_args()
    self_test() if a.test else demo()
