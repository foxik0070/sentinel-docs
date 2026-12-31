# Architecture

This page explains how Sentinel works inside: which threads run, how a log line or an agent report turns into a finding (issue), how notifications leave the system and how the configuration is loaded. It is written for developers who want to change the core or write a detector. The database is covered separately in [Database](database.md).

!!! note "Words used on this page"
    **Issue** (finding) = one row in the `problems` table, identified by a **key** such as `AGENT|web01|agent_disk_monitor`.
    **Detector** (plugin) = a Python class that reads log lines and reports issues.
    **Agent** = `sentinel-agent` running on a monitored machine and sending reports over HTTPS.
    **Channel** = the category of an issue (`security`, `root`, `agent`, `infra`, `maintenance`, `prediction`, …).

## Overview

Sentinel is **one Python process** (`python -m sentinel`) started by systemd. Everything — web server, log watching, AI workers, maintenance — runs as threads inside that process and shares one SQLite database.

```mermaid
flowchart LR
    subgraph IN["Inputs"]
        L["log files<br/>in log_dir"]
        A["agents<br/>HTTPS ingest"]
        X["webhooks, syslog,<br/>SNMP traps"]
    end
    subgraph P["sentinel process"]
        W["watcher<br/>(inotify)"]
        PM["plugin_manager<br/>+ detectors"]
        R["routes/<br/>(Flask)"]
        S["state<br/>save_problem"]
        N["notifier"]
        AI["AI workers"]
        M["maintenance<br/>loops"]
    end
    DB[("SQLite<br/>sentinel_state.db")]
    L --> W --> PM --> S
    A --> R --> S
    X --> S
    S --> DB
    S --> N
    S -.-> AI
    M --> DB
    N --> T["phone app, Home Assistant,<br/>e-mail, ntfy, Teams, webhook"]
```

### Threads

| Thread | Started in | What it does |
|---|---|---|
| main thread | `__main__.main()` | 1-second loop: saves log positions, file integrity check, liveness checks, hourly and 2-minute jobs, web self-check |
| `SystemdWatchdog` | `__main__` | sends `WATCHDOG=1` to systemd every 5 s — nothing else |
| watchdog `Observer` | `__main__` | inotify events for `log_dir` (log lines) and the config directory (hot reload) |
| `InitialScan` | `__main__` | one-off: processes lines written while the service was stopped |
| `TelemetryFlush` | `__main__` | checks new points against the alert rules every 5 s, writes them to the DB once in 5 minutes and at the end |
| `Agent-Watchdog` | import of `state_agents` | every 60 s marks silent agents `OFFLINE` and creates the `AGENT|<host>|agent_offline` finding; daily pruning, weekly `VACUUM` |
| ChatService | `chat_service.start_chat_service()` | Flask + Socket.IO web server (`async_mode='threading'`) and its background tasks (below) |
| `Sentinel-Supervisor` | `ollama_service.start_threads()` | asyncio pool of AI workers reading the `task_queue` table |
| `Sentinel-Monitor` | `ollama_service.start_threads()` | checks every 300 s that the AI backend answers |
| `NotifierRetry`, `NotifyDigest` | import of `notifier` | retry queue for failed sends; daily digest at `notify_digest_hour` |
| receivers | `__main__` | syslog, SNMP traps, SNMP polling, topology poller — only when enabled in the config |

Background tasks of the web server (`ChatService`):

| Task | Interval | Job |
|---|---|---|
| `daily_cleanup_loop` | 30 s tick | 03:00 pruning and aggregation, every 60 s snooze rules + auto-recheck + escalation rules, hourly DNS checks, daily/weekly reports, AI digest |
| `broadcast_alerts_loop` | continuous | pushes queued events to browsers over Socket.IO |
| `action_cleanup_loop` | 60 s | expires old pending actions |
| `mqtt_telemetry_loop` | 15 s | publishes telemetry to MQTT when MQTT is enabled |
| `ssh_update_check_loop` | configurable | optional update check over SSH |

Short-lived threads are also started on demand: one per notification, auto-remediation, RAG re-index, history pruning, `VACUUM`, reports.

### Startup order

```mermaid
flowchart LR
    C["import config<br/>load_config()"] --> D["import state<br/>init_db() + keeper"]
    D --> P["load_plugins()"]
    P --> R["RAG init<br/>(background)"]
    R --> W["web server,<br/>AI workers"]
    W --> O["Observer<br/>+ InitialScan"]
    O --> Y["READY=1<br/>main loop"]
```

1. `sentinel.config` runs `load_config()` at import time, so the configuration exists before anything else.
2. `sentinel.state` creates or migrates the schema (`init_db()`) and opens the persistent keeper connection — see [Database](database.md#wal-and-the-keeper-connection).
3. Detectors are loaded, static JS/CSS are minified (on failure, unminified copies are written under the expected names so the UI still loads).
4. Web server, AI pool, receivers and the inotify observer start; log positions from the last run are restored first, so old lines are not replayed.
5. Sentinel tells systemd `READY=1` (the unit is `Type=notify`) and enters the main loop.

### Watchdogs and self-healing

There is **no health endpoint** that systemd calls. Two independent mechanisms keep the process alive:

| Mechanism | How it works | Result on failure |
|---|---|---|
| systemd watchdog | the `SystemdWatchdog` thread sends `WATCHDOG=1` every 5 s; the packaged unit has `WatchdogSec=900s` | if the whole process freezes, systemd aborts it (`SIGABRT`) and restarts it; `faulthandler` dumps all thread stacks to the journal |
| internal web self-check | every 30 s the main loop calls `GET /api/status_check` on `127.0.0.1` with the header `X-Sentinel-Self-Check` (200 or 401 = alive), with a 20 s wall-clock limit | 5th failure: RAM usage logged; 9th: thread dump; 10th: Teams message and the process exits so systemd restarts it |
| liveness of key threads | the main loop checks the AI supervisor, the web server thread and the observer | if one died, the process exits and systemd restarts it (`Restart=always`) |

!!! tip "Thread dump without restarting"
    `faulthandler` is also registered for `SIGUSR1`:
    `sudo kill -USR1 $(systemctl show -p MainPID --value sentinel-commander)` — the stacks of all threads appear in `journalctl -u sentinel-commander`.

!!! warning "Sentinel has no SIGHUP handler"
    Unlike the agent, Sentinel does not reload on `SIGHUP`; the default action ends the process (and systemd starts it again). Configuration changes are picked up by the file watcher — see [Configuration loading](#configuration-loading).

`SIGTERM` / `SIGINT` set `state.shutdown_event`, save the log positions and stop the observer.

## Path of a log line

An application or another system writes log files into `log_dir` (default `/var/log/sentinel-commander/logs`). Sentinel reacts to the inotify event and hands the new lines to the detectors.

```mermaid
sequenceDiagram
    participant F as log file
    participant W as watcher.LogHandler
    participant PM as plugin_manager
    participant D as Detector
    participant API as api.report_problem
    participant S as state.save_problem
    participant N as notifier
    F->>W: inotify modified / moved
    W->>W: read from last offset
    W->>PM: dispatch(path, lines)
    PM->>D: process(lines, path)
    D->>API: report_problem(key, data)
    API->>S: save_problem(key, data)
    S->>S: upsert into problems
    S-->>N: new issue → notify (thread)
    API->>API: remediation hint, duplicates,<br/>secret scan
```

Step by step:

1. **watcher.py** — `LogHandler` accepts files matching the watch patterns (`*.log`) and skips ignored ones (`*.swp`, …). It reads only what was appended since the last known position. A file smaller than the last position was rotated and is read from the start. "Snapshot" files (`snapshot_logs`), which a collector rewrites completely each time, are always read whole.
2. Log positions are stored in `kv_settings` (`watcher.offsets`) every 60 s and at shutdown. A file seen for the first time is not read from the beginning — its history is not a current problem.
3. **plugin_manager.dispatch()** compares the file **name** against the `match_pattern` of every loaded detector (shell-style `*` and `?`) and calls `process(lines, file_path)` on each match. An exception in a detector is logged and does not stop the others. Lines from a file no detector handles are sampled by `unmatched.py`.
4. The detector calls **`api.report_problem(key, data)`**. A `status` of `ok` / `resolved` resolves the issue instead. Known false-positive patterns are dropped here.
5. **`state.save_problem()`** is the single entry point where issues are created — agents, webhooks, syslog and internal checks use it too. See the next section.
6. After a new issue, `report_problem` additionally offers a remediation hint (`actions.maybe_suggest_remediation`), checks for similar active issues, scans the text for leaked secrets and, when `auto_severity_enabled` is on, queues an AI severity classification.

How to write a detector: [Detectors & Plugins](../components/plugins.md).

### Inside save_problem

```mermaid
flowchart LR
    I["save_problem(key, data)"] --> G{"ignored<br/>key?"}
    G -->|yes| H["count the hit,<br/>store nothing"]
    G -->|no| A{"agent covers<br/>this host?"}
    A -->|yes| R["resolve as<br/>agent_primary"]
    A -->|no| U["INSERT … ON CONFLICT<br/>UPDATE problems"]
    U --> NW{"new?"}
    NW -->|yes| Z["notify, MQTT,<br/>tags, recurring"]
```

- **Ignored keys** (`ignored_issues`) are checked first, so an ignored finding never creates a row, a count or a notification; only `hits` / `last_hit` are updated (at most once per hour).
- **Agent first**: for detectors listed in `agent_primary_detectors`, a finding about a host whose agent reported in the last `agent_primary_minutes` is not stored (the agent is the primary source).
- The **upsert** keeps `first_seen`, refreshes `last_seen`, `details` and `last_line`, increments `occurrence_count` while the issue is open, and does not reset `acknowledged`.
- Only a **new** issue (no open row with that key) triggers a notification, the MQTT event `alerts/new`, auto-tags from `auto_tags`, lifecycle callbacks and the `recurring` tag (when the same key was resolved at least twice in the last 24 hours).

## Path of an agent report

Agents send a JSON report to `POST /api/v1/agent/ingest` (`routes/agents.py`) about once a minute. The wire format is described in [Agent protocol](agent-protocol.md).

```mermaid
sequenceDiagram
    participant AG as agent
    participant R as routes/agents ingest
    participant ST as state
    participant DB as SQLite
    AG->>R: POST /api/v1/agent/ingest
    R->>R: gunzip if Content-Encoding: gzip, token check, rate limit
    R->>ST: heartbeat, IP, version, OS
    R->>ST: metrics → telemetry, thresholds
    R->>ST: metrics → hw_daily (trend)
    R->>ST: ai_sessions → save_ai_sessions
    loop each event
        R->>ST: save_problem / mark_resolved
    end
    R->>ST: reconcile_agent_issues (not for partial reports)
    ST->>DB: writes
    R-->>AG: 200 (+ issued_token)
```

| Part of the payload | Where it goes |
|---|---|
| `hostname` + `Authorization: Bearer` | token check against `agents`; a shared `auto_register_token` registers a **new** host and returns its own token (`issued_token`) |
| (every request) | `agents.last_seen`, `status='ONLINE'`, IP addresses, data lag, `agent_version`, `os_name` / `os_id` |
| `metrics` | `telemetry` (+ `metric_daily` for non-agent categories), per-agent thresholds (`agent_thresholds`), `hw_daily` daily summary and the hardware trend check (`HW_TREND|…` issues) |
| `ai_sessions` | `ai_sessions` table; an empty list is a valid "nothing running" and closes open sessions |
| `events` | one issue per event, key `AGENT|<host>|<plugin>`; the channel comes from `utils.channel_for_plugin()` (`CHANNEL_MAP` in the config, first match in `CHANNEL_MAP_ORDER` wins); `severity` from the agent is stored as is |
| events in the `root` channel | `root_audit` (sessions reconciled on server, tty and login time) |
| keys missing from this report | closed by `reconcile_agent_issues()` after `auto_resolve_missing_count` reports — **not** for `"partial": true` payloads or devices of category `alert` / `hw` |
| `stopping` | `agents.stopped_at`, `agents.stop_reason`; nothing else in the request is processed |

Special rules:

- **Maintenance mode** (`agents.maintenance_until` in the future): events are not stored.
- **Security, status OK**: a `critical` security issue is **not** closed — only `cleared_at` is set and the issue waits for a person ("the attack stopped" is not "there was no attack"). Lower severities are closed and collected into one "resolved automatically" summary message.
- The response may carry `issued_token`. The server does not push configuration to agents.
- **Agent not reporting**: the `Agent-Watchdog` thread switches an agent whose `last_seen` is older than its heartbeat timeout (default 180 s) to `OFFLINE` and, only on that ONLINE → OFFLINE transition, creates `AGENT|<host>|agent_offline` (Agents, high, notified). Agents with ignore-offline or in maintenance are skipped. The next report from the agent resolves the finding. The text distinguishes an announced stop (`stopping`) from an agent that disappeared without saying goodbye.

## Issue lifecycle

```mermaid
stateDiagram-v2
    [*] --> active: save_problem
    active --> acknowledged: person acks
    acknowledged --> active: un-ack
    active --> validating: fix executed
    validating --> active: reported again
    active --> history: resolved
    acknowledged --> history: resolved
    validating --> history: resolved
    history --> [*]: pruned after 90 days
```

- **active / acknowledged / validating** are the open states (`problems.status`). Snoozing does not change the state; it sets `snoozed_until` and hides the issue from lists until then.
- **Resolved** issues do not stay in `problems`: `mark_resolved()` copies the row into `issue_history` (with `resolve_reason` and `resolved_by`) and deletes it. A later report with the same key creates a fresh issue.
- A security issue whose source stopped reporting gets `cleared_at`; non-critical ones are then resolved automatically, critical ones only by a person.

Who closes issues automatically:

| Mechanism | Where | Rule (defaults) |
|---|---|---|
| source says OK | `report_problem`, agent ingest | status `ok` / `resolved` |
| agent reconciliation | `reconcile_agent_issues` | key missing from the agent's report |
| full-state detectors | `api.reconcile_issues` | key missing from a complete scan (only detectors that see the whole state) |
| stale TTL | `resolve_stale_problems`, hourly | no report for 48 / 24 / 12 / 6 h by severity critical / high / medium / low (24 h otherwise); ×2 for acknowledged — `lifecycle.stale_ttl_by_severity` |
| event cap | `resolve_aged_event_issues`, hourly | `SYS_ERR`, `OOM_KILL`, `KERNEL_PANIC` older than 48 h by `first_seen` |
| auto-recheck | `issue_lifecycle.auto_recheck_pass`, every 60 s | open ≥ 6 h and the source is silent (agent online but silent > 15 min, other sources > 45 min); uncertain cases stay open |
| agent duplicates | `resolve_agent_duplicates`, hourly | collector finding for a host the agent covers |

`issue_lifecycle.evaluate()` holds the recheck rules; the same function serves the "recheck" button in the UI. It is deterministic — no AI.

## Classification and texts

Three small modules make sure every part of the UI and every notification says the same thing:

| Module | Question it answers |
|---|---|
| `utils.channel_for_plugin()` | which channel does an agent check belong to (from `CHANNEL_MAP`) |
| `channels.issue_list(issue)` | which **list** an issue belongs to: `security`, `root`, `agent`, `infra` or `rt` (optional ticket-system detector). The counts in the menu, the overview and the incident windows all call this one function, so their numbers cannot differ |
| `user_notify.channel_category()` / `derive_severity()` | notification category and severity (when the source sent none: `security`/`root` → high, `maintenance` → low, otherwise medium) |
| `finding_text.text()` / `detector_name()` | human-readable sentence (Czech/English) for a raw agent or detector message, and a readable detector name. Unknown messages are returned unchanged. Texts are built when displayed or sent, so the stored data stays the original message |

## Notification pipeline

`notifier.notify()` is the **only** way notifications leave Sentinel — new issues, escalations, summaries and reports all go through it.

```mermaid
flowchart LR
    S["new issue"] --> T{"throttle<br/>per key"}
    T --> L["text in the<br/>user's language"]
    L --> I["instance channel<br/>(Teams)"]
    L --> U["user filters<br/>user_notify"]
    U --> G["grouping<br/>2 min"]
    G --> O["phone app, Home Assistant,<br/>e-mail, ntfy, Teams, webhook"]
    U --> D["daily digest<br/>notify_digest"]
    I --> LOG[("notify_log")]
    O --> LOG
```

1. **Throttle** per issue key: 15 min for `security` / `root`, 1 h otherwise. If every target fails, the throttle is released so the retry can get through.
2. **Instance channel**: Teams, for channels listed in `notify_channels` (and all reports).
3. **Personal targets** (`user_notify.py`): every admin/superadmin sets their own ways (the phone application through `notify_app.py`, Home Assistant, e-mail; webhook, ntfy and an own Teams chat through `notify_web.py`), a main way and a backup for each category, and filters — category on / critical only / off, per-detector mute or digest, minimum severity, quiet hours, host patterns. The `root` category is visible to admins and superadmins; per-server rules (`servers`) take precedence over the defaults and `others_min_severity` limits the remaining servers. `maintenance` and `prediction` go to the daily digest by default.
4. **Grouping**: per target, the first message goes immediately, further ones within 120 s are sent as one message. Critical messages go immediately, at most 3 per window.
5. **Retry**: a failed send is stored in `notify_outbox` (at most 500 messages, 24 h, survives a restart) and tried again after 30 s, 2, 5 and then every 15 min (`NotifierRetry`). Only when it cannot be stored does it stay in memory, for three more attempts.
6. **Daily digest**: entries collected in `notify_digest` are sent once a day at `notify_digest_hour` (default 8).
7. Every real send attempt is recorded in `notify_log` (separate file, 30 days).

MQTT (`alerts/new`) is published separately by `save_problem`; it is a machine feed, not a notification for people.

## Configuration loading

```mermaid
flowchart LR
    F["config.yaml"] --> Y["yaml.safe_load"]
    Y --> S["{SECRET:VAR}<br/>from environment"]
    S --> G["module globals<br/>(defaults kept)"]
    G --> V["validation<br/>(never fatal)"]
    V --> K["overrides from<br/>kv_settings"]
```

- The file is `/etc/sentinel/config.yaml`. If `config.yaml` exists in the data directory (default `/opt/sentinel-commander/data`), that writable copy takes precedence.
- Values of the form `{SECRET:NAME}` are replaced from environment variables, which are then removed from the process environment.
- Every key is copied to a global in `sentinel.config`; a missing key keeps its default.
- **Validation never stops Sentinel.** `_validate_config()` (unknown keys, default password, port, path types, LDAP, detectors) and the optional JSON-schema check write findings to `config.VALIDATION_WARNINGS` and the log; a value of the wrong type falls back to the default. `python -m sentinel --check-config` prints the findings and returns 1 on errors — use it before deploying.
- Integration toggles changed in the UI (Teams, MQTT) are stored in `kv_settings` and override the file.

**Hot reload**: the observer watches the directory of the config file (and of the knowledge-base file). After a change to `config.yaml` (debounced 10 s, then a 1 s wait for the write to finish) Sentinel runs `load_config()`, recompiles the watch patterns, reloads all detectors, re-initialises LDAP and stores a snapshot in `config_history`. A change of the knowledge-base file starts a background RAG re-index. Web host/port, HTTPS and the secret key need a restart.

!!! warning "Read config at call time"
    `load_config()` replaces module globals. Use `config.NAME` inside functions; `from sentinel.config import NAME` binds the value once and never sees a reload.

Configuration keys for administrators: [Configuration](../admin/configuration.md).

## Where AI plugs in

AI is optional; without a model Sentinel still detects, stores and notifies. AI work is queued, never done inline in the ingest path:

- `api.enqueue_ai_task()` and the `ollama_queue` adapter put tasks into the `task_queue` table (priority by channel, duplicates dropped, at most 50 pending).
- The `Sentinel-Supervisor` thread runs `worker_threads` async workers that call the model over the OpenAI API (usually the AI gateway, which limits concurrency per backend).
- Chat, summaries, correlation, remediation proposals and RAG (ChromaDB knowledge base) are described in [AI internals](ai.md).

## Package layout

| Module | Responsibility |
|---|---|
| `__main__.py` | entry point, `--check-config`, startup, main loop, systemd notify, self-checks |
| `config.py` | defaults, `load_config()`, validation, DB overrides |
| `watcher.py` | inotify log tailing, log offsets, config/KB hot reload, file integrity monitoring |
| `plugin_manager.py` | loading detectors from `plugin_dir` (list, first match wins), `dispatch()`, `detectors_missing` and `stale_input` self-checks |
| `plugins/base.py`, `api.py` | `BaseDetector` and the API detectors use (`report_problem`, `resolve_problem`, telemetry, root audit) |
| `state.py` | facade — re-exports `state_base`, `state_issues`, `state_agents`; other modules call `state.save_problem()` etc. |
| `state_base.py` | DB path, connections, keeper, `init_db()` schema and migrations, `task_queue` |
| `state_issues.py`, `state_issues_*.py` | issues (`save_problem`, resolve, ignore, snooze, tags, comments), telemetry, actions, sessions, API keys |
| `state_agents.py` | agent registry, heartbeat watchdog, root audit, settings (`kv_settings`), user audit |
| `state_audit.py`, `state_forensics.py`, `state_overwatch.py` | API audit, forensic queries, reports from management-node monitors |
| `issue_lifecycle.py` | recheck rules and auto-recheck |
| `channels.py` | the single list classifier |
| `finding_text.py` | human-readable Czech/English texts and detector names |
| `notifier.py` | the single notification path: throttle, grouping, retry, summaries |
| `user_notify.py` | per-user targets, filters, daily digest |
| `notify_app.py`, `notify_web.py`, `outbound.py` | the phone application, personal webhook, ntfy and Teams; requests to outside addresses with their limits |
| `finding_view.py` | a finding as a title, facts and items |
| `duty.py`, `duty_config.py`, `duty_people.py` | duty of the day from a Google table |
| `notify_log.py` | history of sent notifications (own DB file) |
| `hw_trend.py` | `hw_daily` summaries from agent metrics and wear/fill-up trend issues |
| `metrics_daily.py` | `metric_daily` summaries for non-agent sensor metrics |
| `predictions.py` | "Predictions & Trends" view and sensor predictions from daily summaries |
| `chat_service.py`, `chat_*.py` | Flask/Socket.IO app, maintenance loops, chat, reports |
| `ollama_service.py`, `rag.py`, `ai_*.py` | AI backend, worker pool, knowledge base, AI guard rails |
| `actions.py`, `safety.py`, `remediation*.py`, `fix_verify.py` | remediation proposals, command classifier, verification of fixes |
| `auth.py` | login, LDAP, TOTP, roles, API key scopes |
| `syslog_receiver.py`, `snmp_trap.py`, `snmp_poll.py`, `topology.py` | optional receivers and pollers |
| `routes/` | Flask blueprints: `main` (login, dashboard), `issues` (split into `issues_*.py`), `agents` (incl. ingest), `actions`, `system` (`system_*.py`), `export`, `forensics`, `integrations` (incl. inbound webhooks), `chat`, `windows_ingest`, `rt` (optional ticket system), `overwatch`, `docs` |
| `static/`, `templates/` | front end (JS, CSS, Jinja templates, i18n) |

The HTTP API is documented in [API](api.md).
