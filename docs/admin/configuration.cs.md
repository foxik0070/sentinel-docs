# Konfigurace

Celý Sentinel se nastavuje jedním souborem **`/etc/sentinel/config.yaml`**. Vzor se všemi klíči a komentáři je v `/opt/sentinel-commander/config.yaml.example`.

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
- **Restart** (`systemctl restart sentinel-commander`) je potřeba po změně `web.host`, `web.port`, `https`, `secret_key` a `socketio_allowed_origins`.
- Chyba v configu Sentinel **neshodí**: chybná hodnota se zapíše do logu a použije se výchozí.

!!! tip "Před uložením na produkci vždy zkontrolujte"
    ```bash
    sudo /opt/sentinel-commander/venv/bin/python -m sentinel --check-config
    ```
    Vypíše chyby a vrátí nenulový kód — hodí se i do Ansible / CI.

Některá nastavení jde měnit i z webového rozhraní (Nastavení); Sentinel je pak zapíše zpět do `config.yaml`.

## Přehled sekcí

| Sekce / klíč | K čemu | Kapitola |
|---|---|---|
| `instance_name` | název v záhlaví a v titulku upozornění | — |
| `web` | adresa (adresa nebo název rozhraní), port, lokální účet správce a čtenáře (`password_hash` / `viewer_password_hash` berou hash bcrypt a mají přednost před prostým `password` / `viewer_password`), `secret_key`; zástupná hesla se nahrazují, viz [Zabezpečení instalace](hardening.md) | [Instalace](installation.md) |
| `https` | HTTPS přímo v Sentinelu (cert_file, key_file) | [Instalace](installation.md) |
| `ldap` | přihlašování firemními účty, mapování rolí | [Přístup a role](access.md) |
| `log_dir`, `data_dir`, `plugin_dir`, `docs_dir`, `security_log_file` | cesty k logům, datům, detektorům, dokumentaci, trvalé historii bezpečnostních událostí (výchozí `/var/log/sentinel-commander/security.log`) | níže |
| `log_groups` | skupiny logů v prohlížeči logů | — |
| `detectors` | které detektory běží a nad jakými logy | níže |
| `ai_gateway`, `ollama_*`, `ollama_extra_body`, `embedding_ollama_url` | jazykový model pro chat, analýzy a znalostní bázi | [AI](ai.md) |
| `teams_channels`, `slack`, `webhook`, `mqtt`, `smtp` | kanály upozornění pro celou instanci | [Kanály upozornění](channels.md) |
| `notify_digest_hour` | hodina denního souhrnu (výchozí 8) | [Kanály upozornění](channels.md) |
| `notify_internal_hosts` | stroje ve vnitřní síti, na které smějí osobní cesty, služba pro aplikaci v telefonu a společné kanály Teams (výchozí žádné) | [Kanály upozornění](channels.md#stroje-ve-vnitrni-siti) |
| `notify_ha_hosts` | jediné servery Home Assistantu, které smějí použít operátor a viewer; když chybí, platí stroje z `notify_internal_hosts` | [Kanály upozornění](channels.md#stroje-ve-vnitrni-siti) |
| `duty` | kdo má službu, čte se z tabulky Google (výchozí nic = vypnuto) | [Služby dne](duty.md) |
| `ai_digest_hour`, `weekly_report`, `display_tz`, `channel_colors`, `chat_logs_*`, `rag_learn_resolved` | AI souhrn, týdenní report, časové pásmo, barvy, výřezy logů v chatu, učení z vyřešených incidentů | [níže](#reporty-souhrny-a-zobrazeni) |
| `auto_register_token` | sdílený token pro automatickou registraci agentů | [Agenti](agents.md) |
| `inbound_webhook`, `prometheus`, `self_monitor` | příjem cizích alertů, metriky, hlídání Sentinelu zvenku | [Kanály upozornění](channels.md) |
| `db_retention_days`, `problem_retention_days` | jak dlouho se drží data | [Údržba](maintenance.md) |
| `input_stale_hours` | hlídání, že detektory dostávají čerstvá data | [Údržba](maintenance.md) |
| `snapshot_logs`, `snapshot_settle_seconds` | logy, které sběrač přepisuje celé, a jak dlouho čekat, až budou úplné | [Sentinel Plugins](../components/plugins.md#logy-prepisovane-cele) |
| `agent_primary_detectors`, `agent_primary_minutes` | co hlásí agent místo detektoru (bez duplicit) | níže |
| `auto_remediation_*` | AI návrhy oprav — kdy a jak často | [Automatická reakce](../components/auto-response.md) |
| `autonomy` | samostatné zásahy (výchozí vypnuto) | [Automatická reakce](../components/auto-response.md) |
| `metric_kinds`, `metric_groups` | význam a seskupení metrik senzorů pro predikce | níže |
| `security` | limity přihlášení, rate limit, whitelist; `api_key_rate_limits`: požadavků za minutu na API klíč podle scope (výchozí: read 600, read:root 60, write 300, admin 300; 0 = bez limitu); `max_connections_per_address`: otevřená spojení jedné adresy (výchozí 128, 0 = bez limitu; adresy v `trusted_proxies` se nepočítají) | [Přístup a role](access.md) |
| `socketio_allowed_origins` | další původy, které smějí otevřít živé spojení Socket.IO | níže |
| `geoip_db`, `geoip_asn_db`, `ip_info` | lokální databáze GeoLite2; údaje zobrazované u IP adres | níže |
| `prompts` | texty zadání pro AI | — |
| `rt` | integrace RT (`url`, `user`, `pass`); certifikát se ověřuje — `ca_bundle` pro interní CA, `verify_tls: false` jen pro RT s vlastním podpisem | — |
| `agentless_scan` | síťový pohled na stroje bez agenta (jen TCP spojení, vypnuto, dokud není `enabled`); `allowed_ranges` je povinné | [Security Center](security-center.md) |
| `security_center` | `{enabled: true, exclude_hosts: []}`: nálezy a notifikace Security Center; `exclude_hosts` jsou vzory jmen strojů (`mgmt*`), které nálezy nedostanou | [Security Center](security-center.md) |
| `root_known_external` | známý externí přístup (dodavatel, smluvní partner): seznam `{owner: "jmeno@dodavatel.example" (vzor vlastníka klíče), source: "10.0.17.0/24" (adresa nebo síť, nebo seznam), note}`. Root relace, která odpovídá OBOJÍMU, se zapíše do root auditu a jednou oznámí, ale neotevře nález, dokud je každá otevřená relace na stroji takový přístup; jakákoli jiná relace nález drží otevřený. Pravidlo bez skutečného vzoru vlastníka nebo bez zdroje se zahodí | [Přístup a role](access.md) |
| `root_login_learn_days` | kolik prvních dní stroje se přihlášení roota přes SSH jen učí (výchozí 7, 0–90); potom je přihlášení z adresy s klíčem, který Sentinel neviděl, nález (agent 2026.12.126 nebo novější) | [Přístup a role](access.md#prihlaseni-roota-pres-ssh) |
| `agent_protocol` | `signature` (`off` / `verify` výchozí / `require`: odmítat nepodepsané požadavky agentů), `token_rotate_days` (0 = vypnuto), `pause_reactions` (`true` = každý agent, který to umí, přestane jednat a jen hlásí plány) | [Agenti](agents.md) |
| `agent_relays` | jména strojů, které smějí předávat hlášení ostatních (Sentinel Proxy), jak jsou v seznamu agentů; výchozí žádné. Každý stroj si hlášení dál podepisuje sám. Čte se **při startu** | [Sentinel Proxy](../components/proxy.md#nastaveni-v-sentinelu) |
| `agent_relay_max_age_hours` | jak staré smí být hlášení uložené v proxy, když dorazí, 1 až 168 (výchozí 72); nikdy méně než `queue_hours` v proxy. Čte se **při startu** | [Sentinel Proxy](../components/proxy.md#doruceno-pozdeji) |
| `trusted_proxies` | adresy reverzních proxy a Sentinel Proxy, které smějí říct adresu klienta v `X-Forwarded-For` (výchozí `127.0.0.1`, `::1`). Zadaný seznam nahradí výchozí. Čte se **při startu** | [Instalace](installation.md), [Sentinel Proxy](../components/proxy.md#prvni-instalace) |
| `alert_url` | adresa Sentinel Alertu, jak ji vidí prohlížeč; přidá tlačítko „V Alertu“ u každé IP adresy v detailu incidentu (jen `http(s)://`, prázdné = bez tlačítka) | [Alert](../components/alert.md) |
| `sso` | jednotné přihlášení do Sentinel Alertu: `enabled` (výchozí vypnuto), `secret` (32+ znaků, stejné jako `[sso] secret` v Alertu), `ttl_seconds` (10–60, výchozí 60); vyžaduje `alert_url`. Přidá do uživatelské nabídky *Otevřít Alert*; admin/superadmin jsou v Alertu admin, ostatní viewer. Používá ho i aplikace v telefonu, aby ukázala glóbus Alertu, jen pro čtení | [Alert](../components/alert.md) |
| `hsts_seconds` | `max-age` hlavičky `Strict-Transport-Security` přes HTTPS; `0` = vypnuto (výchozí). Vypnuto záměrně: HSTS zakazuje i proklik přes varování o certifikátu, zapněte jen s certifikátem, kterému prohlížeče věří | — |
| `hw` | přihlášení, kterým se HW proxy hlásí na zařízení sentinel-hw (`web_user`, `web_pass`); účet Sentinelu se na zařízení nikdy neposílá | [HW robot](../components/hw.md) |

### Další klíče

| Klíč | Co dělá | Více |
|---|---|---|
| `aegis_blocking` | co a jak blokuje síťová sonda; co nikdy neblokovat, vlastní sítě | [Aegis](../components/aegis.md) |
| `auto_remediation_enabled`, `auto_remediation_scope`, `auto_remediation_repeat_hours` | zda se navrhují opravy, pro `critical` nebo `all` nálezy, a po kolika hodinách znovu tatáž | [Automatická reakce](../components/auto-response.md) |
| `auto_resolve_missing_count` | nález se zavře po tolika hlášeních agenta bez něj (výchozí 3) | — |
| `auto_tags` | seznam `{plugin nebo host nebo channel: vzor, tag}`: štítky pro nové nálezy | — |
| `backup` | `enabled`, `interval_hours`, `keep`, `dir`, `include_config`, `public_key` | [Zálohy](backups.md) |
| `host_cluster_rules`, `default_cluster` | cluster stroje podle části jeho jména (platí první shoda); náhradní hodnota (`INFRA`) | — |
| `dashboard` | `url`, `secret`: schvalování nové nástěnné obrazovky na `/dashboard/approve` (výchozí vypnuto) | [Přístup a role](access.md#sparovani-nastenne-obrazovky) |
| `deployment_logins` | seznam `{from, key}`: SSH přihlášení vašich nasazovacích nástrojů, která se nehlásí jako novinka | — |
| `fim` | `enabled` (výchozí vypnuto), `paths`: soubory na stroji Sentinelu hlídané proti změně | — |
| `ha_thresholds` | meze senzorů Home Assistant (baterie, teploty, napětí, proud, selhání tisku) | — |
| `ignored_failed_services`, `low_impact_services` | selhané jednotky, které se nehlásí; vlastní služby, jejichž restart má malý dopad | — |
| `knowledge_base_file` | soubor znalostní báze | [AI](ai.md) |
| `ollama_api_key`, `ollama_num_ctx` | klíč k API modelu; velikost jeho kontextu | [AI](ai.md) |
| `selfcheck` | `cert_file`, `cert_days`: hlídání certifikátu reverzní proxy | [Samokontrola](self-check.md) |
| `snmp_poll` | `enabled`, `interval`, `targets`: hodnoty čtené přes SNMP do telemetrie | — |
| `ssh_execution` | `key_path`, `user`, `jump_host` pro akce přes SSH | [Automatická reakce](../components/auto-response.md) |
| `telemetry_alerts`, `temperature_hosts` | pevné meze `{metric, above, channel}`; stroje, jejichž teplota se hlídá (prázdné = všechny) | — |
| `telemetry_aggregate_after_hours` | surová telemetrie starší než tolik hodin se zprůměruje po hodinách (0 = nikdy) | [Údržba](maintenance.md) |
| `worker_threads` | počet vláken zpracovávajících řádky logů (1–64) | — |
| `agent_heartbeat_timeout` | po kolika sekundách bez hlášení je agent offline (výchozí 180); hodnota nastavená u agenta ve webu má přednost | [Agenti](agents.md) |
| `ai_sessions_retention_days`, `ai_sessions_history_per_host`, `ai_sessions_stale_minutes` | zachycené AI relace: kolik dní se drží ukončené (30), kolik ukončených se drží a ukazuje na stroj (30), po kolika minutách bez potvrzení se relace uzavře (30) | [Audit a relace](audit.md) |
| `ai_timeout_seconds` | jak dlouho smí trvat jeden dotaz na model (výchozí 180) | [AI](ai.md) |
| `api_audit` | záznam volání API a neúspěšných požadavků: `enabled` (výchozí vypnuto), `retention_days` (30); meze na adresu pro přehled podezřelých volání: `auth_fails` (10), `read_burst` (500), `probe_paths` (20) | [Audit a relace](audit.md) |
| `api_watch` | na požadavek na hlídanou adresu se odpoví „nenalezeno“ a založí se kritický nález (ze samotného stroje Sentinelu jen záznam, pokud není `alert_loopback`). `enabled` (výchozí **zapnuto**); seznamy `paths`, `link_paths`, `credentials`, `records` — prázdný seznam se při prvním startu vygeneruje, na každé instalaci jiný | — |
| `auto_severity_enabled` | model odhadne závažnost nového nálezu, který přišel bez ní (výchozí vypnuto) | [AI](ai.md) |
| `documentation_url` | adresa vlastní dokumentace: odkaz na ni vedle okna dokumentace (výchozí žádná) | — |
| `excluded_client_ips` | seznam adres, které se neukazují mezi připojenými klienty | — |
| `gitea` | `url`, `token`, `repo` (`vlastník/název`): nový nález kanálu `security` nebo `root` tam založí i issue; potřeba jsou všechny tři | — |
| `infrastructure_mapping` | seznam `{name, pattern, mgmt_node, hosts}`: `pattern` (jméno logu, `*` povolena) určuje cluster toho, co se z něj přečte, `mgmt_node` je stroj, kde běží akce pro cluster | [Automatická reakce](../components/auto-response.md) |
| `ip_whitelist` | pro roli (nebo `*` pro role bez vlastní položky) seznam adres a sítí, odkud se smí přihlásit a používat API; výchozí nic = odkudkoli | [Přístupy a role](access.md) |
| `issue_history_retention_days` | jak dlouho se drží historie ukončených nálezů (výchozí 90 dní) | [Zálohy](backups.md) |
| `lifecycle` | `stale_ttl_by_severity`: po kolika hodinách se zavře nález, který nikdo neopakuje (`critical` 48, `high` 24, `medium` 12, `low` 6, `default` 24; 0 = nikdy), `stale_ack_multiplier` (2) pro potvrzené, `sys_err_ignore_patterns_extra`: regulární výrazy řádků logu, které nejsou systémovou chybou | — |
| `notify_channels` | kanály, jejichž nálezy jdou do společného Teams kanálu instance (výchozí `[security, clusters]`); reporty se posílají vždy | [Kanály upozornění](channels.md) |
| `overwatch_node_retention_days` | uzel clusteru, který tolik dní nikdo nehlásil, zmizí z přehledu clusteru (výchozí 14) | [Agenti](agents.md) |
| `root_audit_stale_minutes`, `root_audit_history_per_cluster` | root relace nepotvrzená tak dlouho se uzavře (30 minut); kolik posledních root relací se ukazuje na cluster (30) | [Audit a relace](audit.md) |
| `telemetry_normal_ranges` | seznam `{metric, min, max}` (`*` v `metric` povolena): hodnota uvnitř mezí není anomálie. Výchozí: metriky napětí 207–253; váš seznam ji **nahrazuje** | — |
| `topology` | mapa sítě: `manual_links` (`{from, to, label}`), `snmp_targets` (`{host, community, version}`: sousedé z CDP/LLDP, potřebuje `snmpwalk`), `snmp_poll_interval` (300 s) | — |
| `user_scope` | oprávnění a rozsah strojů po uživatelích: `enabled` (zapnuto, pokud není `false`; samo nikoho neomezí), `new_users: minimal` | [Oprávnění a rozsah strojů](permissions.md) |
| `vulnerabilities` | porovnání nainstalovaných balíčků s daty o zranitelnostech: `enabled` (výchozí zapnuto), `refresh_hours` (24), `fetch_details` (zapnuto); vlastní `https://` zdroje `osv_base`, `osv_api`, `kev_url`, `epss_url` | [Zranitelnosti](vulnerabilities.md) |
| `windows_ingest_key` | tajemství, které stroje s Windows posílají jako `Authorization: Bearer …` na `/api/ingest/windows`; prázdné (výchozí) = vypnuto; nejvýš 500 jmen strojů | — |

## Detektory

Detektor čte logy, které do `log_dir` zapisuje vaše aplikace nebo jiný systém (se Sentinelem přicházejí jen `system_detector` a `services_detector`, viz [Detektory a pluginy](../components/plugins.md)). Každý řádek v `detectors` říká, který detektor nad kterým souborem běží:

```yaml
plugin_dir:                      # hledá se v tomto pořadí; při shodě jmen vyhrává první
  - /opt/sentinel-commander/sentinel/plugins
  - /opt/sentinel-custom
detectors:
  - plugin: services_detector
    match_pattern: services.log  # jméno souboru (lze použít * a ?)
    enabled: true
  - plugin: app_errors           # váš vlastní detektor
    match_pattern: myapp.log
    enabled: true
    params: {}                   # parametry konkrétního detektoru
  - plugin: system_detector
    match_pattern: system.log
    enabled: true
    stale_hours: 0               # 0 = nehlídat čerstvost vstupu (zdroj píše jen při události)
```

!!! warning "Sentinel hlídá sám sebe"
    - Detektor, který je v configu, ale nenačetl se, založí nález **SENTINEL · detectors_missing**.
    - Když se vstupní log detektoru nezměnil déle než `input_stale_hours` (24 h), založí se nález **SENTINEL · stale_input** pro daný detektor — jinak by hlásil „vše v pořádku“ nad zamrzlými daty. Volbou `ok_match` lze navíc vyžadovat řádek o úspěchu, viz [Sentinel Plugins](../components/plugins.md).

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
| `geoip_db` | `/var/lib/sentinel-commander/GeoLite2-City.mmdb` | Lokální databáze GeoLite2 City (čtená přes `maxminddb`), podle které se na mapě umístí agenti s veřejnou IP a u veřejných adres se ukáže země. Bez souboru agenti na mapě nejsou; žádná adresa se neposílá externí službě. |
| `geoip_asn_db` | `/var/lib/sentinel-commander/GeoLite2-ASN.mmdb` | Lokální databáze GeoLite2 ASN — poskytovatel veřejných adres |
| `ip_info.enabled` | `true` | ukazovat u IP, co se o ní ví — v nálezech, upozorněních, u klientů, relací a v auditu uživatelů |
| `ip_info.ptr_public` | `false` | hledat jméno z DNS i u **veřejných** adres (reverzní dotaz jde na DNS server, který ovládá majitel adresy) |
| `ip_info.vpn_user_pattern` | `^vpn-([A-Za-z0-9_.-]+?)\.` | regulární výraz, který ze jména v DNS vezme uživatele VPN |
| `ip_info.vpn_networks` | `[]` | sítě (CIDR), jejichž adresy se označí jako VPN |

```yaml
socketio_allowed_origins: []
geoip_db: /var/lib/sentinel-commander/GeoLite2-City.mmdb
geoip_asn_db: /var/lib/sentinel-commander/GeoLite2-ASN.mmdb
ip_info:
  enabled: true
  ptr_public: false
  vpn_networks: [10.8.0.0/16]
```

Mapa sama je offline: kreslí přibalené obrysy států, žádné mapové dlaždice se nestahují. Databáze GeoLite2 není součástí balíčku; stáhněte ji od MaxMind (bezplatný účet) a aktualizujte sami.

## Reporty, souhrny a zobrazení

| Klíč | Výchozí | Význam |
|---|---|---|
| `ai_digest_hour` | `7` | hodina (0–23, čas serveru) denního AI souhrnu posledních 24 h; `-1` ho vypne |
| `weekly_report.day` | `0` | den v týdnu týdenního reportu, `0` = pondělí … `6` = neděle |
| `weekly_report.hour` | `8` | hodina týdenního reportu |
| `display_tz` | prázdné (UTC) | název časového pásma (např. `Europe/Prague`) pro API převodu času (`/api/timezone/*`); ostatní časy to neovlivní. Vyžaduje modul `pytz`, jinak UTC |
| `channel_colors` | viz níže | barvy kanálů na kartách incidentů; přepíší se jen klíče, které uvedete |
| `chat_logs_max_files` | `5` | kolik souborů logů chat posílá modelu (jen soubory, na které ukazují aktivní incidenty) |
| `chat_logs_lines` | `40` | kolik posledních řádků z každého takového souboru |
| `rag_learn_resolved` | `true` | po vyřešení incidentu s komentáři se incident i komentáře uloží do znalostní báze pro budoucí odpovědi |

```yaml
ai_digest_hour: 7
weekly_report: {day: 0, hour: 8}
display_tz: Europe/Prague
channel_colors:                  # název kanálu (na velikosti nezáleží): barva
  SECURITY: "#dc3545"
  INFRA: "#17a2b8"
```

Vestavěné barvy mají kanály `SECURITY`, `INFRA`, `ICINGA`, `ROOT`, `LOGIN` a `AGENT`. S `chat_logs_max_files: 0` chat modelu žádné výřezy logů neposílá.

## Životní cyklus incidentů

| Klíč | Výchozí | Význam |
|---|---|---|
| `auto_resolve_hours` | `4` | aktivní incident stroje, jehož agent je ONLINE, ale incident se tolik hodin nehlásil, se zavře automaticky. Co agent neopakuje v každém hlášení (nálezy ze sbíraných logů a úloh serveru, jednorázové události alert mostu a hardwarových zařízení), dostane nejméně 26 hodin; některé nálezy zavírá jen člověk nebo jejich zdroj, čas nikdy |
| `issue_expiry_days` | `{}` | po kanálech (`kanál: dny`, lze i desetinně): aktivní incidenty neviděné tak dlouho se zavřou. Na velikosti písmen v názvu kanálu nezáleží |
| `auto_duplicate_enabled` | `true` | nový incident se porovná s aktivními a při podobnosti se přidá upozornění na možný duplikát |
| `process_rotated_logs` | `false` | při startu se přečtou i řádky z čerstvě rotovaných logů (`*.log.1`, `*.log.1.gz`, do 24 h staré, posledních 500 řádků), aby se neztratily řádky zapsané mezi rotací a startem |
| `telemetry_anomaly_ignore` | `[ai_sessions]` | vzory názvů metrik (`*` a `?`), které se z detekce anomálií vynechají. Uvedený seznam výchozí **nahrazuje** |
| `root_audit_jump_hosts` | `[]` | adresy, sítě (CIDR) nebo vzory DNS jmen skokových strojů; root relace, která z nich přišla, se označí jako přes skokový stroj |
| `ssh_update_check_enabled` | `false` | každých `ssh_update_check_interval` sekund (výchozí `3600`) se Sentinel přes SSH podle jména připojí ke každému ONLINE agentovi a spočítá aktualizace `apt`; zakládá incident `UPDATES|<stroj>`. Jen systémy rodiny Debian; přednost má kontrola aktualizací v samotném agentovi |

```yaml
auto_resolve_hours: 4
issue_expiry_days:
  infra: 3
  security: 14
telemetry_anomaly_ignore: ["ai_sessions", "sensor.test_*"]
root_audit_jump_hosts: ["192.0.2.0/24", "jump*.example.org"]
```

### Pravidla eskalace a úrovně služeb

`escalation_rules` zvyšují závažnost incidentů, které zůstávají otevřené. Sentinel každou minutu projde aktivní incidenty (ne potvrzené); použije první pravidlo, jehož stáří a kanál sedí a jehož závažnost je vyšší než aktuální, a pošle upozornění s kontextem. `sla_rules` určují časový limit po kanálech: starší incidenty se v týdenním reportu počítají jako porušení SLA a v seznamu triage se řadí výš.

| Pole | Význam |
|---|---|
| `escalation_rules[].after_hours` | povinné; stáří incidentu v hodinách (chybí-li, bere se 24, ale `--check-config` pravidlo bez něj ohlásí) |
| `escalation_rules[].severity` | nová závažnost: `low`, `medium`, `high` (výchozí), `critical` |
| `escalation_rules[].channels` | názvy kanálů oddělené čárkou, nebo `"*"` (výchozí) |
| `sla_rules[].channel` | povinné; název kanálu |
| `sla_rules[].hours` | povinné; limit v hodinách |

```yaml
escalation_rules:
  - {after_hours: 4,  severity: high,     channels: "security,root"}
  - {after_hours: 12, severity: critical, channels: "*"}
sla_rules:
  - {channel: security, hours: 2}
  - {channel: infra, hours: 8}
```

## Hlídání ze Sentinelu

| Klíč | Význam |
|---|---|
| `heartbeat_urls` | seznam adres kontrolovaných každou minutu; položka má `name`, `url` a volitelně `timeout_s` (výchozí 10) a `failures` (výchozí 3, od Sentinelu 2027.01.001). Stav HTTP 400 a víc nebo žádná odpověď tolikrát za sebou založí incident `HEARTBEAT|<name>`; u adres `https://` certifikát, kterému za 14 dní nebo dřív vyprší platnost, založí `SSL_EXPIRY|<name>` |
| `dns_checks` | seznam domén kontrolovaných každou hodinu; položka je doména nebo `{domain, types}` (výchozí typ `A`). Selhání dotazu založí `DNS_FAIL|<doména>|<typ>` (high), změněná odpověď `DNS_CHANGE|<doména>` (medium). Vyžaduje modul `dnspython` |
| `slo_targets` | cíl dostupnosti v procentech po strojích pro pohled SLO (`/api/analytics/slo`); `default` platí pro stroje bez vlastní hodnoty (vestavěných `99.9`). Vaše hodnoty se přidají k výchozí |
| `influxdb` | export telemetrie do InfluxDB 2.x: `url`, `token`, `org` (výchozí `sentinel`), `bucket` (výchozí `sentinel`). Aktivní jen když jsou nastavené `url` a `token` |

```yaml
heartbeat_urls:
  - {name: status-page, url: "https://status.example.org/health", timeout_s: 10}
dns_checks:
  - {domain: example.org, types: [A, MX]}
slo_targets: {default: 99.9, web01.example.org: 99.5}
influxdb: {url: "http://192.0.2.20:8086", token: <token>, org: sentinel, bucket: sentinel}
```

!!! note "Klíče bez účinku"
    `prometheus.pushgateway_url` a `homeassistant.notify_service` se načtou, ale nic je nepoužívá (Prometheus si metriky stahuje sám, Home Assistant se obsluhuje přes webhook); neuvádějte je.
### Příjem syslogu a SNMP trapů

Oba naslouchají na UDP, které nemá žádné ověření, proto omezte, kdo smí posílat:

```yaml
syslog_receiver:
  enabled: true
  port: 1514                          # pod 1024 je potřeba root nebo cap_net_bind_service
  allowed_sources: ["192.0.2.0/24"]   # prázdné nebo chybějící = libovolná adresa
  rate_limit_per_minute: 600          # na zdrojovou adresu; 0 = bez limitu
snmp_trap:
  enabled: true
  port: 1162
  community: ""                       # prázdné = přijmout vše
  allowed_sources: ["192.0.2.0/24"]
  rate_limit_per_minute: 600
```

Výchozí limit je 600 zpráv za minutu z jedné adresy; zbytek té minuty se zahodí a jednou zapíše do logu. U syslogu se do limitu počítají jen zprávy, které projdou filtrem závažnosti. Zdrojovou adresu UDP paketu lze podvrhnout, proto port zároveň zavřete na firewallu zvenku.

### Kontrola webu samotného Sentinelu

Vlastní kontrola zdraví načte web bez přihlášení a nenásleduje přesměrování (200, 401 a 302 znamenají, že běží) a ověří, že odpovídá databáze. V přihlašovacím logu po ní nezůstávají neúspěšné pokusy.

## Minimální úplný příklad

```yaml
instance_name: PROVOZ
web: {host: 0.0.0.0, port: 5050, username: admin, password: <heslo>, secret_key: <náhodný>}
log_dir: /var/log/sentinel-commander/logs
plugin_dir: /opt/sentinel-commander/sentinel/plugins
detectors:
  - {plugin: system_detector, match_pattern: system.log, enabled: true}
  - {plugin: services_detector, match_pattern: services.log, enabled: true}
ollama_url: http://localhost:11434/v1/chat/completions
ollama_model: llama3.2
smtp: {host: smtp.example.com, port: 587, user: sentinel, pass: <heslo>, from: sentinel@example.com}
```
