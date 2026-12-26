# Sentinel App (Android)

![app](../assets/visuals/app.png)

Sentinel App is an **Android client** for Sentinel: findings, AI chat, agents and the action queue on your phone. It talks to the same server as the web UI over its REST API.

!!! warning "The app lags behind the server"
    The app is at version **2026.12.006**. The 2026.12 releases fixed how it connects (credentials on the Socket.IO connection, no preset server address) and background notifications about new findings, and added the Sentinel themes and read-only screens for Vulnerabilities, Security Center and Aegis sensors (More → Security). The APK is not built or published from the repository. Its other features are still those of 2026.06.022 and do not follow later Sentinel releases. What it can do is listed in [What the app supports](#supports). Newer features — the Overview tab, notification categories and history, Predictions & Trends with forecasts, the host card, built-in documentation — are **only in the web UI**. On a phone, the web UI works too (mobile layout, can be installed as an app from the browser).

## What it is for

- Quick look at what is wrong while you are away from the computer.
- Acknowledge, snooze or ignore a finding from your pocket.
- Approve a waiting action from the queue.
- Direct messages between administrators who are online.

For reliable alerting when something breaks, set up Sentinel's [notification channels](../admin/channels.md) — they do not depend on the app running.

## How it works

```mermaid
flowchart LR
    subgraph Phone
        UI["App screens"]
        BG["Background service<br/>(optional, 24/7)"]
    end
    UI -->|"REST every 30 s<br/>X-API-Key or name+password"| S["Sentinel"]
    BG -->|"Socket.IO (X-API-Key or name+password)<br/>presence every 60 s"| S
    S -->|"new_issue, direct messages"| BG
```

1. **Login.** You enter the server URL (there is no preset address — the field starts with `https://`), name and password. The app checks them on `/api/status_check`.
2. **API key.** If you did not enter a key, the app tries to create its own (`mobile-<device>`). Sentinel allows this only for a **superadmin**; for other roles the app keeps sending name and password with every request.
3. **Refreshing.** While the app runs it downloads findings every **30 seconds** (adjustable 10–120 s). After two failed attempts in a row it switches to **offline**: the dashboard turns grey with the banner *CONNECTION LOST — OFFLINE* and shows the last cached data. It does not log you out.
4. **Notifications about critical findings** while the app is open come from this refreshing: when a new critical finding appears and *System notifications* are on, the phone shows a notification.
5. **Background service** (optional) keeps a Socket.IO connection, reports every 60 s that you are online (you appear among connected clients as *(Mobil)*) and delivers **direct messages** from other admins as notifications. Since app 2026.12.002 (with Sentinel 2026.12.080 or newer) it also listens to the Socket.IO event `new_issue` and shows a notification for every new finding, even with the app closed. Findings of the ROOT channel are sent only to superadmin connections. Sentinel accepts the connection only with credentials, so the app sends its API key (`X-API-Key`) or name and password (Basic) in the connection headers. Only admins and superadmins can send direct messages.

## Installation

### 1. Get the APK

The ready-made file `sentinel_client-latest.apk` is in the `release/` folder of the **sentinel-app** repository. Or build it yourself (Flutter SDK):

```bash
flutter pub get
flutter build apk --release --no-tree-shake-icons
# result: build/app/outputs/flutter-apk/app-release.apk
```

### 2. Install it on the phone

1. Copy the APK to the phone (cable, cloud, e-mail to yourself).
2. Open it. Android asks to allow **installing unknown apps** for the app you opened it with (file manager, browser) — allow it.
3. Confirm the installation. On Android 13 and newer allow notifications when asked.

The app is not in Google Play — updates are installed the same way, over the old version.

### 3. Prepare an API key (recommended)

In the web UI: **Settings → REST API keys** → name (e.g. `phone-jdoe`), scope and optional expiry. The key is shown **only once**. Scopes and who may issue them are described in [Access and roles](../admin/access.md#api-keys).

| You want to | Scope |
|---|---|
| only read findings | `read` (or `read:root` to see the Root channel too) |
| also acknowledge, ignore, approve actions | `write` (issued only by a superadmin) |

### 4. Log in

1. **Server URL** — e.g. `https://sentinel.example.com` (or `http://192.0.2.10:5050` inside your network).
2. **Username** and **Password** — your Sentinel account. They are always required.
3. Optionally tap **Advanced** and paste the **API key**. Once *Advanced* is open the key field is required — close it again if you have no key.
4. Tap **Login**.

!!! tip "Server with its own certificate"
    If Sentinel uses a self-signed certificate, the app shows **Unknown server certificate** with its fingerprint. Compare it with the server and tap **Trust**. From then on the app accepts **only this** certificate — when it changes, it asks again.

!!! warning "Two-factor authentication"
    With 2FA turned on, the name-and-password path is refused (it cannot ask for the code). Log in with an **API key** — the key is checked first, so the login then works.

After the first login the app offers **biometric unlock** (fingerprint / face). It is optional; without it the app opens straight away with the saved login.

## Configuration

Everything is set in the **Settings** tab of the app:

| Setting | Default | Meaning |
|---|---|---|
| Language | phone language | Czech / English |
| Dark mode | — | light / dark theme |
| Biometrics | off | unlock by fingerprint or face at start |
| System notifications | off | notification for each new critical finding |
| 24/7 background mode | off | background service: online presence, new findings and direct messages even with the app closed (uses more battery) |
| Test notifications | — | button that shows a test notification |
| Polling interval | 30 s | 10 / 15 / 30 / 60 / 120 s |
| API key | — | change or remove the stored key |
| Log out | — | deletes the saved password (URL, name and API key stay) |

!!! warning "What the phone stores"
    The app keeps the URL, name, **password** and API key in its private storage. If you lose the phone, delete its key in the web UI (**Settings → REST API keys**) and change your password.

## Everyday use

### Bottom bar

| Tab | What you find there |
|---|---|
| **Status** | dashboard: counts of critical / warning findings, agents online/offline, uptime, distribution by detector, latest findings |
| **Chat** | AI chat with Sentinel |
| **Root** | root audit — root sessions |
| **Agents** | agent list and detail |
| **Alerts** | sentinel-alert nodes |
| **Actions** | queue of proposed actions — refreshes every 5 s |
| **Analytics** | predictions (older view) |
| **Info** | connected clients; direct message to another admin |
| **Settings** | see above |
| **More** | everything else, in groups (below) |

### More

| Group | Screens |
|---|---|
| Monitoring | log viewer, health history, triage, reports, heatmap, finding history, topology, map, analytics |
| Actions | action audit, allowed commands, SSH, report |
| Incidents | ignored, snooze and suppress rules, false alarms, patterns |
| System | configuration history, history, changelog, notifications, integrations, detectors, queue, RAG |
| Administration | knowledge base, users, HW devices, comment templates, API keys, configuration editor, system errors, sessions, SSH key, detector graph, tags, audit trail, wiki, global search, prompts |

### Finding detail

Tap a finding. In the header there is a row of actions (scroll sideways): **Autofix**, acknowledge, ignore, delete, mark as false alarm, snooze, assign, comments, tags, dependencies, similar findings, merge, AI summary and correlation. Admin actions need the right role (or a key with the right scope).

### What the app supports { #supports }

| Sentinel feature | In the app |
|---|---|
| Findings: list, detail, acknowledge, snooze, ignore, delete, comments, tags | yes |
| AI chat, Autofix proposal, AI summary and correlation | yes |
| Action queue: execute, edit, mark reviewed, delete | yes |
| Agents, root audit, sentinel-alert nodes, HW devices | yes |
| Ignored findings (list, lift) | yes |
| Overview tab, event centre, notification history | no — web UI |
| Personal notification settings and categories (Maintenance, Predictions …) | no — web UI |
| Predictions & Trends with forecasts and host detail | no — the app has only the older predictions view |
| AI users overview, host card, built-in documentation | no — web UI |

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| *Login failed: Invalid credentials* | wrong name/password, or the URL leads to a login page instead of the API | check the URL (including `https://` and port) and the account |
| The login button does nothing, field marked as required | *Advanced* is open with an empty API key | close *Advanced* or paste a key |
| Login fails with a correct password | the account has 2FA | log in with an API key |
| *Unknown server certificate* appears again | the server certificate changed | compare the new fingerprint, then **Trust** |
| Dashboard grey, *CONNECTION LOST — OFFLINE* | two failed refreshes in a row (network, VPN, server down) | check the network; the app recovers by itself on the next successful refresh |
| Slow loading, "flapping" online/offline | without a key every request verifies name and password (LDAP) | use an API key |
| No notification about a critical finding | *System notifications* off; with the app closed also 24/7 background mode off, or a server older than 2026.12.080 (no `new_issue` event) | turn them on, turn on 24/7 background mode, update Sentinel; for reliable alerts use [notification channels](../admin/channels.md) |
| Direct messages do not arrive with the app closed | 24/7 background mode is off, or the system stopped it to save battery | turn it on; exclude the app from battery optimisation |
| Direct messages are never delivered | the sender is not an admin or superadmin, or the app is older than 2026.12.001 and connects without credentials (refused by Sentinel since v2026.12.075) | send from an admin account; update the app |
| A screen shows empty or `?` values | the screen uses an API that changed in newer Sentinel versions | use the web UI for that feature |
| Actions return an error | the role or key scope does not allow writing | use a key with scope `write` or an account with the admin role |
