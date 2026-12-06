"""Convert an MT5 tick export (Symbols -> Ticks -> Export, tab separated) to daily .npz files.

MT5 columns: <DATE> <TIME> <BID> <ASK> <LAST> <VOLUME> <FLAGS>; bid/ask can be empty when
only one side changed -> forward filled. Times are broker SERVER time (often UTC+2/+3);
pass --utc-offset hours to convert to UTC so session hours match the research.
Usage: python mt5_csv.py ticks.csv outdir --utc-offset 2
"""
import argparse
import os

import numpy as np
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("csv"); ap.add_argument("out"); ap.add_argument("--utc-offset", type=float, default=0)
a = ap.parse_args()
df = pd.read_csv(a.csv, sep="\t")
df.columns = [c.strip("<>").upper() for c in df.columns]
ts = pd.to_datetime(df["DATE"] + " " + df["TIME"], format="%Y.%m.%d %H:%M:%S.%f") - pd.Timedelta(hours=a.utc_offset)
df["BID"] = df["BID"].ffill(); df["ASK"] = df["ASK"].ffill()
df = df.dropna(subset=["BID", "ASK"])
df["t"] = ts.loc[df.index].astype("int64") // 1_000_000
os.makedirs(a.out, exist_ok=True)
for day, g in df.groupby(ts.loc[df.index].dt.strftime("%Y%m%d")):
    np.savez_compressed(os.path.join(a.out, f"XAUUSD_{day}.npz"), t=g["t"].to_numpy(np.int64),
                        bid=g["BID"].to_numpy(float), ask=g["ASK"].to_numpy(float))
    print(day, len(g))
