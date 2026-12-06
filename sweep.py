import itertools
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

GRID = {
    'CLIP': [15, 30, 60],
    'MM': [5, 10, 20],
    'CAP': [20_000_000, 60_000_000],
    'MARGIN': [0, 1],
}


def run(cfg):
    env = dict(os.environ, **{k: str(v) for k, v in cfg.items()})
    out = subprocess.run(['python', 'runfx.py', 'fx_tune.py'], env=env,
                         capture_output=True, text=True).stdout
    m = re.search(r'PnL \(USD\): \$([-\d,\.]+)', out)
    return cfg, float(m.group(1).replace(',', '')) if m else float('nan')


cfgs = [dict(zip(GRID, v)) for v in itertools.product(*GRID.values())]
with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(run, cfgs))
res.sort(key=lambda r: -r[1] if r[1] == r[1] else 0)
for cfg, pnl in res[:10]:
    print(f'{pnl:>12,.0f}', cfg)
print('worst', f'{res[-1][1]:,.0f}', res[-1][0])
