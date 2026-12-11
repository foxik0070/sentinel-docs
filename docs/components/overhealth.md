# Overhealth Collector

**Sentinel Overhealth** is a collector: it logs into your machines over SSH, runs a set of read-only commands and writes the results into log files that Sentinel's [detectors](plugins.md) then read. Nothing has to be installed on the monitored machines.

## What it is for

The [Sentinel agent](agent.md) is the preferred way to watch a machine. Overhealth is for machines where you do not want to (or cannot) install an agent, but you can log in over SSH:

- one program on the Sentinel server, nothing on the targets,
- one SSH connection per machine and run, all commands in it,
- the results land in `/var/log/sentinel/logs/` as ordinary log files,
- the detectors from the `sentinel-plugins` package turn them into findings.

If a machine has both an agent and Overhealth, the agent wins and duplicate findings from the collector are dropped (see [Detectors & Plugins](plugins.md)).

## How it works

```mermaid
flowchart LR
    T["timer<br/>(e.g. every 55 min)"] --> O["Overhealth<br/>on the Sentinel server"]
    H["/etc/hosts"] -->|list of machines| O
    O -->|ping + SSH| M["machines"]
    O -->|REST, optional| HA["Home Assistant"]
    O -->|atomic write| L["*.log in<br/>/var/log/sentinel/logs"]
    L --> D["detectors"] --> F["findings"] --> N["notifications"]
```

1. A systemd timer (or cron) starts Overhealth. It runs once and exits.
2. Overhealth reads the list of machines from **`/etc/hosts`** on the server where it runs.
3. For every machine, in parallel (20 at a time by default):
    1. one **ping** → `availability.log` says `STATUS: UP` or `HOST_DOWN`;
    2. one **SSH** connection as `root` with its own key; the whole command script is sent in on standard input (`bash -s`);
    3. the output is split into sections (`===SYSTEM===`, `===PORTS===`, …).
4. Optionally it downloads selected entity states from Home Assistant.
5. When all machines are done, each log type is written **atomically**: first into `/var/log/sentinel/logs/.collect_tmp/`, then moved over the old file. Sentinel never reads a half-written file.
6. Sentinel sees the replaced files, reads them from the beginning and hands them to the detectors.

### One run step by step

```mermaid
sequenceDiagram
    participant O as Overhealth
    participant M as machine
    participant S as Sentinel
    O->>M: ping (2 s)
    O->>M: ssh root@machine "bash -s" + script
    M-->>O: output with ===SECTION=== markers
    O->>O: sort sections by log type
    O->>S: replace *.log in log dir
    S->>S: detectors read the files
```

A machine that does not answer ping is still tried over SSH — some networks block ping.

## What it collects

| Log file | Command on the machine | Detector |
|---|---|---|
| `availability.log` | `ping -c 1 -W 2` (from the server) | `availability_detector` |
| `system.log` | `journalctl --since "60 minutes ago" -p 0..4` (emerg to warning) | `system_detector` |
| `services.log` | `systemctl list-units --state=failed` (only `.service`) | `services_detector` |
| `capacity.log` | `df -hl`, only filesystems **over 85 %** (tmpfs, loop, cdrom, udev, efivar skipped) | `capacity_detector` |
| `ports.log` | `ss -tuln` | `port_detector` |
| `temperature.log` | highest value from `/sys/class/thermal/thermal_zone*/temp` | `temperature_detector` |
| `security.log` | `fail2ban-client status` for every jail (if fail2ban is installed) | — |
| `secure.log` | failed SSH logins (`Invalid user`, `Failed password`) from the last 1000 lines of `/var/log/auth.log`, or from the journal of the last hour | `security_detector` |
| `audit.log` | `UPDATES:` number of pending upgrades (`apt-get -s upgrade`), `VULN:` high-risk vulnerabilities (`debsecan`, if installed), `REBOOT: REQUIRED` (if `/var/run/reboot-required` exists) | `audit_detector` |
| `storage.log` | `zpool status -x` (if ZFS is installed); `STATUS: HEALTHY` when all pools are healthy | `storage_detector` |
| `homeassistant.log` | Home Assistant REST API `/api/states`, only entities the `ha_detector` uses | `ha_detector` |

The `audit.log` checks use `apt-get` and `debsecan`, so they are only meaningful on Debian and Ubuntu machines.

### What the files look like

Every machine gets a block that starts with `SERVER: <name>`:

```text
SERVER: web-01
/dev/sda1        40G   36G  2.1G  95% /
SERVER: db-01
/dev/nvme0n1p2  200G  180G   20G  90% /var/lib/postgresql
```

```text
SERVER: web-01
STATUS: UP
SERVER: backup-01
[2026-12-06 10:00:02] HOST_DOWN: backup-01
```

!!! tip "State sections and event sections"
    Since version 2026.12.002 every reachable machine gets its `SERVER: <name>` header in the **state** sections — `capacity.log`, `storage.log`, `services.log`, `temperature.log`, `ports.log` and `audit.log` — even when it has nothing to report. A header with no further lines tells the detector the machine is fine, so an earlier finding (failed service, full disk) is closed on the next run, and these files are rewritten on every run.

    The **event** sections — `system.log`, `secure.log` and `security.log` — list only what happened. A section that is empty on **all** machines is not written at all and the old file stays as it was, so only their detectors should have `stale_hours: 0`.

## Installation

The package repository is set up once, as described in [Installation](../admin/installation.md). Install Overhealth **on the Sentinel server** — it writes into `/var/log/sentinel/logs`, the default `log_dir` of Sentinel.

### 1. Install the package

```bash
sudo apt-get install sentinel-overhealth     # Debian / Ubuntu
sudo dnf install sentinel-overhealth         # RHEL / Rocky / Alma
```

It needs only Python 3 (standard library), the OpenSSH client and `ping`. It installs:

| Path | What |
|---|---|
| `/opt/sentinel-overhealth/sentinel_orchestrator.py` | the collector |
| `/opt/sentinel-overhealth/conf/` | place for the SSH key (empty after installation) |
| `/usr/lib/systemd/system/sentinel-overhealth.service` | one-shot service (`Type=oneshot`, runs as root, `-c` = output without colours) |

The package does **not** install a timer — you create it in step 5.

### 2. Create the SSH key

The collector always uses `/opt/sentinel-overhealth/conf/id_ed25519`:

```bash
sudo ssh-keygen -t ed25519 -N "" -C sentinel-overhealth \
     -f /opt/sentinel-overhealth/conf/id_ed25519
```

### 3. Allow the key on every machine

The collector logs in as **`root`**. Copy the public key to each machine:

```bash
sudo ssh-copy-id -i /opt/sentinel-overhealth/conf/id_ed25519.pub root@web-01
```

!!! warning "This key opens root on all machines"
    Keep the private key readable only by root (`chmod 600`). On the machines you can limit where the key may be used from, e.g. in `/root/.ssh/authorized_keys`: `from="192.0.2.10" ssh-ed25519 AAAA… sentinel-overhealth`. Note that the collector does not check host keys (`StrictHostKeyChecking=no`).

### 4. List the machines in `/etc/hosts`

The collector has **no configuration file of its own**. It takes every name from `/etc/hosts` on the server, in the second column, except:

- lines starting with `#`, addresses `127.*` and `localhost`,
- names containing `nas`, `qnap`, `mikrotik` and a few other appliance names (the exact list is in `parse_hosts()` in the script).

```text
# /etc/hosts on the Sentinel server
192.0.2.21   web-01
192.0.2.22   db-01
192.0.2.30   backup-01
```

Each name is used both for ping and for `ssh root@<name>`.

### 5. Run it regularly

Create a timer for the packaged service:

```ini
# /etc/systemd/system/sentinel-overhealth.timer
[Unit]
Description=Run Sentinel Overhealth regularly

[Timer]
OnBootSec=2min
OnUnitActiveSec=55min
AccuracySec=10s

[Install]
WantedBy=timers.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now sentinel-overhealth.timer
```

!!! tip "Why 55 minutes"
    `system.log` takes journal errors from the **last 60 minutes**. Running every 55 minutes leaves a small overlap, so no error falls into a gap. If you run it much more often, the same journal errors are sent again and only confirm the existing findings.

### 6. Switch on the detectors

In `/etc/sentinel/config.yaml` (details in [Detectors & Plugins](plugins.md)):

```yaml
detectors:
  - {plugin: availability_detector, match_pattern: availability.log}
  - {plugin: audit_detector,        match_pattern: audit.log}
  - {plugin: port_detector,         match_pattern: ports.log}
  - {plugin: temperature_detector,  match_pattern: temperature.log}
  - {plugin: services_detector,     match_pattern: services.log}
  - {plugin: capacity_detector,     match_pattern: capacity.log}
  - {plugin: storage_detector,      match_pattern: storage.log}
  # event files: written only when something happens
  - {plugin: system_detector,       match_pattern: system.log,   stale_hours: 0}
  - {plugin: security_detector,     match_pattern: secure.log,   stale_hours: 0}
```

## Configuration

| What | Where | Value |
|---|---|---|
| list of machines | `/etc/hosts` on the server | every name except loopback and appliance names |
| SSH key | `/opt/sentinel-overhealth/conf/id_ed25519` | fixed path |
| SSH user | in the script | `root` |
| output directory | in the script | `/var/log/sentinel/logs` |
| parallel connections | `-w N` / `--workers N` | 20 |
| output without colours | `-c` / `--clean` | used by the service |
| SSH connect timeout | in the script | 4 s |
| time limit for one machine | in the script | 45 s |
| Home Assistant | `homeassistant.url` and `homeassistant.token` in `/etc/sentinel/config.yaml` | optional |

### Home Assistant (optional)

If `/etc/sentinel/config.yaml` contains a `homeassistant` block with `url` and `token`, the collector downloads the entity states and keeps only those `ha_detector` evaluates (updates, backups, low batteries, disk temperatures, voltage). Without the block this step is skipped silently.

```yaml
homeassistant:
  url: http://192.0.2.50:8123
  token: <long-lived-access-token>
```

Sentinel itself does not use this token and writes a warning about it into its log at start. Use a token of a Home Assistant user with as few rights as possible.

## Operation

### Run by hand

```bash
# through systemd, exactly as the timer does
sudo systemctl start sentinel-overhealth
journalctl -u sentinel-overhealth -n 50

# directly, with coloured output and more connections
sudo python3 /opt/sentinel-overhealth/sentinel_orchestrator.py --workers 40
```

### What the output means

| Line | Meaning |
|---|---|
| `[INFO] Identified 12 unique infrastructure targets.` | how many machines were taken from `/etc/hosts` |
| `[OK] Successfully multiplexed telemetry … for: web-01` | the machine answered over SSH |
| `[ERROR] Node db-01 failed: SSH Exec Failed or Stream Empty (Exit Code: 255)` | SSH did not work (key, network, name) |
| `[ERROR] Node db-01 failed: SSH Execution Timeout (>45s)` | the machine did not finish within 45 s |

### Check the results

```bash
ls -la /var/log/sentinel/logs/                        # times of the files
systemctl list-timers sentinel-overhealth.timer        # next run
```

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| `Identified 0 unique infrastructure targets` | `/etc/hosts` contains only loopback, or the names match the appliance filter | add the machines to `/etc/hosts` on the server |
| `Exit Code: 255` for a machine | the key is not in `root`'s `authorized_keys`, root login over SSH is not allowed, or the name does not resolve | try `sudo ssh -i /opt/sentinel-overhealth/conf/id_ed25519 root@<name> true` |
| `SSH Execution Timeout (>45s)` | slow machine (`apt-get`, `debsecan` take long) | check the machine; it is skipped in this run, the others are not affected |
| Machine is `DOWN` but SSH works | ping is blocked on the way | allow ICMP, or ignore `availability_detector` findings for that machine |
| Files in `/var/log/sentinel/logs` do not change | the timer is not enabled, or the run fails | `systemctl list-timers`, `journalctl -u sentinel-overhealth` |
| Only `system.log`, `secure.log` or `security.log` do not change | no event in that section on any machine — normal | set `stale_hours: 0` for those detectors |
| **SENTINEL · stale_input** in Sentinel | a detector's input has not changed for 24 h | is the timer running? For event-only files set `stale_hours: 0` |
| A finding stays after the problem was fixed | Overhealth older than 2026.12.002 (a healthy machine was left out of the file), the machine is unreachable, or the finding comes from an event section (`system.log`, `secure.log`) | update Overhealth; event findings expire by the lifecycle rules, or close it by hand |
| `audit.log` always says `UPDATES: 0` | the machine has no `apt-get` (e.g. RHEL) | use the [agent](agent.md) for update checks on such machines |
| `homeassistant.log` is missing | no `homeassistant.url`/`token` in `/etc/sentinel/config.yaml`, or Home Assistant did not answer within 5 s | check the block and the address; errors in this step are not printed |
| Overhealth runs, but Sentinel does not react | Sentinel's `log_dir` is not `/var/log/sentinel/logs`, or no detectors are configured | align `log_dir`; list the detectors in `config.yaml` |
| Permission denied when writing | run without root | use the packaged service (runs as root) or `sudo` |
