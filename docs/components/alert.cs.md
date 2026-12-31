# Sentinel Alert

![alert](../assets/visuals/alert.webp)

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
| Mají moje stroje bezpečnostní aktualizace, firewall, zakázaný root přes SSH? | Security Center Sentinelu ([admin/security-center](../admin/security-center.md)) |
| Co nového se objevilo v lokální síti? | záložka Local Network |
| Běží moje weby a služby? | záložka Services |

Alert je **nezávislý na Sentinelu**: má vlastní službu, port, databázi a přihlášení. Spojení se Sentinelem je volitelné — bez něj funguje jako samostatný dashboard.

## Jak funguje

```mermaid
flowchart LR
    subgraph Zdroje["Odkud bere data"]
        HP["Honeypot<br/>falešné služby"]
        F2B["fail2ban<br/>na strojích (SSH)"]
        LAN["Skener LAN"]
        SVC["Kontroly služeb<br/>HTTP, TCP, ping, DNS"]
        EXT["Router, Pi-hole,<br/>reverzní proxy"]
    end
    HP --> A
    F2B --> A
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
4. Bezpečnostní obraz strojů (OS a konec jeho podpory, firewall, fail2ban, SSH, zranitelnosti) se tu už nesbírá: je to **Security Center Sentinelu**, který krmí agenti.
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
    Běžné připojení nebo sken portu je očekávaný šum. **Neobvyklé** je, když to, co útočník poslal, obsahuje typický příkaz (např. `wget`, `chmod`, `/bin/sh`) nebo je delší než pozdrav (přes 200 znaků). Samotný pozdrav protokolu (např. `SSH-2.0-…`) neobvyklý není. Příkazy a hesla z SSH pasti jsou uložené v Alertu a závažnost nezvyšují. Spojení ze soukromých adres se nezapisuje vůbec, viz [Pasti](../admin/traps.md#honeypot).

## Instalace

Alert se instaluje **balíčkem**. Repozitář balíčků přidáte podle [Instalace](../admin/installation.md#1-pridejte-repozitar-balicku).

```bash
sudo apt-get install sentinel-alert        # Debian / Ubuntu
sudo dnf install sentinel-alert            # RHEL a odvozené
```

Instalace potřebuje Python 3.11 nebo novější (Ubuntu 22.04 se nepodporuje) a přístup k internetu — balíček si sám postaví virtuální prostředí se závislostmi.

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
    Pro přesné polohy bez závislosti na internetu stáhněte zdarma `GeoLite2-City.mmdb` (a volitelně `GeoLite2-ASN.mmdb`) od MaxMind a dejte je do `/var/lib/sentinel-alert/`. Poloha a ISP se zjišťují **jen** z těchto lokálních databází; kvůli nim se žádná adresa nikam neposílá. Bez nich se u útočníků i uživatelů zobrazí „Unknown“. Když soubory doplníte a službu restartujete, úloha na pozadí doplní chybějící polohu a ISP uložených záznamů z databází.

    **Bez účtu u MaxMind:** jako náhrada stačí volné databáze *DB-IP Lite* (City a ASN, `.mmdb`, měsíčně, licence CC BY 4.0) z `download.db-ip.com/free/`; uložte je pod názvy `GeoLite2-City.mmdb` a `GeoLite2-ASN.mmdb`. Od Alertu 2026.12.085 se databáze poskytovatelů může jmenovat i `dbip-asn.mmdb`; použije se, když `GeoLite2-ASN.mmdb` chybí. Licence vyžaduje uvedení zdroje: *IP Geolocation by DB-IP* (https://db-ip.com); Alert ho sám ukazuje pod glóbem. Alert hlásí nález, když soubor City chybí nebo je kterýkoli starší než 60 dní; soubor nahraďte, Alert restartujte a nález se sám uzavře.

    **Od Alertu 2026.12.087 se `dbip-asn.mmdb` obnovuje sám**, asi 5 MB jednou za měsíc z `download.db-ip.com`; nový soubor se začne používat bez restartu a při jakékoli chybě zůstane starý. Vypne se `asn_refresh = false` v sekci `[geoip]`. Platí to jen pro soubor s tímto názvem, a jen když `GeoLite2-ASN.mmdb` chybí. **Od Alertu 2026.12.088 se stejně obnovuje databáze měst**, pokud je v `GeoLite2-City.mmdb` ta od DB-IP (asi 60 MB měsíčně, vypne se `city_refresh = false`; na disku musí být volný trojnásobek velikosti souboru). **Soubory od MaxMind za vás nic nestahuje**: asi jednou za měsíc je nahraďte, ručně nebo vlastní naplánovanou úlohou. Stáří je čas změny souboru, takže kopie se zachovaným starým časem platí za starou. Nález nazývá každý soubor GeoLite2: `city` je poloha, `asn` poskytovatel, i když jde o databázi DB-IP. Chybějící databáze poskytovatelů se nehlásí; ISP je jen „Unknown“.

### Napojení na Sentinel

1. V Sentinelu otevřete **Stroje → Správa Agentů** → záložka **Uzly Alert** → **Registrovat**. Zadejte jméno začínající na `sentinel-alert` (např. `sentinel-alert-lab`) a volitelně adresu webu Alertu. Sentinel vypíše token (vidí ho jen superadmin).
2. Doplňte do konfigurace Alertu:

    ```ini
    [sentinel]
    url = https://sentinel.example.com/api/v1/agent/ingest
    token = <token z kroku 1>
    hostname = sentinel-alert-lab
    ```

3. Restartujte Alert: `sudo systemctl restart sentinel-alert`.
4. Ověřte: v Alertu **Settings → TEST SENTINEL** vypíše `✓ Connected`, v Sentinelu je uzel v záložce Uzly Alert **Připojeno**.

!!! warning "URL je celá adresa příjmu"
    `url` musí končit `/api/v1/agent/ingest` — Alert posílá přesně na zadanou adresu a nic nedoplňuje. Jméno (`hostname`) musí přesně odpovídat jménu, pod kterým jste uzel v Sentinelu registrovali.

Každé hlášení mostu nese jednu událost a `"partial": true`, takže Sentinel neuzavírá dřívější nálezy uzlu jen proto, že je další hlášení (heartbeat, ban) nezmiňuje.

### Upozornění, výjimky a auditní log

- Okno nastavení pošle zkušební zprávu každým kanálem upozornění a ukáže poslední výsledek; selhávající kanál se zapíše do logu.
- Se zapnutým upozorňováním pošle hlídaná služba zprávu po třech neúspěšných kontrolách za sebou, po obnovení a když certifikátu zbývá méně než 14 dní (lze vypnout u služby). Dosud neviděný port známého zařízení pošle zprávu a vznikne z něj nález v Sentinelu.
- *Nikdy neblokovat* na záložce MikroTik vede seznam výjimek; odblokování se nejdřív zeptá.
- Auditní log se drží 365 dní (`[db] audit_retention_days`, 0 = navždy); záznamy o odblokování zůstávají.
- Bez `[auth] secret` se vygenerovaný klíč uchová v `data/auth-secret`, takže restart nikoho neodhlásí.

!!! warning "Před aktualizací na 2026.12.095: MISP"
    Hodnoty z MISP feedu zapsané s maskou nebo portem (`192.0.2.0/24`, `adresa|port`) se od této verze porovnávají, takže za známé útočníky může platit víc adres. Se zapnutým `[threat] intel_autoblock` (režim home, blokace na routeru) se na routeru i zablokují: zkontrolujte, co váš MISP feed obsahuje.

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
| `[home]` | `lookup` | `true` | `false` = při startu se neptat api.ipify.org / ifconfig.co na veřejnou adresu této sítě; s vyplněným `ip` se neptá tak jako tak |
| `[paths]` | `data_dir` | `data/` vedle kódu | kam ukládat data; balíček nastavuje `/var/lib/sentinel-alert` |
| `[db]` | `retention_days` | `90` | jak dlouho držet útoky a bany |
| | `backup_dir` | `<data>/backups` | kam ukládat denní zálohy (04:00, posledních 7 od každého druhu): databázi `alerts-*.db` a `alerts-data-*.tar.gz` se soubory nastavení (služby, playbooky, síť, mapa a další; režim 600), nebo jeden [šifrovaný archiv](#sifrovane-zalohy). SSH host key v nich není. `backup_rsync_target` zkopíruje obojí. Služba z balíčku zapisuje jen tam, kam ji sandbox pustí: adresář mimo datový adresář dostane při instalaci a aktualizaci drop-in; po jeho změně přeinstalujte balíček nebo přidejte `ReadWritePaths=<adresář>` přes `systemctl edit sentinel-alert` a restartujte |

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
| | `default_role` | — | `viewer` = každý účet adresáře se správným heslem smí číst (chování před 2026.12.081); jinak účet mimo oba seznamy nemá přístup |
| | `role_request_contact` | — | e-mail nebo URL nabídnuté na stránce, kterou takový účet uvidí |
| `[auth]` | `username`, `password` | `admin` / `admin` | nouzový lokální účet (správce) — jen z localhostu |
| | `viewer_username`, `viewer_password` | — | nouzový lokální čtenář — jen z localhostu |
| | `secret` | vygeneruje se | klíč pro podpis přihlášení; když není nastavený, jednou se vygeneruje a uchová v `data/auth-secret` |
| | `totp_secret` | — | dvoufázové ověření lokálního správce (nastavuje se v UI); kód platí jen jednou (2026.12.082), pro další akci počkejte na další |
| | `totp_ldap` | vypnuto | `true` = kód se chce i od správců, kteří se přihlašují heslem z LDAP; všichni sdílejí jedno tajemství. Zapnutí 2FA v UI ho nastaví; kde bylo 2FA zapnuté už před 2026.12.085, nastavte ho sami |
| | `api_token` | — | token pro čtení přes API a pro příchozí webhook |
| | `webhook_token` | — | vlastní token příchozího webhooku (`X-API-Token`); dokud je prázdný, zapisuje tam i `api_token` |
| | `trust_proxy_header` | — | hlavička z reverzní proxy s přihlášeným uživatelem (např. `X-Forwarded-User`) |
| | `api_rate_limit` | `0` | limit dotazů na `/api/` za minutu z jedné adresy (`0` = bez limitu) |

### Zdroje dat

| Sekce | Klíč | Výchozí | Význam |
|---|---|---|---|
| `[honeypot]` | `ssh_port`, `http_port` | `2222`, `8080` | porty falešných služeb |
| | `enabled` | `true` | `false` = bez honeypotu: neotevře se žádný port, jeho služba skončí a mlčení se nehlásí |
| | `extra_services` | — | další falešné služby: `ftp,telnet,smtp,rdp,smb,vnc,mysql,redis,minecraft` (porty 21, 23, 25, 3389, 445, 5900, 3306, 6379, 25565); zaznamená se přihlašovací jméno u MySQL; nové služby jsou na globusu šedé („ostatní“) |
| | `ssh_capture` | vypnuto | skutečný SSH handshake s emulovaným shellem na `ssh_port`: zaznamená přihlášení a každý zadaný příkaz (nikdy se nespustí, odpovědi jsou z pevné tabulky). Vyžaduje `asyncssh`; bez něj port zůstane v režimu s bannerem |
| | `notice`, `notice_share` | —, `50` | volitelný text (do 300 znaků, prostý) zobrazený relacím SSH pasti po přihlašovacím banneru a v `cat /etc/motd`, např. „Tento systém je monitorován. Neoprávněný přístup se zaznamenává.“ `notice_share` procent relací ho uvidí, zbytek je kontrolní skupina; každá zaznamenaná relace nese `notice=yes` nebo `notice=no`, takže jde porovnat, zda se útočník choval jinak. Vyžaduje `ssh_capture`. Text nikdy neobsahuje odkaz ani adresu a nic se nikam neposílá; je to pokus, ne ochrana |
| `[collector]` | `enabled` | `true` | `false` = žádný sběr fail2ban a přihlášených uživatelů přes SSH |
| | `ssh_user` | `root` | uživatel pro SSH |
| | `hosts_file` | `/etc/hosts` | odkud brát stroje (pro sběr) |
| | `monitor_hosts` | — | výčet strojů; prázdné = všechny ze `hosts_file` |
| | `exclude_hosts` | — | stroje, na které se sběr nikdy nepřipojí |
| `[scanner]` | `enabled` | `false` | skener lokální sítě (záložka Local Network) |
| | `ssh_key` | `conf/id_ed25519` vedle kódu | SSH klíč pro sběr, sken, router i proxy — **u balíčku nastavte** |
| `[mikrotik]` | `ssh_key` | klíč z `[scanner]` | vlastní klíč jen pro router (2026.12.068), aby účet na routeru nesdílel klíč, kterým se přihlašuje na servery |
| `[proxy]` | `server` | — | stroj s reverzní proxy (nginx stream); prázdné = záložka Proxy vypnutá |
| | `ssh_user` | `root` | uživatel pro SSH |
| | `log_files` | `/var/log/nginx/proxy_public.log,…` | logy proxy, které se čtou |
| `[server]` | `host`, `ssl_cert`, `ssl_key` | `0.0.0.0` (`127.0.0.1` bez configu) | adresa nebo název rozhraní webu; obě `ssl_*` nastavené = HTTPS (certifikát vytvoří `sentinel-alert-tls`) |
| `[honeypot]` | `host` | `0.0.0.0` | adresy nebo názvy rozhraní (oddělené čárkou), na kterých honeypot naslouchá |
| `[pihole]` | `hosts` | — | čárkou oddělené servery Pi-hole v6; prázdné = vypnuto |
| | `verify_tls` (`true`), `ca_bundle` | — | certifikát Pi-hole se ověřuje; `ca_bundle` = jeho certifikát nebo CA, `verify_tls = false` jen pro samopodepsaný (výchozí certifikát Pi-hole je vydaný pro `pi.hole`, takže proti IP adrese se ověřit nedá) |
| | `primary`, `password` | — | hlavní instance a heslo k API |
| `[mikrotik]` | `host` | — | router RouterOS; prázdné = vypnuto. Blokace, která se k routeru nedostala, čeká ve frontě (`data/block_queue.json`, nejvýše 500, jeden den) a odešle se, až router zase odpoví |
| | `ssh_user` | `sentinel-user` | uživatel pro SSH na router |
| | `auto_block` | `false` | automaticky blokovat útočníky (jen režim home) |
| | `auto_block_threshold` | `3` | po kolika zásazích honeypotu z jedné adresy během 24 hodin blokovat (ban z fail2ban hned) |
| | `short_block_seconds` | `3600` | na jak dlouho se zablokuje adresa, která poslala jen relace, které umí vyvolat webová stránka v prohlížeči návštěvníka (60 až 86400), viz [Blokace na routeru](alert-router.md#co-se-na-seznam-dostane-a-na-jak-dlouho) |
| | `honeypot_block_days` | `365` | na kolik dní blokovat adresu chycenou honeypotem |
| | `escalation` | — | eskalující automatické blokace, např. `1d,1w,4w`: adresa, která se vrátí po vypršení blokace, dostane další, delší krok (poslední se opakuje; po roce se zapomíná). Prázdné = týden jako dřív. Netýká se zásahů honeypotu |
| | `auto_block_ignore` | — | sítě, které se nikdy neblokují, např. `192.0.2.0/24, 198.51.100.7` |
| | `geo_block_countries`, `geo_block_asns` | — | útočník z těchto zemí (`CN, RU`) nebo ASN (`AS64496`) se zablokuje už při prvním zásahu na 4 týdny; vyžaduje GeoLite2 |
| | `geo_allow_countries`, `geo_allow_asns` | — | výjimky, které mají přednost před oběma seznamy výše (`auto_block_ignore` má přednost před vším) |
| `[threat]` | `blocks_ips_file` | — | soubor s blokovanými adresami ke kreslení na glóbus |
| | `intel_enabled` | `false` | stahovat veřejné seznamy známých útočníků |
| | `intel_autoblock` | `false` | známé útočníky blokovat na routeru (vyžaduje `auto_block`) |

### Výstupy

| Sekce | Klíč | Výchozí | Význam |
|---|---|---|---|
| `[sentinel]` | `url`, `token`, `hostname`, `public_url` | — | napojení na Sentinel (viz výše); prázdné `url` = nehlásí; `public_url` = adresa webu Sentinelu, jak ji vidí prohlížeč (pro odkaz „Nálezy v Sentinelu“) |
| `[sso]` | `enabled`, `secret` | vypnuto | jednotné přihlášení ze Sentinelu (*Otevřít Alert* v jeho uživatelské nabídce): `/sso` přijme podepsaný jednorázový lístek (60 s, přijat jednou); tajemství (32+ znaků) musí být stejné jako `sso.secret` ve Sentinelu; admin tam = admin tady, ostatní viewer. Stejné tajemství otevírá i [glóbus pro aplikaci v telefonu](#globus-a-cisla-pro-telefon) |
| | `hit_severity` | `low` | závažnost běžného zásahu honeypotu |
| | `notable_severity` | `medium` | závažnost neobvyklého zásahu |
| | `ca_bundle` | — | certifikát vlastní certifikační autority Sentinelu |
| `[alerts]` | `enabled` | `false` | vlastní upozornění Alertu (nové zařízení, zařízení offline, sledovaná adresa, náhlý nárůst útoků) |
| | `ntfy_url`, `telegram_token`, `telegram_chat`, `slack_webhook`, `discord_webhook`, `rocketchat_webhook` | — | kanály upozornění |
| | `smtp_host`, `smtp_port` (`587`), `smtp_user`, `smtp_pass`, `smtp_to` | — | e-mail |
| | `smtp_ca` | — | certifikát (PEM) vlastní autority poštovního serveru; certifikát se ověřuje vždy, port 465 = TLS od začátku |
| | `syslog_host`, `syslog_port` (`514`) | — | přeposílání do syslogu |
| `[mqtt]` | `host`, `port` (`1883`), `user`, `password`, `prefix` (`sentinel`) | — | metriky pro Home Assistant |
| `[siem]` | `url`, `index` (`sentinel-attacks`), `user`, `password` | — | export útoků do OpenSearch / Elasticsearch |
| | `verify_tls` (`true`), `ca_bundle` | — | certifikát serveru se ověřuje; `ca_bundle` pro vlastní CA, `verify_tls = false` jen pro samopodepsaný |
| `[integrations]` | `abuseipdb_key`, `virustotal_key`, `shodan_key`, `greynoise_key`, `misp_url`, `misp_key` | — | klíče pro dohledání informací o adrese; první čtyři používá i [prověření adresy](alert-router.md#provereni-adresy) v Sentinelu |

!!! warning "`[collector] enabled = false` nevypne všechno SSH"
    Vypne jen sběr fail2ban a přihlášených uživatelů. Chcete-li SSH omezit úplně, nastavte `hosts_file` na soubor jen se stroji, kam Alert smí.

## Každodenní používání

### Přihlášení a role

```mermaid
flowchart LR
    U["Jméno + heslo"] --> L{"lokální účet<br/>z configu?"}
    L -->|ano, přímo z localhostu<br/>a heslo není admin| OK["přihlášen"]
    L -->|ne| LD{"LDAP"}
    LD -->|v admins| AD["správce"]
    LD -->|ostatní| NO["bez přístupu:<br/>požádat o roli"]
    LD -->|nepovedlo se| X["chyba 401"]
```

- **Běžné přihlášení je přes LDAP a přístup dává jen přidělená role.** Kdo je v `[ldap] admins`, je správce, kdo je v `[ldap] viewers`, je čtenář. Jiný účet adresáře se správným heslem uvidí jen stránku s výzvou požádat superadmina o roli (`role_request_contact`), pokud není `default_role = viewer`. **Před upgradem na 2026.12.081** doplňte do `viewers` všechny, kdo mají dál číst. Čtenáři se po upgradu jednou znovu přihlásí; role odebraná z konfigurace po restartu ukončí i běžící relace. Lokálních účtů `[auth]` a jednotného přihlášení se to netýká.
- **Lokální účty** z `[auth]` jsou jen **nouzové**: fungují jen při přímém připojení z localhostu (např. přes SSH tunel `ssh -L 5056:127.0.0.1:5056 stroj`). Přes reverzní proxy neprojdou. Heslo `admin` se odmítá vždy.
- **Přihlášení vydrží 7 dní.** Po 5 neúspěšných pokusech za minutu z jedné adresy se další na minutu odmítnou.
- **Přihlašovací adresa API** je `POST /api/login` s JSON tělem `{"username": "…", "password": "…"}`.

| Role | Smí |
|---|---|
| nepřihlášený | nic, jen přihlašovací okno |
| čtenář | vidět všechny záložky a report, nic měnit; databáze, zálohy a celá konfigurace jsou jen pro správce |
| správce | navíc měnit: blokovat na routeru, upravit nastavení, přidávat a mazat služby, mazat záznamy |
| API token (`api_token`) | jen čtení přes API (`X-API-Token` nebo `?token=`) |

!!! info "Služby jen po přihlášení"
    `/api/services/*` (kontroly služeb) bez přihlášení vrací 401. Číst smí čtenář i token, měnit (přidat či smazat službu) jen správce.

### Motivy

Rozhraní používá stejné motivy jako Sentinel: auto (podle systému), tmavý, světlý, midnight, terminal, sepia a kontrast, plus vlastní barvu zvýraznění (**Nastavení**). Globus zůstává tmavý ve všech motivech.

### Záložky

| Záložka | Co ukazuje | Kdy je vidět |
|---|---|---|
| **THREAT MAP** | glóbus s útoky a bany, statistiky za 24 h, nejčastější útočníci a země, přihlášení uživatelé, systémový log, historie útoků | po přihlášení |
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

### Glóbus a čísla pro telefon

Alert 2026.12.090 nebo novější umí ukázat svůj glóbus a čísla v aplikaci Sentinelu v telefonu. Telefon se k Alertu nikdy nepřihlašuje sám, všechno jde přes Sentinel:

- **Glóbus** potřebuje `[sso]` se stejným tajemstvím jako v Sentinelu a tam `alert_url`, na kterou se telefon dostane. Sentinel vydá lístek, který platí jednou, i přes restart Alertu. Přihlášení trvá 30 minut a umí jen číst glóbus, ať má člověk jakoukoli roli. Certifikátu Alertu musí telefon věřit.
- **Čísla** (útočníci, země, sítě, vývoj, honeypot, zařízení) čte Sentinel pomocí `service_token` ze sekce `[mikrotik]`, který má jako `aegis_blocking.service_token`. Hesla, která útočníci zkoušeli, se nikdy neposílají.

Malé okno v telefonu ukazuje jen glóbus a zdroj dat; tlačítka a legenda se objeví na celé obrazovce (Alert 2026.12.091).

Účty a klíče API omezené na některé stroje nedostanou ani jedno.

Když se účet v Sentinelu odebere, zakáže nebo dostane jiná práva, Sentinel ukončí jeho relace v Alertu i relace jeho klíčů API a Alert odmítne lístek vydaný předtím. Když Alert neodpovídá, Sentinel požadavek opakuje až 8 hodin, i po restartu. Jak to vypadá v aplikaci: [Záložka Alert](app.md#zalozka-alert).

### Domácí a pracovní režim

| | `home` (výchozí) | `work` |
|---|---|---|
| Proxy, Local Network, Services, Pi-hole | ano (podle nastavení) | skryté |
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

Kontroly běží každých 5 minut (interval jde změnit v záložce). Změna stavu (spadla / naběhla) jde do Sentinelu, i ta, ke které došlo, když byl Alert vypnutý: oznámí se po startu.

- **Pozastavení služby.** U služby v `services.json` v datovém adresáři nastavte `"enabled": false`. Služba se ukazuje jako **pozastavená**: nekontroluje se, nepočítá se a neoznamuje. Restart není potřeba.
- **Heartbeat po restartu.** Alert si pamatuje poslední hlášení služby, která se hlásí sama. Po startu počká jeden a půl jejího intervalu, než řekne, že se nehlásí, takže restart Alertu nezpůsobí planý poplach.

### Blokace na routeru

Ruční blokace přidá adresu do seznamu `blocked_ips` na routeru RouterOS; samotné zahazování dělá pravidlo, které na routeru musí být. S `auto_block = true` blokuje Alert sám: adresu z banu fail2ban hned, útočníka na honeypot po `auto_block_threshold` zásazích. Automaticky blokované adresy z honeypotu zůstanou na seznamu `honeypot_block_days` dní, ostatní týden. Sítě z `auto_block_ignore` se neblokují nikdy — ani ručně. Nastavení routeru, práva účtu, ověření a řešení potíží popisuje [Blokace na routeru MikroTik](alert-router.md). Adresa, která poslala jen relace, které umí vyvolat webová stránka v prohlížeči návštěvníka, dostane [krátkou blokaci](alert-router.md#co-se-na-seznam-dostane-a-na-jak-dlouho).

!!! warning "Webhook nikdy neblokuje"
    Příchozí webhook (`POST /api/webhook` s tokenem v `X-API-Token`) umí zapsat řádek do logu a nakreslit útok na glóbus. Automatickou blokaci ale nespustí nikdy — kdo má jen token pro čtení, nesmí nechat zablokovat libovolnou adresu.

Automatická blokace se pamatuje hodinu, takže adresa, která zaútočí později znovu, se zablokuje znovu. Ručně odblokovaná adresa zůstane odblokovaná do restartu Alertu. Blokace, kterou router už má, se znovu neohlašuje. Odblokování ve fail2banu funguje jen u sledovaných strojů.

Události z příchozího webhooku nikdy nespustí akci playbooku `block` (`notify` a `tag` běží) a do blocklist feedu se nedostanou.

### Zálohy a jejich obnova

Každou noc ve 4:00 Alert vytvoří konzistentní kopii databáze (`alerts-*.db`) a archiv souborů s nastavením (`alerts-data-*.tar.gz`: nastavení, playbooky, seznamy služeb; ne SSH klíč ani log) do `backup_dir` a drží posledních 7 od každého druhu. Hned potom **obě kopie otevře tak, jak by je otevřela obnova** (kontrola integrity databáze, čitelný archiv s platným JSON). Když je kopie nepoužitelná, Sentinel ukáže nález *Záloha dat Alertu* s důvodem; nález se zavře po další dobré záloze. Dokud po startu Alertu neproběhne první záloha, nic se nekontroluje.

Obnova nešifrovaných kopií (tlačítko záměrně není: výměna databáze pod běžícím procesem ji může poškodit):

1. Zastavte Alert: `sudo systemctl stop sentinel-alert`.
2. Ponechte současný soubor: `sudo mv /var/lib/sentinel-alert/alerts.db /var/lib/sentinel-alert/alerts.db.old`.
3. Zkopírujte vybranou zálohu na jeho místo: `sudo cp -p /var/lib/sentinel-alert/backups/alerts-<čas>.db /var/lib/sentinel-alert/alerts.db` a nastavte vlastníka podle datového adresáře. Nastavení obnovíte rozbalením archivu přes datový adresář: `sudo tar -xzf alerts-data-<čas>.tar.gz -C /var/lib/sentinel-alert/`.
4. Spusťte Alert: `sudo systemctl start sentinel-alert`, přihlaste se a zkontrolujte historii útoků. `alerts.db.old` smažte, až si budete jistí.

#### Šifrované zálohy

S `[db] backup_public_key` dělá Alert místo dvou nešifrovaných kopií **jeden archiv zašifrovaný tímto klíčem**. Obsahuje i to, co v nich není: `sentinel-alert.conf`, klíče TLS a SSH,
certifikáty CA a celý datový adresář (bez databází GeoIP). Otevře ho jen soukromý klíč a ten máte u sebe, mimo server. Okno nastavení (záložka Stav) ukazuje otisk klíče a soubory, které
v nejnovějším archivu chybí; klíč SSH samostatné pasti patří jejímu účtu, proto mezi nimi je vždy, past si vytvoří nový.

1. Vyrobte klíč: `sudo /opt/sentinel-alert/venv/bin/python3 /opt/sentinel-alert/backup_cli.py --new-key`. Soukromý klíč se ukáže jednou: uložte ho do trezoru. Použít jde i veřejný klíč Sentinelu:
   zapište ho ručně do `[db] backup_public_key`.
2. Restartujte Alert, v nastavení stiskněte **ZÁLOHA DB** a soubor zkontrolujte se soukromým klíčem: `backup_cli.py --check SOUBOR --identity SOUBOR_S_KLICEM`.
3. Obnova, i na prázdném stroji s nainstalovaným balíčkem: zastavte Alert (`sudo systemctl stop sentinel-alert`), spusťte
   `sudo /opt/sentinel-alert/venv/bin/python3 /opt/sentinel-alert/backup_cli.py --restore SOUBOR --identity SOUBOR_S_KLICEM` (přes existující instalaci přidejte `--replace`), přečtěte si, co se neobnovilo,
   nainstalujte balíček znovu, aby nastavil přístupová práva, spusťte Alert a soukromý klíč ze stroje smažte.

Když archiv nejde zašifrovat, záloha nevznikne a Sentinel ukáže nález *Záloha dat Alertu*. Výměna klíče a to, co dokáže kontrola, je stejné jako v kapitole
[Zálohy a retence](../admin/backups.md#sifrovani-zaloh).

## Řešení problémů

| Příznak | Příčina | Co dělat |
|---|---|---|
| Nejde se přihlásit lokálním účtem | lokální účet funguje jen přímo z localhostu a nikdy s heslem `admin` | přihlaste se přes LDAP, nebo přes SSH tunel na `127.0.0.1:5056` se změněným heslem |
| LDAP přihlášení selhává | špatný `base_dn` / `search_user_dn` / `user_login_attr`, nebo servisní účet | `journalctl -u sentinel-alert` — hlášky `LDAP: uzivatel nenalezen`, `LDAP: vyhledani selhalo`, `LDAP: bind uzivatele neprosel` |
| Přihlášený uživatel nemůže nic měnit | je čtenář (`[ldap] viewers` nebo `default_role`) | doplňte jméno do `admins` a restartujte |
| LDAP uživatel vidí jen stránku s žádostí o roli | jméno není v `[ldap] admins` ani v `[ldap] viewers` | doplňte ho a restartujte (nebo `default_role = viewer`) |
| Po restartu je každý odhlášený | do `data/auth-secret` nejde zapisovat nebo se ztratil a `[auth] secret` není nastavený | zpřístupněte datový adresář pro zápis, nebo nastavte pevný `secret` |
| Na glóbu nic není | zatím žádný útok, honeypot neběží nebo porty nejsou dostupné zvenku | `curl -s http://127.0.0.1:5056/healthz`, zkontrolujte firewall a přesměrování portů 2222 / 8080 |
| Útoky nebo uživatelé mají polohu / ISP „Unknown“ | chybí `GeoLite2-City.mmdb` (poloha) nebo `GeoLite2-ASN.mmdb` (ISP) — online dohledání neexistuje | dejte soubory do `/var/lib/sentinel-alert/` a restartujte; chybějící údaje uložených záznamů se doplní |
| TEST SENTINEL: `Unauthorized` | jméno nebo token nesedí s registrací v Sentinelu | porovnejte `hostname` a `token` s Uzly Alert v Sentinelu |
| TEST SENTINEL: chyba spojení | špatná `url` nebo certifikát | `url` musí končit `/api/v1/agent/ingest`; u vlastní CA nastavte `ca_bundle` |
| Uzel v Sentinelu je *Bez spojení* | Alert neběží nebo nehlásí | `systemctl status sentinel-alert`, v logu hledejte `bridge: heartbeat` |
| Na strojích přibývají neúspěšná root přihlášení | sběr nebo sken se připojuje i tam, kde klíč Alertu není povolený | `monitor_hosts` / `exclude_hosts`, `[collector] enabled = false`, `hosts_file` jen s povolenými stroji |
| Záložka chybí | modul není nastavený, nebo běží režim work | viz tabulka [Záložky](#zalozky) |
| Změna v nastavení se neprojevila | konfigurace se čte jen při startu | `sudo systemctl restart sentinel-alert` |
| Blokace na routeru „nefunguje“ | na routeru chybí pravidlo zahazující `blocked_ips` | doplňte pravidlo; varování „útočí i po blokaci“ to potvrdí |

```bash
journalctl -u sentinel-alert -f              # živý log
systemctl status sentinel-alert              # stav služby
curl -s http://127.0.0.1:5056/healthz        # databáze, moduly, test dostupnosti hostů
```

`/healthz` bez přihlášení vrací jen stav (`ok` / `degraded`). Podrobnosti — databáze, moduly a výsledek testu dostupnosti nastaveného routeru, proxy a Pi-hole — až po přihlášení. Od v2026.12.021 je celé rozhraní za přihlášením, veřejný glóbus zrušen.

### Export IOC

V okně nastavení stáhne tlačítko *⬇ IOC (CSV)* posledních 30 dní. API:

`GET /api/ioc?days=30&format=json|csv` (po přihlášení) vypíše, co honeypot viděl: útočící veřejné adresy (počet, protokoly, první a poslední výskyt), TLS otisky (JA3), zachycené příkazy s jejich SHA-256 a URL v nich. Soukromé adresy a adresy z `auto_block_ignore` se nikdy neexportují. V CSV se hodnoty, které by tabulka spustila jako vzorec, začínají apostrofem. Adresy jen s relacemi `browser-like` se vynechávají, tady i v blocklist feedu.

### Blocklist feed

Adresy, které honeypot zachytil, lze předat dalším lidem jako blocklist, s vlastním klíčem pro každého příjemce. Ve výchozím stavu je vypnutý:

```ini
[feed]
enabled = true
# adresa z listu zmizí tolik dní po posledním zásahu
ttl_days = 30
# zůstane s tolika zásahy ...
min_hits = 3
# ... nebo tolika různými službami (ssh, http, redis, ...)
min_services = 2
# požadavků na klíč za minutu
rate_per_min = 30
cache_seconds = 300
```

Klíče se vytvářejí v okně nastavení (*Systém → Blocklist — příjemci*) nebo přes `POST /api/feed/tokens` (administrátor; tělo `{"name": "...", "note": "..."}`). Klíč se ukáže **jen jednou**, uloží se pouze jeho hash SHA-256. `DELETE /api/feed/tokens/<id>` ho okamžitě zruší.

Příjemce stahuje například z cronu:

```
curl -H "Authorization: Bearer <klíč>" https://<host>/feed/blocklist.txt
```

| Cesta | Obsah |
|---|---|
| `/feed/blocklist.txt` | jedna adresa na řádek (nftables, ipset, seznam adres na routeru) |
| `/feed/blocklist.csv`, `/feed/blocklist.json` | adresa, skóre, zásahy, první a poslední zásah, služby, porty, země, ISP |
| `/feed/fail2ban.txt` | stejný seznam s hlavičkou v komentáři a nápovědou pro fail2ban |

Filtry v dotazu: `min_hits=`, `service=` (např. `telnet`) a `since=` (ISO datum, nikdy starší než `ttl_days`). Funguje i `?token=<klíč>`, ale klíč pak skončí v logu proxy, proto raději hlavičku. Odpověď má `ETag` (`If-None-Match` vrátí 304), příjemce nad `rate_per_min` dostane 429.

Ukázkové útoky vygenerované správcem se neexportují. Seznam všech blokací pro router je samostatná věc s vlastním typem klíče: [stránka o routeru](alert-router.md#router-si-vsechny-blokace-stahuje-sam-experimentalni).

Ven jdou jen metadata: **nikdy** zachycený payload (loginy, hesla, příkazy). Soukromé adresy a sítě z `auto_block_ignore` se nikdy neexportují. Každé stažení i neúspěšný pokus jde do audit logu (`feed_download`, `feed_auth_fail`; samotný klíč nikdy). Skóre je `zásahy + 10 × (služby − 1)`.

Na internet vystavte jen `/feed/` (reverzní proxy, která nepustí nic jiného); zbytek API zůstává jen v lokální síti.

## Návnadová hra

Útočník v SSH pasti (část relací, `[honeypot] maze_share`) může najít program pro „obnovu klíče“: bludiště, jehož třetí úroveň nikdy neskončí. Hra odpovídá i na HTTP pasti na `/recover`. Nic se nespouští. Ve výchozím stavu zapnuto, `maze = false` ji vypne. Sentinel dostane nález, když někdo hraje a když je použit token z návnadového souboru agenta. Všechny pasti pohromadě a jak je vyzkoušet: [Pasti](../admin/traps.md).

Je-li nastaveno `[honeypot] decoy_secret`, nepodepsané tokeny návnad se neuznávají. Dokud někteří agenti tajemství nemají, ponechá je `decoy_accept_unsigned = true` v platnosti. Bez tajemství se nic nemění.

Od Alertu 2026.12.098 (vše ve výchozím stavu vypnuté): `lure = true` ukáže hru týmž adresám tam, kam se útočníci dívají, a udělá ji bohatší, `fake_gpu = true` nechá SSH past předstírat grafické karty a `web_maze = true` přidá na HTTP past druhé, [webové bludiště](../admin/traps.md#web-maze) pro útočné agenty (`web_maze_hold` = kolik minut před blokací zdroje, který v něm je). Podrobnosti: [Pasti](../admin/traps.md).

## Vyhodnocení pasti {#trap-evaluation}

Uživatelská nabídka → *Vyhodnocení pasti* (od Alertu 2026.12.098; aplikace Sentinel ho čte přes `/api/phone/trap-eval`). Jen čte uložené záznamy, za 1, 7, 30 nebo 90 dní.

- **Druhy SSH relací** s příkazy: skript, spíš člověk, spíš AI agent, nevíme. Jsou to odhady z podoby napsaných příkazů (stisky kláves se neměří); pravidla jsou vypsaná na stránce.
- **Pokus s výzvou** (`notice`): obě skupiny, první relace každé adresy, Fisherův přesný test a počet relací, které poslechly žádost z výzvy. Začátek měření je čas zadaný na stránce, jinak `[honeypot] notice_since` (např. `2026-12-27T13:25`), jinak čas, kdy se při startu poprvé objevil změněný text výzvy, jinak všechny záznamy.
- **Návnadová hra:** kolik adres ji našlo a hrálo a jak daleko se dostaly.

Výsledek se drží 5 minut; čte se nejvýš 300000 nejnovějších SSH záznamů.
