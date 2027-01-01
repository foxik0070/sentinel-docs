# Installation

This chapter walks you through installing the central Sentinel server from a clean machine to the first login. Add agents to monitored machines afterwards, following [Agents](agents.md).

!!! note "Upgrading a server installed as `sentinel`"
    The package is called `sentinel-commander` since 2026.12.183: see [Upgrading from the package sentinel](rename.md).

## What you will install

```mermaid
flowchart LR
    subgraph Server["Sentinel server"]
        S["sentinel<br/>web UI + API, port 5050"]
        D["sentinel-docs<br/>this documentation"]
        AI["AI gateway → models<br/>(Ollama / NPU / proxy)"]
    end
    A1["sentinel-agent"] -->|HTTPS| S
    A2["sentinel-agent"] -->|HTTPS| S
    AL["sentinel-alert<br/>(optional)"] -->|HTTPS| S
    S -.->|optional| AI
    U["browser / phone"] --> S
```

| Package | Where | Purpose |
|---|---|---|
| `sentinel-commander` | server | core: receiving reports, findings, UI, notifications, AI |
| `sentinel-docs` | server | built-in documentation (*Documentation* at the bottom of the left menu) |
| `sentinel-agent` | every monitored machine | checks and reports |
| `sentinel-alert` | any machine | network security dashboard (optional) |

## Requirements

| | Minimum | Recommended |
|---|---|---|
| OS | Debian 12 / Ubuntu 24.04 / RHEL 9 and derivatives | current LTS |
| Python | 3.11 | 3.12+ |
| RAM | 2 GB (without a local model) | 8 GB+ with a local model |
| Disk | 5 GB | 20 GB (the database grows with the number of machines) |
| Network | agents must reach the server's port 5050 | HTTPS via a reverse proxy |

Installation needs internet access: the package builds its own Python virtual environment with dependencies.

The server, `sentinel-alert`, `sentinel-console`, `sentinel-ai-gateway`, `sentinel-notify` and `sentinel-dashboard` need **Python 3.11 or newer** (on RHEL 8/9 the `python3.11` or `python3.12` package); Ubuntu 22.04 is not supported for them.

### Compatibility

`sentinel-agent` runs on Python 3.6 to 3.13, Sentinel Proxy and the HW robot need 3.9, the other parts 3.11. Parts of
different versions work together; these functions need at least:

| Function | Needs |
|---|---|
| Stored reports delivered by [Sentinel Proxy](../components/proxy.md) | Sentinel 2026.12.196 |
| Several [routes](../components/agent.md#routes-to-the-server) from a machine to Sentinel | agent 2026.12.124 |
| Notifications to the phone without a VPN | Sentinel 2026.12.196, notify 2026.12.001, application 008 |
| [Messages](../user/messages.md), limits of users, pairing a phone by operators and viewers | Sentinel 2026.12.198 |
| Approved account locks verified on the machine | Sentinel 2026.12.181, agent 2026.12.114 |
| CVEs by RHEL minor release | Sentinel 2026.12.181 |
| Source keys of notify bound to addresses | notify 2026.12.002 |
| Own token of the Alert webhook (`webhook_token`) | Alert 2026.12.094 |

## 1. Add the package repository

Signed packages of all components are in <https://repo.foxik-iot.cz/sentinel> (apt and dnf). Set it up once per machine; updates
then come with the usual system upgrade. The packages and the repository metadata are signed with the Sentinel release
key. Its fingerprint must be exactly this before you trust the downloaded key:

```
A221 EB81 4566 FCCE 99B1  9EBF 240E E2E1 1D07 03AC
```

### Debian / Ubuntu

```bash
curl -fsSLO https://repo.foxik-iot.cz/sentinel-release.asc
gpg --show-keys --fingerprint sentinel-release.asc       # compare the fingerprint
sudo install -D -m 644 sentinel-release.asc /etc/apt/keyrings/sentinel-release.asc
echo "deb [signed-by=/etc/apt/keyrings/sentinel-release.asc] https://repo.foxik-iot.cz/sentinel/deb stable main" \
  | sudo tee /etc/apt/sources.list.d/sentinel.list
sudo apt-get update
```

### RHEL / Rocky / Alma

```bash
curl -fsSLO https://repo.foxik-iot.cz/sentinel-release.asc
gpg --show-keys --fingerprint sentinel-release.asc       # compare the fingerprint
sudo install -m 644 sentinel-release.asc /etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel-release
sudo curl -fsSo /etc/yum.repos.d/sentinel.repo https://repo.foxik-iot.cz/sentinel.repo
```

The downloaded `sentinel.repo` turns on both checks (`gpgcheck=1` for packages, `repo_gpgcheck=1` for metadata). On first
use `dnf` asks to import the key: it must show the same fingerprint.

If an older repository definition with Sentinel packages is on the machine (a Gitea package registry), remove it
and its key.

How the repository is built, signed and updated, and how to go back to an older version: [Package repository and releases](repository.md).

The last three versions of every package stay available (`apt list -a sentinel-commander`,
`dnf list --showduplicates sentinel-commander`).

A machine that cannot reach the repository gets the files copied to it:
`https://repo.foxik-iot.cz/sentinel/rpm/<name>-<version>-1.noarch.rpm` or
`https://repo.foxik-iot.cz/sentinel/deb/pool/<name>_<version>-1_all.deb` (signature: the same address with `.asc`). Check the
signature (`rpm -K` after `sudo rpm --import sentinel-release.asc`; `gpg --verify` after `gpg --import`), then
`dnf install ./file.rpm` or `apt install ./file.deb`.

## 2. Install the packages

```bash
sudo apt-get install sentinel-commander sentinel-docs     # Debian / Ubuntu
sudo dnf install sentinel-commander sentinel-docs         # RHEL
```

What goes where:

| Path | Content |
|---|---|
| `/opt/sentinel-commander/` | code and virtual environment (`venv/`) |
| `/usr/lib/systemd/system/sentinel-commander.service` | service (Type=notify, watchdog, restart on failure) |
| `/etc/sentinel/config.yaml` | configuration — **you create it** (step 3) |
| `/var/lib/sentinel-commander/` | database (`sentinel_state.db`) and other data |
| `/opt/sentinel-docs/` | documentation |

## 3. Create the configuration

```bash
sudo install -d -m 750 -o root -g sentinel-commander /etc/sentinel
sudo install -m 640 -o root -g sentinel-commander /opt/sentinel-commander/config.yaml.example /etc/sentinel/config.yaml
sudoedit /etc/sentinel/config.yaml
```

The service runs as `sentinel-commander`: the file holds passwords, so it belongs to root and is readable only by that group. A file the service cannot read stops it from starting.

To begin with, fill in this:

```yaml
instance_name: PROD              # name in the header
web:
  host: 0.0.0.0
  port: 5050
  username: admin                # local account — gets the superadmin role
  password: <strong-password>
  secret_key: <random string>    # python3 -c "import secrets; print(secrets.token_hex(32))"
plugin_dir:                      # where to look for detectors (in this order)
  - /opt/sentinel-commander/sentinel/plugins
https:                           # optional: HTTPS directly in Sentinel
  enabled: true                  # (without a reverse proxy); the default is HTTP
  cert_file: /etc/sentinel/tls.crt
  key_file: /etc/sentinel/tls.key
```

The copied sample lists only the two detectors that ship with Sentinel (`system_detector`, `services_detector`): keep them only if something writes their logs, and add your own detectors.

Sentinel finds the documentation from the `sentinel-docs` package by itself.

Check the configuration:

```bash
sudo /opt/sentinel-commander/venv/bin/python -m sentinel --check-config
```

The command lists the problems found and returns a non-zero exit code when something is wrong. More in [Configuration](configuration.md).

## 4. Start the service

```bash
sudo systemctl enable --now sentinel-commander
sudo systemctl status sentinel-commander
journalctl -u sentinel-commander -f          # follow the log
```

## 5. Verify and log in

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:5050/login   # with https.enabled: curl -sk https://…
# → 200 = running. Numbers of findings and machines (/api/v1/status) after login or with an API key (X-API-Key).
```

Open `http://<server>:5050` (or `https://` if you enabled HTTPS), log in with the `web.username` account and continue:

1. **Users** — add colleagues or enable LDAP ([Access and roles](access.md)).
2. **Agents** — install agents on machines ([Agents](agents.md)).
3. **Channels** — Teams, Slack, e-mail ([Notification channels](channels.md)).

!!! warning "Firewall"
    Port 5050 must be reachable for agents and users. Sentinel itself never connects to monitored machines — no inbound ports are needed on them.

## Reverse proxy (recommended)

For production with your own certificate, put nginx in front of Sentinel. Pass WebSockets through (real-time UI updates) and do not add the internal port to redirects:

```nginx
server {
    listen 443 ssl http2;
    server_name sentinel.example.com;
    ssl_certificate     /etc/ssl/sentinel.crt;
    ssl_certificate_key /etc/ssl/sentinel.key;
    client_max_body_size 20m;
    port_in_redirect off;
    absolute_redirect off;

    location / {
        proxy_pass http://127.0.0.1:5050;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 300s;      # long AI answers
        proxy_buffering off;          # streamed chat
    }
}
```

### Loopback, certificate renewal and watching it

**1. Sentinel on loopback.** In `/etc/sentinel/config.yaml` set `web.host: 127.0.0.1` and leave `https` off, then restart the service. The proxy from the example above runs on the same machine, which `trusted_proxies` contains by default (`127.0.0.1`, `::1`). Keep `Host`, `X-Forwarded-For`, `X-Forwarded-Proto`, `Upgrade` and `Connection` as shown: WebSocket, the client address and the `Secure` cookie depend on them. In the `server` block use your name and the certbot files:

```nginx
server_name sentinel.example.org;
ssl_certificate     /etc/letsencrypt/live/sentinel.example.org/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/sentinel.example.org/privkey.pem;
```

**2. Daily renewal.** The certbot package usually brings a timer (`systemctl list-timers 'certbot*'`; enable it if it is disabled). If there is none, add your own and run `systemctl enable --now certbot-daily.timer`:

```ini
# /etc/systemd/system/certbot-daily.service
[Service]
Type=oneshot
ExecStart=/usr/bin/certbot renew --quiet

# /etc/systemd/system/certbot-daily.timer
[Timer]
OnCalendar=daily
RandomizedDelaySec=1h
Persistent=true

[Install]
WantedBy=timers.target
```

**3. Deploy hook.** It runs only after a certificate was really renewed:

```bash
#!/bin/sh
# /etc/letsencrypt/renewal-hooks/deploy/50-web.sh   (mode 0755)
set -e
nginx -t                       # a broken configuration stops here
systemctl reload nginx
# a public copy for the agent, made only after a successful reload
install -d -m 755 /etc/ssl/sentinel-watch
install -m 644 "$RENEWED_LINEAGE/fullchain.pem" "/etc/ssl/sentinel-watch/$(basename "$RENEWED_LINEAGE").pem"
```

Test it by hand (`certbot renew --dry-run` tests the renewal, but normally does not run deploy hooks). This also makes the first copy:

```bash
sudo RENEWED_LINEAGE=/etc/letsencrypt/live/sentinel.example.org /etc/letsencrypt/renewal-hooks/deploy/50-web.sh
```

**4. Let the agent watch it.** The agent runs as `sentinel-agent` and normally cannot read `/etc/letsencrypt/live`, so it watches the copy. Do not open the certbot directories, the private key is there.

```yaml
# /etc/sentinel/agent_config.yaml
checks:
  security:
    ssl_certs:
      - /etc/ssl/sentinel-watch/sentinel.example.org.pem
    ssl_warn_days: 21      # certbot renews 30 days before the end, so 21 means renewal or the hook is failing
```

Reload the agent with `sudo systemctl kill -s HUP --kill-who=main sentinel-agent`. Since agent 2026.12.107 a listed file that is missing or unreadable is reported as a warning.

!!! tip "Small root filesystem"
    No container is needed for this: a package directory (`/opt/sentinel-commander`, `/opt/sentinel-agent`, `/opt/sentinel-alert` …) may be a bind mount of a directory on a larger filesystem. Create it and add it to `/etc/fstab` **before** installing the package:

    ```
    /data/opt/sentinel-commander  /opt/sentinel-commander  none  bind  0  0
    ```

The server's own self-check can watch the same certificate: set `selfcheck.cert_file` to a PEM copy readable by the user `sentinel-commander` (used only while `https.enabled` is off; `selfcheck.cert_days`, default 14, is the warning threshold). A configured file that cannot be read is reported.

## Ports

| Service | Port | Direction |
|---|---|---|
| Sentinel (UI, API, agent ingest) | 5050/TCP | inbound to the Sentinel server |
| Agent | 5050/TCP | outbound from monitored machines |
| Alert (optional) | 5056/TCP | inbound to the Alert machine |
| HW robot (optional) | 5055/TCP | inbound to the Raspberry Pi |
| AI gateway / Ollama / hailo-ollama | 5057 / 11434 / 8000 | local only (loopback) |

## Checklist before going live

- [ ] Local account password as a bcrypt hash: `web.password_hash` instead of `web.password`.
- [ ] Secrets in the config from environment variables: value `{SECRET:VARIABLE_NAME}`.
- [ ] Two-factor authentication for all administrators ([Access and roles](access.md)).
- [ ] LDAP and roles, if you use it.
- [ ] HTTPS — a reverse proxy or `https` in the config; behind a proxy set `trusted_proxies`.
- [ ] Team channels (Teams / Slack / webhook) and SMTP for personal e-mails ([Notification channels](channels.md)); every administrator sets up My notifications.
- [ ] The `sentinel-docs` package installed (built-in documentation).
- [ ] Regular database backup ([Maintenance](maintenance.md)).
- [ ] External availability monitoring on `/healthz` (from 2027.01.001; older: `/login`), state on `/api/v1/status` with an API key. `/healthz` needs no login and answers `200 {"ok": true}`, or `503` when a collecting loop has stopped or the database does not answer.
- [ ] Instance security check: `GET /api/admin/security_check`.
