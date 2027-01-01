# Sentinel Dashboard (wall display)

!!! note "Not tried in real use yet"
    It has not run against a real Sentinel or on a real Raspberry Pi yet. The TV application has been tried on a TV (one Android 14 television); the pairing screen has not been tried on a TV yet.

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

## Installation and connecting

The package is in the [package repository](../admin/installation.md#1-add-the-package-repository):

```bash
sudo apt install sentinel-dashboard      # RHEL: sudo dnf install sentinel-dashboard
```

The first installation starts the service; nothing has to be edited. Open `https://<this machine>:5059/` on the screen that shall be the display (its own certificate, the browser warns once; on the machine itself `http://localhost:5159/`). The screen shows a QR code and a code. Connect it with **Add a display** in Sentinel or by scanning in the app, see [Pairing a wall display](../admin/access.md#pairing-a-wall-display) (Sentinel Commander 2026.12.203 or newer). The screen that showed the code is then paired; add another Sentinel with the **+** button on a paired full display.

**Until it has its first Sentinel, anybody who reaches the dashboard can connect their own.** Connect it right after installation. `sentinel-dashboard sentinels` lists the connected ones, `forget <id>` removes one.

A Sentinel can also be written into `/etc/sentinel-dashboard/dashboard.conf` with a key of the scope **`read:display`** ([Access and roles](../admin/access.md#key-of-a-wall-display)); see `INSTALL.md` in `/opt/sentinel-dashboard/`. A Sentinel older than 2026.12.202 needs a `read` key, and **a stolen `read` key reads all findings and machines.**

## Where the screen is

| Way | How |
|---|---|
| Raspberry Pi with a TV on HDMI | service and browser on one Pi: `cage` with Chromium in kiosk mode (`INSTALL.md`) |
| Tablets, computers, other screens | the address of the dashboard, directly or behind an HTTPS proxy |
| Android TV | a small application shows the page, see below |

## Application for Android TV

The APK is in <https://repo.foxik-iot.cz/sentinel/apk-tv/>. It finds the dashboard in the local network (or you type the address). For the dashboard's own certificate it shows its SHA-256 fingerprint; compare it on the dashboard host and confirm once:

```bash
sudo openssl x509 -in /var/lib/sentinel-dashboard/tls-cert.pem -noout -fingerprint -sha256
```

A changed certificate is refused and asked about again. The application updates itself: it checks at start and once a day, offers a newer version, and Android asks before installing. It has been tried on a TV (one Android 14 television); the pairing screen has not been tried on a TV yet.

## Settings from Sentinel

From sentinel-dashboard 2026.12.005 and Sentinel Commander 2026.12.204, language, text size, animations, cheap mode, shown panels, public mode, night hours and sound are set in the [Displays window](../admin/access.md#displays-window) of Sentinel. A change shows with the next question; the display still only reads. Public mode set there only makes a display stricter and holds over a restart. With several Sentinels the one that added the display first counts; an older Sentinel changes nothing.

## Further screens

A further screen shows a code, valid 10 minutes. Approve it in Sentinel (`/dashboard/approve`) or on the dashboard server:

```bash
sudo sentinel-dashboard pair ABCD-EFGH --name "Office TV" --mode full
sudo sentinel-dashboard displays
sudo sentinel-dashboard revoke <id>
```

`--mode public` is for a screen visitors can see: no names and no addresses, only severities, a general kind of finding and counts.

## Safety

- A display only reads, and only what the pairing gave it.
- The key stays on the dashboard server, in a file readable by the service and root; the display never gets it.
- Keep the dashboard inside your network or VPN, and think about who walks past the screen.
