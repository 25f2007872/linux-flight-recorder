import csv
samples = []

with open('cpu_history.csv', newline="") as history:
    reader = csv.reader(history)
    
    for row in reader:
        timestamp = row[0]
        usage = float(row[1])
        samples.append((timestamp, usage))

if samples: 
    average = sum(usage for timestamp, usage in samples) / len(samples)
    peak = max(samples, key=lambda sample: sample[1])

    print(f"Samples: {len(samples)}")
    print(f"Average CPU usage: {average:.1f}%")
    print(f"Peak CPU usage: {peak[1]:.1f}%")
    print(f"Peak recorded at: {peak[0]}")

else: 
    print("No samples recorded yet.")
    