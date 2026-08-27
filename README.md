# Calibration of Prediction Market Prices

Do Polymarket contracts priced at 20c resolve yes 20% of the time? This measures
calibration on resolved markets at three fixed horizons before settlement, and asks
whether any miscalibration is large enough to survive transaction costs.

## The one idea this repo is built around

A prediction market price is a probability forecast with money behind it. Calibration
is the only test that matters for such a forecast: bucket contracts by quoted price,
then compare the mean quoted price in each bucket against the fraction that actually
resolved yes. A well-calibrated market lies on the diagonal.

The literature on betting markets documents favourite-longshot bias, where longshots
are overbet and therefore overpriced, so realised frequency falls below quoted price
at the cheap end. This sample shows the opposite sign.

The second question is temporal. A contract quoted at 20c three months out and the same
contract quoted at 20c three hours out are different claims, because the information
available is different. Measuring at 30, 7 and 1 days separates the market's
forecasting skill from its convergence to a known outcome.

## Method

**Sample.** All resolved markets from the Gamma API, ordered by volume descending.
Markets are retained only when `outcomePrices` is a clean 1/0 pair, so ambiguous or
unresolved settlements are dropped. 2,098 markets were retained at the metadata stage
and 1,602 had usable price history.

**Horizons.** One price-history request per market at 12-hour fidelity, from which the
30, 7 and 1-day points are extracted. 12 hours is the finest granularity the endpoint
returns for closed markets, so the 1-day figure is accurate to about six hours. Pulling
one history per market rather than one per horizon cuts the request count by two thirds.

**Filters.** Markets whose entire price path stayed above 95c or below 5c are excluded.
These resolve correctly by construction and would inflate any calibration measure
without carrying information about it.

**Labels.** `outcomes`, `outcomePrices` and `clobTokenIds` are indexed by the same
outcome position, so index 0 is internally consistent whatever the outcome is named.
1,750 of 2,098 markets are Yes/No; the remainder are team-vs-team or Over/Under, where
index 0 is simply the first side.

**Cost threshold.** Historical spreads are not recoverable from this endpoint, so
instead of claiming a tradeable edge the analysis reports how many buckets have a
calibration gap wider than an assumed 2% round trip.

## Results

Minimum volume in the retained sample is $4.6m, so the volume floor never bound. This
is the top of the liquidity distribution, not resolved markets in general, which makes
the miscalibration more surprising rather than less.

### Calibration by quoted price, 7 days before resolution

| Quoted | n | mean price | resolved yes | gap | t |
|---|---|---|---|---|---|
| 0-5c | 521 | 0.009 | 0.017 | +0.009 | 1.49 |
| 5-10c | 92 | 0.071 | 0.217 | +0.147 | 3.42 |
| 10-20c | 98 | 0.146 | 0.214 | +0.069 | 1.66 |
| 20-30c | 72 | 0.249 | 0.375 | +0.126 | 2.21 |
| 30-40c | 66 | 0.350 | 0.424 | +0.075 | 1.23 |
| 40-50c | 71 | 0.456 | 0.479 | +0.023 | 0.39 |
| 50-60c | 76 | 0.551 | 0.566 | +0.015 | 0.26 |
| 60-70c | 71 | 0.647 | 0.634 | -0.013 | -0.23 |
| 70-80c | 44 | 0.749 | 0.773 | +0.023 | 0.37 |
| 80-90c | 38 | 0.842 | 0.895 | +0.053 | 1.06 |
| 90-95c | 19 | 0.928 | 0.895 | -0.033 | -0.47 |
| 95-100c | 41 | 0.985 | 1.000 | +0.015 | - |

Discussion. The gap is positive and significant through the 5c to 30c range and
shrinks toward zero above 50c. Mean gap below 50c is +0.075 across buckets and +0.044
observation-weighted; above 50c it is +0.010. Cheap contracts are underpriced, which
is the reverse of favourite-longshot bias. Eight of twelve buckets exceed the assumed
2% round-trip cost. The same pattern holds at 30 days and 1 day, so it is not an
artefact of one horizon.

### Convergence toward settlement

Brier score on the 875 markets present at all three horizons:

| Horizon | Brier |
|---|---|
| 30 days | 0.1193 |
| 7 days | 0.0947 |
| 1 day | 0.0564 |

Discussion. Monotone improvement, and the fall from 30 days to 1 day is a factor of
2.1. Measured against the base rate at each horizon, skill rises from +0.381 to +0.532.
Prices converge to outcomes as information arrives, which is the behaviour an efficient
market should show even where the level is miscalibrated. Efficiency in the temporal
sense and calibration in the cross-sectional sense are separate properties, and this
sample has the first without the second.

## What did not work, and what is still missing

The volume filter was set at $10,000 and never bound, because the Gamma API orders by
volume and pagination stops at the floor. Every retained market is above $4.6m. A
deliberate low-volume sample would be a different and probably more mispriced study.

No spread data. The 2% round-trip assumption is an assumption. Polymarket charges no
maker or taker fee on most markets, so the true cost is spread plus gas, and on
multi-million-dollar markets the spread is likely under 2%. That would make the gap
more tradeable, not less, but it is not measured here.

Sports markets are about 17% of the sample and are a structurally different product
from event markets, with a shorter horizon and a sharper closing line. They have not
been separated out.

12-hour granularity is the binding limit on the 1-day figure. Finer fidelity returns
empty for closed markets, a known limitation of the endpoint.

Not attempted: whether the miscalibration is concentrated in particular categories,
whether it has changed over time as the platform has grown, and whether a simple
buy-all-longshots rule clears costs once spread and slippage are modelled properly.

## Running it

```
pip install requests pandas numpy scipy
python pm_pull.py      # caches every response under pm_cache/, resumable
python pm_calib.py     # calibration tables, Brier scores, cost comparison
```

The pull takes 20 to 60 minutes and caches each market's history individually, so it
can be interrupted and restarted without losing work.

## Data

Gamma API for market metadata and resolution, `https://gamma-api.polymarket.com/markets`,
public and unauthenticated. CLOB API for price history,
`https://clob.polymarket.com/prices-history`, also public. Polymarket settles in USDC
on Polygon.
