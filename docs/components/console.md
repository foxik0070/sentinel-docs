# Console Client (TUI)

Sentinel Console is a **terminal dashboard** for Sentinel: findings, AI chat, agents and logs in a text window controlled from the keyboard. It works over SSH, in `tmux` / `screen` and on a plain server console — no browser needed.

## What it is for

- You are logged in to a server over SSH and want to see what Sentinel reports without opening a browser.
- You want to go through findings quickly with the keyboard: acknowledge, snooze, ignore, delete, also in bulk.
- You want to ask the Sentinel AI a question from the terminal.

For charts, settings and administration use the web UI; on a phone the [Android app](app.md).

!!! info "Interface language"
    The texts inside the console (headings, help, messages) are in Czech. Key bindings are the same in every language.

## How it works

```mermaid
sequenceDiagram
    participant C as Console
    participant S as Sentinel
    C->>S: POST /login (name + password)
    S-->>C: session cookie
    C->>S: GET / (reads the CSRF token)
    loop every 5 s
        C->>S: GET /api/v1/issues
        S-->>C: active findings
    end
    C->>S: actions (ack, snooze, chat…) with the CSRF token
```

1. On start the console reads `/etc/sentinel/sentinel_client.conf` and logs in **once** like a browser — with the same account you use in the web UI (local or LDAP).
2. It then works with the **session cookie**, so frequent refreshes do not send your password again and again (no load on LDAP, no fail2ban lockout).
3. Every **5 seconds** it downloads the active findings and sorts them into channels itself.
4. Actions (acknowledge, snooze, chat …) are sent with the CSRF token, exactly like the web UI does.
5. If the login fails, the console **stops** — it does not try again, so a wrong password cannot get your address banned.

## Installation

The repository with packages is set up once per machine — see [Installation](../admin/installation.md). Then:

```bash
sudo apt-get install sentinel-console      # Debian / Ubuntu
sudo dnf install sentinel-console          # RHEL and derivatives
```

The package needs Python 3.9 or newer and internet access during installation: it builds its own virtual environment in `/opt/sentinel-console/venv` with `textual`, `httpx` and `rich`. It installs the command **`sentinel-console`**.

### Create the configuration

```bash
sudo install -d /etc/sentinel
sudo tee /etc/sentinel/sentinel_client.conf >/dev/null <<'EOF'
[DEFAULT]
URL = https://sentinel.example.com
USERNAME = jdoe
PASSWORD =
EOF
sudo chmod 600 /etc/sentinel/sentinel_client.conf
```

Then just run:

```bash
sentinel-console
```

!!! tip "Leave the password empty"
    With an empty `PASSWORD` the console asks for it at every start. The password then never lies on disk.

!!! note "Without the package"
    The repository also contains `sentinel_client_init.py` — a wizard that builds a virtual environment in `/opt/sentinel/venv`, asks for URL, name and password, writes the config with mode `0600` and tests the login. It is meant for running directly from the source code (`sentinel_client.py`); with the package you do not need it.

## Configuration

`/etc/sentinel/sentinel_client.conf` (INI format, section `[DEFAULT]`):

| Key | Default | Meaning |
|---|---|---|
| `URL` | — | Sentinel address including the port if it is not behind a proxy, e.g. `http://192.0.2.10:5050` |
| `USERNAME` | `admin` | your Sentinel account (local or LDAP) |
| `PASSWORD` | empty | empty = ask at start |

The file must exist — without it the console stops with *"Config nenalezen"*. The refresh interval (5 s) is fixed.

What you see and may do depends on your **role** in Sentinel ([Access and roles](../admin/access.md)): a viewer can read and use AI chat, actions that change state need admin.

## Everyday use

### The screen

```
┌─ SENTINEL TUI ─ [WARNING] ─ ALL ─ Sort:TIME ─ Issues:12/12 ─ JDOE ───────────┐
│  INFRA ████████░░░░   8   AGENT ██░░░░░░░░░░   2                              │
│  ROOT  ░░░░░░░░░░░░   0   SEC   ██░░░░░░░░░░   2    TOTAL: 12                 │
├──────────────────────────────────────────────────────────────────────────────┤
│ RYCHLÉ AKCE    │ ★    ČAS               SEV   CH    HOST     ZPRÁVA            │
│ (l) Log Viewer │ ×3   2026-12-01 23:44  CRIT  SEC   web-01   48 failed logins  │
│ (g) Agenti     │ ACK  2026-12-01 23:41  HIGH  AGNT  db-01    disk 92 %         │
│ ...            │                                                              │
├────────────────┴─────────────────────────────────────────────────────────────┤
│ AI chat — dotaz nebo příkaz...                                               │
└──────────────────────────────────────────────────────────────────────────────┘
```

| Part | Meaning |
|---|---|
| **Header** | overall state: `CRITICAL` (something in SEC or ROOT), `WARNING` (any finding), `OK`; then channel, sorting, shown/total and your name |
| **Gauges** | number of findings in INFRA, AGENT, ROOT and SEC |
| **Left panel** | quick actions with their keys (`p` hides it) |
| **Table** | findings; ★ column: `ACK` = acknowledged, `×3` = reported 3 times |
| **Chat** | AI log and the input line (`c` hides it) |

**Channels:** INFRA (everything that is not one of the others), AGENT (agent reports), ROOT (root sessions), SEC (security).

### Keyboard shortcuts

**Navigation and view**

| Key | Action |
|---|---|
| `↑` `↓`, `PgUp` `PgDn` | move in the table |
| `Tab` / `Shift+Tab` | next / previous channel |
| `1`–`5` | channel ALL / INFRA / AGENT / ROOT / SEC |
| `o` or `F3` | sorting: time → severity → host → channel |
| `/` or `F2` | live filter (host, message, detector, key) |
| `Esc` | cancel the filter or the bulk selection |
| `c` | show / hide the chat panel |
| `p` | show / hide the left panel |
| `r` or `F5` | refresh now |
| `?` or `F1` | help |
| `q` or `F10` | quit |

**Working with a finding** (the selected row)

| Key | Action |
|---|---|
| `Enter` | detail: times, host, detector, full message, comments; a comment can be written here |
| `a` | acknowledge / take back acknowledgement |
| `s` | snooze for 1, 4, 24 or 72 hours |
| `i` | ignore |
| `d` | delete the record |
| `f` | AI Autofix — the model proposes a command, the answer appears in the chat |

**Bulk actions**

| Key | Action |
|---|---|
| `Space` | add / remove the row from the selection |
| `Ctrl+A` | select everything in the current channel and filter |
| `I` / `D` / `A` | ignore / delete / acknowledge the selection |

**AI and overviews**

| Key | Window |
|---|---|
| `x` | AI summary of active findings in the current channel |
| `z` | AI correlation — what the findings have in common |
| `t` | Predictions and trends |
| `l` | Log viewer — list of log files, content with a line filter |
| `g` | Agents — state, last report, number of findings, version |
| `n` | AI action proposals (queue) |
| `u` | AI users — who runs which AI tool where |
| `R` | Root audit — root sessions |
| `h` | Fleet health |
| `e` | Incidents |
| `b` | SLO / error budget |

In the windows: `r` reloads, `Esc` closes.

### AI chat

Click with the mouse into the line *AI chat — dotaz nebo příkaz…* at the bottom, type a question and press `Enter`. The answer appears above it. Click into the table to get back to the keyboard shortcuts.

### Autofix and the action queue

- `f` only **asks** for a proposal: the command, explanation and risk are written to the chat. Nothing runs.
- `n` opens the queue of proposals that wait for approval (the same as **Actions & AI proposals** in the web UI). `e` runs the selected one, `x` marks it as reviewed (it leaves the queue without running). Both need the **admin** role.

What happens after approval — safety classifier, target host, verification — is described in [AI Autofix](autofix.md).

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| `Config nenalezen: /etc/sentinel/sentinel_client.conf` | the config file does not exist | create it (see Installation) |
| Header `⛔ PŘIHLÁŠENÍ SELHALO` / `AUTH ERROR` | wrong name or password, or the server is unreachable | check `URL`, name and password; the console does not retry, start it again |
| Login fails although the password is right | the account has **two-factor authentication** — the console cannot enter the code | use the web UI or the app with an API key |
| Address banned (`429` / `Banned` in the web UI) | too many failed logins from this machine | wait (default 5 minutes), fix the password |
| Chat: `Session vypršela — restartuj klienta` | the session expired | quit with `q` and start again |
| Chat: `CSRF chyba — restartuj klienta` | the CSRF token is no longer valid (e.g. Sentinel restarted) | start again |
| The table stopped changing | the session expired or the server is down — the console keeps the last data | start again; check the server |
| ROOT channel is empty | your role does not see the Root channel | ask your Sentinel administrator |
| `e`, `x`, ignore or delete do nothing | your role is viewer | ask for the admin role |
| Odd characters or broken frames | the terminal does not support UTF-8 or colours | use a UTF-8 terminal, `TERM=xterm-256color` |
