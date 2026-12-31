# Sentinel Agent

![agent](../assets/visuals/agent.webp)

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
    K["Checks<br/>(77, in order)"] --> P["Severity<br/>policy"]
    P --> F{"Delta filter<br/>text changed?"}
    F -->|yes| E["new event"]
    F -->|no| X["nothing new"]
    E --> R["+ re-affirm all<br/>active problems"]
    X --> R
    R -->|HTTPS POST| S["Sentinel<br/>/api/v1/agent/ingest"]
    R -.->|server unreachable| B["retry buffer<br/>(max 500 events)"]
    B -.->|next time| S
```

1. **Start.** The agent loads `/etc/sentinel/agent_config.yaml` and the saved state from `/var/lib/sentinel-agent/state.json`. It sends one short "started" report right away (so a restart during a package upgrade is back before the server marks the agent offline), then waits `boot_delay_sec` (default 90 s) so that services have time to come up after a machine boot and nothing is reported falsely.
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
  "agent_version": "2026.12.065",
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
| `/etc/sentinel/agent_config.yaml` | configuration (`root:sentinel-agent`, mode `0640`) |
| `/var/lib/sentinel-agent/` | state: `state.json` (delta filter, active problems, integrity baselines, retry buffer), `agent_token`, journal cursors |

!!! note "Python"
    The agent runs on the system `python3` and needs only `requests` and `PyYAML` from the distribution repositories. The `.rpm` package accepts Python 3.6 (RHEL 8); the `.deb` package requires Python 3.9+.

!!! tip "The agent's own token"
    When registering with a shared token, the agent receives **its own token** from the server and stores it in `/var/lib/sentinel-agent/agent_token` (mode `0600`). It takes precedence over the token in the config, so not even Ansible regenerating the config overwrites it.
    A machine that registers itself this way **waits for approval**: it gets its own token, but Sentinel accepts none of its reports until a superadmin approves it, see [A machine waiting for approval](../admin/agents.md#a-machine-waiting-for-approval). Several machines at once: tick them and use *Approve selected*; only those that wait are approved, after a confirmation that lists their names. Deleting the machine instead removes the record; machines registered by hand and those that existed before are approved from the start.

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
| `sentinel_api.url` | — (required) | Sentinel address. Plain `http://` to another machine is **refused** (the agent exits with code 78 and systemd does not restart it in a loop); `http://127.0.0.1` is fine |
| `sentinel_api.allow_insecure_http` | `false` | `true` (a real boolean) allows plain HTTP to another machine anyway; the agent then warns on every start |
| `sentinel_api.token` | — (required) | agent token |
| `sentinel_api.hostname` | machine hostname | name the machine reports under |
| `sentinel_api.verify_tls` | `true` | verify the server certificate |
| `sentinel_api.ca_bundle` | — | path to a custom CA (takes precedence over `verify_tls`) |
| `sentinel_api.sign_requests` | `auto` | `auto`: every report is signed (HMAC of the bytes sent, timestamp, one-time nonce; a machine whose clock is more than 5 minutes off learns Sentinel's time from the refusal, signs with the corrected time and reports the finding "Machine clock") and also carries the bearer token; `only`: signed, and the token is not sent at all (use when the server is on 2026.12.119 or later); `off`: as before |
| `sentinel_api.server_cert_sha256` | — | SHA-256 fingerprint of the server certificate (`openssl x509 -in cert.pem -noout -fingerprint -sha256`); the agent connects only to a server that presents it. A value that is not a fingerprint stops the start |
| `sentinel_api.routes` | — | ordered list of ways to Sentinel, used instead of `url` (agent 2026.12.124 or newer), see [Routes to the server](#routes-to-the-server) |
| `response.approval.*` | `mode: auto` | `require` makes reactions wait for an administrator in Sentinel (see [Automatic response](auto-response.md)) |
| `checks.memory.swap_low_memory_percent`, `swap_active_pages_per_sec` | `20`, `100` | a high swap usage is a finding only when less than this share of memory is available, or pages move to/from the swap faster than this right now; idle pages of a quiet daemon no longer raise it |
| `checks.storage.include_image_filesystems` | `false` | read-only system images (composefs, squashfs, erofs) are not reported as full or read-only; `true` brings them back |
| `checks.agent_protect.*` | all `true` | `integrity`, `config`, `unit`, `restart`: the agent's checks of itself (see Security model); `package_restart_note` (default `false`): also report a restart by a package manager (INFO); `allowed_dropins`: systemd drop-in paths that are expected; `allowed_unit_paths`: unit file paths accepted although they are not the packaged one (a machine that cannot install the package) |
| `sentinel_api.source_ip` | — | outgoing address when the machine has several interfaces (so it does not report twice) |
| `sentinel_api.gzip` | `false` | compress the request body |
| `agent_core.state_file` | `/var/lib/sentinel/state.json` | saved state; `agent_token` lives next to it. With the default the files are in `/var/lib/sentinel-agent/` when that directory exists (the package creates it) |
| `agent_core.max_pending_events` | `500` | how many events to keep while the server is unreachable |
| `agent_core.max_self_rss_mb` | `0` (off) | above this memory use the agent exits and systemd starts it again cleanly |
| `intervals.metrics_push_sec` | `60` | pause between cycles |
| `intervals.boot_delay_sec` | `90` | wait after start before the first cycle of checks (the "started" report goes out immediately) |
| `intervals.cycle_warn_sec` | `150` | report a slow cycle (0 = off); keep it below the server limit of 180 s |
| `intervals.load_shed_ratio` | `0.8` | heavy checks (package verification, SUID/SGID scan) wait while the 1-minute load per core is above this (0 = off); in a container the load is compared with the processors of the host (agent 2026.12.125); they always run at the lowest CPU and IO priority |
| `intervals.load_shed_max_defer` | `1440` | cycles a heavy check may wait on a busy host before it runs anyway (about a day at 60 s) |
| `checks.posture.enabled`, `interval_hours` | `true`, `6` | read and send the security posture (system and its end of support, firewall, fail2ban, effective SSH settings, accounts without a password) for the [Security Center](../admin/security-center.md); read-only |
| `checks.inventory.enabled`, `interval_hours` | `false`, `6` | list the installed packages for the vulnerability window of Sentinel (see [Vulnerabilities](../admin/vulnerabilities.md)); the agent only lists, the matching happens in Sentinel |

### Routes to the server

A machine in a separated network can reach Sentinel through [Sentinel Proxy](proxy.md). When it may use more ways, list them in order (agent 2026.12.124 or newer):

```yaml
sentinel_api:
  token: <agent-token>
  sign_requests: only
  routes:
    - url: https://proxy.example.org:8443
      ca_bundle: /etc/sentinel/proxy-ca.pem
    - url: https://sentinel.example.org
```

- **Only what is listed is used.** With `routes` the agent does not use `url`. Where machines must not see Sentinel, do not list it.
- **The next route is tried** when one cannot be connected to, has a wrong certificate, does not answer in time or answers 502, 503 or 504. Any other answer is final.
- **The agent returns by itself:** every 10 minutes it tries the first route again. After an hour without it the agent reports `agent_server_route`.
- `ca_bundle` and `server_cert_sha256` belong to a route; next to `routes` they are refused.
- **Use `sign_requests: only`.** Otherwise every proxy on the way can read the token of the machine.
- `--doctor` checks every route. A change applies after a restart of the agent, not after SIGHUP.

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
| `kernel.monitor_oom` | a process killed by the OOM killer | see below the table |
| `kernel.monitor_zombies` | zombie processes; reported when the limit is reached in several cycles in a row (agent 2026.12.118), with up to three parent processes | `max_zombies: 5`, `zombie_cycles: 3` |
| `kernel.monitor_io_hangs` | processes stuck in state D | — |
| `kernel.monitor_taint` | "tainted" kernel | `taint_ignore_bits: [12, 13, 16]` (permanent bits from out-of-tree drivers) |
| `system.monitor_time_sync` | time synchronisation | — |
| `system.monitor_global_systemd` | failed systemd units | `systemd_ignore_units`, `systemd_severity` (see below) |
| `containers.enabled` | Docker or Podman containers with excessive privileges: privileged, container socket mounted, host network or PID, `SYS_ADMIN`; named with the reason | `allow` (container names that are meant to be so), `runtime` (default `docker`, `podman`) |
| `system.monitor_service_restarts` | services that systemd keeps restarting (`NRestarts`), listed by name | `service_restarts_warn` (default 5), `service_restarts_ignore` (name patterns) |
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
| `security.monitor_ports` | new listening TCP port | `allowed_ports` (numbers and ranges `"5900-5999"`), `baseline_settle_seconds: 900`. The baseline is kept across restarts (agent 2026.12.127); switch the check off and on again for a new one |
| `security.monitor_root_logins` | root logins | `root_login_ignore_ips` |
| `security.check_system_updates` | pending security updates, reboot needed | `update_grace_hours: 48` (Debian: reported only after this time) |
| `security.scan_cves` | running kernel against known local CVEs | — |
| `security.fail2ban_stats` | number of addresses banned by fail2ban | `fail2ban_threshold: 50` |
| `security.auth_failures.enabled` | repeated failed logins — counted per connection: keys refused before a successful login (an SSH agent offering several keys) are not failures; the report names the source, the account and the owner of the most tried key from `authorized_keys` (or "unknown key") | `threshold: 20`, `window_minutes: 60`, `unit` (default: `sshd`, then `ssh`, as on Debian), `log_path` (default: `/var/log/auth.log` or `/var/log/secure` when there is no journal; a log file is only reported from, never banned from, see [Automatic response](auto-response.md#playbook-banning-brute-force-sources)), `ignore_ips` (explicit exceptions only — management hosts are reported too) |
| `security.monitor_suspicious` | changes to critical files, SSH keys and cron, reverse shell, mining, rootkit (`/etc/ld.so.preload`), UID 0, SUID in `/tmp` | `suspicious_ignore`, `sudo_fail_threshold: 3`, `promisc_allowed`, `suid_scan_exclude` |
| `security.forbid_user_ssh_keys` | users with `~/.ssh/authorized_keys` (only with `monitor_suspicious`) | `forbid_user_ssh_keys_allow` — accounts allowed to have keys |
| `security.monitor_web_roots` | web shells (off): new or changed scripts (`.php`, `.jsp`, `.asp(x)` …) in the web directories, and scripts with the traits of a shell (`eval($_POST[..])`, `system($_GET[..])`, `eval(base64_decode(..))`) as CRITICAL for as long as they exist | `web_roots` — directories (default `/var/www`, walked recursively, symlinks not followed); `web_root_max_files` (5000). The first run is the baseline; the content check is a list of known traits, not a malware scanner |
| `security.monitor_raw_sockets` | processes holding raw sockets | — |
| `security.monitor_outbound` | outgoing connections to suspicious ports | `suspicious_remote_ports` |
| `security.monitor_priv_groups` | new member of a privileged group | — |
| `security.pkg_integrity` | package checksums | once a week |
| `security.check_needrestart` | services running old libraries | — |
| `security.check_unattended_upgrades` | failing automatic updates | — |
| `security.ssl_certs` (list of paths) | certificate nearing expiry; a listed file that cannot be read | — |
| `user_load.enabled` | a user loading the machine | `cpu_percent: 200`, `rss_mb: 16384`, `ignore_users` |
| `network_suid.enabled` | SUID/SGID files on network file systems mounted without `nosuid` (off), scanned in slices, reported only | `paths`, `exclude`, `interval_minutes: 60` |
| `cluster_host.enabled` | data of HPC login and management nodes for the report (load, top users, IPMI sensors); never a finding | `interval_sec: 300`, `ipmi`, `easybuild_test_script` |
| `ai.monitor_sessions` | who runs AI tools and local models | `allowed_users`, `allowed_tools`, `ignore_tools` |
| `backup.repos.enabled` | restic, borg and rsnapshot repositories on this machine: age of the last run, read from the files each tool touches (no password needed) | `repos: [{name, kind: restic\|borg\|rsnapshot, path, max_age_hours}]`, `max_age_hours: 30` |
| `backup.pbs.enabled` | Proxmox Backup Server: age of the latest backups | `max_age_hours: 30`, `datastores: {name: hours}`, `ignore_groups` |
| `hw_metrics.enabled` | **reports nothing**, only sends disk, SMART, ECC and temperature metrics for trends | **on**; `interval_sec: 600` |

**OOM in containers** (agent 2026.12.110 or newer). A container has no kernel log of its own, so the agent reads the `oom_kill` counter of its cgroup (`/sys/fs/cgroup/memory.events`, cgroup v2), without root. When the kernel log can be read neither through `journalctl` nor through `dmesg`, after three failures in a row one `INFO` says that OOM kills are not monitored on the host, and `dmesg` is then tried once an hour; watch the virtualization host in that case.

**Repositories that did not load** (RHEL and derivatives, agent 2026.12.111 or newer, with `check_system_updates`). A repository dnf could not load is reported as a finding of its own, `agent_package_repository` (`INFO`, up to ten names); until then its updates are not visible. "signature not verified" means a GPG problem, typically with a `repo_gpgcheck=1` repository. The agent imports no key itself: it uses only those root has accepted for the repository (`sudo dnf makecache` and confirm) and that it may read. Where dnf allows it, the agent runs it without filelists, which saves CPU and on some machines memory; an agent running as root runs dnf unchanged.

Since agent 2026.12.112 the RHEL update check runs in a root helper (`sentinel-agent-updates@`): it sees the same repositories and accepted keys as the administrator and only reads. Where the helper is not available, the agent checks under its own account as before.

!!! tip "Hysteresis"
    `storage`, `memory` and `temperature` do not jump back and forth around a threshold. Going up requires `confirm_count` consecutive measurements (default 2), going down requires dropping below the threshold minus `hysteresis` (default 5). Both keys go into the respective section.

!!! warning "`systemd_ignore_units` replaces the default list"
    The default list ignores `session-*.scope`, `user@*.service` and `user-*.slice` (user sessions that routinely fail with a different number each time). If you set your own list, add these patterns to it. `systemd_severity`, on the other hand, **extends** the default levels (and takes precedence).

**Intrusion checks.** Three switches under `checks.security` look for what an intruder leaves behind. All are off until you set them:

```yaml
checks:
  security:
    monitor_suspicious: true
    monitor_outbound: true
    monitor_priv_groups: true
    suspicious_remote_ports: [8333]    # added to the built-in list
    promisc_allowed: [br0]             # interfaces that listen to all traffic on purpose
```

| Switch | What it reports | Good to know |
|---|---|---|
| `monitor_suspicious` | the footprints in the table above, new SUID files and kernel modules, repeated failed `sudo`/`su`, an interface in promiscuous mode | for files, SUID files and modules the first run is the baseline: what is already there is taken as fine |
| `monitor_outbound` | an established connection whose far end has a port typical of reverse shells and mining pools (such as 1337, 3333, 4444, 5555, 6667, 9999), with the program when it is known | `WARNING`. It looks at the port only, so a legitimate service on such a port is reported too, and so is a client that happens to connect to you **from** such a port. Built-in ports cannot be removed. Since agent 2026.12.120 it works with the current `ss` again |
| `monitor_priv_groups` | a new member of `sudo`, `wheel`, `docker`, `adm`, `lxd` or `root` | `WARNING`. It reads `/etc/group`: members from a directory (LDAP) and an account's primary group are not seen |

- **`promisc_allowed`** takes exact interface names, no patterns, and belongs to `monitor_suspicious`. Ports of a bridge (containers, virtual machines) are skipped by themselves. List an interface only when you know what listens on it, typically the bridge of a network sensor.
- **What happened stays visible for a day** (agent 2026.12.120). A new SUID file, kernel module, group member or a burst of failed `sudo` does not disappear with the next cycle, and later events of the same kind are added to it.
- **Indentation matters.** A security switch written in another section does nothing. Since agent 2026.12.120 it is reported (`agent_self_config`, `misplaced`).
- `suid_scan_exclude` leaves mount points out of the search for SUID files, for example `[/var/lib/docker]`.

**What `suspicious_ignore` skips** (agent 2026.12.119). It is a list under `checks.security`:

* An **absolute path without spaces** names a program, or a directory with everything under it. It is compared with the executable of the process, or with the script an interpreter runs, never with other arguments.
* **Any other entry** (a name, a fragment, a command with arguments) matches any part of the command line. A local user writes their own command line, so anyone who knows or guesses the entry can hide a process. The agent reports such entries as a `low` `INFO` finding (`agent_self_config`, `suspicious_ignore`); replace them with paths.

A path entry still trusts whoever can write to that path: avoid `/tmp`, `/var/tmp`, `/dev/shm` and home directories, and give the resolved path, not a symlink. Details are in `SECURITY.md` of the agent.

### Switching a check off

There is no single switch by check name: every check reads its own key under `checks:` (the table above). A check whose key is not set is **off**, with these exceptions that run without any configuration: `hardware.monitor_readonly_remount`, `hw_metrics`, `posture`, and the decoy file (`decoy.enabled`), and the self-protection checks `agent_protect.integrity`, `settings`, `config`, `config_copies`, `package_rights`, `unit`, `restart`, `event_loss`, `tamper`, `log_integrity`, `audit_writing` and `token_reads`. Set such a key to `false` to turn it off. The clock offset, the protected-administrator check, approved reactions and the check of the reaction record (`agent_audit_log`) have no switch.

### Severity

The agent aligns severity centrally, so neither individual checks nor the config can bypass it:

| Result | When |
|---|---|
| `CRITICAL` | signs of an attack only: reverse shell, mining, execution from `/tmp` or a deleted file, rootkit via `/etc/ld.so.preload`, an account with UID 0 other than root, a SUID file in a temporary directory, a web shell, a decoy file that was read, tampering with the agent or with system logs, a source banned for brute force |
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
# What is wrong with this installation: configuration, permissions of the file with the token, state
# directory, connection to Sentinel (certificate, firewall), the clock. Works with a broken configuration;
# the token is never printed and nothing is sent with it. Exit code 1 when something fails.
sudo python3 /opt/sentinel-agent/sentinel_agent.py --doctor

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

**Checking an installation** (agent 2026.12.127). `--check-config` warns about unknown, mistyped and wrongly typed settings (the same warnings are in the journal at start). `--doctor` run as root tests with the rights of the service and shows the version, the service, the root helpers and missing programs. `--check <name>` runs one check. A commented example is `/opt/sentinel-agent/agent_config.example.yaml`. A configuration that is not valid YAML, has no token or a wrong section ends with code 78 and the service is not restarted.

A watched service with `expect: active` is also reported when it is only stopped; a failing or restarting one brings its last journal lines with secrets masked (`checks.service_journal_lines`, default 5, 0 = none).

**On the command line** (agent 2026.12.128). `--issues` lists the worst findings first and since when they last, `--json` prints them for scripts; without the right to read the state it says to use `sudo`. `--list-checks` shows what is switched on, what misses its program and what is paused, `--version` the version. `--test` now sends a warning, not a critical finding, works without a terminal, has `--no-wait` and says when nothing was delivered.

The CPU temperature is read from a sensor of the processor; `checks.temperature.sensor` names another one. Where another sensor was read before, the value can differ after the upgrade.

### Changing the configuration without a restart

The agent reads its config **at start and on SIGHUP** — it does not watch for changes itself.

```bash
sudo systemctl reload sentinel-agent   # package 2026.12.128; older: systemctl kill -s HUP --kill-who=main sentinel-agent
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

### Protection against tampering

What the agent notices about itself and about the logs that would record an intruder (all read-only; each can be switched off under
`checks.agent_protect`):

| Finding (`plugin`) | Meaning | Stays critical | Switch / settings |
|---|---|---|---|
| `agent_self_integrity` | files of the agent package differ from the package (`rpm -V` / `dpkg --verify`) | yes | `integrity` |
| `agent_self_config` | configuration changed (key names only; reported for one hour, then it closes) or readable by others | no | `config` |
| `agent_self_unit` | the unit lost `RefuseManualStop`, the watchdog, or has an unexpected drop-in | no | `unit`, `allowed_dropins`, `allowed_unit_paths` |
| `agent_self_restart` | the previous run did not end cleanly (WARNING), or the agent was stopped and started again by hand (WARNING, with who was logged in) or restarted by a package update (INFO, old and new version); a system shutdown is silent | no | `restart` |
| `agent_self_tamper` / `tracer` | another process is attached to the agent with `ptrace` | yes | `tamper` |
| `agent_self_tamper` / `injected` | executable code from `/tmp`, `/dev/shm`, a home directory, a memfd or a deleted non-system file is mapped into the agent | yes | `tamper`, `allowed_mapped_paths` |
| `agent_self_tamper` / `preload` | the agent runs with `LD_PRELOAD` | yes | `tamper` |
| `agent_self_tamper` / `token_reads` | another program read the configuration that holds the token (needs an audit rule, below) | no | `token_reads`, `token_readers` |
| `agent_log_integrity` / `files` | `wtmp`, `btmp`, `lastlog`, the auth/secure/audit/messages logs truncated or deleted in place (rotation by logrotate is recognised) | yes | `log_integrity`, `log_files` |
| `agent_log_integrity` / `services` | `journald`, `rsyslog`, `syslog-ng` or `auditd` was running and is stopped or disabled | no | `log_integrity`, `log_services` |
| `agent_audit_writing` / `audit_log` | audit log not written: `auditd` is enabled and running, but its log has not been written for more than 7 days or does not exist (WARNING) | no | `audit_writing` |
| `agent_audit_log` | the local record of reactions (`reactions.log`) was altered | yes | — |
| `agent_check_breaker` | checks paused after repeatedly failing or running too slow | no | `agent_core.check_breaker` |
| `agent_event_loss` | events dropped from the offline buffer during an outage | no | `event_loss` |
| `agent_server_route` | the agent has not reached Sentinel by the first of its [routes](#routes-to-the-server) for more than an hour (low) | no | — (only with `routes`) |
| `agent_transport_security` | the connection to Sentinel is not protected: `verify_tls: false` or `allow_insecure_http` (INFO) | no | `settings` |
| `agent_state_file` | the state file could not be read: the agent started with new baselines | no | `settings` |

**Audit log not written** (agent 2026.12.104 or newer): only the modification time of the log file named in `auditd.conf` is taken, once an hour, and two looks must agree before it is reported; check the free disk space and `journalctl -u auditd`. Nothing is reported in containers or with `write_logs = no`, `log_format = NOLOG` or `local_events = no`. Switch off with `checks.agent_protect.audit_writing: false`.

**Reading of the token** can only be seen by the kernel's audit subsystem. Add the watch once; without it the check stays silent:

```
auditctl -w /etc/sentinel/agent_config.yaml -p r -k sentinel_agent_cfg
# permanent: the same line (without "auditctl") in /etc/audit/rules.d/sentinel-agent.rules
```

Reads by the agent itself, by its child processes and by programs listed in `token_readers` are normal.

**Critical system files.** Besides `passwd`, `shadow` and `sudoers` the agent now watches `group`, `gshadow`, `sudoers.d/*`, `sshd_config` and
`sshd_config.d/*.conf`, `pam.d/*`, `security/*.conf`, `login.defs`, `nsswitch.conf`, `profile`, `profile.d/*.sh`, `environment`, `ld.so.preload`,
`ld.so.conf*`, local systemd units, the `journald`, `rsyslog` and `auditd` configuration. A change made by the package manager is not
reported; one made by Ansible is (the finding says that the file carries its comment), and so is a **new file** in one of these directories. `checks.security.critical_files_extended: false` returns to the three original files,
`extra_critical_files` adds absolute paths, `critical_files_ignore` excludes paths (glob patterns, absolute) that something else keeps creating and removing, such as a package group installed and removed by a job every hour; the rest of the directory stays watched. When an agent upgrade adds a pattern, the files it matches are taken as the baseline once, silently.

**Record of reactions.** Every reaction in `execute` mode is appended to `reactions.log` in the state directory (0600): trigger, steps, result, approval id and the
hash of the previous line. A changed, removed or inserted line breaks the chain and is reported. A chain cannot vouch for the *newest* line, so the hourly report
carries the number of entries and the head hash: the server keeps a fingerprint outside the machine. (`chattr +a` is not used: it needs a capability the unit
deliberately does not have.)

**Addresses a ban never touches.** Besides local addresses, the machine's own addresses and `protected_networks`, the agent never bans the default

With the ban in `execute` mode the agent checks hourly the addresses people are logged in from (`who`) and reports `Administrator protected from bans` when one of them is not protected, so that a mistyped password does not lock the administrator out.
gateway, the DNS servers from `resolv.conf` and the address of the Sentinel server.

**Circuit breaker.** Every check runs on its own: one that raises an exception or exceeds `slow_sec` (default 120 s) `failures` times in a row (3) is paused for
`pause_min` (60) minutes, the rest carries on and the pause is reported once. Before, an exception in one check ended the whole cycle, including the heartbeat.

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| The service exits immediately, journal says `missing required key(s)` | `sentinel_api.url` or `token` missing | complete the config, `systemctl kill -s TERM sentinel-agent` (the unit refuses `systemctl restart`; Restart=always starts the agent again within 10 s) |
| `Configuration file target missing` | `/etc/sentinel/agent_config.yaml` does not exist | create it, see [Minimal configuration](#minimal-configuration) |
| The machine does not appear in Sentinel at all | wrong URL/token, firewall blocks outgoing HTTPS, `boot_delay_sec` wait during the first minute | `journalctl -u sentinel-agent`: look for `Failed to push`; check `curl https://sentinel.example.com/` from the machine |
| `401`/`403` when sending | invalid or revoked token; a reinstalled machine with an approved record and the shared token | see [Reinstalling a machine](../admin/agents.md#reinstalling-a-machine); check whether `/var/lib/sentinel-agent/agent_token` holds an old own token |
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
- **The main process is not root.** It runs as `sentinel-agent` without any capability. What needs root (protected files, SUID scan, SMART, process list, reactions) is done by two small socket-activated helpers with a fixed list of operations; see [Securing the installation](../admin/hardening.md). If the helper gives no answer, the check keeps its baseline, concludes nothing and after three failures reports that it is not running.
- **State readable by root only.** `state.json` (`0600`) holds active findings and integrity baselines — an ordinary user must not learn from it what monitoring knows. The packaged code and unit are not readable by ordinary users.
- **Baselines survive a restart.** Fingerprints of critical files, SSH keys, SUID files and kernel modules are saved, so an agent restart does not open a window in which a change could "get lost".
- **It watches itself.** Once an hour it verifies the files of its own package (`rpm -V` / `dpkg --verify`; a change is CRITICAL), fingerprints its configuration (a change is reported with the NAMES of the keys, never the values; permissions wider than 0640 are reported), checks that its systemd unit still has `RefuseManualStop`, the watchdog and no unexpected drop-in, and at every start says whether the previous run ended uncleanly (crash, SIGKILL, power loss).
- **Narrow sandbox.** The unit runs Python without the `PYTHON*` environment variables (`-E`; not `-I` or `-s`, which on RHEL also drop `/usr/local` packages), has an empty capability set, allows only UNIX, IPv4, IPv6 and netlink sockets, forbids new namespaces and core dumps, and limits memory (1 GB), CPU (one core) and tasks.
- **Secrets are redacted.** Collected evidence and AI session command lines pass through secret redaction (tokens, passwords) before leaving the machine.

## Decoy file

What a decoy is good for and how to test it: [Traps](../admin/traps.md#decoy-file).

The agent writes `/root/.recovery-api.conf` (root only) with a made up recovery URL and token and reports a read of it as a critical finding. Nothing listens or runs. On by default; `checks.decoy.enabled: false` removes the file. Exclude it in backups and antivirus scans of `/root`. Set `checks.decoy.url` to `http://<alert>:8080/recover` to have Sentinel Alert report the use of the token.

**Programs that may read the decoy** (agent 2026.12.103 or newer). `checks.decoy.ignore_exe` lists programs, typically a backup daemon, by the exact absolute path as the audit record's `exe=` gives it (resolved, not a symbolic link). Empty by default.

```yaml
checks:
  decoy:
    ignore_exe:
      - /usr/sbin/bareos-fd
```

A read is then not reported (one line in the journal) only when all of this holds; otherwise it is reported as before:

- every read since the last check has an audit record with uid 0 and a listed `exe` (needs auditd and `audit` left on); one exception for Debian's `dailyaidecheck`: a listed `/usr/bin/aide` (that exact path) also counts under the system account `_aide` (agent 2026.12.108),
- the program file and its directories belong to root and only root can write to them,
- the reading process is still running that very file of the host, under the host's root directory and user namespace — a process that has already ended (e.g. a `tar` started by a backup job) does not qualify,
- the read is noticed within 9 minutes.

It does not apply to decoys of containers.

**Locked audit rules** (agent 2026.12.108 or newer). With `auditctl -e 2` the watch cannot be added and a read is reported without saying who it was. One warning (`agent_decoy_watch`) says so in advance, and OK once the watch is there or no longer wanted. Add `-w /root/.recovery-api.conf -p r -k <key from the warning>` to `/etc/audit/rules.d/` before the lock and reboot, or set `checks.decoy.audit: false`.

**Containers on a Proxmox host.** When the host has audit rules with the keys `decoy_ct<vmid>` for the containers' decoys (set up outside the agent), the host's agent reports who read them (`agent_decoy_read`, target `containers`). `checks.decoy.containers: false` turns this off.

**Management nodes with Overwatch** (agent 2026.12.092 and Overwatch 2026.12.015 or newer): Overwatch runs without root, so the agent package places and checks the file for it through a separate socket that can do nothing else; the agent service may stay disabled. Where the agent runs, the file and its reports are the agent's. Settings come from `checks.decoy` in `/etc/sentinel-overwatch/config.yaml`; that file must be owned by root and not writable by group or others, otherwise nothing is done (the reason is in the journal). `--once` and `--dry-run` of Overwatch do not check the decoy, so a test run cannot use up an alarm.
