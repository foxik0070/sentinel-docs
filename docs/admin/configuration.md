# Configuration

All of Sentinel is configured in one file, **`/etc/sentinel/config.yaml`**. A template with every key and comment is in `/opt/Sentinel/config.yaml.example`.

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
- A **restart** (`systemctl restart sentinel`) is needed after changing `web.host`, `web.port`, `https`, `secret_key` and `socketio_allowed_origins`.
- A config error does **not** bring Sentinel down: the wrong value is logged and the default is used.

!!! tip "Always check before saving in production"
    ```bash
    sudo /opt/Sentinel/venv/bin/python -m sentinel --check-config
    ```
    Lists problems and returns a non-zero exit code — useful in Ansible / CI too.

Some settings can also be changed in the web UI (Settings); Sentinel then writes them back to `config.yaml`.

## Sections at a glance

| Section / key | Purpose | Chapter |
|---|---|---|
| `instance_name` | name in the top bar and in notification titles | — |
| `web` | address, port, local admin and viewer account, `secret_key` | [Installation](installation.md) |
| `https` | HTTPS directly in Sentinel (cert_file, key_file) | [Installation](installation.md) |
| `ldap` | company account login, role mapping | [Access and roles](access.md) |
| `log_dir`, `data_dir`, `plugin_dir`, `docs_dir` | paths to logs, data, detectors, documentation | below |
| `log_groups` | log groups in the log viewer | — |
| `detectors` | which detectors run over which logs | below |
| `ai_gateway`, `ollama_*`, `ollama_extra_body`, `embedding_ollama_url` | language model for chat, analyses and the knowledge base | [AI](ai.md) |
| `teams_channels`, `slack`, `webhook`, `mqtt`, `smtp` | instance-wide notification channels | [Notification channels](channels.md) |
| `notify_digest_hour` | hour of the daily digest (default 8) | [Notification channels](channels.md) |
| `auto_register_token` | shared token for automatic agent registration | [Agents](agents.md) |
| `inbound_webhook`, `prometheus`, `self_monitor` | foreign alerts in, metrics, watching Sentinel from outside | [Notification channels](channels.md) |
| `db_retention_days`, `problem_retention_days` | how long data is kept | [Maintenance](maintenance.md) |
| `input_stale_hours` | checking that detectors get fresh data | [Maintenance](maintenance.md) |
| `agent_primary_detectors`, `agent_primary_minutes` | what the agent reports instead of a detector (no duplicates) | below |
| `auto_remediation_*` | AI fix proposals — when and how often | [Automatic response](../components/auto-response.md) |
| `autonomy` | autonomous actions (off by default) | [Automatic response](../components/auto-response.md) |
| `metric_kinds`, `metric_groups` | meaning and grouping of sensor metrics for predictions | below |
| `security` | login limits, rate limits, whitelist | [Access and roles](access.md) |
| `socketio_allowed_origins` | extra origins allowed to open the live Socket.IO connection | below |
| `geoip_db`, `geoip_asn_db`, `ip_info` | local GeoLite2 databases; information shown next to IP addresses | below |
| `prompts` | AI prompt texts | — |

## Detectors

A detector reads logs written to `log_dir` by a collector (e.g. sentinel-overhealth) or another system. Each entry in `detectors` says which detector runs over which file:

```yaml
plugin_dir:                      # searched in this order; on a name clash the first wins
  - /opt/Sentinel/sentinel/plugins
  - /opt/sentinel-plugins
detectors:
  - plugin: services_detector
    match_pattern: services.log  # file name (* and ? allowed)
    enabled: true
  - plugin: capacity_detector
    match_pattern: capacity.log
    enabled: true
    params: {}                   # detector-specific parameters
  - plugin: system_detector
    match_pattern: system.log
    enabled: true
    stale_hours: 0               # 0 = do not check input freshness (event-only source)
```

!!! warning "Sentinel watches itself"
    - A detector listed in the config that failed to load creates the finding **SENTINEL · detectors_missing**.
    - When none of a detector's input logs changed for longer than `input_stale_hours` (24 h), **SENTINEL · stale_input** is created — otherwise the detector would report "all fine" over frozen data.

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
| `geoip_db` | `/var/lib/sentinel/GeoLite2-City.mmdb` | Local GeoLite2 City database (read with `maxminddb`) used to place agents with a public IP on the map and to show the country of public addresses. Without the file agents stay off the map; no address is sent to an external service. |
| `geoip_asn_db` | `/var/lib/sentinel/GeoLite2-ASN.mmdb` | Local GeoLite2 ASN database — the ISP of public addresses |
| `ip_info.enabled` | `true` | show what is known about an IP next to it in findings, notifications, clients, sessions and the user audit |
| `ip_info.ptr_public` | `false` | look up the DNS name of **public** addresses too (the reverse lookup goes to a DNS server the address owner controls) |
| `ip_info.vpn_user_pattern` | `^vpn-([A-Za-z0-9_.-]+?)\.` | regular expression that takes the VPN user from the DNS name |
| `ip_info.vpn_networks` | `[]` | networks (CIDR) whose addresses are labelled VPN |

```yaml
socketio_allowed_origins: []
geoip_db: /var/lib/sentinel/GeoLite2-City.mmdb
geoip_asn_db: /var/lib/sentinel/GeoLite2-ASN.mmdb
ip_info:
  enabled: true
  ptr_public: false
  vpn_networks: [10.8.0.0/16]
```

The map itself is offline: it draws bundled country outlines, no map tiles are downloaded. The GeoLite2 database is not part of the package; download it from MaxMind (free account) and keep it up to date yourself.

## Minimal complete example

```yaml
instance_name: PROD
web: {host: 0.0.0.0, port: 5050, username: admin, password: <password>, secret_key: <random>}
log_dir: /var/log/sentinel/logs
plugin_dir: [/opt/Sentinel/sentinel/plugins, /opt/sentinel-plugins]
detectors:
  - {plugin: system_detector, match_pattern: system.log, enabled: true}
  - {plugin: services_detector, match_pattern: services.log, enabled: true}
ollama_url: http://localhost:11434/v1/chat/completions
ollama_model: llama3.2
smtp: {host: smtp.example.com, port: 587, user: sentinel, pass: <password>, from: sentinel@example.com}
```
