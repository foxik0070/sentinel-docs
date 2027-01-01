# Configuration

All of Sentinel is configured in one file, **`/etc/sentinel/config.yaml`**. A template with every key and comment is in `/opt/sentinel-commander/config.yaml.example`.

## How the configuration is loaded

```mermaid
flowchart LR
    E["you edit<br/>config.yaml"] --> W["Sentinel notices the change<br/>(watches the file)"]
    W --> V{"validation"}
    V -->|wrong type / value| L["logs a warning<br/>and uses the default"]
    V -->|fine| R["reloads config,<br/>patterns and detectors"]
    L --> R
```

- Most changes take effect **within seconds of saving** — no restart.
- A **restart** (`systemctl restart sentinel-commander`) is needed after changing `web.host`, `web.port`, `https`, `secret_key` and `socketio_allowed_origins`.
- A config error does **not** bring Sentinel down: the wrong value is logged and the default is used.

!!! tip "Always check before saving in production"
    ```bash
    sudo /opt/sentinel-commander/venv/bin/python -m sentinel --check-config
    ```
    Lists problems and returns a non-zero exit code — useful in Ansible / CI too.

Some settings can also be changed in the web UI (Settings); Sentinel then writes them back to `config.yaml`.

## Sections at a glance

| Section / key | Purpose | Chapter |
|---|---|---|
| `instance_name` | name in the header and in notification titles | — |
| `web` | address (an address or an interface name), port, local admin and viewer account (`password_hash` / `viewer_password_hash` take a bcrypt hash and win over the plain `password` / `viewer_password`), `secret_key`; placeholder passwords are replaced, see [Securing the installation](hardening.md) | [Installation](installation.md) |
| `https` | HTTPS directly in Sentinel (cert_file, key_file) | [Installation](installation.md) |
| `ldap` | company account login, role mapping | [Access and roles](access.md) |
| `log_dir`, `data_dir`, `plugin_dir`, `docs_dir`, `security_log_file` | paths to logs, data, detectors, documentation, the permanent security event history (default `/var/log/sentinel-commander/security.log`) | below |
| `log_groups` | log groups in the log viewer | — |
| `detectors` | which detectors run over which logs | below |
| `ai_gateway`, `ollama_*`, `ollama_extra_body`, `embedding_ollama_url` | language model for chat, analyses and the knowledge base | [AI](ai.md) |
| `teams_channels`, `slack`, `webhook`, `mqtt`, `smtp` | instance-wide notification channels | [Notification channels](channels.md) |
| `notify_digest_hour` | hour of the daily digest (default 8) | [Notification channels](channels.md) |
| `notify_internal_hosts` | hosts in the internal network that personal ways, the service for the phone application and the shared Teams channels may use (default none) | [Notification channels](channels.md#hosts-in-the-internal-network) |
| `notify_ha_hosts` | the only Home Assistant servers operators and viewers may use; without it the hosts of `notify_internal_hosts` count | [Notification channels](channels.md#hosts-in-the-internal-network) |
| `duty` | who is on duty, read from a Google table (default none = switched off) | [Duty of the day](duty.md) |
| `ai_digest_hour`, `weekly_report`, `display_tz`, `channel_colors`, `chat_logs_*`, `rag_learn_resolved` | AI digest, weekly report, time zone, colours, chat log excerpts, learning from resolved incidents | [below](#reports-digests-and-display) |
| `auto_register_token` | shared token for automatic agent registration | [Agents](agents.md) |
| `inbound_webhook`, `prometheus`, `self_monitor` | foreign alerts in, metrics, watching Sentinel from outside | [Notification channels](channels.md) |
| `db_retention_days`, `problem_retention_days` | how long data is kept | [Maintenance](maintenance.md) |
| `input_stale_hours` | checking that detectors get fresh data | [Maintenance](maintenance.md) |
| `snapshot_logs`, `snapshot_settle_seconds` | logs a collector rewrites as a whole and how long to wait until they are complete | [Sentinel Plugins](../components/plugins.md#logs-that-are-rewritten-as-a-whole) |
| `agent_primary_detectors`, `agent_primary_minutes` | what the agent reports instead of a detector (no duplicates) | below |
| `auto_remediation_*` | AI fix proposals — when and how often | [Automatic response](../components/auto-response.md) |
| `autonomy` | autonomous actions (off by default) | [Automatic response](../components/auto-response.md) |
| `metric_kinds`, `metric_groups` | meaning and grouping of sensor metrics for predictions | below |
| `security` | login limits, rate limits, whitelist; `api_key_rate_limits`: requests per minute per API key by scope (defaults: read 600, read:root 60, write 300, admin 300; 0 = unlimited); `max_connections_per_address`: open connections of one address (default 128, 0 = no limit; addresses in `trusted_proxies` are not counted) | [Access and roles](access.md) |
| `socketio_allowed_origins` | extra origins allowed to open the live Socket.IO connection | below |
| `geoip_db`, `geoip_asn_db`, `ip_info` | local GeoLite2 databases; information shown next to IP addresses | below |
| `prompts` | AI prompt texts | — |
| `rt` | RT integration (`url`, `user`, `pass`); the certificate is verified — `ca_bundle` for an internal CA, `verify_tls: false` only for a self-signed RT | — |
| `agentless_scan` | network view of machines without an agent (TCP connect only, off unless `enabled`); `allowed_ranges` is required | [Security Center](security-center.md) |
| `security_center` | `{enabled: true, exclude_hosts: []}`: findings and notifications of the Security Center; `exclude_hosts` are machine name patterns (`mgmt*`) that get no findings | [Security Center](security-center.md) |
| `root_known_external` | known external access (supplier, contractor): list of `{owner: "name@vendor.example" (pattern for the key owner), source: "10.0.17.0/24" (address or network, or a list), note}`. A root session that matches BOTH is recorded in the root audit and announced once, but opens no finding while every open session on the machine is such an access; any other session keeps the finding open. A rule without a real owner pattern or without a source is dropped | [Access and roles](access.md) |
| `root_login_learn_days` | how many first days of a machine its root logins over SSH are only learned (default 7, 0–90); later a login from an address with a key Sentinel has not seen is a finding (agent 2026.12.126 or newer) | [Access and roles](access.md#root-logins-over-ssh) |
| `agent_protocol` | `signature` (`off` / `verify` default / `require`: refuse unsigned agent requests), `token_rotate_days` (0 = off), `pause_reactions` (`true` = every agent that supports it stops acting and only reports plans) | [Agents](agents.md) |
| `agent_relays` | names of the machines that may relay reports of others (Sentinel Proxy), as in the list of agents; default none. Each machine still signs its own reports. Read **at startup** | [Sentinel Proxy](../components/proxy.md#settings-in-sentinel) |
| `agent_relay_max_age_hours` | how old a report stored by a proxy may be when it arrives, 1 to 168 (default 72); never less than `queue_hours` of the proxy. Read **at startup** | [Sentinel Proxy](../components/proxy.md#delivered-late) |
| `trusted_proxies` | addresses of reverse proxies and of Sentinel Proxy that may tell the address of the client in `X-Forwarded-For` (default `127.0.0.1`, `::1`). A list you give replaces the default. Read **at startup** | [Installation](installation.md), [Sentinel Proxy](../components/proxy.md#first-installation) |
| `alert_url` | address of Sentinel Alert as the browser reaches it; adds an “In Alert” button next to every IP address in an incident detail (only `http(s)://`, empty = no button) | [Alert](../components/alert.md) |
| `sso` | single sign-on to Sentinel Alert: `enabled` (default off), `secret` (32+ characters, the same as `[sso] secret` in Alert), `ttl_seconds` (10–60, default 60); needs `alert_url`. Adds *Open Alert* to the user menu; admin/superadmin become admin in Alert, others viewer. The application on the phone uses it too: to show the globe of Alert, reading only | [Alert](../components/alert.md) |
| `hsts_seconds` | `Strict-Transport-Security` max-age in seconds over HTTPS; `0` = off (default). Off on purpose: HSTS also forbids clicking through a certificate warning, so enable it only with a certificate browsers trust | — |
| `hw` | login the HW proxy uses on sentinel-hw devices (`web_user`, `web_pass`); the Sentinel account is never sent to a device | [HW robot](../components/hw.md) |

### Further keys

| Key | What it does | More |
|---|---|---|
| `aegis_blocking` | what the network sensor blocks and how; never block, own networks | [Aegis](../components/aegis.md) |
| `auto_remediation_enabled`, `auto_remediation_scope`, `auto_remediation_repeat_hours` | whether fixes are proposed, for `critical` or `all` findings, and after how many hours the same one again | [Automatic response](../components/auto-response.md) |
| `auto_resolve_missing_count` | close a finding after this many reports of the agent without it (default 3) | — |
| `auto_tags` | list of `{plugin or host or channel: pattern, tag}`: tags given to new findings | — |
| `backup` | `enabled`, `interval_hours`, `keep`, `dir`, `include_config`, `public_key` | [Backups](backups.md) |
| `host_cluster_rules`, `default_cluster` | cluster of a machine from a part of its name (first match wins); the fallback (`INFRA`) | — |
| `dashboard` | `url`, `secret`: approval of a new wall display at `/dashboard/approve` (default off) | [Access and roles](access.md#pairing-a-wall-display) |
| `deployment_logins` | list of `{from, key}`: SSH logins of your deployment tools, which are not reported as news | — |
| `fim` | `enabled` (default off), `paths`: files of the Sentinel machine watched for changes | — |
| `ha_thresholds` | limits of Home Assistant sensors (battery, temperatures, voltage, current, print failure) | — |
| `ignored_failed_services`, `low_impact_services` | failed units that are not reported; own services whose restart has limited impact | — |
| `knowledge_base_file` | file of the knowledge base | [AI](ai.md) |
| `ollama_api_key`, `ollama_num_ctx` | key of the model API; size of its context | [AI](ai.md) |
| `selfcheck` | `cert_file`, `cert_days`: watch the certificate of a reverse proxy | [Self-check](self-check.md) |
| `snmp_poll` | `enabled`, `interval`, `targets`: values read over SNMP into telemetry | — |
| `ssh_execution` | `key_path`, `user`, `jump_host` for actions over SSH | [Automatic response](../components/auto-response.md) |
| `telemetry_alerts`, `temperature_hosts` | fixed limits `{metric, above, channel}`; machines whose temperature is watched (empty = all) | — |
| `telemetry_aggregate_after_hours` | raw telemetry older than this becomes hourly averages (0 = never) | [Maintenance](maintenance.md) |
| `worker_threads` | number of threads that process log lines (1–64) | — |
| `agent_heartbeat_timeout` | seconds without a report after which an agent is offline (default 180); a value set for one agent in the web wins | [Agents](agents.md) |
| `ai_sessions_retention_days`, `ai_sessions_history_per_host`, `ai_sessions_stale_minutes` | captured AI sessions: days ended ones are kept (30), ended ones kept and shown per machine (30), minutes without confirmation after which a session is closed (30) | [Audit and Sessions](audit.md) |
| `ai_timeout_seconds` | how long one request to the model may take (default 180) | [AI](ai.md) |
| `api_audit` | record of API calls and failed requests: `enabled` (default off), `retention_days` (30); limits per address for the list of suspicious calls: `auth_fails` (10), `read_burst` (500), `probe_paths` (20) | [Audit and Sessions](audit.md) |
| `api_watch` | a request to a watched address is answered as not found and opens a critical finding (from the Sentinel machine itself only a record, unless `alert_loopback`). `enabled` (default **on**); lists `paths`, `link_paths`, `credentials`, `records` — a list you leave empty is generated at the first start, different on every installation | — |
| `auto_severity_enabled` | the model estimates the severity of a new finding that came without one (default off) | [AI](ai.md) |
| `documentation_url` | address of your own documentation: a link to it next to the documentation window (default none) | — |
| `excluded_client_ips` | list of addresses that are not shown among the connected clients | — |
| `gitea` | `url`, `token`, `repo` (`owner/name`): a new finding of the channel `security` or `root` also opens an issue there; all three are needed | — |
| `infrastructure_mapping` | list of `{name, pattern, mgmt_node, hosts}`: `pattern` (a log file name, `*` allowed) gives the cluster of what is read from that file, `mgmt_node` is where actions for that cluster run | [Automatic response](../components/auto-response.md) |
| `ip_whitelist` | per role (or `*` for roles without their own entry) a list of addresses or networks from which that role may sign in and use the API; default none = from anywhere | [Access and roles](access.md) |
| `issue_history_retention_days` | how long the history of closed findings is kept (default 90 days) | [Backups](backups.md) |
| `lifecycle` | `stale_ttl_by_severity`: hours after which a finding nobody repeats is closed (`critical` 48, `high` 24, `medium` 12, `low` 6, `default` 24; 0 = never), `stale_ack_multiplier` (2) for acknowledged ones, `sys_err_ignore_patterns_extra`: regular expressions of log lines that are no system error | — |
| `notify_channels` | channels whose findings go to the instance-wide Teams channel (default `[security, clusters]`); reports are sent regardless | [Notification channels](channels.md) |
| `overwatch_node_retention_days` | a cluster node nobody has reported for this many days is removed from the cluster view (default 14) | [Agents](agents.md) |
| `root_audit_stale_minutes`, `root_audit_history_per_cluster` | a root session not confirmed for this long is closed (30 minutes); how many recent root sessions are shown per cluster (30) | [Audit and Sessions](audit.md) |
| `telemetry_normal_ranges` | list of `{metric, min, max}` (`*` allowed in `metric`): a value inside is not an anomaly. Default: voltage metrics 207–253; your list **replaces** it | — |
| `topology` | network map: `manual_links` (`{from, to, label}`), `snmp_targets` (`{host, community, version}`: CDP/LLDP neighbours, needs `snmpwalk`), `snmp_poll_interval` (300 s) | — |
| `user_scope` | permissions and machine scope per user: `enabled` (on unless `false`; limits nobody by itself), `new_users: minimal` | [Permissions and Machine Scope](permissions.md) |
| `vulnerabilities` | matching of installed packages with vulnerability data: `enabled` (default on), `refresh_hours` (24), `fetch_details` (on); own `https://` sources `osv_base`, `osv_api`, `kev_url`, `epss_url` | [Vulnerabilities](vulnerabilities.md) |
| `windows_ingest_key` | secret that Windows machines send as `Authorization: Bearer …` to `/api/ingest/windows`; empty (default) = switched off; at most 500 machine names | — |

## Detectors

A detector reads logs written to `log_dir` by your application or another system (only `system_detector` and `services_detector` ship with Sentinel, see [Detectors & Plugins](../components/plugins.md)). Each entry in `detectors` says which detector runs over which file:

```yaml
plugin_dir:                      # searched in this order; on a name clash the first wins
  - /opt/sentinel-commander/sentinel/plugins
  - /opt/sentinel-custom
detectors:
  - plugin: services_detector
    match_pattern: services.log  # file name (* and ? allowed)
    enabled: true
  - plugin: app_errors           # your own detector
    match_pattern: myapp.log
    enabled: true
    params: {}                   # detector-specific parameters
  - plugin: system_detector
    match_pattern: system.log
    enabled: true
    stale_hours: 0               # 0 = do not check input freshness (event-only source)
```

!!! warning "Sentinel watches itself"
    - A detector listed in the config that failed to load creates the finding **SENTINEL · detectors_missing**.
    - When a detector's input log has not changed for longer than `input_stale_hours` (24 h), a **SENTINEL · stale_input** finding is created for that detector — otherwise it would report "all fine" over frozen data. `ok_match` can additionally require a success line, see [Sentinel Plugins](../components/plugins.md).

## Agent vs. detector

When an agent and a detector over collector logs report the same thing (ports, services, disks, temperatures), the agent wins. Detectors listed in `agent_primary_detectors` are not stored for a machine whose agent reported within the last `agent_primary_minutes` (30) minutes. When the agent goes silent, the detector takes over.

## Rules for sensor metrics

For predictions from infrastructure sensors (metrics not reported by agents), tell Sentinel what each metric is:

```yaml
metric_kinds:                    # the first matching rule wins
  - match: "pressure"            # regular expression on the metric name (case-insensitive)
    kind: drop_bad               # drop_bad / rise_bad / trend / ignore
    unit: bar
  - match: "temp"
    kind: rise_bad
    change_abs: 3                # "what is changing" only from a change of 3 units (or change_rel: 0.2)
metric_groups:
  - match: "^loop(\\d+)_"        # group from part of the name
    label: "Group {0}"
```

Without rules, metrics only appear under "What is changing". The usual range is computed from history — no manual limits needed.

## Live connection and agent map

| Key | Default | Meaning |
|---|---|---|
| `socketio_allowed_origins` | empty (same origin only) | List of origins (e.g. `https://dashboard.example.com`) that may open a Socket.IO connection from another site. The connection still needs a login (session, API key or Basic). Read **at startup** — restart after a change. |
| `geoip_db` | `/var/lib/sentinel-commander/GeoLite2-City.mmdb` | Local GeoLite2 City database (read with `maxminddb`) used to place agents with a public IP on the map and to show the country of public addresses. Without the file agents stay off the map; no address is sent to an external service. |
| `geoip_asn_db` | `/var/lib/sentinel-commander/GeoLite2-ASN.mmdb` | Local GeoLite2 ASN database — the ISP of public addresses |
| `ip_info.enabled` | `true` | show what is known about an IP next to it in findings, notifications, clients, sessions and the user audit |
| `ip_info.ptr_public` | `false` | look up the DNS name of **public** addresses too (the reverse lookup goes to a DNS server the address owner controls) |
| `ip_info.vpn_user_pattern` | `^vpn-([A-Za-z0-9_.-]+?)\.` | regular expression that takes the VPN user from the DNS name |
| `ip_info.vpn_networks` | `[]` | networks (CIDR) whose addresses are labelled VPN |

```yaml
socketio_allowed_origins: []
geoip_db: /var/lib/sentinel-commander/GeoLite2-City.mmdb
geoip_asn_db: /var/lib/sentinel-commander/GeoLite2-ASN.mmdb
ip_info:
  enabled: true
  ptr_public: false
  vpn_networks: [10.8.0.0/16]
```

The map itself is offline: it draws bundled country outlines, no map tiles are downloaded. The GeoLite2 database is not part of the package; download it from MaxMind (free account) and keep it up to date yourself.

## Reports, digests and display

| Key | Default | Meaning |
|---|---|---|
| `ai_digest_hour` | `7` | hour (0–23, server time) of the daily AI summary of the last 24 h; `-1` turns it off |
| `weekly_report.day` | `0` | weekday of the weekly report, `0` = Monday … `6` = Sunday |
| `weekly_report.hour` | `8` | hour of the weekly report |
| `display_tz` | empty (UTC) | time zone name (e.g. `Europe/Prague`) used by the time conversion API (`/api/timezone/*`); other timestamps are not affected. Needs the `pytz` module, otherwise UTC |
| `channel_colors` | see below | colours of channels on incident cards; only the keys you give are overridden |
| `chat_logs_max_files` | `5` | how many log files the chat sends to the model (only files that active incidents point at) |
| `chat_logs_lines` | `40` | how many last lines of each such file |
| `rag_learn_resolved` | `true` | when an incident with comments is resolved, store it and its comments in the knowledge base for future answers |

```yaml
ai_digest_hour: 7
weekly_report: {day: 0, hour: 8}
display_tz: Europe/Prague
channel_colors:                  # channel name (case-insensitive): colour
  SECURITY: "#dc3545"
  INFRA: "#17a2b8"
```

Built-in colours exist for `SECURITY`, `INFRA`, `ICINGA`, `ROOT`, `LOGIN` and `AGENT`. Setting `chat_logs_max_files: 0` stops the chat from sending any log excerpts.

## Incident lifecycle

| Key | Default | Meaning |
|---|---|---|
| `auto_resolve_hours` | `4` | an active incident of a machine whose agent is ONLINE but that has not been reported for this many hours is closed automatically. What an agent does not repeat with every report (findings from collected logs and server jobs, single events of the alert bridge and hardware devices) is left at least 26 hours; some findings are closed only by a person or their source, never by time |
| `issue_expiry_days` | `{}` | per channel (`channel: days`, fractions allowed): active incidents not seen for that long are closed. Channel names are case-insensitive |
| `auto_duplicate_enabled` | `true` | a new incident is compared with active ones and a hint is added when it looks like a duplicate |
| `process_rotated_logs` | `false` | at start also read lines from freshly rotated logs (`*.log.1`, `*.log.1.gz`, up to 24 h old, last 500 lines), so lines written between rotation and start are not lost |
| `telemetry_anomaly_ignore` | `[ai_sessions]` | metric name patterns (`*` and `?` allowed) excluded from anomaly detection. A list you give **replaces** the default |
| `root_audit_jump_hosts` | `[]` | addresses, networks (CIDR) or DNS name patterns of jump hosts; a root session coming from one is marked as coming through a jump host |
| `ssh_update_check_enabled` | `false` | every `ssh_update_check_interval` seconds (default `3600`) Sentinel connects over SSH by hostname to each ONLINE agent and counts `apt` upgrades; creates the incident `UPDATES|<host>`. Debian-family hosts only; the agent's own update check is preferred |

```yaml
auto_resolve_hours: 4
issue_expiry_days:
  infra: 3
  security: 14
telemetry_anomaly_ignore: ["ai_sessions", "sensor.test_*"]
root_audit_jump_hosts: ["192.0.2.0/24", "jump*.example.org"]
```

### Escalation and service level rules

`escalation_rules` raises the severity of incidents that stay open. Every minute Sentinel checks each active incident (not acknowledged); the first rule whose age and channel match and whose severity is higher than the current one is applied, and a notification with context is sent. `sla_rules` sets a time limit per channel: incidents older than that count as an SLA breach in the weekly report and rank higher in the triage list.

| Field | Meaning |
|---|---|
| `escalation_rules[].after_hours` | required; age of the incident in hours (default 24 when missing, but a rule without it is reported by `--check-config`) |
| `escalation_rules[].severity` | new severity: `low`, `medium`, `high` (default), `critical` |
| `escalation_rules[].channels` | comma-separated channel names, or `"*"` (default) |
| `sla_rules[].channel` | required; channel name |
| `sla_rules[].hours` | required; limit in hours |

```yaml
escalation_rules:
  - {after_hours: 4,  severity: high,     channels: "security,root"}
  - {after_hours: 12, severity: critical, channels: "*"}
sla_rules:
  - {channel: security, hours: 2}
  - {channel: infra, hours: 8}
```

## Monitoring from Sentinel

| Key | Meaning |
|---|---|
| `heartbeat_urls` | list of URLs checked every minute; each entry has `name`, `url`, optional `timeout_s` (default 10) and `failures` (default 3, from Sentinel 2027.01.001). An HTTP status of 400 or more, or no answer, that many times in a row creates the incident `HEARTBEAT|<name>`; for `https://` addresses a certificate that expires within 14 days creates `SSL_EXPIRY|<name>` |
| `dns_checks` | list of domains checked hourly; each entry is a domain or `{domain, types}` (default type `A`). A failed lookup creates `DNS_FAIL|<domain>|<type>` (high), a changed answer `DNS_CHANGE|<domain>` (medium). Needs the `dnspython` module |
| `slo_targets` | availability target in percent per host for the SLO view (`/api/analytics/slo`); `default` applies to hosts without their own value (built-in `99.9`). Your values are added to the default |
| `influxdb` | export of telemetry to InfluxDB 2.x: `url`, `token`, `org` (default `sentinel`), `bucket` (default `sentinel`). Active only when `url` and `token` are set |

```yaml
heartbeat_urls:
  - {name: status-page, url: "https://status.example.org/health", timeout_s: 10}
dns_checks:
  - {domain: example.org, types: [A, MX]}
slo_targets: {default: 99.9, web01.example.org: 99.5}
influxdb: {url: "http://192.0.2.20:8086", token: <token>, org: sentinel, bucket: sentinel}
```

!!! note "Keys that have no effect"
    `prometheus.pushgateway_url` and `homeassistant.notify_service` are read but nothing uses them (Prometheus is scraped, Home Assistant is reached through a webhook); leave them out.
### Syslog and SNMP trap receivers

Both listen on UDP, which carries no authentication, so limit who may send:

```yaml
syslog_receiver:
  enabled: true
  port: 1514                          # below 1024 needs root or cap_net_bind_service
  allowed_sources: ["192.0.2.0/24"]   # empty or missing = any address
  rate_limit_per_minute: 600          # per source address; 0 = no limit
snmp_trap:
  enabled: true
  port: 1162
  community: ""                       # empty = accept all
  allowed_sources: ["192.0.2.0/24"]
  rate_limit_per_minute: 600
```

The default limit is 600 messages a minute from one address; the rest of that minute is dropped and written to the log once. The syslog limit counts only messages that pass the severity filter. A source address of a UDP packet can be forged, so keep the port closed in the firewall to the outside as well.

### Web check of Sentinel itself

The self health check requests the web page without logging in and without following redirects (200, 401 and 302 mean it is up), and checks that the database answers. It leaves no failed logins in the authentication log.

## Minimal complete example

```yaml
instance_name: PROD
web: {host: 0.0.0.0, port: 5050, username: admin, password: <password>, secret_key: <random>}
log_dir: /var/log/sentinel-commander/logs
plugin_dir: /opt/sentinel-commander/sentinel/plugins
detectors:
  - {plugin: system_detector, match_pattern: system.log, enabled: true}
  - {plugin: services_detector, match_pattern: services.log, enabled: true}
ollama_url: http://localhost:11434/v1/chat/completions
ollama_model: llama3.2
smtp: {host: smtp.example.com, port: 587, user: sentinel, pass: <password>, from: sentinel@example.com}
```
