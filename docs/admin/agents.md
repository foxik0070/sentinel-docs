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

**Option A — by hand per machine:** Machines → Manage Agents → tab Agents → **Register**, enter the machine name. Sentinel shows the token (superadmin only). Copy it into the agent config right away.

**Option B — shared registration token** (for mass deployment):

```yaml
# /etc/sentinel/config.yaml on the server
auto_register_token: <random string>   # python3 -c "import secrets; print(secrets.token_hex(16))"
```

With this token a **new** machine registers on its first report, receives **its own token**, which it stores, and [waits until a superadmin approves it](#a-machine-waiting-for-approval). Since Sentinel 2026.12.171 the shared token works only for a new machine, or for a record that still waits for approval and has not used its own token. An approved record — including one registered by hand — gets `401`, so nobody who knows the shared token can take it over.

### 2. Install the package

```bash
sudo apt-get install sentinel-agent        # Debian / Ubuntu (repository: see Installation)
sudo dnf install sentinel-agent            # RHEL and derivatives
```

The agent runs on the system Python (the `.rpm` package from 3.6, the `.deb` from 3.9) and needs no internet access.

### 3. Configure the agent

```yaml
# /etc/sentinel/agent_config.yaml  (root:sentinel-agent, mode 0640)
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

### Machines in a separated network

Machines that must not reach Sentinel directly can report through [Sentinel Proxy](../components/proxy.md). Register each of them by hand with a token of its own (option A).

### A machine waiting for approval

A machine that registers itself with the shared token waits for a person. Its data are not accepted yet and it influences nothing: not the findings, not the scan of the network, not the summary of a cluster. Until then it is **neither online nor offline** and has a count of its own.

You learn about it by its name:

- a finding *A new machine is waiting for approval* with severity high. Up to 3 machines in 10 minutes are announced each by its name; the further ones come together in one message with at most 10 names,
- a strip **Waiting for approval** in *What to deal with now* on the overview and at the top of the **Agents** window,
- the daily and the weekly report.

A **superadmin** presses **Approve** next to the machine and confirms it. The button **Go to the approval** in the detail of the finding opens the same list. Others see only who waits. Approve only machines you know, delete the others.

## Changing the agent configuration

The agent reads its config only at start and on **SIGHUP**:

```bash
sudo systemctl reload sentinel-agent           # reload config without a restart (agent 2026.12.128; older: systemctl kill -s HUP --kill-who=main sentinel-agent)
sudo systemctl kill -s TERM sentinel-agent     # restart (needed after changing sentinel_api.url or token)
```

`systemctl restart sentinel-agent` is refused by the packaged unit (see below); after `kill -s TERM` systemd starts the agent again within 10 s.

!!! tip "Suggestions from Sentinel"
    For a recurring false finding (e.g. a unit that always fails on that machine), the finding detail offers a **suggested permanent agent config change** — a ready YAML snippet.

## Reinstalling a machine

A reinstalled machine loses its stored token, and the shared token no longer works for an approved record. Choose one way:

- **Enrol again with the shared token.** Delete the machine in the agents list (superadmin), keep the shared token in `sentinel_api.token`, start the agent and approve the machine again.
- **Keep the record.** Open the agent detail, use **Regenerate token** and put the new token into `sentinel_api.token`. The old token stops working.

In both cases a stored `agent_token` file takes precedence over the config. If it survived, remove it and restart the agent:

```bash
sudo rm -f /var/lib/sentinel-agent/agent_token /var/lib/sentinel/agent_token   # the second path: older installs
sudo systemctl kill -s TERM sentinel-agent
```

## Token rotation

```yaml
# /etc/sentinel/config.yaml on the server
agent_protocol:
  token_rotate_days: 90      # 0 = off (default)
```

Sentinel gives a machine a new token when the current one is older than this; the agent stores it in `agent_token`, so the token in the config is no longer used. A machine that was never rotated gets a new token on its next report after you turn this on. The previous token stays valid for 1 hour, and an agent that still uses it is sent the current one again. Only agents that support rotation, and have already reported with their own token, are rotated.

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

## Moving from a git checkout to the package

The package keeps `/etc/sentinel/agent_config.yaml`. What has to be right is the **token of this machine**: an approved record does not accept the shared `auto_register_token` (the agent gets `401`).

- The checkout already reported with its own token: the file `agent_token` is in `/var/lib/sentinel/`, and the package agent moves it to `/var/lib/sentinel-agent/` at the first start. Nothing else to do.
- There is no `agent_token` file and `sentinel_api.token` holds the shared token: open the agent detail, use **Regenerate token** and put the new token into `sentinel_api.token`. Keep `sentinel_api.hostname` as registered.
- `agent_core.state_file` points somewhere else (for example into the checkout): remove the setting and copy the `agent_token` file from that directory to `/var/lib/sentinel/` (owner root, mode 0600) before the first start.

```bash
sudo ls -l /var/lib/sentinel/agent_token /var/lib/sentinel-agent/agent_token   # which token file is there
```

Then replace the checkout. A unit left in `/etc/systemd/system` would override the packaged one; also remove any cron job or timer that ran `git pull`. Adjust the path if your checkout was elsewhere.

```bash
sudo systemctl disable --now sentinel-agent
sudo rm -rf /etc/systemd/system/sentinel-agent.service /etc/systemd/system/sentinel-agent.service.d
sudo systemctl daemon-reload
sudo mv /opt/sentinel-agent /root/sentinel-agent.git-old     # keep until the agent is online
sudo apt-get install sentinel-agent                          # or: sudo dnf install sentinel-agent
sudo systemctl enable --now sentinel-agent
journalctl -u sentinel-agent -n 30
```

## Automatic response

The agent can optionally react (ban an attacker via fail2ban, end a suspicious process). **The default is dry run** — nothing is done, only logged. More in [Automatic response](../components/auto-response.md).
