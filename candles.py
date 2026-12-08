"""Private BTC perpetual candle history. Run `python -B candles.py` to refresh.

load('15m' | '1d') reads only the last committed cache (empty before bootstrap).
Rows use UTC opening timestamps in seconds; exchange request/response times use ms.
"""
import fcntl
import json
import math
import os
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'hl_whale_data' / 'candles'
SECONDS = {'15m': 900, '1d': 86400}
INFO = 'https://api.hyperliquid.xyz/info'
LIMIT = 5000  # candleSnapshot retention, per Hyperliquid Info endpoint docs


def _step(interval):
    if interval not in SECONDS:
        raise ValueError('expected 15m or 1d')
    return SECONDS[interval]


def _ohlc(values):
    if any(type(x) not in (str, float, int) for x in values):
        raise ValueError('invalid OHLC type')
    o, h, l, c = map(float, values)
    if not (all(map(math.isfinite, (o, h, l, c))) and 0 < l <= min(o, c) <= max(o, c) <= h):
        raise ValueError('invalid OHLC range')
    return [o, h, l, c]


def load(interval):
    """Read sorted unique [epoch seconds, open, high, low, close]; no network I/O."""
    step = _step(interval)
    try:
        with (ROOT / f'{interval}.json').open() as stream:
            rows = json.load(stream)
    except FileNotFoundError:
        return []
    if not isinstance(rows, list):
        raise ValueError('invalid candle cache')
    previous = -1
    now = int(time.time())
    for row in rows:
        if not isinstance(row, list) or len(row) != 5:
            raise ValueError('invalid cached row')
        t = row[0]
        if type(t) is not int or t <= previous or t % step or t + step > now:
            raise ValueError('invalid cached opening time')
        row[1:] = _ohlc(row[1:])
        previous = t
    return rows


def _snapshot(interval, start, boundary):
    step = SECONDS[interval]
    query = {'type': 'candleSnapshot', 'req': {'coin': 'BTC', 'interval': interval,
             'startTime': start*1000, 'endTime': boundary*1000-1}}
    request = urllib.request.Request(INFO, data=json.dumps(query).encode(),
                                     headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=30) as stream:
        batch = json.load(stream)
    if not isinstance(batch, list):
        raise ValueError('expected a candle list')
    fresh = {}
    for item in batch:
        if not isinstance(item, dict) or item.get('s') != 'BTC' or item.get('i') != interval:
            raise ValueError('unexpected instrument or interval')
        t, end = item.get('t'), item.get('T')
        if (type(t) is not int or t % (step*1000) or type(end) is not int
                or end != t + step*1000-1 or t < start*1000):
            raise ValueError('invalid exchange candle times')
        t //= 1000
        if t >= boundary:
            continue  # never trust an in-progress bar, even if the server includes it
        row = [t, *_ohlc([item.get(k) for k in 'ohlc'])]
        if t in fresh and row != fresh[t]:
            raise ValueError('conflicting duplicates in snapshot')
        fresh[t] = row
    if boundary-step not in fresh:
        raise ValueError('response missing latest closed candle')
    return fresh


def _save(path, rows):
    # Same-directory replace: readers see the complete old or complete new file.
    with tempfile.NamedTemporaryFile(mode='w', dir=ROOT, delete=False) as out:
        tmp = Path(out.name)
        try:
            json.dump(rows, out, allow_nan=False, separators=(',', ':'))
            out.flush()
            os.fsync(out.fileno())
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
    directory = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def refresh(interval):
    """Bootstrap from epoch or overlap the last cached bar; never trim older history."""
    step = _step(interval)
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (ROOT / f'{interval}.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        old = load(interval)
        boundary = int(time.time()) // step * step
        start = old[-1][0] if old else 0
        fresh = _snapshot(interval, start, boundary)
        if old:
            # Unrecoverable downtime beyond exchange retention is preserved as a gap.
            recoverable = max(start, boundary - LIMIT*step)
            if any(t not in fresh for t in range(recoverable, boundary, step)):
                raise ValueError('incomplete incremental response')
        merged = {row[0]: row for row in old}
        merged.update(fresh)
        rows = [merged[t] for t in sorted(merged)]
        if rows != old:
            _save(ROOT / f'{interval}.json', rows)
        return rows


def main():
    status = 0
    for interval, step in SECONDS.items():
        try:
            rows = refresh(interval)
            first, last = rows[0][0], rows[-1][0]
            missing = (last-first)//step + 1 - len(rows)
            dates = [datetime.fromtimestamp(t, timezone.utc).isoformat() for t in (first, last)]
            print(f'{interval}: {len(rows)} closed; opens {dates[0]} to {dates[1]}; missing slots: {missing}')
        except Exception as exc:
            print(f'{interval}: {type(exc).__name__}: {exc}', file=sys.stderr)
            status = 1
    return status


if __name__ == '__main__':
    sys.exit(main())
