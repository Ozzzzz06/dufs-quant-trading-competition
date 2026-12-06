import pandas as pd

d = pd.read_csv('Data/Round_2.csv')
b = pd.read_csv('Data/Round_2_bots.csv')
print(d.head(3).to_string())
print(b.head(3).to_string())
print(d.groupby('product').size().to_dict(), d.timestamp.min(), d.timestamp.max())
d['mid'] = (d.bid_price_1 + d.ask_price_1) / 2
d['sp'] = d.ask_price_1 - d.bid_price_1
x = b.merge(d[['timestamp', 'product', 'mid']], on=['timestamp', 'product'])
x['bo'] = x.bid_price_1 - x.mid
x['ao'] = x.ask_price_1 - x.mid
for p, g in d.sort_values('timestamp').groupby('product'):
    r = g.mid.diff().dropna()
    print(p, 'mid', g.mid.iloc[0], g.mid.iloc[-1], 'stepsd', round(r.std(), 2),
          'ac1', round(r.autocorr(1), 3), 'spread', round(g.sp.mean(), 2), g.sp.min(),
          g.sp.max(), 'L1vol', round(g.bid_volume_1.mean(), 1))
for p, g in x.groupby('product'):
    print(p, 'botbid', g.bo.round(1).value_counts().head(3).to_dict(),
          'botask', g.ao.round(1).value_counts().head(3).to_dict(),
          'volfrac', round((g.bid_volume_1 > 0).mean(), 2), round(g.bid_volume_1.mean(), 1))
w = d.pivot_table(index='timestamp', columns='product', values='mid')
print('tri1', (w.EUR_JPY - w.EUR_USD * w.USD_JPY / 10000).describe().round(1).to_dict())
print('tri2', (w.EUR_GBP - w.EUR_USD / w.GBP_USD * 10000).describe().round(1).to_dict())
