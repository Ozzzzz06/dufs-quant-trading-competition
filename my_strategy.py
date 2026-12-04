from datamodel import Order


class Trader:
    def __init__(self):
        self.fair = {}
        self.alpha = 0.05
        self.take_edge = 2
        self.clip = 10

    def run(self, state):
        orders = []
        for product in state.products:
            book = state.orderbook[product]
            bids, asks = book["BUY"], book["SELL"]
            if not bids or not asks:
                continue
            best_bid, best_ask = max(bids), min(asks)
            mid = (best_bid + best_ask) / 2
            f = self.fair.get(product, mid)
            f = f + self.alpha * (mid - f)
            self.fair[product] = f

            pos = state.positions.get(product, 0)
            limit = state.pos_limit[product]
            buy_cap = limit - pos
            sell_cap = limit + pos

            if best_ask <= f - self.take_edge and buy_cap > 0:
                q = min(asks[best_ask], buy_cap, self.clip)
                if q > 0:
                    orders.append(Order(product, int(best_ask), int(q)))
                    buy_cap -= q
            if best_bid >= f + self.take_edge and sell_cap > 0:
                q = min(bids[best_bid], sell_cap, self.clip)
                if q > 0:
                    orders.append(Order(product, int(best_bid), -int(q)))
                    sell_cap -= q

            skew = round(2 * pos / limit)
            bid_px = min(best_bid + 1, int(f) - skew)
            ask_px = max(best_ask - 1, int(f + 0.999) - skew)
            if bid_px >= ask_px:
                bid_px, ask_px = int(f) - 1 - skew, int(f) + 1 - skew
            if bid_px > 0 and buy_cap > 0:
                orders.append(Order(product, int(bid_px), int(min(self.clip, buy_cap))))
            if ask_px > 0 and sell_cap > 0:
                orders.append(Order(product, int(ask_px), -int(min(self.clip, sell_cap))))
        return orders
