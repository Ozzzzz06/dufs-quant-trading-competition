#!/usr/bin/env bash
set -e
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install -q -r requirements.txt
MPLBACKEND=${MPLBACKEND:-Agg} python main.py --round "Data/Round_1.csv" --algo "${1:-my_strategy.py}"
