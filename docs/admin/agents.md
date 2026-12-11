# Deploying agents

The agent is a small service on every monitored machine. It is installed **only as a package** — no git, no self-update. A new version = a newer package (by hand or from Ansible).

## Procedure

```mermaid
sequenceDiagram
    participant Admin
    participant S as Sentinel
    participant A as Machine
    Admin->>S: 1. register (UI) → token
    Admin->>A: 2. install the sentinel-agent package
    Admin->>A: 3. /etc/sentinel/agent_config.yaml (URL + token)
    Admin->>A: 4. systemctl enable --now sentinel-agent
    A->>S: 5. first report
    S-->>Admin: agent online in the agents table
```

### 1. Get a token

**Option A — by hand per machine:** Infrastructure → Manage Agents → **Register agent**, enter the machine name. Sentinel shows the token (superadmin only). Copy it into the agent config right away.

**Option B — shared registration token** (for mass deployment):

```yaml
# /etc/sentinel/config.yaml on the server
auto_register_token: <random string>   # python3 -c "import secrets; print(secrets.token_hex(16))"
```

With this token the agent registers on its first report and receives **its own token**, which it stores. The shared token then stops working for that machine — nobody can use it to impersonate an already registered machine.

### 2. Install the package

```bash
sudo apt-get install sentinel-agent        # Debian / Ubuntu (repository: see Installation)
sudo dnf install sentinel-agent            # RHEL and derivatives
```

The agent runs on the system Python (the `.rpm` package from 3.6, the `.deb` from 3.9) and needs no internet access.

### 3. Configure the agent

```yaml
# /etc/sentinel/agent_config.yaml  (mode 0600, root)
sentinel_api:
  url: https://sentinel.example.com/
  token: <token from step 1>
  hostname: web-01               # name shown in Sentinel
  verify_tls: true
checks:
  services:
    - {name: sshd, severity: CRITICAL}
    - {name: nginx, severity: WARNING}
  storage: {enabled: true, paths: [/, /var], warn_percent: 85, crit_percent: 95}
```

All checks are described in [Remote agent](../components/agent.md).

### 4. Start and verify

```bash
sudo systemctl enable --now sentinel-agent
sudo python3 /opt/sentinel-agent/sentinel_agent.py --dry-run   # run checks once, send nothing
journalctl -u sentinel-agent -n 30
```

Within a minute the machine appears in the agents table as **online**.

## Changing the agent configuration

The agent reads its config only at start and on **SIGHUP**:

```bash
sudo systemctl kill -s HUP sentinel-agent      # reload config without a restart
sudo systemctl kill -s TERM sentinel-agent     # restart (needed after changing sentinel_api.url or token)
```

`systemctl restart sentinel-agent` is refused by the packaged unit (see below); after `kill -s TERM` systemd starts the agent again within 10 s.

!!! tip "Suggestions from Sentinel"
    For a recurring false finding (e.g. a unit that always fails on that machine), the finding detail offers a **suggested permanent agent config change** — a ready YAML snippet.

## Keeping the agent alive

| What happens | What the system does |
|---|---|
| the agent crashes | systemd starts it again within 10 s (`Restart=always`) |
| the agent hangs | systemd restarts it after 20 minutes without a watchdog ping (`Type=notify`, `WatchdogSec=1200s`); the agent removes `NOTIFY_SOCKET` from its environment at start, so the commands its checks run cannot ping the watchdog on its behalf |
| someone runs `systemctl stop` or `systemctl restart` | the unit refuses it (`RefuseManualStop=yes`) — a guard against mistakes, not protection against root. Package install/upgrade scripts lift it for the duration of their command with a temporary drop-in in `/run` |
| the agent ends anyway, or the machine disappears | after 3 minutes Sentinel creates the finding **Agent not reporting** and tells whether the agent said goodbye |

!!! warning "Custom unit in /etc/systemd/system"
    A unit or drop-in in `/etc/systemd/system/sentinel-agent.service*` overrides the packaged unit and disables these safeguards. Configuration management should deploy only `/etc/sentinel/agent_config.yaml`.

Stopping on purpose (machine maintenance):

```bash
sudo mkdir -p /run/systemd/system/sentinel-agent.service.d
printf '[Unit]\nRefuseManualStop=no\n' | sudo tee /run/systemd/system/sentinel-agent.service.d/stop.conf
sudo systemctl daemon-reload && sudo systemctl stop sentinel-agent
```

The override in `/run` disappears at reboot. To avoid a notification, put the machine into maintenance first.

## Updates

```bash
sudo apt-get install --only-upgrade sentinel-agent
sudo dnf upgrade sentinel-agent
```

The package restarts the service after an update. The agents table shows every agent's version; a version that differs from most of the fleet is highlighted.

## Automatic response

The agent can optionally react (ban an attacker via fail2ban, end a suspicious process). **The default is dry run** — nothing is done, only logged. More in [Automatic response](../components/auto-response.md).
