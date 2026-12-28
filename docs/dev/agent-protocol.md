# Agent protocol

This page describes how data gets **into** Sentinel: what the agent sends, how the server processes it and how to write your own check or send events from a script.

!!! info "Who this page is for"
    Developers who extend `sentinel-agent`, write their own producer of events, or debug why an issue appeared, did not appear or disappeared. For installing and configuring the agent see [Agent](../components/agent.md); for the full endpoint list see [API](api.md).

## Overview

```mermaid
flowchart LR
    C["checks/*<br/>@register_check"] --> D["delta filter"]
    D --> A["active issues<br/>+ state file"]
    A --> P["push<br/>(changes + re-affirmations)"]
    P -->|HTTPS POST| I["/api/v1/agent/ingest"]
    I --> PR["problems<br/>(issues)"]
    I --> T["telemetry"]
    I --> H["hw_daily"]
    I --> S["ai_sessions"]
```

The agent runs all checks once per cycle. A check returns **events**. Only events whose message changed are new; still-active problems are sent again every cycle. The server turns events into issues, stores numeric metrics and keeps the agent marked as online.

## Inbound endpoints

| Endpoint | Auth | Who uses it | What it does |
|---|---|---|---|
| `POST /api/v1/agent/ingest` | `Authorization: Bearer <agent token>` | sentinel-agent, sentinel-alert bridge, your scripts | full ingest: events, metrics, AI sessions, heartbeat |
| `POST /api/v1/ingest/bulk` | token **inside each item** | batch producers | up to 100 hosts per request, events only |
| `POST /api/ingest/windows` | `Authorization: Bearer <windows_ingest_key>` | Windows collector | appends events to a log file read by a detector |
| `POST /api/agents/register` | logged-in superadmin | UI / admin scripts | registers a hostname, returns its token |
| `POST /api/sentinel-hw/register` | logged-in superadmin | UI | registers an HW device (category `hw`), returns a token |

All ingest endpoints are rate-limited per client IP (action `ingest`). Too many requests return `429`.

## Authentication

Every agent has its **own token**, stored with its hostname in the `agents` table. The server checks the pair `hostname` + token; a token of one machine is not valid for another.

There are two ways to get a token:

1. **Manual registration.** A superadmin registers the hostname in the UI (or `POST /api/agents/register`) and copies the token to `sentinel_api.token` in the agent config.
2. **Auto-registration.** The server config contains `auto_register_token` (empty = off). The agent config carries this shared token. On the first report the server registers the new hostname (waiting for approval), generates its own token and returns it as `issued_token`. The agent saves it and uses it from then on.

```mermaid
sequenceDiagram
    participant A as Agent
    participant S as Sentinel
    A->>S: ingest, Bearer <shared token>
    S->>S: hostname unknown → register, new token
    S-->>A: 200 {"issued_token": "..."}
    A->>A: save to agent_token (0600)
    A->>S: next ingest, Bearer <own token>
    S->>S: mark token_issued = 1
    Note over S: shared token is now rejected for this hostname
```

Rules worth knowing:

- The shared token registers only a **valid** hostname (letters, digits, `.`, `_`, `-`, at most 64 characters, no `..`).
- The shared token works only for a hostname without a record, or with a record that waits for approval and has not used its own token (each such request gets a freshly issued token). An **approved** record — also one registered by hand — or one that has used its own token is **rejected** (`401`). The same applies to a request signed with the shared token and to Overwatch reporters.
- To enrol such a machine again, an administrator deletes the record, or regenerates its token; in both cases a stored `agent_token` must be removed (see [Reinstalling a machine](../admin/agents.md#reinstalling-a-machine)).
- The issued token is stored in the file `agent_token` in the same directory as the state file (default `/var/lib/sentinel-agent/agent_token`; older installs `/var/lib/sentinel/agent_token`), mode `0600`. If the file exists, it **takes precedence** over `sentinel_api.token` from the config — so a configuration tool may keep writing the shared token without breaking anything.
- The agent accepts an issued token only if it is at least 32 characters long and differs from the current one.

Missing hostname or token, an unknown pair or a rejected shared token all return `401 {"status": "unauthorized"}`.

**Rotation.** With `agent_protocol.token_rotate_days` above 0 (default 0 = off), the response to a successful report may carry a new token in `issued_token`. It is sent only to an agent that lists `token_rotation` in `capabilities` and has reported with its own token. The previous token stays valid for 1 hour; a request made with it is answered with the current token again.

### Through a proxy

[Sentinel Proxy](../components/proxy.md) passes the bytes of a request on unchanged and adds one header, signed with its own agent token:

```
X-Sentinel-Relay: v1 id=<name> ts=<sent> recv=<received> stored=<0|1> addr=<client address> sig=<64 hex>
```

`sig` is the HMAC-SHA256 over these lines joined with `\n`: `relay-v1`, `id`, `ts`, `recv`, `stored`, `addr`, `POST`, the path, SHA-256 of the body, SHA-256 of the value of `X-Sentinel-Signature`. The server accepts it from an approved machine named in `agent_relays`, at most 300 s old, and answers in a header of the same name:

| Answer | Meaning |
|---|---|
| `ok` | the envelope is valid, the status belongs to the request of the agent |
| `duplicate` | this stored request was already accepted |
| `refused <unknown, bad, skew or old>` | the envelope is not accepted. A live request then continues as if it was not there |

With `stored=1` the signature of the agent is checked against `recv` instead of the present time, and the nonce against a table in the database. Findings change only when the request is newer than everything the machine has signed so far; otherwise its events go only to the history of the machine.

## The payload

```json
{
  "timestamp": "2026-12-07T10:15:02.123456+00:00",
  "hostname": "web-01",
  "agent_version": "2026.12.035",
  "os_name": "Debian GNU/Linux 12 (bookworm)",
  "os_id": "debian",
  "events": [
    {
      "plugin": "agent_storage_capacity_monitor",
      "target": "/var",
      "status": "WARNING",
      "message": "Disk usage on /var is over the warning limit."
    },
    {
      "plugin": "agent_systemd_global_monitor",
      "target": "unit_matrix",
      "status": "WARNING",
      "message": "Failed systemd units: medium: backup.service",
      "severity": "medium",
      "code": "failed_units",
      "params": {"units": {"medium": ["backup.service"]}}
    }
  ],
  "metrics": {
    "agent_cycle_sec": 3,
    "disk_used_pct:/var": 87.4,
    "temp_cpu": 52
  },
  "ai_sessions": []
}
```

### Top-level fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `hostname` | string | yes | identity of the machine; part of every issue key |
| `events` | array | no | changes and re-affirmations (alias `alerts`) |
| `timestamp` | ISO 8601 | no | when the data was produced; the server computes the data lag from it (alias `data_timestamp`) |
| `agent_version` | string | no | shown in the agent table (aliases `version`, `agent_sha`); max 40 characters stored |
| `os_name` | string | no | `PRETTY_NAME` from `/etc/os-release` |
| `os_id` | string | no | `ID` from `/etc/os-release` |
| `metrics` | object | no | `name → number`; stored in telemetry, see [Metrics](#metrics) |
| `ai_sessions` | array | no | structured list of running AI tools, see [AI sessions](#ai-sessions) |
| `partial` | boolean | no | `true` = the request carries single events, not the full state; findings missing from it are not reconciled (see below) |
| `stopping` | object | no | `{"reason": "..."}` — the agent announces it is being stopped; see [Heartbeat and offline](#heartbeat-and-offline) |

An empty `events` list is a valid request: it is a **heartbeat** and keeps the agent online.

### Event fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `plugin` | string | yes | name of the check, e.g. `agent_storage_capacity_monitor` (alias `check_name`). Lower-cased by the server. Decides the channel. |
| `target` | string | agent: yes | what the check looked at (`/var`, `sshd`, `cycle`). The agent uses `plugin:target` as its local key. |
| `status` | string | yes | `OK` / `ok` / `resolved` closes the issue, anything else (`WARNING`, `CRITICAL`, `INFO`, `active`) keeps it open |
| `message` | string | yes | human-readable text. Keep it **stable** — no numbers that change every cycle. |
| `severity` | string | no | `low`, `medium`, `high` or `critical` (any case). Other values are ignored. |
| `code` | string | no | machine-readable kind of the finding (`failed_units`, `file_changed`) |
| `params` | object | no | data for `code`; Sentinel builds a readable sentence in the user's language from `code` + `params` |
| `evidence` | object | no | evidence collected on the machine |
| `auto_response` | object | no | plan and result of an automatic response on the machine |
| `details` | any | no | free-form extra data (the alert bridge sends the original event here) |

The whole event object is stored with the issue as `details`, so `code`, `params` and anything else you add stays available.

!!! warning "There is no `key` field"
    The issue key is built by the server: `AGENT|<hostname>|<plugin>`. The `target` is **not** part of it. Two events from the same plugin with different targets on one host update **the same issue** — the last one wins. If you need separate issues, use separate plugin names.

### Response

| Field | When | Meaning |
|---|---|---|
| `status` | always | `success` |
| `processed` | always | number of events in the request |
| `issued_token` | auto-registration | the machine's own token; store it and use it |

Error responses: `400` (body is not a JSON object), `401`, `413` (gzip body larger than 8 MB when decompressed), `429`, `500` (with `message`).

The body may be compressed with `Content-Encoding: gzip`; the server decompresses it (at most 8 MB). The server never sends configuration back — the agent's config is managed by its package and your configuration management.

### From status to issue

| Event status | Server action |
|---|---|
| `OK`, `resolved` | resolve `AGENT|host|plugin` |
| `OK` on a **critical security** issue | not resolved: marked "no longer happening" and waits for a human to confirm |
| anything else | create or update the issue (`save_problem`); if `severity` is valid, store it |
| anything else, host in maintenance | skipped — nothing is stored |

After processing the events the server **reconciles**: every active `AGENT|host|*` issue that was not reported as active in this request gets `missing_count + 1`. When it reaches `auto_resolve_missing_count` (default 3) the issue is resolved automatically. This is why the agent re-sends active problems every cycle.

Reconciliation is **skipped** for requests with `"partial": true` and for every request from a device of category `alert` or `hw`. Those producers send one event at a time, so a missing finding does not mean it is gone.

### Channel and severity

The channel comes from the plugin name through the `channels` map in the server config. The first matching channel in order wins:

| Channel | Default patterns |
|---|---|
| `root` | `root_monitor`, `agent_security_root_monitor` |
| `maintenance` | update, reboot, restart, certificate, zombie and kernel-taint checks |
| `security` | `agent_security_*`, `agent_network_port_security`, `detector_security`, `sentinel_alert_*` |
| `agent` | everything else (`channel_default`) |

If the event does not carry a valid `severity`, the displayed severity is derived: status `CRITICAL` → `critical`, channel `security` or `root` → `high`, `maintenance` → `low`, otherwise `medium`.

### Metrics

`metrics` is a flat object of numbers. The server:

1. stores a telemetry snapshot (kept for a short time, used for charts and anomaly detection),
2. evaluates per-agent threshold rules,
3. writes hardware metrics into the daily summary table `hw_daily` (min/max/sum/last per day, kept 180 days) and evaluates trends from it.

Metrics that go to `hw_daily` are recognised by prefix:

| Metric | Meaning |
|---|---|
| `disk_used_pct:<path>` | disk usage in % |
| `smart_realloc:<disk>` | reallocated sectors |
| `smart_pending:<disk>` | sectors pending reallocation |
| `smart_media_errors:<disk>` | NVMe media integrity errors |
| `smart_wear_used_pct:<disk>` | SSD wear in % |
| `edac_ce:<controller>` | correctable memory (ECC) errors |
| `temp_cpu` | CPU temperature in °C |

Other metrics sent by the agent: `agent_cycle_sec`, `agent_check_sec:<check>` (only checks that took 10 s or more) and `ai_sessions` (count).

### AI sessions

`ai_sessions` is a list of objects with `pid`, `user`, `tool`, `category`, `model`, `cwd`, `cmdline`, `remote` and `started_at`. The server keeps them in its own table, outside issues.

- Identity of a session is `(host, pid, started_at)`. A repeated report only updates `last_seen`.
- A session missing from the next list of the same host is closed.
- **An empty list means "nothing runs"** and closes all sessions of the host. Leave the key out when you did not look — the agent does exactly this when the AI check is disabled.
- If the host stops reporting completely, sessions not confirmed for `ai_sessions_stale_minutes` (30) are closed.

## Agent side

### The cycle

```mermaid
flowchart LR
    R["run_cycle()<br/>all registered checks"] --> AP["_apply_and_push()"]
    AP --> ST["update active issues<br/>save state"]
    ST --> PU["push_to_sentinel()"]
    PU --> W["sleep<br/>metrics_push_sec"]
    W --> R
```

1. Right after start the agent sends one OK event of `agent_core_updater` (so a restart during a package upgrade is back before the server's heartbeat timeout), then waits `intervals.boot_delay_sec` (default 90 s) so services can settle.
2. Every cycle it runs all checks in their registered order and measures how long each takes.
3. It updates the active-issue registry and saves the state file.
4. It pushes the new events plus re-affirmations of all still-active issues.
5. It sleeps `intervals.metrics_push_sec` (default 60 s).

The time between two reports is therefore **cycle duration + `metrics_push_sec`**.

### Delta filter

`should_report(key, message)` returns `True` only when the message for that key differs from the last reported one. A check calls it before it appends an event. That is why the message must be stable: `"Disk usage on /var is 87 %"` would be "new" every cycle, `"Disk usage on /var is over the warning limit."` is reported once. Numbers go to `params` or `metrics`.

!!! tip "One key per check"
    Two checks must never use the same delta-filter key — each would overwrite the other's last message and both would report every cycle. A test in the agent repository checks literal keys for duplicates.

### Active issues and re-affirmation

Every non-OK event is stored in `active_issues` under `plugin:target` — the **whole event**, including `code`, `params` and `severity`. Every cycle the agent sends all active issues that were not part of this cycle's changes. The server overwrites the stored details on every report, so re-sending only `status` and `message` would erase the readable description; that is why the full event is kept.

When a check is disabled in the config, it never sends OK again. For checks listed in `PLUGIN_GATES` (plugin → config switch) the agent therefore sends an OK event *"Check disabled in agent config"* for their active issues.

### State file

Default `/var/lib/sentinel/state.json` (`agent_core.state_file`), mode `0600`, directory `0750`. It survives restarts, so a restart neither re-sends all OK transitions nor resets integrity baselines.

| Key | Content |
|---|---|
| `hostname` | the state is ignored if it belongs to another hostname |
| `issues` | active issues (full events) |
| `reported_states` | last message per delta-filter key |
| `pending_events` | events not yet delivered |
| `response_history` | recent automatic responses (hourly cap) |
| `baselines` | file hashes, SUID files, kernel modules, privileged groups, firewall, routes, DNS, file snapshots |

`sentinel-agent --issues` prints the active issues from this file; `--dry-run` runs all checks once and prints the events as JSON without sending anything or touching the state.

### Retry buffer

If the push fails, the events are kept in `pending_events` (at most `agent_core.max_pending_events`, default 500; the oldest are dropped) and the state file is saved right away. On the next successful push the buffer is sent first, merged with the new events; exact duplicates (`plugin`, `target`, `status`, `message`) are dropped, distinct transitions keep their order.

### Severity policy

Before sending, every event passes `apply_severity_policy()` in `checks/__init__.py`:

| Event | Result |
|---|---|
| `OK`, `INFO` | unchanged |
| maintenance plugins (updates, reboot required, certificates, zombies, kernel taint) | `INFO` |
| `CRITICAL` from a plugin + target listed as a sign of attack (reverse shell, mining, `ld.so.preload`, extra UID 0 account, SUID in `/tmp`) | stays `CRITICAL` |
| any other `CRITICAL` | `WARNING` |

Config values like `CRIT` and `WARN` are normalised by `norm_severity()` before that.

### Config reload

`SIGHUP` reloads the config file (thresholds, enabled checks). The connection settings (`sentinel_api.url`, token) are read only at start — change them with a restart. The agent does **not** watch the file; after an edit send the signal yourself, e.g. `systemctl kill -s HUP sentinel-agent`.

### Heartbeat and offline

Each successful ingest sets the agent `ONLINE` and updates `last_seen`. A server watchdog runs every 60 s and sets `OFFLINE` when `last_seen` is older than the agent's own `heartbeat_timeout`, or the global `agent_heartbeat_timeout` (default **180 s**). Keep cycle + `metrics_push_sec` well below that; the agent reports a slow cycle itself above `intervals.cycle_warn_sec` (150 s).

On the transition ONLINE → OFFLINE the watchdog also creates the finding `AGENT|<hostname>|agent_offline` (channel Agents, severity high, notified according to the filters). It is resolved automatically when the agent reports again. Agents with "ignore offline" set or in maintenance get no finding.

On `SIGTERM` the agent (2026.12.036 and later) sends a last request `{"hostname": "...", "events": [], "stopping": {"reason": "..."}}` with a 3 s limit. The reason is `system shutdown` when the system is shutting down, otherwise `SIGTERM (systemctl stop/restart)`. The server only records the time and reason (`agents.stopped_at`, `agents.stop_reason`) and processes nothing else from that request. If the agent does not come back before the timeout, the finding says the agent **was stopped**; without the announcement it says the agent **disappeared without saying goodbye** (crash, network, machine off).

## Lifecycle of an event

```mermaid
sequenceDiagram
    participant C as Check
    participant A as Agent
    participant S as Sentinel
    participant U as UI
    C->>A: WARNING "Disk /var over limit"
    A->>A: delta filter: new → store active
    A->>S: ingest (event)
    S->>S: save_problem AGENT|web-01|plugin
    S-->>U: new_alert
    loop every cycle
        A->>S: re-affirmation (same event)
        S->>S: missing_count = 0
    end
    C->>A: OK "Disk /var back below limit"
    A->>A: remove from active
    A->>S: ingest (OK)
    S->>S: mark_resolved
    S-->>U: issue_resolved
```

If the agent simply stops mentioning the problem (for example the check crashed), the server resolves the issue after three reports without it.

## Writing a new agent check

The example adds a check that warns when a file has not been modified for too long — for example a timestamp a nightly job writes.

**1. Pick the place.** Checks are methods of mixin classes in `checks/` (`SystemChecks`, `StorageChecks`, …) that `SentinelAgent` inherits. Add the method to an existing mixin. A new module would also need an import and a new base class in `sentinel_agent.py`.

**2. Write the method** and register it with `@register_check(order)`. The order decides the position in the cycle; use a free number.

```python
# checks/system.py, inside class SystemChecks
    @register_check(235)
    def check_file_age(self):
        """Warns when a watched file has not changed for too long."""
        events = []
        cfg = self.config.get('checks', {}).get('file_age', {}) or {}
        if not cfg.get('enabled', False):          # off by default
            return events
        for path, max_hours in (cfg.get('files') or {}).items():
            try:
                age_h = (time.time() - os.path.getmtime(path)) / 3600.0
            except OSError:
                status, msg = "WARNING", "Watched file %s is missing." % path
            else:
                if age_h > float(max_hours):
                    status = "WARNING"
                    msg = "File %s has not changed for more than %s h." % (path, max_hours)
                else:
                    status, msg = "OK", "File %s is up to date." % path
            # stable text → reported only on change
            if self.should_report("file_age:%s" % path, msg):
                events.append({
                    "plugin": "agent_file_age_monitor",
                    "target": path,
                    "status": status,
                    "message": msg,
                    "code": "file_age",
                    "params": {"path": path, "max_hours": max_hours},
                })
        return events
```

Rules the example follows:

- **Off by default**, enabled by a config switch.
- **Stable message**, numbers in `params`.
- **Unique delta key** (`file_age:<path>`).
- **Python 3.6 compatible** — the agent runs on old systems. Use `universal_newlines=True` instead of `text=True` and `stdout=subprocess.PIPE` instead of `capture_output`; always pass a `timeout` to `subprocess.run`.
- **Do not use `CRITICAL`** for operational problems — the severity policy turns it into `WARNING` anyway.

**3. Register the switch** in `PLUGIN_GATES` in `sentinel_agent.py`, so an active issue is cleared when the check is turned off:

```python
    "agent_file_age_monitor": ("file_age", "enabled"),
```

**4. Configure it** in `/etc/sentinel/agent_config.yaml`:

```yaml
checks:
  file_age:
    enabled: true
    files:
      /var/lib/backup/last_success: 26
```

**5. Write a test** in `tests/`. The `agent` fixture in `tests/conftest.py` builds the agent without reading the real config.

```python
# tests/test_file_age.py
import os
import time

from checks import registered_check_names


def test_registered():
    assert "check_file_age" in registered_check_names()


def test_old_file_warns_once(agent, tmp_path):
    f = tmp_path / "stamp"
    f.write_text("x")
    old = time.time() - 30 * 3600
    os.utime(str(f), (old, old))
    agent.config = {"checks": {"file_age": {"enabled": True, "files": {str(f): 26}}}}

    events = agent.check_file_age()
    assert [(e["plugin"], e["status"]) for e in events] == [("agent_file_age_monitor", "WARNING")]
    assert agent.check_file_age() == []        # same message → delta filter


def test_disabled_sends_nothing(agent):
    agent.config = {"checks": {"file_age": {"enabled": False}}}
    assert agent.check_file_age() == []
```

Run `python3 -m pytest -q` in the agent repository, then `sentinel-agent --dry-run` on a test machine to see the real events.

**6. Optional, server side.** The plugin name lands in the `agent` channel. To give it a human-readable name and a translated sentence for `code`/`params`, extend the name and text catalogue in Sentinel (`nalezy_text.py`).

## Sending events from your own script

Any program that can send HTTPS can be a producer. It needs a registered hostname and its token.

```bash
SENTINEL=https://sentinel.example.com
TOKEN=<your-agent-token>

curl -sS "$SENTINEL/api/v1/agent/ingest" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
        "hostname": "backup-job",
        "events": [{
          "plugin": "script_backup",
          "target": "nightly",
          "status": "WARNING",
          "severity": "medium",
          "message": "Nightly backup did not finish."
        }]
      }'
# {"processed":1,"status":"success"}
```

To close the issue, send the same `plugin` with `"status": "OK"`.

!!! warning "Use a separate identity"
    Reconciliation works per hostname: every report resolves (after three reports) the active issues it does not mention. If a script and the agent share one hostname, each one's reports slowly resolve the other one's issues. Give the script its own hostname (for example `backup-job`) and, if it does not report every few minutes, raise that identity's heartbeat timeout or set "ignore offline" for it in the UI. A script that sends single events rather than its full state should also send `"partial": true`; its reports then never resolve anything by omission.

For many hosts at once there is `POST /api/v1/ingest/bulk` with `{"alerts": [{"hostname": "...", "token": "...", "events": [...]}]}` (at most 100 items). It handles events and the heartbeat only: no metrics, AI sessions, severity, reconciliation or auto-registration. The same gates as the single ingest apply: the host must be approved, findings from a machine in maintenance are not stored, and the per-host rate limit counts. An item cannot carry a request signature, so with `agent_protocol.signatures: require` the endpoint refuses every item.

## Other inbound producers

**sentinel-alert bridge** (`bridge.py`). Sends to the same ingest endpoint with its own registered hostname and token (env `SENTINEL_URL`, `SENTINEL_TOKEN`, `SENTINEL_AGENT_HOSTNAME`, or the settings page). It translates its events:

| sentinel-alert event | `plugin` | Status |
|---|---|---|
| honeypot hit | `fail2ban_honeypot` | `active`, `severity` from config — higher when the attacker interacted (credentials, commands, download) or came from a private address |
| ban | `fail2ban` | `active` |
| service check | `service_monitor` | `ok` when up, otherwise `active` |
| LAN device new / offline / online | `port_security` | `active` / `active` / `ok` |

It also sends a heartbeat (`sentinel_alert`, `ok`) every 60 s. Every request carries a single event and `"partial": true`, and `check_name` is only a fallback for `plugin`, so all events of one kind share one issue per host.

**sentinel-hw.** The device is registered by a superadmin (`/api/sentinel-hw/register`, category `hw`, the web UI address is kept with it). The device does not push events; it reads issues and metrics from Sentinel with an API key. With `sentinel_api.hostname` and `sentinel_api.token` (from the registration) set, it sends an empty partial report (`{"hostname": "...", "partial": true, "events": []}`) after each successful poll, so it appears ONLINE. Its online state follows the same `agents` table and heartbeat rules as any agent.

**Windows collector.** `POST /api/ingest/windows` with `Authorization: Bearer <windows_ingest_key>` (empty key = endpoint disabled, wrong key = `403`). Body `{"host": "...", "events": [{...}, ...]}`, at most 500 events per request. The events are not turned into issues directly: each is appended as a JSON line to `<log_dir>/windows-<host>.log` where only a detector of your own can read it; no shipped detector does.

## Known limitations

- `target` is not part of the server issue key (see [The payload](#the-payload)).

See also: [Architecture](architecture.md), [API](api.md), [Agent](../components/agent.md).
