import math
from collections import deque

from datamodel import Order


class Trader:
    def __init__(self):
        self.hist = {}
        self.slow = {}
        self.slow_alpha = 0.05
        self.window = 200
        self.rev_thresh = -0.3
        self.take_edge = 1
        self.min_edge = 1
        self.clip = 15

    def _reverting(self, h):
        if len(h) < 60:
            return False
        d = [h[i + 1] - h[i] for i in range(len(h) - 1)]
        a, b = d[:-1], d[1:]
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
        va = sum((x - ma) ** 2 for x in a)
        vb = sum((y - mb) ** 2 for y in b)
        if va <= 0 or vb <= 0:
            return False
        return cov / math.sqrt(va * vb) < self.rev_thresh

    def run(self, state):
        orders = []
        for product in state.products:
            book = state.orderbook[product]
            bids, asks = book['BUY'], book['SELL']
            if not bids or not asks:
                continue
            best_bid, best_ask = max(bids), min(asks)
            mid = (best_bid + best_ask) / 2

            h = self.hist.setdefault(product, deque(maxlen=self.window))
            h.append(mid)
            s = self.slow.get(product, mid)
            s += self.slow_alpha * (mid - s)
            self.slow[product] = s
            fair = s if self._reverting(h) else mid

            pos = state.positions.get(product, 0)
            limit = state.pos_limit[product]
            buy_cap = limit - pos
            sell_cap = limit + pos

            for price in sorted(asks):
                if price > fair - self.take_edge or buy_cap <= 0:
                    break
                q = min(asks[price], buy_cap, self.clip)
                if q > 0:
                    orders.append(Order(product, int(price), int(q)))
                    buy_cap -= q
            for price in sorted(bids, reverse=True):
                if price < fair + self.take_edge or sell_cap <= 0:
                    break
                q = min(bids[price], sell_cap, self.clip)
                if q > 0:
                    orders.append(Order(product, int(price), -int(q)))
                    sell_cap -= q

            bid_px = min(best_bid + 1, math.ceil(fair) - self.min_edge)
            ask_px = max(best_ask - 1, math.floor(fair) + self.min_edge)
            if pos > 0.5 * limit:
                bid_px -= 1
                ask_px -= 1
            elif pos < -0.5 * limit:
                bid_px += 1
                ask_px += 1
            if bid_px >= ask_px:
                bid_px = ask_px - 1

            if bid_px > 0 and buy_cap > 0:
                orders.append(Order(product, int(bid_px), int(min(self.clip, buy_cap))))
            if ask_px > 0 and sell_cap > 0:
                orders.append(Order(product, int(ask_px), -int(min(self.clip, sell_cap))))
        return orders
