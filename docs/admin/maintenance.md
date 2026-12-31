# Maintenance

## Updates

```bash
sudo apt-get update && sudo apt-get install --only-upgrade sentinel-commander sentinel-docs
sudo dnf upgrade sentinel-commander sentinel-docs
```

The package **restarts the service** after an update. What is new in each version: [What's new](../reference/whats-new.md) and `/opt/sentinel-commander/HISTORY.md`.

!!! warning "Installed from a package = updated only by a package"
    Do not overwrite the code in `/opt/sentinel-commander` by hand (rsync, copying). The package manager does not know about such a change and silently reverts it on the next update.

## What to back up

| Path | Content | How |
|---|---|---|
| `/etc/sentinel/` | configuration | copy the files |
| `/var/lib/sentinel-commander/sentinel_state.db` | findings, history, agents, users, metrics | `sqlite3 … ".backup '/backup/sentinel.db'"` |
| `/var/lib/sentinel-commander/sentinel_state_notify_log.db` | sent notification history | the same |
| `<data_dir>/chroma_db/` | AI knowledge base | copy the directory with the service stopped |

```bash
# Consistent database backup while running
sudo sqlite3 /var/lib/sentinel-commander/sentinel_state.db ".backup '/var/backups/sentinel-$(date +%F).db'"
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
systemctl status sentinel-commander                 # active (running), number of restarts
journalctl -u sentinel-commander -p warning --since today
curl -s -H "X-API-Key: <key with scope read>" http://localhost:5050/api/v1/status
```

Sentinel also watches itself and creates problems as Infrastructure findings with the host **SENTINEL**:

| Finding | Meaning | What to do |
|---|---|---|
| `detectors_missing` | a detector from the config did not load | check `plugin_dir` and that the file exists; disable an entry of a discontinued detector; look for "not found in:" in the log |
| `stale_input` | a detector's input has not changed for more than 24 h, is missing, or had no success line (`ok_match`) | is the collector running and not failing? If the detector has no source, set `stale_hours: 0` or disable it |

The service runs under the systemd watchdog: if the process hangs, systemd restarts it after 15 minutes.

## Sandbox of the services

The unit that ships in each package restricts the service; do not replace it with your own copy, use a drop-in for additions (`systemctl edit <name>`). A unit of `sentinel-commander` you wrote or copied yourself must not delete the database's SQLite write-ahead log (`sentinel_state.db-wal`) at start: the newest data can be lost (the package unit no longer does this since 2026.12.175).

| Service | Restrictions | Writable |
|---|---|---|
| `sentinel-commander` | kernel modules and tunables, cgroups, clock, SUID, realtime, personality (no `NoNewPrivileges`: Sentinel may run as an unprivileged user and uses `ping` and `sudo systemctl restart`) | everything the user may write |
| `sentinel-agent` | `NoNewPrivileges`, kernel, cgroups, clock, SUID, realtime, unused capabilities dropped, only UNIX/INET/INET6/netlink sockets, no new namespaces, no core dumps, 1 GB / one core / 512 tasks, Python `-E` | whole filesystem (it inspects `/tmp` and changes the firewall) |
| `sentinel-alert` | as above plus `ProtectSystem=strict`, `ProtectHome=read-only`, `PrivateTmp`, private runtime directory | `/etc/sentinel`, `/var/lib/sentinel-alert`, the honeypot event socket in `/run/sentinel-alert-ipc`, `[db] backup_dir` (drop-in written by the package) |
| `sentinel-ai-gateway` | as above plus `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp` | nothing |

If a feature needs another writable path (for example `[db] backup_dir` of Alert on another volume), add it in a drop-in: `ReadWritePaths=/path`. Symptom of a missing one: "Read-only file system" in `journalctl -u <name>`. `systemd-analyze security <name>` shows the resulting exposure.

## Logs

| What | Where |
|---|---|
| Sentinel | `journalctl -u sentinel-commander` |
| agent | `journalctl -u sentinel-agent` (on the machine) |
| detector input logs | `log_dir` (default `/var/log/sentinel-commander/logs`) |

Repeated agent confirmations are logged only on a state change — the log does not grow with the number of machines.
