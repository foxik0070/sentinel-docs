# Sentinel Agent

Agent je **malá služba, která běží na každém sledovaném stroji**. Jednou za minutu prověří, co je na stroji v nepořádku (disky, služby, bezpečnost, aktualizace…), a výsledek pošle Sentinelu. Sám nic neposlouchá a nikdo se k němu nepřipojuje — jen odesílá.

## K čemu je

| Potřebujete… | Agent to dělá takto |
|---|---|
| vědět, že spadla služba nebo zmizel disk | kontroly `services`, `mounts` |
| hlídat místo na discích, paměť, teplotu | `storage`, `memory`, `temperature` (s hysterezí, aby hlášení nekmitala) |
| poznat útok nebo podezřelou změnu | otevřený nový port, root přihlášení, změna SSH klíčů a cronu, reverse shell, rootkit, účet s UID 0 |
| nezapomenout na aktualizace | čekající bezpečnostní aktualizace, potřebný restart po novém jádře |
| vidět trend opotřebení hardware | metriky disků, SMART, ECC a teploty — trend počítá Sentinel |
| volitelně zasáhnout bez člověka | [automatická reakce](auto-response.md) (výchozí nanečisto) |

!!! note "Co agent nedělá"
    Neotevírá žádný port, nepřijímá příkazy ze serveru a neaktualizuje se sám. Kompromitovaný server se tedy přes agenta na stroje nedostane.

## Jak funguje

```mermaid
flowchart LR
    K["Kontroly<br/>(46, postupně)"] --> P["Politika<br/>závažnosti"]
    P --> F{"Delta filtr<br/>změnil se text?"}
    F -->|ano| E["nová událost"]
    F -->|ne| X["nic nového"]
    E --> R["+ potvrzení všech<br/>aktivních problémů"]
    X --> R
    R -->|HTTPS POST| S["Sentinel<br/>/api/v1/agent/ingest"]
    R -.->|server nedostupný| B["vyrovnávací paměť<br/>(max 500 událostí)"]
    B -.->|příště| S
```

1. **Start.** Agent načte `/etc/sentinel/agent_config.yaml` a uložený stav z `/var/lib/sentinel/state.json`. Hned pošle jedno krátké hlášení „spuštěno“ (restart při aktualizaci balíčku se tak vrátí dřív, než server agenta prohlásí za offline), pak počká `boot_delay_sec` (výchozí 90 s), aby po startu stroje stihly naběhnout služby a nehlásilo se nic planě.
2. **Cyklus.** Spustí všechny zapnuté kontroly jednu po druhé. Každá vrátí stav `OK`, `WARNING`, `CRITICAL` nebo `INFO` a textovou zprávu.
3. **Politika závažnosti.** Před odesláním se závažnost srovná podle pevného modelu: `CRITICAL` je vyhrazená znakům útoku, provoz a hardware jsou nejvýš `WARNING`, údržba (aktualizace, restart, certifikáty) je `INFO`. Viz [Závažnost](#zavaznost).
4. **Delta filtr.** Událost se odešle, jen když se **text zprávy** změnil od posledního odeslání. Stejný stav se znovu neposílá.
5. **Potvrzení aktivních problémů.** Výjimka z delta pravidla: všechny ještě trvající problémy se posílají znovu v každém cyklu (celá událost, i s detaily). Server tak ví, že problém pořád trvá; problém, který agent v hlášení vynechá, server po několika hlášeních (`auto_resolve_missing_count`, výchozí 3) sám vyřeší.
6. **Odeslání.** Jeden HTTPS POST se všemi událostmi. Posílá se i prázdné hlášení — to je zároveň „jsem naživu“. Když server neodpoví, události se uloží do vyrovnávací paměti (i na disk) a pošlou se příště.
7. **Pauza** `metrics_push_sec` (výchozí 60 s) a znovu od bodu 2.

!!! tip "Proč to agent dělá takhle"
    Delta filtr šetří síť i server — z tisíce strojů chodí jen změny. Potvrzování aktivních problémů zase zaručí, že po restartu serveru nic „nezmizí“, dokud problém opravdu trvá.

### Kdy server považuje agenta za offline

Server čeká na další hlášení nejvýš `agent_heartbeat_timeout` (výchozí 180 s, nastavuje se na serveru). Doba mezi dvěma hlášeními je **délka cyklu + `metrics_push_sec`**. Trvá-li jedna kontrola minuty, stroj začne „blikat“ online/offline. Proto agent měří délku cyklu a nad `cycle_warn_sec` (výchozí 150 s) to sám nahlásí — se jmény tří nejpomalejších kontrol.

Po vypršení limitu Sentinel založí nález **Agent se nehlásí** (`AGENT|<host>|agent_offline`). Při `SIGTERM` (zastavení služby, vypínání systému) agent pošle poslední hlášení „zastavuji“ s důvodem, takže nález umí říct, že agent **byl zastaven**, a ne že zmizel bez rozloučení.

### Co přesně agent posílá

```json
{
  "timestamp": "2026-12-06T08:00:00+00:00",
  "hostname": "web-01",
  "agent_version": "2026.12.035",
  "os_name": "Debian GNU/Linux 12 (bookworm)",
  "os_id": "debian",
  "events": [
    {"plugin": "agent_storage_capacity_monitor", "target": "/var",
     "status": "WARNING", "message": "..."}
  ],
  "metrics": {"agent_cycle_sec": 2}
}
```

- `events` — změny a potvrzení aktivních problémů. Událost může nést i `code` a `params` (strojově čitelný popis, ze kterého Sentinel skládá srozumitelnou větu), `evidence` (sebrané důkazy) a `auto_response` (výsledek automatické reakce).
- `metrics` — čísla pro grafy a trendy (délka cyklu, metriky hardware).
- `ai_sessions` — seznam běžících AI nástrojů, jen když je zapnutá kontrola AI sezení.
- Verze se čte ze souboru `VERSION` v balíčku; Sentinel ji v tabulce agentů porovná s většinou flotily.
- `os_name` a `os_id` pocházejí z `/etc/os-release`, aby AI navrhovala příkazy pro správnou distribuci.

## Instalace

Podrobný postup krok za krokem (token, balíček, config, ověření) je v kapitole [Nasazení agentů](../admin/agents.md). Ve zkratce:

1. V Sentinelu vytvořte token (ruční registrace nebo sdílený `auto_register_token`).
2. Nainstalujte balíček `sentinel-agent` (`apt` / `dnf`). **Jiná cesta není** — žádný git, žádný virtualenv, žádná samoaktualizace.
3. Vyplňte `/etc/sentinel/agent_config.yaml` (URL serveru a token).
4. `systemctl enable --now sentinel-agent`.

Co balíček instaluje:

| Cesta | Obsah |
|---|---|
| `/opt/sentinel-agent/` | kód agenta, spouští ho systémový `python3` |
| `/usr/lib/systemd/system/sentinel-agent.service` | služba (`Type=notify`, `WatchdogSec=1200s`, `Restart=always`, `RefuseManualStop=yes` — viz [Hlídání agenta](../admin/agents.md#hlidani-agenta)). Vlastní unit do `/etc/systemd/system` nedávejte — přebil by balíčkový. |
| `/etc/sentinel/agent_config.yaml` | konfigurace (práva `0600`, root) |
| `/var/lib/sentinel/` | stav: `state.json` (delta filtr, aktivní problémy, výchozí stavy integrity, vyrovnávací paměť), `agent_token`, kurzory žurnálu |

!!! note "Python"
    Agent běží na systémovém `python3` a potřebuje jen `requests` a `PyYAML` z repozitářů distribuce. Balíček `.rpm` přijme i Python 3.6 (RHEL 8), balíček `.deb` vyžaduje Python 3.9+.

!!! tip "Vlastní token agenta"
    Při registraci sdíleným tokenem dostane agent od serveru **vlastní token** a uloží ho do `/var/lib/sentinel/agent_token` (práva `0600`). Ten má přednost před tokenem v configu, takže ho nepřepíše ani Ansible, který config generuje znovu.

Aktualizace = novější balíček (`apt-get install --only-upgrade sentinel-agent` / `dnf upgrade sentinel-agent`). Balíček službu po aktualizaci restartuje.

## Konfigurace

Soubor `/etc/sentinel/agent_config.yaml`. Povinné jsou jen `sentinel_api.url` a `sentinel_api.token` — bez nich agent hned skončí s jasnou hláškou. **Všechny kontroly jsou ve výchozím stavu vypnuté**, výjimkou jsou `hw_metrics` a hlídání přepnutí `/` jen pro čtení.

### Minimální konfigurace

```yaml
sentinel_api:
  url: https://sentinel.example.com/
  token: <token-agenta>
  hostname: web-01          # jméno v Sentinelu (výchozí: hostname stroje)

checks:
  services:
    - {name: sshd, severity: CRITICAL}
  storage: {enabled: true, paths: [/, /var]}
  memory: {enabled: true}
  system: {monitor_global_systemd: true}
```

### Připojení a běh

| Klíč | Výchozí | Význam |
|---|---|---|
| `sentinel_api.url` | — (povinné) | adresa Sentinelu; `http://` funguje, ale agent varuje, že token jde nešifrovaně |
| `sentinel_api.token` | — (povinné) | token agenta |
| `sentinel_api.hostname` | hostname stroje | jméno, pod kterým se stroj hlásí |
| `sentinel_api.verify_tls` | `true` | ověřovat certifikát serveru |
| `sentinel_api.ca_bundle` | — | cesta k vlastní CA (má přednost před `verify_tls`) |
| `sentinel_api.source_ip` | — | odchozí adresa, když má stroj víc rozhraní (aby se nehlásil dvakrát) |
| `sentinel_api.gzip` | `false` | komprimovat tělo požadavku |
| `agent_core.state_file` | `/var/lib/sentinel/state.json` | uložený stav; vedle něj leží i `agent_token` |
| `agent_core.max_pending_events` | `500` | kolik událostí držet, když server není dostupný |
| `agent_core.max_self_rss_mb` | `0` (vypnuto) | při překročení paměti se agent ukončí a systemd ho čistě spustí znovu |
| `intervals.metrics_push_sec` | `60` | pauza mezi cykly |
| `intervals.boot_delay_sec` | `90` | čekání po startu před prvním cyklem kontrol (hlášení „spuštěno“ odchází hned) |
| `intervals.cycle_warn_sec` | `150` | nahlásit pomalý cyklus (0 = vypnuto); držte pod limitem serveru 180 s |

### Kontroly

Všechny kontroly jsou pod klíčem `checks:`. Tabulka uvádí přepínač, co kontrola hlídá a hlavní parametry s výchozími hodnotami.

| Sekce / přepínač | Co hlídá | Parametry (výchozí) |
|---|---|---|
| `services` (seznam) | služba není `active` ani `inactive` (např. `failed`) | `name`, `severity` (CRITICAL), `confirm_count`; globálně `service_confirm_count: 2`, `service_transient_limit: 5` |
| `mounts` (seznam) | svazek není připojený nebo neodpovídá | `path`, `severity`; `mount_timeout_seconds: 30` (všechny svazky se testují najednou) |
| `storage.enabled` | zaplnění disků a inodů | `paths`, `warn_percent: 85`, `crit_percent: 95` |
| `storage.monitor_raid` | degradované pole v `/proc/mdstat` | — |
| `storage.monitor_wearout` | opotřebení SSD (`smartctl`) | hlásí při zbývající životnosti ≤ 20 % |
| `storage.monitor_disk_health` | celkové zdraví disku SMART | na virtuálních strojích se přeskočí |
| `memory.enabled` | volná paměť a swap | `warn_percent: 85`, `crit_percent: 95`, `monitor_swap: true` |
| `temperature.enabled` | teplota z `/sys/class/thermal` a `hwmon` | `warning: 75.0`, `critical: 85.0` |
| `kernel.monitor_oom` | zabití procesu OOM killerem | — |
| `kernel.monitor_zombies` | zombie procesy | `max_zombies: 5` |
| `kernel.monitor_io_hangs` | procesy zaseknuté ve stavu D | — |
| `kernel.monitor_taint` | „tainted“ jádro | `taint_ignore_bits: [12, 13, 16]` (trvalé bity ovladačů mimo strom jádra) |
| `system.monitor_time_sync` | synchronizace času | — |
| `system.monitor_global_systemd` | selhané jednotky systemd | `systemd_ignore_units`, `systemd_severity` (viz níže) |
| `network.monitor_dns` | překlad jmen | `dns_test_domain: one.one.one.one` (v izolované síti dejte vnitřní jméno) |
| `network.monitor_reachability` | ping na cíle a bránu | `ping_targets`, `ping_gateway: true`, `ping_max_latency_ms: 200` |
| `network.http_checks` (seznam) | HTTP(S) dostupnost | `url`, `expect_status: 200`, `max_latency_ms: 5000` |
| `network.monitor_ip_change` | změna hlavní odchozí adresy | — |
| `network.bandwidth_warn_mbps` | provoz rozhraní nad limit | `0` = vypnuto; `bandwidth_ifaces` |
| `network.monitor_mdns_conflict` | duplicitní jméno v síti (Avahi) | — |
| `network.monitor_conntrack` | plnění tabulky conntrack | — |
| `hardware.monitor_readonly_remount` | svazek přepnutý jen pro čtení | **zapnuto**; `readonly_mounts: ['/']` |
| `hardware.monitor_fans` | ventilátor s 0 ot./min | — |
| `hardware.nut_ups` | UPS přes NUT (na baterii, vybitá) | název UPS pro `upsc` |
| `hardware.monitor_rpi_throttling` | podpětí a škrcení Raspberry Pi | — |
| `netconfig.firewall` / `routes` / `dns` / `vpn` | změna pravidel firewallu, směrování, `resolv.conf`, nový VPN tunel | přepínače `true/false` |
| `security.monitor_ports` | nový naslouchající TCP port | `allowed_ports` (čísla i rozsahy `"5900-5999"`), `baseline_settle_seconds: 300` |
| `security.monitor_root_logins` | přihlášení roota | `root_login_ignore_ips` |
| `security.check_system_updates` | čekající bezpečnostní aktualizace, potřebný restart | `update_grace_hours: 48` (Debian: hlásí se až po této době) |
| `security.scan_cves` | běžící jádro proti známým lokálním CVE | — |
| `security.fail2ban_stats` | počet zablokovaných adres ve fail2ban | `fail2ban_threshold: 50` |
| `security.auth_failures.enabled` | opakovaná neúspěšná přihlášení — počítají se po spojeních: klíče odmítnuté před úspěšným přihlášením (SSH agent nabízí víc klíčů) nejsou selhání; hlášení uvede zdroj, účet a vlastníka nejčastěji zkoušeného klíče z `authorized_keys` (nebo „neznámý klíč“) | `threshold: 20`, `window_minutes: 60`, `unit: sshd`, `ignore_ips` (jen výslovné výjimky — hlásí se i management stroje) |
| `security.monitor_suspicious` | změny kritických souborů, SSH klíčů a cronu, reverse shell, těžba, rootkit (`/etc/ld.so.preload`), UID 0, SUID v `/tmp` | `suspicious_ignore`, `sudo_fail_threshold: 3` |
| `security.forbid_user_ssh_keys` | uživatelé s `~/.ssh/authorized_keys` (jen s `monitor_suspicious`) | `forbid_user_ssh_keys_allow` — účty, které klíče mít smí |
| `security.monitor_raw_sockets` | procesy s raw sockety | — |
| `security.monitor_outbound` | odchozí spojení na podezřelé porty | `suspicious_remote_ports` |
| `security.monitor_priv_groups` | nový člen privilegované skupiny | — |
| `security.pkg_integrity` | kontrolní součty balíčků | jednou týdně |
| `security.check_needrestart` | služby se starými knihovnami | — |
| `security.check_unattended_upgrades` | selhávající automatické aktualizace | — |
| `security.ssl_certs` (seznam cest) | blížící se konec certifikátu | — |
| `user_load.enabled` | uživatel, který zatěžuje stroj | `cpu_percent: 200`, `rss_mb: 16384`, `ignore_users` |
| `ai.monitor_sessions` | kdo spouští AI nástroje a lokální modely | `allowed_users`, `allowed_tools`, `ignore_tools` |
| `backup.pbs.enabled` | Proxmox Backup Server: stáří posledních záloh | `max_age_hours: 30`, `datastores: {jméno: hodiny}`, `ignore_groups` |
| `hw_metrics.enabled` | **nic nehlásí**, jen posílá metriky disků, SMART, ECC a teploty pro trendy | **zapnuto**; `interval_sec: 600` |

!!! tip "Hystereze"
    `storage`, `memory` a `temperature` neskáčou tam a zpět kolem prahu. Nahoru se přejde až po `confirm_count` měřeních po sobě (výchozí 2), dolů až pod práh mínus `hysteresis` (výchozí 5). Oba klíče se dávají do příslušné sekce.

!!! warning "`systemd_ignore_units` nahrazuje výchozí seznam"
    Výchozí seznam ignoruje `session-*.scope`, `user@*.service` a `user-*.slice` (uživatelské relace, které běžně padají s pokaždé jiným číslem). Když nastavíte vlastní seznam, tyto vzory do něj doplňte. Naopak `systemd_severity` výchozí úrovně **rozšiřuje** (má přednost).

### Závažnost

Agent závažnost srovná centrálně, takže ji jednotlivé kontroly ani config nemohou obejít:

| Výsledek | Kdy |
|---|---|
| `CRITICAL` | jen znaky útoku: reverse shell, těžba, spuštění z `/tmp` nebo smazaného souboru, rootkit přes `/etc/ld.so.preload`, účet s UID 0 mimo roota, SUID soubor v dočasném adresáři |
| `WARNING` | všechno ostatní, co v configu nebo kontrole bylo `CRITICAL` — i služba nastavená jako `CRITICAL` |
| `INFO` | údržba: aktualizace, potřebný restart, needrestart, CVE jádra, certifikáty, zombie procesy, taint jádra (kategorie Údržba, jen denní souhrn) |

V configu se přijímají i zkratky `CRIT` a `WARN`.

### Úplný příklad

```yaml
agent_core:
  state_file: /var/lib/sentinel/state.json
  max_pending_events: 500

sentinel_api:
  url: https://sentinel.example.com/
  token: <token-agenta>
  hostname: node-04
  verify_tls: true

intervals:
  metrics_push_sec: 60
  boot_delay_sec: 90
  cycle_warn_sec: 150

checks:
  services:
    - {name: sshd, severity: CRITICAL}
    - {name: postfix, severity: WARNING}
  mounts:
    - {path: /home, severity: CRITICAL}
  mount_timeout_seconds: 30
  storage: {enabled: true, paths: [/, /home], warn_percent: 85, crit_percent: 95,
            monitor_raid: true, monitor_disk_health: true}
  memory: {enabled: true}
  temperature: {enabled: true, warning: 75.0, critical: 85.0}
  kernel: {monitor_oom: true, monitor_taint: true}
  system:
    monitor_time_sync: true
    monitor_global_systemd: true
    systemd_severity:
      low: ['backup-*.service']
  network: {monitor_dns: true, dns_test_domain: example.com}
  security:
    monitor_root_logins: true
    root_login_ignore_ips: [192.0.2.10]
    monitor_ports: true
    allowed_ports: ['5900-5999']
    check_system_updates: true
    update_grace_hours: 48
    monitor_suspicious: true
    auth_failures: {enabled: true, threshold: 20, window_minutes: 60}
  hw_metrics: {enabled: true, interval_sec: 600}
```

!!! note "Prázdná sekce nevadí"
    Sekce bez obsahu (např. `agent_core:`) se bere jako prázdná a agenta nezastaví. Klíč `git_auto_update` ze starších configů se ignoruje — agent to jednou zaloguje.

## Provoz

### Užitečné příkazy

```bash
# Všechny kontroly jednou, výsledek jako JSON. Nic neodešle, stav nezmění.
sudo python3 /opt/sentinel-agent/sentinel_agent.py --dry-run

# Aktivní problémy, jak je vidí agent (čte state.json)
sudo python3 /opt/sentinel-agent/sentinel_agent.py --issues

# Testovací nález: odešle ho, počká na Enter a pak ho zase vyřeší
sudo python3 /opt/sentinel-agent/sentinel_agent.py --test

# Stav služby a poslední záznamy
systemctl status sentinel-agent
journalctl -u sentinel-agent -n 50
```

!!! warning "`--dry-run` ukazuje jen změny"
    `--dry-run` načte uložený stav běžící služby, takže delta filtr platí i tady: vypíše jen to, co se od posledního hlášení služby změnilo. Prázdný seznam `[]` znamená „nic nového“, ne „vše v pořádku“. Trvající problémy ukáže `--issues`.

### Změna konfigurace bez restartu

Agent čte config **při startu a na signál SIGHUP** — sám změny nesleduje.

```bash
sudo systemctl kill -s HUP --kill-who=main sentinel-agent
journalctl -u sentinel-agent -n 5     # "Config reloaded via SIGHUP."
```

Změna `sentinel_api.url` nebo `token` vyžaduje restart: `systemctl kill -s TERM sentinel-agent` (unit odmítá `systemctl restart`; Restart=always agenta do 10 s spustí znovu). Když nový config nejde načíst, agent zaloguje chybu a běží dál se starým.

!!! tip "Vypnutá kontrola po sobě uklidí"
    Když kontrolu v configu vypnete a její problém je pořád aktivní, agent pošle jeho vyřešení. Jinak by v Sentinelu visel navždy.

### Co znamenají řádky v žurnálu

| Řádek | Význam |
|---|---|
| `Restored persisted state: …` | po startu se načetl uložený stav |
| `Enforcing system stabilization grace period (90s)` | čeká `boot_delay_sec` |
| `Pushed N state updates.` | odesláno N událostí |
| `Pushed heartbeat matrix (0 state updates).` | nic nového, jen „jsem naživu“ |
| `Failed to push … Buffered N events for retry` | server nedostupný, události čekají |
| `Config reloaded via SIGHUP.` | config znovu načten |
| `agent_core.git_auto_update is no longer supported` | smažte ten klíč z configu |

### Úpravy podle návrhu Sentinelu

U nálezu, který se opakuje a je na tom stroji očekávaný (např. jednotka, která tam vždy selže), nabídne detail nálezu v Sentinelu hotový úryvek YAML pro trvalou úpravu configu agenta. Viz [Nálezy](../user/findings.md).

## Řešení problémů

| Příznak | Příčina | Co dělat |
|---|---|---|
| Služba hned skončí, v žurnálu `missing required key(s)` | chybí `sentinel_api.url` nebo `token` | doplňte config, `systemctl kill -s TERM sentinel-agent` (unit odmítá `systemctl restart`; Restart=always agenta do 10 s spustí znovu) |
| `Configuration file target missing` | neexistuje `/etc/sentinel/agent_config.yaml` | vytvořte ho (pomocník: `python3 /opt/sentinel-agent/sentinel_agent_init.py`) |
| Stroj není v Sentinelu vůbec | špatná URL/token, firewall nepustí odchozí HTTPS, první minutu čeká `boot_delay_sec` | `journalctl -u sentinel-agent`: hledejte `Failed to push`; ověřte `curl https://sentinel.example.com/` ze stroje |
| `401`/`403` při odesílání | neplatný nebo zrušený token | vydejte nový token; zkontrolujte, jestli `/var/lib/sentinel/agent_token` neobsahuje starý vlastní token |
| Stroj bliká online/offline | jeden cyklus trvá déle než limit serveru (180 s) | v Sentinelu se objeví nález o pomalém cyklu se jménem kontroly; metriky `agent_check_sec:<kontrola>` ukazují čas |
| Kontrola nic nehlásí | v configu není zapnutá (výchozí je vypnuto) | zapněte přepínač, pošlete SIGHUP; ověřte `--dry-run` |
| Změna configu se neprojevila | agent config sám nesleduje | `systemctl kill -s HUP --kill-who=main sentinel-agent` |
| Služba nastavená jako `CRITICAL` přišla jako `WARNING` | politika závažnosti — `CRITICAL` je jen pro znaky útoku | očekávané chování |
| Zastavená služba se nehlásí | stav `inactive` se bere jako v pořádku, hlásí se `failed` a jiné stavy | sledujte `failed`; pro trvale běžící službu stačí `Restart=` v jejím unitu |
| Aktualizace se hlásí až po dvou dnech (Debian) | `update_grace_hours: 48` | snižte hodnotu |
| Hlášení o selhané jednotce, která tam selhává vždy | očekávaný stav stroje | přidejte ji do `systemd_ignore_units` (včetně výchozích vzorů) nebo použijte návrh úpravy z detailu nálezu |
| Nový port hlášen po každém restartu služby | port se mění (např. VNC displeje) | `allowed_ports` s rozsahem, např. `'5900-5999'` |
| Agent zatuhl, ale služba „běží“ | zasekla se některá kontrola | balíčkový unit (od 2026.12.036) má `Type=notify` a `WatchdogSec=1200` — systemd agenta restartuje po 20 minutách bez signálu watchdogu. Vlastní unit v `/etc/systemd/system` balíčkový přebíjí; odstraňte ho |
| `systemctl stop sentinel-agent` se odmítne | balíčkový unit má `RefuseManualStop=yes` (zábrana proti omylu) | záměrné zastavení: `mkdir -p /run/systemd/system/sentinel-agent.service.d && printf '[Unit]\nRefuseManualStop=no\n' > /run/systemd/system/sentinel-agent.service.d/stop.conf && systemctl daemon-reload && systemctl stop sentinel-agent` (výjimka zmizí po restartu stroje). Sentinel pak agenta hlásí jako zastaveného |

## Bezpečnostní model

- **Jen odchozí HTTPS.** Žádný otevřený port, žádné příchozí spojení, žádné SSH ze serveru. Firewall stroje může blokovat všechno kromě odchozího HTTPS na Sentinel.
- **Běží jako root**, protože potřebuje `smartctl`, žurnál jádra, `ss` s procesy a čtení všech domovských adresářů.
- **Stav jen pro roota.** `state.json` (`0600`) obsahuje aktivní nálezy a výchozí stavy integrity — běžný uživatel z něj nesmí poznat, co monitoring ví. Kód i unit z balíčku čte jen root.
- **Výchozí stavy přežijí restart.** Otisky kritických souborů, SSH klíčů, SUID souborů a modulů jádra se ukládají, takže restart agenta neotevře okno, ve kterém by se změna „ztratila“.
- **Tajemství se redigují.** Sebrané důkazy a příkazové řádky AI sezení procházejí redakcí tajemství (tokeny, hesla), než opustí stroj.
