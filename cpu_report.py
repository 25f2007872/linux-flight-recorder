import argparse
import csv
from datetime import datetime

parser = argparse.ArgumentParser(description="Summarize recorded CPU usage.")
parser.add_argument(
    "--threshold", type=float, default=80.0, help="CPU usage percentage to flag (default: 80)",
)
args = parser.parse_args()

if not 0 <= args.threshold <= 100:
    parser.error("Threshold must be between 0 and 100.")

samples = []

with open('cpu_history.csv', 
          newline="") as history:
    reader = csv.reader(history)
    
    for row in reader:
        timestamp = row[0]
        usage = float(row[1])
        samples.append((timestamp, usage))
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
    peak = max(samples, key=lambda sample: sample[1])

    print(f"Samples: {len(samples)}")
    print(f"Average CPU usage: {average:.1f}%")
    print(f"Peak CPU usage: {peak[1]:.1f}%")
    print(f"Peak recorded at: {peak[0]}")

    high_samples = [
        (timestamp, usage)
        for timestamp, usage in samples
        if usage >= args.threshold
    ]

    print(f"Samples at or above {args.threshold:.1f}%: {len(high_samples)}")
    for timestamp, usage in high_samples:
        print(f"  {timestamp} - {usage:.1f}%")

    consecutive = 0
    previous_time = None

    for timestamp, usage in samples:
        current_time = datetime.fromisoformat(timestamp)

        if previous_time is not None:
            gap = (current_time - previous_time).total_seconds()

            if gap <= 0 or gap > 2:
                consecutive = 0

        if usage >= args.threshold:
            consecutive += 1
        else: 
            consecutive = 0

        if consecutive == 3:
            print(f"Sustained spike detected at: {timestamp}")

            matching = processes_by_time.get(timestamp, [])
            if matching:
                for pid, name, usage in matching:
                    print(f" PID {pid} | {name} | {usage:.1f}% CPU")
            
            else:
                print(" No process readings saved for this timestamp.")
        previous_time = current_time
else: 
    print("No samples recorded yet.")
    