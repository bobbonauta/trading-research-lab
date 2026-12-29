# Trading Research Lab

Trading Research Lab is an independent quantitative research project for proposing falsifiable trading hypotheses, turning them into explicit rules, and evaluating them with reproducible data and deterministic calculations. The aim is to find repeatable evidence, including evidence that rejects a strategy. Profitability is not presumed.

## Current verified state

The canonical local workspace is `E:\EA Tester`; this public repository contains the permanent directives, one experiment register, one deterministic Python engine, and technical tests. Python 3.11.5 is available and the full synthetic/technical suite passes (115 tests). The tick replays also use NumPy (tested with 2.4.6). No external backtest service is required.

Verified Binance Vision Spot daily archives for BTCUSDT and ETHUSDT (2018–2025) exist locally under the ignored `data/` directory. Official checksum files, ZIP integrity, UTC daily grids, and exchange-filter snapshots were verified locally. Raw archives and generated JSON results are not published because redistribution rights for the data and derived files have not been established.

EXP-013 was rejected in development. EXP-014 and EXP-015 were inconclusive for low sample counts. EXP-016 (BTCUSDT) and EXP-017 (the unchanged policy transferred to ETHUSDT) passed their development gates but were inconclusive in 2022–2023 validation because they produced 20 and 21 trades respectively, below the frozen 30-trade floor. Their positive historical returns are descriptive backtest results, not evidence of future profitability. The 2024–2025 final test remains closed. The dedicated MT5 demo has been used for read-only data acquisition. No demo or live orders were sent.

## TRL-026 research monitor

Three hypotheses were screened on five instruments. None qualified for chronological validation. All reported P&L comes from historical simulations. See [the experiment register](EXPERIMENTS.md) for exclusions.

## TRL-030 through TRL-033 energy tick replays

Run `python -B trl030.py 35` through `38` in order with the dedicated USD demo and local TRL-027/029 evidence. For the original 35–37 checkpoint use commit a4ddf69, then the current implementation for 38. The shared local summary checks a common tick fingerprint. A gap over 60 seconds during a trade triggers a conservative penalty and blocks admission. These diagnostic estimates include imputed losses. The comparison reuses historical periods. No strategy qualified.

## TRL-028 and TRL-029 historical research

Run `python -B trl028.py` and `python -B trl028_report.py` in the project environment for the original annual walk-forward study. Add `--trl029` to both commands for the paired replication. This requires the original local checkpoint, the same broker history and the session inventory exported by the demo observer. The replication checks the bar and contract hashes against the baseline. Broker history can change. Keep the original evidence if a comparison fails.

The new signal window accepts scheduled breaks between 24 observed H1 bars. Missing tradable hours invalidate the window. Execution and training labels still require uninterrupted hours. Current weekly sessions cannot establish historical holiday schedules. These are historical simulations with annual statistical learning. No orders are sent. Local terminal configuration and broker archives stay outside Git.

## TRL-038 continuous research

Open the dedicated MT5-TRL portable demo with algorithmic trading disabled. Use PowerShell from the canonical workspace and keep the first process running.

```powershell
Set-Location -LiteralPath 'E:\EA Tester'
.\.venv\Scripts\python.exe -B lab.py
```

Stop with Ctrl+C or run this command from another PowerShell window in the same folder.

```powershell
.\.venv\Scripts\python.exe -B lab.py --stop
```

Wait for FERMO before closing. Reopen with the original start command. The process uses an exclusive lock, sealed local forecasts and two rotating checkpoints under data/trl027/043. Allow time for MT5 synchronization. Never load checkpoints from untrusted sources. No Windows service, startup task or order submission. The observer displays nominal server time. Its last prediction can be older than the current bar.

The approved development interval ends before 2027 nominal server time. The process then waits without training. It recovers pending outcomes after downtime during the approved interval and never invents missed forecasts. EXP-041 remains frozen. EXP-042 supplies the starting optimizer and weights. Scores compare original and adaptive outputs on matched observations. See EXP-043 for limits, data revisions and suspension rules.

## TRL-036 incremental research

Run `lab.py --exp041` with the project Python environment. Each invocation checks closed daily increments in the dedicated demo archive under an exclusive lock. Acquisition stops before January 2027. These December bars are quarantined. The working GRU resumes AdamW from the EXP-039 best snapshot, advancing on mature June development labels only. The atomic local learner stores its own daily cursor, per-symbol timestamps and pre-update losses. A failed day restarts from the last committed day. Once June is consumed the training path is idle until a further eligible period is authorized. No daemon, automatic promotion or orders.

The working snapshot is local to data/trl027/039/learner-v4.pt. On new eligible days, the learner checks the fit history and every consumed day by symbol, including sequence values, timestamps, labels and masks. M5 is fetched again from the dedicated terminal. June minutes missing from the original archive are pinned in non-overlapping daily files. A revised consumed prefix blocks training. An idle launch does not audit old inputs. No eligibility extends beyond June 2026.

For the EXP-041 reproducibility check only, start from the original EXP-039 archive without an existing v4 working state. Never remove an existing checkpoint. Run these commands sequentially with the dedicated demo, no concurrent writers and the project Python activated.

```powershell
python -B -c "from trl035 import *; assert not STATE.exists(); advance(MON+15*DAY)"
python -B -c "from trl035 import *; d=prepare(INC); s=advance(prepared=d); r=advance(prepared=d,reference=True); assert s['stream']==r['stream'] and all(torch.equal(z,r['net'][k]) for k,z in s['net'].items()) and all(torch.equal(z,r['opt']['state'][k][n]) for k,a in s['opt']['state'].items() for n,z in a.items())"
python -B -c "from trl035 import *; h=digest(STATE.read_bytes()); advance(); assert digest(STATE.read_bytes())==h"
```

## TRL-034 shared recurrent model (EXP-039)

Run `python trl027_audit.py` in the project environment to count M5 gaps against the optional current weekly session export. Use `--update` for separate closed daily increments following the frozen archive and `--preflight` for prospective date coverage. These checks do not change the frozen model or start a validation. Historical closures cannot be inferred from the current schedule alone.

Run `.\.venv\Scripts\python.exe -B lab.py --exp039` from the workspace with the dedicated USD demo, MetaTrader5 Python package, NumPy, psutil and PyTorch 2.8 CUDA 12.8. The launcher uses the dedicated local session inventory and EXP-030 archive, checks the input fingerprint and resumes compatible checkpoints. Use `lab.py --exp030` for the archived diagnostic replay only. A changed input fingerprint invalidates resume. The historical increment ends in June 2026. July calibration and August through September 15 diagnostics are excluded from updates. Local evidence stays in `data/trl027/039`. The historical snapshot remains local. Ctrl+C during training requests a checkpoint after the current batch. Resume by running the same command. Keep the same source bytes and catalog. Only load checkpoints produced locally. No background service runs.

The original EXP-030 GRU abstained in the internal check. Validation and the final test remain closed. Local evidence under `data/trl027` includes catalog.json, diagnostics.csv, summary.json and per-scenario books. The replay uses nominal server times and observed quotes. Commission and margin assumptions require independent verification. An incomplete path incurs a conservative loss and prevents promotion.

[TRL_Observer.mq5](TRL_Observer.mq5) v2 reads historical snapshots on any chart of the dedicated demo. It contains no order functions. Its session export requires the updated EA to be loaded. The old H1 monitor remains available in commit 5074d97.

## Engine scope

The engine evaluates completed-bar signals and executes no earlier than the next bar open. It supports the original SMA crossover, fixed research strategies, and the frozen adaptive volatility-expansion breakout used by EXP-016/017. The adaptive policy is long-only and cash-only: it recalculates an efficiency-ratio/EMA regime and a true-range expansion condition from observed bars, with fixed commissions, spread, slippage, quantity constraints, benchmark comparison, accounting reconciliation, and terminal liquidation.

The calculations assume full fills at the modeled price. The tick model checks initial margin. The simulations do not capture partial fills, order-book liquidity, dividends or corporate-action adjustments, broker-specific sessions, or live execution. Synthetic fixtures remain separate from market-data results.

## Research workflow

The intended chain is:

**Hypothesis → Formal strategy specification → Verified data → Deterministic backtest → Chronological out-of-sample validation → Robustness checks → Selection → Authorized paper trading → Evaluation.**

The first complete market experiment should reuse one canonical data source, one engine, and this single experiment register. Components that do not yet exist are requirements, not claims of current capability.

## Methodology

- State a falsifiable economic hypothesis and a comparable baseline before examining results.
- Choose the instrument and data source before evaluating strategy performance. Record source, interval, timestamps, timezone, sessions, adjustments, gaps, and a file hash where applicable.
- Freeze the market, timeframe, entry and exit rules, sizing, risk limits, costs, benchmark, and evaluation criteria before the final test.
- Use only information available at decision time. Generate signals on closed bars and execute no earlier than the next bar. Record assumptions for spreads, commissions, slippage, gaps, and unfilled orders.
- Keep development, validation, and final test periods chronological. Use a 60/20/20 split only when the verified sample is large enough; do not repeatedly tune on the final period.
- Compare results with a compatible benchmark. Report costs, risk, exposure, drawdown, trade counts, limitations, and negative outcomes. Do not infer future returns from historical performance.
- Use deterministic code for numerical results. Any synthetic checks must be identified as synthetic and kept separate from market-data results.
- Paper trading requires a frozen candidate, documented risk limits, and a separate explicit authorization. Research authorization does not permit live trading.

## EXP-001 and later experiments

EXP-001 records the original SMA(20)/SMA(100) proposal. Subsequent experiments use the same deterministic engine and chronological development/validation gates. EXP-016 was the BTCUSDT volatility-expansion candidate and EXP-017 tests the identical frozen policy on ETHUSDT; both remain inconclusive outside sample-size requirements. The complete protocols, metrics, hashes, and limitations are recorded in [EXPERIMENTS.md](./EXPERIMENTS.md).

See [EXPERIMENTS.md](./EXPERIMENTS.md) for its recorded state and [test_backtest.py](./test_backtest.py) for synthetic technical checks.

## Data, security, and licensing

Do not commit credentials, personal configuration, local caches, virtual environments, or market data whose redistribution rights have not been verified. The root .gitignore excludes common secret files, local environments, caches, temporary files, and raw tabular market data by default. Record data provenance and rights before adding any data to the public repository.

No software license has been selected. No LICENSE file is included; the owner must choose a license before granting reuse rights.

## Project directives

The permanent operating and scientific rules are in [TRADING_RESEARCH_LAB_DIRETTIVE_PERMANENTI.md](./TRADING_RESEARCH_LAB_DIRETTIVE_PERMANENTI.md). They govern scope, data handling, validation, risk, authorization, and reporting.
