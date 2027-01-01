# The first hour

One path from an empty server to a first finding with a notification on your phone. It takes the shortest way at every step; the linked pages explain the choices.

```mermaid
flowchart LR
    S["1. Server"] --> L["2. Sign in"] --> A["3. One machine"] --> F["4. First finding"] --> N["5. Phone"]
```

You need a Linux machine for the server (Debian 12, Ubuntu 24.04, RHEL 9 or newer), one machine to watch and a phone. In the examples the server is `sentinel.example.org` and the watched machine `web-01`.

## 1. Install the server

Add the [package repository](../admin/installation.md#1-add-the-package-repository) and check the fingerprint of the key. Then:

```bash
sudo apt-get install sentinel-commander sentinel-docs     # Debian / Ubuntu
sudo dnf install sentinel-commander sentinel-docs         # RHEL
```

An agent does not send its token over plain HTTP to another machine, so turn HTTPS on from the start. With no certificate of your own yet, make a self-signed one:

```bash
sudo install -d -m 750 -o root -g sentinel-commander /etc/sentinel
sudo openssl req -x509 -newkey rsa:2048 -nodes -days 825 -subj "/CN=sentinel.example.org" \
  -addext "subjectAltName=DNS:sentinel.example.org" \
  -keyout /etc/sentinel/tls.key -out /etc/sentinel/tls.crt
sudo chgrp sentinel-commander /etc/sentinel/tls.key && sudo chmod 640 /etc/sentinel/tls.key
sudo install -m 640 -o root -g sentinel-commander /opt/sentinel-commander/config.yaml.example /etc/sentinel/config.yaml
sudoedit /etc/sentinel/config.yaml
```

In the copied sample set at least these, and change the keys that are already there instead of adding them a second time:

```yaml
web:
  port: 5050
  username: admin
  password: <strong-password>
  secret_key: <random string>    # python3 -c "import secrets; print(secrets.token_hex(32))"
https:
  enabled: true
  cert_file: /etc/sentinel/tls.crt
  key_file: /etc/sentinel/tls.key
```

```bash
sudo /opt/sentinel-commander/venv/bin/python -m sentinel --check-config
sudo systemctl enable --now sentinel-commander
```

## 2. Sign in

Open `https://sentinel.example.org:5050`. The browser warns about a self-signed certificate. Sign in with the account from `web.username`; it has the superadmin role.

## 3. Add one machine

1. In Sentinel open **Machines → Devices**, tab **Agents**, press **Register** and enter `web-01`. Copy the token.
2. Copy `/etc/sentinel/tls.crt` of the server to the machine as `/etc/sentinel/sentinel-ca.crt` (the certificate only, never the key).
3. Add the package repository on the machine too and install `sentinel-agent`.
4. Write `/etc/sentinel/agent_config.yaml`:

```yaml
sentinel_api:
  url: https://sentinel.example.org:5050/
  token: <token from step 1>
  hostname: web-01
  ca_bundle: /etc/sentinel/sentinel-ca.crt
checks:
  services:
    - {name: sshd, severity: CRITICAL}     # the unit is called ssh on Debian and Ubuntu
```

```bash
sudo python3 /opt/sentinel-agent/sentinel_agent.py --doctor    # configuration, connection, clock
sudo systemctl enable --now sentinel-agent
```

Within a minute `web-01` is **online** in the list of agents. More in [Deploying agents](../admin/agents.md).

## 4. The first finding

A new machine often has findings at once: waiting updates, a reboot needed, a full disk. To see the whole way on purpose, send a test finding:

```bash
sudo python3 /opt/sentinel-agent/sentinel_agent.py --test
```

Open **Findings → All incidents**, open the card and read it. Then press Enter on the machine: the agent reports that the problem is gone and the finding closes by itself.

## 5. A notification on the phone

The quickest way needs no server of your own:

1. Install the **ntfy** application on the phone and subscribe to a topic with a long random name.
2. In Sentinel open the user menu → **My notifications**. Enter the server `https://ntfy.sh` and the same topic.
3. Press **Send test**. The phone shows the message.
4. Under **What I receive** choose the categories and the minimum severity, then **Save**.

Everybody who knows the topic of a public ntfy server can read the messages, and they carry names of machines. For real operation use your own ntfy server or the [Sentinel application](../components/app.md) with the [notification service](../components/notify.md), which encrypts every message for your phone.

By default most categories send only critical findings, and the test finding above is a warning: the button **Send test** checks the way, the minimum severity decides what follows. See [Notifications](../user/notifications.md).

## What next

- [Safe defaults and what is off](../admin/safe-defaults.md)
- [Access and roles](../admin/access.md): accounts for other people
- [Backups and retention](../admin/backups.md): turn on scheduled backups
- [First steps](first-steps.md): a tour of the web interface
