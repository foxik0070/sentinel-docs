# Sentinel API Reference (v2026.12.033)

Complete API documentation for plugins, agents, and external integrations.

---

## Authentication

Three authentication methods are supported:

| Method | Header | When to use |
|---|---|---|
| Session cookie | `Cookie: session=...` | Web browser, obtained via `POST /api/login` |
| Bearer token | `Authorization: Bearer <api_key>` | External apps, agents, scripts |
| Basic Auth | `Authorization: Basic base64(user:pass)` | Legacy — agent ingest only |

API keys are created by a `superadmin` in Settings → REST API Keys. Each key carries fine-grained scopes (legacy `read`/`write`/`admin` keys remain valid):

| Scope | Permissions |
|---|---|
| `read:issues` | GET endpoints — issues, agents, analytics, topology |
| `read:root` | Same as `read:issues`, **plus the ROOT channel** — no write access (v2026.11.005+) |
| `write:actions` | POST — agent ingest, approve/reject actions, create issues |
| `admin:users` | Everything including patterns, reload, user/key management |

> **The ROOT channel is a trap worth knowing about.** The role a request runs
> under is derived from the key's **scope**, not from the user who created the
> key. With `read` or `read:issues`, issues from the ROOT channel are simply
> absent from the response — no error, no warning. Before v2026.11.005 the only
> way to see them was `write` or `admin`, i.e. a key that can also change things.
> `read:root` removes that trade-off and an `admin` may issue it; the write
> scopes remain `superadmin`-only.

**CSRF:** browser-session POST/PUT/DELETE requests require the `X-CSRF-Token` header (the web UI adds it automatically via a global `fetch` wrapper). Bearer-token calls are exempt.

**2FA:** if TOTP is enrolled for the user, `POST /api/login` is followed by a second step with the 6-digit code. Manage via `/api/2fa/status|setup|enable|disable`.

> **Version format:** `version` is **calendar** versioning `YYYY.MM.NNN`, not
> semver — the sequence restarts each month (`2026.10.005` → `2026.11.001`), so
> compare it as a tuple of integers. An empty string or a missing key means
> "unknown" (older servers do not send the field), not "old".

**Brute-force protection:** 5 failed logins → IP banned 300 s. `/api/analyze/*` endpoints are rate-limited to 10 req/min per IP.

---

## Plugin API (internal — `api.py`)

Used by detector plugins running inside the Sentinel process.

### `report_problem(key, data)`

Create or update an incident. Same key = update `last_seen` and reset `missing_count`.

```python
api.report_problem("DISK_FULL|proxmox01|/data", {
    "status": "active",
    "last_line": "Disk /data 92% full",
    "channel_type": "infra",       # infra | security | agents | root
    "severity": "CRITICAL",        # INFO | WARNING | CRITICAL
    "host": "proxmox01",
    "cluster": "proxmox01",
    "log_file": "/var/log/sentinel/logs/capacity.log",
    "last_seen": datetime.now(timezone.utc).isoformat(),
    "missing_count": 0
})
```

### `resolve_problem(key)`

Close an incident. Emits a WebSocket `resolve` event to all connected clients.

```python
api.resolve_problem("DISK_FULL|proxmox01|/data")
```

### `get_problem(key) → dict | None`

Return the current DB row for a key, or `None` if it doesn't exist.

### `enqueue_ai_task(prompt, channel)`

Push a task to the AI worker queue. Non-blocking.

```python
api.enqueue_ai_task(
    f"Analyse this SSH attack: {log_line}",
    channel="security"
)
```

### `save_telemetry_snapshot(metric, value, host)`

Write a time-series data point. Writes are buffered and flushed in batches (and on SIGTERM).

```python
api.save_telemetry_snapshot("cpu_usage", 94.2, "hpc-node-01")
```

### `get_infrastructure_label(file_path) → str`

Extract the `SERVER: <hostname>` context injected by Overhealth, or derive from file path.

### `add_root_audit(server, ip)`

Idempotent root-session audit entry (one active record per server+ip) with reverse DNS lookup. Since v2026.09.001 an already-active session has its `last_seen` refreshed instead of being silently ignored — without that timestamp the stale sweep cannot tell an ongoing session from an abandoned record, and rows stayed `is_active=1` forever (the daily pruning only deletes `is_active=0`). Records written through this path are marked `origin='detector'`.

### `close_root_audit(server, ip)`

Marks matching active records as disconnected. Detectors that track sessions themselves should call it; those that do not are covered by the age-based sweep (`root_audit_stale_minutes`, default 30).

### `notifier.notify(key, channel, host, msg, severity=None, kind="incident")`

The single outbound dispatch path: the instance Teams channel (categories from `notify_channels`) and the personal targets of each user (Home Assistant webhook, e-mail) according to their filters, with retry queue and per-severity throttling. `kind="report:<daily|weekly|ai_digest>"` delivers to users subscribed to that report. `send_notification(key, channel, host, msg)` remains as a compatibility alias. See [Programmer Documentation](./sentinel/programming_documentation.md).

---

## REST API (HTTP)

Base URL: `http://<host>:5050`

### Authentication

```http
POST /api/login
Content-Type: application/json

{"username": "admin", "password": "secret"}
```

Response sets `Set-Cookie: session=...` (HMAC-signed; absolute session timeout 12 h). If the account has TOTP enrolled, the response requests a second step with the 6-digit code.

### 2FA / TOTP

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/2fa/status` | session | Enrollment status for current user |
| POST | `/api/2fa/setup` | session | Generate secret + QR code (base64 PNG) |
| POST | `/api/2fa/enable` | session | Confirm with one TOTP code |
| POST | `/api/2fa/disable` | session/admin | Disable (admin can disable for any user) |

---

### Issues

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/v1/issues` | read | Active incidents as JSON array — see the field notes below |
| GET | `/api/v1/issues/<key>` | read | Single incident detail |
| DELETE | `/api/v1/issues/<key>` | admin | Hard delete incident |
| POST | `/api/v1/issues/<key>/acknowledge` | admin | Acknowledge (→ yellow badge) |
| POST | `/api/v1/issues/<key>/tag` | admin | `{"tag": "storage"}` — add tag |
| DELETE | `/api/v1/issues/<key>/tag/<tag>` | admin | Remove tag |
| POST | `/api/v1/issues/<key>/comment` | admin | Add timeline comment |
| GET | `/api/v1/issues/<key>/history` | read | Timeline events |
| GET | `/api/issues/<key>/markdown` | read | Issue rendered as Markdown |
| POST | `/api/issues/<key>/postmortem` | read | AI-generated Markdown postmortem |
| POST | `/api/issues/<key>/delete` | admin | Direct REST delete (used by modal buttons) |
| POST | `/api/issues/<key>/ignore` | admin | Add to ignore list + delete from DB |
| POST | `/api/issues/<key_b64>/resolve` | admin | Mark as resolved by a person (who and when is recorded); the detector raises it again if the problem persists |
| POST | `/api/issues/<key_b64>/analyze` | read | Send the issue to the model together with the tail of its log (`ANALYZE_LOG_CHARS`, default 3000); the result is stored as a comment |
| POST | `/api/correlate` | admin | Compare an external attack timeline (`file` upload or `text`) with the audit, findings and sessions; unmatched indicators are listed separately |
| POST | `/api/v1/issues/batch_analyse` | admin | Batch AI analysis (up to 50) |
| POST | `/api/analyze/auto_clusters` | read | Algorithmic clustering + optional AI root-cause naming |

---

### Agents

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/v1/agent/ingest` | write | Agent telemetry push (rate-limited; `metrics` checked against per-agent thresholds) |
| POST | `/api/v1/ingest/bulk` | write | Array of alerts in one HTTP request |
| GET | `/api/v1/agents` | read | List registered agents with status |
| GET | `/api/agents/list` | read | Agents for the web UI (tokens never included). Each agent also carries `cluster` (from `host_cluster_rules`) and `issues: {count, worst}` — active incidents of that host and the worst severity, in one request. The ROOT channel is counted only for `admin`/`superadmin` |
| GET | `/api/host/<hostname>` | read | Host card: agent state, version, OS, group, AI sessions, active incidents and 24 h telemetry series for that host |
| GET | `/api/v1/agents/<hostname>` | read | Agent detail (issues, metrics, version) |
| POST | `/api/v1/agents/register` | admin | Register new agent, returns token (+ QR payload) |
| DELETE | `/api/v1/agents/<hostname>` | admin | Unregister agent |
| POST | `/api/agents/rotate_all_tokens` | superadmin | Bulk token rotation |
| GET | `/api/agents/<hostname>/health_score` | read | Composite health 0–100 + grade A–D |
| POST | `/api/agents/<hostname>/packages` | admin | Package inventory via SSH (`dpkg`/`rpm`, filter param) |
| GET | `/api/agents/<hostname>/cve_scan` | admin | Pending security updates via SSH |
| GET | `/api/agents/<hostname>/hw_metrics` | admin | net / GPU / SMART / UPS via SSH |
| GET | `/api/agents/<hostname>/scheduled_actions` | read | Planned actions for this host |
| GET/POST/DELETE | `/api/agents/<hostname>/ssh_keys` | admin | known_hosts view / rescan / delete |

#### Agent ingest payload

```http
POST /api/v1/agent/ingest
Authorization: Bearer <agent_token>
Content-Type: application/json

{
  "hostname": "hpc-node-04",
  "version": "a3f8c12",
  "channel": "agents",
  "ip_addresses": ["10.0.0.4"],
  "timestamp": "2026-06-02T18:42:00+02:00",
  "data": {
    "cpu": 94.2,
    "message": "CPU critical: 94.2%",
    "severity": "CRITICAL"
  },
  "metrics": { "cpu_pct": 94.2, "ram_pct": 61.0, "disk_pct": 72.5 }
}
```

The optional `metrics` object is evaluated against `agent_thresholds` rules — issues are created on breach and auto-resolved on recovery.

**Auto-registration.** An ingest authenticated with the shared `auto_register_token` registers a **new** hostname and the response carries `issued_token` — the agent stores it and uses it from then on. For an already registered hostname the shared token is accepted only until the host first reports with its own token; after that it is rejected. The hostname format is validated.

---

### Autofix Actions & SSH

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/v1/actions` | read | List pending/recent actions |
| POST | `/api/v1/actions/<id>/approve` | admin | Approve and SSH-execute |
| POST | `/api/v1/actions/<id>/reject` | admin | Reject proposal |
| GET | `/api/v1/actions/<id>/output` | read | Stream execution output (SSE) |
| GET | `/api/v1/actions/<id>/audit` | read | Action lifecycle audit log |
| POST | `/api/ssh/batch` | admin | One allowlisted command on ≤ 50 hosts in parallel (15 s per-host timeout) |
| POST | `/api/ansible/run` | admin | Validated `ansible-playbook` run, streamed output |

---

### Analytics & Reports

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/analytics/resolution_time` | read | SLA — average resolution time per plugin |
| GET | `/api/analytics/flapping` | read | Most frequently re-appearing issues |
| GET | `/api/analytics/alert_fatigue` | read | False positive stats per plugin |
| GET | `/api/analytics/forecast` | read | 7-day linear-regression issue forecast |
| GET | `/api/analytics/changes_since_login` | read | New/resolved issue counts since last session |
| GET | `/api/predictions/capacity` | read | TTC (time-to-full) for disk/RAM |
| GET | `/api/predictions/overview?horizon=30&host=&lang=cs` | read | What will happen / what is changing / stable count, from daily hardware summaries |
| GET | `/api/predictions/host?host=X&days=30&lang=cs` | read | Per-metric daily series of one host + forecast projection |
| POST | `/api/reports/capacity_plan` | read | AI capacity plan (HOST/PROBLEM/RECOMMENDATION/PRIORITY) |

---

### System, Configuration & Admin

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/health` | — | `{"status": "ok"}` — used by watchdog |
| GET | `/api/status_check` | read | Header counts (`issues`, `agent_issues`, `root_issues`, `security_issues`, `ai_sessions`) plus `version` — the server release, e.g. `"2026.11.008"` (v2026.11.005+) |
| GET | `/healthz` | — | K8s/UptimeKuma JSON probe — DB check, 503 on failure |
| GET | `/status` | — (public) | Public status page (HTML, `?lang=cs\|en`). Non-sensitive data only: overall state, state of infrastructure / monitored hosts / security, counts per severity, agents online of total, last data time, 24 h trend. No hostnames, addresses, message texts, versions, ROOT or RT |
| GET | `/status.json` | — (public) | The same data as JSON |
| GET | `/api/status` | read | Detailed system status (DB size, queue depth, AI latency) |
| POST | `/api/plugins/reload` | admin | Hot-reload all plugins |
| GET | `/api/plugins/<name>/log` | read | Recent issue records produced by one detector (`limit`, max 500). Backs the **Log** button in the Detectors & Plugins table |
| GET | `/api/root_audit` | read | Root session history. Returns `cluster`, `tty` and `origin` (`detector`/`agent`) per record. Limited to the last `root_audit_history_per_cluster` (default 30) **per cluster** rather than globally — a single busy cluster used to consume the whole window. Active sessions are always included |
| GET | `/api/users/roles` | superadmin | Users with their role **and audit data** — `auth_source` (`local`/`ldap`), `first_seen`, `last_login`, `last_ip`, `login_count`, `online_seconds`, `active_sessions`. Users who only ever logged in (never had a role assigned) are included; before v2026.09.012 they were invisible here |
| GET | `/api/queue/details` | read | Request queue. `requests` lists the AI requests actually in flight (`status`: `waiting` on the semaphore, `processing` running) followed by DB `task_queue` rows. In-flight entries carry `cancellable: false` — they are HTTP threads, not queue rows |
| GET | `/api/patterns` | read | List custom detection patterns |
| POST | `/api/patterns` | admin | Add pattern |
| POST | `/api/patterns/suggest` | admin | AI regex suggestions from historical issues |
| PUT | `/api/patterns/<id>` | admin | Update pattern |
| DELETE | `/api/patterns/<id>` | admin | Delete pattern |
| POST | `/api/apikeys` | superadmin | Create API key `{name, scope}` |
| DELETE | `/api/apikeys/<id>` | superadmin | Revoke API key |
| POST | `/api/config/hash_password` | superadmin | Generate bcrypt hash for config.yaml |
| GET | `/api/config/view` | superadmin | Config with secrets masked as `***` |
| GET | `/api/config/history/diff?from=X&to=Y` | superadmin | Diff two config snapshots |
| POST | `/api/config/restore` | superadmin | Restore config (auto-backup first, 10 kept) |
| GET | `/api/admin/backup/download` | superadmin | Full backup as tar.gz |
| POST | `/api/admin/backup/s3` | superadmin | Upload backup to S3/MinIO |
| GET/POST | `/api/admin/log_level` | superadmin | Get/set log level at runtime |
| GET | `/api/admin/audit_trail` | superadmin | Config + SSH + action audit viewer |
| GET | `/api/admin/security_check` | superadmin | Security headers grade A/B/C/D |
| GET | `/api/admin/db_stats` | superadmin | DB size + record counts |
| POST | `/api/admin/aggregate_telemetry` | superadmin | Aggregate old telemetry |
| POST | `/api/admin/validate_url` | superadmin | URL validation (SSRF guard — rejects private ranges) |
| GET | `/api/timezone/info` | read | Configured display timezone |
| GET | `/api/timezone/convert` | read | Convert timestamp to display TZ |
| GET | `/api/kb/reindex` | admin | Trigger RAG knowledge base reindex |

---

### AI Sessions

Captured AI agent sessions reported by `agent_ai_session_monitor`. Stored outside the
issue table, so nothing alerts and nothing lingers as an open issue.

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/ai_sessions` | read | Captured AI sessions — running ones always returned, finished ones capped per host |

Each row carries `host`, `cluster`, `user`, `tool`, `category` (`cli` / `runtime` /
`mcp` / `api`), `model`, `pid`, `cwd`, `cmdline`, `remote`, `started_at`,
`first_seen`, `last_seen`, `ended_at` and `is_active`. A session is identified by
`(host, pid, started_at)`; a repeated poll confirms the row instead of inserting a
new one. `GET /api/status` additionally returns `ai_sessions` — the number of
currently running sessions, used by the header badge.

Retention is driven by `ai_sessions_retention_days` (30),
`ai_sessions_history_per_host` (30) and `ai_sessions_stale_minutes` (30); the last
one closes sessions from a host whose agent stopped reporting altogether.

---

### `/api/v1/issues` — fields

Alongside the camelCase names the mobile app expects (`channelType`, `lastSeen`,
`missingCount`, `logFile`, `lastLine`), the response carries the raw DB values
(v2026.11.005+):

| Field | Meaning |
|---|---|
| `first_seen` / `firstSeen` | When the problem was first recorded — the basis for its age |
| `occurrence_count` / `occurrenceCount` | How many times it has recurred |
| `plugin_name` / `pluginName` | Detector name (`log_file` carries the same value for backwards compatibility) |
| `db_severity` / `dbSeverity` | **Real** severity from the database |
| `acknowledged_by`, `snoozed_until` | Who acknowledged it, until when it is snoozed |
| `ignored` | Whether the key is on the ignore list |

> `severity` stays **derived from the channel** (`CRITICAL` for security/root,
> otherwise `WARNING`) because the mobile app's `IssueModel.fromJson` depends on
> it. Sort by `db_severity`, not by `severity`.

**`?include_ignored=1`** additionally returns ignored issues, each marked
`ignored: true`. Without the parameter they are dropped, exactly as before — the
parameter is opt-in so that existing clients do not suddenly start showing items
their user has hidden. Accepted values: `1`, `true`, `yes` (case-insensitive).

---

### API Keys (self-service)

Long-lived keys for scripts, passed in the `X-API-Key` header. A user manages their
own keys; the secret is shown once, at creation.

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/apikeys` | read | List the caller's keys (metadata only, never the secret) |
| POST | `/api/apikeys` | read | Create a key — the plaintext secret is returned once |
| DELETE | `/api/apikeys/<key_id>` | read | Revoke one of the caller's keys |

> Pass the key in the header, never in the URL — query strings end up in proxy and
> browser logs.

---

### Request Tracker (RT)

Ticket integration; available when RT is configured.

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/rt/tickets` | read | List tickets, optional `queue` and `q` filters |
| POST | `/api/rt/comment` | write | Add a comment to a ticket (recorded with its author) |
| POST | `/api/rt/take` | write | Take ownership of a ticket |
| POST | `/api/rt/status` | write | Change ticket status |

---

### Personal Notifications

Each `admin` / `superadmin` manages their own targets and filters. Other roles get `403`.

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/me/notify` | admin | Your settings: targets, categories, minimum severity, quiet hours, hosts, reports, per-detector states (`mute` = critical only, `digest`, `off`, `categories_off`). The Home Assistant webhook ID is never returned, only `ha_webhook_set` |
| POST | `/api/me/notify` | admin | Save your settings. `ha_webhook` sets a new webhook ID (letters, digits, `-`, `_`, at least 16 characters), omitting it keeps the stored one, `ha_webhook_clear` removes it |
| GET | `/api/me/notify/detectors` | admin | Detectors per category that reported something in the last 30 days, for the per-detector states |
| POST | `/api/me/notify/test` | admin | `{"target": "ha"\|"email"}` — send a test message to one of your targets |

Home Assistant is called as `POST <ha_url>/api/webhook/<id>` without any access token; redirects are not followed.

---

### Autonomy

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/autonomy` | admin | Autonomy configuration (`updates.enabled`, `exclude_hosts`, `cooldown_hours`, `max_hosts_per_run`) and history of interventions (`?limit=`, default 200). Returns `404` when `autonomy.enabled` is false |

---

### Audit & Forensics

All endpoints are `admin` only. The window is `hours` (1 h – 90 days) or an explicit `since` / `until` (ISO time), which bounds every source on both sides.

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/forensics/summary` | admin | Window statistics: hosts, actors, warnings, event histogram (`host` filter) |
| GET | `/api/forensics/timeline` | admin | Merged timeline of root sessions, issue history, actions, logins and AI sessions (`sources`, `host`, `limit` per source) |
| GET | `/api/forensics/security-log` | admin | Persistent security history, including rotated and compressed files (`host`, `event`, `limit`) |
| GET | `/api/forensics/auto-response` | admin | Automatic responses, executed and refused, with the plan |
| GET | `/api/forensics/search` | admin | Search one account, IP or hostname across all sources (`q`) |
| GET | `/api/forensics/export` | admin | One export with timeline, security history and responses for a window and host |

---

### Built-in Documentation

Serves the `sentinel-docs` package from `docs_dir`. All endpoints require a signed-in user; `lang=en` selects English, anything else Czech.

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/docs/nav` | read | Menu built from the package's `mkdocs.yml`; `available: false` when no docs directory was found |
| GET | `/api/docs/page` | read | One page rendered to HTML (`slug`, default `index`); `404` if it does not exist |
| GET | `/api/docs/search` | read | Full-text search (`q`, max 100 characters) |
| GET | `/api/docs/asset` | read | Image or other file referenced by a page (`p`); served with `nosniff` and a restrictive CSP |

---

### Appearance

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/user/theme` | read | Your theme: preset, custom colours, generated CSS, list of presets and allowed variables |
| POST | `/api/user/theme` | read | Save `{preset, custom}` — presets `auto` (follows the device's light/dark setting; default for accounts without a choice), `dark`, `light`, `midnight`, `terminal`, `sepia`, `contrast`; custom values only as hex colours for known variables |

### Overview & Incident Detail

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/overview` | read | Data for the overview above the chat: counts by severity and channel, agents offline, autonomy actions, hourly trend, host × category heatmap. `since=<ISO time>` adds what appeared and disappeared since then |
| GET | `/api/issues/<key_b64>/detail` | read | Incident timeline: creation, repeats, acknowledgement, earlier occurrences and their resolution, comments, proposed and executed actions, autonomy interventions |

### Installable App (PWA)

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/manifest.webmanifest` | none | Web app manifest (name with the instance name, icons). Public: browsers fetch it without cookies |
| GET | `/sw.js` | none | Service worker served from the root so it covers the whole app. Caches **only** versioned static files (`/static/...?v=`); pages and API responses are never cached. Without a connection it shows a "server unreachable" page |

---

### Topology

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/topology/data` | read | Nodes + edges for force-directed graph |

---

### Export, Inbound Webhooks & Integrations

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/export/incidents` | read | CSV export of incidents |
| GET | `/api/export/telemetry` | read | CSV export of telemetry data |
| POST | `/api/inbound/grafana` | write | Grafana webhook (legacy + unified alerting) |
| POST | `/api/inbound/alertmanager` | write | Prometheus Alertmanager webhook |
| POST | `/api/inbound/zabbix` | write | Zabbix Media Type flat JSON |
| GET/POST | `/api/integrations/<name>/status\|toggle\|save\|test` | admin | Instance integrations: `teams`, `mqtt`, `smtp` (`toggle` only for `teams` and `mqtt`). Personal targets are under `/api/me/notify` |
| GET | `/metrics` | scrape_token | Prometheus metrics endpoint |

Inbound webhook auth supports Bearer token **or** HMAC `X-Hub-Signature-256` + `X-Webhook-Timestamp` (replay protection).

Outbound notifications go only to the instance Teams channel, MQTT and the personal targets of users (see [Personal Notifications](#personal-notifications)). Critical issues can sync to Gitea.

#### Prometheus metrics

```
# GAUGE: active incidents per channel
sentinel_issues_total{channel="infra"} 3
sentinel_issues_total{channel="security"} 1

# GAUGE: agents online
sentinel_agents_online 12

# GAUGE: AI worker queue depth
sentinel_queue_depth 2

# GAUGE: AI response latency (seconds)
sentinel_ai_latency_seconds 1.24

# GAUGE: log parser throughput
sentinel_lines_parsed_per_min 1840
```

Self-metrics can also be **pushed** to a Prometheus pushgateway (`prometheus.pushgateway_url`).

---

### API Documentation (auto-generated)

| Path | Description |
|---|---|
| `GET /api/docs` | Swagger UI (interactive browser) |
| `GET /api/openapi.json` | OpenAPI 3.0 JSON spec |

---

## WebSocket Events (Socket.IO)

Connect to `ws://<host>:5050/socket.io/`. Transport order is `['polling', 'websocket']` with upgrade — works behind any reverse proxy. Server-side the frontend queue is bounded (500, drop-oldest) and duplicate messages within 1 s are deduplicated.

| Event (server → client) | Payload | Description |
|---|---|---|
| `new_issue` | `{key, severity, channel, host, message}` | New incident created |
| `resolve` | `{key}` | Incident resolved (auto or manual) |
| `new_action` | `{id, command, risk_score}` | New Autofix pending |
| `action_result` | `{id, status, stdout}` | Autofix completed |
| `agent_status` | `{hostname, status}` | Agent online/offline transition |
| `telemetry_update` | `{metric, value, host}` | Telemetry data point |
| `chat_message` | `{user, text, device_id}` | P2P admin chat message |

| Event (client → server) | Payload | Description |
|---|---|---|
| `chat` | `{message}` | Send chat query to AI |
| `ping_presence` | `{device_id, user}` | Mobile heartbeat (every 60 s) |
