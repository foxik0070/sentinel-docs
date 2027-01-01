# API reference

This page lists the HTTP and Socket.IO interface of the Sentinel server: how to authenticate, which role each endpoint needs and what the most used endpoints return. Every route the server registers appears in one of the tables below. Descriptions are kept to one line; the source of truth is the route code in `sentinel/routes/`.

!!! info "Related pages"
    Roles and accounts are explained in [Access and roles](../admin/access.md), agent registration in [Agents](../admin/agents.md), outbound channels in [Notification channels](../admin/channels.md). How the web interface calls this API is described in [Frontend](frontend.md).

## Basics

Base URL
:   `https://sentinel.example.com` — the server listens on port `5050` by default and normally sits behind a reverse proxy with TLS.

Format
:   JSON in and out unless stated otherwise. Some UI helper endpoints return HTML fragments (`{"html": "..."}`), exports return CSV, Markdown, HTML or YAML, and the streaming endpoints return Server-Sent Events.

Issue keys in paths
:   Endpoints with `<key_b64>` take the issue key (for example `AGENT|web01|agent_disk_monitor`) encoded as Base64. URL-encode the result, since standard Base64 may contain `/`, `+` and `=`.

Version
:   `version` in `/api/status_check` is **calendar** versioning `YYYY.MM.NNN`, not semver. The counter restarts every month, so compare it as a tuple of integers. An empty value means "unknown", not "old".

## Authentication

`requires_auth` checks credentials in this order: API key, browser session, HTTP Basic. Whichever matches first decides the role of the request.

| Method | How to send it | Typical use | CSRF |
|---|---|---|---|
| API key | `X-API-Key: <key>` header | Scripts, integrations, mobile app | not required |
| Session cookie | `session` cookie set by `POST /login` | Web interface | `X-CSRF-Token` header on POST/PUT/DELETE/PATCH |
| HTTP Basic | `Authorization: Basic …` | Fallback for local or LDAP accounts | not required |
| Agent token | `Authorization: Bearer <agent token>` | Only `/api/v1/agent/ingest` | not required |
| Webhook token | `Authorization: Bearer`, HMAC signature or `?token=` | Only `/api/inbound/*` | not required |

```bash
# API key (recommended for scripts)
curl -H "X-API-Key: $SENTINEL_KEY" https://sentinel.example.com/api/v1/issues

# HTTP Basic (refused for accounts with 2FA enabled)
curl -u alice:secret https://sentinel.example.com/api/status_check

# Browser-style session: log in with a form, then reuse the cookie.
# State-changing calls also need the CSRF token from <meta name="csrf-token"> of the main page.
curl -c jar.txt -d "username=alice&password=secret" https://sentinel.example.com/login
curl -b jar.txt https://sentinel.example.com/api/status_check
```

Details worth knowing:

- **There is no `/api/login`.** Login is the HTML form `POST /login` (form fields `username`, `password`). With 2FA enabled the server answers with a second form and the code goes to `POST /login/totp` (field `totp_code`).
- Sessions expire after `security.session_max_hours` (default 12 h) regardless of activity. A superadmin can revoke a session (`DELETE /api/sessions/<id>`).
- A role changed by a superadmin reaches a signed-in user within five minutes; the session re-reads its role from the database at most every 5 min.
- HTTP Basic is refused for accounts with TOTP enrolled — use the web login or an API key.
- The instance client key (`/var/lib/sentinel-commander/client_api_key`, used by the mobile app) maps to `superadmin`. Treat it like a root password.
- `ip_whitelist` in `config.yaml` can restrict each role to CIDR ranges; a request from elsewhere gets `403`.
- Pass the key in the header, never in the URL. The only exception is `/api/logs/tail/…`, which also accepts `?api_key=` for streaming clients.

```mermaid
sequenceDiagram
    participant B as Browser
    participant S as Script
    participant SV as Sentinel
    participant DB as Database
    B->>SV: POST /login (username, password)
    SV->>DB: check local account / LDAP, read role
    alt TOTP enabled
        SV-->>B: TOTP form
        B->>SV: POST /login/totp (totp_code)
    end
    SV-->>B: Set-Cookie session (role, born, session id)
    B->>SV: POST /api/... + cookie + X-CSRF-Token
    SV->>SV: session revoked? older than session_max_hours? CSRF valid?
    SV-->>B: 200 / 401 / 403
    S->>SV: GET /api/v1/issues + X-API-Key
    SV->>DB: verify_api_key -> scope
    SV->>SV: scope -> role (+ root visibility)
    SV-->>S: 200 JSON / 401 (bad key) / 429 (too many bad keys)
```

A phone registered for an account can also sign single requests (headers `X-Phone-Key`, `X-Phone-Nonce`, `X-Phone-Expires`, `X-Phone-Signature`); only the listed [actions](../admin/access.md#phone-key) accept it, and a signed request is judged by the signature alone.

### Roles and scopes

Roles, from the weakest: `viewer` < `operator` < `admin` < `superadmin`. In the tables below **any** means any authenticated caller (including a read-only key); **operator** means any role except `viewer`.

An API key does not inherit the role of the user who created it. The role comes from the key's **scope**:

| Scope | Role of the request | Sees the ROOT channel | Who may issue it |
|---|---|---|---|
| `read` | `viewer` | no | admin, superadmin |
| `read:issues` | `viewer` | no | admin, superadmin |
| `read:root` | `viewer` | **yes** | admin, superadmin |
| `read:display` | only `GET /api/display` | no | admin, superadmin |
| `write` | `admin` | yes | superadmin |
| `write:actions` | `admin` | yes | superadmin |
| `admin:users` | `superadmin` | yes | superadmin |
| `admin` (legacy) | `superadmin` | yes | superadmin |

!!! warning "The ROOT channel disappears silently"
    With `read` or `read:issues`, findings from the ROOT channel are simply absent from responses — no error, no flag. Use `read:root` when a read-only tool must see them. Unknown scopes fall back to `viewer`.

A key made by a person acts under their name in records: `jan (phone)` in the audit log, acknowledgements, resolved findings, comments and commands. Its rights are its scope, never more than its creator has now. Settings and data stored for a user (chat history, look, order of findings, notification log) stay separate for the key. A key without a creator is recorded as `apikey:<name>`.

An admin sees and revokes only the keys they created; a superadmin sees all of them. The secret is returned once, at creation.

### Errors and limits

| Status | Meaning |
|---|---|
| `400` | Invalid parameter or body (`{"error": "..."}`) |
| `401` | Not authenticated. Requests with `X-Requested-With: XMLHttpRequest` get JSON; others are redirected to `/login` |
| `403` | Authenticated but the role is too low, CSRF token missing (`X-CSRF-Error: 1` header), IP banned or outside `ip_whitelist` |
| `404` | Unknown object, or a feature that is switched off (for example `/api/autonomy`) |
| `429` | Rate limit hit |
| `500` | Server error, `{"error": "..."}` |

| Limit | Default | Config key |
|---|---|---|
| Agent ingest (`/api/v1/agent/ingest`, `/api/v1/ingest/bulk`) | 600 requests/min per IP (flood guard) and 30 requests/min per authenticated agent | `security.rate_limit_ingest`, `security.rate_limit_ingest_host` |
| Sensor and cluster status ingest (`/api/aegis/ingest`, `/api/overwatch/ingest`) | 600 requests/min per IP; the token in the header must belong to a registered machine before the body is read (a token in the body instead: body at most 64 KB) | — |
| Chat (`/api/chat`, `/api/chat/stream`) | 60 requests/min per IP | `security.rate_limit_chat` |
| File upload (`/api/upload_file`) | 10 requests/min per IP | `security.rate_limit_upload` |
| Invalid API keys | 20 per minute per IP, then `429` | — |
| Failed logins | 5 attempts, then the IP is banned for 300 s | `security.login_max_attempts`, `security.login_ban_time` |

Addresses in `security.whitelist` are exempt from rate limits and bans.

An unexpected failure answers with a short sentence and a code; the detail is only in the server log (2026.12.199). `GET /api/v1/issues` also carries `assigned_to`, whom a finding is assigned to.

## Endpoints

### Login, session and 2FA

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/` | any | Web interface (HTML) |
| GET, POST | `/login` | public | Login form; POST with `username`, `password` |
| POST | `/login/totp` | public | Second login step with `totp_code` (brute-force protected) |
| POST | `/login/passkey/options` | public, after the password | Challenge for a passkey: body `{origin}` |
| POST | `/login/passkey` | public, after the password | Second login step with a passkey in place of the code |
| GET | `/logout` | public | Ends the session and redirects to `/login` |
| GET | `/api/2fa/status` | any | 2FA state of the current user |
| POST | `/api/2fa/setup` | any | New TOTP secret, provisioning URI and QR code (base64 PNG) |
| POST | `/api/2fa/enable` | any | Enable 2FA after verifying the first code |
| POST | `/api/2fa/disable` | any / admin | Disable your own 2FA with a valid `code`; an admin may pass `username` of another user |
| GET | `/api/2fa/passkeys` | web session | Your passkeys (name, address, created, last used) |
| POST | `/api/2fa/passkeys/options` | web session | Start adding one: `{password, origin}`; needs TOTP on |
| POST | `/api/2fa/passkeys` | web session | Store it: `{name, credential}` |
| POST | `/api/2fa/passkeys/delete` | web session | Remove one: `{password, id}` |
| POST | `/api/me/phone-keys` | public, full sign-in in the body | Register the [key of a phone](../admin/access.md#phone-key): `{username, password, code, public_key, name}` (EC P-256, SPKI, base64); admin or superadmin (from 2026.12.204) |
| POST | `/api/me/phone-keys/challenge` | public | `{key_id}` -> `{nonce, expires}` (60 s, single use) |
| GET | `/api/me/phone-keys` | any | Your phone keys; a superadmin sees all |
| DELETE | `/api/me/phone-keys/<key_id>` | any | Remove one (your own; a superadmin any) |
| GET | `/api/sso/status` | any | Whether single sign-on to Alert is set up |
| GET | `/api/sso/alert` | any | Redirect to Alert with a one-time ticket; not with an API key |

### Issues (findings)

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/v1/issues` | any | Active findings as JSON with raw DB fields; `?include_ignored=1` adds ignored ones (see example below); `view` see [below](#the-finding-for-reading-view) |
| GET | `/api/v1/status` | any key or login | Numbers only for dashboards and Home Assistant: open findings by severity and machines online, offline and waiting for approval (`machines.waiting`; they are in `machines.total`, not in `machines.offline`), plus version and time. No machine names or finding texts; follows the machine scope of the key |
| GET | `/api/display` | any key or login, the only address of a `read:display` key | Everything a [wall display](#what-a-wall-display-gets) shows, with an `ETag` (from 2026.12.202) |
| GET, POST | `/dashboard/approve` | admin without limits, web session | Page (not JSON) that approves a new [wall display](../admin/access.md#pairing-a-wall-display): the code, the settings and the password again; `404` when `dashboard` is not set up (from 2026.12.202) |
| GET, POST | `/dashboard/link` | admin without limits, web session | Page (not JSON) **Add a display**: the code on the screen, the address (when the display is not found), how long the key is valid and the password; `GET` without a sign-in only asks to sign in. `404` with `dashboard.pairing: false` (from 2026.12.203) |
| POST | `/api/dashboard/display-key` | admin without limits; not an API key | Key for a new display, for the app: `{url, days, password}`, `url` is the `https` address of the dashboard, `days` 365, 90 or 30; `password` in a web session (the app sends name and password with Basic). Answer `{id, key, secret, expires_at}`, the key has the scope `read:display` (from 2026.12.203) |
| GET | `/api/dashboard/displays` | admin without limits, web session or phone signature | Wall displays with their settings (from 2026.12.204) |
| PUT | `/api/dashboard/displays/<key_id>` | admin without limits, web session or phone signature | Save settings: `name`, `lang`, `size`, `globe`, `pulses`, `weak`, `hide`, `public`, `night`, `sound`; an unknown field or value is `400` |
| GET | `/api/issues/meta` | any | Channels, detectors and statuses present among active findings |
| GET | `/api/modal_issues/<channel>` | any | Rendered finding cards of one channel (HTML fragment); ROOT only for admins |
| POST | `/api/issues/reorder` | any | Save your own card order in a channel (`channel`, `order`) |
| GET | `/api/issues/triage` | any | Findings sorted for triage |
| GET | `/api/issues/history` | any | Resolved findings (history); `?lang=` for `view.title` |
| GET | `/api/issues/ignored` | any | Ignored keys |
| GET | `/api/issues/with_deps` | any | Findings that declare a dependency (for the dependency graph) |
| GET | `/api/issues/comment_counts` | any | Comment count per finding |
| GET | `/api/issues/<key_b64>/detail` | any | Finding with its full timeline; `advice` (`why`, `steps`) for the detectors that have a text, otherwise `null`; `lang=cs\|en`. ROOT findings need admin or `read:root` |
| GET | `/api/issues/<key_b64>/timeline` | any | Older timeline (comments and actions only) |
| GET | `/api/issues/<key_b64>/incident_timeline` | any | Chronology merged from all sources |
| GET | `/api/issues/<key_b64>/markdown` | any | Finding as Markdown for copying |
| GET | `/api/issues/<key_b64>/postmortem` | any | Model-generated postmortem in Markdown |
| GET | `/api/issues/<key_b64>/similar` | any | Similar historical findings (text similarity) |
| GET | `/api/issues/<key_b64>/changes` | any | What changed shortly before the finding appeared |
| GET | `/api/issues/<key_b64>/telemetry_context` | any | Telemetry around the moment of the finding (no model call) |
| GET | `/api/issues/<key_b64>/runbook` | any | Runbook assembled from verified fixes |
| GET | `/api/issues/<key_b64>/fix_attempts` | any | Recorded interventions and whether they worked |
| GET, POST, DELETE | `/api/issues/<key_b64>/depends` | any / admin / admin | Read, add or remove a dependency on another finding |
| GET | `/api/issues/<key_b64>/blocked_by` | any | Findings that depend on this one |
| GET | `/api/issues/<key_b64>/comments` | any | Comments |
| POST | `/api/issues/<key_b64>/comments` | any | Add a comment |
| DELETE | `/api/issues/comments/<comment_id>` | admin, or its author | Delete a comment |
| GET | `/api/issues/<key_b64>/tags` | any | Tags of a finding |
| POST | `/api/issues/<key_b64>/tags` | admin | Add a tag |
| DELETE | `/api/issues/tags/<tag_id>` | admin | Remove a tag |
| GET | `/api/issues/tags/all` | any | All tags in use |
| GET | `/api/issues/tags/counts` | any | Number of findings per tag |
| POST | `/api/issues/<key_b64>/label_color` | admin | Set the colour label of a card |
| POST | `/api/issues/<key_b64>/acknowledge` | admin | Acknowledge |
| POST | `/api/issues/<key_b64>/unacknowledge` | admin | Remove acknowledgement |
| POST | `/api/issues/<key_b64>/resolve` | admin | Mark as resolved by a person; the detector raises it again if the problem persists |
| POST | `/api/issues/<key_b64>/recheck` | operator | Check deterministically whether the finding still applies |
| POST | `/api/issues/<key_b64>/ignore` | admin | Ignore permanently; enforced where findings are created, so it does not come back |
| DELETE | `/api/issues/<key_b64>/ignore` | admin | Cancel ignoring |
| POST | `/api/issues/<key_b64>/delete` | admin | Delete the finding |
| DELETE | `/api/issues/<key_b64>/delete` | admin | Delete the finding (REST form) |
| POST | `/api/issues/delete_all/<channel>` | admin | Delete all active findings of a channel |
| POST | `/api/issues/<key_b64>/severity` | admin | Override severity |
| POST | `/api/issues/<key_b64>/assign` | admin | Assign to a user |
| POST | `/api/issues/<key_b64>/merge` | admin | Merge into another finding |
| POST | `/api/issues/<key_b64>/false_positive` | admin | Create a false-positive rule from the finding |
| POST | `/api/issues/bulk_acknowledge` | admin | Acknowledge several findings |
| GET | `/api/digest/changes?hours=24` | `incidents.read` | What changed in the last 1 to 720 hours: findings opened and closed (with reason, note and author), machines that joined and machines that went quiet. Facts from the database, no AI; limited to the caller's machine scope |
| POST | `/api/issues/bulk_resolve` | admin | Close several findings as handled: body `{keys: [base64 key, up to 200], note}`; the note is required and is kept with the author in the history |
| POST | `/api/issues/bulk_snooze` | admin | Put off several findings: body `{keys: [base64 key, up to 200], hours: 0–168}`; `0` takes it back. Answer `{count, skipped, snoozed}`, `snoozed` = the findings that were not put off before |
| GET | `/api/issues/planned_changes` | admin | Open findings about changed files with the same SSH logins at about the same time, offered to be confirmed together: `{groups: [...]}` |
| POST | `/api/issues/planned_changes` | admin | Close them as a planned change: body `{findings: [{key, rev}] (1 to 200), note}`; a finding that has changed since it was listed stays open |
| POST | `/api/issues/bulk_severity` | admin | Set severity of several findings |
| POST | `/api/issues/bulk_assign` | admin | Assign several findings |
| POST | `/api/issues/export_csv` | any | CSV of selected findings |
| POST | `/api/issues/snooze` | admin | Snooze for `hours` (1–168) |
| POST | `/api/issues/unsnooze` | admin | Cancel snooze |
| GET | `/api/ignored` | any | Ignored findings with who, when and whether they still report |
| DELETE | `/api/ignored/<key_b64>` | admin | Remove a key from the ignore list |
| GET | `/api/snooze/rules` | any | Snooze rules |
| POST | `/api/snooze/rules` | admin | Add a snooze rule |
| PUT | `/api/snooze/rules/<rule_id>` | admin | Replace a window, same body as adding; it stays on or off (from 2026.12.204) |
| DELETE | `/api/snooze/rules/<rule_id>` | admin | Delete a snooze rule |
| POST | `/api/snooze/rules/<rule_id>/toggle` | admin | Enable or disable a snooze rule |
| GET | `/api/suppress/rules` | any | Suppression rules |
| POST | `/api/suppress/rules` | admin | Add a suppression rule |
| DELETE | `/api/suppress/rules/<rule_id>` | admin | Delete a suppression rule |
| GET | `/api/false_positives` | admin | False-positive rules |
| DELETE | `/api/false_positives/<fp_id>` | admin | Delete a false-positive rule |
| GET | `/api/incidents` | any | Active findings grouped into incidents by time of creation (`window`, `min_size`); ROOT only for superadmin |
| POST | `/api/incidents/analyze` | operator | Model marks cause and consequences in a group (`incident_id` or `keys`) |
| GET | `/api/overview` | any | Overview tiles, trend, heatmap; `todo`: the first findings to deal with for each filter (`items`, `filters`, `totals`); `nove_24h`: new critical and security findings in 24 hours; `since=<ISO time>` adds what appeared and disappeared; `agenti.cekaji`, `agenti.cekaji_hosty`: machines waiting for approval |
| GET | `/api/host/<hostname>` | any | Host card: agent, active findings, AI sessions, 24 h telemetry; `agent.pending` = waits for approval; `?lang=` for the titles of the findings |
| GET | `/api/hosts/<host>/profile` | any | What a normal day looks like on this host |
| GET | `/api/hosts/<host>/blast_radius` | any | Who is affected if this host fails |
| GET | `/api/channel-colors` | any | Colours of channels for the UI |
| GET | `/api/alerts/host_heatmap` | any | Host × time heatmap of findings |
| GET | `/api/alerts/timeline` | any | Timeline of findings |
| GET | `/api/search` | any | Full-text search across findings, agents and wiki |
| GET | `/api/root_audit` | admin | Root session audit (latest N per server, active always included); also `read:root` keys, like the ROOT channel |
| GET | `/api/root_audit/history` | admin | Full root session history with filters and paging; also `read:root` keys. Filters: `server`, `ip`, `osoba` (substring of key owner, fingerprint or VPN user), `person` (exact person key `kind\|label`), `od` / `do` (ISO date), `aktivni=1`, `externi=1`, `q` (search in all columns); paging `limit` (1–500, default 50), `offset`. Answer: `{total, rows, limit, offset}` |
| GET | `/api/root_audit/people` | admin | The same history grouped by person: active sessions plus the last `recent` ended ones (0–50, default 3); same filters. Answer: `{people: [{key, osoba, total, active, servers, first, last, rows, hidden}], total, recent}` |
| GET, POST | `/api/root_audit/learned` | admin (GET also `read:root` keys) | Logins learned in the first days of the machines: `{rows: [{ip, who, owner, hosts, since, last, logins, rejected}], days}`; `who` is the fingerprint of the key or the method. POST `{ip, who, rejected}` rejects a pair (its next login is a finding) or accepts it again |
| GET | `/api/ai_sessions` | admin | Captured AI tool sessions; running ones always, finished ones capped per host; also `read:root` keys |
| GET | `/api/dashboard` | any | Dashboard counters and charts |
| GET | `/api/get_status_html` | any | Status block for the UI (HTML fragment) |

### Analytics and reports

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/analytics/resolution_time` | any | Average resolution time per detector (`plugin_label`: its name for a person, `?lang=`) |
| GET | `/api/analytics/slo` | any | Uptime and error budget per host |
| GET | `/api/analytics/flapping` | any | Most frequently re-appearing findings (`plugin_label`) |
| GET | `/api/analytics/alert_fatigue` | any | Noise statistics per detector (`plugin_label`) |
| GET | `/api/analytics/changes_recent` | any | New findings in the last window (default 1 h) |
| GET | `/api/analytics/forecast` | any | Linear forecast of finding counts |
| GET | `/api/analytics/health_forecast` | any | Weekly outlook of what is likely to fail next |
| GET | `/api/analytics/dependencies` | any | Derived dependencies between hosts with source and confidence |
| GET | `/api/analytics/config_drift` | admin | Hosts that diverged from the majority |
| POST | `/api/analytics/docs_check` | any | Statements in documentation that no longer hold |
| GET | `/api/analytics/baseline` | any | Host baselines, seasonality, quiet places |
| GET | `/api/analytics/work_queue` | any | Work queue ordered by impact × confidence |
| GET | `/api/analytics/incident_patterns` | any | Common denominators, systemic problems, cascades |
| GET | `/api/analytics/playbooks` | any | Procedures derived from manual fixes that worked |
| GET | `/api/analytics/degradation` | any | Metrics that grow but have not crossed a threshold yet |
| GET | `/api/analytics/missing_signals` | any | Metrics that stopped arriving |
| GET | `/api/analytics/false_alarms` | any | Findings that repeatedly resolve on their own |
| GET | `/api/fix_attempts/stats` | any | How many interventions actually worked |
| POST | `/api/fix_attempts/verify_now` | admin | Evaluate recorded interventions now |
| GET | `/api/reports/monthly_trend` | any | Finding counts per month, last 12 months |
| GET | `/api/reports/sla_compliance` | any | Share of findings resolved within SLA |
| GET | `/api/reports/plugin_efficiency` | any | True/false positives per detector. `plugin` is the internal name, `plugin_label` the name for a person (`?lang=`) |
| POST | `/api/reports/capacity_plan` | any | Model-written capacity plan from telemetry |
| GET | `/api/health/history` | any | Instance health history |

### Actions, autofix and SSH

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/v1/actions` | any | Proposed actions; by default the review queue (pending and dry run) |
| GET | `/api/v1/actions/<aid>/audit` | any | Lifecycle audit of one action |
| GET | `/api/actions/audit_log` | any | Audit log of all actions, newest first |
| POST | `/api/v1/actions/<aid>/review` | admin | Mark a dry-run action as reviewed (no execution) |
| POST | `/api/v1/actions/<aid>/execute` | admin | Approve and execute |
| POST | `/api/v1/actions/<aid>/update-command` | admin | Edit the command before execution |
| POST | `/api/v1/actions/<aid>/delete` | admin | Discard the proposal |
| POST | `/api/actions/plan_context` | admin | What is known about an intervention before it runs |
| POST | `/api/issues/<key_b64>/analyze` | any | Send the finding and the tail of its log to the model; result stored as a comment |
| POST | `/api/issues/<key_b64>/reanalyze` | admin | Run the analysis again |
| POST | `/api/issues/<key_b64>/diagnose` | admin | Model proposes read-only diagnostic steps from a fixed catalogue |
| POST | `/api/issues/<key_b64>/diagnose/run` | admin | Run approved steps and let the model evaluate the output |
| POST | `/api/issues/<key_b64>/remediation_plan` | any | Ladder of interventions from observation to hard restart |
| POST | `/api/issues/<key_b64>/causal_chain` | any | Cause → consequence tree |
| POST | `/api/issues/<key_b64>/hypotheses` | any | Several hypotheses with probabilities |
| POST | `/api/issues/<key_b64>/fix_attempt` | admin | Record an intervention; verified after about 15 min |
| GET | `/api/v1/allowed-commands` | any | Command allowlist |
| POST | `/api/v1/allowed-commands` | admin | Add an allowlist rule |
| PUT | `/api/v1/allowed-commands/<rid>` | admin | Update a rule |
| DELETE | `/api/v1/allowed-commands/<rid>` | admin | Delete a rule |
| GET | `/api/v1/allowed-commands/export` | admin | Download the allowlist as JSON |
| POST | `/api/v1/allowed-commands/import` | admin | Import the allowlist (`merge` or `replace`) |
| GET | `/api/allowlist/auto_execute_suggestions` | admin | Rules with a proven success rate, candidates for the Auto-execute flag (which only records a match, it never runs a command) |
| POST | `/api/ssh/execute` | admin | Run one allowlisted command over SSH |
| POST | `/api/ssh/stream` | admin | Same, output streamed as SSE |
| POST | `/api/ssh/batch` | admin | One command on several hosts in parallel, result per host |
| GET | `/api/autonomy` | admin | Autonomy settings and history (`limit`); `404` when autonomy is off |

Status of an executed action: `executed`, `failed`, `unknown` (no answer in time) or `simulated` (nothing ran, `DEBUG_MODE`; from 2026.12.203). A simulated run does not move the finding on.

### Agents and satellites

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/agents/list` | any | Registered agents (never tokens) with `cluster` and `issues: {count, worst}`; ROOT counted only for admins; `load` = `{disk, disk_path, age: {disk}}`: the fullest watched disk in percent, its path and the age of the value in seconds, `{}` = nothing known. A machine waiting for approval has the status `PENDING`. `via_proxy` = the name of the [proxy](../components/proxy.md) the last report came through, or `null` |
| GET | `/api/agents/detail` | any | Distinct agent groups for filters |
| GET | `/api/agents/<hostname>/detail` | any | Agent detail; `load` as in the list |
| GET | `/api/agents/<hostname>/issues` | any | Active findings of the agent |
| GET | `/api/agents/<hostname>/telemetry` | any | Telemetry series of the agent |
| GET | `/api/agents/<hostname>/health_score` | any | Composite health 0–100 |
| GET | `/api/agents/<hostname>/health-score-legacy` | any | Older health score with breakdown |
| GET | `/api/agents/<hostname>/health_history` | any | Daily finding counts (sparkline) |
| GET | `/api/agents/health` | any | Health of all agents |
| GET | `/api/agents/compare` | any | Telemetry of two agents side by side |
| GET | `/api/agents/geomap` | any | Geographic position of agents by IP |
| GET | `/api/topology/data` | any | Nodes and edges for the topology graph; `?lang=`: the name of the group of machines without a group |
| POST | `/api/agents/register` | superadmin | Register or update an agent, returns its token |
| POST | `/api/agents/approve` | superadmin | Approve a machine that registered itself (`hostname`); its reports are accepted from then on |
| POST | `/api/agents/delete` | superadmin | Remove an agent |
| POST | `/api/agents/<hostname>/regenerate-token` | superadmin | New token for one agent |
| POST | `/api/agents/rotate_all_tokens` | superadmin | New tokens for all agents |
| POST | `/api/agents/ignore_offline` | admin | Do not report an agent as offline |
| POST | `/api/agents/<hostname>/maintenance` | admin | Maintenance mode (`minutes` or `clear`); findings are not stored meanwhile |
| POST | `/api/agents/group/<group_name>/maintenance` | admin | Maintenance for a whole group |
| POST | `/api/agents/<hostname>/group` | admin | Set the agent's group |
| POST | `/api/agents/<hostname>/notes` | admin | Save notes |
| GET | `/api/agents/<hostname>/labels` | any | Labels |
| POST | `/api/agents/<hostname>/labels` | admin | Set labels |
| GET | `/api/agents/<hostname>/heartbeat-timeout` | any | Heartbeat timeout of the agent |
| POST | `/api/agents/<hostname>/heartbeat-timeout` | admin | Set heartbeat timeout |
| GET | `/api/agents/<hostname>/thresholds` | any | Metric thresholds of the agent |
| POST | `/api/agents/<hostname>/thresholds` | admin | Add a threshold |
| DELETE | `/api/agents/thresholds/<tid>` | admin | Delete a threshold |
| POST | `/api/agents/<hostname>/ping` | admin | Ping / port check from the server |
| POST | `/api/agents/<hostname>/packages` | admin | Installed packages over SSH |
| POST | `/api/agents/<hostname>/cve_scan` | admin | Pending security updates over SSH |
| POST | `/api/agents/<hostname>/hw_metrics` | admin | Network, GPU, SMART and UPS data over SSH |
| GET | `/api/agents/<hostname>/scheduled_actions` | admin | Planned actions for the host |
| GET | `/api/agents/<hostname>/ssh_history` | admin | SSH commands run against the host |
| GET | `/api/agents/<hostname>/ssh_history/<record_id>` | admin | Full output of one SSH record |
| GET | `/api/agents/<hostname>/ssh_keys` | admin | Stored host keys (known_hosts) |
| POST | `/api/agents/<hostname>/ssh_keys/rescan` | admin | Rescan the host key |
| DELETE | `/api/agents/<hostname>/ssh_keys` | admin | Delete the stored host key |
| GET | `/api/sentinel-alerts/list` | any | Registered sentinel-alert instances and their status |
| POST | `/api/sentinel-alert/<hostname>/revoke-token` | superadmin | New token for a sentinel-alert instance |
| POST | `/api/sentinel-alert/<hostname>/set-url` | admin | Set the web UI URL of a sentinel-alert instance |
| GET | `/api/sentinel-hw/list` | any | Registered hardware units |
| POST | `/api/sentinel-hw/register` | superadmin | Register a hardware unit |
| POST | `/api/sentinel-hw/<hostname>/revoke-token` | superadmin | New token for a hardware unit |
| GET | `/api/sentinel-hw/<hostname>/live` | any | Live data of a unit, proxied by the server |
| POST | `/api/sentinel-hw/<hostname>/delete` | superadmin | Remove a hardware unit |
| GET | `/api/overwatch/summary` | any | Cluster node status summary (from the cluster status ingest) |
| GET | `/api/overwatch/nodes` | any | Cluster nodes (`cluster`, `jen_vadne=1` for faulty only, `limit`) |
| GET | `/api/overwatch/reporters` | any | Cluster status reporters: `host`, `cluster`, `naposledy`, `stari_s`, `online`, `uzlu`, `vadnych`, `ignorovanych` |
| GET | `/api/overwatch/detail` | any | One reporter (`host` required, `lang=cs\|en`): state, linked agent, active findings by area (`issues`) and metric `series`; `404` outside your scope |

### Aegis network sensor

Routes of the sensor integration. The sensor itself reports to `/api/aegis/ingest` (see [Ingest and inbound webhooks](#ingest-and-inbound-webhooks)); the routes below serve the Aegis window. Signature suppression is applied in Sentinel, not on the sensor.

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/aegis/overview` | any | Sensors with `age` and `online` (heard from within `online_seconds`, 180 s). Admins also get `alerts` (statistics for `hours`, 1–720, default 24) and the device count |
| GET | `/api/aegis/series` | any | Time series of one sensor: `host`, `hours` (1–168, default 24) → `{host, hours, points}` |
| GET | `/api/aegis/alerts` | admin | IDS alerts. Filters: `hours` (1–720), `severity` (1–3), `q`, `sid`, `ip`, `suppressed=1` (include suppressed), `group=1`, `limit` (1–500, default 100), `offset`. With `?lang=` each alert has `human` (what the rule means; for an unknown rule its text); `country` is the ISO code of the outside address (empty = unknown, or more countries in a group) |
| GET | `/api/aegis/alerts/<alert_id>` | admin | One alert with `src_info`, `dest_info` (address details) and `block_ip` (the external address that could be blocked, or `null`); `404` if unknown |
| POST | `/api/aegis/alerts/<alert_id>/explain` | admin | AI explanation of the alert, `{lang: "cs"\|"en"}`; answer `{reply}` (HTML-escaped) |
| GET | `/api/aegis/devices` | admin | Devices seen on the network in the last `days` (1–7, default 1), with address details; one row for each address and MAC, also when more sensors see the device |
| GET | `/api/aegis/devices/<ip>` | admin | One device with its peers (`days` 1–7) |
| GET | `/api/aegis/lookup` | admin | Search an address or domain `q` (required, `400` if empty) in the last `days` (1–30, default 7) |
| GET | `/api/aegis/suppress` | admin | Suppressed signatures `{items}` |
| POST | `/api/aegis/suppress` | admin | Suppress signature `{sid, ip, note}`; `ip` limits it to one address; without `ip` the open findings of that signature are resolved |
| DELETE | `/api/aegis/suppress/<sup_id>` | admin | Remove a suppression; `404` if unknown |
| GET | `/api/aegis/commands` | admin | Commands queued for a sensor (`host`) `{items}` |
| POST | `/api/aegis/rules_update` | admin | Ask a sensor (`{host}`) to update its rules; delivered in the next ingest reply; `404` for an unknown sensor; answer `{status, id}` |
| GET | `/api/aegis/blocks` | admin | Router blocks (`items` with address details), bans made by the machines themselves (`login_bans`) and the block `settings` |
| POST | `/api/aegis/blocks` | admin | Block an address `{ip, days (0–365, default from settings), reason, sid}`; answer `{ok, error}`, `400` on refusal |
| DELETE | `/api/aegis/blocks/<ip>` | admin | Unblock an address; answer `{ok, error}` |
| GET | `/api/aegis/address/<ip>` | admin | [Address audit](../components/alert-router.md#address-audit) from local sources: `info`, `alert`, `sensor` (30 days), `findings`, `login_bans`; `400` for an invalid address |
| POST | `/api/aegis/address/<ip>` | admin | **Sends the address** to public registries and to the reputation services Alert has a key for: `registry`, `network`, `abuse`, `geo`, `reputation`, `at`; a source that failed has `error`; `400` for a non-public address; audited |
| POST | `/api/aegis/sensors/trust` | superadmin | Confirm a sensor `{host}`, or take the confirmation back (`trusted: false`); `404` if unknown |
| DELETE | `/api/aegis/sensors/<host>` | superadmin | Remove a retired sensor, its waiting commands, samples and settings; closes its findings. Answer `{status, closed}`; `404` if unknown |
| GET, POST | `/api/aegis/sensors/<host>/settings` | superadmin | [Settings of a sensor](../components/aegis.md#settings-of-a-sensor-from-sentinel): POST `{home_networks, never_block, interval}`, an absent or empty one means the sensor's file; `400` `{error, key, value}` for a refused value. Answer `{settings, rev, sensor, trusted, limits}` |
| POST | `/api/aegis/block_settings` | admin | Save the blocking settings (JSON object); answer: the saved settings |
| POST | `/api/aegis/ha/<action>/<token>` | `X-HA-Key` header + one-time token | Action buttons of the Home Assistant notification; `action` is `block`, `unblock` or `analyze`; `401` wrong key, `404` unknown action, `400` refused token |
### Notifications and integrations

Personal notification settings exist for every role. `operator` and `viewer` get only messages between people: their answer has `messages_only: true`, only the category `messages`, and `ha_hosts`, the Home Assistant servers they may use. An API key needs the scope of an administrator, others get `403`.

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/me/notify` | any | Your ways, categories, minimum severity, quiet hours, reports, per-detector states and `routes`, the way of each category. `options.way_list` names the ways: `id` (`ha`, `email`, `app`, `webhook`, `ntfy`, `teams_me`), `name` in the language of `?lang=`, `ready` (it can be chosen). Secrets are never returned, only `<name>_set`. With an API key it answers for the creator of the key |
| POST | `/api/me/notify` | any, not with a key | Save your settings. This address, `undo` and `test` answer an API key with `403` and `code: "key"`. `routes`: `{category: {main, backup}}` with an `id` of a way or an empty string; `digest` and `reports` take only `main`; without `routes` the stored ones stay. Further fields: `app_on`, `webhook_on`, `ntfy_on`, `ntfy_server`, `teams_me_on`, `page` (the address links lead to). `webhook_url`, `webhook_secret`, `ntfy_topic`, `ntfy_token` and `teams_me_url` are only written: an empty value keeps the stored one, `<name>_clear` deletes it. The answer has `undo`, a token for the next endpoint |
| POST | `/api/me/notify/undo` | any, not with a key | Put back the settings from before the last save (`undo`: its token); `409` when it is no longer the last save |
| GET | `/api/me/notify/detectors` | admin | Detectors per category for per-detector states |
| POST | `/api/me/notify/test` | any, not with a key | Test message one of your ways (`target`) |
| GET | `/api/me/phones` | any, session only | Your phones. This and the following addresses refuse API keys with `403` |
| POST, GET, DELETE | `/api/me/phones/pair` | any, session only | Start the pairing (the answer has `uri`, the content of the QR code), its state with the fingerprint, cancel it |
| POST | `/api/me/phones/pair/finish` | any, session only | `{id, same}`: `same: true` confirms the fingerprint, `false` deletes the phone |
| DELETE | `/api/me/phones/<id>` | any, session only | Disconnect a phone |
| POST | `/api/me/phones/<id>/test` | any, session only | Test message to one phone |
| GET, POST | `/api/integrations/app` | superadmin | Settings of the [service for the phone application](../admin/channels.md#phone-application); the source key is only written |
| POST | `/api/integrations/app/check` | superadmin | Check the connection to the service |
| GET | `/api/integrations/app/stats` | superadmin | Statistics of the notification transfers: `{problem, reachable, last_sent, needs, stats}`; counts and times only. Needs sentinel-notify 2026.12.004 (`problem: "old"` for an older one) |
| GET | `/api/duty?month=2026-12` | any | [Duty of the day](../admin/duty.md): who is on duty now and the plan of the month. `404` when the duty is not set up, `400` for a wrong month. With an API key `me` is the creator of the key. Logins and problems of the mapping are only in the answer for a signed-in superadmin |
| GET | `/api/alert/status` | any | Whether the globe and the numbers of Alert can be read: `globe`, `views`, `code` (`off` = not set up, `not_allowed` = an account or key limited to some machines) |
| POST | `/api/alert/ticket` | any | One-time address of the globe for the phone application (`look`: `dark`, `light`; `lang`), valid for 60 seconds |
| GET | `/api/alert/view/<name>` | any | Numbers of Alert: `summary`, `stream`, `countries`, `asn`, `trends`, `honeypot`, `devices`. The answer has `at`, `max_age` and `data`; `503` with `Retry-After` when Alert does not answer or is older than 2026.12.090 |
| GET | `/api/notify_log` | any | Sent notifications (`failed=1`, `limit`); superadmin may pass `all=1`. Operators, viewers and people limited to machines get only messages and tests of their own |
| GET | `/api/integrations/<name>/status` | any | State of `teams`, `mqtt` or `smtp` |
| POST | `/api/integrations/<name>/toggle` | admin | Switch `teams` or `mqtt` on/off |
| POST | `/api/integrations/<name>/save` | admin | Save integration settings to memory and `config.yaml` |
| POST | `/api/integrations/<name>/test` | admin | Send a real test message |
| GET | `/api/webhooks/deliveries` | admin | History of outbound webhook deliveries |
| GET | `/api/rt/tickets` | any | Tickets from the ticket system (when configured) |
| POST | `/api/rt/comment` | operator | Comment on a ticket |
| POST | `/api/rt/take` | operator | Take a ticket |
| POST | `/api/rt/status` | operator | Change ticket status |

### Messages between people

For a signed-in person, or for an API key with the right to messages. What people write is plain text.

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/messages` | any | Conversations with the last message and the number of unread: the channel, private ones, discussions at findings the person may see |
| GET | `/api/messages/unread` | any | `{unread}` |
| GET | `/api/messages/people` | any | People to write to |
| GET | `/api/messages/duty` | any | Who is on duty now, to write to them |
| GET | `/api/messages/talks/<talk>` | any | Messages of one conversation (`before`, `after`, `limit`); `<talk>` is `channel`, a number, or `f:` and the key of a finding |
| POST | `/api/messages/talks/<talk>` | any | `{text}` to the channel or an existing private conversation |
| POST | `/api/messages/private` | any | `{to, text}` starts or continues a private conversation |
| POST | `/api/messages/read` | any | `{talk, id}`: read up to this message |
| DELETE | `/api/messages/<id>` | any | Delete your own message |
| GET | `/api/messages/export` | any | Your own copy of your messages |

At most 20 messages and comments a minute and 200 an hour for one person. A refusal has `code`, for example `slow_down` with `retry_after`, or `key_right` for a key without the right.

### Predictions and telemetry

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/predictions/overview` | any | What will happen, what is changing, how many are stable (`horizon`, `host`, `lang`) |
| GET | `/api/predictions/host` | any | Daily series of one host plus projection (`host`, `days`, `lang`) |
| GET | `/api/predictions` | any | Older prediction list |
| GET | `/api/predictions/capacity` | any | Time until disk/RAM is full from a linear trend |
| GET | `/api/predictions/capacity_context` | any | What drives the growth |
| POST | `/api/predictions/toggle_hidden` | admin | Hide or show a metric in predictions |
| POST | `/api/predictions/reset_hidden` | admin | Show all hidden metrics again |
| POST | `/api/telemetry/compare` | any | Compare a baseline window with the current one |

### AI, chat and knowledge base

| Method | Path | Role | Description |
|---|---|---|---|
| POST | `/api/chat` | any | Chat message or command (`message`); admin-only commands answer with a refusal for lower roles |
| POST | `/api/chat/stream` | any | Model answer streamed as SSE |
| GET | `/api/chat/pending` | any | Your answers still being produced or not yet confirmed by the browser: `{answers}` |
| POST | `/api/chat/pending/ack` | any | Confirm an answer as received: `{id}` |
| POST | `/api/analyze/active_issues` | admin | Model summary of active findings |
| POST | `/api/analyze/correlate` | admin | Model correlation of active findings |
| POST | `/api/analyze/trend_report` | any | Trend report |
| POST | `/api/analyze/auto_clusters` | any | Algorithmic grouping, optionally named by the model |
| GET | `/api/analyze/daily_digest` | any | Last daily digest |
| POST | `/api/analyze/daily_digest` | admin | Generate the digest now |
| POST | `/api/analyze/infra_joke` | any | Joke about the current state, from templates |
| GET | `/api/analyze/infra_joke_log` | any | Last 20 jokes |
| POST | `/api/correlate` | admin | Compare an external attack timeline (file or text) with what Sentinel recorded |
| POST | `/api/correlate/explain` | admin | Model summary of that correlation |
| POST | `/api/analyze_single_file` | any | Analyse one log file |
| POST | `/api/analyze_group_complex` | any | Analyse a group of log files |
| POST | `/api/set_active_log` | any | Choose the log the chat works with |
| POST | `/api/upload_file` | any | Upload a file for analysis (rate-limited) |
| GET | `/api/logs/list` | any | Log files in the log directory; an empty list when it does not exist |
| GET, POST | `/api/logs/view` | any | Content of one log file (`filename`); `lines` (up to 20000) returns only its end |
| GET | `/api/logs/tail/<filename>` | any | Tail of a log file |
| POST | `/api/ai/feedback` | any | Rate an answer |
| GET | `/api/ai/feedback/stats` | any | Share of useful answers |
| GET | `/api/ai/runtime_stats` | any | Cache, token budget and inconsistencies |
| GET | `/api/ai/token_stats` | any | Daily token statistics, 30 days |
| POST | `/api/ai/explain_block` | any | Why a command was blocked and what to use instead |
| GET | `/api/ai/allowlist_suggestions` | admin | Commands the model proposes repeatedly and that are safe |
| GET | `/api/ai/audit` | admin | What the model received, returned and what happened |
| POST | `/api/ai/eval/run` | admin | Run the evaluation suite in the background |
| GET | `/api/ai/eval/results` | any | Last evaluation runs |
| GET | `/api/ai/evals/from_incidents` | admin | Test cases generated from verified fixes |
| GET | `/api/ai/training_export` | admin | Finding → verified fix pairs |
| GET | `/api/ai/kb/export` | admin | Export the learned knowledge base |
| POST | `/api/ai/kb/import` | superadmin | Import a knowledge base (format and checksum verified) |
| GET | `/api/prompts` | admin | Current prompts |
| PUT | `/api/prompts/<name>` | admin | Create or override a prompt |
| DELETE | `/api/prompts/<name>` | admin | Delete a prompt override |
| GET | `/api/benchmark/models` | any | Models offered by the model endpoint |
| POST | `/api/benchmark/run` | admin | Benchmark models |
| GET | `/api/ai/overview` | admin | AI window: mode, model, gateway state and its backends |
| POST | `/api/ai/gateway` | superadmin | Save `ai_gateway` (`enabled`, `url`, `api_key` write-only, `clear_api_key`) |
| POST | `/api/ai/gateway/test` | superadmin | Test a gateway: `/health` and the list of models |
| GET | `/api/queue/details` | any | Requests in flight and queued tasks |
| DELETE | `/api/queue/<item_id>` | admin | Cancel a queued task |
| POST | `/api/queue/workers` | admin | Number of workers |
| GET | `/api/kb/files` | any | Knowledge base files |
| GET | `/api/kb/search` | any | Full-text search in knowledge base files |
| POST | `/api/kb/upload` | admin | Upload a file |
| POST | `/api/kb/delete` | admin | Delete a file |
| POST | `/api/kb/reindex` | admin | Reindex the knowledge base |
| POST | `/api/rag/reindex` | admin | Rebuild the vector index |
| GET | `/api/rag/status` | any | Index state |
| GET | `/api/rag/info` | any | Index details |
| GET | `/api/runbooks` | any | Runbooks |
| GET | `/api/runbooks/<issue_type_b64>` | any | Runbook for a finding type |
| POST | `/api/runbooks/generate` | admin | Generate a runbook with the model |
| DELETE | `/api/runbooks/<rb_id>` | admin | Delete a runbook |
| GET | `/api/wiki` | any | Wiki pages |
| GET | `/api/wiki/<slug>` | any | One wiki page |
| POST | `/api/wiki` | admin | Save a wiki page |
| DELETE | `/api/wiki/<slug>` | admin | Delete a wiki page |
| GET | `/api/comments/templates` | any | Comment templates |
| POST | `/api/comments/templates` | admin | Add a template |
| DELETE | `/api/comments/templates/<tid>` | admin | Delete a template |

### Users, roles, API keys and sessions

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/local_users` | superadmin | Local accounts plus `config_account`, `min_length` (minimum password length) and the allowed `roles` |
| POST | `/api/local_users` | superadmin | Create an account `{username, password, role (default viewer), note}`; `400` with `{status: "error", message}` for an invalid name, weak password or existing account |
| POST | `/api/local_users/<username>/password` | superadmin | Set a new password `{password}`; the account's sessions are logged out (`sessions_revoked`); `404` for an unknown account |
| POST | `/api/local_users/<username>/enabled` | superadmin | Enable or disable `{enabled}`; disabling logs the sessions out; you cannot disable your own account |
| DELETE | `/api/local_users/<username>` | superadmin | Delete the account and log its sessions out; you cannot delete your own account |
| GET | `/api/users/roles` | superadmin | Users with role and audit data (`auth_source`, `last_login`, `login_count`, `online_seconds` …) |
| POST | `/api/users/roles` | superadmin | Set a role (`username`, `role`: viewer, operator, admin, superadmin) |
| DELETE | `/api/users/roles/<username>` | superadmin | Remove a stored role |
| GET | `/api/users/list` | any | Users for the assignee picker |
| GET | `/api/users/perms` | superadmin | Limits of the users, the list of permissions, known machines and clusters |
| POST | `/api/users/perms` | superadmin | `{username, perms, scope}`; `null` means everything |
| POST | `/api/users/perms/preview` | superadmin | `{scope}`: which machines it opens, nothing is saved |
| DELETE | `/api/users/perms/<username>` | superadmin | Back to everything the role allows |
| GET | `/api/security_center` | admin | Posture of every machine with an agent, weak spots and risk. `action` = a person has to act: another account with UID 0, an account without a password, empty passwords over SSH, or an exploited vulnerability with a fix; an accepted risk does not count |
| GET | `/api/security_center/host/<host>` | admin | One machine with its `findings` and `why`, a sentence for each weak spot in `flags` (`?lang=`) |
| GET | `/api/vulns/overview` | admin | Machines with vulnerability counts and the state of the data |
| GET | `/api/sbom/cyclonedx` | admin | SBOM in CycloneDX 1.5 JSON (a download): every machine with an inventory you may see, or one with `?host=`. Machines are `device` components that depend on their packages (package URLs), the vulnerabilities found point at the affected packages |
| GET | `/api/vulns/host/<host>` | admin | Vulnerabilities of one machine (KEV first, then severity, then EPSS) |
| POST | `/api/vulns/refresh` | superadmin | Download the advisory data now |
| GET | `/api/vulns/cves` | admin | CVEs of the machines here |
| GET | `/api/vulns/cve/<ident>` | admin | One CVE or advisory: description, KEV, EPSS, fixed versions, affected machines |
| POST | `/api/security_center/accept` | admin | Accept a weak spot (`hosts`, `flag`, `days` default 30, `note`) |
| POST | `/api/security_center/revoke` | admin | Take an accepted risk back (`host`, `flag`) |
| POST | `/api/security_center/host/<host>/analyze` | admin | Ask the model about the posture of one machine |
| GET | `/api/agent_proposals` | admin | Reactions agents propose; `?status=pending/approved/rejected/executed/not_run/closed/expired`, `limit` |
| POST | `/api/agent_proposals/<host>/<id>/<approve\|reject>` | admin | Decide a pending proposal (final; 409 when already decided or expired) |
| GET | `/api/apikeys` | admin | API keys (admin: own only; superadmin: all). Metadata only |
| POST | `/api/apikeys` | admin | Create a key `{name, scope, expires_at, hosts, messages}`; returns `token` once |
| PUT | `/api/apikeys/<key_id>/messages` | the owner of the key | `{messages: true or false}`: the right to messages between people |
| DELETE | `/api/apikeys/<key_id>` | admin | Revoke a key (admin: own only) |
| POST | `/api/apikeys/self/renew` | the key itself, named `mobile-…` | Moves the end of a still valid key of a phone to 90 days from now; the key and its rights stay the same (from 2026.12.198). No body. Answers `{status: ok, expires_at: 2027-03-28T12:00:00+00:00, days: 90}`; within a week of the last renewal it only returns the end. The audit records a renewal. 403 for any other key or a person. An ended key is refused like an unknown one: only signing in helps |
| DELETE | `/api/apikeys/self` | the key itself, any scope | The key in `X-API-Key` revokes itself and nothing else (from 2026.12.198). Its live connections and its sessions in Alert end, the audit records it. Answers `{status: ok}`; afterwards the key gets the answer of an unknown key. The app calls it when a Sentinel is removed from the phone. 403 for a signed-in person and for the shared client key, 503 when the database cannot be written |
| GET | `/api/clients` | signed-in person, not an API key | Displays, phones, watches, Beacon, console and other API keys: own, a superadmin all (from 2027.01.001) |
| POST | `/api/clients/self` | the client's own API key, or the person's sign-in | A client says its `client`, `version`, `name`, `platform` and `watches`; at most 4096 bytes. `200 {status, again_after_s}`, `400` names the wrong field (from 2027.01.001) |
| GET | `/api/me/sessions` | any person, not with a key | Your own web sessions |
| DELETE | `/api/me/sessions/<sid>` | any person, not with a key | Sign one of your sessions out |
| GET | `/api/sessions` | superadmin | Active sessions |
| DELETE | `/api/sessions/<sid>` | superadmin | Revoke a session |
| POST | `/api/sessions/revoke_user` | superadmin | Sign one account out everywhere (`username`) |
| POST | `/api/sessions/revoke_others` | superadmin | Sign everybody else out, the asking session stays |
| GET | `/api/gdpr/users` | superadmin | Accounts Sentinel holds personal data of |
| GET | `/api/gdpr/export` | superadmin | Personal data of one account (`?username=`) as JSON |
| POST | `/api/gdpr/erase` | superadmin | Erase a person (`username`, `confirm` = the same name) |
| GET | `/api/user/theme` | any | Your theme, presets and allowed variables |
| POST | `/api/user/theme` | any | Save `{preset, custom}` |

### System, configuration and plugins

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/status_check` | any | Counters for the header and the menu, and server `version` (example below) |
| GET | `/api/connection/status` | any | Connection and server overview |
| GET | `/api/sys_info` | any | System information |
| GET | `/api/sys_monitor_html` | any | System monitor block (HTML fragment) |
| GET | `/api/metrics` | any | Internal metrics for the UI: AI latency, connected clients |
| GET | `/api/timezone/info` | any | Configured display time zone |
| POST | `/api/timezone/convert` | any | Convert a UTC time to the display time zone |
| GET | `/api/changelog` | any | Changelog |
| GET | `/api/openapi.json` | any | OpenAPI specification, generated from the registered routes |
| GET | `/api/docs` | any | Swagger UI over that specification |
| GET | `/api/config/view` | admin | Configuration with secrets masked |
| GET | `/api/config/validate` | any | Configuration warnings |
| GET | `/api/config/backup` | admin | Download `config.yaml` |
| POST | `/api/config/restore` | admin | Upload a new `config.yaml` (reloaded) |
| POST | `/api/config/update` | admin | Change configuration values |
| GET | `/api/config/history` | admin | Configuration snapshots |
| GET | `/api/config/history/<sid>` | admin | One snapshot |
| GET | `/api/config/history/diff` | admin | Diff of two snapshots (`from`, `to`) |
| GET | `/api/config/diff` | admin | Diff of the running and stored configuration |
| POST | `/api/config/hash_password` | admin | bcrypt hash of a password for `config.yaml` |
| POST | `/api/system/restart` | admin | Restart the service |
| GET | `/api/system/errors` | admin | Recent server errors |
| GET | `/api/system/ssh-config` | any | SSH settings and key fingerprint |
| POST | `/api/system/ssh-config` | admin | Change SSH settings |
| POST | `/api/system/ssh-key` | admin | Upload a new SSH private key |
| GET | `/api/system/ssh-pubkey` | any | Public key for `authorized_keys` |
| POST | `/api/system/ssh-test` | admin | Test SSH to a host |
| POST | `/api/system/logrotate` | admin | Run logrotate for Sentinel logs |
| POST | `/api/system/test-url` | admin | Test reachability of a URL |
| POST | `/api/dns/check` | admin | Run the DNS check now |
| GET, POST | `/api/admin/log_level` | admin | Read or change the log level at runtime |
| GET | `/api/admin/db_stats` | admin | Database size and row counts |
| GET | `/api/admin/audit_trail` | admin | Unified audit trail |
| GET | `/api/audit` | superadmin | Audit log; filters `kind`, `actor`, `q`, `since`, `limit`, `offset` |
| GET | `/api/audit/verify` | superadmin | Check that the chain of the audit log is unbroken |
| GET | `/api/audit/export.csv` | superadmin | Audit log as CSV, same filters |
| GET | `/api/backups` | superadmin | Backups, their schedule, encryption and retention |
| POST | `/api/backups` | superadmin | Make a backup now |
| GET | `/api/backups/<name>` | superadmin | Download; only a signed-in person, API keys get 403 |
| DELETE | `/api/backups/<name>` | superadmin | Delete a backup |
| POST | `/api/backups/<name>/verify` | superadmin | Check a backup |
| POST | `/api/admin/prune` | admin | Prune the database now |
| POST | `/api/admin/aggregate_telemetry` | admin | Aggregate old telemetry now |
| GET | `/api/admin/security_check` | admin | Check own security headers |
| POST | `/api/admin/validate_url` | admin | Reject URLs pointing to private addresses (SSRF check) |
| POST | `/api/plugins/reload` | admin | Reload detectors |
| POST | `/api/plugins/toggle` | admin | Enable or disable a detector |
| POST | `/api/plugins/toggle_notify` | admin | Notifications of a detector on/off |
| GET | `/api/plugins/stats` | any | Detector statistics (`plugin_label`) |
| GET | `/api/plugins/graph` | any | Detector graph data |
| GET | `/api/plugins/<plugin_name>/log` | any | Recent records produced by one detector (`limit`) |
| GET | `/api/patterns` | any | Custom detection patterns |
| POST | `/api/patterns` | admin | Add a pattern |
| POST | `/api/patterns/<pid>/toggle` | admin | Enable or disable a pattern |
| DELETE | `/api/patterns/<pid>` | admin | Delete a pattern |
| POST | `/api/patterns/suggest` | admin | Model suggests patterns from historical findings |
| GET | `/api/patterns/unmatched` | admin | Lines that look like problems but nothing caught them |
| POST | `/api/patterns/unmatched/suggest` | admin | Model suggests a pattern for such lines |
| GET | `/api/docs/nav` | any | Built-in documentation menu (`lang=en`) |
| GET | `/api/docs/page` | any | One documentation page as HTML (`slug`) |
| GET | `/api/docs/search` | any | Search the documentation (`q`) |
| GET | `/api/docs/asset` | any | Image or file referenced by a page (`p`) |

### Audit and forensics

All forensics endpoints are admin-only. The window is `hours` or an explicit `since` / `until`.

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/forensics/summary` | admin | Window statistics: hosts, actors, warnings, histogram |
| GET | `/api/forensics/timeline` | admin | Merged timeline of root sessions, findings, actions, logins and AI sessions |
| GET | `/api/forensics/security-log` | admin | Persistent security history, including rotated files |
| GET | `/api/forensics/auto-response` | admin | Automatic responses, executed and refused |
| GET | `/api/forensics/search` | admin | One account, IP or hostname across all sources (`q`) |
| GET | `/api/forensics/export` | admin | One export for an incident report |

### Exports

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/export/incidents.csv` | any | Findings as CSV; `?resolved_days=N` adds those resolved in that time |
| GET | `/api/export/incidents.md` | any | Findings as Markdown |
| GET | `/api/export/incidents.html` | any | Findings as HTML report |
| GET | `/api/export/telemetry.csv` | any | Telemetry as CSV |
| GET | `/api/export/audit.csv` | admin | Audit log as CSV |
| GET | `/api/v1/clusters/summary` | any | Scheduler nodes, login and management machines and their findings per cluster; not for accounts limited to machines |
| GET | `/api/v1/clusters/<cluster>/summary` | any | The same for one cluster |
| GET | `/api/export/grafana_dashboard.json` | any | Grafana dashboard definition |
| GET | `/api/export/prometheus_rules.yaml` | any | Prometheus alerting rules from SLA and escalation settings |
| GET | `/api/export/db_backup` | superadmin | Database backup |
| GET | `/api/history` | any | Server release history (`HISTORY.md`) |

### Ingest and inbound webhooks

These endpoints do not use `requires_auth`; each has its own credential.

| Method | Path | Credential | Description |
|---|---|---|---|
| POST | `/api/v1/agent/ingest` | `Authorization: Bearer <agent token>` | Agent report: heartbeat, events, metrics, AI sessions (example below). Through Sentinel Proxy also with `X-Sentinel-Relay`, see [Through a proxy](agent-protocol.md#through-a-proxy) |
| POST | `/api/v1/ingest/bulk` | token per item | Up to 100 agent reports in one request: `{"alerts": [{hostname, token, events}]}` |
| POST | `/api/overwatch/ingest` | agent token in `X-Overwatch-Token` (or `token` in body) | Cluster status ingest: node health per cluster |
| POST | `/api/aegis/ingest` | agent token of the sensor host in `X-Aegis-Token` | Aegis sensor report (JSON object with `host`, `401` for a wrong token, `400` for an invalid body). Answer: `{status, alerts, commands, blocklist?}`; `commands` are the queued sensor commands. A new sensor nobody has confirmed gets `unconfirmed: true` and its data are not stored |
| POST | `/api/ingest/windows` | `Authorization: Bearer <windows_ingest_key>` | Events from Windows hosts (`host`, `events`). The answer says how many events were not taken (`dropped`) |
| GET | `/api/inbound/status` | admin | When each incoming webhook (`grafana`, `alertmanager`, `webhook`, `zabbix`) was last heard from, with counts and errors since the start (server 206) |
| POST | `/api/inbound/webhook` | webhook token | Generic alert: `host`, `plugin`, `message`, `severity`, `status` (`resolved` closes it) |
| POST | `/api/inbound/grafana` | webhook token | Grafana alerts (legacy and unified alerting) |
| POST | `/api/inbound/alertmanager` | webhook token | Prometheus Alertmanager |
| POST | `/api/inbound/zabbix` | webhook token | Zabbix media type webhook (flat JSON) |

Limits of `/api/inbound/*` (from 2026.12.198): 120 requests a minute from one address (`429`), 4 MB and 1000 alerts in one request; a body that cannot be read answers `400`.

**Webhook token.** Inbound webhooks are refused (`401`) until `inbound_webhook.token` is set in `config.yaml`. A request is accepted when either

- the header `Authorization: Bearer <token>` carries it (from 2026.12.198), or
- the URL carries `?token=<token>` (a reverse proxy may write it to its log), or
- the header `X-Hub-Signature-256: sha256=<HMAC-SHA256 of the raw body, keyed with the token>` matches.

Optionally send `X-Webhook-Timestamp: <unix seconds>`. The timestamp must be within 5 minutes of server time, and the same token + timestamp + body combination is accepted only once (replay protection).

**Required signature.** With `inbound_webhook.require_signed: true` (from 2026.12.203, off by default) the token alone is not enough. Every request needs `X-Webhook-Timestamp` (unix seconds, within 5 minutes of the server), `X-Webhook-Nonce` (8–128 characters, new each time) and `X-Webhook-Signature: sha256=<hex HMAC-SHA256, keyed with the token, of "<timestamp>.<nonce>." followed by the body>`. No request can then be sent again (used numbers are kept until a restart). Grafana, Alertmanager and Zabbix cannot do this by themselves.

```bash
BODY='{"host":"web01","plugin":"disk_full","message":"Disk 95 %","severity":"high"}'
TS=$(date +%s)
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$WEBHOOK_TOKEN" -r | cut -d' ' -f1)
curl -X POST https://sentinel.example.com/api/inbound/webhook \
  -H "Content-Type: application/json" \
  -H "X-Webhook-Timestamp: $TS" -H "X-Hub-Signature-256: sha256=$SIG" \
  -d "$BODY"
```

Severities `critical` and `error` go to the security channel, everything else to the agent channel.

### Public endpoints

| Method | Path | Credential | Description |
|---|---|---|---|
| GET | `/metrics` | `?token=<prometheus.scrape_token>` or a session | Prometheus metrics |
| GET | `/healthz` | none | For a watcher outside: `200 {"ok": true}`, or `503` when a collecting loop has stopped or the database does not answer |
| GET | `/manifest.webmanifest` | none | Web app manifest (instance name, icons) |
| GET | `/sw.js` | none | Service worker; caches only versioned static files, never pages or API responses |
| GET | `/no-role` | — | Page for a signed-in person who has no role |

`/metrics` exports `sentinel_info`, `sentinel_active_issues_total{channel}`, `sentinel_agent_online{host}`, `sentinel_agents_pending` (machines waiting for approval; they have no `sentinel_agent_online`) and `sentinel_telemetry_<category>{type,host}` (latest value of each metric from the last 2 hours).

## Examples

### `GET /api/v1/issues`

```bash
curl -H "X-API-Key: $SENTINEL_KEY" \
  "https://sentinel.example.com/api/v1/issues?include_ignored=1"
```

```json
{
  "status": "ok",
  "issues": [
    {
      "key": "AGENT|web01|agent_storage_capacity_monitor",
      "status": "active",
      "ignored": false,
      "first_seen": "2026-12-01T08:12:40+00:00",
      "firstSeen": "2026-12-01T08:12:40+00:00",
      "occurrence_count": 412,
      "occurrenceCount": 412,
      "plugin_name": "agent_storage_capacity_monitor",
      "pluginName": "agent_storage_capacity_monitor",
      "db_severity": "medium",
      "dbSeverity": "medium",
      "acknowledged_by": "",
      "snoozed_until": "",
      "channel_type": "agent",
      "channelType": "agent",
      "last_seen": "2026-12-07T09:30:02+00:00",
      "lastSeen": "2026-12-07T09:30:02+00:00",
      "missing_count": 0,
      "missingCount": 0,
      "host": "web01",
      "cluster": "HOME",
      "log_file": "agent_storage_capacity_monitor",
      "logFile": "agent_storage_capacity_monitor",
      "last_line": "/var is 91 % full",
      "lastLine": "/var is 91 % full",
      "severity": "WARNING"
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `first_seen` | When the finding was first recorded — the basis for its age |
| `occurrence_count` | How many times it was confirmed (grows with every report, so it measures duration rather than recurrence) |
| `plugin_name` | Detector name; `log_file` carries the same value for compatibility |
| `db_severity` | **Real** severity from the database: `critical`, `high`, `medium`, `low` or empty |
| `seznam` | Which list the finding belongs to — `security`, `root`, `agent`, `infra` or `rt` — decided by the same classifier as the counts in the menu and the finding windows (`channel_type` alone does not recognise RT tickets) |
| `acknowledged_by`, `snoozed_until` | Who acknowledged it; until when it is snoozed |
| `ignored` | Whether the key is on the ignore list |
| `severity` | Derived from the channel only (`CRITICAL` for security and root, otherwise `WARNING`), kept for the mobile app. Sort by `db_severity` |

Every field also has a camelCase twin (`firstSeen`, `channelType` …) that the mobile app reads. Without `include_ignored` (values `1`, `true`, `yes`) ignored findings are left out, as in older versions.

### The finding for reading (`view`)

Findings carry `view`, the finding taken apart for reading, in the language of `?lang=`. `last_line` and `text` stay as before. The values come from the machines: escape them.

| Where | Fields |
|---|---|
| the list `/api/v1/issues` | `title` (one line, at most 90 characters), `group`, `group_title`. Findings with the same non-empty `group` are the same kind of problem, for example on several machines; empty = the finding stands alone |
| the detail `/api/issues/<key>/detail` (`issue.view`) | the same and `text`, `facts` (`label`, `value`, `kind`), `items` (`name`, `note`, `detail` with the lines `added`, `removed`, `changed`, or null), `items_title` (heading above the items, may be empty), `more` (how many items the machine did not list), `advice`, `raw` (the original message) |
| `/api/issues/history`, `/api/security_center/host/<host>` | `title` |
| `/api/forensics/timeline`, `/api/forensics/security-log` (`events[]`) | `title`, a sentence for people; only when `lang` is given, the other fields stay the original record |
| `/api/v1/clusters/summary` | no `view`: findings have `title` next to `text`, which stays the original message |

### Agent ingest

```http
POST /api/v1/agent/ingest
Authorization: Bearer <agent token>
Content-Type: application/json

{
  "timestamp": "2026-12-07T09:30:00+00:00",
  "hostname": "web01",
  "agent_version": "2026.12.035",
  "os_name": "Debian GNU/Linux 12 (bookworm)",
  "os_id": "debian",
  "events": [
    {"plugin": "agent_storage_capacity_monitor", "status": "WARNING",
     "severity": "medium", "message": "/var is 91 % full"},
    {"plugin": "agent_service_monitor", "status": "OK", "message": "all services running"}
  ],
  "metrics": {"disk_pct:/var": 91.0, "agent_cycle_sec": 1.4},
  "ai_sessions": []
}
```

```json
{"status": "success", "processed": 2}
```

- Every event becomes the finding `AGENT|<hostname>|<plugin>`. Status `OK` or `RESOLVED` closes it; a finding the agent stops reporting is closed automatically.
- `metrics` is stored as telemetry and checked against per-agent thresholds. `ai_sessions` (also an empty list) updates the AI session inventory.
- During maintenance mode the heartbeat is updated but findings are not stored.
- The response may carry `issued_token` (see auto-registration and token rotation). There is no remote config push: the agent's configuration is managed by its package and your configuration management.
- **Compression.** A body sent with `Content-Encoding: gzip` (agent option `sentinel_api.gzip: true`) is decompressed; the decompressed size is limited to 8 MB (`413` above it).
- **Partial reports.** A payload with `"partial": true`, or any payload from a device of category `alert` or `hw`, carries single events rather than the full state, so findings missing from it are **not** closed.
- **Announced stop.** A payload `{"hostname": "web01", "stopping": {"reason": "..."}}` (sent by the agent on SIGTERM) only records the stop time and reason; nothing else in it is processed. If the agent does not come back before its heartbeat timeout, the `agent_offline` finding says it was stopped.
- **Auto-registration.** With `auto_register_token` set, a request authenticated with that shared token registers a **new** hostname (it waits for approval) and the response returns `issued_token`, which the agent stores and uses from then on. For an existing record the shared token works only while it waits for approval and has not used its own token; an approved record gets `401` (see [Reinstalling a machine](../admin/agents.md#reinstalling-a-machine)).
- **Token rotation.** With `agent_protocol.token_rotate_days` set, `issued_token` may also carry a rotated token; the previous one stays valid for 1 hour.
- Errors: `401` (missing hostname or token, wrong token), `400` (body is not an object), `429` (rate limit).

### What a wall display gets

`GET /api/display` answers `{"v": 1, ...}`. A part the account of the key may not see, or that is not set up, is left out.

| Field | Content |
|---|---|
| `overview` | open findings by severity and up to five newest critical and high ones: `host`, `severity`, title, a `kind` from a fixed list (`disk`, `offline`, `backup`, `service`, `vulnerability`, `login`, `files`, `attack`, `other`), `first_seen` |
| `agents` | machines: status, worst severity, fullest disk and CPU temperature |
| `duty` | who is on duty today and tomorrow, when duties are set up |
| `history` | machines online by hour of the last day; not for accounts limited to machines |
| `summary`, `countries`, `places`, `services`, `unread` | numbers of Alert, places of attacks and watched services, where the account may see Alert; `unread` names the parts that did not answer this time |

IP, MAC and e-mail addresses are removed from the texts and the ROOT channel is not included. Send the `ETag` back in `If-None-Match`: an unchanged answer is an empty `304`. The limit of a `read:display` key is 60 requests a minute.

### `GET /api/status_check`

```json
{
  "version": "2026.12.070",
  "issues": 3,
  "agent_issues": 5,
  "root_issues": 0,
  "security_issues": 1,
  "rt_issues": 0,
  "rt_enabled": false,
  "ai_sessions": 2,
  "overwatch_nodes": 0,
  "overwatch_bad": 0,
  "pending": 1,
  "rag_ready": true,
  "queue_depth": 0,
  "mqtt_enabled": false,
  "mqtt_connected": false,
  "teams_enabled": true
}
```

Counts exclude ignored findings and use the same sorting as the finding windows. `root_issues` is counted only for superadmins and `read:root` keys; for others it is `0`. `rt_issues` is the ticket-system count, `overwatch_*` the cluster status ingest.

## Socket.IO events

The web interface connects to `/socket.io/` (polling with upgrade to WebSocket). The connection requires the same credentials as the REST API; without them it is refused:

| Credential | How to send it |
|---|---|
| Browser session | the `session` cookie, sent by the browser automatically |
| API key | `X-API-Key` header, or the Socket.IO auth payload `{"api_key": "<key>"}` for clients that cannot set headers |
| HTTP Basic | `Authorization: Basic …` header |

Only same-origin requests are accepted. When a client on another origin must connect, list its origin in `socketio_allowed_origins` in `config.yaml` (read at startup, see [Configuration](../admin/configuration.md)).

| Event (server → client) | Payload | When |
|---|---|---|
| `new_alert` | `{key, channel, status}` | An agent reported a finding (any status) |
| `new_alert` | `{type: "new_action", text}` | A new action was proposed |
| `new_issue` | `{type, key, host, last_line, channel_type, severity, plugin}` | A new finding was created (not on later confirmations). Sent to every logged-in connection; findings of the ROOT channel only to superadmin connections |
| `ai_alert` | `{key, host, plugin, message, acted, ts}` | An agent detected AI tool use; `acted` is true only after processes were actually terminated |
| `issue_resolved` | `{key, auto: true}` | An agent finding was closed because the agent stopped reporting it |
| `api_watch_alert` | `{kind, ip, message}` | Suspicious API use, for example a watched credential |
| `people_message` | `{talk, id, what}` | Something changed in a conversation the person may read: `new`, `read` or `deleted`. It never has the text; a connection with an API key needs the right to messages |

| Event (client → server) | Payload | Effect |
|---|---|---|
| `people_viewing` | `{talk}` | The conversation on the screen, `null` for none; the person is not notified of what they see |
| `ping_presence` | `{room_id, user}` | Mobile heartbeat, listed among connected clients |

## Changes from the older API page

The previous reference listed endpoints that do not exist on the current server. Use the replacements:

| Listed before | Now |
|---|---|
| `POST /api/login` (JSON) | `POST /login` (form) and `POST /login/totp` |
| `/healthz`, `/api/health`, `GET /api/status` | `GET /api/status_check` (authenticated) or `GET /api/v1/status` (authenticated); `/status` and `/status.json` were removed too |
| `GET/DELETE /api/v1/issues/<key>`, `…/acknowledge`, `…/tag`, `…/comment`, `…/history` | `/api/issues/<key_b64>/…` endpoints above |
| `POST /api/v1/issues/batch_analyse` | `POST /api/analyze/active_issues`, `POST /api/incidents/analyze` |
| `/api/v1/agents`, `/api/v1/agents/<hostname>`, `/api/v1/agents/register` | `/api/agents/list`, `/api/agents/<hostname>/detail`, `/api/agents/register`, `/api/agents/delete` |
| `POST /api/v1/actions/<id>/approve`, `/reject`, `GET …/output` | `…/execute`, `…/delete`, `POST /api/ssh/stream` |
| `GET /api/analytics/changes_since_login` | `GET /api/analytics/changes_recent`, `/api/overview?since=` |
| `GET /api/admin/backup/download`, `POST /api/admin/backup/s3` | `GET /api/export/db_backup`, `GET /api/config/backup` |
| `GET /api/export/incidents`, `GET /api/export/telemetry` | `…/incidents.csv`, `…/telemetry.csv` |
| `PUT /api/patterns/<id>` | `POST /api/patterns/<id>/toggle` |
| Socket.IO `resolve`, `agent_status`, `telemetry_update`, `chat_message`, client `chat` | `new_alert`, `new_issue` (again since v2026.12.080), `issue_resolved`; chat goes over `POST /api/chat` |
| API keys as `Authorization: Bearer` | `X-API-Key` header (Bearer is only for agent tokens) |
| `POST /api/agents/<hostname>/config`, `config_update` in the ingest response | removed; agent configuration comes from the package and configuration management |
