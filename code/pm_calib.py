import sys
import numpy as np, pandas as pd

COST = 0.02
B = [0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1]

d = pd.read_csv("pm.csv")
d = d[d.extreme == 0]
d = d[(d.p > 0) & (d.p < 1)]
print(f"rows {len(d)}  markets {d.id.nunique()}  vol>={int(d.vol.min()):,}")
print()

for hz in sorted(d.hz.unique(), reverse=True):
    x = d[d.hz == hz]
    if len(x) < 30:
        continue
    x = x.assign(b=pd.cut(x.p, B, include_lowest=True))
    g = x.groupby("b", observed=True).agg(n=("y", "size"), p=("p", "mean"), f=("y", "mean"))
    g = g[g.n >= 10]
    g["gap"] = g.f - g.p
    g["se"] = np.sqrt(g.f * (1 - g.f) / g.n)
    g["t"] = g.gap / g.se.replace(0, np.nan)
    br = ((x.p - x.y) ** 2).mean()
    bs = ((x.y.mean() - x.y) ** 2).mean()
    print(f"--- {hz}d before resolution   n={len(x)}   Brier {br:.4f}  vs base {bs:.4f}  skill {1-br/bs:+.3f}")
    print(g.round(4).to_string())
    lo = g[g.p < 0.5]
    hi = g[g.p >= 0.5]
    if len(lo):
        print(f"  p<0.5  mean gap {lo.gap.mean():+.4f}  ({lo.n.sum()} obs)")
    if len(hi):
        print(f"  p>=0.5 mean gap {hi.gap.mean():+.4f}  ({hi.n.sum()} obs)")
    w = g[g.gap.abs() > COST]
    print(f"  buckets with |gap| > {COST:.0%} round-trip cost: {len(w)} of {len(g)}")
    print()

p = d.pivot_table(index="id", columns="hz", values="p")
p = p.dropna()
y = d.groupby("id").y.first().reindex(p.index)
print("same markets across horizons, n =", len(p))
for hz in sorted(p.columns, reverse=True):
    print(f"  {hz}d Brier {((p[hz]-y)**2).mean():.4f}")
