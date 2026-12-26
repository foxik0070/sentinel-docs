# Self-check of Sentinel

Sentinel watches its own health every hour and opens a finding (`SENTINEL|health|<id>`, category infrastructure) for what fails
quietly until the day it matters. Next to it run the check of the installation (is it set up safely) and of the detectors (are
they loaded and getting data).

| Finding | What it says | Default limit |
|---|---|---|
| `disk_low` | little free space on the disk of the databases (high under 5 %) | 15 % |
| `db_large` | a database is large | 4096 MB |
| `wal_large` | the write-ahead log is not being checkpointed | 256 MB |
| `db_integrity` | SQLite `quick_check` failed (once a day) | |
| `backup_old` | scheduled backups are on but the newest is too old or missing | 2x the interval |
| `backup_unverified` | the newest backup does not verify (checksums, SQLite integrity); checked once a week on a copy, live data untouched | `backup_verify_days: 7` |
| `audit_chain` | the [audit](audit.md) chain is broken or was cut off the end | |
| `vuln_data_old` | the vulnerability data were never downloaded, or are older than 3x the refresh | |
| `webhooks_failing` | the last outgoing webhook deliveries all failed | 5 in a row |
| `ai_gateway_down` | the AI gateway does not answer its `/health` | |
| `cert_expiring` | the web certificate expires (high under 3 days) | 14 days |
| `process_memory`, `process_threads` | the process holds a lot of memory or threads | 3072 MB, 400 |
| `process_cpu` | the process used more than the limit of one core since the last check | 150 % |
| `restart_loop` | Sentinel started too often in 24 hours | 5 |
| `queue_stuck` | tasks have been pending or running too long | 30 min |
| `agent_pending` | a machine registered itself and waits for approval | |
| `agents_unsigned` | a machine sent its last report without signing it (the token travels in the clear); not shown when signing is off, and Alert and hardware sensors are left out | - |

A finding closes by itself when the problem is gone. Each finding says what to do.

```yaml
selfcheck:
  enabled: true          # false switches the whole check off
  disk_warn_pct: 15
  db_size_warn_mb: 4096
  wal_warn_mb: 256
  rss_warn_mb: 3072
  threads_warn: 400
  cpu_warn_pct: 150
  restarts_per_day: 5
  cert_days: 14
  queue_stuck_minutes: 30
  integrity_hours: 24
  backup_verify_days: 7
```

A check that fails itself says nothing (the others still run).
