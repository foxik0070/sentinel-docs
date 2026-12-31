# Sentinel Dashboard (wall display)

!!! note "Not tried in real use yet"
    It has not run against a real Sentinel, on a real Raspberry Pi or on a television yet.

A read-only picture of one or more Sentinels for a TV, a tablet or a browser: the state in one large number, the newest serious findings, machines, duty, attacks on a globe and services. Nothing can be changed from a display.

```mermaid
flowchart LR
    A["Sentinel A"] --> D["sentinel-dashboard"]
    B["Sentinel B"] --> D
    D --> TV["TV with Raspberry Pi"]
    D --> TAB["Tablet, computer"]
```

## What it needs

| Part | Requirement |
|---|---|
| Dashboard service | Debian 13 or Raspberry Pi OS based on it (or another system with Python 3.11+), HTTPS to every Sentinel |
| Sentinel | 2026.12.202 or newer for a key that may only read the display; older ones work with a wider key |
| Attacks, places and services | Sentinel Alert set up in Sentinel; places and services need Alert 2026.12.096 or newer |
| Display | a current browser that keeps cookies |

Which Sentinels are shown is chosen for each installation: one `[sentinel:<id>]` section for each, one or more.

## The key

In Sentinel create for the dashboard a key of the scope **`read:display`** with an expiry, see [Access and roles](../admin/access.md#key-of-a-wall-display). A Sentinel older than 2026.12.202 needs a `read` key: **a stolen `read` key reads all findings and machines.** Never use `read:root`, `write` or `admin`.

## Setting up the service

The package is in the [package repository](../admin/installation.md#1-add-the-package-repository); add the repository on the dashboard host, then:

```bash
sudo apt install sentinel-dashboard      # RHEL: sudo dnf install sentinel-dashboard
sudo install -m 640 -o root -g sentinel-dashboard /dev/null /etc/sentinel-dashboard/home.key
sudoedit /etc/sentinel-dashboard/home.key          # paste the key
sudoedit /etc/sentinel-dashboard/dashboard.conf
```

```ini
[sentinel:home]
name = Home
public_name = Network A
url = https://sentinel.example.org
key_file = /etc/sentinel-dashboard/home.key
```

```bash
sudo sentinel-dashboard check-config
sudo systemctl enable --now sentinel-dashboard
```

The service listens on `127.0.0.1:5059` and has no TLS of its own.

## Where the screen is

| Way | How |
|---|---|
| Raspberry Pi with a TV on HDMI | service and browser on one Pi over `http://localhost:5059`: `cage` with Chromium in kiosk mode started after boot, no desktop; nothing is exposed on the network |
| Tablets, computers, other screens | the service on a host of its own behind an HTTPS proxy (nginx, Caddy) that sets `X-Forwarded-For` |
| Android TV | a small application shows the page; its APK is attached to the [releases](https://github.com/foxik0070/sentinel-dashboard/releases) (not in the app's update folder). **Not tried on a television.** The TV must keep cookies across a restart and trust the certificate |

The exact steps (kiosk service, a screen that never goes dark, nginx example) are in `INSTALL.md` of the package, in `/opt/sentinel-dashboard/`.

## Pairing a display

A new display shows a code, valid 10 minutes. Approve it on the dashboard server:

```bash
sudo sentinel-dashboard pair ABCD-EFGH --name "Office TV" --mode full
sudo sentinel-dashboard displays
sudo sentinel-dashboard revoke <id>
```

`--mode public` is for a screen visitors can see: no names and no addresses, only severities, a general kind of finding and counts. An administrator of Sentinel can also approve a display in the browser, see [Pairing a wall display](../admin/access.md#pairing-a-wall-display).

## Safety

- A display only reads, and only what the pairing gave it.
- The key stays on the dashboard server, in a file readable by the service and root; the display never gets it.
- Keep the dashboard inside your network or VPN, and think about who walks past the screen.
