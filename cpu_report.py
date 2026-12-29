import argparse
import csv
import math
from datetime import datetime, timedelta


parser = argparse.ArgumentParser(description="Summarize recorded CPU usage.")
parser.add_argument(
    "--threshold",
    type=float,
    default=80.0,
    help="CPU usage percentage to flag (default: 80)",
)
args = parser.parse_args()

if not 0 <= args.threshold <= 100:
    parser.error("--threshold must be between 0 and 100")


# Read and validate system CPU history.
samples = []
skipped_cpu_rows = 0

try:
    with open("cpu_history.csv", newline="") as history:
        for row in csv.reader(history):
            try:
                timestamp, usage_text = row
                recorded_at = datetime.fromisoformat(timestamp)
                usage = float(usage_text)

                if recorded_at.utcoffset() is None:
                    raise ValueError("Timestamp needs a UTC offset")

                if not math.isfinite(usage) or not 0 <= usage <= 100:
                    raise ValueError("Invalid system CPU percentage")

            except (ValueError, OverflowError):
                skipped_cpu_rows += 1
                continue

            samples.append((timestamp, usage))

except FileNotFoundError:
    parser.exit(1, "No CPU history found. Run the recorder first.\n")


# Read and validate process history.
processes_by_time = {}
skipped_process_rows = 0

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
                skipped_process_rows += 1
                continue

            processes_by_time.setdefault(timestamp, []).append(
                (pid, name, usage)
            )

except FileNotFoundError:
    pass


if skipped_cpu_rows:
    print(f"Skipped invalid CPU rows: {skipped_cpu_rows}")

if skipped_process_rows:
    print(f"Skipped invalid process rows: {skipped_process_rows}")


if not samples:
    print("No valid samples recorded yet.")
    raise SystemExit(0)


# Print the overall summary.
average = sum(usage for timestamp, usage in samples) / len(samples)
peak_time, peak_usage = max(samples, key=lambda sample: sample[1])

print(f"Samples: {len(samples)}")
print(f"Average CPU usage: {average:.1f}%")
print(f"Peak CPU usage: {peak_usage:.1f}%")
print(f"Peak recorded at: {peak_time}")

high_samples = [
    (timestamp, usage)
    for timestamp, usage in samples
    if usage >= args.threshold
]

print(
    f"Samples at or above {args.threshold:.1f}%: "
    f"{len(high_samples)}"
)

for timestamp, usage in high_samples:
    print(f"  {timestamp} - {usage:.1f}%")


# Collect runs of at least three high readings.
incidents = []
current_run = []
previous_time = None

for timestamp, usage in samples:
    current_time = datetime.fromisoformat(timestamp)

    if previous_time is not None:
        gap = (current_time - previous_time).total_seconds()

        if gap <= 0 or gap > 2:
            if len(current_run) >= 3:
                incidents.append(current_run)

            current_run = []

    if usage >= args.threshold:
        current_run.append((timestamp, usage))
    else:
        if len(current_run) >= 3:
            incidents.append(current_run)

        current_run = []

    previous_time = current_time

if len(current_run) >= 3:
    incidents.append(current_run)


# Print each incident and its surrounding readings.
print(f"\nSustained incidents: {len(incidents)}")

for number, incident in enumerate(incidents, start=1):
    start = incident[0][0]
    last_high = incident[-1][0]
    peak_time, peak_usage = max(
        incident,
        key=lambda sample: sample[1],
    )

    print(f"\nIncident {number}")
    print(f"  Start: {start}")
    print(f"  Last high reading: {last_high}")
    print(f"  High readings: {len(incident)}")
    print(f"  Peak system CPU: {peak_usage:.1f}% at {peak_time}")

    matching = processes_by_time.get(peak_time, [])

    if matching:
        print("  Processes at the peak:")

        for pid, name, usage in matching:
            print(f"    PID {pid} | {name} | {usage:.1f}% CPU")
    else:
        print("  No process readings saved for the peak timestamp.")

    start_time = datetime.fromisoformat(start)
    last_high_time = datetime.fromisoformat(last_high)
    window_start = start_time - timedelta(seconds=5)
    window_end = last_high_time + timedelta(seconds=5)

    print("  CPU timeline (up to 5 seconds before and after):")

    for sample_time, sample_usage in samples:
        sample_datetime = datetime.fromisoformat(sample_time)

        if window_start <= sample_datetime <= window_end:
            if sample_datetime < start_time:
                phase = "before"
            elif sample_datetime > last_high_time:
                phase = "after"
            else:
                phase = "incident"

            print(
                f"    {sample_time} | "
                f"{sample_usage:5.1f}% | {phase}"
            )