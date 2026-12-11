# Sentinel Alert

Sentinel Alert je **samostatný webový přehled bezpečnosti sítě**. Na 3D glóbu ukazuje, odkud na vás právě někdo útočí, a vedle toho hlídá stroje v síti, služby, DNS a router. Co najde, umí poslat do Sentinelu jako nálezy.

!!! tip "Jednou větou"
    Sentinel hlídá **stroje zevnitř** (agent na každém stroji). Alert hlídá **síť zvenku** — kdo klepe na dveře, kdo je přihlášený, co se v síti objevilo nového.

## K čemu je

| Otázka | Kde na ni Alert odpoví |
|---|---|
| Kdo na mě teď útočí a odkud? | glóbus s oblouky útoků, žebříček zemí a útočníků |
| Co zachytila past (honeypot)? | historie útoků, detail každého zásahu |
| Koho zablokoval fail2ban? | bany na glóbu a v historii |
| Kdo je teď přihlášený přes SSH a odkud? | panel uživatelů |
| Mají moje stroje bezpečnostní aktualizace, firewall, zakázaný root přes SSH? | záložka Security Center |
| Co nového se objevilo v lokální síti? | záložka Local Network |
| Běží moje weby a služby? | záložka Services |

Alert je **nezávislý na Sentinelu**: má vlastní službu, port, databázi a přihlášení. Spojení se Sentinelem je volitelné — bez něj funguje jako samostatný dashboard.

## Jak funguje

```mermaid
flowchart LR
    subgraph Zdroje["Odkud bere data"]
        HP["Honeypot<br/>falešné služby"]
        F2B["fail2ban<br/>na strojích (SSH)"]
        FSC["Bezpečnostní sken<br/>strojů (SSH)"]
        LAN["Skener LAN"]
        SVC["Kontroly služeb<br/>HTTP, TCP, ping, DNS"]
        EXT["Router, Pi-hole,<br/>reverzní proxy"]
    end
    HP --> A
    F2B --> A
    FSC --> A
    LAN --> A
    SVC --> A
    EXT --> A
    A["Sentinel Alert<br/>port 5056"] --> DB[("alerts.db")]
    A -->|živě, websocket| UI["Prohlížeč<br/>glóbus a záložky"]
    A -->|HTTPS, volitelně| S["Sentinel<br/>nálezy"]
    A -.->|volitelně| N["ntfy, Telegram,<br/>e-mail, MQTT…"]
```

1. **Honeypot** otevře falešné služby (výchozí SSH na portu 2222 a HTTP na 8080). Kdo se na ně připojí, je skoro jistě skener nebo útočník — skutečný uživatel tam nemá co dělat.
2. **Každý zásah** dostane polohu (země, souřadnice, poskytovatel) a uloží se do databáze.
3. **Sběr přes SSH** se každých 5 minut připojí na vybrané stroje a přečte bany z fail2ban a přihlášené uživatele.
4. **Bezpečnostní sken** (Security Center) projde stroje ze souboru hostů a zjistí OS, jádro, čekající bezpečnostní aktualizace, firewall, fail2ban a nastavení SSH.
5. **Prohlížeč** dostává nové události živě přes websocket — oblouk na glóbu se objeví do sekundy.
6. **Do Sentinelu** (je-li nastavený) jde každá událost jako hlášení agenta. Sentinel z něj udělá nález.

### Jak hlásí do Sentinelu

Alert se v Sentinelu chová jako **agent**: má vlastní jméno a token a posílá hlášení na stejnou adresu jako agenti.

```mermaid
sequenceDiagram
    participant A as Sentinel Alert
    participant S as Sentinel
    loop každých 60 s
        A->>S: heartbeat (stav ok)
        S-->>A: 200 — uzel je online
    end
    Note over A: útok na honeypot
    A->>S: událost honeypot_hit, závažnost low
    S-->>A: 200 — vznikne nebo se potvrdí nález
    Note over A: služba přestala odpovídat
    A->>S: událost service_monitor, stav active
    Note over A: služba zase běží
    A->>S: událost service_monitor, stav ok
    Note over S: nález se vyřeší
```

| Co se v Alertu stalo | Co dostane Sentinel |
|---|---|
| zásah honeypotu | `fail2ban_honeypot` — závažnost `hit_severity` (výchozí low), u neobvyklého zásahu `notable_severity` (výchozí medium) |
| ban z fail2ban | `fail2ban` |
| služba spadla / naběhla | `service_monitor` — stav active / ok |
| nové, odpojené nebo vrácené zařízení v LAN | `port_security` |
| každých 60 s | heartbeat — drží uzel ve stavu online |

!!! info "Co je neobvyklý zásah"
    Běžné připojení nebo sken portu je očekávaný šum. **Neobvyklé** je, když útočník něco dokáže: zadá přihlašovací údaje, spustí příkaz (např. `wget`, `chmod`, `/bin/sh`), pošle delší obsah — nebo když zásah přijde z vaší vlastní sítě. Samotný pozdrav protokolu (např. `SSH-2.0-…`) neobvyklý není.

## Instalace

Alert se instaluje **balíčkem**. Repozitář balíčků přidáte podle [Instalace](../admin/installation.md#1-pridejte-repozitar-balicku).

```bash
sudo apt-get install sentinel-alert        # Debian / Ubuntu
sudo dnf install sentinel-alert            # RHEL a odvozené
```

Instalace potřebuje Python 3.9 nebo novější a přístup k internetu — balíček si sám postaví virtuální prostředí se závislostmi.

| Cesta | Obsah |
|---|---|
| `/opt/sentinel-alert/` | kód a virtuální prostředí (`venv/`) |
| `/usr/lib/systemd/system/sentinel-alert.service` | služba; nastavuje `SENTINEL_PATHS_DATA_DIR=/var/lib/sentinel-alert` |
| `/var/lib/sentinel-alert/` | data: databáze `alerts.db`, nastavení služeb, zálohy, GeoIP databáze |
| `/etc/sentinel/sentinel-alert.conf` | konfigurace — **vytvoříte ji sami** |

Data jsou mimo `/opt`, aby je aktualizace balíčku nepřepsala.

### Krok za krokem

1. **Vytvořte konfiguraci** — minimum je přihlašování (viz [Přihlášení a role](#prihlaseni-a-role)):

    ```ini
    # /etc/sentinel/sentinel-alert.conf
    [ldap]
    enabled = true
    host = ldap.example.com
    base_dn = dc=example,dc=com
    search_user_dn = ou=people
    bind_dn = cn=readonly,dc=example,dc=com
    bind_password = env:ALERT_LDAP_PASSWORD
    admins = jnovak

    [scanner]
    ssh_key = /etc/sentinel/alert_id_ed25519
    ```

2. **Vytvořte SSH klíč**, pokud budete chtít sběr přes SSH, sken strojů, router nebo proxy:

    ```bash
    sudo ssh-keygen -t ed25519 -N '' -f /etc/sentinel/alert_id_ed25519
    sudo ssh-copy-id -i /etc/sentinel/alert_id_ed25519.pub root@192.0.2.10
    ```

3. **Spusťte službu:**

    ```bash
    sudo systemctl enable --now sentinel-alert
    curl -s http://127.0.0.1:5056/healthz      # {"status": "ok"}
    ```

4. **Otevřete** `http://<stroj>:5056/` a přihlaste se.

!!! tip "Polohy útočníků"
    Pro přesné polohy bez závislosti na internetu stáhněte zdarma `GeoLite2-City.mmdb` (a volitelně `GeoLite2-ASN.mmdb`) od MaxMind a dejte je do `/var/lib/sentinel-alert/`. Poloha a ISP se zjišťují **jen** z těchto lokálních databází — Alert žádnou adresu neposílá externí službě. Bez nich se u útočníků i uživatelů zobrazí „Unknown“. Když soubory doplníte a službu restartujete, úloha na pozadí doplní chybějící polohu a ISP uložených záznamů z databází.

### Napojení na Sentinel

1. V Sentinelu otevřete okno **Správa sítě** → záložka **Alert Nodes** → **Registrovat**. Zadejte jméno začínající na `sentinel-alert` (např. `sentinel-alert-lab`) a volitelně adresu webu Alertu. Sentinel vypíše token (vidí ho jen superadmin).
2. Doplňte do konfigurace Alertu:

    ```ini
    [sentinel]
    url = https://sentinel.example.com/api/v1/agent/ingest
    token = <token z kroku 1>
    hostname = sentinel-alert-lab
    ```

3. Restartujte Alert: `sudo systemctl restart sentinel-alert`.
4. Ověřte: v Alertu **Settings → TEST SENTINEL** vypíše `✓ Connected`, v Sentinelu je uzel v záložce Alert Nodes **online**.

!!! warning "URL je celá adresa příjmu"
    `url` musí končit `/api/v1/agent/ingest` — Alert posílá přesně na zadanou adresu a nic nedoplňuje. Jméno (`hostname`) musí přesně odpovídat jménu, pod kterým jste uzel v Sentinelu registrovali.

Každé hlášení mostu nese jednu událost a `"partial": true`, takže Sentinel neuzavírá dřívější nálezy uzlu jen proto, že je další hlášení (heartbeat, ban) nezmiňuje.

## Konfigurace

Vše je v jednom souboru `/etc/sentinel/sentinel-alert.conf` (formát INI). Jinou cestu nastavíte proměnnou `SENTINEL_CONF`. Změny se projeví **po restartu služby**.

!!! tip "Dvě užitečné vychytávky"
    - **Tajemství mimo soubor:** hodnota `env:JMENO` se načte z proměnné prostředí (např. `password = env:ALERT_PASS`).
    - **Přepis proměnnou:** `SENTINEL_<SEKCE>_<KLÍČ>` má přednost před souborem (např. `SENTINEL_SERVER_PORT=5057`).

### Základ

| Sekce | Klíč | Výchozí | Význam |
|---|---|---|---|
| `[server]` | `host` | `0.0.0.0` | adresa, na které web poslouchá |
| | `port` | `5056` | port webu |
| `[mode]` | `type` | `home` | `home` nebo `work` — viz [Domácí a pracovní režim](#domaci-a-pracovni-rezim) |
| | `ips_file` | — | (work) soubor s blokovanými adresami, kreslí se na glóbus |
| | `who_file` | — | (work) CSV se seznamem uživatelů: `jméno, oddělení, ip, poznámka` |
| | `cluster_order` | — | (work) pořadí skupin pro barvy přihlášených uživatelů, např. `a,b,c` |
| `[home]` | `lat`, `lon` | `0` | poloha „domova“ na glóbu; `0` = zjistit z veřejné IP |
| `[paths]` | `data_dir` | `data/` vedle kódu | kam ukládat data; balíček nastavuje `/var/lib/sentinel-alert` |
| `[db]` | `retention_days` | `90` | jak dlouho držet útoky a bany |
| | `backup_dir` | `<data>/backups` | kam ukládat denní zálohy databáze |

### Přihlášení

| Sekce | Klíč | Výchozí | Význam |
|---|---|---|---|
| `[ldap]` | `enabled` | vypnuto | přihlašování přes LDAP |
| | `host` | — | server (`ldap://` / `ldaps://` lze uvést přímo) |
| | `port` | `389` | port |
| | `use_ssl` | vypnuto | LDAPS |
| | `base_dn`, `search_user_dn` | — | kde hledat uživatele |
| | `user_login_attr` | `uid` | atribut se jménem (pro AD `sAMAccountName`) |
| | `bind_dn`, `bind_password` | — | servisní účet pro vyhledání uživatele |
| | `admins` | — | čárkou oddělená jména se správcovskými právy |
| | `viewers` | — | čárkou oddělená jména čtenářů |
| `[auth]` | `username`, `password` | `admin` / `admin` | nouzový lokální účet (správce) — jen z localhostu |
| | `viewer_username`, `viewer_password` | — | nouzový lokální čtenář — jen z localhostu |
| | `secret` | náhodný | klíč pro podpis přihlášení; nastavte, ať přihlášení přežije restart |
| | `totp_secret` | — | dvoufázové ověření lokálního správce (nastavuje se v UI) |
| | `api_token` | — | token pro čtení přes API a pro příchozí webhook |
| | `trust_proxy_header` | — | hlavička z reverzní proxy s přihlášeným uživatelem (např. `X-Forwarded-User`) |
| | `api_rate_limit` | `0` | limit dotazů na `/api/` za minutu z jedné adresy (`0` = bez limitu) |

### Zdroje dat

| Sekce | Klíč | Výchozí | Význam |
|---|---|---|---|
| `[honeypot]` | `ssh_port`, `http_port` | `2222`, `8080` | porty falešných služeb |
| | `extra_services` | — | další falešné služby: `ftp,telnet,smtp,rdp,smb` (porty 21, 23, 25, 3389, 445) |
| `[collector]` | `enabled` | `true` | `false` = žádný sběr fail2ban a přihlášených uživatelů přes SSH |
| | `ssh_user` | `root` | uživatel pro SSH |
| | `hosts_file` | `/etc/hosts` | odkud brát stroje (pro sběr i pro bezpečnostní sken) |
| | `monitor_hosts` | — | výčet strojů; prázdné = všechny ze `hosts_file` |
| | `exclude_hosts` | — | stroje, na které se sběr nikdy nepřipojí |
| `[scanner]` | `enabled` | `false` | skener lokální sítě (záložka Local Network) |
| | `ssh_key` | `conf/id_ed25519` vedle kódu | SSH klíč pro sběr, sken, router i proxy — **u balíčku nastavte** |
| `[security_center]` | `enabled` | `true` | zobrazí záložku Security Center |
| | `scan_interval_minutes` | `60` | jak často skenovat stroje; `0` = jen jednou denně ve 2:00 |
| | `ignore_ips` | — | adresy, které se neskenují |
| | `ha_url` | — | adresa Home Assistantu (např. `https://ha.example.com`) pro upozornění ze Security Center |
| | `ha_webhook_id` | — | ID automatizace v Home Assistantu spouštěné webhookem; Alert pošle POST `{"title", "message"}` na `<ha_url>/api/webhook/<ha_webhook_id>`, bez tokenu. Bez něj upozornění ze Security Center nechodí. Starý `ha_token` se už nepoužívá — je-li nastavený bez `ha_webhook_id`, log na to upozorní |
| `[proxy]` | `server` | — | stroj s reverzní proxy (nginx stream); prázdné = záložka Proxy vypnutá |
| | `ssh_user` | `root` | uživatel pro SSH |
| | `log_files` | `/var/log/nginx/proxy_public.log,…` | logy proxy, které se čtou |
| `[pihole]` | `hosts` | — | čárkou oddělené servery Pi-hole v6; prázdné = vypnuto |
| | `primary`, `password` | — | hlavní instance a heslo k API |
| `[mikrotik]` | `host` | — | router RouterOS; prázdné = vypnuto |
| | `ssh_user` | `sentinel-user` | uživatel pro SSH na router |
| | `auto_block` | `false` | automaticky blokovat útočníky (jen režim home) |
| | `auto_block_threshold` | `3` | po kolika zásazích honeypotu z jedné adresy blokovat (ban z fail2ban hned) |
| | `honeypot_block_days` | `365` | na kolik dní blokovat adresu chycenou honeypotem |
| | `auto_block_ignore` | — | sítě, které se nikdy neblokují, např. `192.0.2.0/24, 198.51.100.7` |
| `[threat]` | `blocks_ips_file` | — | soubor s blokovanými adresami ke kreslení na glóbus |
| | `intel_enabled` | `false` | stahovat veřejné seznamy známých útočníků |
| | `intel_autoblock` | `false` | známé útočníky blokovat na routeru (vyžaduje `auto_block`) |

### Výstupy

| Sekce | Klíč | Výchozí | Význam |
|---|---|---|---|
| `[sentinel]` | `url`, `token`, `hostname` | — | napojení na Sentinel (viz výše); prázdné `url` = nehlásí |
| | `hit_severity` | `low` | závažnost běžného zásahu honeypotu |
| | `notable_severity` | `medium` | závažnost neobvyklého zásahu |
| | `ca_bundle` | — | certifikát vlastní certifikační autority Sentinelu |
| `[alerts]` | `enabled` | `false` | vlastní upozornění Alertu (nové zařízení, zařízení offline, sledovaná adresa, náhlý nárůst útoků) |
| | `ntfy_url`, `telegram_token`, `telegram_chat`, `slack_webhook`, `discord_webhook`, `rocketchat_webhook` | — | kanály upozornění |
| | `smtp_host`, `smtp_port` (`587`), `smtp_user`, `smtp_pass`, `smtp_to` | — | e-mail |
| | `syslog_host`, `syslog_port` (`514`) | — | přeposílání do syslogu |
| `[mqtt]` | `host`, `port` (`1883`), `user`, `password`, `prefix` (`sentinel`) | — | metriky pro Home Assistant |
| `[siem]` | `url`, `index` (`sentinel-attacks`), `user`, `password` | — | export útoků do OpenSearch / Elasticsearch |
| `[integrations]` | `abuseipdb_key`, `virustotal_key`, `shodan_key`, `greynoise_key`, `misp_url`, `misp_key` | — | klíče pro dohledání informací o adrese |

!!! warning "`[collector] enabled = false` nevypne všechno SSH"
    Vypne jen sběr fail2ban a přihlášených uživatelů. **Bezpečnostní sken** (Security Center) dál chodí na všechny stroje ze `hosts_file` (kromě `ignore_ips` a strojů vypnutých v UI). Chcete-li SSH omezit úplně, nastavte `hosts_file` na soubor jen se stroji, kam Alert smí.

## Každodenní používání

### Přihlášení a role

```mermaid
flowchart LR
    U["Jméno + heslo"] --> L{"lokální účet<br/>z configu?"}
    L -->|ano, přímo z localhostu<br/>a heslo není admin| OK["přihlášen"]
    L -->|ne| LD{"LDAP"}
    LD -->|v admins| AD["správce"]
    LD -->|ostatní| VW["čtenář"]
    LD -->|nepovedlo se| X["chyba 401"]
```

- **Běžné přihlášení je přes LDAP.** Kdo je v `[ldap] admins`, je správce. Všichni ostatní jsou čtenáři — nové jméno v LDAPu nedostane právo zápisu jen tím, že existuje.
- **Lokální účty** z `[auth]` jsou jen **nouzové**: fungují jen při přímém připojení z localhostu (např. přes SSH tunel `ssh -L 5056:127.0.0.1:5056 stroj`). Přes reverzní proxy neprojdou. Heslo `admin` se odmítá vždy.
- **Přihlášení vydrží 7 dní.** Po 5 neúspěšných pokusech za minutu z jedné adresy se další na minutu odmítnou.
- **Přihlašovací adresa API** je `POST /api/login` s JSON tělem `{"username": "…", "password": "…"}`.

| Role | Smí |
|---|---|
| nepřihlášený | jen glóbus: útoky a bany za 24 h, žebříček zemí |
| čtenář | vše vidět (všechny záložky, databázi, report), nic měnit |
| správce | navíc měnit: blokovat na routeru, upravit nastavení, přidávat a mazat služby, mazat záznamy |
| API token (`api_token`) | jen čtení přes API (`X-API-Token` nebo `?token=`) |

!!! info "Security Center a služby jen po přihlášení"
    `/api/fsc/*` (inventář strojů) a `/api/services/*` (kontroly služeb) bez přihlášení vrací 401. Číst smí čtenář i token, měnit (spustit sken, vypnout stroj ze skenu, přidat či smazat službu) jen správce.

### Záložky

| Záložka | Co ukazuje | Kdy je vidět |
|---|---|---|
| **THREAT MAP** | glóbus s útoky a bany, statistiky za 24 h, nejčastější útočníci a země, přihlášení uživatelé, systémový log, historie útoků | vždy; nepřihlášený vidí jen glóbus a země |
| **SECURITY CTR** | matice strojů: OS, jádro, čekající bezpečnostní aktualizace podle závažnosti, firewall, fail2ban, root přes SSH, účty bez hesla, konec podpory systému | přihlášený, `security_center.enabled`, režim home |
| **PROXY MONITOR** | provoz přes reverzní proxy: rychlost, nejčastější domény, živý výpis, útoky | přihlášený, `[proxy] server`, režim home |
| **LOCAL NETWORK** | zařízení v LAN, topologie sítě, router (seznamy adres, pravidla, ruční blokace) | přihlášený, `scanner.enabled` nebo `mikrotik.host`, režim home |
| **SERVICES** | kontroly webů a služeb s historií dostupnosti | přihlášený, režim home |
| **PIHOLE** | statistiky DNS z Pi-hole: dotazy, blokované domény, průběh | přihlášený, `pihole.hosts`, režim home |

V hlavičce jsou po přihlášení tlačítka **SETTINGS** (nastavení, jen režim home), **DB** (prohlížeč tabulek útoků, banů, zařízení, uživatelů a auditu) a **REPORT** (souhrn posledních 24 hodin).

### Glóbus

| Ovládání | Co udělá |
|---|---|
| tažení | otočí glóbus |
| kolečko | přiblíží / oddálí |
| klik na oblouk nebo bod | karta útoku: adresa, země, poskytovatel, port, protokol |
| `/?solo=globe` | samotný glóbus přes celou obrazovku (např. pro nástěnnou obrazovku) |

Čerstvý útok je jasný a silný, během 24 hodin bledne. U útočníka, který je už na routeru zablokovaný, je štítek místo tlačítka „zablokovat“. Útočí-li adresa i víc než minutu po zablokování, ukáže se **„⚠ útočí i po blokaci“** — pravidlo na routeru ji pro daný provoz nezahazuje.

### Domácí a pracovní režim

| | `home` (výchozí) | `work` |
|---|---|---|
| Security Center, Proxy, Local Network, Services, Pi-hole | ano (podle nastavení) | skryté |
| Nastavení v UI | ano | skryté (upravuje se soubor) |
| Přihlášení uživatelé | vlastní sběr přes SSH | ze sdílené databáze, seskupení podle skupin |
| Automatická blokace na routeru | ano (je-li zapnutá) | nikdy |

**Přihlášení uživatelé:** v režimu home Alert každou minutu zjistí aktivní SSH relace na sobě a na strojích ze sběru a ukáže jen ty z veřejných adres. V režimu work se `who_file` vlastní sběr vypne a tabulku přihlášených plní **externí sběrač** (váš skript zapisující do tabulky `active_users` v `alerts.db`). Každá relace nese skupinu (např. cluster A, cluster B). Panel uživatele seskupí podle skupin — každá má název, barevnou tečku a počet, stejnou barvou se kreslí i oblouky na glóbu. Barvy se přidělují podle `cluster_order`; kdo v seznamu není, dostane neutrální „ostatní“. Název skupiny je vždy vypsaný, takže se nespoléhá jen na barvu.

### Kontroly služeb

| Typ | Co ověří |
|---|---|
| HTTP / HTTPS | stavový kód, volitelně text na stránce, odezvu, platnost certifikátu |
| TCP | že port na stroji je otevřený |
| Ping | že stroj odpovídá |
| DNS | překlad jména, volitelně proti zadanému DNS serveru |
| Heartbeat | obrácená kontrola — váš skript sám volá `POST /api/heartbeat/<id>` s hlavičkou `X-Heartbeat-Token` (token ukáže detail služby adminovi) |

Kontroly běží každých 5 minut (interval jde změnit v záložce). Změna stavu (spadla / naběhla) jde do Sentinelu.

### Blokace na routeru

Ruční blokace přidá adresu do seznamu `blocked_ips` na routeru RouterOS; samotné zahazování dělá pravidlo, které na routeru musí být. S `auto_block = true` blokuje Alert sám: adresu z banu fail2ban hned, útočníka na honeypot po `auto_block_threshold` zásazích. Automaticky blokované adresy z honeypotu zůstanou na seznamu `honeypot_block_days` dní, ostatní týden. Sítě z `auto_block_ignore` se neblokují nikdy — ani ručně.

!!! warning "Webhook nikdy neblokuje"
    Příchozí webhook (`POST /api/webhook/<api_token>`) umí zapsat řádek do logu a nakreslit útok na glóbus. Automatickou blokaci ale nespustí nikdy — kdo má jen token pro čtení, nesmí nechat zablokovat libovolnou adresu.

## Řešení problémů

| Příznak | Příčina | Co dělat |
|---|---|---|
| Nejde se přihlásit lokálním účtem | lokální účet funguje jen přímo z localhostu a nikdy s heslem `admin` | přihlaste se přes LDAP, nebo přes SSH tunel na `127.0.0.1:5056` se změněným heslem |
| LDAP přihlášení selhává | špatný `base_dn` / `search_user_dn` / `user_login_attr`, nebo servisní účet | `journalctl -u sentinel-alert` — hlášky `LDAP: uzivatel nenalezen`, `LDAP: vyhledani selhalo`, `LDAP: bind uzivatele neprosel` |
| Přihlášený uživatel nemůže nic měnit | není v `[ldap] admins`, je tedy čtenář | doplňte jméno do `admins` a restartujte |
| Po restartu je každý odhlášený | `[auth] secret` není nastavený, vygeneruje se nový | nastavte pevný `secret` |
| Na glóbu nic není | zatím žádný útok, honeypot neběží nebo porty nejsou dostupné zvenku | `curl -s http://127.0.0.1:5056/healthz`, zkontrolujte firewall a přesměrování portů 2222 / 8080 |
| Útoky nebo uživatelé mají polohu / ISP „Unknown“ | chybí `GeoLite2-City.mmdb` (poloha) nebo `GeoLite2-ASN.mmdb` (ISP) — online dohledání neexistuje | dejte soubory do `/var/lib/sentinel-alert/` a restartujte; chybějící údaje uložených záznamů se doplní |
| Upozornění ze Security Center nedorazí do Home Assistantu | není nastaveno `ha_url` nebo `ha_webhook_id` (samotný starý `ha_token` se ignoruje), nebo automatizace neexistuje | založte v Home Assistantu automatizaci spouštěnou webhookem a nastavte oba klíče |
| TEST SENTINEL: `Unauthorized` | jméno nebo token nesedí s registrací v Sentinelu | porovnejte `hostname` a `token` s Alert Nodes v Sentinelu |
| TEST SENTINEL: chyba spojení | špatná `url` nebo certifikát | `url` musí končit `/api/v1/agent/ingest`; u vlastní CA nastavte `ca_bundle` |
| Uzel v Sentinelu offline | Alert neběží nebo nehlásí | `systemctl status sentinel-alert`, v logu hledejte `bridge: heartbeat` |
| Na strojích přibývají neúspěšná root přihlášení | sběr nebo sken se připojuje i tam, kde klíč Alertu není povolený | `monitor_hosts` / `exclude_hosts`, `[collector] enabled = false`, `hosts_file` jen s povolenými stroji |
| Security Center ukazuje `ERR: SSH failed` | klíč Alertu na stroji chybí nebo `ssh_key` neukazuje na existující soubor | `ssh -i <ssh_key> root@<stroj> true`, u balíčku nastavte `[scanner] ssh_key` |
| Čekající aktualizace jsou u stroje vždy 0 | sken počítá aktualizace jen na strojích s `apt` | u RHEL strojů je hlásí agent Sentinelu |
| Záložka chybí | modul není nastavený, nebo běží režim work | viz tabulka [Záložky](#zalozky) |
| Změna v nastavení se neprojevila | konfigurace se čte jen při startu | `sudo systemctl restart sentinel-alert` |
| Blokace na routeru „nefunguje“ | na routeru chybí pravidlo zahazující `blocked_ips` | doplňte pravidlo; varování „útočí i po blokaci“ to potvrdí |

```bash
journalctl -u sentinel-alert -f              # živý log
systemctl status sentinel-alert              # stav služby
curl -s http://127.0.0.1:5056/healthz        # databáze, moduly, test dostupnosti hostů
```

`/healthz` bez přihlášení vrací jen stav (`ok` / `degraded`). Podrobnosti — databáze, moduly a výsledek testu dostupnosti nastaveného routeru, proxy a Pi-hole — až po přihlášení. Od v2026.12.021 je celé rozhraní za přihlášením, veřejný glóbus zrušen.
