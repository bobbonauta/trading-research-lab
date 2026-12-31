"""Deterministic BTCUSDT daily-bar engine and Binance Vision loader."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import zipfile
from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_FLOOR
from math import fsum, isfinite, ulp
from statistics import fmean, median
from pathlib import Path
from typing import Callable, Literal, Sequence
from zoneinfo import ZoneInfo

from histdata import aggregate_histdata_m1, load_histdata_m1_year_from_zip

FAST_PERIOD = 20
SLOW_PERIOD = 100
Side = Literal["BUY", "SELL"]
Reason = Literal["sma_cross", "end_of_test", "benchmark", "data_gap_liquidation", "exp002_channel_breakout", "exp002_channel_exit", "exp003_rsi_entry", "exp003_rsi_exit", "exp003_time_stop", "exp004_volatility_shock", "exp004_time_stop", "exp005_compression_breakout", "exp005_trailing_exit", "exp005_time_stop", "exp006_capitulation_entry", "exp006_reversion_exit", "exp006_time_stop", "exp007_channel_breakout", "exp007_channel_exit", "exp007_time_stop", "exp008_rsi_entry", "exp008_rsi_exit", "exp008_time_stop", "exp009_compression_breakout", "exp009_channel_exit", "exp009_time_stop", "exp010_long_strong", "exp010_long_weak", "exp010_short_strong", "exp010_short_weak", "exp010_opposite_signal_exit", "exp010_stop_loss", "exp010_take_profit", "exp010_time_exit", "exp011_london_breakout", "exp011_ny_breakout", "exp011_time_exit", "exp011_stop_loss", "exp012_shock_reversal", "exp012_stop_loss", "exp012_midpoint_target", "exp012_time_exit", "exp013_trend_breakout", "exp013_trend_exit", "exp013_trend_time_exit", "exp013_mean_reversion_entry", "exp013_mean_reversion_exit", "exp013_mean_reversion_time_exit", "exp014_trend_breakout", "exp014_trend_exit", "exp014_trend_time_exit", "exp015_trend_breakout", "exp015_trend_exit", "exp015_trend_time_exit", "exp016_volatility_breakout", "exp016_trend_exit", "exp016_time_exit", "exp017_volatility_breakout", "exp017_trend_exit", "exp017_time_exit", "margin_liquidation", "trl009_static_benchmark", "exp018_momentum", "exp018_exit", "exp021_breakout", "exp021_stop", "exp021_exit"]
DecisionAction = Literal["BUY", "SELL", "EXIT", "HOLD"]
TIMESTAMP_SWITCH_DATE = date(2025, 1, 1)
DEFAULT_START = date(2018, 1, 1)
DEFAULT_END = date(2025, 12, 31)


@dataclass(frozen=True)
class Bar:
    session: str
    open: float
    high: float
    low: float
    close: float
    quote_volume: float | None = None
    close_time: str | None = None


@dataclass(frozen=True)
class CostModel:
    commission_bps: float
    spread_bps: float
    slippage_bps: float

    def __post_init__(self):
        values = (self.commission_bps, self.spread_bps, self.slippage_bps)
        if any(not isinstance(v, (int, float)) or not isfinite(v) or v < 0 for v in values):
            raise ValueError("costs must be finite non-negative basis-point values")
        if self.commission_bps >= 10_000 or self.spread_bps / 2 + self.slippage_bps >= 10_000:
            raise ValueError("costs must leave a positive execution price")


@dataclass(frozen=True)
class ForexCostModel:
    """Fixed EURUSD research costs against source Bid prices."""

    spread_total_pips: float
    slippage_pips_per_side: float
    commission_usd_per_100k_eur: float
    pip_size: float = 0.0001

    def __post_init__(self):
        values = (
            self.spread_total_pips,
            self.slippage_pips_per_side,
            self.commission_usd_per_100k_eur,
        )
        if any(not isinstance(value, (int, float)) or not isfinite(value) or value < 0 for value in values):
            raise ValueError("Forex costs must be finite and non-negative")
        if not isinstance(self.pip_size, (int, float)) or not isfinite(self.pip_size) or self.pip_size <= 0:
            raise ValueError("pip_size must be finite and positive")


ExecutionCosts = CostModel | ForexCostModel


@dataclass(frozen=True)
class QuantityConstraints:
    min_quantity: float = 1.0
    step_size: float = 1.0
    max_quantity: float | None = None
    min_notional: float = 0.0

    def __post_init__(self):
        if not isfinite(self.min_quantity) or self.min_quantity <= 0:
            raise ValueError("min_quantity must be finite and positive")
        if not isfinite(self.step_size) or self.step_size <= 0:
            raise ValueError("step_size must be finite and positive")
        if self.max_quantity is not None and (
            not isfinite(self.max_quantity) or self.max_quantity < self.min_quantity
        ):
            raise ValueError("max_quantity must be finite and >= min_quantity")
        if not isfinite(self.min_notional) or self.min_notional < 0:
            raise ValueError("min_notional must be finite and non-negative")


WHOLE_UNIT_CONSTRAINTS = QuantityConstraints()


@dataclass(frozen=True)
class SignalDecision:
    action: DecisionAction
    reason: Reason
    stop_distance: float | None = None
    target_distance: float | None = None
    stop_price: float | None = None
    target_price: float | None = None
    trailing_atr_multiple: float | None = None
    stop_reason: Reason | None = None
    target_reason: Reason | None = None
    cash_fraction: float = 1.0


SignalPolicy = Callable[[Sequence[Bar], bool | Side | None, int], SignalDecision | None]


@dataclass(frozen=True)
class Fill:
    side: Side
    reason: Reason | Literal["tick_entry", "tick_stop", "tick_exit"]
    signal_session: str | None
    fill_session: str
    reference_price: float
    fill_price: float
    quantity: float
    commission: float
    execution_type: str = "market"


@dataclass(frozen=True)
class RejectedOrder:
    side: Side
    reason: Reason
    signal_session: str | None
    attempted_session: str
    detail: str


@dataclass(frozen=True)
class Trade:
    entry: Fill
    exit: Fill
    gross_pnl: float
    total_costs: float
    net_pnl: float
    return_on_entry_cost: float
    financing_cost: float = 0.0


@dataclass(frozen=True)
class EquityPoint:
    session: str
    cash: float
    quantity: float
    equity: float


@dataclass(frozen=True)
class BacktestResult:
    initial_capital: float
    final_capital: float
    fills: tuple[Fill, ...]
    rejected_orders: tuple[RejectedOrder, ...]
    trades: tuple[Trade, ...]
    equity_curve: tuple[EquityPoint, ...]
    total_costs: float
    return_fraction: float
    financing_costs: float = 0.0


@dataclass(frozen=True)
class LoadedDataset:
    bars: tuple[Bar, ...]
    archive_count: int
    milliseconds_rows: int
    microseconds_rows: int
    manifest_sha256: str


@dataclass(frozen=True)
class WindowMetrics:
    start_session: str
    end_session: str
    starting_equity: float
    final_equity: float
    net_return_pct: float
    max_drawdown_pct: float
    trade_count: int
    profit_factor: float | None
    expectancy_usdt: float | None
    win_rate_pct: float | None
    exposure_pct: float
    total_costs_usdt: float


def _format_utc_timestamp(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise ValueError("timestamp must be timezone-aware UTC")
    value = value.astimezone(timezone.utc)
    if value.microsecond == 0:
        precision = "seconds"
    elif value.microsecond % 1000 == 0:
        precision = "milliseconds"
    else:
        precision = "microseconds"
    return value.isoformat(timespec=precision).replace("+00:00", "Z")


def _bar_datetime(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("bar timestamp must be a string")
    if len(value) == 10:
        try:
            parsed_date = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("bar has invalid ISO session date") from exc
        if parsed_date.isoformat() != value:
            raise ValueError("daily bar session must use YYYY-MM-DD")
        return datetime.combine(parsed_date, time.min, tzinfo=timezone.utc)
    if not value.endswith("Z"):
        raise ValueError("intraday bar timestamp must be explicit UTC ending in Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise ValueError("bar has invalid ISO UTC timestamp") from exc
    if _format_utc_timestamp(parsed) != value:
        raise ValueError("intraday bar timestamp is not canonical UTC")
    return parsed


def _validate_bars(bars: Sequence[Bar]) -> tuple[Bar, ...]:
    data = tuple(bars)
    if not data:
        raise ValueError("at least one bar is required")
    previous = None
    for index, bar in enumerate(data):
        if not isinstance(bar, Bar):
            raise ValueError(f"bar {index} is not a Bar")
        try:
            parsed = _bar_datetime(bar.session)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"bar {index} has invalid ISO UTC timestamp") from exc
        if previous is not None and parsed <= previous:
            raise ValueError("bar sessions must be strictly increasing")
        previous = parsed
        prices = (bar.open, bar.high, bar.low, bar.close)
        if any(not isinstance(v, (int, float)) or not isfinite(v) or v <= 0 for v in prices):
            raise ValueError(f"bar {index} has missing, non-finite, or non-positive OHLC")
        if bar.high < max(bar.open, bar.close) or bar.low > min(bar.open, bar.close) or bar.high < bar.low:
            raise ValueError(f"bar {index} has inconsistent OHLC values")
        if bar.quote_volume is not None and (
            not isinstance(bar.quote_volume, (int, float)) or not isfinite(bar.quote_volume) or bar.quote_volume < 0
        ):
            raise ValueError(f"bar {index} has invalid quote volume")
        if bar.close_time is not None:
            try:
                closed = _bar_datetime(bar.close_time)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"bar {index} has invalid close timestamp") from exc
            if closed <= parsed:
                raise ValueError(f"bar {index} close timestamp must follow its open timestamp")
    return data


def _timestamp(value: str, label: str) -> tuple[datetime, int, int]:
    try:
        ts = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be an integer timestamp") from exc
    if ts < 0:
        raise ValueError(f"{label} cannot be negative")
    unit = 1_000_000 if ts >= 10**14 else 1_000
    seconds, remainder = divmod(ts, unit)
    micros = remainder if unit == 1_000_000 else remainder * 1_000
    return datetime.fromtimestamp(seconds, tz=timezone.utc).replace(microsecond=micros), unit, ts


INTERVAL_SECONDS = {"1d": 86_400, "4h": 14_400}


def parse_binance_kline_row(
    row: Sequence[str], *, source: str = "kline", interval: str = "1d"
) -> tuple[Bar, int]:
    if interval not in INTERVAL_SECONDS:
        raise ValueError(f"{source}: unsupported kline interval {interval}")
    if len(row) != 12:
        raise ValueError(f"{source}: expected 12 CSV columns, found {len(row)}")
    opened, unit, open_ts = _timestamp(row[0], f"{source} open time")
    closed, close_unit, close_ts = _timestamp(row[6], f"{source} close time")
    if close_unit != unit or close_ts != open_ts + INTERVAL_SECONDS[interval] * unit - 1:
        raise ValueError(f"{source}: close time does not match a {interval} UTC candle")
    if (unit == 1_000_000) != (opened.date() >= TIMESTAMP_SWITCH_DATE):
        raise ValueError(f"{source}: timestamp unit disagrees with Binance's 2025 change")
    if interval == "1d":
        if opened.hour or opened.minute or opened.second or opened.microsecond:
            raise ValueError(f"{source}: daily open is not midnight UTC")
        session = opened.date().isoformat()
        close_time = None
    else:
        if opened.hour % 4 or opened.minute or opened.second or opened.microsecond:
            raise ValueError(f"{source}: 4h open is not aligned to the UTC four-hour grid")
        session = _format_utc_timestamp(opened)
        close_time = _format_utc_timestamp(closed)
    try:
        values = [Decimal(value) for value in row]
        o, h, low, c = values[1:5]
        base_volume, quote_volume = values[5], values[7]
        checked_volumes = (values[5], values[7], values[9], values[10])
        trade_count = int(row[8])
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{source}: malformed numeric field") from exc
    if any(not v.is_finite() or v <= 0 for v in (o, h, low, c)):
        raise ValueError(f"{source}: OHLC must be finite and positive")
    if h < max(o, c) or low > min(o, c) or h < low:
        raise ValueError(f"{source}: inconsistent OHLC")
    if any(not v.is_finite() or v < 0 for v in checked_volumes) or trade_count < 0:
        raise ValueError(f"{source}: invalid volume or trade count")
    return Bar(session, float(o), float(h), float(low), float(c), float(quote_volume), close_time), unit


def _month_names(
    start: date, end: date, *, symbol: str = "BTCUSDT", interval: str = "1d"
) -> tuple[str, ...]:
    if start > end:
        raise ValueError("start date must not follow end date")
    if not symbol or not symbol.isalnum():
        raise ValueError("symbol must contain only letters and digits")
    if interval not in INTERVAL_SECONDS:
        raise ValueError(f"unsupported kline interval {interval}")
    names = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        names.append(f"{symbol}-{interval}-{year:04d}-{month:02d}.zip")
        if month == 12:
            year, month = year + 1, 1
        else:
            month += 1
    return tuple(names)


def _expected_bar_opens(start: date, end: date, interval: str) -> tuple[str, ...]:
    if start > end:
        raise ValueError("start date must not follow end date")
    if interval not in INTERVAL_SECONDS:
        raise ValueError(f"unsupported kline interval {interval}")
    step = timedelta(seconds=INTERVAL_SECONDS[interval])
    current = datetime.combine(start, time.min, tzinfo=timezone.utc)
    final_open = datetime.combine(end + timedelta(days=1), time.min, tzinfo=timezone.utc) - step
    result = []
    while current <= final_open:
        result.append(current.date().isoformat() if interval == "1d" else _format_utc_timestamp(current))
        current += step
    return tuple(result)


def _expected_sessions(start: date, end: date) -> tuple[str, ...]:
    return _expected_bar_opens(start, end, "1d")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1_048_576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_binance_vision_klines(
    dataset_dir: str | Path, *, start_session: date = DEFAULT_START, end_session: date = DEFAULT_END,
    symbol: str = "BTCUSDT", interval: str = "1d",
) -> LoadedDataset:
    root = Path(dataset_dir)
    manifest_path = root / "download_manifest.json"
    if not manifest_path.is_file():
        raise ValueError(f"missing dataset manifest: {manifest_path}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("dataset manifest is unreadable") from exc
    expected_files = _month_names(start_session, end_session, symbol=symbol, interval=interval)
    actual_files = {p.name for p in root.glob(f"{symbol}-{interval}-????-??.zip")}
    if not set(expected_files).issubset(actual_files):
        raise ValueError("monthly archive set is missing files for requested period")
    records = manifest.get("archives")
    if not isinstance(records, list):
        raise ValueError("dataset manifest has no archive records")
    record_map = {r.get("file"): r for r in records if isinstance(r, dict)}
    if len(record_map) != len(records) or not set(expected_files).issubset(record_map):
        raise ValueError("manifest archive list is missing or duplicated")

    bars, units = [], []
    for name in expected_files:
        archive_path = root / name
        checksum_path = root / f"{name}.CHECKSUM"
        if not checksum_path.is_file():
            raise ValueError(f"missing official checksum: {checksum_path.name}")
        tokens = checksum_path.read_text(encoding="utf-8-sig").strip().split()
        if not tokens or len(tokens[0].lstrip("*")) != 64:
            raise ValueError(f"malformed official checksum: {checksum_path.name}")
        actual_sha = _sha256_file(archive_path)
        if actual_sha != tokens[0].lstrip("*").lower() or actual_sha != str(record_map[name].get("sha256", "")).lower():
            raise ValueError(f"SHA-256 mismatch: {name}")
        try:
            with zipfile.ZipFile(archive_path) as archive:
                if archive.testzip() is not None:
                    raise ValueError(f"ZIP CRC check failed: {name}")
                csv_name = name[:-4] + ".csv"
                csv_names = [n for n in archive.namelist() if n.lower().endswith(".csv")]
                if csv_names != [csv_name]:
                    raise ValueError(f"unexpected CSV contents in {name}")
                with archive.open(csv_name, "r") as binary:
                    reader = csv.reader(io.TextIOWrapper(binary, encoding="utf-8", newline=""))
                    for row_no, row in enumerate(reader, 1):
                        bar, unit = parse_binance_kline_row(row, source=f"{name}:{row_no}", interval=interval)
                        if start_session.isoformat() <= bar.session[:10] <= end_session.isoformat():
                            bars.append(bar)
                            units.append(unit)
        except (OSError, zipfile.BadZipFile, UnicodeError) as exc:
            raise ValueError(f"cannot read archive {name}") from exc

    data = _validate_bars(bars)
    if tuple(b.session for b in data) != _expected_bar_opens(start_session, end_session, interval):
        label = "daily" if interval == "1d" else interval
        raise ValueError(f"{label} UTC session grid has duplicates or missing bars")
    return LoadedDataset(
        data, len(expected_files), units.count(1_000), units.count(1_000_000), _sha256_file(manifest_path)
    )


def load_binance_quantity_constraints(snapshot_path: str | Path, *, symbol: str = "BTCUSDT") -> QuantityConstraints:
    try:
        snapshot = json.loads(Path(snapshot_path).read_text(encoding="utf-8-sig"))
        if snapshot.get("symbol") != symbol:
            raise ValueError(f"snapshot is not {symbol}")
        filters = {item["filterType"]: item for item in snapshot["filters"]}
        lot, market = filters["LOT_SIZE"], filters["MARKET_LOT_SIZE"]
        notional = filters.get("NOTIONAL")
        min_notional_filter = filters.get("MIN_NOTIONAL")
        min_qty = max(Decimal(lot["minQty"]), Decimal(market["minQty"]))
        market_step, lot_step = Decimal(market["stepSize"]), Decimal(lot["stepSize"])
        step = market_step if market_step > 0 else lot_step
        maxima = [Decimal(lot["maxQty"]), Decimal(market["maxQty"])]
        maxima = [value for value in maxima if value > 0]
        max_qty = min(maxima) if maxima else None
        if notional is not None:
            min_value = Decimal(notional["minNotional"]) if notional.get("applyMinToMarket", False) else Decimal(0)
        elif min_notional_filter is not None and min_notional_filter.get("applyToMarket", False):
            min_value = Decimal(min_notional_filter["minNotional"])
        else:
            min_value = Decimal(0)
        return QuantityConstraints(float(min_qty), float(step), float(max_qty) if max_qty else None, float(min_value))
    except (OSError, KeyError, TypeError, ValueError, InvalidOperation, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot derive {symbol} constraints from exchangeInfo snapshot") from exc


def _execution_price(reference: float, side: Side, costs: ExecutionCosts) -> float:
    if isinstance(costs, ForexCostModel):
        adjustment_pips = costs.slippage_pips_per_side
        if side == "BUY":
            adjustment_pips += costs.spread_total_pips
        price = reference + adjustment_pips * costs.pip_size * (1 if side == "BUY" else -1)
        if price <= 0:
            raise ValueError("Forex costs produce a non-positive execution price")
        return price
    impact = (costs.spread_bps / 2 + costs.slippage_bps) / 10_000
    return reference * (1 + impact if side == "BUY" else 1 - impact)


def _commission(price: float, quantity: float, costs: ExecutionCosts) -> float:
    if isinstance(costs, ForexCostModel):
        return quantity * costs.commission_usd_per_100k_eur / 100_000
    return price * quantity * costs.commission_bps / 10_000


def _floor_to_step(quantity: float, step: float) -> float:
    steps = (Decimal(str(quantity)) / Decimal(str(step))).to_integral_value(rounding=ROUND_FLOOR)
    return float(steps * Decimal(str(step)))


def _reject_quantity(quantity: float, reference: float, rules: QuantityConstraints) -> str | None:
    tolerance = max(1e-12, rules.step_size * 1e-9)
    if quantity + tolerance < rules.min_quantity:
        return "below_minimum_quantity"
    if rules.max_quantity is not None and quantity > rules.max_quantity + tolerance:
        return "above_maximum_quantity"
    steps = Decimal(str(quantity)) / Decimal(str(rules.step_size))
    if steps != steps.to_integral_value():
        return "quantity_not_on_step"
    if quantity * reference + 1e-10 < rules.min_notional:
        return "below_minimum_notional"
    return None


def _fill_cost(fill: Fill) -> float:
    return abs(fill.fill_price - fill.reference_price) * fill.quantity + fill.commission


def _buy(cash: float, reference: float, session: str, signal: str | None, reason: Reason,
         costs: ExecutionCosts, rules: QuantityConstraints) -> tuple[Fill | None, str | None]:
    price = _execution_price(reference, "BUY", costs)
    unit_cash = price + _commission(price, 1.0, costs)
    desired = cash / unit_cash
    if rules.max_quantity is not None:
        desired = min(desired, rules.max_quantity)
    qty = _floor_to_step(desired, rules.step_size)
    if qty <= 0:
        return None, "insufficient_cash_for_minimum_quantity"
    rejection = _reject_quantity(qty, reference, rules)
    if rejection:
        return None, rejection
    fee = _commission(price, qty, costs)
    if price * qty + fee > cash + 1e-8:
        qty = _floor_to_step(cash / unit_cash, rules.step_size)
        rejection = _reject_quantity(qty, reference, rules)
        if rejection:
            return None, rejection
        fee = _commission(price, qty, costs)
    if price * qty + fee > cash + 1e-7:
        return None, "insufficient_cash"
    return Fill("BUY", reason, signal, session, reference, price, qty, fee), None


def _sell(quantity: float, entry: Fill, reference: float, session: str, signal: str | None,
          reason: Reason, costs: ExecutionCosts, rules: QuantityConstraints) -> tuple[Fill | None, str | None]:
    rejection = _reject_quantity(quantity, reference, rules)
    if rejection:
        return None, rejection
    price = _execution_price(reference, "SELL", costs)
    fee = _commission(price, quantity, costs)
    return Fill("SELL", reason, signal, session, reference, price, quantity, fee), None


def _trade(entry: Fill, exit_fill: Fill, *, financing_cost: float = 0.0) -> Trade:
    if entry.side == "BUY" and exit_fill.side == "SELL":
        gross = entry.quantity * (exit_fill.reference_price - entry.reference_price)
    elif entry.side == "SELL" and exit_fill.side == "BUY":
        gross = entry.quantity * (entry.reference_price - exit_fill.reference_price)
    else:
        raise ValueError("trade fills must close a long BUY/SELL or short SELL/BUY")
    costs = fsum((_fill_cost(entry), _fill_cost(exit_fill), financing_cost))
    net = gross - costs
    entry_value = entry.quantity * entry.fill_price + entry.commission
    return Trade(entry, exit_fill, gross, costs, net, net / entry_value, financing_cost)


def _run_inputs(bars, initial_capital, costs, constraints):
    data = _validate_bars(bars)
    if not isinstance(initial_capital, (int, float)) or not isfinite(initial_capital) or initial_capital <= 0:
        raise ValueError("initial_capital must be finite and positive")
    if not isinstance(costs, (CostModel, ForexCostModel)) or not isinstance(constraints, QuantityConstraints):
        raise ValueError("invalid cost model or quantity constraints")
    return data


def _result(initial, cash, quantity, fills, rejected, trades, curve, *, financing_costs: float = 0.0):
    final = curve[-1].equity
    return BacktestResult(initial, final, tuple(fills), tuple(rejected), tuple(trades), tuple(curve),
                          fsum(_fill_cost(fill) for fill in fills) + financing_costs,
                          (final - initial) / initial, financing_costs)


def _marked_equity(
    cash: float,
    quantity: float,
    bid_price: float,
    costs: ExecutionCosts,
    *,
    financing_cost: float = 0.0,
) -> float:
    if quantity == 0:
        return cash - financing_cost
    if isinstance(costs, ForexCostModel):
        if quantity > 0:
            liquidation_bid = _execution_price(bid_price, "SELL", costs)
            return cash + quantity * liquidation_bid - _commission(liquidation_bid, quantity, costs) - financing_cost
        cover_ask = _execution_price(bid_price, "BUY", costs)
        short_quantity = abs(quantity)
        return cash - short_quantity * cover_ask - _commission(cover_ask, short_quantity, costs) - financing_cost
    if quantity < 0:
        raise ValueError("short positions require ForexCostModel")
    return cash + quantity * bid_price - financing_cost


def _exact_forex_fill(
    side: Side,
    quantity: float,
    reference: float,
    session: str,
    signal: str | None,
    reason: Reason,
    costs: ForexCostModel,
    rules: QuantityConstraints,
    *,
    execution_type: str,
) -> tuple[Fill | None, str | None]:
    rejection = _reject_quantity(quantity, reference, rules)
    if rejection:
        return None, rejection
    if execution_type == "limit":
        price = reference + (costs.spread_total_pips * costs.pip_size if side == "BUY" else 0.0)
    else:
        price = _execution_price(reference, side, costs)
    fee = _commission(price, quantity, costs)
    return Fill(side, reason, signal, session, reference, price, quantity, fee, execution_type), None


@dataclass(frozen=True)
class ForexTick:
    """Atomic EURUSD quote. Missing or unverified coverage must be flagged upstream."""
    at: datetime
    bid: float
    ask: float
    continuous: bool

    @classmethod
    def from_mt5(cls, at: datetime, bid: float, ask: float, *, digits: int, continuous: bool):
        """Normalize only one binary rounding unit at the broker's precision."""
        def exact(value):
            value = float(value)
            rounded = round(value, digits)
            if not isfinite(value) or abs(rounded - value) > ulp(value):
                raise ValueError("MT5 quote exceeds declared precision")
            return rounded

        if not isinstance(digits, int) or not 0 <= digits <= 8:
            raise ValueError("invalid MT5 digits")
        return cls(at, exact(bid), exact(ask), continuous)


def quote_to_usd(pnl, bid, ask, usd_base):
    """JPY profit buys USD at Ask, JPY liability sells USD at Bid."""
    return pnl / (ask if pnl > 0 else bid) if usd_base else pnl


def execute_eurusd_ticks(
    ticks: Sequence[ForexTick], *, signal_close: datetime, exit_close: datetime,
    side: Side, quantity: float, stop: float, costs: ForexCostModel,
    rules: QuantityConstraints, tick_size: float, min_stop_ticks: int,
    max_gap: timedelta, equity_usd: float, leverage: float,
    rollovers: Sequence[tuple[datetime, float, float]],
    zero_spread_confirmed: bool = False,
    trailing_ticks: int | None = None,
    usd_base: bool = False,
    decision_minutes: int = 60,
    conversion=None, margin_usd=None,
) -> Trade:
    """Price one H1 (optionally M5) instruction in underlying units, USD quote or USD base.

    Start at the close boundary (first eligible tick), never skip bad quotes.
    Rollover rows give signed USD costs per 100k EUR long/short, including
    calendar multipliers. Caller supplies a complete schedule and coverage flags.
    No partial fills, forced liquidation model or broker connection.
    """
    def utc(t):
        return t.utcoffset() == timedelta(0)

    if side not in ("BUY", "SELL") or costs.spread_total_pips != 0:
        raise ValueError("use BUY/SELL and zero synthetic spread with observed quotes")
    if usd_base and rollovers:
        raise ValueError("USD-base intraday only")
    if decision_minutes not in (5,60) or any(not utc(t) or t.minute % decision_minutes or t.second or t.microsecond for t in (signal_close, exit_close)) or exit_close <= signal_close:
        raise ValueError("require ordered decision boundaries")
    if not timedelta(0) < max_gap <= timedelta(hours=1):
        raise ValueError("invalid maximum tick gap")
    if any(not isfinite(x) or x <= 0 for x in (quantity, stop, tick_size, equity_usd, leverage)):
        raise ValueError("invalid EURUSD contract or order")
    if not isinstance(min_stop_ticks, int) or min_stop_ticks < 0:
        raise ValueError("invalid stop distance")
    step = Decimal(str(tick_size))
    if trailing_ticks is not None and (type(trailing_ticks) is not int or trailing_ticks <= 0 or trailing_ticks < min_stop_ticks):
        raise ValueError("invalid trailing distance")
    slip = Decimal(str(costs.slippage_pips_per_side)) * Decimal(str(costs.pip_size))
    if slip % step or Decimal(str(stop)) % step:
        raise ValueError("stop or slippage off tick grid")
    last = None
    for when, long_cost, short_cost in rollovers:
        if not utc(when) or (last is not None and when <= last) or not all(map(isfinite, (long_cost, short_cost))):
            raise ValueError("invalid rollover schedule")
        last = when

    def fill(tick, action, signal, reason):
        # Keep Bid as gross P&L reference. Charge observed spread once on BUY.
        price = Decimal(str(tick.ask if action == "BUY" else tick.bid))
        price += slip if action == "BUY" else -slip
        if price <= 0:
            raise ValueError("non-positive execution")
        return Fill(action, reason, signal, tick.at.isoformat(), tick.bid, float(price),
                    quantity, _commission(float(price), quantity, costs))

    previous = signal_close
    entry = None
    funding = 0.0
    index = 0
    long = side == "BUY"
    for tick in ticks:
        if not utc(tick.at) or tick.continuous is not True:
            raise ValueError("unverified tick coverage")
        elapsed = tick.at - previous
        if elapsed < timedelta(0) or elapsed > max_gap or (entry and not elapsed):
            raise ValueError("unordered ticks or unresolved gap")
        previous = tick.at
        if tick.bid == tick.ask and zero_spread_confirmed is not True:
            raise ValueError("unconfirmed zero spread")
        if not 0 < tick.bid <= tick.ask or not isfinite(tick.ask) or any(
            Decimal(str(x)) % step for x in (tick.bid, tick.ask)
        ):
            raise ValueError("invalid Bid/Ask")
        mark = tick.bid if long else tick.ask
        distance = (Decimal(str(mark)) - Decimal(str(stop))) * (1 if long else -1)
        if entry is None:
            if tick.at >= signal_close + timedelta(hours=1) or distance <= 0 or distance < min_stop_ticks * step:
                raise ValueError("expired entry or invalid stop")
            rejection = _reject_quantity(quantity, tick.ask if long else tick.bid, rules)
            if rejection:
                raise ValueError(rejection)
            entry = fill(tick, side, signal_close.isoformat(), "tick_entry")
            while index < len(rollovers) and rollovers[index][0] <= tick.at:
                index += 1
            margin = quantity * (1 if usd_base else entry.fill_price) / leverage
        if margin_usd is not None:
            margin=margin_usd
        while index < len(rollovers) and rollovers[index][0] <= tick.at:
            funding += rollovers[index][1 if long else 2] * quantity / 100_000
            index += 1
        unrealized = (mark - entry.fill_price) * quantity * (1 if long else -1)
        equity = equity_usd - entry.commission - funding + (conversion(unrealized,tick.at) if conversion else quote_to_usd(unrealized, tick.bid, tick.ask, usd_base))
        if equity < margin:
            raise ValueError("insufficient margin or unsupported margin event")
        if distance <= 0 or tick.at >= exit_close:
            closing = fill(tick, "SELL" if long else "BUY",
                           None if distance <= 0 else exit_close.isoformat(),
                           "tick_stop" if distance <= 0 else "tick_exit")
            if usd_base or conversion:
                def converted(price_delta):
                    if conversion:
                        return conversion(price_delta*quantity*(1 if long else -1),tick.at)
                    return quote_to_usd(price_delta * quantity * (1 if long else -1), tick.bid, tick.ask, True)
                gross = converted(closing.reference_price - entry.reference_price)
                net = converted(closing.fill_price - entry.fill_price) - entry.commission - closing.commission
                return Trade(entry, closing, gross, gross-net, net, net/(quantity+entry.commission))
            return _trade(entry, closing, financing_cost=funding)
        if trailing_ticks is not None:
            candidate = Decimal(str(mark)) + (-1 if long else 1) * step * trailing_ticks
            stop = max(stop, float(candidate)) if long else min(stop, float(candidate))
    raise ValueError("incomplete tick path")


def _short_financing_cost(entry: Fill, end_time: datetime, annual_rate: float) -> float:
    if entry.side != "SELL" or annual_rate <= 0:
        return 0.0
    start_time = _bar_datetime(entry.fill_session)
    elapsed_seconds = max(0.0, (end_time - start_time).total_seconds())
    entry_notional_usd = entry.quantity * entry.reference_price
    return entry_notional_usd * annual_rate * elapsed_seconds / (365.0 * 24 * 3600)


def run_backtest(
    bars: Sequence[Bar], *, initial_capital: float, costs: ExecutionCosts,
    constraints: QuantityConstraints = WHOLE_UNIT_CONSTRAINTS,
    signal_policy: SignalPolicy | None = None,
    signal_history: Sequence[Bar] = (),
    expected_interval_seconds: int | None = None,
    known_market_closure: Callable[[datetime, datetime], bool] | None = None,
    liquidate_on_unobserved_gap: bool = False,
    signal_history_limit: int | None = None,
    allow_short: bool = False,
    risk_fraction: float | None = None,
    max_notional_fraction: float | None = None,
    financing_annual_rate: float = 0.0,
    maximum_holding_bars: int = 168,
    cash_multiplier: Callable[[Sequence[Trade]], float] | None = None,
) -> BacktestResult:
    data = _run_inputs(bars, initial_capital, costs, constraints)
    if expected_interval_seconds is not None:
        if type(expected_interval_seconds) is not int or expected_interval_seconds <= 0:
            raise ValueError("expected_interval_seconds must be a positive integer")
        if signal_policy is None:
            raise ValueError("gap-aware execution requires an explicit signal_policy")
    if known_market_closure is not None and expected_interval_seconds is None:
        raise ValueError("known_market_closure requires gap-aware execution")
    if liquidate_on_unobserved_gap and (
        expected_interval_seconds is None or not isinstance(costs, ForexCostModel)
    ):
        raise ValueError("gap liquidation requires gap-aware Forex execution")
    if signal_history_limit is not None and (
        type(signal_history_limit) is not int or signal_history_limit <= 0
    ):
        raise ValueError("signal_history_limit must be a positive integer")
    for label, value in (("risk_fraction", risk_fraction), ("max_notional_fraction", max_notional_fraction)):
        if value is not None and (not isfinite(value) or value <= 0 or value > 1):
            raise ValueError(f"{label} must be in (0, 1]")
    if not isfinite(financing_annual_rate) or financing_annual_rate < 0:
        raise ValueError("financing_annual_rate must be finite and non-negative")
    if type(maximum_holding_bars) is not int or maximum_holding_bars <= 0:
        raise ValueError("maximum_holding_bars must be positive")
    if (allow_short or risk_fraction is not None or max_notional_fraction is not None) and not isinstance(costs, ForexCostModel):
        raise ValueError("risk-sized or short positions require ForexCostModel")
    if allow_short and max_notional_fraction is None:
        raise ValueError("short positions require an explicit notional cap")
    prefix = tuple(signal_history)
    if prefix:
        prefix = _validate_bars(prefix)
        if prefix[-1].session >= data[0].session:
            raise ValueError("signal history must end before the simulated bars")
    if signal_policy is None and prefix:
        raise ValueError("signal_history requires a signal_policy")

    initial, cash, qty = float(initial_capital), float(initial_capital), 0.0
    entry = None
    entry_index = None
    pending: tuple[SignalDecision, str] | None = None
    fills, rejected, trades, curve = [], [], [], []
    closes = [float(bar.close) for bar in data]
    full_prefix = prefix
    signal_buffer = list(prefix[-signal_history_limit:] if signal_history_limit else prefix)
    previous_bar = full_prefix[-1] if full_prefix else None
    position_stop: float | None = None
    position_target: float | None = None
    trailing_multiple: float | None = None
    favorable_extreme: float | None = None
    position_stop_reason: Reason | None = None
    position_target_reason: Reason | None = None
    financing_costs = 0.0

    def close_position(
        reference: float,
        session: str,
        signal: str | None,
        reason: Reason,
        *,
        execution_type: str = "market",
        funding_end: datetime | None = None,
    ) -> bool:
        nonlocal cash, qty, entry, entry_index, position_stop, position_target
        nonlocal trailing_multiple, favorable_extreme, financing_costs
        nonlocal position_stop_reason, position_target_reason
        if qty == 0 or entry is None:
            return False
        quantity = abs(qty)
        side: Side = "SELL" if qty > 0 else "BUY"
        if isinstance(costs, ForexCostModel):
            fill, detail = _exact_forex_fill(
                side, quantity, reference, session, signal, reason, costs, constraints,
                execution_type=execution_type,
            )
        else:
            fill, detail = _sell(quantity, entry, reference, session, signal, reason, costs, constraints)
        if fill is None:
            rejected.append(RejectedOrder(side, reason, signal, session, detail or "rejected"))
            return False
        funding = 0.0
        if qty < 0:
            end = funding_end or _bar_datetime(session)
            funding = _short_financing_cost(entry, end, financing_annual_rate)
            cash -= funding
            financing_costs += funding
        if qty > 0:
            cash += quantity * fill.fill_price - fill.commission
        else:
            cash -= quantity * fill.fill_price + fill.commission
        trades.append(_trade(entry, fill, financing_cost=funding))
        fills.append(fill)
        qty, entry, entry_index = 0.0, None, None
        position_stop = position_target = trailing_multiple = favorable_extreme = None
        position_stop_reason = position_target_reason = None
        return True

    def open_position(decision: SignalDecision, signal: str, bar: Bar, index: int) -> None:
        nonlocal cash, qty, entry, entry_index, position_stop, position_target
        nonlocal trailing_multiple, favorable_extreme
        nonlocal position_stop_reason, position_target_reason
        side: Side = decision.action  # type: ignore[assignment]
        reference = float(bar.open)
        if not isinstance(costs, ForexCostModel) or (risk_fraction is None and max_notional_fraction is None):
            if side != "BUY":
                rejected.append(RejectedOrder(side, decision.reason, signal, bar.session, "short_not_enabled"))
                return
            if not 0 < decision.cash_fraction <= 1:
                raise ValueError("invalid cash fraction")
            scale = cash_multiplier(tuple(trades)) if cash_multiplier else 1.0
            if not 0 < scale <= 1:
                raise ValueError("invalid cash multiplier")
            fill, detail = _buy(cash * decision.cash_fraction * scale, reference, bar.session, signal, decision.reason, costs, constraints)
            quantity = fill.quantity if fill is not None else 0.0
        else:
            equity = _marked_equity(cash, 0.0, reference, costs)
            entry_price = _execution_price(reference, side, costs)
            caps = []
            if max_notional_fraction is not None:
                caps.append(equity * max_notional_fraction / max(entry_price, reference))
            if side == "BUY":
                caps.append(cash / (entry_price + _commission(entry_price, 1.0, costs)))
            if constraints.max_quantity is not None:
                caps.append(constraints.max_quantity)
            if risk_fraction is not None:
                if decision.stop_price is not None:
                    stop_bid = decision.stop_price if side == "BUY" else decision.stop_price - costs.spread_total_pips * costs.pip_size
                    stop_distance = abs(reference - stop_bid)
                elif decision.stop_distance is not None:
                    stop_distance = decision.stop_distance
                else:
                    rejected.append(RejectedOrder(side, decision.reason, signal, bar.session, "risk_sizing_requires_stop"))
                    return
                round_trip_cost = (
                    costs.spread_total_pips + 2 * costs.slippage_pips_per_side
                ) * costs.pip_size + 2 * costs.commission_usd_per_100k_eur / 100_000
                if side == "SELL":
                    round_trip_cost += reference * financing_annual_rate * maximum_holding_bars * 3600 / (365 * 24 * 3600)
                risk_per_eur = stop_distance + round_trip_cost
                if risk_per_eur <= 0:
                    rejected.append(RejectedOrder(side, decision.reason, signal, bar.session, "nonpositive_risk_per_unit"))
                    return
                caps.append(equity * risk_fraction / risk_per_eur)
            if not caps:
                desired = cash / (entry_price + _commission(entry_price, 1.0, costs)) if side == "BUY" else equity / entry_price
            else:
                desired = min(caps)
            quantity = _floor_to_step(desired, constraints.step_size)
            if quantity <= 0:
                rejected.append(RejectedOrder(side, decision.reason, signal, bar.session, "below_minimum_quantity"))
                return
            detail = _reject_quantity(quantity, reference, constraints)
            if detail:
                rejected.append(RejectedOrder(side, decision.reason, signal, bar.session, detail))
                return
            fill, detail = _exact_forex_fill(
                side, quantity, reference, bar.session, signal, decision.reason,
                costs, constraints, execution_type="market",
            )
        if fill is None:
            rejected.append(RejectedOrder(side, decision.reason, signal, bar.session, detail or "rejected"))
            return
        quantity = fill.quantity
        if side == "BUY":
            cash -= quantity * fill.fill_price + fill.commission
            if cash < 0 and cash > -1e-7:
                cash = 0.0
            if cash < 0:
                raise ArithmeticError("cash balance became negative")
            qty = quantity
        else:
            if not allow_short:
                rejected.append(RejectedOrder(side, decision.reason, signal, bar.session, "short_not_enabled"))
                return
            cash += quantity * fill.fill_price - fill.commission
            qty = -quantity
        entry, entry_index = fill, index
        fills.append(fill)
        if decision.stop_price is not None:
            position_stop = decision.stop_price
        elif decision.stop_distance is not None:
            position_stop = fill.fill_price - decision.stop_distance if qty > 0 else fill.fill_price + decision.stop_distance
        else:
            position_stop = None
        if decision.target_price is not None:
            position_target = decision.target_price
        elif decision.target_distance is not None:
            position_target = fill.fill_price + decision.target_distance if qty > 0 else fill.fill_price - decision.target_distance
        else:
            position_target = None
        trailing_multiple = decision.trailing_atr_multiple
        favorable_extreme = float(bar.open)
        position_stop_reason = decision.stop_reason or "exp010_stop_loss"
        position_target_reason = decision.target_reason or "exp010_take_profit"

    for i, bar in enumerate(data):
        if expected_interval_seconds is not None and previous_bar is not None:
            previous_time, current_time = _bar_datetime(previous_bar.session), _bar_datetime(bar.session)
            elapsed = (current_time - previous_time).total_seconds()
            if elapsed != expected_interval_seconds:
                if pending is not None:
                    decision, signal = pending
                    if decision.action == "BUY" or (decision.action == "SELL" and qty == 0):
                        side = decision.action
                    else:
                        side = "SELL" if qty > 0 else "BUY"
                    rejected.append(
                        RejectedOrder(
                            side, decision.reason, signal, bar.session,
                            "cancelled_due_to_noncontiguous_bar",
                        )
                    )
                    pending = None
                known_closure = (
                    known_market_closure(previous_time, current_time)
                    if known_market_closure is not None else False
                )
                if liquidate_on_unobserved_gap and qty != 0 and not known_closure:
                    close_position(
                        float(bar.open), bar.session, None, "data_gap_liquidation",
                    )
        if pending is not None:
            decision, signal = pending
            if qty == 0 and decision.action in ("BUY", "SELL"):
                open_position(decision, signal, bar, i)
            elif qty != 0 and (decision.action == "EXIT" or (decision.action == "SELL" and qty > 0) or (decision.action == "BUY" and qty < 0)):
                close_position(float(bar.open), bar.session, signal, decision.reason)
            else:
                side = "BUY" if decision.action == "BUY" else "SELL"
                rejected.append(RejectedOrder(side, decision.reason, signal, bar.session, "position_state_mismatch"))
            pending = None

        if qty != 0 and isinstance(costs, ForexCostModel) and entry is not None:
            spread = costs.spread_total_pips * costs.pip_size
            stop_hit = target_hit = False
            if qty > 0:
                stop_hit = position_stop is not None and (bar.open <= position_stop or bar.low <= position_stop)
                target_hit = position_target is not None and (bar.open >= position_target or bar.high >= position_target)
                if stop_hit:
                    gap_through = bar.open <= position_stop
                    stop_ref = float(bar.open) if gap_through else position_stop
                    fill_time = bar.session if gap_through else (bar.close_time or bar.session)
                    close_position(stop_ref, fill_time, bar.session, position_stop_reason or "exp010_stop_loss", funding_end=_bar_datetime(bar.close_time or bar.session))
                elif target_hit:
                    close_position(position_target, bar.close_time or bar.session, bar.session, position_target_reason or "exp010_take_profit", execution_type="limit")
            else:
                ask_open, ask_high, ask_low = bar.open + spread, bar.high + spread, bar.low + spread
                stop_hit = position_stop is not None and (ask_open >= position_stop or ask_high >= position_stop)
                target_hit = position_target is not None and (ask_open <= position_target or ask_low <= position_target)
                if stop_hit:
                    gap_through = ask_open >= position_stop
                    stop_ref = float(bar.open) if gap_through else position_stop - spread
                    fill_time = bar.session if gap_through else (bar.close_time or bar.session)
                    close_position(stop_ref, fill_time, bar.session, position_stop_reason or "exp010_stop_loss", funding_end=_bar_datetime(bar.close_time or bar.session))
                elif target_hit:
                    close_position(position_target - spread, bar.close_time or bar.session, bar.session, position_target_reason or "exp010_take_profit", execution_type="limit")

        if qty < 0 and entry is not None and isinstance(costs, ForexCostModel):
            spread = costs.spread_total_pips * costs.pip_size
            mark_time = _bar_datetime(bar.close_time or bar.session)
            accrued = _short_financing_cost(entry, mark_time, financing_annual_rate)
            adverse_equity = _marked_equity(
                cash, qty, float(bar.high), costs, financing_cost=accrued,
            )
            adverse_notional = abs(qty) * (float(bar.high) + spread)
            if adverse_equity <= 0 or adverse_notional > adverse_equity + 1e-8:
                close_position(
                    float(bar.high), bar.close_time or bar.session, bar.session,
                    "margin_liquidation", funding_end=mark_time,
                )

        final_bar = i == len(data) - 1
        if final_bar and qty != 0 and entry is not None:
            close_position(float(bar.close), bar.close_time or bar.session, None, "end_of_test", funding_end=_bar_datetime(bar.close_time or bar.session))
        mark_funding = _short_financing_cost(entry, _bar_datetime(bar.close_time or bar.session), financing_annual_rate) if qty < 0 and entry else 0.0
        curve.append(EquityPoint(bar.session, cash, qty, _marked_equity(cash, qty, float(bar.close), costs, financing_cost=mark_funding)))
        if final_bar:
            previous_bar = bar
            continue

        if signal_policy is None:
            if i < SLOW_PERIOD:
                continue
            previous_fast = fmean(closes[i - FAST_PERIOD:i])
            current_fast = fmean(closes[i - FAST_PERIOD + 1:i + 1])
            previous_slow = fmean(closes[i - SLOW_PERIOD:i])
            current_slow = fmean(closes[i - SLOW_PERIOD + 1:i + 1])
            up = previous_fast <= previous_slow and current_fast > current_slow
            down = previous_fast >= previous_slow and current_fast < current_slow
            decision = SignalDecision("BUY", "sma_cross") if qty == 0 and up else (
                SignalDecision("SELL", "sma_cross") if qty > 0 and down else None
            )
        else:
            if expected_interval_seconds is not None:
                if i == 0 and full_prefix and signal_history_limit is not None:
                    history = full_prefix + (bar,)
                else:
                    history = tuple(signal_buffer + [bar])
            else:
                history = prefix + data[:i + 1]
            bars_held = i - entry_index + 1 if entry_index is not None else 0
            position_state: bool | Side | None = ("BUY" if qty > 0 else "SELL" if qty < 0 else None) if allow_short else qty > 0
            decision = signal_policy(history, position_state, bars_held)
            if decision is not None and not isinstance(decision, SignalDecision):
                raise ValueError("signal policy must return SignalDecision or None")

        if decision is not None:
            if qty == 0 and decision.action == "BUY":
                pending = (decision, bar.session)
            elif qty == 0 and decision.action == "SELL" and allow_short:
                pending = (decision, bar.session)
            elif qty > 0 and (decision.action == "EXIT" or decision.action == "SELL"):
                pending = (decision, bar.session)
            elif qty < 0 and (decision.action == "EXIT" or decision.action == "BUY"):
                pending = (decision, bar.session)

            if qty != 0 and decision.trailing_atr_multiple is not None and decision.stop_distance is not None:
                multiple = decision.trailing_atr_multiple
                atr = decision.stop_distance
                if qty > 0:
                    favorable_extreme = max(favorable_extreme or bar.high, bar.high)
                    candidate_stop = favorable_extreme - multiple * atr
                    position_stop = max(position_stop, candidate_stop) if position_stop is not None else candidate_stop
                else:
                    spread = costs.spread_total_pips * costs.pip_size if isinstance(costs, ForexCostModel) else 0.0
                    favorable_extreme = min(favorable_extreme or (bar.low + spread), bar.low + spread)
                    candidate_stop = favorable_extreme + multiple * atr
                    position_stop = min(position_stop, candidate_stop) if position_stop is not None else candidate_stop
        if expected_interval_seconds is not None:
            signal_buffer.append(bar)
            if signal_history_limit is not None and len(signal_buffer) > signal_history_limit:
                del signal_buffer[:-signal_history_limit]
        previous_bar = bar
    return _result(initial, cash, qty, fills, rejected, trades, curve, financing_costs=financing_costs)


def _simple_rsi(history: Sequence[Bar], period: int) -> float | None:
    if period <= 0 or len(history) < period + 1:
        return None
    changes = [history[i].close - history[i - 1].close for i in range(len(history) - period, len(history))]
    gains = fmean(max(change, 0.0) for change in changes)
    losses = fmean(max(-change, 0.0) for change in changes)
    if gains == 0 and losses == 0:
        return 50.0
    if losses == 0:
        return 100.0
    return 100.0 - 100.0 / (1.0 + gains / losses)


def _simple_ema(history: Sequence[Bar], period: int) -> float | None:
    """Return an EMA seeded by the first period closes in the observed history."""
    if period <= 0 or len(history) < period:
        return None
    value = fmean(bar.close for bar in history[:period])
    alpha = 2.0 / (period + 1)
    for bar in history[period:]:
        value = alpha * bar.close + (1.0 - alpha) * value
    return value


def _true_range_at(history: Sequence[Bar], index: int) -> float:
    if index <= 0 or index >= len(history):
        raise ValueError("true range requires a bar and its prior close")
    bar, previous = history[index], history[index - 1]
    return max(bar.high - bar.low, abs(bar.high - previous.close), abs(bar.low - previous.close))


def _mean_quote_volume(bars: Sequence[Bar]) -> float | None:
    if not bars or any(bar.quote_volume is None for bar in bars):
        return None
    return fmean(float(bar.quote_volume) for bar in bars)


def _trl009_weekly_history_gap(previous: datetime, current: datetime) -> bool:
    """Recognize the ordinary Friday-to-Sunday FX closure for position handling."""
    new_york = ZoneInfo("America/New_York")
    prior_local, current_local = previous.astimezone(new_york), current.astimezone(new_york)
    elapsed = (current - previous).total_seconds()
    return (
        prior_local.weekday() == 4 and prior_local.hour == 16
        and current_local.weekday() == 6 and current_local.hour in (17, 18)
        and 47 * 3600 <= elapsed <= 50 * 3600
    )


def _trl009_observed_history(history: Sequence[Bar]) -> tuple[Bar, ...]:
    """Return observed H1 bars in order without filling or compressing timestamps."""
    return tuple(history)


def make_trl009_policy(experiment_id: str, parameters: dict, *, spread_pips: float = 1.0) -> SignalPolicy:
    """Construct one preregistered TRL-009 policy; no parameter search is performed."""
    if experiment_id == "EXP-021":
        def directional(history, position, bars_held):
            close = history[-1].close
            if position:
                channel = history[-25:-1]
                if (bars_held >= 168 or
                    (position == "BUY" and close < min(b.low for b in channel)) or
                    (position == "SELL" and close > max(b.high for b in channel))):
                    return SignalDecision("EXIT", "exp021_exit")
                return None
            if len(history) < 121:
                return None
            channel = history[-49:-1]
            if close > max(b.high for b in channel):
                side = "BUY"
            elif close < min(b.low for b in channel):
                side = "SELL"
            else:
                return None
            fast = fmean(b.close for b in history[-24:])
            slow = fmean(b.close for b in history[-120:])
            if (side == "BUY" and fast <= slow) or (side == "SELL" and fast >= slow):
                return None
            atr = fmean(_true_range_at(history, i) for i in range(len(history)-24, len(history)))
            if atr > 0:
                return SignalDecision(side, "exp021_breakout", stop_distance=2*atr, stop_reason="exp021_stop")
            return None
        return directional
    if experiment_id == "EXP-010":
        management = str(parameters["management"])
        if management not in ("A", "B"):
            raise ValueError("EXP-010 management must be A or B")
        state = None

        def new_state() -> dict:
            return {
                "last_time": None, "last_session": None, "bars": [], "true_ranges": [],
                "ema": {period: None for period in (12, 21, 26, 81, 200)},
                "seed": {period: [] for period in (12, 21, 26, 81, 200)},
                "macd_main": None, "macd_signal": None, "macd_signal_seed": [],
                "stoch_raw": [], "stoch_main": [], "latest": None,
                "indicator_counts": {
                    "signal_eligible_bars": 0, "ema21_ema81_ready": 0,
                    "ema200_ready": 0, "macd_main_and_signal_ready": 0,
                    "stochastic_main_ready": 0, "stochastic_signal_ready": 0,
                    "atr14_ready": 0, "ema_cross_up": 0, "ema_cross_down": 0,
                    "macd_cross_up": 0, "macd_cross_down": 0,
                    "composite_buy": 0, "composite_sell": 0,
                },
            }

        def update_ema(ema_state: dict, seed_state: dict, period: int, value: float) -> float | None:
            current = ema_state[period]
            if current is None:
                seed_state[period].append(value)
                if len(seed_state[period]) < period:
                    return None
                current = fmean(seed_state[period])
                ema_state[period] = current
                return current
            current = (2.0 / (period + 1)) * value + (1.0 - 2.0 / (period + 1)) * current
            ema_state[period] = current
            return current

        def process(history: Sequence[Bar]) -> dict | None:
            nonlocal state
            if state is None:
                state = new_state()
                pending_bars = history
            else:
                last_session = state["last_session"]
                if last_session is None:
                    pending_bars = history
                elif history and history[-1].session == last_session:
                    pending_bars = ()
                elif len(history) >= 2 and history[-2].session == last_session:
                    pending_bars = history[-1:]
                else:
                    positions = [index for index, item in enumerate(history) if item.session == last_session]
                    if positions:
                        pending_bars = history[positions[-1] + 1:]
                    elif history and _bar_datetime(history[-1].session) > state["last_time"]:
                        pending_bars = history[-1:]
                    else:
                        pending_bars = ()
            for bar in pending_bars:
                current_time = _bar_datetime(bar.session)
                last_time = state["last_time"]
                if last_time is not None and current_time <= last_time:
                    continue
                bars = state["bars"]
                prior = bars[-1] if bars else None
                previous_ema21, previous_ema81 = state["ema"][21], state["ema"][81]
                previous_macd, previous_macd_signal = state["macd_main"], state["macd_signal"]
                ema12 = update_ema(state["ema"], state["seed"], 12, bar.close)
                ema21 = update_ema(state["ema"], state["seed"], 21, bar.close)
                ema26 = update_ema(state["ema"], state["seed"], 26, bar.close)
                ema81 = update_ema(state["ema"], state["seed"], 81, bar.close)
                ema200 = update_ema(state["ema"], state["seed"], 200, bar.close)
                macd_main = ema12 - ema26 if ema12 is not None and ema26 is not None else None
                if macd_main is None:
                    macd_signal = None
                elif state["macd_signal"] is None:
                    state["macd_signal_seed"].append(macd_main)
                    if len(state["macd_signal_seed"]) == 9:
                        macd_signal = fmean(state["macd_signal_seed"])
                        state["macd_signal"] = macd_signal
                    else:
                        macd_signal = None
                else:
                    macd_signal = (2.0 / 10) * macd_main + (8.0 / 10) * state["macd_signal"]
                    state["macd_signal"] = macd_signal
                state["macd_main"] = macd_main
                if prior is not None:
                    state["true_ranges"].append(max(
                        bar.high - bar.low,
                        abs(bar.high - prior.close),
                        abs(bar.low - prior.close),
                    ))
                if len(state["true_ranges"]) > 256:
                    del state["true_ranges"][:-256]
                raw_stoch = None
                lookback = bars[-9:] + [bar]
                if len(lookback) == 10:
                    low, high = min(item.low for item in lookback), max(item.high for item in lookback)
                    raw_stoch = 50.0 if high == low else 100.0 * (bar.close - low) / (high - low)
                    state["stoch_raw"].append(raw_stoch)
                    state["stoch_raw"] = state["stoch_raw"][-5:]
                stoch_main = fmean(state["stoch_raw"]) if len(state["stoch_raw"]) == 5 else None
                if stoch_main is not None:
                    state["stoch_main"].append(stoch_main)
                    state["stoch_main"] = state["stoch_main"][-3:]
                stoch_signal = fmean(state["stoch_main"]) if len(state["stoch_main"]) == 3 else None
                atr = fmean(state["true_ranges"][-14:]) if len(state["true_ranges"]) >= 14 else None
                ema_up = (
                    previous_ema21 is not None and previous_ema81 is not None
                    and ema21 is not None and ema81 is not None
                    and previous_ema21 <= previous_ema81 and ema21 > ema81
                )
                ema_down = (
                    previous_ema21 is not None and previous_ema81 is not None
                    and ema21 is not None and ema81 is not None
                    and previous_ema21 >= previous_ema81 and ema21 < ema81
                )
                macd_up = (
                    previous_macd is not None and previous_macd_signal is not None
                    and macd_main is not None and macd_signal is not None
                    and previous_macd <= previous_macd_signal and macd_main > macd_signal
                )
                macd_down = (
                    previous_macd is not None and previous_macd_signal is not None
                    and macd_main is not None and macd_signal is not None
                    and previous_macd >= previous_macd_signal and macd_main < macd_signal
                )
                buy = ema_up and macd_up and stoch_main is not None and stoch_main >= 80.0
                sell = ema_down and macd_down and stoch_main is not None and stoch_main <= 20.0
                counts = state["indicator_counts"]
                counts["signal_eligible_bars"] += 1
                counts["ema21_ema81_ready"] += int(ema21 is not None and ema81 is not None)
                counts["ema200_ready"] += int(ema200 is not None)
                counts["macd_main_and_signal_ready"] += int(macd_main is not None and macd_signal is not None)
                counts["stochastic_main_ready"] += int(stoch_main is not None)
                counts["stochastic_signal_ready"] += int(stoch_signal is not None)
                counts["atr14_ready"] += int(atr is not None)
                counts["ema_cross_up"] += int(ema_up)
                counts["ema_cross_down"] += int(ema_down)
                counts["macd_cross_up"] += int(macd_up)
                counts["macd_cross_down"] += int(macd_down)
                counts["composite_buy"] += int(buy)
                counts["composite_sell"] += int(sell)
                state["bars"].append(bar)
                if len(state["bars"]) > 16:
                    del state["bars"][:-16]
                state["last_time"] = current_time
                state["last_session"] = bar.session
                state["latest"] = {
                    "bar": bar, "atr": atr, "ema200": ema200,
                    "buy": bool(buy), "sell": bool(sell), "stochastic_main": stoch_main,
                    "stochastic_signal": stoch_signal,
                }
            return state["latest"]

        def policy(history: Sequence[Bar], position: bool | Side | None, bars_held: int) -> SignalDecision | None:
            current = process(history)
            if current is None:
                return None
            atr, bar = current["atr"], current["bar"]
            is_long = position is True or position == "BUY"
            is_short = position == "SELL"
            if is_long or is_short:
                if bars_held >= 168:
                    return SignalDecision("EXIT", "exp010_time_exit")
                if (is_long and current["sell"]) or (is_short and current["buy"]):
                    return SignalDecision("EXIT", "exp010_opposite_signal_exit")
                if management == "B" and atr is not None:
                    return SignalDecision("HOLD", "exp010_stop_loss", stop_distance=atr, trailing_atr_multiple=3.0)
                return SignalDecision("HOLD", "exp010_stop_loss")
            if atr is None:
                return None
            if current["buy"]:
                strength = "strong" if current["ema200"] is not None and bar.close > current["ema200"] else "weak"
                return SignalDecision(
                    "BUY", f"exp010_long_{strength}", stop_distance=2.0 * atr,
                    target_distance=3.0 * atr if management == "A" else None,
                    trailing_atr_multiple=3.0 if management == "B" else None,
                    stop_reason="exp010_stop_loss", target_reason="exp010_take_profit",
                )
            if current["sell"]:
                strength = "strong" if current["ema200"] is not None and bar.close < current["ema200"] else "weak"
                return SignalDecision(
                    "SELL", f"exp010_short_{strength}", stop_distance=2.0 * atr,
                    target_distance=3.0 * atr if management == "A" else None,
                    trailing_atr_multiple=3.0 if management == "B" else None,
                    stop_reason="exp010_stop_loss", target_reason="exp010_take_profit",
                )
            return None

        def indicator_diagnostics() -> dict:
            return dict(state["indicator_counts"]) if state is not None else {}

        setattr(policy, "indicator_diagnostics", indicator_diagnostics)
        return policy

    if experiment_id == "EXP-011":
        session_name = str(parameters["session"])
        if session_name not in ("LONDON", "NEW_YORK"):
            raise ValueError("EXP-011 session must be LONDON or NEW_YORK")
        window = "Europe/London" if session_name == "LONDON" else "America/New_York"
        zone = ZoneInfo(window)
        range_zone = ZoneInfo("Europe/London")
        spread = spread_pips * 0.0001
        range_hours = tuple(range(8)) if session_name == "LONDON" else tuple(range(8, 12))
        attempted_dates: set[date] = set()
        active_date: date | None = None

        def policy(history: Sequence[Bar], position: bool | Side | None, bars_held: int) -> SignalDecision | None:
            nonlocal active_date
            current = history[-1]
            stamp = _bar_datetime(current.session)
            local = stamp.astimezone(zone)
            session_date = local.date()
            if position is not None and position is not False:
                if active_date is not None and (session_date != active_date or local.hour >= 11):
                    active_date = None
                    return SignalDecision("EXIT", "exp011_time_exit")
                return None
            if active_date is not None:
                active_date = None
            if session_date in attempted_dates or local.hour not in (8, 9, 10):
                return None
            bars = _trl009_observed_history(history)
            selected = []
            for item in bars:
                item_time = _bar_datetime(item.session)
                range_local = item_time.astimezone(range_zone)
                if range_local.date() == session_date and range_local.hour in range_hours:
                    if _bar_datetime(item.close_time or item.session) <= stamp:
                        selected.append((range_local.hour, item))
            by_hour = {hour: item for hour, item in selected}
            if tuple(sorted(by_hour)) != range_hours or len(selected) != len(range_hours):
                return None
            range_bars = [by_hour[hour] for hour in range_hours]
            if any(
                (_bar_datetime(range_bars[i].session) - _bar_datetime(range_bars[i - 1].session)).total_seconds() != 3600
                for i in range(1, len(range_bars))
            ):
                return None
            range_high = max(item.high for item in range_bars)
            range_low = min(item.low for item in range_bars)
            if current.close > range_high:
                attempted_dates.add(session_date)
                active_date = session_date
                if session_name == "LONDON":
                    reason = "exp011_london_breakout"
                else:
                    reason = "exp011_ny_breakout"
                return SignalDecision(
                    "BUY", reason, stop_price=range_low,
                    stop_reason="exp011_stop_loss",
                )
            if current.close < range_low:
                attempted_dates.add(session_date)
                active_date = session_date
                reason = "exp011_london_breakout" if session_name == "LONDON" else "exp011_ny_breakout"
                return SignalDecision(
                    "SELL", reason, stop_price=range_high + spread,
                    stop_reason="exp011_stop_loss",
                )
            return None
        return policy

    if experiment_id == "EXP-012":
        shock_multiple = float(parameters["shock_multiple"])
        if shock_multiple not in (2.0, 3.0):
            raise ValueError("EXP-012 shock_multiple must be one of the two frozen values 2 or 3")
        spread = spread_pips * 0.0001

        def policy(history: Sequence[Bar], position: bool | Side | None, bars_held: int) -> SignalDecision | None:
            if position is not None and position is not False:
                if bars_held >= 12:
                    return SignalDecision("EXIT", "exp012_time_exit")
                return None
            bars = _trl009_observed_history(history)
            if len(bars) < 50:
                return None
            true_ranges = [
                _true_range_at(bars, index) for index in range(1, len(bars))
            ]
            prior_48 = true_ranges[-49:-1]
            prior_14 = true_ranges[-15:-1]
            if len(prior_48) != 48 or len(prior_14) != 14:
                return None
            typical = median(prior_48)
            atr = fmean(prior_14)
            if typical <= 0 or atr <= 0:
                return None
            current = bars[-1]
            current_range = current.high - current.low
            if current_range <= 0 or _true_range_at(bars, len(bars) - 1) < shock_multiple * typical:
                return None
            close_location = (current.close - current.low) / current_range
            midpoint = (current.high + current.low) / 2.0
            if current.close < current.open and close_location <= 0.20:
                return SignalDecision(
                    "BUY", "exp012_shock_reversal", stop_distance=1.5 * atr,
                    target_price=midpoint, stop_reason="exp012_stop_loss",
                    target_reason="exp012_midpoint_target",
                )
            if current.close > current.open and close_location >= 0.80:
                return SignalDecision(
                    "SELL", "exp012_shock_reversal", stop_distance=1.5 * atr,
                    target_price=midpoint + spread, stop_reason="exp012_stop_loss",
                    target_reason="exp012_midpoint_target",
                )
            return None
        return policy

    raise ValueError(f"unknown TRL-009 experiment: {experiment_id}")


def make_exp_strategy_policy(experiment_id: str, parameters: dict) -> SignalPolicy:
    if experiment_id == "EXP-002":
        entry_lookback = int(parameters["entry_lookback"])
        exit_lookback = int(parameters["exit_lookback"])

        def donchian(history: Sequence[Bar], in_position: bool, bars_held: int) -> SignalDecision | None:
            current = history[-1]
            if in_position:
                if len(history) >= exit_lookback + 1:
                    prior_lows = [bar.low for bar in history[-exit_lookback - 1:-1]]
                    if current.close < min(prior_lows):
                        return SignalDecision("SELL", "exp002_channel_exit")
            elif len(history) >= entry_lookback + 1:
                prior_highs = [bar.high for bar in history[-entry_lookback - 1:-1]]
                if current.close > max(prior_highs):
                    return SignalDecision("BUY", "exp002_channel_breakout")
            return None

        return donchian

    if experiment_id == "EXP-003":
        period = int(parameters["rsi_period"])
        entry_threshold = float(parameters["entry_threshold"])
        exit_threshold = float(parameters["exit_threshold"])
        maximum_held_bars = int(parameters["maximum_held_bars"])

        def mean_reversion(history: Sequence[Bar], in_position: bool, bars_held: int) -> SignalDecision | None:
            value = _simple_rsi(history, period)
            if value is None:
                return None
            if in_position:
                if bars_held >= maximum_held_bars:
                    return SignalDecision("SELL", "exp003_time_stop")
                if value >= exit_threshold:
                    return SignalDecision("SELL", "exp003_rsi_exit")
            elif value <= entry_threshold:
                return SignalDecision("BUY", "exp003_rsi_entry")
            return None

        return mean_reversion

    if experiment_id == "EXP-004":
        shock_multiple = float(parameters["shock_multiple"])
        maximum_held_bars = int(parameters["maximum_held_bars"])
        atr_period = 14

        def volatility_shock(history: Sequence[Bar], in_position: bool, bars_held: int) -> SignalDecision | None:
            if in_position:
                if bars_held >= maximum_held_bars:
                    return SignalDecision("SELL", "exp004_time_stop")
                return None
            prior = history[:-1]
            if len(prior) < atr_period + 1:
                return None
            prior_window = prior[-atr_period:]
            ranges = []
            start = len(prior) - atr_period
            for index, bar in enumerate(prior_window, start):
                previous_close = prior[index - 1].close
                ranges.append(max(bar.high - bar.low, abs(bar.high - previous_close), abs(bar.low - previous_close)))
            normalized_atr = fmean(ranges) / prior[-1].close
            positive_return = history[-1].close / prior[-1].close - 1.0
            if positive_return >= shock_multiple * normalized_atr:
                return SignalDecision("BUY", "exp004_volatility_shock")
            return None

        return volatility_shock

    if experiment_id == "EXP-005":
        breakout_lookback = int(parameters["breakout_lookback"])
        if breakout_lookback not in (12, 24):
            raise ValueError("EXP-005 breakout_lookback must be 12 or 24")

        def compression_breakout(history: Sequence[Bar], in_position: bool, bars_held: int) -> SignalDecision | None:
            index = len(history) - 1
            current = history[-1]
            if in_position:
                if bars_held >= 18:
                    return SignalDecision("SELL", "exp005_time_stop")
                if index >= 6 and current.close < min(bar.low for bar in history[index - 6:index]):
                    return SignalDecision("SELL", "exp005_trailing_exit")
                return None
            if index < 31 or current.quote_volume is None:
                return None
            short_ranges = [_true_range_at(history, i) for i in range(index - 6, index)]
            reference_ranges = [_true_range_at(history, i) for i in range(index - 30, index - 6)]
            reference_mean = fmean(reference_ranges)
            if reference_mean <= 0:
                return None
            prior_volumes = _mean_quote_volume(history[index - 24:index])
            if prior_volumes is None or prior_volumes <= 0:
                return None
            prior_highs = [bar.high for bar in history[index - breakout_lookback:index]]
            if (
                fmean(short_ranges) <= 0.65 * reference_mean
                and current.close > max(prior_highs)
                and current.quote_volume >= 1.25 * prior_volumes
            ):
                return SignalDecision("BUY", "exp005_compression_breakout")
            return None

        return compression_breakout

    if experiment_id == "EXP-006":
        shock_multiple = float(parameters["shock_multiple"])
        if shock_multiple not in (2.0, 2.5):
            raise ValueError("EXP-006 shock_multiple must be 2.0 or 2.5")

        def high_volume_shock_reversal(history: Sequence[Bar], in_position: bool, bars_held: int) -> SignalDecision | None:
            index = len(history) - 1
            current = history[-1]
            if in_position:
                if bars_held >= 12:
                    return SignalDecision("SELL", "exp006_time_stop")
                if index >= 6 and current.close >= fmean(bar.close for bar in history[index - 6:index]):
                    return SignalDecision("SELL", "exp006_reversion_exit")
                return None
            if index < 25 or current.quote_volume is None:
                return None
            previous_close = history[index - 1].close
            prior_ranges = [_true_range_at(history, i) for i in range(index - 24, index)]
            prior_volumes = _mean_quote_volume(history[index - 24:index])
            if prior_volumes is None or prior_volumes <= 0:
                return None
            negative_return = current.close / previous_close - 1.0
            normalized_range = fmean(prior_ranges) / previous_close
            if negative_return <= -shock_multiple * normalized_range and current.quote_volume >= 2.0 * prior_volumes:
                return SignalDecision("BUY", "exp006_capitulation_entry")
            return None

        return high_volume_shock_reversal

    if experiment_id == "EXP-007":
        entry_lookback = int(parameters["entry_lookback"])
        exit_lookback = int(parameters["exit_lookback"])
        maximum_held_bars = int(parameters["maximum_held_bars"])
        if min(entry_lookback, exit_lookback, maximum_held_bars) <= 0:
            raise ValueError("EXP-007 lookbacks and maximum holding period must be positive")

        def trend_continuation(history: Sequence[Bar], in_position: bool, bars_held: int) -> SignalDecision | None:
            index = len(history) - 1
            current = history[-1]
            if in_position:
                if bars_held >= maximum_held_bars:
                    return SignalDecision("SELL", "exp007_time_stop")
                if index >= exit_lookback:
                    prior_lows = [bar.low for bar in history[index - exit_lookback:index]]
                    if current.close < min(prior_lows):
                        return SignalDecision("SELL", "exp007_channel_exit")
            elif index >= entry_lookback:
                prior_highs = [bar.high for bar in history[index - entry_lookback:index]]
                if current.close > max(prior_highs):
                    return SignalDecision("BUY", "exp007_channel_breakout")
            return None

        return trend_continuation

    if experiment_id == "EXP-008":
        period = int(parameters["rsi_period"])
        entry_threshold = float(parameters["entry_threshold"])
        exit_threshold = float(parameters["exit_threshold"])
        maximum_held_bars = int(parameters["maximum_held_bars"])
        if (
            period <= 0 or maximum_held_bars <= 0
            or not 0 <= entry_threshold < exit_threshold <= 100
        ):
            raise ValueError("invalid EXP-008 RSI parameters")

        def mean_reversion(history: Sequence[Bar], in_position: bool, bars_held: int) -> SignalDecision | None:
            if in_position and bars_held >= maximum_held_bars:
                return SignalDecision("SELL", "exp008_time_stop")
            value = _simple_rsi(history, period)
            if value is None:
                return None
            if in_position and value >= exit_threshold:
                return SignalDecision("SELL", "exp008_rsi_exit")
            if not in_position and value <= entry_threshold:
                return SignalDecision("BUY", "exp008_rsi_entry")
            return None

        return mean_reversion

    if experiment_id == "EXP-009":
        breakout_lookback = int(parameters["breakout_lookback"])
        short_range_bars = int(parameters["short_range_bars"])
        reference_bars = int(parameters["reference_bars"])
        compression_ratio = float(parameters["compression_ratio"])
        exit_lookback = int(parameters["exit_lookback"])
        maximum_held_bars = int(parameters["maximum_held_bars"])
        if (
            breakout_lookback <= 0 or short_range_bars <= 0 or reference_bars <= 0
            or exit_lookback <= 0 or maximum_held_bars <= 0
            or not 0 < compression_ratio < 1
        ):
            raise ValueError("invalid EXP-009 compression-breakout parameters")

        def compressed_volatility_breakout(
            history: Sequence[Bar], in_position: bool, bars_held: int
        ) -> SignalDecision | None:
            index = len(history) - 1
            current = history[-1]
            if in_position:
                if bars_held >= maximum_held_bars:
                    return SignalDecision("SELL", "exp009_time_stop")
                if index >= exit_lookback:
                    prior_lows = [bar.low for bar in history[index - exit_lookback:index]]
                    if current.close < min(prior_lows):
                        return SignalDecision("SELL", "exp009_channel_exit")
                return None

            needed = short_range_bars + reference_bars + 1
            if index < needed or index < breakout_lookback:
                return None
            short_start = index - short_range_bars
            reference_start = short_start - reference_bars
            short_mean = fmean(
                _true_range_at(history, i) for i in range(short_start, index)
            )
            reference_mean = fmean(
                _true_range_at(history, i) for i in range(reference_start, short_start)
            )
            prior_highs = [bar.high for bar in history[index - breakout_lookback:index]]
            if reference_mean > 0 and short_mean <= compression_ratio * reference_mean:
                if current.close > max(prior_highs):
                    return SignalDecision("BUY", "exp009_compression_breakout")
            return None

        return compressed_volatility_breakout

    if experiment_id in ("EXP-016", "EXP-017"):
        regime_period = int(parameters["regime_period"])
        ema_fast_period = int(parameters["ema_fast_period"])
        ema_slow_period = int(parameters["ema_slow_period"])
        trend_threshold = float(parameters["trend_threshold"])
        breakout_lookback = int(parameters["breakout_lookback"])
        trend_exit_lookback = int(parameters["trend_exit_lookback"])
        trend_max_hold = int(parameters["trend_max_hold"])
        volatility_period = int(parameters["volatility_period"])
        volatility_multiple = float(parameters["volatility_multiple"])
        if (
            min(regime_period, ema_fast_period, ema_slow_period, breakout_lookback,
                trend_exit_lookback, trend_max_hold, volatility_period) <= 0
            or not 0 < trend_threshold < 1
            or volatility_multiple <= 0
            or ema_fast_period >= ema_slow_period
        ):
            raise ValueError("invalid EXP-016 volatility-breakout parameters")

        def volatility_breakout(history: Sequence[Bar], in_position: bool, bars_held: int) -> SignalDecision | None:
            current = history[-1]
            if in_position:
                reason_prefix = "exp016" if experiment_id == "EXP-016" else "exp017"
                if bars_held >= trend_max_hold:
                    return SignalDecision("SELL", f"{reason_prefix}_time_exit")
                if len(history) >= trend_exit_lookback + 1:
                    prior_lows = [bar.low for bar in history[-trend_exit_lookback - 1:-1]]
                    if current.close < min(prior_lows):
                        return SignalDecision("SELL", f"{reason_prefix}_trend_exit")
                return None
            if len(history) < max(ema_slow_period, regime_period + 1, volatility_period + 2, breakout_lookback + 1):
                return None
            denominator = fsum(
                abs(history[index].close - history[index - 1].close)
                for index in range(len(history) - regime_period, len(history))
            )
            if denominator <= 0:
                return None
            efficiency = abs(history[-1].close - history[-regime_period - 1].close) / denominator
            ema_fast = _simple_ema(history, ema_fast_period)
            ema_slow = _simple_ema(history, ema_slow_period)
            if not (
                efficiency >= trend_threshold and ema_fast is not None and ema_slow is not None
                and ema_fast > ema_slow and current.close > ema_fast
            ):
                return None
            prior_ranges = [
                _true_range_at(history[:-1], index)
                for index in range(len(history[:-1]) - volatility_period, len(history[:-1]))
            ]
            current_range = _true_range_at(history, len(history) - 1)
            if current_range < volatility_multiple * fmean(prior_ranges):
                return None
            prior_highs = [bar.high for bar in history[-breakout_lookback - 1:-1]]
            if current.close > max(prior_highs):
                reason_prefix = "exp016" if experiment_id == "EXP-016" else "exp017"
                return SignalDecision("BUY", f"{reason_prefix}_volatility_breakout")
            return None

        return volatility_breakout

    if experiment_id in ("EXP-013", "EXP-014", "EXP-015"):
        regime_period = int(parameters["regime_period"])
        ema_fast_period = int(parameters["ema_fast_period"])
        ema_slow_period = int(parameters["ema_slow_period"])
        trend_threshold = float(parameters["trend_threshold"])
        breakout_lookback = int(parameters["breakout_lookback"])
        trend_exit_lookback = int(parameters["trend_exit_lookback"])
        trend_max_hold = int(parameters["trend_max_hold"])
        mean_reversion_enabled = experiment_id == "EXP-013"
        if mean_reversion_enabled:
            rsi_period = int(parameters["rsi_period"])
            rsi_entry = float(parameters["rsi_entry"])
            rsi_exit = float(parameters["rsi_exit"])
            mean_max_hold = int(parameters["mean_max_hold"])
        else:
            rsi_period = rsi_entry = rsi_exit = mean_max_hold = 1
        if (
            min(regime_period, ema_fast_period, ema_slow_period, breakout_lookback,
                trend_exit_lookback, trend_max_hold, rsi_period, mean_max_hold) <= 0
            or not 0 < trend_threshold < 1
            or (mean_reversion_enabled and not 0 <= rsi_entry < rsi_exit <= 100)
            or ema_fast_period >= ema_slow_period
        ):
            raise ValueError(f"invalid {experiment_id} adaptive-regime parameters")

        def regime(history: Sequence[Bar]) -> tuple[bool, float | None]:
            if len(history) < max(ema_slow_period, regime_period + 1):
                return False, None
            denominator = fsum(
                abs(history[index].close - history[index - 1].close)
                for index in range(len(history) - regime_period, len(history))
            )
            if denominator <= 0:
                return False, 0.0
            efficiency = abs(history[-1].close - history[-regime_period - 1].close) / denominator
            ema_fast = _simple_ema(history, ema_fast_period)
            ema_slow = _simple_ema(history, ema_slow_period)
            active = (
                efficiency >= trend_threshold
                and ema_fast is not None and ema_slow is not None
                and ema_fast > ema_slow and history[-1].close > ema_fast
            )
            return active, efficiency

        def adaptive_regime(history: Sequence[Bar], in_position: bool, bars_held: int) -> SignalDecision | None:
            current = history[-1]
            trend_active, _efficiency = regime(history)
            if in_position:
                if experiment_id in ("EXP-014", "EXP-015"):
                    reason_prefix = "exp014" if experiment_id == "EXP-014" else "exp015"
                    if bars_held >= trend_max_hold:
                        return SignalDecision("SELL", f"{reason_prefix}_trend_time_exit")
                    if len(history) >= trend_exit_lookback + 1:
                        prior_lows = [bar.low for bar in history[-trend_exit_lookback - 1:-1]]
                        if current.close < min(prior_lows):
                            return SignalDecision("SELL", f"{reason_prefix}_trend_exit")
                    return None
                if trend_active:
                    if bars_held >= trend_max_hold:
                        return SignalDecision("SELL", "exp013_trend_time_exit")
                    if len(history) >= trend_exit_lookback + 1:
                        prior_lows = [bar.low for bar in history[-trend_exit_lookback - 1:-1]]
                        if current.close < min(prior_lows):
                            return SignalDecision("SELL", "exp013_trend_exit")
                elif mean_reversion_enabled:
                    if bars_held >= mean_max_hold:
                        return SignalDecision("SELL", "exp013_mean_reversion_time_exit")
                    value = _simple_rsi(history, rsi_period)
                    if value is not None and value >= rsi_exit:
                        return SignalDecision("SELL", "exp013_mean_reversion_exit")
                return None

            if not trend_active:
                if not mean_reversion_enabled:
                    return None
                value = _simple_rsi(history, rsi_period)
                if value is not None and value <= rsi_entry:
                    return SignalDecision("BUY", "exp013_mean_reversion_entry")
                return None
            if len(history) < breakout_lookback + 1:
                return None
            prior_highs = [bar.high for bar in history[-breakout_lookback - 1:-1]]
            if current.close > max(prior_highs):
                reason_prefix = {
                    "EXP-013": "exp013", "EXP-014": "exp014", "EXP-015": "exp015",
                }[experiment_id]
                reason = f"{reason_prefix}_trend_breakout"
                return SignalDecision("BUY", reason)
            return None

        return adaptive_regime

    raise ValueError(f"unknown experiment strategy: {experiment_id}")

def run_buy_and_hold(bars: Sequence[Bar], *, initial_capital: float, costs: ExecutionCosts,
                     constraints: QuantityConstraints) -> BacktestResult:
    data = _run_inputs(bars, initial_capital, costs, constraints)
    initial, cash, qty = float(initial_capital), float(initial_capital), 0.0
    entry = None
    fills, rejected, trades, curve = [], [], [], []
    for i, bar in enumerate(data):
        if i == 0:
            fill, detail = _buy(cash, float(bar.open), bar.session, None, "benchmark", costs, constraints)
            if fill is None:
                rejected.append(RejectedOrder("BUY", "benchmark", None, bar.session, detail or "rejected"))
            else:
                cash -= fill.quantity * fill.fill_price + fill.commission
                if cash < 0 and cash > -1e-7:
                    cash = 0.0
                qty, entry = fill.quantity, fill
                fills.append(fill)
        if i == len(data) - 1 and qty > 0 and entry is not None:
            fill, detail = _sell(qty, entry, float(bar.close), bar.close_time or bar.session, None, "end_of_test", costs, constraints)
            if fill is None:
                rejected.append(RejectedOrder("SELL", "end_of_test", None, bar.session, detail or "rejected"))
            else:
                cash += qty * fill.fill_price - fill.commission
                trades.append(_trade(entry, fill))
                fills.append(fill)
                qty, entry = 0.0, None
        curve.append(EquityPoint(bar.session, cash, qty, _marked_equity(cash, qty, float(bar.close), costs)))
    return _result(initial, cash, qty, fills, rejected, trades, curve)


def compute_window_metrics(result: BacktestResult, *, start_session: date, end_session: date) -> WindowMetrics:
    if start_session > end_session:
        raise ValueError("window start must not follow end")
    start_dt = datetime.combine(start_session, time.min, tzinfo=timezone.utc)
    end_exclusive = datetime.combine(end_session + timedelta(days=1), time.min, tzinfo=timezone.utc)

    def in_window(timestamp: str) -> bool:
        value = _bar_datetime(timestamp)
        return start_dt <= value < end_exclusive

    points = [p for p in result.equity_curve if in_window(p.session)]
    if not points:
        raise ValueError("window has no equity points")
    prior = [p for p in result.equity_curve if _bar_datetime(p.session) < start_dt]
    start_equity = prior[-1].equity if prior else result.initial_capital
    final_equity = points[-1].equity
    peak, drawdown = start_equity, 0.0
    for point in points:
        peak = max(peak, point.equity)
        if peak > 0:
            drawdown = max(drawdown, (peak - point.equity) / peak)
    trades = [t for t in result.trades if in_window(t.exit.fill_session)]
    wins = [t.net_pnl for t in trades if t.net_pnl > 0]
    losses = [t.net_pnl for t in trades if t.net_pnl < 0]
    fills = [f for f in result.fills if in_window(f.fill_session)]
    return WindowMetrics(
        start_session.isoformat(), end_session.isoformat(), start_equity, final_equity,
        100 * (final_equity / start_equity - 1), 100 * drawdown, len(trades),
        fsum(wins) / abs(fsum(losses)) if losses else None,
        fmean(t.net_pnl for t in trades) if trades else None,
        100 * len(wins) / len(trades) if trades else None,
        100 * sum(p.quantity != 0 for p in points) / len(points),
        fsum(_fill_cost(f) for f in fills) + fsum(trade.financing_cost for trade in trades),
    )


WINDOWS = {
    "development": (date(2018, 1, 1), date(2021, 12, 31)),
    "validation": (date(2022, 1, 1), date(2023, 12, 31)),
    "final_test": (date(2024, 1, 1), date(2025, 12, 31)),
    "full_period": (date(2018, 1, 1), date(2025, 12, 31)),
}
BASE_COSTS = CostModel(10, 2, 3)
STRESS_COSTS = CostModel(20, 4, 6)


def run_exp001(dataset_dir: str | Path, *, initial_capital: float = 10_000.0) -> dict:
    root = Path(dataset_dir)
    data = load_binance_vision_klines(root)
    constraints = load_binance_quantity_constraints(root / "exchange_filters_snapshot.json")
    scenarios = {"base": BASE_COSTS, "stress_double_all_costs": STRESS_COSTS}
    output = {
        "experiment_id": "EXP-001",
        "instrument": "BTCUSDT Spot",
        "timeframe": "1d UTC",
        "period": "2018-01-01 through 2025-12-31",
        "engine_sha256": _sha256_file(Path(__file__)),
        "data": {
            "source": "Binance Vision Spot monthly klines",
            "archive_count": data.archive_count,
            "rows": len(data.bars),
            "milliseconds_rows": data.milliseconds_rows,
            "microseconds_rows": data.microseconds_rows,
            "download_manifest_sha256": data.manifest_sha256,
        },
        "strategy": {
            "rule": "SMA20/SMA100 crossover, long-only",
            "signal": "closed daily bar",
            "execution": "next daily open; terminal close if filters permit",
            "initial_capital_usdt": initial_capital,
            "quantity_constraints": asdict(constraints),
        },
        "cost_scenarios_bps": {name: asdict(model) for name, model in scenarios.items()},
        "windows": {},
    }
    for scenario, costs in scenarios.items():
        strategy = run_backtest(data.bars, initial_capital=initial_capital, costs=costs, constraints=constraints)
        benchmark = run_buy_and_hold(data.bars, initial_capital=initial_capital, costs=costs, constraints=constraints)
        output["windows"][scenario] = {}
        for name, (start, end) in WINDOWS.items():
            output["windows"][scenario][name] = {
                "strategy": asdict(compute_window_metrics(strategy, start_session=start, end_session=end)),
                "benchmark_buy_and_hold": asdict(compute_window_metrics(benchmark, start_session=start, end_session=end)),
            }
        output["windows"][scenario]["diagnostics"] = {
            "strategy_fills": len(strategy.fills),
            "strategy_rejected_orders": [asdict(x) for x in strategy.rejected_orders],
            "strategy_completed_trades": len(strategy.trades),
            "strategy_open_quantity_at_end": strategy.equity_curve[-1].quantity,
            "strategy_total_costs_usdt": strategy.total_costs,
            "strategy_final_equity_usdt": strategy.final_capital,
            "benchmark_fills": len(benchmark.fills),
            "benchmark_rejected_orders": [asdict(x) for x in benchmark.rejected_orders],
            "benchmark_total_costs_usdt": benchmark.total_costs,
            "benchmark_final_equity_usdt": benchmark.final_capital,
        }
    return output



EXP003_WINDOWS = {
    "development": (date(2018, 1, 1), date(2021, 12, 31)),
    "validation": (date(2022, 1, 1), date(2023, 12, 31)),
}
EXP003_CONFIGS = {
    "EXP-002": (
        {"config_id": "D20_10", "entry_lookback": 20, "exit_lookback": 10},
        {"config_id": "D55_20", "entry_lookback": 55, "exit_lookback": 20},
        {"config_id": "D100_40", "entry_lookback": 100, "exit_lookback": 40},
    ),
    "EXP-003": (
        {"config_id": "R2_05", "rsi_period": 2, "entry_threshold": 5, "exit_threshold": 50, "maximum_held_bars": 10},
        {"config_id": "R2_10", "rsi_period": 2, "entry_threshold": 10, "exit_threshold": 50, "maximum_held_bars": 10},
        {"config_id": "R3_10", "rsi_period": 3, "entry_threshold": 10, "exit_threshold": 50, "maximum_held_bars": 10},
    ),
    "EXP-004": (
        {"config_id": "V1_3", "shock_multiple": 1.0, "maximum_held_bars": 3},
        {"config_id": "V1_5", "shock_multiple": 1.5, "maximum_held_bars": 5},
        {"config_id": "V2_10", "shock_multiple": 2.0, "maximum_held_bars": 10},
    ),
}
EXP003_COSTS = {"base": BASE_COSTS, "stress_double_all_costs": STRESS_COSTS}


def _result_diagnostics(result: BacktestResult) -> dict:
    return {
        "fill_count": len(result.fills),
        "rejected_orders": [asdict(item) for item in result.rejected_orders],
        "completed_trades": len(result.trades),
        "open_quantity_at_end": result.equity_curve[-1].quantity,
        "total_costs_usdt": result.total_costs,
        "final_equity_usdt": result.final_capital,
    }


def _cash_accounting_reconciliation(result: BacktestResult) -> dict:
    """Reconcile a flat, cash-only long result without treating modeled costs as leverage."""
    def close_enough(left: float, right: float) -> bool:
        return abs(left - right) <= max(1e-7, 1e-10 * max(abs(left), abs(right), 1.0))

    trade_checks = []
    for trade in result.trades:
        entry, exit_fill = trade.entry, trade.exit
        gross = entry.quantity * (exit_fill.reference_price - entry.reference_price)
        costs = fsum((_fill_cost(entry), _fill_cost(exit_fill), trade.financing_cost))
        trade_checks.append(
            entry.side == "BUY" and exit_fill.side == "SELL"
            and close_enough(gross, trade.gross_pnl)
            and close_enough(costs, trade.total_costs)
            and close_enough(gross - costs, trade.net_pnl)
            and close_enough(entry.quantity, exit_fill.quantity)
        )
    fill_costs = fsum(_fill_cost(fill) for fill in result.fills)
    terminal_flat = result.equity_curve[-1].quantity == 0
    checks = {
        "every_trade_pnl_and_costs_reconcile": all(trade_checks),
        "fills_pair_with_completed_trades": len(result.fills) == 2 * len(result.trades),
        "terminal_position_is_flat": terminal_flat,
        "final_equity_equals_starting_equity_plus_net_trade_pnl": terminal_flat and close_enough(
            result.final_capital,
            result.initial_capital + fsum(trade.net_pnl for trade in result.trades),
        ),
        "total_costs_reconcile": close_enough(result.total_costs, fill_costs + result.financing_costs),
        "cash_never_negative": all(point.cash >= -1e-7 for point in result.equity_curve),
        "equity_never_negative": all(point.equity >= -1e-7 for point in result.equity_curve),
        "long_only": all(point.quantity >= -1e-12 for point in result.equity_curve),
    }
    return {
        "checks": checks,
        "passed": all(checks.values()),
        "recalculated_fill_costs_usdt": fill_costs,
        "trade_count": len(result.trades),
        "fill_count": len(result.fills),
    }


def run_trl003(dataset_dir: str | Path, *, initial_capital: float = 10_000.0) -> dict:
    root = Path(dataset_dir)
    loaded = load_binance_vision_klines(
        root, start_session=date(2018, 1, 1), end_session=date(2023, 12, 31)
    )
    constraints = load_binance_quantity_constraints(root / "exchange_filters_snapshot.json")
    all_bars = loaded.bars
    dev_start, dev_end = EXP003_WINDOWS["development"]
    val_start, val_end = EXP003_WINDOWS["validation"]
    dev_bars = tuple(bar for bar in all_bars if dev_start.isoformat() <= bar.session <= dev_end.isoformat())
    val_bars = tuple(bar for bar in all_bars if val_start.isoformat() <= bar.session <= val_end.isoformat())
    if len(dev_bars) != 1461 or len(val_bars) != 730:
        raise ValueError("TRL-003 windows do not match the frozen daily calendar")

    benchmarks = {}
    for window_name, bars, bounds in (
        ("development", dev_bars, EXP003_WINDOWS["development"]),
        ("validation", val_bars, EXP003_WINDOWS["validation"]),
    ):
        benchmarks[window_name] = {}
        for scenario, costs in EXP003_COSTS.items():
            benchmark = run_buy_and_hold(bars, initial_capital=initial_capital, costs=costs, constraints=constraints)
            metrics = compute_window_metrics(benchmark, start_session=bounds[0], end_session=bounds[1])
            benchmarks[window_name][scenario] = {
                "metrics": asdict(metrics),
                "diagnostics": _result_diagnostics(benchmark),
            }

    experiments = {}
    for experiment_id, configurations in EXP003_CONFIGS.items():
        attempted = []
        for configuration in configurations:
            policy = make_exp_strategy_policy(experiment_id, configuration)
            item = {"config_id": configuration["config_id"], "parameters": configuration.copy(), "development": {}}
            for scenario, costs in EXP003_COSTS.items():
                result = run_backtest(
                    dev_bars, initial_capital=initial_capital, costs=costs, constraints=constraints,
                    signal_policy=policy,
                )
                metrics = compute_window_metrics(result, start_session=dev_start, end_session=dev_end)
                item["development"][scenario] = {
                    "metrics": asdict(metrics),
                    "diagnostics": _result_diagnostics(result),
                }
            attempted.append(item)

        selected = sorted(
            attempted,
            key=lambda item: (
                -item["development"]["base"]["metrics"]["net_return_pct"],
                item["development"]["base"]["metrics"]["max_drawdown_pct"],
                item["config_id"],
            ),
        )[0]
        selected_policy = make_exp_strategy_policy(experiment_id, selected["parameters"])
        validation = {}
        for scenario, costs in EXP003_COSTS.items():
            result = run_backtest(
                val_bars, initial_capital=initial_capital, costs=costs, constraints=constraints,
                signal_policy=selected_policy, signal_history=dev_bars,
            )
            metrics = compute_window_metrics(result, start_session=val_start, end_session=val_end)
            validation[scenario] = {
                "metrics": asdict(metrics),
                "diagnostics": _result_diagnostics(result),
            }

        base_metrics = validation["base"]["metrics"]
        stress_metrics = validation["stress_double_all_costs"]["metrics"]
        base_benchmark = benchmarks["validation"]["base"]["metrics"]
        stress_benchmark = benchmarks["validation"]["stress_double_all_costs"]["metrics"]
        gates = {
            "at_least_30_completed_trades_in_both_cost_scenarios": (
                base_metrics["trade_count"] >= 30 and stress_metrics["trade_count"] >= 30
            ),
            "base_profit_factor_gt_1": base_metrics["profit_factor"] is not None and base_metrics["profit_factor"] > 1,
            "base_net_return_positive": base_metrics["net_return_pct"] > 0,
            "doubled_cost_net_return_positive": stress_metrics["net_return_pct"] > 0,
            "drawdown_below_benchmark_in_both_cost_scenarios": (
                base_metrics["max_drawdown_pct"] < base_benchmark["max_drawdown_pct"]
                and stress_metrics["max_drawdown_pct"] < stress_benchmark["max_drawdown_pct"]
            ),
        }
        if not gates["at_least_30_completed_trades_in_both_cost_scenarios"]:
            classification = "INCONCLUSIVE"
        elif all(gates.values()):
            classification = "CANDIDATA preliminare"
        else:
            classification = "SCARTATA"
        experiments[experiment_id] = {
            "selected_config_id": selected["config_id"],
            "selection_rule": "highest development base-cost net return; tie: lower maximum drawdown, then config_id",
            "attempted_configurations": attempted,
            "validation_selected_configuration": validation,
            "validation_gates": gates,
            "classification": classification,
        }

    return {
        "order": "TRL-003",
        "experiments": experiments,
        "protocol": {
            "instrument": "BTCUSDT Spot",
            "timeframe": "1d UTC",
            "loaded_period": "2018-01-01 through 2023-12-31",
            "windows": {name: [start.isoformat(), end.isoformat()] for name, (start, end) in EXP003_WINDOWS.items()},
            "initial_capital_usdt_per_window": initial_capital,
            "quantity_constraints": asdict(constraints),
            "cost_scenarios_bps": {name: asdict(model) for name, model in EXP003_COSTS.items()},
            "research_parameter_configurations": sum(len(items) for items in EXP003_CONFIGS.values()),
            "development_scenario_evaluations": sum(len(items) for items in EXP003_CONFIGS.values()) * len(EXP003_COSTS),
            "validation_selected_scenario_evaluations": len(EXP003_CONFIGS) * len(EXP003_COSTS),
            "final_test_opened": False,
            "paper_trading_started": False,
        },
        "data": {
            "source": "Binance Vision Spot monthly klines",
            "archive_count_loaded": loaded.archive_count,
            "rows_loaded": len(all_bars),
            "download_manifest_sha256": loaded.manifest_sha256,
        },
        "engine_sha256": _sha256_file(Path(__file__)),
        "benchmarks": benchmarks,
    }


TRL004_WINDOWS = {
    "development_2018_2021": (date(2018, 1, 1), date(2021, 12, 31), 1461),
    "validation_2022_2023": (date(2022, 1, 1), date(2023, 12, 31), 730),
    "extension_2024_2025": (date(2024, 1, 1), date(2025, 12, 31), 731),
}
TRL004_STRATEGIES = {
    "EXP-002": {"config_id": "D20_10", "parameters": {"entry_lookback": 20, "exit_lookback": 10}},
    "EXP-004": {"config_id": "V2_10", "parameters": {"shock_multiple": 2.0, "maximum_held_bars": 10}},
}
TRL004_COSTS = {"base": BASE_COSTS, "stress_double_all_costs": STRESS_COSTS}


def _linear_quantile(sorted_values: Sequence[float], probability: float) -> float | None:
    if not sorted_values:
        return None
    position = (len(sorted_values) - 1) * probability
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = position - lower
    return sorted_values[lower] * (1 - weight) + sorted_values[upper] * weight


def _trade_distribution(result: BacktestResult) -> dict:
    values = sorted(trade.net_pnl for trade in result.trades)
    winners = sorted((value for value in values if value > 0), reverse=True)
    positive_total = fsum(winners)
    return {
        "trade_count": len(values),
        "winner_count": len(winners),
        "loser_count": sum(value < 0 for value in values),
        "zero_pnl_count": sum(value == 0 for value in values),
        "mean_net_pnl_usdt": fsum(values) / len(values) if values else None,
        "median_net_pnl_usdt": _linear_quantile(values, 0.5),
        "p05_net_pnl_usdt": _linear_quantile(values, 0.05),
        "p95_net_pnl_usdt": _linear_quantile(values, 0.95),
        "best_net_trade_usdt": max(values) if values else None,
        "worst_net_trade_usdt": min(values) if values else None,
        "positive_trade_pnl_total_usdt": positive_total if winners else None,
        "top_1_winner_share_pct": 100 * winners[0] / positive_total if positive_total else None,
        "top_3_winner_share_pct": 100 * fsum(winners[:3]) / positive_total if positive_total else None,
    }


def run_trl004(dataset_dir: str | Path, *, initial_capital: float = 10_000.0) -> dict:
    root = Path(dataset_dir)
    loaded = load_binance_vision_klines(
        root, start_session=date(2018, 1, 1), end_session=date(2025, 12, 31), symbol="ETHUSDT"
    )
    snapshot_path = root / "exchange_filters_snapshot.json"
    constraints = load_binance_quantity_constraints(snapshot_path, symbol="ETHUSDT")
    all_bars = loaded.bars
    windows = {}
    for window_id, (start, end, expected_count) in TRL004_WINDOWS.items():
        window_bars = tuple(bar for bar in all_bars if start.isoformat() <= bar.session <= end.isoformat())
        if len(window_bars) != expected_count:
            raise ValueError(f"TRL-004 calendar mismatch for {window_id}")
        history = tuple(bar for bar in all_bars if bar.session < start.isoformat())
        windows[window_id] = {"start": start, "end": end, "bars": window_bars, "history": history}

    benchmarks = {}
    for window_id, window in windows.items():
        benchmarks[window_id] = {}
        for scenario, costs in TRL004_COSTS.items():
            result = run_buy_and_hold(
                window["bars"], initial_capital=initial_capital, costs=costs, constraints=constraints
            )
            metrics = compute_window_metrics(
                result, start_session=window["start"], end_session=window["end"]
            )
            benchmarks[window_id][scenario] = {
                "metrics": asdict(metrics),
                "diagnostics": _result_diagnostics(result),
            }

    experiments = {}
    for experiment_id, frozen in TRL004_STRATEGIES.items():
        policy = make_exp_strategy_policy(experiment_id, frozen["parameters"])
        experiment = {"config_id": frozen["config_id"], "windows": {}}
        for window_id, window in windows.items():
            cost_results = {}
            for scenario, costs in TRL004_COSTS.items():
                result = run_backtest(
                    window["bars"], initial_capital=initial_capital, costs=costs,
                    constraints=constraints, signal_policy=policy, signal_history=window["history"],
                )
                metrics = compute_window_metrics(
                    result, start_session=window["start"], end_session=window["end"]
                )
                benchmark_metrics = benchmarks[window_id][scenario]["metrics"]
                cost_results[scenario] = {
                    "metrics": asdict(metrics),
                    "return_difference_vs_buy_and_hold_pp": metrics.net_return_pct - benchmark_metrics["net_return_pct"],
                    "benchmark_metrics": benchmark_metrics,
                    "diagnostics": _result_diagnostics(result),
                    "trade_distribution": _trade_distribution(result),
                    "trade_records": [asdict(trade) for trade in result.trades],
                }
            base = cost_results["base"]["metrics"]
            stress = cost_results["stress_double_all_costs"]["metrics"]
            base_benchmark = benchmarks[window_id]["base"]["metrics"]
            stress_benchmark = benchmarks[window_id]["stress_double_all_costs"]["metrics"]
            gates = {
                "at_least_30_completed_trades_in_both_cost_scenarios": (
                    base["trade_count"] >= 30 and stress["trade_count"] >= 30
                ),
                "positive_net_return_in_both_cost_scenarios": (
                    base["net_return_pct"] > 0 and stress["net_return_pct"] > 0
                ),
                "profit_factor_gt_1_in_both_cost_scenarios": (
                    base["profit_factor"] is not None and base["profit_factor"] > 1
                    and stress["profit_factor"] is not None and stress["profit_factor"] > 1
                ),
                "drawdown_below_benchmark_in_both_cost_scenarios": (
                    base["max_drawdown_pct"] < base_benchmark["max_drawdown_pct"]
                    and stress["max_drawdown_pct"] < stress_benchmark["max_drawdown_pct"]
                ),
            }
            if not gates["at_least_30_completed_trades_in_both_cost_scenarios"]:
                classification = "INCONCLUSIVE"
            elif all(gates.values()):
                classification = "PRELIMINARY_HISTORICALLY_FAVORABLE"
            else:
                classification = "DOES_NOT_PASS_ECONOMIC_CHECK"
            experiment["windows"][window_id] = {
                "base_and_stress": cost_results,
                "interpretation_gates": gates,
                "classification": classification,
            }
        experiments[experiment_id] = experiment

    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8-sig"))
    return {
        "order": "TRL-004",
        "instrument": "ETHUSDT Spot",
        "timeframe": "1d UTC",
        "experiments": experiments,
        "protocol": {
            "loaded_period": "2018-01-01 through 2025-12-31",
            "windows": {
                name: {"start": start.isoformat(), "end": end.isoformat(), "rows": count}
                for name, (start, end, count) in TRL004_WINDOWS.items()
            },
            "initial_capital_usdt_per_window": initial_capital,
            "quantity_constraints": asdict(constraints),
            "cost_scenarios_bps": {name: asdict(model) for name, model in TRL004_COSTS.items()},
            "strategies_and_configs": {name: {"config_id": item["config_id"], "parameters": item["parameters"]}
                                       for name, item in TRL004_STRATEGIES.items()},
            "strategy_window_scenario_runs": len(TRL004_STRATEGIES) * len(TRL004_WINDOWS) * len(TRL004_COSTS),
            "benchmark_window_scenario_runs": len(TRL004_WINDOWS) * len(TRL004_COSTS),
            "aggregate_return": None,
            "aggregate_note": "Not calculated: each window starts with separately reset capital, so returns are reported per window.",
            "paper_trading_started": False,
        },
        "data": {
            "source": "Binance Vision Spot monthly klines",
            "symbol": "ETHUSDT",
            "archive_count_loaded": loaded.archive_count,
            "rows_loaded": len(all_bars),
            "milliseconds_rows": loaded.milliseconds_rows,
            "microseconds_rows": loaded.microseconds_rows,
            "download_manifest_sha256": loaded.manifest_sha256,
            "exchange_info_snapshot_sha256": _sha256_file(snapshot_path),
            "exchange_info_retrieved_utc": snapshot.get("retrieved_utc"),
        },
        "engine_sha256": _sha256_file(Path(__file__)),
        "benchmarks": benchmarks,
    }

TRL005_WINDOWS = {
    "development": (date(2018, 1, 1), date(2021, 12, 31), 8766),
    "validation": (date(2022, 1, 1), date(2023, 12, 31), 4380),
}
TRL005_STRATEGIES = {
    "EXP-005": {
        "title": "Volatility-compression breakout continuation",
        "configs": (
            {"config_id": "C12", "parameters": {"breakout_lookback": 12}},
            {"config_id": "C24", "parameters": {"breakout_lookback": 24}},
        ),
    },
    "EXP-006": {
        "title": "High-volume negative-shock reversal",
        "configs": (
            {"config_id": "S20", "parameters": {"shock_multiple": 2.0}},
            {"config_id": "S25", "parameters": {"shock_multiple": 2.5}},
        ),
    },
}
TRL005_COSTS = {"base": BASE_COSTS, "stress_double_all_costs": STRESS_COSTS}

TRL008F_WINDOWS = {
    "development": (date(2018, 1, 1), date(2020, 12, 31)),
    "validation": (date(2021, 1, 1), date(2022, 12, 31)),
}
TRL008F_CONFIGS = {
    "EXP-007": (
        {"config_id": "C24", "parameters": {"entry_lookback": 24, "exit_lookback": 12, "maximum_held_bars": 168}},
        {"config_id": "C48", "parameters": {"entry_lookback": 48, "exit_lookback": 24, "maximum_held_bars": 168}},
    ),
    "EXP-008": (
        {"config_id": "R2_10", "parameters": {"rsi_period": 2, "entry_threshold": 10, "exit_threshold": 50, "maximum_held_bars": 24}},
        {"config_id": "R3_10", "parameters": {"rsi_period": 3, "entry_threshold": 10, "exit_threshold": 50, "maximum_held_bars": 24}},
    ),
    "EXP-009": (
        {"config_id": "C12", "parameters": {"breakout_lookback": 12, "short_range_bars": 6, "reference_bars": 24, "compression_ratio": 0.65, "exit_lookback": 6, "maximum_held_bars": 24}},
        {"config_id": "C24", "parameters": {"breakout_lookback": 24, "short_range_bars": 6, "reference_bars": 24, "compression_ratio": 0.65, "exit_lookback": 6, "maximum_held_bars": 24}},
    ),
}
TRL008F_COSTS = {
    "base": ForexCostModel(1.0, 0.3, 3.50),
    "stress_double_all_costs": ForexCostModel(2.0, 0.6, 7.00),
}
TRL008F_CONSTRAINTS = QuantityConstraints(min_quantity=1000, step_size=1000)
TRL009_COSTS = TRL008F_COSTS
TRL009_CONFIGS = {
    "EXP-010": (
        {"config_id": "A", "parameters": {"management": "A"}},
        {"config_id": "B", "parameters": {"management": "B"}},
    ),
    "EXP-011": (
        {"config_id": "LONDON", "parameters": {"session": "LONDON"}},
        {"config_id": "NEW_YORK", "parameters": {"session": "NEW_YORK"}},
    ),
    "EXP-012": (
        {"config_id": "SHOCK_2", "parameters": {"shock_multiple": 2.0}},
        {"config_id": "SHOCK_3", "parameters": {"shock_multiple": 3.0}},
    ),
}
TRL009_CONSTRAINTS = QuantityConstraints(min_quantity=1000, step_size=1000)
TRL009_RISK_FRACTION = 0.005
TRL009_MAX_NOTIONAL_FRACTION = 0.5
TRL009_FINANCING_RATES = {"base": 0.05, "stress_double_all_costs": 0.10}


def _trade_duration_summary(result: BacktestResult) -> dict:
    hours = []
    bars = []
    for trade in result.trades:
        start = _bar_datetime(trade.entry.fill_session)
        end = _bar_datetime(trade.exit.fill_session)
        duration_hours = max(0.0, (end - start).total_seconds() / 3600)
        hours.append(duration_hours)
        bars.append(int(round(duration_hours / 4)))
    if not bars:
        return {
            "trade_count": 0, "min_bars": None, "median_bars": None, "mean_bars": None, "max_bars": None,
            "min_hours": None, "median_hours": None, "mean_hours": None, "max_hours": None,
        }
    sorted_bars, sorted_hours = sorted(bars), sorted(hours)
    return {
        "trade_count": len(bars),
        "min_bars": min(bars),
        "median_bars": _linear_quantile(sorted_bars, 0.5),
        "mean_bars": fsum(bars) / len(bars),
        "max_bars": max(bars),
        "min_hours": min(hours),
        "median_hours": _linear_quantile(sorted_hours, 0.5),
        "mean_hours": fsum(hours) / len(hours),
        "max_hours": max(hours),
    }


def _trl005_run_record(result: BacktestResult, metrics: WindowMetrics) -> dict:
    return {
        "metrics": asdict(metrics),
        "diagnostics": _result_diagnostics(result),
        "trade_distribution": _trade_distribution(result),
        "trade_duration": _trade_duration_summary(result),
        "trade_records": [asdict(trade) for trade in result.trades],
    }


def _trl005_cash_reference(initial_capital: float) -> dict:
    return {
        "initial_capital_usdt": initial_capital,
        "final_equity_usdt": initial_capital,
        "net_return_pct": 0.0,
        "max_drawdown_pct": 0.0,
        "total_costs_usdt": 0.0,
        "trade_count": 0,
    }


def _trl005_development_gates(base_metrics: dict, stress_metrics: dict, benchmark_base: dict) -> dict:
    gates = {
        "at_least_30_completed_trades_in_both_cost_scenarios": (
            base_metrics["trade_count"] >= 30 and stress_metrics["trade_count"] >= 30
        ),
        "positive_net_return_in_both_cost_scenarios": (
            base_metrics["net_return_pct"] > 0 and stress_metrics["net_return_pct"] > 0
        ),
        "base_profit_factor_gt_1": (
            base_metrics["profit_factor"] is not None and base_metrics["profit_factor"] > 1
        ),
        "base_drawdown_below_base_buy_and_hold": (
            base_metrics["max_drawdown_pct"] < benchmark_base["max_drawdown_pct"]
        ),
    }
    gates["eligible_for_validation"] = all(gates.values())
    return gates


def _trl005_choose_development_config(configurations: dict, benchmark_base: dict) -> tuple[str | None, dict]:
    eligible = []
    gate_results = {}
    for config_id, configuration in configurations.items():
        base = configuration["cost_scenarios"]["base"]["metrics"]
        stress = configuration["cost_scenarios"]["stress_double_all_costs"]["metrics"]
        gates = _trl005_development_gates(base, stress, benchmark_base)
        gate_results[config_id] = gates
        if gates["eligible_for_validation"]:
            eligible.append(config_id)
    if not eligible:
        return None, {"eligible_config_ids": [], "selected_config_id": None, "reason": "no configuration passed all predeclared development gates", "gates_by_config": gate_results}
    selected = sorted(
        eligible,
        key=lambda config_id: (
            -configurations[config_id]["cost_scenarios"]["stress_double_all_costs"]["metrics"]["net_return_pct"],
            configurations[config_id]["cost_scenarios"]["stress_double_all_costs"]["metrics"]["max_drawdown_pct"],
            config_id,
        ),
    )[0]
    return selected, {
        "eligible_config_ids": eligible,
        "selected_config_id": selected,
        "reason": "highest stress-cost net return; ties resolved by lower stress drawdown, then config ID",
        "gates_by_config": gate_results,
    }


def run_trl005_development(dataset_dir: str | Path, *, initial_capital: float = 10_000.0) -> dict:
    root = Path(dataset_dir)
    start, end, expected_rows = TRL005_WINDOWS["development"]
    loaded = load_binance_vision_klines(
        root, start_session=start, end_session=end, symbol="BTCUSDT", interval="4h"
    )
    if len(loaded.bars) != expected_rows:
        raise ValueError("TRL-005 development calendar count mismatch")
    constraints_path = root.parent / "1d" / "exchange_filters_snapshot.json"
    constraints = load_binance_quantity_constraints(constraints_path, symbol="BTCUSDT")
    benchmarks = {}
    for scenario, costs in TRL005_COSTS.items():
        result = run_buy_and_hold(loaded.bars, initial_capital=initial_capital, costs=costs, constraints=constraints)
        metrics = compute_window_metrics(result, start_session=start, end_session=end)
        benchmarks[scenario] = {"metrics": asdict(metrics), "diagnostics": _result_diagnostics(result)}

    experiments = {}
    selected_for_validation = []
    for experiment_id, spec in TRL005_STRATEGIES.items():
        configurations = {}
        for frozen in spec["configs"]:
            config_id = frozen["config_id"]
            policy = make_exp_strategy_policy(experiment_id, frozen["parameters"])
            cost_scenarios = {}
            for scenario, costs in TRL005_COSTS.items():
                result = run_backtest(
                    loaded.bars, initial_capital=initial_capital, costs=costs,
                    constraints=constraints, signal_policy=policy,
                )
                metrics = compute_window_metrics(result, start_session=start, end_session=end)
                cost_scenarios[scenario] = _trl005_run_record(result, metrics)
            configurations[config_id] = {
                "parameters": frozen["parameters"],
                "cost_scenarios": cost_scenarios,
            }
        selected, decision = _trl005_choose_development_config(
            configurations, benchmarks["base"]["metrics"]
        )
        if selected is not None:
            selected_for_validation.append({"experiment_id": experiment_id, "config_id": selected})
        experiments[experiment_id] = {
            "title": spec["title"],
            "configurations": configurations,
            "development_selection": decision,
        }

    return {
        "order": "TRL-005",
        "phase": "development",
        "market": "BTCUSDT Spot",
        "interval": "4h UTC",
        "data": {
            "source": "Binance Vision Spot monthly klines",
            "symbol": "BTCUSDT",
            "interval": "4h",
            "period": "2018-01-01 through 2021-12-31",
            "archive_count_loaded": loaded.archive_count,
            "rows_loaded": len(loaded.bars),
            "milliseconds_rows": loaded.milliseconds_rows,
            "microseconds_rows": loaded.microseconds_rows,
            "download_manifest_sha256": loaded.manifest_sha256,
        },
        "initial_capital_usdt": initial_capital,
        "quantity_constraints": asdict(constraints),
        "cost_scenarios_bps": {name: asdict(model) for name, model in TRL005_COSTS.items()},
        "configuration_count_tested": sum(len(item["configs"]) for item in TRL005_STRATEGIES.values()),
        "strategy_runs": 8,
        "benchmark_runs": 2,
        "benchmarks": benchmarks,
        "cash_reference": _trl005_cash_reference(initial_capital),
        "experiments": experiments,
        "selected_for_validation": selected_for_validation,
        "validation_opened": False,
        "final_test_opened": False,
        "paper_trading_started": False,
        "engine_sha256": _sha256_file(Path(__file__)),
    }


def _trl005_recompute_selected(development: dict) -> list[dict]:
    if development.get("order") != "TRL-005" or development.get("phase") != "development":
        raise ValueError("validation requires a TRL-005 development result")
    benchmark_base = development["benchmarks"]["base"]["metrics"]
    selected = []
    for experiment_id, experiment in development["experiments"].items():
        choice, decision = _trl005_choose_development_config(
            experiment["configurations"], benchmark_base
        )
        if decision != experiment["development_selection"]:
            raise ValueError(f"development selection record does not reconcile for {experiment_id}")
        if choice is not None:
            selected.append({"experiment_id": experiment_id, "config_id": choice})
    if selected != development.get("selected_for_validation"):
        raise ValueError("development selected-config list does not reconcile")
    return selected


def _trl005_validation_gates(base_metrics: dict, stress_metrics: dict, benchmark_base: dict, benchmark_stress: dict) -> dict:
    gates = {
        "at_least_30_completed_trades_in_both_cost_scenarios": (
            base_metrics["trade_count"] >= 30 and stress_metrics["trade_count"] >= 30
        ),
        "positive_net_return_in_both_cost_scenarios": (
            base_metrics["net_return_pct"] > 0 and stress_metrics["net_return_pct"] > 0
        ),
        "profit_factor_gt_1_in_both_cost_scenarios": (
            base_metrics["profit_factor"] is not None and base_metrics["profit_factor"] > 1
            and stress_metrics["profit_factor"] is not None and stress_metrics["profit_factor"] > 1
        ),
        "drawdown_below_buy_and_hold_in_both_cost_scenarios": (
            base_metrics["max_drawdown_pct"] < benchmark_base["max_drawdown_pct"]
            and stress_metrics["max_drawdown_pct"] < benchmark_stress["max_drawdown_pct"]
        ),
    }
    if not gates["at_least_30_completed_trades_in_both_cost_scenarios"]:
        classification = "INCONCLUSIVE"
    elif all(gates.values()):
        classification = "PRELIMINARY_HISTORICALLY_FAVORABLE"
    else:
        classification = "SCARTATA"
    return {"gates": gates, "classification": classification}


def run_trl005_validation(
    dataset_dir: str | Path, development_result_path: str | Path, *, initial_capital: float = 10_000.0
) -> dict:
    development_path = Path(development_result_path)
    development = json.loads(development_path.read_text(encoding="utf-8"))
    selected = _trl005_recompute_selected(development)
    output = {
        "order": "TRL-005",
        "phase": "validation",
        "market": "BTCUSDT Spot",
        "interval": "4h UTC",
        "development_result_sha256": _sha256_file(development_path),
        "selected_for_validation": selected,
        "validation_opened": bool(selected),
        "final_test_opened": False,
        "paper_trading_started": False,
        "cash_reference": _trl005_cash_reference(initial_capital),
        "engine_sha256": _sha256_file(Path(__file__)),
    }
    if not selected:
        output.update({"data": None, "benchmarks": {}, "experiments": {}, "benchmark_runs": 0, "strategy_runs": 0})
        return output

    root = Path(dataset_dir)
    start, end, expected_rows = TRL005_WINDOWS["validation"]
    loaded = load_binance_vision_klines(
        root, start_session=date(2018, 1, 1), end_session=end, symbol="BTCUSDT", interval="4h"
    )
    all_bars = loaded.bars
    history = tuple(bar for bar in all_bars if bar.session[:10] < start.isoformat())
    validation_bars = tuple(bar for bar in all_bars if start.isoformat() <= bar.session[:10] <= end.isoformat())
    if len(history) != TRL005_WINDOWS["development"][2] or len(validation_bars) != expected_rows:
        raise ValueError("TRL-005 validation/warm-up calendar count mismatch")
    constraints_path = root.parent / "1d" / "exchange_filters_snapshot.json"
    constraints = load_binance_quantity_constraints(constraints_path, symbol="BTCUSDT")

    benchmarks = {}
    for scenario, costs in TRL005_COSTS.items():
        result = run_buy_and_hold(validation_bars, initial_capital=initial_capital, costs=costs, constraints=constraints)
        metrics = compute_window_metrics(result, start_session=start, end_session=end)
        benchmarks[scenario] = {"metrics": asdict(metrics), "diagnostics": _result_diagnostics(result)}

    experiments = {}
    for item in selected:
        experiment_id, config_id = item["experiment_id"], item["config_id"]
        frozen = next(c for c in TRL005_STRATEGIES[experiment_id]["configs"] if c["config_id"] == config_id)
        policy = make_exp_strategy_policy(experiment_id, frozen["parameters"])
        cost_scenarios = {}
        for scenario, costs in TRL005_COSTS.items():
            result = run_backtest(
                validation_bars, initial_capital=initial_capital, costs=costs,
                constraints=constraints, signal_policy=policy, signal_history=history,
            )
            metrics = compute_window_metrics(result, start_session=start, end_session=end)
            cost_scenarios[scenario] = _trl005_run_record(result, metrics)
        decision = _trl005_validation_gates(
            cost_scenarios["base"]["metrics"],
            cost_scenarios["stress_double_all_costs"]["metrics"],
            benchmarks["base"]["metrics"],
            benchmarks["stress_double_all_costs"]["metrics"],
        )
        for scenario, record in cost_scenarios.items():
            record["return_difference_vs_buy_and_hold_pp"] = (
                record["metrics"]["net_return_pct"] - benchmarks[scenario]["metrics"]["net_return_pct"]
            )
            record["return_difference_vs_cash_pp"] = record["metrics"]["net_return_pct"]
        experiments[experiment_id] = {
            "config_id": config_id,
            "parameters": frozen["parameters"],
            "cost_scenarios": cost_scenarios,
            "validation_decision": decision,
        }

    output.update({
        "data": {
            "source": "Binance Vision Spot monthly klines",
            "symbol": "BTCUSDT",
            "interval": "4h",
            "loaded_period_for_causal_warmup": "2018-01-01 through 2023-12-31",
            "archive_count_loaded": loaded.archive_count,
            "rows_loaded": len(all_bars),
            "development_warmup_rows": len(history),
            "validation_rows": len(validation_bars),
            "milliseconds_rows": loaded.milliseconds_rows,
            "microseconds_rows": loaded.microseconds_rows,
            "download_manifest_sha256": loaded.manifest_sha256,
        },
        "initial_capital_usdt": initial_capital,
        "quantity_constraints": asdict(constraints),
        "cost_scenarios_bps": {name: asdict(model) for name, model in TRL005_COSTS.items()},
        "benchmarks": benchmarks,
        "benchmark_runs": 2,
        "strategy_runs": 2 * len(selected),
        "experiments": experiments,
    })
    return output


def run_trl005(
    dataset_dir: str | Path, *, phase: str = "development", development_result_path: str | Path | None = None,
    initial_capital: float = 10_000.0,
) -> dict:
    if phase == "development":
        return run_trl005_development(dataset_dir, initial_capital=initial_capital)
    if phase == "validation":
        if development_result_path is None:
            raise ValueError("validation phase requires --development-results")
        return run_trl005_validation(
            dataset_dir, development_result_path, initial_capital=initial_capital
        )
    raise ValueError("TRL-005 phase must be development or validation")


def _trl008f_is_tradable(timestamp: datetime) -> bool:
    local = timestamp.astimezone(ZoneInfo("America/New_York"))
    minute_of_day = local.hour * 60 + local.minute
    if local.weekday() == 6:
        return minute_of_day >= 17 * 60
    if local.weekday() in (0, 1, 2, 3):
        return True
    if local.weekday() == 4:
        return minute_of_day < 17 * 60
    return False


def _trl008f_load_market_bars(
    dataset_dir: str | Path, *, years: Sequence[int] = tuple(range(2018, 2023))
) -> tuple[tuple[Bar, ...], dict]:
    root = Path(dataset_dir)
    all_bars: list[Bar] = []
    annual = {}
    for year in years:
        if year < 2018 or year > 2022:
            raise ValueError("HistData campaign access is limited to 2018-2022")
        fmt = "ASCII" if year == 2020 else "MT"
        archive_path = root / f"HISTDATA_COM_{fmt}_EURUSD_M1{year}.zip"
        m1_bars = load_histdata_m1_year_from_zip(archive_path, year=year)
        h1_bars = aggregate_histdata_m1(m1_bars, hours=1)
        m1_counts_by_hour: dict[datetime, int] = {}
        for minute_bar in m1_bars:
            hour = minute_bar.timestamp_utc.replace(minute=0)
            m1_counts_by_hour[hour] = m1_counts_by_hour.get(hour, 0) + 1
        year_bars = tuple(
            Bar(
                _format_utc_timestamp(bar.timestamp_utc),
                float(bar.open), float(bar.high), float(bar.low), float(bar.close),
                close_time=_format_utc_timestamp(bar.timestamp_utc + timedelta(hours=1)),
            )
            for bar in h1_bars
        )
        tradable = tuple(
            bar for bar in year_bars if _trl008f_is_tradable(_bar_datetime(bar.session))
        )
        eligible_m1_counts = [
            m1_counts_by_hour[_bar_datetime(bar.session)] for bar in tradable
        ]
        annual[str(year)] = {
            "archive": archive_path.name,
            "archive_bytes": archive_path.stat().st_size,
            "archive_sha256": _sha256_file(archive_path),
            "m1_unique_rows": len(m1_bars),
            "boundary_verified_utc_h1_bars": len(year_bars),
            "h1_bars_outside_weekly_session": len(year_bars) - len(tradable),
            "eligible_h1_bars": len(tradable),
            "eligible_h1_bars_with_60_unique_m1_rows": sum(count == 60 for count in eligible_m1_counts),
            "eligible_h1_bars_with_interior_m1_gaps": sum(count < 60 for count in eligible_m1_counts),
            "minimum_unique_m1_rows_in_eligible_h1": min(eligible_m1_counts, default=0),
            "first_m1_utc": _format_utc_timestamp(m1_bars[0].timestamp_utc),
            "last_m1_utc": _format_utc_timestamp(m1_bars[-1].timestamp_utc),
        }
        all_bars.extend(tradable)
    return _validate_bars(all_bars), annual


def _trl008f_trade_duration(result: BacktestResult, bars: Sequence[Bar]) -> dict:
    durations = []
    held_h1 = []
    timestamps = [_bar_datetime(bar.session) for bar in bars]
    for trade in result.trades:
        start = _bar_datetime(trade.entry.fill_session)
        end = _bar_datetime(trade.exit.fill_session)
        durations.append(max(0.0, (end - start).total_seconds() / 3600))
        held_h1.append(sum(start <= timestamp < end for timestamp in timestamps))
    if not durations:
        return {
            "trade_count": 0, "min_wall_clock_hours": None, "median_wall_clock_hours": None,
            "mean_wall_clock_hours": None, "max_wall_clock_hours": None,
            "min_observed_h1_bars": None, "median_observed_h1_bars": None,
            "mean_observed_h1_bars": None, "max_observed_h1_bars": None,
        }
    ordered_hours, ordered_bars = sorted(durations), sorted(held_h1)
    return {
        "trade_count": len(durations),
        "min_wall_clock_hours": min(durations),
        "median_wall_clock_hours": _linear_quantile(ordered_hours, 0.5),
        "mean_wall_clock_hours": fsum(durations) / len(durations),
        "max_wall_clock_hours": max(durations),
        "min_observed_h1_bars": min(held_h1),
        "median_observed_h1_bars": _linear_quantile(ordered_bars, 0.5),
        "mean_observed_h1_bars": fsum(held_h1) / len(held_h1),
        "max_observed_h1_bars": max(held_h1),
    }


def _trl008f_run_record(
    result: BacktestResult, *, start: date, end: date, bars: Sequence[Bar]
) -> dict:
    metrics = asdict(compute_window_metrics(result, start_session=start, end_session=end))
    metrics["net_pnl_usd"] = metrics["final_equity"] - metrics["starting_equity"]
    metrics["gross_realized_pnl_usd"] = fsum(
        trade.gross_pnl for trade in result.trades
        if start.isoformat() <= trade.exit.fill_session[:10] <= end.isoformat()
    )
    metrics["net_realized_pnl_usd"] = fsum(
        trade.net_pnl for trade in result.trades
        if start.isoformat() <= trade.exit.fill_session[:10] <= end.isoformat()
    )
    metrics["expectancy_usd"] = metrics.pop("expectancy_usdt")
    metrics["total_costs_usd"] = metrics.pop("total_costs_usdt")
    distribution = _trade_distribution(result)
    distribution = {
        key.replace("_usdt", "_usd"): value for key, value in distribution.items()
    }
    return {
        "metrics": metrics,
        "diagnostics": {
            "fill_count": len(result.fills),
            "rejected_orders": [asdict(item) for item in result.rejected_orders],
            "completed_trades": len(result.trades),
            "data_gap_liquidations": sum(
                trade.exit.reason == "data_gap_liquidation" for trade in result.trades
            ),
            "open_quantity_at_end_eur": result.equity_curve[-1].quantity,
            "total_costs_usd": result.total_costs,
            "final_equity_usd": result.final_capital,
            "accounting_reconciliation": _trl009_accounting_reconciliation(result, bars),
        },
        "trade_distribution": distribution,
        "trade_duration": _trl008f_trade_duration(result, bars),
        "trade_records": [asdict(trade) for trade in result.trades],
    }


def _trl008f_add_benchmark_differences(record: dict, buy_hold: dict) -> None:
    record["return_difference_vs_buy_and_hold_pp"] = (
        record["metrics"]["net_return_pct"] - buy_hold["metrics"]["net_return_pct"]
    )
    record["return_difference_vs_cash_pp"] = record["metrics"]["net_return_pct"]


def _trl008f_development_gates(base: dict, stress: dict, benchmark_base: dict) -> dict:
    gates = {
        "at_least_30_completed_trades_in_both_cost_scenarios": (
            base["trade_count"] >= 30 and stress["trade_count"] >= 30
        ),
        "positive_net_return_in_both_cost_scenarios": (
            base["net_return_pct"] > 0 and stress["net_return_pct"] > 0
        ),
        "profit_factor_gt_1_in_both_cost_scenarios": (
            base["profit_factor"] is not None and base["profit_factor"] > 1
            and stress["profit_factor"] is not None and stress["profit_factor"] > 1
        ),
        "base_drawdown_below_base_buy_and_hold": (
            base["max_drawdown_pct"] < benchmark_base["metrics"]["max_drawdown_pct"]
        ),
    }
    gates["eligible_for_validation"] = all(gates.values())
    return gates


def _trl008f_choose_development_config(configurations: dict, benchmark_base: dict) -> tuple[str | None, dict]:
    eligible = []
    gates_by_config = {}
    for config_id, config in configurations.items():
        base = config["cost_scenarios"]["base"]["metrics"]
        stress = config["cost_scenarios"]["stress_double_all_costs"]["metrics"]
        gates = _trl008f_development_gates(base, stress, benchmark_base)
        gates_by_config[config_id] = gates
        if gates["eligible_for_validation"]:
            eligible.append(config_id)
    if not eligible:
        return None, {
            "eligible_config_ids": [], "selected_config_id": None,
            "reason": "no configuration passed all predeclared development gates",
            "gates_by_config": gates_by_config,
        }
    selected = sorted(
        eligible,
        key=lambda config_id: (
            -configurations[config_id]["cost_scenarios"]["stress_double_all_costs"]["metrics"]["net_return_pct"],
            configurations[config_id]["cost_scenarios"]["stress_double_all_costs"]["metrics"]["max_drawdown_pct"],
            config_id,
        ),
    )[0]
    return selected, {
        "eligible_config_ids": sorted(eligible),
        "selected_config_id": selected,
        "reason": "highest stress-cost net return; ties resolved by lower stress drawdown, then config ID",
        "gates_by_config": gates_by_config,
    }


def _trl008f_validation_gates(base: dict, stress: dict, benchmark_base: dict, benchmark_stress: dict) -> dict:
    gates = {
        "at_least_30_completed_trades_in_both_cost_scenarios": (
            base["trade_count"] >= 30 and stress["trade_count"] >= 30
        ),
        "positive_net_return_in_both_cost_scenarios": (
            base["net_return_pct"] > 0 and stress["net_return_pct"] > 0
        ),
        "profit_factor_gt_1_in_both_cost_scenarios": (
            base["profit_factor"] is not None and base["profit_factor"] > 1
            and stress["profit_factor"] is not None and stress["profit_factor"] > 1
        ),
        "drawdown_below_buy_and_hold_in_both_cost_scenarios": (
            base["max_drawdown_pct"] < benchmark_base["metrics"]["max_drawdown_pct"]
            and stress["max_drawdown_pct"] < benchmark_stress["metrics"]["max_drawdown_pct"]
        ),
    }
    if not gates["at_least_30_completed_trades_in_both_cost_scenarios"]:
        classification = "INCONCLUSIVE"
    elif all(gates.values()):
        classification = "CANDIDATA_PRELIMINARE"
    else:
        classification = "SCARTATA"
    return {"gates": gates, "classification": classification}


def _trl009_direction_metrics(result: BacktestResult) -> dict:
    output = {}
    for direction, entry_side in (("long", "BUY"), ("short", "SELL")):
        trades = [trade for trade in result.trades if trade.entry.side == entry_side]
        output[direction] = {
            "trade_count": len(trades),
            "gross_pnl_usd": fsum(trade.gross_pnl for trade in trades),
            "net_pnl_usd": fsum(trade.net_pnl for trade in trades),
            "win_rate_pct": 100 * sum(trade.net_pnl > 0 for trade in trades) / len(trades) if trades else None,
            "profit_factor": (
                fsum(trade.net_pnl for trade in trades if trade.net_pnl > 0)
                / abs(fsum(trade.net_pnl for trade in trades if trade.net_pnl < 0))
                if any(trade.net_pnl < 0 for trade in trades) else None
            ),
            "financing_cost_usd": fsum(trade.financing_cost for trade in trades),
        }
    return output


def _trl009_accounting_reconciliation(result: BacktestResult, bars: Sequence[Bar] = ()) -> dict:
    def close_enough(left: float, right: float) -> bool:
        return abs(left - right) <= max(1e-7, 1e-10 * max(abs(left), abs(right), 1.0))

    trade_checks = []
    for trade in result.trades:
        entry, exit_fill = trade.entry, trade.exit
        if entry.side == "BUY" and exit_fill.side == "SELL":
            gross = entry.quantity * (exit_fill.reference_price - entry.reference_price)
        elif entry.side == "SELL" and exit_fill.side == "BUY":
            gross = entry.quantity * (entry.reference_price - exit_fill.reference_price)
        else:
            gross = float("nan")
        costs = (
            abs(entry.fill_price - entry.reference_price) * entry.quantity + entry.commission
            + abs(exit_fill.fill_price - exit_fill.reference_price) * exit_fill.quantity + exit_fill.commission
            + trade.financing_cost
        )
        trade_checks.append(
            isfinite(gross) and close_enough(gross, trade.gross_pnl)
            and close_enough(costs, trade.total_costs)
            and close_enough(gross - costs, trade.net_pnl)
            and close_enough(entry.quantity, exit_fill.quantity)
        )
    fill_costs = fsum(
        abs(fill.fill_price - fill.reference_price) * fill.quantity + fill.commission
        for fill in result.fills
    )
    financing = fsum(trade.financing_cost for trade in result.trades)
    terminal_flat = result.equity_curve[-1].quantity == 0
    closes = {bar.session: bar.close for bar in bars}
    observed_leverage = [
        abs(point.quantity) * closes[point.session] / point.equity
        for point in result.equity_curve
        if point.session in closes and point.equity > 0
    ]
    has_short_exposure = any(point.quantity < 0 for point in result.equity_curve)
    checks = {
        "every_trade_pnl_and_costs_reconcile": all(trade_checks),
        "fills_pair_with_completed_trades": len(result.fills) == 2 * len(result.trades),
        "terminal_position_is_flat": terminal_flat,
        "final_equity_equals_starting_equity_plus_net_trade_pnl": terminal_flat and close_enough(
            result.final_capital,
            result.initial_capital + fsum(trade.net_pnl for trade in result.trades),
        ),
        "total_costs_reconcile_including_financing": close_enough(result.total_costs, fill_costs + financing),
        "equity_never_negative": all(point.equity >= -1e-7 for point in result.equity_curve),
        "cash_balance_never_negative": all(point.cash >= -1e-7 for point in result.equity_curve),
        "short_exposure_within_1_to_1": (
            not has_short_exposure or max(observed_leverage, default=0.0) <= 1.0 + 1e-9
        ),
    }
    return {
        "checks": checks,
        "passed": all(checks.values()),
        "recalculated_fill_costs_usd": fill_costs,
        "recalculated_financing_costs_usd": financing,
        "trade_count": len(result.trades),
        "fill_count": len(result.fills),
        "maximum_mark_to_market_exposure_fraction": max(observed_leverage, default=0.0),
    }


def _trl009_run_record(result: BacktestResult, *, start: date, end: date, bars: Sequence[Bar]) -> dict:
    record = _trl008f_run_record(result, start=start, end=end, bars=bars)
    record["directional_results"] = _trl009_direction_metrics(result)
    record["diagnostics"]["financing_costs_usd"] = result.financing_costs
    record["diagnostics"]["terminal_flat"] = result.equity_curve[-1].quantity == 0
    record["diagnostics"]["maximum_absolute_quantity"] = max(
        (abs(point.quantity) for point in result.equity_curve), default=0.0
    )
    close_by_session = {bar.session: bar.close for bar in bars}
    exposure_fractions = [
        abs(point.quantity) * close_by_session[point.session] / point.equity
        for point in result.equity_curve if point.session in close_by_session and point.equity > 0
    ]
    record["metrics"]["mean_gross_notional_to_equity_fraction"] = (
        fmean(exposure_fractions) if exposure_fractions else 0.0
    )
    record["metrics"]["maximum_gross_notional_to_equity_fraction"] = (
        max(exposure_fractions, default=0.0)
    )
    record["diagnostics"]["accounting_reconciliation"] = _trl009_accounting_reconciliation(result, bars)
    return record


def _trl009_static_benchmark(
    bars: Sequence[Bar], *, direction: str, costs: ForexCostModel, initial_capital: float,
    start: date, end: date, financing_annual_rate: float,
) -> dict:
    if direction not in ("long", "short"):
        raise ValueError("benchmark direction must be long or short")
    first_session = bars[0].session
    action: DecisionAction = "BUY" if direction == "long" else "SELL"

    def policy(history: Sequence[Bar], position: bool | Side | None, bars_held: int) -> SignalDecision | None:
        if position is None or position is False:
            if history[-1].session == first_session:
                return SignalDecision(action, "trl009_static_benchmark")
        return None

    result = run_backtest(
        bars, initial_capital=initial_capital, costs=costs,
        constraints=TRL009_CONSTRAINTS, signal_policy=policy,
        expected_interval_seconds=3600, signal_history_limit=256,
        allow_short=True, max_notional_fraction=TRL009_MAX_NOTIONAL_FRACTION,
        financing_annual_rate=financing_annual_rate if direction == "short" else 0.0,
    )
    return _trl009_run_record(result, start=start, end=end, bars=bars)


def _trl009_development_gates(
    base: dict, stress: dict, benchmark_base: dict, *, accounting_verified: bool,
) -> dict:
    benchmark_dd_floor = min(
        benchmark_base[direction]["metrics"]["max_drawdown_pct"]
        for direction in ("long", "short")
    )
    gates = {
        "technical_accounting_reconciliation_passes_both_cost_scenarios": accounting_verified,
        "at_least_30_completed_trades_in_both_cost_scenarios": (
            base["trade_count"] >= 30 and stress["trade_count"] >= 30
        ),
        "positive_net_return_in_both_cost_scenarios": (
            base["net_return_pct"] > 0 and stress["net_return_pct"] > 0
        ),
        "profit_factor_gt_1_in_both_cost_scenarios": (
            base["profit_factor"] is not None and base["profit_factor"] > 1
            and stress["profit_factor"] is not None and stress["profit_factor"] > 1
        ),
        "base_drawdown_below_both_static_directional_benchmarks": (
            base["max_drawdown_pct"] < benchmark_dd_floor
        ),
    }
    return {
        "gates": gates,
        "eligible_for_validation": all(gates.values()),
        "base_benchmark_drawdown_limit_pct": benchmark_dd_floor,
    }


def _trl009_select_development(experiments: dict, benchmark_base: dict) -> list[dict]:
    selected = []
    for experiment_id, experiment in experiments.items():
        eligible = []
        for config_id, configuration in experiment["configurations"].items():
            base = configuration["cost_scenarios"]["base"]["metrics"]
            stress = configuration["cost_scenarios"]["stress_double_all_costs"]["metrics"]
            accounting_verified = all(
                configuration["cost_scenarios"][scenario]["diagnostics"]["accounting_reconciliation"]["passed"]
                for scenario in TRL009_COSTS
            )
            decision = _trl009_development_gates(
                base, stress, benchmark_base, accounting_verified=accounting_verified,
            )
            configuration["development_gates"] = decision
            if decision["eligible_for_validation"]:
                eligible.append(config_id)
        if eligible:
            config_id = sorted(
                eligible,
                key=lambda candidate: (
                    -experiments[experiment_id]["configurations"][candidate]["cost_scenarios"]["stress_double_all_costs"]["metrics"]["net_return_pct"],
                    experiments[experiment_id]["configurations"][candidate]["cost_scenarios"]["stress_double_all_costs"]["metrics"]["max_drawdown_pct"],
                    candidate,
                ),
            )[0]
            selected.append({"experiment_id": experiment_id, "config_id": config_id})
            experiment["selection"] = {
                "eligible_config_ids": eligible,
                "selected_config_id": config_id,
                "tie_break": "highest stress net return, then lower stress max drawdown, then config ID",
            }
        else:
            experiment["selection"] = {
                "eligible_config_ids": [],
                "selected_config_id": None,
                "tie_break": "not applied; no configuration passed every development gate",
            }
    return selected


def _trl009_validation_gates(
    base: dict, stress: dict, benchmarks: dict, *, accounting_verified: bool,
) -> dict:
    dd_checks = {
        scenario: all(
            metrics["max_drawdown_pct"] < benchmarks[scenario][direction]["metrics"]["max_drawdown_pct"]
            for direction in ("long", "short")
        )
        for scenario, metrics in (("base", base), ("stress_double_all_costs", stress))
    }
    gates = {
        "technical_accounting_reconciliation_passes_both_cost_scenarios": accounting_verified,
        "at_least_30_completed_trades_in_both_cost_scenarios": (
            base["trade_count"] >= 30 and stress["trade_count"] >= 30
        ),
        "positive_net_return_in_both_cost_scenarios": (
            base["net_return_pct"] > 0 and stress["net_return_pct"] > 0
        ),
        "profit_factor_gt_1_in_both_cost_scenarios": (
            base["profit_factor"] is not None and base["profit_factor"] > 1
            and stress["profit_factor"] is not None and stress["profit_factor"] > 1
        ),
        "drawdown_below_both_directional_benchmarks_under_both_cost_scenarios": all(dd_checks.values()),
    }
    if not gates["at_least_30_completed_trades_in_both_cost_scenarios"]:
        classification = "INCONCLUDENTE"
    elif all(gates.values()):
        classification = "CANDIDATA PRELIMINARE"
    else:
        classification = "SCARTATA"
    return {"gates": gates, "directional_drawdown_checks": dd_checks, "classification": classification}


TRL014_CONFIGS = {"EXP-021": ({"config_id": "H48", "parameters": {}},)}


def run_trl009_development(dataset_dir: str | Path, *, initial_capital: float = 10_000.0, trl014=False) -> dict:
    """Run only the frozen 2018-2020 development stage; validation years remain unopened."""
    dev_start, dev_end = TRL008F_WINDOWS["development"]
    bars, annual_data = _trl008f_load_market_bars(dataset_dir, years=(2018, 2019, 2020))
    development_bars = tuple(
        bar for bar in bars if dev_start <= _bar_datetime(bar.session).date() <= dev_end
    )
    if not development_bars:
        raise ValueError("TRL-009 development window has no eligible H1 bars")
    benchmarks = {
        scenario: {
            direction: _trl009_static_benchmark(
                development_bars, direction=direction, costs=costs,
                initial_capital=initial_capital, start=dev_start, end=dev_end,
                financing_annual_rate=TRL009_FINANCING_RATES[scenario],
            )
            for direction in ("long", "short")
        }
        for scenario, costs in TRL009_COSTS.items()
    }
    if any(
        not record["diagnostics"]["accounting_reconciliation"]["passed"]
        for scenario in benchmarks.values() for record in scenario.values()
    ):
        raise ArithmeticError("TRL-009 development benchmark accounting failed")
    experiments = {}
    configs = TRL014_CONFIGS if trl014 else TRL009_CONFIGS
    for experiment_id, configurations in configs.items():
        config_records = {}
        for frozen in configurations:
            config_id = frozen["config_id"]
            scenario_records = {}
            indicator_availability = None
            for scenario, costs in TRL009_COSTS.items():
                policy = make_trl009_policy(
                    experiment_id, frozen["parameters"], spread_pips=costs.spread_total_pips
                )
                result = run_backtest(
                    development_bars, initial_capital=initial_capital, costs=costs,
                    constraints=TRL009_CONSTRAINTS, signal_policy=policy,
                    expected_interval_seconds=3600,
                    known_market_closure=_trl009_weekly_history_gap,
                    liquidate_on_unobserved_gap=True,
                    signal_history_limit=256, allow_short=True,
                    risk_fraction=TRL009_RISK_FRACTION,
                    max_notional_fraction=TRL009_MAX_NOTIONAL_FRACTION,
                    financing_annual_rate=TRL009_FINANCING_RATES[scenario],
                    maximum_holding_bars=168,
                )
                record = _trl009_run_record(
                    result, start=dev_start, end=dev_end, bars=development_bars
                )
                if experiment_id == "EXP-010":
                    indicator_availability = getattr(policy, "indicator_diagnostics")()
                for direction in ("long", "short"):
                    record["return_difference_vs_static_" + direction + "_benchmark_pp"] = (
                        record["metrics"]["net_return_pct"]
                        - benchmarks[scenario][direction]["metrics"]["net_return_pct"]
                    )
                scenario_records[scenario] = record
            config_records[config_id] = {
                "parameters": frozen["parameters"],
                "cost_scenarios": scenario_records,
            }
            if indicator_availability is not None:
                config_records[config_id]["indicator_availability"] = indicator_availability
        experiments[experiment_id] = {"configurations": config_records}
    selected = _trl009_select_development(experiments, benchmarks["base"])
    return {
        "order": "TRL-014" if trl014 else "TRL-009",
        "phase": "development",
        "market": "EURUSD HistData Bid, long and short simulation",
        "timeframe": "H1 UTC, complete bars aggregated from M1",
        "initial_capital_usd": initial_capital,
        "risk_fraction": TRL009_RISK_FRACTION,
        "maximum_notional_fraction": TRL009_MAX_NOTIONAL_FRACTION,
        "quantity_constraints_eur": asdict(TRL009_CONSTRAINTS),
        "cost_scenarios": {name: asdict(model) for name, model in TRL009_COSTS.items()},
        "short_financing_annual_rates": TRL009_FINANCING_RATES,
        "windows": {"development": [dev_start.isoformat(), dev_end.isoformat()],
                    "validation": [TRL008F_WINDOWS["validation"][0].isoformat(), "2023-12-31" if trl014 else TRL008F_WINDOWS["validation"][1].isoformat()]},
        "data": {
            "source": "HistData EURUSD M1 Bid; fixed EST UTC-05:00 converted to UTC",
            "annual_archives": annual_data,
            "development_eligible_h1_bars": len(development_bars),
            "validation_years_opened": False,
            "2023_opened": False,
            "2024_2025_opened": False,
        },
        "benchmark_exposure_fraction": TRL009_MAX_NOTIONAL_FRACTION,
        "cash_reference_usd": {"initial_equity": initial_capital, "net_return_pct": 0.0, "max_drawdown_pct": 0.0},
        "development": {
            "configuration_count": sum(map(len, configs.values())),
            "strategy_runs": 2 * sum(map(len, configs.values())),
            "benchmarks": benchmarks,
            "experiments": experiments,
            "selected_for_validation": selected,
        },
        "validation": {"opened": False, "reason": "separate validation phase; requires frozen development selection"},
        "final_test_2024_2025_opened": False,
        "paper_trading_started": False,
        "histdata_py_sha256": _sha256_file(Path(__file__).with_name("histdata.py")),
        "engine_sha256": _sha256_file(Path(__file__)),
    }


def run_trl009_validation(
    dataset_dir: str | Path, development_result_path: str | Path, *, initial_capital: float = 10_000.0
) -> dict:
    """Open 2021-2022 only after recomputing the frozen development selection."""
    development_path = Path(development_result_path)
    development = json.loads(development_path.read_text(encoding="utf-8"))
    if development.get("order") != "TRL-009" or development.get("phase") != "development":
        raise ValueError("validation requires a TRL-009 development result")
    selected = [
        {"experiment_id": experiment_id, "config_id": item["selection"]["selected_config_id"]}
        for experiment_id, item in development["development"]["experiments"].items()
        if item["selection"]["selected_config_id"] is not None
    ]
    if selected != development["development"]["selected_for_validation"]:
        raise ValueError("development selection record is inconsistent")
    output = {
        "order": "TRL-009",
        "phase": "validation",
        "development_result_sha256": _sha256_file(development_path),
        "selected_for_validation": selected,
        "validation_opened": bool(selected),
        "final_test_2024_2025_opened": False,
        "paper_trading_started": False,
    }
    if not selected:
        output.update({
            "validation": {"opened": False, "reason": "no configuration passed the frozen development gates"},
            "data": {"validation_years_opened": False, "2023_opened": False, "2024_2025_opened": False},
            "strategy_runs": 0,
        })
        return output

    dev_bars, development_data = _trl008f_load_market_bars(dataset_dir, years=(2018, 2019, 2020))
    val_bars, validation_data = _trl008f_load_market_bars(dataset_dir, years=(2021, 2022))
    val_start, val_end = TRL008F_WINDOWS["validation"]
    validation_bars = tuple(
        bar for bar in val_bars if val_start <= _bar_datetime(bar.session).date() <= val_end
    )
    if not dev_bars or not validation_bars:
        raise ValueError("TRL-009 requires causal development warm-up and validation H1 bars")
    benchmarks = {
        scenario: {
            direction: _trl009_static_benchmark(
                validation_bars, direction=direction, costs=costs,
                initial_capital=initial_capital, start=val_start, end=val_end,
                financing_annual_rate=TRL009_FINANCING_RATES[scenario],
            )
            for direction in ("long", "short")
        }
        for scenario, costs in TRL009_COSTS.items()
    }
    if any(
        not record["diagnostics"]["accounting_reconciliation"]["passed"]
        for scenario in benchmarks.values() for record in scenario.values()
    ):
        raise ArithmeticError("TRL-009 validation benchmark accounting failed")
    experiments = {}
    for selected_item in selected:
        experiment_id, config_id = selected_item["experiment_id"], selected_item["config_id"]
        frozen = next(
            item for item in TRL009_CONFIGS[experiment_id] if item["config_id"] == config_id
        )
        scenario_records = {}
        for scenario, costs in TRL009_COSTS.items():
            policy = make_trl009_policy(
                experiment_id, frozen["parameters"], spread_pips=costs.spread_total_pips
            )
            result = run_backtest(
                validation_bars, initial_capital=initial_capital, costs=costs,
                constraints=TRL009_CONSTRAINTS, signal_policy=policy,
                signal_history=dev_bars, expected_interval_seconds=3600,
                known_market_closure=_trl009_weekly_history_gap,
                liquidate_on_unobserved_gap=True,
                signal_history_limit=256, allow_short=True,
                risk_fraction=TRL009_RISK_FRACTION,
                max_notional_fraction=TRL009_MAX_NOTIONAL_FRACTION,
                financing_annual_rate=TRL009_FINANCING_RATES[scenario],
                maximum_holding_bars=168,
            )
            record = _trl009_run_record(result, start=val_start, end=val_end, bars=validation_bars)
            for direction in ("long", "short"):
                record["return_difference_vs_static_" + direction + "_benchmark_pp"] = (
                    record["metrics"]["net_return_pct"]
                    - benchmarks[scenario][direction]["metrics"]["net_return_pct"]
                )
            scenario_records[scenario] = record
        development_config = development["development"]["experiments"][experiment_id]["configurations"][config_id]
        decision = _trl009_validation_gates(
            scenario_records["base"]["metrics"],
            scenario_records["stress_double_all_costs"]["metrics"],
            benchmarks,
            accounting_verified=all(
                scenario_records[scenario]["diagnostics"]["accounting_reconciliation"]["passed"]
                for scenario in TRL009_COSTS
            ),
        )
        experiments[experiment_id] = {
            "config_id": config_id,
            "parameters": frozen["parameters"],
            "cost_scenarios": scenario_records,
            "validation_decision": decision,
            "stability_vs_development": {
                scenario: {
                    "net_return_change_validation_minus_development_pp": (
                        scenario_records[scenario]["metrics"]["net_return_pct"]
                        - development_config["cost_scenarios"][scenario]["metrics"]["net_return_pct"]
                    ),
                    "development_trade_count": development_config["cost_scenarios"][scenario]["metrics"]["trade_count"],
                    "validation_trade_count": scenario_records[scenario]["metrics"]["trade_count"],
                    "validation_top_1_winner_share_pct": scenario_records[scenario]["trade_distribution"]["top_1_winner_share_pct"],
                    "validation_top_3_winner_share_pct": scenario_records[scenario]["trade_distribution"]["top_3_winner_share_pct"],
                }
                for scenario in TRL009_COSTS
            },
        }
    return {
        **output,
        "market": development["market"],
        "timeframe": development["timeframe"],
        "initial_capital_usd": initial_capital,
        "risk_fraction": TRL009_RISK_FRACTION,
        "maximum_notional_fraction": TRL009_MAX_NOTIONAL_FRACTION,
        "quantity_constraints_eur": asdict(TRL009_CONSTRAINTS),
        "cost_scenarios": {name: asdict(model) for name, model in TRL009_COSTS.items()},
        "short_financing_annual_rates": TRL009_FINANCING_RATES,
        "data": {
            "source": "HistData EURUSD M1 Bid; fixed EST UTC-05:00 converted to UTC",
            "development_warmup_eligible_h1_bars": len(dev_bars),
            "validation_eligible_h1_bars": len(validation_bars),
            "annual_archives": {**development_data, **validation_data},
            "validation_years_opened": True,
            "2023_opened": False,
            "2024_2025_opened": False,
        },
        "validation": {
            "opened": True,
            "windows": [val_start.isoformat(), val_end.isoformat()],
            "benchmarks": benchmarks,
            "experiments": experiments,
        },
        "strategy_runs": 2 * len(selected),
        "final_test_2024_2025_opened": False,
        "paper_trading_started": False,
        "engine_sha256": _sha256_file(Path(__file__)),
        "histdata_py_sha256": _sha256_file(Path(__file__).with_name("histdata.py")),
    }


def run_trl008f_development(dataset_dir: str | Path) -> dict:
    """Run only frozen EURUSD development; validation archives remain unopened."""
    initial_capital = 10_000.0
    dev_start, dev_end = TRL008F_WINDOWS["development"]
    all_bars, annual_data = _trl008f_load_market_bars(
        dataset_dir, years=(2018, 2019, 2020)
    )
    dev_bars = tuple(
        bar for bar in all_bars
        if dev_start <= _bar_datetime(bar.session).date() <= dev_end
    )
    if not dev_bars:
        raise ValueError("TRL-008-F development window has no eligible H1 bars")

    benchmarks = {}
    for scenario, costs in TRL008F_COSTS.items():
        result = run_buy_and_hold(
            dev_bars, initial_capital=initial_capital, costs=costs,
            constraints=TRL008F_CONSTRAINTS,
        )
        benchmarks[scenario] = _trl008f_run_record(
            result, start=dev_start, end=dev_end, bars=dev_bars
        )
        if not benchmarks[scenario]["diagnostics"]["accounting_reconciliation"]["passed"]:
            raise ArithmeticError(f"TRL-008-F {scenario} benchmark accounting failed")

    experiments = {}
    selected_for_validation = []
    for experiment_id, configurations in TRL008F_CONFIGS.items():
        config_records = {}
        for frozen in configurations:
            config_id = frozen["config_id"]
            cost_records = {}
            for scenario, costs in TRL008F_COSTS.items():
                policy = make_exp_strategy_policy(experiment_id, frozen["parameters"])
                result = run_backtest(
                    dev_bars, initial_capital=initial_capital, costs=costs,
                    constraints=TRL008F_CONSTRAINTS, signal_policy=policy,
                    expected_interval_seconds=3600,
                    known_market_closure=_trl009_weekly_history_gap,
                    liquidate_on_unobserved_gap=True, signal_history_limit=256,
                )
                record = _trl008f_run_record(
                    result, start=dev_start, end=dev_end, bars=dev_bars
                )
                if not record["diagnostics"]["accounting_reconciliation"]["passed"]:
                    raise ArithmeticError(f"TRL-008-F {experiment_id}/{config_id}/{scenario} accounting failed")
                _trl008f_add_benchmark_differences(record, benchmarks[scenario])
                cost_records[scenario] = record
            config_records[config_id] = {
                "parameters": frozen["parameters"],
                "cost_scenarios": cost_records,
            }
        selected_id, decision = _trl008f_choose_development_config(
            config_records, benchmarks["base"]
        )
        if selected_id is not None:
            selected_for_validation.append({"experiment_id": experiment_id, "config_id": selected_id})
        experiments[experiment_id] = {
            "configurations": config_records,
            "development_selection": decision,
        }

    return {
        "order": "TRL-008-F",
        "phase": "development",
        "market": "EURUSD, fully-funded long-only research model",
        "timeframe": "1h UTC; boundary-observed H1 aggregated from HistData M1 Bid",
        "initial_capital_usd": initial_capital,
        "quantity_constraints_eur": asdict(TRL008F_CONSTRAINTS),
        "cost_scenarios": {name: asdict(model) for name, model in TRL008F_COSTS.items()},
        "windows": {name: {"start": bounds[0].isoformat(), "end": bounds[1].isoformat()} for name, bounds in TRL008F_WINDOWS.items()},
        "data": {
            "source": "HistData EURUSD M1 Bid; fixed EST UTC-05:00 converted to UTC",
            "loaded_years": [2018, 2019, 2020],
            "annual_archives": annual_data,
            "development_eligible_h1_bars": len(dev_bars),
            "signal_eligible_h1_bars": max(0, len(dev_bars) - 1),
            "weekly_session_reference": "Sunday 17:00 through Friday 17:00 America/New_York",
        },
        "development": {
            "strategy_configurations_tested": sum(len(items) for items in TRL008F_CONFIGS.values()),
            "strategy_runs": 2 * sum(len(items) for items in TRL008F_CONFIGS.values()),
            "benchmarks": benchmarks,
            "experiments": experiments,
            "selected_for_validation": selected_for_validation,
        },
        "validation_opened": False,
        "final_test_2024_2025_opened": False,
        "paper_trading_started": False,
        "histdata_py_sha256": _sha256_file(Path(__file__).with_name("histdata.py")),
        "engine_sha256": _sha256_file(Path(__file__)),
    }


def _trl008f_recompute_selected(development: dict) -> list[dict]:
    if development.get("order") != "TRL-008-F" or development.get("phase") != "development":
        raise ValueError("validation requires a TRL-008-F development result")
    output = development.get("development", {})
    selected = []
    for experiment_id in TRL008F_CONFIGS:
        experiment = output.get("experiments", {}).get(experiment_id)
        if not isinstance(experiment, dict):
            raise ValueError(f"development result is missing {experiment_id}")
        choice, decision = _trl008f_choose_development_config(
            experiment["configurations"], output["benchmarks"]["base"]
        )
        if decision != experiment.get("development_selection"):
            raise ValueError(f"development selection does not reconcile for {experiment_id}")
        if choice is not None:
            selected.append({"experiment_id": experiment_id, "config_id": choice})
    if selected != output.get("selected_for_validation"):
        raise ValueError("development selected-config list does not reconcile")
    return selected


def run_trl008f_validation(dataset_dir: str | Path, development_result_path: str | Path) -> dict:
    """Open 2021-2022 only after the committed development result selects candidates."""
    development_path = Path(development_result_path)
    development = json.loads(development_path.read_text(encoding="utf-8"))
    selected = _trl008f_recompute_selected(development)
    output = {
        "order": "TRL-008-F", "phase": "validation",
        "development_result_sha256": _sha256_file(development_path),
        "selected_for_validation": selected,
        "final_test_2024_2025_opened": False, "paper_trading_started": False,
        "histdata_py_sha256": _sha256_file(Path(__file__).with_name("histdata.py")),
        "engine_sha256": _sha256_file(Path(__file__)),
    }
    if not selected:
        output["validation"] = {
            "opened": False, "strategy_runs": 0, "benchmarks": {}, "experiments": {},
        }
        return output

    all_bars, annual_data = _trl008f_load_market_bars(dataset_dir)
    dev_start, dev_end = TRL008F_WINDOWS["development"]
    val_start, val_end = TRL008F_WINDOWS["validation"]
    dev_bars = tuple(
        bar for bar in all_bars
        if dev_start <= _bar_datetime(bar.session).date() <= dev_end
    )
    val_bars = tuple(
        bar for bar in all_bars
        if val_start <= _bar_datetime(bar.session).date() <= val_end
    )
    if not dev_bars or not val_bars:
        raise ValueError("TRL-008-F validation/warm-up window has no eligible H1 bars")

    benchmarks = {}
    for scenario, costs in TRL008F_COSTS.items():
        result = run_buy_and_hold(
            val_bars, initial_capital=10_000.0, costs=costs,
            constraints=TRL008F_CONSTRAINTS,
        )
        benchmarks[scenario] = _trl008f_run_record(
            result, start=val_start, end=val_end, bars=val_bars
        )
        if not benchmarks[scenario]["diagnostics"]["accounting_reconciliation"]["passed"]:
            raise ArithmeticError(f"TRL-008-F validation {scenario} benchmark accounting failed")

    experiments = {}
    for item in selected:
        experiment_id, config_id = item["experiment_id"], item["config_id"]
        frozen = next(
            config for config in TRL008F_CONFIGS[experiment_id]
            if config["config_id"] == config_id
        )
        cost_records = {}
        for scenario, costs in TRL008F_COSTS.items():
            policy = make_exp_strategy_policy(experiment_id, frozen["parameters"])
            result = run_backtest(
                val_bars, initial_capital=10_000.0, costs=costs,
                constraints=TRL008F_CONSTRAINTS, signal_policy=policy,
                signal_history=dev_bars, expected_interval_seconds=3600,
                known_market_closure=_trl009_weekly_history_gap,
                liquidate_on_unobserved_gap=True, signal_history_limit=256,
            )
            record = _trl008f_run_record(
                result, start=val_start, end=val_end, bars=val_bars
            )
            if not record["diagnostics"]["accounting_reconciliation"]["passed"]:
                raise ArithmeticError(f"TRL-008-F validation {experiment_id}/{config_id}/{scenario} accounting failed")
            _trl008f_add_benchmark_differences(record, benchmarks[scenario])
            cost_records[scenario] = record
        decision = _trl008f_validation_gates(
            cost_records["base"]["metrics"], cost_records["stress_double_all_costs"]["metrics"],
            benchmarks["base"]["metrics"], benchmarks["stress_double_all_costs"]["metrics"],
        )
        dev_record = development["development"]["experiments"][experiment_id]["configurations"][config_id]
        stability = {
            scenario: {
                "net_return_change_validation_minus_development_pp": (
                    cost_records[scenario]["metrics"]["net_return_pct"]
                    - dev_record["cost_scenarios"][scenario]["metrics"]["net_return_pct"]
                ),
                "trade_count_development": dev_record["cost_scenarios"][scenario]["metrics"]["trade_count"],
                "trade_count_validation": cost_records[scenario]["metrics"]["trade_count"],
                "top_1_winner_share_validation_pct": cost_records[scenario]["trade_distribution"]["top_1_winner_share_pct"],
                "top_3_winner_share_validation_pct": cost_records[scenario]["trade_distribution"]["top_3_winner_share_pct"],
            }
            for scenario in TRL008F_COSTS
        }
        experiments[experiment_id] = {
            "config_id": config_id, "parameters": frozen["parameters"],
            "cost_scenarios": cost_records, "validation_decision": decision,
            "stability_vs_development": stability,
        }

    output.update({
        "market": "EURUSD, fully-funded long-only research model",
        "timeframe": "1h UTC; boundary-observed H1 aggregated from HistData M1 Bid",
        "initial_capital_usd": 10_000.0,
        "cost_scenarios": {name: asdict(model) for name, model in TRL008F_COSTS.items()},
        "data": {
            "source": "HistData EURUSD M1 Bid; fixed EST UTC-05:00 converted to UTC",
            "loaded_years": [2018, 2019, 2020, 2021, 2022],
            "annual_archives": annual_data,
            "validation_eligible_h1_bars": len(val_bars),
            "development_warmup_h1_bars": len(dev_bars),
        },
        "validation": {
            "opened": True, "strategy_runs": 2 * len(selected),
            "benchmarks": benchmarks, "experiments": experiments,
        },
    })
    return output


EXP013_WINDOWS = {
    "development": (date(2018, 1, 1), date(2021, 12, 31)),
    "validation": (date(2022, 1, 1), date(2023, 12, 31)),
}
EXP013_PARAMETERS = {
    "regime_period": 20,
    "ema_fast_period": 20,
    "ema_slow_period": 80,
    "trend_threshold": 0.35,
    "breakout_lookback": 20,
    "trend_exit_lookback": 10,
    "trend_max_hold": 40,
    "rsi_period": 2,
    "rsi_entry": 10.0,
    "rsi_exit": 50.0,
    "mean_max_hold": 5,
}
EXP013_CONFIG_ID = "ADAPTIVE_ER20"
EXP013_COSTS = {"base": BASE_COSTS, "stress_double_all_costs": STRESS_COSTS}
EXP014_PARAMETERS = {
    "regime_period": 20,
    "ema_fast_period": 20,
    "ema_slow_period": 80,
    "trend_threshold": 0.35,
    "breakout_lookback": 20,
    "trend_exit_lookback": 10,
    "trend_max_hold": 40,
}
EXP014_CONFIG_ID = "SELECTIVE_TREND_ER20"
EXP015_PARAMETERS = {
    "regime_period": 10,
    "ema_fast_period": 10,
    "ema_slow_period": 40,
    "trend_threshold": 0.35,
    "breakout_lookback": 10,
    "trend_exit_lookback": 5,
    "trend_max_hold": 20,
}
EXP015_CONFIG_ID = "FAST_TREND_ER10"
EXP016_PARAMETERS = {
    "regime_period": 5,
    "ema_fast_period": 5,
    "ema_slow_period": 20,
    "trend_threshold": 0.35,
    "breakout_lookback": 5,
    "trend_exit_lookback": 3,
    "trend_max_hold": 10,
    "volatility_period": 20,
    "volatility_multiple": 1.0,
}
EXP016_CONFIG_ID = "VOL_EXPANSION_ER5"
EXP017_PARAMETERS = EXP016_PARAMETERS.copy()
EXP017_CONFIG_ID = "VOL_EXPANSION_ER5_ETH"


def _exp013_run_record(
    result: BacktestResult,
    *,
    start: date,
    end: date,
    benchmark: dict,
) -> dict:
    metrics = asdict(compute_window_metrics(result, start_session=start, end_session=end))
    accounting = _cash_accounting_reconciliation(result)
    return {
        "metrics": metrics,
        "return_difference_vs_buy_and_hold_pp": (
            metrics["net_return_pct"] - benchmark["metrics"]["net_return_pct"]
        ),
        "benchmark_metrics": benchmark["metrics"],
        "diagnostics": {
            **_result_diagnostics(result),
            "accounting_reconciliation": accounting,
        },
        "trade_distribution": _trade_distribution(result),
        "trade_records": [asdict(trade) for trade in result.trades],
    }


def _exp013_economic_gates(record_by_scenario: dict, benchmarks: dict) -> dict:
    base = record_by_scenario["base"]["metrics"]
    stress = record_by_scenario["stress_double_all_costs"]["metrics"]
    accounting = all(
        record_by_scenario[scenario]["diagnostics"]["accounting_reconciliation"]["passed"]
        for scenario in EXP013_COSTS
    )
    gates = {
        "technical_accounting_reconciliation_passes_both_cost_scenarios": accounting,
        "at_least_30_completed_trades_in_both_cost_scenarios": (
            base["trade_count"] >= 30 and stress["trade_count"] >= 30
        ),
        "positive_net_return_in_both_cost_scenarios": (
            base["net_return_pct"] > 0 and stress["net_return_pct"] > 0
        ),
        "profit_factor_gt_1_in_both_cost_scenarios": (
            base["profit_factor"] is not None and base["profit_factor"] > 1
            and stress["profit_factor"] is not None and stress["profit_factor"] > 1
        ),
        "drawdown_below_buy_and_hold_in_both_cost_scenarios": (
            base["max_drawdown_pct"] < benchmarks["base"]["metrics"]["max_drawdown_pct"]
            and stress["max_drawdown_pct"] < benchmarks["stress_double_all_costs"]["metrics"]["max_drawdown_pct"]
        ),
    }
    if not gates["at_least_30_completed_trades_in_both_cost_scenarios"]:
        classification = "INCONCLUSIVE"
    elif all(gates.values()):
        classification = "CANDIDATE_PRELIMINARY"
    else:
        classification = "SCARTATA"
    return {"gates": gates, "classification": classification}


def _run_adaptive_development(
    dataset_dir: str | Path,
    *,
    experiment_id: str,
    parameters: dict,
    config_id: str,
    strategy_description: str,
    symbol: str = "BTCUSDT",
    instrument: str = "BTCUSDT Spot",
    data_source: str = "Binance Vision Spot monthly klines",
    initial_capital: float = 10_000.0,
) -> dict:
    """Run one frozen adaptive-regime hypothesis on the development window."""
    root = Path(dataset_dir)
    dev_start, dev_end = EXP013_WINDOWS["development"]
    loaded = load_binance_vision_klines(
        root, start_session=dev_start, end_session=dev_end, symbol=symbol,
    )
    constraints = load_binance_quantity_constraints(
        root / "exchange_filters_snapshot.json", symbol=symbol,
    )
    dev_bars = loaded.bars
    if len(dev_bars) != 1461:
        raise ValueError(f"{experiment_id} development window does not match the frozen daily calendar")

    benchmarks = {}
    for scenario, costs in EXP013_COSTS.items():
        benchmark_result = run_buy_and_hold(
            dev_bars, initial_capital=initial_capital, costs=costs, constraints=constraints
        )
        benchmarks[scenario] = {
            "metrics": asdict(compute_window_metrics(benchmark_result, start_session=dev_start, end_session=dev_end)),
            "diagnostics": {
                **_result_diagnostics(benchmark_result),
                "accounting_reconciliation": _cash_accounting_reconciliation(benchmark_result),
            },
        }
        if not benchmarks[scenario]["diagnostics"]["accounting_reconciliation"]["passed"]:
            raise ArithmeticError(f"{experiment_id} {scenario} benchmark accounting failed")

    cost_records = {}
    for scenario, costs in EXP013_COSTS.items():
        policy = make_exp_strategy_policy(experiment_id, parameters)
        result = run_backtest(
            dev_bars, initial_capital=initial_capital, costs=costs,
            constraints=constraints, signal_policy=policy,
        )
        record = _exp013_run_record(
            result, start=dev_start, end=dev_end, benchmark=benchmarks[scenario],
        )
        if not record["diagnostics"]["accounting_reconciliation"]["passed"]:
            raise ArithmeticError(f"{experiment_id} {scenario} strategy accounting failed")
        cost_records[scenario] = record
    decision = _exp013_economic_gates(cost_records, benchmarks)
    selected = [{"experiment_id": experiment_id, "config_id": config_id}]
    if decision["classification"] != "CANDIDATE_PRELIMINARY":
        selected = []
    return {
        "order": experiment_id,
        "phase": "development",
        "instrument": instrument,
        "timeframe": "1d UTC",
        "strategy": strategy_description,
        "config_id": config_id,
        "parameters": parameters,
        "initial_capital_usdt": initial_capital,
        "cost_scenarios_bps": {name: asdict(model) for name, model in EXP013_COSTS.items()},
        "windows": {name: [bounds[0].isoformat(), bounds[1].isoformat()] for name, bounds in EXP013_WINDOWS.items()},
        "data": {
            "source": data_source,
            "loaded_period": f"{dev_start.isoformat()} through {dev_end.isoformat()}",
            "archive_count_loaded": loaded.archive_count,
            "rows_loaded": len(dev_bars),
            "download_manifest_sha256": loaded.manifest_sha256,
        },
        "development": {
            "benchmarks": benchmarks,
            "cost_scenarios": cost_records,
            "economic_decision": decision,
            "selected_for_validation": selected,
        },
        "validation": {"opened": False, "reason": "separate validation phase requires a passed development gate"},
        "final_test_2024_2025_opened": False,
        "paper_trading_started": False,
        "engine_sha256": _sha256_file(Path(__file__)),
    }


def run_exp013_development(dataset_dir: str | Path, *, initial_capital: float = 10_000.0) -> dict:
    """Run the frozen EXP-013 adaptive-regime EA on 2018-2021."""
    return _run_adaptive_development(
        dataset_dir,
        experiment_id="EXP-013",
        parameters=EXP013_PARAMETERS,
        config_id=EXP013_CONFIG_ID,
        strategy_description="causal regime-adaptive long-only breakout/mean-reversion EA",
        initial_capital=initial_capital,
    )


def run_exp014_development(dataset_dir: str | Path, *, initial_capital: float = 10_000.0) -> dict:
    """Run the frozen EXP-014 selective-trend EA on 2018-2021."""
    return _run_adaptive_development(
        dataset_dir,
        experiment_id="EXP-014",
        parameters=EXP014_PARAMETERS,
        config_id=EXP014_CONFIG_ID,
        strategy_description="causal regime-adaptive long-only selective-trend breakout EA",
        initial_capital=initial_capital,
    )


def run_exp015_development(dataset_dir: str | Path, *, initial_capital: float = 10_000.0) -> dict:
    """Run the frozen EXP-015 fast-cycle selective-trend EA on 2018-2021."""
    return _run_adaptive_development(
        dataset_dir,
        experiment_id="EXP-015",
        parameters=EXP015_PARAMETERS,
        config_id=EXP015_CONFIG_ID,
        strategy_description="causal regime-adaptive long-only fast-cycle trend breakout EA",
        initial_capital=initial_capital,
    )


def run_exp016_development(dataset_dir: str | Path, *, initial_capital: float = 10_000.0) -> dict:
    """Run the frozen EXP-016 volatility-expansion EA on 2018-2021."""
    return _run_adaptive_development(
        dataset_dir,
        experiment_id="EXP-016",
        parameters=EXP016_PARAMETERS,
        config_id=EXP016_CONFIG_ID,
        strategy_description="causal long-only volatility-expansion breakout EA",
        initial_capital=initial_capital,
    )


def run_exp017_development(dataset_dir: str | Path, *, initial_capital: float = 10_000.0) -> dict:
    """Run the frozen EXP-016 policy transferred to ETHUSDT on 2018-2021."""
    return _run_adaptive_development(
        dataset_dir,
        experiment_id="EXP-017",
        parameters=EXP017_PARAMETERS,
        config_id=EXP017_CONFIG_ID,
        strategy_description="causal ETHUSDT transfer of the volatility-expansion breakout EA",
        symbol="ETHUSDT",
        instrument="ETHUSDT Spot",
        data_source="Binance Vision Spot monthly klines, ETHUSDT",
        initial_capital=initial_capital,
    )


def _run_adaptive_validation(
    dataset_dir: str | Path,
    development_result_path: str | Path,
    *,
    experiment_id: str,
    parameters: dict,
    config_id: str,
    strategy_description: str,
    symbol: str = "BTCUSDT",
    instrument: str = "BTCUSDT Spot",
    data_source: str = "Binance Vision Spot monthly klines",
    initial_capital: float = 10_000.0,
) -> dict:
    """Open 2022-2023 only if the matching frozen development gate passed."""
    development_path = Path(development_result_path)
    development = json.loads(development_path.read_text(encoding="utf-8"))
    if development.get("order") != experiment_id or development.get("phase") != "development":
        raise ValueError(f"{experiment_id} validation requires a matching development result")
    selected = development["development"].get("selected_for_validation", [])
    output = {
        "order": experiment_id,
        "phase": "validation",
        "development_result_sha256": _sha256_file(development_path),
        "selected_for_validation": selected,
        "final_test_2024_2025_opened": False,
        "paper_trading_started": False,
    }
    if not selected:
        output.update({
            "validation": {"opened": False, "strategy_runs": 0, "reason": "development gate did not pass"},
            "data": {"validation_years_opened": False, "2024_2025_opened": False},
        })
        return output

    if (
        selected != [{"experiment_id": experiment_id, "config_id": config_id}]
        or development.get("config_id") != config_id
        or development.get("parameters") != parameters
        or development.get("instrument") != instrument
        or development.get("timeframe") != "1d UTC"
        or development.get("initial_capital_usdt") != initial_capital
        or development.get("cost_scenarios_bps") != {
            name: asdict(model) for name, model in EXP013_COSTS.items()
        }
        or development.get("windows") != {
            name: [start.isoformat(), end.isoformat()]
            for name, (start, end) in EXP013_WINDOWS.items()
        }
    ):
        raise ValueError("adaptive selection does not match frozen protocol")
    stage = development["development"]
    decision = _exp013_economic_gates(stage["cost_scenarios"], stage["benchmarks"])
    if decision != stage.get("economic_decision") or decision["classification"] != "CANDIDATE_PRELIMINARY":
        raise ValueError("adaptive development gates did not pass consistently")

    root = Path(dataset_dir)
    dev_start, dev_end = EXP013_WINDOWS["development"]
    val_start, val_end = EXP013_WINDOWS["validation"]
    loaded = load_binance_vision_klines(
        root, start_session=dev_start, end_session=val_end, symbol=symbol,
    )
    constraints = load_binance_quantity_constraints(
        root / "exchange_filters_snapshot.json", symbol=symbol,
    )
    dev_bars = tuple(bar for bar in loaded.bars if dev_start.isoformat() <= bar.session <= dev_end.isoformat())
    val_bars = tuple(bar for bar in loaded.bars if val_start.isoformat() <= bar.session <= val_end.isoformat())
    if len(dev_bars) != 1461 or len(val_bars) != 730:
        raise ValueError(f"{experiment_id} validation windows do not match the frozen daily calendar")

    benchmarks = {}
    cost_records = {}
    for scenario, costs in EXP013_COSTS.items():
        benchmark_result = run_buy_and_hold(
            val_bars, initial_capital=initial_capital, costs=costs, constraints=constraints
        )
        benchmark = {
            "metrics": asdict(compute_window_metrics(benchmark_result, start_session=val_start, end_session=val_end)),
            "diagnostics": {
                **_result_diagnostics(benchmark_result),
                "accounting_reconciliation": _cash_accounting_reconciliation(benchmark_result),
            },
        }
        if not benchmark["diagnostics"]["accounting_reconciliation"]["passed"]:
            raise ArithmeticError(f"{experiment_id} validation {scenario} benchmark accounting failed")
        benchmarks[scenario] = benchmark
        policy = make_exp_strategy_policy(experiment_id, parameters)
        result = run_backtest(
            val_bars, initial_capital=initial_capital, costs=costs,
            constraints=constraints, signal_policy=policy, signal_history=dev_bars,
        )
        record = _exp013_run_record(
            result, start=val_start, end=val_end, benchmark=benchmark,
        )
        if not record["diagnostics"]["accounting_reconciliation"]["passed"]:
            raise ArithmeticError(f"{experiment_id} validation {scenario} strategy accounting failed")
        cost_records[scenario] = record
    decision = _exp013_economic_gates(cost_records, benchmarks)
    return {
        **output,
        "instrument": instrument,
        "timeframe": "1d UTC",
        "strategy": strategy_description,
        "config_id": config_id,
        "parameters": parameters,
        "initial_capital_usdt": initial_capital,
        "cost_scenarios_bps": {name: asdict(model) for name, model in EXP013_COSTS.items()},
        "data": {
            "source": data_source,
            "loaded_period": f"{dev_start.isoformat()} through {val_end.isoformat()}",
            "archive_count_loaded": loaded.archive_count,
            "rows_loaded": len(loaded.bars),
            "development_rows": len(dev_bars),
            "validation_rows": len(val_bars),
            "download_manifest_sha256": loaded.manifest_sha256,
            "validation_years_opened": True,
            "2024_2025_opened": False,
        },
        "validation": {
            "opened": True,
            "strategy_runs": len(EXP013_COSTS),
            "benchmarks": benchmarks,
            "cost_scenarios": cost_records,
            "economic_decision": decision,
        },
        "engine_sha256": _sha256_file(Path(__file__)),
    }


def run_exp013_validation(
    dataset_dir: str | Path,
    development_result_path: str | Path,
    *,
    initial_capital: float = 10_000.0,
) -> dict:
    """Open 2022-2023 only if the frozen EXP-013 development gate passed."""
    return _run_adaptive_validation(
        dataset_dir,
        development_result_path,
        experiment_id="EXP-013",
        parameters=EXP013_PARAMETERS,
        config_id=EXP013_CONFIG_ID,
        strategy_description="causal regime-adaptive long-only breakout/mean-reversion EA",
        initial_capital=initial_capital,
    )


def run_exp014_validation(
    dataset_dir: str | Path,
    development_result_path: str | Path,
    *,
    initial_capital: float = 10_000.0,
) -> dict:
    """Open 2022-2023 only if the frozen EXP-014 development gate passed."""
    return _run_adaptive_validation(
        dataset_dir,
        development_result_path,
        experiment_id="EXP-014",
        parameters=EXP014_PARAMETERS,
        config_id=EXP014_CONFIG_ID,
        strategy_description="causal regime-adaptive long-only selective-trend breakout EA",
        initial_capital=initial_capital,
    )


def run_exp015_validation(
    dataset_dir: str | Path,
    development_result_path: str | Path,
    *,
    initial_capital: float = 10_000.0,
) -> dict:
    """Open 2022-2023 only if the frozen EXP-015 development gate passed."""
    return _run_adaptive_validation(
        dataset_dir,
        development_result_path,
        experiment_id="EXP-015",
        parameters=EXP015_PARAMETERS,
        config_id=EXP015_CONFIG_ID,
        strategy_description="causal regime-adaptive long-only fast-cycle trend breakout EA",
        initial_capital=initial_capital,
    )


def run_exp016_validation(
    dataset_dir: str | Path,
    development_result_path: str | Path,
    *,
    initial_capital: float = 10_000.0,
) -> dict:
    """Open 2022-2023 only if the frozen EXP-016 development gate passed."""
    return _run_adaptive_validation(
        dataset_dir,
        development_result_path,
        experiment_id="EXP-016",
        parameters=EXP016_PARAMETERS,
        config_id=EXP016_CONFIG_ID,
        strategy_description="causal long-only volatility-expansion breakout EA",
        initial_capital=initial_capital,
    )


def run_exp017_validation(
    dataset_dir: str | Path,
    development_result_path: str | Path,
    *,
    initial_capital: float = 10_000.0,
) -> dict:
    """Open ETHUSDT 2022-2023 only if EXP-017 development passed."""
    return _run_adaptive_validation(
        dataset_dir,
        development_result_path,
        experiment_id="EXP-017",
        parameters=EXP017_PARAMETERS,
        config_id=EXP017_CONFIG_ID,
        strategy_description="causal ETHUSDT transfer of the volatility-expansion breakout EA",
        symbol="ETHUSDT",
        instrument="ETHUSDT Spot",
        data_source="Binance Vision Spot monthly klines, ETHUSDT",
        initial_capital=initial_capital,
    )


def exp018(history, in_position, bars_held):
    if len(history) < 15:
        return None
    atr = fmean(_true_range_at(history, i) for i in range(len(history)-14, len(history)))
    close = history[-1].close
    move = close - history[-4].close
    if in_position:
        peak = max(b.close for b in history[-bars_held:])
        if bars_held >= 5 or move <= 0 or close <= peak - 2 * atr:
            return SignalDecision("SELL", "exp018_exit")
    elif atr > 0 and move > atr:
        return SignalDecision("BUY", "exp018_momentum", cash_fraction=min(.5, .005 * close / atr))
    return None


def exp019(history, in_position, bars_held):
    if not in_position and (
        len(history) < 200 or history[-1].close <= fmean(b.close for b in history[-200:])
    ):
        return None
    return exp018(history, in_position, bars_held)


def exp020_multiplier(closed):
    return 1 - .1 * sum(t.net_pnl < 0 for t in closed[-5:])


def exp022_multiplier(closed):
    capital = peak = 10000.0
    for trade in closed:
        capital += trade.net_pnl
        peak = max(peak, capital)
    return max(.25, 1 - (1 - capital / peak) / .10)


def run_trl011(root, development=None, *, regime=False, feedback=False, drawdown=False):
    if sum((regime, feedback, drawdown)) > 1:
        raise ValueError("only one frozen policy allowed")
    root = Path(root)
    years = range(2019, 2022)
    if development is not None:
        approved = None if regime else "1AF001BF7B57C5BC4F6616BC80B7C140AC0852DBC5C2051AE958C6EA803D9726"
        if feedback:
            approved = "50DD0C4BF0A26D732B750000FAF38DF4D29D97ACECB6AA00ED10478FA113C24B"
        if drawdown:
            approved = "25CC573F3CFA8BF4ACBEE35A050D2D8D0872BE5535982398B983F60855354D03"
        if _sha256_file(Path(development)).upper() != approved:
            raise ValueError("unapproved development selection")
        prior = json.loads(Path(development).read_text())
        if not prior["selected"] or prior["manifest"] != _sha256_file(root / "download_manifest.json") or prior["filters"] != _sha256_file(root / "exchange_filters_snapshot.json"):
            raise ValueError("inconsistent TRL-011 inputs")
        years = range(2022, 2024)
    data = load_binance_vision_klines(root, start_session=date(2018,1,1), end_session=date(years[-1],12,31))
    snapshot = root / "exchange_filters_snapshot.json"
    rules = load_binance_quantity_constraints(snapshot)
    out = dict(engine=_sha256_file(Path(__file__)), manifest=data.manifest_sha256,
               filters=_sha256_file(snapshot), scenarios={})
    for name, costs in EXP013_COSTS.items():
        annual = {}
        pnl = []
        for year in years:
            start, end = date(year,1,1), date(year,12,31)
            history = tuple(b for b in data.bars if b.session < start.isoformat())
            bars = tuple(b for b in data.bars if b.session.startswith(str(year)))
            args = dict(initial_capital=10000, costs=costs, constraints=rules)
            result = run_backtest(bars, **args, signal_history=history, signal_policy=exp019 if regime else exp018,
                                  cash_multiplier=exp022_multiplier if drawdown else exp020_multiplier if feedback else None)
            benchmark = run_buy_and_hold(bars, **args)
            row = annual[year] = {}
            for label, run in (("strategy", result), ("benchmark", benchmark)):
                if not _cash_accounting_reconciliation(run)["passed"] or run.rejected_orders:
                    raise ArithmeticError((year, name, label))
                row[label] = asdict(compute_window_metrics(run, start_session=start, end_session=end))
            row["trades"] = [asdict(t) for t in result.trades]
            pnl.extend(t.net_pnl for t in result.trades)
        losses = -fsum(v for v in pnl if v < 0)
        pf = fsum(v for v in pnl if v > 0) / losses if losses else None
        positive = sum(r["strategy"]["net_return_pct"] > 0 for r in annual.values())
        risk = all(r["strategy"]["max_drawdown_pct"] < min(25, r["benchmark"]["max_drawdown_pct"])
                   for r in annual.values())
        residual = fsum(pnl) - max(pnl, default=0)
        out["scenarios"][name] = dict(annual=annual, costs=asdict(costs), count=len(pnl),
            net=fsum(pnl), excluding_best=residual, pf=pf, positive=positive, risk=risk,
            passed=len(pnl)>=30 and residual>0 and pf is not None and pf>1 and positive*2>len(years) and risk)
    if regime or feedback or drawdown:
        phase = "development" if development is None else "validation"
        baseline = root / f"TRL-011-{phase}.json"
        expected = ("1AF001BF7B57C5BC4F6616BC80B7C140AC0852DBC5C2051AE958C6EA803D9726"
                    if development is None else "25B95D94BA266D737E2B42990EF74E0241DC471F36F1DEEBABA149B92DAD27C9")
        if _sha256_file(baseline).upper() != expected:
            raise ValueError("unexpected EXP-018 baseline")
        reference = json.loads(baseline.read_text())
        if any(out[k] != reference[k] for k in ("filters", "manifest")):
            raise ValueError("inconsistent baseline inputs")
        out.update(experiment="EXP-022" if drawdown else "EXP-020" if feedback else "EXP-019", phase=phase, baseline_sha256=expected)
        for name, scenario in out["scenarios"].items():
            if feedback or drawdown:
                original = reference["scenarios"][name]
                def dates(record):
                    return [(t["entry"]["fill_session"], t["exit"]["fill_session"])
                            for row in record["annual"].values() for t in row["trades"]]
                if dates(scenario) != dates(original):
                    raise ArithmeticError("adaptive sizing changed execution dates")
                def max_dd(record):
                    return max(r["strategy"]["max_drawdown_pct"] for r in record["annual"].values())
                scenario["dd_delta_pp"] = max_dd(scenario) - max_dd(original)
                scenario["net_delta"] = scenario["net"] - original["net"]
                scenario["passed"] &= scenario["dd_delta_pp"] < 0
                continue
            def worst(record):
                return min(row["strategy"]["net_return_pct"] for row in record["annual"].values())
            scenario["worst_delta_pp"] = worst(scenario) - worst(reference["scenarios"][name])
            scenario["passed"] &= scenario["worst_delta_pp"] >= 0
    out["selected"] = all(s["passed"] for s in out["scenarios"].values())
    return out


def main():
    parser = argparse.ArgumentParser(description="Run deterministic research with the existing engine.")
    parser.add_argument("--dataset-dir", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--experiment", choices=("EXP-001", "EXP-013", "EXP-014", "EXP-015", "EXP-016", "EXP-017", "TRL-003", "TRL-004", "TRL-005", "TRL-008-F", "TRL-009", "TRL-011", "TRL-012", "TRL-013"), default="EXP-001")
    parser.add_argument("--phase", choices=("development", "validation", "complete"), default="development")
    parser.add_argument("--development-results")
    args = parser.parse_args()
    if args.experiment in ("TRL-011", "TRL-012", "TRL-013"):
        if args.phase == "complete" or (args.phase == "validation") != bool(args.development_results) or Path(args.output).exists():
            parser.error("annual runs require separate phases and a new output file")
        result = run_trl011(args.dataset_dir, args.development_results, regime=args.experiment == "TRL-012",
                            feedback=args.experiment == "TRL-013")
    elif args.experiment == "EXP-001":
        if args.phase != "development" or args.development_results:
            parser.error("--phase and --development-results apply only to TRL-005")
        result = run_exp001(args.dataset_dir)
    elif args.experiment == "TRL-003":
        if args.phase != "development" or args.development_results:
            parser.error("--phase and --development-results apply only to TRL-005")
        result = run_trl003(args.dataset_dir)
    elif args.experiment == "TRL-004":
        if args.phase != "development" or args.development_results:
            parser.error("--phase and --development-results apply only to TRL-005")
        result = run_trl004(args.dataset_dir)
    elif args.experiment == "EXP-013":
        if args.phase == "development":
            if args.development_results:
                parser.error("EXP-013 development does not accept --development-results")
            result = run_exp013_development(args.dataset_dir)
        elif args.phase == "validation":
            if not args.development_results:
                parser.error("EXP-013 validation requires --development-results")
            result = run_exp013_validation(args.dataset_dir, args.development_results)
        else:
            parser.error("EXP-013 supports only separate development and validation phases")
    elif args.experiment == "EXP-014":
        if args.phase == "development":
            if args.development_results:
                parser.error("EXP-014 development does not accept --development-results")
            result = run_exp014_development(args.dataset_dir)
        elif args.phase == "validation":
            if not args.development_results:
                parser.error("EXP-014 validation requires --development-results")
            result = run_exp014_validation(args.dataset_dir, args.development_results)
        else:
            parser.error("EXP-014 supports only separate development and validation phases")
    elif args.experiment == "EXP-015":
        if args.phase == "development":
            if args.development_results:
                parser.error("EXP-015 development does not accept --development-results")
            result = run_exp015_development(args.dataset_dir)
        elif args.phase == "validation":
            if not args.development_results:
                parser.error("EXP-015 validation requires --development-results")
            result = run_exp015_validation(args.dataset_dir, args.development_results)
        else:
            parser.error("EXP-015 supports only separate development and validation phases")
    elif args.experiment == "EXP-016":
        if args.phase == "development":
            if args.development_results:
                parser.error("EXP-016 development does not accept --development-results")
            result = run_exp016_development(args.dataset_dir)
        elif args.phase == "validation":
            if not args.development_results:
                parser.error("EXP-016 validation requires --development-results")
            result = run_exp016_validation(args.dataset_dir, args.development_results)
        else:
            parser.error("EXP-016 supports only separate development and validation phases")
    elif args.experiment == "EXP-017":
        if args.phase == "development":
            if args.development_results:
                parser.error("EXP-017 development does not accept --development-results")
            result = run_exp017_development(args.dataset_dir)
        elif args.phase == "validation":
            if not args.development_results:
                parser.error("EXP-017 validation requires --development-results")
            result = run_exp017_validation(args.dataset_dir, args.development_results)
        else:
            parser.error("EXP-017 supports only separate development and validation phases")
    elif args.experiment == "TRL-005":
        result = run_trl005(
            args.dataset_dir, phase=args.phase, development_result_path=args.development_results
        )
    elif args.experiment == "TRL-009":
        if args.phase == "development":
            if args.development_results:
                parser.error("TRL-009 development does not accept --development-results")
            result = run_trl009_development(args.dataset_dir)
        elif args.phase == "validation":
            if not args.development_results:
                parser.error("TRL-009 validation requires --development-results")
            result = run_trl009_validation(args.dataset_dir, args.development_results)
        else:
            parser.error("TRL-009 supports only the separate development and validation phases")
    else:
        if args.phase == "development":
            if args.development_results:
                parser.error("TRL-008-F development does not accept --development-results")
            result = run_trl008f_development(args.dataset_dir)
        elif args.phase == "validation":
            if not args.development_results:
                parser.error("TRL-008-F validation requires --development-results")
            result = run_trl008f_validation(args.dataset_dir, args.development_results)
        else:
            parser.error("TRL-008-F supports only separate development and validation phases")
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Saved local {args.experiment} results to {output_path}")


if __name__ == "__main__":
    main()
