"""15M LAB | Python 3.10+, standard library. Synthetic inputs only.
python demo.py [full|gap|half|crypto]
"""
import hashlib
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

# 1. Fixed demonstration sessions. In production use an exchange calendar.
STEP = timedelta(minutes=15)
UTC = timezone.utc
def grid(mode):
    crypto = mode == "crypto"
    start = datetime(2025, 11, 28 if mode == "half" else 26,
                     0 if crypto else 14, 0 if crypto else 30, tzinfo=UTC)
    count = 96 if crypto else 14 if mode == "half" else 26
    return [start + i * STEP for i in range(count)]

# 2. Simulate a feed. In gap mode one row is absent and another is null.
def feed(mode):
    for i, ts in enumerate(grid(mode)):
        if mode == "gap" and i == 8:
            continue
        def price(j):
            return round(100 + .08*j + math.sin(j*.55) + .35*math.sin(j*1.7), 2)
        o, c = price(i), price(i+1)
        h = round(max(o,c) + .18 + .04*(i%4), 2)
        low = round(min(o,c) - .16 - .06*(i%3), 2)
        if mode == "gap" and i == 14:
            c = None
        yield ts, [o, h, low, c, 800 + (i*317)%1700]

# 3. Keep observation time distinct from the bar's end.
def validate(ts, values, observed):
    if len(values) != 5 or any(type(v) not in (float,int)
                               or not math.isfinite(v) for v in values):
        raise ValueError("NULL_OR_INVALID")
    o, h, low, c, volume = values
    if low <= 0 or low > min(o,c) or h < max(o,c) or volume < 0:
        raise ValueError("OHLCV_RANGE")
    if ts + STEP > observed:
        raise ValueError("UNFINISHED")
    return dict(symbol="DEMO", bar_start=ts.isoformat(),
                bar_end=(ts+STEP).isoformat(), available_at=observed.isoformat(),
                interval_seconds=900, open=o, high=h, low=low, close=c,
                volume=volume, source="SYNTHETIC", executable_quote=False)

# 4. Check for missing or invalid rows. Never forward-fill prices.
def collect(mode):
    expected = grid(mode)
    observed = expected[-1] + STEP + timedelta(hours=2)
    rows, rejected, seen = {}, [], set()
    for ts, values in feed(mode):
        if ts not in expected or ts in seen:
            raise ValueError("UNEXPECTED_OR_DUPLICATE_TIME")
        seen.add(ts)
        try:
            rows[ts] = validate(ts, values, observed)
        except ValueError as err:
            rejected.append([ts.isoformat(), str(err)])
    missing = [ts.isoformat() for ts in expected if ts not in rows]
    quality = dict(expected=len(expected), saved=len(rows), missing=missing,
                   rejected=rejected, status="PARTIAL" if missing else "COMPLETE")
    return list(rows.values()), quality

# 5. Local checksum exercise. Does not verify exchange prices.
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(mode):
    rows, quality = collect(mode)
    with TemporaryDirectory() as folder:
        file = Path(folder) / "bars.json"
        file.write_text(json.dumps(rows, sort_keys=True), encoding="utf-8")
        checksum = digest(file)
        copy = Path(folder) / "readback.json"
        copy.write_bytes(file.read_bytes())
        if digest(copy) != checksum:
            raise RuntimeError("HASH_MISMATCH")
        print(json.dumps(quality, indent=2))
        print("First bar:", rows[0])
        print("Local readback SHA256:", checksum)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv)>1 else "gap"
    if mode not in {"full","gap","half","crypto"}:
        raise SystemExit("Choose full, gap, half or crypto")
    run(mode)
