
# Linux Flight Recorder

A Linux tool that records CPU activity so you can investigate a spike
after the process that caused it has exited.

## First milestone

- [ ] Read CPU counters from `/proc/stat`.
- [ ] Take two samples one second apart and calculate CPU usage.
- [ ] Run a short CPU-heavy workload and observe the change.