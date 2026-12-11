# Maintenance

## Updates

```bash
sudo apt-get update && sudo apt-get install --only-upgrade sentinel sentinel-plugins sentinel-docs
sudo dnf upgrade sentinel sentinel-plugins sentinel-docs
```

The package **restarts the service** after an update. What is new in each version: [What's new](../reference/whats-new.md) and `/opt/Sentinel/HISTORY.md`.

!!! warning "Installed from a package = updated only by a package"
    Do not overwrite the code in `/opt/Sentinel` by hand (rsync, copying). The package manager does not know about such a change and silently reverts it on the next update.

## What to back up

| Path | Content | How |
|---|---|---|
| `/etc/sentinel/` | configuration | copy the files |
| `/var/lib/sentinel/sentinel_state.db` | findings, history, agents, users, metrics | `sqlite3 … ".backup '/backup/sentinel.db'"` |
| `/var/lib/sentinel/sentinel_state_notify_log.db` | sent notification history | the same |
| `<data_dir>/chroma_db/` | AI knowledge base | copy the directory with the service stopped |

```bash
# Consistent database backup while running
sudo sqlite3 /var/lib/sentinel/sentinel_state.db ".backup '/var/backups/sentinel-$(date +%F).db'"
```

**Restore:** stop the service, put the files back, start the service.

## How long data is kept

| Data | Default | Key |
|---|---|---|
| telemetry (raw) | 2 days, then hourly averages | `db_retention_days`, `telemetry_aggregate_after_hours` |
| daily HW summaries | 180 days | — |
| daily sensor summaries | 365 days | — |
| finding history | 90 days | `issue_history_retention_days` |
| sent notifications | 30 days | — |

## How to tell Sentinel is healthy

```bash
systemctl status sentinel                 # active (running), number of restarts
journalctl -u sentinel -p warning --since today
curl -s -H "X-API-Key: <key with scope read>" http://localhost:5050/status.json
```

Sentinel also watches itself and creates problems as Infrastructure findings with the host **SENTINEL**:

| Finding | Meaning | What to do |
|---|---|---|
| `detectors_missing` | a detector from the config did not load | check `plugin_dir` and the installed detector package; look for "nenalezen v:" (not found in) in the log |
| `stale_input` | a detector's input logs have not changed for more than 24 h | is the collector running? If the detector has no source, set `stale_hours: 0` or disable it |

The service runs under the systemd watchdog: if the process hangs, systemd restarts it after 15 minutes.

## Logs

| What | Where |
|---|---|
| Sentinel | `journalctl -u sentinel` |
| agent | `journalctl -u sentinel-agent` (on the machine) |
| detector input logs | `log_dir` (default `/var/log/sentinel/logs`) |

Repeated agent confirmations are logged only on a state change — the log does not grow with the number of machines.
