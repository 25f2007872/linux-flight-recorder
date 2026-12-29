# Linux Flight Recorder

A Linux command-line tool that records system CPU usage and the busiest
processes, helping you investigate CPU spikes after a process has exited.

Built as a learn-by-doing Linux club project using Python, `/proc`, CSV,
and systemd.

## Features

- Sample system CPU usage from `/proc/stat`.
- Measure CPU usage for a selected PID.
- Rank and record the five busiest readable processes.
- Record continuously until stopped.
- Report average and peak system CPU usage.
- Group sustained high readings into incidents.
- Show saved processes at each incident's peak.
- Display CPU readings up to five seconds before and after an incident.
- Run in the background as a systemd user service.
- Skip and count invalid history rows in `cpu_report.py`.

## Requirements

- Linux with `/proc` mounted
- Python 3
- Git for cloning the repository
- systemd for the optional background service

The scripts use Python's standard library. No pip packages are required.

Developed on an ARM64 Ubuntu VM running in Parallels.

## Setup

```bash
mkdir -p ~/projects
cd ~/projects
git clone https://github.com/25f2007872/linux-flight-recorder.git
cd linux-flight-recorder
```

Run the following commands from the project directory. History files
are read and written relative to the current working directory.

## Record CPU activity

Record system CPU usage continuously:

```bash
python3 cpu_sample.py
```

Show and save one sample of the five busiest processes, along with
system CPU usage:

```bash
python3 process_sample.py --top
```

Repeat combined system and process recording:

```bash
python3 process_sample.py --top --watch
```

Press Ctrl+C to stop foreground recording.

Measure the current shell's CPU usage:

```bash
python3 process_sample.py --pid $$
```

Use one recorder at a time. Both `cpu_sample.py` and the combined
`--top` recorder append system readings to `cpu_history.csv`.

## Investigate saved history

Report system CPU incidents using a 30% threshold:

```bash
python3 cpu_report.py --threshold 30
```

The default threshold is 80%:

```bash
python3 cpu_report.py
```

An incident requires at least three consecutive readings at or above
the threshold. A timestamp gap greater than two seconds, a repeated
timestamp, or a backward timestamp breaks the run.

Each incident report includes:

- First and last high-reading timestamps
- Number of high readings
- Peak system CPU usage
- Saved process readings at the peak timestamp, when available
- A surrounding CPU timeline

Report the highest saved process CPU reading:

```bash
python3 process_report.py
```

## Understand the percentages

System CPU usage measures the combined capacity of the VM or machine.

Process CPU usage uses one logical CPU as 100%. A process using
multiple CPUs can exceed 100%. Small timing and tick-rounding effects
can also produce readings slightly above 100% for a busy single thread.

For example, one fully occupied logical CPU on a two-CPU VM contributes
approximately 50% system CPU usage.

## Run as a background service

The supplied user service expects the project at:

```text
~/projects/linux-flight-recorder
```

It uses `/usr/bin/python3`. Adjust `WorkingDirectory` and `ExecStart`
in the service file if your installation differs.

Stop any foreground recorder before starting the service.

Install and start:

```bash
mkdir -p ~/.config/systemd/user
cp linux-flight-recorder.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user start linux-flight-recorder
```

Check status:

```bash
systemctl --user status linux-flight-recorder --no-pager
```

Stop recording:

```bash
systemctl --user stop linux-flight-recorder
```

View diagnostic messages:

```bash
journalctl --user -u linux-flight-recorder -n 30 --no-pager
```

The service writes history in the project directory. Routine table
output is discarded, and errors go to the journal.

The installation commands start the service manually. They do not
enable automatic startup.

## Demo: investigate a process after it exits

1. Start recording in terminal 1:

   ```bash
   python3 process_sample.py --top --watch
   ```

2. In terminal 2, run this CPU workload. It stops after approximately
   15 seconds:

   ```bash
   python3 -c 'import time; end = time.monotonic() + 15
   while time.monotonic() < end: pass'
   ```

3. Wait for the workload to finish. Leave the recorder running for
   another five seconds, then stop it with Ctrl+C.

4. Generate the report:

   ```bash
   python3 cpu_report.py --threshold 30
   ```

On a lightly loaded two-CPU VM, the workload should usually produce
a sustained incident above 30%. Adjust the threshold for machines
with more logical CPUs.

The saved process readings should include the busy `python3` process,
even though it has finished.

## Files

| File | Purpose |
|---|---|
| `cpu_sample.py` | System CPU sampler and reusable counter-reading function |
| `process_sample.py` | Single-PID measurement and combined top-process recording |
| `cpu_report.py` | System summary, incident detection, and incident timelines |
| `process_report.py` | Highest saved process CPU reading |
| `linux-flight-recorder.service` | Background user service |
| `cpu_history.csv` | Generated system CPU history |
| `process_history.csv` | Generated top-process history |

Generated history files stay local through `.gitignore`.

## Current limitations

- Monitoring currently covers CPU activity.
- Only the five busiest readable processes are saved per interval.
- Processes must be readable in both snapshots to receive a CPU
  percentage. Very short-lived processes may be missed.
- System and process measurements cover approximately the same interval.
- Timestamp matching uses second-resolution timestamps and assumes
  a single recorder.
- Process start ticks help detect PID reuse within the same boot.
  History does not yet include a boot identifier.
- CSV files grow until managed manually.
- The two history files are written separately. A live report may see
  a system reading before its matching process rows are available.
- Reports summarize sampled evidence. A process listed at a peak is
  evidence of activity during that interval.
- The last high-reading timestamp identifies the last observed high
  sample. It does not establish the exact time an incident ended.
- `cpu_report.py` validates row fields. `process_report.py` currently
  expects valid process-history rows.

## Learning milestones completed

- [x] Read system CPU counters and calculate interval usage.
- [x] Save timestamped CPU history.
- [x] Detect sustained high CPU activity with timestamp-gap checks.
- [x] Measure and rank per-process CPU usage.
- [x] Preserve process readings after processes exit.
- [x] Link system incidents to process readings.
- [x] Display activity before and after incidents.
- [x] Run recording through a systemd user service.
- [x] Validate history rows in the incident report.