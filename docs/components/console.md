# Console Client (TUI)

![console](../assets/visuals/console.webp)

Sentinel Console is a **terminal dashboard** for Sentinel: findings, AI chat, agents and logs in a text window controlled from the keyboard. It works over SSH, in `tmux` / `screen` and on a plain server console — no browser needed.

## What it is for

- You are logged in to a server over SSH and want to see what Sentinel reports without opening a browser.
- You want to go through findings quickly with the keyboard: acknowledge, snooze, ignore, delete, also in bulk.
- You want to ask the Sentinel AI a question from the terminal.

For charts, settings and administration use the web UI; on a phone the [Android app](app.md).

!!! info "Interface language"
    The texts inside the console (headings, help, messages) are in Czech or English. The language is taken from `LANG` in the config, then `SENTINEL_LANG`, then the system locale. Key bindings are the same in every language.

## How it works

```mermaid
sequenceDiagram
    participant C as Console
    participant S as Sentinel
    C->>S: API key in a header, or POST /login (name + password)
    S-->>C: answer (with a password: session cookie and CSRF token)
    loop every 5 s (REFRESH)
        C->>S: GET /api/v1/issues
        S-->>C: active findings
    end
    C->>S: actions (resolve, snooze, chat…)
```

1. On start the console reads its [configuration file](#configuration) and logs in with an **API key**, or **once** like a browser with the account you use in the web UI (local or LDAP).
2. With a password it then works with the **session cookie**, so frequent refreshes do not send your password again and again. A session that ends is opened again once.
3. Every **5 seconds** (`REFRESH`) it downloads the active findings.
4. Actions are sent with the API key, or with the CSRF token, exactly like the web UI does.
5. If the server refuses the key or the password, the console **stops asking**, so a wrong password cannot get your address banned; `r` tries once again.

## Installation

The repository with packages is set up once per machine — see [Installation](../admin/installation.md). Then:

```bash
sudo apt-get install sentinel-console      # Debian / Ubuntu
sudo dnf install sentinel-console          # RHEL and derivatives
```

The package needs Python 3.11 or newer (Ubuntu 22.04 is not supported) and internet access during installation: it builds its own virtual environment in `/opt/sentinel-console/venv` with `textual`, `httpx` and `rich`. It installs the command **`sentinel-console`**.

### Create the configuration

The setup wizard asks for the address and the way to log in, writes the file with mode 600 and tests the connection:

```bash
python3 /opt/sentinel-console/sentinel_client_init.py
```

Then just run:

```bash
sentinel-console
```

!!! tip "Log in with an API key"
    An **API key** (Sentinel → Administration → Settings → REST API keys; scope `read` to look, `write` to act) works with accounts that use 2FA, can be limited to some machines and can be revoked at any time. A password stays on disk unless you leave it empty (then the console asks at every start).

## Configuration

The first existing file is used: `$SENTINEL_CONSOLE_CONFIG`, then `~/.config/sentinel/console.conf`, then `/etc/sentinel/sentinel_client.conf` (INI format, section `[DEFAULT]`):

| Key | Default | Meaning |
|---|---|---|
| `URL` | `http://localhost:5050` | Sentinel address including the port if it is not behind a proxy, e.g. `http://192.0.2.10:5050` |
| `API_KEY` | empty | API key (also from the environment variable `SENTINEL_API_KEY`, which wins); with a key no password is used |
| `USERNAME` | `admin` | your Sentinel account (local or LDAP), used with a password |
| `PASSWORD` | empty | empty = ask at start |
| `LANG` | system | `cs` or `en`; also `SENTINEL_LANG` |
| `CA_FILE` | empty | certificate of your own authority, for the console and the setup wizard |
| `REFRESH` | `5` | seconds between two loads of the findings, at least 2 |

The file must exist — without it the console stops with *"Config not found"*. While the server fails or answers *too many requests*, the console asks less often, up to once a minute.

When a request fails the header and the windows say why — *server unreachable*, *not logged in (wrong key or password)*, *forbidden for this role or scope* — and the list keeps the last data instead of showing an empty one.

What you see and may do depends on your **role** in Sentinel ([Access and roles](../admin/access.md)): a viewer can read and use AI chat, actions that change state need admin.

## Everyday use

### The screen

```
 SENTINEL   API KEY   2 critical   4 findings   https://sentinel.example.org    sorted by: severity

 1 All 4   2 Security 1   3 Infra 1   4 Agents 2   5 Root 0

       SEVERITY     HOST       AREA    FINDING                                               AGE
 ×14   CRITICAL     db-01      AGENT   Disk /var/lib/postgresql is 93 % full                 2 days
       CRITICAL     web-02     INFRA   The nginx service is not running                      12 min
 ACK     HIGH       mail-01    SEC     The system is no longer supported                     9 days
          LOW       cache-01   AGENT   A restart is waiting after an update                  3 days
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ db-01: Disk /var/lib/postgresql is 93 % full  last seen 27.12. 16:02  ×14                        │
│ Why it matters: ...                                                                              │
│ What to do: ...                                                                                  │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
 V Resolve   O Snooze   A Analyze with AI   N Don't report again   Space Mark   / Search   ? More keys
```

| Part | Meaning |
|---|---|
| **Header** | who you are (name or `API KEY`), number of critical and all findings, unread messages, the server, the sorting; the reason when a request fails |
| **Areas** | All, Security, Infra, Agents, Root with their counts, as in the web UI |
| **Table** | findings, by severity at the start; the first column: `ACK` = acknowledged, `×3` = reported 3 times. A narrow terminal drops the area and the age; a cluster column appears when findings come from more than one |
| **Box under the table** | the selected finding, why it matters and what to do about it (with a Sentinel that provides the text) |
| **Bottom line** | the main keys; a login that may only read has no action keys |

The side panel with the other keys (`p`) and the AI chat (`c`) are hidden at the start.

### Keyboard shortcuts

**Navigation and view**

| Key | Action |
|---|---|
| `↑` `↓`, `PgUp` `PgDn` | move in the table |
| `Tab` / `Shift+Tab` | next / previous area |
| `1`–`5` | area All / Security / Infra / Agents / Root |
| `m` or `F3` | sorting: severity → time → host → area |
| `/` or `F2` | search (host, finding, detector, key) |
| `Esc` | unmark, close the search, or go back to the table |
| `c` | show / hide the chat panel |
| `:` | write to the AI chat |
| `p` | show / hide the side panel |
| `r` or `F5` | refresh now |
| `?` or `F1` | help |
| `q` or `F10` | quit |

**Working with a finding** (the selected row)

| Key | Action |
|---|---|
| `Enter` | detail: times, host, detector, full message, comments; a comment can be written here |
| `v` | resolve |
| `o` or `s` | snooze for 1, 4, 24 or 72 hours |
| `a` | analyze with AI |
| `n` or `i` | don't report again |
| `Ctrl+Z` | take back a resolve, snooze or don't report again (they are sent after 8 seconds; quitting sends what still waits) |
| `k` | acknowledge / take back acknowledgement |
| `w` | assign |
| `d` | delete the record (asks first) |
| `f` | AI Autofix — the model proposes a command, the answer appears in the chat |

**Marked findings**

| Key | Action |
|---|---|
| `Space` | add / remove the row from the selection |
| `Ctrl+A` | select everything in the current area and search |
| `I` / `D` / `K` | don't report again / delete / acknowledge the selection |
| `V` / `W` | resolve (with a note) / assign the selection |

**AI and overviews**

| Key | Window |
|---|---|
| `M` | Messages between people and who is on duty (server 2026.12.198 or newer) |
| `H` | Findings not reported any more (`u` reports again) |
| `x` | AI summary of active findings in the current area |
| `z` | AI correlation — what the findings have in common |
| `t` | Predictions and trends |
| `l` | Log viewer — list of log files, content with a line filter; `f` follows the file |
| `g` | Agents — state, last report, number of findings, version |
| `P` | AI action proposals (queue) |
| `u` | AI users — who runs which AI tool where |
| `R` | Root audit — root sessions |
| `h` | Fleet health |
| `e` | Incidents |
| `b` | SLO / error budget |
| `C` | Vulnerabilities — per machine: critical, high, KEV, fixable |
| `S` | Security Center — risk score and weak spots per machine |
| `E` | Aegis — network sensors: online, Suricata, blocks and addresses a sensor did not block |

In the overviews and the agents window `m` or a click on a header sorts, `/` filters and `Enter` shows the whole row. `Esc` closes a window.

### AI chat

Press `:` (or `c` and click into the line *AI chat — question or command…*), type a question and press `Enter`. The answer appears above it. `Esc` goes back to the table.

### Autofix and the action queue

- `f` only **asks** for a proposal: the command, explanation and risk are written to the chat. Nothing runs.
- `P` opens the queue of proposals that wait for approval (the same as **Actions & AI proposals** in the web UI). `e` runs the selected one, `x` marks it as reviewed (it leaves the queue without running). Both need the **admin** role.

What happens after approval — safety classifier, target host, verification — is described in [AI Autofix](autofix.md).

### From the command line

`sentinel-console --list [--json]` prints the findings and exits: 0 none, 1 some, 2 high or critical, 3 cannot ask. Also `setup` (the wizard), `--config <file>`, `--version`, `--help`.

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| `Config not found: …` | the config file does not exist | create it (see Installation) |
| Header `⛔ LOGIN FAILED: …` | wrong key, name or password, or the session ended | check the configuration; `r` tries once again |
| Header `⚠ server unreachable …` | the server is down, the name, port or certificate is wrong | the console keeps the last data and asks less often; check `URL` and `CA_FILE` |
| Login fails although the password is right | the account has **two-factor authentication** — the console cannot enter the code | log in with an API key (`API_KEY` in the config or `SENTINEL_API_KEY`), which does not need the code |
| Address banned (`429` / `Banned` in the web UI) | too many failed logins from this machine | wait (default 5 minutes), fix the password |
| The Root area is empty | your role does not see the Root channel | ask your Sentinel administrator |
| No action keys, `read only` at the bottom | your role is viewer or the key has only the `read` scope | ask for the admin role or a `write` key |
| Odd characters or broken frames | the terminal does not support UTF-8 or colours | use a UTF-8 terminal, `TERM=xterm-256color` |
