# `rattle_async_metrics`

Built-in zero-dependency runtime observability for `rattle-async`: lock-free atomic `RuntimeMetrics` (active/spawned/completed tasks, polls, steals, LIFO hits, blocking threads, reactor wakeups, per-worker queue depths, 4 latency buckets) and live `TaskRegistry` / `dump_tasks()`.
