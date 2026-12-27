# Notification channels

Notifications have two levels:

- **Personal** — every admin sets their own target (Home Assistant, e-mail) and filters in My notifications. See [Notifications](../user/notifications.md).
- **Instance-wide** — channels for the whole team (Teams, Slack, webhook, MQTT). The administrator sets them in the config or in the **Notifications & Integrations** window.

```mermaid
flowchart LR
    N["New finding"] --> P["personal notifications<br/>(each user's filters)"]
    N --> I["instance channels"]
    P --> HA["Home Assistant"]
    P --> M["e-mail (SMTP)"]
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

## Daily digest

`notify_digest_hour: 8` — the hour the daily digest is sent (0–23).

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

## Metrics and watching Sentinel from outside

```yaml
prometheus:
  enabled: true
  scrape_token: <token>          # GET /metrics?token=<token>
self_monitor:
  webhook_url: https://uptime.example.com/push/…   # Sentinel posts its state here
  interval_seconds: 300
```

Service status page `/status` (HTML) and `/status.json` — since v2026.12.104 only after login (for monitoring, with an API key in the `X-API-Key` header).
