# Sentinel Beacon (tray watcher)

!!! warning "Not released yet"
    There is no published download and the package repository does not carry `sentinel-beacon`; only test builds exist.

A small notification-area watcher for Windows and Linux. It asks your Sentinel servers for open findings, shows the worst state in one icon and raises a system notification for a new serious one. It only reads; the menu opens Sentinel in your browser.

## What the icon says

| Icon | Meaning |
|---|---|
| red octagon | a critical finding |
| orange triangle | the worst finding is high |
| yellow diamond | medium or low findings only |
| green circle | every server answered and has no findings |
| grey square | a server cannot be asked, or none is set up |

The icon is never green while a server cannot be asked. Ignored, snoozed and acknowledged findings are not counted.

## The API key

In Sentinel, as an administrator, create a REST API key with the scope **`read`** (`read:root` only if you also want the ROOT findings), see [Access and roles](../admin/access.md). Never give it a key that can change anything. The key is kept in the system keyring, without one in a file only you can read, and it is sent only over `https` with a verified certificate.

## Installation

On Linux, from a package file (network access is needed during the installation):

```bash
sudo apt install ./sentinel-beacon_<version>_all.deb
sentinel-beacon                     # as the user of the desktop; the settings window opens
mkdir -p ~/.config/autostart && cp /usr/share/applications/sentinel-beacon.desktop ~/.config/autostart/
```

The last line starts it at sign-in. GNOME shows tray icons only with the *AppIndicator* extension.

On Windows there is no published file yet: it is built from the source (`packaging\build-windows.ps1`), and the file is not code-signed.

## Command line

```bash
sentinel-beacon add Home https://sentinel.example.org    # asks for the key
sentinel-beacon check                                    # 0 quiet, 1 findings, 3 cannot ask
sentinel-beacon remove Home
```
