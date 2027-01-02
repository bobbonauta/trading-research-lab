# Experiment register

Last updated: 2026-12-28

This is the single canonical experiment register for Trading Research Lab. No other experiments or strategy variants are recorded.

## EXP-001 - Daily long-only SMA crossover

- **State:** CONCLUSA; the historical economic result is INCONCLUSIVE because the final test contains fewer than the frozen low-sample floor.
- **Hypothesis:** daily BTC trends may persist long enough for an SMA(20)/SMA(100) crossover to outperform cash after modeled costs; any effect may be absent or regime-dependent.
- **Rule frozen before observing returns:** enter long when SMA(20) crosses above SMA(100), exit when SMA(20) crosses below SMA(100); calculate the signal on a completed daily close and attempt execution at the next daily open. One cash-only position, no leverage, no short, no extra stop. The first 100 bars are warm-up. Keep indicator history, cash, and position continuous across the full 2018-2025 series. Attempt liquidation at the final close subject to the same order rules; if the terminal sale is rejected, retain and mark the position.
- **Sizing:** initial capital 10,000 USDT simulated; buy the greatest affordable quantity after modeled price impact and commission, rounded down to the frozen BTC quantity increment; leave residual USDT in cash. Assume full fills for accepted orders. Record orders rejected by the frozen quantity/notional rules. No interest on cash.
- **Instrument and period:** BTCUSDT Spot, Binance Vision monthly 1d klines, UTC, 2018-01-01 through 2025-12-31. The prior SPY/Alpaca candidate was superseded before any market return was observed; its history remains below.
- **Data provenance:** 96 monthly ZIPs and official CHECKSUM sidecars downloaded 2026-11-05 to local ignored path E:\EA Tester\data\binance\spot\monthly\klines\BTCUSDT\1d. All ZIP SHA-256 values matched both the Binance sidecars and the local manifest. Frozen dataset identity is each archive hash in download_manifest.json; Binance does not publish a separate immutable dataset version. Total compressed ZIP size is 208,117 bytes. The raw archives, sidecars, manifest, filter snapshot, and results are local and will not be committed.
- **Data quality:** all 2,922 UTC daily sessions are present once from 2018-01-01 through 2025-12-31, with zero missing dates and zero duplicates. All ZIP CRCs passed and each archive contains the expected single CSV. Each row has 12 columns; daily opens are midnight UTC and close timestamps span exactly one UTC day. OHLC values are finite, positive, and internally consistent; volume and trade-count fields are non-negative. Binance's Spot timestamps use milliseconds through 2024 and microseconds from 2025-01-01; this was confirmed in all rows (2,557 ms, 365 us). These checks do not independently compare prices with another feed. Binance provides the data as-is and disclaims accuracy and completeness.
- **Data terms:** Binance Vision Dataset Terms v1.0 dated 2026-08-26 permit personal non-production historical backtesting and non-commercial research. Any publicly redistributed derived result must include Binance Vision attribution and remain under CC BY-NC-SA 4.0. This scope applies only to material derived from this dataset and does not choose a project-wide software license. Raw data remains private/local. No commercial use, live signals, or trading is authorized. References: [Binance Public Data format, timestamps, checksums, and archive updates](https://github.com/binance/binance-public-data/blob/master/README.md), [Binance Vision Dataset Terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md).
- **UTC and kline rules:** Binance Spot API identifies klines by open time and defaults timeZone to UTC; Binance's public data README identifies the archives as sourced from /api/v3/klines. Reference: [Binance Spot API kline documentation](https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md#klinecandlestick-data).
- **Quantity/notional constraints frozen:** public exchangeInfo?symbol=BTCUSDT snapshot saved locally at 2026-11-05T08:29:29.9063864Z; status TRADING. LOT_SIZE: min 0.00001000 BTC, step 0.00001000, max 9,000 BTC. MARKET_LOT_SIZE: min 0, step 0, max 125.26150288 BTC. NOTIONAL: min 5 USDT applies to market orders; max 9,000,000 USDT does not apply to market orders. The model uses min and increment 0.00001 BTC, max 125.26150288 BTC, min notional 5 USDT; min notional uses next-open/terminal reference price as a daily-bar proxy. Because market step is zero, nonzero LOT_SIZE step is used as a conservative increment. These are current observed rules, not historical filter records; historical rule changes were not independently verified. Reference: [Binance Spot symbol filters](https://github.com/binance/binance-spot-api-docs/blob/master/filters.md).
- **Fixed windows:** development 2018-2021 (1,461 days); validation 2022-2023 (730 days); final test 2024-2025 (731 days). No reset or retuning at boundaries. Also report the full 2018-2025 period as context.
- **Costs frozen before the market run:** commission 10 bps per fill, full spread 2 bps (1 bp per side), slippage 3 bps per side. Stress doubles each input to 20 / 4 / 6 bps. These are assumptions, not historical Binance fees or measured execution costs. Base and stress use identical data, rules, capital, and benchmark.
- **Benchmark:** independently computed BTCUSDT buy-and-hold, entered at the first daily open (2018-01-01), held through the continuous period and liquidated at the final close if filters permit. Same 10,000 USDT, cost scenarios, and order constraints. SPY is not a benchmark for this experiment.
- **Metric definitions:** window return is marked equity from the preceding daily close (or initial capital for the first date) to the last daily close. Maximum drawdown uses daily close equity plus the starting value. Exposure is the percentage of daily close observations with BTC held. Completed trades are assigned to the window containing their exit; expectancy and profit factor use net trade P&L. Costs are assigned to the window containing each fill and include price impact plus commission. Profit factor is null if there are no losing trades. Apply the same calculations to the benchmark.
- **Low-sample criterion frozen before the market run:** fewer than 30 completed strategy trades exiting in the 2024-2025 final test means the economic result is **INCONCLUSIVE**. Thirty is an operational low-sample floor, not a power calculation; meeting it alone does not establish a trading edge. Do not change parameters or windows if the count is low. This order defines no profitability promotion threshold.
- **Research count:** one fixed rule and one instrument chosen for public data access before returns were viewed; zero tuned variants and zero prior economic runs.
- **Technical checks:** Python 3.11.5; python -B -m unittest -v test_backtest passed 21/21 synthetic checks. Coverage includes 12-column ingest, both timestamp units, UTC candle boundaries, checksum/ZIP integrity, missing dates, signal/fill timing, fractional sizing, min/max quantity and notional, costs, accounting reconciliation, independent benchmark, reproducibility, and window metrics. The actual loader revalidated all 96 archives and 2,922 rows before the economic run.
### Economic evaluation (one historical backtest; not paper trading)

The economic run used the frozen base costs and one doubled-cost sensitivity. It used the same data, capital, strategy rules, and independent buy-and-hold benchmark in both cases. Results below are historical backtest output, not account activity or paper trading. Percentages are not annualized; monetary values are USDT.

**Strategy by window**

| Cost case | Window | Net return | Max DD | Trades | PF | Expectancy | Win rate | Exposure | Costs |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Base | Development | 371.51% | 60.14% | 6 | 4.49 | 6,191.90 | 50.00% | 52.91% | 331.51 |
| Base | Validation | 34.03% | 23.73% | 3 | 0.81 | -915.72 | 33.33% | 39.86% | 448.64 |
| Base | Final test | 76.37% | 40.52% | 6 | 2.84 | 11,176.02 | 50.00% | 66.21% | 1,498.53 |
| Base | Full period | 1,014.60% | 60.14% | 15 | 2.65 | 6,764.02 | 46.67% | 52.98% | 2,278.69 |
| Doubled | Development | 363.66% | 60.36% | 6 | 4.41 | 6,060.97 | 50.00% | 52.91% | 655.49 |
| Doubled | Validation | 32.72% | 23.95% | 3 | 0.78 | -1,022.21 | 33.33% | 39.86% | 877.93 |
| Doubled | Final test | 73.68% | 41.02% | 6 | 2.76 | 10,596.09 | 50.00% | 66.21% | 2,894.93 |
| Doubled | Full period | 968.76% | 60.36% | 15 | 2.59 | 6,458.38 | 46.67% | 52.98% | 4,428.35 |

**Buy-and-hold benchmark**

| Cost case | Window | Net return | Max DD | Costs (USDT) |
|---|---|---:|---:|---:|
| Base | Development | 236.49% | 81.18% | 13.98 |
| Base | Validation | -8.51% | 66.93% | 0.00 |
| Base | Final test | 107.00% | 32.02% | 89.31 |
| Base | Full period | 537.25% | 81.18% | 103.30 |
| Doubled | Development | 236.02% | 81.18% | 27.94 |
| Doubled | Validation | -8.51% | 66.93% | 0.00 |
| Doubled | Final test | 106.71% | 32.02% | 178.33 |
| Doubled | Full period | 535.46% | 81.18% | 206.26 |

**Interpretation:** the final test has 6 completed trades, below the precommitted floor of 30, so its result is INCONCLUSIVE and neither validates nor rejects the hypothesis. It underperforms buy-and-hold on final-test return in both cases (76.37% vs 107.00%; 73.68% vs 106.71%) and has higher final-test drawdown (40.52% vs 32.02%; 41.02% vs 32.02%). Validation PF is below 1 and expectancy is negative in both scenarios. Full-period returns are descriptive backtest values only; they do not establish a repeatable edge.

**Local reproducibility files:** deterministic engine SHA-256 18D844315C00FBE6B753B389C011DD6ECF48B5F4CF6B60CD0C68C888094B2C7E. Local JSON result data/binance/spot/monthly/klines/BTCUSDT/1d/EXP-001-results.json SHA-256 21F2DDFF57A9CC466BE953D627A342A154B8C2386A3F4D6D1E221CB5DE14223A. Dataset manifest SHA-256 C45929FBC677940F35A2C3E8882C00FECEB4E7B53357B2605BDA8C6061EE06E0. Raw data and JSON remain local and ignored by Git.

**Attribution and license:** these published derived metrics are attributed to Binance Vision and scoped under CC BY-NC-SA 4.0 as required by the dataset terms. This does not choose a license for the whole repository.
- **History:** an earlier EXP-001 draft proposed SPY/Alpaca. The 2026-11-05 review found no authenticated data access, so that candidate was blocked. No SPY data or returns were obtained. BTCUSDT replaced it before strategy returns were examined; SMA20/SMA100 did not change.
- **Limitations:** daily-bar execution with fixed bps impact assumes full fills and cannot measure historical bid/ask, liquidity, latency, partial fills, outages, or past exchange filter rules. There is no independent second-feed comparison. Stress costs are a sensitivity check, not proof of execution robustness. Backtest results do not authorize paper or real trading.
- **Reproduction:** do not rerun except under a new order. The command is python -B backtest.py --dataset-dir data/binance/spot/monthly/klines/BTCUSDT/1d --output data/binance/spot/monthly/klines/BTCUSDT/1d/EXP-001-results.json. The output JSON is local and ignored. Commit only reviewed source and registry documentation; never stage raw ZIPs, sidecars, or local results.
- **Decision:** stop after EXP-001. No paper trading, new strategies, parameter search, account access, or order execution.

## TRL-003 frozen protocol (registered before new economic runs)

- **Frozen on:** 2026-11-05, before running any EXP-002/003/004 market evaluation.
- **Scope:** exactly three hypotheses and nine parameter configurations. Every configuration is evaluated on development only. For each hypothesis, select one configuration by the mechanical rule below and evaluate only that selected configuration on validation. A base/stress cost pair is a sensitivity scenario for the same parameter configuration, not an additional configuration. No genetic, neural, broad, adaptive, or post-validation search.
- **Instrument/data:** BTCUSDT Spot, Binance Vision daily UTC klines already stored under the EXP-001 ignored local dataset path. Load only 2018-01-01 through 2023-12-31 (72 monthly archives). Do not load or inspect 2024-2025 for these experiments. The 2024-2025 period is already observed in EXP-001 and is not a blind final test for this research. No new data is downloaded or published.
- **Windows and isolation:** development 2018-01-01 through 2021-12-31 (1,461 daily bars); validation 2022-01-01 through 2023-12-31 (730 daily bars). Each window is a separate simulation with 10,000 USDT starting cash, no position carried across its boundary, and terminal close liquidation subject to the same quantity rules. Validation indicators may use only the preceding 2018-2021 bars as causal warm-up; no pre-validation position or equity is carried. Signals are formed at a completed daily close and execute at the next daily open. Full-bar OHLC data are not available to a policy beyond the signal date.
- **Sizing/risk shared by all candidates:** one long-only BTC position at a time; use available cash, no shorting, leverage, pyramiding, or interest; use the existing quantity step, maximum quantity and minimum-notional snapshot from EXP-001. The snapshot records current observed rules only, not historical filter history. Candidate-specific exits below are evaluated at the daily close and execute at the next open. A terminal position is liquidated at the window's final close if accepted. Full fills are assumed for accepted orders, as in EXP-001.
- **Costs/benchmark:** preserve EXP-001 assumptions: base commission 10 bps per fill, full spread 2 bps and slippage 3 bps per side; stress doubles each input to 20/4/6 bps. These are modeled assumptions, not historical paid fees or measured execution. Compare each window with independent BTCUSDT buy-and-hold started at that window's first daily open, using the same starting capital, cost scenario and quantity rules.
- **Metrics:** use existing engine definitions for net return (not annualized), maximum daily-close drawdown, completed trades assigned by exit date, net-trade profit factor and expectancy, win rate, daily-close exposure, and costs assigned by fill date. Report rejected orders, ending position and final equity as diagnostics. Run and record all three metrics sets for every development configuration (base and doubled costs) and for each selected validation configuration (base and doubled costs); also report corresponding buy-and-hold metrics.
- **Fitting and deterministic selection:** run every prelisted configuration on development. Select one per hypothesis by highest development net return under base costs; break exact ties by lower development maximum drawdown, then lexicographically lower configuration ID. The doubled-cost development result is reported but does not influence selection. Do not add or alter configurations after seeing any result. Record every attempted configuration, including negative and zero-trade results.
- **Predeclared validation gates:** a selected configuration is a **preliminary candidate** only if it has at least 30 completed trades in each validation cost scenario; base-cost validation profit factor > 1; positive base-cost validation net return; positive doubled-cost validation net return; and validation maximum drawdown below the corresponding buy-and-hold drawdown in both cost scenarios. The 30-trade floor is an operational minimum, not a power calculation. Fewer than 30 validation trades means **INCONCLUSIVE**. With at least 30 trades, failure of any other gate means **SCARTATA**. Passing all gates means **CANDIDATA preliminare only**, not evidence of future edge and not authorization for forward testing or paper trading. No criterion may be changed after results are observed.

### EXP-002 - Daily Donchian channel trend breakout

- **Hypothesis:** BTC directional flows may persist after a close breaks a prior multi-day price ceiling; a trailing channel exit may retain prolonged advances while limiting exposure to reversals.
- **Entry:** while flat, at close t enter if close[t] is strictly greater than the maximum high of the immediately preceding entry-lookback completed bars. Exclude bar t from the channel.
- **Exit/risk:** while long, at close t exit if close[t] is strictly below the minimum low of the immediately preceding exit-lookback completed bars. Exclude bar t from the channel. This trailing channel is the strategy exit; shared cash-only/no-leverage/no-pyramiding limits apply. No separate intraday stop or target.
- **Frozen configurations (entry bars / exit bars):** D20_10 = 20/10; D55_20 = 55/20; D100_40 = 100/40. Exactly three.
- **Expected failure:** choppy ranges can create repeated false breakouts and transaction costs; long bear markets can keep the strategy out or cause losses before the trailing exit.
- **Benchmark/exclusion:** window-specific BTCUSDT buy-and-hold. Apply the shared validation gates without exceptions.

### EXP-003 - Daily short-horizon RSI mean reversion

- **Hypothesis:** sharp short-term BTC selling may be temporarily overextended and partly reverse as liquidity/positioning normalizes; persistent downtrends are the central alternative explanation.
- **Indicator:** simple RSI over the most recent N close-to-close changes, using arithmetic mean gains and absolute losses; RSI is 50 when both means are zero and 100 when losses are zero but gains are positive. Only bars available through the signal close are used.
- **Entry:** while flat, at close t enter when RSI(N) is less than or equal to the configured oversold threshold.
- **Exit/risk:** while long, at close t exit when RSI(N) is greater than or equal to 50, or when the configured maximum number of daily bars since the entry fill has elapsed, whichever occurs first. Exits execute at the next open. Shared cash-only/no-leverage/no-pyramiding limits apply; there is no intraday protective stop, so overnight gap risk remains.
- **Frozen configurations (RSI period / entry threshold / exit threshold / maximum held bars):** R2_05 = 2/5/50/10; R2_10 = 2/10/50/10; R3_10 = 3/10/50/10. Exactly three.
- **Expected failure:** prolonged downtrends can keep RSI oversold, trigger repeated entries, or leave a position open until the time exit; rebound can occur before the next-open fill or fail to cover costs.
- **Benchmark/exclusion:** window-specific BTCUSDT buy-and-hold. Apply the shared validation gates without exceptions.

### EXP-004 - Daily positive volatility-shock continuation

- **Hypothesis:** an unusually large positive BTC daily move relative to recently realized range may reflect persistent information or order-flow rather than an immediate reversal; fixed holding periods test whether any continuation survives costs.
- **Volatility reference:** at close t, calculate arithmetic mean true range over the 14 completed bars before t; true range for each such bar uses its high, low and the preceding close. Normalize this mean by close[t-1]. Compare with the positive close-to-close return from t-1 to t. No current-bar high/low is included in the volatility reference.
- **Entry:** while flat, at close t enter if close[t]/close[t-1]-1 is greater than or equal to k times the prior 14-bar mean true range divided by close[t-1].
- **Exit/risk:** while long, exit at close t after the configured number of completed daily bars since the entry fill; execute at the next open. Shared cash-only/no-leverage/no-pyramiding limits apply. There is no intraday protective stop; gap risk remains.
- **Frozen configurations (shock multiple k / maximum held bars):** V1_3 = 1.0/3; V1_5 = 1.5/5; V2_10 = 2.0/10. Exactly three.
- **Expected failure:** positive shocks can be short-lived, driven by news that reverses, or concentrated in a few observations; sparse signals can leave too few validation trades, and next-open execution can surrender the measured close-to-close impulse.
- **Benchmark/exclusion:** window-specific BTCUSDT buy-and-hold. Apply the shared validation gates without exceptions.

**Implementation constraint frozen:** make only the minimal extension to the existing deterministic execution/accounting engine so a causal signal policy can emit BUY/SELL decisions. Keep fills, order timing, sizing, costs, constraints, metrics and buy-and-hold centralized; do not add another engine, registry, dependency or data source. Add synthetic checks for all policy rules, next-open execution, position/time-stop behavior, and the history cutoff before any economic evaluation.

## TRL-003 results (single bounded historical research cycle)

- **Execution:** 2026-11-05, after the frozen protocol above and 28/28 synthetic checks passed. Exactly nine parameter configurations were evaluated on development (18 base/stress runs); exactly one selected configuration per hypothesis was evaluated on validation (6 base/stress runs). Four window-matched buy-and-hold benchmark runs were calculated. No parameter was changed after validation was observed.
- **Initial project state:** branch `main`, starting HEAD `7b60a6ac08300be8a77b5773f7924f37e354a4db`; working tree was clean. The run used the existing Python 3.11.5 environment and the existing BTCUSDT Binance Vision dataset, without new downloads or dependencies.
- **Data used:** only the requested 72 monthly archives and 2,191 daily bars from 2018-01-01 through 2023-12-31. The existing loader rechecked every selected archive SHA-256 against the official sidecar and local manifest and validated ZIP/CSV, OHLC and daily calendar. Manifest SHA-256: `C45929FBC677940F35A2C3E8882C00FECEB4E7B53357B2605BDA8C6061EE06E0`. Files for 2024-2025 were not opened by this run and were not used for fitting, selection or promotion.
- **Capital/execution:** 10,000 USDT independently at each window start; current observed quantity constraints inherited from EXP-001; long-only, one cash-funded position, no leverage; signal at completed close, next-open execution; terminal close liquidation when accepted. No rejected orders or residual positions occurred in any recorded strategy run.
- **Interpretation note:** 2022-2023 validation is historical and is not a fully blind laboratory-wide holdout: EXP-001 had already published SMA results for that period. The new strategy rules and nine parameter configurations were frozen before their TRL-003 runs, but this validation cannot be described as an independent prospective test. 2024-2025 was not loaded or used.
- **Selection:** EXP-002 selected D20_10 (development base return +861.61%); EXP-003 selected R2_05 (-33.69%, the highest of its three development results, though all were negative); EXP-004 selected V2_10 (+103.25%). The pre-registered ranking and validation gates were applied unchanged.

### Development results: all nine configurations

Percentages are not annualized; P&L expectancy and costs are USDT. PF is net profit factor.
| Experiment | Config | Cost case | Net return % | Max DD % | Trades | PF | Expectancy USDT | Win % | Exposure % | Costs USDT |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| EXP-002 | D20_10 | base | 861.61 | 37.66 | 15 | 2.83 | 5744.06 | 60.00 | 45.52 | 1723.07 |
| EXP-002 | D20_10 | stress_double_all_costs | 822.06 | 38.09 | 15 | 2.78 | 5480.39 | 60.00 | 45.52 | 3341.62 |
| EXP-002 | D55_20 | base | 514.95 | 38.80 | 7 | 12.52 | 7356.36 | 57.14 | 42.64 | 617.94 |
| EXP-002 | D55_20 | stress_double_all_costs | 503.01 | 39.14 | 7 | 11.76 | 7185.85 | 57.14 | 42.64 | 1219.57 |
| EXP-002 | D100_40 | base | 362.68 | 53.13 | 5 | 3.04 | 7253.65 | 40.00 | 42.64 | 471.93 |
| EXP-002 | D100_40 | stress_double_all_costs | 356.25 | 53.39 | 5 | 2.99 | 7125.03 | 40.00 | 42.64 | 935.62 |
| EXP-003 | R2_05 | base | -33.69 | 75.61 | 162 | 0.82 | -20.80 | 63.58 | 31.07 | 2316.78 |
| EXP-003 | R2_05 | stress_double_all_costs | -57.87 | 78.10 | 162 | 0.66 | -35.72 | 58.64 | 31.07 | 3718.71 |
| EXP-003 | R2_10 | base | -45.23 | 79.73 | 171 | 0.74 | -26.45 | 62.57 | 32.38 | 1916.74 |
| EXP-003 | R2_10 | stress_double_all_costs | -66.07 | 82.20 | 171 | 0.58 | -38.64 | 57.89 | 32.38 | 3029.54 |
| EXP-003 | R3_10 | base | -49.54 | 69.34 | 95 | 0.71 | -52.15 | 64.21 | 24.71 | 1327.74 |
| EXP-003 | R3_10 | stress_double_all_costs | -61.33 | 73.97 | 95 | 0.62 | -64.56 | 62.11 | 24.71 | 2354.13 |
| EXP-004 | V1_3 | base | 27.45 | 31.46 | 84 | 1.14 | 32.68 | 50.00 | 17.25 | 3028.09 |
| EXP-004 | V1_3 | stress_double_all_costs | 0.74 | 34.92 | 84 | 1.00 | 0.88 | 46.43 | 17.25 | 5368.04 |
| EXP-004 | V1_5 | base | 90.35 | 20.26 | 31 | 2.05 | 291.44 | 54.84 | 10.61 | 1097.79 |
| EXP-004 | V1_5 | stress_double_all_costs | 74.52 | 21.71 | 31 | 1.86 | 240.39 | 51.61 | 10.61 | 2091.80 |
| EXP-004 | V2_10 | base | 103.25 | 21.74 | 15 | 4.63 | 688.33 | 80.00 | 10.27 | 545.48 |
| EXP-004 | V2_10 | stress_double_all_costs | 94.89 | 21.96 | 15 | 4.27 | 632.60 | 73.33 | 10.27 | 1066.47 |

### Selected validation results

| Experiment | Selected config | Cost case | Net return % | Max DD % | Trades | PF | Expectancy USDT | Win % | Exposure % | Costs USDT |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| EXP-002 | D20_10 | base | -0.78 | 39.19 | 11 | 0.98 | -7.09 | 36.36 | 42.74 | 245.86 |
| EXP-002 | D20_10 | stress_double_all_costs | -3.79 | 39.96 | 11 | 0.92 | -34.46 | 36.36 | 42.74 | 484.36 |
| EXP-003 | R2_05 | base | -61.50 | 69.69 | 92 | 0.42 | -66.85 | 58.70 | 36.85 | 1109.98 |
| EXP-003 | R2_05 | stress_double_all_costs | -70.24 | 74.09 | 92 | 0.34 | -76.35 | 46.74 | 36.85 | 1996.09 |
| EXP-004 | V2_10 | base | 30.17 | 19.56 | 7 | 2.00 | 431.07 | 42.86 | 9.59 | 201.63 |
| EXP-004 | V2_10 | stress_double_all_costs | 27.65 | 19.79 | 7 | 1.89 | 394.98 | 42.86 | 9.59 | 399.11 |

### Buy-and-hold benchmark

| Window | Cost case | Net return % | Max DD % | Trades | PF | Expectancy USDT | Win % | Exposure % | Costs USDT |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| development | base | 236.02 | 81.18 | 1 | — | 23602.13 | 100.00 | 99.93 | 61.08 |
| development | stress_double_all_costs | 235.08 | 81.18 | 1 | — | 23508.09 | 100.00 | 99.93 | 121.97 |
| validation | base | -8.77 | 66.93 | 1 | 0.00 | -876.61 | 0.00 | 99.86 | 26.77 |
| validation | stress_double_all_costs | -9.02 | 66.93 | 1 | 0.00 | -902.13 | 0.00 | 99.86 | 53.47 |

### Frozen validation gates and classifications

| Experiment | Selected | Trades base/stress | Base PF | Return base/stress % | Max DD base/stress % | Benchmark DD base/stress % | Classification |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| EXP-002 | D20_10 | 11/11 | 0.98 | -0.78/-3.79 | 39.19/39.96 | 66.93/66.93 | INCONCLUSIVE |
| EXP-003 | R2_05 | 92/92 | 0.42 | -61.50/-70.24 | 69.69/74.09 | 66.93/66.93 | SCARTATA |
| EXP-004 | V2_10 | 7/7 | 2.00 | 30.17/27.65 | 19.56/19.79 | 66.93/66.93 | INCONCLUSIVE |

- **EXP-002 — INCONCLUSIVE:** 11 validation trades in both cost cases, below the 30-trade floor. The selected configuration also had PF 0.98 and negative returns (-0.78% base; -3.79% doubled costs). Its drawdown was lower than buy-and-hold, but this does not offset the failed sample and return gates.
- **EXP-003 — SCARTATA:** 92 validation trades meet the operational count floor, but PF 0.42, returns -61.50%/-70.24%, and drawdowns 69.69%/74.09% all fail the corresponding pre-registered conditions. This is evidence against this frozen RSI specification in the tested windows, not a universal rejection of mean reversion.
- **EXP-004 — INCONCLUSIVE:** 7 validation trades, below the 30-trade floor. The selected result was positive in both cost cases (30.17%/27.65%), PF 2.00/1.89, and drawdown 19.56%/19.79% below the 66.93% buy-and-hold drawdown. These descriptive results do not meet the sample gate and do not establish an edge.
- **Diagnostics:** all 24 strategy executions had zero rejected orders and ended flat. Costs, fill counts, exposure and final equity are retained in the ignored local result JSON. The daily-bar fill model still assumes full fills and uses fixed cost estimates; the current quantity-filter snapshot is not a history of past exchange rules.
- **Attribution/licensing:** these derived metrics originate from Binance Vision and are attributed under the dataset terms already cited in EXP-001; they remain within CC BY-NC-SA 4.0 scope. No raw market files or result JSON are published. No project-wide software license is selected by this update.
- **Local reproducibility:** run `python -B backtest.py --experiment TRL-003 --dataset-dir data/binance/spot/monthly/klines/BTCUSDT/1d --output data/binance/spot/monthly/klines/BTCUSDT/1d/TRL-003-results.json`. Result JSON SHA-256: `7DF1C4FDB9FFE55B5BD7EC0E732D5F9E91412164F7A31CA3F0AD924028D9EC14`. Engine SHA-256 used in the run: `F4EDB391CEE87B9002937F6FAA90A0CA61E7A1C029F524CF13F137C7A7E1756C`. Raw data and output JSON are ignored by Git.
- **Decision/STOP:** EXP-003 is SCARTATA; EXP-002 and EXP-004 are INCONCLUSIVE; no strategy qualifies as a preliminary candidate. No final test was opened, no paper/forward trading or account activity was started, and no further variants or experiments are authorized by this order.

## TRL-004 frozen protocol (recorded before ETH data/results)

- **Initial state:** 2026-11-05; canonical workspace `E:\EA Tester`; branch `main`; clean starting HEAD `c69941bea61475c950c782f85708452c921573de`. Prior experiment sections and results are historical records and will not be edited. This section is an append-only second-instrument check.
- **Question:** do the already-selected BTCUSDT configurations D20_10 (EXP-002) and V2_10 (EXP-004) show similar economic behavior on ETHUSDT, without any retuning? EXP-003 is excluded because it was SCARTATA in TRL-003. No new strategy or parameter choice is permitted.
- **Fixed rules:** use the existing `make_exp_strategy_policy` implementations directly: EXP-002 entry close strictly above the prior 20 completed highs, exit close strictly below the prior 10 completed lows; EXP-004 positive close-to-close shock at least 2.0 times mean true range over the prior 14 completed bars, exit after 10 completed held bars. Current bar is excluded from channel/ATR reference as already implemented. Signal at completed UTC close; execute next UTC open. Long-only, one cash-funded position, no leverage, no position carry across windows, terminal close liquidation when accepted.
- **Market/data:** Binance Vision Spot ETHUSDT 1d UTC, exact requested coverage 2018-01-01 through 2025-12-31. Download only the 96 monthly klines archives and their official SHA-256 sidecars into the existing canonical `data/binance/spot/monthly/klines/ETHUSDT/1d` location. Save one symbol-specific manifest and one current public `exchangeInfo` filter snapshot in that same ignored directory. Do not publish raw data. Stop before economic evaluation if any required month/checksum is absent or any critical timestamp, calendar, checksum, ZIP, or OHLC validation fails. Current exchange filters are only a present-day simulation constraint; historical changes are unknown.
- **Windows:** separate simulations for 2018-01-01–2021-12-31 (1,461 sessions), 2022-01-01–2023-12-31 (730), and 2024-01-01–2025-12-31 (731). Each starts with 10,000 USDT and flat cash. Causal warm-up may use only preceding bars from this ETH dataset; no position or equity carries. Run every strategy, window, and cost case in one invocation so results from an early window cannot drive a later choice. Do not produce a combined aggregate return; independent window resets do not define one coherently compounded portfolio under this protocol.
- **Costs and benchmark:** same as TRL-003: base commission 10 bps per fill, full spread 2 bps and slippage 3 bps per side; doubled stress 20/4/6 bps. Model ETHUSDT quantity/notional constraints from its saved current exchangeInfo snapshot using the existing constraint logic. Benchmark each window with independently started ETHUSDT buy-and-hold, same capital, costs, and constraints. Report strategy-minus-benchmark return in percentage points for every window/cost case.
- **Required economic outputs:** for both strategies, each of the three windows, and both cost cases, record net return (not annualized), profit factor, maximum daily-close drawdown, completed trades, expectancy, win rate, close-based exposure, costs, final equity, fills/rejections/terminal position, benchmark return/drawdown/costs, and return difference versus benchmark. Retain local trade-level records. Trade percentiles use linear interpolation over sorted net P&L values at position (n-1)*p; report null percentiles when there are no trades. Summarize the trade distribution with count of winners/losers, median, 5th/95th percentiles, best/worst net trade, and top-one/top-three winner shares of the sum of positive trade P&L; null where no trades/winners. These concentration measures are descriptive, not inferential.
- **Predeclared interpretation, per period:** fewer than 30 completed trades in either cost case is **INCONCLUSIVE** for that strategy-period. At 30 or more in both cases, any non-positive net return or PF <= 1 in either case means the configuration does not pass the economic check for that period. Preliminary favorable historical evidence requires at least 30 in both cases, positive return and PF > 1 in both cases, and maximum drawdown below the corresponding buy-and-hold drawdown in both cases. This is not a promotion criterion or evidence of future profitability.
- **Cross-instrument comparison:** compare only the same frozen configuration and matching 2018-2021 and 2022-2023 windows against the already-recorded BTC TRL-003 results; do not rerun BTC. BTC EXP-002/EXP-004 results for 2024-2025 do not exist under the frozen research, so make no same-strategy BTC comparison for that period. BTC and ETH returns are not independent because the markets are correlated and share the venue/data source.
- **Implementation and verification:** adapt only the existing loader, symbol-specific filenames/filter validation, and existing run path. Keep the same engine, costs, accounting, metrics and benchmark; add only necessary ETH-focused synthetic tests. Run the existing complete suite before any ETH economic evaluation. No new dependencies, second engine, registry, service, branch, or data source.
- **Source/license:** Binance Public Data Spot monthly klines and official `.CHECKSUM` sidecars; Binance Vision Dataset Terms v1.0 (2026-08-26) permit personal non-production historical backtesting for non-commercial research and require attribution plus CC BY-NC-SA 4.0 for redistributed derivatives. Raw ETH data and trade-level results remain local/ignored. Sources: [Binance Public Data format and timestamp notes](https://github.com/binance/binance-public-data/blob/master/README.md), [Binance Vision Dataset Terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md), [Binance Spot filters](https://github.com/binance/binance-spot-api-docs/blob/master/filters.md).


## TRL-004 results (single frozen ETHUSDT evaluation)

- **Esecuzione:** 2026-11-05, dopo 30/30 test sintetici/regressione e ricaricamento QC del dataset. Un solo avvio ha calcolato 12 esecuzioni strategia (2 configurazioni x 3 finestre x 2 costi) e 6 benchmark (3 finestre x 2 costi). I parametri non sono stati cambiati dopo aver visto i risultati. Nessun backtest BTC è stato ripetuto.
- **Dati e provenienza:** Binance Vision Spot ETHUSDT 1d UTC, 96 archivi mensili, 2.922 barre dal 2018-01-01 al 2025-12-31; 2.557 righe con timestamp in millisecondi e 365 in microsecondi. Manifest SHA-256: `3b8dafafd7c1f2f7a30fbc25be4802d3bfdf2d3008cb7f38cf577b42e994ffbb`. Snapshot pubblico exchangeInfo, acquisito `2026-11-05T12:52:31.983861Z`, SHA-256: `3caa914a54d00752143074dff767a59c72a21c55b87a27ba7794ab194bc6fd69`. Filtri applicati: quantità min/step 0.0001 ETH, max 3296.98395916 ETH, notional minimo 5 USDT.
- **Protocollo eseguito:** D20_10 (EXP-002) e V2_10 (EXP-004), regole congelate sopra; finestre indipendenti da 10.000 USDT, warm-up solo storico e nessun capitale/posizione trasferiti. Commissioni/spread totale/slippage per lato: 10/2/3 bps base e 20/4/6 bps stress. Ogni benchmark compra ETH alla prima apertura e liquida alla chiusura finale con gli stessi costi e vincoli. Rendimento non annualizzato; drawdown su equity a chiusura giornaliera. Nessun rendimento aggregato è calcolato tra finestre con capitale resettato.

### Metriche strategia e benchmark

| Strategia/config. | Finestra | Caso costi | Esito | Rendimento % | B&H % | Delta pp | PF | Max DD % (B&H %) | Trade | Expectancy USDT | Win % | Esposizione % | Costi USDT | Equity finale USDT |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EXP-002 D20_10 | 2018-2021 sviluppo BTC | base | INCONCLUSIVE | 1275.95 | 400.12 | 875.83 | 23.56 | 58.54 (93.97) | 17 | 7505.61 | 64.71 | 43.26 | 1355.24 | 137595.33 |
| EXP-002 D20_10 | 2018-2021 sviluppo BTC | stress x2 | INCONCLUSIVE | 1211.99 | 398.72 | 813.27 | 22.06 | 59.57 (93.97) | 17 | 7129.38 | 52.94 | 43.26 | 2611.51 | 131199.44 |
| EXP-002 D20_10 | 2022-2023 validazione BTC | base | INCONCLUSIVE | -5.91 | -38.10 | 32.19 | 0.91 | 47.69 (74.00) | 11 | -53.71 | 36.36 | 33.56 | 275.40 | 9409.23 |
| EXP-002 D20_10 | 2022-2023 validazione BTC | stress x2 | INCONCLUSIVE | -8.76 | -38.27 | 29.51 | 0.87 | 48.92 (74.00) | 11 | -79.65 | 36.36 | 33.56 | 542.75 | 9123.85 |
| EXP-002 D20_10 | 2024-2025 estensione | base | INCONCLUSIVE | -29.10 | 29.86 | -58.97 | 0.68 | 47.97 (63.75) | 13 | -223.87 | 46.15 | 33.65 | 319.13 | 7089.63 |
| EXP-002 D20_10 | 2024-2025 estensione | stress x2 | INCONCLUSIVE | -31.64 | 29.50 | -61.14 | 0.65 | 49.62 (63.75) | 13 | -243.37 | 38.46 | 33.65 | 626.94 | 6836.21 |
| EXP-004 V2_10 | 2018-2021 sviluppo BTC | base | INCONCLUSIVE | 63.44 | 400.12 | -336.68 | 2.40 | 25.51 (93.97) | 13 | 487.99 | 53.85 | 8.90 | 447.76 | 16343.84 |
| EXP-004 V2_10 | 2018-2021 sviluppo BTC | stress x2 | INCONCLUSIVE | 57.60 | 398.72 | -341.13 | 2.25 | 25.72 (93.97) | 13 | 443.05 | 53.85 | 8.90 | 877.52 | 15759.66 |
| EXP-004 V2_10 | 2022-2023 validazione BTC | base | INCONCLUSIVE | 10.57 | -38.10 | 48.67 | 1.77 | 17.35 (74.00) | 6 | 176.16 | 66.67 | 8.22 | 193.35 | 11056.95 |
| EXP-004 V2_10 | 2022-2023 validazione BTC | stress x2 | INCONCLUSIVE | 8.73 | -38.27 | 47.00 | 1.60 | 18.04 (74.00) | 6 | 145.46 | 50.00 | 8.22 | 383.43 | 10872.74 |
| EXP-004 V2_10 | 2024-2025 estensione | base | INCONCLUSIVE | 25.06 | 29.86 | -4.80 | 2.25 | 17.12 (63.75) | 6 | 417.69 | 66.67 | 8.21 | 192.52 | 12506.17 |
| EXP-004 V2_10 | 2024-2025 estensione | stress x2 | INCONCLUSIVE | 22.98 | 29.50 | -6.52 | 2.13 | 17.47 (63.75) | 6 | 382.96 | 66.67 | 8.21 | 381.60 | 12297.79 |

| Benchmark ETH buy-and-hold | Finestra | Caso costi | Rendimento % | Max DD % | Costi USDT | Equity finale USDT |
|---|---|---|---:|---:|---:|---:|
| ETHUSDT | 2018-2021 sviluppo BTC | base | 400.12 | 93.97 | 84.08 | 50012.29 |
| ETHUSDT | 2018-2021 sviluppo BTC | stress x2 | 398.72 | 93.97 | 167.89 | 49872.26 |
| ETHUSDT | 2022-2023 validazione BTC | base | -38.10 | 74.00 | 22.66 | 6189.87 |
| ETHUSDT | 2022-2023 validazione BTC | stress x2 | -38.27 | 74.00 | 45.26 | 6172.57 |
| ETHUSDT | 2024-2025 estensione | base | 29.86 | 63.75 | 32.19 | 12986.39 |
| ETHUSDT | 2024-2025 estensione | stress x2 | 29.50 | 63.75 | 64.28 | 12950.09 |

### Distribuzione trade e concentrazione

| Strategia/config. | Finestra | Caso costi | Vinti/persi/zero | Mediana USDT | P05 USDT | P95 USDT | Migliore/peggiore USDT | Quota top-1/top-3 vincitori % |
|---|---|---|---:|---:|---:|---:|---:|---:|
| EXP-002 D20_10 | 2018-2021 sviluppo BTC | base | 11/6/0 | 781.00 | -1436.37 | 42395.96 | 47666.42/-1467.28 | 35.77/82.53 |
| EXP-002 D20_10 | 2018-2021 sviluppo BTC | stress x2 | 9/8/0 | 750.85 | -1451.90 | 40536.98 | 45795.58/-1489.15 | 36.07/82.74 |
| EXP-002 D20_10 | 2022-2023 validazione BTC | base | 4/7/0 | -695.19 | -1480.77 | 1930.39 | 2108.92/-1946.36 | 35.86/87.32 |
| EXP-002 D20_10 | 2022-2023 validazione BTC | stress x2 | 4/7/0 | -701.76 | -1493.10 | 1870.28 | 2025.12/-1961.53 | 35.65/87.55 |
| EXP-002 D20_10 | 2024-2025 estensione | base | 6/7/0 | -564.22 | -1928.11 | 1784.51 | 1994.82/-1991.91 | 32.68/80.23 |
| EXP-002 D20_10 | 2024-2025 estensione | stress x2 | 5/8/0 | -580.15 | -1912.43 | 1733.55 | 1918.50/-2004.67 | 32.76/81.00 |
| EXP-004 V2_10 | 2018-2021 sviluppo BTC | base | 7/6/0 | 31.26 | -1854.92 | 3356.74 | 4884.01/-2853.67 | 44.89/84.00 |
| EXP-004 V2_10 | 2018-2021 sviluppo BTC | stress x2 | 7/6/0 | 1.67 | -1849.66 | 3223.58 | 4720.42/-2803.56 | 45.47/85.04 |
| EXP-004 V2_10 | 2022-2023 validazione BTC | base | 4/2/0 | 105.34 | -713.20 | 1227.66 | 1344.52/-738.74 | 55.28/99.45 |
| EXP-004 V2_10 | 2022-2023 validazione BTC | stress x2 | 3/3/0 | 71.03 | -737.89 | 1191.68 | 1306.68/-764.44 | 56.42/100.00 |
| EXP-004 V2_10 | 2024-2025 estensione | base | 4/2/0 | 653.18 | -1269.97 | 1601.51 | 1602.63/-1539.47 | 35.56/95.13 |
| EXP-004 V2_10 | 2024-2025 estensione | stress x2 | 4/2/0 | 621.15 | -1286.47 | 1551.41 | 1554.71/-1552.57 | 35.84/95.66 |

Percentili calcolati con interpolazione lineare sui P&L netti per trade ordinati, in posizione `(n-1)*p`; `—` indica metrica non definita. Le quote top-1/top-3 sono percentuali del P&L positivo complessivo e sono descrittive, non inferenziali.

### Confronto con le metriche BTC già registrate in TRL-003

| Esperimento/config. | Finestra | BTC rendimento base/stress % | ETH rendimento base/stress % | BTC PF base/stress | ETH PF base/stress | BTC DD base/stress % | ETH DD base/stress % | Trade BTC / ETH base-stress |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| EXP-002 D20_10 | 2018-2021 | 861.61/822.06 | 1275.95/1211.99 | 2.83/2.78 | 23.56/22.06 | 37.66/38.09 | 58.54/59.57 | 15/15; 17/17 |
| EXP-002 D20_10 | 2022-2023 | -0.78/-3.79 | -5.91/-8.76 | 0.98/0.92 | 0.91/0.87 | 39.19/39.96 | 47.69/48.92 | 11/11; 11/11 |
| EXP-004 V2_10 | 2018-2021 | 103.25/94.89 | 63.44/57.60 | 4.63/4.27 | 2.40/2.25 | 21.74/21.96 | 25.51/25.72 | 15/15; 13/13 |
| EXP-004 V2_10 | 2022-2023 | 30.17/27.65 | 10.57/8.73 | 2.00/1.89 | 1.77/1.60 | 19.56/19.79 | 17.35/18.04 | 7/7; 6/6 |

Non esistono risultati BTC D20_10/V2_10 2024-2025 nella ricerca congelata; nessun confronto o rerun BTC è stato effettuato per tale finestra. BTC ed ETH sono mercati correlati e condividono venue/fonte, quindi ETH è una verifica su un secondo strumento ma non un campione di mercato indipendente.

### Decisione, limiti e riproducibilità

- Tutte le sei combinazioni strategia-finestra sono **INCONCLUSIVE** secondo la soglia predefinita: 17/11/13 trade per D20_10 e 13/6/6 per V2_10, sempre sotto 30 in entrambe le ipotesi di costo. Nessuna configurazione è promossa o candidata al paper trading.
- EXP-002 perde in entrambe le ipotesi di costo nel 2022-2023 e nel 2024-2025; nel 2024-2025 sottoperforma ETH buy-and-hold di 58.97/61.14 punti percentuali. Il risultato molto alto 2018-2021 non supera il gate campionario e il top-3 trade rappresenta 82.53/82.74% del P&L positivo.
- EXP-004 è positiva in tutte le finestre ETH, ma nel 2018-2021 è molto sotto buy-and-hold (-336.68/-341.13 pp), nel 2022-2023 è sopra il benchmark in un periodo ribassista (+48.67/+47.00 pp), e nel 2024-2025 resta sotto il benchmark (-4.80/-6.52 pp). I campioni sono 13/6/6 trade e il top-3 assorbe 84.00-100.00% del P&L positivo a seconda di finestra/costi: evidenza insufficiente.
- Tutte le 12 simulazioni strategiche hanno zero ordini rifiutati e terminano flat; i record completi trade-level sono nel JSON locale. Il motore usa costi stimati, riempimenti completi e il filtro quantità/notional osservato soltanto il 2026-11-05; non ricostruisce spread, slippage, filtri o liquidità storici. Nessun paper trading, replay prospettico, collegamento a conti o ordine è stato avviato.
- Dati grezzi e JSON con record trade restano locali e ignorati da Git. I risultati derivati pubblicati sono attribuiti a Binance Vision e restano soggetti ai termini CC BY-NC-SA 4.0 indicati in TRL-004 frozen protocol; nessuna licenza software generale è scelta. Fonti: [Binance Public Data README](https://github.com/binance/binance-public-data/blob/master/README.md), [Binance Vision Dataset Terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md).
- **File e hash:** JSON locale `data/binance/spot/monthly/klines/ETHUSDT/1d/TRL-004-results.json`; SHA-256 `DF5D51A9890BABEC9A627E3E8667399F58DC7A171CAC39E1DB0BA2BDBEBD62B6`. Motore registrato dalla run: SHA-256 `FD3CBFEF3E03BD02158395303CCC4A8960EEF795B87DF78B9E745A048565A644`. Riproducibilità: `python -B backtest.py --experiment TRL-004 --dataset-dir data/binance/spot/monthly/klines/ETHUSDT/1d --output data/binance/spot/monthly/klines/ETHUSDT/1d/TRL-004-results.json`.
- **Decisione/STOP:** ciclo TRL-004 completato tecnicamente; risultati economici ETH tutti inconcludenti per numerosità, nessuna promozione. Nessun TRL-005 o paper trading è autorizzato da questo ordine.


## TRL-004 result diagnostics supplement

- **Strategy fills by window (base/stress):** EXP-002 D20_10 = 34/34 (2018-2021), 22/22 (2022-2023), 26/26 (2024-2025); EXP-004 V2_10 = 26/26, 12/12, 12/12 in the same window order. All 12 strategy cases had zero rejected orders and ended with zero open quantity.
- **Benchmark fills:** ETH buy-and-hold had 2 fills in each of the 6 window/cost cases, zero rejected orders, and zero terminal open quantity. These diagnostics are also retained in the ignored local result JSON referenced above.


## TRL-005 frozen protocol (recorded before H4 economic evaluation)

- **Starting state:** 2026-11-05; canonical workspace `E:\EA Tester`; branch `main`; starting HEAD `6f7bc87fd65595e54b94b0bbbb16a168404cc21a`; working tree verified clean. TRL-001–TRL-004 are closed and will not be rerun or rewritten. No EXP-005/EXP-006 IDs were present in the register before this protocol.
- **Research question:** test two distinct H4 mechanisms on BTCUSDT Spot: (1) continuation after volatility contraction with an expanding, volume-confirmed breakout; (2) short-horizon reversal after an unusually large, high-quote-volume negative shock. This is not a transfer of the selected D1 parameter configurations. Four fixed configurations total; no additional variants or broad search.
- **Market/data:** BTCUSDT Spot, Binance Vision monthly klines, `4h` interval, UTC, 2018-01-01 00:00 through 2023-12-31 20:00 open times only. Archive path is the existing canonical symbol/timeframe structure `data/binance/spot/monthly/klines/BTCUSDT/4h/`; expected 72 monthly archives, 2,191 days x 6 bars = 13,146 bars. Open times must be exactly 00:00, 04:00, 08:00, 12:00, 16:00, and 20:00 UTC each complete day; each close time must be open + 4 hours - 1 millisecond for the historical millisecond data. Verify official SHA-256 sidecars, ZIP/CSV contents, timestamps, UTC alignment, strict ordering, complete grid, duplicates, OHLC, non-negative volumes, and 12-column row shape. No 2024–2025 data may be downloaded, loaded, or evaluated. Reuse the already-canonical BTC exchange-filter snapshot under the 1d dataset; its rules are present-day constraints, not historical rules.
- **Windows and capital:** development 2018-01-01 00:00–2021-12-31 20:00 UTC (8,766 bars); validation 2022-01-01 00:00–2023-12-31 20:00 UTC (4,380 bars). Each window is a separate 10,000 USDT simulation starting flat, with no position or equity transferred. Validation may receive development bars solely as causal indicator warm-up; no position is carried. Development phase must load/run only development bars. Do not calculate a combined return across independently reset windows.
- **Shared execution/risk:** signals are formed only after a bar closes and execute at the next 4h bar open. No intrabar stop/target model is used. Long-only, cash-funded, one position maximum, no pyramiding, no shorting or leverage. Each entry uses the existing engine's cash-based sizing, lot/notional constraints and commission accounting. Maximum exposure is the available simulation cash; risk is limited to that cash-funded position, and a severe move may lose nearly all of it. Any strategy still open at the end is liquidated at the last bar close when exchange constraints permit. Insufficient warm-up, missing usable quote-volume history, an open position, or no signal are non-operating conditions.
- **EXP-005 — Volatility-compression breakout continuation.** Rationale: a compressed realized range followed by a close breakout with expanding quote volume may indicate price discovery continuing as resting liquidity is consumed; it should fail in false breakouts, mean-reverting ranges, or when volume marks exhaustion instead of continuation. For each closed bar t, compute true range from that bar's high/low and previous close. Require mean TR of the six completed bars immediately before t to be <= 0.65 times mean TR of the 24 completed bars immediately preceding those six. Also require close[t] strictly above the highest high of the previous L completed bars and quote_volume[t] >= 1.25 times the mean quote volume of the previous 24 completed bars. Enter long at next open. Exit on a close strictly below the minimum low of the previous six completed bars, or after 18 completed bars in position; execute the signal at next open. Configurations, identical except for breakout lookback L: **EXP-005 C12** (L=12 H4 bars) and **EXP-005 C24** (L=24). No other threshold or exit variation is allowed.
- **EXP-006 — High-volume negative-shock reversal.** Rationale: an unusually large negative close-to-close move accompanied by exceptional quote turnover may reflect short-lived forced selling/liquidity overshoot followed by replenishment; it should fail in persistent sell-offs, news repricing, and when high volume confirms continuation rather than exhaustion. For each closed bar t, require close[t]/close[t-1]-1 <= -k x mean(TR of the previous 24 completed bars)/close[t-1], and quote_volume[t] >= 2.0 x mean quote volume of the previous 24 completed bars. Enter long at next open. Exit when close[t] >= the arithmetic mean of the previous six completed closes, or after 12 completed bars in position; execute the signal at next open. Configurations, identical except k: **EXP-006 S20** (k=2.0) and **EXP-006 S25** (k=2.5). No other threshold or exit variation is allowed.
- **Position/risk details:** one position at a time; no partial exits, no leverage, no stop/target inside an H4 candle, no re-entry while a position is open. All rules depend only on completed current/prior bars. Trade duration is measured from entry fill time through exit fill time in H4 bars and hours. A terminal liquidation is valued at the bar close, not the following open.
- **Costs and references:** base commission 10 bps per fill, total spread 2 bps (half per side), slippage 3 bps per side; stress doubles each to 20/4/6 bps. These are fixed assumptions, not measured historical execution costs. For each window and cost case, calculate BTCUSDT buy-and-hold from first bar open to final bar close with the same starting capital, constraints, and costs. Also report uninvested cash as a 0% return, 0% drawdown, zero-cost reference.
- **Fitting and development selection:** exactly four configurations are tested on development under base and stress costs (eight strategy runs); only the two window-matched buy-and-hold benchmarks are required. A configuration is eligible for its hypothesis's single validation slot only if it has at least 30 completed trades in both cost cases, positive net return in both, base profit factor > 1, and base maximum drawdown below base buy-and-hold drawdown. The 30-trade floor is an operational screen, not statistical significance. If both configurations of a hypothesis pass, select the greater stress-cost net return; ties go to lower stress-cost drawdown, then lexicographically earlier config ID. If neither passes, do not validate that hypothesis. Record every development attempt and selection/rejection before opening any validation data; commit/push the development record before validation.
- **Validation gates:** evaluate each selected configuration exactly once in 2022–2023, under base and stress costs, with only prior development bars for warm-up and fresh 10,000 USDT. Preliminary favorable historical evidence requires at least 30 completed trades in both cost cases, positive net return and PF > 1 in both, and max drawdown below buy-and-hold in both. Fewer than 30 trades is **INCONCLUSIVE**; with sufficient sample, failure of any economic gate is **SCARTATA**. Passing these gates is historical preliminary evidence only, not proof of future profitability or promotion to paper trading. The project has already observed 2022–2023 in D1 research, so this is not a laboratory-wide blind holdout.
- **Metrics/outputs:** net (non-annualized) return, final equity, close-to-close H4 maximum drawdown, profit factor, expectancy, completed trades, win rate, exposure, total costs, fill/rejection/terminal-position diagnostics, per-trade duration (min/median/mean/max bars and hours), trade P&L distribution and top-one/top-three positive-P&L concentration, benchmark return/drawdown/costs, cash reference, and return difference versus each benchmark. Retain full trade records only in ignored local result JSON. All runs must be deterministic and use the single existing engine.
- **Technical gate before any economic run:** extend the existing parser/loader/Bar timeline minimally for H4 while preserving default D1 behavior; verify full existing D1 suite, H4 timestamp grid and six-bars-per-day boundary transitions, no future-bar use, next-open execution, synthetic rules for both hypotheses/config dimensions, accounting/cost/equity reconciliation, H4 benchmark and reproducibility. No new dependency, engine, data archive, registry, branch or service.
- **Source and use limits:** official Binance Vision Spot klines and official `.CHECKSUM` files. Binance documents `4h` support, monthly archives, twelve kline columns, and the Spot timestamp precision change from 2025; this order ends in 2023. The current Binance Vision terms allow personal non-production historical backtesting for non-commercial research; any public derived results require Binance Vision attribution and CC BY-NC-SA 4.0. Do not publish raw market files or trade-level output. Sources: [Binance Public Data README](https://github.com/binance/binance-public-data/blob/master/README.md), [Binance Vision Dataset Terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md).
- **Boundaries:** no 2024–2025 data or final test, no paper/demo/live activity, no account connection, no VPS/service, no paid compute, no GPU, no external project changes, no repository/branch duplication, no additional configurations, and no power-state action.


## TRL-005 data-integrity gate: BLOCKED before economic fitting

- **Checkpoint:** 2026-11-05, after protocol freeze `fadcb94d521af9e52f80558850c279798fb19c32` and before any economic run. The canonical Binance Vision Spot BTCUSDT `4h` archive for February 2018 was fetched from the official monthly endpoint and checked against its official `.CHECKSUM`; the SHA-256 matched (`35158247eb814e49ad96bab8c0c7c073b57ddc12b462f0176d1beeda7cefefd2`) and ZIP CRC validation passed.
- **Grid defect:** the CSV contains 161 bars where the frozen UTC calendar requires 168. The following expected open times are absent: `2018-02-08T04:00:00Z`, `08:00Z`, `12:00Z`, `16:00Z`, `20:00Z`, and `2018-02-09T00:00:00Z`, `04:00Z`. This breaks the mandatory six-bars-per-day continuous grid for 2018-01-01 through 2023-12-31.
- **Acquisition status:** stopped at the first failing month. Only the January 2018 archive and checksum were saved locally under the ignored `data/` tree; no dataset manifest was produced. The remaining months and the complete 13,146-bar calendar are unverified. No gap was interpolated or filled.
- **Economic status:** no development backtest ran; 0 of 4 frozen configurations were economically evaluated; there is no development selection. Validation, final test, and paper trading were not opened. The data gate fails, so the economic phase is **BLOCKED**.
- **Technical preparation:** the existing engine has H4 UTC parsing/loading and the four frozen signal configurations; the full local suite passed (35 tests) and `python -B backtest.py --help` completed. This is technical evidence only, not a strategy result.
- **Decision:** do not change the frozen dates, fill the missing candles, or substitute another feed within this order. Resumption requires an explicitly revised data source or research period and a new frozen protocol. No profitability claim or candidate is made.
- **Attribution and publication:** the source is [Binance Vision Spot public data](https://github.com/binance/binance-public-data); derived source observations in this record are attributed to Binance Vision and are subject to the dataset terms, including CC BY-NC-SA 4.0 for redistributed derivatives. No raw OHLC archives or trade-level output are published. The repository's general software license remains undecided.

## TRL-006 — Selezione del primo mercato tradizionale: BLOCCATO

- **Checkpoint:** 2026-11-05; workspace canonico `E:\EA Tester`; branch `main`; HEAD iniziale `26f67ee74f6cd9af56a46282b3135f0cb25b23d2`; working tree pulito prima dell'ordine. Direttive permanenti, README, `.gitignore`, `backtest.py`, `test_backtest.py` e registro sono stati letti. TRL-005 resta BLOCCATO; gli esperimenti crypto precedenti non sono stati riaperti.
- **Ambito/esito dati:** ricognizione documentale dei quattro soli candidati autorizzati. Nessun conto, token o account è stato creato o consultato; nessun campione o archivio è stato scaricato; nessun dato OHLC tradizionale esiste nell'archivio canonico verificato. Non esistono hash, copertura campionaria o controlli di qualità da dichiarare. Nessuna strategia, ottimizzazione o backtest economico è stato eseguito. Non viene assegnato alcun nuovo ID EXP.

### Confronto dei candidati e gate obbligatori

| Priorità/mercato | Prodotto e fonte identificabili | Evidenza disponibile | Gate non superati |
|---|---|---|---|
| 1 — EURUSD | Spot FX/provider-specifico Dukascopy; alternativa OANDA v20 `EUR_USD` | Dukascopy dichiara CSV gratuiti tramite Historical Data Export, per strumenti FX/commodities/indici e timeframe dal tick al mensile. I termini pubblici limitano il download all'uso personale non commerciale e impongono restrizioni su database, redistribuzione e pubblicazione; non è stato chiarito se archivio canonico e risultati nel registro pubblico siano compatibili. OANDA dichiara prezzi storici dal 2005 a livello API, ma richiede conto v20, accettazione della licenza API, token personale e account ID; non è stata verificata la copertura effettiva della coppia. | Nessun diritto sufficientemente chiaro per archiviazione/risultati pubblici dalla fonte gratuita; alternativa OANDA non accessibile senza account/token/accettazione licenza. Spread storico, slippage, swap/finanziamento, leva, size minima e modello di conversione non congelati. Quotazione EUR/USD in USD, ma venue e conto non selezionati. |
| 2 — XAUUSD | Oro OTC/CFD Dukascopy oppure futures CME Micro Gold (MGC) | Il catalogo Dukascopy documenta CFD su oro, soggetti allo stesso dubbio sui diritti dei dati e ai costi overnight del prodotto. MGC è un futures distinto da XAUUSD OTC: 10 troy oz per contratto, tick $0,10/oz ($1/contratto), scadenze e orari CME. | Export Dukascopy non autorizzato per questo uso finché i diritti restano ambigui; per CME DataMine la fonte indica acquisto/estrazione self-service, non una serie gratuita già disponibile. Commissioni broker, margine, roll, storico specifico e costi di esecuzione non verificati. |
| 3 — S&P 500 | Futures CME Micro E-mini (MES), indice cash o CFD indicizzato | MES è un future sul benchmark, non l'indice cash: moltiplicatore $5 × indice; tick minimo 0,25 punti ($1,25/contratto). Dukascopy identifica il CFD `USA500.IDX/USD`, con sessioni e pause giornaliere che cambiano con l'ora legale. | Nessun archivio storico CME gratuito/licenziato già accessibile; DataMine indica acquisto. Il CFD è provider-specifico e non equivale al future o all'indice. Spread/slippage storici, finanziamento, margine, commissioni, roll e calendario da congelare. |
| 4 — WTI | Futures CME Micro WTI (MCL) o CFD Dukascopy `LIGHT.CMD/USD` | MCL: 100 barili, tick $0,01/barile ($1/contratto), regolamento finanziario, quotazione mensile e scadenza distinta dal CL standard. Dukascopy specifica per `LIGHT.CMD/USD` 1 CFD = 100 barili, valore punto $1 e sessioni con pausa giornaliera e orari stagionali. | Serie futures CME non disponibile gratuitamente e DataMine richiede acquisto; CFD Dukascopy soggetto al dubbio sui diritti di archiviazione/pubblicazione. Roll/aggiustamenti, finanziamento, margine, spread storico e commissioni effettive non verificati. |

**Fonti primarie consultate:** [Dukascopy Historical Data Export](https://www.dukascopy.com/swiss/english/marketwatch/historical/) e [Terms of Use](https://www.dukascopy.com/swiss/english/legal-pages/terms-of-use/); [OANDA v20 introduction](https://developer.oanda.com/rest-live-v20/introduction/) e [Pricing API](https://developer.oanda.com/rest-live-v20/pricing-ep/); [CME DataMine](https://www.cmegroup.com/datamine.html), [MES specifications](https://www.cmegroup.com/markets/equities/sp/micro-e-mini-sandp-500.contractSpecs.html), [MGC specifications](https://www.cmegroup.com/markets/metals/precious/e-micro-gold.contractSpecs.html), [MCL fact card](https://www.cmegroup.com/trading/energy/files/micro-wti-crude-oil-futures-fact-card.pdf); [Dukascopy CFD range and hours](https://www.dukascopy.com/swiss/english/cfd/range-of-markets/?lang=en), [fee schedule](https://www.dukascopy.com/swiss/english/about/fee-schedule/). La commissione Dukascopy pubblicata è per milione e varia per equity/deposito e volume recente; è un listino corrente, non una ricostruzione storica. Nessuno spread o slippage è inferito dal listino.

**Decisione:** nessuno dei quattro strumenti supera tutti i requisiti obbligatori di diritti/accesso, copertura effettiva, riproducibilità e costi documentabili. In particolare EURUSD, pur avendo precedenza prefissata, non può essere scelto sulla sola disponibilità dichiarata di un export gratuito: l'uso previsto nel laboratorio pubblico non è stato chiarito nei termini e non è stato validato un campione. Non è un parere legale; il gate viene applicato in modo prudenziale senza interpretare l'ambiguità a favore del download. Le alternative futures sono contratti distinti dai corrispondenti benchmark/spot e richiederebbero licenza dati, broker e modello contabile specifici. Nessuna graduatoria è basata su rendimenti strategici.

### Compatibilità tecnica e proposta condizionata

- **Ambiente:** Python 3.11.5; NumPy 2.4.6 e Polars 1.38.1 importabili; SciPy 1.15.3 importabile. `pandas` non si importa: errore di incompatibilità ABI tra NumPy e il modulo installato. Non risultano installati `backtrader`, `backtesting.py`, `vectorbt`, `zipline`, `bt` o LEAN. Il motore esistente è standard-library-only, ma tratta Spot crypto long-only e quantità BTC/ETH: non rappresenta contratti futures, moltiplicatori, short/margine, scadenze/roll, swap/finanziamento overnight o conversione valutaria; alcune metriche sono denominate USDT. Non è stato modificato: l'adattamento deve essere specificato soltanto dopo la scelta di uno strumento e la verifica del suo dataset.
- **Verifiche:** `python -B -m unittest -v test_backtest` — **35 test superati** il 2026-11-05, incluse verifiche di parsing, causalità, costi sintetici e regressione D1/H4. È una verifica tecnica del motore, non una prova economica né una validazione dei dati tradizionali. Test qualità dati non eseguibili perché non è stato ottenuto alcun campione.
- **Prima ricerca economica (proposta, non congelata):** non è possibile fissare date, timeframe, capitale, benchmark o valori numerici di costo senza venue, strumento e dataset validi. Dopo un'autorizzazione che risolva diritti/accesso, prima si verificherà un campione limitato (provenienza, formato, bid/ask o tipo prezzo, fuso, calendario, lacune, duplicati, OHLC e hash) e solo dopo, se idoneo, lo storico completo. In un successivo ordine si potranno pre-registrare al massimo **2 ipotesi e 4 configurazioni totali**, con selezione cronologica sviluppo → validazione e un test finale intatto. Le date andranno determinate dall'effettiva copertura e congelate prima dei risultati; costi base includeranno spread, commissioni, slippage, finanziamento/roll e conversioni pertinenti, con scenario peggiorativo; benchmark dovrà replicare lo stesso strumento e la stessa esposizione, più liquidità non investita. Esclusioni preliminari: fonte/diritti non chiari, campione o calendario non verificabile, copertura insufficiente, costi non modellabili o regole non riproducibili. Numerosità e soglie statistiche restano da fissare prima dei test; 30 trade, usati altrove come screening operativo, non sono significatività statistica. Non è stata formulata né eseguita alcuna strategia.
- **Modifiche:** solo questa registrazione append-only in `EXPERIMENTS.md`; nessun dato, credenziale, materiale riservato o altro progetto è stato aggiunto o modificato. README non aggiornato per evitare una seconda fonte di stato; il registro resta canonico.
- **Blocco e condizioni di ripresa:** occorre una fonte per cui sia verificato l'accesso gratuito e il diritto di conservare i dati per uso locale e pubblicare il protocollo/risultati previsti, oppure una licenza esplicita; inoltre servono copertura campionaria, venue/prodotto univoco, calendario e modello di costo/esecuzione. OANDA richiederebbe che il titolare renda disponibile un accesso v20 autorizzato e accetti direttamente la licenza, se sceglierà tale fonte; CME richiederebbe autorizzazione separata per l'acquisto. Nessun account è stato richiesto o aperto.
- **Esito/STOP:** **BLOCCATO** — nessun mercato selezionato, nessun dataset acquisito/verificato, nessun backtest economico. Nessun TRL-007, forward test o paper trading avviato.

## TRL-007 — Verifica HistData EURUSD e campione: BLOCCATO

- **Checkpoint:** 2026-11-05; workspace canonico `E:\EA Tester`; branch `main`; HEAD iniziale `0fff28e82394b7ff67dc832760d25ed55a3335f8`; working tree pulito. Direttive permanenti lette integralmente. TRL-006 e le prove precedenti non sono stati modificati.
- **Fonte e diritti:** le pagine HistData presentano il download gratuito come risorsa per il backtest di strategie proprie o acquistate. Nelle pagine ufficiali consultate non è stata trovata una licenza o una pagina di termini che definisca in modo esplicito durata dell'archiviazione locale, uso commerciale, automazione dei download, pubblicazione di risultati derivati o redistribuzione dei file grezzi. La finalità dichiarata è coerente con ricerca personale locale; non si estende da ciò alcun diritto ulteriore. **Classificazione: PARZIALMENTE IDONEA** per ricerca locale non commerciale; diritti più ampi non verificati. Il canale manuale gratuito è stato consultato; FTP/aggiornamenti a pagamento non usati, nessun account creato, nessun pagamento o contatto al fornitore.
- **Disponibilità dichiarata e verifica del canale ufficiale:** la pagina EURUSD M1 dichiara copertura a partire da maggio 2000. Alla consultazione manuale del 2026-11-05, la pagina dei periodi offriva i mesi singoli per il 2026, ma per il 2020 mostrava soltanto uno ZIP dell'intero anno, non un archivio di gennaio. Non è stato scaricato tale archivio perché eccede il campione autorizzato `EURUSD M1 — gennaio 2020`; non è stato seguito alcun canale alternativo o automatizzato. Nessun archivio M1 o tick è stato acquisito.
- **Specifiche dichiarate, non verificate sui file:** Generic ASCII M1: sei campi separati da `;` (`YYYYMMDD HHMMSS`, OHLC Bid, volume); tick Generic ASCII: timestamp con millisecondi, Bid, Ask e volume. Il fuso dichiarato è EST fisso senza adeguamento DST. HistData dichiara che i prezzi OHLC sono Bid, che i volumi Forex non sono forniti e che non offre garanzia/certificazione; segnala che alcuni gap sono normali pause o bassa attività. La fonte non identifica nelle specifiche consultate un broker/feed esecutivo equivalente. Fonti: [FAQ HistData](https://www.histdata.com/f-a-q/), [specifica file](https://www.histdata.com/f-a-q/data-files-detailed-specification/), [download gratuito](https://www.histdata.com/download-free-forex-data/), [informazioni HistData](https://www.histdata.com/about-us/).
- **Qualità e provenienza:** controlli di timestamp, EST/UTC, ordinamento, duplicati, prezzi, OHLC, lacune, calendario e Bid/Ask non eseguiti perché nessun file è stato acquisito. Nessun hash, numero di barre o spread osservato è dichiarato. La disponibilità e la copertura indicate dal sito restano affermazioni del fornitore, non verifica del contenuto storico.
- **Compatibilità:** `backtest.py` usa un parser Binance Spot a 12 colonne e vincoli quantità crypto; non importa direttamente il formato HistData a 6 campi. H1/H4 potrebbero essere aggregate causalmente dopo conversione documentata EST→UTC (a gennaio 2020 EST corrisponde a UTC−5) e verifica delle barre disponibili, ma questa prova tecnica non è stata possibile senza campione. La contabilità esistente non modella esecuzione FX Bid/Ask, lotti, valore pip per valuta del conto o swap. Nessuna modifica al motore o ai test sintetici: manca il dataset e non sono congelati broker, sizing e costi.
- **Costi e futura eseguibilità:** M1 contiene OHLC Bid, quindi da solo non misura lo spread; il formato tick documenta Bid/Ask ma disponibilità e qualità per gennaio 2020 non sono state provate. Non sono stati inventati spread, slippage, commissioni o swap. Prima di un backtest economico occorre scegliere un venue/prodotto eseguibile, definire valuta del conto e sizing (per EURUSD, valore pip dipendente dalle unità e dalla valuta del conto), ricavare commissioni e finanziamento dalle condizioni del venue e fissare uno scenario prudenziale di slippage/costi. Un mese di spread, se successivamente ottenuto, non rappresenterebbe da solo l'intero storico.
- **Proposta condizionata per la ricerca successiva:** prima ottenere, tramite canale ufficiale, il file mensile gennaio 2020 oppure un chiarimento/mandato che consenta un campione diverso senza acquisire dati eccedenti; chiarire per iscritto se archivio locale e pubblicazione dei risultati aggregati sono consentiti, senza redistribuire i grezzi. Solo dopo: verificare formato e qualità; se idoneo, valutare la copertura completa prima di fissare cronologicamente sviluppo, validazione e test finale intatto. Proposta metodologica non congelata: massimo **2 ipotesi e 4 configurazioni totali**, costi base documentati per il venue scelto più scenario peggiorativo, benchmark passivo EURUSD con stessa esposizione e oneri più liquidità non investita, soglie e numerosità preregistrate. Le date e gli importi restano non determinabili senza file, venue e storico verificati. Nessuna strategia o backtest è stato avviato.
- **Modifiche e STOP:** solo questa appendice a `EXPERIMENTS.md`; nessun dato grezzo o risultato economico pubblicato, nessun codice modificato e nessun test eseguito in assenza di file/cambi codice. **TRL-007 BLOCCATO**: il campione M1 di gennaio 2020 non è accessibile come unità mensile dal canale manuale osservato senza scaricare l'intero archivio annuale 2020; la licenza oltre l'uso di ricerca dichiarato, soprattutto per pubblicazione/redistribuzione, non è definita nelle pagine consultate. Nessun TRL-008, strategia, backtest economico o paper trading avviato.

## TRL-007-R — Acquisizione e verifica del campione EURUSD HistData: RISOLTO

- **Stato iniziale:** 2026-11-05; workspace `E:\EA Tester`; repository pubblico `bobbonauta/trading-research-lab`; branch locale `main`; HEAD locale `cac6130debc59d0ddbd3b0ebdda3ff60e81613c6`, discendente dal precedente HEAD remoto `0fff28e82394b7ff67dc832760d25ed55a3335f8`. La branch remota `main` è stata verificata tramite GitHub prima delle modifiche e coincideva con `0fff28e...`. Il commit locale TRL-007 preesistente è preservato; non risultavano modifiche concorrenti o non correlate. Direttive permanenti lette integralmente; TRL-006 e le strategie crypto non riaperti.
- **Diritti e provenienza:** download effettuato con il normale flusso HistData: Generic ASCII → M1 → EUR/USD → 2020, senza account, pagamento, FTP, automazioni o endpoint non documentati. FAQ e About dichiarano che i dati gratuiti sono condivisi per backtest e test di strategie proprie/acquistate; HistData dichiara assenza di garanzia/certificazione. Nelle pagine consultate non è stata trovata una clausola che vieti la ricerca personale locale; conservazione, uso commerciale, pubblicazione di statistiche aggregate e redistribuzione non sono definiti sufficientemente. Si procede solo con ricerca locale; il file grezzo resta escluso da Git. Nessun risultato economico o statistica di strategia è stato prodotto. Fonti: [download](https://www.histdata.com/download-free-forex-data/), [FAQ](https://www.histdata.com/f-a-q/), [About](https://www.histdata.com/about-us/), [specifiche file](https://www.histdata.com/f-a-q/data-files-detailed-specification/).
- **Acquisizione:** 2026-11-05 dal canale ufficiale. Etichetta del link: `HISTDATA_COM_ASCII_EURUSD_M1_2020.zip`; nome effettivo restituito dal browser e preservato: `HISTDATA_COM_ASCII_EURUSD_M12020.zip`; 3.420.002 byte, salvato una sola volta in `data/histdata/EURUSD/M1/`. SHA-256 locale: `38efbafce27f0e15df0006cc413cc02a68a18cada4f3b99e9afd42e17dd2ff2c`. Membri: `DAT_ASCII_EURUSD_M1_2020.csv` (20.106.090 byte) e `DAT_ASCII_EURUSD_M1_2020.txt` (108.218 byte). CRC ZIP: nessun membro corrotto. Non era incluso un checksum del fornitore; lo SHA-256 è locale e non è ufficiale. `.gitignore` esclude `data/` e `git check-ignore` ha confermato l'esclusione dello ZIP.
- **Campione e qualità:** elaborato direttamente dallo ZIP solo gennaio 2020 secondo il timestamp originale EST; nessun CSV estratto o duplicato persistente. Righe: 31.653. Primo `2020-01-01 17:00:00 EST` (UTC `2020-01-01 22:00`); ultimo `2020-01-31 16:59:00 EST` (UTC `2020-01-31 21:59`). Formato verificato su tutte le righe selezionate: 6 campi separati da `;`, `YYYYMMDD HHMMSS`, OHLC Bid e Volume. Ordinamento strettamente crescente; duplicati: 0; errori di schema/timestamp, prezzi nulli/negativi/non finiti o OHLC incoerenti: 0. Volume era `0` per tutte le righe e non è conservato né trattato come volume consolidato Forex. Nessuna barra osservata fuori dalla sessione settimanale di classificazione domenica 17:00–venerdì 17:00 EST.
- **Lacune:** 29 intervalli M1 con più di un minuto tra record adiacenti, per 11.547 minuti non rappresentati. Quattro intervalli corrispondono alle chiusure settimanali (11.520 minuti non negoziabili). Gli altri 27 minuti attesi in sessione mancano in 25 intervalli: assenza di barra/quotazione, ma OHLC M1 non permette di distinguere mancanza di quote da perdita del feed; causa non determinata e nessun prezzo interpolato. Intervalli con minuti mancanti in sessione, estremi UTC (minuti assenti fra gli estremi): `2020-01-02 22:19→22:22 (2m), 22:22→22:24 (1m), 22:27→22:29 (1m); 2020-01-03 20:46→20:48 (1m); 2020-01-05 22:00→22:02, 22:36→22:38, 22:53→22:55 (1m ciascuno); 2020-01-06 22:24→22:26 (1m); 2020-01-08 21:35→21:37 (1m); 2020-01-09 22:00→22:02 (1m); 2020-01-15 02:11→02:13 (1m); 2020-01-16 22:02→22:04 (1m); 2020-01-17 00:25→00:27 (1m); 2020-01-19 22:15→22:17 e 22:27→22:29 (1m ciascuno); 2020-01-20 04:12→04:14, 05:14→05:16, 22:02→22:04, 22:07→22:09 (1m ciascuno); 2020-01-21 00:49→00:51 (1m); 2020-01-27 01:35→01:37 e 05:23→05:25 (1m ciascuno); 2020-01-28 03:21→03:24 (2m); 2020-01-29 01:36→01:38 (1m); 2020-01-30 23:24→23:26 (1m)`. Nel rapporto incluso, limitatamente alle voci di gennaio, il fornitore segnala 67 gap temporali, massimo 179 secondi; è un avviso del fornitore, non checksum o verifica indipendente. La FAQ precisa che alcuni gap possono coincidere con pause Forex o bassa attività.
- **Fuso, riproducibilità e aggregazioni:** EST fisso UTC−05:00 convertito in UTC senza DST. Casi sintetici verificano mezzanotte, cambio di giorno e una data del cambio DST USA, mantenendo UTC−05:00 come documentato per la fonte. Il lettore ha caricato due volte lo stesso ZIP filtrando il mese EST e ha ottenuto sequenze identiche di 31.653 barre. SHA-256 della rappresentazione canonica di gennaio (`UTC ISO|open|high|low|close\n`, in ordine): `60232f6b08b27ec4084e61c0910b5c5af6efd65e9ca49985615f0a4aa966f7a4` (impronta derivata, distinta dall'hash dello ZIP). Aggregazione con bucket UTC allineati e soli minuti consecutivi completi: H1, 509 barre complete su 528 bucket con almeno una quotazione (19 incomplete); H4, 112 complete su 137 bucket con quotazioni (25 incomplete). Si scartano bucket incompleti ai confini del campione, alle chiusure e in presenza di minuti mancanti; nessun prezzo/candela viene creato. Il timestamp risultante è l'apertura candela, non un tempo di esecuzione ordine.
- **Codice e test:** aggiunti `histdata.py` (parser, lettore del solo mese richiesto dallo ZIP e aggregazione OHLC H1/H4) e `test_histdata.py`. `backtest.py` e `.gitignore` non modificati; nessuna dipendenza installata. `py -B -m unittest -v test_backtest test_histdata`: **45 test superati** (35 preesistenti e 10 nuovi per formato, valori, OHLC, fuso, ripetibilità, confini UTC e incomplete). Il motore crypto non è stato usato come simulatore FX.
- **Limiti e passo successivo:** **RISOLTO** per acquisizione e verifica tecnica del campione di gennaio; non è verificato il resto del 2020 né altre annualità. EURUSD è pronto per progettare un protocollo successivo, ma non per un backtest economico: mancano periodo/copertura storica sufficiente per sviluppo, validazione e test, venue/prodotto eseguibile, sizing e valuta del conto, spread Bid/Ask, commissioni, slippage, swap/finanziamento, benchmark e convenzioni di esecuzione. Le barre M1 sono Bid-only, quindi non consentono di ricostruire lo spread. Diritti di redistribuzione dei grezzi e pubblicazione di risultati derivati restano non chiariti e non sono estesi dal permesso per la ricerca locale.
- **STOP:** nessuna strategia, segnale, ottimizzazione, backtest economico o risultato di performance; nessun conto, servizio o ulteriore annualità. Nessun dato grezzo incluso nel repository. Fermarsi in attesa di un ordine successivo.

## TRL-008 — Primo ciclo EURUSD H1: BLOCCATO ai gate dati

- **Checkpoint:** 2026-11-05; workspace canonico `E:\EA Tester`; repository pubblico `bobbonauta/trading-research-lab`; branch locale `main`; HEAD iniziale e corrente `8d7b66ae2e5dbcd9166ef9c30464b240b6dfd1bc`; stato iniziale pulito e allineato al remoto. Le direttive permanenti sono state lette integralmente. Gli ID EXP-007/008/009 non erano già registrati.
- **Ambiente e test tecnici:** Python 3.11 disponibile direttamente; NumPy 1.26.4, pandas 2.1.4 e Polars 1.38.0 già presenti; nessun motore esterno fra quelli verificati installato. Il motore canonico è standard-library-only. `python -B -m unittest -v test_backtest test_histdata`: 45 test superati prima di ogni modifica (nessun codice è stato modificato).
- **Verifica locale 2020:** archivio originale invariato, 3.420.002 byte, SHA-256 `38efbafce27f0e15df0006cc413cc02a68a18cada4f3b99e9afd42e17dd2ff2c`; CRC ZIP valido. Il controllo annuale in memoria ha letto 372.335 righe, senza errori di schema/OHLC/prezzi; ha rilevato un blocco ripetuto di 60 righe con timestamp e campi identici, per 372.275 timestamp unici. Intervalli M1 mancanti: 1.083, di cui 1.061 con minuti classificati in orario settimanale previsto; 5.361 minuti attesi non osservati in sessione, causa indeterminata. Dopo la deduplicazione diagnostica, 5.859 H1 complete e 371 bucket H1 incompleti su 6.230 bucket con almeno un dato. Nessuna interpolazione. La policy di deduplicazione esplicita e la mappa persistente delle finestre non affidabili non sono state implementate; il loader corrente resta strict e rifiuta il duplicato.
- **Acquisizione e diritti:** nel normale percorso ufficiale HistData sono stati osservati i link Generic ASCII M1 e gli archivi annuali; nessuna annualità mancante è stata scaricata. Il tentativo di attivare il download 2018 nel browser dedicato non ha prodotto un file locale; il controllo computer è poi stato interrotto perché l'ambiente non riusciva a determinare con sufficiente certezza l'URL corrente del browser Windows. Non sono stati usati endpoint o richieste HTTP alternative. Il 2024-2025 non è stato aperto. I diritti di pubblicazione delle statistiche derivate restano non chiariti; dati e diagnostica derivata restano locali.
- **Motore e gate economico:** `backtest.py` applica costi bps con spread simmetrico per lato e commissione sul controvalore quotato: non rappresenta correttamente lo spread totale fisso EURUSD, lo slippage per lato e la commissione USD per 100.000 EUR dell'ordine. Non sono state congelate specifiche/configurazioni, non è stato modificato il motore, non sono stati eseguiti backtest economici, selezione o validazione; nessuna metrica di strategia esiste.
- **Esito e divergenza:** **BLOCCATO** prima del protocollo economico: mancano gli archivi 2018, 2019, 2021, 2022 e 2023, la persistenza della mappa qualità e un modello Forex sottoposto a test sintetici. Questa annotazione e i conteggi derivati sono locali e non sono stati committati o inviati; `origin/main` resta a `8d7b66ae2e5dbcd9166ef9c30464b240b6dfd1bc`. Nessun paper trading, conto, ordine, installazione o modifica ad altri progetti.
- **Condizione per riprendere:** ottenere i cinque ZIP autorizzati mediante il percorso UI ufficiale HistData o renderli disponibili nella cartella canonica `data/histdata/EURUSD/M1/`; poi implementare e verificare il rilevamento/deduplicazione esplicita delle sole copie identiche, la mappa qualità, il modello contabile Forex e i test richiesti. Congelare e committare protocollo e criteri prima di osservare qualunque rendimento. Nessun test finale 2024-2025.## TRL-008-R — Ripresa controllata e gate dataset: BLOCCATO

- **Checkpoint:** 2026-11-05; workspace `E:\EA Tester`; repository `bobbonauta/trading-research-lab`, branch `main`; HEAD `8d7b66ae2e5dbcd9166ef9c30464b240b6dfd1bc`. Il registro conteneva già l'annotazione TRL-008 locale non committata, che è stata preservata. Git ha richiesto l'eccezione `safe.directory` limitata alle singole letture, senza modificare la configurazione globale. Nessun altro file del progetto è stato modificato.
- **Controllo download:** la cartella canonica `data/histdata/EURUSD/M1/` esiste e contiene l'archivio 2020 col nome effettivo `HISTDATA_COM_ASCII_EURUSD_M12020.zip` (3.420.002 byte; SHA-256 `38efbafce27f0e15df0006cc413cc02a68a18cada4f3b99e9afd42e17dd2ff2c`), invariato. Dopo il tentativo tramite il percorso visibile del sito ufficiale HistData, sono stati controllati i nomi richiesti e i file temporanei `.crdownload` sia nella cartella canonica sia in `C:\Users\elfo_\Downloads`: nessuno è presente. Mancano gli archivi annuali 2018, 2019, 2021, 2022 e 2023. La pagina finale 2018 mostrava il link `HISTDATA_COM_ASCII_EURUSD_M1_2018.zip`; due clic e un invio da tastiera non hanno prodotto un file. Non sono stati usati endpoint o richieste HTTP alternative. Passo manuale minimo: nel normale percorso web HistData selezionare Generic ASCII → M1 → EUR/USD → ciascun anno richiesto, cliccare il link dell'archivio e salvare il file ZIP ricevuto in `E:\EA Tester\data\histdata\EURUSD\M1\`, ripetendo per i cinque anni. Conservare i nomi restituiti dal sito; non estrarre.
- **Ricalcolo calendario e qualità 2020:** la FAQ HistData specifica timestamp in EST fisso (UTC−05:00), senza ora legale; la classificazione locale è quindi stata rifatta convertendo prima EST fisso in UTC, poi UTC in `America/New_York`. L'archivio originale ha CRC valido. Su 372.335 righe CSV: 60 copie esatte duplicate, 0 duplicati in conflitto, 372.275 timestamp unici, 0 errori di parsing/schema/OHLC e 0 righe fuori ordine oltre le copie duplicate. Il passaggio DST NY è coerente: il 2020-03-08 06:59→07:00 UTC mappa 01:59 EST→03:00 EDT; il 2020-11-01 05:59→06:00 UTC mappa 01:59 EDT→01:00 EST. Nessun timestamp o prezzo è stato corretto e non sono state interpolate barre.
- **Lacune e confronto sessioni:** rispetto al riferimento settimanale generico domenica 17:00–venerdì 17:00, espresso in ora civile NY, si contano 1.083 intervalli di lacuna e 153.324 minuti senza record: 5.361 nel riferimento di mercato aperto e 147.963 nella chiusura settimanale. I 5.361 coincidono con il conteggio precedente. Restano 5.859 bucket H1 completi e 371 incompleti su 6.230 con almeno un dato, anch'essi invariati. Sono state osservate 1.797 barre fuori dal riferimento settimanale, tutte il venerdì 17:00–17:59 NY durante l'ora legale, distribuite su 30 venerdì: è una discrepanza sistematica di convenzione/calendario da risolvere col feed, non una base per spostare o cancellare barre. Il confronto con la pausa giornaliera 16:59–17:05 NY pubblicata da OANDA trova 1.515 barre e 310 minuti mancanti in tale intervallo; gli orari correnti OANDA sono solo un confronto esterno, non un calendario storico HistData né una classificazione applicata al dataset. La maggiore lacuna attraversa Natale 2020 (3.726 minuti, 846 nel riferimento settimanale aperto e 2.880 nella chiusura), ma non è disponibile un calendario storico specifico che autorizzi a chiamare tutti quei minuti chiusura festiva. L'assenza di una barra M1 non distingue quote assenti da perdita del feed. Il rapporto HistData segnala inoltre 1.791 voci Gap of, massimo 3.595 secondi: sono indicazioni del fornitore, non una verifica indipendente della causa.
- **Fonti e limiti:** [HistData FAQ](https://www.histdata.com/f-a-q/) e [specifiche dei file](https://www.histdata.com/f-a-q/data-files-detailed-specification/) per convenzione EST e formato; [orari FX OANDA](https://www.oanda.com/us-en/trading/hours-of-operation/) e [sessione FX di riferimento](https://www.oanda.com/us-en/skills-and-insights/education/trading-asset-classes/forex/when-is-the-best-time-for-forex-trading/) solo per confronto. La pubblicazione di dati o statistiche derivate resta non chiarita; queste diagnostiche restano locali.
- **Esito:** BLOCCATO al gate dati. È stato aggiornato soltanto questo registro, in append, senza commit o push. Codice e archivio 2020 non sono stati modificati; nessun test è stato eseguito in questo ordine, nessun backtest economico, modello, strategia o paper trading è stato avviato. Il remoto resta a `8d7b66ae2e5dbcd9166ef9c30464b240b6dfd1bc`. Per riprendere servono i cinque ZIP nella cartella canonica e, prima di qualunque backtest, la risoluzione della discrepanza di sessione, la policy persistente per duplicati/lacune e il modello contabile FX già indicati in TRL-008. 2024–2025 restano esclusi.
### Aggiornamento acquisizione UI (2026-11-06)

- Direttive permanenti rilette integralmente. Stato locale prima e dopo: `main`, HEAD `8d7b66ae2e5dbcd9166ef9c30464b240b6dfd1bc`; unica modifica Git già presente: `EXPERIMENTS.md`, preservata. Nessun file o archivio è stato modificato in questa ripresa.
- Nella cartella canonica erano già presenti gli archivi `HISTDATA_COM_MT_EURUSD_M12018.zip`, `...M12019.zip`, `...M12021.zip`, `...M12022.zip`, `...M12023.zip`; i membri interni osservati sono `DAT_MT_EURUSD_M1_<anno>.csv`, quindi sono in formato MetaTrader e non sono stati sovrascritti né conteggiati come Generic ASCII. È presente anche l'archivio Generic ASCII 2020.
- Browser Codex interno: aperta la pagina ufficiale; la schermata iniziale distingue Generic ASCII; selezionato il link M1 ASCII, poi EUR/USD; la schermata finale confermava `Generic .CSV File`, `EUR/USD`, `M1` e l'anno 2018. Il collegamento ufficiale `HISTDATA_COM_ASCII_EURUSD_M1_2018.zip` è stato cliccato una sola volta. La pagina è rimasta invariata e non ha mostrato un completamento o un percorso di download.
- Verifica mirata successiva: nessuno dei cinque ZIP ASCII attesi, né `.crdownload`, è presente nella cartella canonica o in Download. Il browser interno/CUA disponibile espone interazione e stato della pagina ma non un percorso di completamento o un'operazione per trasferire un download in `E:\EA Tester`; dopo il clic non c'è quindi un file locale verificabile da trasferire. Per rispettare il clic singolo non sono stati ripetuti clic né aperti gli altri anni.
- **Esito acquisizione:** BLOCCATO dal trasferimento del download nel browser interno. Nessun archivio ottenuto in questa ripresa; non sono disponibili dimensioni, CRC/integrità o SHA-256 per gli ZIP ASCII richiesti. Nessuna modifica al codice, ai dati esistenti, ad altri progetti o al remoto; nessun test, backtest o strategia avviati.
## TRL-008-R — Correzione formato e gate completo dati (2026-11-06)

- **Stato iniziale e correzione:** direttive permanenti rilette integralmente. Workspace `E:\EA Tester`; repository `bobbonauta/trading-research-lab`, branch `main`; HEAD locale `8d7b66ae2e5dbcd9166ef9c30464b240b6dfd1bc`, uguale al riferimento dell'ordine. Gli aggiornamenti TRL-008 e TRL-008-R già presenti sono stati preservati. Questa nota corregge le precedenti annotazioni secondo cui mancavano gli archivi 2018, 2019, 2021, 2022 e 2023: erano presenti con formato ufficiale MetaTrader HistData, mentre il controllo precedente cercava solo i nomi ASCII.
- **Provenienza e integrità:** nella cartella canonica `data/histdata/EURUSD/M1/` sono stati verificati i sei ZIP sotto. Ciascuno contiene un solo CSV annuale e il relativo `.txt` di stato HistData (`HistData.com (c) 2012`), compatibile con la provenienza HistData e distinto da un export broker; gli archivi non sono firmati dal fornitore, quindi la provenienza è documentata da nomi e membri, non da una firma crittografica. CRC ZIP valido per tutti; dimensioni e SHA-256 sono state ricalcolate. La specifica ufficiale HistData conferma entrambi gli schemi e OHLC Bid con timestamp EST fisso UTC−05:00 senza DST: https://www.histdata.com/f-a-q/data-files-detailed-specification/.

| Anno/formato | Archivio (byte) | SHA-256 | CSV interno | Copertura UTC; righe raw/uniche | H1 complete/con dati |
|---|---|---|---|---|---|
| 2018 MT | `HISTDATA_COM_MT_EURUSD_M12018.zip` (3.537.629) | `5a4a822a9b6df1658b721524ed7b22a8fd4d2726d2baa066876eb9194fb2fe3c` | `DAT_MT_EURUSD_M1_2018.csv` | 2018-01-01 22:00 – 2018-12-31 21:59; 372.607/372.607 | 5.742/6.226 |
| 2019 MT | `HISTDATA_COM_MT_EURUSD_M12019.zip` (3.223.957) | `879429a0fd3009f914239addd1468dad1648a5c9bac2d8990aaf76ed215d3669` | `DAT_MT_EURUSD_M1_2019.csv` | 2019-01-01 22:02 – 2019-12-31 21:59; 372.530/372.470 | 6.060/6.213 |
| 2020 ASCII | `HISTDATA_COM_ASCII_EURUSD_M12020.zip` (3.420.002) | `38efbafce27f0e15df0006cc413cc02a68a18cada4f3b99e9afd42e17dd2ff2c` | `DAT_ASCII_EURUSD_M1_2020.csv` | 2020-01-01 22:00 – 2020-12-31 21:58; 372.335/372.275 | 5.859/6.230 |
| 2021 MT | `HISTDATA_COM_MT_EURUSD_M12021.zip` (3.376.796) | `4c5906910544dc5d76a668a59f9cccf6c19f732c08a1f058979503ce588bbe46` | `DAT_MT_EURUSD_M1_2021.csv` | 2021-01-03 22:00 – 2021-12-31 21:58; 369.502/369.442 | 5.034/6.219 |
| 2022 MT | `HISTDATA_COM_MT_EURUSD_M12022.zip` (3.652.952) | `03de1ad1a9a84a7b68cd57d15fb33b31a31fdb13e3dd6cc15109c5665243d082` | `DAT_MT_EURUSD_M1_2022.csv` | 2022-01-02 22:03 – 2022-12-30 21:58; 372.865/372.805 | 5.809/6.239 |
| 2023 MT | `HISTDATA_COM_MT_EURUSD_M12023.zip` (2.998.620) | `27ddb7cdcb73958f34917e558141b8449b55381b220ec3f52868c61d69160d04` | `DAT_MT_EURUSD_M1_2023.csv` | 2023-01-01 22:04 – 2023-12-29 21:58; 322.638/322.578 | 4.927/5.409 |

- **Adattamento parser e verifica tecnica:** `histdata.py` ora accetta i sei campi ASCII delimitati da `;` e i sette campi MetaTrader delimitati da `,`, producendo lo stesso `HistDataBar` e convertendo EST fisso in UTC. Il loader riconosce i due nomi annuali, elimina in memoria solo righe normalizzate identiche e rifiuta timestamp duplicati in conflitto o nuove righe fuori ordine. `test_histdata.py` aggiunge test sintetici per schema, fuso, equivalenza, deduplicazione e rifiuto delle anomalie. Il parser è stato applicato a tutte le 2.182.477 righe dei sei CSV: 0 errori di parsing/schema/OHLC, 300 righe duplicate identiche (60 ciascuna 2019–2023), 0 conflitti, 0 timestamp unici fuori ordine; 2.182.177 timestamp unici. I file originali non sono stati alterati. Il controllo dei sei ZIP e il caricamento effettivo del mese di gennaio in ciascun archivio sono riusciti. `python -m unittest discover -v`: **49 test superati**.
- **Qualità, sessioni e continuità:** dopo EST fisso → UTC, la conversione in ora civile `America/New_York` mostra entrambi gli offset stagionali −05:00/−04:00 senza spostare barre. In 2018–2023 sono stati contati 8.097 intervalli e 955.570 minuti senza record; rispetto al solo riferimento settimanale generico New York domenica 17:00–venerdì 17:00, 76.274 minuti mancanti ricadono nella fascia attesa aperta. Per anno (minuti mancanti totali / nel riferimento aperto): 2018 151.553/3.821; 2019 151.688/3.727; 2020 153.324/5.361; 2021 151.837/6.781; 2022 148.471/3.448; 2023 198.697/53.136. Gli H1 UTC con almeno un M1 sono 36.536, di cui 33.431 contengono esattamente 60 minuti unici consecutivi; 3.105 sono incompleti e non vanno ricostruiti. Non vi sono sovrapposizioni fra annualità; gli intervalli ai confini sono inclusi nei conteggi delle lacune. Il calendario settimanale è un riferimento diagnostico, non un calendario storico HistData. Gli orari OANDA correnti non sono stati applicati come filtro: tutte le quotazioni HistData restano conservate, incluse quelle fuori dalle finestre OANDA.
- **Gate dati e policy fissa:** nel 2023 ci sono 53.136 minuti senza record nel riferimento settimanale atteso aperto, concentrati soprattutto da febbraio a luglio (50.318); sono presenti anche lacune di ore in giorni feriali. Il rapporto HistData non distingue in modo sufficiente una pausa normale da perdita di feed e non è disponibile un calendario storico del fornitore che spieghi questi intervalli. Il 2023 ha 322.578 minuti unici, circa il 13% meno del minimo degli anni precedenti. **Gate dati NON SUPERATO; ciclo economico BLOCCATO.** Policy conservativa indipendente dai rendimenti: deduplicare solo righe interamente identiche; fermare la finestra in caso di conflitto o riordino unico; usare H1 UTC solo con 60 M1 unici consecutivi; nessuna interpolazione; generare segnali soltanto alla chiusura di H1 completa; eseguire al successivo open realmente osservato soltanto se la continuità è verificata; cancellare l'ordine se la lacuna impedisce il fill causale; se una lacuna non classificata impedisce gestione o ricostruzione causale di una posizione aperta, invalidare la simulazione interessata. Non eliminare barre in base al calendario OANDA.
- **Modello, test economici e pubblicazione:** non avviati il modello Forex, la sua verifica contabile, il congelamento EXP-007/008/009, il commit del protocollo, i backtest 2018–2021, selezione o validazione 2022–2023, perché il gate dati è fallito prima di tali fasi. Nessun risultato economico; il test finale 2024–2025 resta chiuso. I diritti di redistribuzione HistData e di pubblicazione delle metriche derivate non sono verificati: ZIP e questa diagnostica restano locali; nessun dato o risultato è stato pubblicato, nessun commit/push effettuato. HEAD e remoto non sono stati modificati. Sono state modificate localmente soltanto questo registro, `histdata.py` e `test_histdata.py`; nessun altro progetto è stato toccato.
- **Condizione di ripresa:** ottenere una spiegazione/calendario storico verificabile per le 53.136 assenze nella fascia attesa aperta del 2023, oppure sostituire tale annualità con una fonte autorizzata e documentata. Prima di qualsiasi backtest economico occorre poi verificare il modello contabile EURUSD secondo i costi e le regole originali e congelare il protocollo come già prescritto. Nessuna apertura del 2024–2025.

## TRL-008-F — Protocollo preregistrato prima dei rendimenti

- **Stato e perimetro:** 2026-11-06; workspace `E:\EA Tester`; repo `bobbonauta/trading-research-lab`; `main`; HEAD locale iniziale `8d7b66ae2e5dbcd9166ef9c30464b240b6dfd1bc`. Direttive permanenti rilette integralmente. Le modifiche locali pregresse di TRL-008-R sono state preservate. La presente campagna usa esclusivamente HistData EURUSD M1 2018–2022: i cinque ZIP, CRC e SHA-256 sono quelli verificati nella tabella della correzione TRL-008-R sopra; dati originali non modificati. Il file 2023 resta presente e in quarantena (2.998.620 byte; SHA-256 registrato sotto solo per controllo d'integrità: `27ddb7cdcb73958f34917e558141b8449b55381b220ec3f52868c61d69160d04`); non viene caricato né valutato. 2024–2025 non vengono aperti.
- **Decisione qualità per questa campagna:** ammesso **con limiti** il modello deterministico di pausa quando i dati non sono disponibili: tutte le righe 2018–2022 superano parsing/schema/OHLC; 240 copie identiche, zero conflitti, zero timestamp unici fuori ordine; nessuna interpolazione. Sono 1.859.839 righe raw, 1.859.599 uniche, 31.127 bucket H1 con almeno un M1; 28.504 H1 completi (60 minuti unici consecutivi) e 2.623 incompleti. Dopo conversione EST fisso UTC−05:00 → UTC e classificazione in `America/New_York`, gli offset stagionali osservati sono −05:00 e −04:00. Il riferimento diagnostico di sessione è domenica 17:00–venerdì 17:00 New York; non è un calendario storico certificato HistData né un filtro OANDA. Tra barre consecutive mancano 756.873 minuti: 23.138 nel riferimento generico aperto e 733.735 nella fascia settimanale chiusa. Le 9.305 quotazioni M1 osservate fuori da tale riferimento sono mantenute nel dataset, ma non sono eleggibili per segnali o fill.
- **Copertura mensile:** righe e bucket sono attribuiti al mese UTC; i minuti mancanti sono attribuiti al loro mese UTC e classificati con il calendario civile New York. `H1 completi/parziali` conta i bucket con almeno un M1. `Aperto/chiuso` conta soltanto minuti mancanti fra due timestamp osservati, rispettivamente dentro/fuori il riferimento settimanale; non assegna una causa feed o festività alle assenze.

| Mese UTC | M1 uniche | Dup. | H1 complete/parziali | Min. mancanti aperto/chiuso | M1 fuori sessione |
|---|---:|---:|---:|---:|---:|
| 2018-01 | 31.767 | 0 | 505/25 | 33/11.520 | 0 |
| 2018-02 | 28.751 | 0 | 458/22 | 49/11.520 | 0 |
| 2018-03 | 31.451 | 0 | 481/45 | 287/12.902 | 178 |
| 2018-04 | 30.196 | 0 | 431/75 | 464/12.540 | 240 |
| 2018-05 | 33.004 | 0 | 494/58 | 349/11.287 | 233 |
| 2018-06 | 30.072 | 0 | 474/28 | 288/12.840 | 300 |
| 2018-07 | 31.720 | 0 | 487/43 | 379/12.541 | 239 |
| 2018-08 | 32.912 | 0 | 506/44 | 328/11.400 | 300 |
| 2018-09 | 28.840 | 0 | 439/43 | 378/13.982 | 238 |
| 2018-10 | 33.064 | 0 | 520/32 | 296/11.280 | 240 |
| 2018-11 | 31.477 | 0 | 487/39 | 83/11.640 | 60 |
| 2018-12 | 29.353 | 0 | 460/30 | 887/14.280 | 0 |
| 2019-01 | 31.786 | 0 | 522/8 | 12/11.520 | 0 |
| 2019-02 | 28.792 | 0 | 473/7 | 8/11.520 | 0 |
| 2019-03 | 30.229 | 0 | 499/5 | 71/14.340 | 0 |
| 2019-04 | 31.606 | 0 | 518/9 | 314/11.280 | 240 |
| 2019-05 | 32.270 | 0 | 529/9 | 970/11.400 | 300 |
| 2019-06 | 28.908 | 0 | 471/11 | 312/13.980 | 240 |
| 2019-07 | 33.103 | 0 | 539/13 | 257/11.280 | 240 |
| 2019-08 | 31.547 | 0 | 517/9 | 252/12.841 | 299 |
| 2019-09 | 30.316 | 0 | 491/15 | 344/12.540 | 240 |
| 2019-10 | 33.158 | 60 | 540/13 | 202/11.280 | 240 |
| 2019-11 | 30.030 | 0 | 475/26 | 30/13.140 | 0 |
| 2019-12 | 30.725 | 0 | 486/28 | 955/12.840 | 0 |
| 2020-01 | 31.653 | 0 | 509/19 | 27/11.640 | 0 |
| 2020-02 | 28.705 | 0 | 432/48 | 95/12.960 | 0 |
| 2020-03 | 31.705 | 0 | 517/12 | 155/12.780 | 0 |
| 2020-04 | 31.615 | 0 | 509/19 | 303/11.282 | 238 |
| 2020-05 | 30.165 | 0 | 477/27 | 375/14.100 | 300 |
| 2020-06 | 31.585 | 0 | 493/35 | 334/11.281 | 239 |
| 2020-07 | 32.850 | 0 | 513/37 | 390/11.400 | 300 |
| 2020-08 | 30.173 | 0 | 470/36 | 487/13.980 | 240 |
| 2020-09 | 31.419 | 0 | 497/31 | 501/11.280 | 240 |
| 2020-10 | 31.394 | 60 | 499/27 | 346/12.900 | 240 |
| 2020-11 | 29.095 | 0 | 455/32 | 1.265/12.840 | 0 |
| 2020-12 | 31.916 | 0 | 488/48 | 1.083/11.520 | 0 |
| 2021-01 | 28.775 | 0 | 449/33 | 145/11.520 | 0 |
| 2021-02 | 28.613 | 0 | 421/59 | 187/11.520 | 0 |
| 2021-03 | 32.871 | 0 | 493/58 | 309/11.460 | 0 |
| 2021-04 | 31.140 | 0 | 400/126 | 652/11.408 | 292 |
| 2021-05 | 28.870 | 0 | 390/97 | 1.789/13.981 | 239 |
| 2021-06 | 31.255 | 0 | 409/118 | 662/11.283 | 237 |
| 2021-07 | 31.277 | 0 | 420/106 | 519/12.844 | 296 |
| 2021-08 | 31.215 | 0 | 361/169 | 878/12.547 | 233 |
| 2021-09 | 31.269 | 0 | 414/114 | 648/11.283 | 237 |
| 2021-10 | 29.946 | 0 | 390/115 | 584/14.110 | 290 |
| 2021-11 | 31.466 | 60 | 454/73 | 154/11.580 | 0 |
| 2021-12 | 32.745 | 0 | 433/117 | 254/11.520 | 0 |
| 2022-01 | 30.172 | 0 | 430/76 | 185/11.520 | 0 |
| 2022-02 | 28.690 | 0 | 429/51 | 110/11.520 | 0 |
| 2022-03 | 32.974 | 0 | 516/35 | 206/11.460 | 0 |
| 2022-04 | 30.008 | 0 | 469/33 | 352/12.840 | 300 |
| 2022-05 | 31.631 | 0 | 494/36 | 468/12.541 | 239 |
| 2022-06 | 31.527 | 0 | 491/37 | 392/11.281 | 239 |
| 2022-07 | 30.124 | 0 | 472/32 | 415/14.101 | 299 |
| 2022-08 | 33.036 | 0 | 529/23 | 324/11.280 | 240 |
| 2022-09 | 31.478 | 0 | 508/18 | 322/11.400 | 300 |
| 2022-10 | 30.261 | 60 | 483/24 | 399/13.980 | 240 |
| 2022-11 | 31.537 | 0 | 501/26 | 83/11.580 | 0 |
| 2022-12 | 31.367 | 0 | 487/39 | 192/11.520 | 0 |

- **Politica dati ed esecuzione congelata:** deduplicare solo righe di campi identici; conflitto o nuova riga unica fuori ordine interrompono il caricamento. Aggregare in H1 UTC soltanto 60 M1 unici consecutivi. Conservare tutte le quotazioni sorgente; per il modello, segnali e fill sono ammessi solo su H1 completa con apertura nella sessione settimanale generica New York. Generare il segnale alla chiusura H1. Il solo fill consentito è all'open della H1 completa e tradabile immediatamente successiva; se manca la continuità di un'ora o la prossima barra non è tradabile, annullare l'ordine e registrarne il motivo, senza ritardarlo. Resettare la storia degli indicatori dopo qualsiasi discontinuità temporale, incluse le chiusure settimanali. Non creare barre, prezzi, segnali o fill durante le lacune. Una posizione aperta resta finanziata e invariata durante una chiusura o lacuna, senza stop artificiali; rivalutarla solo quando torna un H1 tradabile e applicare l'uscita segnalata al successivo open contiguo. La durata massima conta H1 completi/tradabili osservati. Il P&L usa fill osservati; drawdown su equity di chiusura H1 al netto del costo stimato di liquidazione. Le escursioni intrahour o durante lacune prive di OHLC non sono osservabili e saranno indicate come limite.
- **Modello FX:** EURUSD Bid HistData; conto simulato USD 10.000; solo acquisti/vendite long EUR finanziati dalla liquidità disponibile; una posizione alla volta; quantità arrotondata per difetto a incrementi di 1.000 EUR; nessuna leva, short, margine, swap, interesse o broker collegato. La quantità usa il cash USD residuo; i vincoli impediscono saldo negativo. Buy al Bid open + spread totale + slippage per lato (Ask modellato); sell al Bid disponibile − slippage; commissione per ogni lato su EUR scambiati. Spread applicato una sola volta nel round trip. Base: 1,0 pip totale, 0,3 pip slippage per lato, $3,50 per 100.000 EUR per lato. Stress: 2,0 pip, 0,6 pip per lato, $7,00 per 100.000 EUR per lato. Pip EURUSD = 0,0001. Costi ipotizzati, non storici né certificati da broker. Le posizioni finali sono liquidate all'ultimo close H1 osservato del periodo.
- **Benchmark e metriche:** liquidità USD a rendimento/costi/drawdown zero; EUR buy-and-hold con lo stesso capitale, sizing, sessione e costi, acquistato al primo open e liquidato all'ultimo close del periodo. Per strategia e costo: P&L e rendimento netto non annualizzato, max drawdown su equity di chiusura H1, PF, expectancy, win rate, trade completati, esposizione sui soli H1 osservati tradabili, durata wall-clock e barre H1 osservate, costi totali, concentrazione top-1/top-3 dei trade vincenti e differenza in punti percentuali dai benchmark. Registrare ordini annullati/rifiutati e riconciliare costi, trade e cash.
- **EXP-007 — Trend continuation:** ipotesi: una chiusura sopra il massimo dei precedenti H1 completi contigui può indicare persistenza direzionale. Ingresso long al successivo open contiguo; uscita quando la chiusura scende sotto il minimo dei precedenti H1 di uscita oppure al time-stop, sempre al successivo open contiguo. Configurazioni: C24 (breakout 24, uscita 12, massimo 168 barre); C48 (breakout 48, uscita 24, massimo 168). Nessun altro parametro. Può fallire in range, falsi breakout e inversioni rapide.
- **EXP-008 — Mean reversion:** ipotesi: un RSI breve in ipervenduto può segnalare un rimbalzo verso la media. RSI aritmetico su variazioni close-to-close delle ultime N barre contigue; ingresso long a RSI ≤10, uscita a RSI ≥50 o dopo 24 barre in posizione; ordini al successivo open contiguo. Configurazioni: R2_10 (N=2) e R3_10 (N=3). Può fallire in trend persistenti al ribasso, shock informativi e quando i costi superano il rimbalzo.
- **EXP-009 — Volatility breakout:** ipotesi: un breakout dopo compressione del true range può segnalare espansione persistente. Per la barra t: media TR delle sei barre precedenti ≤0,65 × media TR delle 24 barre immediatamente precedenti a quelle sei, e close[t] > massimo high delle precedenti L barre; ingresso al successivo open contiguo. Uscita quando close scende sotto il minimo low delle precedenti sei barre o dopo 24 barre; uscita al successivo open. Configurazioni identiche salvo L: C12 e C24. Nessun volume: il campo HistData non è volume di mercato affidabile. Può fallire in falsi breakout, compressioni senza espansione e rientri rapidi.
- **Selezione preregistrata:** massimo sei configurazioni, due per famiglia. Sviluppo 2018–2020 con capitale iniziale indipendente $10.000 per configurazione e scenario. Una configurazione supera lo sviluppo soltanto con ≥30 trade completati in entrambi gli scenari, rendimento netto >0 in entrambi, PF >1 in entrambi e max DD base inferiore al buy-and-hold base. Massimo una per famiglia; se entrambe passano, ordinare per rendimento stress decrescente, max DD stress crescente e poi ID alfabetico. Nessuna promozione automatica del migliore se non supera tutti i gate.
- **Validazione preregistrata:** una sola valutazione 2021–2022 delle configurazioni selezionate, nuovo capitale $10.000 e nessuna posizione trasferita. Warm-up solo causale e storia azzerata alle discontinuità. Candidata preliminare soltanto con ≥30 trade, rendimento >0 e PF >1 in entrambi i costi e max DD sotto buy-and-hold in entrambi; sotto 30 = INCONCLUDENTE, altrimenti gate economico fallito = SCARTATA. Riportare stabilità contro sviluppo e concentrazione top-1/top-3. 30 trade è un minimo operativo, non significatività statistica. Nessuna dichiarazione di profittabilità definitiva.
- **Protocollo congelato prima dei risultati:** il percorso viene eseguito una volta con `python -B backtest.py --experiment TRL-008-F --phase complete --dataset-dir data/histdata/EURUSD/M1 --output data/histdata/EURUSD/TRL-008-F-results.json`. Il file JSON locale è dettaglio riproducibile dei risultati, non un registro concorrente; è ignorato da Git insieme ai dati. Prima di tale comando: suite tecnica 53/53 superata; loader completo 2018–2022 ha prodotto 28.381 H1 eleggibili (5.715, 6.031, 5.831, 5.023, 5.781 per anno). Nessuna metrica o rendimento strategico è stato calcolato. Questo protocollo, il codice e i test saranno committati localmente prima della prima esecuzione economica; nessun push perché i diritti HistData e la pubblicazione dei derivati restano non chiariti.

### Esito dell'esecuzione preregistrata — 2026-11-06

- **Congelamento e comando:** protocollo, parser, motore e test registrati prima dei rendimenti nel commit locale `f2b00cf86982e715f286ef399140ff3a6524ebbb` (`research: freeze TRL-008-F EURUSD protocol`). Il comando congelato è stato eseguito una sola volta. File dettagliato locale, ignorato da Git: `data/histdata/EURUSD/TRL-008-F-results.json`, 7.883.055 byte, SHA-256 `2606451ddbffb50b9ab9d4cd1510729325dd2b39b35f6aafeb6e9786db0ce56b`. Gli hash del motore e parser nel risultato coincidono con i file correnti (`backtest.py` `d8c5823b22419e557ba3af31099d6dc69e6a44b66b65114d989164badef8b7b3`; `histdata.py` `d8ed15036273d7afd1f47dd81b4d8da2a209a290d5052072e37d0500faf2a681`).
- **Perimetro dati effettivamente caricato:** soltanto gli archivi 2018–2022; 28.381 H1 eleggibili, di cui 17.577 sviluppo e 10.804 validazione. I cinque archivi caricati corrispondono ai nomi, dimensioni e hash già registrati nella verifica dati TRL-008-R. Il file 2023 resta escluso e invariato (2.998.620 byte; SHA-256 `27ddb7cdcb73958f34917e558141b8449b55381b220ec3f52868c61d69160d04`); non compare nel risultato. Nessun dato 2024–2025 è stato aperto.
- **Benchmark e riferimento liquidità:** sviluppo, capitale USD 10.000, EUR buy-and-hold: base +1,5968% (max DD 14,5380%, costi $1,84), stress +1,5784% (14,5406%, $3,68). Liquidità: rendimento e drawdown 0%. Il benchmark di validazione 2021–2022 è stato calcolato come comparatore fisso: base −12,2416% (max DD 22,2227%, costi $1,84), stress −12,2600% (22,2267%, $3,68). Nessuna strategia candidata è stata valutata in validazione: zero configurazioni ammesse e zero backtest di strategia 2021–2022. Il JSON indica `validation.opened=false` per i candidati e contiene i due soli record del benchmark di riferimento.

| Ipotesi/configurazione | Rendimento netto base/stress | Max DD base/stress | Trade base/stress | PF base/stress | Costi USD base/stress | Decisione sviluppo |
|---|---:|---:|---:|---:|---:|---|
| EXP-007 C24 | −1,2605% / −2,7164% | 6,9621% / 8,0122% | 80 / 80 | 0,9060 / 0,8107 | 145,59 / 291,18 | Esclusa: rendimento e PF non superano i gate |
| EXP-007 C48 | +1,9028% / +1,2329% | 4,9676% / 5,2433% | 22 / 22 | 1,3029 / 1,1885 | 40,94 / 81,42 | Esclusa: meno di 30 trade per scenario |
| EXP-008 R2_10 | −27,7467% / −49,4829% | 29,2401% / 50,0316% | 1.953 / 1.953 | 0,6948 / 0,4494 | 3.082,69 / 5.120,72 | Esclusa: rendimento, PF e drawdown non superano i gate |
| EXP-008 R3_10 | −12,9294% / −29,2117% | 15,7202% / 30,2770% | 1.101 / 1.101 | 0,7904 / 0,5451 | 1.926,02 / 3.424,24 | Esclusa: rendimento e PF non superano i gate; DD base peggiore del benchmark |
| EXP-009 C12 | −4,2992% / −5,1272% | 4,7722% / 5,5819% | 45 / 45 | 0,4263 / 0,3686 | 82,80 / 165,60 | Esclusa: rendimento e PF non superano i gate |
| EXP-009 C24 | −0,0189% / −0,2670% | 1,0618% / 1,2524% | 12 / 12 | 0,9890 / 0,8550 | 22,77 / 45,08 | Esclusa: trade insufficienti, rendimento stress negativo e PF stress ≤1 |

- **Selezione, esecuzioni e contabilità:** nessuna delle sei configurazioni supera tutti i criteri congelati; selezione EXP-007/008/009 vuota e validazione di strategie non aperta. EXP-007 C48 è positiva nei due scenari ma resta sotto la soglia di trade e ha concentrazione elevata: i tre trade vincenti maggiori rappresentano l'88,27% del P&L vincente base e l'88,84% stress. Tutti gli ordini rifiutati sono annullamenti per barra non contigua, senza esecuzione ritardata: EXP-008 R2_10 ne registra 176 per scenario (91 BUY, 85 SELL), R3_10 89 (40 BUY, 49 SELL); nessun rifiuto inatteso per insufficienza di liquidità. Una riconciliazione indipendente dei 16 record numerici (12 run strategici di sviluppo, 2 benchmark di sviluppo, 2 benchmark di validazione) conferma conteggi trade, prezzi di riferimento/fill, spread, slippage e commissioni, P&L, costi, saldo finale non negativo, zero posizione finale e fill a un'ora dal timestamp convenzionale della barra segnale. Tutti i 16 record superano i controlli.
- **Limiti misurati:** feed HistData Bid-only; spread/Ask, slippage e commissioni sono ipotesi congelate e non ricostruzioni storiche di un broker. Nessuno swap/interesse, leva o short. Le lacune di feed e la sessione settimanale generica condizionano gli esiti; movimenti intrahour o durante assenze non sono osservabili. La metrica di esposizione dell'equity curve esclude la barra finale nei benchmark liquidati al close: il buy-and-hold risulta 99,99% invece del 100% della finestra (uno H1 su 17.577 in sviluppo e uno su 10.804 in validazione); rendimenti, P&L e drawdown non dipendono da tale conteggio. I diritti di redistribuzione dei dati e pubblicazione dei derivati restano non chiariti: risultato e aggiornamento sono locali, nessun push eseguito.
- **Esito:** ciclo di sviluppo completato secondo i gate; **nessuna candidata preliminare**, nessuna validazione di strategia e nessuna evidenza di vantaggio riproducibile. I numeri sono unicamente risultati di backtest storico con costi simulati, non paper trading né profitti reali. Test finale 2024–2025 chiuso; paper trading non avviato. **STOP TRL-008-F.**


## TRL-009 — protocollo congelato prima della valutazione economica

### Stato iniziale e perimetro

- **Ordine:** TRL-009, seconda campagna EURUSD; checkpoint 2026-11-07. Workspace canonico `E:\EA Tester`; repository `https://github.com/bobbonauta/trading-research-lab`; branch `main`; HEAD locale iniziale `d1e15e3d9667c3b9636856fad455d207ae0c8c7c`; ref locale `origin/main` `8d7b66ae2e5dbcd9166ef9c30464b240b6dfd1bc`; due commit TRL-008-F locali avanti al ref. All'avvio era già presente una modifica non committata a `backtest.py` (75 aggiunte/18 rimozioni); è stata preservata e completata, senza reset o checkout distruttivi.
- I commit TRL-008-F `f2b00cf86982e715f286ef399140ff3a6524ebbb` e `d1e15e3d9667c3b9636856fad455d207ae0c8c7c` restano invariati. EXP-007/008/009 e i relativi risultati non vengono rieseguiti né modificati.
- La suite esistente prima degli interventi era 53/53. Le versioni tecniche usate in questa campagna sono Python 3.11.5, sola libreria standard, e il motore già presente in `backtest.py`; non è stato installato alcun pacchetto o servizio.

### Dati e qualità

HistData EURUSD M1 Bid, timestamp della sorgente in EST fisso UTC−05:00 e conversione a UTC. Il parser esistente `histdata.py` legge Generic ASCII e MetaTrader; il motore usa ASCII per il 2020 come nel ciclo canonico precedente e MetaTrader per gli altri anni. Un archivio MetaTrader 2020 aggiuntivo è rimasto inutilizzato. Non sono stati aperti né letti i dati 2023 o 2024–2025.

| Anno | Archivio usato / membro CSV | Byte | SHA-256 | CRC ZIP | M1 unici | H1 completi / eleggibili |
|---|---|---:|---|---|---:|---:|
| 2018 | `HISTDATA_COM_MT_EURUSD_M12018.zip` / `DAT_MT_EURUSD_M1_2018.csv` | 3.537.629 | `5a4a822a9b6df1658b721524ed7b22a8fd4d2726d2baa066876eb9194fb2fe3c` | OK | 372.607 | 5.742 / 5.715 |
| 2019 | `HISTDATA_COM_MT_EURUSD_M12019.zip` / `DAT_MT_EURUSD_M1_2019.csv` | 3.223.957 | `879429a0fd3009f914239addd1468dad1648a5c9bac2d8990aaf76ed215d3669` | OK | 372.470 | 6.060 / 6.031 |
| 2020 | `HISTDATA_COM_ASCII_EURUSD_M12020.zip` / `DAT_ASCII_EURUSD_M1_2020.csv` | 3.420.002 | `38efbafce27f0e15df0006cc413cc02a68a18cada4f3b99e9afd42e17dd2ff2c` | OK | 372.275 | 5.859 / 5.831 |
| 2021 | `HISTDATA_COM_MT_EURUSD_M12021.zip` / `DAT_MT_EURUSD_M1_2021.csv` | 3.376.796 | `4c5906910544dc5d76a668a59f9cccf6c19f732c08a1f058979503ce588bbe46` | OK | 369.442 | 5.034 / 5.023 |
| 2022 | `HISTDATA_COM_MT_EURUSD_M12022.zip` / `DAT_MT_EURUSD_M1_2022.csv` | 3.652.952 | `03de1ad1a9a84a7b68cd57d15fb33b31a31fdb13e3dd6cc15109c5665243d082` | OK | 372.805 | 5.809 / 5.781 |

Il controllo corrente ha riaperto soltanto questi cinque ZIP: ZIP CRC valido; parser con schema, timestamp, OHLC, ordine e duplicati validi; aggregazione H1 solo da 60 M1 unici consecutivi. Le righe duplicate identiche vengono deduplicate logicamente, non scritte nei file originali. Totale 1.859.599 M1 unici, 28.504 H1 completi e 28.381 H1 ammessi dal calendario generico già usato (2018–2020: 17.577; 2021–2022: 10.804). I 123 bucket incompleti o esterni alla sessione non diventano barre.

Il calendario esistente usa domenica 17:00–venerdì 17:00 `America/New_York` con `zoneinfo`. Sono state osservate 1.550 transizioni H1 non contigue diverse dalla chiusura settimanale riconosciuta: comprendono festività e assenze del feed, non vengono interpolate né eliminate. Un gap annulla l'ordine pendente e azzera la storia degli indicatori; l'eventuale posizione resta aperta e il primo OHLC successivo applica stop e gap-fill. La storia degli indicatori attraversa solo la normale chiusura da venerdì 16:00 a domenica 17:00–18:00 New York, incluse le transizioni DST. Il feed resta Bid-only e il calendario non certifica gli orari di un broker.

### Specifiche congelate

- **Finestre:** sviluppo 2018-01-01–2020-12-31; validazione cronologica 2021-01-01–2022-12-31 soltanto per configurazioni selezionate; 2023 escluso per la qualità già registrata; 2024–2025 non apribile in questo ordine. Ogni simulazione riparte flat con USD 10.000.
- **Costi:** base spread totale 1,0 pip, slippage 0,3 pip per lato e commissione USD 3,50 per 100.000 EUR per lato. Stress: ogni componente raddoppiata. Sono ipotesi fisse, non costi storici o quotazioni di broker.
- **Rischio e sizing condivisi:** una sola posizione; rischio budget 0,5% dell'equity includendo stop e costi stimati; esposizione nozionale iniziale massima 0,5× l'equity; step 1.000 EUR; limite operativo 1:1. Le posizioni long sono finanziate dal conto USD. Per gli short il ricavato resta collaterale contro la passività EUR e si addebita un proxy di finanziamento ACT/365 sul nozionale USD d'ingresso: 5% annuo base e 10% stress. Non esiste un tasso storico HistData/broker verificato; tale costo è solo un'assunzione di modello.
- **EXP-010 — sistema EMA/Stocastico/MACD:** prezzo Close; EMA 21/81/200 ricorsiva `alpha=2/(N+1)` con seed SMA; MACD EMA 12−26 e signal EMA 9, anch'essa inizializzata con SMA. Stocastico lento 10,3,5: %K grezza su 10 high/low, linea principale SMA(5) e linea signal SMA(3); solo la principale definisce lo stato. Assunzione sperimentale fissa per le soglie non documentate: BUY con principale ≥80 (sovracomprato), SELL ≤20 (ipervenduto). EMA21/81 e MACD devono incrociare nella stessa direzione sulla medesima H1 chiusa e la soglia stocastica deve essere presente sulla medesima barra. EMA200 classifica forte/debole senza filtrare gli ingressi. Regole indicatori coerenti con le convenzioni documentate di [MetaQuotes iMA](https://www.mql5.com/en/docs/indicators/ima), [iStochastic](https://www.mql5.com/en/docs/indicators/IStochastic) e [iMACD](https://www.mql5.com/en/docs/indicators/imacd).
- **EXP-010 A:** stop iniziale 2×ATR14 della barra segnale; take-profit 3×ATR14; stop temporale dopo 168 H1 osservate; uscita anche su segnale composito opposto. **EXP-010 B:** stesso ingresso e stop iniziale 2×ATR14; trailing a 3×ATR14, aggiornato dopo ogni barra chiusa sulla massima/minima favorevole; nessun target fisso; stesso stop temporale e uscita opposta. ATR usa true range disponibile alla chiusura. Nessun parametro viene adattato ai risultati.
- **EXP-011 LONDON:** range delle H1 complete con ora iniziale locale 00–07 Europe/London; breakout alla chiusura delle H1 iniziali 08–10; stop sul bordo opposto del range; uscita segnalata dalla barra iniziale 11 e fill al successivo open contiguo (12 o successivo osservabile); al massimo un tentativo per data London.
- **EXP-011 NEW_YORK:** range formato dalle H1 complete con ora iniziale 08–11 Europe/London, utilizzabili solo dopo la chiusura del range e prima del segnale; breakout sulle H1 iniziali 08–10 America/New_York; stop sul bordo opposto del range London; uscita segnalata all'ora NY 11 e fill al successivo open contiguo; un tentativo per data NY. Sono orologi di laboratorio con DST IANA, non orari certificati di una venue; date senza range completo vengono saltate.
- **EXP-012 SHOCK_2 / SHOCK_3:** true range H1 corrente almeno 2× o 3× la mediana dei 48 true range precedenti. Candela ribassista con close nel 20% inferiore → BUY; rialzista nel 20% superiore → SELL. Stop iniziale 1,5×ATR14 calcolato esclusivamente sulle 14 barre precedenti; target al midpoint della candela shock; time-stop dopo 12 barre osservate. È una reversione di shock, distinta dal breakout di compressione EXP-009.
- **Esecuzioni condivise:** il segnale si forma a barra chiusa e l'ordine entra/esce al successivo open H1 contiguo; ordini pendenti cancellati ai gap, senza ritardo. Stop e target sono verificati sugli OHLC Bid H1. Per gli short, Ask di modello = Bid + spread. Se stop e target risultano entrambi toccati nella stessa barra, prevale lo stop. Gap oltre lo stop: fill al primo open osservato con slippage; stop intrabar: fill al livello con slippage. Target limit al livello senza miglioramento favorevole (commissione e spread Ask restano applicabili). Nessuna barra viene inventata. Finanziamento short pro-rata fino al tempo di uscita; per uno stop intrabar l'addebito è prudenzialmente portato alla chiusura H1. Liquidazione short se l'esposizione mark-to-market supera 1:1; posizione residua liquidata all'ultimo close osservato.
- **Benchmark:** liquidità USD a rendimento e drawdown zero. Benchmark direzionali statici long e short EURUSD al 50% dell'equity, primo segnale sulla prima barra e fill al primo open successivo contiguo; liquidazione all'ultimo close e stesso modello di costi. Il benchmark short include il finanziamento scenario-specifico.
- **Numero tentativi:** esattamente sei configurazioni — EXP-010 A/B, EXP-011 LONDON/NEW_YORK, EXP-012 SHOCK_2/SHOCK_3; 12 valutazioni sviluppo contando base/stress. Nessuna variante successiva è ammessa.
- **Selezione sviluppo:** per ciascuna configurazione: almeno 30 trade completati in entrambi i costi, rendimento netto positivo e PF >1 in entrambi, riconciliazione tecnica/contabile superata, DD base minore del più basso DD tra benchmark long e short base. Al massimo una configurazione per famiglia: rendimento netto stress maggiore, poi DD stress minore, poi ID. Se nessuna passa, la validazione delle strategie non si apre.
- **Validazione:** selezione registrata nel registro e committata prima di aprire i file 2021–2022. Soltanto gli ID selezionati vengono simulati una volta, in entrambi i costi, con nuovo capitale USD 10.000 e warm-up causale sviluppo. Gate: ≥30 trade in entrambi gli scenari, rendimento positivo e PF >1 in entrambi, riconciliazione superata, DD inferiore ai benchmark direzionali long e short in entrambi i costi. Campione insufficiente = INCONCLUDENTE; altrimenti gate economico fallito = SCARTATA; gate completo = CANDIDATA PRELIMINARE. 30 trade non significano significatività statistica. Il periodo non è un holdout cieco a livello di progetto.

### Esecuzione, registro e confini

- Prima del risultato economico si congelano questo protocollo, codice e test con commit locale; poi si esegue solo lo sviluppo e si registra/committa la selezione prima della fase di validazione. Il comando di sviluppo è `python -B backtest.py --experiment TRL-009 --phase development --dataset-dir data/histdata/EURUSD/M1 --output data/histdata/EURUSD/TRL-009-development.json`. Il file JSON resta locale/ignorato e contiene record trade-level.
- La validazione, se selezionata, si avvia solo dopo il commit dello sviluppo: `python -B backtest.py --experiment TRL-009 --phase validation --dataset-dir data/histdata/EURUSD/M1 --development-results data/histdata/EURUSD/TRL-009-development.json --output data/histdata/EURUSD/TRL-009-validation.json`.
- Controlli tecnici sintetici aggiunti al solo `test_backtest.py`: short, costi e funding, limite nozionale, fill di stop/target e gap, priorità stop, retention/reset della storia, orari e DST, regole EXP-010/011/012, warm-up causale e gate di selezione. Questi controlli non sono rendimenti di mercato.
- I diritti di redistribuzione HistData e dei risultati derivati non sono stati accertati. Dataset e JSON restano esclusi da Git; nessun push sarà eseguito con contenuti o commit che li includono. Nessun conto, demo, paper trading, servizio, 2023 o test finale è autorizzato da questo ciclo.


### Esito sviluppo e selezione TRL-009 — 2026-11-07

- Protocollo, motore e test congelati prima dei risultati nel commit locale 44c8255476866b955de03c5397ac592e225d893a. Suite: 65/65 test superati. Hash motore: 705b204284e2b1dd72b652e3904238f6f8bc9f994c7f4610112964e449bb1445; hash parser histdata.py: d8ed15036273d7afd1f47dd81b4d8da2a209a290d5052072e37d0500faf2a681.
- Comando congelato: python -B backtest.py --experiment TRL-009 --phase development --dataset-dir data/histdata/EURUSD/M1 --output data/histdata/EURUSD/TRL-009-development.json. Il primo avvio ha completato il calcolo ma Windows ha negato la scrittura finale del JSON; lo stesso comando e gli stessi input congelati sono stati rieseguiti per salvare l'artefatto. JSON locale ignorato da Git: 3.207.942 byte, SHA-256 5613da02574b67028d12fcb85f88654fc48206285f5343756adef783cd1ef492. Gli hash motore e parser nel risultato corrispondono ai file congelati.
- Dati effettivamente aperti: soltanto 2018–2020, 17.577 barre H1 eleggibili; 6 configurazioni, 12 corse strategiche (base/stress) e 4 confronti benchmark. I flag nel risultato confermano che 2021–2022, 2023 e 2024–2025 non sono stati aperti.
  | Anno | Archivio usato | Byte | SHA-256 |
  |---|---|---:|---|
  | 2018 | HISTDATA_COM_MT_EURUSD_M12018.zip | 3.537.629 | 5a4a822a9b6df1658b721524ed7b22a8fd4d2726d2baa066876eb9194fb2fe3c |
  | 2019 | HISTDATA_COM_MT_EURUSD_M12019.zip | 3.223.957 | 879429a0fd3009f914239addd1468dad1648a5c9bac2d8990aaf76ed215d3669 |
  | 2020 | HISTDATA_COM_ASCII_EURUSD_M12020.zip | 3.420.002 | 38efbafce27f0e15df0006cc413cc02a68a18cada4f3b99e9afd42e17dd2ff2c |
- Risultati storici di sviluppo: capitale USD 10.000; rendimenti non annualizzati. Costi base/stress sono assunzioni congelate, non quotazioni storiche. DD indica drawdown massimo.
  | Configurazione | Rendimento netto % B/S | DD massimo % B/S | Trade B/S | PF B/S | Win rate % B/S | Expectancy USD/trade B/S | Costi USD B/S |
  |---|---:|---:|---:|---:|---:|---:|---:|
  | EXP-010 A | 0.000 / 0.000 | 0.000 / 0.000 | 0 / 0 | n.d. / n.d. | n.d. / n.d. | n.d. / n.d. | 0.00 / 0.00 |
  | EXP-010 B | 0.000 / 0.000 | 0.000 / 0.000 | 0 / 0 | n.d. / n.d. | n.d. / n.d. | n.d. / n.d. | 0.00 / 0.00 |
  | EXP-011 LONDON | -3.932 / -7.247 | 4.190 / 7.402 | 361 / 361 | 0.653 / 0.446 | 39.06 / 31.58 | -1.09 / -2.01 | 338.38 / 652.15 |
  | EXP-011 NEW_YORK | -9.511 / -14.046 | 9.530 / 14.057 | 532 / 532 | 0.555 / 0.408 | 40.04 / 34.02 | -1.79 / -2.64 | 482.94 / 944.45 |
  | EXP-012 SHOCK_2 | -2.021 / -3.725 | 2.497 / 4.160 | 194 / 197 | 0.688 / 0.485 | 55.67 / 52.79 | -1.04 / -1.89 | 179.19 / 360.47 |
  | EXP-012 SHOCK_3 | -1.453 / -2.080 | 1.664 / 2.282 | 65 / 66 | 0.489 / 0.358 | 38.46 / 33.33 | -2.24 / -3.15 | 64.18 / 129.43 |
- Benchmark direzionali al 50% dell'equity: long EURUSD base +0.8116% (DD 7.4197%, costi USD 0.92), stress +0.8024% (DD 7.4204%, costi USD 1.84). Short EURUSD base -8.0355% (DD 9.6037%, costi USD 721.47), stress -15.2503% (DD 15.8148%, costi USD 1,442.95); costi short comprensivi del finanziamento ipotizzato al 5%/10% annuo.
- Risultati direzionali netti in USD (P&L e trade): EXP-010 A/B non hanno generato ingressi. LONDON: long -268.82 (195) base, -446.29 (195) stress; short -124.38 (166), -278.43 (166). NEW_YORK: long -526.95 (248), -732.54 (248); short -424.20 (284), -672.03 (284). SHOCK_2: long -116.81 (91), -194.43 (91); short -85.29 (103), -178.03 (106). SHOCK_3: long -82.60 (29), -99.48 (29); short -62.67 (36), -108.52 (37). Finanziamento short delle quattro configurazioni operative, base/stress: USD 9.25/17.81, 16.27/31.81, 13.43/23.43, 7.14/13.51.
- Concentrazione dei trade vincenti, quota top-1/top-3 in % base/stress: LONDON 5.18/11.76 e 6.39/14.45; NEW_YORK 3.20/8.58 e 3.41/8.85; SHOCK_2 4.73/11.93 e 5.77/14.46; SHOCK_3 15.17/31.35 e 17.46/35.53. Queste statistiche riguardano solo lo sviluppo; EXP-010 è n.d. e nessun valore dimostra stabilità.
- Gate e decisione: tutte le 12 riconciliazioni contabili/tecniche passano; i trade sono chiusi. La massima esposizione osservata a chiusura è 0.5017x, sotto il limite operativo 1x. Nessuna configurazione supera i gate: EXP-010 A/B non raggiungono 30 trade; le altre hanno rendimento netto negativo e PF <1 in entrambi gli scenari; NEW_YORK fallisce anche il gate drawdown. selected_for_validation è vuoto. La validazione non è stata avviata e i file 2021–2022 sono rimasti chiusi.
- Esito: nessun candidato selezionato. I risultati sono backtest storici in-sample; non dimostrano né escludono un vantaggio fuori campione. Nessuna ottimizzazione dei parametri, paper trading o test finale. I diritti di redistribuzione HistData e dei derivati restano non verificati; dati grezzi e JSON non sono stati aggiunti a GitHub e non è stato eseguito push.


### TRL-009-R — diagnosi di EXP-010 (2026-11-07)

- **Stato iniziale:** workspace E:\EA Tester, branch main, HEAD f300c9b5b7e238845d2aea3ab6f62ffde2ca56bd, worktree pulito. I commit TRL-009 del protocollo (44c8255476866b955de03c5397ac592e225d893a) e dei risultati (f300c9b5b7e238845d2aea3ab6f62ffde2ca56bd) sono presenti. Nessun file di codice o risultato preesistente è stato sovrascritto.
- **Perimetro diagnostico:** parser e motore esistenti, barre EURUSD H1 eleggibili dello sviluppo 2018–2020 già disponibile; 17.577 barre totali e 17.576 barre sulle quali è possibile formare un segnale eseguibile al successivo open. Non sono stati caricati altri anni e non è stato avviato un backtest economico.
- **Conteggi della politica attualmente implementata:**
  | Condizione | Conteggio |
  |---|---:|
  | EMA21/EMA81 pronte entrambe | 1.924 barre |
  | Incrocio EMA rialzista / ribassista | 11 / 7 |
  | MACD 12/26 e signal 9 pronti | 4.927 barre |
  | Nuovo incrocio MACD rialzista / ribassista | 200 / 199 |
  | MACD main sopra / sotto signal | 2.630 / 2.297 barre pronte |
  | Stocastico main pronto | 10.356 barre |
  | Stocastico main >=80 / <=20 | 1.521 / 1.579 |
  | EMA200 pronta; close sopra / sotto / uguale | 395; 119 / 276 / 0 |
  | EMA cross e nuovo MACD cross nella stessa direzione e candela | 1 BUY / 0 SELL |
  | Politica EXP-010: segnali finali | 0 BUY / 0 SELL |
- **Collo di bottiglia esatto:** in backtest.py, make_trl009_policy calcola l'incrocio EMA e richiede inoltre un nuovo incrocio MACD sulla stessa barra (righe 1119–1140); poi applica Stocastico main >=80 al BUY o <=20 al SELL. Le 11/7 condizioni EMA si riducono a 1/0 per la coincidenza dei due nuovi incroci. Il solo caso coincidente è 2019-12-17 09:00 UTC: EMA21 1.11429761, EMA81 1.11427540, MACD main 0.000120064 sopra signal 0.000094846, Stocastico main 55.564, ATR14 0.0007357, EMA200 non pronta. Il successivo open era disponibile; il segnale è stato escluso dalla soglia BUY >=80. Il codice restituisce quindi None: non c'è un errore successivo di conversione segnale-ordine.
- **Conferma MACD alternativa, solo diagnostica:** ai cross EMA rialzisti il MACD main è sopra signal in 11/11 casi; ai cross EMA ribassisti è sotto signal in 6/7. Applicando anche le soglie Stocastiche già assunte dal codice si conterebbero 3 BUY e 2 SELL potenziali, ma non sono segnali approvati né una revisione testata: il metodo disponibile non definisce se la conferma richieda stato direzionale o un nuovo incrocio.
- **EMA200 e dati:** il codice usa EMA200 per etichettare forte/debole, non per filtrare ingressi (righe 1170–1179); non è la causa dei segnali zero. La cronologia H1 contiene 714 gap diversi dalla normale chiusura settimanale e 71 chiusure settimanali riconosciute. La regola congelata azzera gli indicatori dopo ogni gap non settimanale (righe 1068–1074); ciò limita la disponibilità, per esempio EMA200 è pronta su 395 sole barre, ma questa scelta di trattamento dei dati non è stata cambiata né è dimostrata come difetto di codice.
- **Propagazione e risultati originali:** il JSON TRL-009-development esistente registra per EXP-010 A e B, base e stress, 0 fill, 0 ordini respinti e 0 trade. La diagnosi diretta della politica restituisce 0 segnali. Il risultato economico originale e il suo hash restano invariati. Nessun confronto fra le due uscite è possibile senza ingressi. Non è stato applicato alcun backtest aggiuntivo.
- **Metodo storico vs implementazione:** il metodo ricordato dal proprietario non autorizza a presentare 80/20 come soglie storiche e non definisce se MACD significhi main sopra/sotto signal o nuovo incrocio. Mancano inoltre la linea Stocastico di riferimento (main o signal), i livelli numerici di ipercomprato/ipervenduto, la regola precisa di classificazione forte/debole e una regola di stop riproducibile. La specifica 10,3,5 ha anche convenzioni d'ordine dipendenti dalla piattaforma. La ricerca mirata nel workspace non ha trovato il grafico originale o un template della piattaforma; non è stata verificata alcuna corrispondenza visiva di simbolo, feed, timeframe, timestamp o indicatori.
- **Correzione e stato:** non è stato dimostrato un errore aritmetico, di indice, di barra o di propagazione correggibile senza scegliere una regola strategica mancante. Il requisito del nuovo incrocio MACD simultaneo e le soglie Stocastiche sono interpretazioni del protocollo implementato, non ricostruzioni accertate del metodo originale. EXP-010 e il suo backtest sono preservati; EXP-010-R1 non è stata definita perché le regole disponibili non bastano a congelare ingressi fedeli. Test eseguiti: suite esistente 65/65 superata. Non sono stati aggiunti test o infrastruttura. Stato della ricostruzione storica: NON VERIFICATO.
- **Limiti e chiusura:** senza specifica del proprietario e senza grafico originale non è possibile attribuire i parametri numerici al metodo storico né verificare l'equivalenza del feed. Nessun periodo 2021–2022, 2023 o 2024–2025 aperto; nessun trading reale/demo o paper trading. Diagnosi registrata senza push; STOP TRL-009-R.


### TRL-010 — correzione della continuità, protocollo congelato prima dei rerun

- **Stato iniziale:** 2026-11-07; workspace canonico `E:\EA Tester`; branch `main`; HEAD `5e6af380546d4c7cd673f7520ad1f7a1da96f4f4`; working tree iniziale pulito; branch locale avanti di cinque commit rispetto al riferimento locale `origin/main` `8d7b66ae2e5dbcd9166ef9c30464b240b6dfd1bc`. Nessun fetch o push. I risultati locali precedenti sono rimasti intatti: `TRL-008-F-results.json` 7.883.055 byte, SHA-256 `2606451ddbffb50b9ab9d4cd1510729325dd2b39b35f6aafeb6e9786db0ce56`; `TRL-009-development.json` 3.207.942 byte, SHA-256 `5613da02574b67028d12fcb85f88654fc48206285f5343756adef783cd1ef492`. Nessun nuovo risultato economico è stato calcolato al momento del freeze.
- **Causa radice accertata nel percorso HistData:** `load_histdata_m1_year_from_zip` converte l'EST fisso UTC−05:00 in UTC, deduplica solo righe M1 identiche e rifiuta conflitti/riordinamenti. `aggregate_histdata_m1` mantiene la regola congelata di aggregare H1 soltanto da 60 M1 uniche e consecutive; i bucket parziali restano esclusi, senza interpolazione. `run_backtest` azzerava il buffer dei segnali dopo le discontinuità non riconosciute dal callback settimanale. `make_trl009_policy` azzerava inoltre l'intero stato EMA/MACD/Stocastico/ATR dopo ogni salto non settimanale. EXP-011 e EXP-012 riducevano la propria storia al suffisso contiguo. La diagnosi precedente documenta 17.577 H1 eleggibili nello sviluppo 2018–2020, 714 discontinuità non settimanali e 71 chiusure settimanali riconosciute. Gli archivi originali e la regola di aggregazione non vengono modificati.
- **Qualificazione delle discontinuità:** la [FAQ ufficiale HistData](https://www.histdata.com/f-a-q/) dichiara che il dato gratuito non è garantito e che intervalli oltre un minuto possono essere normali in condizioni di basso volume. Non è possibile dedurre dal solo timestamp se un H1 escluso sia chiusura di mercato o interruzione del feed. Il ciclo tratta perciò come chiusura nota soltanto il normale intervallo FX weekend riconosciuto dal calendario IANA già presente; ogni altra assenza H1 è un'interruzione non verificata. Una verifica tecnica dei soli bucket e timestamp M1 2021–2022 è stata fatta per descrivere la qualità dei dati; non sono stati calcolati indicatori strategici, segnali o rendimenti su quegli anni.
- **Convenzione indicatori congelata:** gli indicatori sono basati sulle osservazioni, non sul tempo trascorso. EMA, MACD, Stocastico, ATR, RSI, Donchian e misure di volatilità avanzano soltanto sulle barre H1 complete effettivamente osservate. EMA/MACD non vengono reinizializzate dopo gap o weekend; il warm-up iniziale resta quello già definito. Le finestre mobili usano le precedenti barre H1 complete disponibili in ordine, senza inserire barre vuote o prezzi sintetici. EXP-011 continua a saltare la data quando manca una delle ore richieste per il range di sessione.
- **Convenzione segnali/esecuzioni congelata:** a ogni intervallo non contiguo gli ordini pendenti vengono cancellati e non sono ritardati. La storia osservata dei segnali non viene azzerata; nei runner EURUSD è limitata a 256 barre, con warm-up causale completo sulla prima barra di validazione. Una posizione aperta attraversa la normale chiusura weekend; sul primo H1 osservato restano applicabili gli OHLC e il fill gap-through già implementati. Se una posizione attraversa un gap non classificato come chiusura settimanale nota, la simulazione la liquida al primo open H1 tradabile osservato, applicando il modello costi congelato e registrando `data_gap_liquidation`. Questo fail-safe sui dati è autorizzato da TRL-010; non stima né inventa prezzi all'interno dell'interruzione. Regole di segnale, parametri, capitale, timeframe, stop, target, time-stop e costi delle strategie restano invariati.
- **Contabilità e benchmark:** ogni run TRL-008-F controlla indipendentemente trade, fill, costi, P&L, liquidazione finale, equity ed esposizione prima della selezione. TRL-009 conserva i gate contabili e verifica anche i benchmark. I benchmark buy-and-hold non generano esecuzioni durante i gap; rendimento e drawdown sono marcati soltanto sulle barre H1 osservate disponibili.
- **Runner e separazione temporale:** TRL-008-F è ora separato nei comandi `development` e `validation`, come già previsto per TRL-009. Lo sviluppo apre soltanto 2018–2020. Il risultato e la selezione vengono registrati e committati prima che il runner di validazione possa leggere 2021–2022; con lista selezionata vuota, il runner non apre tali anni. Il 2023 resta escluso e 2024–2025 resta chiuso. Si rieseguono esclusivamente le sei configurazioni TRL-008-F e le sei TRL-009, con costi base/stress e criteri originali invariati.
- **Classificazione del registro:** EXP-001–004 non sono interessati: usano il percorso Binance D1, che richiede una griglia UTC giornaliera completa, e non usano HistData H1 o il reset di storia in oggetto. EXP-005/006 restano bloccati al gate dati già registrato: è disponibile soltanto l'archivio BTCUSDT 4h di gennaio 2018; il set 2018–2023 e la griglia continua non sono verificati, quindi non vengono rieseguiti né sostituiti. EXP-007–012 sono interessati dal reset H1 e vengono rivalutati con le configurazioni originali.
- **Confronto Bradipo, sola lettura:** la documentazione canonica consultata distingue `MARKET_GAP` da `MISSING_DATA` e sconsiglia reset automatici della memoria dopo gap di mercato. È un riferimento metodologico; non sono stati eseguiti processi né copiati codice/dati, e nessun file Bradipo è stato modificato.
- **Controllo tecnico prima del freeze:** suite aggiornata con soli controlli indispensabili superata: 68/68 test, inclusi mantenimento della storia dopo gap, warm-up EMA200/MACD attraverso gap non settimanali, cancellazione degli ordini pendenti e liquidazione al primo open osservato dopo un gap sconosciuto. Nessun backtest economico è ancora stato lanciato. Gli output successivi restano locali e ignorati da Git; nessun push finché i diritti HistData e la pubblicabilità dei derivati restano non verificati.

#### Amendamento tecnico al controllo contabile — prima del rerun completo

- **Tentativo interrotto:** il primo runner di sviluppo TRL-008-F, eseguito dopo il freeze, si è fermato correttamente prima di creare il JSON completo su `EXP-008/R2_10/base`. Una riproduzione diagnostica isolata ha verificato: tutte le riconciliazioni P&L/costi/fill/equity superavano; il solo controllo fallito era il rapporto tra valore lordo (quantità × close Bid) e equity netta di liquidazione immediata. Al punto massimo il rapporto era `1.000050078132128`, con saldo cassa positivo `$0.03`; l'equity sottraeva i costi modellati per liquidare al close, mentre il numeratore lordo li ometteva. Non si è verificato saldo negativo né prestito. Il run interrotto non ha scritto né sovrascritto output; gli output originali conservano gli hash registrati sopra.
- **Correzione del solo gate contabile:** sostituire il confronto improprio con due invarianti: saldo cassa mai negativo per tutte le posizioni e rapporto mark-to-market massimo ≤1 per i risultati che includono short. Il rapporto lordo/equity resta riportato come diagnostica, anche quando supera lievemente 1 per i costi di liquidazione. La dimensione delle posizioni, il calcolo di equity, le commissioni, le esecuzioni e ogni regola strategica restano immutati.
- **Protocollo immutato:** questa correzione riguarda la definizione del controllo contabile, individuata per differenza tra numeratore e denominatore; non usa né modifica rendimenti o criteri di selezione. Prima del rerun completo, la modifica riceve un test mirato e un secondo commit locale. Se una delle invarianti contabili fallisce ancora, il ciclo si arresta senza selezione o validazione.

### TRL-010 — sviluppo corretto, confronto prima/dopo e selezione

- **Codice congelato prima dei rerun:** protocollo e continuità `86f36aee0b8ce650657912234010a5a9c9b1643a`; amendamento tecnico del gate contabile `86e5420` (committato prima dei rerun completi). Branch `main`, output locali ignorati da Git. Suite completa: 69/69 test superati.
- **Perimetro economico:** esclusivamente sviluppo 2018–2020, EURUSD H1 UTC da HistData M1 Bid; 17.577 barre H1 complete, 17.576 barre segnale. Capitale iniziale USD 10.000. Costi originali invariati: base spread 1 pip, slippage 0,3 pip/lato, commissione USD 3,50/100.000 EUR; stress doppio di tutte le componenti. TRL-009 mantiene financing annuo 5% base / 10% stress. Le annualità M1 caricate sono 2018 `5a4a822a9b6df1658b721524ed7b22a8fd4d2726d2baa066876eb9194fb2fe3c`, 2019 `879429a0fd3009f914239addd1468dad1648a5c9bac2d8990aaf76ed215d3669`, 2020 `38efbafce27f0e15df0006cc413cc02a68a18cada4f3b99e9afd42e17dd2ff2c` (hash completi anche nei JSON).
- **Contabilità:** tutte le 24 configurazioni-costo delle due campagne hanno superato P&L, fill, costi, cassa non negativa, equity terminale e vincoli contabili. Il rapporto lordo/equity resta diagnostico; il gate short mantiene il limite 1:1. Nessun risultato di validazione è stato aperto.
- **Lettura tabella:** B = costo base, S = stress; per ogni metrica la cella mostra `precedente→corretto` in ordine `B / S`. Gli “intenti d’ingresso” sono il conteggio riproducibile di entry fill più entry rifiutati/cancellati con reason strategica; non contano le valutazioni che restituiscono `None`. “Gap exit” è il numero di liquidazioni al primo open osservato nella versione corretta.

#### TRL-008-F — sei configurazioni

| Configurazione | Intenti ingresso B/S | Trade B/S | Rendimento netto % B/S | Profit factor B/S | Max drawdown % B/S | Costi USD B/S | Gap exit B/S (nuovi) | Gate non superati |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| EXP-007/C24 | 80→315 / 80→315 | 80→310 / 80→310 | -1.26→-10.42 / -2.72→-15.81 | 0.906→0.739 / 0.811→0.624 | 6.96→12.77 / 8.01→17.24 | 145.59→549.47 / 291.18→1048.80 | 178 / 178 | net return, profit factor |
| EXP-007/C48 | 22→207 / 22→207 | 22→204 / 22→204 | 1.90→-5.41 / 1.23→-8.47 | 1.303→0.834 / 1.188→0.751 | 4.97→11.29 / 5.24→12.58 | 40.94→371.68 / 81.42→725.88 | 154 / 154 | net return, profit factor |
| EXP-008/R2_10 | 2044→2291 / 2044→2291 | 1953→2180 / 1953→2180 | -27.75→-31.53 / -49.48→-53.66 | 0.695→0.663 / 0.449→0.416 | 29.24→32.45 / 50.03→53.78 | 3082.69→3364.67 / 5120.72→5484.58 | 227 / 227 | net return, profit factor, drawdown vs benchmark |
| EXP-008/R3_10 | 1141→1327 / 1141→1327 | 1101→1273 / 1101→1273 | -12.93→-14.79 / -29.21→-32.30 | 0.790→0.776 / 0.545→0.525 | 15.72→17.09 / 30.28→32.92 | 1926.02→2231.46 / 3424.24→3888.38 | 171 / 171 | net return, profit factor, drawdown vs benchmark |
| EXP-009/C12 | 45→190 / 45→190 | 45→186 / 45→186 | -4.30→-11.47 / -5.13→-14.47 | 0.426→0.549 / 0.369→0.464 | 4.77→12.86 / 5.58→15.39 | 82.80→327.52 / 165.60→632.50 | 44 / 44 | net return, profit factor |
| EXP-009/C24 | 12→91 / 12→91 | 12→90 / 12→90 | -0.02→-6.34 / -0.27→-7.99 | 0.989→0.555 / 0.855→0.478 | 1.06→6.90 / 1.25→8.51 | 22.77→162.61 / 45.08→322.00 | 17 / 17 | net return, profit factor |

- **Esito TRL-008-F:** nessuna configurazione ammessa. Tutte hanno rendimento netto non positivo in entrambe le ipotesi di costo e profit factor non superiore a 1; R2_10 e R3_10 falliscono inoltre il confronto del drawdown con buy-and-hold. I criteri originali non sono stati modificati.

#### TRL-009 — sei configurazioni

| Configurazione | Intenti ingresso B/S | Trade B/S | Rendimento netto % B/S | Profit factor B/S | Max drawdown % B/S | Costi USD B/S | Gap exit B/S (nuovi) | Gate non superati |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| EXP-010/A | 0→0 / 0→0 | 0→0 / 0→0 | 0.00→0.00 / 0.00→0.00 | NA→NA / NA→NA | 0.00→0.00 / 0.00→0.00 | 0.00→0.00 / 0.00→0.00 | 0 / 0 | trade count, net return, profit factor |
| EXP-010/B | 0→0 / 0→0 | 0→0 / 0→0 | 0.00→0.00 / 0.00→0.00 | NA→NA / NA→NA | 0.00→0.00 / 0.00→0.00 | 0.00→0.00 / 0.00→0.00 | 0 / 0 | trade count, net return, profit factor |
| EXP-011/LONDON | 362→363 / 362→363 | 361→362 / 361→362 | -3.93→-3.87 / -7.25→-7.18 | 0.653→0.656 / 0.446→0.449 | 4.19→4.13 / 7.40→7.33 | 338.38→339.30 / 652.15→654.45 | 1 / 1 | net return, profit factor |
| EXP-011/NEW_YORK | 533→534 / 533→534 | 532→533 / 532→533 | -9.51→-9.52 / -14.05→-14.06 | 0.555→0.554 / 0.408→0.408 | 9.53→9.54 / 14.06→14.07 | 482.94→483.86 / 944.45→946.29 | 1 / 1 | net return, profit factor, drawdown vs benchmarks |
| EXP-012/SHOCK_2 | 194→890 / 197→896 | 194→885 / 197→891 | -2.02→-10.91 / -3.72→-17.33 | 0.688→0.621 / 0.485→0.433 | 2.50→11.05 / 4.16→17.39 | 179.19→767.93 / 360.47→1485.71 | 67 / 64 | net return, profit factor, drawdown vs benchmarks |
| EXP-012/SHOCK_3 | 65→271 / 66→272 | 65→270 / 66→271 | -1.45→-3.78 / -2.08→-6.15 | 0.489→0.636 / 0.358→0.464 | 1.66→3.96 / 2.28→6.27 | 64.18→247.64 / 129.43→488.64 | 28 / 28 | net return, profit factor |

- **Esito TRL-009:** nessuna configurazione ammessa. Tutte falliscono rendimento netto positivo e profit factor >1 in entrambe le ipotesi di costo; EXP-010 A/B sono inoltre senza trade e sotto la numerosità minima; EXP-011 New York ed EXP-012 Shock 2 falliscono anche il drawdown relativo ai benchmark. I gate contabili passano in tutte le configurazioni.
- **Indicatori EXP-010:** disponibilità prima/corretta su 17.577 barre: EMA21/81 1,924→17,496; EMA200 395→17,377; MACD completo 4,927→17,543; Stocastico main 10,356→17,563; ATR14 pronto 17,562 barre. EMA21/81 ha prodotto 107/107 incroci rialzisti/ribassisti e MACD 707/707; la regola composta congelata ha prodotto 0 BUY e 0 SELL, quindi EXP-010 resta senza trade. La correzione aumenta la disponibilità degli indicatori ma non ricostruisce le regole storiche ambigue.

#### Artefatti, selezione e limiti

- **TRL-008-F nuovo JSON locale:** `data/histdata/EURUSD/TRL-010-TRL-008-F-development.json`; 11,601,131 byte; SHA-256 `52335ec9aa1becce97015d91c65e2a78fb674a84979397f0f03df4d72312c9dc`; engine SHA-256 `be2c3bbb97fbc1f995c1173a7aded644f5b15a1a5d3d9c7455b1b3dbe050e81f`. File escluso da Git tramite `.gitignore` (`data/`).
- **TRL-008-F selezione:** lista vuota. Di conseguenza la validazione 2021–2022 non è stata aperta; nessun benchmark o strategia è stato calcolato su quegli anni nel rerun. Il 2023 e il test 2024–2025 restano chiusi.
- **TRL-009 nuovo JSON locale:** `data/histdata/EURUSD/TRL-010-TRL-009-development.json`; 5,661,972 byte; SHA-256 `3e5dc3ebbb7fd3913e1cd02e9ac77507ca048f2da575bb60eb0740538b489092`; engine SHA-256 `be2c3bbb97fbc1f995c1173a7aded644f5b15a1a5d3d9c7455b1b3dbe050e81f`. File escluso da Git tramite `.gitignore` (`data/`).
- **TRL-009 selezione:** lista vuota. Di conseguenza la validazione 2021–2022 non è stata aperta; nessun benchmark o strategia è stato calcolato su quegli anni nel rerun. Il 2023 e il test 2024–2025 restano chiusi.
- **Output precedenti:** non sovrascritti; gli hash restano `TRL-008-F-results.json` `2606451ddbffb50b9ab9d4cd1510729325dd2b39b35f6aafeb6e9786db0ce56` e `TRL-009-development.json` `5613da02574b67028d12fcb85f88654fc48206285f5343756adef783cd1ef492`.
- **Esperimenti fuori dal rerun:** EXP-001–004 restano non coinvolti perché usano Binance D1 con griglia giornaliera completa e indipendente dal percorso HistData H1. EXP-005/006 restano bloccati per archivio BTCUSDT 4h incompleto; non sono stati sostituiti né rieseguiti.
- **Conclusione scientifica di sviluppo:** l’aumento della continuità e dei trade non ha prodotto evidenza che superi i criteri preregistrati: nessun candidato preliminare, nessuna validazione autorizzata dai gate e nessun paper trading. I risultati sono backtest storici simulati, non rendimenti osservati. I diritti di redistribuzione HistData e dei derivati restano irrisolti; nessun push.
- **Verifica della guardia di validazione:** dopo il commit della selezione vuota, entrambe le funzioni di validazione sono state invocate con un percorso dataset sentinella inesistente. TRL-008-F e TRL-009 hanno restituito zero run e `validation_opened=false`; il percorso è rimasto inesistente prima e dopo. Non sono stati caricati dati 2021–2022.

### EXP-013 — EA long-only adattivo per regime, protocollo congelato prima dei risultati

- **Ipotesi falsificabile:** BTCUSDT alterna fasi persistenti e fasi di rientro verso la media. Un EA che riconosce il regime con sole barre già chiuse e sceglie fra breakout e mean reversion può ridurre le entrate inappropriate rispetto all’uso permanente di una sola famiglia di segnali. L’ipotesi è respinta se non supera i gate in sviluppo e validazione.
- **Mercato e dati:** BTCUSDT Spot, barre giornaliere UTC, stesso archivio Binance Vision già verificato e stesso motore deterministico. Sviluppo 2018–2021; validazione 2022–2023; 2024–2025 resta test finale chiuso. Capitale simulato 10.000 USDT per finestra, una posizione long, capitale cash-only, vincoli Binance già registrati.
- **Regime causale:** alla chiusura della barra `t`, calcolare `ER20 = abs(C[t]-C[t-20]) / sum(abs(C[i]-C[i-1]) for i=t-19..t)`. Il regime trend è attivo quando `ER20 >= 0,35`, `EMA20 > EMA80` e `C[t] > EMA20`; le EMA usano esclusivamente le chiusure fino a `t`. Se il denominatore è zero, non si opera.
- **Modalità trend:** entrare alla prossima apertura se `C[t]` supera il massimo delle 20 barre precedenti. Quando una posizione è aperta e il regime corrente è trend, uscire alla prossima apertura se `C[t]` scende sotto il minimo delle 10 barre precedenti oppure dopo 40 barre detenute.
- **Modalità mean reversion:** quando il regime trend non è attivo, entrare alla prossima apertura se RSI(2) ≤ 10. Quando una posizione è aperta e il regime corrente non è trend, uscire alla prossima apertura se RSI(2) ≥ 50 oppure dopo 5 barre detenute. Non si aprono nuove posizioni mentre una posizione è aperta.
- **Adattamento e limiti:** il regime viene ricalcolato a ogni barra; non sono ammessi aggiornamenti dei parametri, ottimizzazione online, leva, short, prezzi sintetici o uso di dati futuri. L’adattamento è quindi una scelta causale fra due regole congelate, non una garanzia di profitto.
- **Costi e benchmark:** riutilizzare `BASE_COSTS` e `STRESS_COSTS` già congelati (10/2/3 bps e 20/4/6 bps) e il benchmark BTCUSDT buy-and-hold indipendente con gli stessi capitale, vincoli e costi.
- **Gate di sviluppo:** almeno 30 trade completati in entrambi gli scenari, rendimento netto positivo e profit factor >1 in entrambi, drawdown inferiore al buy-and-hold base. Solo se tutti passano si apre la stessa configurazione in validazione; la validazione usa esclusivamente la specifica qui sopra. Nessun paper trading o test finale è autorizzato da questo protocollo.
- **Esito sviluppo:** il runner congelato ha usato 1.461 barre 2018–2021 e 172 trade in ciascuno scenario. Base: rendimento netto `+41,19%`, profit factor `1,128`, max drawdown `77,58%`, costi `3.667,63 USDT`; stress: `−12,77%`, profit factor `0,952`, max drawdown `80,32%`, costi `5.504,16 USDT`. Buy-and-hold: `+236,02%` base e `+235,08%` stress. La contabilità è passata in entrambi i casi; falliscono rendimento positivo e profit factor nello stress, mentre il confronto drawdown passa. Classificazione `SCARTATA`; selezione vuota; validazione 2022–2023 non aperta.
- **Artefatto locale:** `data/binance/spot/monthly/klines/BTCUSDT/1d/EXP-013-development.json`, 396.065 byte, SHA-256 `071c27f1225dcf1783d2a5d4c17279e0a91ee4b5f8ae12efaec1d360f79abb60`; escluso da Git tramite `data/`. Il risultato è backtest storico, non paper trading.
- **Stato:** SCARTATA; nessun rendimento fuori campione calcolato.

### EXP-014 — EA adattivo selettivo, solo trend confermato

- **Ipotesi falsificabile:** il componente mean reversion di EXP-013 introduce costi e perdite nelle fasi non persistenti; un EA che usa lo stesso rilevatore di regime ma opera soltanto nel regime trend può conservare il movimento persistente e limitare il capitale esposto quando il regime non è confermato.
- **Regole congelate:** BTCUSDT Spot, 1d UTC, Binance Vision, sviluppo 2018–2021, validazione 2022–2023, test finale 2024–2025 chiuso. Regime trend `ER20 >= 0,35`, `EMA20 > EMA80`, `close > EMA20`; ingresso alla prossima apertura quando la chiusura supera il massimo delle 20 barre precedenti; uscita quando la chiusura scende sotto il minimo delle 10 barre precedenti oppure dopo 40 barre. Nessuna entrata mean reversion, nessuna posizione nei regimi non confermati.
- **Adattamento:** il regime viene ricalcolato su ogni barra chiusa; parametri, capitale, costi e vincoli restano fissi. Una posizione è long-only, cash-only e non usa prezzi futuri o leva.
- **Gate:** almeno 30 trade in entrambi gli scenari, rendimento netto positivo e profit factor >1 in base e stress, drawdown inferiore al buy-and-hold corrispondente. Se i gate passano, validare la stessa configurazione 2022–2023; altrimenti classificare `SCARTATA` o `INCONCLUSIVE` senza varianti correttive.
- **Esito sviluppo:** il runner congelato ha usato 1.461 barre 2018–2021. Base: rendimento netto `+254,87%`, profit factor `2,697`, max drawdown `45,00%`, costi `911,25 USDT`, 14 trade; stress: `+241,23%`, profit factor `2,603`, max drawdown `45,46%`, costi `1.779,42 USDT`, 14 trade. Buy-and-hold: `+236,02%` base e `+235,08%` stress. La contabilità passa in entrambi gli scenari; passano rendimento, profit factor e drawdown, ma fallisce il gate di almeno 30 trade.
- **Classificazione:** `INCONCLUSIVE`; selezione vuota e validazione 2022–2023 non aperta. Il rendimento osservato è un backtest storico di sviluppo, non paper trading e non prova di profitto futuro.
- **Artefatto locale:** `data/binance/spot/monthly/klines/BTCUSDT/1d/EXP-014-development.json`, 41.765 byte, SHA-256 `fc60bb5653da4b9076a63983a1f4d5acfe8b7340655a55b8818395355657097f`; escluso da Git tramite `data/`.

### EXP-015 — EA adattivo trend a ciclo rapido

- **Ipotesi falsificabile:** un ciclo trend più rapido, mantenendo un filtro di efficienza causale, può aumentare il numero di osservazioni indipendenti e catturare movimenti persistenti senza introdurre entrate mean-reversion. L'ipotesi è respinta se non supera i gate congelati in sviluppo e, se ammessa, in validazione.
- **Regole congelate:** BTCUSDT Spot, 1d UTC, Binance Vision, sviluppo 2018–2021, validazione 2022–2023, test finale 2024–2025 chiuso. Regime trend `ER10 >= 0,35`, `EMA10 > EMA40`, `close > EMA10`; ingresso alla prossima apertura quando la chiusura supera il massimo delle 10 barre precedenti; uscita quando la chiusura scende sotto il minimo delle 5 barre precedenti oppure dopo 20 barre. Nessuna entrata nei regimi non confermati.
- **Adattamento e vincoli:** l'ER e le EMA vengono ricalcolati a ogni chiusura usando soltanto barre osservate; parametri e costi non cambiano nel tempo. Una sola posizione long, cash-only, senza leva, short o prezzi futuri.
- **Gate:** almeno 30 trade completati in entrambi gli scenari, rendimento netto positivo e profit factor >1 in base e stress, drawdown inferiore al buy-and-hold corrispondente. Se i gate passano, validare una sola volta la stessa configurazione 2022–2023; altrimenti classificare `SCARTATA` o `INCONCLUSIVE` senza varianti correttive.
- **Esito sviluppo:** il runner congelato ha usato 1.461 barre 2018–2021. Base: rendimento netto `+308,89%`, profit factor `1,897`, max drawdown `40,47%`, costi `1.968,10 USDT`, 27 trade; stress: `+279,12%`, profit factor `1,831`, max drawdown `41,38%`, costi `3.747,68 USDT`, 27 trade. Buy-and-hold: `+236,02%` base e `+235,08%` stress. La contabilità passa in entrambi gli scenari; passano rendimento, profit factor e drawdown, ma fallisce il gate di almeno 30 trade.
- **Classificazione:** `INCONCLUSIVE`; selezione vuota e validazione 2022–2023 non aperta. I rendimenti sono backtest storici di sviluppo, non paper trading e non prova di profitto futuro.
- **Artefatto locale:** `data/binance/spot/monthly/klines/BTCUSDT/1d/EXP-015-development.json`, 70.563 byte, SHA-256 `7718e26f64b1eb5e1b901091bcb364b1b1d715ce20d598bcbe90f88d42ff8373`; escluso da Git tramite `data/`.

### EXP-016 — Breakout breve con espansione di volatilità

- **Ipotesi falsificabile:** un ingresso trend richiede non solo un breakout, ma anche un'espansione della vera escursione rispetto alla sua media recente; questa combinazione può ridurre i falsi segnali e mantenere un numero di trade sufficiente senza usare mean-reversion.
- **Regole congelate:** BTCUSDT Spot, 1d UTC, Binance Vision, sviluppo 2018–2021, validazione 2022–2023, test finale 2024–2025 chiuso. Regime `ER5 >= 0,35`, `EMA5 > EMA20`, `close > EMA5`; ingresso alla prossima apertura se la chiusura supera il massimo delle 5 barre precedenti e la vera escursione della barra è almeno 1,0 volte la media delle vere escursioni delle 20 barre precedenti. Uscita alla prossima apertura sotto il minimo delle 3 barre precedenti oppure dopo 10 barre.
- **Adattamento e vincoli:** regime e soglia di volatilità vengono ricalcolati causalmente a ogni barra chiusa; parametri, capitale e costi restano fissi. Una sola posizione long, cash-only, senza leva, short o prezzi futuri.
- **Gate:** almeno 30 trade completati in entrambi gli scenari, rendimento netto positivo e profit factor >1 in base e stress, drawdown inferiore al buy-and-hold corrispondente. Se i gate passano, validare una sola volta la stessa configurazione 2022–2023; altrimenti classificare `SCARTATA` o `INCONCLUSIVE` senza varianti correttive.
- **Esito sviluppo:** il runner congelato ha usato 1.461 barre 2018–2021 e 40 trade in ciascuno scenario. Base: rendimento netto `+341,70%`, profit factor `2,201`, max drawdown `23,61%`, costi `2.482,53 USDT`; stress: `+294,90%`, profit factor `2,078`, max drawdown `24,03%`, costi `4.623,87 USDT`. Buy-and-hold: `+236,02%` base e `+235,08%` stress. La contabilità passa e tutti i gate di sviluppo passano.
- **Selezione congelata:** `EXP-016/VOL_EXPANSION_ER5` ammessa alla sola validazione 2022–2023. Nessun test 2024–2025 o paper trading è aperto da questo risultato.
- **Artefatto locale:** `data/binance/spot/monthly/klines/BTCUSDT/1d/EXP-016-development.json`, 99.722 byte, SHA-256 `b43c5261cf4e6a9b314d0808069fabc637164a303a93203a63f11d7a8b4d0982`; escluso da Git tramite `data/`.

#### EXP-016 — esito validazione fuori campione

- **Finestra e dati:** 730 barre 2022–2023, con 1.461 barre di sviluppo usate soltanto come warm-up causale; capitale nuovo 10.000 USDT per scenario.
- **Esito:** base: rendimento netto `+5,77%`, profit factor `1,117`, max drawdown `39,76%`, costi `463,62 USDT`, 20 trade; stress: `+0,01%`, profit factor `1,0002`, max drawdown `41,01%`, costi `901,18 USDT`, 20 trade. Buy-and-hold: `−8,77%` base e `−9,02%` stress. La contabilità passa e i gate economici di rendimento, PF e drawdown passano, ma fallisce il gate di almeno 30 trade.
- **Classificazione:** `INCONCLUSIVE`; non è evidenza sufficiente di un vantaggio riproducibile, non viene aperto il test 2024–2025 e non viene avviato paper trading.
- **Artefatto locale:** `data/binance/spot/monthly/klines/BTCUSDT/1d/EXP-016-validation.json`, 55.416 byte, SHA-256 `045df9073c0f04a59d2a29529df5e7593e5a2041145124bdcd2c576aba831e11`; escluso da Git tramite `data/`.

### EXP-017 — Trasferimento cross-asset della politica EXP-016

- **Ipotesi falsificabile:** la politica di breakout con espansione di volatilità di EXP-016 può mantenere il comportamento economico su ETHUSDT senza alcun ritocco dei parametri; il trasferimento fallisce se i gate non passano nelle finestre ETH indipendenti.
- **Mercato e dati:** ETHUSDT Spot, barre 1d UTC, stessi archivi Binance Vision già verificati in `data/binance/spot/monthly/klines/ETHUSDT/1d`; sviluppo 2018–2021, validazione 2022–2023, test finale 2024–2025 chiuso. Nessun dato nuovo e nessuna modifica agli archivi.
- **Regole congelate:** identiche a EXP-016, senza ottimizzazione: `ER5 >= 0,35`, `EMA5 > EMA20`, `close > EMA5`, breakout sopra il massimo delle 5 barre precedenti con vera escursione almeno pari alla media delle 20 vere escursioni precedenti; uscita sotto il minimo delle 3 barre precedenti o dopo 10 barre. Long-only, cash-only, una posizione, costi base/stress invariati.
- **Gate:** almeno 30 trade completati in entrambi gli scenari, rendimento netto positivo e profit factor >1 in base e stress, drawdown inferiore al buy-and-hold ETH corrispondente. Se i gate di sviluppo passano, validare una sola volta 2022–2023; nessun test finale o paper trading.
- **Esito sviluppo:** il runner congelato ha usato 1.461 barre ETH 2018–2021 e 48 trade in ciascuno scenario. Base: rendimento netto `+294,53%`, profit factor `1,924`, max drawdown `56,58%`, costi `2.387,57 USDT`; stress: `+244,92%`, profit factor `1,797`, max drawdown `57,19%`, costi `4.372,09 USDT`. Buy-and-hold ETH: `+400,12%` base e `+398,72%` stress. La contabilità passa e tutti i gate di sviluppo passano.
- **Selezione congelata:** `EXP-017/VOL_EXPANSION_ER5_ETH` ammessa alla sola validazione ETH 2022–2023. Nessun test 2024–2025 o paper trading è aperto.
- **Artefatto locale:** `data/binance/spot/monthly/klines/ETHUSDT/1d/EXP-017-development.json`, 117.061 byte, SHA-256 `4b287074f8497d67cc743f245af9f68437541c73b71d312c381226d21b7d4b0d`; escluso da Git tramite `data/`.

#### EXP-017 — esito validazione fuori campione

- **Finestra e dati:** 730 barre ETH 2022–2023, con 1.461 barre di sviluppo usate soltanto come warm-up causale; capitale nuovo 10.000 USDT per scenario.
- **Esito:** base: rendimento netto `+15,47%`, profit factor `1,196`, max drawdown `23,43%`, costi `679,71 USDT`, 21 trade; stress: `+8,87%`, profit factor `1,111`, max drawdown `26,68%`, costi `1.320,03 USDT`, 21 trade. Buy-and-hold ETH: `−38,10%` base e `−38,27%` stress. La contabilità passa e i gate di rendimento, PF e drawdown passano, ma fallisce il gate di almeno 30 trade.
- **Classificazione:** `INCONCLUSIVE`; non è evidenza sufficiente di un vantaggio riproducibile, non viene aperto il test 2024–2025 e non viene avviato paper trading.
- **Artefatto locale:** `data/binance/spot/monthly/klines/ETHUSDT/1d/EXP-017-validation.json`, 57.319 byte, SHA-256 `74a5f59f86848fcbc96abb2cefe632e46ccc56b494204c80f79e7786abccb9d1`; escluso da Git tramite `data/`.

#### EXP-016/017 — concentrazione dei profitti in validazione

Codex, revisione su 1c90d71 dei due JSON di validazione sopra indicati. Diagnostica post hoc sui trade 2022–2023. Sottraendo il massimo dalla somma dei net_pnl, a quantità storiche invariate, restano −1.003,95 e −1.484,80 USDT su BTC e −839,25 e −1.417,28 USDT su ETH (base e stress). Il miglior trade supera l'intero utile in ciascuno scenario. Nessuna risimulazione del capitale. I due campioni contemporanei restano separati. Esiti inconclusivi confermati, nessuna promozione.

### TRL-011 — EXP-018, Codex, 2026-12-28, in test da 6b9e31f

Un solo tentativo BTCUSDT Spot D1 UTC Binance Vision. Ipotesi di persistenza a tre giorni dopo un movimento superiore al rumore recente. In congestione i frequenti falsi segnali possono consumare il margine. A chiusura t, A = media dei 14 true range fino a t incluso. Se A positivo e C[t]−C[t−3] > A, comprare alla prossima apertura con frazione del cash min(0,5, 0,01*C[t]/(2*A)), costi inclusi. Una posizione long senza leva, nessun ribilanciamento. Uscire alla prossima apertura se C[t] ≤ C[t−3], oppure C[t] ≤ massimo delle chiusure detenute meno 2A, oppure dopo 5 barre. Stop a chiusura, rischio indicativo 1%, gap e variazioni di A possono superarlo. Nessun ordine se storico insufficiente o filtri Binance violati.

Walk-forward annuale a storia crescente senza riottimizzazione, 2018 solo inizializzazione, sviluppo 2019–2021, validazione condizionata 2022–2023. Ripartenza flat con 10.000 USDT ogni gennaio, primo segnale alla prima chiusura, liquidazione ultima chiusura. Benchmark buy-and-hold e cash. Modello base 10/2/3 bps commissione/spread totale/slippage e stress 20/4/6, filtri snapshot BTC. Stop tecnico per dati o contabilità incoerenti. Per fase e scenario richiedere ≥30 trade totali, somma P&L positiva anche escluso il migliore, PF aggregato >1, maggioranza stretta di anni positivi e DD annuo sempre sotto 25% e sotto benchmark investito. Nessuna variante. Commit della selezione prima della validazione. Anni già osservati in altre campagne, rischio di selezione. 2024–2025 chiusi, nessun paper trading o pubblicazione.

Sviluppo de2e527, 2019–2021. 93 trade (27/35/31), rendimenti annui base +13,05/+4,72/+5,57%, stress +11,98/+3,42/+4,78%. Buy-and-hold superiore ogni anno. P&L aggregato base/stress +2333,86/+2018,12 USDT, escluso il migliore +1825,61/+1519,44, PF 2,178/1,944, massimo DD annuale 5,40/5,76%. Tutti i criteri superati. Selezione unica EXP-018 per 2022–2023. TRL-011-development.json SHA256 1AF001BF7B57C5BC4F6616BC80B7C140AC0852DBC5C2051AE958C6EA803D9726.

Validazione storica 0f0c664. 2022 (20 trade) base/stress −3,36/−4,01%, DD 3,95/4,58%, benchmark −64,30/−64,41%. 2023 (24 trade) +14,71/+13,29%, DD 2,42/2,67%, benchmark +154,90/+154,19%. Costi complessivi 202,63/402,62 USDT. Somma dei P&L annuali +1135,07/+927,71 USDT, escluso il migliore +432,30/+237,76, PF 1,942/1,709. Contabilità verificata. Un solo anno positivo su due in entrambi gli scenari, fallisce la maggioranza stretta. EXP-018 SCARTATA. TRL-011 CONCLUSA. TRL-011-validation.json SHA256 25B95D94BA266D737E2B42990EF74E0241DC471F36F1DEEBABA149B92DAD27C9. Nessuna apertura del test finale o prova operativa.

### TRL-012 — EXP-019, Codex, 2026-12-28, IN TEST da a7abfde

Ipotesi unica. I rialzi brevi sotto la media di lungo termine possono essere rimbalzi temporanei. Ammettere gli ingressi EXP-018 solo se C[t] supera strettamente la media delle ultime 200 chiusure inclusa t. Senza 200 barre nessun ingresso. Ricalcolo quotidiano, nessuna uscita aggiuntiva. Possibile ritardo nelle inversioni. Regole di momentum, ATR, rischio, esecuzione e uscite identiche a EXP-018, inclusi i codici causali degli ordini.

BTCUSDT Spot D1 UTC, Binance Vision, protocollo annuale TRL-011 invariato (2018 warm-up, sviluppo 2019–2021, validazione condizionata 2022–2023, 10.000 USDT annui, base 10/2/3 e stress 20/4/6 bps). Medesimi criteri per fase e scenario inclusi 30 trade, maggioranza stretta di anni positivi e utile senza il migliore. In aggiunta richiedere un peggior rendimento annuo almeno pari a quello di EXP-018 nella fase, per misurare la protezione. Confronto con JSON precedenti verificati, cash e buy-and-hold. Sotto 30 inconclusivo, altro fallimento scarto. Commit della selezione prima della validazione. Anni già osservati, ipotesi nata dopo TRL-011, rischio di selezione. Nessuna variante, test finale 2024–2025 chiuso, nessun paper o push.

TRL-012 CONCLUSA, EXP-019 SCARTATA in sviluppo. Motore 5f19e5f, TRL-012-development.json SHA256 F83A668F6CA69A14E849EAD5D9DC7A397A2C64FF9A5B9885B39827EB6DC63D14. Backtest 2019–2021, 18/27/25 trade. Rendimenti base +7,16/+3,11/+4,20%, stress +6,57/+2,05/+3,55%. P&L sommato base/stress +1447,12/+1217,20 USDT, senza migliore +1023,26/+799,69, PF 1,909/1,711. Costi 222,32/442,35 USDT. Massimo DD annuale 4,94/5,20%, inferiore a EXP-018, ma rendimento peggiore annuo sotto EXP-018 di 1,61/1,37 punti. Unico criterio fallito in entrambi gli scenari. Benchmark investito superiore ogni anno, cash 0%. Nessuna selezione, validazione e test finale chiusi. Nessuna conclusione sul 2022.

### TRL-013 — EXP-020, Codex, 2026-12-28, IN TEST da ba50794

Un solo tentativo. Se le perdite tendono a concentrarsi, ridurre gradualmente il rischio dopo perdite recenti può limitare il drawdown. Se i recuperi sono rapidi si rischia di perdere parte del rialzo. Segnali, uscite, ATR e vincoli di EXP-018 invariati. A ogni acquisto moltiplicare la frazione di cassa di EXP-018 per 1 − 0,10 × numero di perdite nette fra gli ultimi cinque trade chiusi nello scenario e anno correnti. Storico mancante neutro, pareggio neutro, recupero quando una perdita esce dalla finestra. Nessun aggiornamento intra-posizione.

BTCUSDT Spot Binance Vision D1 UTC, protocollo TRL-011 integrale, 2018 warm-up, sviluppo 2019–2021, validazione solo dopo selezione committata 2022–2023. Reset annuale 10.000 USDT, cash-only long, limite 50%, costi 10/2/3 e 20/4/6 bps, cash e buy-and-hold. Criteri TRL-011 per fase e scenario (≥30 trade, PF>1, utile anche senza miglior trade, maggioranza stretta anni positivi, DD annuale <25% e sotto benchmark, contabilità verificata). Per confermare la protezione richiedere inoltre massimo DD annuale strettamente inferiore a EXP-018 nella fase in entrambi gli scenari. Sotto 30 inconclusivo, altro fallimento scarto. Misurare differenza P&L e parità date ordini. Periodi già osservati, verifica esplorativa, nessun altro tentativo, 2024–2025 chiusi, nessun paper o push.

Sviluppo 3d88a3b, TRL-013-development.json SHA256 50DD0C4BF0A26D732B750000FAF38DF4D29D97ACECB6AA00ED10478FA113C24B. Date identiche a EXP-018, 93 trade (27/35/31). 2019–2021 base +8,43/+2,90/+4,26%, stress +7,68/+2,00/+3,68%. P&L +1558,89/+1336,65 USDT, senza migliore +1207,75/+991,26, PF 2,084/1,860. Costi 216,52/430,90. Massimo DD annuale 4,01/4,27%, miglioramento 1,38/1,49 punti a fronte di 774,96/681,47 USDT di utile in meno rispetto a EXP-018. Tutti i criteri superati, selezionata soltanto EXP-020 per 2022–2023.

TRL-013 CONCLUSA, EXP-020 SCARTATA. Validazione storica 14e5ffb, TRL-013-validation.json SHA256 32EED663168CC630ED6A8E7C70BC2814D8EDB478DF494BF75B1938A150491B90. 2022 (20 trade) base/stress −2,41/−2,85%, buy-and-hold −64,30/−64,41%. 2023 (24) +13,18/+12,05%, benchmark +154,90/+154,19%. Cash 0%. P&L annui sommati +1077,66/+919,46 USDT, escluso migliore +374,89/+229,51. PF 2,228/1,964. Costi 154,03/306,38. Massimo DD annuale 3,00/3,43%, riduzione 0,95/1,15 punti rispetto a EXP-018, utile inferiore di 57,41/8,25 USDT. Date coincidenti e quantità ricontrollate rispetto a EXP-018 con rapporto dei capitali e moltiplicatore dalle sole perdite precedenti (137 trade per scenario, tolleranza 0,000011 BTC). Unico criterio fallito in entrambi i casi la maggioranza stretta di anni positivi (1/2). Nessuna promozione. Test finale chiuso.

### TRL-014 — EXP-021, Codex, 2026-12-28, IN TEST da ecef678

Un tentativo. Ipotesi di persistenza direzionale su più sessioni, vulnerabile ai falsi breakout. EURUSD HistData M1 Bid aggregato H1 UTC, convenzioni TRL-010 per gap, weekend e storia osservata. A chiusura, dopo 120 H1 precedenti, se C supera il massimo precedente di 48 H1 e la media delle ultime 24 chiusure supera quella delle ultime 120 (medie inclusa t), comprare alla prossima apertura contigua. Vendita short simmetrica sotto il minimo. Una posizione, tutte le sessioni eleggibili. Stop dal prezzo eseguito a 2 volte la media degli ultimi 24 true range inclusa t, nessun ingresso se nulla. Uscita alla prossima apertura sotto minimo precedente di 24 barre per long, sopra massimo per short o dopo 168 barre. Nessun target. Rischio nominale 0,5% con tetto nozionale 50%, arrotondamento TRL-009, gap possono eccedere il rischio.

10.000 USD per fase. Costi TRL-009 base/stress spread 1/2 pip, slippage 0,3/0,6 per lato, commissione 3,50/7 USD per 100k EUR per lato, finanziamento simulato short 5/10% annuo, long zero. Sviluppo 2018–2020, validazione condizionata 2021–2023 dopo commit di selezione. Gate TRL-009 per fase: contabilità obbligatoria, ≥30 trade, rendimento positivo e PF>1 in entrambi, DD sotto long e short statici al 50% in base e anche stress in validazione. Cash zero. Dati già esplorati, nessuna ottimizzazione. Stop se non ammessa. 2024–2025 chiusi, nessun trading o push.

TRL-014 CONCLUSA, EXP-021 SCARTATA. Backtest sviluppo fd718d1, run_trl009_development("data/histdata/EURUSD/M1", trl014=True), 17.577 H1. Base/stress 357/362 trade, rendimento −4,97/−9,00%, PF 0,778/0,628, DD 6,24/10,19%. Lordo −54,39/−36,67 USD, costi 443,01/863,52 inclusi 118,02/225,96 di finanziamento. Netto long −97,29/−249,95 e short −400,11/−650,24 USD. Benchmark statici long +0,81/+0,80%, short −8,04/−15,25%. Contabilità, numerosità e DD base superati. Rendimento e PF falliti. Selezione vuota, 2021–2025 non caricati. TRL-014-development.json locale SHA256 8a3de465fe6740e5ee9ee54227fe9e35154d0586c0d6a5c5b58186e598253fee.

### TRL-015 — EXP-022, Codex, 2026-12-28, IN TEST da 8123902

Un solo tentativo BTCUSDT Spot D1 UTC Binance Vision. Se le perdite si concentrano, la loro entità può indicare il rischio meglio del loro numero. Mantenere segnali, uscite e dimensionamento ATR14 di EXP-018. A ogni ingresso, sul capitale realizzato netto dopo i soli trade chiusi nell'anno, calcolare D = 1 − capitale / massimo capitale realizzato (incluso iniziale). Moltiplicare la quota EXP-018 per max(0,25, 1 − D/0,10). Recupero graduale al recupero del capitale, possibile ritardo nelle inversioni. Nessun ribilanciamento, long cash-only ≤50%, rischio indicativo ≤1% prima di gap e costi. Per le metriche resta il drawdown sull'equity giornaliera.

Protocollo annuale TRL-011, 2018 warm-up, sviluppo 2019–2021, validazione solo dopo selezione committata 2022–2023. Reset 10.000 USDT annui. Costi base 10/2/3 e stress 20/4/6 bps. Riconciliazione e date identiche a EXP-018 obbligatorie. In ciascuna fase e scenario ≥30 trade, PF>1, utile anche senza miglior trade, maggioranza stretta di anni positivi, DD annuale <25% e sotto buy-and-hold, massimo DD annuale inferiore a EXP-018. Confronti descrittivi con cash e EXP-020. Campione insufficiente inconclusivo, altro fallimento scarto. Anni già osservati, rischio di selezione. 2024–2025 chiusi, nessuna variante, trading o push.

Sviluppo 9759c56, run_trl011(root, drawdown=True), TRL-015-development.json SHA256 25cc573f3cfa8bf4acbee35a050d2d8d0872be5535982398b983f60855354d03. 93 trade, anni 2019–2021 base +12,27/+3,64/+5,19%, stress +11,12/+2,33/+4,40%. Somma P&L +2109,50/+1785,05 USDT, escluso migliore +1610,88/+1300,49, costi 267,30/522,15. PF 2,202/1,954. DD massimo annuale 4,42/4,63%, sotto EXP-018 ma sopra EXP-020. Tutti i criteri superati, selezione unica EXP-022 per 2022–2023.

TRL-015 CONCLUSA, EXP-022 SCARTATA. Validazione e418b59, TRL-015-validation.json SHA256 2d6efc106183094403a8ca2332fc9f30ba6b75856331f01c002682a5088bfc09. 44 trade, date identiche a EXP-018. Base/stress 2022 −2,94/−3,37%, 2023 +14,09/+12,58%. Somma P&L +1114,83/+920,73 USDT, escluso migliore +412,05/+230,77, costi 184,57/361,57. PF 2,033/1,800. DD massimo annuale 3,53/3,94%, sotto EXP-018 di 0,42/0,64 punti e sopra EXP-020. Cash 0%, buy-and-hold inferiore nel 2022 e superiore nel 2023. Un unico anno positivo su due, fallisce la maggioranza stretta. Nessuna promozione o apertura del test finale.

### TRL-016 — Codex, 2026-12-28, ricognizione da f9ee395, conclusa con copertura parziale

Inventario in sola lettura. MetaEditor IC Markets EU 5.0.0.6410. Nelle cartelle MT5 controllate solo 2026.hcc per EURCAD, EURUSD, NZDJPY, NZDUSD, USDCAD, XBRUSD (Brent), nessun .tkc o storico agente rilevato. Copertura interna HCC non verificata. Nessun MQL5 tracciato. Nessun conto, download di prezzi, backtest o pubblicazione.

EURUSD HistData M1 Bid EST fisso 2018–2023. CRC superato su sei ZIP canonici (ASCII 2020, MT altri). Righe grezze 372607, 372530, 372335, 369502, 372865, 322638. Nel 2023 60 ripetizioni identiche e una inversione. Prima della deduplica 563 intervalli >60 minuti e <48 ore tra righe consecutive con inizio lun–gio e fine lun–ven, festività incluse. Ad esempio 3 aprile 07:59–11:00 EST. Il conteggio non identifica la causa. 2023 da escludere finché non riconciliato. Nessun Ask misurato. Lo storico 2018–2022 è già stato esplorato. GBPUSD, USDJPY, XAUUSD, USTEC, US500, DE40 e XTIUSD senza serie pluriennale locale verificata.

Riferimenti pubblici IC Markets EU, da confermare per server e periodo. [Forex](https://cdn.icmarkets.eu/uploads/Foreign-Exchange-Product-Specificiation-Sheet.pdf) lotto 100000 minimo 0,01 e [oro](https://cdn.icmarkets.eu/uploads/Commodity-Specification-Sheet.pdf) contratto 100 minimo 0,01, Raw USD 7 per lotto andata e ritorno. XTIUSD contratto 100 minimo 0,5 commissione Raw zero. [Indici](https://www.icmarkets.eu/en/trading-markets/indices) spread medi indicativi US500 0,36 USTEC 1,57 DE40 1,46. [Specifiche](https://cdn.icmarkets.eu/uploads/Indices-Product-Specification-Sheet-20141.pdf) finanziamento da riconfermare. [Orari](https://www.icmarkets.eu/en/trading-pricing/trading-hours) GMT+2/+3. [Export MT5](https://www.metatrader5.com/en/terminal/help/trading/market_watch) disponibile in piattaforma, profondità server ignota. Servono tick Bid/Ask, calendario, costi overnight per verso, eventuali dividendi, conversioni e slippage. Modello EURUSD a spread fisso e finanziamento solo short non equivalente. Priorità tecnica EURUSD per confronto tra feed, nessuna selezione economica.

### TRL-017 — Codex, 2026-12-28, da d606d85, PARZIALE

Acquisizione tecnica locale [FXCM CandleData](https://github.com/fxcm/MarketData/blob/master/CandleData/README.md?plain=1), uso personale H1 UTC Bid/Ask. In data/fxcm/H1, 314 gzip per coppia, 942 totali. Settimana 53 assente (404) nel 2019–2022, settimana 27 del 2023 con sola intestazione per tutte e tre. CRC, schema, ordine interno, unicità per coppia e coerenza OHLC separata superati. Dimensioni e SHA-256 locali in audit017.json (SHA-256 27CEAA4B09014FA85799AE2B7FA196C125BAD8C4C715FB00FC12DCDC798E992C), senza confronto con impronte del fornitore. I file 53 del 2023 includono 89 barre per coppia del 2024 fino al 5 gennaio 21 UTC, lette nei controlli tecnici ed escluse dai totali. Originali invariati. Nessun test finale.

| Coppia | Barre UTC 2018–2023 | Ask sotto Bid su almeno un campo | Di cui apertura o chiusura |
|---|---:|---:|---:|
| EURUSD | 37120 | 3507 | 1479 |
| GBPUSD | 37113 | 1897 | 710 |
| USDJPY | 37118 | 1828 | 745 |

Incroci nel 2018–2022. Uso economico sospeso fino a chiarimento del feed, copertura e costi MT5. EURUSD HistData 2023 ordinato per timestamp univoco EST +5 ore verso UTC, intervalli >1 e <48 ore da lun–gio a lun–ven tra minuti 59 e 00. FXCM presente in 607/635 ore mancanti, 536/559 intervalli interamente coperti, inclusi entrambi quelli di tre ore. Confronto di timestamp, nessuna fusione o ricostruzione M1.

[HistData](https://www.histdata.com/f-a-q/) XAUUSD, SPXUSD, NSXUSD, GRXEUR e WTIUSD non acquisiti. Accesso al sito negato dal browser, nessun aggiramento. Equivalenza con CFD del broker non dimostrata. Nessun conto, acquisto, backtest, pubblicazione o modifica all'EA.

### TRL-018 — Codex, 2026-12-28, da f698d87, CONCLUSA con esito PARZIALE

Revisione tecnica locale 2018–2023. Nessuna strategia, nessun rendimento o test finale. SHA-256 dei 942 gzip conformi ad audit017.json. Ordine EURUSD, GBPUSD, USDJPY. Ask < Bid in apertura 768/363/380, in chiusura 768/363/379. Tutte le 1510 chiusure incrociate si ripresentano identiche all'apertura contigua (revisione TRL-017). Spread nullo in apertura 3332/552/1959. Nessuna imputazione. Su tutte le coppie tra 30 giugno 2023 20 UTC e 9 luglio 21 UTC passano 217 ore, weekend inclusi. HistData EURUSD contiene 77 ore da 60 minuti tra questi estremi. FXCM m1 EURUSD 2023/27 restituisce solo intestazione.

Confronto A con load_histdata_m1_year_from_zip (ASCII 2020, MT altri), EST fisso +5, escluso 2024. Per anno sorgente 2018–23, ore con 60 M1 distinti 5742/6060/5859/5034/5809/4927. Di queste con H1 FXCM allo stesso timestamp 5681/5970/5819/5022/5781/4823. Le 607 ore di TRL-017 sono corrispondenze nominali, non prezzi sostitutivi.

Confronto B diagnostico indipendente dalla completezza H1. Per ogni anno sorgente prendi Bid close M1 al minuto 59 una volta per ora t UTC, richiedi FXCM BidClose sia a t sia a t−1h nello stesso archivio annuale. Scarto assoluto in pip (0,0001). Confronta t con una variante che usa t−1h solo tra ultima domenica marzo 01 UTC inclusa e ultima domenica ottobre 01 UTC esclusa. Soglia diagnostica >5 pip con tolleranza 1e-9 in prezzo.

| Anno | Coppie di osservazioni | Mediana nominale / variante | Oltre soglia nominale / variante |
|---|---:|---:|---:|
| 2018 | 6120 | 2,2 / 0,2 | 1952 / 170 |
| 2019 | 6019 | 0,9 / 0,1 | 1145 / 1 |
| 2020 | 6098 | 1,5 / 0,1 | 1874 / 8 |
| 2021 | 6143 | 1,1 / 0,1 | 1428 / 6 |
| 2022 | 6172 | 2,0 / 0,1 | 2151 / 10 |
| 2023 | 5243 | 1,0 / 0,1 | 1346 / 2 |

Esplorati anche ±1h e calendario USA (seconda domenica marzo 07 UTC, prima novembre 06 UTC, richiedendo solo t e ora selezionata). USA lascia 2/170/342/160/206/137 scarti oltre soglia. Nessuna regola unica confermata. Non attribuire la causa a una fonte, non scegliere offset annuali a posteriori. Servono timestamp indipendenti alle transizioni. Nessun riallineamento o fusione.

[FXCM](https://github.com/fxcm/MarketData/blob/master/CandleData/README.md) indica UTC e prezzi indicativi, elenco anni fino al 2018. [Tick FXCM](https://github.com/fxcm/MarketData/blob/master/TickData/README.md) dal 2019, GET pubblico EURUSD 2022/1 e 2023/27 con redirect restituisce HTML, nessun gzip. [Darwinex](https://www.darwinex.com/tick-data) riservato ai clienti live. Nessuna alternativa completa verificata senza conto.

Specifica proposta per EURUSD OTC MT5, non implementata. Segnale solo a chiusura H1 Bid verificata, esecuzione al primo tick valido successivo nella sessione contigua. Acquisto Ask, vendita Bid, slippage avverso separato. Non sommare lo spread di _execution_price ai prezzi già eseguibili. Stop long su Bid e short su Ask, gap al primo prezzo disponibile, nessuna sottrazione di spread fisso per trigger short. Valutazione al lato di liquidazione. Distinguere il modello sintetico precedente. Bloccare nuovi ingressi con dati mancanti, incrociati, non sincronizzati o spread nullo non confermato. Se una posizione aperta attraversa una lacuna irrisolta, invalidare la simulazione. Verificare calendario e fuso server, tick size e valore, taglia, passo, stop minimi, leva, margine, conversioni, commissioni, swap per verso e rollover multiplo. Richiedere parità su esecuzioni e contabilità con casi deterministici prima di test economici. [Stop MT5](https://www.metatrader5.com/en/terminal/help/trading/general_concept) e [tick generati](https://www.metatrader5.com/en/terminal/help/algotrading/tick_generation) da distinguere dai tick reali.

Decisione: dati non ammessi per validazione economica MT5. Richiedere campione Bid/Ask con riferimento temporale verificabile e specifiche storiche del broker. Nessun conto, acquisto, backtest, pubblicazione o modifica al motore.

### TRL-019 — Codex, 2026-12-28, da 8a6a1b9, CONCLUSA con esito PARZIALE

Mandato tecnico EURUSD. Campione [FXCM CandleData](https://github.com/fxcm/MarketData/blob/master/CandleData/README.md?plain=1) indicativo per uso personale, settimane 10, 11, 13, 14, 43, 44, 45 del 2018 ai cambi di orario USA ed europei. Sette gzip locali in data/fxcm/m1/EURUSD/2018, 1015665 byte, SHA-256 della concatenazione binaria in quest'ordine 160c7139dfcd2ea860c4472b9e959d453b46509ccff6af9e9bf85ec3bb502c11. Controlli gzip, schema, ordine interno, OHLC per lato e minuti interi superati. Su 50227 M1, 4580 con almeno un campo Ask inferiore al Bid e 7257 con uguaglianza in apertura o chiusura (insiemi non necessariamente disgiunti). 172 minuti assenti fra primo e ultimo record delle singole settimane. A timestamp nominali, tra le H1 presenti con 60 minuti, 720/761 coincidono esattamente sui due lati aggregando primo open, massimo high, minimo low e ultimo close. Campione escluso. Nessuna inferenza sui tick dai soli OHLC. [TrueFX](https://www.truefx.com/truefx-registration-2/) prevede registrazione, non effettuata. Nessun feed tick MT5 indipendente certificato.

Implementazione in backtest.py, execute_eurusd_ticks per una istruzione H1 isolata su percorso completo di tick atomici UTC, riuso Fill, _trade, _commission e vincoli quantità. Quote positive e ordinate, spread osservato una volta, stop al lato di liquidazione, costi e credito rollover firmati per 100k EUR in (entrata, uscita], limite di margine iniziale costante con invalidazione sotto soglia. Nessuna ricostruzione delle lacune. Il chiamante deve certificare primo tick, continuità, sessione, copertura, costi e calendario. Stessi timestamp respinti per ordine ambiguo. Nessuna simulazione di liquidazioni forzate, riempimenti parziali o parità dimostrata col server.

Verifica python -B -m unittest discover, 87 test superati inclusi 6 nuovi sintetici. Esempi contabili 10000 EUR, 0,3 pip per lato, 3,50 USD per lato per 100k, spread osservato variabile. Long 17,40 − 0,70 − 1,20 = 15,50 USD. Short su stop −13,60 − 0,70 + 0,20 = −14,10 USD. Solo identità su prezzi inventati. Mancano tick storici attendibili e specifiche broker verificate. Nessun backtest economico, accesso al test finale, conto, acquisto, pubblicazione o EA operativo.

### TRL-020 — Codex, 2026-12-28, da 6153768, CONCLUSA con esito PARZIALE

Obiettivo tecnico EURUSD, verifica campionaria disponibilità tick broker e compatibilità con execute_eurusd_ticks. Copia portatile MT5-TRL esclusa da Git. Da IC Markets EU 5.0.0.6410 in Program Files, firme dei tre eseguibili valide, 19 file confrontati SHA-256 inclusi icona, suoni, servers.dat e terminal.lic. Nessun profilo utente, storico, conto o EA trasferito. Collegamento desktop IC Markets MT5 - TRL Demo con /portable e /config per TRL.ini, Experts Enabled, AllowLiveTrading e AllowDllImport a zero. Verificati collegamento e configurazione su disco, avvio terminale da verificare. Nessun archivio tick EURUSD disponibile nella cartella dati dell'installazione di origine.

TRL_TickAudit.mq5 compilato con MetaEditor portatile, zero errori e avvisi. Script manuale di sola lettura lato broker, esclusivamente demo connessa, terminale TRL, Algo Trading disabilitato, EURUSD. Esportazione locale senza identificativi da CopyTicksRange, sei giornate in orario piattaforma 14/03/2018, 13/03/2019, 18/03/2020, 17/03/2021, 16/03/2022, 05/07/2023. Ultima giornata nel vuoto FXCM. Nessun periodo finale. Prima di ammettere i dati verificare conteggi contro log, hash, cronologia, millisecondi ripetuti, Bid/Ask, lacune, sessioni e conversione UTC indipendente. Nessuna deduzione di copertura pluriennale da campioni. Nessun accesso a conti, esecuzione dello script o risultato economico in questa fase.

Esito dopo avvio manuale sulla demo dedicata, versione f6f73e5. Sorgente locale e copia Scripts SHA-256 6289C2EBD2AC223BB9A90764FA4A9B5ECAB6E7ED691CE7D11D5AF4D801DA6124. Journal del terminale: caricamento riuscito e rimozione su EURUSD H1. Log MQL5 del 28/12/2026 alle 14:54:37.603: sei messaggi unavailable, error 0, uno per data. Superati i controlli iniziali. Per [CopyTicksRange](https://www.mql5.com/en/docs/series/copyticksrange) richiesto l'intero giorno in millisecondi. Il ramo indica n <= 0 e nessun errore segnalato, valore esatto di n non stampato. Zero CSV TRL in MQL5/Files. Cache EURUSD demo con soli nove nomi .tkc da 202604 a 202612, contenuto non analizzato. Non prova il limite storico del server. Nessun rimpiazzo dei campioni.

Sei test sintetici EurusdTickTests superati. Controlli sui tick reali e compatibilità col broker NON VERIFICATI per assenza di righe. Nessun dato ammesso. Prima di estendere il periodo, verificare la disponibilità sulla stessa data dal pannello Simboli/Tick del broker e confrontare con una data di controllo recente autorizzata. Nessun ordine, test economico, accesso al test finale o pubblicazione.

### TRL-021 — Codex, 2026-12-28, da 9a87b8e, CONCLUSA, verifica tecnica PARZIALE

Mandato EURUSD tick 2026 e profondità storica, nessuna ricerca di rendimento. [MetaTrader5](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py) 5.0.6231 da PyPI isolato in tmp/trl021, Python 3.11.5 NumPy 2.4.6, terminale portatile TRL build 6410 verificato, ICMarketsEU-Demo connesso, trading automatico spento. Conto USD leva 30, contratto 100000 EUR, lotti 0,01–200 passo 0,01, tick 0,00001 valore 1 USD/lotto, stop minimo riportato zero. Specifiche istantanee. Nessun identificativo o segreto registrato.

COPY_TICKS_ALL per le sei date TRL-020 ancora vuoto. Richieste mensili [01/01/2026,28/12/2026) in secondi epoch con estremi UTC e filtro stretto sul limite superiore in ms. Gennaio–marzo vuoti. Aprile–dicembre rispettivamente 1907690, 1754610, 1761707, 1630197, 1402888, 1480165, 1558542, 1656153, 1442115 righe. Cache MT5 canonica, nessun duplicato esportato. SHA-256 della concatenazione binaria dei nove digest SHA-256 degli array mensili NumPy tobytes in ordine cronologico 65d09a8771072b5791ee00f1bb25eb34c4a2808195e74e52c4245309a447b941, confermato con lettura per singoli giorni aggregata per mese. Nessuna prova del limite assoluto del server.

14594067 tick su 192 date, dal 01/04 00:48:58 al 24/12 23:58:40, nessun feriale intermedio interamente assente. Etichette grezze MT5, non UTC certificato: scarto istantaneo circa +2h dal PC UTC, [orari broker](https://www.icmarkets.eu/en/trading-pricing/trading-hours) GMT+2/+3. Zero inversioni, 348 coppie consecutive allo stesso ms con prezzi diversi, 68 intervalli >60 s entro giornata, massimo 7361,603 s il 29/06 tra 08:04:27 e 10:07:09. Un incrocio −1,8 pip il 29/06 15:41:16. Nessun riempimento, nessun riordino. Spread Ask−Bid in pip, ponderazione per tick su grezzi inclusa anomalia, media 0,103992, mediana e P95 0,1, P99 0,6, massimo 25, zero 5643207 volte. Non sono costi totali.

Controlli 08/07 e 16/12. OHLC Bid ricostruiti per ora uguali alle 48 H1 native entro 1e-8, stessa fonte. Prove isolate BUY e SELL dalle 12 al primo tick dalle 13 in orologio nominale, 5737 e 3960 righe, nessuna parità temporale, gap massimo 10,649 e 12,432 s. Orari trattati come asse relativo senza conversione di sessione. 1000 EUR, equity tecnica 10000 USD, stop di controllo 0,5/2,0, slippage 0,3 pip e 3,50 USD per lotto per lato ipotetici, nessun rollover. Nessun segnale, strategia o ordine. Prezzi ai lati corretti e identità netta su prezzi eseguiti meno 0,07 USD confermati 4/4 entro 1e-8 USD. Non è verifica dei fill reali.

Modifiche minime in backtest.py. [Politica IC Markets EU](https://cdn.icmarkets.eu/uploads/EU-Costs-Charges-Policy.pdf) consente zero su Raw. Ammesso solo con parametro esplicito nei controlli, default restrittivo, tipo tariffario da confermare indipendentemente. Iniziale rifiuto per residui binari: ForexTick.from_mt5 accetta al massimo una unità di precisione floating point rispetto alle cifre del simbolo. Restano esclusi incroci, istanti ambigui e lacune irrisolte. 89 test unittest superati. Feed completo non ammesso a validazione economica fino a verifica orologio, continuità, costi e politica per ms coincidenti. Test 2024–2025 chiuso. Nessun push o trading.

### TRL-022 — EXP-023, Codex, 2026-12-28, da 637b77b, CONCLUSA — SCARTATA

Protocollo prima dei risultati. Un tentativo esplorativo su EURUSD demo TRL-021, digest complessivo riconfermato. Sviluppo aprile–settembre 2026, validazione solo se ammessa ottobre–24 dicembre, 10000 USD iniziali per fase. Il 2024–2025 resta chiuso e non è un futuro test cronologico per questa idea. Etichette nominali server MT5, esclusivamente intervalli intragiornalieri senza conversione UTC o eventi esterni. Intera serie già ispezionata per qualità e spread. Finestra 14–15 scelta dopo verifica lacune, limite di selezione anche in validazione. Non affermare indipendenza piena.

Ipotesi di persistenza del movimento mattutino quando direzionale e rientro quando oscillante. Alle 14 dai sei close Bid H1 delle ore 08–13, rapporto fra spostamento assoluto primo-ultimo e somma delle cinque variazioni assolute. Se >=0,5 seguire il segno dello spostamento, altrimenti invertirlo. Se spostamento nullo restare flat. Baseline segue sempre lo stesso segno. Nessuna calibrazione. Rischi di inversione, rumore e costi. Escludere prima del segnale se manca un minuto nella finestra, gap >60 s, incroci o parità di timestamp sul close di un'ora. Prima quotazione dalle 14 entro 60 s, nessun ingresso se spread >1 pip. Un ordine 1000 EUR, stop 20 pip dalla chiusura del segnale, nessun target, chiusura al primo tick dalle 15 o stop precedente. Rifiutare se stop già superato all'ingresso. Rischio nominale di circa 2 USD prima di gap e costi. Nessun overnight. Aggregare tick simultanei al peggior Bid/Ask, senza riordino. Invalidare la fase per gap >60 s o incrocio in posizione. Spread osservato incluso zero come ipotesi Raw, slippage e commissione per lato 0,3 pip e 3,50 USD/100k, stress 0,6 e 7. Leva 30, margine e specifiche TRL-021 riconfermati. Tariffa e latenza non certificate. Nessun ordine al broker.

Per fase servono almeno 30 operazioni, netto >0, PF >1, drawdown tick <2% e netto migliore della baseline, tutti sia base sia stress. Contabilità riconciliata obbligatoria. Altrimenti scarto e STOP senza altre varianti. Nessuna promozione operativa. Commit locale prima dei risultati.

TRL-022 CONCLUSA — EXP-023 SCARTATA. Protocollo 0f48c89, codice ffd6928, 92 test unittest superati. trl022.replay su coppie (mese, array COPY_TICKS_ALL) aprile–settembre 2026 con filtro mensile TRL-021. Digest sviluppo confermato 6a2cfb684dbc0bf2024059349dcb215822d06d3fc239297cef996ad664f50f45. Log locale tmp/TRL-022-dev.json SHA-256 ff4881dfc767d28994f9acba6e03bf69b7f58d5ff91bf935c72166266bd9e209. Su 131 giorni, 7 esclusi per storia incompleta e 1 per spostamento nullo. 123 operazioni per scenario, identità contabili confermate. Simulazioni storiche, costi ipotetici, nessun ordine.

| Sviluppo | Lordo USD | Costi USD | Netto USD | PF | DD massimo | Vincenti |
|---|---:|---:|---:|---:|---:|---:|
| Adattiva | −9,20 | 17,03 | −26,23 | 0,490 | 0,304% | 48 |
| Direzionale | 5,56 | 17,04 | −11,48 | 0,739 | 0,135% | 51 |
| Adattiva stress | −9,20 | 33,02 | −42,22 | 0,315 | 0,452% | 41 |
| Direzionale stress | 5,56 | 33,03 | −27,47 | 0,490 | 0,283% | 45 |

Adattiva base −0,2623%, media −0,213 USD per operazione, peggiore −2,15 USD, 2 stop, 122,59 ore esposte. Stress −0,4222%. Nei 56 giorni direzionali entrambe −8,89 USD base. Nei 67 restanti inversione −17,34 contro −2,59 USD. Superate numerosità e soglia DD. Falliti netto, PF e confronto in entrambi gli scenari. Nessuna validazione economica ottobre–dicembre, nessuna modifica dei parametri o promozione. Nessun push.

### TRL-023 — EXP-024, Codex, 2026-12-28, da edeac1b, CONCLUSA — SCARTATA

Un tentativo. Ipotesi: la continuazione del movimento mattutino può coprire i costi se la direzione è coerente, la volatilità sufficiente e lo spread contenuto. Rischi: esaurimento del movimento, selezione su sviluppo già esplorato, pochi segnali. Stessi dati e convenzioni di EXP-023, orologio nominale server EURUSD H1, finestra 08–14, ingresso al primo millisecondo dalle 14, uscita dalle 15 o stop a 20 pip dalla chiusura segnale. Simultaneità al peggior lato, controlli qualità invariati. Aprile–settembre 2026 sviluppo, digest riconfermato. Solo se ammessa, ottobre–24 dicembre validazione con capitale ripristinato. Nessun altro periodo.

Seguire sempre il segno del movimento fra primo e ultimo dei sei close H1. Nessuna inversione. Filtro: efficienza EXP-023 >=0,5, radice della media dei quadrati delle cinque variazioni orarie >=4 pip (oltre costi stress) e spread all'ingresso <=0,3 pip. Altrimenti flat. Baseline stessa direzione e dimensionamento senza i tre filtri, invariato limite comune di 1 pip. Nessuna ottimizzazione.

10000 USD, leva 30. Quantità comune intera in migliaia di EUR, minimo 1 massimo 5. Dividere 10 USD per il costo di rischio per 1000 EUR, arrotondare in basso e astenersi se sotto minimo. Costo di rischio = 0,10 USD per pip per (massimo tra distanza dal lato eseguibile allo stop in pip e due volte volatilità oraria in pip, più 2,6 pip per slippage e commissioni stress). Gap possono superare il budget. Costi EXP-023 per lato: spread osservato conteggiato una volta per round trip, slippage 0,3/0,6 pip e commissione 3,50/7 USD per 100k base/stress, niente overnight. Ipotesi Raw, nessuna attestazione di eseguibilità live.

Gate invariati per fase: sia base sia stress >=30 operazioni filtrate, netto positivo, PF >1, DD tick <2%, netto superiore alla baseline, contabilità riconciliata. Fallimento comporta scarto e STOP. Commit prima dei rendimenti e prima di eventuale validazione. Nessun ordine demo o reale, nessun push.

TRL-023 CONCLUSA, EXP-024 SCARTATA. Protocollo 8b45cb5, codice a6629f8. 94 test superati. trl022.replay(mesi, filtered=True) aprile–settembre 2026, input mensili con digest identico a EXP-023. Log locale tmp/TRL-023-dev.json SHA-256 f0e6c1582279cf8a0ba33ed009b6d3290e6adb6994ead396e9cc826e39c9a1b1. Su 131 giorni, 7 esclusi per storia e 1 per movimento nullo. Dei 123 rimanenti, 67 esclusi per direzione e altri 10 per volatilità. Nessuna ulteriore esclusione per spread. 46 operazioni in comune identiche nei dati di trade, esclusi picco e DD dipendenti dal percorso. Quantità EUR 4000/3000/2000 per 41/4/1 operazioni. Contabilità riconciliata.

| Backtest sviluppo | N | Lordo USD | Costi USD | Netto USD | PF | DD tick | Vincenti |
|---|---:|---:|---:|---:|---:|---:|---:|
| Filtro | 46 | −16,14 | 24,73 | −40,87 | 0,479 | 0,511% | 15 |
| Baseline | 123 | 22,99 | 66,64 | −43,65 | 0,745 | 0,519% | 51 |
| Filtro stress | 46 | −16,14 | 47,87 | −64,01 | 0,324 | 0,728% | 14 |
| Baseline stress | 123 | 22,99 | 129,17 | −106,18 | 0,495 | 1,095% | 45 |

Filtro base −0,4087%, media −0,888 USD contro −0,355 della baseline, peggiore −6,45 USD, 45,93 ore esposte, 1 stop. Netto mensile da aprile −9,41/−6,21/−0,04/−0,97/−14,56/−9,68 USD. Stress −0,6401%. Risparmio costi base 41,91 USD a fronte di 39,13 USD di lordo sacrificato. Superati numerosità, DD e confronto assoluto. Falliti netto e PF in entrambi gli scenari. Nessuna validazione ottobre–dicembre, nessuna ottimizzazione, pubblicazione o operazione su conto.

### TRL-024 — EXP-025, Codex, 2026-12-28, da 584c7cd, CONCLUSA — SCARTATA

Un tentativo esplorativo. EURUSD demo TRL-021. Continuazione dopo compressione locale ed espansione confermata, vulnerabile a false rotture e spread. Diversamente da EXP-009, segnale su M15, uscita su tick. Riutilizzare EXP-024 per dati, controllo 08–14 (inclusa esclusione di close H1 ambiguo), finestra esecutiva 14–15 nominale server, date, capitale, baseline di costo e soglie. Sviluppo aprile–settembre 2026 già esplorato, digest verificato. Solo dopo ammissione e commit, validazione ottobre–24 dicembre 2026. Nessun altro periodo. Nessuna conversione a ora civile.

Alle 14 usare nove barre Bid M15 chiuse da 11:45. La media delle ampiezze high-low delle quattro barre prima della nona deve essere inferiore alla media delle prime quattro. La nona deve avere ampiezza superiore alla media delle quattro compresse, chiudere sopra il massimo delle quattro per BUY o sotto il minimo per SELL. Segnale nullo se compressione di ampiezza media zero. Nessun ingresso oltre 0,3 pip di spread al primo tick, o se stop già superato. Parità ms ai lati peggiori, zero ammesso in ipotesi Raw. Un trade al massimo. Distanza D = 1,5 volte ampiezza media compressa arrotondata in alto al punto, minimo 5 pip. Stop iniziale a D dal close di conferma. Dopo ogni tick valido, stringere lo stop a D dal migliore prezzo di liquidazione osservato da ingresso, efficace dal tick successivo, mai allentare. Uscita a stop o primo tick dalle 15. Baseline identica con stop iniziale fisso senza trailing. Size EXP-024 sostituendo il termine di volatilità con D, budget 10 USD inclusi costi stress, 1000–5000 EUR passo 1000, astensione sotto minimo. Gap possono eccedere il budget.

10000 USD per fase, leva 30, spread Bid/Ask osservato, slippage 0,3/0,6 pip e commissione 3,50/7 USD per 100k per lato, niente overnight. Gate per fase sia base sia stress: contabilità verificata, almeno 30 operazioni, netto positivo e superiore alla baseline, PF >1, DD tick <2%. Nessuna ottimizzazione. Scarto e STOP se fallisce. Nessun trading o push.

TRL-024 CONCLUSA, EXP-025 SCARTATA. Protocollo 6b90fa6, codice 710ffeb. 97 test superati. trl022.replay(mesi, breakout=True) su array mensili TRL-021 aprile–settembre 2026 con digest sviluppo di EXP-023 confermato. Log locale tmp/TRL-024-dev.json SHA-256 1b9e9b4d2318b37ac15eb83ce439962412bca2aa09f5fe1ca1e6d4bb6acd8f30. Su 131 giorni, 7 esclusi per storia, 99 senza segnale, 25 ingressi (13 long, 12 short). Stesse date, lati, quantità e distanze iniziali in tutti gli scenari. Dimensionamento sempre al tetto di 5000 EUR, nessuna evidenza di efficacia della variazione di size. Contabilità riconciliata.

| Backtest sviluppo | Lordo USD | Costi USD | Netto USD | PF | DD tick | Stop |
|---|---:|---:|---:|---:|---:|---:|
| Mobile | −11,10 | 17,20 | −28,30 | 0,465 | 0,478% | 21 |
| Fisso | −27,40 | 17,50 | −44,90 | 0,357 | 0,590% | 15 |
| Mobile stress | −11,10 | 33,45 | −44,55 | 0,317 | 0,608% | 21 |
| Fisso stress | −27,40 | 33,75 | −61,15 | 0,256 | 0,735% | 15 |

6 vincenti su 25 per scenario. Mobile base −0,283%, media −1,132 USD, peggiore −6,15 USD, esposizione 14,78 ore contro 19,33 fisse. Mobile migliore in 18 confronti base su 25, differenza aggregata +16,60 USD. Stress mobile −0,4455%. Superati DD e confronto relativo, falliti numerosità, netto e PF. Nessuna validazione economica ottobre–dicembre, nessuna variante aggiunta, nessun ordine o push.

### TRL-025 — EXP-026, Codex, 2026-12-28, da d4c7cf7, CONCLUSA — SCARTATA

Un'unica ipotesi su cinque mercati. Rientro dopo eccesso direzionale nella parte centrale della sessione, rischio di continuazione nei giorni di notizie. Tutti obbligatori, nessuna scelta del migliore. Demo ICMarketsEU, cache MT5 COPY_TICKS_ALL anno 2026 fino al 27 dicembre incluso, SHA-256 per mese su array NumPy concatenati in blocchi da cinque giorni nel mese, file locali tmp/TRL025-SIMBOLO.json. Verifiche preliminari di copertura e spread includono validazione, nessun rendimento osservato. Periodo comune aprile–settembre sviluppo e ottobre–24 dicembre validazione condizionata dopo commit. Orario nominale server, nessun allineamento esterno UTC. 10000 USD separati per strumento e fase, niente portafoglio.

Alle 16 confrontare ultimo Bid con primo Bid delle quattro ore 12–16. Se spostamento assoluto >= media delle quattro ampiezze H1 high-low Bid e positivo in modulo, operare contro il movimento, altrimenti flat. Baseline segue il movimento. Identico stop iniziale a una ampiezza media arrotondata per eccesso al tick dal close, niente target, uscita primo tick dalle 17 o stop. Adattamento di soglia, stop e size alla volatilità. Entrata primo tick dalle 16. Parità ms aggregate a min Bid e max Ask. Prima del segnale richiedere ogni minuto, nessun incrocio né gap >60 s, ingresso entro 60 s con spread <=10% distanza stop e stop valido per entrambi. Invalidare se lacune >60 s o incroci durante esposizione. Zero ammesso in ipotesi Raw. Un trade al giorno.

Nell'ordine XAUUSD, USTEC, US500, GBPUSD, USDJPY unità per lotto 100/1/1/100000/100000, lotti minimi e passo 0,01/0,1/0,1/0,01/0,01, leva 20/20/20/30/30 controllata con order_calc_margin. Commissioni USD per lato per lotto 3,50/0/0/3,50/3,50. Slippage ipotetico in prezzo per lato 0,05/0,5/0,15/0,00003/0,003, stress raddoppia commissioni e slippage. Spread osservato. JPY convertito a ogni mark e uscita con Ask per utili, Bid per perdite. Nessun overnight. Size comune arrotondata giù al passo con budget 10 USD su peggiore distanza di ingresso allo stop più slippage stress su due lati e commissioni stress, tetto nozionale 10000 USD, astensione sotto minimo. Gap possono eccedere il budget.

Gate per ciascuno in base e stress: >=30 operazioni, netto positivo e superiore alla baseline, PF >1, DD tick <2%, contabilità verificata. Per ammettere il modello comune almeno 3 su 5 superano tutti i criteri e somma netti positiva in entrambi gli scenari. Se ammesso validare tutti e cinque con medesimi gate, altrimenti STOP. Nessuna ottimizzazione, negoziazione o pubblicazione.

TRL-025 CONCLUSA — EXP-026 SCARTATA. Protocollo 34d5ad0, codice d926bfb, 99 test superati. Riletti i digest aprile–settembre per tutti e cinque gli strumenti, incluso controllo tecnico separato Forex dopo errore di continuità. Nomi cache originali MT5, nessuna duplicazione. Selezione temporanea XAUUSD, USTEC e US500 ripristinata. Margini istantanei verificati al lotto minimo con order_calc_margin, non sono condizioni storiche certificate. Riferimenti [indici](https://cdn.icmarkets.eu/uploads/Indices-Product-Specification-Sheet-20141.pdf), [oro](https://cdn.icmarkets.eu/uploads/Commodity-Specification-Sheet.pdf), [FX](https://cdn.icmarkets.eu/uploads/Foreign-Exchange-Product-Specificiation-Sheet.pdf). Nessun ordine.

| Simbolo | Tick fino al 27 dicembre | Date | Tick sviluppo | Prefisso SHA256 manifest |
|---|---:|---:|---:|---|
| XAUUSD | 132416809 | 191 | 82928014 | 6f28fb81ce45 |
| USTEC | 53760119 | 192 | 35001821 | 263e9dabd40c |
| US500 | 19104463 | 192 | 11419226 | 50aaeb22adb1 |
| GBPUSD | 28093069 | 255 | 14067203 | 1ad157f38da6 |
| USDJPY | 23184530 | 255 | 10960962 | e057a18cb064 |

Manifest mensili tmp/TRL025-SIMBOLO.json in ordine: tick, date, spread nulli, incroci, coppie stesso ms, gap >60 s 12–20 entro blocco e giornata, mediana spread campionata ogni 100 tick in tale fascia, SHA256. Totale 256558990 tick, oro e indici da aprile, FX da gennaio. trl025.replay riceve coppie mese e blocchi di cinque giorni dal primo del mese troncati alla fine mese, estremi destri esclusi per time_msc.

| Backtest di sviluppo | N | Lordo USD | Costi USD | Netto USD | PF | DD tick | Vincenti |
|---|---:|---:|---:|---:|---:|---:|---:|
| USTEC rientro | 32 | −15,45 | 6,79 | −22,24 | 0,805 | 1,027% | 14 |
| USTEC direzionale | 32 | −44,59 | 6,995 | −51,585 | 0,615 | 0,935% | 10 |
| USTEC rientro stress | 32 | −15,45 | 10,19 | −25,64 | 0,779 | 1,042% | 14 |
| USTEC direzionale stress | 32 | −44,59 | 10,395 | −54,985 | 0,597 | 0,952% | 10 |
| US500 rientro | 48 | 9,15 | 20,80 | −11,65 | 0,937 | 0,877% | 22 |
| US500 direzionale | 48 | −48,72 | 21,12 | −69,84 | 0,724 | 1,263% | 16 |
| US500 rientro stress | 48 | 9,15 | 29,65 | −20,50 | 0,893 | 0,921% | 22 |
| US500 direzionale stress | 48 | −48,72 | 29,97 | −78,69 | 0,696 | 1,304% | 16 |

Log tmp/TRL025-dev-SIMBOLO.json, prefissi SHA256 USTEC 720431e1676bf4b6, US500 8faa1a6406895d99, XAUUSD 8991392732fec945. Contabilità riconciliata. Rientro base USTEC media −0,695 USD, peggiore −9,42 USD, 25,56 ore. US500 media −0,243 USD, peggiore −12,87 USD, 41,38 ore. Il budget nominale non garantisce il limite in esecuzione. XAUUSD 3 storie escluse, 70 senza segnale, 57 sotto quantità minima, zero operazioni. GBPUSD e USDJPY NON VERIFICATI economicamente: l'8 aprile alle 16:28 nominali intervalli di 66405 e 66301 ms con entrambe le direzioni ancora aperte, confermato dal percorso fino al gap. Nessuna interpolazione o rimozione retrospettiva. Anche ammettendo entrambe le coppie, impossibile raggiungere tre mercati idonei. Nessun totale economico sui cinque, nessuna validazione ottobre–dicembre, nessuna ottimizzazione o pubblicazione.

### TRL-026 — EXP-027/028/029, Codex, 2026-12-28, da 8f20f16, IN TEST

Tre ipotesi distinte, potenzialmente correlate. Cinque mercati, denominazioni, digest, costi, capitale, calendario nominale, margine, arrotondamenti e stress di TRL-025. Sviluppo aprile–settembre 2026 già esplorato. Solo per ammessi, validazione ottobre–24 dicembre; nessun 2024–25. 10000 USD separati. Alle 18 usare quattro H1 Bid 14–18 per evitare la finestra lacunosa di TRL-025 in esecuzione. Nessuna interpolazione. Controlli TRL-025 spostati di due ore, mancata continuità in posizione invalida il mercato. Ingresso primo ms, uscita stop o dalle 19. Distanza stop D = metà ampiezza media delle quattro ore arrotondata in alto al tick. Sizing, spread massimo 10% di D e cap come TRL-025. Baseline cash zero.

027 persistenza dopo accelerazione: ultima ampiezza > media delle tre precedenti e close fuori dal canale delle tre, seguire la rottura. 028 assorbimento: ultima barra con ombra superiore maggiore di metà range e close sotto apertura, vendere; ombra inferiore maggiore della metà e close sopra apertura, comprare. 029 recupero di liquidità: se l'ultima ampiezza è sotto media delle tre precedenti, seguire il movimento aggregato delle prime tre se almeno D in modulo. Nessun altro segnale. Vulnerabili a falsi breakout, notizie, attrito. Una configurazione ciascuna.

Selezione su 15 coppie ipotesi-mercato senza sostituzioni. Per fase >=30 operazioni, netto >0, PF >1 e DD tick <2% sia base sia stress. Inoltre test dei segni unilaterale sugli esiti stress non nulli, p<=0,05/15 (Bonferroni, indicativo per possibile dipendenza temporale). Contabilità riconciliata e netto stress positivo in almeno due mesi. Se nessuna passa, niente validazione né promozione. EA richiesto sul grafico esclusivamente in osservazione demo senza invio ordini, con stato esplicito di mancata validazione. Nessuna pubblicazione.

TRL-026 — Ricerca conclusa, nessuna ammissione. Protocollo 2237eb4, codice e7eeb3c, 101 test. Input di sviluppo TRL-025 riconciliati per SHA-256. trl026.campaign su blocchi mensili TRL-025 e medesimi manifest. Log locali tmp/TRL026-dev-SIMBOLO.json, prefissi SHA256 XAUUSD 313ba0d466b3, USTEC fd83aa6b3670, US500 56eeaa796848, GBPUSD 07852e038e9c, USDJPY 9b2b60beb128.

| Backtest sviluppo | EXP | N | Netto USD | Stress USD | PF base | DD base | p stress |
|---|---|---:|---:|---:|---:|---:|---:|
| XAUUSD | 027 | 4 | −1,00 | −1,68 | 0,931 | 0,236% | 0,688 |
| XAUUSD | 028 | 3 | −5,57 | −6,08 | 0,259 | 0,163% | 0,875 |
| XAUUSD | 029 | 5 | −1,56 | −2,41 | 0,909 | 0,164% | 0,813 |
| USTEC | 027 | 28 | −17,77 | −21,27 | 0,846 | 0,420% | 0,828 |
| USTEC | 028 | 18 | 84,31 | 82,01 | 4,057 | 0,177% | 0,407 |
| USTEC | 029 | 21 | 58,79 | 56,29 | 2,373 | 0,213% | 0,332 |

US500 (3 luglio), GBPUSD (26 maggio e 17 luglio), USDJPY (26 maggio) NON VERIFICATI. Controllo conservativo sull'intera finestra 18–19, anche se uno stop potesse precedere la lacuna. Tutte le ipotesi del mercato escluse, log parziali non utilizzati per selezione. Mancano dati per ricostruire il percorso, nessuna interpolazione. Sei prove rimanenti SCARTATE per numerosità e penalizzazione, nessuna p <=0,003333. Nessuna validazione economica ottobre–dicembre, nessuna promozione.

Integrazione utente: pubblicazione del codice e del registro autorizzata, restano locali gli archivi, i log, la configurazione MT5 e le credenziali. Richiesti aggancio al grafico e Algo Trading finale sulla sola demo. TRL_Observer.mq5 compilato in MT5-TRL/MQL5/Experts, 0 errori e avvisi. Solo diagnostica su barre H1 native, nessuna funzione di negoziazione. La compilazione non dimostra l'aggancio né l'attivazione globale.

### TRL-027 — EXP-030, Codex, 2026-12-28, da 5074d97, SCARTATA

Un tentativo. Ipotesi: una GRU condivisa riconosce sequenze e regimi con vantaggio netto rispetto alla continuazione deterministica. Rischi: eterogeneità, attrito, dati incompleti e periodi riusati. Catalogo dinamico della sola demo TRL. Universo definito da trl027_data.reason, strumenti pienamente negoziabili senza rollover non modellato, P&L convertibile direttamente in USD, griglia e margine verificabili, storico M5 con dati addestrabili. Niente selezione per rendimento. Manifest, barre, pesi e rapporti macchina locali ignorati da Git. Anno 2026 nominale server. Gennaio–agosto fit, settembre calibrazione interna, ottobre–novembre validazione, dicembre riservato e mai valutato. Dati dei periodi finali preesistenti esclusi. La quota finale ridotta tiene conto dello sviluppo già consultato fino a settembre, serve ulteriore futuro indipendente. Purga etichette a ciascun confine. Nessuna validazione se il controllo interno fallisce.

GRU 32 unità, una sola ricorrenza condivisa, sequenze di 12 M5 completate, due epoche AdamW 0,001, seed 27, ordine cronologico. Scelta per memoria breve e costo locale. MN1/W1/D1/H8/H4/H1/M30/M15/M5/M1 chiusi con maschere, corpo/range/ombre, trend, volatilità, breakout, accelerazione, volumi, spread, ora/giorno, costi e dimensione contratto, forza relativa e correlazione con aggregato contemporaneo. Normalizzazione causale per prezzo e range, standardizzazione stimata solo sul fit. Orizzonti 3 e 12 barre senza discontinuità. In unità di range medio M5, variazione close futura meno spread osservato e costi per lato per ciascuna direzione, escursioni high/low; classi salita/discesa oltre costo o neutro. Cross entropy e SmoothL1. Calibrazione per intervalli di probabilità su settembre, solo prima metà per parametri, seconda metà controllo interno. Ingresso se direzione prevalente non neutra, attesa netta positiva e limite inferiore 95% della media empirica per giorno del gruppo positivo. M1 contrario impone astensione se disponibile. Benchmark direzione delle ultime 12 barre se movimento supera attrito, pari vincoli. HOLD se direzione confermata, EXIT a deterioramento/inversione. Stop 2 range medi, confronto stop fisso vs trailing alla stessa distanza. Niente TP o break even simultanei. Nessun overnight senza swap storico: chiusura prudenziale prima del cambio giorno, finestre ignote invalidano l'esito interessato.

Un portafoglio 10000 USD, 0,10% del minore tra equity e iniziale per trade, 0,50% totale, massimo cinque e uno per simbolo. Escludere rischio comune di categoria o correlazione assoluta recente >=0,8. Costi di ricerca per lotto per lato: Forex e metalli 3,50 USD, altri zero ipotetico. Slippage per lato massimo fra un tick e metà spread corrente arrotondata sopra, stress raddoppia slippage e commissioni. Spread effettivo, nessuna posizione senza tick. Lacuna intraposizione >60 s senza prova di continuità: perdita imputata almeno pari al budget pianificato e peggiore fra questo e primo prezzo avverso osservabile, marcata incerta, nessun prezzo inventato, nessuna promozione con incertezze. Mancata copertura prima di entrare: nessuna esecuzione. Barre separate per intervalli non osservabili, nessuna attribuzione automatica della causa.

Gate sia base sia stress: almeno 30 trade per valutazione individuale, almeno 30 giorni attivi per evidenza aggregata, almeno due strumenti con 30 trade, netto positivo e superiore al benchmark, PF >1, DD <2%, nessuna incertezza, nessuno strumento oltre metà utili positivi, test dei segni su P&L giornaliero stress p<=0,025 per due modalità. Se entrambe ammesse preferenza stop fisso. Solo dopo esito interno idoneo valutare la validazione congelata. Nessun test finale automatico. Nessun ordine né paper trading.

Esito EXP-030 — SCARTATA. Protocollo c479ae2, motore 2c149ee. GRU locale addestrata e ripristinata. Nessuna entrata nel controllo storico del 16–30 settembre, sia con stop fisso sia con trailing, in entrambi gli scenari di costo. Nessuna evidenza di vantaggio economico. Il confronto deterministico contiene percorsi incerti con penalità e non certifica esecuzioni. Risultati numerici e diagnostica per strumento conservati soltanto in locale.

Limite di progetto rilevato a consuntivo. La finestra interna di 15 giorni non può soddisfare il requisito di 30 giorni attivi. Il risultato negativo per assenza di ingressi è indipendente da questo errore. Nessuna estensione retroattiva, nessuna validazione ottobre–novembre né test economico di dicembre. Prima di un eventuale nuovo esperimento occorrono una finestra sufficiente, costi e calendario verificati. TRL-027 PARZIALE per copertura storica, classificazione lacune e caricamento del monitor aggiornato da verificare. Nessun ordine.

### TRL-027 — rettifica prospettica del 28 dicembre 2026

EXP-030 resta SCARTATA. Nessun riuso retroattivo del controllo di settembre. Per la verifica prospettica della stessa versione congelata, senza riaddestramento né variazioni di soglia, controllo dal 1 gennaio al 31 marzo 2027, validazione condizionata dal 1 aprile al 30 giugno 2027, riserva chiusa dal 1 luglio. I periodi finali preesistenti restano chiusi. Prima del replay servono la finestra completa e almeno 30 date distinte, poi restano necessari 30 giorni effettivamente attivi e tutti i criteri originari. Nessuna promozione automatica. Il controllo preventivo blocca correttamente il campione futuro ancora indisponibile.

Il tariffario IC Markets EU (https://cdn.icmarkets.eu/uploads/EU-Costs-Charges-Policy.pdf, pagina 3) conferma il listino Raw Spread USD Forex e metalli preziosi. Restano da verificare le condizioni storiche effettive per simbolo. Il terminale ha registrato il caricamento di TRL_Observer su GBPUSD H1 dopo la compilazione v2. Sessioni e inizializzazione connessa non confermate dopo il riavvio del solo terminale. Nessuna inferenza di chiusura del mercato dalla sola assenza di barre. Estensione incrementale predisposta, connessione demo in timeout. Stato PARZIALE.

### TRL-027 — verifica del 28 dicembre 2026 dopo la riconnessione

Osservatore v2 verificato direttamente su GBPUSD H1 e confermato dal log TRL027 OBSERVER ACTIVE. Demo connessa, Algo Trading globale disabilitato dal terminale al cambio conto. Pannello storico, invio ordini assente. Esportazione delle sessioni correnti completata per l’intero catalogo. Aggiornamento incrementale eseguito e hash verificati. Dopo una collisione fra due acquisizioni è stato introdotto un blocco esclusivo. La verifica M5 include ora gli incrementi e controlla la cronologia.

Stato PARZIALE. Gli orari settimanali odierni non certificano festività, interruzioni o costi passati. Le lacune interne restano irrisolte in assenza di prove. Il controllo prospettico resta bloccato fino alla conclusione della finestra prevista. EXP-030 scartata, nessun nuovo test economico.

### TRL-028 — EXP-031/032, Codex, 28 dicembre 2026, da 4af6ec6, IN TEST

Due ipotesi predefinite. La persistenza delle tendenze (031) o la correzione degli eccessi (032) potrebbe sopravvivere ai costi soltanto in alcuni regimi. Confronto con continuazione incondizionata e liquidità. Screening H1 sulla cache ICMarketsEU-Demo, massimo 99999 barre per simbolo del censimento TRL-027 ammissibile con profitto diretto USD, lineare e griglia verificata. Altri feed non intercambiabili, FXCM sospeso. Timestamp nominali server. Solo fino al 2023 incluso e separatamente gennaio–settembre 2026 già di sviluppo. Esclusi 2024–25 e ottobre–dicembre 2026. Nessuna validazione finale. Possibili serie retrocompilate, selezione per sopravvivenza, condizioni odierne e intervalli già esplorati.

Walk-forward annuale espansivo per simbolo. Anni con almeno 3000 H1 positive valide e ordinate (2000 per 2026), almeno due precedenti idonei. Ristima ogni gennaio sui soli anni precedenti. Su 24 H1 contigue, segno variazione close a 6 barre, regime direzionale se valore assoluto della variazione a 23 barre supera tre range medi high-low su 24, altrimenti laterale. Separare per regime e segno. Campioni didattici ogni quattro ore di apertura nominale, esito da open successivo a open quattro ore dopo, senza buchi né cambio giorno. Apprendere media per giorno dei movimenti orientati in unità di range, al netto dei costi base. Richiesti 30 giorni per gruppo e media oltre 1,96 errori standard sopra zero. Decisione ad ogni chiusura H1, benchmark stesso segno senza filtro. Astensione su dati insufficienti o movimento nullo. Ingresso alla successiva apertura entro le 17 incluse per poter liquidare prima del rollover. Stop iniziale due range almeno distanza minima più attrito, trailing due range, uscita su cambio segno o dopo quattro barre. Gap annulla pendenti e liquida a prima apertura, esito incerto impedisce promozione.

Backtest.py, prove indipendenti 10000 USD per simbolo e anno, nessuna somma dei capitali. Long/short, rischio 0,10%, nozionale massimo 100%, griglia per lotto, una posizione. Spread fisso 90° percentile positivo H1 del passato per anno di prova, slippage per lato metà spread arrotondata sopra almeno un tick. Commissioni TRL-027 convertite per unità. Stress raddoppia tutte le componenti, stessi segnali. Nessun costo overnight ipotizzato salvo incertezze che invalidano la promozione. Ogni ipotesi richiede almeno tre annualità complete positive in maggioranza, netto medio positivo e superiore al benchmark, PF >1, drawdown <2%, almeno 30 trade per anno e nessuna uscita incerta sia base sia stress in almeno due categorie. Test dei segni esatto su medie annuali stress fra simboli contro zero e contro benchmark, p<=0,025 per entrambe le condizioni. 2026 solo diagnostica. Mancato superamento implica scarto e STOP. Nessun ordine, paper o pubblicazione. Conservare solo sintesi e impronte locali per ripresa.

### TRL-028 — CONCLUSA, EXP-031 e EXP-032 SCARTATE

Protocollo fc5d232. Screening locale con .venv Python -B trl028.py e trl028_report.py, test unittest discover 109/109. Corretto il codice di regime nel riscaldamento senza segnali (prime 23 ore), ripetute e confrontate le prime 11 elaborazioni con esito identico. Fonte unica MT5 demo, 31 simboli lineari USD, 1285267 barre dopo il filtro temporale, 27 strumenti valutabili. 117 finestre simbolo-anno 2013–23 e 27 diagnostiche 2026. Non sono anni indipendenti. CHINA50, DATAUSD, SOLUSD, XRPUSD senza finestra utile. 83 annualità corte, 57 di inizializzazione, BTCUSD 2018 invalida, BTCUSD 2020 e US500 2018 senza spread positivi pregressi. Risultati sensibili alla qualità dei dati e alla griglia attuale. Le 24 ore consecutive penalizzano i mercati con pause quotidiane. Benchmark con liquidazioni per gap. Nessuna prova tick o forward, nessuna modifica alla GRU.

031 nessun gruppo ammesso, zero operazioni. 032 operativa solo EURUSD 2015. Su 10000 USD, 278 trade, 132 vincenti, netto -140,51 USD, costi 139,50, PF 0,7325, DD 1,71%. Stress 279 trade, netto -252,36 USD, PF 0,5259, DD 2,72%. Zero operazioni per entrambe nel 2026. Nessun vantaggio rispetto alla liquidità, p unilaterale stress 1 per entrambe. Il confronto con la continuazione indiscriminata perdente non basta. Nessuna ammissione. Nessuna ottimizzazione successiva. Dati locali in cache broker, unica sintesi data/trl028.json SHA256 e927c5c00cb5ad0861e49605ab4b93a17d6f805504b968680bee1c7f3f9d2168. La cache può cambiare, nessun backup indipendente verificato. Nessun dato pubblicato.

### TRL-029 — EXP-033 e EXP-034, Codex, 28 dicembre 2026, da d785f95, IN TEST

Due sole repliche di EXP-031 e 032 con identici dati (impronte TRL-028), split, parametri, regole, rischio, costi, stress, benchmark e criteri del protocollo fc5d232. Obiettivo: verificare se le pause programmate impedivano di apprendere persistenza o inversione. Unica modifica al segnale e al training: 24 H1 osservate nello stesso anno, ammettendo solo interruzioni fino a 72 ore mancanti interamente fuori dalle sessioni settimanali esportate dalla demo per simbolo. Qualunque ora mancante anche parzialmente aperta invalida la finestra. Le sessioni attuali sono proxy, non prova del calendario storico. Nessuna interpolazione. Etichette, ordini e posizioni conservano vincoli di continuità assoluta. Confronto col precedente sulle stesse finestre, nessuna promozione se dati non confrontabili. Nessun test finale o ordine. Aggiornamento GitHub limitato a codice e documentazione.

### TRL-029 — CONCLUSA, EXP-033 e EXP-034 SCARTATE

Protocollo 53d0c54. Impronte dei 31 strumenti e finestre identiche alla base TRL-028. Recuperate 424130 finestre H1 con movimento non nullo, contando anche la diagnostica 2026. Backtest storico su 117 finestre simbolo-anno, 27 ulteriori nel 2026 separato. EXP-033 nessuna entrata. EXP-034 attiva in 13 finestre storiche, 8 positive. Base 6588 trade, PF 1,0237, media netta per prova inclusi zeri +2,65 USD, DD massimo 2,43%. Stress 6550 trade, PF 0,9499, media -5,65 USD, DD massimo 4,06%. Tre liquidazioni per gap in ciascuno scenario. Test annuale stress contro zero p=0,9375, contro benchmark p=0,0004883. Nessuno strumento supera tutti i criteri. Diagnostica 2026 PF 0,9930 base e 0,9733 stress. Concentrazione sull’energia e calendario storico incerto. Nessuna promozione o riapertura di campioni riservati. Risultati aggregati locali data/trl029.json SHA256 86139343fcc3d06dbb931284cbeeaeddedb0f149224e502f9d30840a3068e7ea.

Login automatico della sola demo verificato in due avvii. Osservatore v2 attivo su GBPUSD H1 e Algo Trading globale ripristinato su OFF. Nessuna password nel file di avvio e configurazione esclusa da Git. Suite 111 test superati.

### TRL-030/031/032 — EXP-035/036/037, 28 dicembre 2026, Codex, da f6806eb, IN TEST

Mandato continuativo limitato a energie spot lineari USD della demo (XBRUSD, XTIUSD, XNGUSD). Tre test predefiniti prima dei rendimenti, con salvataggio e verifica Git dopo ciascuno, stop anticipato se idoneo. Nessun tuning a posteriori. Tick campionati il secondo mercoledì di ogni mese alle 14 nominali per 30 minuti. Nessun riscontro 2019–23, riscontro comune aprile–settembre 2026. Replay integrale di questo intervallo comune, aprile–giugno sviluppo e luglio–settembre controllo temporale già esplorato, nessun valore di test finale. Esclusi 2024–25 e ottobre–dicembre 2026. Nessun ordine. Confronto con liquidità e variante 035. Esecuzioni distinte da quelle H1 di TRL-029.

035 inversione H1 EXP-034 con gruppi 2026 congelati e finestra 24 barre da TRL-029. 036 ipotesi eccesso temporaneo indipendente dai gruppi annuali, inversione solo se spostamento assoluto in sei ore osservate >=2 range medi e regime laterale. 037 ipotesi persistenza, seguire il movimento di sei ore solo in regime direzionale e su chiusura oltre il massimo/minimo delle 23 barre precedenti. Tutti usano range medio adattivo 24, segnale su barra chiusa entro le 16 nominali di apertura, primo tick successivo entro 60 secondi, stop fisso iniziale due range dal prezzo di entrata, uscita su inversione o azzeramento della direzione a sei barre oppure dopo quattro H1. Nessun trailing intrabar per isolare il segnale. Una posizione su tutto il portafoglio, priorità alfabetica simultanea. 10000 USD unici, rischio 0,1% del minore fra capitale corrente e iniziale, nozionale <=100%, griglie MT5. Spread Bid/Ask osservato, commissioni nulle ipotizzate come TRL-029, slippage per lato metà spread iniziale arrotondato sopra minimo un tick. Stress raddoppia spread e slippage. Tick simultanei inviluppo prudente. Gap oltre 60 secondi in posizione: perdita almeno pari al budget o peggiore movimento osservato, blocco fino a uscita prevista e veto. Ingresso mancante o prezzo invalido registrato senza esecuzione. Nessuna interpolazione.

In entrambi i trimestri e scenari: almeno 30 trade per ciascuno di due simboli, 30 giorni attivi, netto positivo, PF >1, drawdown a trade chiusi <2%, nessuna incertezza o ingresso senza tick, nessun simbolo oltre 70% dei profitti positivi. 036/037 anche superiori a 035. Test dei segni giornaliero stress unilaterale p<=0,05/3 in ogni trimestre. Se falliscono tutte, stop per esaurimento delle ipotesi preregistrate. Nessuna promozione live. Cache nativa e unica sintesi locale con hash per ripresa.

### TRL-030 — EXP-035, CONCLUSA, SCARTATA

Backtest a tick diagnostico, protocollo 0b6dff2. Sviluppo 241 operazioni, 75 incerte, netto penalizzato -704,24 USD. Controllo 263 operazioni, 77 incerte, netto penalizzato -729,76 USD, PF 0,367, DD chiuso 7,31%. Stress controllo -756,42 USD. Gas senza gruppo ammesso. I risultati con imputazioni non sono P&L eseguibili. Nessuna promozione.

### TRL-031 — EXP-036, CONCLUSA, SCARTATA

EXP-036, inversione su eccesso laterale. Stessi tick e protocollo 0b6dff2. Sviluppo 84 trade, 42 incerti, netto penalizzato -522,70 USD. Controllo 83 trade di cui 44 incerti, netto penalizzato -389,65 USD, PF 0,249 e DD chiuso 3,90%. Stress controllo -407,39 USD. Tutte le energie negative in controllo. Nessuna promozione.

### TRL-032 — EXP-037, CONCLUSA, SCARTATA

Rottura direzionale su stessi tick. Sviluppo 81 operazioni, 41 incerte, netto penalizzato -473,83 USD. Controllo 84 trade, 37 incerti, netto penalizzato -409,18 USD, PF 0,209, DD chiuso 4,09%. Stress -418,16 USD. Tutte le ipotesi respinte. 114 test tecnici superati. Impronta tick comune 7636369fde6bc72766001493d6307e8fb10a47cc0e54e685ba091289de41aae9. Gli intervalli oltre 60 secondi non provano da soli un guasto del feed.

### TRL-033 — EXP-038, Codex, 28 dicembre 2026, da a4ddf69, IN TEST

Diagnosi tecnica dopo la serie 030–032. Il confronto con le barre M5 trova un solo intervallo M5 con barra ma senza tick per simbolo. Gli intervalli fra 60 e 300 secondi sono molto più frequenti sul gas. I volumi non coincidono sempre. Nessuna modifica alle penalità. Nuova ipotesi esplorativa: un eccesso M5 dopo intensa attività può riassorbirsi nella barra seguente prima che il rischio di discontinuità domini. Una sola configurazione, stessi tre strumenti, trimestre sviluppo e controllo, portafoglio, capitale, stress e criteri di 030. Confronto con liquidità e 035, p stress <=0,05/4. Nessuna indipendenza dai test precedenti. Stop dopo questo test se la copertura impedisce una verifica credibile.

Ultime 24 M5 contigue nello stesso giorno. Ultimo corpo assoluto almeno due volte il range medio delle 23 precedenti e tick volume almeno doppio della mediana precedente. Inversione alla prima quotazione della barra seguente, uscita dopo 5 minuti, stop due range medi precedenti. Escludere solo ingressi o uscite al cambio di giorno. Stessi limiti e penalità. Nessuna ricerca delle soglie migliori. Sintesi nello stesso file locale.

### TRL-033 — EXP-038, CONCLUSA, SCARTATA

Backtest a tick diagnostico, protocollo a2f141e. Sviluppo 486 operazioni, netto penalizzato -1593,00 USD. Controllo 465 operazioni, 55 incerte, 12 ingressi senza tick, 186 perdite oltre rischio pianificato incluse imputazioni, netto penalizzato -1829,92 USD, PF 0,210, DD chiuso 18,33%. Stress 317 operazioni, -1049,30 USD con più esclusioni per spread. Anche la finestra breve fallisce la copertura. Campione comune riusato, nessuna validazione indipendente. STOP per copertura insufficiente e ipotesi respinte. 115 test tecnici superati. Conservata solo la sintesi locale data/trl030.json oltre alla cache MT5.

## TRL-034 — Ordine operativo P0 — GRU multistrumento

**28 dicembre 2026 · APERTO · DA ESEGUIRE IN LOCALE · EXP-039 riservato.** Base verificata su main al commit 55abd12, TRL-033 / EXP-038 concluso. Il presente commit registra il mandato. Nessun risultato di EXP-039 è ancora attestato.

**GO ESECUTIVO PER CODEX LOCALE. Un solo ciclo di diagnosi, intervento e collaudo integrato. Nessuna strategia alternativa, nessun microtest, nessun ordine successivo automatico.**

Obiettivo unico: spiegare quantitativamente perché EXP-030 ha prodotto zero ingressi, correggere le cause tecniche dimostrate e completare l'addestramento progressivo della stessa GRU condivisa su tutto il catalogo utilizzabile di IC Markets. Verificare se il modello apprende e se le sue decisioni producono vantaggio netto dopo i costi. Zero operazioni resta un esito possibile. Non forzare ingressi, non ridurre i criteri economici per ottenere più trade.

### Fase 1 — Diagnosi sul sistema reale

Leggere integralmente le direttive permanenti, questo registro e lo stato effettivo di bobbonauta/trading-research-lab, main, ambiente previsto `E:\EA Tester`, terminale dedicato MT5-TRL, solo ICMarketsEU-Demo. Verificare HEAD, modifiche locali, ordini, dati, hash, checkpoint, configurazioni, log e risorse disponibili. Preservare il lavoro locale, EXP-030 e tutte le evidenze precedenti. Nessun reset distruttivo.

Riutilizzare direttamente trl027.py, trl027_data.py, trl027_eval.py, trl027_audit.py, trl027_report.py, backtest.py, lab.py, TRL_Observer.mq5 ed EXPERIMENTS.md. Recuperare le correzioni applicabili di TRL-028–033 su calendario, chiusure, lacune, acquisizione incrementale, tick, esecuzione e contabilità. Nessun motore, archivio, database, registro o ramo parallelo.

Ricostruire il percorso originale di EXP-030 prima di modificarlo, usando le prove locali e, se necessario, il replay diagnostico congelato del 16–30 settembre 2026. Non riusare quel periodo come nuova validazione. Se manca un artefatto indicare quale, distinguere riproduzione esatta da ricostruzione e proseguire con le parti verificabili.

Produrre una tabella prima/dopo, globale e per simbolo, con denominatori, conteggi e percentuali per ogni passaggio:

- Osservazioni, finestre valide, campioni, inferenze, distribuzione delle probabilità e LONG/SHORT/FLAT grezzi.
- Calibrazione assente, discordanza di classe, limite inferiore assente o non positivo, rendimento previsto insufficiente, conferma M1 contraria o mancante, discontinuità temporali.
- Spread, margine, quantità minima, esposizione, posizione già aperta, correlazione, rischio, tick mancanti, esecuzioni incerte, ingressi e operazioni chiuse.
- Separare il primo motivo di esclusione dalle condizioni concomitanti osservabili. Riconciliare i totali senza doppi conteggi. Separare per scenario e gestione dello stop.

In trl027_eval.py tracciare individualmente `not direction`, `cp is None`, `np.argmax(cp) != side[i]`, `lower is None`, `lower <= 0`, `pred[i, 3 if direction == 1 else 4] <= 0`. Distinguere il FLAT originario da quello imposto dai filtri. Misurare numerosità e giorni distinti per classe e fascia di probabilità, fasce vuote, distribuzione dei limiti inferiori e segnali sopravvissuti. Verificare allineamento degli indici, segno delle uscite, etichette, squilibrio fra classi, probabilità indistinguibili, normalizzazione, unità di misura, costi duplicati, dimensionamento nullo, continuità e sessioni. Non eliminare indiscriminatamente filtri. Separare bug, scarsità di dati, apprendimento insufficiente e assenza di vantaggio.

### Fase 2 — Intervento completo e addestramento effettivo

Prima della valutazione economica registrare sotto EXP-039 la specifica congelata: ipotesi, versione, strumenti, dati e periodi, costi, caratteristiche, etichette, orizzonti, calibrazione, regole decisionali, benchmark esistente, rischio, metriche, esclusioni, criteri di successo e arresto. Mantenere separati sviluppo, monitoraggio interno, calibrazione, validazione cronologica e test finale. Evitare sovrapposizioni delle etichette, informazioni future e selezione retrospettiva. Preservare le finestre riservate, comprese quelle prospettiche di EXP-030. Non attendere il 2027 per completare il lavoro storico. Se manca un periodo indipendente, dichiarare la validazione pendente. Nessun test finale automatico. Non ripetere una finestra di 15 giorni con requisito di 30 giorni attivi.

**Catalogo e storico.** Censire dinamicamente tutti i simboli della demo, inclusi quelli fuori Market Watch e tutte le categorie offerte. Nessun limite a 31 simboli, cinque mercati o sola valuta di profitto USD. Esaminare reason() in trl027_data.py. Implementare dove verificabili conversioni storiche, griglie, margini, commissioni, swap, scadenze, rollover, rettifiche azionarie e specifiche mancanti. Distinguere:

- A — addestramento e simulazione economica completa.
- B — solo apprendimento predittivo sulle caratteristiche ed etichette verificabili, mascherando obiettivi economici non disponibili.
- C — escluso con causa documentata.

Riconciliare A+B+C con l'intero catalogo e indicare campioni effettivamente elaborati per simbolo. Nessuna esclusione opportunistica o arbitraria per carico. Non inventare tariffe, prezzi, conversioni o esecuzioni. Non usare dati di B per risultati finanziari non verificabili.

Rimuovere il vincolo fisso al 2026 dal nuovo training. Utilizzare la massima profondità gratuita scientificamente utilizzabile, prima dalla cache MT5 e dagli archivi esistenti, poi per incrementi e blocchi ripristinabili. Controllare spazio e integrità. Nessuna duplicazione o interpolazione. Adattare causalmente TRL-029 alle sessioni regolari distinguendo festività, assenza di variazioni, interruzioni e dati mancanti. Documentare i limiti dei calendari storici. Isolare i periodi compromessi senza eliminare selettivamente perdite.

**Multitimeframe.** Conservare MN1, W1, D1, H8, H4, H1, M30, M15, M5, M1 e tick per l'esecuzione simulata. Misurare copertura e maschere per ogni timeframe. Usare solo dati conoscibili al momento della decisione e barre completate. Valutare a ogni chiusura M5 durante tutte le sessioni negoziabili. Nessun vincolo 18–19, singolo ingresso giornaliero, fascia arbitraria o quota di trade.

**GRU esistente.** Eliminare il limite fisso di due epoche in train(). Conservare una sola GRU condivisa a 32 unità, AdamW, learning rate iniziale 0,001. Ciclo iniziale fino a 100 epoche, early stopping dopo 10 epoche senza miglioramento significativo. Fissare prima del training metrica e miglioramento minimo su una porzione cronologica interna allo sviluppo. Conservare checkpoint migliore e più recente. Se il limite viene raggiunto senza convergenza, dichiararlo. Non confondere il completamento delle due epoche originali con la convergenza. Non riutilizzare stati incompatibili con schema, normalizzazione o partizioni aggiornate.

Usare realmente CUDA locale sulla RTX 4070 Super 12 GB, batch compatibile con VRAM, precisione mista se compatibile, CPU Ryzen 7 5700X3D e RAM 64 GB senza saturazione permanente. Rilevare GPU, CUDA, PyTorch, memoria e picchi, tempi per epoca e totali, campioni/secondo, avanzamento, parametri addestrabili, batch e campioni unici.

Registrare curve di loss training e controllo interno, accuratezza bilanciata, precisione, recall e F1 per classe, matrice di confusione, probabilità, Brier score o equivalente, errori economici, norme dei gradienti e segnali di overfitting o underfitting.

**Apprendimento progressivo.** A ogni apertura del laboratorio recuperare l'ultimo checkpoint valido, verificare compatibilità, acquisire le differenze per simbolo, riprendere dal batch interrotto oppure aggiornare con nuovi esempi a esito maturato. Non riaddestrare da zero a ogni avvio. Evitare aggiornamenti ripetuti senza dati nuovi e il riuso incontrollato degli stessi esempi. Integrare una quota controllata di storia rappresentativa dall'archivio canonico per limitare la dimenticanza. Gestire l'arrivo tardivo di dati senza contaminare le prove congelate.

Checkpoint atomici al massimo ogni cinque minuti di training, a fine epoca e all'interruzione controllata. Conservare pesi, ottimizzatore, scheduler e precisione mista se presenti, epoca, batch, ordine campioni, generatori casuali, normalizzazione, metriche, cursori per simbolo, versione delle caratteristiche, identità dei dati e stato early stopping. Distinguere stato corrente, migliore candidato e versione congelata della stessa rete. Nessuna sostituzione automatica del modello in valutazione. Nessun servizio permanente o modifica all'avvio Windows.

Registrare anche le astensioni, con simbolo, orario, versione, probabilità, rendimento previsto, direzione, decisione e motivo. Alla maturazione associare movimento osservato, escursioni favorevoli e avverse ed errore. Includere opportunità mancate, perdite evitate e movimenti insufficienti dopo i costi. Distinguere esiti teorici da esecuzioni simulabili. Nessun feedback da dati riservati.

**Simulazione e monitoraggio.** Conservare LONG, SHORT, FLAT, HOLD, EXIT, stop e trailing esistenti. Portafoglio simulato condiviso da 10.000 USD, rischio pianificato 0,10% per operazione e 0,50% aggregato, massimo cinque posizioni e una per simbolo. Rischio esterno alla rete, nessuna martingala o mediazione delle perdite. Mantenere costi realistici, stress, vincoli e contabilità. Nessuna nuova strategia, modalità di uscita o ricerca alternativa. Solo benchmark esistente per confronto a condizioni equivalenti.

Aggiornare TRL_Observer.mq5 usando il percorso locale esistente o la minima estensione. Mostrare stato e versione, epoca, campioni, simboli, aggiornamento, probabilità LONG/SHORT/FLAT, decisione, astensione e stato validazione. Distinguere dati storici, correnti, scaduti e indisponibili. Nessun valore fittizio, nessuna funzione di invio ordini.

### Fase 3 — Unico collaudo integrato, rapporto e STOP

Percorso completo: acquisizione → preparazione → addestramento → checkpoint → ripristino → aggiornamento incrementale cronologico con dati successivi ammessi → inferenza → simulazione → diagnostica → rapporto. Documentare continuità di epoca, batch e cursori, esempi nuovi e assenza di duplicazioni indebite. Usare la suite tecnica esistente nella verifica conclusiva. Niente microtest, prototipi, script ridondanti, strategie alternative o interruzioni per conferme già coperte. Correggere gli errori sul percorso principale e riprendere dal punto valido. Non modificare retroattivamente il protocollo per ottenere ingressi.

Consegnare un solo rapporto nel registro con commit, file, prove riproducibili, cause dimostrate o limiti della ricostruzione, esclusioni prima/dopo, censimento A/B/C, profondità e campioni per simbolo, epoche, curve e metriche, GPU e tempi, evidenza di ripristino e aggiornamento, inferenze e operazioni, P&L, PF, drawdown, costi, stress, benchmark e risultati per categoria e simbolo. Documentare le metriche non definibili. Pubblicare sintesi aggregate sufficienti alla revisione, mantenendo locali i dati riservati.

Distinguere gli esiti di funzionamento tecnico, addestramento, apprendimento incrementale, capacità predittiva, validità economica e idoneità futura al paper trading. RISOLTO tecnico solo con prove del percorso richiesto. Indicare PARZIALE o BLOCCATO per requisiti mancanti, NON VERIFICATO per evidenze insufficienti e SCARTATA per ipotesi respinta. Nessuna promozione automatica. Un esito economico negativo non autorizza nuove strategie.

**Perimetro autorizzato per Codex locale.** Modifiche al solo Trading Research Lab, uso CPU/GPU locale, dipendenze gratuite necessarie nell'ambiente del progetto, acquisizione gratuita dalla demo in sola lettura, addestramento effettivo, simulazioni storiche, osservatore diagnostico, documentazione, commit e push su main di codice e sintesi pubblicabili. Vietati modifiche a Bradipo o VPS, trading reale, ordini demo, paper trading, attivazione Algo Trading, spese, GPU remote, pubblicazione di credenziali, dati proprietari, pesi o checkpoint, eliminazione delle evidenze e spegnimento, sospensione o riavvio del PC.

**STOP dopo il rapporto. Lasciare il PC acceso. Non avviare TRL-035.**

### EXP-039 — protocollo congelato prima del training, Codex, 28 dicembre 2026, base fe380b7

Una sola GRU 32 condivisa EXP-030. Verificare se più storia, maschere economiche, arresto su controllo interno e aggiornamento temporale riducono errore e producono vantaggio rispetto alla continuazione a 12 barre. Demo TRL, A contratti del catalogo verificati compatibili con il motore USD diretto o USD base, B altri contratti con serie verificabile (solo escursioni normalizzate, classe e rendimenti economici mascherati), C serie insufficienti, azioni prive di storia delle rettifiche, contratti non verificabili. Niente raccordo sintetico dei futures. Campione M5 accessibile dal terminale e storico locale, orari nominali. Pre-2024 ammesso e gennaio–aprile 2026 fit, maggio monitor interno, giugno incremento una sola passata più 10% rispetto ai nuovi esempi da storia equispaziata, luglio calibrazione, 1 agosto–15 settembre controllo economico diagnostico già consultato. Nessuna validazione indipendente, test finale e finestre riservate chiusi. Purga 12 M5 a ciascun confine. Finestre di 12 barre osservate, pause settimanali previste ammesse solo nel contesto, esiti senza buchi. Caratteristiche e target EXP-030 su dieci timeframe chiusi, maschere disponibilità, escursioni e ritorni a 3/12 M5 in unità di range, costi detratti una volta per target. Standardizzazione fit. AdamW 0,001, seed 27, batch 2048, massimo 100 epoche, pazienza 10, miglioramento minimo assoluto 0,001 sulla somma di cross entropy e SmoothL1 sul monitor. Migliore checkpoint prima dell’incremento. Confronto delle metriche sullo stesso monitor senza ulteriore selezione.

Stesse fasce, limiti inferiori per giorno, classe prevalente, attesa netta, veto M1 contrario e astensione EXP-030. Stessi benchmark e gate trl027_report.gate, costi, simulatore tick, limiti e stop fisso/trailing del protocollo c479ae2. 10000 USD, 0,10% e 0,50%, max 5, una posizione per simbolo. Spread osservato, slippage metà spread arrotondato sopra minimo un tick, commissioni ipotizzate 3,50 USD per lotto e lato Forex/metalli, zero altri, stress doppio slippage e commissioni. Nessun overnight. Incertezza oltre 60 secondi penalizzata e veto. Flussi non economici B esclusi dal portafoglio. Nessuna regolazione a posteriori né attivazione operativa.

### EXP-039 — Rapporto conclusivo TRL-034, 29 dicembre 2026

**PARZIALE tecnico. Ipotesi economica SCARTATA. Validazione indipendente NON VERIFICATA.** Main pulito aggiornato da 55abd12 a fe380b7, protocollo c30db5b prima del training, codice 9742184. Il controllo storico già esplorato non consente promozioni.

Prima, replay diagnostico delle predizioni EXP-030 archiviate del 16–30 settembre, con verifica hash di barre e checkpoint e riconciliazione di osservazioni, valide e zero ingressi. Nessun limite positivo nelle 14 fasce popolate. Il dimensionamento non veniva raggiunto. Dopo, controllo 1 agosto–15 settembre su popolazione e periodi diversi. Solo SHORT 70–80% ha limite positivo (+0,0510 range su 447 esempi in 20 giorni di luglio). Tutti i 359 segnali ammessi sono SHORT. Appena 23 giorni attivi, nove esecuzioni incerte per scenario GRU, drawdown superiore al 2% e perdita anche lorda. Entrambe le uscite falliscono il gate. Il benchmark perde di più.

#### Training e continuità

RTX 4070 SUPER, CUDA 12.8, PyTorch 2.8.0+cu128, autocast BF16, 13.902 parametri, batch 2048. Picchi durante training 2,75 GiB PyTorch e 4,38 GiB processo. Fit e monitor 362,64 s, incremento 3,44 s. Fit 2.626.642 esempi unici, maggio 641.583, giugno 669.726 nuovi più 66.972 di richiamo. Primo tentativo interrotto per import math mancante. Impronta cambiata alla ripartenza, stato incompleto conservato separatamente. Versione e009c823632700e8 ripristinata al batch 100 dopo 204.800 esempi. Arresto per pazienza a 38, scelta epoca 28. AdamW avanza da 35.924 a 36.284 passi sul candidato migliore, distanza L2 pesi 2,13819. Quattro checksum interni verificati e uscite identiche dopo ripristino congelato. Nessuno scheduler o scaler. La loss di maggio risale mentre il fit scende. Dopo giugno Brier migliora ma il richiamo SHORT scende dal 46,94 al 27,19%. Aggiornamento reale senza prova di miglioramento predittivo stabile.

Metriche maggio a 60 minuti S F L, matrice con righe vere, MAE in range per ritorni L S e movimenti alto basso.

- before balanced 0.5688125406733864, brier 0.39096529899940313, f1 [0.44275, 0.86725, 0.39362], loss 1.5363757610321045, mae [2.17987, 2.17754, 1.26811, 1.42569], matrix [[32265, 11947, 24530], [11334, 138161, 8154], [33406, 10863, 24976]], mean_prob [0.24918, 0.52397, 0.22685], precision [0.419, 0.8583, 0.43316], recall [0.46936, 0.87638, 0.36069], std_prob [0.21343, 0.39206, 0.20086]
- after balanced 0.5644582586369106, brier 0.3856780418766867, f1 [0.33402, 0.8616, 0.48197], loss 1.5368130207061768, mae [2.20341, 2.16483, 1.26283, 1.42695], matrix [[18688, 15891, 34163], [5565, 142229, 9855], [18904, 14380, 35961]], mean_prob [0.22093, 0.54522, 0.23389], precision [0.43302, 0.82452, 0.44963], recall [0.27186, 0.90219, 0.51933], std_prob [0.188, 0.38304, 0.20613]

<details><summary>Curve</summary>

Epoca|Fit|Monitor|Gradiente|Acc bil|Brier|Secondi|Esempi/s
---|---|---|---|---|---|---|---
1|2.75574|2.70704|0.7395|0.56628|0.39435|10.578|248311.77916
2|2.06822|2.25579|0.69311|0.56969|0.38753|9.297|282525.761
3|1.8609|2.00617|0.77855|0.5705|0.38631|9.734|269841.99712
4|1.74459|1.85657|0.78398|0.57011|0.38584|9.375|280175.14667
5|1.67562|1.78216|0.77077|0.57023|0.38609|9.703|270704.11213
6|1.63431|1.69415|0.85675|0.57158|0.38587|9.328|281586.83533
7|1.60468|1.6543|0.87578|0.57141|0.38556|9.609|273352.27391
8|1.58387|1.61932|0.92598|0.57224|0.38606|9.813|267669.62193
9|1.56907|1.60405|0.9973|0.5703|0.38609|10.438|251642.26863
10|1.55576|1.59309|0.96399|0.56843|0.38654|10.5|250156.38095
11|1.54524|1.58|0.92879|0.56839|0.38686|10.516|249775.77025
12|1.53771|1.56904|0.98294|0.56777|0.38677|9.781|268545.34301
13|1.53208|1.55985|1.02864|0.56701|0.38694|10.594|247936.75665
14|1.52525|1.55684|0.97097|0.56619|0.38721|10.922|240490.93573
15|1.52151|1.54616|1.00131|0.56519|0.38728|10.25|256257.7561
16|1.51689|1.54341|0.96841|0.56551|0.38798|9.328|281586.83533
17|1.51509|1.54881|1.04133|0.56555|0.38869|8.937|293906.45631
18|1.51069|1.54332|0.9813|0.56709|0.38893|9.547|275127.4746
19|1.50962|1.54025|1.03542|0.566|0.38899|9.281|283012.82189
20|1.50827|1.54137|1.05223|0.56634|0.38953|9.375|280175.14667
21|1.50402|1.53862|1.00038|0.56689|0.38971|9.219|284916.15143
22|1.50232|1.5382|0.99856|0.56774|0.38998|9.25|283961.2973
23|1.49983|1.54221|0.93596|0.56771|0.38981|10.078|260631.27605
24|1.4988|1.53788|0.98879|0.56814|0.39028|8.844|296997.06015
25|1.49654|1.53846|0.95974|0.56884|0.39051|9.187|285908.56645
26|1.49587|1.53772|0.97544|0.56867|0.39051|9.531|275589.34005
27|1.49376|1.53782|0.94821|0.56876|0.39085|9.656|272021.74814
28|1.49301|1.53638|0.94917|0.56881|0.39097|9.016|291331.189
29|1.4932|1.54036|1.03019|0.56811|0.3915|9.25|283961.2973
30|1.49188|1.54293|0.9781|0.56892|0.39159|9.625|272897.87013
31|1.49158|1.54256|1.02306|0.5695|0.39221|8.125|323279.01538
32|1.4902|1.54093|0.99089|0.57021|0.39222|9.281|283012.82189
33|1.48933|1.54118|0.98577|0.56993|0.39221|9.109|288356.78999
34|1.48796|1.54691|0.9722|0.57033|0.39256|8.563|306743.19748
35|1.48708|1.54447|0.96376|0.57059|0.39272|9.375|280175.14667
36|1.4866|1.54725|0.96477|0.57166|0.39282|8.687|302364.68286
37|1.48596|1.54748|0.96207|0.57146|0.39301|9.735|269814.27838
38|1.48364|1.54406|0.91962|0.57178|0.39308|9.203|285411.49625

</details>

#### Copertura

7.687 simboli, 45 A, 74 B (62 conversioni mancanti, 8 scadenze, 4 costi o rollover), 7.568 C con zero esempi addestrati ciascuno (7.526 azioni prive di rettifiche verificate, 15 non pienamente negoziabili, 22 senza M5 sufficiente, 5 senza fit o incremento maturo). Questi ultimi possono contribuire alla media trasversale successiva. Solo cinque B raggiungono il periodo pre-2024. Date nominali. Maschere disponibili su barre M5, ordine MN1 W1 D1 H8 H4 H1 M30 M15 M5 M1.

<details><summary>Campioni maturi e maschere</summary>

Simbolo|Tipo|Da|Fine esclusa|Barre|Fit|Maggio|Giugno|Luglio e controllo A|Disponibilità %
---|---|---|---|---|---|---|---|---|---
ADAUSD|A|2026-01-12|2026-09-16|70343|29620|8643|8426|8455/12927|92.0 100.0 100.0 100.0 100.0 100.0 99.9 99.9 100.0 0.0
AUDCAD|B|2026-01-02|2026-09-16|52619|24098|5919|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
AUDCHF|B|2026-01-02|2026-09-16|52628|24101|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
AUDJPY|B|2026-01-02|2026-09-16|52618|24097|5921|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.9 100.0 0.0
AUDNZD|B|2026-01-02|2026-09-16|52623|24098|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
AUDSGD|B|2026-01-02|2026-09-16|52624|24099|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
AUDUSD|A|2026-01-02|2026-09-16|52669|24233|5989|6201|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.9 100.0 0.0
AUS200|B|2026-01-02|2026-09-16|44610|17948|4146|4132|—|76.5 96.5 79.1 94.0 98.1 99.5 98.4 99.6 100.0 5.1
AVXUSD|A|2026-01-11|2026-09-16|70321|29496|8635|8182|8656/12975|91.8 100.0 100.0 100.0 100.0 99.9 99.9 99.9 100.0 0.0
BCHUSD|A|2026-01-07|2026-09-16|71470|30541|8310|7843|8318/12468|90.1 98.5 100.0 100.0 100.0 99.9 99.9 99.9 100.0 0.0
BNBUSD|A|2026-01-10|2026-09-16|70868|30131|8635|8180|8656/12975|91.1 99.6 100.0 100.0 100.0 99.9 99.9 99.9 100.0 0.0
BTCUSD|A|2026-01-10|2026-09-16|70913|31021|8635|8170|8656/12978|91.1 99.6 100.0 100.0 100.0 99.9 99.9 99.9 100.0 0.0
CA60|B|2022-01-12|2026-09-15|53957|39309|1346|1518|—|92.0 98.0 78.8 0.0 49.3 93.9 93.9 0.0 100.0 26.0
CADCHF|B|2026-01-02|2026-09-16|52630|24117|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
CADJPY|B|2026-01-02|2026-09-16|52622|24102|5945|6189|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.9 100.0 0.0
CHFJPY|B|2026-01-02|2026-09-16|52630|24117|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
CHFSGD|B|2026-01-02|2026-09-16|52630|24106|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
CHINA50|A|2026-01-02|2026-09-16|42873|16736|4004|4146|4414/6118|88.2 96.6 79.0 95.6 90.5 95.4 97.9 98.8 100.0 6.6
CHINAH|B|2026-01-02|2026-09-15|33412|11074|2349|2588|—|78.4 96.5 77.3 95.4 86.6 92.4 95.6 96.9 100.0 19.3
Cotton_H7|B|2026-01-02|2026-09-15|36388|15665|3819|4009|—|77.7 96.6 78.7 94.9 77.4 94.7 97.6 99.0 100.0 15.7
DE40|B|2026-01-02|2026-09-16|49107|21299|5111|5635|—|77.3 96.7 79.1 93.6 97.4 96.0 98.2 99.3 100.0 0.8
DOGUSD|A|2026-01-11|2026-09-16|70342|29675|8623|8156|8584/12975|91.8 100.0 100.0 100.0 100.0 99.9 99.9 99.9 100.0 0.0
DXY_H7|B|2026-01-02|2026-09-16|46724|20470|5095|5358|—|77.5 96.7 77.8 93.0 97.0 95.7 98.0 99.2 100.0 3.1
ES35|B|2026-01-02|2026-09-15|27355|12159|2602|2841|—|74.8 96.3 78.9 46.6 77.5 92.8 96.7 98.7 100.0 35.7
ETHUSD|A|2026-01-10|2026-09-16|70914|31036|8635|8170|8656/12978|91.1 99.6 100.0 100.0 100.0 99.9 99.9 99.9 100.0 0.0
EURAUD|B|2026-01-02|2026-09-16|52622|24098|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
EURCAD|B|2026-01-02|2026-09-16|52626|24100|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
EURCHF|B|2026-01-02|2026-09-16|52631|24118|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
EURDKK|B|2026-01-02|2026-09-16|52448|23241|5733|5975|—|77.6 96.7 79.3 93.0 96.6 99.2 99.7 99.9 100.0 0.0
EURGBP|B|2026-01-02|2026-09-16|52631|24118|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
EURHKD|B|2026-01-02|2026-09-16|52625|24100|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
EURJPY|B|2026-01-02|2026-09-16|52631|24118|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
EURNOK|B|2026-01-02|2026-09-16|52574|24118|5933|6146|—|77.5 96.7 79.4 93.2 96.7 99.2 99.6 99.8 100.0 0.0
EURNZD|B|2026-01-02|2026-09-16|52630|24106|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
EURPLN|B|2026-01-02|2026-09-16|52631|24118|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
EURSEK|B|2026-01-02|2026-09-16|52675|24197|5966|6263|—|77.6 96.7 79.3 93.2 96.6 99.2 99.6 99.9 100.0 0.0
EURSGD|B|2026-01-02|2026-09-16|52631|24118|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
EURUSD|A|2026-01-02|2026-09-16|52672|24158|5945|6248|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.9 100.0 0.0
EURZAR|B|2026-01-02|2026-09-16|52631|24118|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
F40|B|2026-01-02|2026-09-15|30158|12594|3050|3350|—|77.2 96.7 79.0 50.8 79.6 93.4 97.0 98.8 100.0 26.3
GBPAUD|B|2026-01-02|2026-09-16|52622|24098|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
GBPCAD|B|2026-01-02|2026-09-16|52627|24089|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
GBPCHF|B|2026-01-02|2026-09-16|52630|24117|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
GBPDKK|B|2026-01-02|2026-09-16|52630|24106|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
GBPJPY|B|2026-01-02|2026-09-16|52627|24104|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
GBPNOK|B|2026-01-02|2026-09-16|52573|24118|5933|6146|—|77.5 96.7 79.4 93.2 96.7 99.2 99.6 99.8 100.0 0.0
GBPNZD|B|2026-01-02|2026-09-16|52629|24102|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
GBPSEK|B|2026-01-02|2026-09-16|52603|24087|5922|6189|—|77.6 96.7 79.4 93.2 96.6 99.2 99.6 99.8 100.0 0.0
GBPSGD|B|2026-01-02|2026-09-16|52629|24105|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
GBPUSD|A|2026-01-02|2026-09-16|52630|24117|5945|6201|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
GCG27_CFD|B|2026-01-02|2026-09-16|49763|21972|5279|5748|—|77.4 96.7 79.5 93.3 97.2 96.0 98.2 99.3 100.0 3.3
HK50|B|2026-01-02|2026-09-15|32712|10349|2294|2450|—|78.3 96.5 77.2 95.4 86.5 90.0 95.2 96.8 100.0 20.3
IT40|B|2026-01-02|2026-09-15|30014|12616|3042|3335|—|77.2 96.7 78.9 51.2 80.1 94.0 97.6 99.4 100.0 26.9
JGB10Y_H7|B|2026-01-02|2026-09-15|29543|7639|1973|2460|—|81.7 97.4 73.6 90.7 92.2 93.6 94.2 97.4 100.0 29.6
JP225|B|2026-01-02|2026-09-16|50042|22084|5461|5618|—|77.6 96.7 79.5 93.5 97.0 96.0 98.2 99.3 100.0 0.1
KSMUSD|A|2026-01-12|2026-09-16|70355|30466|8635|8182|8656/12975|91.9 100.0 100.0 100.0 100.0 99.9 99.9 99.9 100.0 0.0
LTCUSD|A|2026-01-11|2026-09-16|70322|29624|8623|8170|8656/12975|91.8 100.0 100.0 100.0 100.0 99.9 99.9 99.9 100.0 0.0
MidDE50|B|2023-02-07|2026-09-15|41260|27128|1749|1909|—|85.3 96.5 79.1 31.2 78.4 89.4 95.3 0.0 100.0 31.8
NETH25|B|2026-01-02|2026-09-15|30089|12698|3026|3314|—|77.0 96.6 79.0 53.5 79.9 93.8 97.4 99.2 100.0 26.7
NOKJPY|B|2026-01-02|2026-09-16|52568|24118|5933|6146|—|77.5 96.7 79.4 93.2 96.7 99.2 99.6 99.8 100.0 0.0
NOKSEK|B|2026-01-02|2026-09-16|52476|24005|5864|6090|—|77.5 96.7 79.5 93.4 96.8 99.3 99.6 99.8 100.0 0.0
NOR25|B|2022-05-23|2026-09-15|50714|35407|1299|1589|—|91.8 97.5 78.4 19.7 74.8 87.9 94.8 0.0 100.0 28.6
NZDCAD|B|2026-01-02|2026-09-16|52631|24118|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
NZDCHF|B|2026-01-02|2026-09-16|52629|24102|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
NZDJPY|B|2026-01-02|2026-09-16|52630|24106|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
NZDUSD|A|2026-01-02|2026-09-16|52631|24118|5945|6201|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
OJ_H7|B|2026-01-02|2026-09-15|11959|3877|921|1120|—|78.9 96.5 77.8 83.4 83.5 83.9 92.5 96.8 100.0 96.1
POLUSD|A|2026-01-10|2026-09-16|70720|30823|8604|8089|8559/12573|91.1 99.6 100.0 100.0 100.0 99.9 99.9 99.9 100.0 0.0
SA40|B|2023-03-31|2026-09-15|38874|23321|1700|1728|—|89.4 97.2 77.8 26.1 70.6 95.4 95.4 0.0 100.0 32.3
SE30|B|2023-01-02|2026-09-15|42740|28765|1596|1810|—|85.9 97.0 77.8 30.5 78.0 89.2 95.2 0.0 100.0 30.2
SEKJPY|B|2026-01-02|2026-09-16|52603|24087|5922|6189|—|77.6 96.7 79.4 93.2 96.6 99.2 99.6 99.8 100.0 0.0
SGDJPY|B|2026-01-02|2026-09-16|52627|24117|5945|6201|—|77.6 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
SIH27_CFD|B|2026-06-25|2026-09-16|16207|0|0|1044|—|54.3 88.4 76.4 92.8 96.9 96.0 98.2 99.3 100.0 0.0
SOLUSD|A|2026-01-12|2026-09-16|70317|29744|8632|8182|8656/12975|91.9 100.0 100.0 100.0 100.0 99.9 99.9 99.9 100.0 0.0
STOXX50|B|2026-01-02|2026-09-15|30092|12536|3059|3322|—|77.2 96.7 79.0 50.7 79.5 93.4 97.0 98.8 100.0 29.3
SWI20|B|2026-01-05|2026-09-15|23093|9450|2097|2568|—|77.0 94.2 78.0 37.5 74.3 92.1 96.7 99.0 100.0 46.2
Sbean_H7|B|2026-01-02|2026-09-15|36959|15114|3731|3920|—|78.1 97.0 78.7 93.9 98.7 94.7 95.3 98.1 100.0 13.7
Sugar_H7|B|2026-03-16|2026-09-15|14207|3054|1970|2068|—|74.7 92.8 78.8 43.4 85.3 95.4 95.5 98.2 100.0 87.0
UK100|B|2026-01-02|2026-09-16|48482|21332|4839|5616|—|77.0 96.7 78.9 93.6 97.5 96.0 98.2 99.3 100.0 1.0
UKGB_H7|B|2026-01-02|2026-09-15|20903|8768|2031|2377|—|76.4 96.6 78.2 42.7 81.5 90.8 95.8 98.3 100.0 54.7
UNIUSD|A|2026-01-11|2026-09-16|70317|29614|8623|8180|8656/12975|91.9 100.0 100.0 100.0 100.0 99.9 99.9 99.9 100.0 0.0
US2000|A|2026-01-02|2026-09-16|50066|22083|5461|5674|6012/8388|88.5 96.7 79.6 93.7 97.1 96.0 98.2 99.3 100.0 0.1
US30|A|2026-01-02|2026-09-16|50070|22098|5461|5674|6012/8388|88.5 96.7 79.6 93.7 97.1 96.0 98.2 99.3 100.0 0.1
US500|A|2026-01-02|2026-09-16|50036|22082|5456|5671|6009/8382|88.5 96.7 79.5 93.7 97.1 96.0 98.2 99.3 100.0 0.2
USDCAD|A|2026-01-02|2026-09-16|52631|24118|5945|6201|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
USDCHF|A|2026-01-02|2026-09-16|52631|24118|5945|6201|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
USDCNH|A|2026-01-02|2026-09-16|52623|24007|5945|6201|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
USDCZK|A|2026-01-02|2026-09-16|52627|24089|5945|6201|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
USDDKK|A|2026-01-02|2026-09-16|52630|24106|5945|6201|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
USDHKD|A|2026-01-02|2026-09-16|52629|24117|5944|6201|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
USDHUF|A|2026-01-02|2026-09-16|52522|23688|5945|6201|6544/9131|88.5 96.7 79.4 93.2 96.7 99.1 99.6 99.8 100.0 0.0
USDJPY|A|2026-01-02|2026-09-16|52627|24117|5945|6201|6544/9117|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
USDMXN|A|2026-01-02|2026-09-16|52626|24070|5945|6201|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.9 100.0 0.0
USDNOK|A|2026-01-02|2026-09-16|52574|24118|5933|6146|6447/9090|88.5 96.7 79.4 93.2 96.7 99.2 99.6 99.8 100.0 0.0
USDPLN|A|2026-01-02|2026-09-16|52631|24118|5945|6201|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
USDSEK|A|2026-01-02|2026-09-16|52603|24087|5922|6189|6518/9080|88.5 96.7 79.4 93.2 96.6 99.2 99.6 99.8 100.0 0.0
USDSGD|A|2026-01-02|2026-09-16|52631|24118|5945|6201|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
USDTHB|A|2026-01-02|2026-09-16|52616|24079|5944|6175|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
USDZAR|A|2026-01-02|2026-09-16|52631|24118|5945|6201|6544/9131|88.5 96.7 79.3 93.1 96.6 99.2 99.6 99.8 100.0 0.0
UST05Y_H7|B|2026-05-15|2026-09-16|24099|0|2835|5749|—|62.6 93.1 78.7 93.1 96.8 96.1 98.2 99.3 100.0 0.2
UST10Y_H7|B|2026-05-15|2026-09-15|24081|0|2834|5748|—|62.6 93.1 78.7 93.1 96.7 96.0 98.2 99.3 100.0 0.4
UST30Y_H7|B|2026-05-15|2026-09-15|24053|0|2834|5750|—|62.5 93.1 78.8 93.2 96.9 96.2 98.2 99.3 100.0 0.4
USTEC|A|2026-01-02|2026-09-16|50070|22098|5461|5674|6012/8388|88.5 96.7 79.6 93.7 97.1 96.0 98.2 99.3 100.0 0.1
XAGAUD|B|2026-01-02|2026-09-16|49984|21977|5479|5686|—|77.5 96.7 79.4 93.5 97.2 96.0 98.2 99.3 100.0 0.0
XAGEUR|B|2026-01-02|2026-09-16|49958|21963|5479|5674|—|77.5 96.7 79.4 93.5 97.2 96.0 98.2 99.3 100.0 0.0
XAGUSD|A|2026-01-02|2026-09-16|49958|21963|5479|5674|6012/8394|88.5 96.7 79.4 93.7 97.3 96.0 98.2 99.3 100.0 0.1
XAUAUD|B|2026-01-02|2026-09-16|49963|21965|5479|5676|—|77.5 96.7 79.4 93.5 97.2 96.0 98.2 99.3 100.0 0.0
XAUCHF|B|2026-01-02|2026-09-16|49985|21977|5479|5686|—|77.5 96.7 79.4 93.5 97.2 96.0 98.2 99.3 100.0 0.0
XAUEUR|B|2026-01-02|2026-09-16|49959|21963|5479|5674|—|77.5 96.7 79.4 93.5 97.2 96.0 98.2 99.3 100.0 0.0
XAUGBP|B|2026-01-02|2026-09-16|49985|21977|5479|5686|—|77.5 96.7 79.4 93.5 97.2 96.0 98.2 99.3 100.0 0.0
XAUJPY|B|2026-01-02|2026-09-16|49985|21977|5479|5686|—|77.5 96.7 79.4 93.5 97.2 96.0 98.2 99.3 100.0 0.0
XAUUSD|A|2026-01-02|2026-09-16|49959|21963|5479|5674|6012/8406|88.5 96.7 79.4 93.7 97.3 96.0 98.2 99.3 100.0 0.2
XBRUSD|A|2026-01-02|2026-09-16|46628|20509|5059|5272|5562/7794|88.4 96.7 78.0 93.4 97.3 95.7 98.0 99.2 100.0 3.1
XNGUSD|A|2026-01-02|2026-09-16|49952|21931|5479|5674|6012/8406|88.5 96.7 79.4 93.7 97.3 96.0 98.2 99.3 100.0 2.2
XPDUSD|A|2026-01-02|2026-09-16|49958|21951|5479|5674|6012/8406|88.5 96.7 79.4 93.7 97.3 96.0 98.2 99.3 100.0 0.1
XPTUSD|A|2026-01-02|2026-09-16|49957|21950|5479|5674|6012/8406|88.5 96.7 79.4 93.7 97.3 96.0 98.2 99.3 100.0 0.1
XRPUSD|A|2026-01-11|2026-09-16|70317|29607|8635|8170|8656/12975|91.8 100.0 100.0 100.0 100.0 99.9 99.9 99.9 100.0 0.0
XTIUSD|A|2026-01-02|2026-09-16|49959|21963|5479|5674|6012/8406|88.5 96.7 79.4 93.7 97.3 96.0 98.2 99.3 100.0 0.1
XTZUSD|A|2026-01-01|2026-09-16|70992|24614|7030|6094|4674/6670|87.5 96.0 99.6 99.9 99.9 99.8 99.9 99.7 100.0 0.0

</details>

#### Diagnostica e backtest storici

Conteggi e percentuali su N per riga, 0 significa 0%. Primo veto esclusivo e condizioni simultanee G gap, F neutro, U non calibrato, D discordanza, A limite assente, N non positivo, R attesa insufficiente, O M1 contrario, P passa, M M1 mancante informativo. Per FLAT la soglia simultanea è quella SHORT senza effetto operativo. Fasce per classe e decile. Scenari 0 base, 1 stress. Importi USD, DD percentuale equity M5. PF indefinito senza perdite. Incerte penalizzate. Gruppi con contatori identici accorpati. HOLD incluso in open, uncertain in entries. Rischio comprende esposizione.

**before** N 159119, primo motivo {'disagreement': [31694, 19.91843], 'gap': [3895, 2.44785], 'neutral': [89929, 56.51682], 'nonpositive': [33601, 21.1169]}. Astensioni mature / opportunità teoriche / movimento insufficiente / perdite evitate (sovrapponibili) 150813(94.780%) 74755(46.981%) 76058(47.799%) 41618(26.155%)

<details><summary>before inferenze</summary>

Simbolo|N|Valide S F L azzerate|Primo G F U D A N R O P|Simultanei G F U D A N R O M
---|---|---|---|---
ADAUSD|4289|4203(97.995%) 0 4289(100.000%) 0 0|86(2.005%) 4203(97.995%) 0 0 0 0 0 0 0|86(2.005%) 4289(100.000%) 0 0 0 4289(100.000%) 0 0 4289(100.000%)
ALL|159119|155224(97.552%) 29314(18.423%) 92452(58.102%) 37353(23.475%) 66667(41.898%)|3895(2.448%) 89929(56.517%) 0 31694(19.918%) 0 33601(21.117%) 0 0 0|3895(2.448%) 92452(58.102%) 0 32677(20.536%) 0 159119(100.000%) 32464(20.402%) 19155(12.038%) 78304(49.211%)
AUDUSD|3167|3134(98.958%) 837(26.429%) 1189(37.543%) 1141(36.028%) 1978(62.457%)|33(1.042%) 1175(37.101%) 0 1029(32.491%) 0 930(29.365%) 0 0 0|33(1.042%) 1189(37.543%) 0 1047(33.060%) 0 3167(100.000%) 914(28.860%) 512(16.167%) 920(29.050%)
AVXUSD|4290|4204(97.995%) 16(0.373%) 4251(99.091%) 23(0.536%) 39(0.909%)|86(2.005%) 4165(97.086%) 0 10(0.233%) 0 29(0.676%) 0 0 0|86(2.005%) 4251(99.091%) 0 10(0.233%) 0 4290(100.000%) 36(0.839%) 0 4290(100.000%)
BCHUSD|4277|4053(94.763%) 4(0.094%) 4269(99.813%) 4(0.094%) 8(0.187%)|224(5.237%) 4045(94.576%) 0 0 0 8(0.187%) 0 0 0|224(5.237%) 4269(99.813%) 0 0 0 4277(100.000%) 0 0 4277(100.000%)
BNBUSD|4279|4171(97.476%) 4(0.093%) 4271(99.813%) 4(0.093%) 8(0.187%)|108(2.524%) 4163(97.289%) 0 0 0 8(0.187%) 0 0 0|108(2.524%) 4271(99.813%) 0 0 0 4279(100.000%) 8(0.187%) 0 4279(100.000%)
BTCUSD|4291|4216(98.252%) 5(0.117%) 0 4286(99.883%) 4291(100.000%)|75(1.748%) 0 0 4211(98.136%) 0 5(0.117%) 0 0 0|75(1.748%) 0 0 4284(99.837%) 0 4291(100.000%) 4014(93.545%) 0 4291(100.000%)
CHINA50|2610|2360(90.421%) 584(22.375%) 1326(50.805%) 700(26.820%) 1284(49.195%)|250(9.579%) 1202(46.054%) 0 497(19.042%) 0 661(25.326%) 0 0 0|250(9.579%) 1326(50.805%) 0 579(22.184%) 0 2610(100.000%) 401(15.364%) 681(26.092%) 5(0.192%)
DATAUSD|3147|2962(94.121%) 346(10.995%) 1711(54.369%) 1090(34.636%) 1436(45.631%)|185(5.879%) 1580(50.207%) 0 1011(32.126%) 0 371(11.789%) 0 0 0|185(5.879%) 1711(54.369%) 0 1058(33.619%) 0 3147(100.000%) 274(8.707%) 371(11.789%) 696(22.116%)
DOGUSD|4289|4192(97.738%) 0 4289(100.000%) 0 0|97(2.262%) 4192(97.738%) 0 0 0 0 0 0 0|97(2.262%) 4289(100.000%) 0 0 0 4289(100.000%) 0 0 4289(100.000%)
ETHUSD|4291|4216(98.252%) 1280(29.830%) 2431(56.653%) 580(13.517%) 1860(43.347%)|75(1.748%) 2356(54.906%) 0 194(4.521%) 0 1666(38.825%) 0 0 0|75(1.748%) 2431(56.653%) 0 194(4.521%) 0 4291(100.000%) 1857(43.277%) 0 4291(100.000%)
EURUSD|3167|3134(98.958%) 758(23.934%) 1242(39.217%) 1167(36.849%) 1925(60.783%)|33(1.042%) 1232(38.901%) 0 1046(33.028%) 0 856(27.029%) 0 0 0|33(1.042%) 1242(39.217%) 0 1062(33.533%) 0 3167(100.000%) 1016(32.081%) 449(14.177%) 919(29.018%)
GBPUSD|3167|3134(98.958%) 647(20.429%) 1290(40.733%) 1230(38.838%) 1877(59.267%)|33(1.042%) 1277(40.322%) 0 1082(34.165%) 0 775(24.471%) 0 0 0|33(1.042%) 1290(40.733%) 0 1098(34.670%) 0 3167(100.000%) 917(28.955%) 487(15.377%) 910(28.734%)
KSMUSD|4288|4187(97.645%) 0 4288(100.000%) 0 0|101(2.355%) 4187(97.645%) 0 0 0 0 0 0 0|101(2.355%) 4288(100.000%) 0 0 0 4288(100.000%) 0 0 4288(100.000%)
LTCUSD|4289|4203(97.995%) 0 4289(100.000%) 0 0|86(2.005%) 4203(97.995%) 0 0 0 0 0 0 0|86(2.005%) 4289(100.000%) 0 0 0 4289(100.000%) 0 0 4289(100.000%)
NZDUSD|3167|3134(98.958%) 778(24.566%) 1264(39.912%) 1125(35.523%) 1903(60.088%)|33(1.042%) 1247(39.375%) 0 1016(32.081%) 0 871(27.502%) 0 0 0|33(1.042%) 1264(39.912%) 0 1029(32.491%) 0 3167(100.000%) 1067(33.691%) 492(15.535%) 920(29.050%)
POLUSD|4284|4187(97.736%) 0 4284(100.000%) 0 0|97(2.264%) 4187(97.736%) 0 0 0 0 0 0 0|97(2.264%) 4284(100.000%) 0 0 0 4284(100.000%) 0 0 4284(100.000%)
SOLUSD|4289|4192(97.738%) 2441(56.913%) 933(21.753%) 915(21.334%) 3356(78.247%)|97(2.262%) 839(19.562%) 0 607(14.152%) 0 2746(64.024%) 0 0 0|97(2.262%) 933(21.753%) 0 607(14.152%) 0 4289(100.000%) 2788(65.003%) 0 4289(100.000%)
UNIUSD|4290|4204(97.995%) 3609(84.126%) 304(7.086%) 377(8.788%) 3986(92.914%)|86(2.005%) 236(5.501%) 0 348(8.112%) 0 3620(84.382%) 0 0 0|86(2.005%) 304(7.086%) 0 348(8.112%) 0 4290(100.000%) 3290(76.690%) 0 4290(100.000%)
US2000|3036|2915(96.014%) 628(20.685%) 1674(55.138%) 734(24.177%) 1362(44.862%)|121(3.986%) 1620(53.360%) 0 563(18.544%) 0 732(24.111%) 0 0 0|121(3.986%) 1674(55.138%) 0 617(20.323%) 0 3036(100.000%) 371(12.220%) 728(23.979%) 1(0.033%)
US30|3036|2915(96.014%) 701(23.090%) 1612(53.096%) 723(23.814%) 1424(46.904%)|121(3.986%) 1560(51.383%) 0 561(18.478%) 0 794(26.153%) 0 0 0|121(3.986%) 1612(53.096%) 0 608(20.026%) 0 3036(100.000%) 449(14.789%) 837(27.569%) 0
US500|3034|2913(96.012%) 618(20.369%) 1568(51.681%) 848(27.950%) 1466(48.319%)|121(3.988%) 1525(50.264%) 0 646(21.292%) 0 742(24.456%) 0 0 0|121(3.988%) 1568(51.681%) 0 705(23.237%) 0 3034(100.000%) 392(12.920%) 757(24.951%) 2(0.066%)
USDCAD|3167|3134(98.958%) 933(29.460%) 1128(35.617%) 1106(34.923%) 2039(64.383%)|33(1.042%) 1101(34.765%) 0 998(31.512%) 0 1035(32.681%) 0 0 0|33(1.042%) 1128(35.617%) 0 998(31.512%) 0 3167(100.000%) 1023(32.302%) 538(16.988%) 914(28.860%)
USDCHF|3167|3134(98.958%) 867(27.376%) 1130(35.680%) 1170(36.943%) 2037(64.320%)|33(1.042%) 1106(34.923%) 0 1073(33.881%) 0 955(30.155%) 0 0 0|33(1.042%) 1130(35.680%) 0 1075(33.944%) 0 3167(100.000%) 691(21.819%) 599(18.914%) 918(28.986%)
USDCNH|3167|3134(98.958%) 301(9.504%) 1995(62.993%) 871(27.502%) 1172(37.007%)|33(1.042%) 1973(62.299%) 0 717(22.640%) 0 444(14.020%) 0 0 0|33(1.042%) 1995(62.993%) 0 726(22.924%) 0 3167(100.000%) 277(8.746%) 485(15.314%) 907(28.639%)
USDCZK|3167|3134(98.958%) 457(14.430%) 2097(66.214%) 613(19.356%) 1070(33.786%)|33(1.042%) 2075(65.519%) 0 512(16.167%) 0 547(17.272%) 0 0 0|33(1.042%) 2097(66.214%) 0 519(16.388%) 0 3167(100.000%) 293(9.252%) 542(17.114%) 920(29.050%)
USDDKK|3167|3134(98.958%) 693(21.882%) 1421(44.869%) 1053(33.249%) 1746(55.131%)|33(1.042%) 1399(44.174%) 0 854(26.966%) 0 881(27.818%) 0 0 0|33(1.042%) 1421(44.869%) 0 860(27.155%) 0 3167(100.000%) 850(26.839%) 559(17.651%) 918(28.986%)
USDHKD|3167|3134(98.958%) 450(14.209%) 1726(54.500%) 991(31.291%) 1441(45.500%)|33(1.042%) 1707(53.900%) 0 920(29.050%) 0 507(16.009%) 0 0 0|33(1.042%) 1726(54.500%) 0 933(29.460%) 0 3167(100.000%) 200(6.315%) 374(11.809%) 912(28.797%)
USDHUF|3167|3134(98.958%) 486(15.346%) 1942(61.320%) 739(23.334%) 1225(38.680%)|33(1.042%) 1920(60.625%) 0 527(16.640%) 0 687(21.692%) 0 0 0|33(1.042%) 1942(61.320%) 0 534(16.861%) 0 3167(100.000%) 440(13.893%) 531(16.767%) 920(29.050%)
USDJPY|3167|3134(98.958%) 827(26.113%) 1312(41.427%) 1028(32.460%) 1855(58.573%)|33(1.042%) 1291(40.764%) 0 842(26.587%) 0 1001(31.607%) 0 0 0|33(1.042%) 1312(41.427%) 0 850(26.839%) 0 3167(100.000%) 858(27.092%) 553(17.461%) 920(29.050%)
USDMXN|3167|3134(98.958%) 563(17.777%) 1929(60.909%) 675(21.314%) 1238(39.091%)|33(1.042%) 1906(60.183%) 0 517(16.325%) 0 711(22.450%) 0 0 0|33(1.042%) 1929(60.909%) 0 521(16.451%) 0 3167(100.000%) 445(14.051%) 585(18.472%) 905(28.576%)
USDNOK|3166|3133(98.958%) 491(15.509%) 2092(66.077%) 583(18.414%) 1074(33.923%)|33(1.042%) 2072(65.445%) 0 470(14.845%) 0 591(18.667%) 0 0 0|33(1.042%) 2092(66.077%) 0 478(15.098%) 0 3166(100.000%) 278(8.781%) 582(18.383%) 877(27.701%)
USDPLN|3167|3134(98.958%) 530(16.735%) 2007(63.372%) 630(19.893%) 1160(36.628%)|33(1.042%) 1985(62.678%) 0 517(16.325%) 0 632(19.956%) 0 0 0|33(1.042%) 2007(63.372%) 0 524(16.546%) 0 3167(100.000%) 365(11.525%) 619(19.545%) 920(29.050%)
USDSEK|3167|3134(98.958%) 506(15.977%) 2110(66.625%) 551(17.398%) 1057(33.375%)|33(1.042%) 2082(65.740%) 0 427(13.483%) 0 625(19.735%) 0 0 0|33(1.042%) 2110(66.625%) 0 429(13.546%) 0 3167(100.000%) 331(10.452%) 598(18.882%) 916(28.923%)
USDSGD|3167|3134(98.958%) 757(23.903%) 1212(38.270%) 1198(37.828%) 1955(61.730%)|33(1.042%) 1193(37.670%) 0 1046(33.028%) 0 895(28.260%) 0 0 0|33(1.042%) 1212(38.270%) 0 1060(33.470%) 0 3167(100.000%) 1064(33.596%) 534(16.861%) 920(29.050%)
USDTHB|3167|3134(98.958%) 755(23.840%) 1354(42.753%) 1058(33.407%) 1813(57.247%)|33(1.042%) 1333(42.090%) 0 851(26.871%) 0 950(29.997%) 0 0 0|33(1.042%) 1354(42.753%) 0 859(27.123%) 0 3167(100.000%) 939(29.650%) 459(14.493%) 800(25.260%)
USDZAR|3167|3134(98.958%) 465(14.683%) 1989(62.804%) 713(22.513%) 1178(37.196%)|33(1.042%) 1969(62.172%) 0 533(16.830%) 0 632(19.956%) 0 0 0|33(1.042%) 1989(62.804%) 0 540(17.051%) 0 3167(100.000%) 386(12.188%) 542(17.114%) 932(29.428%)
USTEC|3036|2915(96.014%) 757(24.934%) 1607(52.931%) 672(22.134%) 1429(47.069%)|121(3.986%) 1556(51.252%) 0 530(17.457%) 0 829(27.306%) 0 0 0|121(3.986%) 1607(52.931%) 0 577(19.005%) 0 3036(100.000%) 434(14.295%) 860(28.327%) 0
XAGUSD|3036|2915(96.014%) 493(16.238%) 1606(52.899%) 937(30.863%) 1430(47.101%)|121(3.986%) 1558(51.318%) 0 730(24.045%) 0 627(20.652%) 0 0 0|121(3.986%) 1606(52.899%) 0 791(26.054%) 0 3036(100.000%) 347(11.430%) 678(22.332%) 11(0.362%)
XAUUSD|3036|2915(96.014%) 768(25.296%) 1570(51.713%) 698(22.991%) 1466(48.287%)|121(3.986%) 1515(49.901%) 0 552(18.182%) 0 848(27.931%) 0 0 0|121(3.986%) 1570(51.713%) 0 590(19.433%) 0 3036(100.000%) 472(15.547%) 808(26.614%) 11(0.362%)
XBRUSD|2820|2699(95.709%) 477(16.915%) 1306(46.312%) 1037(36.773%) 1514(53.688%)|121(4.291%) 1250(44.326%) 0 890(31.560%) 0 559(19.823%) 0 0 0|121(4.291%) 1306(46.312%) 0 944(33.475%) 0 2820(100.000%) 406(14.397%) 698(24.752%) 11(0.390%)
XNGUSD|3036|2915(96.014%) 382(12.582%) 1398(46.047%) 1256(41.370%) 1638(53.953%)|121(3.986%) 1357(44.697%) 0 1091(35.935%) 0 467(15.382%) 0 0 0|121(3.986%) 1398(46.047%) 0 1160(38.208%) 0 3036(100.000%) 233(7.675%) 398(13.109%) 253(8.333%)
XPDUSD|3036|2915(96.014%) 645(21.245%) 1515(49.901%) 876(28.854%) 1521(50.099%)|121(3.986%) 1474(48.551%) 0 690(22.727%) 0 751(24.736%) 0 0 0|121(3.986%) 1515(49.901%) 0 747(24.605%) 0 3036(100.000%) 384(12.648%) 780(25.692%) 11(0.362%)
XPTUSD|3036|2915(96.014%) 738(24.308%) 1509(49.704%) 789(25.988%) 1527(50.296%)|121(3.986%) 1461(48.123%) 0 630(20.751%) 0 824(27.141%) 0 0 0|121(3.986%) 1509(49.704%) 0 680(22.398%) 0 3036(100.000%) 397(13.076%) 797(26.252%) 11(0.362%)
XRPUSD|4290|4204(97.995%) 2249(52.424%) 13(0.303%) 2028(47.273%) 4277(99.697%)|86(2.005%) 3(0.070%) 0 1975(46.037%) 0 2226(51.888%) 0 0 0|86(2.005%) 13(0.303%) 0 2014(46.946%) 0 4290(100.000%) 3108(72.448%) 0 4290(100.000%)
XTIUSD|3036|2915(96.014%) 468(15.415%) 1434(47.233%) 1134(37.352%) 1602(52.767%)|121(3.986%) 1371(45.158%) 0 981(32.312%) 0 563(18.544%) 0 0 0|121(3.986%) 1434(47.233%) 0 1022(33.663%) 0 3036(100.000%) 449(14.789%) 722(23.781%) 12(0.395%)
XTZUSD|4276|4078(95.370%) 0 4276(100.000%) 0 0|198(4.630%) 4078(95.370%) 0 0 0 0 0 0 0|198(4.630%) 4276(100.000%) 0 0 0 4276(100.000%) 0 0 4276(100.000%)

</details>


<details><summary>before calibrazione</summary>

Fascia|Giorni|Campioni|Limite|Inferenze
---|---|---|---|---
S0|0|0|—|0
S1|0|0|—|0
S2|0|0|—|0
S3|15|7809|-1.54792|7151(4.494%)
S4|15|23665|-0.64466|21461(13.487%)
S5|12|971|-0.38665|702(0.441%)
S6|0|0|—|0
S7|0|0|—|0
S8|0|0|—|0
S9|0|0|—|0
F0|0|0|—|0
F1|0|0|—|0
F2|0|0|—|0
F3|15|3763|-1.74698|4637(2.914%)
F4|15|5931|-2.05671|7130(4.481%)
F5|15|5067|-2.14553|5795(3.642%)
F6|15|4645|-2.54289|6044(3.798%)
F7|15|5306|-2.96946|7775(4.886%)
F8|15|8953|-3.49877|11763(7.393%)
F9|15|49829|-26.18086|49308(30.988%)
L0|0|0|—|0
L1|0|0|—|0
L2|0|0|—|0
L3|15|3789|-1.21442|4676(2.939%)
L4|15|26797|-0.54352|22518(14.152%)
L5|14|5357|-0.80778|10053(6.318%)
L6|4|20|-3.3966|106(0.067%)
L7|0|0|—|0
L8|0|0|—|0
L9|0|0|—|0

</details>


Caso|N|Giorni|Lordo|Costi|Netto|PF|DD %|Incerte|Oltre rischio|Max aperte
---|---|---|---|---|---|---|---|---|---|---
fixed0|0|0|0|0|0|—|0.0|0|0|0
fixed1|0|0|0|0|0|—|0.0|0|0|0
trailing0|0|0|0|0|0|—|0.0|0|0|0
trailing1|0|0|0|0|0|—|0.0|0|0|0
benchmark0|3450|15|-1050.615|3208.637|-4259.252|0.3697|42.681|113|129|4
benchmark1|3428|15|-889.3972|4696.0504|-5585.4476|0.2548|55.878|118|256|4

<details><summary>before contributi con ingressi, altri nulli</summary>

Caso|Simbolo o gruppo|N|Netto|Costi|PF
---|---|---|---|---|---
benchmark0|AUDUSD|436|-615.8|525.87|0.2925
benchmark0|BCHUSD|84|-272.58|245.04|0.0759
benchmark0|BNBUSD|13|-53.63|49.37|0.0
benchmark0|BTCUSD|457|-356.32|158.41|0.6447
benchmark0|CHINA50|144|-279.67|288.81|0.0714
benchmark0|Commodities|1049|-1274.58|705.26|0.3896
benchmark0|Crypto|606|-796.54|545.09|0.471
benchmark0|DATAUSD|2|-8.76|8.64|0.0
benchmark0|ETHUSD|7|-16.81|15.13|0.1389
benchmark0|EURUSD|202|-259.02|242.36|0.2791
benchmark0|Forex|889|-1194.74|1070.84|0.2846
benchmark0|GBPUSD|74|-43.28|66.04|0.5775
benchmark0|Indices|906|-993.39|887.45|0.3348
benchmark0|NZDUSD|49|-59.32|59.08|0.263
benchmark0|SOLUSD|20|-75.81|53.04|0.0
benchmark0|US2000|413|-595.99|431.21|0.1874
benchmark0|US30|155|23.02|57.73|1.1426
benchmark0|US500|132|-92.32|89.17|0.5771
benchmark0|USDCAD|42|-89.73|70.27|0.0845
benchmark0|USDCHF|28|-35.81|21.55|0.3063
benchmark0|USDCNH|10|-20.44|19.17|0.0
benchmark0|USDCZK|1|-2.01|2.36|0.0
benchmark0|USDHKD|2|-6.83|5.9|0.0
benchmark0|USDHUF|5|-15.44|10.28|0.0
benchmark0|USDJPY|25|-18.59|23.35|0.4297
benchmark0|USDMXN|7|-9.86|6.49|0.1615
benchmark0|USDNOK|1|-1.27|2.16|0.0
benchmark0|USDPLN|2|-2.7|4.45|0.0
benchmark0|USDSEK|1|-2.4|1.92|0.0
benchmark0|USDSGD|1|-3.23|2.33|0.0
benchmark0|USDTHB|3|-9.02|7.26|0.0
benchmark0|USTEC|62|-48.43|20.53|0.3868
benchmark0|XAGUSD|489|-376.61|346.12|0.4475
benchmark0|XAUUSD|66|-48.73|16.26|0.5363
benchmark0|XBRUSD|306|-7.16|92.58|0.9826
benchmark0|XNGUSD|151|-788.96|220.3|0.0232
benchmark0|XRPUSD|23|-12.63|15.46|0.7494
benchmark0|XTIUSD|37|-53.12|30.0|0.3625
benchmark1|AUDUSD|432|-969.86|879.0|0.1409
benchmark1|BCHUSD|86|-356.68|329.62|0.0354
benchmark1|BNBUSD|13|-71.5|67.58|0.0
benchmark1|BTCUSD|453|-378.47|210.25|0.5957
benchmark1|CHINA50|136|-360.16|365.53|0.0334
benchmark1|Commodities|1048|-1475.04|1034.84|0.3022
benchmark1|Crypto|610|-957.55|743.23|0.3863
benchmark1|DATAUSD|3|-12.78|12.96|0.0
benchmark1|ETHUSD|11|-28.76|25.2|0.0479
benchmark1|EURUSD|206|-416.43|394.99|0.1236
benchmark1|Forex|890|-1874.1|1745.14|0.1334
benchmark1|GBPUSD|74|-86.42|105.08|0.3117
benchmark1|Indices|880|-1278.76|1172.84|0.2288
benchmark1|NZDUSD|49|-98.25|97.92|0.1053
benchmark1|SOLUSD|21|-91.03|75.86|0.0
benchmark1|US2000|365|-672.19|551.46|0.1257
benchmark1|US30|132|-28.76|72.81|0.8056
benchmark1|US500|187|-158.06|155.99|0.4498
benchmark1|USDCAD|42|-124.48|107.16|0.0276
benchmark1|USDCHF|28|-48.92|35.33|0.1201
benchmark1|USDCNH|10|-31.48|30.18|0.0
benchmark1|USDCZK|2|-8.15|8.85|0.0
benchmark1|USDHKD|2|-10.46|9.63|0.0
benchmark1|USDHUF|5|-13.74|10.9|0.0
benchmark1|USDJPY|25|-30.86|34.88|0.2254
benchmark1|USDMXN|7|-11.25|8.6|0.0604
benchmark1|USDNOK|1|-1.21|1.65|0.0
benchmark1|USDPLN|2|-4.34|5.37|0.0
benchmark1|USDSEK|1|-3.43|2.95|0.0
benchmark1|USDSGD|1|-4.75|3.93|0.0
benchmark1|USDTHB|3|-10.08|8.71|0.0
benchmark1|USTEC|60|-59.6|27.05|0.2701
benchmark1|XAGUSD|488|-547.33|498.23|0.2764
benchmark1|XAUUSD|44|-28.07|18.17|0.5824
benchmark1|XBRUSD|323|-50.79|129.94|0.8743
benchmark1|XNGUSD|153|-785.71|342.3|0.0137
benchmark1|XRPUSD|23|-18.34|21.77|0.6263
benchmark1|XTIUSD|40|-63.14|46.2|0.2938

</details>


<details><summary>before fixed0 fixed1 trailing0 trailing1</summary>

Simbolo|N|insufficient edge open risk correlation spread minimum margin missing_ticks entries EXIT uncertain HOLD
---|---|---
ADAUSD|4289|86(2.005%) 4203(97.995%) 0 0 0 0 0 0 0 0 0 0 0
AUDUSD|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
AVXUSD|4290|86(2.005%) 4204(97.995%) 0 0 0 0 0 0 0 0 0 0 0
BCHUSD|4277|224(5.237%) 4053(94.763%) 0 0 0 0 0 0 0 0 0 0 0
BNBUSD|4279|108(2.524%) 4171(97.476%) 0 0 0 0 0 0 0 0 0 0 0
BTCUSD|4291|75(1.748%) 4216(98.252%) 0 0 0 0 0 0 0 0 0 0 0
CHINA50|2610|250(9.579%) 2360(90.421%) 0 0 0 0 0 0 0 0 0 0 0
DATAUSD|3147|185(5.879%) 2962(94.121%) 0 0 0 0 0 0 0 0 0 0 0
DOGUSD|4289|97(2.262%) 4192(97.738%) 0 0 0 0 0 0 0 0 0 0 0
ETHUSD|4291|75(1.748%) 4216(98.252%) 0 0 0 0 0 0 0 0 0 0 0
EURUSD|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
GBPUSD|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
KSMUSD|4288|101(2.355%) 4187(97.645%) 0 0 0 0 0 0 0 0 0 0 0
LTCUSD|4289|86(2.005%) 4203(97.995%) 0 0 0 0 0 0 0 0 0 0 0
NZDUSD|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
POLUSD|4284|97(2.264%) 4187(97.736%) 0 0 0 0 0 0 0 0 0 0 0
SOLUSD|4289|97(2.262%) 4192(97.738%) 0 0 0 0 0 0 0 0 0 0 0
UNIUSD|4290|86(2.005%) 4204(97.995%) 0 0 0 0 0 0 0 0 0 0 0
US2000|3036|121(3.986%) 2915(96.014%) 0 0 0 0 0 0 0 0 0 0 0
US30|3036|121(3.986%) 2915(96.014%) 0 0 0 0 0 0 0 0 0 0 0
US500|3034|121(3.988%) 2913(96.012%) 0 0 0 0 0 0 0 0 0 0 0
USDCAD|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDCHF|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDCNH|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDCZK|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDDKK|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDHKD|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDHUF|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDJPY|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDMXN|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDNOK|3166|33(1.042%) 3133(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDPLN|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDSEK|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDSGD|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDTHB|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USDZAR|3167|33(1.042%) 3134(98.958%) 0 0 0 0 0 0 0 0 0 0 0
USTEC|3036|121(3.986%) 2915(96.014%) 0 0 0 0 0 0 0 0 0 0 0
XAGUSD|3036|121(3.986%) 2915(96.014%) 0 0 0 0 0 0 0 0 0 0 0
XAUUSD|3036|121(3.986%) 2915(96.014%) 0 0 0 0 0 0 0 0 0 0 0
XBRUSD|2820|121(4.291%) 2699(95.709%) 0 0 0 0 0 0 0 0 0 0 0
XNGUSD|3036|121(3.986%) 2915(96.014%) 0 0 0 0 0 0 0 0 0 0 0
XPDUSD|3036|121(3.986%) 2915(96.014%) 0 0 0 0 0 0 0 0 0 0 0
XPTUSD|3036|121(3.986%) 2915(96.014%) 0 0 0 0 0 0 0 0 0 0 0
XRPUSD|4290|86(2.005%) 4204(97.995%) 0 0 0 0 0 0 0 0 0 0 0
XTIUSD|3036|121(3.986%) 2915(96.014%) 0 0 0 0 0 0 0 0 0 0 0
XTZUSD|4276|198(4.630%) 4078(95.370%) 0 0 0 0 0 0 0 0 0 0 0
ALL|159119|3895(2.448%) 155224(97.552%) 0 0 0 0 0 0 0 0 0 0 0

</details>


<details><summary>before benchmark0</summary>

Simbolo|N|insufficient edge open risk correlation spread minimum margin missing_ticks entries EXIT uncertain HOLD
---|---|---
ADAUSD|4289|86(2.005%) 4109(95.803%) 0 0 91(2.122%) 1(0.023%) 2(0.047%) 0 0 0 0 0 0
AUDUSD|3167|35(1.105%) 1003(31.670%) 1154(36.438%) 0 537(16.956%) 2(0.063%) 0 0 0 436(13.767%) 436(13.767%) 0 749(23.650%)
AVXUSD|4290|88(2.051%) 3087(71.958%) 0 0 992(23.124%) 0 123(2.867%) 0 0 0 0 0 0
BCHUSD|4277|225(5.261%) 3028(70.797%) 351(8.207%) 0 586(13.701%) 0 0 0 3(0.070%) 84(1.964%) 84(1.964%) 1(0.023%) 283(6.617%)
BNBUSD|4279|108(2.524%) 3760(87.871%) 34(0.795%) 0 364(8.507%) 0 0 0 0 13(0.304%) 13(0.304%) 0 24(0.561%)
BTCUSD|4291|79(1.841%) 84(1.958%) 2983(69.518%) 0 685(15.964%) 0 0 0 3(0.070%) 457(10.650%) 457(10.650%) 8(0.186%) 2598(60.545%)
CHINA50|2610|250(9.579%) 1756(67.280%) 240(9.195%) 0 205(7.854%) 2(0.077%) 11(0.421%) 0 2(0.077%) 144(5.517%) 144(5.517%) 0 106(4.061%)
DATAUSD|3147|185(5.879%) 2781(88.370%) 0 1(0.032%) 178(5.656%) 0 0 0 0 2(0.064%) 2(0.064%) 0 0
DOGUSD|4289|97(2.262%) 4183(97.529%) 0 0 9(0.210%) 0 0 0 0 0 0 0 0
ETHUSD|4291|81(1.888%) 2015(46.959%) 23(0.536%) 0 2163(50.408%) 0 0 0 2(0.047%) 7(0.163%) 7(0.163%) 0 16(0.373%)
EURUSD|3167|37(1.168%) 1125(35.523%) 515(16.261%) 1(0.032%) 1282(40.480%) 4(0.126%) 0 0 1(0.032%) 202(6.378%) 202(6.378%) 0 329(10.388%)
GBPUSD|3167|35(1.105%) 1267(40.006%) 149(4.705%) 0 1640(51.784%) 1(0.032%) 0 0 1(0.032%) 74(2.337%) 74(2.337%) 0 77(2.431%)
KSMUSD|4288|101(2.355%) 4187(97.645%) 0 0 0 0 0 0 0 0 0 0 0
LTCUSD|4289|86(2.005%) 4156(96.899%) 0 0 47(1.096%) 0 0 0 0 0 0 0 0
NZDUSD|3167|33(1.042%) 1311(41.396%) 97(3.063%) 0 1674(52.858%) 3(0.095%) 0 0 0 49(1.547%) 49(1.547%) 0 49(1.547%)
POLUSD|4284|97(2.264%) 4187(97.736%) 0 0 0 0 0 0 0 0 0 0 0
SOLUSD|4289|108(2.518%) 1235(28.795%) 48(1.119%) 0 2875(67.032%) 0 0 0 3(0.070%) 20(0.466%) 20(0.466%) 3(0.070%) 32(0.746%)
UNIUSD|4290|89(2.075%) 2524(58.834%) 0 0 1669(38.904%) 0 8(0.186%) 0 0 0 0 0 0
US2000|3036|122(4.018%) 1083(35.672%) 736(24.242%) 0 603(19.862%) 0 74(2.437%) 0 5(0.165%) 413(13.603%) 413(13.603%) 8(0.264%) 346(11.397%)
US30|3036|125(4.117%) 1216(40.053%) 292(9.618%) 0 1142(37.615%) 0 99(3.261%) 0 7(0.231%) 155(5.105%) 155(5.105%) 1(0.033%) 143(4.710%)
US500|3034|127(4.186%) 1361(44.858%) 259(8.537%) 0 1151(37.937%) 0 0 0 4(0.132%) 132(4.351%) 132(4.351%) 1(0.033%) 131(4.318%)
USDCAD|3167|36(1.137%) 1392(43.953%) 67(2.116%) 2(0.063%) 1624(51.279%) 3(0.095%) 0 0 1(0.032%) 42(1.326%) 42(1.326%) 0 29(0.916%)
USDCHF|3167|35(1.105%) 1268(40.038%) 46(1.452%) 0 1787(56.426%) 3(0.095%) 0 0 0 28(0.884%) 28(0.884%) 0 18(0.568%)
USDCNH|3167|33(1.042%) 2087(65.898%) 18(0.568%) 0 1018(32.144%) 1(0.032%) 0 0 0 10(0.316%) 10(0.316%) 0 8(0.253%)
USDCZK|3167|33(1.042%) 2761(87.180%) 1(0.032%) 0 371(11.715%) 0 0 0 0 1(0.032%) 1(0.032%) 0 0
USDDKK|3167|38(1.200%) 1511(47.711%) 0 0 1616(51.026%) 1(0.032%) 0 0 1(0.032%) 0 0 0 0
USDHKD|3167|33(1.042%) 3041(96.021%) 7(0.221%) 0 84(2.652%) 0 0 0 0 2(0.063%) 2(0.063%) 0 5(0.158%)
USDHUF|3167|33(1.042%) 2417(76.318%) 4(0.126%) 0 706(22.292%) 2(0.063%) 0 0 0 5(0.158%) 5(0.158%) 0 0
USDJPY|3167|36(1.137%) 1235(38.996%) 43(1.358%) 0 1825(57.626%) 1(0.032%) 0 0 2(0.063%) 25(0.789%) 25(0.789%) 0 19(0.600%)
USDMXN|3167|35(1.105%) 1918(60.562%) 8(0.253%) 0 1197(37.796%) 1(0.032%) 0 0 1(0.032%) 7(0.221%) 7(0.221%) 0 1(0.032%)
USDNOK|3166|33(1.042%) 2600(82.123%) 2(0.063%) 0 528(16.677%) 2(0.063%) 0 0 0 1(0.032%) 1(0.032%) 0 1(0.032%)
USDPLN|3167|33(1.042%) 2607(82.318%) 4(0.126%) 0 521(16.451%) 0 0 0 0 2(0.063%) 2(0.063%) 0 2(0.063%)
USDSEK|3167|34(1.074%) 2587(81.686%) 2(0.063%) 0 540(17.051%) 3(0.095%) 0 0 0 1(0.032%) 1(0.032%) 0 1(0.032%)
USDSGD|3167|34(1.074%) 1589(50.174%) 2(0.063%) 0 1541(48.658%) 0 0 0 0 1(0.032%) 1(0.032%) 0 1(0.032%)
USDTHB|3167|33(1.042%) 1709(53.963%) 4(0.126%) 0 1418(44.774%) 0 0 0 0 3(0.095%) 3(0.095%) 0 1(0.032%)
USDZAR|3167|33(1.042%) 2466(77.865%) 0 0 666(21.029%) 1(0.032%) 0 0 1(0.032%) 0 0 0 0
USTEC|3036|126(4.150%) 1373(45.224%) 99(3.261%) 0 1358(44.730%) 0 13(0.428%) 0 5(0.165%) 62(2.042%) 62(2.042%) 0 39(1.285%)
XAGUSD|3036|125(4.117%) 1049(34.552%) 849(27.964%) 0 516(16.996%) 0 0 0 8(0.264%) 489(16.107%) 489(16.107%) 0 369(12.154%)
XAUUSD|3036|129(4.249%) 1311(43.182%) 121(3.986%) 0 1259(41.469%) 0 142(4.677%) 0 8(0.264%) 66(2.174%) 66(2.174%) 0 60(1.976%)
XBRUSD|2820|129(4.574%) 865(30.674%) 585(20.745%) 0 924(32.766%) 0 0 0 11(0.390%) 306(10.851%) 306(10.851%) 0 286(10.142%)
XNGUSD|3036|127(4.183%) 1362(44.862%) 130(4.282%) 0 1247(41.074%) 1(0.033%) 0 0 18(0.593%) 151(4.974%) 151(4.974%) 87(2.866%) 76(2.503%)
XPDUSD|3036|121(3.986%) 2827(93.116%) 0 0 86(2.833%) 0 2(0.066%) 0 0 0 0 0 0
XPTUSD|3036|121(3.986%) 2682(88.340%) 0 0 230(7.576%) 0 3(0.099%) 0 0 0 0 0 0
XRPUSD|4290|101(2.354%) 113(2.634%) 147(3.427%) 0 3902(90.956%) 0 0 0 4(0.093%) 23(0.536%) 23(0.536%) 0 127(2.960%)
XTIUSD|3036|127(4.183%) 1206(39.723%) 59(1.943%) 0 1595(52.536%) 0 0 0 12(0.395%) 37(1.219%) 37(1.219%) 4(0.132%) 27(0.889%)
XTZUSD|4276|198(4.630%) 3985(93.195%) 0 0 93(2.175%) 0 0 0 0 0 0 0 0
ALL|159119|4010(2.520%) 97419(61.224%) 9079(5.706%) 4(0.003%) 44545(27.995%) 32(0.020%) 477(0.300%) 0 103(0.065%) 3450(2.168%) 3450(2.168%) 113(0.071%) 5953(3.741%)

</details>


<details><summary>before benchmark1</summary>

Simbolo|N|insufficient edge open risk correlation spread minimum margin missing_ticks entries EXIT uncertain HOLD
---|---|---
ADAUSD|4289|86(2.005%) 4109(95.803%) 0 0 91(2.122%) 1(0.023%) 2(0.047%) 0 0 0 0 0 0
AUDUSD|3167|35(1.105%) 1007(31.797%) 1146(36.186%) 0 545(17.209%) 2(0.063%) 0 0 0 432(13.641%) 432(13.641%) 0 745(23.524%)
AVXUSD|4290|88(2.051%) 3087(71.958%) 0 0 992(23.124%) 0 123(2.867%) 0 0 0 0 0 0
BCHUSD|4277|225(5.261%) 3027(70.774%) 360(8.417%) 0 576(13.467%) 0 0 0 3(0.070%) 86(2.011%) 86(2.011%) 1(0.023%) 291(6.804%)
BNBUSD|4279|108(2.524%) 3760(87.871%) 34(0.795%) 0 364(8.507%) 0 0 0 0 13(0.304%) 13(0.304%) 0 24(0.561%)
BTCUSD|4291|79(1.841%) 84(1.958%) 2947(68.679%) 0 718(16.733%) 0 7(0.163%) 0 3(0.070%) 453(10.557%) 453(10.557%) 8(0.186%) 2565(59.776%)
CHINA50|2610|250(9.579%) 1766(67.663%) 230(8.812%) 0 204(7.816%) 2(0.077%) 20(0.766%) 0 2(0.077%) 136(5.211%) 136(5.211%) 0 106(4.061%)
DATAUSD|3147|185(5.879%) 2780(88.338%) 1(0.032%) 1(0.032%) 177(5.624%) 0 0 0 0 3(0.095%) 3(0.095%) 0 0
DOGUSD|4289|97(2.262%) 4183(97.529%) 0 0 9(0.210%) 0 0 0 0 0 0 0 0
ETHUSD|4291|81(1.888%) 2011(46.866%) 32(0.746%) 0 2154(50.198%) 0 0 0 2(0.047%) 11(0.256%) 11(0.256%) 0 21(0.489%)
EURUSD|3167|37(1.168%) 1122(35.428%) 521(16.451%) 1(0.032%) 1275(40.259%) 4(0.126%) 0 0 1(0.032%) 206(6.505%) 206(6.505%) 0 331(10.452%)
GBPUSD|3167|35(1.105%) 1267(40.006%) 149(4.705%) 0 1640(51.784%) 1(0.032%) 0 0 1(0.032%) 74(2.337%) 74(2.337%) 0 77(2.431%)
KSMUSD|4288|101(2.355%) 4187(97.645%) 0 0 0 0 0 0 0 0 0 0 0
LTCUSD|4289|86(2.005%) 4156(96.899%) 0 0 47(1.096%) 0 0 0 0 0 0 0 0
NZDUSD|3167|33(1.042%) 1311(41.396%) 97(3.063%) 0 1674(52.858%) 3(0.095%) 0 0 0 49(1.547%) 49(1.547%) 0 49(1.547%)
POLUSD|4284|97(2.264%) 4187(97.736%) 0 0 0 0 0 0 0 0 0 0 0
SOLUSD|4289|108(2.518%) 1234(28.771%) 64(1.492%) 0 2859(66.659%) 0 0 0 3(0.070%) 21(0.490%) 21(0.490%) 3(0.070%) 47(1.096%)
UNIUSD|4290|89(2.075%) 2524(58.834%) 0 0 1669(38.904%) 0 8(0.186%) 0 0 0 0 0 0
US2000|3036|122(4.018%) 1129(37.187%) 649(21.377%) 0 632(20.817%) 0 134(4.414%) 0 5(0.165%) 365(12.022%) 365(12.022%) 8(0.264%) 306(10.079%)
US30|3036|125(4.117%) 1236(40.711%) 247(8.136%) 0 1117(36.792%) 0 172(5.665%) 0 7(0.231%) 132(4.348%) 132(4.348%) 1(0.033%) 120(3.953%)
US500|3034|127(4.186%) 1307(43.078%) 361(11.898%) 0 1048(34.542%) 0 0 0 4(0.132%) 187(6.163%) 187(6.163%) 1(0.033%) 177(5.834%)
USDCAD|3167|36(1.137%) 1392(43.953%) 67(2.116%) 2(0.063%) 1624(51.279%) 3(0.095%) 0 0 1(0.032%) 42(1.326%) 42(1.326%) 0 29(0.916%)
USDCHF|3167|35(1.105%) 1268(40.038%) 45(1.421%) 0 1788(56.457%) 3(0.095%) 0 0 0 28(0.884%) 28(0.884%) 0 17(0.537%)
USDCNH|3167|33(1.042%) 2087(65.898%) 18(0.568%) 0 1018(32.144%) 1(0.032%) 0 0 0 10(0.316%) 10(0.316%) 0 8(0.253%)
USDCZK|3167|33(1.042%) 2760(87.149%) 2(0.063%) 0 370(11.683%) 0 0 0 0 2(0.063%) 2(0.063%) 0 0
USDDKK|3167|38(1.200%) 1511(47.711%) 0 0 1616(51.026%) 1(0.032%) 0 0 1(0.032%) 0 0 0 0
USDHKD|3167|33(1.042%) 3041(96.021%) 7(0.221%) 0 84(2.652%) 0 0 0 0 2(0.063%) 2(0.063%) 0 5(0.158%)
USDHUF|3167|33(1.042%) 2417(76.318%) 4(0.126%) 0 706(22.292%) 2(0.063%) 0 0 0 5(0.158%) 5(0.158%) 0 0
USDJPY|3167|36(1.137%) 1235(38.996%) 43(1.358%) 0 1825(57.626%) 1(0.032%) 0 0 2(0.063%) 25(0.789%) 25(0.789%) 0 19(0.600%)
USDMXN|3167|35(1.105%) 1918(60.562%) 8(0.253%) 0 1197(37.796%) 1(0.032%) 0 0 1(0.032%) 7(0.221%) 7(0.221%) 0 1(0.032%)
USDNOK|3166|33(1.042%) 2600(82.123%) 2(0.063%) 0 528(16.677%) 2(0.063%) 0 0 0 1(0.032%) 1(0.032%) 0 1(0.032%)
USDPLN|3167|33(1.042%) 2607(82.318%) 4(0.126%) 0 521(16.451%) 0 0 0 0 2(0.063%) 2(0.063%) 0 2(0.063%)
USDSEK|3167|34(1.074%) 2587(81.686%) 2(0.063%) 0 540(17.051%) 3(0.095%) 0 0 0 1(0.032%) 1(0.032%) 0 1(0.032%)
USDSGD|3167|34(1.074%) 1589(50.174%) 2(0.063%) 0 1541(48.658%) 0 0 0 0 1(0.032%) 1(0.032%) 0 1(0.032%)
USDTHB|3167|33(1.042%) 1709(53.963%) 4(0.126%) 0 1418(44.774%) 0 0 0 0 3(0.095%) 3(0.095%) 0 1(0.032%)
USDZAR|3167|33(1.042%) 2466(77.865%) 0 0 666(21.029%) 1(0.032%) 0 0 1(0.032%) 0 0 0 0
USTEC|3036|126(4.150%) 1377(45.356%) 94(3.096%) 0 1334(43.939%) 0 40(1.318%) 0 5(0.165%) 60(1.976%) 60(1.976%) 0 37(1.219%)
XAGUSD|3036|125(4.117%) 1050(34.585%) 849(27.964%) 0 516(16.996%) 0 0 0 8(0.264%) 488(16.074%) 488(16.074%) 0 370(12.187%)
XAUUSD|3036|129(4.249%) 1330(43.808%) 84(2.767%) 0 1276(42.029%) 0 166(5.468%) 0 7(0.231%) 44(1.449%) 44(1.449%) 0 43(1.416%)
XBRUSD|2820|129(4.574%) 849(30.106%) 617(21.879%) 0 891(31.596%) 0 0 0 11(0.390%) 323(11.454%) 323(11.454%) 1(0.035%) 302(10.709%)
XNGUSD|3036|127(4.183%) 1365(44.960%) 125(4.117%) 0 1244(40.975%) 2(0.066%) 1(0.033%) 0 19(0.626%) 153(5.040%) 153(5.040%) 91(2.997%) 74(2.437%)
XPDUSD|3036|121(3.986%) 2827(93.116%) 0 0 86(2.833%) 0 2(0.066%) 0 0 0 0 0 0
XPTUSD|3036|121(3.986%) 2682(88.340%) 0 0 230(7.576%) 0 3(0.099%) 0 0 0 0 0 0
XRPUSD|4290|101(2.354%) 114(2.657%) 144(3.357%) 0 3904(91.002%) 0 0 0 4(0.093%) 23(0.536%) 23(0.536%) 0 124(2.890%)
XTIUSD|3036|127(4.183%) 1203(39.625%) 65(2.141%) 0 1589(52.339%) 0 0 0 12(0.395%) 40(1.318%) 40(1.318%) 4(0.132%) 30(0.988%)
XTZUSD|4276|198(4.630%) 3985(93.195%) 0 0 93(2.175%) 0 0 0 0 0 0 0 0
ALL|159119|4010(2.520%) 97443(61.239%) 9024(5.671%) 4(0.003%) 44396(27.901%) 33(0.021%) 678(0.426%) 0 103(0.065%) 3428(2.154%) 3428(2.154%) 118(0.074%) 5924(3.723%)

</details>


**after** N 462135, primo motivo {'disagreement': [33154, 7.17409], 'gap': [6227, 1.34744], 'low_return': [12, 0.0026], 'neutral': [249439, 53.97535], 'nonpositive': [168641, 36.49172], 'pass': [359, 0.07768], 'uncalibrated': [4303, 0.93111]}. Astensioni mature / opportunità teoriche / movimento insufficiente / perdite evitate (sovrapponibili) 445321(96.362%) 201193(43.536%) 244128(52.826%) 117153(25.350%)

<details><summary>after inferenze</summary>

Simbolo|N|Valide S F L azzerate|Primo G F U D A N R O P|Simultanei G F U D A N R O M
---|---|---|---|---
ADAUSD|13164|13052(99.149%) 0 13159(99.962%) 5(0.038%) 5(0.038%)|112(0.851%) 13047(99.111%) 0 0 0 5(0.038%) 0 0 0|112(0.851%) 13159(99.962%) 0 0 0 13164(100.000%) 3(0.023%) 0 13164(100.000%)
ALL|462135|455908(98.653%) 79467(17.196%) 255014(55.182%) 127654(27.623%) 206762(44.741%)|6227(1.347%) 249439(53.975%) 4303(0.931%) 33154(7.174%) 0 168641(36.492%) 12(0.003%) 0 359(0.078%)|6227(1.347%) 255014(55.182%) 4492(0.972%) 33198(7.184%) 4492(0.972%) 457272(98.948%) 156888(33.949%) 2580(0.558%) 456311(98.740%)
AUDUSD|9216|9216(100.000%) 1862(20.204%) 926(10.048%) 6428(69.748%) 8276(89.800%)|0 926(10.048%) 0 1085(11.773%) 0 7191(78.027%) 0 0 14(0.152%)|0 926(10.048%) 0 1085(11.773%) 0 9202(99.848%) 7854(85.221%) 0 9216(100.000%)
AVXUSD|13167|13077(99.316%) 1(0.008%) 13158(99.932%) 8(0.061%) 9(0.068%)|90(0.684%) 13068(99.248%) 0 0 0 9(0.068%) 0 0 0|90(0.684%) 13158(99.932%) 0 0 0 13167(100.000%) 8(0.061%) 0 13167(100.000%)
BCHUSD|13129|13039(99.314%) 64(0.487%) 13040(99.322%) 25(0.190%) 89(0.678%)|90(0.686%) 12950(98.637%) 0 0 0 89(0.678%) 0 0 0|90(0.686%) 13040(99.322%) 0 0 0 13129(100.000%) 82(0.625%) 0 13129(100.000%)
BNBUSD|13168|13078(99.317%) 13(0.099%) 13153(99.886%) 2(0.015%) 15(0.114%)|90(0.683%) 13063(99.203%) 0 0 0 15(0.114%) 0 0 0|90(0.683%) 13153(99.886%) 0 0 0 13168(100.000%) 14(0.106%) 0 13168(100.000%)
BTCUSD|13165|13077(99.332%) 7212(54.782%) 467(3.547%) 5486(41.671%) 12694(96.422%)|88(0.668%) 465(3.532%) 0 1686(12.807%) 0 10921(82.955%) 1(0.008%) 0 4(0.030%)|88(0.668%) 467(3.547%) 0 1695(12.875%) 0 13160(99.962%) 8570(65.097%) 0 13165(100.000%)
CHINA50|7598|6894(90.734%) 606(7.976%) 3790(49.882%) 3202(42.143%) 3808(50.118%)|704(9.266%) 3425(45.078%) 1871(24.625%) 34(0.447%) 0 1564(20.584%) 0 0 0|704(9.266%) 3790(49.882%) 2060(27.112%) 34(0.447%) 2060(27.112%) 5538(72.888%) 1182(15.557%) 1357(17.860%) 4791(63.056%)
DOGUSD|13164|13074(99.316%) 0 13164(100.000%) 0 0|90(0.684%) 13074(99.316%) 0 0 0 0 0 0 0|90(0.684%) 13164(100.000%) 0 0 0 13164(100.000%) 0 0 13164(100.000%)
ETHUSD|13166|13078(99.332%) 2752(20.902%) 8897(67.576%) 1517(11.522%) 4269(32.424%)|88(0.668%) 8831(67.074%) 0 281(2.134%) 0 3966(30.123%) 0 0 0|88(0.668%) 8897(67.576%) 0 281(2.134%) 0 13166(100.000%) 4150(31.521%) 0 13166(100.000%)
EURUSD|9216|9216(100.000%) 1465(15.896%) 1104(11.979%) 6647(72.125%) 8093(87.815%)|0 1104(11.979%) 0 1482(16.081%) 0 6611(71.734%) 0 0 19(0.206%)|0 1104(11.979%) 0 1482(16.081%) 0 9197(99.794%) 7357(79.829%) 0 9216(100.000%)
GBPUSD|9216|9216(100.000%) 1250(13.563%) 659(7.151%) 7307(79.286%) 8520(92.448%)|0 659(7.151%) 0 2234(24.240%) 0 6285(68.197%) 1(0.011%) 0 37(0.401%)|0 659(7.151%) 0 2234(24.240%) 0 9178(99.588%) 7724(83.811%) 0 9216(100.000%)
KSMUSD|13164|13074(99.316%) 0 13164(100.000%) 0 0|90(0.684%) 13074(99.316%) 0 0 0 0 0 0 0|90(0.684%) 13164(100.000%) 0 0 0 13164(100.000%) 0 0 13164(100.000%)
LTCUSD|13168|13078(99.317%) 0 13168(100.000%) 0 0|90(0.683%) 13078(99.317%) 0 0 0 0 0 0 0|90(0.683%) 13168(100.000%) 0 0 0 13168(100.000%) 0 0 13168(100.000%)
NZDUSD|9216|9216(100.000%) 2110(22.895%) 869(9.429%) 6237(67.676%) 8342(90.516%)|0 869(9.429%) 0 1048(11.372%) 0 7294(79.145%) 0 0 5(0.054%)|0 869(9.429%) 0 1048(11.372%) 0 9211(99.946%) 7773(84.342%) 0 9216(100.000%)
POLUSD|13114|12848(97.972%) 0 13114(100.000%) 0 0|266(2.028%) 12848(97.972%) 0 0 0 0 0 0 0|266(2.028%) 13114(100.000%) 0 0 0 13114(100.000%) 0 0 13114(100.000%)
SOLUSD|13168|13078(99.317%) 3022(22.950%) 7694(58.430%) 2452(18.621%) 5474(41.570%)|90(0.683%) 7615(57.830%) 0 450(3.417%) 0 5013(38.070%) 0 0 0|90(0.683%) 7694(58.430%) 0 450(3.417%) 0 13168(100.000%) 4775(36.262%) 0 13168(100.000%)
UNIUSD|13168|13078(99.317%) 2838(21.552%) 8479(64.391%) 1851(14.057%) 4689(35.609%)|90(0.683%) 8416(63.913%) 0 218(1.656%) 0 4439(33.711%) 5(0.038%) 0 0|90(0.683%) 8479(64.391%) 0 218(1.656%) 0 13163(99.962%) 4664(35.419%) 0 13168(100.000%)
US2000|8784|8773(99.875%) 5600(63.752%) 18(0.205%) 3166(36.043%) 8753(99.647%)|11(0.125%) 16(0.182%) 70(0.797%) 527(6.000%) 0 8147(92.748%) 0 0 13(0.148%)|11(0.125%) 18(0.205%) 70(0.797%) 527(6.000%) 70(0.797%) 8701(99.055%) 6548(74.545%) 38(0.433%) 8713(99.192%)
US30|8784|8773(99.875%) 3405(38.764%) 0 5379(61.236%) 8784(100.000%)|11(0.125%) 0 70(0.797%) 2717(30.931%) 0 5986(68.147%) 0 0 0|11(0.125%) 0 70(0.797%) 2717(30.931%) 70(0.797%) 8714(99.203%) 5650(64.321%) 33(0.376%) 8713(99.192%)
US500|8777|8766(99.875%) 2961(33.736%) 484(5.514%) 5332(60.750%) 8289(94.440%)|11(0.125%) 473(5.389%) 82(0.934%) 1079(12.293%) 0 7128(81.212%) 0 0 4(0.046%)|11(0.125%) 484(5.514%) 82(0.934%) 1079(12.293%) 82(0.934%) 8691(99.020%) 6819(77.692%) 39(0.444%) 8692(99.032%)
USDCAD|9216|9216(100.000%) 3000(32.552%) 525(5.697%) 5691(61.751%) 8629(93.631%)|0 525(5.697%) 0 1491(16.178%) 0 7136(77.431%) 2(0.022%) 0 62(0.673%)|0 525(5.697%) 0 1491(16.178%) 0 9152(99.306%) 7489(81.261%) 0 9216(100.000%)
USDCHF|9216|9216(100.000%) 1622(17.600%) 522(5.664%) 7072(76.736%) 8676(94.141%)|0 522(5.664%) 0 2348(25.477%) 0 6328(68.663%) 0 0 18(0.195%)|0 522(5.664%) 0 2348(25.477%) 0 9198(99.805%) 7270(78.885%) 0 9216(100.000%)
USDCNH|9216|9216(100.000%) 266(2.886%) 6518(70.725%) 2432(26.389%) 2698(29.275%)|0 6518(70.725%) 0 69(0.749%) 0 2629(28.526%) 0 0 0|0 6518(70.725%) 0 69(0.749%) 0 9216(100.000%) 2687(29.156%) 0 9216(100.000%)
USDCZK|9216|9216(100.000%) 22(0.239%) 9185(99.664%) 9(0.098%) 31(0.336%)|0 9185(99.664%) 0 0 0 31(0.336%) 0 0 0|0 9185(99.664%) 0 0 0 9216(100.000%) 31(0.336%) 0 9216(100.000%)
USDDKK|9216|9216(100.000%) 1936(21.007%) 2448(26.562%) 4832(52.431%) 6741(73.145%)|0 2448(26.562%) 0 454(4.926%) 0 6287(68.218%) 0 0 27(0.293%)|0 2448(26.562%) 0 454(4.926%) 0 9189(99.707%) 6215(67.437%) 0 9216(100.000%)
USDHKD|9216|9216(100.000%) 0 9199(99.816%) 17(0.184%) 17(0.184%)|0 9199(99.816%) 0 0 0 17(0.184%) 0 0 0|0 9199(99.816%) 0 0 0 9216(100.000%) 17(0.184%) 0 9216(100.000%)
USDHUF|9216|9216(100.000%) 139(1.508%) 8117(88.075%) 960(10.417%) 1099(11.925%)|0 8117(88.075%) 0 9(0.098%) 0 1090(11.827%) 0 0 0|0 8117(88.075%) 0 9(0.098%) 0 9216(100.000%) 1087(11.795%) 0 9216(100.000%)
USDJPY|9213|9202(99.881%) 2174(23.597%) 466(5.058%) 6573(71.345%) 8682(94.236%)|11(0.119%) 455(4.939%) 0 2314(25.117%) 0 6365(69.087%) 3(0.033%) 0 65(0.706%)|11(0.119%) 466(5.058%) 0 2314(25.117%) 0 9145(99.262%) 5993(65.049%) 0 9213(100.000%)
USDMXN|9216|9216(100.000%) 299(3.244%) 7530(81.706%) 1387(15.050%) 1684(18.273%)|0 7530(81.706%) 0 29(0.315%) 0 1655(17.958%) 0 0 2(0.022%)|0 7530(81.706%) 0 29(0.315%) 0 9214(99.978%) 1596(17.318%) 0 9216(100.000%)
USDNOK|9208|9175(99.642%) 189(2.053%) 8785(95.406%) 234(2.541%) 423(4.594%)|33(0.358%) 8752(95.048%) 0 0 0 423(4.594%) 0 0 0|33(0.358%) 8785(95.406%) 0 0 0 9208(100.000%) 421(4.572%) 0 9208(100.000%)
USDPLN|9216|9216(100.000%) 61(0.662%) 9068(98.394%) 87(0.944%) 148(1.606%)|0 9068(98.394%) 0 0 0 148(1.606%) 0 0 0|0 9068(98.394%) 0 0 0 9216(100.000%) 147(1.595%) 0 9216(100.000%)
USDSEK|9210|9177(99.642%) 75(0.814%) 9058(98.350%) 77(0.836%) 152(1.650%)|33(0.358%) 9025(97.991%) 0 0 0 152(1.650%) 0 0 0|33(0.358%) 9058(98.350%) 0 0 0 9210(100.000%) 151(1.640%) 0 9210(100.000%)
USDSGD|9216|9216(100.000%) 2075(22.515%) 1524(16.536%) 5617(60.948%) 7679(83.322%)|0 1524(16.536%) 0 791(8.583%) 0 6888(74.740%) 0 0 13(0.141%)|0 1524(16.536%) 0 791(8.583%) 0 9203(99.859%) 7121(77.268%) 0 9216(100.000%)
USDTHB|9216|9216(100.000%) 511(5.545%) 4076(44.227%) 4629(50.228%) 5140(55.773%)|0 4076(44.227%) 0 440(4.774%) 0 4700(50.998%) 0 0 0|0 4076(44.227%) 0 440(4.774%) 0 9216(100.000%) 4559(49.468%) 0 9216(100.000%)
USDZAR|9216|9216(100.000%) 110(1.194%) 8586(93.164%) 520(5.642%) 630(6.836%)|0 8586(93.164%) 0 2(0.022%) 0 628(6.814%) 0 0 0|0 8586(93.164%) 0 2(0.022%) 0 9216(100.000%) 627(6.803%) 0 9216(100.000%)
USTEC|8784|8773(99.875%) 5794(65.961%) 0 2990(34.039%) 8774(99.886%)|11(0.125%) 0 68(0.774%) 1282(14.595%) 0 7413(84.392%) 0 0 10(0.114%)|11(0.125%) 0 68(0.774%) 1286(14.640%) 68(0.774%) 8706(99.112%) 5498(62.591%) 34(0.387%) 8715(99.214%)
XAGUSD|8801|8779(99.750%) 5223(59.346%) 249(2.829%) 3329(37.825%) 8544(97.080%)|22(0.250%) 238(2.704%) 37(0.420%) 588(6.681%) 0 7908(89.853%) 0 0 8(0.091%)|22(0.250%) 249(2.829%) 37(0.420%) 588(6.681%) 37(0.420%) 8756(99.489%) 7108(80.764%) 23(0.261%) 8756(99.489%)
XAUUSD|8802|8791(99.875%) 3118(35.424%) 0 5684(64.576%) 8800(99.977%)|11(0.125%) 0 69(0.784%) 4263(48.432%) 0 4457(50.636%) 0 0 2(0.023%)|11(0.125%) 0 69(0.784%) 4269(48.500%) 69(0.784%) 8731(99.193%) 3741(42.502%) 41(0.466%) 8727(99.148%)
XBRUSD|8190|8179(99.866%) 2135(26.068%) 24(0.293%) 6031(73.639%) 8159(99.621%)|11(0.134%) 24(0.293%) 1301(15.885%) 1999(24.408%) 0 4848(59.194%) 0 0 7(0.085%)|11(0.134%) 24(0.293%) 1301(15.885%) 2005(24.481%) 1301(15.885%) 6882(84.029%) 3658(44.664%) 635(7.753%) 6767(82.625%)
XNGUSD|8802|8791(99.875%) 4211(47.841%) 914(10.384%) 3677(41.775%) 7888(89.616%)|11(0.125%) 906(10.293%) 625(7.101%) 93(1.057%) 0 7167(81.425%) 0 0 0|11(0.125%) 914(10.384%) 625(7.101%) 93(1.057%) 625(7.101%) 8177(92.899%) 6441(73.177%) 302(3.431%) 7788(88.480%)
XPDUSD|8802|8791(99.875%) 0 8756(99.477%) 46(0.523%) 46(0.523%)|11(0.125%) 8745(99.352%) 21(0.239%) 3(0.034%) 0 22(0.250%) 0 0 0|11(0.125%) 8756(99.477%) 21(0.239%) 3(0.034%) 21(0.239%) 8781(99.761%) 12(0.136%) 26(0.295%) 8755(99.466%)
XPTUSD|8802|8791(99.875%) 29(0.329%) 8698(98.818%) 75(0.852%) 104(1.182%)|11(0.125%) 8687(98.693%) 22(0.250%) 1(0.011%) 0 81(0.920%) 0 0 0|11(0.125%) 8698(98.818%) 22(0.250%) 1(0.011%) 22(0.250%) 8780(99.750%) 68(0.773%) 20(0.227%) 8756(99.477%)
XRPUSD|13168|13078(99.317%) 8652(65.705%) 0 4516(34.295%) 13150(99.863%)|90(0.683%) 0 0 1227(9.318%) 0 11833(89.862%) 0 0 18(0.137%)|90(0.683%) 0 0 1246(9.462%) 0 13150(99.863%) 7463(56.675%) 0 13168(100.000%)
XTIUSD|8802|8791(99.875%) 2665(30.277%) 12(0.136%) 6125(69.586%) 8759(99.511%)|11(0.125%) 11(0.125%) 67(0.761%) 2910(33.061%) 0 5772(65.576%) 0 0 31(0.352%)|11(0.125%) 12(0.136%) 67(0.761%) 2910(33.061%) 67(0.761%) 8704(98.887%) 4315(49.023%) 32(0.364%) 8731(99.193%)
XTZUSD|12247|8297(67.747%) 0 12247(100.000%) 0 0|3950(32.253%) 8297(67.747%) 0 0 0 0 0 0 0|3950(32.253%) 12247(100.000%) 0 0 0 12247(100.000%) 0 0 12247(100.000%)

</details>


<details><summary>after calibrazione</summary>

Fascia|Giorni|Campioni|Limite|Inferenze
---|---|---|---|---
S0|0|0|—|0
S1|0|0|—|0
S2|0|0|—|0
S3|28|4062|-0.93783|8167(1.767%)
S4|31|31553|-0.42742|44900(9.716%)
S5|31|19790|-0.32789|23980(5.189%)
S6|28|2212|-0.19206|1996(0.432%)
S7|20|447|0.05105|371(0.080%)
S8|6|18|-0.27873|53(0.011%)
S9|0|0|—|0
F0|0|0|—|0
F1|0|0|—|0
F2|0|0|—|0
F3|24|4316|-1.59142|8147(1.763%)
F4|28|10035|-1.18493|16122(3.489%)
F5|30|10644|-1.26748|14737(3.189%)
F6|30|13415|-1.62777|15762(3.411%)
F7|31|12933|-2.38313|18188(3.936%)
F8|31|16194|-3.4155|27931(6.044%)
F9|31|107174|-37.3214|154127(33.351%)
L0|0|0|—|0
L1|0|0|—|0
L2|0|0|—|0
L3|30|7605|-1.03573|13482(2.917%)
L4|31|48878|-0.45232|72755(15.743%)
L5|29|20563|-0.43046|33198(7.184%)
L6|23|935|-0.76058|2509(0.543%)
L7|4|26|-3.19111|1218(0.264%)
L8|0|0|—|4087(0.884%)
L9|0|0|—|405(0.088%)

</details>


Caso|N|Giorni|Lordo|Costi|Netto|PF|DD %|Incerte|Oltre rischio|Max aperte
---|---|---|---|---|---|---|---|---|---|---
fixed0|87|23|-20.2606|216.4528|-236.7134|0.2327|2.411|9|10|2
fixed1|87|23|-7.4859|337.1584|-344.6443|0.1229|3.462|9|20|2
trailing0|95|23|-15.9462|231.8085|-247.7547|0.2433|2.521|9|10|2
trailing1|95|23|-3.0065|362.3651|-365.3716|0.1286|3.67|9|13|2
benchmark0|5628|46|-2136.4785|4744.8799|-6881.3584|0.3861|68.814|267|321|4
benchmark1|5738|46|-1786.0562|6434.5021|-8220.5583|0.2788|82.206|352|860|4

<details><summary>after contributi con ingressi, altri nulli</summary>

Caso|Simbolo o gruppo|N|Netto|Costi|PF
---|---|---|---|---|---
fixed0|AUDUSD|3|-1.41|8.3|0.6536
fixed0|BTCUSD|2|0.71|0.24|3.2687
fixed0|Commodities|24|-97.99|38.13|0.1563
fixed0|Crypto|8|-32.32|3.16|0.1014
fixed0|EURUSD|1|-4.86|2.52|0.0
fixed0|Forex|46|-79.76|160.83|0.3716
fixed0|GBPUSD|5|-23.58|15.67|0.0
fixed0|Indices|9|-26.65|14.33|0.0957
fixed0|US2000|5|-25.83|12.33|0.0818
fixed0|US500|1|-0.6|1.2|0.0
fixed0|USDCAD|15|-45.29|80.24|0.1978
fixed0|USDCHF|1|-2.1|2.49|0.0
fixed0|USDDKK|3|-5.79|10.61|0.0
fixed0|USDJPY|15|9.81|32.08|1.4167
fixed0|USDMXN|1|-1.2|3.06|0.0
fixed0|USDSGD|2|-5.34|5.88|0.0
fixed0|USTEC|3|-0.22|0.8|0.7027
fixed0|XAGUSD|3|-10.73|7.36|0.3413
fixed0|XAUUSD|1|3.09|0.29|—
fixed0|XBRUSD|4|0.55|3.1|1.1399
fixed0|XRPUSD|6|-33.03|2.92|0.0736
fixed0|XTIUSD|16|-90.9|27.38|0.0524
fixed1|AUDUSD|3|-7.17|14.06|0.117
fixed1|BTCUSD|2|0.59|0.36|2.5813
fixed1|Commodities|24|-112.14|62.77|0.1165
fixed1|Crypto|8|-33.66|4.93|0.0894
fixed1|EURUSD|1|-6.48|4.14|0.0
fixed1|Forex|46|-166.0|247.2|0.149
fixed1|GBPUSD|5|-31.41|23.64|0.0
fixed1|Indices|9|-32.85|22.25|0.033
fixed1|US2000|5|-31.03|19.25|0.0221
fixed1|US500|1|-1.2|1.8|0.0
fixed1|USDCAD|15|-75.68|110.59|0.0785
fixed1|USDCHF|1|-3.61|4.0|0.0
fixed1|USDDKK|3|-12.71|17.53|0.0
fixed1|USDJPY|15|-15.54|57.43|0.5822
fixed1|USDMXN|1|-3.52|5.38|0.0
fixed1|USDSGD|2|-9.87|10.44|0.0
fixed1|USTEC|3|-0.62|1.2|0.4038
fixed1|XAGUSD|3|-14.79|11.42|0.2333
fixed1|XAUUSD|1|2.9|0.48|—
fixed1|XBRUSD|4|-1.07|4.59|0.7902
fixed1|XRPUSD|6|-34.25|4.57|0.064
fixed1|XTIUSD|16|-99.18|46.28|0.0328
trailing0|AUDUSD|3|-1.41|8.3|0.6536
trailing0|BTCUSD|2|0.71|0.24|3.2687
trailing0|Commodities|25|-96.81|40.7|0.158
trailing0|Crypto|10|-38.2|4.45|0.0871
trailing0|EURUSD|1|-4.68|2.7|0.0
trailing0|Forex|50|-82.49|169.96|0.4002
trailing0|GBPUSD|6|-20.89|16.83|0.0391
trailing0|Indices|10|-30.26|16.7|0.0852
trailing0|US2000|6|-28.74|14.7|0.0741
trailing0|US500|1|-0.6|1.2|0.0
trailing0|USDCAD|16|-48.09|82.69|0.2008
trailing0|USDCHF|1|-2.1|2.49|0.0
trailing0|USDDKK|3|-5.79|10.61|0.0
trailing0|USDJPY|16|10.03|34.05|1.3411
trailing0|USDMXN|1|-1.2|3.06|0.0
trailing0|USDSGD|3|-8.36|9.24|0.0
trailing0|USTEC|3|-0.92|0.8|0.3611
trailing0|XAGUSD|3|-6.5|7.33|0.461
trailing0|XAUUSD|1|3.09|0.29|—
trailing0|XBRUSD|4|0.55|3.1|1.1399
trailing0|XRPUSD|8|-38.91|4.21|0.0632
trailing0|XTIUSD|17|-93.95|29.98|0.0508
trailing1|AUDUSD|3|-7.17|14.06|0.117
trailing1|BTCUSD|2|0.59|0.36|2.5813
trailing1|Commodities|25|-111.99|66.49|0.1167
trailing1|Crypto|10|-40.05|6.86|0.0762
trailing1|EURUSD|1|-6.3|4.32|0.0
trailing1|Forex|50|-175.5|263.02|0.1652
trailing1|GBPUSD|6|-30.33|26.27|0.0
trailing1|Indices|10|-37.83|26.0|0.0288
trailing1|US2000|6|-35.31|23.0|0.0194
trailing1|US500|1|-1.2|1.8|0.0
trailing1|USDCAD|16|-80.59|115.18|0.0741
trailing1|USDCHF|1|-3.61|4.0|0.0
trailing1|USDDKK|3|-12.71|17.53|0.0
trailing1|USDJPY|16|-17.14|61.22|0.6145
trailing1|USDMXN|1|-3.52|5.38|0.0
trailing1|USDSGD|3|-14.12|15.06|0.0
trailing1|USTEC|3|-1.32|1.2|0.2414
trailing1|XAGUSD|3|-10.56|11.39|0.2988
trailing1|XAUUSD|1|2.9|0.48|—
trailing1|XBRUSD|4|-1.02|4.56|0.798
trailing1|XRPUSD|8|-40.64|6.5|0.0545
trailing1|XTIUSD|17|-103.31|50.06|0.0315
benchmark0|AUDUSD|786|-888.11|823.79|0.4077
benchmark0|BCHUSD|95|-215.08|215.33|0.1096
benchmark0|BNBUSD|33|-66.63|77.64|0.1173
benchmark0|BTCUSD|1242|-951.47|747.33|0.5489
benchmark0|CHINA50|195|-383.2|361.97|0.1348
benchmark0|Commodities|1269|-1404.48|850.33|0.4667
benchmark0|Crypto|1765|-1760.78|1308.91|0.4336
benchmark0|ETHUSD|56|-61.49|59.62|0.2356
benchmark0|EURUSD|303|-440.04|320.64|0.2739
benchmark0|Forex|1273|-1720.86|1450.84|0.3312
benchmark0|GBPUSD|89|-144.57|92.78|0.306
benchmark0|Indices|1321|-1995.23|1134.8|0.3108
benchmark0|NZDUSD|33|-62.94|43.65|0.0653
benchmark0|SOLUSD|64|-196.62|131.89|0.0009
benchmark0|US2000|668|-1208.2|598.0|0.2408
benchmark0|US30|184|-296.76|74.96|0.3494
benchmark0|US500|254|-137.78|93.68|0.6314
benchmark0|USDCAD|36|-125.82|118.23|0.0258
benchmark0|USDCHF|9|-17.42|11.75|0.045
benchmark0|USDCNH|1|-1.49|1.82|0.0
benchmark0|USDDKK|3|-11.75|10.98|0.0
benchmark0|USDJPY|13|-28.72|27.21|0.0838
benchmark0|USTEC|20|30.71|6.18|1.9942
benchmark0|XAGUSD|680|-702.2|634.33|0.3962
benchmark0|XAUUSD|77|36.54|20.71|1.1915
benchmark0|XBRUSD|362|-217.59|103.57|0.7024
benchmark0|XNGUSD|78|-312.83|57.4|0.0204
benchmark0|XRPUSD|275|-269.49|77.1|0.3345
benchmark0|XTIUSD|72|-208.39|34.32|0.0904
benchmark1|AUDUSD|801|-1345.25|1286.54|0.2287
benchmark1|BCHUSD|103|-252.81|249.89|0.0541
benchmark1|BNBUSD|34|-75.76|85.31|0.0544
benchmark1|BTCUSD|1071|-1054.47|946.51|0.4405
benchmark1|CHINA50|147|-421.78|401.58|0.071
benchmark1|Commodities|1312|-1614.03|1091.95|0.3661
benchmark1|Crypto|1833|-2172.38|1810.52|0.3181
benchmark1|ETHUSD|153|-195.1|169.23|0.0863
benchmark1|EURUSD|305|-585.98|491.94|0.147
benchmark1|Forex|1283|-2391.96|2167.27|0.1851
benchmark1|GBPUSD|86|-177.23|130.93|0.1824
benchmark1|Indices|1310|-2042.18|1364.76|0.2524
benchmark1|NZDUSD|33|-81.51|65.16|0.0172
benchmark1|SOLUSD|122|-288.19|220.22|0.0023
benchmark1|US2000|529|-1092.88|672.17|0.1862
benchmark1|US30|168|-211.6|94.28|0.4206
benchmark1|US500|447|-341.05|189.29|0.3708
benchmark1|USDCAD|34|-132.85|129.3|0.0083
benchmark1|USDCHF|8|-19.68|16.59|0.0068
benchmark1|USDDKK|3|-17.15|16.37|0.0
benchmark1|USDJPY|13|-32.3|30.44|0.0346
benchmark1|USTEC|19|25.12|7.44|1.9121
benchmark1|XAGUSD|493|-810.33|746.96|0.2278
benchmark1|XAUUSD|55|-19.32|23.97|0.8751
benchmark1|XBRUSD|521|-261.89|164.06|0.6595
benchmark1|XNGUSD|109|-327.54|92.6|0.0
benchmark1|XRPUSD|350|-306.04|139.37|0.3221
benchmark1|XTIUSD|134|-194.95|64.36|0.2063

</details>


<details><summary>after fixed0 fixed1</summary>

Simbolo|N|insufficient edge open risk correlation spread minimum margin missing_ticks entries EXIT uncertain HOLD
---|---|---
ADAUSD|13164|112(0.851%) 13052(99.149%) 0 0 0 0 0 0 0 0 0 0 0
AUDUSD|9216|0 9199(99.816%) 12(0.130%) 0 2(0.022%) 0 0 0 0 3(0.033%) 3(0.033%) 0 9(0.098%)
AVXUSD|13167|90(0.684%) 13077(99.316%) 0 0 0 0 0 0 0 0 0 0 0
BCHUSD|13129|90(0.686%) 13039(99.314%) 0 0 0 0 0 0 0 0 0 0 0
BNBUSD|13168|90(0.683%) 13078(99.317%) 0 0 0 0 0 0 0 0 0 0 0
BTCUSD|13165|88(0.668%) 13071(99.286%) 4(0.030%) 0 0 0 0 0 0 2(0.015%) 2(0.015%) 0 2(0.015%)
CHINA50|7598|704(9.266%) 6894(90.734%) 0 0 0 0 0 0 0 0 0 0 0
DOGUSD|13164|90(0.684%) 13074(99.316%) 0 0 0 0 0 0 0 0 0 0 0
ETHUSD|13166|88(0.668%) 13078(99.332%) 0 0 0 0 0 0 0 0 0 0 0
EURUSD|9216|0 9196(99.783%) 10(0.109%) 0 9(0.098%) 0 0 0 0 1(0.011%) 1(0.011%) 0 9(0.098%)
GBPUSD|9216|0 9175(99.555%) 23(0.250%) 0 13(0.141%) 0 0 0 0 5(0.054%) 5(0.054%) 0 19(0.206%)
KSMUSD|13164|90(0.684%) 13074(99.316%) 0 0 0 0 0 0 0 0 0 0 0
LTCUSD|13168|90(0.683%) 13078(99.317%) 0 0 0 0 0 0 0 0 0 0 0
NZDUSD|9216|0 9211(99.946%) 0 0 5(0.054%) 0 0 0 0 0 0 0 0
POLUSD|13114|266(2.028%) 12848(97.972%) 0 0 0 0 0 0 0 0 0 0 0
SOLUSD|13168|90(0.683%) 13078(99.317%) 0 0 0 0 0 0 0 0 0 0 0
UNIUSD|13168|90(0.683%) 13078(99.317%) 0 0 0 0 0 0 0 0 0 0 0
US2000|8784|11(0.125%) 8758(99.704%) 7(0.080%) 0 3(0.034%) 0 0 0 0 5(0.057%) 5(0.057%) 1(0.011%) 5(0.057%)
US30|8784|11(0.125%) 8773(99.875%) 0 0 0 0 0 0 0 0 0 0 0
US500|8777|11(0.125%) 8761(99.818%) 4(0.046%) 0 0 0 0 0 0 1(0.011%) 1(0.011%) 0 3(0.034%)
USDCAD|9216|2(0.022%) 9144(99.219%) 36(0.391%) 0 18(0.195%) 1(0.011%) 0 0 0 15(0.163%) 15(0.163%) 0 26(0.282%)
USDCHF|9216|0 9197(99.794%) 4(0.043%) 0 14(0.152%) 0 0 0 0 1(0.011%) 1(0.011%) 0 3(0.033%)
USDCNH|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USDCZK|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USDDKK|9216|0 9186(99.674%) 17(0.184%) 0 10(0.109%) 0 0 0 0 3(0.033%) 3(0.033%) 0 14(0.152%)
USDHKD|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USDHUF|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USDJPY|9213|13(0.141%) 9123(99.023%) 48(0.521%) 0 14(0.152%) 0 0 0 0 15(0.163%) 15(0.163%) 0 34(0.369%)
USDMXN|9216|0 9213(99.967%) 1(0.011%) 0 1(0.011%) 0 0 0 0 1(0.011%) 1(0.011%) 0 0
USDNOK|9208|33(0.358%) 9175(99.642%) 0 0 0 0 0 0 0 0 0 0 0
USDPLN|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USDSEK|9210|33(0.358%) 9177(99.642%) 0 0 0 0 0 0 0 0 0 0 0
USDSGD|9216|0 9201(99.837%) 4(0.043%) 0 9(0.098%) 0 0 0 0 2(0.022%) 2(0.022%) 0 2(0.022%)
USDTHB|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USDZAR|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USTEC|8784|11(0.125%) 8760(99.727%) 10(0.114%) 0 0 0 0 0 0 3(0.034%) 3(0.034%) 0 7(0.080%)
XAGUSD|8801|22(0.250%) 8770(99.648%) 6(0.068%) 0 0 0 0 0 0 3(0.034%) 3(0.034%) 0 5(0.057%)
XAUUSD|8802|11(0.125%) 8788(99.841%) 2(0.023%) 0 0 0 0 0 0 1(0.011%) 1(0.011%) 0 1(0.011%)
XBRUSD|8190|11(0.134%) 8168(99.731%) 7(0.085%) 0 0 0 0 0 0 4(0.049%) 4(0.049%) 0 3(0.037%)
XNGUSD|8802|11(0.125%) 8791(99.875%) 0 0 0 0 0 0 0 0 0 0 0
XPDUSD|8802|11(0.125%) 8791(99.875%) 0 0 0 0 0 0 0 0 0 0 0
XPTUSD|8802|11(0.125%) 8791(99.875%) 0 0 0 0 0 0 0 0 0 0 0
XRPUSD|13168|90(0.683%) 13057(99.157%) 12(0.091%) 0 3(0.023%) 0 0 0 0 6(0.046%) 6(0.046%) 1(0.008%) 9(0.068%)
XTIUSD|8802|11(0.125%) 8754(99.455%) 15(0.170%) 0 5(0.057%) 0 0 0 1(0.011%) 16(0.182%) 16(0.182%) 7(0.080%) 9(0.102%)
XTZUSD|12247|3950(32.253%) 8297(67.747%) 0 0 0 0 0 0 0 0 0 0 0
ALL|462135|6231(1.348%) 455487(98.561%) 222(0.048%) 0 106(0.023%) 1(0.000%) 0 0 1(0.000%) 87(0.019%) 87(0.019%) 9(0.002%) 160(0.035%)

</details>


<details><summary>after trailing0 trailing1</summary>

Simbolo|N|insufficient edge open risk correlation spread minimum margin missing_ticks entries EXIT uncertain HOLD
---|---|---
ADAUSD|13164|112(0.851%) 13052(99.149%) 0 0 0 0 0 0 0 0 0 0 0
AUDUSD|9216|0 9199(99.816%) 12(0.130%) 0 2(0.022%) 0 0 0 0 3(0.033%) 3(0.033%) 0 9(0.098%)
AVXUSD|13167|90(0.684%) 13077(99.316%) 0 0 0 0 0 0 0 0 0 0 0
BCHUSD|13129|90(0.686%) 13039(99.314%) 0 0 0 0 0 0 0 0 0 0 0
BNBUSD|13168|90(0.683%) 13078(99.317%) 0 0 0 0 0 0 0 0 0 0 0
BTCUSD|13165|88(0.668%) 13071(99.286%) 4(0.030%) 0 0 0 0 0 0 2(0.015%) 2(0.015%) 0 2(0.015%)
CHINA50|7598|704(9.266%) 6894(90.734%) 0 0 0 0 0 0 0 0 0 0 0
DOGUSD|13164|90(0.684%) 13074(99.316%) 0 0 0 0 0 0 0 0 0 0 0
ETHUSD|13166|88(0.668%) 13078(99.332%) 0 0 0 0 0 0 0 0 0 0 0
EURUSD|9216|0 9197(99.794%) 9(0.098%) 0 9(0.098%) 0 0 0 0 1(0.011%) 1(0.011%) 0 9(0.098%)
GBPUSD|9216|0 9176(99.566%) 21(0.228%) 0 13(0.141%) 0 0 0 0 6(0.065%) 6(0.065%) 0 18(0.195%)
KSMUSD|13164|90(0.684%) 13074(99.316%) 0 0 0 0 0 0 0 0 0 0 0
LTCUSD|13168|90(0.683%) 13078(99.317%) 0 0 0 0 0 0 0 0 0 0 0
NZDUSD|9216|0 9211(99.946%) 0 0 5(0.054%) 0 0 0 0 0 0 0 0
POLUSD|13114|266(2.028%) 12848(97.972%) 0 0 0 0 0 0 0 0 0 0 0
SOLUSD|13168|90(0.683%) 13078(99.317%) 0 0 0 0 0 0 0 0 0 0 0
UNIUSD|13168|90(0.683%) 13078(99.317%) 0 0 0 0 0 0 0 0 0 0 0
US2000|8784|11(0.125%) 8758(99.704%) 9(0.102%) 0 0 0 0 0 0 6(0.068%) 6(0.068%) 1(0.011%) 7(0.080%)
US30|8784|11(0.125%) 8773(99.875%) 0 0 0 0 0 0 0 0 0 0 0
US500|8777|11(0.125%) 8761(99.818%) 4(0.046%) 0 0 0 0 0 0 1(0.011%) 1(0.011%) 0 3(0.034%)
USDCAD|9216|2(0.022%) 9145(99.230%) 34(0.369%) 0 18(0.195%) 1(0.011%) 0 0 0 16(0.174%) 16(0.174%) 0 25(0.271%)
USDCHF|9216|0 9197(99.794%) 4(0.043%) 0 14(0.152%) 0 0 0 0 1(0.011%) 1(0.011%) 0 3(0.033%)
USDCNH|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USDCZK|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USDDKK|9216|0 9186(99.674%) 17(0.184%) 0 10(0.109%) 0 0 0 0 3(0.033%) 3(0.033%) 0 14(0.152%)
USDHKD|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USDHUF|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USDJPY|9213|13(0.141%) 9124(99.034%) 46(0.499%) 0 14(0.152%) 0 0 0 0 16(0.174%) 16(0.174%) 0 33(0.358%)
USDMXN|9216|0 9213(99.967%) 1(0.011%) 0 1(0.011%) 0 0 0 0 1(0.011%) 1(0.011%) 0 0
USDNOK|9208|33(0.358%) 9175(99.642%) 0 0 0 0 0 0 0 0 0 0 0
USDPLN|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USDSEK|9210|33(0.358%) 9177(99.642%) 0 0 0 0 0 0 0 0 0 0 0
USDSGD|9216|0 9201(99.837%) 3(0.033%) 0 9(0.098%) 0 0 0 0 3(0.033%) 3(0.033%) 0 1(0.011%)
USDTHB|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USDZAR|9216|0 9216(100.000%) 0 0 0 0 0 0 0 0 0 0 0
USTEC|8784|11(0.125%) 8761(99.738%) 7(0.080%) 0 2(0.023%) 0 0 0 0 3(0.034%) 3(0.034%) 0 5(0.057%)
XAGUSD|8801|22(0.250%) 8770(99.648%) 6(0.068%) 0 0 0 0 0 0 3(0.034%) 3(0.034%) 0 5(0.057%)
XAUUSD|8802|11(0.125%) 8788(99.841%) 2(0.023%) 0 0 0 0 0 0 1(0.011%) 1(0.011%) 0 1(0.011%)
XBRUSD|8190|11(0.134%) 8168(99.731%) 7(0.085%) 0 0 0 0 0 0 4(0.049%) 4(0.049%) 0 3(0.037%)
XNGUSD|8802|11(0.125%) 8791(99.875%) 0 0 0 0 0 0 0 0 0 0 0
XPDUSD|8802|11(0.125%) 8791(99.875%) 0 0 0 0 0 0 0 0 0 0 0
XPTUSD|8802|11(0.125%) 8791(99.875%) 0 0 0 0 0 0 0 0 0 0 0
XRPUSD|13168|90(0.683%) 13057(99.157%) 10(0.076%) 0 3(0.023%) 0 0 0 0 8(0.061%) 8(0.061%) 1(0.008%) 7(0.053%)
XTIUSD|8802|11(0.125%) 8754(99.455%) 14(0.159%) 0 5(0.057%) 0 0 0 1(0.011%) 17(0.193%) 17(0.193%) 7(0.080%) 8(0.091%)
XTZUSD|12247|3950(32.253%) 8297(67.747%) 0 0 0 0 0 0 0 0 0 0 0
ALL|462135|6231(1.348%) 455492(98.563%) 210(0.045%) 0 105(0.023%) 1(0.000%) 0 0 1(0.000%) 95(0.021%) 95(0.021%) 9(0.002%) 153(0.033%)

</details>


<details><summary>after benchmark0</summary>

Simbolo|N|insufficient edge open risk correlation spread minimum margin missing_ticks entries EXIT uncertain HOLD
---|---|---
ADAUSD|13164|112(0.851%) 12900(97.995%) 0 0 138(1.048%) 2(0.015%) 11(0.084%) 0 1(0.008%) 0 0 0 0
AUDUSD|9216|4(0.043%) 1393(15.115%) 5124(55.599%) 0 1893(20.540%) 11(0.119%) 0 0 5(0.054%) 786(8.529%) 786(8.529%) 0 4435(48.123%)
AVXUSD|13167|94(0.714%) 12459(94.623%) 0 0 582(4.420%) 6(0.046%) 25(0.190%) 0 1(0.008%) 0 0 0 0
BCHUSD|13129|92(0.701%) 11752(89.512%) 386(2.940%) 0 794(6.048%) 7(0.053%) 0 0 3(0.023%) 95(0.724%) 95(0.724%) 0 316(2.407%)
BNBUSD|13168|92(0.699%) 12080(91.738%) 130(0.987%) 1(0.008%) 820(6.227%) 10(0.076%) 0 0 2(0.015%) 33(0.251%) 33(0.251%) 0 106(0.805%)
BTCUSD|13165|101(0.767%) 870(6.608%) 8452(64.201%) 0 2427(18.435%) 0 68(0.517%) 0 5(0.038%) 1242(9.434%) 1242(9.434%) 9(0.068%) 7371(55.989%)
CHINA50|7598|708(9.318%) 4445(58.502%) 722(9.503%) 0 1451(19.097%) 6(0.079%) 69(0.908%) 0 2(0.026%) 195(2.566%) 195(2.566%) 4(0.053%) 575(7.568%)
DOGUSD|13164|90(0.684%) 13063(99.233%) 0 0 10(0.076%) 1(0.008%) 0 0 0 0 0 0 0
ETHUSD|13166|102(0.775%) 7954(60.413%) 302(2.294%) 0 4751(36.085%) 0 0 0 1(0.008%) 56(0.425%) 56(0.425%) 1(0.008%) 251(1.906%)
EURUSD|9216|13(0.141%) 1720(18.663%) 1738(18.859%) 0 5430(58.919%) 9(0.098%) 0 0 3(0.033%) 303(3.288%) 303(3.288%) 0 1471(15.961%)
GBPUSD|9216|14(0.152%) 1697(18.414%) 451(4.894%) 0 6953(75.445%) 7(0.076%) 0 0 5(0.054%) 89(0.966%) 89(0.966%) 0 376(4.080%)
KSMUSD|13164|90(0.684%) 13074(99.316%) 0 0 0 0 0 0 0 0 0 0 0
LTCUSD|13168|90(0.683%) 13061(99.187%) 0 0 17(0.129%) 0 0 0 0 0 0 0 0
NZDUSD|9216|6(0.065%) 1900(20.616%) 120(1.302%) 2(0.022%) 7139(77.463%) 13(0.141%) 0 0 3(0.033%) 33(0.358%) 33(0.358%) 0 91(0.987%)
POLUSD|13114|266(2.028%) 12848(97.972%) 0 0 0 0 0 0 0 0 0 0 0
SOLUSD|13168|110(0.835%) 6250(47.464%) 162(1.230%) 0 6578(49.954%) 0 0 0 4(0.030%) 64(0.486%) 64(0.486%) 5(0.038%) 112(0.851%)
UNIUSD|13168|94(0.714%) 10793(81.964%) 0 0 2250(17.087%) 2(0.015%) 28(0.213%) 0 1(0.008%) 0 0 0 0
US2000|8784|21(0.239%) 762(8.675%) 3581(40.767%) 0 3485(39.674%) 0 237(2.698%) 0 30(0.342%) 668(7.605%) 668(7.605%) 62(0.706%) 3096(35.246%)
US30|8784|38(0.433%) 381(4.337%) 1037(11.806%) 0 6849(77.971%) 0 266(3.028%) 0 29(0.330%) 184(2.095%) 184(2.095%) 32(0.364%) 913(10.394%)
US500|8777|35(0.399%) 1156(13.171%) 1773(20.201%) 0 5538(63.097%) 0 0 0 21(0.239%) 254(2.894%) 254(2.894%) 13(0.148%) 1562(17.797%)
USDCAD|9216|16(0.174%) 2110(22.895%) 108(1.172%) 0 6935(75.250%) 6(0.065%) 0 0 5(0.054%) 36(0.391%) 36(0.391%) 0 86(0.933%)
USDCHF|9216|10(0.109%) 1695(18.392%) 44(0.477%) 0 7451(80.849%) 4(0.043%) 0 0 3(0.033%) 9(0.098%) 9(0.098%) 0 37(0.401%)
USDCNH|9216|0 5865(63.639%) 2(0.022%) 0 3345(36.296%) 3(0.033%) 0 0 0 1(0.011%) 1(0.011%) 0 1(0.011%)
USDCZK|9216|0 8233(89.334%) 0 0 983(10.666%) 0 0 0 0 0 0 0 0
USDDKK|9216|5(0.054%) 2908(31.554%) 3(0.033%) 1(0.011%) 6291(68.262%) 4(0.043%) 0 0 1(0.011%) 3(0.033%) 3(0.033%) 0 1(0.011%)
USDHKD|9216|0 8511(92.350%) 0 0 705(7.650%) 0 0 0 0 0 0 0 0
USDHUF|9216|1(0.011%) 6410(69.553%) 0 0 2802(30.404%) 3(0.033%) 0 0 0 0 0 0 0
USDJPY|9213|26(0.282%) 1394(15.131%) 34(0.369%) 0 7734(83.947%) 8(0.087%) 0 0 4(0.043%) 13(0.141%) 13(0.141%) 0 28(0.304%)
USDMXN|9216|1(0.011%) 5794(62.869%) 0 0 3414(37.044%) 7(0.076%) 0 0 0 0 0 0 0
USDNOK|9208|33(0.358%) 7130(77.433%) 0 0 2042(22.176%) 3(0.033%) 0 0 0 0 0 0 0
USDPLN|9216|0 7704(83.594%) 0 0 1511(16.395%) 1(0.011%) 0 0 0 0 0 0 0
USDSEK|9210|34(0.369%) 7476(81.173%) 0 0 1695(18.404%) 5(0.054%) 0 0 0 0 0 0 0
USDSGD|9216|3(0.033%) 3282(35.612%) 0 0 5930(64.345%) 1(0.011%) 0 0 0 0 0 0 0
USDTHB|9216|1(0.011%) 3793(41.157%) 0 0 5422(58.832%) 0 0 0 0 0 0 0 0
USDZAR|9216|0 6741(73.145%) 0 0 2469(26.790%) 4(0.043%) 0 0 2(0.022%) 0 0 0 0
USTEC|8784|40(0.455%) 360(4.098%) 148(1.685%) 0 8126(92.509%) 0 62(0.706%) 0 28(0.319%) 20(0.228%) 20(0.228%) 0 132(1.503%)
XAGUSD|8801|35(0.398%) 1051(11.942%) 4086(46.427%) 0 2829(32.144%) 0 100(1.136%) 0 20(0.227%) 680(7.726%) 680(7.726%) 1(0.011%) 3512(39.905%)
XAUUSD|8802|35(0.398%) 183(2.079%) 672(7.635%) 0 7422(84.322%) 0 396(4.499%) 0 17(0.193%) 77(0.875%) 77(0.875%) 0 613(6.964%)
XBRUSD|8190|34(0.415%) 642(7.839%) 2276(27.790%) 0 4846(59.170%) 0 0 0 30(0.366%) 362(4.420%) 362(4.420%) 34(0.415%) 1989(24.286%)
XNGUSD|8802|33(0.375%) 2632(29.902%) 87(0.988%) 1(0.011%) 5931(67.382%) 1(0.011%) 10(0.114%) 0 29(0.329%) 78(0.886%) 78(0.886%) 60(0.682%) 75(0.852%)
XPDUSD|8802|11(0.125%) 8134(92.411%) 0 0 654(7.430%) 0 3(0.034%) 0 0 0 0 0 0
XPTUSD|8802|12(0.136%) 7354(83.549%) 0 0 1420(16.133%) 0 16(0.182%) 0 0 0 0 0 0
XRPUSD|13168|127(0.964%) 548(4.162%) 1760(13.366%) 0 10446(79.329%) 0 0 0 12(0.091%) 275(2.088%) 275(2.088%) 18(0.137%) 1533(11.642%)
XTIUSD|8802|42(0.477%) 128(1.454%) 330(3.749%) 0 8197(93.127%) 0 0 0 33(0.375%) 72(0.818%) 72(0.818%) 28(0.318%) 294(3.340%)
XTZUSD|12247|3950(32.253%) 8265(67.486%) 0 0 32(0.261%) 0 0 0 0 0 0 0 0
ALL|462135|6621(1.433%) 248901(53.859%) 33528(7.255%) 5(0.001%) 165737(35.863%) 124(0.027%) 1291(0.279%) 0 300(0.065%) 5628(1.218%) 5628(1.218%) 267(0.058%) 28976(6.270%)

</details>


<details><summary>after benchmark1</summary>

Simbolo|N|insufficient edge open risk correlation spread minimum margin missing_ticks entries EXIT uncertain HOLD
---|---|---
ADAUSD|13164|112(0.851%) 12900(97.995%) 0 0 139(1.056%) 2(0.015%) 10(0.076%) 0 1(0.008%) 0 0 0 0
AUDUSD|9216|4(0.043%) 1383(15.007%) 5145(55.827%) 0 1867(20.258%) 11(0.119%) 0 0 5(0.054%) 801(8.691%) 801(8.691%) 0 4442(48.199%)
AVXUSD|13167|94(0.714%) 12459(94.623%) 0 0 578(4.390%) 5(0.038%) 30(0.228%) 0 1(0.008%) 0 0 0 0
BCHUSD|13129|92(0.701%) 11747(89.474%) 380(2.894%) 0 797(6.071%) 7(0.053%) 0 0 3(0.023%) 103(0.785%) 103(0.785%) 0 305(2.323%)
BNBUSD|13168|92(0.699%) 12077(91.715%) 127(0.964%) 1(0.008%) 825(6.265%) 10(0.076%) 0 0 2(0.015%) 34(0.258%) 34(0.258%) 0 100(0.759%)
BTCUSD|13165|103(0.782%) 903(6.859%) 7231(54.926%) 0 3545(26.927%) 0 307(2.332%) 0 5(0.038%) 1071(8.135%) 1071(8.135%) 9(0.068%) 6298(47.839%)
CHINA50|7598|708(9.318%) 4484(59.016%) 560(7.370%) 0 1552(20.426%) 6(0.079%) 138(1.816%) 0 3(0.039%) 147(1.935%) 147(1.935%) 4(0.053%) 454(5.975%)
DOGUSD|13164|90(0.684%) 13063(99.233%) 0 0 10(0.076%) 1(0.008%) 0 0 0 0 0 0 0
ETHUSD|13166|101(0.767%) 7873(59.798%) 700(5.317%) 0 4337(32.941%) 1(0.008%) 0 0 1(0.008%) 153(1.162%) 153(1.162%) 1(0.008%) 564(4.284%)
EURUSD|9216|13(0.141%) 1715(18.609%) 1728(18.750%) 0 5444(59.071%) 8(0.087%) 0 0 3(0.033%) 305(3.309%) 305(3.309%) 0 1459(15.831%)
GBPUSD|9216|14(0.152%) 1698(18.424%) 438(4.753%) 0 6968(75.608%) 7(0.076%) 0 0 5(0.054%) 86(0.933%) 86(0.933%) 0 366(3.971%)
KSMUSD|13164|90(0.684%) 13074(99.316%) 0 0 0 0 0 0 0 0 0 0 0
LTCUSD|13168|90(0.683%) 13061(99.187%) 0 0 17(0.129%) 0 0 0 0 0 0 0 0
NZDUSD|9216|6(0.065%) 1900(20.616%) 120(1.302%) 2(0.022%) 7139(77.463%) 13(0.141%) 0 0 3(0.033%) 33(0.358%) 33(0.358%) 0 91(0.987%)
POLUSD|13114|266(2.028%) 12848(97.972%) 0 0 0 0 0 0 0 0 0 0 0
SOLUSD|13168|110(0.835%) 6212(47.175%) 415(3.152%) 0 6305(47.881%) 0 0 0 4(0.030%) 122(0.926%) 122(0.926%) 13(0.099%) 325(2.468%)
UNIUSD|13168|94(0.714%) 10793(81.964%) 0 0 2242(17.026%) 2(0.015%) 37(0.281%) 0 0 0 0 0 0
US2000|8784|28(0.319%) 809(9.210%) 2716(30.920%) 0 4179(47.575%) 0 496(5.647%) 0 27(0.307%) 529(6.022%) 529(6.022%) 59(0.672%) 2329(26.514%)
US30|8784|38(0.433%) 387(4.406%) 1023(11.646%) 0 6621(75.376%) 0 524(5.965%) 0 23(0.262%) 168(1.913%) 168(1.913%) 34(0.387%) 911(10.371%)
US500|8777|32(0.365%) 1074(12.237%) 2723(31.024%) 0 4480(51.042%) 0 0 0 21(0.239%) 447(5.093%) 447(5.093%) 36(0.410%) 2368(26.980%)
USDCAD|9216|16(0.174%) 2110(22.895%) 103(1.118%) 0 6942(75.326%) 6(0.065%) 0 0 5(0.054%) 34(0.369%) 34(0.369%) 0 82(0.890%)
USDCHF|9216|10(0.109%) 1695(18.392%) 44(0.477%) 0 7452(80.859%) 4(0.043%) 0 0 3(0.033%) 8(0.087%) 8(0.087%) 0 37(0.401%)
USDCNH|9216|0 5866(63.650%) 0 0 3347(36.317%) 3(0.033%) 0 0 0 0 0 0 0
USDCZK|9216|0 8233(89.334%) 0 0 983(10.666%) 0 0 0 0 0 0 0 0
USDDKK|9216|5(0.054%) 2908(31.554%) 3(0.033%) 1(0.011%) 6291(68.262%) 4(0.043%) 0 0 1(0.011%) 3(0.033%) 3(0.033%) 0 1(0.011%)
USDHKD|9216|0 8511(92.350%) 0 0 705(7.650%) 0 0 0 0 0 0 0 0
USDHUF|9216|1(0.011%) 6410(69.553%) 0 0 2802(30.404%) 3(0.033%) 0 0 0 0 0 0 0
USDJPY|9213|26(0.282%) 1394(15.131%) 32(0.347%) 0 7735(83.957%) 8(0.087%) 1(0.011%) 0 4(0.043%) 13(0.141%) 13(0.141%) 0 26(0.282%)
USDMXN|9216|1(0.011%) 5794(62.869%) 0 0 3414(37.044%) 7(0.076%) 0 0 0 0 0 0 0
USDNOK|9208|33(0.358%) 7130(77.433%) 0 0 2042(22.176%) 3(0.033%) 0 0 0 0 0 0 0
USDPLN|9216|0 7704(83.594%) 0 0 1511(16.395%) 1(0.011%) 0 0 0 0 0 0 0
USDSEK|9210|34(0.369%) 7476(81.173%) 0 0 1695(18.404%) 5(0.054%) 0 0 0 0 0 0 0
USDSGD|9216|3(0.033%) 3282(35.612%) 0 0 5930(64.345%) 1(0.011%) 0 0 0 0 0 0 0
USDTHB|9216|1(0.011%) 3793(41.157%) 0 0 5422(58.832%) 0 0 0 0 0 0 0 0
USDZAR|9216|0 6741(73.145%) 0 0 2469(26.790%) 4(0.043%) 0 0 2(0.022%) 0 0 0 0
USTEC|8784|40(0.455%) 360(4.098%) 137(1.560%) 0 8081(91.997%) 0 124(1.412%) 0 23(0.262%) 19(0.216%) 19(0.216%) 0 120(1.366%)
XAGUSD|8801|35(0.398%) 1151(13.078%) 2836(32.224%) 0 3904(44.359%) 0 362(4.113%) 0 20(0.227%) 493(5.602%) 493(5.602%) 1(0.011%) 2423(27.531%)
XAUUSD|8802|36(0.409%) 187(2.125%) 391(4.442%) 0 7465(84.810%) 0 658(7.476%) 0 10(0.114%) 55(0.625%) 55(0.625%) 0 349(3.965%)
XBRUSD|8190|32(0.391%) 592(7.228%) 3244(39.609%) 0 3771(46.044%) 0 0 0 30(0.366%) 521(6.361%) 521(6.361%) 41(0.501%) 2826(34.505%)
XNGUSD|8802|34(0.386%) 2636(29.948%) 49(0.557%) 0 5904(67.076%) 2(0.023%) 35(0.398%) 0 33(0.375%) 109(1.238%) 109(1.238%) 99(1.125%) 40(0.454%)
XPDUSD|8802|11(0.125%) 8134(92.411%) 0 0 651(7.396%) 0 6(0.068%) 0 0 0 0 0 0
XPTUSD|8802|12(0.136%) 7354(83.549%) 0 0 1406(15.974%) 2(0.023%) 28(0.318%) 0 0 0 0 0 0
XRPUSD|13168|126(0.957%) 539(4.093%) 2257(17.140%) 0 9883(75.053%) 0 0 0 13(0.099%) 350(2.658%) 350(2.658%) 18(0.137%) 1962(14.900%)
XTIUSD|8802|40(0.454%) 122(1.386%) 874(9.930%) 0 7599(86.333%) 0 0 0 33(0.375%) 134(1.522%) 134(1.522%) 37(0.420%) 793(9.009%)
XTZUSD|12247|3950(32.253%) 8265(67.486%) 0 0 32(0.261%) 0 0 0 0 0 0 0 0
ALL|462135|6623(1.433%) 248847(53.847%) 33276(7.200%) 4(0.001%) 164481(35.592%) 126(0.027%) 2756(0.596%) 0 284(0.061%) 5738(1.242%) 5738(1.242%) 352(0.076%) 28671(6.204%)

</details>

#### Riproduzione e limiti

- Dalla radice locale usare il Python CUDA del progetto con `-B lab.py`, opzione `--exp030` solo per la diagnosi originale. Moduli trl027, trl027_data, trl027_eval, trl027_audit, trl027_report, backtest e trl034, trl034_train, trl034_report. Prove private in data/trl027/039. Giornale compresso con versione nel nome, corrette due intestazioni delle escursioni verificando identità delle 462.135 righe. Suite unittest discover con test_trl027, 117 test superati. TRL_Observer.mq5 v3 compilato senza errori o avvisi, caricato su GBPUSD H1, solo storico scaduto o indisponibile. Algo Trading rilevato attivo durante il ciclo, disabilitato alla riapertura del terminale dedicato, zero posizioni e ordini alla verifica. Nessun ordine inviato.
- Target 0 SHORT 1 FLAT 2 LONG, delta a 3 e 12 barre con costo sottratto per verso e divisione per range positivo. Esecuzione dai tick senza ulteriore sottrazione del target. Standardizzazione fit e clipping ±8. Esiti teorici delle astensioni senza vincoli di portafoglio. Le condizioni successive a un veto economico non sono osservate. Commissioni e margini restano ipotesi storiche.
- Limite cache MT5 100.000 barre, profondità massima assoluta del broker non dimostrata. Calendario corrente senza verifica storica puntuale di festività, assenza di variazioni o interruzioni. M1 mancante su 456.311 osservazioni. Nessuna interpolazione. Chiusure nominali e statistiche mobili ai confini dei blocchi limitano la ricostruzione.
- Incremento di giugno dimostrato. Alla riapertura si ricostruiscono le caratteristiche dalla cache e si controllano le impronte. Compatibilità dello stato congelato dopo rimozione del percorso a due epoche vincolata a codice, dati e ordine dei campioni. Acquisizione delle sole differenze e avanzamento autonomo su ulteriori blocchi tardivi restano parziali. Nessuna prova di adattamento continuo in produzione. Periodi riservati esclusi, validazione indipendente pendente, test finale chiuso. Nessun paper trading. STOP TRL-034.

### TRL-035 / EXP-040 — protocollo tecnico, Codex, 29 dicembre 2026

Base 184bb1f. Un collaudo di continuità, senza selezione o simulazione economica. Acquisizione giornaliera incrementale MT5 demo in sola lettura in archivio canonico. Dicembre e finestre prospettiche sempre segregati. Replay progressivo giugno 2026 da migliore stato pre-incremento EXP-039, stessa GRU, AdamW, normalizzazione e perdita, massimo 10% di richiamo fit equispaziato rispetto ai nuovi. Blocchi giornalieri nominali, etichette a 12 M5 già mature, controllo perdita prima degli aggiornamenti. Successo se cursori e passi avanzano, pesi cambiano, ripresa senza duplicazioni e ripetizione senza dati invariata. Revisione tardiva dei dati consumati blocca il riuso. Nessuna promozione, nessun servizio, nessun ordine.

#### Esito TRL-035 / EXP-040 — 29 dicembre 2026

Protocollo fc5c12b. CONCLUSA la prova storica, PARZIALE la continuità operativa. In lab.py acquisizione e aggiornamento serializzati con lock. trl027_audit.py riusa gli incrementi verificati, rifiuta coppie incomplete o alterate e riprova intervalli assenti. Due letture MT5 concorrenti rallentate sono state interrotte, poi ripresa seriale. Per il 27 dicembre 112 blocchi verificati, 25.777 barre complessive su più timeframe, di cui 3.312 aggiunte nell’ultima acquisizione. Nessun uso per gradienti. Il feed non certifica la completezza di ogni giorno. Le revisioni di blocchi già archiviati non sono interrogate automaticamente.

Il primo ripristino interprocesso ha rilevato un’impronta storica diversa pur con uguale numerosità. Stato parziale preservato. Causa puntuale non identificata. Ripetizione tecnica senza variazioni di strategia, impronta delle sequenze effettive di fit e giugno, etichette, maschere, tempi e controllo ordine del genitore. trl034.py espone i confini senza modificare la copertura congelata. trl035.py ricarica pesi e AdamW a metà giugno sulla stessa preparazione in memoria. 337.283 esempi e 190 passi, poi 332.443 e 187. Totale 669.726 nuovi, 66.960 di richiamo, 119 simboli, 30 giorni. AdamW 35.924 → 36.301, distanza L2 2,20635. Loss media prima degli aggiornamenti giornalieri 1,64995. Nuovo processo senza esempi ammessi, SHA-256 dello stato invariato. Confermato hash congelato EXP-039. Suite unittest discover 119/119.

Avvio locale con Python del progetto e lab.py, opzioni --exp030 e --exp039 per percorsi precedenti. Nessun servizio permanente. I giorni sono atomici. Ripresa a metà periodo fra processi con nuova acquisizione non dimostrata nella versione corretta. A giugno esaurito il cursore si ferma, senza apprendere dai periodi riservati. Non c’è ancora adattamento su nuovi dati prospettici. Nessuna prova economica, nessuna promozione o invio ordini. STOP.

### TRL-036 / EXP-041 — protocollo tecnico, Codex, 29 dicembre 2026

Base 880137c pulita su main, mandato di verifica della ripresa. Stessa GRU e perdita di EXP-040. Avanzamento giornaliero per maturazione a 60 minuti in giugno 2026, solo sviluppo. Arresto al 15 giugno incluso, nuovo processo con riacquisizione MT5, poi completamento e riavvio a vuoto. Controllare identità per simbolo del prefisso consumato, conteggi, cursori, pesi e AdamW rispetto a esecuzione continua sugli stessi input. Revisioni del consumato bloccanti, giorni futuri esclusi dal controllo del prefisso. Nessuna selezione economica, nessun accesso operativo o servizio. Periodi riservati esclusi dai gradienti. STOP dopo collaudo e pubblicazione aggregati.

#### Esito TRL-036 / EXP-041 — 29 dicembre 2026, Codex

CONCLUSA la verifica storica del protocollo 69a3c9e. RISOLTA la ripresa tra processi nel periodo ammesso. Adattamento prospettico NON VERIFICATO. Nessuna valutazione di profitto. Procedura riproducibile nel README, lab.py e trl035.py con lettore parametrico trl034.py. Nessun servizio, ordine o modifica operativa.

La prima ripresa ha rilevato una variazione su ES35 e si è fermata prima dei gradienti. M1 partiva dentro giugno con finestra mobile di 100.000 barre. Causa compatibile con la differenza, senza prova univoca della revisione originaria. Conservati gli stati precedenti. Nel nuovo ciclo v4 i minuti di giugno disponibili fuori dalla base sono fissati per giorno in archivio canonico, 208 blocchi verificati, 105.832 barre, 6.403.168 byte. M1 precedente a giugno escluso in questa preparazione. M5 riacquisito con integrazione degli inizi mancanti dalla base verificata. Margine iniziale di sette giorni sulle cinque serie pre-2024 per ridurre lo scorrimento. Pool di richiamo 2.624.928 invece di 2.626.642. Il confronto riguarda la stessa preparazione di EXP-041, senza equivalenza dichiarata rispetto a EXP-040. Normalizzazione e stato iniziale dal migliore checkpoint EXP-039.

- Primo processo fino al 15 giugno incluso, 337.283 esempi maturi e 190 passi. Secondo processo con riacquisizione e confronto per simbolo delle sequenze, timestamp, maschere ed etichette del fit e dei 15 giorni consumati. Ulteriori 332.443 esempi e 187 passi.
- Totale 119 simboli, 30 giorni, 669.726 esempi nuovi e 66.960 di richiamo. AdamW da 35.924 a 36.301. Loss media pesata prima degli aggiornamenti giornalieri 1,651040. Confronto sulla RTX 4070 SUPER con passaggio ininterrotto dal genitore sui dati del secondo processo. Identità esatta dei tensori dei pesi, degli stati AdamW e del registro interno inclusi cursori e loss. Riferimento solo in memoria.
- Terzo processo senza esempi ammessi, SHA-256 invariato 12e64e28978ef3e91441866eb91d11526b289be645546940c7a96098b97eacad. Confermato anche lo SHA-256 dello stato congelato EXP-039. Suite unittest discover 121 test superati inclusi i controlli in test_trl027.py.

Limiti. L'aggiornamento avviene per giornata matura a ogni esecuzione entro la finestra autorizzata. Il cursore ha raggiunto il primo luglio escluso. Nessun gradiente su calibrazione, controlli o finestre riservate. A cursore esaurito non si rileggono gli input storici. Le revisioni del feed esterne ai blocchi archiviati non sono certificate. Il margine di sette giorni non garantisce disponibilità indefinita dello storico. Nessuna dimostrazione di adattamento su dati futuri o idoneità operativa. STOP TRL-036.

### TRL-037 / EXP-042 — protocollo prospettico, Codex, 29 dicembre 2026

Base 53adcb5, main pulito. Verifica tecnica di un singolo aggiornamento GRU su esiti successivi al congelamento e confronto con il genitore immutato sul blocco seguente. Genitore EXP-041 learner-v4 SHA-256 12e64e28978ef3e91441866eb91d11526b289be645546940c7a96098b97eacad. Nessuna finestra già riservata può essere usata senza esplicita riassegnazione. Nessun dato del 2027, nessun servizio, trading o backtest economico.

Solo se disponibile un intervallo autorizzato, due decisioni consecutive distanziate di almeno 65 minuti, con previsione salvata prima di osservare ciascun esito. Stessa GRU e AdamW, strumenti A EXP-039 disponibili con barre M5 complete, etichette a 15 e 60 minuti, costi e normalizzazione ereditati. Primo blocco per un passo AdamW, secondo per confronto appaiato a 60 minuti. Richiedere almeno due strumenti per blocco, assenza di duplicazioni e revisioni, pesi modificati, AdamW avanzato, genitore invariato. Brier inferiore sul secondo blocco indica solo miglioramento descrittivo su quel blocco. Nessuna inferenza di robustezza, promozione o redditività. In assenza di intervallo libero verificare il blocco e registrare NON VERIFICATA.

**Riassegnazione esplicita del proprietario, 29 dicembre.** Dalle 13:40 nominali ICMarketsEU-Demo del 29 dicembre 2026 (11:40 UTC, scarto osservato +2 h su tre strumenti) fino al 31 dicembre incluso, intervallo definitivamente escluso dal test finale e destinato al solo esperimento di apprendimento prospettico. Prima decisione 14:40, seconda 15:45 nominali, scadenze 15:40 e 16:45. Nessuna barra iniziata prima delle 13:40. Contesto iniziale breve, timeframe privi di barre complete mascherati, ultime 12 M5 continue obbligatorie. Escludere previsioni tardive, sequenze riviste o esiti con lacune. Nessuna modifica alle riserve del 2027.

#### Esito TRL-037 / EXP-042 — Codex, 29 dicembre 2026

**CONCLUSA, PARZIALE. Aggiornamento prospettico RISOLTO. Miglioramento predittivo NON VERIFICATO.** Base 53adcb5, protocollo 1265fb4, assegnazione 48db914, codice ea0ccaf e correzione del limite temporale 949da5c prima della raccolta. Una prova, nessuna selezione di varianti. Campione destinato definitivamente allo sviluppo. Nessun addestramento sul secondo blocco, nessun accesso al 2027, nessuna promozione.

Ora nominale demo, due ore avanti rispetto a UTC. I 44 strumenti comuni sui 45 A avevano 12 barre M5 complete e specifiche compatibili. Contesto limitato alla nuova finestra, M1 M5 M15 M30 disponibili all'ultima decisione di entrambi i blocchi, H1 solo al secondo, altri timeframe mascherati. Media trasversale degli ammessi. Le chiamate MT5 non sempre hanno restituito immediatamente le barre. Ripetute la prima acquisizione e la lettura delle prime etichette dopo insufficienza, senza cambiare le scadenze. Previsioni prodotte alcuni secondi dopo la chiusura usando solo barre concluse entro la decisione. Non sono prezzi eseguibili.

- Blocco di apprendimento. Decisione 14:40, salvataggio 14:40:27, esito acquisito 15:40:17. Impronta locale alla previsione 7f46b1943c2b9bfcf8b98c092a1f6163493282332bc0d5309f5b1bc0e8a18008. Brier a 60 minuti 1,117843, 13/44 classi corrette prima del passo. Tutte le 44 etichette confermate alla rilettura. Su GPU locale un solo passo AdamW su entrambi gli orizzonti a precisione piena, loss 6,828947, norma pre clipping 20,7853. Passo 36.301 → 36.302, distanza L2 pesi 0,081140. Nessun richiamo storico. Genitore EXP-041 invariato.
- Blocco appaiato. Decisione 15:45, salvataggio 15:45:10, impronta locale 6391eb62c29c0fc04218f301de5d41b4c50f069dfb53faa758e90edf4caaccb0. Prima lettura 16:45:08, 40 esiti mancanti. Verifica aggiuntiva delle stesse previsioni con tutte le etichette disponibili entro 16:45:58. Tre dei quattro rendimenti iniziali a 60 minuti sono cambiati, pur senza cambio di classe. I 40 mancanti non sono revisioni accertate. Conservate entrambe le letture. Il controllo iniziale dopo esclusioni scende sotto il minimo di due. Le letture successive sono diagnostiche e non sostituiscono il controllo.

Campione secondo blocco | N | Brier genitore | Brier aggiornato | Corretti entrambi | MAE genitore / aggiornato
---|---:|---:|---:|---:|---:
Prima lettura prima delle esclusioni | 4 | 0,059602 | 0,064658 | 4 | 5,0855 / 4,2983
Prima lettura stabile | 1 | 0,036137 | 0,039796 | 1 | 10,8661 / 9,2871
Rilettura completa | 44 | 0,940922 | 0,934098 | 19 | 7,9482 / 7,1297
Rilettura senza tre revisioni note | 41 | 1,004836 | 0,997109 | 16 | 8,2921 / 7,4462

MAE media sui due ritorni in unità di range a 60 minuti. Brier multiclasse, inferiore preferibile. Esiti discordanti, un solo istante di confronto, strumenti correlati e storico breve. Nessuna prova di un miglioramento stabile, di profitto o di idoneità al paper trading. Per ulteriori verifiche serve una regola preventiva di consolidamento del feed.

Riproduzione locale con Python del progetto, trl037.py e stato privato data/trl027/039/prospective.pt. Il riavvio a prova conclusa stampa la prima lettura senza ripetere il passo. Per la verifica successiva usare measure sulle predizioni del secondo blocco e sulle etichette audit, con gli indici unchanged per escludere le revisioni. Hash finale f96164367a68644de89e2877f3b2e3e3f452d6ea1b24cead2fa9bde79249a802 invariato al riavvio. Suite unittest discover 123/123 dopo correzione. Demo dedicata in sola lettura, Algo Trading disattivato, zero posizioni e ordini alla verifica. Nessun servizio o trading. STOP TRL-037.

### TRL-038 / EXP-043 — protocollo continuo P0, Codex, 29 dicembre 2026

Base 953b641, main pulito. Un ciclo locale attivo fino ad arresto controllato. EXP-041 immutabile contro EXP-042 AdamW 36.302 aggiornato progressivamente. Solo demo TRL in lettura, nessun invio, nessuna selezione economica. Finestra di sviluppo residua già assegnata dal 29 dicembre ore 13:40 nominali fino al 31 incluso, solo previsioni realmente salvate prima degli esiti. Dal 2027 attesa automatica per riserva EXP-030. Nessuna scadenza artificiale di blocchi nella finestra. M5 sovrapposte, orizzonti indipendenti 15 e 60 minuti. A come EXP-039 con contratto confermato, B solo escursioni se costi o conversioni non verificabili, esclusi titoli privi di rettifiche, contratti non attivi o senza specifiche. Nessun segnale operativo. Salvataggio entro cinque minuti dalla chiusura, solo barre concluse. Tick per freschezza e orologio. Maschere sui timeframe non disponibili.

Consolidamento per simbolo e orizzonte. Prime letture almeno 60 secondi dopo maturazione, due impronte identiche a distanza di almeno 60 secondi con barra successiva osservata. Nuova attesa dopo cambiamento, ritentare assenze per due ore. Ricontrollo successivo dopo almeno cinque minuti e alla ripresa. Revisione accertata dopo apprendimento invalida il campione e impone ricostruzione dalla base EXP-042 con soli lotti ancora validi. Nessun reinserimento automatico di esempi invalidati. AdamW ereditato, clipping 1, richiamo controllato massimo 10% da primo blocco verificato EXP-042, parte separata per controllo della dimenticanza. Stato e previsioni privati.

Criterio tecnico almeno tre aggiornamenti consecutivi, salvataggio, ripristino senza doppio uso e confronto appaiato. Brier primario a 60 minuti A, MAE e classificazione per orizzonte, B solo diagnostica di escursione. Stabilità valutabile da almeno tre date complete con almeno otto blocchi orari ciascuna, una decisione non sovrapposta per ora, pari peso per istante. Miglioramento descrittivo se Brier medio inferiore almeno 2%, ogni giorno favorevole e MAE non peggiore. Deterioramento e sospensione se Brier peggiore almeno 5% su tre giorni consecutivi qualificati, oppure memoria storica Brier oltre 25% peggiore della base aggiornata per dieci aggiornamenti consecutivi. Sospensione per non finiti o integrità compromessa. Nessuna deduzione di significatività da strumenti correlati. Mai promuovere automaticamente. Nessun TRL-039.

### EXP-043 — rapporto unico TRL-038, Codex, 29 dicembre 2026

**Collaudo tecnico e ripresa RISOLTI nel periodo osservato. Miglioramento persistente NON VERIFICATO. Validità economica NON VERIFICATA.** Protocollo 52c91fb, implementazione 10dc71e. Il commit del presente rapporto è identificabile con git log -1 --grep=EXP-043. Verificati hash EXP-041 e EXP-042, stato di origine AdamW 36.302, demo dedicata in lettura e Algo Trading disattivato. Lo script trl037.py resta invariato. Il nuovo percorso trl038.py riusa rete, normalizzazione, funzioni di acquisizione e calcolo, archivio e checkpoint. Osservatore v4 compilato con zero errori e avvisi e confermato nel log su GBPUSD H1. Suite unittest discover 125/125.

**Acquisizione.** Demo 7.682 strumenti, 46 A e 100 B candidati. Esclusi 7.521 azionari privi di rettifiche verificate e 15 senza contratto o sessione idonei. Analizzati 109 distinti (45 A e 64 B) con tick aggiornato e sequenza M5 completa. B contribuisce alle escursioni senza rendimenti economici. Le esclusioni temporanee per chiusure, tick assenti e lacune sono rivalutate. Nessun calendario storico certificato. Tra le 1.257 sequenze M5, 1.253 con M1, tutte con M15 M30 H1 H4, 613 con H8. D1 W1 MN1 non disponibili come barre interamente chiuse nella finestra. Tick usati solo per sincronizzazione. Nessuna previsione retrodatata per i periodi offline.

**Ciclo.** 15 decisioni consecutive dalle 23:30 del 29 alle 00:40 del 30 dicembre nominali server, 2.514 coppie di previsioni conteggiate per simbolo e orizzonte. Salvate prima degli esiti. Prima sincronizzazione lenta, primo salvataggio entro il limite M5. Rilettura delle code MT5 con controllo impronta iniziale, maturazione e barra successiva, due letture distanti almeno 60 secondi, ricontrollo dopo almeno cinque minuti. 1.131 consolidati e appresi, 1.368 pendenti (1.146 in attesa, 222 mancanti), 9 invalidi e 6 revocati. Gli esiti mancanti non sono perdite né conferme. Le verifiche non garantiscono assenza di revisioni future. Quattro ricostruzioni dai pesi iniziali per sei revisioni post apprendimento. Versioni e lotti coinvolti nel checkpoint privato. 39 passi eseguiti durante il ciclo inclusi 22 di ricostruzione, 17 lotti netti, AdamW finale 36.319. Richiamo entro il 10% da EXP-042, Brier sul sottoinsieme storico separato dal richiamo 1,15223 → 0,78107, indicatore interno su soli 12 casi già usati in EXP-042. Nessuna conclusione generale sulla dimenticanza.

**Ripristino.** Arresto dopo due lotti e riapertura in processo distinto con esattamente 36.304 passi, 211 esempi appresi e 861 pendenti. Ripresa degli esiti e ulteriori aggiornamenti. Nessun ID ripetuto nei lotti. Ricalcolo finale in memoria da EXP-042 sui soli esempi validi identico tensore per tensore per GRU e AdamW. Checkpoint finale 137. RTX 4070 SUPER, picco allocato PyTorch circa 83 MiB nel processo riaperto, RAM processo circa 1,46 GB. Nessun servizio o avvio Windows. Stato privato in data/trl027/043 con due slot, previsioni individuali sigillate per chiusura, metriche aggregate in status.json. Nessuna copia indipendente su altro disco verificata.

Orizzonte | Istanti | Consolidati A+B | A classificabili | Brier fisso → progressivo | MAE range fisso → progressivo | Accuratezza bilanciata
---|---:|---:|---:|---:|---:|---:
15 minuti | 12 | 923 | 395 | 0,80370 → 0,65278 | 10,4626 → 9,9415 | 46,82% → 47,64%
60 minuti | 3 | 208 | 95 | 1,00258 → 0,99866 | 12,6792 → 11,8548 | 46,26% → 46,26%

Brier 15 minuti iniziale 1,1038 contro 1,0813 sul primo gruppo. Sul totale riduzione descrittiva 18,78% a 15 minuti e 0,39% a 60 minuti. Sul primario 60 minuti classi identiche, nessuno SHORT riconosciuto. Le tre decisioni si sovrappongono e i mercati sono correlati. Nessuna giornata qualificata. Il requisito di tre giorni completi non è raggiungibile nel residuo di dicembre. Nessuna promozione, simulazione di profitto o ordine. Le statistiche per timeframe indicano presenza del contesto, non modelli indipendenti.

**Stato operativo.** Su richiesta successiva di spegnimento singolo, laboratorio arrestato con salvataggio. Avviare il terminale dedicato MT5-TRL e da PowerShell in E:\EA Tester eseguire `.\.venv\Scripts\python.exe -B lab.py`. Per fermare usare Ctrl+C o `.\.venv\Scripts\python.exe -B lab.py --stop` da una seconda console e attendere FERMO. Alla riapertura si recuperano gli esiti disponibili, senza generare previsioni prospettiche fittizie. Il processo resta in attesa dal 2027 per la riserva vigente. STOP TRL-038.

### TRL-038 / EXP-043 — estensione autorizzata, Codex, 30 dicembre 2026

**IN TEST.** Su mandato esplicito, dal commit di base c088204 il 2027 è assegnato allo sviluppo prospettico e sottratto alla riserva di test finale EXP-030. Dal 1 gennaio 2028 nominale server resta la riserva e il ciclo attende. EXP-042 invariato. Stessi modelli, criteri, soglie di sospensione, orizzonti e demo in sola lettura. Nessuna nuova variante o promozione. Nessun recupero retrodatato di previsioni. Orologio allineato al tick di riferimento più recente entro 45 secondi per UTC+2 o UTC+3. In assenza di sincronizzazione il ciclo attende. Nessuna nuova emissione su istanti precedenti o uguali all'ultimo salvato.

Suite unittest discover 126/126. Confini annuali e offset simulati. Ripresa reale da checkpoint 247 a 248 allo stesso passo AdamW 36.332, con 3.610 esempi appresi e 2.022 pendenti. MT5 online al checkpoint 249. Cambio stagionale reale, continuità su scala annuale e profittabilità NON VERIFICATI. Processo locale senza autostart, dipendente da terminale, disponibilità dati e risorse del PC.

Checkpoint 251 dopo 235 nuovi esempi, AdamW 36.333, 3.845 appresi e 1.787 pendenti. Nei lotti 3.908 identificativi unici su 3.908 inclusi i revocati. Entrambe le impronte delle basi protette confermate.

### TRL-039 / EXP-044 — protocollo economico, Codex, 30 dicembre 2026

Base 1d468e2. Un solo tentativo diagnostico autorizzato. Ipotesi che la GRU aggiornata a giornata conclusa batta al netto dei costi sia la medesima rete congelata sia la continuazione a 12 barre. Sola memoria, senza trasferire pesi a EXP-043. Genitore EXP-041 fino a giugno incluso (36.301), mai il checkpoint di dicembre su mesi precedenti. Archivio demo verificato dei 46 A, cross solo A, maschere per dati mancanti. Luglio 2026 calibrazione comune congelata EXP-039, nessun gradiente. Dal 1 agosto al 15 settembre 2026 compreso replay di sviluppo già esplorato. Dopo le previsioni di ogni data, una passata cronologica sui soli esempi M5 continui con target 15/60 minuti interamente maturi entro la data, più 10% massimo di richiamo equispaziato dal fit A gennaio-aprile. Perdita e AdamW EXP-041, batch 2048, clip 1. Nessuna validazione indipendente o accesso alle riserve.

Decisione a 60 minuti, calibrazione, filtri, veto M1 e benchmark trl027_eval invariati. Solo stop fisso a due range con minimo contrattuale, mantenimento su conferma M5, chiusura intraday senza swap. Simulatore tick esistente, 10.000 USD, rischio obiettivo 0,10% per posizione, 0,50% totale e cinque posizioni massime. Spread Bid/Ask, slippage metà spread arrotondato in alto minimo un tick per lato, commissione ipotizzata 3,50 USD per lotto e lato Forex/metalli, zero altri. Stress doppio slippage e commissioni. Percorsi incerti penalizzati e bloccanti. Confrontare direzioni, Brier, operazioni, lordo, costi, netto, PF e drawdown. Richiesto gate trl027_report.gate contro benchmark e netto superiore alla congelata in entrambi gli scenari, nessun ingresso senza tick verificabili. Nessuna promozione o ricerca di soglie. STOP dopo rapporto. EXP-043 prosegue separatamente.

#### EXP-044 — esito storico TRL-039, 30 dicembre 2026

**Ipotesi economica SCARTATA. Profittabilità NON VERIFICATA.** Protocollo 661ef97. Riproduzione con demo dedicata aperta e ambiente CUDA del progetto, comando `python -B trl039.py`. Archivi e genitore EXP-041 controllati con SHA-256. Nessuna riscrittura dei pesi del laboratorio attivo, nessuna duplicazione di barre. 46 A, 2.586.842 righe M5 di contesto e sviluppo, impronte iniziali SHA-256 X 71491f20869a7489 e Y 664a865b4b1a5e96. M1 parzialmente disponibile solo su 12 strumenti nella finestra caricata, veto applicato solo se presente. Campione selezionato dal catalogo disponibile a dicembre, possibile distorsione di sopravvivenza. Costi e specifiche storiche non certificati dal broker.

Prima esecuzione interrotta prima dei rendimenti per divergenza numerica iniziale con lotti diversi. Uniformati i lotti giornalieri di inferenza, identità esatta al primo giorno. Ripetizione separata della parte neurale con conteggi e Brier identici. 46 giorni di sviluppo, 446.565 esempi maturi su coppie di orizzonti, 44.637 richiami e 256 passi AdamW aggiuntivi (36.301 → 36.557). Nessun uso retroattivo dei pesi di dicembre. Lo schema giornaliero storico differisce dalla cadenza e dalla gestione revisioni in EXP-043.

Modello | SHORT grezzi | FLAT | LONG grezzi | Brier 60 min | Ingressi base e stress
---|---:|---:|---:|---:|---:
Congelata | 76.802 | 252.129 | 128.355 | 0,385608 | 0
Adattiva | 89.887 | 267.384 | 100.015 | 0,376469 | 0

457.286 decisioni valide per rete. Riduzione Brier 2,37% su esiti disponibili, con dipendenza tra mercati e orizzonti sovrapposti. La carenza di SHORT osservata nel breve periodo di dicembre non si riproduce come assenza totale sullo storico. Luglio, 308.345 esempi su 18 fasce, miglior limite inferiore calcolabile −0,01264 in unità di range. Nessuna fascia con limite positivo. Il filtro blocca gli ingressi prima del dimensionamento. Entrambe le reti restano a 10.000 USD in base e stress, lordo, costi, netto e drawdown nulli per inattività, PF e aspettativa per trade indefiniti. Zero giorni attivi contro 30 richiesti. Nessun costo di esecuzione della GRU osservabile.

Diagnostica aggiuntiva dopo il risultato nullo, senza modifiche alla selezione. Su 187.507 indicazioni direzionali adattive mature prima dei filtri (86.854 SHORT, 98.653 LONG), movimento medio a 60 minuti +0,0048 volte il range medio locale prima dei costi, −0,3770 dopo i costi stimati dalle barre. Medie di etichette sovrapposte, prive di stop e allocazione, non P&L in USD né operazioni eseguite.

Benchmark di continuazione, simulazione storica in USD su 10.000 iniziali. Le dimensioni dipendono dall'equity, quindi le operazioni differiscono tra scenari.

Scenario | Trade | Lordo | Costi | Netto | PF | Drawdown | Incerti | Tentativi senza tick | Perdite oltre rischio stimato
---|---:|---:|---:|---:|---:|---:|---:|---:|---:
Base | 5.455 | −1.744,10 | 4.774,38 | −6.518,48 | 0,410 | 65,19% | 193 | 278 | 246
Stress | 5.567 | −1.516,76 | 6.489,70 | −8.006,46 | 0,292 | 80,06% | 267 | 266 | 780

Incerti penalizzati dal simulatore, inclusi nei totali. Le stime non sono rendiconti del broker. Riconciliazione lordo meno costi verificata. 764 coppie strumento-giorno con impronta tick, digest aggregato 655f7ba65886938ed45fe4a33d24092651b26fc7e28f1de4ac923246c1d3648d. Riletture confrontate tra scenari sui giorni comuni disponibili. Revisioni future possibili. Nessuna autorizzazione operativa derivata da questo test.

128 test superati. Stato EXP-043 separato durante il replay, checkpoint 294 con 4.689 appresi, 1.792 pendenti, 108 revocati, AdamW 36.336, 4.797 ID distinti nei lotti. Nessuno SHORT su 755 casi A maturi a 60 minuti in questo breve campione prospettico. Integrità basi, previsioni e pesi verificata. Conservati archivi e checkpoint privati, nessun nuovo dump, backup indipendente dei dati privati non verificato. STOP TRL-039.

### TRL-040 / EXP-045 — protocollo unico P0, Codex, 31 dicembre 2026

Base 61f39ff, main pulito. EXP-044 immutabile. Demo TRL ritrovata spenta dopo arresto Windows, ripristinata da 432 senza modificare il modello. Nessun ordine. Ipotesi che la ricalibrazione progressiva e la selezione del rendimento netto per rischio migliorino il controllo congelato. Un tentativo integrato in memoria su GPU, solo sviluppo 1 agosto–15 settembre 2026 come EXP-044. Stesso genitore EXP-041 (storia ammessa fino a giugno), medesimo archivio, luglio calibrazione, nessun accesso ai campioni riservati. Catalogo demo rivalutato integralmente, confronto comune sui contratti compatibili con storia verificata. A e B come EXP-044. C stesse previsioni B a 60 minuti con calibrazione mobile. D una GRU condivisa, conservare uscite 15/60, aggiungere 30/120/240/480/1440 inizializzate dalla più vicina in scala logaritmica. Regimi dalle caratteristiche causali e canali aggiuntivi inizialmente neutri. Previsioni sigillate in RAM prima dei gradienti. D aggiornamento a fine giornata da luglio su sole etichette con percorso M5 continuo e maturazione più una barra entro fine giornata. Classi dopo costi, SmoothL1 su netti ed escursioni. Bilanciare una volta su sviluppo con rapporto norme gradienti classificazione/netti limitato a [1,4], escursioni peso 0,5. AdamW ereditato, clip 1, batch 2048. Nessun trasferimento a EXP-043.

C/D, ogni giorno solo ultimi 30 giorni di esiti maturi consolidati, fasce originali per orizzonte, lato e decile. Almeno 100 casi su 10 giorni e due metà temporali favorevoli, classe concorde, limite giornaliero inferiore media meno 1,96 errori standard positivo e netto previsto positivo. Regolarizzare stima locale strumento e regime verso categoria e fascia con 100 pseudo-osservazioni per livello. Veto M1 se contrario. Ranking per minimo tra netto stimato e calibrato diviso per rischio avverso più incertezza empirica, penalità di illiquidità e spread. Nessuna symmetrisation. A/B/C gestione EXP-044, D mantiene fino a scadenza selezionata o stop. Stop, capitale, correlazione e limiti EXP-044 invariati. Fuori sessione prevista o rollover senza storico swap esclusi per D, 24 ore solo diagnostica prima del finanziamento. Nessun riempimento di lacune. Stessi costi, commissioni USD Raw Spread secondo https://cdn.icmarkets.eu/uploads/EU-Costs-Charges-Policy.pdf pag. 3, spread tick, slippage ipotetico EXP-044 e stress doppio commissioni e slippage. Liquidità e continuazione EXP-044 rivalutata. Stesso gate EXP-044 in entrambi gli scenari, confronto con congelata e nessuna promozione da questo campione. Quattro confronti con soglia 0,025/4 al test dei segni stress, sottogruppi solo descrittivi con correzione Bonferroni e minimo 30 giornate. Diagnostica locale privata, soli aggregati pubblici. STOP TRL-040.

#### EXP-045 — rapporto unico TRL-040, Codex, 31 dicembre 2026

**SCARTATA per la selezione economica.** Protocollo e2e9987. Storico di sviluppo già esplorato. Riproduzione con ambiente locale CUDA, demo dedicata in lettura, archivio originario e comando `python -B trl040.py`. Componenti eseguiti per fasi, con controllo e benchmark separati dal training D. Contesto storico EXP-041 inclusivo del precedente fit, 2.586.842 righe dei 46 A nel replay, stesse impronte EXP-044. Nessun caricamento dei pesi di dicembre su agosto per decisioni. Confronti successivi di sensibilità esclusivamente diagnostici.

**Costi e perimetro.** Catalogo 7.682, esclusi 7.234 per rettifiche e costi azionari, 302 non pienamente negoziabili, 67 conversioni cross mancanti, 18 scadenza o rollover, 13 altre incompatibilità e 2 con storia solo successiva. DATAUSD incluso da fine luglio. Catalogo e griglia rivalutati, disponibilità e regime aggiornati a ogni decisione. Specifiche odierne non certificate retroattivamente. Commissioni secondo [IC Markets EU](https://cdn.icmarkets.eu/uploads/EU-Costs-Charges-Policy.pdf#page=3), scenario Raw Spread USD Forex e metalli 3,50 per lato e lotto, zero sulle altre categorie ammesse. Slippage modellato, non misurato. Valore tick controllato su dimensione per tick, diviso per Ask se USD base, tolleranza 0,2%. Liquidazione USD base al Bid per perdite e Ask per profitti. Swap long e short, modalità e giorno triplo correnti censiti, nessuna serie storica verificata. Nessun overnight economicamente autorizzabile, 24 ore solo previsione prima del finanziamento.

Etichetta in unità di range M5 medio a 12 barre, spread M5 più due slippage e due commissioni convertite in prezzo. Costo atteso uguale alla stima disponibile in chiusura. La calibrazione usa direttamente esiti netti. Nessuna seconda sottrazione. Il simulatore parte dal Bid, usa Ask sugli acquisti, slippage avverso e commissioni per lato. Ricostruiti separatamente i prezzi su 23 percorsi completi. Spread 12,60 USD, slippage 8,88 e commissioni 1,47. Stress 12,60, 17,76 e 2,94. Sei uscite incerte penalizzate, mai trattate come fill certi. Netto dei 23 casi ricostruibili −10,95 USD e −21,31 stress, sottoinsieme descrittivo.

**Rete.** GRU 32 con le due uscite originarie, cinque aggiuntive e proiezione inizialmente nulla dei regimi. 77 giornate luglio–15 settembre, 4.819.660 coppie esempio-orizzonte con etichetta continua e barra di conferma temporale, 2.389 passi AdamW, picco allocato GPU 1,34 GiB. La disponibilità temporale usa archivi statici, non replica revisioni successive. Previsioni giornaliere sigillate in memoria prima dell'uso degli esiti. Bilanciamento su primo lotto di sviluppo, peso economico 1. Somma delle norme dei gradienti sulla matrice di ingresso GRU al primo lotto giornaliero 159,00 netti contro 24,89 classificazione. La regressione partecipa, senza prova di ottimalità. Correzioni tecniche prima della valutazione D per disponibilità parziale di luglio, incompatibilità pandas risolta con NumPy/SciPy, forma e stride degli indici e ultima chiusura esclusiva. Nessuna variazione economica dopo i risultati.

**Calibrazione.** A/B riproducono EXP-044, 18 fasce senza limite positivo su 308.345 casi a luglio. La tabella comune impone astensione anche a B. C sostituisce la tabella e ammette zero segnali aggiuntivi. Su 457.286 decisioni C conta 267.384 FLAT, 7.598 fuori finestra intraday, 1.260 insufficienti, 82.685 discordanti e 98.359 con limite non positivo. C e D applicano filtri su blocchi precedenti maturi, statistiche di categoria e strumento-regime regolarizzate. Baseline A/B conserva la calibrazione originale. Brier A/B EXP-044 0,38561/0,37647 calcolati sulle sole fasce disponibili. Su base comune completa a 60 minuti con conferma (446.519) A 0,39155, B/C 0,37728, D 0,38276. MAE rispettivamente 3,832, 3,710 e 3,657. D peggiora il Brier rispetto a B/C, pur migliorando il MAE.

Minuti D | Esiti controllo | Brier | MAE | Segnali scelti
---|---:|---:|---:|---:
15 | 454.411 | 0,31593 | 2,787 | 1
30 | 451.716 | 0,34757 | 3,119 | 0
60 | 446.519 | 0,38276 | 3,657 | 175
120 | 436.589 | 0,41406 | 4,401 | 0
240 | 417.519 | 0,45224 | 5,633 | 0
480 | 381.582 | 0,49721 | 7,753 | 0
1440 | 264.459 | 0,56726 | 12,809 | 0

**Diagnosi SHORT.** Al checkpoint 448 su 1.442 casi A maturi a 60 minuti di dicembre in sole cinque ore nominali distinte, 275 SHORT realizzati contro 271 LONG e 896 FLAT. Genitore 8/291/1.143 e progressiva registrata 0/520/922 in ordine SHORT/FLAT/LONG, probabilità media SHORT 12,51% e 13,55%. Scaler identico, classi e cronologia verificate. Ricalcolo genitore con massimo scarto di probabilità 0,00091 senza cambi di classe. Copertura M1 5.585/457.286 storico contro 99,65% prospettico e presenza M1 media di fit 0,92%. Spostamento medio indicatore standardizzato +7,97, valori saturati complessivi da 0,23% a 2,89%. D1 assente e finestre W1/MN1 indisponibili nel breve contesto. Sui medesimi input mascherando solo M1 per diagnosi si passa da 8 a 181 SHORT nel genitore e da 0 a 362 nei pesi del checkpoint 449. Sui 14.083 input storici diagnostici del primo segmento di agosto si passa da 2.191 SHORT col genitore a 3.797 col checkpoint successivo. Nessuna scomparsa globale della capacità SHORT, forte sensibilità alla disponibilità delle feature e all'adattamento. Memoria interna su soli 12 esempi 1,1522 → 0,3576, insufficiente per escludere dimenticanza. Non isolabile un puro effetto stagionale. Nessuna correzione applicata al processo prospettico.

**Simulazione storica in USD.** 10.000 iniziali. Rischio pianificato 0,10% per posizione e 0,50% totale, massimo cinque e una per simbolo. Priorità al rapporto rendimento/rischio dopo penalità, esclusione stesso gruppo o correlazione assoluta almeno 0,8. D mantiene fino a stop o scadenza, massimo due posizioni osservate. Nessun aggiornamento di stop per mediare perdite.

Caso | Trade | Giorni | Lordo | Costi | Netto | PF | DD massimo
---|---:|---:|---:|---:|---:|---:|---:
Liquidità, A, B, C ciascuno base e stress | 0 | 0 | 0 | 0 | 0 | n.d. | 0%
D | 29 | 7 | −44,44 | 26,26 | −70,71 | 0,474 | 0,802%
D stress | 29 | 7 | −41,11 | 39,93 | −81,04 | 0,426 | 0,875%
Continuazione | 5.455 | 46 | −1.744,10 | 4.774,38 | −6.518,48 | 0,410 | 65,19%
Continuazione stress | 5.567 | 46 | −1.516,76 | 6.489,70 | −8.006,46 | 0,292 | 80,06%

D seleziona 175 LONG a 60 minuti e uno SHORT a 15. 74 conferme su posizione aperta, 56 veti di correlazione e 17 minimi non eseguibili. 28 LONG eseguiti per −61,26 USD, uno SHORT per −9,45. 11 vincite su 29, durata media 45,31 minuti, 3 giorni positivi. Expectancy −2,44 e −2,79 USD, vincita/perdita media 0,775 e 0,697, concentrazione 90,05% e 100%. Sei penalità per lacune in entrambi gli scenari, oltre il rischio stimato per il volume, più uno stop oltre il livello previsto in base e sei in stress. Il benchmark presenta 193/267 percorsi incerti e 278/266 tentativi senza tick. Stress e base possono differire per equity, taglie e penalità. Il DD considera equity su griglia M5, non picchi intratick. 768 coppie strumento-giorno con impronte confrontate ove comuni. Nessuna configurazione supera il gate, nessun sottogruppo positivo verificato dopo correzione. Assenza di prova fuori campione, nessuna idoneità al paper trading.

**Attribuzione D.** Sette strumenti con trade. WTI −47,50 e Brent −10,59 su 19 operazioni, US2000 +1,25 e US30 +11,31 su sei, USDCHF −8,86 e NZDUSD −8,40 su due, BTCUSD −7,91 su due. Risultati arrotondati. Nessuna selezione retrospettiva. Allegati privati nella directory ignorata `data/trl027/045`. `symbols.csv` censisce tutto il catalogo con motivi di esclusione e riepiloghi per i 46 ammissibili. `diagnostics.csv` contiene 600 righe per caso, orizzonte, strumento, categoria, direzione e regime. Medie predittive in unità di range, direzionali prima dei filtri, valori 24h prima del finanziamento. Il riepilogo per strumento pondera i singoli orizzonti fino a 480 minuti. Gli esiti direzionali che attraversano rollover non sono rendimenti negoziabili. DD di sottogruppo solo su posizioni chiuse. `comparison.json` include settimane e costi, `breaches.csv` tutte le 1.045 eccedenze inclusi controlli, `fill_costs.json` attribuzione delle esecuzioni D, `shift.json` e `sensitivity.json` diagnosi SHORT. Nessun dato grezzo o checkpoint pubblicato. Restano locali le previsioni compresse per la verifica, nessun backup privato indipendente verificato.

**Continuità.** Da checkpoint 432 a 456, passo AdamW 36.346 → 36.349, 8.902 → 9.644 previsioni, 6.409 → 7.177 appresi, 742 pendenti, 1.326 invalidi, 399 revocati (400 revisioni totali). Recupero con revisioni e ricostruzioni dopo la pausa Windows. Nessun riempimento retroattivo del periodo offline. Riduzione Brier descrittiva a 60 minuti da 23,48% a 24,67% rispetto al riferimento, campione prospettico in evoluzione. Impronte e pesi finiti verificati. 130 test superati. Nessun ordine o posizione al controllo, Algo Trading disattivato. Processo EXP-043 lasciato attivo senza sostituire i suoi pesi. STOP TRL-040.

### TRL-041 / EXP-046 — protocollo P0, Codex, 31 dicembre 2026

Base bd94251, unica campagna di sviluppo. EXP-043 attivo al checkpoint 516, intoccabile. Ipotesi che la parità di contesto e la normalizzazione condizionata riducano la deriva M1 e migliorino richiamo e precisione SHORT senza peggiorare Brier, MAE ed economia. Nessuna selezione postuma. A EXP-045 D sigillata, B stessa Economic GRU 32 e sette orizzonti, inizializzazione compatibile da zero per cambio di coordinate, seed 27. Campione comune 46 A, ulteriori contratti separati solo se conversioni, margini e storia verificabili. Fit gennaio–aprile 2026, monitor maggio, progressione giugno e luglio, confronto 1 agosto–15 settembre come EXP-045. Nessun gradiente su monitor o riserve, contesto precedente esclusivamente da barre già chiuse. Nessun test indipendente.

M1 Bid da tick con variazione Bid, confronto OHLC nativo entro mezzo tick e verifica delle aggregazioni rispetto a M5. Nessuna interpolazione. Contesto minimo 12 M5 continue, warmup esteso per correlazione, 13 chiusure per timeframe altrimenti maschera neutra. Paniere fisso originario a denominatore costante, contributo assente nullo. Parità caratteristiche a input identici atol 1e-5 e rtol 1e-5. Indicatori binari 0/1, continue standardizzate sul solo fit valido con clipping 8, missing neutro. Esiti confermati dopo barra aggiuntiva, purga ai confini. Fit ordinato multioutput AdamW 0,001, batch 2048, clip 1, pesi perdita come EXP-045 (1,1,0,5 per classe, netto, escursioni). Monitor loss media, progresso minimo 0,001, pazienza 10, massimo 100 epoche, ritorno al migliore prima del flusso giornaliero. Salvataggio e ripristino obbligatori. Confronto appaiato anche con disponibilità originaria mascherando i dati recuperati, solo diagnostica. Prospettico candidato in osservazione distinta, riletture classificate replay.

Calibrazione, selezione, sessioni, capitale, stop, esposizione, motore tick, stress e gate invariati EXP-045, nessun overnight non verificato. Benchmark e liquidità già misurati sullo stesso periodo. Nessuna promozione senza verifica indipendente. Rendicontare dati mancanti, revoche e cause non identificabili, sei percorsi incerti senza revisione retroattiva. Solo sorgenti e aggregati pubblici. STOP TRL-041.

### TRL-041 / EXP-046 — collaudo, 31 dicembre 2026

**Perimetro.** Protocollo 7064b90 sopra bd94251, main pulito all'avvio. EXP-043 resta il processo attivo. EXP-045 D resta il riferimento economico A. L'archivio delle sue previsioni ha superato la verifica di identità delle caratteristiche originali, dei nomi, dei tempi e delle decisioni valide. Dati di sviluppo riutilizzati, nessuna validazione indipendente. Nessun ordine. Tutte le cifre monetarie sono USD simulati.

**Acquisizione.** MaxBars 100.000 confermato da terminale e configurazione. Il percorso originario richiedeva da gennaio, ripiegava sulla coda e source() non superava la cache. Sui 46, in 3.840 finestre prima della coda utile, copy_rates_range ha restituito complessivamente 3.840 righe, zero dentro gli intervalli. Nessuna prova che la profondità server coincida con quella locale. Frammento [Charts] MaxBars=1000000 predisposto solo per MT5-TRL, non applicato. Dai 799.537.726 tick interrogati, 10.589.715 M1 aggiunte filtrando aggiornamenti Bid, ordine, prezzi e aggregati OHLC M5. Sovrapposizione nativa 124.602, corrispondenze OHLC 124.584, volume tick 124.581, spread 110.782. Solo OHLC M1 entrano nei segnali. Nessun costo da spread ricostruito. Nessuna interpolazione. L'M1 esatto sull'ultimo minuto di ogni M5 grezza copre 137.454/269.824 a gennaio e 156.512/158.761 a settembre parziale. Copertura incompleta soprattutto nel primo trimestre.

**Rappresentazione.** Un solo percorso per i 106 ingressi e i 9 valori di regime. Denominatore del paniere fisso a 46. Dodici M5 consecutive per la decisione, rendimento a 12 periodi da 13 chiusure, correlazione a 36 rendimenti, liquidità a 48, volatilità relativa su 96 valori di range mobile a 12. Coda nominale M5 di 150 intervalli per il contesto, finestre parziali all'inizio. Nessun gradiente sulle barre di solo contesto. MN1 chiude al primo del mese seguente. Il vecchio recent escludeva la durata zero e START tagliava il contesto. Lo schema precedente resta per il processo in esercizio. Il candidato usa tempi nominali server, riscontro orologio +2/+3, barre chiuse, sessioni e controllo intraday EXP-045. Festività, DST storica e variazioni contrattuali non certificate puntualmente. Nessuna simulazione overnight. Verificate 148 sequenze a prefisso troncato sulle 106 colonne entro le tolleranze registrate. La parità sul medesimo input non certifica identità fra feed di date diverse.

**Normalizzazione e disponibilità.** Percentuali prima → dopo su 1.142.666 decisioni fit, 457.286 replay e 1.485 osservazioni appaiate al checkpoint 569. Nel fit la colonna iniziale ricostruisce la disponibilità dell'archivio EXP-045 sul periodo comune. Lo 0,92% riportato per lo scaler originale usa un campione diverso. I valori dopo sul flusso MT5 sono riletture diagnostiche. Una maschera richiede ora storia sufficiente, M1 anche la chiusura esatta. La copertura può quindi diminuire.

|TF|Fit %|Replay %|MT5 %|
|---|---:|---:|---:|
|MN1|76,98 → 90,67|100 → 96,96|0 → 98,72|
|W1|95,10 → 95,91|99,73 → 98,47|0 → 100|
|D1|86,88 → 86,90|86,97 → 86,65|2,90 → 100|
|H8|96,18 → 96,19|96,19 → 96,19|87,88 → 100|
|H4|98,42 → 98,42|98,28 → 98,28|100 → 100|
|H1, M30, M15|100 → 100|100 → 100|100 → 100|
|M5|100 → 99,996|100 → 100|100 → 100|
|M1|0 → 62,51|1,22 → 98,59|99,66 → 98,25|

Differenza media assoluta tra medie delle 106 colonne replay/MT5 da 0,5820 a 0,1858 nelle rispettive coordinate. Per la maschera M1 da +7,970 a −0,0034, ora in unità binarie. Clipping invariato a 8, saturazione replay da 0,231% a 0,068%, MT5 da 2,896% a 0,067%. Restano differenze di mercato e di copertura. I dati tick hanno una misura separata di sovrapposizione e percorso, senza maschera neurale dedicata.

**Revisioni ed esecuzioni.** Prime 399 anomalie dal registro append-only rilette al checkpoint 557. Solo input 229, solo esito 108, entrambi 7, non più riproducibili 55. Tra i 236 input divergenti, 198 volumi e 38 spread, nessuna differenza rilevata nei rendimenti e nella chiusura verificati. Nessun errore di classe economica rilevato. Una revisione prima della stabilità. 291 revoche dopo la ripartenza, associazione temporale insufficiente per attribuire causalità. Impronte dei target prive dei singoli valori originari, impossibile ripartire con certezza per ritardo, correzione broker o barra incompleta. Le conte per timeframe di barre revisionate restano sconosciute. La candidata sigilla gli input effettivi dell'intera sequenza, incluso il paniere trasformato e il regime, riesamina le dipendenze e richiede due letture distinte di almeno 60 secondi per consolidare l'esito. Non apprende dalle riletture. Rebuild e revoche del laboratorio precedente restano separati, senza migrazione retroattiva.

Riletti i sei casi LONG EXP-045, due XTIUSD e quattro XBRUSD. Stessi hash giornalieri, nessun tick dentro i sei vuoti di 61,448–93,009 secondi. Penalità complessiva −59,75, nessuna rettifica. Le 23 operazioni ricostruibili valgono −10,95. Identificativi, ingresso, quantità, stop, intervalli e costi restano privati.

**Training.** Stessa Economic con GRU 32, inizializzazione nuova, 2.586.842 righe, 2.516.530 decisioni prima del limite esclusivo. Fit 6.840.773 coppie decisione-orizzonte per epoca, monitor 1.842.648, progressione 6.659.118. 48 epoche, minimo monitor 5,0420 alla 38ª da 9,2423, loss fit 4,7007 alla 38ª da 8,7068. Alla 48ª fit 4,6039 e monitor 5,0768 indicano sovradattamento. Norma media per epoca prima del clipping tra 0,793 e 2,716. AdamW 27.465 passi eseguiti inclusi i 5.540 scartati, 21.925 conservati di cui 873 progressivi. RTX 4070 SUPER, 40% totale osservato durante il fit, picco allocato dal processo 1,69 GiB. Circa 205 s per le epoche, 304 s incluse preparazione e progressione fino al ripristino. Inferenza identica prima e dopo ricarica. Monitor finale 4,9325 ma sui primi 1.024 esempi fit il Brier 60m peggiora 0,300 → 0,340 e MAE 2,61 → 2,78. Possibile dimenticanza locale. Nessuna selezione sui rendimenti.

|Minuti|Fit|Maturi confronto|Bilanciata A → B|Brier A → B|MAE A → B|
|---:|---:|---:|---:|---:|---:|
|15|1133927|454411|0,5430 → 0,5353|0,3159 → 0,3179|2,788 → 2,993|
|30|1125398|451716|0,5541 → 0,5513|0,3476 → 0,3484|3,119 → 3,304|
|60|1108695|446519|0,5598 → 0,5588|0,3828 → 0,3810|3,657 → 3,795|
|120|1076035|436589|0,5603 → 0,5596|0,4141 → 0,4148|4,401 → 4,587|
|240|1012152|417519|0,5552 → 0,5558|0,4522 → 0,4522|5,633 → 5,896|
|480|890510|381582|0,5473 → 0,5434|0,4972 → 0,4901|7,753 → 8,117|
|1440|494056|264459|0,5125 → 0,5305|0,5673 → 0,5258|12,809 → 13,246|

**Classificazione 60m.** Ordine SHORT, FLAT, LONG. Righe reali, colonne previste. MAE sui due ritorni netti in unità di volatilità. ECE sulla fiducia massima in dieci intervalli.

- Storico A [[34294,21774,43337],[11670,220697,15073],[34802,20771,44101]], B [[31262,22271,45872],[10170,221741,15529],[31282,21961,46431]]. ECE 0,0247 → 0,0101. Precisione SHORT 42,46% → 42,99%, richiamo 34,50% → 31,45%. F1 SHORT 0,381 → 0,363. Ipotesi congiunta respinta.
- Coppie MT5 registrate da EXP-043 adattiva [[0,34,254],[0,440,473],[0,67,217]], replay B [[146,108,34],[82,793,38],[129,94,61]]. Brier 0,7200 → 0,4030, MAE 6,679 → 3,820, bilanciata 0,4153 → 0,5301, ECE 0,2975 → 0,0376. SHORT corretti 146 su 357, LONG corretti 61 su 133. Senza M1 344 SHORT, senza MN1/W1/D1 422. Sul sottoinsieme precedente di 1.442 coppie il candidato produce 356 SHORT con M1, 344 senza. Le osservazioni candidate già note sono replay, il controllo operativo a due orizzonti non è EXP-045 D.

**Economia di sviluppo sui 46.** 10.000 USD simulati, 0,10% per posizione e 0,50% aggregato, massimo cinque, stessi criteri e stress EXP-045. Il confronto mascherato limita la disponibilità all'inferenza, inclusa la conferma M1, senza riaddestrare. Non isola causalmente il solo effetto dello scaler.

|Caso|Segnali|Trade|Netto|Costi|PF|DD %|Media|
|---|---:|---:|---:|---:|---:|---:|---:|
|A|176|29|−70,71|26,26|0,474|0,802|−2,44|
|A stress|176|29|−81,04|39,93|0,426|0,875|−2,79|
|B|39|24|−26,42|8,58|0,616|0,430|−1,10|
|B stress|39|24|−30,91|13,44|0,568|0,457|−1,29|
|B mascherata|1|1|+4,88|0,40|n.d.|0,016|+4,88|

A 28 LONG e 1 SHORT. B solo LONG a 15m, XRPUSD 17 per −38,62, US30 3 per −7,31, XAUUSD 3 per +21,12, USTEC 1 per −1,62. Nessun altro ingresso. Tre giorni attivi, due superamenti del rischio, un percorso incerto US30. Escludendo i percorsi incerti B perde 16,46 contro 10,95 di A su 23 operazioni ciascuna, composizioni diverse. Il miglioramento totale dipende dalle penalità. B mascherata ha solo USTEC a 30m, +4,68 sotto stress. Nessun superamento dei criteri statistici.

**Estensione separata.** Catalogo 7.682, 46 originali e 62 su 67 ulteriori strumenti con almeno una decisione valida, 108 complessivi. UKCocoa_H7, UKCocoa_K7, XAUCNH e XAUHKD senza M5 utile, GAUCNH senza percorso di margine. Sulle 62 serie 2.862.265 barre M5, 2.781.096 decisioni prima del limite e 2.979.245 coppie mature nel confronto. Primo passaggio privo di M1 conservato come diagnostica. Recuperate 10.974.868 M1 aggiuntive fra native e ricostruite, verifica OHLC 135.923/135.964. CA60 verificato sulla prima settimana comune dopo sovrapposizione iniziale vuota. M1 485.751/488.997 nel confronto. Quotazioni di conversione di contesto da barre M5 chiuse sincronizzate con Ask stimato dallo spread di barra, tassi di margine contrattuali assunti costanti, conversione di esecuzione prevista su tick Bid/Ask osservabili entro 60 s. Pesi giornalieri precedenti alle decisioni. Brier 60m 0,5591 senza M1 e 0,5565 dopo. Zero segnali ammessi in entrambi i casi. Nessun riscontro di esecuzione cross a mercato storico, nessuna prova di redditività.

**Riproducibilità e stato.** In trl041, con gli archivi locali verificati, cross_history, warmup, recover sui due gruppi, uncertain e revisions, fit una sola volta, comparison sui due gruppi, observe, report e month_report. lab.py --observe046 esegue una rilevazione in sola osservazione. Archivio privato 046 con quality.csv, symbols.csv, periods.csv, attribution.csv, distribuzioni before/after, paired-live, matrici e metriche per classe nei file scores, traiettoria in fit.json. Solo aggregati nel registro. 131 test superati. EXP-043 dal checkpoint 516 al 606, 36.362 passi AdamW, 12.908 previsioni, 8.992 consolidate, 424 revocate. Due emissioni candidate per 44 e 45 strumenti su sette orizzonti, 623 esiti pendenti all'ultima rilettura candidata. Nessuna promozione. Algo Trading disattivato, zero posizioni e ordini al controllo. Stato tecnico completato con limiti documentati, ipotesi economica respinta, robustezza fuori campione non verificata. STOP TRL-041.

### TRL-042 / EXP-047 — protocollo, Codex, 31 dicembre 2026

IN TEST. Base 9071f49 pulita e allineata. A EXP-043 osservato al checkpoint 701, B EXP-046 epoca 38 passo 21925. Ipotesi che l'aggiornamento progressivo riduca Brier e MAE rispetto ai riferimenti congelati senza deteriorare la memoria. Un solo ciclo, nessuna promozione. A invariato con richiamo e limiti originari. Per A conservare anche uno snapshot di inizio mandato, confronto con questo solo dopo lo snapshot. B riparte dalla candidata originale con AdamW e loss EXP-046. Ogni blocco di nuove etichette consolidate riceve richiamo deterministico pari al 10% arrotondato per difetto, da gennaio–aprile 2026. Verifica disgiunta maggio, stratificata per simbolo, periodo, regime, classe e orizzonte. Controllo a ogni passo. Sospensione del solo B e ritorno all'ultimo stato accettato se Brier o MAE aggregato supera del 25% il congelato o emergono valori non finiti. Conservare il rifiuto. Nessuna modifica delle soglie a posteriori.

108 contratti previa verifica, 46 comuni potenziali. Sette orizzonti B, confronto diretto solo 15/60, stessa chiave, etichetta e costo. Due letture coerenti a distanza di almeno 60 secondi dopo conferma M5. Conservare emissioni originali, diagnosticare prima del gradiente e revocare le revisioni. Confronti descrittivi 24h, 7g, 30g e cumulativo con numero di istanti distinti. Nessun verdetto su finestre brevi o dipendenti. Riserva 2028 e periodi finali intatti. Diagnostica storica luglio–15 settembre 2026 su previsioni datate, luglio solo predittivo e calibrazione, agosto–15 settembre economia EXP-045/046 con regole, rischio, capitale, stress e criteri immutati. MAE, quantili, bias, contributi, filtri primari e concomitanti. Controlli di cambio senza generare trade. Successo tecnico se impronte, sequenza temporale, aggiornamenti distinti, ripresa e monitoraggio verificabili. Evidenze pendenti separate. STOP dopo TRL-042 con laboratorio attivo.

#### Diagnostica storica EXP-047

Replay di sviluppo sui 46 originali. 045 D e 046 B sono le due serie storiche a sette orizzonti, distinte dal confronto in diretta con EXP-043. Piani e registri delle operazioni riprodotti identici nei due scenari di costo. Nessuna nuova ottimizzazione. Luglio estende la diagnostica predittiva e alimenta la calibrazione causale a 30 giorni. Economia solo dal primo agosto al limite del 15 settembre, 46 giorni. Nessuna estensione economica indipendente dimostrata.

Primo motivo esclusivo per lato (L LONG, S SHORT). Rit = rollover, N = numerosita, D = discordanza, Inf = limite inferiore, Loc = vantaggio locale, Net = rendimento previsto, Sess = chiusura, OK = ammessi prima del confronto, Corr = correlazione, Min = volume minimo, Occ = posizione aperta. Instabilita come primo motivo, parita finite, esclusioni per graduatoria, rischio e margine tutte zero. OK si ripartisce nelle ultime quattro colonne.

|EXP|min|Lato|Grezzi|Rit|N|D|Inf|Loc|Net|M1|Sess|OK|Corr|Min|Occ|Trade|
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|045|15|L|75450|435|70|14116|60829|0|0|0|0|0|0|0|0|0|
|045|15|S|55575|449|0|19767|35331|17|10|0|0|1|0|0|0|1|
|045|30|L|89623|991|85|17451|71096|0|0|0|0|0|0|0|0|0|
|045|30|S|68639|1493|0|36757|30389|0|0|0|0|0|0|0|0|0|
|045|60|L|104547|2909|351|23016|77772|236|85|1|2|175|56|17|74|28|
|045|60|S|82939|4205|1|68958|9775|0|0|0|0|0|0|0|0|0|
|045|120|L|115482|6682|294|20218|88288|0|0|0|0|0|0|0|0|0|
|045|120|S|95974|9736|0|73755|12483|0|0|0|0|0|0|0|0|0|
|045|240|L|122203|15087|664|44210|62242|0|0|0|0|0|0|0|0|0|
|045|240|S|114551|22692|29|83203|8627|0|0|0|0|0|0|0|0|0|
|045|480|L|132114|39948|1251|27824|63091|0|0|0|0|0|0|0|0|0|
|045|480|S|138995|55669|1|52545|30780|0|0|0|0|0|0|0|0|0|
|045|1440|L|173087|0|173087|0|0|0|0|0|0|0|0|0|0|0|
|045|1440|S|160389|0|160389|0|0|0|0|0|0|0|0|0|0|0|
|046|15|L|81980|317|0|14335|66606|554|76|53|0|39|0|3|12|24|
|046|15|S|44244|531|0|27273|16440|0|0|0|0|0|0|0|0|0|
|046|30|L|91242|648|30|11415|79149|0|0|0|0|0|0|0|0|0|
|046|30|S|64496|2019|12|32813|29652|0|0|0|0|0|0|0|0|0|
|046|60|L|108711|1395|66|30421|76829|0|0|0|0|0|0|0|0|0|
|046|60|S|75895|5834|4|62014|8043|0|0|0|0|0|0|0|0|0|
|046|120|L|123288|3251|124|29843|90070|0|0|0|0|0|0|0|0|0|
|046|120|S|88470|12952|18|72753|2747|0|0|0|0|0|0|0|0|0|
|046|240|L|112339|8342|0|39953|64044|0|0|0|0|0|0|0|0|0|
|046|240|S|125821|27670|6|80382|17763|0|0|0|0|0|0|0|0|0|
|046|480|L|114806|33982|15|24095|56714|0|0|0|0|0|0|0|0|0|
|046|480|S|153136|59389|23|75024|18700|0|0|0|0|0|0|0|0|0|
|046|1440|L|157338|0|157338|0|0|0|0|0|0|0|0|0|0|0|
|046|1440|S|170555|0|170555|0|0|0|0|0|0|0|0|0|0|0|

Filtri concomitanti separati nei report locali filters045/046. Esempio B LONG 15m, instabilita su 80168, M1 contrario su 39538, ma primo motivo M1 solo 53. Su 722617 SHORT B si fermano tutti entro il limite inferiore. Le 39 ammissioni LONG a 15m sono le sole sopravvissute. I 175 LONG 60m e lo SHORT 15m di 045 erano analogamente gli unici ammessi. Nessuna competizione effettiva fra durate. Il punteggio usa il minore fra stima e vantaggio calibrato diviso per rischio piu RMSE, penalizzato per liquidita e spread. Unita comuni di volatilita M5, scale di errore e frequenze differenti. Il vincolo intraday rende 1440m strutturalmente non calibrabile, conteggiato come campione assente. Gli altri scarti non dimostrano impossibilita di profitto.

MAE su entrambe le uscite nette normalizzate. Luglio poi controllo, percentili e bias previsione meno obiettivo sul controllo. Coda = quota di errore dal p99.

|EXP|min|n|Luglio|MAE|p50|p90|p95|p99|max|bias L|bias S|Coda|Brier|
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|045|15|454411|2.7760|2.7875|0.8026|2.3701|3.5839|51.5129|1293.3567|1.6444|1.6341|0.5190|0.3159|
|045|30|451716|3.1196|3.1193|1.0691|3.2844|4.8791|51.8180|1293.8324|1.6208|1.6156|0.4558|0.3476|
|045|60|446519|3.7428|3.6574|1.4814|4.6394|6.8157|54.4250|1296.4314|1.6477|1.6470|0.3845|0.3828|
|045|120|436589|4.5489|4.4014|2.0494|6.6102|9.7013|54.0160|1296.2969|1.5585|1.6363|0.3103|0.4141|
|045|240|417519|5.7541|5.6333|2.8748|9.8476|14.5108|55.6932|1291.6553|1.4529|1.7330|0.2397|0.4522|
|045|480|381582|7.8617|7.7530|4.2766|15.0074|22.1698|63.7713|975.3970|1.2689|2.0169|0.1783|0.4972|
|045|1440|264459|12.9462|12.8093|7.3993|26.1029|38.5090|105.3935|975.1889|0.5483|3.5163|0.1351|0.5673|
|046|15|454411|3.0473|2.9927|0.8455|2.2994|3.3100|63.0945|1303.3235|1.9933|1.9747|0.5219|0.3179|
|046|30|451716|3.3717|3.3043|1.0763|3.1836|4.6235|62.3577|1303.1603|1.9460|1.9410|0.4632|0.3484|
|046|60|446519|3.9207|3.7945|1.4451|4.5017|6.6476|62.8772|1303.8812|1.9175|1.9221|0.3944|0.3810|
|046|120|436589|4.7845|4.5871|2.0195|6.5231|9.7870|64.4246|1304.2478|1.8981|1.9787|0.3217|0.4148|
|046|240|417519|6.0892|5.8958|2.8541|9.9496|15.1670|68.6183|1305.6118|1.8100|2.2367|0.2515|0.4522|
|046|480|381582|8.3456|8.1167|4.2921|15.5105|23.0329|77.0654|990.6403|1.7172|2.6964|0.1887|0.4901|
|046|1440|264459|13.7823|13.2456|7.3772|26.7667|40.5406|114.9692|992.2324|1.2701|4.3968|0.1408|0.5258|

**Diagnosi.** Le 1.966.865 etichette di luglio portano il confronto a 4.819.660 per modello. La perdita invariata somma entropia incrociata, Smooth L1 sulle due uscite nette e metà Smooth L1 sulle escursioni. Il gradiente della regressione si satura sugli estremi. I costi entrano con lo stesso segno nei due target, il movimento con segno opposto. Il rapporto costo/volatilità sulle barre M5 di controllo ha mediana 103,81 e p99 394,67 per KSMUSD, 51,84 e 324 per POLUSD. Insieme spiegano aritmeticamente 0,17856 dei 0,20525 punti di peggioramento a 15m e 0,14401 a 60m su 0,13708 totali. Forte sottostima del costo relativo nelle code, bias positivo su entrambi i lati. Il Brier migliora in alcune durate e peggiora in altre. Nessuna prova causale di scambio sistematico fra classificazione e regressione. La verifica del codice conferma indici direzionali speculari, escursione bassa per rischio LONG e alta per SHORT, prezzi di entrata e stop sul lato eseguibile, slippage avverso, conversione secondo il segno. Nessun errore di segno dimostrato.

**Economia simulata.** EXP-045 −70,71 USD (PF 0,474), stress −81,04. EXP-046 −26,42 (PF 0,616), stress −30,91. Togliendo i percorsi incerti (6 e 1) i netti sono −10,95 e −16,46, campioni diversi. Nessuna redditività dimostrata.

**Dati e contabilità.** MaxBars effettivo 100000. Nessuna interruzione per applicare il milione. Ultima finestra vuota prima del training ricontrollata su 22 serie senza recuperi, copertura M1 714250/1142666 (62,51%). Controlli su tick storici per 62/62 strumenti aggiuntivi, un istante valido per ciascuno, 66 tratte dirette e 58 inverse fra profitto e margine, più prova triangolare EURGBP e GBPUSD. Quantità minima, valore di un tick nei due versi, spread e margine positivo, conversioni entro 60 secondi. Commissioni di modello 3,50 USD per lato e lotto Forex/metalli, zero altrove, rapporti di margine assunti costanti. Nessuna certificazione delle tariffe storiche o della disponibilità continua. Nessuna operazione aggiunta.

**Memoria.** Due insiemi disgiunti da 8192 coppie su 45 strumenti con dati, regime comprensivo di volatilità relativa. Controllo maggio Brier/MAE dall'epoca 38 prima della progressione 0,71382/3,89114 alla candidata 0,72517/3,88758. L'aumento di Brier non si accompagna a un aumento di MAE. Il controllo misura ritenzione su sviluppo già noto. Non conferma un collasso generale dai primi 1024 esempi. A conserva il controllo originario su 12 casi, molto meno rappresentativo.

#### Collaudo continuo del 31 dicembre 2026, ore nominali server 14:46

A dal checkpoint 701 al 759, AdamW 36371 → 36375, previsioni 14396 → 15396, consolidate e apprese 10718 → 11457 (6567 a 15m e 4890 a 60m, inclusi esempi solo di escursione), 2126 pendenti, 1389 invalide, 424 revoche. Snapshot immutabile A 705 alle 14:28:54. B da candidate.pt EXP-046 a checkpoint 19, AdamW 21925 → 21928, 2618 previsioni, 222 apprese, 2396 pendenti. Recuperate le 623 originali con verifica delle impronte, contesto e inferenza, 89 a 15m, 89 a 30m e 44 a 60m consolidate, 401 in attesa incluse tutte a 120/240/480/1440, nessuna invalidata, revocata o non verificabile. Richiamo 8+9+4. Brier/MAE memoria 0,73072/3,83782 entro limite. Arresto controllato del solo B al checkpoint 14, passo 21927 con 178 apprese e 1775 pendenti, ripresa identica in nuovo processo e successivo aggiornamento. A mai arrestato.

A su 124 strumenti attivi nel proprio catalogo, B su 95/108 (45 originali e 50 ulteriori), 13 con dati insufficienti nell'ultima emissione. Primo ciclo a freddo oltre finestra, nessun recupero retrodatato. Due lettori sul terminale comune, finestre e universi diversi. Le nuove emissioni B sigillano gli ingressi, ricontrollo M5 su prefisso e percorso, revisione periodica fino a 72 ore dall'emissione. Nessuna garanzia sulle revisioni più tardive o sull'autonomia di lungo periodo. Il costo di rilettura cresce con la storia.

446 chiavi comuni, 782 solo A nell'universo originario dal primo sigillo B, 2172 solo B inclusi gli altri orizzonti. Nelle finestre ancora parziali 24h/7g/30g e cumulativa i dati disponibili coincidono. Su 89 coppie a 15m da due istanti, Brier A/B 0,5392/0,3618, MAE 2,3488/1,6892, bilanciata 0,3262/0,5544, ECE 0,2086/0,0740. Su 44 coppie a 60m da un istante 0,5310/0,4460, 3,3161/2,5966, 0,3030/0,5455, 0,2251/0,1577. Solo B a 30m n=89 Brier 0,3882 MAE 2,1131. Matrici, precision, recall, F1, categorie e strumenti in scores.json locale. Tutti gli esiti B fin qui appresi derivano da emissioni della candidata congelata, quindi nessuna misura del vantaggio degli aggiornamenti. A contro lo snapshot solo dalle emissioni successive. Osservazioni dipendenti, nessun vincitore.

131 test superati. Osservatore 4.10 compilato senza errori o avvisi e verificato sul grafico demo con Algo disabilitato. Avvio dal workspace con ambiente virtuale attivo tramite python -B -u lab.py, arresto comune con python -B lab.py --stop. Stati privati separati richiesti. Implementazione e ripresa B verificate, apprendimento attivo, memoria sotto osservazione. Miglioramento predittivo e vantaggio economico non dimostrati, nessuna validazione indipendente o promozione al paper trading. STOP TRL-042.

## TRL-043 — Ordine operativo P0 — EXP-048

**1 gennaio 2027 · APPROVATO · CONCLUSO CON LIMITI · VEDI RAPPORTO EXP-048**

**Verifica dell'apprendimento progressivo, correzione della maturazione multiorizzonte, diagnosi dei costi estremi e monitoraggio economico continuativo della GRU.**

GO ESECUTIVO IMMEDIATO per Codex locale. Questo commit registra l'ordine. Le prove e gli esiti di EXP-048 saranno registrati a seguito dell'esecuzione.

Repository `bobbonauta/trading-research-lab`, branch `main`, base tecnica `22aa0d3ca30848c8a2726ea528ee47581fbcbdad`. Ambiente previsto `E:\EA Tester`, terminale dedicato MT5-TRL, ICMarketsEU-Demo in sola lettura, RTX 4070 SUPER 12 GB, Ryzen 7 5700X3D, 64 GB RAM.

Leggere integralmente le direttive permanenti, EXPERIMENTS.md e il codice pertinente. Verificare HEAD, modifiche locali, processi, checkpoint, dati, eventuali ordini aperti e avanzamenti successivi. Preservare il lavoro locale. Riutilizzare lab.py, trl038.py, trl040.py, trl041.py, trl042.py, le funzioni esistenti di acquisizione e valutazione, backtest.py, TRL_Observer.mq5, archivi e registro canonico.

**Obiettivo.** Misurare se gli aggiornamenti dei pesi di A e B migliorano le previsioni successive e se il vantaggio si traduce in risultati economici simulati netti. Correggere gli impedimenti tecnici dimostrati e integrare il monitoraggio continuo nel laboratorio esistente. Preservare separatamente i due modelli, gli ottimizzatori, i riferimenti congelati e le prove precedenti. Nessuna strategia alternativa, nuova rete, ripartenza da zero, modifica arbitraria dei filtri, microtest o infrastruttura parallela.

### 1. Avanzamento dal precedente rapporto

Confrontare l'ultima rilevazione di TRL-042 con quella effettiva del 1 gennaio 2027 o, se successiva, del momento di esecuzione. Registrare data, ora server e fuso. Riconciliare la differenza tra checkpoint A 759 nel registro e 761 nel rapporto senza presumere che si tratti della stessa rilevazione.

| Modello | Checkpoint | AdamW | Previsioni | Appresi | Pendenti | Revocati |
|---|---:|---:|---:|---:|---:|---:|
| A, EXP-043 | 759/761 | 36.375 | 15.396 | 11.457 | 2.126 | 424 |
| B, EXP-046/047 | 19 | 21.928 | 2.618 | 222 | 2.396 | 0 |

Rilevare tempi effettivi di funzionamento, interruzioni, ripristini, stato e variazioni di tutti i contatori, inclusi invalidi e non verificabili, simboli analizzati o esclusi e motivi, sospensioni automatiche e consumo di risorse. Distinguere le chiusure festive e programmate dai malfunzionamenti. Non inventare avanzamenti nei periodi offline.

### 2. Effetto effettivo degli aggiornamenti

Separare le previsioni in base alla versione dei pesi al momento dell'emissione. Le prime 222 osservazioni apprese da B provengono da previsioni anteriori ai suoi aggiornamenti. Separarle dalla misura dell'effetto successivo. Sigillare le previsioni prima dell'esito. Misurare gli errori prima di usare ciascun esito consolidato per apprendere.

Confrontare A progressivo con A congelato, B progressivo con B congelato e A progressivo con B progressivo. Per ogni confronto usare eventi comuni con stesso simbolo, timestamp, orizzonte, etichetta, costi e contesto confrontabili. Riconciliare coppie ammesse, escluse ed esclusive. Confronto diretto A/B solo a 15 e 60 minuti. Valutazione individuale di B a 15, 30, 60, 120, 240, 480 e 1.440 minuti.

Rendicontare Brier, MAE, accuratezza bilanciata, precisione, richiamo, F1, matrice di confusione, errore di calibrazione, distribuzione LONG/SHORT/FLAT, differenze assolute e percentuali quando definite. Separare per versione, periodo, strumento, categoria e orizzonte. Mostrare 24 ore, 7 giorni, 30 giorni e cumulativo con copertura effettiva, numero di emissioni temporali distinte e dipendenze fra strumenti e finestre sovrapposte. Non assimilare il numero di etichette al numero di osservazioni indipendenti. Nessun vincitore su poche emissioni.

### 3. Maturazione multiorizzonte

Analizzare in `trl042.py` la funzione `inspect()`, in particolare `np.array_equal(span["time"], np.arange(u-3600,end,300))`. Misurare se la continuità assoluta impedisce la maturazione degli orizzonti superiori. Riutilizzare le correzioni di TRL-029 e successive. Distinguere sessioni chiuse, pause giornaliere, festività, weekend, guasti, assenza di quotazioni, dati incompleti e revisioni.

Per ciascuno dei sette orizzonti registrare emissioni, esiti teoricamente maturabili, maturati, appresi, pendenti, esclusi, cause e copertura. Stabilire prima dell'analisi la regola per le finestre che attraversano chiusure programmate, con calendario e limiti documentati. Mantenere la durata nominale, senza convertire 24 ore di calendario in 24 ore di mercato aperto. Non interpolare prezzi o usare quotazioni successive come se fossero disponibili alla scadenza. Se manca un esito verificabile, mantenerlo distinto dai target validi. Conservare controlli di consolidamento e revoca. Consentire il contributo predittivo delle 24 ore quando verificabile. Nessuna esecuzione overnight priva di costi documentati.

### 4. Costi estremi di KSMUSD e POLUSD

In EXP-047 il rapporto costo/volatilità ha mediana 103,81 e p99 394,67 per KSMUSD, mediana 51,84 e p99 324,00 per POLUSD. I due simboli spiegano aritmeticamente circa l'87% del peggioramento del MAE a 15 minuti. Verificare la causa sui dati del broker.

Controllare digits, point, tick size e value, dimensione del contratto, valuta di profitto, spread, commissioni, slippage, volatilità di normalizzazione, barre a escursione nulla o prossima allo zero, quotazioni obsolete e discontinuità. Verificare espressamente la conversione dello spread espresso in punti tramite il valore del punto, senza presupporre che point e tick size coincidano. Riconciliare le unità in caratteristiche, etichette, calibrazione e simulatore.

Estendere il controllo a tutti gli strumenti. Ordinare i contributi al rapporto costi/volatilità e all'errore di regressione. Misurare separatamente il contributo alla loss e ai gradienti. Preservare i costi reali anche se estremi. Nessuna esclusione preventiva di KSMUSD o POLUSD, nessuna modifica della loss per nascondere gli errori.

### 5. Calibrazione economica e SHORT

Riconciliare le 722.617 previsioni SHORT storiche escluse. Primi motivi registrati: 350.259 discordanza, 170.618 campione insufficiente, 108.395 limite intraday, 93.345 limite statistico inferiore.

Verificare costruzione delle fasce, frequenza delle classi, numerosità effettiva, giornate, distribuzione dei risultati netti, limiti inferiori, peso delle categorie, volatilità, simmetria LONG/SHORT e coerenza tra probabilità e rendimento. Quantificare se gli strumenti estremi influenzino le stime aggregate applicate ad altri mercati. Separare assenza di vantaggio, insufficienza statistica, aggregazione, rappresentazione dei costi ed errori di implementazione. Non forzare SHORT né abbassare le soglie. Documentare le eventuali modifiche metodologiche per decisione successiva. Correggere ora esclusivamente errori tecnici dimostrati.

### 6. Monitoraggio economico continuativo interno

Integrare nel simulatore esistente la valutazione progressiva delle previsioni realmente emesse. Nessun ordine a MT5. Registrare timestamp, versione, simbolo, direzione, probabilità, movimento, orizzonte, vantaggio e costi attesi, decisione e motivo, prezzo osservabile dopo il segnale, movimento successivo, escursioni favorevoli e avverse, risultato teorico e, quando verificabile, esecuzione simulata.

Distinguere tutte le previsioni, segnali ammessi, operazioni simulabili e operazioni chiuse. Le opportunità non eseguite rimangono diagnostiche. Non sommare rendimenti teorici sovrapposti come P&L di portafoglio. Usare solo politiche esistenti compatibili con ciascun modello. Se manca una politica economica completa, dichiarare la limitazione senza inventarne una. Separare qualsiasi ricostruzione retrospettiva dal monitoraggio avviato con questo ordine.

Per ciascun confronto indipendente mantenere 10.000 USD simulati, rischio pianificato 0,10% per posizione, 0,50% aggregato, massimo cinque posizioni e una per simbolo. Conservare regole di stop, uscita, correlazione, spread, slippage, commissioni, stress, vincoli e gestione delle incertezze. Nessun overnight senza condizioni documentate. Regole congelate e versione dei pesi identificata a ogni decisione. Preservare posizioni simulate e contabilità fra ripristini senza duplicazioni. Classificare gli esiti come simulazione interna prospettica, senza equipararli a paper trading operativo o a rendimenti reali.

### 7. Conservazione delle conoscenze

Preservare richiamo storico e controlli di memoria. Verificare la rappresentatività del controllo A rispetto a B. Rendere comparabile la diagnostica senza alterare i checkpoint, le regole di protezione o i campioni di riferimento originari. Tenere disgiunti gli esempi di richiamo e quelli di verifica. Monitorare Brier, MAE, classi e orizzonti separatamente.

Avvisi informativi sul deterioramento relativo rispetto al riferimento congelato: sotto 5% normale, da 5% a meno di 10% attenzione, da 10% a meno di 15% anomalia, da 15% a 25% critico, oltre 25% applicare le protezioni esistenti di ciascun modello con le rispettive condizioni. Non uniformare automaticamente le regole di sospensione dei due modelli.

### 8. Continuità e risorse

Misurare RAM, VRAM, CPU, archivi, checkpoint, numero di file riletti, durata di acquisizione, maturazione e confronto, latenza rispetto alla chiusura M5. Esaminare in particolare le riletture integrali a ogni ciclo. Riutilizzare risultati consolidati e processare incrementalmente le informazioni nuove o soggette a revisione. Mantenere ricostruibili metriche e aggiornamenti in caso di revoca. Riconciliare il risultato incrementale nel collaudo integrato.

Quantificare spazio occupato, crescita giornaliera osservabile e autonomia del disco solo se le misure sono sufficienti. Verificare la compatibilità dei tempi con la frequenza M5. Vietati nuovi database, copie ridondanti, aumenti arbitrari del parallelismo ed eliminazione di tick, checkpoint, pesi o prove.

### 9. Storico M1

Verificare MaxBars effettivo sul solo terminale MT5-TRL. Controllare se il valore predisposto di 1.000.000 sia stato acquisito dopo eventuali precedenti riavvii. Se disponibile, recuperare per incrementi la storia M1 aggiuntiva senza duplicazioni. Nessuna interruzione arbitraria del laboratorio e nessuna modifica ad altri terminali. Documentare copertura prima/dopo, barre recuperate, strumenti, spazio e limiti residui.

### 10. Replay storico accelerato

Riutilizzare il replay esistente per misurare gli effetti delle sole correzioni tecniche pertinenti. Preservare gli esperimenti precedenti, le regole e la causalità dei checkpoint. Non applicare pesi futuri a date precedenti. Non ripetere indiscriminatamente il medesimo backtest. Il 2027 è assegnato allo sviluppo prospettico secondo il registro. Preservare la riserva dal 1 gennaio 2028 nominale server e ogni altra finestra finale riservata. Tenere distinti risultati storici precedenti, risultati dopo correzioni, diagnostica prospettica e simulazione economica prospettica.

### 11. Dashboard

Aggiornare la dashboard esistente per entrambi i modelli. Mostrare stato, versione, checkpoint, passi AdamW, previsioni, appresi, pendenti, revocati, strumenti, Brier, MAE, accuratezza bilanciata, LONG/SHORT/FLAT, memoria, ultima acquisizione, ultimo aggiornamento e anomalie. Nella sezione economica simulata mostrare segnali ammessi e respinti, posizioni simulate aperte e chiuse, lordo, costi, netto, PF, drawdown, expectancy e distribuzione per orizzonte. Mostrare esplicitamente indisponibilità e campioni insufficienti. Nessun valore fittizio.

### 12. Protocollo di esecuzione lineare

1. **Analisi reale.** Verificare codice, processi, dati, checkpoint e avanzamento. Prima di valutare i nuovi esiti preregistrare in questo registro, sotto EXP-048, ipotesi, versioni, finestre, metriche, regole decisionali, costi, benchmark, criteri di successo, esclusione, sospensione e arresto.
2. **Intervento completo.** Correggere le cause tecniche dimostrate, integrare monitoraggio predittivo ed economico e ottimizzare la continuità preservando entrambi i modelli.
3. **Unico collaudo funzionale integrato.** Acquisizione → consolidamento → previsioni → maturazione multiorizzonte → apprendimento → controllo memoria → valutazione economica simulata → dashboard → rapporto conclusivo. Riutilizzare la suite tecnica esistente.

Nessun microtest, sandbox isolata, branch esplorativo, script temporaneo ridondante o sotto-ordine. Risolvere gli impedimenti tecnici nel mandato. Proseguire oltre la diagnosi, la prima correzione e gli eventuali risultati negativi. A mercati chiusi completare ogni attività tecnica e storica possibile e lasciare il laboratorio in attesa automatica. Documentare le verifiche pendenti. Nessuna previsione retrodatata.

### 13. Autorizzazioni e divieti

Autorizzati per Codex locale: modifiche al solo Trading Research Lab, CPU e GPU locali, acquisizione gratuita dalla demo IC Markets in sola lettura, apprendimento progressivo continuativo dei due modelli, simulazione interna, correzione degli errori dimostrati, ottimizzazione delle risorse, interfaccia diagnostica, commit e push su main di codice e documentazione pubblicabili.

Vietati: modifiche a Bradipo, VPS o altri terminali, trading reale, ordini demo, attivazione Algo Trading, strategie alternative, modifiche opportunistiche delle soglie, servizi a pagamento, GPU remote, cancellazione di dati o prove, pubblicazione di dati proprietari, credenziali o checkpoint, sovrascrittura reciproca dei modelli, spegnimento, sospensione o riavvio del PC.

### 14. Rapporto unico e STOP

Consegnare avanzamento dal rapporto precedente, stato di A e B, versioni e aggiornamenti effettivi, differenze predittive successive agli aggiornamenti, maturazione per i sette orizzonti e chiusure programmate, diagnosi KSMUSD/POLUSD, esclusioni SHORT, calibrazione, memoria, monitoraggio economico simulato, replay pertinente, consumi, crescita degli archivi, spazio e autonomia stimabile, copertura M1, dashboard, limiti residui, commit iniziale e finale, file modificati e riferimenti alle prove riproducibili.

Pubblicare una sintesi aggregata nel registro canonico. Separare completamento tecnico, continuità, capacità predittiva, risultato economico e robustezza fuori campione. Nessuna promozione automatica al paper trading. Dichiarare PARZIALE o NON VERIFICATO ciò che non è dimostrato. Aggiornare EXPERIMENTS.md, eseguire commit e push su main e verificare la pubblicazione.

**STOP al termine di TRL-043. Non avviare TRL-044. Lasciare il PC acceso ed entrambi i modelli in apprendimento progressivo, rispettando le protezioni automatiche e le chiusure di mercato.**

### EXP-048 — preregistrazione Codex 1 gennaio 2027, base 64c9f5c

IN TEST. Ripresa dai checkpoint 1252 e 172 dopo arresto Windows documentato. Un ciclo. Ipotesi di riduzione di Brier e MAE su stessi eventi dopo variazione dei pesi contro 705 e candidate.pt, anche confronto diretto 15/60. Separare le emissioni precedenti, contare istanti, non inferire vantaggio da finestre brevi. Metriche e allarmi dei punti 2 e 7, finestre nominali server 24h/7g/30g/tutto dal primo sigillo B, sola ricerca fino al 2028 escluso. Revisione dei casi non verificabili senza cambiare emissioni. Prefisso M5 continuo sigillato, prezzo finale obbligatorio esattamente nella barra che chiude alla scadenza nominale, tollerare solo barre interne interamente fuori dal calendario settimanale della demo. Festività senza calendario certo, lacune in sessione, estremi mancanti e revisioni non sono target. Due letture a distanza di almeno 60s e conferma M5. Nessuna interpolazione.

Diagnosi di sviluppo luglio–15 settembre 2026 sulle uscite storiche originali. Contributi costo, residui, loss e gradiente rispetto alle uscite. Sensibilità descrittiva delle fasce ai due estremi senza cambiare universo operativo. Simulazione interna solo da nuove emissioni EXP-048, politiche compatibili EXP-044/046, calibrazione B mobile 30 giorni solo su consolidati precedenti al giorno, limiti e stress dei punti 5–6, nessun overnight. Primo tick successivo alla disponibilità della decisione entro i vincoli del motore. Contabilizzazione differita su percorsi osservabili, nessuna somma dei target teorici. Giudizio economico sospeso senza operazioni e robustezza indipendente. Successo tecnico se ripresa, riconciliazione, consolidamento, protezioni, monitor e prove di esecuzione disponibili coincidono. In caso contrario indicare i limiti. STOP dopo TRL-043, processi in osservazione.

### EXP-048 — rapporto integrato, Codex, 1 gennaio 2027

**Intervento concluso, verifica economica prospettica PARZIALE.** Protocollo 648eb5e. Fast-forward pulito da 22aa0d3 a 64c9f5c. Orari nominali server UTC+2, Windows UTC+1. A 759 alle 14:46:15 e 761 alle 14:46:57 del 31/12 erano due letture successive con stessi contatori. Terminale chiuso con Windows alle 16:11:31 locali. Prima della ripresa entrambi assenti. Ultima M5 17:10 server, nessuna emissione retrodatata. Demo dedicata riaperta con configurazione portatile, sincronizzata alle 19:14:55 del primo gennaio. Prima emissione A delle 19:15 e B delle 19:20. Intervallo senza registrazioni di circa 26 ore, distinto dalla scarsità di tick il primo gennaio. La durata esatta dei processi prima dello spegnimento non è ricostruibile dalle sole emissioni.

|Stato|cp|versione|AdamW|emesse|apprese|pendenti|invalide|revocate|non verificabili|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|A ritrovato 31/12 17:11:11|1252|3322|36411|22242|18260|2080|1430|472|0|
|B ritrovato 31/12 17:11:29|172|85|22010|20965|7494|13462|0|0|9|
|A 01/01 19:28:53|1284|3435|36414|22328|19752|86|1588|902|0|
|B 01/01 19:28:35|189|204|22044|21168|16770|203|199|246|3750|

A 10241/9511 a 15/60m, inclusi esempi di sola escursione. 905 revisioni complessive di cui 902 revoche. Dopo riacquisizione 430 revoche aggiuntive A e 246 B, ricostruzione dai lotti validi. A 3384 aggiornamenti eseguiti (+112 dalla ripresa), B 204 (+119 inclusi 85 di ricostruzione), avanzamento netto dei passi conservati +3/+34. Riprese controllate del solo B ai checkpoint 180 e 186, entrambe al passo 22044, conservati 16770 appresi e 203 pendenti, stessi contatori del monitor. Nessuna sospensione. Nel ciclo delle 19:25 A analizza 14 su 146, B 14 su 108 (62 senza tick fresco, 31 senza dati sufficienti, 1 obsoleto). Non si inferisce una chiusura ufficiale dal solo silenzio della fonte.

**Maturazione B.** 3024 emissioni per durata, 2995 teoricamente mature e 29 pendenti ciascuna. A 480m e 1440m sono validi rispettivamente 13 e 34 percorsi che il vincolo precedente avrebbe escluso. Controllo conservativo del calendario settimanale, incluse barre parzialmente aperte, nessuna sostituzione del prezzo alla scadenza. Fra le 2571 non verificabili a 24h, 2508 mancano della barra finale e 63 presentano lacune interne in sessione o festive irrisolte. La griglia settimanale attuale non certifica festività o disservizi passati. Sulle 623 iniziali oggi 522 stabili, 61 non verificabili, 31 revocate, 9 invalide.

|Min|Consolidate e apprese|Invalide|Revocate|Non verificabili|
|---|---:|---:|---:|---:|
|15|2915|8|64|8|
|30|2895|14|68|18|
|60|2884|23|70|18|
|120|2896|37|44|18|
|240|2918|59|0|18|
|480|1857|39|0|1099|
|1440|405|19|0|2571|

**Effetto successivo agli aggiornamenti.** Versioni alla decisione strettamente successive al riferimento. Escluse tutte le emissioni B v0, comprese le prime 222. Variazioni sul congelato, valori negativi indicano errori inferiori. A 32 istanti 14:35–17:10, B 31 istanti 14:40–17:10 del 31/12. Cumulativo, 7 e 30 giorni coincidono sul breve intervallo disponibile. Nessun esito stabile da emissioni nelle ultime 24 ore alla rilevazione. Le etichette sono dipendenti.

|Modello/min|n|Brier fisso → progressivo|Δ %|MAE fisso → progressivo|Δ %|
|---|---:|---|---:|---|---:|
|A 15|1376|0,49484 → 0,49604|+0,24|2,572 → 2,438|−5,20|
|A 60|1362|0,57468 → 0,56138|−2,31|3,765 → 3,614|−4,00|
|B 15|2741|0,53864 → 0,52044|−3,38|1,598 → 1,406|−12,01|
|B 30|2726|0,54515 → 0,52524|−3,65|1,976 → 1,817|−8,02|
|B 60|2717|0,57875 → 0,56601|−2,20|2,693 → 2,593|−3,72|
|B 120|2732|0,58134 → 0,57579|−0,95|4,170 → 4,084|−2,07|
|B 240|2744|0,57065 → 0,56343|−1,27|5,887 → 5,808|−1,35|
|B 480|1684|0,55586 → 0,55761|+0,32|7,121 → 7,058|−0,88|
|B 1440|369|0,46755 → 0,49625|+6,14|10,294 → 10,255|−0,38|

3064 chiavi comuni, 818 solo A nell'universo confrontabile, 18104 solo B, 170 comuni senza esito confrontabile. 34 istanti. A/B 15m n=1455 Brier 0,50209/0,45593, MAE 2,390/1,634, bilanciata 0,410/0,526, ECE 0,061/0,045. A/B 60m n=1439 Brier 0,56333/0,55061, MAE 3,540/3,008, bilanciata 0,462/0,505, ECE 0,064/0,107. B migliora il MAE ma perde calibrazione a 60m. Nessun vincitore. Dettagli per versione, periodo, categoria e simbolo, matrici, frequenze, precisione, richiamo, F1, delta assoluti e relativi in scores.json privato.

**Costi e calibrazione.** Verificati 108 contratti. Point e tick size coincidono su tutti, esplicitata la conversione in feature e respinte griglie incompatibili. Spread osservato in punti, slippage ipotetico di mezzo spread arrotondato in eccesso per lato con minimo un tick. Per KSMUSD e POLUSD rispettivamente 3/5 cifre, point 0,001/0,00001, contratto 1/100, tick value 0,001 USD per lotto per entrambi, commissione di modello zero. Spread mediano sulle decisioni 444/540 punti, riscontro sui tick del 3 agosto 445/540 con 54/351 intervalli oltre 60 secondi. Volatilità mediana 0,008583/0,0002083. Barre ferme 145 su 13071 e 1234 su 12847, nessuna con tick volume zero nel sottoinsieme. Costo/volatilità mediana 103,81/51,84 e p99 394,67/259,20 sulle decisioni eleggibili. Il 324 precedente di POLUSD includeva anche le barre non eleggibili. Verifiche puntuali, non certificazione delle tariffe o freschezza di tutti i tick.

Su 5832040 etichette di controllo dai pesi datati, i due strumenti sommano 42,97% della somma dei rapporti costo/volatilità sulle decisioni, 21,01% dell'errore assoluto netto, 16,54% della loss e 1,64% della somma delle norme quadratiche dei gradienti rispetto alle sette uscite, prima del clipping. Non è attribuzione dei passi AdamW ai singoli strumenti. Primi tre per costo ed errore KSMUSD, POLUSD, DOGUSD, per gradiente SOLUSD, BTCUSD, XRPUSD. Nessuna correzione economica giustificata dalle unità. Controllo M1 714250/1142666 invariato (62,51%), MaxBars 100000, nessuna barra aggiunta.

Riconciliati 722617 SHORT dei 46 con gli stessi quattro primi motivi del precedente rapporto. Lato e decile della probabilità massima, voto di classe, almeno 100 casi su 10 giorni, limite della media giornaliera, stabilità delle due metà e vantaggio regolarizzato verso categoria e regime, conferma M1 e costi invariati. Sensibilità descrittiva senza i due estremi nel solo calcolo delle statistiche passate. Sugli altri strumenti direzionali il limite si muove oltre 1e-7 in 0 casi a 15/30/60, 9409 a 120, 42548 a 240 e 64203 a 480, mai da non positivo a positivo. A 1440 nessuna calibrazione intraday. Nessuna esclusione operativa. Report locali cost048.json e sensitivity048.json con fasce, classi, giorni, categorie, volatilità, confidenza, stime e quantili.

**Monitor economico interno.** Avvio 19:21:48, nessun invio al broker. A usa l'unica politica compatibile EXP-044 a 60m. Rilevato disallineamento di 46 righe fra controls.npz e ricostruzione delle righe eleggibili, scartato l'abbinamento posizionale. Riprodotti dal genitore di giugno i 308345 esempi di calibrazione di luglio e 18 fasce, nessuna con limite positivo. Per B contano solo previsioni con contesto economico sigillato da EXP-048 e consolidamento precedente al giorno, senza ricostruire segnali mancanti. Nessuna calibrazione su giorni futuri. Registro locale con emissioni, prezzi successivi disponibili, decisioni e piani. Logit, costi, target ed escursioni nei blocchi e nei ledger originali, ricongiungibili per chiave. A 14 respinti alle 19:25, B 203 per campione insufficiente. Riscontri post emissione 13/14 e 27/29 per simbolo e istante. Nessuna operazione prospettica. Il passaggio a fasce popolate e una posizione prospettica attraverso un riavvio restano da osservare.

Un solo motore. Libri base e stress da 10000 USD, 0,10%/0,50%, massimo cinque e una per simbolo. Vista intraday provvisoria ricostruibile dai piani, consolidamento dopo fine giornata. Simulazioni solo se il primo tick dopo la decisione è ancora entro 60s dalla M5. Riconciliazione storica dei 39 piani LONG EXP-046 con convenzione di latenza storica, posizioni aperte a cinque minuti nel primo evento dei tre giorni, 24 chiuse in ciascuno scenario. Stesse chiavi, uscite, rischi, costi, lordi e netti entro 1e-7. Netto storico −26,42 USD e −30,91 stress. Nessun nuovo rendimento prospettico attribuito. Protezioni originali mantenute. Memoria su 12 casi A e 8192 B, avvisi per singola durata, nessun allarme al rilevamento, B aggregato 0,68507/3,86046 rispetto a 0,72517/3,88758. Campione A poco rappresentativo. Dashboard 4.20 compilata senza avvisi o errori, conferma di attivazione dal log GBPUSD H1 e file di stato, nessuna verifica visiva della resa.

**Risorse e riproduzione.** 131 test superati. Archivi data/trl027 circa 1,90 GB, checkpoint rotanti A/B 18,9/11,0 MB totali. Nuove emissioni dopo le 14:45 del 31/12 circa 24,5/23,2 MB. Circa 500 GB liberi, finestra discontinua insufficiente per stimare giorni di autonomia. 80 blocchi letti a freddo, 0 a parità di dati e 2 sul nuovo ciclo. Tempi B in secondi a freddo acquisizione 76,25, verifica 2,89, confronto 2,06, latenza 185,24. A caldo 2,39/0,016/2,73, latenza 23,53. Riuso senza variazioni 0,73 per confronto. A 0,30/0,58 acquisizione e verifica a caldo. Prima rilettura A dopo lo stop circa quattro minuti. Nessuna garanzia a pieno mercato per periodi lunghi, indici in memoria, ledger e costo di riaggregazione crescono. Nessun database, servizio o cancellazione.

Ambiente locale privato già predisposto. Da workspace con virtualenv attivo usare python -B lab.py e python -B lab.py --stop. Diagnostica storica tramite trl043.research() e trl043.reconcile() con demo dedicata in lettura. audit048.json, scores.json e stati 043/047 locali. Matrici, MAE e Brier di tutte le sette durate riconciliati ricaricando i blocchi. Sviluppo soltanto, nessuna promozione, nessuna conclusione fuori campione. STOP TRL-043 con entrambi i processi attivi.

Ultimo controllo 19:30 server dopo ripristino. A cp1290 22356 emesse 114 pendenti, B cp194 21266 emesse 301 pendenti. Passi e consolidati invariati. Nuova M5 di B registrata in 20,38 secondi, due blocchi letti. Simulazione A 28 decisioni a 60m e B 301 multiorizzonte, nessuna ammessa. RAM processi A/B 1,56/1,31 GB, CPU cumulata 51,19/19,05 secondi su processi di età diversa, GPU complessiva osservata 5463 MiB su 12282. Nessuna proiezione annuale.

## TRL-044 — Ordine operativo P0 — EXP-049

**1 gennaio 2027 · APPROVATO · APERTO · GO ESECUTIVO PER CODEX LOCALE**

**Inizializzazione storica della calibrazione economica della GRU B e confronto predittivo ed economico con la GRU A.**

Repository `bobbonauta/trading-research-lab`, branch `main`, base tecnica `b0cebaa7f0477d43f65b525062e319e9d995bac1` (EXP-048). Questo ordine autorizza una sola campagna integrata di sviluppo. Nessun risultato di EXP-049 è ancora acquisito.

**Ipotesi.** Le previsioni storiche compatibili, disponibili in tempo utile, aumentano la copertura delle fasce di B rispetto alle sole emissioni prospettiche. Misurare separatamente se questo cambia le ammissioni e se i segnali ammessi producono un vantaggio netto osservabile. Confrontare le due GRU sugli stessi eventi e spiegare dove si interrompe il passaggio da previsione a operazione. Nessuna quota minima di operazioni e nessun obbligo di trovare un vincitore.

### 1. Analisi dello stato reale e preregistrazione

Leggere direttive permanenti, istruzioni locali, registro canonico e codice pertinente. Verificare in `E:\EA Tester` remoto, branch, HEAD, modifiche locali, ordini aperti, processi, terminale dedicato MT5-TRL, ICMarketsEU-Demo in sola lettura, Algo Trading disattivato, checkpoint, log e archivi. Sincronizzare in fast-forward preservando il lavoro locale. Se il laboratorio autorizzato è fermo, riprenderlo dai checkpoint validi con il launcher esistente, senza duplicare processi né eludere sospensioni. Non ricostruire emissioni prospettiche durante lo spegnimento.

Ultima rilevazione EXP-048 del 1 gennaio 2027 alle 19:30 server, da riconciliare con la situazione effettiva.

| GRU | Origine | Checkpoint | AdamW | Emesse | Apprese | Pendenti | Decisioni economiche | Ammesse |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A precedente | EXP-043 | 1290 | 36414 | 22356 | 19752 | 114 | 28 a 60 min | 0 |
| B corretta | EXP-046/047 | 194 | 22044 | 21266 | 16770 | 301 | 301 multiorizzonte | 0 |

In `trl043.py`, verificare `decisions`, `monitor`, `settle`, `audit_memory` e la loro integrazione con `trl042.py`, `trl040.calibration` e la politica EXP-044. A usa 18 fasce congelate di luglio senza limite inferiore positivo. Il monitor registra i motivi di A, incluso il passaggio intermedio `review`, mentre la contabilizzazione dei piani riguarda B. B richiede contesto e consolidamento disponibili. Le 16.770 etichette apprese non coincidono con il campione economico idoneo. Verificare le cause sui dati, distinguendo vincoli statistici, mancanza di dati ed errori tecnici.

Prima di misurare nuovi esiti, preregistrare qui EXP-049 con commit di partenza, versioni, fonti, hash, intervalli e fuso server, istante di attivazione, criteri di compatibilità, chiavi, denominatori, regole, costi, metriche e limite temporale della rilevazione. Un solo tentativo. Conservare il 2027 come sviluppo prospettico e lasciare intatti i periodi riservati, incluso il periodo dal 1 gennaio 2028 nominale server. Nessuna apertura del test finale.

### 2. Intervento minimo sul percorso esistente

Riutilizzare `lab.py`, `trl038.py`, `trl040.py`, `trl041.py`, `trl042.py`, `trl043.py`, `trl027_eval.py`, `backtest.py`, `TRL_Observer.mq5`, archivi, blocchi sigillati, registro degli esiti e simulatore attuali. Mantenere separati A e B, pesi, riferimenti congelati, normalizzatori, ottimizzatori, richiamo, checkpoint, contatori e protezioni. Proseguire l'apprendimento progressivo di entrambi. Nessun riaddestramento da zero, travaso di pesi o nuovo modello.

**P0.1 — Inizializzare la calibrazione economica di B con lo storico ammissibile.**

- Censire per giorno, strumento e orizzonte le previsioni storiche già sigillate e quelle ricostruibili in ordine cronologico dai soli archivi di sviluppo autorizzati. Per una ricostruzione dimostrare che pesi, normalizzatori, caratteristiche multitimeframe, maschere M1, universo, regime, liquidità, spread, costi, direzione e probabilità erano disponibili e compatibili all'istante del segnale. Produrre la previsione prima di accedere al relativo esito. Escludere dati in-sample, pesi futuri, contesti desunti da revisioni successive e associazioni per posizione. Se manca la prova temporale, conservare il caso nella sola diagnostica.
- Per il giorno server D usare esclusivamente esiti stabili, intraday idonei, con disponibilità del consolidamento documentata in **[D−30 giorni, D)**. Applicare la stessa regola temporale di `observed` del percorso esistente. Distinguere emissione, scadenza, disponibilità effettiva e data di ricostruzione. Nessuna retrodatazione. Lo storico luglio–15 settembre 2026 serve alla riproduzione di sviluppo e non può popolare la finestra di gennaio 2027. Non spostare le date, dilatare la finestra o sostituire la disponibilità con la sola scadenza.
- Integrare tutte le righe idonee nella calibrazione esistente dalla prima nuova decisione utile. Identificare la provenienza e deduplicare per modello, simbolo, istante M5 e orizzonte, verificando versione e conflitti. Precedenza alla previsione originale sigillata. Escludere revoche, invalidi, pendenti e non verificabili. Rimuovere il contributo di revisioni confermate dalle successive stime, preservando la traccia delle decisioni già prese. Scadenza naturale di ogni riga dopo 30 giorni. Nessun secondo passaggio di apprendimento sullo storico importato.
- Conservare come controllo descrittivo il conteggio e l'esito delle stesse regole sui soli dati prospettici EXP-048 e successivi. Misurare contributi marginali, fasce qualificate e cambi di decisione sulle stesse chiavi. Un solo percorso decisionale. Se le righe compatibili sono zero, quantificare gli scarti e proseguire con la maturazione naturale e tutti gli altri punti. Dichiarare l'inizializzazione storica non ottenuta. Vietato simulare il riempimento o forzare ingressi.

**P0.2 — Rendere confrontabili le due GRU.**

- Confrontare A e B progressive con i rispettivi riferimenti congelati e tra loro. Per il confronto predittivo diretto usare solo le chiavi comuni dei 46 strumenti potenziali a 15 e 60 minuti, con stessa chiusura M5, orizzonte, etichetta, costi e contesto confrontabili. Riconciliare comuni, esclusivi e scartati. Riportare separatamente B sui 108 strumenti verificati e a 15, 30, 60, 120, 240, 480 e 1.440 minuti, con copertura effettiva. Distinguere le previsioni successive agli aggiornamenti.
- Completare il collegamento di A al medesimo simulatore di B applicando la politica originale EXP-044 a 60 minuti, inclusi veto M1 e vincoli di esecuzione. `review` da solo non autorizza un piano. Preservare la tabella congelata di A e la selezione multiorizzonte nativa di B. Se mancano dati o una regola originale verificabile, indicare il punto non valutabile. Non trasferire ad A le regole di B.
- Appaiare le opportunità economiche compatibili a 60 minuti **prima** dei filtri, includendo i rifiuti. Registrare anche quando B sceglie un altro orizzonte. Separare le statistiche appaiate dai portafogli nativi, indicando differenze di copertura, selezione ed esposizione. Nessun ricalcolo opportunistico scegliendo solo operazioni comuni. Tenere distinti replay, monitor EXP-048 e nuove decisioni sigillate EXP-049. Non trasformare a posteriori i rifiuti in operazioni.
- Stesso motore, contabilità indipendente per modello e scenario, 10.000 USD simulati iniziali, rischio pianificato 0,10% per posizione e 0,50% totale, massimo cinque posizioni e una per simbolo. Conservare capitale e posizioni già registrati senza azzeramenti o duplicazioni. Mantenere correlazioni, stop, uscite, margine, conversioni, Bid/Ask, spread, slippage, commissioni, stress e penalizzazioni EXP-048. Primo tick eseguibile strettamente successivo alla disponibilità della decisione ed entro 60 secondi dalla chiusura M5. Nessun riempimento tardivo o retrodatato. Separare provvisorio intraday e consolidato. Nessun overnight.

**P0.3 — Mostrare quanto manca per ciascuna fascia.** Nel monitor e nei rapporti già presenti esporre per modello, orizzonte, lato e decile le osservazioni valide per fonte, i giorni distinti, gli scarti, la prima e ultima disponibilità, la distribuzione delle classi e il voto. Per B preservare almeno 100 casi su almeno 10 giorni, limite inferiore della media giornaliera positivo e somme delle medie giornaliere positive in entrambe le metà [D−30,D−15) e [D−15,D). Mostrare valori, scarti dalle soglie, stima per categoria e regime, vantaggio netto previsto, veto M1, sessione e motivo bloccante. Indicare la prima data teoricamente possibile in base ai dati effettivi, distinguendo il vincolo di calendario dai requisiti ancora incerti. Per A mostrare lo stato della tabella fissa. Nessuna promessa di ingresso al trascorrere dei giorni.

**P0.4 — Misurare il segnale prima dei filtri.** Per tutte le previsioni direzionali mature e verificabili calcolare movimento teorico lordo, costi distinti e netto nelle unità di normalizzazione esistenti, media, mediana, quantili e frequenza di esiti positivi. Separare LONG, SHORT, FLAT, orizzonte, simbolo e categoria. Indicare numerosità e copertura. Mantenere FLAT fuori dai rendimenti direzionali. Nessuna somma dei target sovrapposti come P&L.

**P0.5 — Misurare l'effetto di ogni filtro.** Sullo stesso campione seguire l'ordine reale dei filtri di ciascuna GRU. Per ogni passaggio riportare entrati, esclusi, superstiti e rispettive metriche lorde e nette, primo motivo esclusivo e motivi concomitanti senza doppio conteggio. Riconciliare ammissione, scelta dell'orizzonte, limiti di portafoglio, tick disponibile, apertura e chiusura. Identificare dove si perdono LONG e SHORT e dove il netto cambia segno. Nessuna disattivazione di filtri, modifica di soglie, esclusione opportunistica di strumenti o strategia alternativa.

**P0.6 — Misurare la latenza a mercati operativi.** Rilevare per A e B avvio a freddo e regime a caldo, numero di mercati aperti e simboli freschi, tempi di acquisizione, maturazione, inferenza, calibrazione, confronto, decisione e primo tick utile. Riportare numerosità, mediana, p95, massimo, sforamenti dei 60 secondi dalla M5 e opportunità perse. Il rilievo festivo su 14 strumenti non dimostra le prestazioni a pieno carico. Se manca una sessione rappresentativa lasciare la misura attiva nel monitor, indicarla NON VERIFICATA e chiudere il resto senza attese indefinite.

**P1.7 — Maturazione a 8 e 24 ore.** Riconciliare per durata i casi maturabili, consolidati, appresi, pendenti, revocati, invalidi e non verificabili. Distinguere barre finali mancanti, lacune interne, chiusure, festività e revisioni. Conservare scadenza nominale, conferma M5 e due letture coerenti distanziate di almeno 60 secondi. Nessuna interpolazione. 24 ore solo predittive.

**P1.8 — Memoria di A.** Ampliare la diagnostica supplementare oltre i 12 esempi iniziali con campione storico deterministico e rappresentativo dei dati compatibili, disgiunto dal richiamo e dagli aggiornamenti, documentando copertura, simboli, classi, orizzonti e consistenza rispetto agli 8.192 esempi di B. Preservare il controllo originale e le protezioni di ciascuna GRU. Misurare Brier e MAE contro i rispettivi congelati. Nessun uso degli esempi di verifica per allenare o selezionare i pesi.

**P1.9 — Copertura M1.** Verificare MaxBars effettivo rispetto a 100.000 e alla configurazione predisposta a 1.000.000. Recuperare solo le lacune recuperabili dalle fonti autorizzate con gli strumenti esistenti, senza interrompere MT5 o alterare le prove sigillate. Confrontare copertura prima/dopo sugli stessi periodi e strumenti, incluso il 62,51% del fit di riferimento. Se occorre un riavvio del terminale non autorizzato, documentare il limite e lasciare attiva la raccolta corrente.

### 3. Verifica funzionale integrata, consegna e STOP

Un solo percorso completo dalla fonte alla previsione sigillata, consolidamento, aggiornamento progressivo, calibrazione, decisione, eventuale esecuzione interna e riconciliazione del rapporto. Verificare persistenza, ripresa senza duplicati, scadenza dello storico e indipendenza di A e B con gli strumenti già presenti. Riutilizzare le prove disponibili quando manca un evento naturale, indicandone la provenienza. Nessun microtest, nuovo test unitario, script di verifica separato, prototipo, branch esplorativo, database o servizio aggiuntivo. Correggere autonomamente solo impedimenti tecnici dimostrati nel perimetro.

- Riportare 24 ore, 7 giorni, 30 giorni e cumulativo con date effettive, giorni e istanti distinti, dipendenze e revisioni. Per le previsioni usare Brier, MAE, accuratezza bilanciata, ECE, matrici di confusione, precisione, richiamo e F1, con differenze appaiate assolute e relative quando definite.
- Per i portafogli riportare operazioni, esposizione, lordo, costi, netto rispetto alla liquidità, win rate, expectancy, profit factor, drawdown sull'equity, Sharpe se definibile, concentrazione, incertezze e stress. Zero operazioni significa inattività. Metriche non definite indicate N.D. Nessuna deduzione di profittabilità, superiorità o robustezza indipendente da campioni insufficienti.
- Distinguere inizializzazione effettiva (righe storiche ammissibili integrate e tracciabili), aumento di copertura, ammissioni, confronto predittivo, simulazione ed esito economico. Documentare anche ipotesi respinte. RISOLTO solo per obiettivi verificati, PARZIALE se manca una parte della consegna, NON VERIFICATO per evidenze insufficienti. Non attendere settimane per chiudere il rapporto. Lasciare in osservazione i requisiti non maturati.
- Aggiornare questo unico registro con esito EXP-049, variazioni dai checkpoint iniziali, fonti e periodi, comandi riproducibili, prove locali, limiti e stato finale. Commit e push su `main` delle sole modifiche pertinenti e pubblicabili, verificare SHA remoto e stato locale. Dataset, checkpoint, tick, credenziali e log riservati restano locali.

**Vincoli e STOP.** Sola ricerca e simulazione interna. Nessun ordine demo o reale, paper trading, collegamento live, abilitazione di Algo Trading, deploy, spesa, VPS, modifica a Bradipo, cancellazione o operazione distruttiva. Non spegnere, sospendere o riavviare il PC. Lasciare MT5 e le due GRU in apprendimento progressivo separato nel rispetto delle protezioni, indicando ogni indisponibilità reale. STOP dopo TRL-044. Non avviare TRL-045.

### EXP-049 · preregistrazione unica · 1 gennaio 2027, 19:44 server nominale UTC+2

Base 6c8de0a, A cp1329 v3439 AdamW 36418, B cp220 v205 AdamW 22045. SHA256 initialA b7b36d6accd155309ad6d294285a59c80e2654a8732dd4127caacb8c2cb55d8c, candidate f72016f7fb77ccd412b1eeb3e71351d55baf2fa545ce04e561ad0269dcb2ef47, bins048 17115c73da1d480c3a74284f7ee74b50c2912424d92b9b4900775c7ec4cba9f4. Blocchi 043 dal 29/12 e 047 dal 31/12 con SHA per emissione nei rispettivi checkpoint. Attivazione alla prima nuova M5 sigillata da ciascun processo aggiornato, fotografia alla riconciliazione integrata della sessione odierna. 2027 sviluppo, dal 2028 chiuso.

Valgono esattamente denominatori, soglie, costi, metriche, finestre e vincoli dei nove punti sopra. B storico solo da blocco originale verificato, chiave modello/simbolo/M5/durata con versione univoca, contesto dai canali sigillati, observed stabile dopo due letture, intraday e finestra semiaperta. Nessuna inferenza retrodatata. Confronto descrittivo con sole emissioni da EXP-048 alle stesse chiavi. Luglio–15 settembre 2026 diagnostico, maggio verifica memoria A deterministica seed 49 stratificata per strumento, classe e durata, nessun aggiornamento. Coppie predittive su prefisso, esito e costi concordi, economiche prima dei filtri a 60m. Lordo e netto teorici per singola etichetta direzionale, p05/50/95, mai cumulati. Libri separati EXP-048, simulazione interna soltanto. Nessuna selezione ex post.

### EXP-049 · esito integrato · 01/01/2027 ore 19:56:05 server · PARZIALE

**Continuità verificata.** Sincronizzazione fast-forward e preregistrazione fcab58e. ICMarketsEU-Demo dedicato in lettura, Algo Trading disattivo, zero ordini e posizioni. Prima M5 EXP-049 alle 19:50, seconda alle 19:55. A cp1354 v3442 AdamW 36421 (+3 dalla preregistrazione), 22492 emissioni, 19822 consolidate e apprese, 180 pendenti, 902 revoche e 1588 invalidi. B cp257 v207 AdamW 22047 (+2), 21728 emissioni, 16813 consolidate e apprese, 720 pendenti di cui 28 provvisorie, 246 revoche, 199 invalidi, 3750 non verificabili. Rispetto alla fotografia EXP-048 delle 19:30, rispettivamente +136/+462 emissioni e +70/+43 apprese. Ripresa controllata dei soli processi di laboratorio dai rispettivi stati, ultimi passi ripristinati 36421/22047. Verificati 107+42 sigilli, contatori AdamW, riferimenti, distanze delle letture stabili, matrici, MAE e Brier di B ricalcolati dalle chiavi. Nessuna sospensione o duplicazione osservata. Le etichette aggiornate durante la sessione provengono da previsioni precedenti alla nuova calibrazione.

**Inizializzazione ottenuta.** Dei 16770 consolidati di dicembre come data di emissione, 7248 erano effettivamente disponibili prima delle 00:00 del 01/01, 9522 soltanto il giorno seguente. Per D=01/01 compresi gli observed dal 02/12 al 31/12 inclusi. 325 da EXP-046 con controllo della previsione e impronta originarie, 6923 da EXP-047, 95 simboli, 30 istanti distinti, zero conflitti. Le 7 durate hanno rispettivamente 2561/2274/1732/681/0/0/0 osservazioni in ordine crescente. Regime, liquidità, spread e maschere già sigillati, nessun veto M1 retrospettivo. Il movimento M1 storico non entra nelle stime delle medie. La direzione M1 corrente è usata solo al segnale. Esclusione dinamica delle revoche e verifica della scadenza per tutte le 7248 chiavi sul limite futuro aritmetico, senza leggere dati futuri o alterare il tempo del laboratorio. Nessun aggiornamento pesi dall'importazione.

Controllo solo EXP-048 e successive a zero. Da 0 a 55 fasce popolate, 27 direzionali, 22 con almeno 100 casi di cui 13 direzionali. Un giorno distinto su dieci, nessuna qualificata. Fascia LONG 30m decile 4, 798 casi (38+760), verità S/F/L 337/108/353, voto LONG, prima metà vuota e seconda −0,04952, limite statistico non stimabile con un giorno. Al più presto 16 gennaio perché il 31 dicembre entri nella metà più vecchia, salvo ulteriori requisiti. Nessuna garanzia di ammissione. Le 24 ore restano solo predittive.

**Censimento storico separato.** Luglio–15 settembre 2026, 773580 chiavi M5 su 46 strumenti e 840072 su altri 62, sette previsioni ciascuna con pesi di inizio giornata e scaler originale. 77/77 hash giornalieri riprodotti sui 46, altri 62 ricostruiti a scopo diagnostico senza sigillo originario equivalente. Nessun observed ammissibile a gennaio da queste serie né da barre storiche prive di due riscontri documentati. Nessun riempimento dello spegnimento. Riprodotti conteggi e classi delle 18 fasce fisse di A su 308345 esempi, nessun limite positivo.

**Previsione appaiata.** Dal 31/12 ore 13:40, 3224 chiavi comuni, 822 solo A e 18504 solo B includendo durate aggiuntive, 287 comuni non valutabili. 45 simboli comuni maturi. Le finestre 7, 30 giorni e cumulativa coincidono per la breve durata. Valori per A → B.

| Minuti | N, giorni, istanti, ultima M5 | Brier | MAE | Accuratezza bilanciata | ECE |
|---|---|---|---|---|---|
| 15 | 1498, 2, 37, 01/01 19:30 | 0,49274 → 0,45186 | 2,594 → 1,816 | 0,411 → 0,525 | 0,060 → 0,043 |
| 60 | 1439, 1, 34, 31/12 17:10 | 0,56333 → 0,55061 | 3,540 → 3,008 | 0,462 → 0,505 | 0,064 → 0,107 |

Differenze Brier −0,04087 (−8,30%) e −0,01273 (−2,26%), MAE −0,778 (−30,00%) e −0,532 (−15,02%). ECE a 60m peggiora del 67,04%. Ultime 24 ore solo 43 coppie 15m, Brier 0,1764 → 0,3142, MAE 9,519 → 7,966, bilanciata 0,317 → 0,252 ed ECE 0,131 → 0,145. Nessuna coppia a 60m nelle 24 ore. Matrici, precisione, richiamo, F1, differenze assolute e relative dei quattro indicatori e dettagli per gruppo, versione e simbolo nel rapporto locale scores.json. Esiti correlati fra strumenti, barre adiacenti e orizzonti sovrapposti.

| B minuti | Simboli su 108 | Stabili | Brier | MAE | Bilanciata | ECE | Δ Brier dopo aggiornamenti vs congelata |
|---|---|---|---|---|---|---|---|
|15|95|2958|0,514|1,492|0,511|0,032|−0,01489|
|30|91|2895|0,522|1,810|0,535|0,023|−0,01991|
|60|91|2884|0,562|2,556|0,506|0,061|−0,01274|
|120|91|2896|0,573|4,052|0,513|0,076|−0,00555|
|240|91|2918|0,564|5,882|0,590|0,135|−0,00722|
|480|91|1857|0,559|7,286|0,463|0,097|+0,00175|
|1440|14|405|0,494|10,329|0,331|0,318|+0,02870|

A dopo aggiornamenti contro riferimento cp705, Δ Brier +0,00290 e −0,01330 su 1446 e 1362 chiavi, Δ MAE −0,166 e −0,151. Nessuna superiorità dimostrata.

**Segnale prima dei filtri.** Tutte le emissioni stabili con costi verificabili dei singoli universi dal 29/12 per A e 31/12 per B. Medie in unità di volatilità locale, non dollari o rendimenti di portafoglio. FLAT esclusi (4793 e 4682). Per B inclusa la diagnostica a 24h prima di eventuale finanziamento.

| Rete e lato | N | Lordo | Spread | Slippage | Commissioni | Netto | p05 / mediana / p95 netti | Positivi |
|---|---|---|---|---|---|---|---|---|
| A LONG | 2632 | −0,354 | 0,507 | 0,529 | 0,288 | −1,677 | −8,254 / −1,097 / 2,871 | 28,04% |
| A SHORT | 287 | 0,032 | 0,182 | 0,203 | 0,170 | −0,523 | −4,505 / −0,359 / 3,471 | 42,86% |
| B LONG | 8024 | −0,229 | 0,166 | 0,181 | 0,167 | −0,744 | −9,464 / −0,405 / 5,549 | 43,27% |
| B SHORT | 4107 | 0,322 | 0,135 | 0,154 | 0,178 | −0,145 | −9,129 / −0,136 / 8,214 | 48,50% |

**Decisioni ed economia.** Monitor precedente EXP-048 separato, A 67 e B 567 rifiuti, 66 coppie. EXP-049 su due M5, A 29 opportunità (27 neutre, 2 SHORT bloccate dal limite non positivo), B 196 (70 SHORT e 12 LONG tutti fermati dal campione, 114 FLAT). Il primo motivo passa da campione a FLAT 78 volte, invariato 118 volte, nessuna variazione di ammissione. A 60m 28 comuni prima dei filtri, 1 solo A, 18 neutre/FLAT, 8 neutre/campione e 2 limite/campione. Zero selezioni di altra durata. A applica la funzione originale comprensiva del veto M1, senza trasformare review in piano. Libri A e B indipendenti base e stress sullo stesso simulatore. Nelle quattro finestre 0 ingressi, 0 aperte, 0 chiuse, esposizione nulla, 10000 USD invariati ciascuno, lordo/costi/netto e drawdown contabile zero, win rate, expectancy, PF, Sharpe e concentrazione N.D. Inattività. Nessuna esecuzione prospettica verificabile.

Nel replay EXP-046 di sviluppo già riconciliato da EXP-048, scomposizione sulle sole traiettorie mature 15m. SHORT 43868 → 43625 intraday → 16409 dopo voto → zero dopo limite. LONG 81761 → 81569 → 67249 → 722, netto medio −0,072. Stima locale 168 superstiti a +0,059, previsione netta positiva 92 a −0,074, veto M1 39 a −0,061. Dei 39 piani, 12 già aperti e 3 sotto il minimo, 24 chiusi, 5,604 ore, 8 vincenti. Base/stress in USD lordo −17,84/−17,47, costi 8,58/13,44, netto −26,42/−30,91, expectancy −1,10/−1,29, PF 0,616/0,568, DD 0,430/0,457%, Sharpe giornaliero −0,651/−0,773 su soli tre giorni attivi, concentrazione dei profitti 100%, un percorso incerto e due superamenti del rischio. Nessuna soglia modificata.

**Maturazione e memoria.** A 8 e 24 ore 3104 emesse ciascuna, 2995 maturabili, 109 pendenti, zero revoche, 39/19 invalide. Apprese 1857/405. Non verificabili 1099/2571, rispettivamente 1099/2508 barre finali assenti e 0/63 lacune interne in sessione o festività. 13/34 percorsi con chiusure previste dal calendario fra quelli ispezionati. Causa festiva non dimostrabile per ogni assenza. Nessuna interpolazione. Controllo A originale preservato, supplemento di maggio 8192 esempi su 45 strumenti (DATAUSD assente), 4053/4139 per durata, classi 2609/2993/2590. Congelata → progressiva, Brier 0,76220 → 0,76358 e MAE 2,041 → 2,067. Banco di B 8192 su sette durate, 0,72517 → 0,68649 e 3,888 → 3,866 a v206. Campioni diversi, maggio già usato per monitoraggio storico, nessuna selezione in EXP-049.

**Copertura e latenza.** MaxBars effettivo e common.ini 100000, milione non applicato. Verificate M1 native e finestre storiche senza tick, zero minuti aggiunti sui 46. Fit 714250/1142666 (62,51%) e replay 450831/457286 invariati. Nessun riavvio MT5. Due prime emissioni dopo riprese per modello, solo 14–15 simboli freschi contro 46/104 da calendario. Latenza M5 mediana/p95/max A 23,71/30,60/31,37 s, B 21,24/22,05/22,14 s. Zero sforamenti decisionali, zero piani persi. Prima M5 11/14 tick utili per rete, due tardivi e uno assente. Le misure di fase sono locali, prima inferenza sotto la risoluzione del timer iniziale, ora usato perf_counter. Regime a caldo e pieno carico NON VERIFICATI, monitor attivo.

**Riproducibilità.** Ambiente locale predisposto, python -B lab.py solo a laboratorio fermo. In trl043 eseguire archive049(), replay049(), historical_filters() in sequenza per la diagnostica storica. attribution() rilegge i sigilli e aggiorna la fotografia corrente. In 047 restano privati archive049.json, signal049.json, scores.json e audit048.json, con dettaglio per fascia, costi, filtri, classi e finestre. Nessun nuovo servizio. Verificata maggiore copertura, nessuna ammissione aggiuntiva osservata, vantaggio netto non dimostrato. Restano da osservare fasi a caldo, mercato rappresentativo, maturazione delle nuove emissioni EXP-049 ed eventuali esecuzioni naturali. Nessun test finale, nessun ordine broker. STOP TRL-044.

Controllo finale alle 19:58. Corretto un carattere ripetuto nella trascrizione di initialA della preregistrazione, senza modificare il file. Identità confermata contro il riferimento persistito di B. Ultima ripresa senza duplicati, 17087 chiavi distinte su 17087 nei batch storici di B incluse le revoche. A cp1357 AdamW 36422 apprese 19835, B cp259 AdamW 22049 apprese 16841. Sulla seconda M5 riscontrati tick entro 60 s per 13/15 A e 14/14 B. A titolo di confronto, dalle emissioni precedenti EXP-048 dopo la prima di ciascun processo, n=4 A e 5 B, mediana/p95/max 24,70/31,48/31,49 e 20,38/23,14/23,53 secondi. Una prima emissione B EXP-048 a 185,24 secondi, senza alcun piano. Non assimilata a una misura a caldo della nuova versione.

Estensione M1 completata anche sui 62 aggiuntivi con maschere delle conversioni. Sui 108 totali 1372918/2433596 nel fit e 936582/946283 nel replay, prima e dopo. Nessuna barra nuova o copia aggiuntiva.

### Manutenzione locale EXP-049 · 2 gennaio 2027 · ripresa GRU B

Mandato di ripristino, nessun nuovo esperimento. Alle 11:45:26 server protezione attivata sul lotto di 24 esempi, MAE 4,863535 oltre 4,859479. Pesi finiti. Conservati rejected-750.pt, pre-resume-20270102.pt e pre-repair-759.pt locali. Nel cp759 erano accettati 604 dei 1056 esiti consolidati nello stesso intervallo M5, suddivisi per vecchia emissione in 41 passi con soli 37 richiami per arrotondamento. MAE da 4,05974 a 4,85410. Restavano 452 stabili da apprendere.

Correzione locale in trl042.py. Raggruppamento dei nuovi esiti per intervallo M5 di observed nella singola elaborazione, ordinamento deterministico, richiamo invariato al 10% per difetto, controllo disgiunto dopo ogni passo, soglia +25% immutata, rifiuto esplicito di metriche non finite. Una revisione durante una sospensione lascia intatti i pesi accettati e registra la necessità di ricostruzione. Nessuna modifica ad A o ai filtri economici.

Sotto lock esclusivo di B, dal genitore addestrato EXP-046 con AdamW originale, riprodotti i 281 lotti precedenti escludendo le revoche, con identiche metriche di memoria a ogni passo. Sostituiti i 41 passi parziali con un unico aggiornamento su 1056 chiavi e 105 richiami. Validati tutti i 19329 esempi stabili, inclusi i 24 respinti. Solo dopo verifica di memoria, integrità e copertura pubblicato localmente cp760, AdamW 22207, MAE 4,06557. Conservato il precedente cp759 con sospensione, nessun azzeramento manuale dell'ottimizzatore. Contatori di versione inclusivi della ricostruzione.

Ripresa tramite lab.py --candidate. Alle 12:01:34 server aggiornamento autonomo su 14 nuovi esiti a 15m, intervallo minimo tra letture 66,16 s. Cp786 v971 AdamW 22208, Brier 0,73668 (+1,59%), MAE 4,07052 (+4,71%), 19343 appresi, 1126 pendenti, 4537 non verificabili, 822 revocati, 345 invalidi. Tutte le chiavi precedenti conservate, nessun duplicato nei lotti. Avvisi diagnostici B a 30/60/120m, A over25 a 15m. Protezioni attive. Calibrazione B 17581 casi, 90 fasce popolate, zero qualificate. Demo in lettura, Algo Trading disattivato, zero ordini e posizioni. RISOLTO per la ripresa verificata, stabilità futura da osservare. Nessuna pubblicazione o apertura del test finale.

## TRL-045 — Ordine operativo P0 — EXP-050

**2 gennaio 2027 · APPROVATO · APERTO · GO ESECUTIVO PER CODEX LOCALE**

**Memoria della GRU A, gestione degli arretrati, verifica della selezione economica 168 → 92 della GRU B e recupero M1.** Una sola campagna locale di ricerca. L'apprendimento progressivo di entrambe le GRU ha priorità assoluta e deve proseguire senza interruzioni. TRL-044 resta concluso. Questo ordine registra il mandato e i criteri, senza anticipare l'esito.

### 1. Stato iniziale e protocollo

Operare su AlbertoPC in `E:\EA Tester`, profilo Workspace (`workspace-write`) e sandbox Windows attiva. Repository `bobbonauta/trading-research-lab`, branch `main`, base tecnica `5f7677205199e1f8e4f904d35306fb4261fd56cb`. Verificare identità dell'ambiente, remoto, HEAD, modifiche locali e lavori in corso. Acquisire questo ordine senza sovrascrivere modifiche locali o aggiornare file caricati dai processi attivi. Consultare direttive, istruzioni locali ed EXP-043/046/047/048/049 con la manutenzione del 2 gennaio.

Ultima evidenza versionata alle 12:01:34 server del 2 gennaio. B al checkpoint 786, versione 971 inclusa ricostruzione, AdamW 22.208, 19.343 appresi, 1.126 pendenti, 17.581 casi di calibrazione e zero fasce qualificate su 90 popolate. Avviso A `over25` a 15 minuti e avvisi B a 30/60/120 minuti. La ripresa di B è documentata. Accertare separatamente lo stato effettivo di A.

Leggere a inizio e fine lavoro PID, orari e fusi, stato MT5-TRL, protezioni, eventuali sospensioni, ultimi cicli, versione, AdamW, appresi, pendenti, revisioni e checkpoint dai log e stati locali in `data/trl027/043` e `047`. Usare istantanee coerenti in sola lettura con identità e hash verificati. Non contendere i lock dei processi. Se uno stato ruota durante la lettura, acquisire la successiva versione integra. Un nuovo checkpoint da solo non prova un aggiornamento dei pesi.

Prima di calcolare nuove metriche, completare la preregistrazione di EXP-050 in questo registro con versione del codice, riferimenti, origini, hash, periodi, ora di acquisizione, chiavi e precisione numerica. Congelare i criteri seguenti. Una sola analisi di sviluppo su campioni già esaminati. Nessun accesso alle finestre riservate, incluso il test finale dal 1 gennaio 2028 nominale server.

### 2. Intervento autorizzato sui sei punti

**1 — Verificare il deterioramento di A su 8.192 esempi.** Riprodurre il controllo supplementare di maggio 2026 già definito in `trl043.archive049`, con medesimi dati, stratificazione, seed 49, normalizzazione e chiavi univoche. Riutilizzare la sola logica pertinente senza invocare connessioni al broker o riscrivere rapporti precedenti. Confrontare sulla stessa base A congelata (`initialA.pt`) e A progressiva letta dal checkpoint integro. Verificare la distinzione dal richiamo. Calcolare Brier e MAE per 15 e 60 minuti e complessivi, numerosità, variazioni assolute e relative, dettaglio per classe e strumento. Confrontare con EXP-049 sulle stesse chiavi.

Indicare quale metrica ha generato l'avviso sui 12 casi e se lo scostamento oltre il 25% si ripresenta nella stessa metrica e durata sul campione esteso. Distinguere il segnale diagnostico a 15 minuti dalla protezione di `trl038.py` sul Brier a 60 minuti, dal contatore di superamenti consecutivi e dall'ulteriore controllo sul Brier prospettico. Se manca il checkpoint dell'allarme, distinguere stato corrente e stato storico non riproducibile. Nessuna modifica alle protezioni.

**2 — Accertare se A necessita della correzione applicata a B.** Confrontare `trl038.py` (`learn`, `train`, `rebuild`) con `trl042.py` dopo la manutenzione. A già raggruppa gli esiti stabili disponibili nella singola chiamata a `learn`. B usa l'intervallo M5 di consolidamento nella singola elaborazione. Sullo spegnimento e sulla ripresa documentati ricostruire in A, ove disponibili, ora di emissione, consolidamento, ciclo, lotto, passi effettivi, richiami attesi ed effettivi, revoche e metriche di memoria. Separare ricostruzioni e aggiornamenti nuovi.

Verificare se lo stesso arretrato viene frammentato per emissione o fra cicli, con perdita di richiamo per arrotondamento o deterioramento associato. Quantificare senza confondere associazione e causalità. Concludere con prove a favore, contro o insufficienti per una correzione. Nessun trasferimento automatico della modifica di B ad A. Anche in caso di difetto dimostrato, documentare la correzione minima proposta senza applicarla ai processi attivi.

**3 — Ricostruire le 168 coppie individuali LONG a 15 minuti.** È autorizzata la singola riesecuzione offline della procedura storica necessaria a superare il limite degli aggregati. Riutilizzare `trl041.py`, `trl040.targets`, `trl040.calibration` e il percorso di `trl043.historical_filters` con preparazione senza persistenza. Usare i 46 strumenti originari, le previsioni `corrected` di `forecast.npz` EXP-046, identità delle caratteristiche, scaler e sigilli giornalieri di `fit.json`. Luglio 2026 per la calibrazione cronologica, 1 agosto–15 settembre 2026 inclusi per il replay di sviluppo. Mantenere tutte le regole originali di maturazione, costo, selezione e disponibilità. Nessuna nuova inferenza con pesi successivi, nessun riaddestramento.

Recuperare le sole traiettorie mature al punto immediatamente successivo alla stima locale e precedente al filtro sul netto previsto. Tracciare per chiave univoca simbolo, timestamp M5, orizzonte, identità della previsione datata, volatilità, lordo, spread, slippage, commissioni, netto previsto LONG, netto osservato LONG e decisione del filtro. Usare `stats['expected']` e `stats['observed']` coerenti con `pred[:,3]` e `target[:,1]` per LONG. Non confondere la previsione con la stima locale o il punteggio di selezione. Non sottrarre due volte i costi.

Riconciliare con `data/trl027/047/archive049.json`, `replayFilters` → `15/LONG`, usando gli aggregati originali alla precisione disponibile.

| Campione | N | Media netta osservata in unità di volatilità M5 |
|---|---:|---:|
| Prima del filtro sul netto previsto | 168 | +0,0591007 |
| Esclusi dal filtro | 76 | +0,219832 |
| Ammessi dal filtro | 92 | −0,0736771 |

Richiedere chiavi uniche, gruppi disgiunti ed esaustivi, conteggi esatti, coerenza dei sigilli e delle medie entro la precisione dichiarata. Se la riconciliazione fallisce, indicare NON RIPRODOTTO, fermare le inferenze dei punti 4 e 5 e completare i punti indipendenti. Vietato ricostruire valori individuali dagli aggregati.

**4 — Misurare la correlazione predetto/osservato.** L'unica ipotesi primaria è che a un netto previsto maggiore corrisponda un netto osservato tendenzialmente maggiore. Calcolare il coefficiente di Spearman sulle 168 coppie riconciliate prima del filtro, con ranghi medi per i pari merito. Nessuna selezione dei soli ammessi. Riportare giorni server distinti, istanti M5, simboli, concentrazione e sovrapposizioni. Con ranghi costanti riportare N.D.

Per l'intervallo al 95% usare bootstrap percentile con 10.000 ricampionamenti e seed 50. Estrarre con reinserimento giornate server intere in numero pari a quelle osservate, preservando insieme tutti gli strumenti e segnali di ciascuna giornata e ricalcolando i ranghi. Dichiarare repliche non definite e dipendenza residua tra giorni. Per prudenza, sotto 10 giornate distinte con segnali riportare soltanto la stima descrittiva e indicare l'incertezza non stimabile in modo affidabile. Anche sopra tale minimo, con blocchi non informativi o dipendenza incompatibile con l'inferenza giornaliera, sospendere il giudizio.

Con intervallo utilizzabile, estremi entrambi positivi indicano supporto all'ordinamento nel campione, entrambi negativi indicano ordinamento inverso, zero incluso indica esito inconcludente. Nessuna conclusione indipendente fuori campione o sulla profittabilità.

**5 — Spiegare il passaggio da 168 a 92.** Sulle medesime righe verificare segno LONG, indice di uscita, unità, allineamento temporale, costo e applicazione esatta del filtro `expected > 0`. Distinguere tra capacità di ordinamento e qualità della soglia zero. Per i due gruppi riportare previsione e osservazione medie, errore con segno (previsto meno osservato), mediana, quota di netti positivi e contributi del lordo e dei costi al divario. Mostrare la concentrazione per giornata e strumento e la relazione con la stima locale già applicata. Identificare quanto spiegano eventuali errori tecnici, calibrazione, costi e composizione del campione. Dichiarare le cause residue non identificabili.

I 92 ammessi a questo passaggio precedono il veto M1 e i vincoli esecutivi. I 39 piani e le 24 operazioni storiche di EXP-046 restano dati distinti. I netti dei 76 esclusi sono risultati teorici per segnale. Vietato convertirli in P&L di portafoglio, simulare una strategia inversa, eliminare il filtro o cercare soglie migliori.

**6 — Completare il recupero M1 dove possibile.** Operare dopo aver fissato le prove del replay, sui 108 strumenti già censiti. Consultare copertura e lacune precedenti, incluse le conversioni dei 62 aggiuntivi. Verificare MaxBars dalle informazioni locali disponibili e recuperare dai soli archivi, cache e tick locali autorizzati i minuti documentabili ancora mancanti. Evitare scansioni integrali già risultate infruttuose su fonti immutate. Riutilizzare le regole esistenti di timestamp, sessione, deduplicazione e qualità. Nessuna interpolazione o sostituzione di barre sigillate.

Salvare eventuali integrazioni locali nel percorso storico esistente solo se separato dai dati in uso e senza sovrascritture. In caso contrario tenere separati i soli incrementi verificati per una futura integrazione. Indicare distintamente recuperato, integrato e residuo. Misurare a denominatore invariato fit e replay, prima/dopo per i 46, i 62 e il totale. Su 108 strumenti EXP-049 rilevava 1.372.918/2.433.596 nel fit e 936.582/946.283 nel replay. Se servono accesso ulteriore al broker, riavvio di MT5 o modifica di MaxBars, lasciare il residuo documentato senza intervenire.

### 3. Verifica funzionale integrata, consegna e STOP

Una sola esecuzione lineare sui dati reali disponibili, senza microtest, unit test aggiuntivi, script di collaudo separati, strategie alternative, nuovi modelli, branch esplorativi, nuovi servizi o duplicazione di dataset. Riutilizzare il codice esistente con il minimo adattamento offline necessario. Non richiamare funzioni che avviano il laboratorio, si collegano al broker o sovrascrivono gli archivi di EXP-049. Usare soltanto risorse gratuite locali. Limitare il carico della ricerca e, in caso di contesa, rallentare o sospendere esclusivamente l'analisi offline.

**Continuità vincolante.** Nessun arresto, pausa, riavvio o duplicazione di MT5, A o B. Nessun intervento su pesi, ottimizzatori, checkpoint, lotti, richiamo, log operativi, soglie, filtri, configurazione o codice in uso. Rispettare ogni sospensione automatica. Se una GRU è già ferma, documentarlo senza forzarla e proseguire le analisi indipendenti. Nessun ordine demo o reale, paper trading, accesso operativo al broker, abilitazione di Algo Trading, spesa, VPS, deploy o intervento su Bradipo. PC acceso.

Riconciliare in un'unica verifica finale le fonti e le chiavi, le metriche e i contatori di A e B prima/dopo. Distinguere attesa di mercato, assenza di esiti maturi, avanzamento effettivo di AdamW ed eventuali anomalie. Registrare qui per ciascuno dei sei punti esito, numeri, limiti, comandi riproducibili, versioni e riferimenti alle prove locali. Una correlazione negativa o inconcludente è un risultato scientifico ammissibile. Non dichiarare RISOLTO un recupero incompleto o una verifica priva dei dati necessari.

Autorizzati commit e push su `main` del registro e degli eventuali soli adattamenti offline pertinenti e pubblicabili. Verificare SHA remoto, file modificati e stato locale. Dataset, coppie individuali, tick, checkpoint, log riservati e credenziali restano locali. Nessun force push o reset.

**STOP al termine di TRL-045. Lasciare in funzione MT5 e l'apprendimento progressivo separato delle due GRU nel rispetto delle protezioni. Non avviare TRL-046.**

### EXP-050 | Preregistrazione locale 2027-01-02T11:27:52.517017+01:00

Base 5f76772, ordine df7610f. Sei punti e criteri invariati. Una esecuzione offline con .venv/Scripts/python.exe -B -u trl045.py. Maggio 2026 A, 8192 chiavi simbolo/chiusura M5/orizzonte, seed 49. B corrected luglio per calibrazione, 1 agosto-15 settembre 2026 server per sviluppo, LONG 15m. Chiavi simbolo/M5/orizzonte, sigilli giornalieri e SHA-256. Float32 originale, aggregati float64, tolleranza assoluta 1e-10 sulle medie archiviate. Spearman con ranghi medi, percentile giornaliero 10000 repliche PCG64 seed 50, minimo 10 giorni. Copertura a denominatori EXP-049. Test finale chiuso.

- `trl038.py` 600c19ed2c5058693ba4d7401257c441607915b42e31b7a97175448e8dfc2189
- `trl039.py` e68959ade4290bb301cee7a5d1ce2ccadd2290e70b28d52646a5145c2083fafa
- `trl040.py` f6df7904864504350da2258f13caa7b282a924f0fc708e8eaaadbb43dbda6e80
- `trl041.py` 735c617158c9efd1bf235b45e48bacba253490fe2fdc8fa8492cf88def1be922
- `trl042.py` fe1f2a178918f1243b200d5ade1cdce8bf4001330b3e6d2fd8472e705f0daaf2
- `trl043.py` 7b222796cd98000794b626f067d83d9b83be56f96a7c0402ff825a9f18b1c5d1
- `data/trl027/039/learner-v4.pt` 12e64e28978ef3e91441866eb91d11526b289be645546940c7a96098b97eacad
- `data/trl027/039/prospective.pt` f96164367a68644de89e2877f3b2e3e3f452d6ea1b24cead2fa9bde79249a802
- `data/trl027/047/initialA.pt` b7b36d6accd155309ad6d294285a59c80e2654a8732dd4127caacb8c2cb55d8c
- `data/trl027/047/archive049.json` 91a652120ba94980ea120a302e03d9ce104392caf188f74b54575e01aa5ec128
- `data/trl027/043/pre-resume-20270102.pt` 2b5dfd8bc3ba33db08bf46dda015bd67093d532936698c12b02fe7fdbcb84b70
- `data/trl027/046/candidate.pt` f72016f7fb77ccd412b1eeb3e71351d55baf2fa545ce04e561ad0269dcb2ef47
- `data/trl027/046/forecast.npz` 7606c1561edfd85b317103c403e29a3c04e501f74fc4cffce1d707a1147856d2
- `data/trl027/046/fit.json` 5cc2a7487df3bf5af0d82325f17bea44537a7b87bd8ef3c275aa29b9ac210f17
- `data/trl027/046/main-coverage.json` 63a504d47b8b181982b63321f82f62a329f465f35e39b4fb55f8a9d48220346d
- `data/trl027/046/cross-coverage.json` 5eca75c798fc95537dae783e846370f6618dd4e8ebb6feb016dcc845aee43bff
- `data/trl027/catalog.json` c97b2d0f38a4ae5c13b84fa554b0d1b51798b4a3143da0e9d3dd6f3bd477d95d
- `A cp2125` f428109db03d0d6d74d9f2246e6086beb69a516882f19ad1d84b32069d1ba313
- `B cp843` 0b01dbbe0512eafda9dea1a99b73a32f776bd1a5c9046ec531bfec80402e6d8c

### TRL-045 / EXP-050 | 2 gennaio 2027 | CONCLUSA, PARZIALE

Unica esecuzione integrata di sviluppo, profilo Workspace con sandbox Windows per comando. Codice offline trl045.py, blob Git 2a2ac08f413631d7fe05cf1fd16af99ef576481a. Prove private in data/trl027/047, audit050.json SHA-256 9a47e9d9d8fcabaaedf601c89e3024a68fce21a0c53fea9e40df343c4fb36b4b e pairs050.json 3cc2ac45f2fc3fbbb5b527e25968f476b9e572a26398f95bbdc8b48eb6f9e877. Output esclusivi, non sovrascrivere. I checkpoint operativi ruotano, gli hash identificano la lettura senza garantirne la disponibilita futura.

**1. Memoria A.** Identita delle caratteristiche EXP-049 verificata, stesse regole e seed, 8192 chiavi uniche su 45 strumenti, hash 0bd4fe7019d92c08a143f1fda58831148a609575d89e43b9959ac9f53ae63143. Maggio precede il richiamo di dicembre. EXP-049 conservava aggregati, non un elenco indipendente delle chiavi. Risultati Brier / MAE, inferiori migliori.

|Durata|N|A congelata|EXP-049 v3440|A v4021|Delta assoluto vs congelata|Delta relativo|
|---|---:|---|---|---|---|---|
|15m|4053|0.777353 / 1.570447|0.776143 / 1.598567|0.789268 / 1.620226|+0.011916 / +0.049779|+1.53% / +3.17%|
|60m|4139|0.747363 / 2.500948|0.751277 / 2.524832|0.759271 / 2.555856|+0.011908 / +0.054908|+1.59% / +2.20%|
|Totale|8192|0.762200 / 2.040581|0.763580 / 2.066561|0.774112 / 2.092952|+0.011912 / +0.052371|+1.56% / +2.57%|

Rispetto a v3440 +1.38% / +1.28% complessivi. Classi 0/1/2 rispettivamente 2609, 2993, 2590 casi, Brier 0.9010 a 0.8632, 0.4483 a 0.4497, 0.9851 a 1.0593. Dettaglio classe e simbolo per durata in audit050.memory. KSMUSD, LTCUSD e POLUSD oltre +25% relativo aggregato su basi piccole, Brier finali 0.010706, 3.24e-7 e 1.77e-8.

Sui 12 casi a 15m la metrica critica corrente e il Brier 0.210804 a 0.260781 (+23.71%), MAE -42.14%. Il precedente over25 non e riproducibile con certezza senza i pesi di quel ciclo. Nessun superamento aggregato sul campione esteso. Protezione distinta Brier 60m 0.237668 rispetto a baseline 1.152229, zero superamenti consecutivi su 10. Resta attivo il controllo prospettico su tre periodi consecutivi con peggioramento almeno 5%. Nessuna sospensione.

**2. Arretrati A.** Da cp2011 v3497 AdamW 36476 a cp2125, 308 revoche aggiuntive, tre ricostruzioni e 512 passi riprodotti distinti da 9 lotti nuovi. Il 2 gennaio alle 11:44:27 server un solo passo 36471 ha consolidato 85 esiti di 7 emissioni del 1 gennaio 22:40-23:35, 8 richiami attesi ed effettivi contro 7 se separati per emissione. Brier memoria 0.233466 contro 0.225285 prima dello spegnimento, confronto confuso dalle revisioni. Due cicli successivi sulla stessa emissione con 12 e 2 esiti hanno mantenuto 1 richiamo complessivo. Tutti i passi controllati rispettano floor(n/10). A raggruppa per chiamata, B per consolidamento M5 entro chiamata. Nessuna evidenza che serva trasferire la modifica di B ad A. Cronologia e revoche in audit050.backlog.

**3. RIPRODOTTO.** 46 strumenti, caratteristiche e 77 sigilli verificati, 168 chiavi LONG 15m uniche e mature. Gruppi disgiunti ed esaustivi. Tutti gli aggregati economici concordano con archive049.replayFilters a 1e-10. Uscita dopo 3 barre, maturazione dopo ulteriori 300 s, predizione colonna 3, target 1, costi detratti una volta. Nessun nuovo training o ricalcolo delle previsioni B.

**4. INCONCLUDENTE.** Spearman -0.084779 prima del filtro, 162 istanti M5, 6 simboli, 233 coppie sovrapposte sullo stesso simbolo. Solo 4 giorni server dal 21 al 24 agosto 2026 con 15/27/22/104 segnali. Bootstrap non eseguito per regola minima di 10 giorni, intervallo non stimabile in modo affidabile. Nessuna evidenza indipendente di ordinamento inverso o profitto.

**5. Filtro expected > 0.** Unita di volatilita M5 per segnale. Errore previsto meno osservato.

|Gruppo|N|Previsto medio / mediana|Osservato medio / mediana|Errore medio / mediana|Positivi osservati|Lordo|Costo|
|---|---:|---|---|---|---:|---:|---:|
|Tutti|168|0.265130 / 0.038937|0.059101 / 0.027809|0.206029 / 0.157377|50.60%|0.100957|0.041857|
|Esclusi|76|-0.234784 / -0.133190|0.219832 / 0.354061|-0.454616 / -0.439417|56.58%|0.263786|0.043954|
|Ammessi|92|0.678102 / 0.358801|-0.073677 / -0.162906|0.751779 / 0.693040|45.65%|-0.033554|0.040124|

Divario ammessi meno esclusi -0.293509, lordo -0.297340 e vantaggio costi +0.003831. Spread/slippage/commissioni ammessi 0.012499/0.024205/0.003420 contro 0.014450/0.022288/0.007216. La stima locale era positiva in entrambi i gruppi (0.037214 e 0.037937), rho con osservato +0.0950. Forte errore di calibrazione nel campione, nessun errore tecnico identificato nei controlli. XRPUSD 55/23 e XAUUSD 22/41 ammessi/esclusi. Pesando le medie comuni di ciascuno strato per la differenza di frequenza, componente descrittiva per strumento -0.119694 o per giorno -0.200701, non additive e non causali. Cause residue non identificabili. I 92 precedono veto M1 e vincoli, distinti dai 39 piani e 24 operazioni. Nessun P&L attribuito agli esclusi.

**6. PARZIALE.** MaxBars 100000 in common.ini, valore runtime non interrogato. Verificate coperture archiviate, percorsi di conversione dei 62, assenza di incrementi datati utilizzabili, 1738 finestre senza tick, 786 cache mensili TKC pertinenti senza cambiamenti successivi ad archive049. Presenti 108 HCC annuali, 93 con mtime successivo, senza lettore offline validato per estrarne minuti. La modifica del file annuale non prova nuove barre nel periodo. Zero minuti recuperati e integrati. Denominatori e conteggi EXP-049 riconciliati con gli archivi di copertura, senza ripetere scansioni integrali. Residui in finestre M5 prive di copertura M1, non minuti distinti.

|Universo|Fit prima e dopo|Residuo|Replay prima e dopo|Residuo|
|---|---:|---:|---:|---:|
|46|714250/1142666|428416|450831/457286|6455|
|62|658668/1290930|632262|485751/488997|3246|
|108|1372918/2433596|1060678|936582/946283|9701|

**Continuita.** 02/01/2027 11:27:52 locale CET, 12:27:52 server, fino a 12:32:05 server. MT5-TRL PID 1348 online, A PID 11964 cp2125 a 2138, v4021 a 4022, AdamW 36479 a 36480, appresi 20813 a 20826, pendenti 179 a 194, revisioni 1213, ultimo passo 12:32:04. B PID 4148 cp843 a 852, v976 a 977, AdamW 22213 a 22214, appresi 19447 a 19472, pendenti 1463 a 1529, revocati 822, ultimo passo 12:31:27. Snapshot di fine calcolo in audit050.after precedenti a questi passi naturali osservati durante il rapporto. SHA-256 cp2138 6125b597674d615e5af7c3f472f53199040d3f24c989e3a2abca3bc6b8f2ac6a e cp852 1b716f96f22b803a896b75bd2bf242abbfb7b160e7514f8368c4b7053c7f6503. Nessun halt. Avvisi diagnostici critical A 15m e B 60/120m, protezioni invariate. Nessun intervento sui processi, nessun ordine. STOP TRL-045. Test finale 2028 chiuso.

## TRL-046 — Ordine operativo P0 — EXP-051

**2 gennaio 2027 · APPROVATO · APERTO · GO ESECUTIVO PER CODEX LOCALE**

**Capacità delle GRU di prevedere il risultato economico prima dei filtri e contributo dell'apprendimento progressivo.** Un'unica campagna diagnostica offline. Priorità assoluta alla continuità di MT5 e dell'apprendimento separato di A e B. TRL-045 resta concluso. Il presente ordine non attesta l'esecuzione di EXP-051.

### 1. Stato iniziale, riallineamento e preregistrazione

**P0.1 — Riallineare Git senza perdere lavoro.** Su AlbertoPC, `E:\EA Tester`, profilo Workspace (`workspace-write`) e sandbox Windows attiva, verificare ambiente, repository `bobbonauta/trading-research-lab`, branch `main`, HEAD, indice, modifiche locali anche non tracciate, attività concorrenti e remoto. Base tecnica `7a831da93b1e6a478e6391503a766c766176494f`. Il precedente rapporto segnala un possibile HEAD locale arretrato per limitazioni di scrittura su `.git`, pur con contenuti pubblicati. Verificarlo prima di intervenire.

Confrontare per percorso e contenuto le copie locali di `trl045.py` ed `EXPERIMENTS.md` con i blob del commit tecnico e con l'ordine successivo. Preservare modifiche e prove locali. Usare il normale avanzamento fast-forward soltanto se sicuro, senza sovrascrivere lavoro, registrare due volte EXP-050 o sostituire moduli in uso. Verificare HEAD e stato effettivo dopo l'allineamento. Vietati reset, clean, force push, riscrittura della cronologia, cancellazioni e aggiramento della sandbox. Se i metadati restano bloccati, riportare l'errore esatto, distinguere contenuti da HEAD e proseguire le analisi indipendenti sui sorgenti verificati. Non dichiarare sincronizzazione locale sulla sola base del push.

Leggere direttive permanenti, istruzioni locali e registro EXP-043/046–050. Rilevare all'inizio e alla fine orario locale e server, processi e stato MT5-TRL dai log, PID, checkpoint con hash, versioni, AdamW, appresi, pendenti, revoche, ultimo ciclo e protezioni. EXP-050 riporta A cp2138 v4022 AdamW 36480 e 20826 appresi, B cp852 v977 AdamW 22214 e 19472 appresi alle 12:32:05 server. Il rapporto successivo cita cp854 per B. Verificare se sono letture successive senza presumere una regressione. Usare gli ultimi stati integri disponibili, mai ripristinare quelli citati per riprodurre le cifre.

**Domanda primaria.** A parità di evento, l'aggiornamento progressivo di B riduce l'errore assoluto nella stima dei due risultati netti rispetto a B congelata? Distinguere accuratezza numerica, capacità di ordinamento, direzione e profitto simulato. EXP-050 ha ricostruito 168 segnali LONG a 15 minuti in quattro giorni, con Spearman −0,084779. Mantenere tale risultato descrittivo come riferimento già acquisito. Estendere l'analisi a monte di tutti i filtri.

Completare qui la preregistrazione prima delle nuove misure, indicando versioni, hash, fonti, intervalli, istante di chiusura del campione, criteri di maturazione, chiavi, gruppi e tolleranze numeriche. Un solo tentativo. Storico di sviluppo e osservazioni prospettiche di sviluppo separati. Riservare ogni finestra finale, incluso il periodo dal 1 gennaio 2028 nominale server. Nessun accesso al test finale.

### 2. Analisi integrata dei dati esistenti

Riutilizzare `trl038.py`, `trl040.py`, `trl041.py`, `trl042.py`, `trl043.py`, `trl045.py`, gli archivi locali in `data/trl027` e gli stati sigillati. Usare le funzioni pure pertinenti, senza rilanciare i programmi che scrivono gli esiti di EXP-049/050, aprono MT5 o avviano l'apprendimento. Nessuna riscrittura di `audit050.json`, `pairs050.json`, blocchi o riferimenti originali.

**P0.2 — Valutare il risultato economico previsto prima dei filtri.** Per B censire tutti i 108 strumenti e gli orizzonti 15, 30, 60, 120, 240, 480 e 1.440 minuti, identificati per durata effettiva. Per A usare i soli strumenti con target economici validi a 15 e 60 minuti. Documentare la copertura di ogni combinazione, comprese quelle vuote, e le cause di esclusione. Separare rigorosamente le tre fonti.

- **46 originari.** Previsioni `corrected` di EXP-046, identità delle caratteristiche, scaler e 77 sigilli giornalieri di `fit.json`. Tenere luglio 2026 separato come periodo di calibrazione. Analisi storica principale dal 1 agosto al 15 settembre 2026 inclusi, limitata agli esiti maturi entro il limite autorizzato.
- **62 aggiuntivi.** Riutilizzare la ricostruzione EXP-049 con `dated.pt`, pesi di inizio giornata, caratteristiche e conversioni valide a quella data. Se mancano le uscite individuali, consentita la sola inferenza offline necessaria sul percorso esistente. Identificare i risultati ricostruiti senza attribuire loro i sigilli originali dei 46.
- **Prospettico.** Usare le emissioni effettivamente sigillate di A e B fino al taglio preregistrato. Includere solo esiti consolidati, verificabili, non revocati e comparabili. Separare pendenti, invalidi, revisioni, conflitti, eventi senza copertura e periodi offline. Nessuna previsione retrodatata.

Per ciascuna chiave strumento, chiusura M5 e durata, registrare provenienza e versione. Misurare entrambe le uscite economiche su tutte le chiavi valide prima di qualsiasi selezione, comprese quelle classificate FLAT. Separatamente mostrare i segnali direzionali effettivamente scelti dalla rete prima dei filtri. Conservare il costo originario e la volatilità M5 del segnale. Riportare numerosità, giorni e istanti distinti, valori previsti e osservati, errore medio previsto meno osservato, MAE, mediana dell'errore assoluto e quota di segni corretti. Esplicitare la gestione degli zeri. Identificare le 24 ore come diagnostica predittiva prima di finanziamenti non verificabili. Nessuna esecuzione overnight.

**P0.3 — Correlazione LONG e SHORT.** Per ciascun lato, durata e fonte calcolare Spearman con ranghi medi tra netto previsto e netto osservato corrispondente. Riportare distintamente l'intero campione valido e il sottoinsieme dei segnali del lato previsto. Trattare come N.D. le serie costanti. Mostrare concentrazione per simbolo e giorno, dipendenza tra finestre sovrapposte e correlazione entro strumento dove definibile. Separare l'effetto dei costi condivisi confrontando anche l'ordinamento con il movimento lordo orientato. Le correlazioni delle singole celle sono descrittive. Nessuna selezione dei soli gruppi favorevoli, inversione del segnale o ottimizzazione delle soglie.

**P0.4 — Misurare il contributo delle componenti della funzione di perdita.** Ricostruire dal codice effettivo per A e B classificazione, regressione economica LONG/SHORT ed escursioni favorevoli/avverse. Distinguere training storico e aggiornamento progressivo, riduzioni, pesi, maschere, richiamo e clipping. Riportare contributo medio ponderato e quota della perdita totale per componente. Sui lotti documentabili, calcolare in memoria le norme dei gradienti delle componenti ponderate sui parametri condivisi prima del clipping e il loro accordo o conflitto con il gradiente totale. Usare copie temporanee dei pesi pertinenti, senza passi dell'ottimizzatore o salvataggi di modelli.

Se mancano pesi antecedenti, composizione esatta o stato di un lotto, distinguere la sensibilità sul checkpoint disponibile dall'attribuzione storica non verificabile. Non equiparare le derivate rispetto alle sole uscite, le norme sui parametri e i passi AdamW. Nessuna variazione di loss o pesi relativi, nessuna ablazione o nuova rete.

**P0.5 — Localizzare gli errori economici.** Disaggregare bias, MAE, segno, netto e lordo osservati, spread, slippage e commissioni per simbolo, categoria, orizzonte, lato, regime, volatilità e costo rispetto alla volatilità. Usare classificazioni già presenti o confini fissati sul solo passato e registrati prima dell'analisi. Mostrare sia le medie per osservazione sia quelle a pari peso per strumento, con denominatori e quote di errore. Quantificare il peso di XRPUSD, XAUUSD, KSMUSD e POLUSD senza escluderli. Separare differenze di composizione e risultati entro gruppo. Evitare attribuzioni causali prive di prova.

**P0.6 — Confrontare progressivo e congelato sugli stessi eventi.** Il confronto primario riguarda le emissioni prospettiche di B successive ad aggiornamenti effettivi, con versione alla decisione maggiore di zero e coppia `z` / `frozen` valida. Escludere previsioni originarie identiche antecedenti all'apprendimento. Non eliminare le coppie successive solo perché i valori coincidono. Usare l'universo B verificato e le sette durate. Per A seguire `trl042.compare` con `initialA.pt`, input sigillati, emissione successiva al salvataggio del riferimento e versione superiore. Non confondere altri riferimenti con questo congelato. Confronti A/B solo su chiavi compatibili a 15 e 60 minuti. Nessun peso corrente applicato retroattivamente. Sullo storico, effettuare un confronto progressivo/congelato solo se esiste un riferimento contemporaneo identificabile e compatibile. Le uscite `masked` non costituiscono il congelato.

Per ogni coppia calcolare la media dei due errori assoluti LONG e SHORT per modello e la differenza **progressivo meno congelato**. La metrica primaria unica è la media di tali differenze sulle chiavi appaiate di B, con pari peso per chiave. Valori negativi favoriscono il progressivo. Riportare anche differenze per durata, lato e giorno, MAE relativo quando definito, bias, Spearman e Brier come diagnostica. Indicare il contributo degli strumenti e delle durate dominanti.

Per l'incertezza della differenza primaria usare bootstrap appaiato al 95% con 10.000 repliche, seed 51, ricampionando intere giornate server e mantenendo insieme simboli, durate e coppie. Sotto 10 giornate distinte o se la dipendenza fra giornate rende il metodo inattendibile, fornire sole stime descrittive e dichiarare il giudizio INCONCLUDENTE. Con intervallo utilizzabile, interamente negativo indica supporto al miglioramento sul campione, interamente positivo deterioramento, zero incluso esito inconcludente. Nessuna sostituzione del campione prospettico con il replay per raggiungere il minimo. Non attendere nuovi giorni per concludere il rapporto.

**P0.7 — Verificare scale, normalizzazione, saturazione e squilibrio dei target.** Tracciare unità, segni, ordine delle uscite e allineamento temporale da prezzo e volatilità a costo, etichetta, loss e previsione. Controllare divisioni per volatilità minima, valori non finiti, clipping, maschere e scaler per periodo e simbolo. Verificare le frequenze delle classi e la distribuzione dei target, compresi gli estremi e il peso effettivo delle righe valide. Riconciliare spread, point, tick size, commissioni, slippage e conversioni senza duplicazioni.

Dove il modello dei costi è simmetrico, verificare sui target che la semidifferenza LONG meno SHORT restituisca il movimento normalizzato e che la semisomma cambiata di segno restituisca il costo normalizzato. Sulle previsioni misurare separatamente gli errori delle due componenti implicite. Non imporre alle uscite apprese l'identità come vincolo. Distinguere errore di implementazione, cattiva calibrazione, compressione delle previsioni e vantaggio direzionale insufficiente. Documentare eventuali correzioni proposte senza applicarle ai sistemi attivi.

**P1.8 — Verificare la memoria estesa di entrambe le GRU.** Per A riprendere le 8.192 chiavi di maggio, seed 49 e identità EXP-050. Per B usare il banco `audit` di `memory.pt` da 8.192 esempi separato dal richiamo. Confrontare ciascun checkpoint con il rispettivo congelato e con le misure precedenti compatibili. Mostrare Brier e MAE complessivi, per durata e classe, con variazioni assolute e relative. Distinguere i 12 casi diagnostici di A dal campione esteso, gli avvisi dalle sospensioni e le ricostruzioni dai veri aggiornamenti. I due banchi non sono appaiati. Non modificare campioni, pesi o protezioni.

**P1.9 — Verificare calibrazione e simulazione interna.** Leggere il monitor e i registri esistenti alla chiusura della campagna. Confrontare con l'ultima rilevazione verificabile, indicando orari, casi validi per fonte, fasce popolate, direzionali, sufficienti e qualificate, giorni distinti, due metà della finestra, limiti inferiori, voto e motivi di esclusione per lato e durata. Distinguere tabella fissa A e finestra mobile B. Segnalare quanto manca per fascia, senza promettere date di ingresso o modificare le regole.

Separare opportunità, ammissioni, piani, esecuzioni interne, posizioni aperte e chiuse. Se esistono operazioni, riconciliare per modello e scenario base/stress capitale, rischio, costi, P&L lordo e netto, profit factor, expectancy, drawdown ed esposizione secondo EXP-048/049. Zero operazioni significa inattività, metriche non definite N.D. Non aggregare target teorici sovrapposti come profitto. Nessun ordine inviato al broker.

### 3. Verifica funzionale integrata, consegna e STOP

**Continuità vincolante.** Lasciare MT5 e le due GRU in funzione durante tutta la campagna. Nessun arresto, pausa, riavvio, duplicazione o modifica dei processi, del codice in uso, dei checkpoint, dei pesi, degli ottimizzatori, dei filtri, delle soglie, del monitor operativo o della configurazione. Lettura coerente degli stati senza prendere i lock di scrittura. Usare solo risorse gratuite locali. In caso di contesa ridurre o sospendere esclusivamente il carico offline. Rispettare ogni sospensione automatica e documentare eventuali indisponibilità preesistenti. Non forzare l'apprendimento per produrre una prova di avanzamento.

Un'unica verifica finale dalla provenienza dei dati alla riconciliazione di chiavi, aggregati, risultati e stato dei processi prima/dopo. Nessun microtest, unit test aggiuntivo, script di collaudo separato, nuova strategia, nuova rete, riaddestramento, branch esplorativo, database o servizio. Consentito il minimo adattamento della sola analisi offline. Nessun accesso operativo al broker, paper trading, ordine demo o reale, abilitazione di Algo Trading, spesa, VPS, deploy o intervento su Bradipo. Non spegnere, riavviare o sospendere il PC.

Completare autonomamente tutti i punti indipendenti anche se una fonte è incompleta. Registrare qui EXP-051 con un esito per ciascuno dei nove punti, coperture effettive, limiti, versioni, hash, comandi riproducibili, prove locali e decisione scientifica separata dall'esito tecnico. Indicare esplicitamente quali errori sono dimostrati e quali restano ipotesi. Nessuna conclusione di profittabilità da sole metriche predittive.

Autorizzati commit e push su `main` del registro e degli eventuali soli adattamenti offline pertinenti e pubblicabili. Verificare SHA remoto, file modificati e stato locale separatamente. Dati proprietari, previsioni individuali, checkpoint, log riservati e credenziali rimangono locali. Senza prova dell'allineamento Git o dei requisiti essenziali usare PARZIALE o BLOCCATO secondo le evidenze.

**STOP al termine di TRL-046. Lasciare il PC acceso, MT5 e l'apprendimento progressivo di A e B attivi nel rispetto delle protezioni. Non avviare TRL-047.**

### EXP-051 | Preregistrazione 2027-01-02T11:47:53.647414+01:00

Ordine 146ffaa, base 7a831da, un tentativo offline con .venv/Scripts/python.exe -B -u trl046.py. Taglio per modello al saved nominale server del checkpoint indicato. Chiave fonte, simbolo, chiusura M5 e durata. Ledger sigillato stabile senza conflitti o revoche. B versione positiva, A successiva ad initialA per tempo e versione. Primaria media per chiave della differenza MAE B progressiva meno congelata sui due lati, anche FLAT. Bootstrap giornaliero seed 51, 10000 repliche solo con almeno 10 giorni e dipendenza compatibile. Storico B luglio 2026 calibrazione separata, 1 agosto-15 settembre sviluppo, due < limite del periodo. Fonti 46 originali e 62 ricostruite distinte. Nessun uso del 2028. Float32 originale, statistiche float64, tolleranze identita target e confronto A/B 1e-5 assoluto e relativo, input economici 1e-10 assoluto. Segno zero concorde solo con zero. Regime originale o N.D., volatilita in tick fasce 2/10/50, costo normalizzato 0.1/0.5/1/5, categoria originale. Sensibilita gradienti ultimo lotto disponibile con richiamo sui checkpoint letti, nessun passo.

- A cp2187 saved 1798894059.318721 SHA-256 7cbbb304927a7c18c92fb4e1d72195c4efebea44e08da167b6f0ad73115d5db5
- B cp887 saved 1798894062.531839 SHA-256 2d4c0cf94751f326b3d3e629206b2c85aa73d5441bcc5bb3433efae43da0ff6d
- trl027.py 0f1f96d325badf5cdceccb8196194232604f052e689995c45432d57236ee034f
- trl035.py 738a02bb0196a788459dc4272e3cfd9d6feac6d4700fafe9520176933011ac75
- trl038.py 600c19ed2c5058693ba4d7401257c441607915b42e31b7a97175448e8dfc2189
- trl039.py e68959ade4290bb301cee7a5d1ce2ccadd2290e70b28d52646a5145c2083fafa
- trl040.py f6df7904864504350da2258f13caa7b282a924f0fc708e8eaaadbb43dbda6e80
- trl041.py 735c617158c9efd1bf235b45e48bacba253490fe2fdc8fa8492cf88def1be922
- trl042.py fe1f2a178918f1243b200d5ade1cdce8bf4001330b3e6d2fd8472e705f0daaf2
- trl043.py 7b222796cd98000794b626f067d83d9b83be56f96a7c0402ff825a9f18b1c5d1
- trl045.py 05e96302289382acb61e555cc95d854fca8e543f876cef72a9138a01189c82c6
- trl046.py 4c55b5a99441b9ec3861cf65e416f4a0e17fc852e7c445754813dbfd8595c7aa
- data/trl027/046/candidate.pt f72016f7fb77ccd412b1eeb3e71351d55baf2fa545ce04e561ad0269dcb2ef47
- data/trl027/046/dated.pt d15ddf73421effb89c42aac11d47051bcef89b0bd7b422194544ddd812b7415a
- data/trl027/046/forecast.npz 7606c1561edfd85b317103c403e29a3c04e501f74fc4cffce1d707a1147856d2
- data/trl027/046/fit.json 5cc2a7487df3bf5af0d82325f17bea44537a7b87bd8ef3c275aa29b9ac210f17
- data/trl027/047/initialA.pt b7b36d6accd155309ad6d294285a59c80e2654a8732dd4127caacb8c2cb55d8c
- data/trl027/047/memory.pt c3668015d36628a849edb09c263dbb0284d72566389d71af74ae58e36579bd14
- data/trl027/047/archive049.json 91a652120ba94980ea120a302e03d9ce104392caf188f74b54575e01aa5ec128
- data/trl027/047/audit050.json 9a47e9d9d8fcabaaedf601c89e3024a68fce21a0c53fea9e40df343c4fb36b4b
- data/trl027/047/accounting.json be8d821354d6924359b743c40a7a00fc5ce7cab675082c16f0e0a55c53a71f4f
- data/trl027/047/cost048.json 8d118fe3e4156509d813b3facb62a2c5afb696bed5edeebc1b3afed5780ffd26

### TRL-046 / EXP-051 | 2 gennaio 2027 | CONCLUSA, PARZIALE

**P0.1.** AlbertoPC, Workspace in sandbox Windows per comando. main locale 5f76772, indice inizialmente invariato. EXPERIMENTS.md e trl045.py coincidevano esattamente con i blob 11339b4 e 2a2ac08 di 7a831da. Aggiunta solo la coda dell'ordine, verificato blob dbe0dec di 146ffaa. Git fetch origin main ha restituito `error: cannot open '.git/FETCH_HEAD': Permission denied`. Nessun reset o sostituzione di moduli. Pubblicazione tramite GitHub, HEAD locale distinto.

Comando offline dalla radice con OMP_NUM_THREADS=2 e OPENBLAS_NUM_THREADS=1, priorita sotto la normale, `.venv/Scripts/python.exe -B -u trl046.py`. Un protocollo, senza ricerca di varianti. L'esecuzione ha richiesto riprese tecniche delle sole parti interrotte. L'analisi di B ha incontrato lo schema precedente privo di spread. Conservati gli stati di ammissibilita del taglio in 043 e 047/cut051.json. Ripresi stessi blocchi e sole etichette gia stabili entro il taglio. L'inferenza storica dei 62 e stata ripetuta per completare i controlli di precisione e fine serie, senza nuove ipotesi o modifiche ai pesi. Versione consolidata SHA-256 e80ad813b6969320026daf2ee7b990b1f40bb22b2ae8d594ccb1e5eb613ccfa3. Riproduzione dei valori prospettici esatti subordinata alla disponibilita dei checkpoint rotanti. Non riscrivere gli output locali.

**P0.6. Esito primario INCONCLUDENTE.** Previsioni effettive prima dei filtri, 18505 coppie B su 94 strumenti, comprese FLAT. Scartate dal confronto 1057 chiavi consolidate antecedenti agli aggiornamenti. MAE sui due lati da 4.840528 a 4.609594, delta -0.230934 (-4.77%), LONG -0.363996 e SHORT -0.097872. Bias da +1.540783 a +0.779170, Brier da 0.544679 a 0.521364. Spearman LONG da 0.64528 a 0.63105, SHORT da 0.32438 a 0.36800. Solo tre giorni server, nessun intervallo affidabile e nessun bootstrap secondo protocollo. Il 31 dicembre 15713 casi (-0.114825), 1 gennaio 2559 (-1.011810), 2 gennaio 233 (+0.515131). Durata dominante per contributo 480m (-0.06057 sul totale), simboli AVXUSD -0.01930, EURDKK -0.01865 e BCHUSD -0.01785.

|Minuti|Coppie B|Delta MAE|LONG|SHORT|
|---:|---:|---:|---:|---:|
|15|3413|-0.17485|-0.27802|-0.07168|
|30|3317|-0.15247|-0.23752|-0.06741|
|60|3123|-0.13949|-0.26642|-0.01257|
|120|3095|-0.23921|-0.33952|-0.13890|
|240|3090|-0.27823|-0.40181|-0.15466|
|480|2098|-0.53426|-0.80598|-0.26255|
|1440|369|-0.03878|-0.49766|+0.42010|

A rispetto a initialA su 3877 coppie successive, MAE 4.520990 a 4.281604 (-5.29%), Brier 0.45204 a 0.44825. Su 3971 chiavi comuni compatibili a 15/60m, MAE B 3.36125 contro A 4.10552. I due confronti hanno universi diversi. Nessun congelato storico contemporaneo comparabile identificato. masked escluso.

**P0.2 e P0.3.** Fonti distinte per simbolo/M5/durata, versione nel blocco prospettico o stato di inizio giorno. Storico EXP-046 corrected verificato sui 77 sigilli e identita delle caratteristiche. Per i 62 inferenza dated.pt con scaler originale, conversioni as-of e conteggi giornalieri di EXP-049, senza attribuzione dei sigilli dei 46. Luglio separato. A 8781 chiavi economiche valide sui 46. B 19562 su 95 dei 108, 1691 pendenti, 4537 non verificabili, 822 revocate e 345 invalide. Tre interruzioni nella sequenza delle emissioni B, massima distanza 94200 secondi, senza inferire la causa. Nessun riempimento. B 8069 LONG e 4729 SHORT prima dei filtri. Le 24 ore escludono finanziamenti non verificabili. Tutti i netti sono target normalizzati per volatilita M5, non P&L.

Spearman con ranghi medi, serie costanti N.D. Nei 46 a 15m la correlazione netta LONG 0.8603 scende a 0.053 sui soli LONG previsti. Correlazione movimento implicito/lordo 0.0247. Su B prospettica a 15m rispettivamente 0.7158, -0.031 e 0.0418. Su 19562 chiavi di B 18762 hanno una precedente finestra sovrapposta nello stesso simbolo e durata. Correlazione netta elevata compatibile con costi condivisi, non prova di ordinamento direzionale. Resta descrittivo il risultato EXP-050 di -0.084779 su 168 casi filtrati.

**P0.4.** Ordine componenti CE, LONG, SHORT, massimo e minimo. Smooth L1. A storico trl035 e progressivo trl038 pesi 1/0.25/0.25/0.25/0.25, maschera economica per prime tre, escursioni su tutte. Storico media su due durate, online singola etichetta. B trl041 e trl042 1/0.5/0.5/0.25/0.25, media su coppie mature ammesse nel lotto. Richiamo online floor(n/10), clipping globale 1. Medie ponderate prospettiche sulle chiavi economiche valide A 0.8954/1.0333/1.0102/0.1805/0.2377 e B 0.8627/2.1255/2.0226/0.3354/0.6785. Quote per cella nei risultati locali. Nessuna attribuzione esatta ai passi storici privi dei pesi immediatamente precedenti.

Sensibilita dei parametri condivisi prima del clipping su copie successive all'ultimo lotto. A sequenza 190, 26+2, maschera 27, quote percentuali 7.97/43.30/44.83/2.47/1.43, norme 1.200/2.713/2.733/0.132/0.174, coseni col totale 0.145/0.731/0.907/0.076/0.067. B sequenza 291, 39+3, quote 4.18/47.23/43.65/2.58/2.36, norme 1.503/9.130/7.718/0.297/0.205, coseni 0.166/0.533/-0.287/0.220/0.372. Conflitto SHORT locale in B, non generalizzabile ad AdamW.

**P0.5 e P0.7.** Nei 46 di sviluppo MAE LONG/SHORT 5.4506/5.4940, pari peso per simbolo entro durata poi peso per numerosita delle durate 5.0390/5.0691. Quote di errore LONG/SHORT XRPUSD 2.45/2.42%, XAUUSD 0.85/0.83%, KSMUSD 26.65/26.88%, POLUSD 7.00/7.43%. Su B prospettica 2.68/2.75%, 0.69/0.75%, 15.18/12.58%, 3.64/2.21%. Frequenze target SHORT/FLAT/LONG 693477/1454647/704671 sui 46 e 7422/6473/5667 su B prospettica. Segni corretti B 68.50% LONG e 62.99% SHORT, zero solo con zero.

Volatilita minima un tick, spread da point, slippage doppio arrotondato, commissione andata/ritorno convertita. Nei blocchi legacy B 16770 componenti spread ricavate invertendo la normalizzazione non saturata e arrotondando alla griglia. Commissione residua, regime assente N.D. Scaler a +/-8, maschere B sulle caratteristiche mancanti. Nei 46 a 15m target minimo -1600 contro previsione minima -100.04, compressione degli estremi. La semisomma negativa stima il costo, la semidifferenza il movimento. Scarti oltre tolleranza nella semidifferenza mantenuti nei risultati. I target individuali storici sono verificati direttamente in float32. Raccomandati controllo degli indici finali senza troncamento e diagnostica del movimento in float64 dai prezzi. Nessuna modifica operativa.

**Copertura e precisione.** Sviluppo 2852795 chiavi sui 46 e 2979232 sui 62. Luglio 1966357 e 2137417. Tutti i 108 presenti. Sigilli dei 46 e hash delle 77 giornate ricostruite dei 62 riconciliati anche dopo la ripresa. Nei 62 MAE LONG/SHORT 3.23190/3.23957. Spearman 15m 0.5417/0.5296, movimento 0.0427. Su luglio e sviluppo 43 scarti di semidifferenza nei 46 e 1 nei 62, massimo 0.00002570. Nessuno scarto di costo oltre tolleranza nello storico ammesso. Difetto verificato in trl040.targets, il minimo fra indice finale e ultima riga puo far coincidere il timestamp anche con barre mancanti. Esclusi solo nell'analisi 13 casi a 1440m su 13 strumenti aggiuntivi, da ES35 a MidDE50, elenco in cross051.incomplete. Raccomandato richiedere indice completo e continuita prima della maturazione. Non dimostrato un effetto sui pesi o sul confronto primario.

**P1.8.** Banchi di 8192 ciascuno, non appaiati. A stesse chiavi EXP-050. B audit distinto da recall. Valori complessivi Brier/MAE A 0.76220/2.04058 a 0.77374/2.09415 (EXP-050 0.77411/2.09295), B 0.72517/3.88758 a 0.73927/4.10549 (EXP-049 0.68649/3.86649). Variazioni rispetto al congelato.

|Rete e gruppo|Delta Brier|%|Delta MAE|%|
|---|---:|---:|---:|---:|
|A tutti|0.01154|1.51|0.05357|2.63|
|A 15|0.01148|1.48|0.04839|3.08|
|A 60|0.01160|1.55|0.05864|2.34|
|A SHORT|-0.03990|-4.43|-0.23414|-8.79|
|A FLAT|0.00275|0.61|0.11383|11.90|
|A LONG|0.07352|7.46|0.27375|10.27|
|B tutti|0.01410|1.94|0.21791|5.61|
|B 15|-0.05697|-7.67|0.03141|1.73|
|B 30|-0.02007|-2.74|0.18178|8.81|
|B 60|0.07031|9.65|0.39816|15.97|
|B 120|0.10552|14.48|0.53734|16.02|
|B 240|0.01393|1.92|0.15390|3.63|
|B 480|-0.01299|-1.86|0.08296|1.39|
|B 1440|-0.01898|-2.66|0.05989|0.58|
|B SHORT|-0.40926|-50.39|-0.87866|-17.11|
|B FLAT|0.14185|22.76|0.46809|24.73|
|B LONG|0.30276|40.31|1.05646|21.74|

**P1.9.** Monitor 12:52:42 server. A fissa 308345 casi luglio, 18 fasce popolate, 11 direzionali, 16 con almeno 100 casi e 10 giorni, nessun limite inferiore positivo. B mobile 17581 casi invariati (046 497, 047 15581, 048+ 1503). Per durata crescente 3400/3322/3226/3121/2942/1570/0. Fasce popolate 90, direzionali 48, 39 con almeno 100 casi, nessuna con 10 giorni, massimo 2 e mancano almeno 8. Prima meta vuota, zero qualificate. Fonti, voti, limiti, due meta e deficit per fascia in audit051.monitorEnd.bands.bands, esclusioni per lato e durata in detail. A da 855 a 869 opportunita, B da 5992 a 6083 (2668 FLAT, 113 rollover, 3302 campione). Zero ammissioni, piani ed esecuzioni interne, posizioni aperte e chiuse zero in base e stress. Metriche di rendimento e rischio N.D.

**Continuita.** 11:47:53 CET, 12:47:53 server alla preregistrazione. MT5-TRL PID 1348, A 11964, B 4148. Fino alle 12:53:25 server A cp2187 a 2206 v4026 a 4028 AdamW 36484 a 36486, appresi 20896 a 20922, pendenti inclusi provvisori 199 a 203, revocati 1210, ultimo passo 12:52:20. B cp887 a 898 v980 a 981 AdamW 22217 a 22218, appresi 19562 a 19600, pendenti 1691 a 1744, revocati 822, ultimo passo 12:51:31. Cp852 e 854 precedenti compatibili con letture successive. SHA-256 A f29f9c857395beb2af3f8379ed6fd7d5e00c8f6ac9f017bcc3a51a032e44a4d4, B 512a9713b2fc0ae961f3f5c7111a853d61d52a85c3e630dd3e5e0e770fc4bc77. Avvisi critical sui 12 casi A 15m e B 60/120m, nessuna sospensione. Nessuna modifica alle protezioni o agli ottimizzatori.

Prove locali sotto data/trl027/047. audit051.json 8bd7dffb39107e77cdbe09bfb1ac1f4c51040b931fed1036172a15ef36cc065b contiene A, gradienti, memoria, monitor e tracce delle interruzioni. Per le sezioni riprese fanno fede economic051.json 1fde02d434e6315515505e48d004c4952d736b231cb9806a8831b3c660467e3f (B prospettica), original051.json 7266f6e8f5eba89b01c496e9b66dcaaf141f1bcc407952ea458f5abecd0f0277 e cross051.json a6431c968b75f0b27ea229abccce3ae6dd13807ba52160540d4e12b33ef7c443. Dettagli per gruppo in periods, vettori N, previsto, osservato, bias, MAE, segno, lordo, spread, slippage, commissione, costo, quota errore e per simbolo rho totale e selezionato. Nessuna prova di profitto. Test finale chiuso. STOP TRL-046.

## TRL-047 — Ordine operativo P0 — EXP-052

**2 gennaio 2027 · APPROVATO · APERTO · GO ESECUTIVO PER CODEX LOCALE**

**Addestramento sperimentale della GRU B sul movimento lordo, applicazione dei costi al segnale e confronto economico con la B originaria.** Un solo candidato temporaneo offline, una configurazione preregistrata, una campagna integrata. A e B operative restano indipendenti e continuano ad apprendere con le protezioni esistenti. Nessuna promozione automatica. TRL-046 resta concluso.

### 1. Stato iniziale e preregistrazione

**P0.1 — Riallineamento Git sicuro.** Ambiente previsto AlbertoPC, `E:\EA Tester`, profilo Workspace (`workspace-write`), sandbox Windows attiva. Repository `bobbonauta/trading-research-lab`, branch `main`, base tecnica `c9f547a1e10575be8d23ad5402d9ec9b9063e2e8`. Verificare ambiente, istruzioni locali, direttive, registro, attività concorrenti, remoto, HEAD, indice, file tracciati e non tracciati. EXP-051 documenta HEAD locale `5f76772` e accesso negato a `.git/FETCH_HEAD`. Confrontare i contenuti locali con i blob pubblicati, inclusi registro, `trl045.py` e `trl046.py`. Distinguere il problema dei metadati da eventuali divergenze reali.

Riallineare con i normali strumenti Git se consentito e senza sostituire lavoro locale o moduli in uso. Verificare separatamente HEAD, contenuti e remoto. Nessun reset, clean, force push, riscrittura di cronologia, modifica dei permessi o aggiramento della sandbox. Se il limite persiste documentarlo, preservare le modifiche locali e proseguire le parti indipendenti sui sorgenti verificati. Non dichiarare risolto il disallineamento sulla sola base del push.

**Evidenze iniziali.** In EXP-051 il MAE economico prospettico di B è diminuito del 4,77% su tre giorni. Nei 46 originari a 15 minuti la correlazione del netto LONG era 0,8603, quella del movimento implicito con il lordo 0,0247. Il conflitto del gradiente SHORT riguarda un solo lotto. Nel banco di memoria B, MAE LONG +21,74%, FLAT +24,73%, SHORT −17,11% rispetto al congelato. Nessuna evidenza sufficiente di profitto. Usare questi valori come contesto diagnostico, senza assumerli come effetto causale.

**Ipotesi primaria.** Separando l'obiettivo di movimento dai costi conosciuti, la copia sperimentale di B stima il movimento lordo futuro con errore assoluto medio inferiore a B originaria sugli stessi eventi. Verificare separatamente ordinamento, direzione, memoria e risultato monetario. Una riduzione del solo errore sul costo non soddisfa l'ipotesi.

Prima di qualunque gradiente o lettura dei nuovi risultati, preregistrare qui EXP-052 con data e ora, versioni, fonti e hash disponibili, intervalli server, chiavi, origine temporale dei pesi, parametri, loss, richiamo, budget di aggiornamenti, regola di arresto, diagnostica dei gradienti, criteri di confronto e copertura dei tick. Una configurazione e un tentativo. Riprese tecniche solo dallo stato verificato della stessa esecuzione. Nessuna selezione di varianti o modifica di soglie dopo aver visto i risultati.

### 2. Intervento minimo e campagna cronologica

Riutilizzare `trl038.py`, `trl040.py`, `trl041.py`, `trl042.py`, `trl043.py`, `trl045.py`, `trl046.py`, `trl027_eval.py`, il simulatore e gli archivi esistenti. La copia sperimentale mantiene la GRU condivisa a 32 unità, caratteristiche multitimeframe, maschere, contesto e sette orizzonti di B. Consentiti solo adattamenti offline pertinenti e output privati distinti di EXP-052. Nessun altro modello operativo, servizio, ramo esplorativo, strategia alternativa o nuovo motore.

**P0.2 — Correggere la maturazione storica.** Nel percorso offline di `trl040.targets` validare l'indice finale teorico prima dell'accesso ai prezzi. Richiedere finestra completa e continuità M5 secondo il protocollo storico, scadenza nominale esatta e disponibilità della conferma prevista. Nessun troncamento sull'ultima riga che possa rendere valido un target incompleto. Nessuna interpolazione. Escludere dai gradienti, dalla calibrazione e dal confronto ogni esito non valido. Mantenere separata la regola di calendario del prospettico.

Riconciliare i 13 casi a 1.440 minuti su 13 strumenti aggiuntivi di `cross051.incomplete`, cercare eventuali altri casi con la stessa regola e riportare lo scarto per periodo, simbolo e durata su entrambi gli universi. Verificare anche la provenienza delle etichette del fit e del richiamo. Applicare la stessa ammissibilità al confronto. Non riscrivere prove originali né aggiornare moduli utilizzati dai processi attivi. Se la correzione incide sull'addestramento originario, quantificare la differenza e dichiarare il limite di attribuzione.

**P0.3 — Separare movimento e costo.** Per ciascuna chiave simbolo, chiusura M5 e orizzonte calcolare in float64 il movimento lordo firmato `m = (prezzo_finale − prezzo_iniziale) / volatilità_M5_al_segnale`. Usare lo stesso prezzo e la stessa volatilità documentati da EXP-046. Il prezzo finale entra solo nell'etichetta matura. Per la copia utilizzare la semidifferenza delle due uscite economiche grezze esistenti come stima del movimento `u = (z_LONG − z_SHORT) / 2`. Conservare classificazione SHORT/FLAT/LONG ed escursioni. Addestrare la componente economica sul solo movimento firmato, senza duplicare il costo nei due obiettivi di regressione. Nessuna nuova testa o rete. B originaria conserva integralmente la sua rappresentazione.

**P0.4 — Applicare i costi disponibili alla decisione.** Per la copia ricostruire le due uscite economiche nelle unità originali prima dei filtri con `LONG = u − c` e `SHORT = −u − c`, dove `c` è il costo simmetrico stimato al segnale normalizzato con la medesima volatilità. Verificare la simmetria e le unità invece di presumerle. Se il contratto richiede costi diversi per lato usare le sole stime documentabili per ciascun lato e segnalarlo. Conservare point, tick size e value, spread, slippage, commissioni e conversioni disponibili a quell'istante. Escludere dal confronto economico i casi con costo critico indeterminato. Mantenere distinti costo stimato di selezione e contabilità effettiva del simulatore, senza doppia sottrazione o informazioni future. Non fornire alla rete esiti o prezzi di esecuzione futuri.

**P0.5 — Trattare gli estremi in modo reversibile.** Per l'unico candidato usare nella regressione del movimento `SmoothL1(asinh(u), asinh(m))`, con unità di scala pari a una volatilità M5. La trasformazione è applicata su entrambi i termini della perdita. La previsione grezza `u` resta nella scala originaria per le decisioni. Verificare il ritorno di scala tramite `sinh` senza applicare due volte l'inversa. Non comprimere i costi osservati né alterare le unità delle metriche finali. Documentare precisione, valori non finiti, frequenza del minimo di volatilità, maschere, saturazione e quantili degli errori. Nessun taglio opportunistico degli estremi o esclusione di KSMUSD e POLUSD.

**P0.6 — Gradiente e squilibri.** Conservare per la copia il peso 1 per la classificazione, 1 per la regressione unica del movimento e 0,5 per la media delle due perdite sulle escursioni, con le maschere originarie e clipping globale a 1. La regressione firmata sostituisce le due precedenti regressioni economiche separate. Quantificare sui lotti cronologici, con frequenza deterministica fissata prima del training, norme e coseni dei gradienti sui parametri condivisi prima del clipping, contributi per classe reale, numerosità, frequenza e persistenza dei conflitti. Separare i lotti misti dai lotti privi di una classe. Per il riferimento distinguere gradienti riproducibili e sensibilità su stati datati. Non attribuire a un passo AdamW storico gradienti non osservati. Valutare se la riformulazione attenua gli squilibri. Nessuna seconda configurazione o riponderazione ex post.

**P0.7 — Preservare la memoria.** Usare per la copia il richiamo del 10% arrotondato per difetto sui nuovi esempi validi, con rotazione deterministica tra classi e orizzonti sui soli esempi del fit storico già disponibili. Ricavare i target di movimento dai dati originali associati a chiavi verificabili. Escludere dal richiamo il monitor di maggio, il banco di audit, le riserve e qualsiasi esito futuro. Non consumare o modificare la memoria delle GRU attive. Valutare alle stesse scadenze il banco B di 8.192 esempi separato dal richiamo, su tutte le classi e durate, con particolare attenzione a LONG, FLAT, 60 e 120 minuti. Confrontare MAE e Brier nelle unità originali contro il punto di partenza e B originaria. Segnalare le regressioni anche quando la media migliora. Applicare alla copia le protezioni compatibili di B, incluso arresto su metriche non finite o superamento della soglia aggregata di sicurezza del 25% rispetto al suo riferimento compatibile fissato prima degli aggiornamenti. Conservare l'ultimo stato accettato, senza forzare la prosecuzione.

**P0.8 — Addestramento accelerato sulla RTX 4070 SUPER locale.** Eseguire realmente una progressione storica sulla copia temporanea con seme 27, AdamW, passo 0,001 e lotti fino a 2.048 righe secondo il percorso EXP-046. Verificare prima la base causale. Il file `best.pt` di EXP-046 è stato salvato prima della progressione di giugno, mentre `candidate.pt` è successivo alla progressione fino a settembre. Verificare identità, schema, scaler, provenienza temporale e ottimizzatore del primo. Usare lo stato storico idoneo precedente al primo aggiornamento sperimentale. Non usare il checkpoint attivo, `candidate.pt` di fine replay o pesi futuri per predire mesi precedenti.

Se il punto di partenza precedente a giugno non è più verificabile, ammettere esclusivamente la ricostruzione deterministica dello stesso genitore dal fit gennaio–aprile 2026 e monitor di maggio secondo EXP-046, con verifica delle prove disponibili prima di procedere. Non sostituirlo con una diversa inizializzazione sperimentale. Se non riproducibile, bloccare il training dipendente e completare le verifiche indipendenti.

Conservare il perimetro di aggiornamento di B originaria sui 46 strumenti per il confronto primario. Progressione cronologica da giugno, calibrazione a luglio, confronto dal 1 agosto al 15 settembre 2026 inclusi. Per ogni giorno sigillare prima le previsioni con i pesi di inizio giornata, poi aggiornare una volta sui soli nuovi esiti resi disponibili entro il giorno, più il richiamo previsto. Nessuna rilettura di un target prima della maturazione. Conservare stati datati necessari, hash, conteggi dei lotti, AdamW, curva di perdita, tempi, memoria GPU e ripresa verificabile. Nessun nuovo addestramento sui 62 aggiuntivi, da valutare separatamente con gli stessi pesi datati.

**P0.9 — Confronto appaiato.** Coprire i 108 strumenti e le durate 15, 30, 60, 120, 240, 480 e 1.440 minuti. Per B originaria usare `forecast.npz` → `corrected` e i 77 sigilli di EXP-046 sui 46 strumenti. Per i 62 aggiuntivi riutilizzare la ricostruzione datata con conversioni e controlli EXP-051, dichiarando la diversa qualità delle prove. Nessuna equiparazione di `masked` a un riferimento congelato. Stesse chiavi ammissibili prima dei filtri, stessi prezzi, costi, scala, calendario e scadenza. Riconciliare mancanti, esclusioni e differenze di copertura. Luglio e le 168 osservazioni già esaminate non sono campioni indipendenti.

Sui 46 originari nel periodo di confronto, la metrica primaria unica è la media su tutte le chiavi valide, comprese le previsioni FLAT, a pari peso per chiave, di `|u_sperimentale − m| − |u_originale − m|`, con `u_originale` ricavato per semidifferenza delle uscite originali. Riportare differenza assoluta e relativa, sensibilità a pari peso per simbolo, contributi per giorno, classe, regime e durata. Separare MAE lordo e netto, bias, Spearman movimento e netto, accuratezza del segno, Brier, calibrazione e matrici di confusione. Distinguere valutazioni su tutti gli eventi dalle sole decisioni direzionali, prima e dopo i filtri.

Intervallo descrittivo al 95% con 10.000 ricampionamenti appaiati per blocchi di due giornate server consecutive, seed 52, mantenendo insieme simboli e durate e documentando sovrapposizioni e dipendenze residue. Se meno di dieci blocchi effettivamente informativi o dipendenza incompatibile, giudizio inconcludente. Se l'intervallo è utilizzabile e interamente negativo, ipotesi supportata nel solo sviluppo. Interamente positivo indica regressione. Se comprende zero, risultato inconcludente. Nessuna scelta di vincitori per singolo sottogruppo. Le modifiche formano una sola configurazione, quindi non attribuire causalmente l'esito a un singolo componente.

**P1.10 — Verifica economica base e stress.** Applicare a entrambe le versioni la stessa politica B preesistente, mantenendo la selezione multiorizzonte e i filtri di EXP-046. Ricostruire separatamente la calibrazione causale di ciascuna versione con le proprie previsioni precedenti, stessi requisiti e finestra mobile di 30 giorni. Nessun trasferimento delle fasce di B al candidato, nessun allentamento dei vincoli. Riconciliare il riferimento storico di 39 piani e 24 operazioni sui 46, −26,42 USD base e −30,91 USD stress, spiegando eventuali differenze. Valutare separatamente i 62 solo ove contratti, conversioni e dati siano verificabili.

Usare il simulatore e gli archivi autorizzati esistenti, libri indipendenti da 10.000 USD, rischio 0,10% per posizione e 0,50% aggregato, massimo cinque posizioni e una per simbolo. Conservare condizioni di ingresso e uscita, stop, sessioni, correlazioni, margine, latenza storica, Bid/Ask, slippage, commissioni e stress originario. Nessun overnight privo di costi verificabili, 24 ore solo predittive. Preferire tick locali. Consentite esclusivamente letture storiche già autorizzate dalla demo dedicata se disponibili senza interferire con MT5 o con le reti. In assenza di percorsi verificabili applicare le regole originali sulle incertezze e riportare il limite senza inventare esecuzioni.

Rapportare separatamente opportunità, motivi di esclusione, piani, esecuzioni, chiusure, LONG/SHORT, giorni attivi, esposizione, lordo, costi, netto contro liquidità e contro B, profit factor, expectancy, win rate, drawdown sull'equity, Sharpe se definibile, concentrazione, incertezze e violazioni di rischio. Zero operazioni significa inattività. Considerare favorevole il solo risultato economico di sviluppo con operazioni verificabili, netto positivo e superiore a B in base e stress, senza violazioni di rischio o incertezze decisive. Riportare separatamente numerosità e robustezza. Nessun profitto attribuito ai segnali teorici e nessuna promozione a paper trading.

### 3. Continuità, verifica finale e STOP

**P1.11 — Monitorare A e B senza interromperle.** All'inizio, durante e alla fine leggere dai log e dagli stati coerenti PID, orari e fusi, checkpoint, versione, AdamW, appresi, pendenti, revisioni, allarmi e sospensioni, latenza, calibrazione ed eventuali simulazioni interne. EXP-051 registra A cp2206 e B cp898 alle 12:53:25 server, mentre il rapporto cita B cp900. Riconciliare gli orari se disponibili. Non ripristinare vecchi checkpoint. Distinguere un salvataggio da un aggiornamento appreso e l'attesa di mercato da un errore.

**Vincolo assoluto di continuità.** Nessun arresto, pausa, riavvio, duplicazione o modifica di MT5, A o B. Non intervenire su moduli in uso, lock, configurazioni, pesi, ottimizzatori, protezioni, soglie o dati operativi. Nessuna scrittura nei percorsi attivi o negli output precedenti. Eseguire la copia a bassa priorità con risorse locali gratuite. Se GPU, RAM, CPU o I/O interferiscono con i processi operativi, ridurre il carico o sospendere esclusivamente la campagna offline. Rispettare eventuali sospensioni automatiche senza eluderle. Nessun microtest, unit test aggiuntivo, script di collaudo separato o ulteriore campagna.

Unica verifica funzionale integrata dalla maturazione alla riconciliazione delle previsioni, dei gradienti, dei checkpoint e dei libri base/stress. Aggiornare questo registro con i risultati degli undici punti, problemi tecnici, esclusioni, comandi riproducibili, intervalli, risorse, hash e prove private. Distinguere esito tecnico, predittivo ed economico. Non dichiarare RISOLTO un obiettivo incompleto. Autorizzati commit e push su `main` del registro e degli adattamenti offline pertinenti e pubblicabili. Verificare SHA remoto, file modificati e stato locale separatamente. Dati, tick, previsioni individuali, checkpoint, log riservati e credenziali rimangono locali.

Nessun ordine demo o reale, paper trading, collegamento live, abilitazione di Algo Trading, spesa, VPS, deploy o intervento su Bradipo. Nessun accesso alle finestre riservate, incluso il test finale dal 1 gennaio 2028 nominale server. Non spegnere, riavviare o sospendere il PC.

**STOP al termine di TRL-047. Lasciare MT5 e le due GRU operative in apprendimento progressivo separato nel rispetto delle protezioni. Nessuna sostituzione di A o B, nessun avvio di TRL-048.**

### EXP-052 | Preregistrazione 2027-01-02T13:58:16.224141+01:00

Ordine 11f2b5c, base c9f547a, una configurazione. Best EXP-046 antecedente a giugno, AdamW ereditato 0.001, seed 27. Un passaggio al giorno sugli esiti maturi del giorno, coorti ordinate, fino a 1200 nuove righe e richiamo floor(n/10) delle etichette (massimo 2040 righe totali). Rotazione per durata e classe sul banco fit verificato. Loss CE + SmoothL1(asinh(u),asinh(m)) + 0.5 media escursioni; clipping globale 1. Diagnostica primo lotto di ogni giorno. Audit a ogni giorno, rollback al precedente accettato e stop aggiornamenti con non finiti o peggioramento aggregato >25%. Giugno aggiornamenti, luglio calibrazione, agosto-15 settembre sviluppo. Due universi separati. Bootstrap descrittivo blocchi di due giorni seed 52, 10000 repliche. Usare simulatore originale e registrare quote indisponibili. Costo simmettrico al segnale e target float64. Nessun accesso al 2028.

- trl047.py ee6e3fa3fd011c5e26ab3950e4121a47df2e2b399b6582e1f77fe7d4c393cc71
- data/trl027/046/best.pt 2fe71294f518bd8f129328ad250acb4a4f08891322d3bcef5033148ca25c56dc
- data/trl027/046/dated.pt d15ddf73421effb89c42aac11d47051bcef89b0bd7b422194544ddd812b7415a
- data/trl027/046/fit.json 5cc2a7487df3bf5af0d82325f17bea44537a7b87bd8ef3c275aa29b9ac210f17
- data/trl027/046/forecast.npz 7606c1561edfd85b317103c403e29a3c04e501f74fc4cffce1d707a1147856d2
- data/trl027/047/memory.pt c3668015d36628a849edb09c263dbb0284d72566389d71af74ae58e36579bd14
- data/trl027/047/cross051.json a6431c968b75f0b27ea229abccce3ae6dd13807ba52160540d4e12b33ef7c443
- data/trl027/046/economics.json 894205b078cda700678efb48cd639482c53ca1dda82ec74e22afee7ee736a093

### TRL-047 / EXP-052 | 2 gennaio 2027 | CONCLUSA, PARZIALE

1. AlbertoPC, E:/EA Tester, profilo Workspace con sandbox Windows per comando. Blob locali di EXPERIMENTS.md, trl045.py, trl046.py coincidenti con c9f547a prima di aggiungere il solo ordine 11f2b5c, blob d27b8b5 verificato. HEAD locale 5f76772. Git fetch bloccato da `cannot open '.git/FETCH_HEAD': Permission denied`. Pubblicazione tramite GitHub senza riscrivere la cronologia.
2. Verificati indice teorico, continuita M5 e scadenza con conferma nominale. Esclusi 13 casi a 1440 minuti dei 62 in sviluppo, identici a cross051.incomplete. Zero ulteriori esclusioni per questa regola, anche su fit e richiamo. I casi non appartengono all'universo di training originario.
3. Movimento firmato dai prezzi e dalla volatilita al segnale in float64. GRU e sette teste esistenti, movimento per semidifferenza delle uscite. Nessuna nuova testa.
4. Costo normalizzato simmetrico riconciliato con spread, slippage e commissione convertita di EXP-046. Uscite LONG u-c e SHORT -u-c prima della calibrazione. Stima al segnale distinta dalle spese di simulazione.
5. Verificata reversibilita asinh/sinh sui target validi, uso di u grezzo per i segnali. Righe al minimo di volatilita 296 e 536 su 46 e 62, celle di input al limite di scala 108616 e 66422. Nessuna esclusione opportunistica. Quantili e segno nei risultati per durata.
6. Loss CE, movimento e escursioni con pesi preregistrati. Diagnostica sui parametri condivisi del primo lotto di ogni giorno. In 107 lotti diagnostici, coseno negativo CE tre volte, movimento ed escursioni zero. Norme, coseni, numerosita e perdite per classe in training.json. Il conflitto SHORT di EXP-051 e una sensibilita di un altro lotto e obiettivo, insufficiente per attribuire causalmente una riduzione dei conflitti.
7. Ricostruite le chiavi del banco fit e verificata uguaglianza di input, contesto, durata e target con il richiamo originale. Audit separato 8192 esempi. Brier 0.713818 a 0.708287, MAE 3.719993 a 3.656729. MAE LONG 4.8290 a 4.6522, FLAT 1.5102 a 1.3547, SHORT 5.0693 a 5.2189. MAE 60m 2.2885 a 2.2708, 120m 3.2058 a 3.1770. B originale finale Brier 0.725170, MAE 3.887583 sullo stesso audit. Nessun superamento del limite di arresto aggregato o valore non finito rilevato.
8. Checkpoint best.pt epoca 38 prefase giugno, schema/scaler verificati e identita delle caratteristiche riconciliata. Sulla RTX 4070 SUPER, 107 giorni, 6659118 etichette nuove, AdamW 21052 a 22505, 1453 aggiornamenti, circa 146 s dal taglio iniziale al termine del training. Picco CUDA allocato campagna 466813952 byte. 77 stati di inizio giornata e sigilli prima degli aggiornamenti. I 62 contribuiscono solo alla valutazione.
9. Risultato primario INCONCLUDENTE. 2852795 chiavi valide sui 46, MAE lordo originale 3.540246 e candidato 3.542857, delta +0.002611 (+0.0738%). A pari peso per simbolo +0.001336. IC descrittivo 95% [-0.003974,+0.009451], 23 blocchi di due giorni. Sei durate migliorano di poco, 1440m peggiora +0.061475. MAE netto 5.472260 a 3.542857, Brier 0.409405 a 0.411328, segno 49.78% a 50.23%. Il miglioramento netto e coerente con il costo esplicito, non conferma l'ipotesi sul movimento. Sui 62, 2979232 chiavi, delta lordo -0.000503 (-0.0161%), IC [-0.004122,+0.003247], 19 blocchi informativi. I sigilli originali dei 46 e gli hash ricostruiti TRL-046 dei 62 coincidono. Le finestre sovrapposte e la dipendenza residua limitano l'interpretazione. Calendario, durate e campioni distinti conservati.
10. Simulatore EXP-046 con calibrazione separata e soglie invariate. Sui 46 riprodotti 39 piani B originale, 37 richieste senza quotazioni nel replay offline. Libri originali B0/B1 verificati, 24 chiusure LONG su 3 giorni, esposizione 5.60 ore, 2 sforamenti del rischio realizzato per scenario. Base lordo -17.84 USD, costi 8.58, netto -26.42, PF 0.616, expectancy -1.10, DD 0.430%. Stress lordo -17.47 USD, costi 13.44, netto -30.91, PF 0.568, expectancy -1.29, DD 0.457%. Candidato 46 zero piani, inattivita. Candidato 62 317 piani contro zero B originale, 317 indisponibilita di tick o conversioni in entrambi gli scenari. Libri base/stress senza operazioni verificate. Gli archivi consultati contengono hash e barre aggregate. Nessuna acquisizione dal terminale in uso. Il replay non replica le esecuzioni del riferimento e il risultato monetario sui 62 e NON VERIFICATO. Rendimento di un portafoglio senza esecuzioni verificabili non utilizzabile per il criterio economico.
11. MT5 PID 1348, A 11964, B 4148. Da 14:58 circa server a 15:03:34. A checkpoint 2597 a 2614, v4467 a 4468, AdamW 36519 a 36520, appresi 21571 a 21600, pendenti 206 a 205, revisioni 1215, ultimo passo 15:02:08. B checkpoint 1169 a 1180, v1313 a 1314, AdamW 22243 a 22244, appresi 20701 a 20751, pendenti 2785 a 2826, revoche 823, ultimo passo 15:01:35. Checkpoint e timestamp precedenti sono letture successive. Avviso diagnostico A over25, B attention nella rilevazione del pannello, halt vuoto. B calibrazione 17581 casi, massimo 2 giorni, zero fasce qualificate e zero simulazioni interne chiuse.

Riproduzione offline dalla radice con OMP_NUM_THREADS=2, OPENBLAS_NUM_THREADS=1, `.venv/Scripts/python.exe -B -u trl047.py`. Output esclusivi in data/trl027/052. audit052.json SHA-256 c110ef63510c30d1842613c8daf77907ed4cb46b20908678ff6ec7b1f12c1f31, states.pt bd9f301cc2e5c32ece51e93b1953cd3614145ec9072939379e229f6d9f4d4090. Tabelle complete in 46.json e 62.json. Nessuna promozione. Test finale 2028 chiuso. STOP TRL-047.

## TRL-048 — Ordine operativo P0 — EXP-053

**2 gennaio 2027 · APPROVATO · APERTO · GO ESECUTIVO PER CODEX LOCALE**

**Verifica economica della candidata EXP-052 sui 108 strumenti con decisioni causali, tick Bid/Ask storici e conversioni verificabili.** Un solo percorso di sviluppo. Nessun riaddestramento, nuova strategia, microtest o interruzione dell'apprendimento di A e B. TRL-047 resta concluso. Questo ordine non anticipa i risultati.

### 1. Stato iniziale e protocollo

**P0.1 — Riallineare Git preservando il lavoro locale.** Su AlbertoPC, `E:\EA Tester`, profilo Workspace (`workspace-write`) e sandbox Windows attiva, verificare ambiente, istruzioni locali, direttive, processi, attività concorrenti, remoto `bobbonauta/trading-research-lab`, branch `main`, HEAD, indice, modifiche e file non tracciati. Base tecnica `1343d667584f4180a6656819fcb2ab40fdf1d264`. Il precedente rapporto indica HEAD locale `5f76772` e accesso negato a `.git/FETCH_HEAD`. Confrontare contenuti locali e blob pubblicati, inclusi registro e moduli offline. Riallineare con strumenti Git ordinari in fast-forward se sicuro, senza sovrascrivere file locali o sostituire moduli in uso. Nessun reset, clean, force push, cambio dei permessi o aggiramento della sandbox. Se il limite persiste, documentare l'errore esatto, proseguire le parti indipendenti sui sorgenti verificati e distinguere HEAD locale, contenuti e pubblicazione remota.

**Origine delle prove.** Leggere EXP-046–052. Riutilizzare `trl047.py`, `trl046.py`, `trl040.py`, `trl041.py`, `trl027_eval.py`, il simulatore e gli archivi esistenti. Verificare hash e provenienza di `data/trl027/052/states.pt`, `audit052.json`, `training.json`, `46.json`, `62.json`, dei riferimenti EXP-046 e delle conversioni. EXP-052 riporta 317 piani della candidata sui 62 aggiuntivi e zero sui 46 originari. Per B originale riporta rispettivamente zero e 39. Il fornitore `Unavailable` restituisce sempre dati assenti. Quei contatori non provano che il broker sia privo di tick.

Prima di misurare nuovi esiti preregistrare qui EXP-053 con versioni, fonti, hash, calendario e fuso server, chiavi, periodo, criteri di ammissione, gestione di lacune e revisioni, costi, capitale, metriche, tolleranze e criteri di giudizio. Luglio 2026 per calibrazione, 1 agosto–15 settembre 2026 inclusi per il confronto di sviluppo. Nessuna apertura delle finestre riservate, incluso il test finale dal 1 gennaio 2028 nominale server. Una sola configurazione, nessuna selezione ex post.

**Ipotesi economica.** Nel portafoglio comune ai 108 strumenti la candidata genera un netto positivo e superiore a B originale e alla liquidità sia in base sia in stress, a parità di regole, capitale e rischio. Misurare separatamente il contributo dei 62 aggiuntivi. Nessun criterio basato sul semplice aumento delle ammissioni.

### 2. Intervento minimo e campagna integrata

**P0.2 — Eliminare la dipendenza dalla disponibilità futura.** Nel percorso offline correggere la selezione in `trl047.simulate` che usa `due[:,k] >= LIMIT` prima della scelta dell'orizzonte. Mantenere separati orario finale noto a priori, calendario, durata nominale, disponibilità dell'esito ed eseguibilità. A ogni M5 scegliere lato e orizzonte usando solo dati disponibili alla decisione. Conservare limiti intraday, esclusione delle 24 ore dall'esecuzione, vincoli e regola di fine periodo basata esclusivamente sull'orario noto. Nessun uso di barre o tick futuri per ammettere, escludere o sostituire un piano. Mantenere `due` per la sola maturazione degli esiti e la calibrazione sui dati precedentemente disponibili. Applicare la correzione a entrambe le versioni. Conservare l'esclusione dei 13 target incompleti dalle metriche predittive senza usarla come veto retroattivo.

**P0.3 — Ricostruire individualmente i 317 piani.** Congelare la sequenza di pesi giornalieri di EXP-052 e i riferimenti di B. Riutilizzare le previsioni originali o, quando mancanti, rigenerarle con la sola inferenza dagli stati di inizio giornata, controllando scaler, identità, sigilli e conteggi. Vietato applicare a date precedenti i pesi di fine replay. Ricostruire le chiavi della selezione pubblicata come riferimento diagnostico. Riconciliare i 317 piani e i 39 del controllo con tutti gli artefatti disponibili. Se esistono solo conteggi, dichiarare il limite di verifica delle identità.

Per modello, simbolo e chiusura M5 registrare versione, lato, orizzonte, punteggio, costo e movimento attesi, motivo di ammissione o esclusione. Confrontare la pubblicazione precedente con la selezione causale, elencando piani invariati, rimossi, aggiunti, cambi di lato o durata e relativa causa. Sigillare le decisioni corrette prima di esaminare le esecuzioni. Non forzare il totale a 317. Tracciare ogni piano originario fino all'esito o al motivo di esclusione. Il risultato principale usa soltanto i piani causali.

**P0.4 — Recuperare i tick storici IC Markets.** Autorizzata la lettura gratuita dello storico dalla sola demo dedicata MT5-TRL, ICMarketsEU-Demo, verificata con le protezioni esistenti. Consultare prima i dati locali e acquisire dalla demo gli intervalli mancanti tramite le funzioni esistenti di lettura tick. Sostituire nel replay offline il fornitore sempre indisponibile con quotazioni effettive. Coprire l'unione delle finestre dei piani precedenti, corretti e di controllo, dall'eventuale prefisso necessario fino al primo tick utile per l'uscita e alle tolleranze del motore. Unire le finestre sovrapposte. Conservare ordine temporale, millisecondi, Bid, Ask, flag e convenzioni server. Riconciliare gli hash precedenti a parità di intervallo e formato. Registrare errori API, risposte vuote, limiti di copertura, ritardi, spread non validi, buchi e revisioni separatamente. Recuperare autonomamente le lacune tecnicamente risolvibili. Nessuna interpolazione, quotazione inventata o sostituzione con barre OHLC.

**P0.5 — Recuperare le conversioni storiche.** Verificare per ogni contratto valuta del profitto e del margine, percorso diretto o incrociato, moltiplicatore, tick size e value, volume minimo, passo e commissioni. Recuperare anche i tick delle coppie di conversione necessari a dimensionamento, margine, ingresso, valorizzazioni, stop e uscita. Riutilizzare `trl041.exchange_quotes` e le regole del simulatore, con ultimo Bid/Ask valido disponibile a quell'istante, verso corretto e anzianità massima di 60 secondi. Nessun cambio futuro o corrente applicato al passato. Separare per piano l'assenza del prezzo dello strumento, della singola gamba valutaria e del percorso di uscita. Il contatore aggregato `missing_ticks` da solo non basta.

**P0.6 — Riprodurre il controllo delle 24 operazioni.** Ricalcolare dai tick i libri originali EXP-046 B0/B1 sui 46, con la convenzione storica originale. Confrontare le 39 chiavi dei piani, i rifiuti, le 24 chiusure LONG, orari, quantità, prezzi, uscite, rischio, costi e saldi per singola operazione. Riferimenti base −26,42 USD e stress −30,91 USD, otto vincite, un percorso incerto e due sforamenti del rischio per scenario. Usare i valori non arrotondati dei libri dove disponibili. Distinguere riproduzione esatta, penalizzazione conservativa, revisione del feed e impossibilità di ricostruzione. Non copiare le esecuzioni dai libri per colmare dati mancanti. Se il controllo non coincide, spiegare gli scarti e completare le parti indipendenti, sospendendo il verdetto economico quando lo scarto è rilevante o inspiegato.

**P0.7 — Backtest della candidata e di B sui 108 strumenti.** Riutilizzare l'unico motore. Mantenere i sette orizzonti predittivi di EXP-052, 24 ore solo diagnostiche. Preservare per ogni modello e universo la calibrazione mobile di 30 giorni, i filtri, le soglie, il ranking e gli spareggi originari. Mantenere distinta la provenienza delle previsioni sui 46 e sui 62. Per ciascun modello e scenario far concorrere cronologicamente i piani dei due gruppi in un unico portafoglio da 10.000 USD con vincoli condivisi. Non sommare due portafogli indipendenti. Riportare anche i risultati per gruppo e il controllo separato sui 46.

Conservare rischio pianificato 0,10% per posizione, 0,50% aggregato, massimo cinque posizioni e una per simbolo, correlazioni, stop, margine, sessioni, latenza e primo tick eseguibile secondo la convenzione storica entro 60 secondi dalla chiusura M5. Nessun overnight. Distinguere tentativi non riempiti, rifiuti verificabili, esecuzioni incerte e percorsi privi di prova. Se una lacuna può cambiare capitale, esposizione o ammissibilità delle operazioni successive, segnalare la dipendenza anche sui risultati a valle. Un libro incompleto non vale come portafoglio verificato.

**P0.8 — Attribuzione.** Per LONG e SHORT, simbolo, categoria, durata e giornata riportare opportunità, piani, ordini interni ammissibili, aperture, chiusure, rifiuti per causa, costi e contributi al risultato. Evidenziare copertura delle quotazioni e delle conversioni, concentrazione e sovrapposizioni. Non sommare i target teorici come rendimenti monetari.

**P0.9 — Risultati e rischio effettivo.** Per ciascun libro riconciliare capitale iniziale e finale, P&L lordo, spread, slippage, commissioni, conversioni e netto senza doppio addebito. Riportare rendimento, equity, drawdown massimo e durata, esposizione, margine, operazioni, giorni attivi, win rate, payoff, expectancy, profit factor, perdita peggiore e Sharpe se definibile. Confrontare rischio pianificato e realizzato per posizione e portafoglio, con importo e motivo di ogni eccedenza. Specificare la frequenza delle valorizzazioni. Zero esecuzioni per inattività e zero per mancanza di dati devono restare distinti. Metriche non definite N.D.

**P0.10 — Robustezza.** Applicare a decisioni e tick identici lo stress previsto, con spread osservato e raddoppio di slippage e commissioni. Ricalcolare gli effetti sul portafoglio e segnalare le differenze di eseguibilità. Quantificare dipendenza da migliori e peggiori giornate, simboli e singoli trade, riportando anche il contributo contabile residuo senza la giornata migliore. Nessun ritocco delle regole. Dichiarare favorevole soltanto lo sviluppo che soddisfa l'ipotesi preregistrata con esecuzioni verificabili, controllo riconciliato, assenza di violazioni del rischio e di incertezze decisive. Riportare separatamente robustezza e numerosità. Dati insufficienti implicano NON VERIFICATO. Nessuna promozione a paper trading o sostituzione delle reti.

### 3. Continuità, conservazione delle prove, verifica finale e STOP

**P1.11 — Monitorare senza interferire.** Prima, durante e dopo la campagna leggere dai registri esistenti stato di MT5, PID, orari e fusi, checkpoint, versioni, AdamW, appresi, pendenti, revoche, latenza, memoria, allarmi e sospensioni di A e B. EXP-052 documenta A cp2614 e B cp1180 alle 15:03:34 server, il rapporto cita anche B cp1184. Verificare se si tratta di letture successive. Distinguere nuovi salvataggi da aggiornamenti effettivi. Nessuna pausa, chiusura, riapertura, duplicazione o modifica di MT5, processi, moduli in uso, configurazioni, selezione dei simboli in uso, lock, pesi, ottimizzatori, protezioni o soglie operative. Non invocare procedure di pulizia che possano interferire col terminale condiviso. Se le letture o il replay contendono risorse, rallentare o sospendere soltanto la campagna offline. Rispettare ogni protezione automatica.

**P1.12 — Conservare localmente i tick.** Fin dalla prima acquisizione riutilizzare l'archivio canonico e salvare incrementalmente le sole finestre nuove verificate, incluse le conversioni. Conservare i tick grezzi in formato senza perdita, con fonte, simbolo, fuso, estremi temporali, conteggio, hash, versione e lacune. Evitare duplicazioni tra finestre senza perdere eventi distinti nello stesso millisecondo. Preservare le versioni precedenti se lo storico cambia. Usare gli stessi dati congelati per controllo, base e stress. Riferire spazio occupato e copertura riutilizzabile. Nessun dato proprietario su GitHub.

**Consegna.** Un solo ciclo integrato e un'unica verifica funzionale finale dalle decisioni ai tick, conversioni, libri e rapporto. Nessun microtest, unit test aggiuntivo, script di collaudo separato, strategia alternativa, nuovo modello, riaddestramento, infrastruttura parallela o ottimizzazione. Consentito il minimo adattamento offline necessario. Documentare qui tutti i dodici esiti, commit, versioni, hash, comandi riproducibili, prove locali e limiti. Indicare quanti dei 317 piani restano validi, quanti diventano operazioni, quanto capitale sarebbe rimasto nei due scenari e quali cifre sono verificabili. Se il saldo non è dimostrabile, motivarlo senza inventarlo.

Autorizzati commit e push su `main` del registro e degli adattamenti offline pertinenti e pubblicabili. Verificare contenuti, SHA remoto e stato locale separatamente. Nessuna pubblicazione di tick, dataset, checkpoint, log riservati o credenziali. Nessun ordine demo o reale, collegamento live, abilitazione di Algo Trading, deploy, spesa, VPS o intervento su Bradipo. Non spegnere, riavviare o sospendere il PC.

**STOP dopo TRL-048. Lasciare PC acceso, MT5 e le due GRU in apprendimento progressivo separato nel rispetto delle protezioni. Non avviare TRL-049.**
