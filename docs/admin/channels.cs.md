# Kanály upozornění

Upozornění mají dvě úrovně:

- **Osobní** — každý admin si v Moje notifikace nastaví vlastní cíl (Home Assistant, e-mail) a filtry. Viz [Upozornění](../user/notifications.md).
- **Instanční** — kanály pro celý tým (Teams, Slack, webhook, MQTT). Nastavuje je správce v configu nebo v okně **Notifikace & Integrace**.

```mermaid
flowchart LR
    N["Nový nález"] --> P["osobní upozornění<br/>(filtry každého uživatele)"]
    N --> I["instanční kanály"]
    P --> HA["Home Assistant"]
    P --> M["e-mail (SMTP)"]
    I --> T["Teams<br/>(kanál podle druhu nálezu)"]
    I --> SL["Slack"]
    I --> W["webhook<br/>(podpis HMAC)"]
    I --> MQ["MQTT"]
```

## E-mail (SMTP)

SMTP server slouží osobním e-mailovým upozorněním.

```yaml
smtp:
  host: smtp.example.com
  port: 587
  user: sentinel@example.com
  pass: <heslo>
  from: sentinel@example.com
```

V okně Notifikace & Integrace → **SMTP server** je tlačítko pro test (jde na vaši adresu z Moje notifikace).

## Microsoft Teams

Každý druh nálezu může jít do jiného kanálu (adresa webhooku kanálu Teams):

```yaml
teams_channels:
  enabled: true
  SECURITY: https://example.webhook.office.com/…
  INFRA: https://example.webhook.office.com/…
  AGENT: https://example.webhook.office.com/…
```

Zpráva, kterou nejde odeslat, čeká až 24 hodin, viz [Nedoručené zprávy](../user/notifications.md#nedorucene-zpravy).

## Slack a obecný webhook

```yaml
slack:
  enabled: true
  webhook_url: https://hooks.slack.com/services/…
webhook:
  enabled: true
  url: https://hooks.example.com/sentinel
  secret: <tajemství>     # tělo podepsané HMAC-SHA256 v hlavičce X-Sentinel-Signature
```

## MQTT

```yaml
mqtt:
  enabled: true
  host: mqtt.example.com
  port: 1883
  user: sentinel
  pass: <heslo>
  topic_prefix: sentinel
```

### TLS

Spojení je nešifrované, dokud TLS nezapnete (Sentinel 2026.12.186 nebo novější). Do `mqtt:` doplňte:

```yaml
  port: 8883                                  # TLS port brokeru; port se sám nezmění
  tls: true                                   # výchozí false
  ca_file: /etc/sentinel/tls/mqtt-ca.pem      # vlastní CA; prázdné = autority systému
  tls_verify: true                            # výchozí true
```

Ověřuje se certifikát i jméno brokeru, nejnižší verze je TLS 1.2. Ověřování vypne jen `tls_verify: false` (bez uvozovek), pak se přijme jakýkoli certifikát, což nedoporučujeme. Když TLS nejde nastavit (například `ca_file` nelze přečíst), Sentinel se nepřipojí vůbec, na nešifrované spojení nikdy nepřejde; důvod je v logu. Po změně Sentinel restartujte.

## Denní souhrn

`notify_digest_hour: 8` — v kolik hodin odchází denní souhrn (0–23).

### Změny ze známého nasazení

Nasazení mění systémové soubory na mnoha strojích najednou a za každý chodila zpráva. Uveďte přihlášení, kterými se nasazuje, a jeho změny půjdou jen do přehledu a denního souhrnu:

```yaml
deployment_logins:
  - from: "192.0.2.10"          # adresa, ze které se nasazuje
    key: "SHA256:<43 znaků>"    # ssh-keygen -lf klic.pub
```

Změna je tichá, jen když všechna přihlášení přes SSH kolem ní (15 minut před, 2 minuty po) byla z této adresy tímto klíčem a nikdo jiný není přihlášen ve chvíli, kdy se změna zjistí. Vždy se hlásí: nový klíč roota, nový účet nebo účet, který získal UID 0, soubory běžných účtů (jejich klíče a crontaby), změna, u které není známý obsah nebo která nebyla zjištěna do deseti minut od předchozí kontroly, a vše kritické. Agenti starší než 2026.12.122 potřebné údaje neposílají, jejich změny se tedy hlásí vždy. Nález vznikne pokaždé.

Posuzují se jen přihlášení přes SSH: tichá je i změna, kterou v tu dobu udělala naplánovaná úloha nebo běžící program, a relace bez terminálu, která začala víc než 15 minut předem, nemusí být vidět. Kdo nemá žádný osobní cíl oznámení, denní souhrn nedostane; změna je pak jen v přehledu.

Kdo má tento klíč i adresu, může měnit systémové soubory beze zprávy. Uvádějte jen stroj, kterému věříte stejně jako těm hlídaným. Výchozí stav je prázdný: hlásí se vše.

## Příjem cizích alertů

Sentinel umí přijímat alerty z jiných systémů a dělat z nich nálezy:

```yaml
inbound_webhook:
  token: <náhodný řetězec>
```

| Zdroj | Adresa |
|---|---|
| obecný | `POST /api/inbound/webhook?token=<token>` |
| Grafana | `POST /api/inbound/grafana?token=<token>` |
| Alertmanager | `POST /api/inbound/alertmanager?token=<token>` |
| Zabbix | `POST /api/inbound/zabbix?token=<token>` |

Bez nastaveného tokenu je příjem **vypnutý** (požadavky skončí 401). Místo tokenu v adrese lze poslat podpis HMAC-SHA256 těla.

## Metriky a hlídání Sentinelu zvenku

```yaml
prometheus:
  enabled: true
  scrape_token: <token>          # GET /metrics?token=<token>
self_monitor:
  webhook_url: https://uptime.example.com/push/…   # Sentinel sem posílá svůj stav
  interval_seconds: 300
```

Stránka stavu služeb `/status` (HTML) a `/status.json` — od v2026.12.104 jen po přihlášení (pro monitoring s API klíčem v hlavičce `X-API-Key`).
