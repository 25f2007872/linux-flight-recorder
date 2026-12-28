import argparse
import os
import time
from pathlib import Path
import csv
from datetime import datetime
from cpu_sample import read_cpu_times

def read_process_times(pid):
    with open(f"/proc/{pid}/stat") as file:
        stat = file.read()

    name_start = stat.index("(")
    name_end = stat.rindex(")")

    name = stat[name_start + 1:name_end]
    fields = stat[name_end +1:].split()

    total_ticks = int(fields[11]) + int(fields[12])
    start_ticks = int(fields[19])

    return name, total_ticks, start_ticks
def list_pids():
    pids = []

    for entry in Path("/proc").iterdir():
        if entry.name.isdigit():
            pids.append(int(entry.name))

    return sorted(pids)


def read_process_snapshot():
    snapshot = {}

    for pid in list_pids():
        try:
            name, total_ticks, start_ticks = read_process_times(pid)

        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue

        snapshot[pid] = {
            "name": name,
            "total_ticks": total_ticks,
            "start_ticks": start_ticks,
            "sampled_at": time.monotonic(),
        }
    return snapshot
def show_top_processes():
    total_before, idle_before = read_cpu_times()
    before = read_process_snapshot()

    time.sleep(1)

    after = read_process_snapshot()
    total_after, idle_after = read_cpu_times()

    total_change = total_after - total_before
    idle_change = idle_after - idle_before

    if total_change > 0:
        system_usage = (total_change - idle_change) / total_change * 100
        print(f"System CPU usage: {system_usage:.1f}%")


    ticks_per_second = os.sysconf("SC_CLK_TCK")
    results = []

    for pid, current in after.items():
        previous = before.get(pid)

        if previous is None: 
            continue

        if current["start_ticks"] != previous["start_ticks"]:
            continue

        elapsed = current["sampled_at"] - previous["sampled_at"]
        tick_change = current["total_ticks"] - previous["total_ticks"]

        if elapsed <= 0 or tick_change < 0:
            continue

        usage = (tick_change / ticks_per_second) / elapsed * 100
        results.append((pid, current["name"], usage))

    results.sort(key=lambda process: process[2], reverse=True)

    print(f"{'PID':>8} {'Name':<24} {'CPU %':>8}")
    for pid, name, usage in results[:5]:
        print(f"{pid:>8} {name:<24} {usage:>8.1f}")

    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")

    if total_change > 0:
        with open("cpu_history.csv", "a", newline="") as history:
            writer = csv.writer(history)
            writer.writerow([timestamp, f"{system_usage:.1f}"])
            
    with open("process_history.csv", "a", newline="") as history:
        writer = csv.writer(history)

        for pid, name, usage in results[:5]:
            writer.writerow([
                timestamp,
                pid,
                after[pid]["start_ticks"],
                name,
                f"{usage:.1f}",
            ])

def show_process(pid):
    ticks_per_second = os.sysconf("SC_CLK_TCK")

    try: 
        name, ticks_before, start_before = read_process_times(pid)
        time_before = time.monotonic()

        time.sleep(1)

        name, ticks_after, start_after = read_process_times(pid)
        time_after = time.monotonic()

    except (FileNotFoundError, ProcessLookupError, PermissionError) as error:
        parser.exit(1, f"Cannot sample process {pid}: {error}\n")

    if start_before != start_after:
        parser.exit(1, "The PID was reused by a different process. Try again.\n")

    elapsed = time_after - time_before
    cpu_seconds = (ticks_after - ticks_before) / ticks_per_second
    cpu_usage = cpu_seconds / elapsed * 100

    print(f"PID: {pid}")
    print(f"Name; {name}")
    print(f"CPU usage: {cpu_usage:.1f}%")

parser = argparse.ArgumentParser(description="Measure process CPU usage.")

mode = parser.add_mutually_exclusive_group(required=True)
mode.add_argument("--top", action="store_true", help="Show the five busiest processes")
mode.add_argument("--pid", type=int, help="Measure one process by PID")

parser.add_argument(
    "--watch", action="store_true", help="Repeat top-process sampling until Ctrl+C",
)

args = parser.parse_args()

if args.watch and not args.top:
    partser.error("--watch requires --top")

if args.top:
    try: 
        while True:
            show_top_processes()

            if not args.watch:
                break
    
    except KeyboardInterrupt:
        print("\nProcess monitoring stopped.")
else:
    if args.pid <= 0:
        parser.error("--pid must be positive")
    
    show_process(args.pid)