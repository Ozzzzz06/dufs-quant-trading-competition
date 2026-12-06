import math
import os

from datamodel import Order

CROSSES = ('EUR_JPY', 'GBP_JPY', 'EUR_GBP')
E = os.environ.get


class Trader:
    def __init__(self):
        self.clip = int(E('CLIP', 15))
        self.mm_size = int(E('MM', 5))
        self.cap_usd = float(E('CAP', 20_000_000))
        self.margin = float(E('MARGIN', 1))
        self.mm_off = int(E('OFF', 1))

    @staticmethod
    def _mid(book):
        b, a = book['BUY'], book['SELL']
        if not b or not a:
            return None
        return (max(b) + min(a)) / 2

    def run(self, state):
        orders = []
        mid = {p: self._mid(state.orderbook[p]) for p in state.products}
        eu, gu, uj = mid.get('EUR_USD'), mid.get('GBP_USD'), mid.get('USD_JPY')
        fair, exp = {}, {}
        if eu is not None and gu is not None and uj is not None:
            fair = {
                'EUR_JPY': eu * uj / 10000,
                'GBP_JPY': gu * uj / 10000,
                'EUR_GBP': eu / gu * 10000,
            }
            to_usd = {'USD': 1.0, 'EUR': eu / 10000, 'GBP': gu / 10000, 'JPY': 10000 / uj}
            exp = {c: float(state.positions.get(c, 0)) * to_usd[c] for c in to_usd}

        for product in state.products:
            book = state.orderbook[product]
            if not book['BUY'] or not book['SELL']:
                continue
            best_bid, best_ask = max(book['BUY']), min(book['SELL'])
            f = fair.get(product)

            if f is not None and product in CROSSES:
                base, quote = state.currency_pairs[product]
                left = self.clip
                if exp[base] < self.cap_usd and exp[quote] > -self.cap_usd:
                    for price in sorted(book['SELL']):
                        if price > f - self.margin or left <= 0:
                            break
                        q = min(int(book['SELL'][price]), left)
                        if q > 0:
                            orders.append(Order(product, int(price), q))
                            left -= q
                left = self.clip
                if exp[base] > -self.cap_usd and exp[quote] < self.cap_usd:
                    for price in sorted(book['BUY'], reverse=True):
                        if price < f + self.margin or left <= 0:
                            break
                        q = min(int(book['BUY'][price]), left)
                        if q > 0:
                            orders.append(Order(product, int(price), -q))
                            left -= q

            if best_ask - best_bid > 2 * self.mm_off:
                bid_px = best_bid + self.mm_off
                ask_px = best_ask - self.mm_off
                if f is not None and product in CROSSES:
                    bid_px = min(bid_px, math.floor(f))
                    ask_px = max(ask_px, math.ceil(f))
                if 0 < bid_px < ask_px:
                    orders.append(Order(product, int(bid_px), self.mm_size))
                    orders.append(Order(product, int(ask_px), -self.mm_size))
        return orders
