# Sentinel Overwatch (read-only reporter)

**Sentinel Overwatch** watches a host without being able to change it. It is meant for infrastructure servers where the full [agent](agent.md) service must not run, for example a management or head node of a computing cluster. It loads the checks of the installed `sentinel-agent` package and reports to Sentinel the same way.

```mermaid
flowchart LR
    H["host: services, disks,<br/>logins, scheduler"] --> O["Overwatch<br/>(reads only)"]
    AG["code of sentinel-agent"] -.-> O
    O -->|HTTPS| S["Sentinel"]
```

## Agent or Overwatch

| | Agent | Overwatch |
|---|---|---|
| Checks | all | the same, except the inventory of user AI sessions |
| Automatic reactions | optional | replaced in code by functions that do nothing |
| Batch scheduler (Slurm) and InfiniBand | no | yes |
| Rights | its service with root helpers | a user of its own, read-only system |

## What it reports

- Everything the agent checks according to the `checks:` section of the config.
- Slurm, skipped where no scheduler is installed: nodes `down` or `drain` with the reason, whether the controller answers, errors in `slurmctld.log`. A finding is opened per reason, not per node.
- InfiniBand port state and the `sssd` service where it exists.
- A critical finding when an AI agent runs as root.
- Root logins: from a VPN a warning, from anywhere else critical.

A check that fails or times out closes nothing.

## Installation

Add the [package repository](../admin/installation.md#1-add-the-package-repository), then:

```bash
sudo apt-get install sentinel-overwatch      # Debian / Ubuntu
sudo dnf install sentinel-overwatch          # RHEL
```

The package requires `sentinel-agent`; the agent **service** does not have to run. It installs into `/opt/sentinel-overwatch` and creates `/etc/sentinel-overwatch/config.yaml` from the example on the first installation (it holds a token: keep it owned by root and not readable by everybody).

```bash
sudoedit /etc/sentinel-overwatch/config.yaml
cd /opt/sentinel-overwatch && sudo python3 -m overwatch --check-config
sudo systemctl enable --now sentinel-overwatch
```

## Configuration

The format is that of the agent, with `sentinel_api` and `checks`, plus a section `overwatch:`. The file is read at start and on `systemctl reload`.

```yaml
sentinel_api:
  url: https://sentinel.example.org/
  token: <token of this host>
  hostname: mgmt-01
overwatch:
  scheduler:
    enabled: true
```

Set `token` to a token registered for this host, or to the shared registration token: then the host [waits for approval](../admin/agents.md#a-machine-waiting-for-approval) like an agent.

| Key under `overwatch` | Meaning |
|---|---|
| `ai_root` | critical finding when an AI agent runs as root (default on) |
| `root_vpn.ptr_patterns`, `root_vpn.networks` | what counts as a login from a VPN |
| `scheduler.enabled`, `.interval`, `.log` | scheduler checks, how often, the path of the controller log |
| `scheduler.ignore_reasons`, `.ignore_nodes` | drain reasons that are intended, nodes left out on purpose |
| `hardware.infiniband` | `false` turns the InfiniBand check off and closes its findings |
| `hardware.ignore_ib_ports` | unused ports that stay down |
| `command_paths` | extra directories for the scheduler commands |

The complete list is in the [README](https://github.com/foxik0070/sentinel-overwatch) of the project. The [decoy file](agent.md#decoy-file) works too, through the socket of the agent package.

## Checking

Run from `/opt/sentinel-overwatch`:

```bash
sudo python3 -m overwatch --check-config   # configuration, without sending anything
sudo python3 -m overwatch --doctor         # server, clock, rights, root helper, commands
sudo python3 -m overwatch --dry-run        # one run, prints the events, sends nothing
```

If the service does not run, see `journalctl -u sentinel-overwatch`. After an upgrade of `sentinel-agent` restart it: `sudo systemctl restart sentinel-overwatch`.
