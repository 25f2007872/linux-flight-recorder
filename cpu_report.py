import argparse
import csv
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


# Read system CPU history.
samples = []

try:
    with open("cpu_history.csv", newline="") as history:
        for row in csv.reader(history):
            timestamp, usage = row
            samples.append((timestamp, float(usage)))
except FileNotFoundError:
    parser.exit(1, "No CPU history found. Run the recorder first.\n")


# Group saved process readings by timestamp.
processes_by_time = {}

try:
    with open("process_history.csv", newline="") as history:
        for row in csv.reader(history):
            timestamp, pid, start_ticks, name, usage = row

            processes_by_time.setdefault(timestamp, []).append(
                (int(pid), name, float(usage))
            )
except FileNotFoundError:
    pass


if samples:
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

        # Close the current run if timestamps break continuity.
        if previous_time is not None:
            gap = (current_time - previous_time).total_seconds()

            if gap <= 0 or gap > 2:
                if len(current_run) >= 3:
                    incidents.append(current_run)

                current_run = []

        # Extend the run or close it on a low reading.
        if usage >= args.threshold:
            current_run.append((timestamp, usage))
        else:
            if len(current_run) >= 3:
                incidents.append(current_run)

            current_run = []

        previous_time = current_time

    # Include a qualifying run that reaches the end of the file.
    if len(current_run) >= 3:
        incidents.append(current_run)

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
        
        window_start = datetime.fromisoformat(start) - timedelta(seconds=5)
        window_end = datetime.fromisoformat(last_high) + timedelta(seconds=5)

        print("  CPU timeline (up to 5 seconds before and after):")

        for sample_time, sample_usage in samples:
            sample_datetime = datetime.fromisoformat(sample_time)

            if window_start <= sample_datetime <= window_end:
                if sample_datetime < datetime.fromisoformat(start):
                    phase = "before"
                elif sample_datetime > datetime.fromisoformat(last_high):
                    phase = "after"
                else:
                    phase = "incident"
                
                print(
                    f"  {sample_time} | "
                    f"{sample_usage:5.1f}% | {phase}"
                )

else:
    print("No samples recorded yet.")