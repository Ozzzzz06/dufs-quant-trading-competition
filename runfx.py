import runpy
import sys

import plotly.basedatatypes as b

b.BaseFigure.show = lambda *a, **k: None
algo = sys.argv[1] if len(sys.argv) > 1 else 'examplefxalgo.py'
sys.argv = ['main.py', '--round', 'Data/Round_2.csv', '--algo', algo, '--fx']
runpy.run_path('main.py', run_name='__main__')
