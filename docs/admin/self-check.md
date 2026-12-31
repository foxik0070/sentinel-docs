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
| `backup_failed` | the last scheduled backup was not made, or `backup.public_key` is wrong (high); no [plain backup](backups.md#encrypting-backups) is made instead | |
| `backup_plain` | scheduled backups are not encrypted (low, without a message) | |
| `audit_chain` | the [audit](audit.md) chain is broken or was cut off the end | |
| `vuln_data_old` | the vulnerability data were never downloaded, or are older than 3x the refresh | |
| `webhooks_failing` | the last outgoing webhook deliveries all failed | 5 in a row |
| `ai_gateway_down` | the AI gateway does not answer its `/health` | |
| `notify_app_down` | the [service for the phone application](../components/notify.md) has not answered for 15 minutes, refuses the source key, or refuses all messages (wrong clock); at once when Sentinel cannot use the way at all: `SECRET_KEY` has changed, or the library PyNaCl is missing; high, [announced as critical](../user/notifications.md#failures-announced-as-critical) | 15 min |
| `notify_app_phones` | phones the service knows are missing in the database of Sentinel, usually after [restoring a backup](backups.md#restoring): they look connected but get nothing | 10 min |
| `fim_unreadable` | the server cannot read some of the files it watches (low), told once | |
| `cert_expiring` | the web certificate expires (high under 3 days) | 14 days |
| `process_memory`, `process_threads` | the process holds a lot of memory or threads | 3072 MB, 400 |
| `process_cpu` | the process used more than the limit of one core since the last check | 150 % |
| `restart_loop` | Sentinel started too often in 24 hours | 5 |
| `queue_stuck` | tasks have been pending or running too long | 30 min |
| `agent_pending` | a machine registered itself and [waits for approval](agents.md#a-machine-waiting-for-approval) (high); more machines are announced by their names, many at once in one message | |
| `agents_unsigned` | a machine sent its last report without signing it (the token travels in the clear); not shown when signing is off, and Alert and hardware sensors are left out | - |
| `admins_no_2fa` | accounts with the role admin or superadmin that sign in with a password only; the number, no names | - |
| `phone_keys_unused` | keys the app made for itself (`mobile-…`) that have not been used for 30 days; the number only | - |
| `config_not_loaded` | the saved `config.yaml` was not loaded and the previous one is in use (high) | |
| `vuln_no_data` | there are no vulnerability data for the system of some machines | |
| `duty_config` | the section `duty` holds a mistake; the [duty](duty.md) is switched off | |
| `duty_old` | the table of duties was not read (Google, the key or the sharing); at once when the sheet of this month is missing or has no date that can be read | 24 h |
| `duty_people` | something is wrong with the people on duty: an abbreviation without a login, an account that does not exist, somebody without notifications, days without a name (these alone are only *low*) | |
| `runs_as_root` | the server, an agent or an Aegis sensor runs as root (high), see [below](#a-component-runs-as-root) | |

A finding closes by itself when a new check finds the problem gone. A check that runs once a day or a week keeps its last result until then. Each finding says what to do.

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

A check that fails itself says nothing and closes nothing (the others still run).

In My notifications these findings are the category [Sentinel itself](../user/notifications.md#3-categories).

The service also reports to the watchdog of systemd. When one of the main loops has not turned for 30 minutes, the report stops, the log gets the state of all threads and systemd restarts the service.

## A component runs as root

No part of Sentinel needs root any more. When a package cannot give its own user what the service needs, it leaves the service on root so that it keeps working. Since Sentinel 2026.12.189 that is a finding with the severity *high*. It names Sentinel Commander, the agents that are online and the Aegis sensors which report that they run as root (ten names at most).

What to do on the named machine:

1. Install the package again. It prints the reason:

    ```bash
    sudo apt-get install --reinstall sentinel-agent     # or: sudo dnf reinstall sentinel-agent
    ```

    For the server the package is `sentinel-commander`, for the sensor `sentinel-aegis`.
2. Remove the reason: usually the user could not be created, the package `acl` (`setfacl`) is missing, or on a sensor polkit is missing or too old.
3. Install the package once more and check the user with `systemctl show -p User sentinel-agent`. If you wrote `User=root` into a drop-in or a unit of your own, remove it.

- The finding closes at the next hourly check after the component reports that it no longer runs as root.
- An agent next to an Aegis sensor older than 2026.12.006 stays root on purpose: upgrade the sensor first.
- **Alert, Overwatch, the AI gateway and the console are not covered.** They do not report their rights to Sentinel; check them with `systemctl show -p User <unit>`.
- The finding is not among those [announced as critical](../user/notifications.md#failures-announced-as-critical). With the default settings you see it in the list, but no message comes.

More about the rights of each service is in [Securing the installation](hardening.md).
