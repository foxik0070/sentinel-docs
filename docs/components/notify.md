# Notification service (sentinel-notify)

![notify](../assets/visuals/notify.webp)

**sentinel-notify** is a small service that carries notifications from Sentinel to the [Sentinel App](app.md) on a phone. The phone needs only the internet, no VPN, and Sentinel itself stays closed. The service stands between them and cannot read what it carries. It does not use Firebase or any other service of Google.

!!! info "Public package to come"
    sentinel-notify 2026.12.001 has no public package yet; it comes out together with version 2026.12.008 of the app. Sentinel 2026.12.196 or newer already supports it, and nothing changes until a superadmin sets it up.

```mermaid
flowchart LR
    S1["Sentinel"] -->|"HTTPS, source key<br/>encrypted content"| N["sentinel-notify"]
    S2["another Sentinel"] -->|"HTTPS, source key"| N
    N -->|"connection opened<br/>by the phone"| P1["phone A"]
    N --> P2["phone B"]
```

- **Strictly one way.** Messages go from Sentinel to the phone, nothing is sent back. Sentinel never learns whether you opened a message; about the phones it learns only [counts and times](#statistics).
- **Encrypted for each phone.** Sentinel encrypts the content with the key of that phone and signs it. The private key never leaves the phone. The app refuses a message with a wrong signature, for another phone or after its validity.
- **Several Sentinels** may use one service. Each has a key of its own and sees only its own phones.

## What the operator of the service sees

| Whoever runs the service sees | They do not see |
|---|---|
| names of the sources and the phones | the title and the text of a message |
| which source sends to which phone, when, whether it is urgent, how long it is valid and a rounded size | the machine a message is about and its severity (only urgent or not) |
| which messages belong to the same event | private keys; keys and pairing codes are stored only as fingerprints (SHA-256) |
| when a phone is connected and which messages wait for it | whether the person read a message or what they did with it |
| addresses of the clients, in the log of the proxy | the account in Sentinel the phone belongs to |
| numbers per phone and hour (delivered and how fast, expired, dropped, refused requests) and when a phone was last connected | which message a number stands for |

From this they can work out more: for example how long a finding was open, because the message about its end belongs to the same event, or who has a duty, because its days are sent again within 6 days.

- **They cannot** read, change or forge a message. The app shows only what its Sentinel has signed for this phone. A service that puts its own key in place of the key of a phone is caught by the comparison of the fingerprints, so do not skip it.
- **They can** delay or drop a message, and nobody would notice.
- **Whoever steals a source key** can list and delete the phones of that source, start pairings and say that Sentinel is alive. A message made with it is refused by the phones, because the signing key never leaves Sentinel.

A message is deleted once the phone has it, otherwise at the end of its validity (7 days at most). The log of the service holds no keys, no content and no addresses of clients.

## Statistics

The superadmin of Sentinel sees them in **Notifications & Integrations → Phone application → Statistics** (Sentinel Commander
2026.12.203 and sentinel-notify 2026.12.004 or newer): whether the service answers, the last successful send, and per phone and
in total who is connected or when they were last, waiting messages, delivered, expired and dropped messages in 24 hours and 7
days, median and worst delay, refused requests, and a chart by hour or day. Each Sentinel sees only its own phones.

The service keeps numbers per phone and hour for **8 days**, one time of the last connection per phone, and for a waiting message
when it took it. No history of single messages, no contents, keys or addresses. Sentinel stores none of this; it asks when the
window is open.

## What you need

| Part | Requirement |
|---|---|
| Sentinel Commander | 2026.12.196 or newer; it has to reach the service over HTTPS |
| Sentinel App | 2026.12.008 or newer |
| A machine for the service | best a container of its own: 1 CPU, 256 MB of memory, 2 GB of disk, no access to the inner network, Python 3.11 or newer (Debian 12, Ubuntu 24.04, RHEL 9 and newer) |
| An address phones reach from the internet | a domain name, a certificate Android trusts (such as Let's Encrypt) and a proxy such as nginx or Caddy |

!!! warning "Think about the backup way"
    When the network of the service is down, nothing is delivered. Sentinel also cannot tell that a phone is switched off or lost. For what must not be missed choose a backup in [My notifications](../user/notifications.md#2-which-way-it-goes) and do not rely on the phone alone.

## Installation

The package repository is set up once per machine, see [Installation](../admin/installation.md#1-add-the-package-repository). Then:

```bash
sudo apt install sentinel-notify             # or: sudo dnf install sentinel-notify
sudo sentinel-notify check-config
sudo systemctl enable --now sentinel-notify
sleep 2; curl -s http://127.0.0.1:5058/v1/health
```

You should see:

```text
The configuration is correct: 127.0.0.1:5058, data in /var/lib/sentinel-notify
{"ok": true}
```

The package builds its own Python environment (it needs access to PyPI), creates the user `sentinel-notify` and the configuration, and starts nothing by itself. The service does not run as root.

### Proxy

The service listens only on `127.0.0.1:5058`; a proxy with a certificate stands in front of it. Port 5058 must never be open to the internet, it has no TLS. The package brings examples for nginx and Caddy in `/opt/sentinel-notify/service/`.

With nginx on Debian or Ubuntu, once the name `notify.example.org` leads to the machine and ports 80 and 443 are open:

```bash
sudo apt install nginx certbot python3-certbot-nginx
sudo certbot certonly --nginx -d notify.example.org --deploy-hook "systemctl reload nginx"
sudo cp /opt/sentinel-notify/service/nginx.example.conf /etc/nginx/sites-available/sentinel-notify
sudo sed -i 's/notify\.example\.org/<your name>/' /etc/nginx/sites-available/sentinel-notify
sudo ln -s ../sites-available/sentinel-notify /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

On RHEL the file goes to `/etc/nginx/conf.d/sentinel-notify.conf`, and SELinux needs `sudo setsebool -P httpd_can_network_connect 1`. Caddy gets the certificate by itself.

From a computer **outside** your network `curl https://notify.example.org/v1/health` must then answer `{"ok": true}` without a warning about the certificate.

Any other proxy must:

- pass WebSocket on (`Upgrade` and `Connection`),
- keep a quiet connection open for more than 4 minutes (nginx: `proxy_read_timeout 10m`),
- allow a body of 2 MiB,
- send the address of the client in `X-Forwarded-For`.

When the proxy runs on another machine (here `192.0.2.10`, the service is on `192.0.2.20`):

1. In `/etc/sentinel-notify/notify.conf` set `listen = 192.0.2.20` and `trusted_proxies = 192.0.2.10`.
2. The unit allows only the machine itself. Run `sudo systemctl edit sentinel-notify` and write there the section `[Service]` and under it the line `IPAddressAllow=192.0.2.10`.
3. `sudo systemctl restart sentinel-notify`

The connection between them is not encrypted, so it must not leave a network you trust. Also block access from the container to the inner network in the firewall of its host.

### Connect Sentinel

1. On the machine with the service create a key for your Sentinel: `sudo sentinel-notify source add "Home"`. It is shown once. The service has to be started once before, otherwise the command says that the directory does not exist.
2. In Sentinel, as a superadmin, open **Notifications & Integrations → Phone application**, enter `https://notify.example.org` and the key, switch it on and save. Details are in [Notification channels](../admin/channels.md#phone-application).
3. Everybody then [adds their own phone](../user/notifications.md#adding-a-phone). **Send test** next to the phone sends the first message.

## Configuration

`/etc/sentinel-notify/notify.conf`:

| Setting | Default | Meaning |
|---|---|---|
| `listen`, `port` | `127.0.0.1`, `5058` | address for the proxy |
| `trusted_proxies` | `127.0.0.1, ::1` | who may tell the address of the client in `X-Forwarded-For`; addresses or networks separated by commas |
| `data_dir` | `/var/lib/sentinel-notify` | the only place the service writes to; for another one also set `ReadWritePaths` in the unit |

## Operation

### Sources

A source is one Sentinel that may send. Its key is made only on the machine with the service, never over the network:

```bash
sudo sentinel-notify source list            # --json for scripts (2026.12.003)
sudo sentinel-notify source rename "Home" "Office"   # 2026.12.003, key and phones stay
sudo sentinel-notify source revoke "Home"    # deletes the key, its phones and waiting messages
```

A source key can be bound to addresses (2026.12.002): `source add "Office" --from 192.0.2.0/24`, or `source from "Home" 203.0.113.7` for an existing one; `any` lifts it. A public `listen` address is refused, and with less than 100 MB of free disk no new messages are taken.

From 2026.12.002: `source revoke` asks first (`--yes` in scripts). When a key leaks, `sudo sentinel-notify source rotate "Home"` makes a new one, the phones stay; enter it in Sentinel, then check `device list` and remove phones you do not know with `device remove <id>`. `status` shows the size of the database, waiting messages and totals without identities.

### Backup and update

Everything is in `/var/lib/sentinel-notify/notify.db`. Without it every phone has to be paired again. A copy while the service runs (package `sqlite3`):

```bash
sudo -u sentinel-notify sqlite3 /var/lib/sentinel-notify/notify.db ".backup /var/lib/sentinel-notify/backup.db"
```

With 2026.12.002 the program does both itself: `sudo sentinel-notify backup /root/notify-backup.db`; to restore, stop the service, run `sudo sentinel-notify restore /root/notify-backup.db` and start it again.

To restore it stop the service, delete `notify.db`, `notify.db-wal` and `notify.db-shm`, copy the backup to `notify.db` (owner `sentinel-notify`, mode `0600`) and start the service. A phone deleted after the backup works again: delete it once more.

An update comes with the updates of the system and restarts the service when it was running. Waiting messages survive and phones connect again by themselves. Keep the copy of the database only for administrators: it holds the names of the phones and the encrypted messages that waited.

Removing the package stops the service and keeps the configuration and the data. Switch the way off in Sentinel first, otherwise it reports the service as broken.

### Limits

| Limit | Value |
|---|---|
| Phones of one source | 50 |
| Messages waiting for one phone | 500; the oldest one that is not urgent is dropped first, urgent ones are delivered first |
| Validity of a message | 7 days at most |
| Size of a message | 16 KiB encrypted |
| Requests with one key | 120 a minute |
| Requests of one address without a valid key | 10 a minute |
| Memory | 192 MB, then systemd restarts it; about 40 MB with 50 phones |

## Troubleshooting

| What you see | What to do |
|---|---|
| Sentinel refuses the address of the service | It must be `https://` without a path. When the name leads to an internal address, list it in [`notify_internal_hosts`](../admin/channels.md#hosts-in-the-internal-network) |
| Sentinel reports [`notify_app_down`](../admin/self-check.md) | Check the service, the proxy and the certificate, the source key, and the clock of the server (5 minutes off at most) |
| The service does not start | `journalctl -u sentinel-notify`, `sudo sentinel-notify check-config` |
| `the directory … does not exist` | Start the service once, systemd makes the directory |
| A monitoring check of `/v1/health` gets 401 | It must send GET, not HEAD |
| `belongs to root` | `sudo chown -R sentinel-notify: /var/lib/sentinel-notify` |
| Phones connect again every minute | The proxy closes quiet connections: `proxy_read_timeout 10m` |
| A phone cannot connect, `curl` works | The proxy does not pass `Upgrade` and `Connection` on |
| Many clients get 429 at once | The service sees the address of the proxy instead of theirs: check `trusted_proxies` and `X-Forwarded-For` |
| 502 from the proxy, the service runs | The proxy is on another machine and `IPAddressAllow` is missing |
| 401 | The key was revoked or copied wrong; a phone has to be paired again |
| 409 when pairing | 50 phones already, or 5 open pairings (wait 10 minutes) |
| The phone says that Sentinel is silent | That Sentinel stopped sending a sign of life: check it and its way to the internet |
| Notifications come late or not at all, the service runs | See [App: troubleshooting](app.md#troubleshooting) |
