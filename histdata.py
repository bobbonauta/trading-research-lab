"""Minimal HistData EURUSD M1 reader and complete UTC candle aggregation.

This module does not implement FX order execution or a Forex backtest model.
"""
from __future__ import annotations

import csv
import io
import zipfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Sequence

EST_FIXED = timezone(-timedelta(hours=5), name="EST")
UTC = timezone.utc


@dataclass(frozen=True)
class HistDataBar:
    """A provider M1 Bid bar, timestamped at its open in UTC.

    The source's Volume field is deliberately not retained as market volume.
    """

    timestamp_utc: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal


def parse_histdata_m1_row(row: Sequence[str], *, source: str = "HistData") -> HistDataBar:
    """Parse one official HistData Generic ASCII or MetaTrader M1 Bid row.

    Both published formats contain the same OHLC Bid fields. Their naive source
    timestamps use fixed EST (UTC-05:00), without daylight-saving adjustment.
    """
    fields = [field.strip() for field in row]
    if len(fields) == 6:
        timestamp_text = fields[0]
        try:
            source_time = datetime.strptime(timestamp_text, "%Y%m%d %H%M%S")
        except ValueError as exc:
            raise ValueError(f"{source}: invalid EST timestamp") from exc
        if source_time.strftime("%Y%m%d %H%M%S") != timestamp_text or source_time.second != 0:
            raise ValueError(f"{source}: timestamp must be a canonical minute boundary")
        price_fields, volume_field = fields[1:5], fields[5]
    elif len(fields) == 7:
        timestamp_text = f"{fields[0]} {fields[1]}"
        try:
            source_time = datetime.strptime(timestamp_text, "%Y.%m.%d %H:%M")
        except ValueError as exc:
            raise ValueError(f"{source}: invalid EST timestamp") from exc
        if source_time.strftime("%Y.%m.%d %H:%M") != timestamp_text:
            raise ValueError(f"{source}: timestamp must be canonical YYYY.MM.DD HH:MM")
        price_fields, volume_field = fields[2:6], fields[6]
    else:
        raise ValueError(
            f"{source}: expected 6 Generic ASCII or 7 MetaTrader fields, found {len(fields)}"
        )

    try:
        open_price, high, low, close = (Decimal(value) for value in price_fields)
        reported_volume = Decimal(volume_field)
    except InvalidOperation as exc:
        raise ValueError(f"{source}: malformed numeric field") from exc
    prices = (open_price, high, low, close)
    if any(not value.is_finite() or value <= 0 for value in prices):
        raise ValueError(f"{source}: OHLC prices must be finite and positive")
    if high < max(open_price, close) or low > min(open_price, close) or high < low:
        raise ValueError(f"{source}: inconsistent OHLC values")
    if not reported_volume.is_finite() or reported_volume < 0:
        raise ValueError(f"{source}: invalid provider Volume field")

    timestamp_utc = source_time.replace(tzinfo=EST_FIXED).astimezone(UTC)
    return HistDataBar(timestamp_utc, open_price, high, low, close)

def load_histdata_m1_month_from_zip(
    archive_path: str | Path, *, year: int, month: int
) -> tuple[HistDataBar, ...]:
    """Read one month from an annual official HistData ASCII or MetaTrader ZIP.

    Exact duplicate source rows are discarded in memory. Conflicting duplicate
    timestamps and unique out-of-order rows are rejected. The source ZIP is never
    changed.
    """
    if not 1 <= month <= 12:
        raise ValueError("month must be between 1 and 12")
    if year < 1 or year > 9999:
        raise ValueError("year must be a four-digit calendar year")

    expected_ascii = f"DAT_ASCII_EURUSD_M1_{year:04d}.csv"
    expected_metatrader = f"DAT_MT_EURUSD_M1_{year:04d}.csv"
    bars: list[HistDataBar] = []
    try:
        with zipfile.ZipFile(archive_path) as archive:
            csv_names = [name for name in archive.namelist() if name.lower().endswith(".csv")]
            if len(csv_names) != 1 or csv_names[0] not in (expected_ascii, expected_metatrader):
                raise ValueError(
                    f"expected exactly one annual CSV named {expected_ascii} or {expected_metatrader}"
                )
            csv_name = csv_names[0]
            delimiter = ";" if csv_name == expected_ascii else ","
            prefix = f"{year:04d}{month:02d}" if delimiter == ";" else (
                f"{year:04d}.{month:02d}."
            )
            seen_rows: dict[datetime, tuple[str, ...]] = {}
            previous_timestamp: datetime | None = None
            with archive.open(csv_name, "r") as binary:
                reader = csv.reader(
                    io.TextIOWrapper(binary, encoding="utf-8-sig", newline=""),
                    delimiter=delimiter,
                )
                for row_number, row in enumerate(reader, 1):
                    if not row or not row[0].strip().startswith(prefix):
                        continue
                    bar = parse_histdata_m1_row(row, source=f"{csv_name}:{row_number}")
                    source_time = bar.timestamp_utc.astimezone(EST_FIXED)
                    if source_time.year != year or source_time.month != month:
                        continue
                    normalized_row = tuple(field.strip() for field in row)
                    prior_row = seen_rows.get(bar.timestamp_utc)
                    if prior_row is not None:
                        if prior_row == normalized_row:
                            continue
                        raise ValueError(
                            f"{csv_name}:{row_number}: conflicting duplicate timestamp"
                        )
                    if previous_timestamp is not None and bar.timestamp_utc < previous_timestamp:
                        raise ValueError(
                            f"{csv_name}:{row_number}: unique timestamps must be strictly increasing"
                        )
                    seen_rows[bar.timestamp_utc] = normalized_row
                    previous_timestamp = bar.timestamp_utc
                    bars.append(bar)
    except (OSError, zipfile.BadZipFile, UnicodeError) as exc:
        raise ValueError(f"cannot read HistData archive: {archive_path}") from exc
    if not bars:
        raise ValueError(f"archive contains no rows for {year:04d}-{month:02d} EST")
    return tuple(bars)


def load_histdata_m1_year_from_zip(
    archive_path: str | Path, *, year: int
) -> tuple[HistDataBar, ...]:
    """Read and validate one complete annual ASCII or MetaTrader archive."""
    if year < 1 or year > 9999:
        raise ValueError("year must be a four-digit calendar year")

    expected_ascii = f"DAT_ASCII_EURUSD_M1_{year:04d}.csv"
    expected_metatrader = f"DAT_MT_EURUSD_M1_{year:04d}.csv"
    bars: list[HistDataBar] = []
    try:
        with zipfile.ZipFile(archive_path) as archive:
            csv_names = [name for name in archive.namelist() if name.lower().endswith(".csv")]
            if len(csv_names) != 1 or csv_names[0] not in (expected_ascii, expected_metatrader):
                raise ValueError(
                    f"expected exactly one annual CSV named {expected_ascii} or {expected_metatrader}"
                )
            csv_name = csv_names[0]
            delimiter = ";" if csv_name == expected_ascii else ","
            seen_rows: dict[datetime, tuple[str, ...]] = {}
            previous_timestamp: datetime | None = None
            with archive.open(csv_name, "r") as binary:
                reader = csv.reader(
                    io.TextIOWrapper(binary, encoding="utf-8-sig", newline=""),
                    delimiter=delimiter,
                )
                for row_number, row in enumerate(reader, 1):
                    if not row:
                        continue
                    bar = parse_histdata_m1_row(row, source=f"{csv_name}:{row_number}")
                    source_time = bar.timestamp_utc.astimezone(EST_FIXED)
                    if source_time.year != year:
                        raise ValueError(f"{csv_name}:{row_number}: timestamp outside requested year")
                    normalized_row = tuple(field.strip() for field in row)
                    prior_row = seen_rows.get(bar.timestamp_utc)
                    if prior_row is not None:
                        if prior_row == normalized_row:
                            continue
                        raise ValueError(
                            f"{csv_name}:{row_number}: conflicting duplicate timestamp"
                        )
                    if previous_timestamp is not None and bar.timestamp_utc < previous_timestamp:
                        raise ValueError(
                            f"{csv_name}:{row_number}: unique timestamps must be strictly increasing"
                        )
                    seen_rows[bar.timestamp_utc] = normalized_row
                    previous_timestamp = bar.timestamp_utc
                    bars.append(bar)
    except (OSError, zipfile.BadZipFile, UnicodeError) as exc:
        raise ValueError(f"cannot read HistData archive: {archive_path}") from exc
    if not bars:
        raise ValueError(f"archive contains no rows for {year:04d}")
    return tuple(bars)


def _validate_bar(bar: HistDataBar) -> datetime:
    if not isinstance(bar, HistDataBar):
        raise ValueError("all input values must be HistDataBar instances")
    timestamp = bar.timestamp_utc
    if not isinstance(timestamp, datetime) or timestamp.tzinfo is None or timestamp.utcoffset() != timedelta(0):
        raise ValueError("bar timestamp must be timezone-aware UTC")
    timestamp = timestamp.astimezone(UTC)
    if timestamp.second or timestamp.microsecond:
        raise ValueError("M1 bar timestamp must be aligned to a whole minute")
    prices = (bar.open, bar.high, bar.low, bar.close)
    if any(not isinstance(value, Decimal) or not value.is_finite() or value <= 0 for value in prices):
        raise ValueError("bar OHLC prices must be finite positive Decimal values")
    if bar.high < max(bar.open, bar.close) or bar.low > min(bar.open, bar.close) or bar.high < bar.low:
        raise ValueError("bar has inconsistent OHLC values")
    return timestamp


def aggregate_histdata_m1(
    bars: Sequence[HistDataBar], *, hours: int
) -> tuple[HistDataBar, ...]:
    """Aggregate complete H1 or H4 UTC buckets; omit gaps and partial buckets.

    Returned timestamps are candle opens. They do not define order fill times.
    """
    if hours not in (1, 4):
        raise ValueError("hours must be 1 or 4")
    buckets: dict[datetime, list[HistDataBar]] = {}
    previous: datetime | None = None
    for bar in bars:
        timestamp = _validate_bar(bar)
        if previous is not None and timestamp <= previous:
            raise ValueError("M1 timestamps must be strictly increasing and unique")
        previous = timestamp
        bucket_hour = timestamp.hour // hours * hours
        bucket_start = timestamp.replace(hour=bucket_hour, minute=0)
        buckets.setdefault(bucket_start, []).append(bar)

    result: list[HistDataBar] = []
    expected_minutes = hours * 60
    for bucket_start, members in buckets.items():
        if len(members) != expected_minutes:
            continue
        if any(
            member.timestamp_utc.astimezone(UTC) != bucket_start + timedelta(minutes=index)
            for index, member in enumerate(members)
        ):
            continue
        result.append(
            HistDataBar(
                bucket_start,
                members[0].open,
                max(member.high for member in members),
                min(member.low for member in members),
                members[-1].close,
            )
        )
    return tuple(result)
