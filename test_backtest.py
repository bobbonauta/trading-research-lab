"""Synthetic checks for data ingestion, accounting, metrics, and causal strategy rules."""
import csv
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from backtest import (
    Bar,
    BASE_COSTS,
    CostModel,
    ForexCostModel,
    ForexTick,
    execute_eurusd_ticks,
    QuantityConstraints,
    _trade_distribution,
    SignalDecision,
    compute_window_metrics,
    load_binance_quantity_constraints,
    load_binance_vision_klines,
    make_exp_strategy_policy,
    make_trl009_policy,
    parse_binance_kline_row,
    run_backtest,
    run_buy_and_hold,
    _trade_duration_summary,
    _trl009_weekly_history_gap,
    _trl009_accounting_reconciliation,
    _trl009_development_gates,
    _cash_accounting_reconciliation,
)


ZERO_COSTS = CostModel(0, 0, 0)
BTC_LIKE = QuantityConstraints(0.0001, 0.0001, 10, 5)


def make_bars(closes, opens=None):
    opens = list(closes if opens is None else opens)
    first = date(2020, 1, 1)
    return [
        Bar((first + timedelta(days=i)).isoformat(), op, max(op, close) + 1, min(op, close) - 1, close)
        for i, (op, close) in enumerate(zip(opens, closes))
    ]


def make_kline_row(
    session, *, unit, interval="1d", hour=0, open_price="100", high="102", low="99", close="101",
    quote_volume="1250.0",
):
    opened = datetime.combine(session, datetime.min.time(), tzinfo=timezone.utc) + timedelta(hours=hour)
    open_ts = int(opened.timestamp()) * unit
    interval_seconds = 86_400 if interval == "1d" else 14_400
    close_ts = open_ts + interval_seconds * unit - 1
    return [
        str(open_ts), open_price, high, low, close, "12.5", str(close_ts),
        quote_volume, "42", "6.0", "600.0", "0",
    ]


def make_h4_bars(closes, *, opens=None, highs=None, lows=None, quote_volumes=None, first=datetime(2020, 1, 1, tzinfo=timezone.utc)):
    opens = list(closes if opens is None else opens)
    highs = list(highs) if highs is not None else [max(op, close) + 1 for op, close in zip(opens, closes)]
    lows = list(lows) if lows is not None else [min(op, close) - 1 for op, close in zip(opens, closes)]
    quote_volumes = list(quote_volumes if quote_volumes is not None else [100.0] * len(closes))
    bars = []
    for i, (op, high, low, close, volume) in enumerate(zip(opens, highs, lows, closes, quote_volumes)):
        opened = first + timedelta(hours=4 * i)
        closed = opened + timedelta(hours=4) - timedelta(milliseconds=1)
        bars.append(Bar(
            opened.isoformat(timespec="seconds").replace("+00:00", "Z"),
            float(op), float(high), float(low), float(close), float(volume),
            closed.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        ))
    return bars


def make_fx_bars(candles, *, first=datetime(2020, 1, 1, tzinfo=timezone.utc)):
    bars = []
    for index, (opened, high, low, closed) in enumerate(candles):
        timestamp = first + timedelta(hours=index)
        close_time = timestamp + timedelta(hours=1)
        bars.append(Bar(
            timestamp.isoformat(timespec="seconds").replace("+00:00", "Z"),
            opened, high, low, closed,
            close_time=close_time.isoformat(timespec="seconds").replace("+00:00", "Z"),
        ))
    return tuple(bars)


def write_fixture_dataset(root: Path, rows, *, symbol="BTCUSDT", interval="1d", archive_month="2025-01"):
    root.mkdir(parents=True, exist_ok=True)
    name = f"{symbol}-{interval}-{archive_month}.zip"
    csv_name = f"{symbol}-{interval}-{archive_month}.csv"
    buffer = io.StringIO(newline="")
    csv.writer(buffer, lineterminator="\n").writerows(rows)
    zip_path = root / name
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(csv_name, buffer.getvalue())
    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    (root / f"{name}.CHECKSUM").write_text(f"{digest}  {name}\n", encoding="utf-8")
    (root / "download_manifest.json").write_text(json.dumps({
        "verified_archive_count": 1,
        "expected_archive_count": 1,
        "archives": [{"file": name, "sha256": digest}],
    }), encoding="utf-8")


class EurusdTickTests(unittest.TestCase):
    t = datetime(2020, 1, 8, 20, tzinfo=timezone.utc)

    def quote(self, minute, bid, ask, continuous=True):
        return ForexTick(self.t + timedelta(minutes=minute), bid, ask, continuous)

    def execute(self, quotes, **changes):
        args = dict(signal_close=self.t, exit_close=self.t + timedelta(hours=1),
                    side="BUY", quantity=10000, stop=1.099, costs=ForexCostModel(0, .3, 3.5),
                    rules=QuantityConstraints(1000, 1000), tick_size=.00001, min_stop_ticks=5,
                    max_gap=timedelta(minutes=30), equity_usd=10000, leverage=10, rollovers=())
        return execute_eurusd_ticks(quotes, **(args | changes))

    def test_mt5_binary_precision_only(self):
        tick = ForexTick.from_mt5(self.t, 1.1000000000000003, 1.10001, digits=5, continuous=True)
        self.assertEqual(tick.bid, 1.1)
        with self.assertRaisesRegex(ValueError, "precision"):
            ForexTick.from_mt5(self.t, 1.100001, 1.10001, digits=5, continuous=True)

    def test_confirmed_zero_spread_never_allows_crossed_quotes(self):
        first = self.quote(0, 1.1, 1.1)
        stop = self.quote(1, 1.098, 1.098)
        with self.assertRaisesRegex(ValueError, "unconfirmed"):
            self.execute([first, stop])
        trade = self.execute([first, stop], zero_spread_confirmed=True)
        self.assertAlmostEqual(trade.net_pnl, -21.3)
        with self.assertRaisesRegex(ValueError, "invalid Bid/Ask"):
            self.execute([first, self.quote(1, 1.098, 1.097)], zero_spread_confirmed=True)

    def test_long_spread_once_and_rollover_boundary(self):
        quotes = [self.quote(0, 1.1, 1.1002), self.quote(30, 1.101, 1.1015),
                  self.quote(60, 1.102, 1.1024)]
        trade = self.execute(quotes, rollovers=[(q.at, cost, 0) for q, cost in zip(quotes, (99, 3, 9))])
        self.assertEqual((trade.entry.fill_price, trade.exit.fill_price), (1.10023, 1.10197))
        self.assertAlmostEqual(trade.financing_cost, 1.2)
        self.assertAlmostEqual(trade.net_pnl, 17.4 - .7 - 1.2)
        self.assertEqual(trade.exit.reason, "tick_exit")

    def test_short_ask_stop_with_credit(self):
        quotes = [self.quote(1, 1.1, 1.1001), self.quote(2, 1.1008, 1.1013)]
        trade = self.execute(quotes, side="SELL", stop=1.101, rollovers=[(quotes[1].at, 10, -2)])
        self.assertEqual(trade.exit.reason, "tick_stop")
        self.assertEqual(trade.exit.fill_price, 1.10133)
        self.assertAlmostEqual(trade.net_pnl, -13.6 - .7 + .2)

    def test_trailing_ratchets_using_liquidation_side(self):
        long = [self.quote(i, p, p+.0001) for i,p in enumerate([1.1,1.102,1.1014,1.101])]
        short = [self.quote(i, round(p-.0001,5), p) for i,p in enumerate([1.1,1.098,1.0986,1.099])]
        for path, side, stop in [(long, "BUY", 1.099), (short, "SELL", 1.101)]:
            trade = self.execute(path, side=side, stop=stop, trailing_ticks=100)
            self.assertEqual(trade.exit.fill_session, path[-1].at.isoformat())
            self.assertEqual(trade.exit.reason, "tick_stop")
            with self.assertRaisesRegex(ValueError, "incomplete"):
                self.execute(path, side=side, stop=stop)

    def test_long_gaps_through_stop(self):
        trade = self.execute([self.quote(0, 1.1, 1.1002), self.quote(1, 1.098, 1.0991)])
        self.assertEqual(trade.exit.fill_price, 1.09797)
        self.assertAlmostEqual(trade.net_pnl, -23.3)

    def test_reject_invalid_coverage_or_contract(self):
        first = self.quote(0, 1.1, 1.1002)
        stop = self.quote(1, 1.098, 1.099)
        for bad in (first, self.quote(-1, 1.1, 1.1002), self.quote(31, 1.098, 1.099),
                    self.quote(1, 1.098, 1.099, False), self.quote(1, 1.098, 1.098),
                    self.quote(1, 1.098, 1.097), self.quote(1, 1.098001, 1.099)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.execute([first, bad, self.quote(2, 1.098, 1.099)])
        for change in (dict(costs=ForexCostModel(1, .3, 3.5)), dict(quantity=1500),
                       dict(stop=1.09999), dict(equity_usd=100), dict(stop=1.1001)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.execute([first, stop], **change)
        with self.assertRaises(ValueError):
            self.execute([first])

    def test_short_exit_and_margin_mark_use_current_ask(self):
        quotes = [self.quote(0, 1.1, 1.1001), self.quote(30, 1.1, 1.1008),
                  self.quote(60, 1.099, 1.0994)]
        trade = self.execute(quotes, side="SELL", stop=1.101)
        self.assertAlmostEqual(trade.net_pnl, 5.4 - .7)
        with self.assertRaisesRegex(ValueError, "margin"):
            self.execute(quotes, side="SELL", stop=1.101, equity_usd=1105)

    def test_missing_entry_and_unordered_rollovers(self):
        quotes = [self.quote(0, 1.1, 1.1001, False), self.quote(1, 1.098, 1.099)]
        with self.assertRaisesRegex(ValueError, "coverage"):
            self.execute(quotes)
        with self.assertRaisesRegex(ValueError, "rollover"):
            self.execute(quotes, rollovers=[(self.t, 1, 1)] * 2)


class BacktestTests(unittest.TestCase):
    def test_forex_cost_accounting_reconciles_bid_ask_slippage_and_commissions(self):
        bars = (
            Bar("2020-01-01T00:00:00Z", 1.1000, 1.1005, 1.0995, 1.1001, close_time="2020-01-01T01:00:00Z"),
            Bar("2020-01-01T01:00:00Z", 1.1000, 1.1010, 1.0998, 1.1005, close_time="2020-01-01T02:00:00Z"),
            Bar("2020-01-01T02:00:00Z", 1.1010, 1.1015, 1.1008, 1.1012, close_time="2020-01-01T03:00:00Z"),
        )
        costs = ForexCostModel(1.0, 0.3, 3.50)

        def policy(history, in_position, bars_held):
            if not in_position and history[-1].session == bars[0].session:
                return SignalDecision("BUY", "exp007_channel_breakout")
            if in_position and history[-1].session == bars[1].session:
                return SignalDecision("SELL", "exp007_channel_exit")
            return None

        result = run_backtest(
            bars, initial_capital=10_000, costs=costs,
            constraints=QuantityConstraints(1000, 1000), signal_policy=policy,
            expected_interval_seconds=3600,
        )
        entry, exit_fill = result.fills
        self.assertEqual((entry.side, exit_fill.side), ("BUY", "SELL"))
        self.assertEqual(entry.quantity, 9000)
        self.assertEqual(entry.reference_price, 1.1000)
        self.assertAlmostEqual(entry.fill_price, 1.10013, places=10)
        self.assertAlmostEqual(exit_fill.reference_price, 1.1010, places=10)
        self.assertAlmostEqual(exit_fill.fill_price, 1.10097, places=10)
        self.assertAlmostEqual(entry.commission, 0.315, places=10)
        self.assertAlmostEqual(exit_fill.commission, 0.315, places=10)
        self.assertAlmostEqual(result.total_costs, 2.07, places=8)
        self.assertAlmostEqual(result.trades[0].gross_pnl, 9.0, places=8)
        self.assertAlmostEqual(result.trades[0].net_pnl, 6.93, places=8)
        self.assertAlmostEqual(result.final_capital, 10_006.93, places=7)

    def test_fully_funded_long_reconciliation_allows_liquidation_costs_over_gross_notional(self):
        bars = make_fx_bars([(1.25, 1.2505, 1.2495, 1.25)] * 3)
        costs = ForexCostModel(1.0, 0.3, 3.50)

        def policy(history, position, bars_held):
            if history[-1].session == bars[0].session and not position:
                return SignalDecision("BUY", "exp007_channel_breakout")
            return None

        result = run_backtest(
            bars, initial_capital=10_001.35, costs=costs,
            constraints=QuantityConstraints(1000, 1000), signal_policy=policy,
            expected_interval_seconds=3600,
        )
        reconciliation = _trl009_accounting_reconciliation(result, bars)
        self.assertGreater(reconciliation["maximum_mark_to_market_exposure_fraction"], 1.0)
        self.assertTrue(reconciliation["checks"]["cash_balance_never_negative"])
        self.assertTrue(reconciliation["checks"]["short_exposure_within_1_to_1"])
        self.assertTrue(reconciliation["passed"])

    def test_short_accounting_caps_notional_and_charges_elapsed_financing(self):
        bars = make_fx_bars((
            (1.1000, 1.1010, 1.0990, 1.1000),
            (1.1000, 1.1010, 1.0985, 1.0990),
            (1.0980, 1.1000, 1.0970, 1.0980),
        ))
        costs = ForexCostModel(1.0, 0.3, 3.50)

        def policy(history, position, bars_held):
            if history[-1].session == bars[0].session and position is None:
                return SignalDecision("SELL", "exp010_short_weak")
            if history[-1].session == bars[1].session and position == "SELL":
                return SignalDecision("EXIT", "exp010_opposite_signal_exit")
            return None

        result = run_backtest(
            bars, initial_capital=10_000, costs=costs,
            constraints=QuantityConstraints(1000, 1000), signal_policy=policy,
            expected_interval_seconds=3600, allow_short=True,
            max_notional_fraction=0.5, financing_annual_rate=0.05,
        )
        entry, exit_fill = result.fills
        trade = result.trades[0]
        self.assertEqual((entry.side, exit_fill.side), ("SELL", "BUY"))
        self.assertEqual(entry.quantity, 4000)
        self.assertAlmostEqual(trade.gross_pnl, 8.0, places=8)
        expected_financing = 4000 * 1.1 * 0.05 / (365 * 24)
        self.assertAlmostEqual(trade.financing_cost, expected_financing, places=8)
        self.assertAlmostEqual(result.final_capital, 10_000 + trade.net_pnl, places=7)
        self.assertAlmostEqual(result.total_costs, sum((
            abs(entry.fill_price - entry.reference_price) * entry.quantity + entry.commission,
            abs(exit_fill.fill_price - exit_fill.reference_price) * exit_fill.quantity + exit_fill.commission,
            expected_financing,
        )), places=8)
        self.assertLessEqual(max(abs(point.quantity) * 1.101 / point.equity for point in result.equity_curve), 0.5)
        self.assertTrue(_trl009_accounting_reconciliation(result, bars)["passed"])

    def test_trl009_development_gate_requires_accounting_and_all_economic_thresholds(self):
        base = {"trade_count": 30, "net_return_pct": 1.0, "profit_factor": 1.2, "max_drawdown_pct": 2.0}
        stress = {"trade_count": 30, "net_return_pct": 0.5, "profit_factor": 1.1, "max_drawdown_pct": 3.0}
        benchmarks = {
            direction: {"metrics": {"max_drawdown_pct": 5.0}}
            for direction in ("long", "short")
        }
        passed = _trl009_development_gates(base, stress, benchmarks, accounting_verified=True)
        self.assertTrue(passed["eligible_for_validation"])
        failed_accounting = _trl009_development_gates(base, stress, benchmarks, accounting_verified=False)
        self.assertFalse(failed_accounting["eligible_for_validation"])
        self.assertFalse(failed_accounting["gates"]["technical_accounting_reconciliation_passes_both_cost_scenarios"])

    def test_intrabar_stop_wins_when_stop_and_target_share_one_bar(self):
        bars = make_fx_bars((
            (1.1000, 1.1010, 1.0990, 1.1000),
            (1.1000, 1.1020, 1.0980, 1.1005),
            (1.1005, 1.1010, 1.1000, 1.1005),
        ))

        def policy(history, position, bars_held):
            if history[-1].session == bars[0].session and position is False:
                return SignalDecision(
                    "BUY", "exp010_long_weak", stop_distance=0.001,
                    target_distance=0.001, stop_reason="exp010_stop_loss",
                    target_reason="exp010_take_profit",
                )
            return None

        result = run_backtest(
            bars, initial_capital=10_000, costs=ForexCostModel(0, 0, 0),
            constraints=QuantityConstraints(1000, 1000), signal_policy=policy,
            expected_interval_seconds=3600, risk_fraction=0.005,
            max_notional_fraction=0.5,
        )
        self.assertEqual([fill.side for fill in result.fills], ["BUY", "SELL"])
        self.assertAlmostEqual(result.fills[-1].reference_price, 1.099, places=12)
        self.assertEqual(result.fills[-1].reason, "exp010_stop_loss")

    def test_gap_through_stop_fills_at_first_observed_open(self):
        bars = make_fx_bars((
            (1.1000, 1.1010, 1.0990, 1.1000),
            (1.1000, 1.1005, 1.0995, 1.1000),
            (1.0950, 1.0960, 1.0900, 1.0920),
        ))

        def policy(history, position, bars_held):
            if history[-1].session == bars[0].session and position is False:
                return SignalDecision("BUY", "exp010_long_weak", stop_distance=0.001)
            return None

        result = run_backtest(
            bars, initial_capital=10_000, costs=ForexCostModel(0, 0, 0),
            constraints=QuantityConstraints(1000, 1000), signal_policy=policy,
            expected_interval_seconds=3600, risk_fraction=0.005,
            max_notional_fraction=0.5,
        )
        self.assertEqual(result.fills[-1].reference_price, 1.095)
        self.assertEqual(result.fills[-1].reason, "exp010_stop_loss")

    def test_short_stop_uses_modeled_ask_and_costed_cover_fill(self):
        bars = make_fx_bars((
            (1.1000, 1.1010, 1.0990, 1.1000),
            (1.1000, 1.1015, 1.0998, 1.1005),
            (1.1005, 1.1010, 1.1000, 1.1005),
        ))

        def policy(history, position, bars_held):
            if history[-1].session == bars[0].session and position is None:
                return SignalDecision(
                    "SELL", "exp010_short_weak", stop_distance=0.001,
                    target_distance=0.001, stop_reason="exp010_stop_loss",
                    target_reason="exp010_take_profit",
                )
            return None

        result = run_backtest(
            bars, initial_capital=10_000, costs=ForexCostModel(1.0, 0.3, 3.50),
            constraints=QuantityConstraints(1000, 1000), signal_policy=policy,
            expected_interval_seconds=3600, allow_short=True,
            risk_fraction=0.005, max_notional_fraction=0.5,
        )
        self.assertEqual([fill.side for fill in result.fills], ["SELL", "BUY"])
        self.assertEqual(result.fills[-1].reason, "exp010_stop_loss")
        self.assertAlmostEqual(result.fills[-1].reference_price, 1.10087, places=10)
        self.assertAlmostEqual(result.fills[-1].fill_price, 1.10100, places=10)

    def test_limit_target_fills_at_target_without_favorable_improvement(self):
        bars = make_fx_bars((
            (1.1000, 1.1010, 1.0990, 1.1000),
            (1.1005, 1.1030, 1.1000, 1.1020),
            (1.1020, 1.1030, 1.1010, 1.1020),
        ))

        def policy(history, position, bars_held):
            if history[-1].session == bars[0].session and position is False:
                return SignalDecision(
                    "BUY", "exp010_long_weak", stop_distance=0.01,
                    target_distance=0.001, stop_reason="exp010_stop_loss",
                    target_reason="exp010_take_profit",
                )
            return None

        result = run_backtest(
            bars, initial_capital=10_000, costs=ForexCostModel(0.0, 3.0, 0.0),
            constraints=QuantityConstraints(1000, 1000), signal_policy=policy,
            expected_interval_seconds=3600, risk_fraction=0.005,
            max_notional_fraction=0.5,
        )
        exit_fill = result.fills[-1]
        self.assertEqual(exit_fill.execution_type, "limit")
        self.assertEqual(exit_fill.reason, "exp010_take_profit")
        self.assertAlmostEqual(exit_fill.reference_price, 1.1018, places=10)
        self.assertAlmostEqual(exit_fill.fill_price, 1.1018, places=10)

    def test_weekend_gap_retains_signal_history_and_dst_windows_are_recognized(self):
        bars = (
            Bar("2020-01-03T21:00:00Z", 1.1, 1.101, 1.099, 1.1),
            Bar("2020-01-05T22:00:00Z", 1.1, 1.101, 1.099, 1.1),
            Bar("2020-01-05T23:00:00Z", 1.1, 1.101, 1.099, 1.1),
            Bar("2020-01-06T00:00:00Z", 1.1, 1.101, 1.099, 1.1),
        )
        histories = []

        def policy(history, position, bars_held):
            histories.append(tuple(item.session for item in history))
            return None

        run_backtest(
            bars, initial_capital=10_000, costs=ForexCostModel(0, 0, 0),
            signal_policy=policy, expected_interval_seconds=3600,
            known_market_closure=_trl009_weekly_history_gap,
            signal_history_limit=256,
        )
        self.assertEqual(len(histories[1]), 2)
        self.assertEqual(len(histories[2]), 3)
        utc = timezone.utc
        self.assertTrue(_trl009_weekly_history_gap(
            datetime(2020, 3, 6, 21, tzinfo=utc), datetime(2020, 3, 8, 21, tzinfo=utc),
        ))
        self.assertTrue(_trl009_weekly_history_gap(
            datetime(2020, 10, 30, 20, tzinfo=utc), datetime(2020, 11, 1, 22, tzinfo=utc),
        ))

    def test_exp010_flat_history_does_not_emit_a_composite_entry(self):
        bars = make_fx_bars([(1.1000, 1.1005, 1.0995, 1.1000)] * 260)
        for management in ("A", "B"):
            policy = make_trl009_policy("EXP-010", {"management": management})
            decision = None
            for index in range(len(bars) - 1):
                decision = policy(bars[: index + 1], None, 0)
            self.assertIsNone(decision)

    def test_exp010_recursive_indicators_keep_warmup_across_nonweekly_gap(self):
        bars = list(make_fx_bars([(1.1000, 1.1005, 1.0995, 1.1000)] * 250))
        gap_index = 150
        for index in range(gap_index, len(bars)):
            bar = bars[index]
            stamp = datetime.fromisoformat(bar.session.replace("Z", "+00:00")) + timedelta(hours=1)
            bars[index] = Bar(
                stamp.isoformat().replace("+00:00", "Z"),
                bar.open, bar.high, bar.low, bar.close, bar.quote_volume, bar.close_time,
            )
        policy = make_trl009_policy("EXP-010", {"management": "A"})
        for index in range(len(bars)):
            policy(bars[: index + 1], None, 0)
        diagnostics = policy.indicator_diagnostics()
        self.assertEqual(diagnostics["signal_eligible_bars"], 250)
        self.assertEqual(diagnostics["ema200_ready"], 51)
        self.assertEqual(diagnostics["macd_main_and_signal_ready"], 217)

    def test_exp011_london_range_breakout_uses_completed_local_hours(self):
        start = datetime(2020, 1, 6, tzinfo=timezone.utc)
        rows = [(1.1000, 1.1020, 1.0980, 1.1000)] * 8
        rows.append((1.1010, 1.1040, 1.1005, 1.1030))
        bars = make_fx_bars(rows, first=start)
        policy = make_trl009_policy("EXP-011", {"session": "LONDON"})
        decision = policy(bars, None, 0)
        self.assertEqual(decision.action, "BUY")
        self.assertEqual(decision.reason, "exp011_london_breakout")
        self.assertEqual(decision.stop_price, 1.0980)

    def test_exp011_new_york_uses_completed_london_range_and_skips_incomplete_dates(self):
        start = datetime(2020, 1, 6, tzinfo=timezone.utc)
        rows = [(1.1000, 1.1010, 1.0990, 1.1000)] * 14
        for hour in range(8, 12):
            rows[hour] = (1.1000, 1.1020, 1.0980, 1.1000)
        rows[13] = (1.1010, 1.1040, 1.1005, 1.1030)
        bars = make_fx_bars(rows, first=start)
        policy = make_trl009_policy("EXP-011", {"session": "NEW_YORK"})
        decision = policy(bars, None, 0)
        self.assertEqual(decision.action, "BUY")
        self.assertEqual(decision.reason, "exp011_ny_breakout")
        self.assertAlmostEqual(decision.stop_price, 1.0980)

        incomplete = bars[:10] + bars[11:]
        incomplete_policy = make_trl009_policy("EXP-011", {"session": "NEW_YORK"})
        self.assertIsNone(incomplete_policy(incomplete, None, 0))

    def test_exp012_reversal_uses_prior_volatility_and_shock_bar_midpoint(self):
        rows = [(1.1000, 1.1005, 1.0995, 1.1000)] * 49
        rows.append((1.1050, 1.1050, 1.1000, 1.1005))
        bars = make_fx_bars(rows)
        policy = make_trl009_policy("EXP-012", {"shock_multiple": 2.0})
        decision = policy(bars, None, 0)
        self.assertEqual(decision.action, "BUY")
        self.assertEqual(decision.reason, "exp012_shock_reversal")
        self.assertAlmostEqual(decision.stop_distance, 0.0015, places=10)
        self.assertAlmostEqual(decision.target_price, 1.1025, places=10)
        stricter = make_trl009_policy("EXP-012", {"shock_multiple": 3.0})
        self.assertIsNotNone(stricter(bars, None, 0))

    def test_history_limit_keeps_full_causal_prefix_for_first_validation_signal(self):
        first = datetime(2020, 1, 1, tzinfo=timezone.utc)
        prefix = make_fx_bars([(1.1, 1.101, 1.099, 1.1)] * 300, first=first)
        validation = make_fx_bars(
            [(1.1, 1.101, 1.099, 1.1), (1.1, 1.101, 1.099, 1.1)],
            first=first + timedelta(hours=300),
        )
        history_sizes = []

        def policy(history, position, bars_held):
            history_sizes.append(len(history))
            return None

        run_backtest(
            validation, initial_capital=10_000, costs=ForexCostModel(0, 0, 0),
            signal_policy=policy, signal_history=prefix,
            expected_interval_seconds=3600, signal_history_limit=256,
        )
        self.assertEqual(history_sizes, [301])

    def test_gap_cancels_pending_order_and_preserves_observed_signal_history(self):
        bars = (
            Bar("2020-01-01T00:00:00Z", 1.1, 1.101, 1.099, 1.1, close_time="2020-01-01T01:00:00Z"),
            Bar("2020-01-01T02:00:00Z", 1.1, 1.101, 1.099, 1.1, close_time="2020-01-01T03:00:00Z"),
            Bar("2020-01-01T03:00:00Z", 1.1, 1.101, 1.099, 1.1, close_time="2020-01-01T04:00:00Z"),
        )
        observed_histories = []

        def policy(history, in_position, bars_held):
            observed_histories.append(tuple(item.session for item in history))
            if history[-1].session == bars[0].session:
                return SignalDecision("BUY", "exp007_channel_breakout")
            return None

        result = run_backtest(
            bars, initial_capital=10_000, costs=ForexCostModel(0, 0, 0),
            constraints=QuantityConstraints(1000, 1000), signal_policy=policy,
            expected_interval_seconds=3600,
        )
        self.assertEqual(result.fills, ())
        self.assertEqual(len(result.rejected_orders), 1)
        self.assertEqual(result.rejected_orders[0].detail, "cancelled_due_to_noncontiguous_bar")
        self.assertEqual(observed_histories, [
            (bars[0].session,),
            (bars[0].session, bars[1].session),
        ])

    def test_open_position_is_liquidated_at_first_observed_open_after_unknown_gap(self):
        bars = (
            Bar("2020-01-06T14:00:00Z", 1.1000, 1.1010, 1.0990, 1.1000),
            Bar("2020-01-06T15:00:00Z", 1.1000, 1.1010, 1.0990, 1.1000),
            Bar("2020-01-06T17:00:00Z", 1.1010, 1.1020, 1.1000, 1.1010),
            Bar("2020-01-06T18:00:00Z", 1.1010, 1.1020, 1.1000, 1.1010),
        )

        def policy(history, in_position, bars_held):
            if not in_position and history[-1].session == bars[0].session:
                return SignalDecision("BUY", "exp007_channel_breakout")
            return None

        result = run_backtest(
            bars, initial_capital=10_000, costs=ForexCostModel(0, 0, 0),
            constraints=QuantityConstraints(1000, 1000), signal_policy=policy,
            expected_interval_seconds=3600,
            known_market_closure=_trl009_weekly_history_gap,
            liquidate_on_unobserved_gap=True,
        )
        self.assertEqual(len(result.trades), 1)
        self.assertEqual(result.trades[0].exit.reason, "data_gap_liquidation")
        self.assertEqual(result.trades[0].exit.fill_session, bars[2].session)
        self.assertEqual(result.trades[0].exit.reference_price, bars[2].open)
        self.assertEqual(result.equity_curve[-1].quantity, 0)

    def test_open_position_is_not_gap_liquidated_across_known_fx_weekend(self):
        bars = (
            Bar("2020-01-03T20:00:00Z", 1.1000, 1.1010, 1.0990, 1.1000),
            Bar("2020-01-03T21:00:00Z", 1.1000, 1.1010, 1.0990, 1.1000),
            Bar("2020-01-05T22:00:00Z", 1.1010, 1.1020, 1.1000, 1.1010),
        )

        def policy(history, in_position, bars_held):
            if not in_position and history[-1].session == bars[0].session:
                return SignalDecision("BUY", "exp007_channel_breakout")
            return None

        result = run_backtest(
            bars, initial_capital=10_000, costs=ForexCostModel(0, 0, 0),
            constraints=QuantityConstraints(1000, 1000), signal_policy=policy,
            expected_interval_seconds=3600,
            known_market_closure=_trl009_weekly_history_gap,
            liquidate_on_unobserved_gap=True,
        )
        self.assertEqual(len(result.trades), 1)
        self.assertEqual(result.trades[0].exit.reason, "end_of_test")
        self.assertNotIn("data_gap_liquidation", [fill.reason for fill in result.fills])

    def test_exp007_exp008_and_exp009_emit_their_frozen_signal_rules(self):
        start = datetime(2020, 1, 1, tzinfo=timezone.utc)

        def make_hour(index, close, high, low):
            session = (start + timedelta(hours=index)).isoformat().replace("+00:00", "Z")
            return Bar(session, close, high, low, close)

        trend = [make_hour(i, 1.1000, 1.1010, 1.0990) for i in range(24)]
        trend.append(make_hour(24, 1.1020, 1.1030, 1.1010))
        trend_policy = make_exp_strategy_policy(
            "EXP-007", {"entry_lookback": 24, "exit_lookback": 12, "maximum_held_bars": 168}
        )
        self.assertEqual(trend_policy(trend, False, 0), SignalDecision("BUY", "exp007_channel_breakout"))

        reversal = [make_hour(i, close, close + 0.001, close - 0.001) for i, close in enumerate((1.102, 1.101, 1.100))]
        reversal_policy = make_exp_strategy_policy(
            "EXP-008", {"rsi_period": 2, "entry_threshold": 10, "exit_threshold": 50, "maximum_held_bars": 24}
        )
        self.assertEqual(reversal_policy(reversal, False, 0), SignalDecision("BUY", "exp008_rsi_entry"))

        squeeze = [make_hour(i, 1.100, 1.110, 1.090) for i in range(25)]
        squeeze.extend(make_hour(i, 1.100, 1.101, 1.099) for i in range(25, 31))
        squeeze.append(make_hour(31, 1.120, 1.121, 1.099))
        breakout_policy = make_exp_strategy_policy(
            "EXP-009", {
                "breakout_lookback": 12, "short_range_bars": 6, "reference_bars": 24,
                "compression_ratio": 0.65, "exit_lookback": 6, "maximum_held_bars": 24,
            }
        )
        self.assertEqual(breakout_policy(squeeze, False, 0), SignalDecision("BUY", "exp009_compression_breakout"))

    def test_entry_uses_next_open_after_closed_bar_signal(self):
        closes = [100.0] * 100 + [101.0, 102.0, 103.0, 104.0]
        opens = closes.copy()
        opens[101] = 200.0
        bars = make_bars(closes, opens)
        result = run_backtest(bars, initial_capital=100_000, costs=ZERO_COSTS)
        buy = next(fill for fill in result.fills if fill.side == "BUY")
        self.assertEqual(buy.signal_session, bars[100].session)
        self.assertEqual(buy.fill_session, bars[101].session)
        self.assertEqual(buy.reference_price, 200.0)
        self.assertEqual(result.equity_curve[100].quantity, 0)
        self.assertGreater(result.equity_curve[101].quantity, 0)

    def test_exit_cross_uses_next_open(self):
        closes = [100.0] * 100 + list(map(float, range(101, 131))) + list(map(float, range(130, 79, -1)))
        bars = make_bars(closes, [close + 0.5 for close in closes])
        result = run_backtest(bars, initial_capital=100_000, costs=ZERO_COSTS)
        sell = next(fill for fill in result.fills if fill.side == "SELL" and fill.reason == "sma_cross")
        signal_index = next(i for i, bar in enumerate(bars) if bar.session == sell.signal_session)
        self.assertEqual(sell.fill_session, bars[signal_index + 1].session)
        self.assertEqual(sell.reference_price, bars[signal_index + 1].open)

    def test_fractional_sizing_floors_to_step(self):
        closes = [100.0] * 100 + [101.0, 102.0, 103.0, 104.0]
        opens = closes.copy()
        opens[101] = 300.0
        result = run_backtest(make_bars(closes, opens), initial_capital=1_000, costs=ZERO_COSTS, constraints=BTC_LIKE)
        buy = next(fill for fill in result.fills if fill.side == "BUY")
        self.assertAlmostEqual(buy.quantity, 3.3333, places=8)
        self.assertAlmostEqual(buy.quantity / 0.0001, round(buy.quantity / 0.0001))
        self.assertGreaterEqual(result.equity_curve[101].cash, 0)

    def test_minimum_notional_rejects_too_small_order(self):
        bars = make_bars([100.0] * 100 + [101.0, 102.0])
        rules = QuantityConstraints(0.0001, 0.0001, 10, 5)
        result = run_backtest(bars, initial_capital=4, costs=ZERO_COSTS, constraints=rules)
        self.assertEqual(result.fills, ())
        self.assertEqual(result.rejected_orders[0].detail, "below_minimum_notional")

    def test_maximum_quantity_is_respected(self):
        closes = [100.0] * 100 + [101.0, 102.0, 103.0]
        opens = closes.copy()
        opens[101] = 100.0
        rules = QuantityConstraints(0.01, 0.01, 0.5, 1)
        result = run_backtest(make_bars(closes, opens), initial_capital=1_000, costs=ZERO_COSTS, constraints=rules)
        self.assertEqual(next(f.quantity for f in result.fills if f.side == "BUY"), 0.5)

    def test_costs_and_trade_pnl_reconcile(self):
        closes = [100.0] * 100 + [101.0, 102.0, 103.0, 104.0]
        opens = closes.copy()
        opens[101] = 200.0
        costs = CostModel(10, 2, 3)
        result = run_backtest(make_bars(closes, opens), initial_capital=100_000, costs=costs)
        self.assertEqual(len(result.trades), 1)
        trade = result.trades[0]
        self.assertAlmostEqual(result.fills[0].fill_price, result.fills[0].reference_price * 1.0004)
        self.assertAlmostEqual(result.fills[-1].fill_price, result.fills[-1].reference_price * 0.9996)
        self.assertAlmostEqual(trade.net_pnl, trade.gross_pnl - trade.total_costs, places=7)
        self.assertAlmostEqual(result.final_capital, result.initial_capital + trade.net_pnl, places=7)
        self.assertAlmostEqual(result.equity_curve[-1].equity, result.final_capital, places=7)

    def test_open_position_costs_are_counted_when_terminal_sale_rejected(self):
        closes = [100.0] * 100 + [101.0, 102.0]
        opens = closes.copy()
        opens[101] = 300.0
        rules = QuantityConstraints(0.0001, 0.0001, 10, 500)
        result = run_backtest(
            make_bars(closes, opens), initial_capital=1_000,
            costs=CostModel(10, 2, 3), constraints=rules,
        )
        self.assertTrue(result.fills)
        self.assertGreater(result.total_costs, 0)
        self.assertEqual(len(result.trades), 0)
        self.assertGreater(result.equity_curve[-1].quantity, 0)

    def test_rejected_final_sale_remains_marked_to_market(self):
        result = run_buy_and_hold(
            make_bars([100.0, 10.0]), initial_capital=1_000, costs=ZERO_COSTS,
            constraints=QuantityConstraints(1, 1, 10, 200),
        )
        self.assertEqual(len(result.fills), 1)
        self.assertGreater(result.equity_curve[-1].quantity, 0)
        self.assertEqual(result.final_capital, result.equity_curve[-1].equity)
        self.assertEqual(result.rejected_orders[-1].reason, "end_of_test")

    def test_buy_and_hold_starts_at_first_open_and_reconciles(self):
        bars = make_bars([100.0, 110.0, 120.0])
        result = run_buy_and_hold(
            bars, initial_capital=1_000, costs=ZERO_COSTS,
            constraints=QuantityConstraints(1, 1, 100, 0),
        )
        self.assertEqual(result.fills[0].fill_session, bars[0].session)
        self.assertEqual(result.fills[0].side, "BUY")
        self.assertEqual(result.fills[-1].side, "SELL")
        self.assertEqual(len(result.trades), 1)
        self.assertAlmostEqual(result.final_capital, 1_200)

    def test_window_metrics_use_close_equity_and_exit_date(self):
        bars = make_bars([100.0, 105.0, 110.0])
        result = run_buy_and_hold(
            bars, initial_capital=1_000, costs=ZERO_COSTS,
            constraints=QuantityConstraints(1, 1, 100, 0),
        )
        metrics = compute_window_metrics(
            result, start_session=date(2020, 1, 1), end_session=date(2020, 1, 3)
        )
        self.assertAlmostEqual(metrics.net_return_pct, 10)
        self.assertEqual(metrics.trade_count, 1)
        self.assertAlmostEqual(metrics.exposure_pct, 200 / 3)
        self.assertEqual(metrics.total_costs_usdt, 0)

    def test_flat_series_preserves_capital(self):
        result = run_backtest(make_bars([100.0] * 120), initial_capital=10_000, costs=ZERO_COSTS)
        self.assertEqual(result.trades, ())
        self.assertEqual(result.fills, ())
        self.assertEqual(result.final_capital, 10_000)
        self.assertEqual(result.total_costs, 0)

    def test_insufficient_cash_is_recorded(self):
        bars = make_bars([100.0] * 100 + [101.0, 102.0])
        result = run_backtest(bars, initial_capital=0.5, costs=ZERO_COSTS)
        self.assertEqual(result.fills, ())
        self.assertEqual(len(result.rejected_orders), 1)
        self.assertEqual(result.rejected_orders[0].detail, "insufficient_cash_for_minimum_quantity")

    def test_runs_are_reproducible(self):
        bars = make_bars([100.0] * 100 + [101.0, 102.0, 103.0, 104.0])
        self.assertEqual(
            run_backtest(bars, initial_capital=100_000, costs=ZERO_COSTS),
            run_backtest(bars, initial_capital=100_000, costs=ZERO_COSTS),
        )

    def test_invalid_and_missing_ohlc_are_rejected(self):
        valid = make_bars([100.0, 101.0])
        missing = [valid[0], Bar(valid[1].session, float("nan"), 102.0, 100.0, 101.0)]
        duplicate = [valid[0], Bar(valid[0].session, 101.0, 102.0, 100.0, 101.0)]
        with self.assertRaisesRegex(ValueError, "OHLC"):
            run_backtest(missing, initial_capital=1_000, costs=ZERO_COSTS)
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            run_backtest(duplicate, initial_capital=1_000, costs=ZERO_COSTS)

    def test_inconsistent_ohlc_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "inconsistent OHLC"):
            run_backtest([Bar("2020-01-01", 100, 99, 98, 100)], initial_capital=1_000, costs=ZERO_COSTS)

    def test_timestamp_resolution_change_and_utc(self):
        first, unit1 = parse_binance_kline_row(make_kline_row(date(2018, 1, 1), unit=1_000))
        last, unit2 = parse_binance_kline_row(make_kline_row(date(2025, 1, 1), unit=1_000_000))
        self.assertEqual((first.session, unit1), ("2018-01-01", 1_000))
        self.assertEqual((last.session, unit2), ("2025-01-01", 1_000_000))

    def test_kline_row_rejects_wrong_close_time(self):
        row = make_kline_row(date(2025, 1, 1), unit=1_000_000)
        row[6] = str(int(row[6]) - 1)
        with self.assertRaisesRegex(ValueError, "close time"):
            parse_binance_kline_row(row)

    def test_monthly_loader_checks_hash_and_calendar(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_fixture_dataset(root, [
                make_kline_row(date(2025, 1, 1), unit=1_000_000),
                make_kline_row(date(2025, 1, 2), unit=1_000_000),
            ])
            loaded = load_binance_vision_klines(
                root, start_session=date(2025, 1, 1), end_session=date(2025, 1, 2)
            )
            self.assertEqual([b.session for b in loaded.bars], ["2025-01-01", "2025-01-02"])
            self.assertEqual(loaded.archive_count, 1)
            self.assertEqual(loaded.microseconds_rows, 2)
            self.assertEqual(len(loaded.manifest_sha256), 64)

    def test_monthly_loader_rejects_bad_checksum(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_fixture_dataset(root, [make_kline_row(date(2025, 1, 1), unit=1_000_000)])
            (root / "BTCUSDT-1d-2025-01.zip.CHECKSUM").write_text(
                f"{'0' * 64}  BTCUSDT-1d-2025-01.zip\n", encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                load_binance_vision_klines(root, start_session=date(2025, 1, 1), end_session=date(2025, 1, 1))

    def test_monthly_loader_rejects_missing_day(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_fixture_dataset(root, [
                make_kline_row(date(2025, 1, 1), unit=1_000_000),
                make_kline_row(date(2025, 1, 3), unit=1_000_000),
            ])
            with self.assertRaisesRegex(ValueError, "session grid"):
                load_binance_vision_klines(root, start_session=date(2025, 1, 1), end_session=date(2025, 1, 3))

    def test_constraints_derive_from_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            snapshot = Path(temporary) / "filters.json"
            snapshot.write_text(json.dumps({
                "symbol": "BTCUSDT",
                "filters": [
                    {"filterType": "LOT_SIZE", "minQty": "0.00001000", "maxQty": "9000", "stepSize": "0.00001000"},
                    {"filterType": "MARKET_LOT_SIZE", "minQty": "0", "maxQty": "125.26150288", "stepSize": "0"},
                    {"filterType": "NOTIONAL", "minNotional": "5", "applyMinToMarket": True,
                     "maxNotional": "9000000", "applyMaxToMarket": False},
                ],
            }), encoding="utf-8")
            rules = load_binance_quantity_constraints(snapshot)
            self.assertEqual(rules.min_quantity, 0.00001)
            self.assertEqual(rules.step_size, 0.00001)
            self.assertEqual(rules.max_quantity, 125.26150288)
            self.assertEqual(rules.min_notional, 5)


    def test_donchian_entry_and_exit_use_prior_completed_channel(self):
        policy = make_exp_strategy_policy("EXP-002", {"entry_lookback": 3, "exit_lookback": 2})
        breakout = make_bars([100, 100, 100, 102])
        self.assertEqual(policy(breakout, False, 0), SignalDecision("BUY", "exp002_channel_breakout"))
        current_bar_not_in_channel = make_bars([100, 110, 100, 105])
        self.assertIsNone(policy(current_bar_not_in_channel, False, 0))
        breakdown = make_bars([100, 100, 100, 90])
        self.assertEqual(policy(breakdown, True, 1), SignalDecision("SELL", "exp002_channel_exit"))

    def test_rsi_mean_reversion_exit_and_time_stop(self):
        policy = make_exp_strategy_policy("EXP-003", {
            "rsi_period": 2, "entry_threshold": 10, "exit_threshold": 50, "maximum_held_bars": 10,
        })
        oversold = make_bars([100, 99, 98])
        self.assertEqual(policy(oversold, False, 0), SignalDecision("BUY", "exp003_rsi_entry"))
        rebound = make_bars([100, 99, 98, 99, 100])
        self.assertEqual(policy(rebound, True, 1), SignalDecision("SELL", "exp003_rsi_exit"))
        self.assertEqual(policy(oversold, True, 10), SignalDecision("SELL", "exp003_time_stop"))

    def test_volatility_shock_uses_only_prior_true_ranges(self):
        policy = make_exp_strategy_policy("EXP-004", {"shock_multiple": 1.5, "maximum_held_bars": 2})
        bars = make_bars([100] * 15 + [103])
        last = bars[-1]
        bars[-1] = Bar(last.session, 100, 200, 99, 103)
        self.assertEqual(policy(bars, False, 0), SignalDecision("BUY", "exp004_volatility_shock"))

    def test_strategy_policy_executes_next_open_and_receives_only_causal_history(self):
        closes = [100, 110, 110, 90, 95]
        opens = closes.copy()
        opens[2], opens[4] = 150, 80
        bars = make_bars(closes, opens)
        observed_history_ends = []

        def policy(history, in_position, bars_held):
            observed_history_ends.append(history[-1].session)
            current = history[-1].close
            if not in_position and current > 105:
                return SignalDecision("BUY", "exp002_channel_breakout")
            if in_position and current < 95:
                return SignalDecision("SELL", "exp002_channel_exit")
            return None

        result = run_backtest(
            bars, initial_capital=10_000, costs=ZERO_COSTS,
            constraints=QuantityConstraints(1, 1, 1_000, 0), signal_policy=policy,
        )
        buy, sell = result.fills
        self.assertEqual((buy.signal_session, buy.fill_session, buy.reference_price),
                         (bars[1].session, bars[2].session, 150))
        self.assertEqual((sell.signal_session, sell.fill_session, sell.reference_price),
                         (bars[3].session, bars[4].session, 80))
        self.assertEqual(observed_history_ends, [bar.session for bar in bars[:-1]])

    def test_validation_policy_can_use_only_prior_warmup_without_carrying_position(self):
        all_bars = make_bars([100, 101, 102, 104, 105])
        history, validation = all_bars[:3], all_bars[3:]
        policy = make_exp_strategy_policy("EXP-002", {"entry_lookback": 3, "exit_lookback": 2})
        result = run_backtest(
            validation, initial_capital=10_000, costs=ZERO_COSTS,
            constraints=QuantityConstraints(1, 1, 1_000, 0), signal_policy=policy, signal_history=history,
        )
        buy = next(fill for fill in result.fills if fill.side == "BUY")
        self.assertEqual(buy.signal_session, validation[0].session)
        self.assertEqual(buy.fill_session, validation[1].session)
        self.assertEqual(result.equity_curve[0].quantity, 0)

    def test_volatility_policy_time_stop_uses_completed_holding_bars(self):
        closes = [100] * 15 + [103, 104, 105, 106]
        opens = closes.copy()
        opens[16], opens[18] = 110, 90
        bars = make_bars(closes, opens)
        policy = make_exp_strategy_policy("EXP-004", {"shock_multiple": 1.5, "maximum_held_bars": 2})
        result = run_backtest(
            bars, initial_capital=10_000, costs=ZERO_COSTS,
            constraints=QuantityConstraints(1, 1, 1_000, 0), signal_policy=policy,
        )
        buy, sell = result.fills
        self.assertEqual((buy.signal_session, buy.fill_session, buy.reference_price),
                         (bars[15].session, bars[16].session, 110))
        self.assertEqual((sell.signal_session, sell.fill_session, sell.reference_price, sell.reason),
                         (bars[17].session, bars[18].session, 90, "exp004_time_stop"))

    def test_exp013_adaptive_policy_switches_between_trend_and_mean_reversion(self):
        parameters = {
            "regime_period": 20, "ema_fast_period": 20, "ema_slow_period": 80,
            "trend_threshold": 0.35, "breakout_lookback": 20,
            "trend_exit_lookback": 10, "trend_max_hold": 40,
            "rsi_period": 2, "rsi_entry": 10.0, "rsi_exit": 50.0,
            "mean_max_hold": 5,
        }
        policy = make_exp_strategy_policy("EXP-013", parameters)
        rising = make_bars([100.0 + 0.1 * index for index in range(100)] + [120.0])
        trend_decision = policy(rising, False, 0)
        self.assertIsNotNone(trend_decision)
        self.assertEqual(trend_decision.reason, "exp013_trend_breakout")

        mean_reversion_bars = make_bars([100.0] * 100 + [90.0])
        mean_decision = policy(mean_reversion_bars, False, 0)
        self.assertIsNotNone(mean_decision)
        self.assertEqual(mean_decision.reason, "exp013_mean_reversion_entry")
        timed_exit = policy(mean_reversion_bars, True, 5)
        self.assertIsNotNone(timed_exit)
        self.assertEqual(timed_exit.reason, "exp013_mean_reversion_time_exit")

    def test_exp014_selective_trend_policy_stays_flat_in_nontrend_regimes(self):
        parameters = {
            "regime_period": 20, "ema_fast_period": 20, "ema_slow_period": 80,
            "trend_threshold": 0.35, "breakout_lookback": 20,
            "trend_exit_lookback": 10, "trend_max_hold": 40,
        }
        policy = make_exp_strategy_policy("EXP-014", parameters)
        rising = make_bars([100.0 + 0.1 * index for index in range(100)] + [120.0])
        trend_decision = policy(rising, False, 0)
        self.assertIsNotNone(trend_decision)
        self.assertEqual(trend_decision.reason, "exp014_trend_breakout")

        nontrend = make_bars([100.0] * 100 + [90.0])
        self.assertIsNone(policy(nontrend, False, 0))
        exit_decision = policy(nontrend, True, 1)
        self.assertIsNotNone(exit_decision)
        self.assertEqual(exit_decision.reason, "exp014_trend_exit")
        timed_exit = policy(nontrend, True, 40)
        self.assertIsNotNone(timed_exit)
        self.assertEqual(timed_exit.reason, "exp014_trend_time_exit")

    def test_exp015_fast_cycle_policy_uses_its_frozen_reasons(self):
        parameters = {
            "regime_period": 10, "ema_fast_period": 10, "ema_slow_period": 40,
            "trend_threshold": 0.35, "breakout_lookback": 10,
            "trend_exit_lookback": 5, "trend_max_hold": 20,
        }
        policy = make_exp_strategy_policy("EXP-015", parameters)
        rising = make_bars([100.0 + 0.1 * index for index in range(60)] + [110.0])
        decision = policy(rising, False, 0)
        self.assertIsNotNone(decision)
        self.assertEqual(decision.reason, "exp015_trend_breakout")

        nontrend = make_bars([100.0] * 60 + [90.0])
        self.assertIsNone(policy(nontrend, False, 0))
        exit_decision = policy(nontrend, True, 1)
        self.assertIsNotNone(exit_decision)
        self.assertEqual(exit_decision.reason, "exp015_trend_exit")
        timed_exit = policy(nontrend, True, 20)
        self.assertIsNotNone(timed_exit)
        self.assertEqual(timed_exit.reason, "exp015_trend_time_exit")

    def test_exp021_direction_and_stop(self):
        from backtest import make_trl009_policy
        policy = make_trl009_policy("EXP-021", {})
        for sign, side in ((1, "BUY"), (-1, "SELL")):
            bars = make_bars([500 + i*sign for i in range(120)] + [500+130*sign])
            self.assertIsNone(policy(bars[:-1], None, 0))
            entry = policy(bars, None, 0)
            self.assertEqual(entry.action, side)
            self.assertAlmostEqual(entry.stop_distance, 2*(23*2+12)/24)
            self.assertIsNone(policy(bars, side, 167))
            self.assertEqual(policy(bars, side, 168).action, "EXIT")
            self.assertEqual(policy(bars, "SELL" if sign == 1 else "BUY", 1).action, "EXIT")

    def test_exp022_realized_peak_floor_and_recovery(self):
        from backtest import exp022_multiplier
        from types import SimpleNamespace
        closed = []
        self.assertEqual(exp022_multiplier(closed), 1)
        for pnl, expected in [(1000, 1), (-550, .5), (-550, .25), (880, .8), (220, 1)]:
            closed.append(SimpleNamespace(net_pnl=pnl))
            self.assertAlmostEqual(exp022_multiplier(closed), expected)

    def test_exp020_uses_only_closed_net_losses_and_recovers(self):
        from backtest import exp020_multiplier
        from types import SimpleNamespace
        losses = [SimpleNamespace(net_pnl=-1)] * 5
        self.assertEqual(exp020_multiplier(losses), .5)
        self.assertEqual(exp020_multiplier(losses + [SimpleNamespace(net_pnl=0)] * 5), 1)
        def alternate(history, held, age):
            return SignalDecision("SELL" if held else "BUY", "sma_cross")
        result = run_backtest(make_bars([100]*5), initial_capital=10000, costs=BASE_COSTS,
                              signal_policy=alternate, cash_multiplier=exp020_multiplier)
        self.assertEqual([t.entry.quantity for t in result.trades], [99, 89])

    def test_exp019_filters_entries_only(self):
        from backtest import exp018, exp019
        low = make_bars([150]*180 + [100]*19 + [110])
        high = make_bars([100]*199 + [110])
        self.assertIsNotNone(exp018(low, False, 0))
        self.assertIsNone(exp019(low, False, 0))
        self.assertIsNone(exp019(high[1:], False, 0))
        self.assertEqual(exp019(high, False, 0), exp018(high, False, 0))
        self.assertEqual(exp019(low, True, 5).action, "SELL")

    def test_exp018_size_and_exit(self):
        from backtest import exp018
        bars = make_bars([100]*14 + [110, 110, 110, 110, 110])
        self.assertIsNone(exp018(bars[:14], False, 0))
        fraction = exp018(bars[:15], False, 0).cash_fraction
        self.assertAlmostEqual(fraction, .55 / ((13*2+11)/14))
        result = run_backtest(bars, initial_capital=10000, costs=BASE_COSTS,
                              constraints=BTC_LIKE, signal_policy=exp018)
        buy, sell = result.fills
        self.assertEqual(buy.fill_session, bars[15].session)
        self.assertLessEqual(buy.fill_price*buy.quantity+buy.commission, 10000*fraction)
        self.assertEqual(sell.reason, "exp018_exit")
        self.assertAlmostEqual(exp018(make_bars([100]*14+[150]), False, 0).cash_fraction, .75/(77/14))

    def test_adaptive_validation_rejects_foreign_selection_before_data_access(self):
        from backtest import run_exp016_validation
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "development.json"
            path.write_text(json.dumps({
                "order": "EXP-016", "phase": "development",
                "development": {"selected_for_validation": [
                    {"experiment_id": "EXP-017", "config_id": "VOL_EXPANSION_ER5_ETH"}
                ]},
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "selection does not match"):
                run_exp016_validation(Path(directory) / "missing", path)

    def test_exp016_volatility_breakout_requires_range_expansion(self):
        parameters = {
            "regime_period": 5, "ema_fast_period": 5, "ema_slow_period": 20,
            "trend_threshold": 0.35, "breakout_lookback": 5,
            "trend_exit_lookback": 3, "trend_max_hold": 10,
            "volatility_period": 20, "volatility_multiple": 1.0,
        }
        policy = make_exp_strategy_policy("EXP-016", parameters)
        quiet = make_bars([100.0 + 0.1 * index for index in range(60)])
        quiet.append(Bar("2020-03-01", 107.0, 107.8, 106.8, 107.5))
        self.assertIsNone(policy(quiet, False, 0))
        expanded = make_bars([100.0 + 0.1 * index for index in range(60)] + [120.0])
        decision = policy(expanded, False, 0)
        self.assertIsNotNone(decision)
        self.assertEqual(decision.reason, "exp016_volatility_breakout")

        exit_decision = policy(make_bars([100.0] * 60 + [90.0]), True, 1)
        self.assertIsNotNone(exit_decision)
        self.assertEqual(exit_decision.reason, "exp016_trend_exit")
        timed_exit = policy(expanded, True, 10)
        self.assertIsNotNone(timed_exit)
        self.assertEqual(timed_exit.reason, "exp016_time_exit")

    def test_exp017_transfer_policy_preserves_rules_with_distinct_audit_reasons(self):
        parameters = {
            "regime_period": 5, "ema_fast_period": 5, "ema_slow_period": 20,
            "trend_threshold": 0.35, "breakout_lookback": 5,
            "trend_exit_lookback": 3, "trend_max_hold": 10,
            "volatility_period": 20, "volatility_multiple": 1.0,
        }
        policy = make_exp_strategy_policy("EXP-017", parameters)
        expanded = make_bars([100.0 + 0.1 * index for index in range(60)] + [120.0])
        decision = policy(expanded, False, 0)
        self.assertIsNotNone(decision)
        self.assertEqual(decision.reason, "exp017_volatility_breakout")
        timed_exit = policy(expanded, True, 10)
        self.assertIsNotNone(timed_exit)
        self.assertEqual(timed_exit.reason, "exp017_time_exit")

    def test_cash_accounting_reconciliation_accepts_a_funded_long_trade(self):
        bars = make_bars([100.0, 101.0, 102.0])

        def policy(history, position, bars_held):
            if position is False and history[-1].session == bars[0].session:
                return SignalDecision("BUY", "exp013_mean_reversion_entry")
            if position is True and history[-1].session == bars[1].session:
                return SignalDecision("SELL", "exp013_mean_reversion_exit")
            return None

        result = run_backtest(
            bars, initial_capital=10_000.0, costs=BASE_COSTS,
            constraints=BTC_LIKE, signal_policy=policy,
        )
        self.assertTrue(_cash_accounting_reconciliation(result)["passed"])

    def test_monthly_loader_ignores_unrequested_archives_for_frozen_subperiods(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_fixture_dataset(root, [make_kline_row(date(2025, 1, 1), unit=1_000_000)])
            (root / "BTCUSDT-1d-2025-02.zip").write_bytes(b"not opened by the requested-period loader")
            loaded = load_binance_vision_klines(
                root, start_session=date(2025, 1, 1), end_session=date(2025, 1, 1)
            )
            self.assertEqual(len(loaded.bars), 1)
            self.assertEqual(loaded.bars[0].session, "2025-01-01")
            self.assertEqual(loaded.archive_count, 1)


    def test_eth_symbol_loader_and_quantity_constraints(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_fixture_dataset(root, [
                make_kline_row(date(2025, 1, 1), unit=1_000_000),
                make_kline_row(date(2025, 1, 2), unit=1_000_000),
            ], symbol="ETHUSDT")
            loaded = load_binance_vision_klines(
                root, start_session=date(2025, 1, 1), end_session=date(2025, 1, 2), symbol="ETHUSDT",
            )
            self.assertEqual(len(loaded.bars), 2)
            self.assertEqual(loaded.microseconds_rows, 2)
            self.assertEqual(loaded.bars[0].session, "2025-01-01")
            snapshot = root / "exchange_filters_snapshot.json"
            snapshot.write_text(json.dumps({
                "symbol": "ETHUSDT",
                "filters": [
                    {"filterType": "LOT_SIZE", "minQty": "0.00010000", "maxQty": "9000", "stepSize": "0.00010000"},
                    {"filterType": "MARKET_LOT_SIZE", "minQty": "0", "maxQty": "3296.98395916", "stepSize": "0"},
                    {"filterType": "NOTIONAL", "minNotional": "5", "applyMinToMarket": True,
                     "maxNotional": "9000000", "applyMaxToMarket": False},
                ],
            }), encoding="utf-8")
            rules = load_binance_quantity_constraints(snapshot, symbol="ETHUSDT")
            self.assertEqual(rules.min_quantity, 0.0001)
            self.assertEqual(rules.step_size, 0.0001)
            self.assertEqual(rules.max_quantity, 3296.98395916)
            self.assertEqual(rules.min_notional, 5)

    def test_trade_distribution_reports_quantiles_and_winner_concentration(self):
        closes = [100, 110, 100, 120, 130, 130, 100, 90, 80, 80]
        bars = make_bars(closes)

        def policy(history, in_position, bars_held):
            count = len(history)
            if not in_position and count in (2, 6):
                return SignalDecision("BUY", "exp002_channel_breakout")
            if in_position and count in (4, 8):
                return SignalDecision("SELL", "exp002_channel_exit")
            return None

        result = run_backtest(
            bars, initial_capital=1_000, costs=ZERO_COSTS,
            constraints=QuantityConstraints(1, 1, 100, 0), signal_policy=policy,
        )
        distribution = _trade_distribution(result)
        self.assertEqual(distribution["trade_count"], 2)
        self.assertEqual(distribution["winner_count"], 1)
        self.assertEqual(distribution["loser_count"], 1)
        self.assertEqual(distribution["top_1_winner_share_pct"], 100)
        self.assertEqual(distribution["top_3_winner_share_pct"], 100)
        self.assertGreater(distribution["p95_net_pnl_usdt"], distribution["p05_net_pnl_usdt"])


    def test_h4_parser_keeps_utc_open_close_and_quote_volume(self):
        row = make_kline_row(
            date(2023, 12, 31), unit=1_000, interval="4h", hour=20,
            open_price="100", high="105", low="99", close="104", quote_volume="2500",
        )
        bar, unit = parse_binance_kline_row(row, interval="4h")
        self.assertEqual(unit, 1_000)
        self.assertEqual(bar.session, "2023-12-31T20:00:00Z")
        self.assertEqual(bar.close_time, "2023-12-31T23:59:59.999Z")
        self.assertEqual(bar.quote_volume, 2500)
        bad_grid = make_kline_row(date(2023, 12, 31), unit=1_000, interval="4h", hour=2)
        with self.assertRaisesRegex(ValueError, "four-hour grid"):
            parse_binance_kline_row(bad_grid, interval="4h")
        bad_close = row.copy()
        bad_close[6] = str(int(bad_close[6]) - 1)
        with self.assertRaisesRegex(ValueError, "close time"):
            parse_binance_kline_row(bad_close, interval="4h")

    def test_h4_loader_requires_six_bars_per_utc_day_across_midnight(self):
        rows = [
            make_kline_row(day, unit=1_000, interval="4h", hour=hour)
            for day in (date(2023, 12, 30), date(2023, 12, 31))
            for hour in (0, 4, 8, 12, 16, 20)
        ]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_fixture_dataset(root, rows, interval="4h", archive_month="2023-12")
            loaded = load_binance_vision_klines(
                root, start_session=date(2023, 12, 30), end_session=date(2023, 12, 31),
                symbol="BTCUSDT", interval="4h",
            )
            self.assertEqual(len(loaded.bars), 12)
            self.assertEqual(loaded.archive_count, 1)
            self.assertEqual(loaded.bars[5].session, "2023-12-30T20:00:00Z")
            self.assertEqual(loaded.bars[6].session, "2023-12-31T00:00:00Z")
            self.assertEqual(loaded.bars[-1].session, "2023-12-31T20:00:00Z")
        missing = rows[:8] + rows[9:]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_fixture_dataset(root, missing, interval="4h", archive_month="2023-12")
            with self.assertRaisesRegex(ValueError, "4h UTC session grid"):
                load_binance_vision_klines(
                    root, start_session=date(2023, 12, 30), end_session=date(2023, 12, 31),
                    symbol="BTCUSDT", interval="4h",
                )

    def test_h4_compression_breakout_uses_prior_ranges_volume_and_channel(self):
        closes = [100.0] * 31
        highs = [100.5] + [102.0] * 24 + [100.5] * 6
        lows = [99.5] + [98.0] * 24 + [99.5] * 6
        history = make_h4_bars(closes, highs=highs, lows=lows)
        trigger = make_h4_bars(
            [104.0], opens=[100.0], highs=[105.0], lows=[99.5], quote_volumes=[150.0],
            first=datetime(2020, 1, 6, 4, tzinfo=timezone.utc),
        )[0]
        policy = make_exp_strategy_policy("EXP-005", {"breakout_lookback": 12})
        self.assertEqual(policy(history + [trigger], False, 0), SignalDecision("BUY", "exp005_compression_breakout"))
        policy_24 = make_exp_strategy_policy("EXP-005", {"breakout_lookback": 24})
        self.assertEqual(policy_24(history + [trigger], False, 0), SignalDecision("BUY", "exp005_compression_breakout"))
        no_breakout = Bar(trigger.session, 100.0, 105.0, 99.5, 101.0, 150.0, trigger.close_time)
        self.assertIsNone(policy(history + [no_breakout], False, 0))
        low_volume = Bar(trigger.session, 100.0, 105.0, 99.5, 104.0, 124.0, trigger.close_time)
        self.assertIsNone(policy(history + [low_volume], False, 0))
        breakdown = Bar(trigger.session, 100.0, 100.0, 89.0, 90.0, 100.0, trigger.close_time)
        self.assertEqual(policy(history + [breakdown], True, 1), SignalDecision("SELL", "exp005_trailing_exit"))
        self.assertEqual(policy(history + [trigger], True, 18), SignalDecision("SELL", "exp005_time_stop"))

    def test_h4_high_volume_shock_and_next_open_execution(self):
        stable_closes = [100.0] * 25
        stable_highs = [101.0] * 25
        stable_lows = [99.0] * 25
        shock = make_h4_bars(
            [95.0], opens=[100.0], highs=[100.0], lows=[94.0], quote_volumes=[300.0],
            first=datetime(2020, 1, 5, 4, tzinfo=timezone.utc),
        )[0]
        policy = make_exp_strategy_policy("EXP-006", {"shock_multiple": 2.5})
        history = make_h4_bars(stable_closes, highs=stable_highs, lows=stable_lows)
        self.assertEqual(policy(history + [shock], False, 0), SignalDecision("BUY", "exp006_capitulation_entry"))
        policy_20 = make_exp_strategy_policy("EXP-006", {"shock_multiple": 2.0})
        self.assertEqual(policy_20(history + [shock], False, 0), SignalDecision("BUY", "exp006_capitulation_entry"))
        quiet_shock = Bar(shock.session, shock.open, shock.high, shock.low, shock.close, 199.0, shock.close_time)
        self.assertIsNone(policy(history + [quiet_shock], False, 0))
        recovery = make_h4_bars([100.0] * 6 + [101.0])
        self.assertEqual(policy(recovery, True, 1), SignalDecision("SELL", "exp006_reversion_exit"))
        self.assertEqual(policy(recovery, True, 12), SignalDecision("SELL", "exp006_time_stop"))

        post_shock = make_h4_bars(
            [95.0, 95.0], opens=[110.0, 95.0], highs=[111.0, 96.0], lows=[94.0, 94.0],
            quote_volumes=[100.0, 100.0], first=datetime(2020, 1, 5, 8, tzinfo=timezone.utc),
        )
        bars = history + [shock] + post_shock
        result = run_backtest(
            bars, initial_capital=10_000, costs=ZERO_COSTS,
            constraints=QuantityConstraints(0.0001, 0.0001, 1_000, 0), signal_policy=policy,
        )
        buy = next(fill for fill in result.fills if fill.side == "BUY")
        sell = next(fill for fill in result.fills if fill.side == "SELL")
        self.assertEqual(buy.signal_session, shock.session)
        self.assertEqual(buy.fill_session, post_shock[0].session)
        self.assertEqual(buy.reference_price, post_shock[0].open)
        self.assertEqual(sell.fill_session, bars[-1].close_time)
        self.assertEqual(_trade_duration_summary(result)["trade_count"], 1)
        self.assertEqual(_trade_duration_summary(result)["max_bars"], 2)

    def test_h4_metrics_include_the_full_utc_end_day(self):
        bars = make_h4_bars([100.0 + i for i in range(12)])
        result = run_buy_and_hold(
            bars, initial_capital=1_000, costs=ZERO_COSTS,
            constraints=QuantityConstraints(0.0001, 0.0001, 100, 0),
        )
        metrics = compute_window_metrics(
            result, start_session=date(2020, 1, 2), end_session=date(2020, 1, 2)
        )
        self.assertEqual(metrics.starting_equity, result.equity_curve[5].equity)
        self.assertEqual(metrics.final_equity, result.equity_curve[11].equity)
        self.assertEqual(metrics.exposure_pct, 100 * 5 / 6)


if __name__ == "__main__":
    unittest.main()
