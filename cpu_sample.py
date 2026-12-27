import time

def read_cpu_times():
    with open("/proc/stat") as file:
        fields = file.readline().split()

    counters = [int(value) for value in fields[1:9]]
    total = sum(counters)
    idle = counters[3] + counters[4]
    return total, idle

total_before, idle_before = read_cpu_times()
time.sleep(1)
total_after, idle_after = read_cpu_times()

total_change = total_after - total_before
idle_change = idle_after - idle_before

if total_change > 0:
    busy_change = total_change - idle_change
    cpu_usage = (busy_change / total_change) * 100
    print(f"CPU Usage: {cpu_usage:.1f}%")

else: 
    print("No CPU time elapsed. Run the sampler again.")
    