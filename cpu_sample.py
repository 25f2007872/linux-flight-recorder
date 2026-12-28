import time
from datetime import datetime

def read_cpu_times():
    with open("/proc/stat") as file:
        fields = file.readline().split()

    counters = [int(value) for value in fields[1:9]]
    total = sum(counters)
    idle = counters[3] + counters[4]
    return total, idle

if __name__ == "__main__":
    total_before, idle_before = read_cpu_times()

    try: 
        while True:
            time.sleep(1)
            total_after, idle_after = read_cpu_times()

            total_change = total_after - total_before
            idle_change = idle_after - idle_before

            if total_change > 0:
                busy_change = total_change - idle_change
                cpu_usage = (busy_change / total_change) * 100
                timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
                print(f"{timestamp} CPU usage: {cpu_usage:.1f}\n")

                with open("cpu_history.csv", "a") as history:
                    history.write(f"{timestamp},{cpu_usage:.1f}\n")
                    

            total_before, idle_before = total_after, idle_after

    except KeyboardInterrupt:
        print("\nCPU monitoring stopped.")
