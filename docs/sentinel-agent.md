# Sentinel Agent

**Type:** Push-only monitoring daemon  
**Compatibility:** Debian · Ubuntu · RHEL 8/9/10 · Rocky Linux · AlmaLinux  
**Python:** system `python3`, 3.6 or newer (RHEL 8 ships 3.6)  
**Distribution:** `.deb` / `.rpm` package only — no git checkout, no virtualenv, no self-update

Sentinel Agent is a **lightweight stateful daemon** that runs as root on each monitored node. It silently runs 45 registered checks — hardware health, services, security events, network state, disk capacity — and pushes only **state changes** (delta) to the central Sentinel server over outbound HTTPS.

The key design principle is **zero inbound exposure**: the agent never opens a listening port, never accepts connections. An attacker who compromises the Sentinel server cannot pivot back to monitored nodes through the agent. Traffic flows in one direction only.

---

## Architecture

```
  ┌──────────────────────────────────────────────────┐
  │                  Monitored Node                  │
  │                                                  │
  │  Kernel Space & Subsystems                       │
  │  /sys/class/thermal · /proc/mdstat · /dev/kmsg   │
  │  netfilter · statvfs · smartctl · dmesg          │
  │            │                                     │
  │            ▼ Raw Metric Ingestion                │
  │  Sentinel Agent Daemon (root)                    │
  │  · 45 registered checks, sequential              │
  │  · Stateful delta filter (in-memory cache)       │
  │  · Retry buffer for offline states               │
  │  · Boot delay (90 s stabilisation)               │
  │            │                                     │
  └────────────│─────────────────────────────────────┘
               │ HTTPS POST — outbound only
               ▼
     Sentinel Core /api/v1/agent/ingest
```

---

## Core Checks

The table lists the most important checks; the agent README has the complete list.

| Routine | What it monitors | Trigger |
|---|---|---|
| `agent_services_monitor` | systemctl is-active (N-confirm guard) | service state change |
| `agent_mounts_monitor` | ismount() check per configured path | mount disappears |
| `agent_network_port_security` | `ss -tlpn` baseline + new port detection (TCP only — UDP was too noisy) | port added/removed |
| `agent_security_root_monitor` | `who` SSH sessions — IP parsed by regex, ignoreIP list | new root session |
| `agent_security_vulnerability_scan` | RHEL: `dnf check-update --security` decides **what** is pending, `dnf updateinfo` adds severity and advisory ID (each package once). Debian: `apt-get -s upgrade` lines from the security pocket | RHEL: Critical → CRITICAL, Important → WARNING, otherwise INFO. Debian: WARNING once a security update has waited longer than `update_grace_hours` (48 h) |
| `agent_security_reboot_required` | Debian: `/var/run/reboot-required`. RHEL: newest installed kernel differs from the running one | patches not active until reboot |
| `agent_backup_pbs` | Proxmox Backup Server: newest snapshot of every group in every datastore (limit per datastore — a sync copy is usually a day behind) | backups stop arriving |
| `hw_metrics` (no reports) | disk usage, SMART sectors and SSD wear, ECC errors, CPU temperature every 10 min as metrics | Sentinel evaluates the trend (disk full soon, growing bad sectors/ECC errors) |
| `agent_security_user_ssh_keys` | users under `/home` with `~/.ssh/authorized_keys` (only with `forbid_user_ssh_keys`) | list of users changes |
| `agent_security_firewall_fail2ban` | fail2ban-client status (>50 ban threshold) | ban count rises |
| `agent_temperature_monitor` | `/sys/class/thermal`, `/sys/class/hwmon` | threshold crossed |
| `agent_storage_capacity_monitor` | statvfs() disk % + inode usage | threshold crossed |
| `agent_raid_monitor` | `/proc/mdstat` (degraded/recovery) | array state changes |
| `agent_ssd_wearout_monitor` | `smartctl -A` wearout attribute ≤10% | wearout below limit |
| `agent_kernel_oom_monitor` | `dmesg` OOM counter | OOM event appears |
| `agent_process_zombie_monitor` | `ps -eo state` (Z count) | zombies appear |
| `agent_system_time_sync` | `timedatectl` NTP sync check | sync fails |
| `agent_network_dns_monitor` | `socket.gethostbyname()` test | DNS resolution fails |
| `agent_systemd_global_monitor` | `systemctl list-units --state=failed --plain` | failed unit found — `--plain` plus positional parsing, otherwise the bullet glyph was read as the unit name and issues showed `●, ●, ●` |
| `agent_kernel_io_monitor` | `ps -eo state` (D state ≥2) | I/O stall detected |
| `agent_netfilter_monitor` | `/proc/sys/net/netfilter` conntrack % | conntrack fills up |
| `agent_disk_health_monitor` | `smartctl -H` on physical disks (PASSED/FAILED) | disk health fails |
| `agent_kernel_taint_monitor` | `/proc/sys/kernel/tainted` (non-zero) | kernel tainted |
| `agent_ssl_cert_monitor` | `openssl x509 -enddate` (warn ≤14d, crit ≤3d) | cert expires soon |
| `agent_memory_monitor` | `/proc/meminfo` MemAvailable, swap independent | memory low |

---

## Stateful Delta Filter

The agent only transmits data when something **changes**. No spam, no duplicates.

```
[ Collect metrics ]
       │
       ▼
[ Compare with last_reported_states cache ]
       │
       ├── Same as before → discard, no network traffic
       │
       └── Changed → POST JSON to /api/v1/agent/ingest
                      update cache
```

**Active-issue re-affirmation:** one exception to the delta rule — all currently **active** issues are re-sent every cycle. Without this, a Sentinel server restart would "forget" agent issues and auto-resolve them even though the underlying problem persists.

`boot_delay_sec` (default 90 s) suppresses all alerts during node startup to avoid false positives from services that haven't started yet.

---

## Wire Protocol

```http
POST /api/v1/agent/ingest
Authorization: Bearer <api_key>
Content-Type: application/json

{
  "hostname": "hpc-node-04",
  "agent_version": "<git-sha>",
  "channel": "agents",
  "os_name": "Rocky Linux 9.8 (Blue Onyx)",
  "os_id": "rocky",
  "ip_addresses": ["10.0.0.4", "172.16.0.1"],
  "timestamp": "2026-06-02T18:42:00+02:00",
  "data": {
    "cpu": 94.2,
    "ram_used": 87.1,
    "message": "CPU critical: 94.2%",
    "severity": "CRITICAL"
  }
}
```

The server tracks the agent version via `agent_version` (git SHA), falling back to `version` and `agent_sha` for older agents. The detail modal compares it against the most common version among online agents and shows ✓ current or ⬆ newer.

`os_name` and `os_id` (from `/etc/os-release`) let the AI layer suggest distribution-appropriate commands and paths — without them autofix proposals mixed `apt` and `dnf` across a heterogeneous fleet.

---

## Installation

The agent is distributed **only as a package**. There is no git checkout, no virtualenv and no self-update: a new version arrives by installing a newer package — by hand or from configuration management (Ansible).

```bash
# Debian / Ubuntu — package registry (signed)
curl -s https://<registry>/api/packages/<owner>/debian/repository.key \
  | gpg --dearmor -o /etc/apt/keyrings/sentinel.gpg
echo "deb [signed-by=/etc/apt/keyrings/sentinel.gpg] https://<registry>/api/packages/<owner>/debian stable main" \
  > /etc/apt/sources.list.d/sentinel.list
apt-get update && apt-get install sentinel-agent

# RHEL / Rocky / Alma — the release file
dnf install ./sentinel-agent-<version>-1.noarch.rpm
```

What the package installs:

| Path | Content |
|---|---|
| `/opt/sentinel-agent/` | agent code, run by the system `python3` |
| `/usr/lib/systemd/system/sentinel-agent.service` | systemd unit — do **not** put your own unit into `/etc/systemd/system`, it overrides the packaged one |
| `/etc/sentinel/agent_config.yaml` | configuration (`0600`, root) |
| `/var/lib/sentinel/` | state: delta filter cache, buffered events, integrity baselines, the agent's own token |

Upgrading restarts the service from the package scriptlet. Without network access to the registry, copy the `.rpm`/`.deb` to the host and install the file.

`sentinel_agent_init.py` remains as an interactive helper that writes a first `agent_config.yaml`; configuration management should render the whole file instead.

### Manual run

```bash
# All checks once, print the events as JSON, send nothing
sudo python3 /opt/sentinel-agent/sentinel_agent.py --dry-run

# Active issues as the agent sees them
sudo python3 /opt/sentinel-agent/sentinel_agent.py --issues
```

---

## Configuration

```yaml
# /etc/sentinel/agent_config.yaml
agent_core:
  state_file: /var/lib/sentinel/state.json
  max_pending_events: 500        # events kept while Sentinel is unreachable

sentinel_api:
  url: https://sentinel.example.com/
  token: <your-agent-token>
  hostname: node-04              # name shown in Sentinel
  verify_tls: true

intervals:
  metrics_push_sec: 60
  heartbeat_sec: 30
  boot_delay_sec: 90             # no reports right after boot
  cycle_warn_sec: 150            # report when one round of checks takes longer (keep below the server heartbeat timeout)

checks:
  services:
    - {name: sshd, severity: CRITICAL}
    - {name: postfix, severity: WARNING}
  mounts:
    - {path: /home, severity: CRITICAL}
  mount_timeout_seconds: 30      # all mounts probed at once; the check takes at most this
  system:
    monitor_global_systemd: true
    systemd_severity:            # extends the built-in levels (critical: ssh, journald, network;
      low: ['bluemap-*.service']  # high: *.mount, cron, time, firewall, units under services;
      critical: ['munge.service'] # low: dnf-makecache, apt-daily, man-db...; rest medium)
  storage: {enabled: true, paths: [/, /home], warn_percent: 85, crit_percent: 95}
  temperature: {enabled: true, warning: 75.0, critical: 85.0}
  kernel: {monitor_taint: true, monitor_io_hangs: true}
  network:
    monitor_dns: true
    dns_test_domain: one.one.one.one   # use an internal name on isolated networks
  security:
    monitor_root_logins: true
    root_login_ignore_ips: []          # e.g. every address of your management hosts
    monitor_ports: true
    allowed_ports: ['5900-5999']       # single ports or ranges
    check_system_updates: true
    update_grace_hours: 48             # Debian: report pending security updates after this
    forbid_user_ssh_keys: false        # shared login hosts: keys in home dirs are a finding
    forbid_user_ssh_keys_allow: []     # service accounts allowed keys — still tracked for changes
    auth_failures: {enabled: false, threshold: 20, window_minutes: 60}
  user_load: {enabled: false, cpu_percent: 200, rss_mb: 16384, ignore_users: [root]}
  hw_metrics: {enabled: true, interval_sec: 600}   # numbers for wear trends in Sentinel
  backup:
    pbs: {enabled: false, max_age_hours: 30, datastores: {}}   # only on a PBS server
  ai: {monitor_sessions: false, allowed_users: []}

response:
  fail2ban_jails: [ssh-remote, ssh-local]   # jails the automatic response bans into; default: every fail2ban jail with "ssh" in its name
  playbooks:
    ai_processes: {enabled: false, mode: dry_run}
```

Notes:

- **Severity** in `services`/`mounts` is `CRITICAL` or `WARNING`; the short forms `CRIT`/`WARN` are accepted as well.
- An **empty section** (`agent_core:` with nothing under it) is treated as `{}` — it no longer stops the agent.
- The configuration is read at start and on **SIGHUP** (`systemctl kill -s HUP --kill-who=main sentinel-agent`). A changed `url` or `token` needs a restart.
- `git_auto_update` from older configurations is ignored; the agent logs it once.

---

## Security Model

```
  Monitored Node
  ────────────────────────────────────────
  Agent → HTTPS outbound only

  ✗ No open ports
  ✗ No inbound traffic
  ✗ No SSH back to Sentinel server

  ✓ API key is unidirectional
  ✓ Firewall can block everything
    except outbound HTTPS
```
