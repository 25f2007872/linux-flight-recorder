import csv

samples = []

try: 
    with open("process_history.csv", newline="") as history:
        for row in csv.reader(history):
            timestamp, pid, start_ticks, name, usage = row

            samples.append({
                "timestamp": timestamp,
                "pid": int(pid),
                "start_ticks": int(start_ticks),
                "name": name,
                "usage": float(usage),
            })
except FileNotFoundError:
    raise SystemExit("No process history found. Run process_sample.py --top first.")

if samples: 
    peak = max(samples, key=lambda sample: sample["usage"])

    print(f"Saved process readings: {len(samples)}")
    print(f"Highest recorded process CPU usage: {peak['usage']:.1f}%")
    print(f"Process: {peak['name']} (PID {peak['pid']})")
    print(f"Recorded at: {peak['timestamp']}")
else: 
    print("Process history is empty.")
    