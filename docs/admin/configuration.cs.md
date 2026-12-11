# Konfigurace

Celý Sentinel se nastavuje jedním souborem **`/etc/sentinel/config.yaml`**. Vzor se všemi klíči a komentáři je v `/opt/Sentinel/config.yaml.example`.

## Jak se konfigurace načítá

```mermaid
flowchart LR
    E["upravíte<br/>config.yaml"] --> W["Sentinel zjistí změnu<br/>(sleduje soubor)"]
    W --> V{"kontrola"}
    V -->|chyba typu / hodnoty| L["zapíše varování do logu<br/>a použije výchozí hodnotu"]
    V -->|v pořádku| R["načte znovu config,<br/>vzory a detektory"]
    L --> R
```

- Většina změn se projeví **do pár sekund po uložení** — bez restartu.
- **Restart** (`systemctl restart sentinel`) je potřeba po změně `web.host`, `web.port`, `https`, `secret_key` a `socketio_allowed_origins`.
- Chyba v configu Sentinel **neshodí**: chybná hodnota se zapíše do logu a použije se výchozí.

!!! tip "Před uložením na produkci vždy zkontrolujte"
    ```bash
    sudo /opt/Sentinel/venv/bin/python -m sentinel --check-config
    ```
    Vypíše chyby a vrátí nenulový kód — hodí se i do Ansible / CI.

Některá nastavení jde měnit i z webového rozhraní (Nastavení); Sentinel je pak zapíše zpět do `config.yaml`.

## Přehled sekcí

| Sekce / klíč | K čemu | Kapitola |
|---|---|---|
| `instance_name` | název v horní liště a v titulku upozornění | — |
| `web` | adresa, port, lokální účet správce a čtenáře, `secret_key` | [Instalace](installation.md) |
| `https` | HTTPS přímo v Sentinelu (cert_file, key_file) | [Instalace](installation.md) |
| `ldap` | přihlašování firemními účty, mapování rolí | [Přístup a role](access.md) |
| `log_dir`, `data_dir`, `plugin_dir`, `docs_dir` | cesty k logům, datům, detektorům, dokumentaci | níže |
| `log_groups` | skupiny logů v prohlížeči logů | — |
| `detectors` | které detektory běží a nad jakými logy | níže |
| `ai_gateway`, `ollama_*`, `ollama_extra_body`, `embedding_ollama_url` | jazykový model pro chat, analýzy a znalostní bázi | [AI](ai.md) |
| `teams_channels`, `slack`, `webhook`, `mqtt`, `smtp` | kanály upozornění pro celou instanci | [Kanály upozornění](channels.md) |
| `notify_digest_hour` | hodina denního souhrnu (výchozí 8) | [Kanály upozornění](channels.md) |
| `auto_register_token` | sdílený token pro automatickou registraci agentů | [Agenti](agents.md) |
| `inbound_webhook`, `prometheus`, `self_monitor` | příjem cizích alertů, metriky, hlídání Sentinelu zvenku | [Kanály upozornění](channels.md) |
| `db_retention_days`, `problem_retention_days` | jak dlouho se drží data | [Údržba](maintenance.md) |
| `input_stale_hours` | hlídání, že detektory dostávají čerstvá data | [Údržba](maintenance.md) |
| `agent_primary_detectors`, `agent_primary_minutes` | co hlásí agent místo detektoru (bez duplicit) | níže |
| `auto_remediation_*` | AI návrhy oprav — kdy a jak často | [Automatická reakce](../components/auto-response.md) |
| `autonomy` | samostatné zásahy (výchozí vypnuto) | [Automatická reakce](../components/auto-response.md) |
| `metric_kinds`, `metric_groups` | význam a seskupení metrik senzorů pro predikce | níže |
| `security` | limity přihlášení, rate limit, whitelist | [Přístup a role](access.md) |
| `socketio_allowed_origins` | další původy, které smějí otevřít živé spojení Socket.IO | níže |
| `geoip_db`, `geoip_asn_db`, `ip_info` | lokální databáze GeoLite2; údaje zobrazované u IP adres | níže |
| `prompts` | texty zadání pro AI | — |

## Detektory

Detektor čte logy, které do `log_dir` zapisuje sběrač (např. sentinel-overhealth) nebo jiný systém. Každý řádek v `detectors` říká, který detektor nad kterým souborem běží:

```yaml
plugin_dir:                      # hledá se v tomto pořadí; při shodě jmen vyhrává první
  - /opt/Sentinel/sentinel/plugins
  - /opt/sentinel-plugins
detectors:
  - plugin: services_detector
    match_pattern: services.log  # jméno souboru (lze použít * a ?)
    enabled: true
  - plugin: capacity_detector
    match_pattern: capacity.log
    enabled: true
    params: {}                   # parametry konkrétního detektoru
  - plugin: system_detector
    match_pattern: system.log
    enabled: true
    stale_hours: 0               # 0 = nehlídat čerstvost vstupu (zdroj píše jen při události)
```

!!! warning "Sentinel hlídá sám sebe"
    - Detektor, který je v configu, ale nenačetl se, založí nález **SENTINEL · detectors_missing**.
    - Když se žádný vstupní log detektoru nezměnil déle než `input_stale_hours` (24 h), založí se **SENTINEL · stale_input** — detektor by jinak hlásil „vše v pořádku“ nad zamrzlými daty.

## Agent vs. detektor

Když stejnou věc hlásí agent i detektor nad logy sběrače (porty, služby, disky, teploty), platí agent. Detektory ze seznamu `agent_primary_detectors` se u stroje, jehož agent se ozval za posledních `agent_primary_minutes` (30) minut, neukládají. Když agent zmlkne, detektor převezme hlášení.

## Pravidla pro metriky senzorů

Pro predikce ze senzorů infrastruktury (metriky, které nehlásí agenti) určíte, co je která metrika:

```yaml
metric_kinds:                    # první pravidlo, které sedí, vyhrává
  - match: "pressure"            # regulární výraz na jméno metriky (bez ohledu na velikost)
    kind: drop_bad               # drop_bad / rise_bad / trend / ignore
    unit: bar
  - match: "temp"
    kind: rise_bad
    change_abs: 3                # „co se mění“ až od změny o 3 jednotky (nebo change_rel: 0.2)
metric_groups:
  - match: "^loop(\\d+)_"        # skupina z části jména
    label: "Skupina {0}"
```

Bez pravidel se metriky jen sledují v části „Co se mění“. Běžný rozsah se počítá z historie — ruční limity nejsou potřeba.

## Živé spojení a mapa agentů

| Klíč | Výchozí | Význam |
|---|---|---|
| `socketio_allowed_origins` | prázdné (jen stejný původ) | Seznam původů (např. `https://dashboard.example.com`), které smějí otevřít spojení Socket.IO z jiného webu. Spojení i tak vyžaduje přihlášení (relace, API klíč nebo Basic). Čte se **při startu** — po změně restartujte. |
| `geoip_db` | `/var/lib/sentinel/GeoLite2-City.mmdb` | Lokální databáze GeoLite2 City (čtená přes `maxminddb`), podle které se na mapě umístí agenti s veřejnou IP a u veřejných adres se ukáže země. Bez souboru agenti na mapě nejsou; žádná adresa se neposílá externí službě. |
| `geoip_asn_db` | `/var/lib/sentinel/GeoLite2-ASN.mmdb` | Lokální databáze GeoLite2 ASN — poskytovatel veřejných adres |
| `ip_info.enabled` | `true` | ukazovat u IP, co se o ní ví — v nálezech, upozorněních, u klientů, relací a v auditu uživatelů |
| `ip_info.ptr_public` | `false` | hledat jméno z DNS i u **veřejných** adres (reverzní dotaz jde na DNS server, který ovládá majitel adresy) |
| `ip_info.vpn_user_pattern` | `^vpn-([A-Za-z0-9_.-]+?)\.` | regulární výraz, který ze jména v DNS vezme uživatele VPN |
| `ip_info.vpn_networks` | `[]` | sítě (CIDR), jejichž adresy se označí jako VPN |

```yaml
socketio_allowed_origins: []
geoip_db: /var/lib/sentinel/GeoLite2-City.mmdb
geoip_asn_db: /var/lib/sentinel/GeoLite2-ASN.mmdb
ip_info:
  enabled: true
  ptr_public: false
  vpn_networks: [10.8.0.0/16]
```

Mapa sama je offline: kreslí přibalené obrysy států, žádné mapové dlaždice se nestahují. Databáze GeoLite2 není součástí balíčku; stáhněte ji od MaxMind (bezplatný účet) a aktualizujte sami.

## Minimální úplný příklad

```yaml
instance_name: PROVOZ
web: {host: 0.0.0.0, port: 5050, username: admin, password: <heslo>, secret_key: <náhodný>}
log_dir: /var/log/sentinel/logs
plugin_dir: [/opt/Sentinel/sentinel/plugins, /opt/sentinel-plugins]
detectors:
  - {plugin: system_detector, match_pattern: system.log, enabled: true}
  - {plugin: services_detector, match_pattern: services.log, enabled: true}
ollama_url: http://localhost:11434/v1/chat/completions
ollama_model: llama3.2
smtp: {host: smtp.example.com, port: 587, user: sentinel, pass: <heslo>, from: sentinel@example.com}
```
