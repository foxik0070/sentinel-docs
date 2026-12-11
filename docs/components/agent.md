# Sentinel Agent

The agent is a **small service that runs on every monitored machine**. Once a minute it checks what is wrong on the machine (disks, services, security, updates…) and sends the result to Sentinel. It listens on nothing and nobody connects to it — it only sends.

## What it is for

| You need to… | The agent does it like this |
|---|---|
| know that a service crashed or a disk disappeared | `services`, `mounts` checks |
| watch disk space, memory, temperature | `storage`, `memory`, `temperature` (with hysteresis, so reports do not flap) |
| spot an attack or a suspicious change | new listening port, root login, changed SSH keys and cron, reverse shell, rootkit, account with UID 0 |
| not forget about updates | pending security updates, reboot needed after a new kernel |
| see hardware wear trends | disk, SMART, ECC and temperature metrics — Sentinel computes the trend |
| optionally act without a human | [automatic response](auto-response.md) (dry run by default) |

!!! note "What the agent does not do"
    It opens no port, accepts no commands from the server and does not update itself. A compromised server therefore cannot reach the machines through the agent.

## How it works

```mermaid
flowchart LR
    K["Checks<br/>(46, in order)"] --> P["Severity<br/>policy"]
    P --> F{"Delta filter<br/>text changed?"}
    F -->|yes| E["new event"]
    F -->|no| X["nothing new"]
    E --> R["+ re-affirm all<br/>active problems"]
    X --> R
    R -->|HTTPS POST| S["Sentinel<br/>/api/v1/agent/ingest"]
    R -.->|server unreachable| B["retry buffer<br/>(max 500 events)"]
    B -.->|next time| S
```

1. **Start.** The agent loads `/etc/sentinel/agent_config.yaml` and the saved state from `/var/lib/sentinel/state.json`. It sends one short "started" report right away (so a restart during a package upgrade is back before the server marks the agent offline), then waits `boot_delay_sec` (default 90 s) so that services have time to come up after a machine boot and nothing is reported falsely.
2. **Cycle.** It runs all enabled checks one after another. Each returns a status `OK`, `WARNING`, `CRITICAL` or `INFO` and a text message.
3. **Severity policy.** Before sending, severity is aligned to a fixed model: `CRITICAL` is reserved for signs of an attack, operations and hardware are at most `WARNING`, maintenance (updates, reboot, certificates) is `INFO`. See [Severity](#severity).
4. **Delta filter.** An event is sent only when the **message text** has changed since it was last sent. The same state is not sent again.
5. **Re-affirming active problems.** The exception to the delta rule: every problem that still persists is sent again in every cycle (the full event, details included). The server thus knows the problem is still there; a problem the agent leaves out of its reports is resolved by the server after a few reports (`auto_resolve_missing_count`, default 3).
6. **Sending.** One HTTPS POST with all events. An empty report is sent too — it doubles as "I am alive". If the server does not answer, the events go into a retry buffer (also saved to disk) and are sent next time.
7. **Pause** for `metrics_push_sec` (default 60 s), then back to step 2.

!!! tip "Why the agent works this way"
    The delta filter saves the network and the server — a thousand machines send only changes. Re-affirming active problems makes sure nothing "disappears" after a server restart while the problem really persists.

### When the server considers the agent offline

The server waits for the next report at most `agent_heartbeat_timeout` (default 180 s, set on the server). The time between two reports is **cycle duration + `metrics_push_sec`**. If one check takes minutes, the machine starts flapping online/offline. That is why the agent measures its cycle and reports it itself above `cycle_warn_sec` (default 150 s) — naming the three slowest checks.

When the timeout passes, Sentinel creates the finding **Agent not reporting** (`AGENT|<host>|agent_offline`). On `SIGTERM` (service stop, system shutdown) the agent sends a last "stopping" report with the reason, so the finding can say the agent **was stopped** rather than that it disappeared without saying goodbye.

### What exactly the agent sends

```json
{
  "timestamp": "2026-12-06T08:00:00+00:00",
  "hostname": "web-01",
  "agent_version": "2026.12.035",
  "os_name": "Debian GNU/Linux 12 (bookworm)",
  "os_id": "debian",
  "events": [
    {"plugin": "agent_storage_capacity_monitor", "target": "/var",
     "status": "WARNING", "message": "..."}
  ],
  "metrics": {"agent_cycle_sec": 2}
}
```

- `events` — changes and re-affirmations of active problems. An event may also carry `code` and `params` (a machine-readable description Sentinel turns into a readable sentence), `evidence` (collected evidence) and `auto_response` (result of the automatic response).
- `metrics` — numbers for charts and trends (cycle duration, hardware metrics).
- `ai_sessions` — list of running AI tools, only when the AI session check is enabled.
- The version is read from the `VERSION` file in the package; Sentinel compares it with the majority of the fleet in the agents table.
- `os_name` and `os_id` come from `/etc/os-release`, so that AI suggests commands for the right distribution.

## Installation

The step-by-step procedure (token, package, config, verification) is in [Deploying Agents](../admin/agents.md). In short:

1. Create a token in Sentinel (manual registration or a shared `auto_register_token`).
2. Install the `sentinel-agent` package (`apt` / `dnf`). **There is no other way** — no git, no virtualenv, no self-update.
3. Fill in `/etc/sentinel/agent_config.yaml` (server URL and token).
4. `systemctl enable --now sentinel-agent`.

What the package installs:

| Path | Contents |
|---|---|
| `/opt/sentinel-agent/` | agent code, run by the system `python3` |
| `/usr/lib/systemd/system/sentinel-agent.service` | the service (`Type=notify`, `WatchdogSec=1200s`, `Restart=always`, `RefuseManualStop=yes` — see [Keeping the agent alive](../admin/agents.md#keeping-the-agent-alive)). Do not put your own unit into `/etc/systemd/system` — it would override the packaged one. |
| `/etc/sentinel/agent_config.yaml` | configuration (mode `0600`, root) |
| `/var/lib/sentinel/` | state: `state.json` (delta filter, active problems, integrity baselines, retry buffer), `agent_token`, journal cursors |

!!! note "Python"
    The agent runs on the system `python3` and needs only `requests` and `PyYAML` from the distribution repositories. The `.rpm` package accepts Python 3.6 (RHEL 8); the `.deb` package requires Python 3.9+.

!!! tip "The agent's own token"
    When registering with a shared token, the agent receives **its own token** from the server and stores it in `/var/lib/sentinel/agent_token` (mode `0600`). It takes precedence over the token in the config, so not even Ansible regenerating the config overwrites it.

Updating = a newer package (`apt-get install --only-upgrade sentinel-agent` / `dnf upgrade sentinel-agent`). The package restarts the service after an update.

## Configuration

File `/etc/sentinel/agent_config.yaml`. Only `sentinel_api.url` and `sentinel_api.token` are required — without them the agent exits immediately with a clear message. **All checks are disabled by default**, except `hw_metrics` and watching `/` for a read-only remount.

### Minimal configuration

```yaml
sentinel_api:
  url: https://sentinel.example.com/
  token: <agent-token>
  hostname: web-01          # name in Sentinel (default: machine hostname)

checks:
  services:
    - {name: sshd, severity: CRITICAL}
  storage: {enabled: true, paths: [/, /var]}
  memory: {enabled: true}
  system: {monitor_global_systemd: true}
```

### Connection and runtime

| Key | Default | Meaning |
|---|---|---|
| `sentinel_api.url` | — (required) | Sentinel address; `http://` works, but the agent warns that the token travels unencrypted |
| `sentinel_api.token` | — (required) | agent token |
| `sentinel_api.hostname` | machine hostname | name the machine reports under |
| `sentinel_api.verify_tls` | `true` | verify the server certificate |
| `sentinel_api.ca_bundle` | — | path to a custom CA (takes precedence over `verify_tls`) |
| `sentinel_api.source_ip` | — | outgoing address when the machine has several interfaces (so it does not report twice) |
| `sentinel_api.gzip` | `false` | compress the request body |
| `agent_core.state_file` | `/var/lib/sentinel/state.json` | saved state; `agent_token` lives next to it |
| `agent_core.max_pending_events` | `500` | how many events to keep while the server is unreachable |
| `agent_core.max_self_rss_mb` | `0` (off) | above this memory use the agent exits and systemd starts it again cleanly |
| `intervals.metrics_push_sec` | `60` | pause between cycles |
| `intervals.boot_delay_sec` | `90` | wait after start before the first cycle of checks (the "started" report goes out immediately) |
| `intervals.cycle_warn_sec` | `150` | report a slow cycle (0 = off); keep it below the server limit of 180 s |

### Checks

All checks live under the `checks:` key. The table lists the switch, what the check watches and the main parameters with their defaults.

| Section / switch | What it watches | Parameters (default) |
|---|---|---|
| `services` (list) | service is neither `active` nor `inactive` (e.g. `failed`) | `name`, `severity` (CRITICAL), `confirm_count`; globally `service_confirm_count: 2`, `service_transient_limit: 5` |
| `mounts` (list) | volume not mounted or not responding | `path`, `severity`; `mount_timeout_seconds: 30` (all volumes are tested at once) |
| `storage.enabled` | disk and inode usage | `paths`, `warn_percent: 85`, `crit_percent: 95` |
| `storage.monitor_raid` | degraded array in `/proc/mdstat` | — |
| `storage.monitor_wearout` | SSD wear (`smartctl`) | reports at remaining life ≤ 20 % |
| `storage.monitor_disk_health` | overall SMART disk health | skipped on virtual machines |
| `memory.enabled` | available memory and swap | `warn_percent: 85`, `crit_percent: 95`, `monitor_swap: true` |
| `temperature.enabled` | temperature from `/sys/class/thermal` and `hwmon` | `warning: 75.0`, `critical: 85.0` |
| `kernel.monitor_oom` | a process killed by the OOM killer | — |
| `kernel.monitor_zombies` | zombie processes | `max_zombies: 5` |
| `kernel.monitor_io_hangs` | processes stuck in state D | — |
| `kernel.monitor_taint` | "tainted" kernel | `taint_ignore_bits: [12, 13, 16]` (permanent bits from out-of-tree drivers) |
| `system.monitor_time_sync` | time synchronisation | — |
| `system.monitor_global_systemd` | failed systemd units | `systemd_ignore_units`, `systemd_severity` (see below) |
| `network.monitor_dns` | name resolution | `dns_test_domain: one.one.one.one` (use an internal name on an isolated network) |
| `network.monitor_reachability` | ping to targets and the gateway | `ping_targets`, `ping_gateway: true`, `ping_max_latency_ms: 200` |
| `network.http_checks` (list) | HTTP(S) availability | `url`, `expect_status: 200`, `max_latency_ms: 5000` |
| `network.monitor_ip_change` | change of the main outgoing address | — |
| `network.bandwidth_warn_mbps` | interface traffic above a limit | `0` = off; `bandwidth_ifaces` |
| `network.monitor_mdns_conflict` | duplicate name on the network (Avahi) | — |
| `network.monitor_conntrack` | conntrack table filling up | — |
| `hardware.monitor_readonly_remount` | volume remounted read-only | **on**; `readonly_mounts: ['/']` |
| `hardware.monitor_fans` | fan at 0 RPM | — |
| `hardware.nut_ups` | UPS via NUT (on battery, low battery) | UPS name for `upsc` |
| `hardware.monitor_rpi_throttling` | Raspberry Pi undervoltage and throttling | — |
| `netconfig.firewall` / `routes` / `dns` / `vpn` | changed firewall rules, routing, `resolv.conf`, new VPN tunnel | `true/false` switches |
| `security.monitor_ports` | new listening TCP port | `allowed_ports` (numbers and ranges `"5900-5999"`), `baseline_settle_seconds: 300` |
| `security.monitor_root_logins` | root logins | `root_login_ignore_ips` |
| `security.check_system_updates` | pending security updates, reboot needed | `update_grace_hours: 48` (Debian: reported only after this time) |
| `security.scan_cves` | running kernel against known local CVEs | — |
| `security.fail2ban_stats` | number of addresses banned by fail2ban | `fail2ban_threshold: 50` |
| `security.auth_failures.enabled` | repeated failed logins — counted per connection: keys refused before a successful login (an SSH agent offering several keys) are not failures; the report names the source, the account and the owner of the most tried key from `authorized_keys` (or "unknown key") | `threshold: 20`, `window_minutes: 60`, `unit: sshd`, `ignore_ips` (explicit exceptions only — management hosts are reported too) |
| `security.monitor_suspicious` | changes to critical files, SSH keys and cron, reverse shell, mining, rootkit (`/etc/ld.so.preload`), UID 0, SUID in `/tmp` | `suspicious_ignore`, `sudo_fail_threshold: 3` |
| `security.forbid_user_ssh_keys` | users with `~/.ssh/authorized_keys` (only with `monitor_suspicious`) | `forbid_user_ssh_keys_allow` — accounts allowed to have keys |
| `security.monitor_raw_sockets` | processes holding raw sockets | — |
| `security.monitor_outbound` | outgoing connections to suspicious ports | `suspicious_remote_ports` |
| `security.monitor_priv_groups` | new member of a privileged group | — |
| `security.pkg_integrity` | package checksums | once a week |
| `security.check_needrestart` | services running old libraries | — |
| `security.check_unattended_upgrades` | failing automatic updates | — |
| `security.ssl_certs` (list of paths) | certificate nearing expiry | — |
| `user_load.enabled` | a user loading the machine | `cpu_percent: 200`, `rss_mb: 16384`, `ignore_users` |
| `ai.monitor_sessions` | who runs AI tools and local models | `allowed_users`, `allowed_tools`, `ignore_tools` |
| `backup.pbs.enabled` | Proxmox Backup Server: age of the latest backups | `max_age_hours: 30`, `datastores: {name: hours}`, `ignore_groups` |
| `hw_metrics.enabled` | **reports nothing**, only sends disk, SMART, ECC and temperature metrics for trends | **on**; `interval_sec: 600` |

!!! tip "Hysteresis"
    `storage`, `memory` and `temperature` do not jump back and forth around a threshold. Going up requires `confirm_count` consecutive measurements (default 2), going down requires dropping below the threshold minus `hysteresis` (default 5). Both keys go into the respective section.

!!! warning "`systemd_ignore_units` replaces the default list"
    The default list ignores `session-*.scope`, `user@*.service` and `user-*.slice` (user sessions that routinely fail with a different number each time). If you set your own list, add these patterns to it. `systemd_severity`, on the other hand, **extends** the default levels (and takes precedence).

### Severity

The agent aligns severity centrally, so neither individual checks nor the config can bypass it:

| Result | When |
|---|---|
| `CRITICAL` | signs of an attack only: reverse shell, mining, execution from `/tmp` or a deleted file, rootkit via `/etc/ld.so.preload`, an account with UID 0 other than root, a SUID file in a temporary directory |
| `WARNING` | everything else that was `CRITICAL` in the config or check — including a service configured as `CRITICAL` |
| `INFO` | maintenance: updates, reboot needed, needrestart, kernel CVEs, certificates, zombie processes, kernel taint (Maintenance category, daily summary only) |

The config also accepts the abbreviations `CRIT` and `WARN`.

### Full example

```yaml
agent_core:
  state_file: /var/lib/sentinel/state.json
  max_pending_events: 500

sentinel_api:
  url: https://sentinel.example.com/
  token: <agent-token>
  hostname: node-04
  verify_tls: true

intervals:
  metrics_push_sec: 60
  boot_delay_sec: 90
  cycle_warn_sec: 150

checks:
  services:
    - {name: sshd, severity: CRITICAL}
    - {name: postfix, severity: WARNING}
  mounts:
    - {path: /home, severity: CRITICAL}
  mount_timeout_seconds: 30
  storage: {enabled: true, paths: [/, /home], warn_percent: 85, crit_percent: 95,
            monitor_raid: true, monitor_disk_health: true}
  memory: {enabled: true}
  temperature: {enabled: true, warning: 75.0, critical: 85.0}
  kernel: {monitor_oom: true, monitor_taint: true}
  system:
    monitor_time_sync: true
    monitor_global_systemd: true
    systemd_severity:
      low: ['backup-*.service']
  network: {monitor_dns: true, dns_test_domain: example.com}
  security:
    monitor_root_logins: true
    root_login_ignore_ips: [192.0.2.10]
    monitor_ports: true
    allowed_ports: ['5900-5999']
    check_system_updates: true
    update_grace_hours: 48
    monitor_suspicious: true
    auth_failures: {enabled: true, threshold: 20, window_minutes: 60}
  hw_metrics: {enabled: true, interval_sec: 600}
```

!!! note "An empty section is fine"
    A section without content (e.g. `agent_core:`) is treated as empty and does not stop the agent. The `git_auto_update` key from older configs is ignored — the agent logs that once.

## Operation

### Useful commands

```bash
# All checks once, result as JSON. Sends nothing, changes no state.
sudo python3 /opt/sentinel-agent/sentinel_agent.py --dry-run

# Active problems as the agent sees them (reads state.json)
sudo python3 /opt/sentinel-agent/sentinel_agent.py --issues

# Test finding: sends it, waits for Enter, then resolves it again
sudo python3 /opt/sentinel-agent/sentinel_agent.py --test

# Service status and latest entries
systemctl status sentinel-agent
journalctl -u sentinel-agent -n 50
```

!!! warning "`--dry-run` only shows changes"
    `--dry-run` loads the running service's saved state, so the delta filter applies here too: it prints only what has changed since the service last reported. An empty list `[]` means "nothing new", not "all fine". Persisting problems are shown by `--issues`.

### Changing the configuration without a restart

The agent reads its config **at start and on SIGHUP** — it does not watch for changes itself.

```bash
sudo systemctl kill -s HUP --kill-who=main sentinel-agent
journalctl -u sentinel-agent -n 5     # "Config reloaded via SIGHUP."
```

Changing `sentinel_api.url` or `token` requires a restart: `systemctl kill -s TERM sentinel-agent` (the unit refuses `systemctl restart`; Restart=always starts the agent again within 10 s). If the new config cannot be loaded, the agent logs the error and keeps running with the old one.

!!! tip "A disabled check cleans up after itself"
    When you disable a check in the config while its problem is still active, the agent sends its resolution. Otherwise it would hang in Sentinel forever.

### What the journal lines mean

| Line | Meaning |
|---|---|
| `Restored persisted state: …` | saved state loaded after start |
| `Enforcing system stabilization grace period (90s)` | waiting `boot_delay_sec` |
| `Pushed N state updates.` | N events sent |
| `Pushed heartbeat matrix (0 state updates).` | nothing new, just "I am alive" |
| `Failed to push … Buffered N events for retry` | server unreachable, events are waiting |
| `Config reloaded via SIGHUP.` | config reloaded |
| `agent_core.git_auto_update is no longer supported` | remove that key from the config |

### Adjustments suggested by Sentinel

For a finding that repeats and is expected on that machine (e.g. a unit that always fails there), the finding detail in Sentinel offers a ready YAML snippet for a permanent change to the agent config. See [Findings](../user/findings.md).

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| The service exits immediately, journal says `missing required key(s)` | `sentinel_api.url` or `token` missing | complete the config, `systemctl kill -s TERM sentinel-agent` (the unit refuses `systemctl restart`; Restart=always starts the agent again within 10 s) |
| `Configuration file target missing` | `/etc/sentinel/agent_config.yaml` does not exist | create it (helper: `python3 /opt/sentinel-agent/sentinel_agent_init.py`) |
| The machine does not appear in Sentinel at all | wrong URL/token, firewall blocks outgoing HTTPS, `boot_delay_sec` wait during the first minute | `journalctl -u sentinel-agent`: look for `Failed to push`; check `curl https://sentinel.example.com/` from the machine |
| `401`/`403` when sending | invalid or revoked token | issue a new token; check whether `/var/lib/sentinel/agent_token` holds an old own token |
| The machine flaps online/offline | one cycle takes longer than the server limit (180 s) | Sentinel shows a slow-cycle finding naming the check; the `agent_check_sec:<check>` metrics show the time |
| A check reports nothing | not enabled in the config (default is off) | enable the switch, send SIGHUP; verify with `--dry-run` |
| A config change has no effect | the agent does not watch its config | `systemctl kill -s HUP --kill-who=main sentinel-agent` |
| A service configured as `CRITICAL` arrives as `WARNING` | severity policy — `CRITICAL` is only for signs of an attack | expected behaviour |
| A stopped service is not reported | state `inactive` counts as fine; `failed` and other states are reported | watch for `failed`; for a service that must always run, use `Restart=` in its unit |
| Updates are reported only after two days (Debian) | `update_grace_hours: 48` | lower the value |
| Report of a failed unit that always fails there | expected state of the machine | add it to `systemd_ignore_units` (including the default patterns) or use the suggested change from the finding detail |
| A new port reported after every service restart | the port changes (e.g. VNC displays) | `allowed_ports` with a range, e.g. `'5900-5999'` |
| The agent hangs but the service is "running" | one check is stuck | the packaged unit (from 2026.12.036) has `Type=notify` and `WatchdogSec=1200` — systemd restarts the agent after 20 minutes without a watchdog ping. A custom unit in `/etc/systemd/system` overrides the packaged one; remove it |
| `systemctl stop sentinel-agent` is refused | the packaged unit has `RefuseManualStop=yes` (a guard against mistakes) | to stop it on purpose: `mkdir -p /run/systemd/system/sentinel-agent.service.d && printf '[Unit]\nRefuseManualStop=no\n' > /run/systemd/system/sentinel-agent.service.d/stop.conf && systemctl daemon-reload && systemctl stop sentinel-agent` (the override disappears at reboot). Sentinel then reports the agent as stopped |

## Security model

- **Outgoing HTTPS only.** No open port, no incoming connection, no SSH from the server. The machine's firewall may block everything except outgoing HTTPS to Sentinel.
- **Runs as root**, because it needs `smartctl`, the kernel journal, `ss` with processes and read access to all home directories.
- **State readable by root only.** `state.json` (`0600`) holds active findings and integrity baselines — an ordinary user must not learn from it what monitoring knows. The packaged code and unit are readable by root only.
- **Baselines survive a restart.** Fingerprints of critical files, SSH keys, SUID files and kernel modules are saved, so an agent restart does not open a window in which a change could "get lost".
- **Secrets are redacted.** Collected evidence and AI session command lines pass through secret redaction (tokens, passwords) before leaving the machine.
