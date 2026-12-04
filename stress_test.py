import os
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

TICKS = 1500

WRAP = (
    "import sys, runpy; import plotly.basedatatypes as b; "
    "b.BaseFigure.show = lambda *a, **k: None; "
    "sys.argv = ['main.py', '--round', sys.argv[1], '--algo', sys.argv[2]]; "
    "runpy.run_path('main.py', run_name='__main__')"
)


def bvol(rng, hi, scale):
    return max(1, int(rng.integers(1, hi) * scale))


def book_row(ts, product, bid, ask, gap, rng):
    r = {'timestamp': ts, 'product': product}
    lo_hi = [(5, 15), (10, 25), (20, 45)]
    for i, (lo, hi) in enumerate(lo_hi):
        r[f'bid_price_{i + 1}'] = int(bid - gap * i)
        r[f'bid_volume_{i + 1}'] = int(rng.integers(lo, hi))
        r[f'ask_price_{i + 1}'] = int(ask + gap * i)
        r[f'ask_volume_{i + 1}'] = int(rng.integers(lo, hi))
    return r


def generate(seed, walk_vol=0.9, drift=0.0, walk_jump=None, anchor_jump=None,
             bot_fill=0.92, bot_vol=1.0, anchor_noise=0.69):
    rng = np.random.default_rng(seed)
    mkt, bots = [], []
    walk = 1000.0
    for t in range(1, TICKS + 1):
        ts = t * 100
        fair = 10000 + (anchor_jump[1] if anchor_jump and t >= anchor_jump[0] else 0)
        mid = fair + rng.normal(0, anchor_noise)
        s = int(rng.choice([1, 2, 3, 4], p=[0.1, 0.1, 0.2, 0.6]))
        bid = int(np.floor(mid - s / 2))
        gap = int(rng.choice([1, 2], p=[0.64, 0.36]))
        mkt.append(book_row(ts, 'ANCHOR', bid, bid + s, gap, rng))
        bots.append({'timestamp': ts, 'product': 'ANCHOR',
                     'bid_price_1': fair + 1, 'bid_volume_1': bvol(rng, 16, bot_vol),
                     'ask_price_1': fair - 1, 'ask_volume_1': bvol(rng, 16, bot_vol)})
        walk += rng.normal(drift, walk_vol)
        if walk_jump and t == walk_jump[0]:
            walk += walk_jump[1]
        m = int(round(walk))
        mkt.append(book_row(ts, 'WALK', m - 4, m + 4, 2, rng))
        bv = bvol(rng, 13, bot_vol) if rng.random() < bot_fill else 0
        av = bvol(rng, 13, bot_vol) if rng.random() < bot_fill else 0
        bots.append({'timestamp': ts, 'product': 'WALK',
                     'bid_price_1': m + 3, 'bid_volume_1': bv,
                     'ask_price_1': m - 3, 'ask_volume_1': av})
    return pd.DataFrame(mkt), pd.DataFrame(bots)


def run(algo, mkt, bots, tmp, tag):
    path = os.path.join(tmp, f'Round_{tag}.csv')
    mkt.to_csv(path, index=False)
    bots.to_csv(path[:-4] + '_bots.csv', index=False)
    env = {**os.environ, 'MPLBACKEND': 'Agg'}
    try:
        out = subprocess.run([sys.executable, '-c', WRAP, path, algo],
                             capture_output=True, text=True, env=env, timeout=120)
    except subprocess.TimeoutExpired:
        print('TIMEOUT', algo, tag, flush=True)
        return float('nan')
    for line in out.stdout.splitlines():
        if line.startswith('PnL:'):
            return float(line.split(':')[1].replace(',', ''))
    print('RUN FAILED', algo, tag, out.stderr[-400:], flush=True)
    return float('nan')


SCENARIOS = {
    'base': {},
    'walk vol x2': {'walk_vol': 1.8},
    'walk vol x3.5': {'walk_vol': 3.2},
    'walk drift +0.05': {'drift': 0.05},
    'walk drift -0.05': {'drift': -0.05},
    'walk shock -40 @700': {'walk_jump': (700, -40)},
    'anchor shift +5 @700': {'anchor_jump': (700, 5)},
    'bots fill 50%': {'bot_fill': 0.5},
    'bot volume x0.5': {'bot_vol': 0.5},
    'anchor noise x2': {'anchor_noise': 1.4},
}

if __name__ == '__main__':
    algos = sys.argv[1:] or ['my_strategy.py']
    seeds = [1, 2, 3]
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, kw in SCENARIOS.items():
            res = {a: [] for a in algos}
            for sd in seeds:
                mkt, bots = generate(sd, **kw)
                for a in algos:
                    res[a].append(run(a, mkt, bots, tmp, f'{sd}'))
            row = {'scenario': name}
            for a in algos:
                row[a + ' mean'] = round(float(np.nanmean(res[a])))
                row[a + ' worst'] = round(float(np.nanmin(res[a])))
            rows.append(row)
            print(row, flush=True)
    print(pd.DataFrame(rows).to_string(index=False))
