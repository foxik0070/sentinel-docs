# Kanály upozornění

Upozornění mají dvě úrovně:

- **Osobní** — každý admin si v Moje notifikace nastaví vlastní cesty (aplikaci v telefonu, Home Assistant, e-mail, ntfy, svůj chat v Teams, webhook) a filtry. Viz [Upozornění](../user/notifications.md).
- **Instanční** — kanály pro celý tým (Teams, Slack, webhook, MQTT). Nastavuje je správce v configu nebo v okně **Notifikace & Integrace** (**Správa → Integrace**).

```mermaid
flowchart LR
    N["Nový nález"] --> P["osobní upozornění<br/>(filtry každého uživatele)"]
    N --> I["instanční kanály"]
    P --> APP["aplikace v telefonu<br/>(sentinel-notify)"]
    P --> HA["Home Assistant"]
    P --> M["e-mail (SMTP)"]
    P --> OWN["vlastní webhook, ntfy,<br/>chat v Teams"]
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

## Aplikace v telefonu

Zprávy do aplikace Sentinel nosí samostatná služba **sentinel-notify**. Obsah šifruje a podepisuje Sentinel pro každý telefon zvlášť, služba ho nepřečte ani nezmění. Vidí, kterému telefonu zpráva jde, kdy, jestli je naléhavá, a její zaokrouhlenou velikost. Cesta je vypnutá, dokud ji nenastavíte. Nastavení vidí jen **superadmin**.

1. Na stroji se službou vytvořte klíč zdroje: `sentinel-notify source add <jméno>`. Klíč se ukáže jen jednou.
2. V Sentinelu otevřete **Správa → Integrace**, okno **Notifikace & Integrace → Aplikace v telefonu**, vyplňte adresu služby a klíč zdroje, zapněte a uložte. Sentinel spojení hned ověří, znovu to udělá tlačítko **Ověřit spojení**.
3. Telefony si pak přidá každý sám, viz [Přidání telefonu](../user/notifications.md#pridani-telefonu).

Co pro nastavení platí:

- Adresa musí být `https://`, bez cesty, a nesmí vést do vnitřní sítě, pokud [její jméno nepovolíte](#stroje-ve-vnitrni-siti). Obyčejné `http://` je povolené jen pro službu na stejném stroji (`http://127.0.0.1:5058`). Certifikát se ověřuje vždy.
- Oba klíče jsou v databázi zašifrované a zpět se neukazují. Klíč, kterým se zprávy podepisují, si Sentinel vytvoří sám. Když se změní `SECRET_KEY` serveru, je potřeba vložit klíč zdroje znovu a znovu připojit všechny telefony.
- Jiná adresa nebo klíč jiného zdroje odpojí telefony všech uživatelů. Sentinel se předem zeptá.
- Když cestu vypnete, telefony v seznamu zůstanou, ale nic nedostávají a aplikace hlásí, že tento Sentinel mlčí.
- Cesta potřebuje knihovnu PyNaCl pro Python, balíček ji instaluje. Bez ní Sentinel běží jako obvykle a nastavení řekne, že knihovna chybí.

Jeden požadavek smí trvat nejvýš 15 sekund včetně hledání jména. Proxy z prostředí serveru se nepoužije. Když služba neodpovídá, Sentinel ji přestane používat a každou minutu to zkusí znovu; ostatní cesty se tím nezdrží. Stejně se chová, když služba 2 minuty odmítá požadavky pro jejich počet.

Každých 5 minut dá Sentinel službě vědět, že žije. Když to přestane, řekne služba telefonům sama, že tento Sentinel mlčí. Když služba 15 minut neodpovídá, otevře Sentinel nález (viz [Vlastní kontrola](self-check.md)); kritické nálezy jdou zatím záložní cestou. Stejný nález se objeví, když služba odpovídá, ale 15 minut odmítá všechny zprávy. Obvyklá příčina jsou hodiny serveru posunuté o víc než 5 minut.

Sentinel se podle chování telefonu neřídí: vypnutý telefon nepozná a záložní cestu kvůli němu nepoužije. Superadmin si na stejné záložce může otevřít **Statistiky**: jen počty a časy, viz [Statistiky](../components/notify.md#statistiky).

Telefony účtu, který byl zablokován, smazán nebo už nemá žádnou roli, se odpojí hned, když se to stalo v Sentinelu. Po změně seznamů v `config.yaml` to trvá až 10 minut. Účet odebraný jen v adresáři LDAP Sentinel nepozná: odeberte ho i ze seznamů v konfiguraci.

## Stroje ve vnitřní síti

Adresu webhooku, ntfy a Teams si zadává každý sám. Aby se přes Sentinel nikdo nedostal do vnitřní sítě, posílá jen na veřejné adresy přes `https://`. Vlastní stroje je potřeba vyjmenovat v `config.yaml`:

```yaml
notify_internal_hosts:
  - ntfy.example.org
  - mattermost.example.org
```

- Seznam platí pro všechny, také pro službu aplikace v telefonu a pro webhooky společných kanálů Teams. Povolená jsou jen přesně uvedená jména nebo adresy.
- Každý přihlášený, i viewer, pak může poslat zprávu na libovolný port a cestu uvedeného stroje, proto uvádějte jen stroje určené k příjmu zpráv. Potřebují certifikát, kterému server věří.
- Vnitřní adresa je i ta z `100.64.0.0/10` a vnitřní adresa IPv6 u jména, které má veřejnou adresu IPv4. Společný kanál Teams, který vede přes takový mezičlánek, je při dalším uložení potřeba uvést v seznamu.
- Po změně Sentinel restartujte.

**Home Assistant** má vlastní pravidlo, protože obvykle běží ve vnitřní síti a bez `https://`. Administrátor smí zadat jakoukoli adresu. Operátor a viewer, kterým chodí jen [zprávy od lidí](../user/notifications.md#zpravy-od-lidi), smějí použít jen stroj z vlastního seznamu, i když je veřejný:

```yaml
notify_ha_hosts:
  - homeassistant.example.org
```

- Dokud toto nastavení chybí, platí stroje z `notify_internal_hosts`, takže po aktualizaci nic nepřestane fungovat. Jakmile tam je, i prázdné (`notify_ha_hosts: []`), platí jen ono: svůj Home Assistant do něj zkopírujte a ze starého seznamu ho odeberte.
- Stroj uvedený jen v `notify_ha_hosts` není otevřený pro webhooky, ntfy ani Teams.
- Sentinel to kontroluje při ukládání a znovu před každou zprávou. Na odebraný stroj, nebo když se z administrátora stane operátor, přestanou zprávy hned chodit.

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

## Služby dne

Sentinel umí přečíst z tabulky Google, kdo má službu, a poslat tomu člověku kritické nálezy bez ohledu na jeho vlastní nastavení, viz [Služby dne](duty.md).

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

S `require_signed: true` v `inbound_webhook` (od 2026.12.203, výchozí vypnuto) musí mít každý požadavek podepsaný čas a jednorázové číslo, takže žádný nejde poslat znovu. Zapněte jen tehdy, když to vaši odesílatelé umějí: viz [referenci API](../dev/api.md#prijem-dat-a-prichozi-webhooky).

## Metriky a hlídání Sentinelu zvenku

```yaml
prometheus:
  enabled: true
  scrape_token: <token>          # GET /metrics?token=<token>
self_monitor:
  webhook_url: https://uptime.example.com/push/…   # Sentinel sem posílá svůj stav
  interval_seconds: 300
```

Pro vnější monitoring použijte `GET /api/v1/status` s API klíčem v hlavičce `X-API-Key`: jen počty nálezů a strojů. (Dřívější stavová stránka `/status` byla ve v2026.12.105 odstraněna.)
