# Database

Sentinel keeps all its state — findings, history, agents, users, metrics — in **SQLite**. There is no database server to install. This page describes the files, why the database is opened the way it is, the main tables, how long data is kept, and how to back up, inspect and extend the schema safely.

The schema is defined in one place: `init_db()` in `sentinel/state_base.py` (plus `notify_log.py` for its own file). When in doubt, the `CREATE TABLE` statements there are the source of truth.

## Files

| File | Content |
|---|---|
| `/var/lib/sentinel-commander/sentinel_state.db` | main database (all tables below) |
| `sentinel_state.db-wal`, `sentinel_state.db-shm` | WAL journal and shared memory index; exist while the service runs — **never delete them while it runs** |
| `/var/lib/sentinel-commander/sentinel_state_notify_log.db` | history of sent notifications (`notify_log`) |
| `<data_dir>/chroma_db/` | AI knowledge base (ChromaDB vector store), not SQLite you should query |
| `/var/lib/sentinel-commander/secret_key`, `client_api_key` | not databases, but state: session signing key and the client API key |

The directory can be changed with the environment variable **`SENTINEL_DB_DIR`** (used by tests and CI). If the directory cannot be created, Sentinel falls back to `log_dir`.

!!! warning "Keep the database outside log_dir"
    `log_dir` is watched by inotify. A database inside it wakes the watcher on every write (`-wal`/`-shm`) and competes with log writes for disk I/O, which can stall the whole process. The default `/var/lib/sentinel-commander` is outside.

The file name of the notification log is derived from the main file (`<name>_notify_log.db`), so it always lies next to it.

## WAL and the keeper connection

```mermaid
flowchart LR
    T1["web request"] --> C1["short connection"]
    T2["agent ingest"] --> C2["short connection"]
    T3["maintenance"] --> C3["short connection"]
    K["keeper<br/>(open for the<br/>whole run)"]
    C1 --> DB[("sentinel_state.db<br/>+ -wal, -shm")]
    C2 --> DB
    C3 --> DB
    K --> DB
```

**WAL mode** (`PRAGMA journal_mode=WAL`) lets readers work while one writer writes. Every connection from `state_base._get_conn()` is opened with:

| Setting | Value | Why |
|---|---|---|
| `journal_mode` | `WAL` | concurrent reads during writes |
| `wal_autocheckpoint` | 100 pages | keeps the `-wal` file small |
| `busy_timeout` | 30 000 ms | wait for a lock instead of failing with `SQLITE_BUSY` |
| `isolation_level=None`, `check_same_thread=False` | — | autocommit mode; connections may be used from worker threads |

Inside the process, writes are additionally serialised by **`state.db_lock`** (a re-entrant lock). Code that writes should take it:

```python
from sentinel import state

with state.db_lock:
    conn = state._get_conn()
    try:
        conn.execute("UPDATE agents SET notes=? WHERE hostname=?", (text, host))
        conn.commit()
    finally:
        conn.close()
```

**Why the keeper exists.** Most code opens a short connection per operation and closes it. When the *last* connection to a WAL database closes, SQLite runs a checkpoint — and `sqlite3.Connection.close()` does not release Python's GIL. On a large database this froze the whole process: the web server stopped accepting connections and the systemd watchdog ping stopped. `_ensure_keeper()` therefore opens **one connection at import time and never closes it**, so no ordinary `close()` is ever the last one. Checkpoints still happen inside `execute()` (via `wal_autocheckpoint`), where the GIL is released.

Two details matter:

- `sqlite3.connect()` alone does not open the file; the keeper runs a real query (`SELECT 1 FROM sqlite_master`), otherwise it would hold nothing.
- A failure to create the keeper is logged and Sentinel continues without it; it does not abort the import.

!!! tip "Quick check"
    While the service runs, `sentinel_state.db-wal` and `-shm` exist next to the database. That means the keeper is holding the database open.

The packaged systemd unit does not touch the database before the start: SQLite recovers the `-wal` log by itself after a crash (since 2026.12.175).

## Main tables

!!! note "problems = issues"
    The UI says *finding* or *issue*; the table is called **`problems`**. Only **open** issues live there. A resolved issue is copied to `issue_history` and deleted from `problems`.

### Findings

| Table | Purpose | Key columns |
|---|---|---|
| `problems` | open issues | `key` (PK, e.g. `AGENT|web01|agent_disk_monitor`), `status` (`active` / `acknowledged` / `validating`), `channel_type`, `severity`, `host`, `plugin_name`, `last_line`, `first_seen`, `last_seen`, `occurrence_count`, `snoozed_until`, `cleared_at`, `acknowledged_by/at`, `assigned_to`, `merged_into`, `details` (JSON of the last report) |
| `issue_history` | resolved issues (archive) | `key`, `channel_type`, `host`, `plugin_name`, `last_line`, `first_seen`, `last_seen`, `resolved_at`, `resolve_reason`, `resolved_by` |
| `ignored_issues` | keys that are never stored | `key` (PK), `reason`, `created_by`, `created_at`, `hits`, `last_hit`, `last_line` |
| `issue_tags`, `issue_comments` | tags (incl. `recurring`) and comments per issue | `problem_key`, `tag` / `text`, `created_by` / `author` |
| `suppress_rules` | hide issues by host and plugin pattern (applied when listing) | `host_pattern`, `plugin_pattern`, `expires_at` |
| `false_positive_patterns` | drop matching reports before they are stored | `plugin_name`, `host_pattern`, `msg_pattern`, `hit_count` |
| `snooze_rules` | maintenance windows | `channels`, `start_hour`, `end_hour`, `days`, `hosts`, `enabled` |
| `custom_patterns` | patterns from the Pattern Editor | `name`, `plugin`, `pattern`, `channel`, `enabled` |
| `issue_user_order` | per-user manual ordering of cards | `username`, `channel`, `issue_key`, `position` |

### Agents and metrics

| Table | Purpose | Key columns |
|---|---|---|
| `agents` | registered agents | `hostname` (unique), `token`, `token_issued`, `status` (`ONLINE`/`OFFLINE`), `last_seen`, `ip_addresses`, `agent_version`, `os_name`, `os_id`, `agent_group`, `labels`, `maintenance_until`, `heartbeat_timeout`, `category`, `stopped_at`, `stop_reason` (the agent's last announced stop), `newest_signed` (time of the newest accepted signature), `via_proxy` (the proxy of the last report), `offline_waits` (silent, not announced yet) |
| `agent_relay_nonces` | stored requests a proxy has already delivered | PK (`host`, `nonce`), `until` |
| `agent_late_criticals` | critical findings that came late through a proxy; kept 8 days | PK (`host`, `key`, `target`, `message`), `plugin`, `proxy`, `signed_at`, `came_at`, `done_at` (empty = waiting), `told` |
| `telemetry` | raw time series | `timestamp`, `category` (host or source), `metric`, `value` |
| `hw_daily` | daily summary of agent hardware metrics (disk fill, SMART, ECC, temperature) | PK (`host`, `metric`, `day`), `vmin`, `vmax`, `vsum`, `n`, `vlast` |
| `metric_daily` | daily summary of other sensor metrics | PK (`category`, `metric`, `day`), same value columns |
| `agent_thresholds` | per-agent alert thresholds checked on ingest | `hostname`, `metric_pattern`, `above`, `below`, `channel` |
| `agent_config_queue` | legacy: remote config push was removed in v2026.12.079, the table is still created but no longer written | `hostname`, `config_json`, `delivered_at` |
| `root_audit` | root sessions seen on machines | `server`, `ip`, `tty`, `connected_at`, `last_seen`, `disconnected_at`, `is_active`, `origin` (`agent` / `detector` / `journal`: logins over SSH, one row a day), `logins` |
| `root_login_known`, `root_login_hosts` | pairs of address and key learned in the first days of a machine; when each machine began | PK (`ip`, `who`), `host`, `since`, `rejected` |
| `ai_sessions` | AI tools running on machines, reported by agents | unique (`host`, `pid`, `started_at`), `username`, `tool`, `category`, `model`, `cmdline`, `first_seen`, `last_seen`, `ended_at`, `is_active` |
| `overwatch_nodes` | node states reported by management-node monitors | unique (`cluster`, `node`), `state`, `healthy`, `last_seen` |
| `health_snapshots` | overall health score over time | `timestamp`, `score`, `issues_count`, `agents_online` |

`hw_daily` and `metric_daily` exist because raw telemetry is kept only for days, while wear and fill-up trends need weeks. They are upserted together with the telemetry, once in five minutes (`min`, `max`, sum and count per day), so the average is `vsum / n`.

### Users, access and audit

| Table | Purpose | Key columns |
|---|---|---|
| `user_roles` | roles assigned in Sentinel | `username` (unique), `role` |
| `user_audit` | every user who ever logged in (local or LDAP) | `username` (PK), `auth_source`, `first_seen`, `last_login`, `last_ip`, `login_count`, `online_seconds` |
| `active_sessions` | live web sessions | `session_uuid`, `username`, `role`, `ip`, `created_at`, `last_seen` |
| `user_totp` | TOTP secrets | `username`, `totp_secret`, `enabled` |
| `api_keys` | API keys (only the hash is stored) | `name`, `key_hash` (unique), `scope`, `expires_at`, `last_used` |
| `api_audit` | API request log (when `api_audit` is enabled; successful agent, sensor and Overwatch reports and status probes are left out) | `ts`, `method`, `path`, `status`, `ip`, `username`, `key_ref` |
| `kv_settings` | small key/value settings (log offsets, UI toggles, FIM baseline, …) | `key` (PK), `value` |
| `config_history` | snapshots of `config.yaml` | `timestamp`, `content`, `content_hash` |
| `sentinel_errors` | ERROR log records of Sentinel itself | `timestamp`, `source`, `message`, `traceback` |

### Notifications

| Table | Purpose | Key columns |
|---|---|---|
| `user_notify` | per-user notification settings (JSON), the encrypted Home Assistant webhook ID and the other encrypted secrets of the ways | `username` (PK), `settings`, `ha_token_enc`, `secrets_enc` |
| `user_phones` | phones paired for notifications: public keys only | `id` (PK), `username`, `name`, `public_key`, `state`, `created` |
| `notify_digest` | items waiting for a user's daily digest; deleted once sent | `username`, `ts`, `plugin`, `title`, `body` |
| `notify_log` *(own file)* | every real send attempt | `ts`, `username`, `target`, `kind`, `channel`, `severity`, `title`, `ok`, `error` |
| `notify_outbox` *(own file)* | messages that could not be delivered yet; at most 500, for 24 hours | `username`, `target`, `kind`, `channel`, `severity`, `host`, `title`, `body`, `created`, `attempts`, `next_run` |
| `app_events` *(own file)* | which message about a finding went to which phones, so that the end of the finding can replace it | `event` (PK), `username`, `ref`, `title`, `devices`, `created`, `closed` |
| `webhook_deliveries` | outgoing webhook calls | `url`, `event`, `status_code`, `ok`, `latency_ms` |

### Actions and AI

| Table | Purpose |
|---|---|
| `actions`, `action_audit` | remediation proposals (command, risk, dry run, status) and their audit trail |
| `allowed_commands` | command allowlist (seeded with safe defaults on first start) |
| `fix_attempts` | applied fixes waiting for verification |
| `auto_remediation_log`, `autonomy_log`, `ssh_execute_log` | records of automatic and manual executions |
| `task_queue` | AI work queue (`priority`, `payload`, `status`, `worker_id`) |
| `ai_audit`, `ai_feedback` | AI decisions and user ratings of them |
| `runbooks`, `wiki_pages`, `prompt_library`, `comment_templates` | stored texts used by the UI and AI |

## Retention

Pruning runs automatically: the nightly job at 03:00 in `chat_service.daily_cleanup_loop`, the daily job of the agent watchdog, the hourly checks in the main loop and per-write cleanup in some modules.

| Data | Kept | Setting |
|---|---|---|
| raw telemetry | 2 days; rows older than 24 h are averaged per metric and hour | `db_retention_days`, `telemetry_aggregate_after_hours` |
| `hw_daily` | 180 days | — |
| `metric_daily` | 365 days | — |
| `issue_history` | 90 days | `issue_history_retention_days` |
| non-open rows left in `problems` | 30 days | `problem_retention_days` |
| open issues without new reports | 48 / 24 / 12 / 6 h by severity (×2 when acknowledged) | `lifecycle.stale_ttl_by_severity`, `lifecycle.stale_ack_multiplier` |
| `root_audit` | finished sessions 30 days; sessions without confirmation are closed after 30 min | `root_audit_stale_minutes` |
| `ai_sessions` | 30 days and at most 30 finished sessions per host (running ones always kept); closed when unconfirmed for 30 min | `ai_sessions_retention_days`, `ai_sessions_history_per_host`, `ai_sessions_stale_minutes` |
| `api_audit` | 30 days | `api_audit.retention_days` |
| `overwatch_nodes` | 14 days | `overwatch_node_retention_days` |
| `ai_audit`, `action_audit` | 90 days | — |
| `health_snapshots` | 30 days | — |
| `sentinel_errors` | 7 days | — |
| `config_history` | last 5 distinct versions | — |
| `notify_log` | 30 days | — |
| `task_queue` | at most 50 pending tasks (lowest priority dropped first) | — |

Large deletions run in batches of 1000 rows so writers are not blocked for long. `VACUUM` runs weekly (Sunday 03:00) and after a prune that deleted more than 10 000 rows.

## Backup and restore

The database can be backed up **while Sentinel runs** with the SQLite online backup API — it produces a consistent copy including the WAL content:

```bash
sudo sqlite3 /var/lib/sentinel-commander/sentinel_state.db ".backup '/var/backups/sentinel-$(date +%F).db'"
sudo sqlite3 /var/lib/sentinel-commander/sentinel_state_notify_log.db ".backup '/var/backups/sentinel-notify-$(date +%F).db'"
```

!!! danger "Do not copy the .db file with cp while the service runs"
    Recent changes may still be only in `-wal`; a plain copy of the main file can be incomplete or inconsistent. Use `.backup`, or stop the service first.

What else to back up: `/etc/sentinel/`, `/var/lib/sentinel-commander/secret_key` (without it, existing sessions and everything encrypted with it become invalid: the Home Assistant webhook IDs, the secrets of personal webhooks, ntfy and Teams, the source key of the phone application; phones have to be connected again), and `<data_dir>/chroma_db/` (copy with the service stopped).

**Restore:**

```bash
sudo systemctl stop sentinel-commander
sudo cp /var/backups/sentinel-2026-01-31.db /var/lib/sentinel-commander/sentinel_state.db
sudo rm -f /var/lib/sentinel-commander/sentinel_state.db-wal /var/lib/sentinel-commander/sentinel_state.db-shm
sudo chown sentinel-commander:sentinel-commander /var/lib/sentinel-commander/sentinel_state.db   # the service user
sudo systemctl start sentinel-commander
```

Removing the old `-wal`/`-shm` is important: a journal from the previous database must not be applied to the restored file. On start, `init_db()` brings an older backup up to the current schema automatically (see [Schema migrations](#schema-migrations)).

More on operations: [Maintenance](../admin/maintenance.md).

## Inspecting with sqlite3

Reading the live database is safe if you stay read-only:

```bash
sudo sqlite3 -readonly /var/lib/sentinel-commander/sentinel_state.db
```

```sql
.headers on
.mode column
.timeout 5000

-- open issues by list/channel
SELECT channel_type, count(*) FROM problems GROUP BY channel_type;

-- the ten most recent issues
SELECT key, status, severity, last_seen FROM problems ORDER BY last_seen DESC LIMIT 10;

-- agents that have gone silent
SELECT hostname, status, last_seen FROM agents WHERE status != 'ONLINE';

-- why issues were closed in the last day
SELECT resolve_reason, count(*) FROM issue_history
 WHERE resolved_at > datetime('now', '-1 day') GROUP BY resolve_reason;

-- all tables and their column counts
SELECT name, (SELECT count(*) FROM pragma_table_info(name)) AS columns
  FROM sqlite_master WHERE type = 'table' ORDER BY name;
```

!!! warning "Rules for the live database"
    - Prefer the **web UI or API** for changes (resolve, ignore, roles). They also write history, audit and in-memory caches; a direct `UPDATE` / `DELETE` bypasses all of that.
    - Never delete `-wal` / `-shm` and never run `VACUUM` by hand while the service runs.
    - Do not keep a write transaction open in an interactive session — Sentinel waits up to 30 s for the lock and then the write fails.
    - Run `sqlite3` as root or as the service user. If you open the database while the service is **stopped**, a `-wal` file created by root may not be writable by the service user afterwards; check ownership before starting.

Timestamps are mostly ISO 8601 strings in UTC (`2026-01-31T12:00:00+00:00`); some tables use SQLite's `datetime('now')` format (`2026-01-31 12:00:00`, also UTC). Compare like with like.

## Schema migrations

There is no migration framework and no schema version table. `init_db()` runs on every start and is written to be **idempotent** — running it again on an up-to-date database changes nothing:

1. New tables: `CREATE TABLE IF NOT EXISTS …`, new indexes: `CREATE INDEX IF NOT EXISTS …`.
2. New columns: read the existing columns with `PRAGMA table_info(<table>)` and `ALTER TABLE … ADD COLUMN` only if the column is missing (or try the `ALTER` and ignore `sqlite3.OperationalError` "duplicate column").
3. Backfill right after adding a column, e.g. copying a value out of the `details` JSON with `json_extract`.
4. One-off data corrections are written so that a second run finds nothing to change (a `WHERE` that no longer matches after the first run), and are wrapped in `try/except sqlite3.OperationalError`.

Example of adding a column:

```python
c.execute("PRAGMA table_info(agents)")
cols = {r[1] for r in c.fetchall()}
if 'rack' not in cols:
    c.execute("ALTER TABLE agents ADD COLUMN rack TEXT DEFAULT NULL")
```

Guidelines:

- Only **add**: new tables, new nullable columns or columns with a default. Do not rename or drop columns — an older version started on the same file (rollback) must keep working.
- A new column must have a default that means "unknown", and code must handle `NULL` in rows written before the migration.
- Do not use `NULL` inside a `UNIQUE` identity — two `NULL`s are never equal in SQLite, so deduplication fails. Store an empty string instead (as `ai_sessions.started_at` does).
- Add an index for every new query on a large table (`telemetry`, `issue_history`, `api_audit`).
- Write a test that runs `init_db()` twice and on a database with the old schema.
- A separate file (like `notify_log`) is appropriate for append-heavy data written from many threads, so it does not compete with issue writes for the main database lock.

Related pages: [Architecture](architecture.md), [Maintenance](../admin/maintenance.md).
