# Notification channels

Notifications have two levels:

- **Personal** — every admin sets their own ways (the phone application, Home Assistant, e-mail, ntfy, their own Teams chat, a webhook) and filters in My notifications. See [Notifications](../user/notifications.md).
- **Instance-wide** — channels for the whole team (Teams, Slack, webhook, MQTT). The administrator sets them in the config or in the **Notifications & Integrations** window (**Administration → Integrations**).

```mermaid
flowchart LR
    N["New finding"] --> P["personal notifications<br/>(each user's filters)"]
    N --> I["instance channels"]
    P --> APP["phone application<br/>(sentinel-notify)"]
    P --> HA["Home Assistant"]
    P --> M["e-mail (SMTP)"]
    P --> OWN["own webhook, ntfy,<br/>Teams chat"]
    I --> T["Teams<br/>(channel by kind of finding)"]
    I --> SL["Slack"]
    I --> W["webhook<br/>(HMAC signature)"]
    I --> MQ["MQTT"]
```

## E-mail (SMTP)

The SMTP server is used for personal e-mail notifications.

```yaml
smtp:
  host: smtp.example.com
  port: 587
  user: sentinel@example.com
  pass: <password>
  from: sentinel@example.com
```

Notifications & Integrations → **SMTP server** has a test button (it goes to your address from My notifications).

## Phone application

Messages to the Sentinel application are carried by a separate service, [sentinel-notify](../components/notify.md). Sentinel encrypts and signs the content for each phone, so the service cannot read or change it. It sees which phone gets a message, when, whether it is urgent, and its rounded size. The way is off until you set it up. Only a **superadmin** sees these settings.

1. On the machine with the service create a source key: `sentinel-notify source add <name>`. The key is shown once.
2. In Sentinel open **Administration → Integrations**, the window **Notifications & Integrations → Phone application**, enter the address of the service and the source key, switch it on and save. Sentinel checks the connection at once; **Check the connection** repeats it.
3. Everybody then adds their own phones, see [Adding a phone](../user/notifications.md#adding-a-phone).

What applies to the settings:

- The address must be `https://`, without a path, and must not lead to an internal network, unless you [allow the host](#hosts-in-the-internal-network). Plain `http://` is allowed only for a service on the same machine (`http://127.0.0.1:5058`). The certificate is always verified.
- Both keys are stored encrypted in the database and are never shown again. The key that signs messages is made by Sentinel. If `SECRET_KEY` of the server changes, the source key has to be entered again and all phones connected again.
- Another address or a key of another source disconnects the phones of all users. Sentinel asks first.
- When you switch the way off, phones stay in the list but get nothing, and the application says that this Sentinel is silent.
- The way needs the Python library PyNaCl, which the package installs. Without it Sentinel runs as usual and the settings say that the library is missing.

One request may take 15 seconds at most, the lookup of the name included. A proxy from the environment of the server is not used. When the service does not answer, Sentinel stops using it and tries again every minute; other ways are not delayed. The same applies when the service refuses requests for their number for 2 minutes.

Every 5 minutes Sentinel tells the service that it is alive. When this stops, the service itself tells the phones that this Sentinel is silent. When the service does not answer for 15 minutes, Sentinel opens a finding (see [Self-check](self-check.md)); critical findings go the backup way meanwhile. The same finding appears when the service answers but has refused all messages for 15 minutes. The usual cause is a clock of the server that is more than 5 minutes off.

Sentinel does not act on what a phone does: a phone that is switched off is not noticed and the backup way is not used because of it. A superadmin can open **Statistics** on the same tab: counts and times only, see [Statistics](../components/notify.md#statistics).

Phones of an account that was blocked, deleted or has no role any more are disconnected at once when it is done in Sentinel. After a change of the lists in `config.yaml` it takes up to 10 minutes. An account removed only in the LDAP directory is not noticed: remove it from the lists in the configuration too.

## Hosts in the internal network

People enter the addresses of their webhook, ntfy and Teams themselves. So that nobody can reach the internal network through Sentinel, it sends only to public addresses over `https://`. Hosts of your own have to be listed in `config.yaml`:

```yaml
notify_internal_hosts:
  - ntfy.example.org
  - mattermost.example.org
```

- The list applies to everybody and to the service for the phone application and the webhooks of shared Teams channels too. Only the exact names or addresses in it are allowed.
- Everybody signed in, viewers too, can then send a message to any port and path of a listed host, so list only machines meant to receive messages. They need a certificate the server trusts.
- An internal address is also one from `100.64.0.0/10` and an internal IPv6 address of a name that has a public IPv4 address. A shared Teams channel that leads through such a relay has to be listed when you save it again.
- After a change restart Sentinel.

**Home Assistant** has its own rule, because it usually runs in the internal network and without `https://`. An administrator may enter any address. Operators and viewers, who get only [messages from people](../user/notifications.md#messages-from-people), may use only a host from a list of its own, a public one too:

```yaml
notify_ha_hosts:
  - homeassistant.example.org
```

- Without this setting the hosts of `notify_internal_hosts` count, so nothing stops working after the upgrade. Once it is there, even empty (`notify_ha_hosts: []`), only it counts: copy your Home Assistant into it and take it out of the old list.
- A host only in `notify_ha_hosts` is not opened for webhooks, ntfy or Teams.
- Sentinel checks it on saving and again before every message. A host you remove, or an administrator who becomes an operator, stops getting messages at once.

## Microsoft Teams

Each kind of finding can go to a different channel (Teams channel webhook address):

```yaml
teams_channels:
  enabled: true
  SECURITY: https://example.webhook.office.com/…
  INFRA: https://example.webhook.office.com/…
  AGENT: https://example.webhook.office.com/…
```

A message that cannot be sent waits for up to 24 hours, see [Messages that could not be delivered](../user/notifications.md#messages-that-could-not-be-delivered).

## Slack and generic webhook

```yaml
slack:
  enabled: true
  webhook_url: https://hooks.slack.com/services/…
webhook:
  enabled: true
  url: https://hooks.example.com/sentinel
  secret: <secret>        # body signed with HMAC-SHA256 in the X-Sentinel-Signature header
```

## MQTT

```yaml
mqtt:
  enabled: true
  host: mqtt.example.com
  port: 1883
  user: sentinel
  pass: <password>
  topic_prefix: sentinel
```

### TLS

The connection is plain unless you switch TLS on (Sentinel 2026.12.186 or newer). Add to `mqtt:`:

```yaml
  port: 8883                                  # the broker's TLS port; the port does not change by itself
  tls: true                                   # default false
  ca_file: /etc/sentinel/tls/mqtt-ca.pem      # your own CA; empty = the system's authorities
  tls_verify: true                            # default true
```

The broker's certificate and host name are verified, TLS 1.2 is the minimum. Only `tls_verify: false` (without quotes) switches the verification off and accepts any certificate, which is not recommended. When TLS cannot be set up (for example `ca_file` cannot be read), Sentinel does not connect at all, it never falls back to an unencrypted connection; the log says why. Restart Sentinel after the change.

## Duty of the day

Sentinel can read who is on duty from a Google table and send that person critical findings whatever their own settings say, see [Duty of the day](duty.md).

## Daily digest

`notify_digest_hour: 8` — the hour the daily digest is sent (0–23).

### Changes by a known deployment

A deployment changes system files on many machines at once, and each of them used to send a message. List the SSH logins of the deployment and its changes go to the overview and the daily digest instead:

```yaml
deployment_logins:
  - from: "192.0.2.10"          # address the deployment comes from
    key: "SHA256:<43 characters>"   # ssh-keygen -lf key.pub
```

The change is quiet only when every SSH login around it (15 minutes before, 2 minutes after) used this address and this key and nobody else is signed in when the change is noticed. Always announced: a new key of root, a new account or one that got UID 0, files of ordinary accounts (their keys and crontabs), a change whose content is not known or that was not noticed within ten minutes of the previous check, and anything critical. Agents older than 2026.12.122 do not state what is needed, so their changes are always announced. The finding is created every time.

Only SSH logins are examined: a change made at that time by a scheduled job or a running program is quiet too, and a session without a terminal that began more than 15 minutes earlier may not be seen. Whoever has no personal notification target gets no daily digest; the change is then only in the overview.

Whoever holds the key and the address can change system files without a message. List only a machine you trust as much as the monitored ones. The default is empty: everything is announced.

## Receiving foreign alerts

Sentinel can receive alerts from other systems and turn them into findings:

```yaml
inbound_webhook:
  token: <random string>
```

| Source | Address |
|---|---|
| generic | `POST /api/inbound/webhook?token=<token>` |
| Grafana | `POST /api/inbound/grafana?token=<token>` |
| Alertmanager | `POST /api/inbound/alertmanager?token=<token>` |
| Zabbix | `POST /api/inbound/zabbix?token=<token>` |

Without a token, receiving is **disabled** (requests end with 401). Instead of the token in the URL you can send an HMAC-SHA256 signature of the body.

With `require_signed: true` in `inbound_webhook` (from 2026.12.203, off by default) every request needs a signed time and one-time number, so none can be resent. Switch it on only when your senders can do that: see [API reference](../dev/api.md#ingest-and-inbound-webhooks).

## Metrics and watching Sentinel from outside

```yaml
prometheus:
  enabled: true
  scrape_token: <token>          # GET /metrics?token=<token>
self_monitor:
  webhook_url: https://uptime.example.com/push/…   # Sentinel posts its state here
  interval_seconds: 300
```

For outside monitoring use `GET /api/v1/status` with an API key in the `X-API-Key` header: numbers of findings and machines only. (The former status page `/status` was removed in v2026.12.105.)
