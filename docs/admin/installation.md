# Installation

This chapter walks you through installing the central Sentinel server from a clean machine to the first login. Add agents to monitored machines afterwards, following [Agents](agents.md).

## What you will install

```mermaid
flowchart LR
    subgraph Server["Sentinel server"]
        S["sentinel<br/>web UI + API, port 5050"]
        P["sentinel-plugins<br/>optional detectors"]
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
| `sentinel` | server | core: receiving reports, findings, UI, notifications, AI |
| `sentinel-plugins` | server | detectors that read logs (optional) |
| `sentinel-docs` | server | built-in documentation (book icon in the UI) |
| `sentinel-agent` | every monitored machine | checks and reports |
| `sentinel-alert` | any machine | network security dashboard (optional) |

## Requirements

| | Minimum | Recommended |
|---|---|---|
| OS | Debian 12 / Ubuntu 22.04 / RHEL 9 and derivatives | current LTS |
| Python | 3.10 | 3.12+ |
| RAM | 2 GB (without a local model) | 8 GB+ with a local model |
| Disk | 5 GB | 20 GB (the database grows with the number of machines) |
| Network | agents must reach the server's port 5050 | HTTPS via a reverse proxy |

Installation needs internet access: the package builds its own Python virtual environment with dependencies.

## 1. Add the package repository

### Debian / Ubuntu

```bash
sudo install -d /etc/apt/keyrings
curl -s https://<registry>/api/packages/<owner>/debian/repository.key \
  | sudo gpg --dearmor -o /etc/apt/keyrings/sentinel.gpg
echo "deb [signed-by=/etc/apt/keyrings/sentinel.gpg] https://<registry>/api/packages/<owner>/debian stable main" \
  | sudo tee /etc/apt/sources.list.d/sentinel.list
sudo apt-get update
```

### RHEL / Rocky / Alma

Two keys are used: the registry key signs the **repository metadata**, the Sentinel release key signs the **packages**.
Take `sentinel-release.asc` from the release (or `packaging/keys/` in the repository) and check its fingerprint
(`A221 EB81 4566 FCCE 99B1 9EBF 240E E2E1 1D07 03AC`) before you trust it.

```bash
curl -s https://<registry>/api/packages/<owner>/rpm/repository.key \
  | sudo tee /etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel >/dev/null
sudo install -m 644 sentinel-release.asc /etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel-release
gpg --show-keys --with-colons /etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel-release | awk -F: '/^fpr/{print $10; exit}'
sudo rpm --import /etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel /etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel-release
sudo tee /etc/yum.repos.d/sentinel.repo <<'REPO'
[sentinel]
name=Sentinel
baseurl=https://<registry>/api/packages/<owner>/rpm
enabled=1
repo_gpgcheck=1
gpgcheck=1
gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel file:///etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel-release
REPO
```

!!! info "Why both keys"
    With `gpgcheck=1` and only the registry key, `dnf` stops with `GPG check FAILED`: the registry signs the metadata, but the rpm files carry the Sentinel release signature. With both keys both are checked. Setting `gpgcheck=0` (metadata only) also works, but verifies less.

Without repository access, download the `.deb` / `.rpm` from the release and install the file (`apt install ./file.deb`, `dnf install ./file.rpm`).

## 2. Install the packages

```bash
sudo apt-get install sentinel sentinel-plugins sentinel-docs     # Debian / Ubuntu
sudo dnf install sentinel sentinel-plugins sentinel-docs         # RHEL
```

What goes where:

| Path | Content |
|---|---|
| `/opt/Sentinel/` | code and virtual environment (`venv/`) |
| `/usr/lib/systemd/system/sentinel.service` | service (Type=notify, watchdog, restart on failure) |
| `/etc/sentinel/config.yaml` | configuration — **you create it** (step 3) |
| `/var/lib/sentinel/` | database (`sentinel_state.db`) and other data |
| `/opt/sentinel-plugins/` | detectors from the sentinel-plugins package |
| `/opt/sentinel-docs/` | documentation |

## 3. Create the configuration

```bash
sudo install -d -m 750 /etc/sentinel
sudo cp /opt/Sentinel/config.yaml.example /etc/sentinel/config.yaml
sudo chmod 600 /etc/sentinel/config.yaml
sudo nano /etc/sentinel/config.yaml
```

To begin with, fill in this:

```yaml
instance_name: PROD              # name in the top bar
web:
  host: 0.0.0.0
  port: 5050
  username: admin                # local account — gets the superadmin role
  password: <strong-password>
  secret_key: <random string>    # python3 -c "import secrets; print(secrets.token_hex(32))"
plugin_dir:                      # where to look for detectors (in this order)
  - /opt/Sentinel/sentinel/plugins
  - /opt/sentinel-plugins
https:                           # optional: HTTPS directly in Sentinel
  enabled: true                  # (without a reverse proxy); the default is HTTP
  cert_file: /etc/sentinel/tls.crt
  key_file: /etc/sentinel/tls.key
```

Sentinel finds the documentation from the `sentinel-docs` package by itself.

Check the configuration:

```bash
sudo /opt/Sentinel/venv/bin/python -m sentinel --check-config
```

The command lists the problems found and returns a non-zero exit code when something is wrong. More in [Configuration](configuration.md).

## 4. Start the service

```bash
sudo systemctl enable --now sentinel
sudo systemctl status sentinel
journalctl -u sentinel -f          # follow the log
```

## 5. Verify and log in

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:5050/login   # with https.enabled: curl -sk https://…
# → 200 = running. The state (/status.json) only after login or with an API key (X-API-Key).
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
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 300s;      # long AI answers
        proxy_buffering off;          # streamed chat
    }
}
```

## Ports

| Service | Port | Direction |
|---|---|---|
| Sentinel (UI, API, agent ingest) | 5050/TCP | inbound to the Sentinel server |
| Agent | 5050/TCP | outbound from monitored machines |
| Alert (optional) | 5056/TCP | inbound to the Alert machine |
| HW robot (optional) | 5055/TCP | inbound to the Raspberry Pi |
| Overhealth (optional) | 22/TCP | outbound from the collector to machines |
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
- [ ] External availability monitoring on `/login` (200), state on `/status.json` with an API key.
- [ ] Instance security check: `GET /api/admin/security_check`.
