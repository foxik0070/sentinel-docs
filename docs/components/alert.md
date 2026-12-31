# Sentinel Alert

![alert](../assets/visuals/alert.webp)

Sentinel Alert is a **standalone web dashboard for network security**. A 3D globe shows where attacks are coming from right now; alongside it, Alert watches the machines on your network, services, DNS and the router. What it finds it can send to Sentinel as findings.

!!! tip "In one sentence"
    Sentinel watches **machines from the inside** (an agent on every machine). Alert watches **the network from the outside** — who is knocking on the door, who is logged in, what new thing has appeared on the network.

## What it is for

| Question | Where Alert answers it |
|---|---|
| Who is attacking me right now, and from where? | globe with attack arcs, top countries and attackers |
| What did the trap (honeypot) catch? | attack history, detail of every hit |
| Whom did fail2ban block? | bans on the globe and in the history |
| Who is logged in over SSH right now, and from where? | users panel |
| Do my machines have security updates pending, a firewall, root over SSH disabled? | the Security Center of Sentinel ([admin/security-center](../admin/security-center.md)) |
| What new thing has appeared on the local network? | Local Network tab |
| Are my websites and services up? | Services tab |

Alert is **independent of Sentinel**: it has its own service, port, database and login. The link to Sentinel is optional — without it, Alert works as a standalone dashboard.

## How it works

```mermaid
flowchart LR
    subgraph Sources["Where data comes from"]
        HP["Honeypot<br/>fake services"]
        F2B["fail2ban<br/>on machines (SSH)"]
        LAN["LAN scanner"]
        SVC["Service checks<br/>HTTP, TCP, ping, DNS"]
        EXT["Router, Pi-hole,<br/>reverse proxy"]
    end
    HP --> A
    F2B --> A
    LAN --> A
    SVC --> A
    EXT --> A
    A["Sentinel Alert<br/>port 5056"] --> DB[("alerts.db")]
    A -->|live, websocket| UI["Browser<br/>globe and tabs"]
    A -->|HTTPS, optional| S["Sentinel<br/>findings"]
    A -.->|optional| N["ntfy, Telegram,<br/>e-mail, MQTT…"]
```

1. The **honeypot** opens fake services (by default SSH on port 2222 and HTTP on 8080). Whoever connects to them is almost certainly a scanner or an attacker — a real user has no business there.
2. **Every hit** gets a location (country, coordinates, provider) and is stored in the database.
3. **SSH collection** connects to selected machines every 5 minutes and reads fail2ban bans and logged-in users.
4. The machine security picture (OS and its end of support, firewall, fail2ban, SSH, vulnerabilities) is not collected here any more: it is the **Security Center of Sentinel**, fed by the agents.
5. The **browser** receives new events live over a websocket — an arc appears on the globe within a second.
6. **To Sentinel** (if configured) every event goes as an agent report. Sentinel turns it into a finding.

### How it reports to Sentinel

In Sentinel, Alert behaves like an **agent**: it has its own name and token and sends reports to the same address agents use.

```mermaid
sequenceDiagram
    participant A as Sentinel Alert
    participant S as Sentinel
    loop every 60 s
        A->>S: heartbeat (status ok)
        S-->>A: 200 — node is online
    end
    Note over A: honeypot hit
    A->>S: event honeypot_hit, severity low
    S-->>A: 200 — a finding is created or confirmed
    Note over A: a service stopped responding
    A->>S: event service_monitor, status active
    Note over A: the service is back
    A->>S: event service_monitor, status ok
    Note over S: the finding is resolved
```

| What happened in Alert | What Sentinel receives |
|---|---|
| honeypot hit | `fail2ban_honeypot` — severity `hit_severity` (default low), for an unusual hit `notable_severity` (default medium) |
| fail2ban ban | `fail2ban` |
| service went down / came back | `service_monitor` — status active / ok |
| new, disconnected or returning device on the LAN | `port_security` |
| every 60 s | heartbeat — keeps the node online |

!!! info "What an unusual hit is"
    A plain connection or port scan is expected noise. It is **unusual** when what the attacker sent contains a typical command (e.g. `wget`, `chmod`, `/bin/sh`) or is longer than a greeting (over 200 characters). A bare protocol greeting (e.g. `SSH-2.0-…`) is not unusual. Commands and passwords from the SSH trap are stored in Alert and do not raise the severity. Connections from private addresses are not recorded at all, see [Traps](../admin/traps.md#honeypot).

## Installation

Alert is installed **as a package**. Add the package repository as described in [Installation](../admin/installation.md#1-add-the-package-repository).

```bash
sudo apt-get install sentinel-alert        # Debian / Ubuntu
sudo dnf install sentinel-alert            # RHEL and derivatives
```

Installation needs Python 3.11 or newer (Ubuntu 22.04 is not supported) and internet access — the package builds its own virtual environment with dependencies.

| Path | Content |
|---|---|
| `/opt/sentinel-alert/` | code and virtual environment (`venv/`) |
| `/usr/lib/systemd/system/sentinel-alert.service` | service; sets `SENTINEL_PATHS_DATA_DIR=/var/lib/sentinel-alert` |
| `/var/lib/sentinel-alert/` | data: `alerts.db` database, service settings, backups, GeoIP databases |
| `/etc/sentinel/sentinel-alert.conf` | configuration — **you create it** |

Data lives outside `/opt` so that a package upgrade does not overwrite it.

### Step by step

1. **Create the configuration** — the minimum is login (see [Login and roles](#login-and-roles)):

    ```ini
    # /etc/sentinel/sentinel-alert.conf
    [ldap]
    enabled = true
    host = ldap.example.com
    base_dn = dc=example,dc=com
    search_user_dn = ou=people
    bind_dn = cn=readonly,dc=example,dc=com
    bind_password = env:ALERT_LDAP_PASSWORD
    admins = jdoe

    [scanner]
    ssh_key = /etc/sentinel/alert_id_ed25519
    ```

2. **Create an SSH key** if you want SSH collection, the machine scan, the router or the proxy:

    ```bash
    sudo ssh-keygen -t ed25519 -N '' -f /etc/sentinel/alert_id_ed25519
    sudo ssh-copy-id -i /etc/sentinel/alert_id_ed25519.pub root@192.0.2.10
    ```

3. **Start the service:**

    ```bash
    sudo systemctl enable --now sentinel-alert
    curl -s http://127.0.0.1:5056/healthz      # {"status": "ok"}
    ```

4. **Open** `http://<machine>:5056/` and log in.

!!! tip "Attacker locations"
    For accurate locations without depending on the internet, download the free `GeoLite2-City.mmdb` (and optionally `GeoLite2-ASN.mmdb`) from MaxMind and put them in `/var/lib/sentinel-alert/`. Location and ISP come **only** from these local databases; no address is sent anywhere for them. Without them attackers and users show as "Unknown". After you add the files and restart, a background task fills in the missing location and ISP of stored records from the databases.

    **Without a MaxMind account:** the free *DB-IP Lite* databases (City and ASN, `.mmdb`, monthly, licence CC BY 4.0) from `download.db-ip.com/free/` work as a drop-in; save them under the names `GeoLite2-City.mmdb` and `GeoLite2-ASN.mmdb`. Since Alert 2026.12.085 the provider database may also be named `dbip-asn.mmdb`; it is used when `GeoLite2-ASN.mmdb` is missing. Their licence requires attribution: *IP Geolocation by DB-IP* (https://db-ip.com); Alert shows it under the globe by itself. Alert reports a finding when the City file is missing or either file is older than 60 days; replace the file and restart Alert, and the finding closes by itself.

    **Since Alert 2026.12.087 `dbip-asn.mmdb` refreshes itself**, about 5 MB once a month from `download.db-ip.com`; the new file is used without a restart and any failure keeps the old one. `asn_refresh = false` in the `[geoip]` section turns it off. This is only for a file of that name, and only when `GeoLite2-ASN.mmdb` is missing. **Since Alert 2026.12.088 the city database does the same** when `GeoLite2-City.mmdb` holds the DB-IP one (about 60 MB a month, `city_refresh = false` turns it off; three times the size of the file must be free on the disk). **Nothing downloads the files from MaxMind for you**: replace them about once a month, by hand or with your own scheduled job. The age is the time of change of the file, so a copy that keeps the old time counts as old. The finding calls every file GeoLite2: `city` is the location, `asn` the provider, also when it is the DB-IP one. A missing provider database is not reported; the ISP is just "Unknown".

### Connecting to Sentinel

1. In Sentinel, open **Machines → Manage Agents** → **Alert Nodes** tab → **Register**. Enter a name starting with `sentinel-alert` (e.g. `sentinel-alert-lab`) and optionally the address of Alert's web UI. Sentinel prints a token (only a superadmin sees it).
2. Add to Alert's configuration:

    ```ini
    [sentinel]
    url = https://sentinel.example.com/api/v1/agent/ingest
    token = <token from step 1>
    hostname = sentinel-alert-lab
    ```

3. Restart Alert: `sudo systemctl restart sentinel-alert`.
4. Verify: in Alert, **Settings → TEST SENTINEL** prints `✓ Connected`; in Sentinel the node in the Alert Nodes tab is **online**.

!!! warning "The URL is the full ingest address"
    `url` must end with `/api/v1/agent/ingest` — Alert posts to exactly the address given and adds nothing. The name (`hostname`) must exactly match the name under which you registered the node in Sentinel.

Every report of the bridge carries one event and `"partial": true`, so Sentinel does not close earlier findings of the node just because the next report (heartbeat, ban) does not mention them.

### Alerts, exceptions and the audit log

- The settings window sends a test message through every alert channel and shows the last result of each; a failing channel is written to the log.
- With alerting on, a watched service pushes after three failed checks in a row, when it is back, and when its certificate has under 14 days left (switch per service). A port never seen before on a known device pushes and becomes a finding in Sentinel.
- *Never block* on the MikroTik tab keeps a list of exceptions; unblocking asks first.
- The audit log is kept for 365 days (`[db] audit_retention_days`, 0 = for ever); records of unblocks stay.
- Without `[auth] secret` the generated key is kept in `data/auth-secret`, so a restart signs nobody out.

!!! warning "Before upgrading to 2026.12.095: MISP"
    Values of the MISP feed written with a mask or a port (`192.0.2.0/24`, `address|port`) are matched from this version on, so more addresses can count as known bad. With `[threat] intel_autoblock` on (home mode, router blocking) they are also blocked on the router: check what your MISP feed holds.

## Configuration

Everything is in one file, `/etc/sentinel/sentinel-alert.conf` (INI format). Set a different path with the `SENTINEL_CONF` variable. Changes take effect **after a service restart**.

!!! tip "Two useful tricks"
    - **Secrets outside the file:** the value `env:NAME` is read from an environment variable (e.g. `password = env:ALERT_PASS`).
    - **Override by variable:** `SENTINEL_<SECTION>_<KEY>` takes precedence over the file (e.g. `SENTINEL_SERVER_PORT=5057`).

### Basics

| Section | Key | Default | Meaning |
|---|---|---|---|
| `[server]` | `host` | `0.0.0.0` | address the web UI listens on |
| | `port` | `5056` | web UI port |
| `[mode]` | `type` | `home` | `home` or `work` — see [Home and work mode](#home-and-work-mode) |
| | `ips_file` | — | (work) file with blocked addresses, drawn on the globe |
| | `who_file` | — | (work) CSV list of users: `name, department, ip, note` |
| | `cluster_order` | — | (work) order of groups for logged-in user colours, e.g. `a,b,c` |
| `[home]` | `lat`, `lon` | `0` | "home" location on the globe; `0` = detect from public IP |
| `[home]` | `lookup` | `true` | `false` = never ask api.ipify.org / ifconfig.co for this network's public address at start; with `ip` set they are not asked anyway |
| `[paths]` | `data_dir` | `data/` next to the code | where to store data; the package sets `/var/lib/sentinel-alert` |
| `[db]` | `retention_days` | `90` | how long to keep attacks and bans |
| | `backup_dir` | `<data>/backups` | where to store the daily backups (04:00, the last 7 of each kind): the database `alerts-*.db` and `alerts-data-*.tar.gz` with the settings files (services, playbooks, network, map and others; mode 600), or one [encrypted archive](#encrypted-backups). The SSH host key is not included. `backup_rsync_target` copies both. The packaged service writes only where its sandbox allows: a directory outside the data directory gets a drop-in on install and upgrade; after changing it, reinstall the package or add `ReadWritePaths=<dir>` with `systemctl edit sentinel-alert` and restart |

### Login

| Section | Key | Default | Meaning |
|---|---|---|---|
| `[ldap]` | `enabled` | off | log in via LDAP |
| | `host` | — | server (`ldap://` / `ldaps://` may be given directly) |
| | `port` | `389` | port |
| | `use_ssl` | off | LDAPS |
| | `base_dn`, `search_user_dn` | — | where to look for users |
| | `user_login_attr` | `uid` | attribute holding the name (`sAMAccountName` for AD) |
| | `bind_dn`, `bind_password` | — | service account used to look up the user |
| | `admins` | — | comma-separated names with admin rights |
| | `viewers` | — | comma-separated names of viewers |
| | `default_role` | — | `viewer` = every directory account with the right password may read (the behaviour before 2026.12.081); otherwise an account in neither list gets no access |
| | `role_request_contact` | — | e-mail or URL offered on the page such an account sees |
| `[auth]` | `username`, `password` | `admin` / `admin` | emergency local account (admin) — localhost only |
| | `viewer_username`, `viewer_password` | — | emergency local viewer — localhost only |
| | `secret` | generated | key for signing logins; when not set it is generated once and kept in `data/auth-secret` |
| | `totp_secret` | — | two-factor authentication of the local admin (set in the UI); a code is accepted once (2026.12.082), for another action wait for the next one |
| | `totp_ldap` | off | `true` = the code is asked also from administrators who sign in with an LDAP password; all share the one secret. Switching 2FA on in the UI sets it; where 2FA was on before 2026.12.085, set it yourself |
| | `api_token` | — | token for read access via the API and for the inbound webhook |
| | `webhook_token` | — | own token of the incoming webhook (`X-API-Token`); while empty the `api_token` writes there too |
| | `trust_proxy_header` | — | header from a reverse proxy carrying the logged-in user (e.g. `X-Forwarded-User`) |
| | `api_rate_limit` | `0` | limit of `/api/` requests per minute from one address (`0` = no limit) |

### Data sources

| Section | Key | Default | Meaning |
|---|---|---|---|
| `[honeypot]` | `ssh_port`, `http_port` | `2222`, `8080` | ports of the fake services |
| | `enabled` | `true` | `false` = no honeypot: no port is opened, its service ends and its silence is not reported |
| | `extra_services` | — | more fake services: `ftp,telnet,smtp,rdp,smb,vnc,mysql,redis,minecraft` (ports 21, 23, 25, 3389, 445, 5900, 3306, 6379, 25565); the MySQL login name is recorded; the new ones show grey ("other") on the globe |
| | `ssh_capture` | off | real SSH handshake with an emulated shell on `ssh_port`: records the login and every typed command (never executed; answers come from a fixed table). Needs `asyncssh`; without it the port keeps the banner mode |
| | `notice`, `notice_share` | —, `50` | optional text (up to 300 characters, plain) shown to the SSH trap sessions after the login banner and in `cat /etc/motd`, for example "This system is monitored. Unauthorised access is recorded." `notice_share` percent of the sessions see it, the rest is the control group; every recorded session carries `notice=yes` or `notice=no`, so you can compare whether the attacker behaved differently. Needs `ssh_capture`. The text never contains a link or an address and nothing is sent anywhere; it is an experiment, not a protection |
| `[collector]` | `enabled` | `true` | `false` = no collection of fail2ban and logged-in users over SSH |
| | `ssh_user` | `root` | SSH user |
| | `hosts_file` | `/etc/hosts` | where machines come from (for collection) |
| | `monitor_hosts` | — | explicit list of machines; empty = all from `hosts_file` |
| | `exclude_hosts` | — | machines collection never connects to |
| `[scanner]` | `enabled` | `false` | local network scanner (Local Network tab) |
| | `ssh_key` | `conf/id_ed25519` next to the code | SSH key for collection, scan, router and proxy — **set it for the package** |
| `[mikrotik]` | `ssh_key` | the `[scanner]` key | own key for the router only (2026.12.068), so that the router account does not share the key that logs in to servers |
| `[proxy]` | `server` | — | machine with the reverse proxy (nginx stream); empty = Proxy tab off |
| | `ssh_user` | `root` | SSH user |
| | `log_files` | `/var/log/nginx/proxy_public.log,…` | proxy logs that are read |
| `[server]` | `host`, `ssl_cert`, `ssl_key` | `0.0.0.0` (`127.0.0.1` without a config file) | address or interface name of the web interface; both `ssl_*` set = HTTPS (make a certificate with `sentinel-alert-tls`) |
| `[honeypot]` | `host` | `0.0.0.0` | addresses or interface names (comma-separated) the honeypot listens on |
| `[pihole]` | `hosts` | — | comma-separated Pi-hole v6 servers; empty = off |
| | `primary`, `password` | — | main instance and API password |
| | `verify_tls` (`true`), `ca_bundle` | — | the Pi-hole certificate is verified; `ca_bundle` = its certificate or CA, `verify_tls = false` only for a self-signed one (Pi-hole's default certificate is issued for `pi.hole`, so against an IP address it cannot verify) |
| `[mikrotik]` | `host` | — | RouterOS router; empty = off. A block that could not reach the router waits in a queue (`data/block_queue.json`, up to 500, one day) and is sent when the router answers again |
| | `ssh_user` | `sentinel-user` | SSH user on the router |
| | `auto_block` | `false` | block attackers automatically (home mode only) |
| | `auto_block_threshold` | `3` | after how many honeypot hits from one address within 24 hours to block (a fail2ban ban blocks at once) |
| | `short_block_seconds` | `3600` | how long an address is blocked that sent only sessions a web page can cause in a visitor's browser (60 to 86400), see [Blocking on the router](alert-router.md#what-gets-onto-the-list-and-for-how-long) |
| | `honeypot_block_days` | `365` | for how many days to block an address caught by the honeypot |
| | `escalation` | — | escalating automatic blocks, e.g. `1d,1w,4w`: an address that comes back after its block expired gets the next, longer step (the last repeats; forgotten after a year). Empty = one week as before. Does not apply to honeypot hits |
| | `auto_block_ignore` | — | networks that are never blocked, e.g. `192.0.2.0/24, 198.51.100.7` |
| | `geo_block_countries`, `geo_block_asns` | — | an attacker from these countries (`CN, RU`) or ASNs (`AS64496`) is blocked on the first hit for 4 weeks; needs GeoLite2 |
| | `geo_allow_countries`, `geo_allow_asns` | — | exceptions that win over the two lists above (`auto_block_ignore` still wins over everything) |
| `[threat]` | `blocks_ips_file` | — | file with blocked addresses to draw on the globe |
| | `intel_enabled` | `false` | download public lists of known attackers |
| | `intel_autoblock` | `false` | block known attackers on the router (requires `auto_block`) |

### Outputs

| Section | Key | Default | Meaning |
|---|---|---|---|
| `[sentinel]` | `url`, `token`, `hostname`, `public_url` | — | connection to Sentinel (see above); empty `url` = no reports; `public_url` = the address of the Sentinel web as the browser sees it (for the “Findings in Sentinel” link) |
| `[sso]` | `enabled`, `secret` | off | single sign-on from Sentinel (*Open Alert* in its user menu): `/sso` accepts a signed one-time ticket (60 s, accepted once); the secret (32+ characters) must be the same as `sso.secret` in Sentinel; admin there = admin here, others viewer. The same secret opens [the globe for the application on the phone](#the-globe-and-numbers-for-the-phone) |
| | `hit_severity` | `low` | severity of an ordinary honeypot hit |
| | `notable_severity` | `medium` | severity of an unusual hit |
| | `ca_bundle` | — | certificate of Sentinel's own certificate authority |
| `[alerts]` | `enabled` | `false` | Alert's own notifications (new device, device offline, watched address, sudden attack spike) |
| | `ntfy_url`, `telegram_token`, `telegram_chat`, `slack_webhook`, `discord_webhook`, `rocketchat_webhook` | — | notification channels |
| | `smtp_host`, `smtp_port` (`587`), `smtp_user`, `smtp_pass`, `smtp_to` | — | e-mail |
| | `smtp_ca` | — | certificate (PEM) of an own authority of the mail server; the certificate is always checked, port 465 = TLS from the start |
| | `syslog_host`, `syslog_port` (`514`) | — | forwarding to syslog |
| `[mqtt]` | `host`, `port` (`1883`), `user`, `password`, `prefix` (`sentinel`) | — | metrics for Home Assistant |
| `[siem]` | `url`, `index` (`sentinel-attacks`), `user`, `password` | — | export of attacks to OpenSearch / Elasticsearch |
| | `verify_tls` (`true`), `ca_bundle` | — | the server certificate is verified; `ca_bundle` for a private CA, `verify_tls = false` only for a self-signed one |
| `[integrations]` | `abuseipdb_key`, `virustotal_key`, `shodan_key`, `greynoise_key`, `misp_url`, `misp_key` | — | keys for looking up information about an address; the first four are also used by the [address audit](alert-router.md#address-audit) of Sentinel |

!!! warning "`[collector] enabled = false` does not turn off all SSH"
    It turns off only the collection of fail2ban and logged-in users. To restrict SSH completely, point `hosts_file` at a file listing only the machines Alert is allowed to reach.

## Everyday use

### Login and roles

```mermaid
flowchart LR
    U["Name + password"] --> L{"local account<br/>from config?"}
    L -->|yes, directly from localhost<br/>and password is not admin| OK["logged in"]
    L -->|no| LD{"LDAP"}
    LD -->|in admins| AD["admin"]
    LD -->|others| NO["no access:<br/>ask for a role"]
    LD -->|failed| X["error 401"]
```

- **Normal login is via LDAP, and only an assigned role gives access.** Whoever is in `[ldap] admins` is an admin, whoever is in `[ldap] viewers` is a viewer. Any other directory account with the right password sees only a page asking it to contact the superadmin for a role (`role_request_contact`), unless `default_role = viewer`. **Before upgrading to 2026.12.081** add everybody who should keep read access to `viewers`. Viewers sign in once again after the upgrade; a role removed from the configuration ends running sessions after the restart. Local `[auth]` accounts and single sign-on are not affected.
- **Local accounts** from `[auth]` are **emergency only**: they work only when connecting directly from localhost (e.g. over an SSH tunnel `ssh -L 5056:127.0.0.1:5056 machine`). They do not work through a reverse proxy. The password `admin` is always rejected.
- **A login lasts 7 days.** After 5 failed attempts in a minute from one address, further attempts are refused for a minute.
- **The API login address** is `POST /api/login` with a JSON body `{"username": "…", "password": "…"}`.

| Role | May |
|---|---|
| not logged in | nothing, only the login window |
| viewer | see all tabs and the report, change nothing; the database, backups and the full configuration are for admins |
| admin | additionally change things: block on the router, edit settings, add and delete services, delete records |
| API token (`api_token`) | read-only via the API (`X-API-Token` or `?token=`) |

!!! info "Services only after login"
    `/api/services/*` (service checks) returns 401 without login. Viewers and the token may read; only an admin may change things (add or delete a service).

### Themes

The interface uses the same themes as Sentinel: auto (follows the system), dark, light, midnight, terminal, sepia and contrast, plus a custom accent colour (**Settings**). The globe stays dark in every theme.

### Tabs

| Tab | What it shows | When it is visible |
|---|---|---|
| **THREAT MAP** | globe with attacks and bans, 24 h statistics, top attackers and countries, logged-in users, system log, attack history | logged in |
| **PROXY MONITOR** | traffic through the reverse proxy: throughput, top domains, live feed, attacks | logged in, `[proxy] server`, home mode |
| **LOCAL NETWORK** | devices on the LAN, network topology, router (address lists, rules, manual block) | logged in, `scanner.enabled` or `mikrotik.host`, home mode |
| **SERVICES** | checks of websites and services with availability history | logged in, home mode |
| **PIHOLE** | DNS statistics from Pi-hole: queries, blocked domains, timeline | logged in, `pihole.hosts`, home mode |

After login the header has the buttons **SETTINGS** (settings, home mode only), **DB** (viewer of the attacks, bans, devices, users and audit tables) and **REPORT** (summary of the last 24 hours).

### The globe

| Control | What it does |
|---|---|
| drag | rotate the globe |
| scroll wheel | zoom in / out |
| click an arc or point | attack card: address, country, provider, port, protocol |
| `/?solo=globe` | the globe alone, full screen (e.g. for a wall display) |

A fresh attack is bright and thick and fades over 24 hours. An attacker already blocked on the router has a label instead of the "block" button. If an address keeps attacking more than a minute after being blocked, the warning **"⚠ útočí i po blokaci"** ("still attacking after block") appears — the router rule does not drop it for that traffic.

### The globe and numbers for the phone

Alert 2026.12.090 or newer can show its globe and numbers in the application of Sentinel on a phone. The phone never signs in to Alert itself, everything goes through Sentinel:

- **The globe** needs `[sso]` with the same secret as in Sentinel, and `alert_url` there that the phone can reach. Sentinel issues a ticket that works once, also over a restart of Alert. The session lasts 30 minutes and can only read the globe, whatever role the person has. The certificate of Alert must be one the phone trusts.
- **The numbers** (attackers, countries, networks, trends, honeypot, devices) are read by Sentinel with the `service_token` of `[mikrotik]`, which it has as `aegis_blocking.service_token`. Passwords attackers tried are never sent.

On the phone the small window shows only the globe and the source of its data; the buttons and the legend come with the whole screen (Alert 2026.12.091).

Accounts and API keys limited to some machines get neither.

When an account is removed, disabled or gets other permissions in Sentinel, Sentinel ends its sessions in Alert, also those of its API keys, and Alert refuses a ticket issued before that. When Alert does not answer, Sentinel repeats the request for up to 8 hours, also after a restart. How the app shows it all: [The Alert tab](app.md#the-alert-tab).

### Home and work mode

| | `home` (default) | `work` |
|---|---|---|
| Proxy, Local Network, Services, Pi-hole | yes (as configured) | hidden |
| Settings in the UI | yes | hidden (edit the file) |
| Logged-in users | own collection over SSH | from the shared database, grouped |
| Automatic blocking on the router | yes (if enabled) | never |

**Logged-in users:** in home mode Alert checks the active SSH sessions on itself and on the collection machines every minute and shows only those from public addresses. In work mode with `who_file`, its own collection is turned off and the logged-in users table is filled by an **external collector** (your script writing into the `active_users` table in `alerts.db`). Each session carries a group (e.g. cluster A, cluster B). The users panel groups them — each group has a name, a coloured dot and a count, and the arcs on the globe use the same colour. Colours are assigned by `cluster_order`; a group not on the list gets a neutral "other". The group name is always printed, so identity never rests on colour alone.

### Service checks

| Type | What it checks |
|---|---|
| HTTP / HTTPS | status code, optionally text on the page, response time, certificate validity |
| TCP | that the port on the machine is open |
| Ping | that the machine responds |
| DNS | name resolution, optionally against a given DNS server |
| Heartbeat | reverse check — your script calls `POST /api/heartbeat/<id>` itself with the `X-Heartbeat-Token` header (the service detail shows the token to admins) |

Checks run every 5 minutes (the interval can be changed in the tab). A state change (down / up) goes to Sentinel, also one that happened while Alert was off: it is announced after the start.

- **Pausing a service.** Set `"enabled": false` at the service in `services.json` in the data directory. The service is shown as **paused**: it is not checked, not counted and not announced. A restart is not needed.
- **Heartbeat after a restart.** Alert remembers the last report of a heartbeat service. After a start it waits one and a half times its interval before it says that the service does not report, so a restart of Alert causes no false alarm.

### Blocking on the router

A manual block adds the address to the `blocked_ips` list on a RouterOS router; the dropping itself is done by a rule that must exist on the router. With `auto_block = true` Alert blocks by itself: an address from a fail2ban ban at once, a honeypot attacker after `auto_block_threshold` hits. Automatically blocked honeypot addresses stay on the list for `honeypot_block_days` days, others for a week. Networks in `auto_block_ignore` are never blocked — not even manually. Router setup, account rights, verification and troubleshooting are on [Blocking on the MikroTik router](alert-router.md). An address that sent only sessions a web page can cause in a visitor's browser gets a [short block](alert-router.md#what-gets-onto-the-list-and-for-how-long).

!!! warning "The webhook never blocks"
    The inbound webhook (`POST /api/webhook` with the token in `X-API-Token`) can write a log line and draw an attack on the globe. It never triggers automatic blocking — someone holding only a read token must not be able to get an arbitrary address blocked.

An automatic block is remembered for an hour, so an address that attacks again later is blocked again. An address you unblock by hand stays unblocked until Alert restarts. A block the router already has is not announced again. Fail2ban unban works only for monitored hosts.

Events from the inbound webhook never run the playbook action `block` (`notify` and `tag` run), and they do not get into the blocklist feed.

### Backups and restoring them

Every night at 04:00 Alert makes a consistent copy of the database (`alerts-*.db`) and an archive of the settings files (`alerts-data-*.tar.gz`: settings, playbooks, service lists; not the SSH key or the log) in `backup_dir` and keeps the last 7 of each. Right after that it **opens both copies the way a restore would** (an integrity check of the database, a readable archive with valid JSON). If a copy is unusable, Sentinel shows the finding *Alert data backup* with the reason; the finding closes after the next good backup. Nothing is checked until the first backup after Alert starts.

To restore the plain copies (there is no restore button, on purpose: replacing the database under a running process can damage it):

1. Stop Alert: `sudo systemctl stop sentinel-alert`.
2. Keep the current files: `sudo mv /var/lib/sentinel-alert/alerts.db /var/lib/sentinel-alert/alerts.db.old`.
3. Copy the chosen backup in its place: `sudo cp -p /var/lib/sentinel-alert/backups/alerts-<time>.db /var/lib/sentinel-alert/alerts.db` and give it the owner of the data directory. For the settings, unpack the archive over the data directory: `sudo tar -xzf alerts-data-<time>.tar.gz -C /var/lib/sentinel-alert/`.
4. Start Alert: `sudo systemctl start sentinel-alert`, log in and check the attack history. Delete `alerts.db.old` once you are sure.

#### Encrypted backups

With `[db] backup_public_key` Alert makes **one archive encrypted for that key** instead of the two plain copies. It also holds what those do not:
`sentinel-alert.conf`, the TLS and SSH keys, the CA certificates and the whole data directory (without the GeoIP databases). Only the private key opens it, and that one is kept by you,
outside the server. The settings window (tab Status) shows the fingerprint of the key and the files that are missing in the newest archive; the SSH host key of the separate trap belongs to
its own account and is always among them, the trap makes a new one.

1. Make the key: `sudo /opt/sentinel-alert/venv/bin/python3 /opt/sentinel-alert/backup_cli.py --new-key`. The private key is shown once: put it into your vault. The public key of Sentinel may be used
   here too: write it into `[db] backup_public_key` by hand.
2. Restart Alert, press **BACKUP DB** in the settings and check the file with the private key: `backup_cli.py --check FILE --identity KEYFILE`.
3. To restore, also on an empty machine with the package installed: stop Alert (`sudo systemctl stop sentinel-alert`), run
   `sudo /opt/sentinel-alert/venv/bin/python3 /opt/sentinel-alert/backup_cli.py --restore FILE --identity KEYFILE` (over an existing installation add `--replace`), read what it did not restore,
   install the package again so that it sets the access rights, start Alert and delete the private key from the machine.

When the archive cannot be encrypted, no backup is made and Sentinel shows the finding *Alert data backup*. How keys are changed and what the check can tell is the same as in
[Backups and Retention](../admin/backups.md#encrypting-backups).

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| Cannot log in with the local account | the local account works only directly from localhost and never with password `admin` | log in via LDAP, or over an SSH tunnel to `127.0.0.1:5056` with a changed password |
| LDAP login fails | wrong `base_dn` / `search_user_dn` / `user_login_attr`, or service account | `journalctl -u sentinel-alert` — messages `LDAP: uzivatel nenalezen` (user not found), `LDAP: vyhledani selhalo` (search failed), `LDAP: bind uzivatele neprosel` (user bind failed) |
| A logged-in user cannot change anything | a viewer (`[ldap] viewers` or `default_role`) | add the name to `admins` and restart |
| LDAP user sees only a page asking for a role | the name is in neither `[ldap] admins` nor `[ldap] viewers` | add it and restart (or `default_role = viewer`) |
| Everyone is logged out after a restart | `data/auth-secret` cannot be written or is lost and `[auth] secret` is not set | make the data directory writable, or set a fixed `secret` |
| Nothing on the globe | no attack yet, honeypot not running, or ports not reachable from outside | `curl -s http://127.0.0.1:5056/healthz`, check the firewall and forwarding of ports 2222 / 8080 |
| Attacks or users show location / ISP "Unknown" | `GeoLite2-City.mmdb` (location) or `GeoLite2-ASN.mmdb` (ISP) missing — there is no online lookup | put the files in `/var/lib/sentinel-alert/` and restart; missing data of stored records is filled in |
| TEST SENTINEL: `Unauthorized` | name or token does not match the registration in Sentinel | compare `hostname` and `token` with Alert Nodes in Sentinel |
| TEST SENTINEL: connection error | wrong `url` or certificate | `url` must end with `/api/v1/agent/ingest`; for your own CA set `ca_bundle` |
| Node offline in Sentinel | Alert is not running or not reporting | `systemctl status sentinel-alert`, look for `bridge: heartbeat` in the log |
| Failed root logins pile up on machines | collection or scan connects even where Alert's key is not authorised | `monitor_hosts` / `exclude_hosts`, `[collector] enabled = false`, `hosts_file` with allowed machines only |
| A tab is missing | the module is not configured, or work mode is on | see the [Tabs](#tabs) table |
| A settings change had no effect | configuration is read only at startup | `sudo systemctl restart sentinel-alert` |
| Router blocking "does not work" | the router lacks a rule dropping `blocked_ips` | add the rule; the "still attacking after block" warning confirms it |

```bash
journalctl -u sentinel-alert -f              # live log
systemctl status sentinel-alert              # service status
curl -s http://127.0.0.1:5056/healthz        # database, modules, host reachability test
```

Without login `/healthz` returns only the state (`ok` / `degraded`). Details — database, modules and the result of the reachability test of the configured router, proxy and Pi-hole — only after login. Since v2026.12.021 the whole interface is behind login; the public globe is gone.

### IOC export

In the settings window the button *⬇ IOC (CSV)* downloads the last 30 days. The API:

`GET /api/ioc?days=30&format=json|csv` (login required) lists what the honeypot saw: attacking public addresses (hits, protocols, first and last seen), TLS fingerprints (JA3), captured commands with their SHA-256 and the URLs inside them. Private addresses and those in `auto_block_ignore` are never exported. In CSV, values that a spreadsheet would run as a formula are prefixed with an apostrophe. Addresses with `browser-like` sessions only are left out, here and in the blocklist feed.

### Blocklist feed

The addresses the honeypot caught can be handed to other people as a blocklist, one key per recipient. Off by default:

```ini
[feed]
enabled = true
# an address leaves the list this many days after its last hit
ttl_days = 30
# kept with this many hits ...
min_hits = 3
# ... or this many different services (ssh, http, redis, ...)
min_services = 2
# requests per key per minute
rate_per_min = 30
cache_seconds = 300
```

Keys are created in the settings window (*System → Blocklist — recipients*) or with `POST /api/feed/tokens` (administrator; body `{"name": "...", "note": "..."}`). The key is shown **once**; only its SHA-256 hash is stored. `DELETE /api/feed/tokens/<id>` revokes it at once.

A recipient downloads, for example from cron:

```
curl -H "Authorization: Bearer <key>" https://<host>/feed/blocklist.txt
```

| Path | Content |
|---|---|
| `/feed/blocklist.txt` | one address per line (nftables, ipset, router address list) |
| `/feed/blocklist.csv`, `/feed/blocklist.json` | address, score, hits, first and last seen, services, ports, country, ISP |
| `/feed/fail2ban.txt` | the same list with a comment header and a fail2ban hint |

Filters in the query: `min_hits=`, `service=` (for example `telnet`) and `since=` (an ISO date, never older than `ttl_days`). `?token=<key>` works too, but the key then lands in the proxy logs, so prefer the header. Answers carry an `ETag` (`If-None-Match` gives 304), a recipient over `rate_per_min` gets 429.

Demo attacks generated by an administrator are not exported. The router's own list with all blocks is a separate thing with its own kind of key: [router page](alert-router.md#the-router-fetches-all-blocks-itself-experimental).

Only metadata leaves: **never** the captured payload (logins, passwords, commands). Private addresses and networks in `auto_block_ignore` are never exported. Every download and every failed attempt goes to the audit log (`feed_download`, `feed_auth_fail`; the key itself never does). The score is `hits + 10 × (services − 1)`.

Publish only `/feed/` on the internet (a reverse proxy that allows nothing else); the rest of the API stays on the local network.

## Decoy game

Attackers in the SSH trap (part of the sessions, `[honeypot] maze_share`) can find a "key recovery" program: a maze whose third level never ends. It also answers on the HTTP honeypot at `/recover`. Nothing is executed. On by default, `maze = false` switches it off. Sentinel gets a finding when somebody plays, and when the token of an agent's decoy file is used. All traps together, and how to test them: [Traps](../admin/traps.md).

With `[honeypot] decoy_secret` set, unsigned decoy tokens are not recognised. While some agents have no secret yet, `decoy_accept_unsigned = true` keeps accepting them. Without a secret nothing changes.

Since Alert 2026.12.098 (all off by default): `lure = true` shows the game to the same addresses where attackers look and makes it richer, `fake_gpu = true` lets the SSH trap pretend to have graphics cards, and `web_maze = true` puts a second, [web maze](../admin/traps.md#web-maze) for attack agents on the HTTP honeypot (`web_maze_hold` = minutes before a source in it is blocked). Details: [Traps](../admin/traps.md#maze).

## Trap evaluation {#trap-evaluation}

User menu → *Trap evaluation* (since Alert 2026.12.098; the Sentinel application reads it through `/api/phone/trap-eval`). It only reads the stored records, for 1, 7, 30 or 90 days.

- **Kinds of SSH sessions** with commands: script, likely human, likely AI agent, unknown. They are guesses from the shape of the typed commands (keystrokes are not timed); the rules are shown on the page.
- **Notice experiment** (`notice`): both groups, the first session of every address, Fisher's exact test and the number of sessions that obeyed the request in the notice. The start of the measurement is the time entered on the page, else `[honeypot] notice_since` (for example `2026-12-27T13:25`), else the time a changed notice text was first seen at start, else all records.
- **Decoy game:** how many addresses found it and played, how far they got.

A result is kept for 5 minutes; at most the newest 300000 SSH records are read.
