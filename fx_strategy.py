from datamodel import Order

CROSSES = ('EUR_JPY', 'GBP_JPY', 'EUR_GBP')


class Trader:
    def __init__(self):
        self.clip = 15
        self.cap_usd = 20_000_000
        self.margin = 1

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
        if eu is None or gu is None or uj is None:
            return orders
        fair = {
            'EUR_JPY': eu * uj / 10000,
            'GBP_JPY': gu * uj / 10000,
            'EUR_GBP': eu / gu * 10000,
        }
        to_usd = {'USD': 1.0, 'EUR': eu / 10000, 'GBP': gu / 10000, 'JPY': 10000 / uj}
        exp = {c: float(state.positions.get(c, 0)) * to_usd[c] for c in to_usd}

        for pair in CROSSES:
            if pair not in state.orderbook:
                continue
            base, quote = state.currency_pairs[pair]
            book = state.orderbook[pair]
            f = fair[pair]

            left = self.clip
            if exp[base] < self.cap_usd and exp[quote] > -self.cap_usd:
                for price in sorted(book['SELL']):
                    if price > f - self.margin or left <= 0:
                        break
                    q = min(int(book['SELL'][price]), left)
                    if q > 0:
                        orders.append(Order(pair, int(price), q))
                        left -= q

            left = self.clip
            if exp[base] > -self.cap_usd and exp[quote] < self.cap_usd:
                for price in sorted(book['BUY'], reverse=True):
                    if price < f + self.margin or left <= 0:
                        break
                    q = min(int(book['BUY'][price]), left)
                    if q > 0:
                        orders.append(Order(pair, int(price), -q))
                        left -= q
        return orders
