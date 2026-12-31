# Resources and load

What Sentinel and its parts cost the machine they run on, which limits protect it, and how to size a server.

## Measured use

Averages since the last start (two small installations with a few dozen agents each: one on a Raspberry Pi 5 with 4 cores, one on a
4-core server):

| Service | CPU (average) | Memory | Threads |
|---|---|---|---|
| `sentinel-commander` | 2-5 % of one core | 250-320 MB | 41-43 |
| `sentinel-alert` | under 1 % | 95-135 MB | 8-16 |
| `sentinel-ai-gateway` | under 1 % | 50-55 MB | 1-3 |
| `sentinel-agent` | under 1 % | 40 MB | 1 |

Large hosts with hundreds of cores: the agent uses 70-90 MB and about 2 % of one core on average.

## Load test (how many agents one Sentinel carries)

A load test script (not part of the packages) simulates agents that report like real ones. Result on a deliberately weak machine
(**1 core, 512 MB**, a container that shares its host, so the numbers are a rough guide):

| Simulated agents (reporting every 60 s) | Requests per second | CPU of Sentinel | Memory | Answer time (median / p95) |
|---|---|---|---|---|
| 25 | 0.4 | 1 % | 133 MB | 40 / 52 ms |
| 200 | 3.3 | 10 % (peak 15 %) | 136-139 MB | 46 / 91 ms |
| 800 (400 agents at 30 s) | 12.9 | 48 % (peak 73 %) | 139-156 MB | 352 ms / 4.1 s |

Nothing was refused and nothing restarted. Up to a few hundred agents one core is enough; at about 800 the answers
slow down, so give a server of that size two or more cores. The ingest limits are **30 requests per minute per
authenticated agent** (`security.rate_limit_ingest_host`; a real agent sends one a minute) and **600 per minute per source
address** as a flood guard (`security.rate_limit_ingest`), so many agents behind one address (a NAT, a relay) are not
refused together; a single chatty agent is answered with 429.

## Limits of the services

The units from the packages carry limits that stop a runaway process without touching a normal run:

| Service | Memory (soft / hard) | Tasks | CPU |
|---|---|---|---|
| `sentinel-commander` | 60 % / 75 % of the machine | 1024 | weight 50, no ceiling |
| `sentinel-alert` | 30 % / 50 % | 1024 | weight 50, ceiling 150 % |
| `sentinel-ai-gateway` | 25 % / 40 % | 256 | weight 50, ceiling 100 % |
| `sentinel-agent` | 1 GB | 512 | weight 50, ceiling 100 % |

All services also run with `Nice=5` and `IOWeight=50`, so they give way to the work of the machine when it is
busy. Percentages of memory need systemd 240 or newer (RHEL 8 ignores them; the agent keeps its absolute limit).

## Heavy checks of the agent

Package verification (`rpm -Va`, `debsums`) and the SUID/SGID scan run at the lowest CPU and IO priority and wait
while the load per core is above `intervals.load_shed_ratio` (see the agent). Sentinel itself starts the work done
per event (notifications, auto-remediation, issue sync, analysis of Aegis alerts) in small bounded pools, so a burst
of events does not start hundreds of threads.

## Watching it

The self-check reports a process that holds too much memory, too many threads or keeps the processor busy
(`process_memory`, `process_threads`, `process_cpu`, see [Self-check](self-check.md)). Every agent sends its own load as
the metrics `agent_cpu_pct`, `agent_rss_mb` and `agent_threads`.
