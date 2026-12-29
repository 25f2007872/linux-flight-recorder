import csv
import math
from datetime import datetime


samples = []
skipped_rows = 0

try:
    with open("process_history.csv", newline="") as history:
        for row in csv.reader(history):
            try:
                timestamp, pid_text, start_text, name, usage_text = row

                recorded_at = datetime.fromisoformat(timestamp)
                pid = int(pid_text)
                start_ticks = int(start_text)
                usage = float(usage_text)

                if recorded_at.utcoffset() is None:
                    raise ValueError("Timestamp needs a UTC offset")

                if pid <= 0 or start_ticks < 0:
                    raise ValueError("Invalid process identity")

                if not math.isfinite(usage) or usage < 0:
                    raise ValueError("Invalid process CPU percentage")

            except (ValueError, OverflowError):
                skipped_rows += 1
                continue

            samples.append({
                "timestamp": timestamp,
                "pid": pid,
                "start_ticks": start_ticks,
                "name": name,
                "usage": usage,
            })

except FileNotFoundError:
    raise SystemExit(
        "No process history found. Run process_sample.py --top first."
    )

if skipped_rows:
    print(f"Skipped invalid process rows: {skipped_rows}")

if samples:
    peak = max(samples, key=lambda sample: sample["usage"])

    print(f"Saved process readings: {len(samples)}")
    print(f"Highest recorded process CPU usage: {peak['usage']:.1f}%")
    print(f"Process: {peak['name']} (PID {peak['pid']})")
    print(f"Recorded at: {peak['timestamp']}")
else:
    print("No valid process readings found.")