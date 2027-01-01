# Sentinel Agent

![agent](../assets/visuals/agent.webp)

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
    K["Kontroly<br/>(77, postupně)"] --> P["Politika<br/>závažnosti"]
    P --> F{"Delta filtr<br/>změnil se text?"}
    F -->|ano| E["nová událost"]
    F -->|ne| X["nic nového"]
    E --> R["+ potvrzení všech<br/>aktivních problémů"]
    X --> R
    R -->|HTTPS POST| S["Sentinel<br/>/api/v1/agent/ingest"]
    R -.->|server nedostupný| B["vyrovnávací paměť<br/>(max 500 událostí)"]
    B -.->|příště| S
```

1. **Start.** Agent načte `/etc/sentinel/agent_config.yaml` a uložený stav z `/var/lib/sentinel-agent/state.json`. Hned pošle jedno krátké hlášení „spuštěno“ (restart při aktualizaci balíčku se tak vrátí dřív, než server agenta prohlásí za offline), pak počká `boot_delay_sec` (výchozí 90 s), aby po startu stroje stihly naběhnout služby a nehlásilo se nic planě.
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
  "agent_version": "2026.12.065",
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
| `/etc/sentinel/agent_config.yaml` | konfigurace (`root:sentinel-agent`, práva `0640`) |
| `/var/lib/sentinel-agent/` | stav: `state.json` (delta filtr, aktivní problémy, výchozí stavy integrity, vyrovnávací paměť), `agent_token`, kurzory žurnálu |

!!! note "Python"
    Agent běží na systémovém `python3` a potřebuje jen `requests` a `PyYAML` z repozitářů distribuce. Balíček `.rpm` přijme i Python 3.6 (RHEL 8), balíček `.deb` vyžaduje Python 3.9+.

!!! tip "Vlastní token agenta"
    Při registraci sdíleným tokenem dostane agent od serveru **vlastní token** a uloží ho do `/var/lib/sentinel-agent/agent_token` (práva `0600`). Ten má přednost před tokenem v configu, takže ho nepřepíše ani Ansible, který config generuje znovu.
    Stroj, který se takto zaregistruje sám, **čeká na schválení**: dostane vlastní token, ale Sentinel nepřijme žádné jeho hlášení, dokud ho superadmin neschválí, viz [Stroj čeká na schválení](../admin/agents.md#stroj-ceka-na-schvaleni). Více strojů najednou: označte je a použijte *Schválit vybrané*; schválí se jen ty, které čekají, po potvrzení s výpisem jejich názvů. Smazání stroje záznam odstraní; stroje registrované ručně a ty, které existovaly dřív, jsou schválené od začátku.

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
| `sentinel_api.url` | — (povinné) | adresa Sentinelu. Holé `http://` k jinému stroji se **odmítne** (agent skončí s kódem 78 a systemd ho nerestartuje ve smyčce); `http://127.0.0.1` je v pořádku |
| `sentinel_api.allow_insecure_http` | `false` | `true` (skutečný boolean) holé HTTP k jinému stroji přesto povolí; agent pak při každém startu varuje |
| `sentinel_api.token` | — (povinné) | token agenta |
| `sentinel_api.hostname` | hostname stroje | jméno, pod kterým se stroj hlásí |
| `sentinel_api.verify_tls` | `true` | ověřovat certifikát serveru |
| `sentinel_api.ca_bundle` | — | cesta k vlastní CA (má přednost před `verify_tls`) |
| `sentinel_api.sign_requests` | `auto` | `auto`: každé hlášení je podepsané (HMAC odeslaných bajtů, časová značka, jednorázový nonce; stroj s hodinami o více než 5 minut vedle se z odmítnutí dozví čas Sentinelu, podepisuje opraveným časem a hlásí nález „Hodiny stroje“) a nese i bearer token; `only`: podepsané a token se neposílá vůbec (použijte, když je server na 2026.12.119 nebo novější); `off`: jako dřív |
| `sentinel_api.server_cert_sha256` | — | otisk SHA-256 certifikátu serveru (`openssl x509 -in cert.pem -noout -fingerprint -sha256`); agent se připojí jen k serveru, který ho předloží. Hodnota, která není otisk, zastaví start |
| `sentinel_api.routes` | — | seznam cest k Sentinelu v pořadí, použije se místo `url` (agent 2026.12.124 a novější), viz [Cesty k serveru](#cesty-k-serveru) |
| `response.approval.*` | `mode: auto` | `require` nechá reakce čekat na správce ve Sentinelu (viz [Automatická reakce](auto-response.md)) |
| `checks.memory.swap_low_memory_percent`, `swap_active_pages_per_sec` | `20`, `100` | vysoké využití swapu je nález jen když je dostupné méně než tento podíl paměti, nebo se stránky právě teď přesouvají do/ze swapu rychleji; nečinné stránky klidného démona už nález nevyvolají |
| `checks.storage.include_image_filesystems` | `false` | systémové obrazy jen pro čtení (composefs, squashfs, erofs) se nehlásí jako plné ani read-only; `true` je vrátí |
| `checks.agent_protect.*` | vše `true` | `integrity`, `config`, `unit`, `restart`: kontroly agenta samotného (viz Bezpečnostní model); `package_restart_note` (výchozí `false`): hlásit i restart správcem balíčků (INFO); `allowed_dropins`: cesty drop-inů systemd, které se čekají; `allowed_unit_paths`: cesty souboru jednotky přijaté, i když to není ta z balíčku (stroj, který balíček nainstalovat nemůže) |
| `sentinel_api.source_ip` | — | odchozí adresa, když má stroj víc rozhraní (aby se nehlásil dvakrát) |
| `sentinel_api.gzip` | `false` | komprimovat tělo požadavku |
| `agent_core.state_file` | `/var/lib/sentinel/state.json` | uložený stav; vedle něj leží i `agent_token`. Při výchozí hodnotě jsou soubory v `/var/lib/sentinel-agent/`, když ten adresář existuje (balíček ho zakládá) |
| `agent_core.max_pending_events` | `500` | kolik událostí držet, když server není dostupný |
| `agent_core.max_self_rss_mb` | `0` (vypnuto) | při překročení paměti se agent ukončí a systemd ho čistě spustí znovu |
| `intervals.metrics_push_sec` | `60` | pauza mezi cykly |
| `intervals.boot_delay_sec` | `90` | čekání po startu před prvním cyklem kontrol (hlášení „spuštěno“ odchází hned) |
| `intervals.cycle_warn_sec` | `150` | nahlásit pomalý cyklus (0 = vypnuto); držte pod limitem serveru 180 s |
| `intervals.load_shed_ratio` | `0.8` | těžké kontroly (ověření balíčků, sken SUID/SGID) čekají, dokud je minutový load na jádro nad touto hodnotou (0 = vypnuto); v kontejneru se zátěž porovnává s procesory hostitele (agent 2026.12.125); vždy běží s nejnižší prioritou CPU a IO |
| `intervals.load_shed_max_defer` | `1440` | po kolika cyklech čekání těžká kontrola na vytíženém stroji přesto proběhne (asi den při 60 s) |
| `checks.posture.enabled`, `interval_hours` | `true`, `6` | číst a posílat bezpečnostní postoj (systém a konec jeho podpory, firewall, fail2ban, efektivní nastavení SSH, účty bez hesla) pro [Security Center](../admin/security-center.md); jen čtení |
| `checks.inventory.enabled`, `interval_hours` | `false`, `6` | vypisovat nainstalované balíčky pro okno zranitelností Sentinelu (viz [Zranitelnosti](../admin/vulnerabilities.md)); agent jen vypisuje, porovnání se děje ve Sentinelu |

### Cesty k serveru

Stroj v oddělené síti se může k Sentinelu dostat přes [Sentinel Proxy](proxy.md). Když smí používat víc cest, uveďte je v pořadí (agent 2026.12.124 a novější):

```yaml
sentinel_api:
  token: <token-agenta>
  sign_requests: only
  routes:
    - url: https://proxy.example.org:8443
      ca_bundle: /etc/sentinel/proxy-ca.pem
    - url: https://sentinel.example.org
```

- **Použije se jen to, co je v seznamu.** S `routes` agent `url` nepoužívá. Kde stroje nesmějí Sentinel vidět, tam ho neuvádějte.
- **Další cesta se zkusí**, když se k předchozí nejde připojit, má špatný certifikát, neodpoví včas nebo odpoví 502, 503 nebo 504. Každá jiná odpověď platí.
- **Agent se vrací sám:** každých 10 minut zkusí znovu první cestu. Po hodině bez ní hlásí `agent_server_route`.
- `ca_bundle` a `server_cert_sha256` patří k cestě; vedle `routes` se odmítnou.
- **Použijte `sign_requests: only`.** Jinak si token stroje přečte každá proxy na cestě.
- `--doctor` ověří každou cestu. Změna platí po restartu agenta, ne po SIGHUP.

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
| `kernel.monitor_oom` | zabití procesu OOM killerem | viz pod tabulkou |
| `kernel.monitor_zombies` | zombie procesy; hlásí se, když je limit dosažen v několika cyklech po sobě (agent 2026.12.118), s nejvýš třemi rodičovskými procesy | `max_zombies: 5`, `zombie_cycles: 3` |
| `kernel.monitor_io_hangs` | procesy zaseknuté ve stavu D | — |
| `kernel.monitor_taint` | „tainted“ jádro | `taint_ignore_bits: [12, 13, 16]` (trvalé bity ovladačů mimo strom jádra) |
| `system.monitor_time_sync` | synchronizace času | — |
| `system.monitor_global_systemd` | selhané jednotky systemd | `systemd_ignore_units`, `systemd_severity` (viz níže) |
| `containers.enabled` | kontejnery Docker nebo Podman s nadměrnými oprávněními: privilegované, s připojeným socketem kontejnerů, host síť nebo PID, `SYS_ADMIN`; jmenovitě s důvodem | `allow` (jména kontejnerů, které takové být mají), `runtime` (výchozí `docker`, `podman`) |
| `system.monitor_service_restarts` | služby, které systemd stále restartuje (`NRestarts`), vypsané jménem | `service_restarts_warn` (výchozí 5), `service_restarts_ignore` (vzory jmen) |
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
| `security.monitor_ports` | nový naslouchající TCP port | `allowed_ports` (čísla i rozsahy `"5900-5999"`), `baseline_settle_seconds: 900`. Výchozí stav přežije restart (agent 2026.12.127); nový vznikne vypnutím a zapnutím kontroly |
| `security.monitor_root_logins` | přihlášení roota | `root_login_ignore_ips` |
| `security.check_system_updates` | čekající bezpečnostní aktualizace, potřebný restart | `update_grace_hours: 48` (Debian: hlásí se až po této době) |
| `security.scan_cves` | běžící jádro proti známým lokálním CVE | — |
| `security.fail2ban_stats` | počet zablokovaných adres ve fail2ban | `fail2ban_threshold: 50` |
| `security.auth_failures.enabled` | opakovaná neúspěšná přihlášení — počítají se po spojeních: klíče odmítnuté před úspěšným přihlášením (SSH agent nabízí víc klíčů) nejsou selhání; hlášení uvede zdroj, účet a vlastníka nejčastěji zkoušeného klíče z `authorized_keys` (nebo „neznámý klíč“) | `threshold: 20`, `window_minutes: 60`, `unit` (výchozí: `sshd`, pak `ssh` jako na Debianu), `log_path` (výchozí: `/var/log/auth.log` nebo `/var/log/secure`, když není žurnál; z log souboru se jen hlásí, nebanuje se, viz [Automatická reakce](auto-response.md#playbook-blokovani-zdroju-utoku-hrubou-silou)), `ignore_ips` (jen výslovné výjimky — hlásí se i management stroje) |
| `security.monitor_suspicious` | změny kritických souborů, SSH klíčů a cronu, reverse shell, těžba, rootkit (`/etc/ld.so.preload`), UID 0, SUID v `/tmp` | `suspicious_ignore`, `sudo_fail_threshold: 3`, `promisc_allowed`, `suid_scan_exclude` |
| `security.forbid_user_ssh_keys` | uživatelé s `~/.ssh/authorized_keys` (jen s `monitor_suspicious`) | `forbid_user_ssh_keys_allow` — účty, které klíče mít smí |
| `security.monitor_web_roots` | web shelly (vypnuto): nové nebo změněné skripty (`.php`, `.jsp`, `.asp(x)` …) ve webových adresářích a skripty se znaky shellu (`eval($_POST[..])`, `system($_GET[..])`, `eval(base64_decode(..))`) jako CRITICAL, dokud existují | `web_roots` — adresáře (výchozí `/var/www`, rekurzivně, symlinky se nesledují); `web_root_max_files` (5000). První běh je základ; kontrola obsahu je seznam známých znaků, ne antimalwarový skener |
| `security.monitor_raw_sockets` | procesy s raw sockety | — |
| `security.monitor_outbound` | odchozí spojení na podezřelé porty | `suspicious_remote_ports` |
| `security.monitor_priv_groups` | nový člen privilegované skupiny | — |
| `security.pkg_integrity` | kontrolní součty balíčků | jednou týdně |
| `security.check_needrestart` | služby se starými knihovnami | — |
| `security.check_unattended_upgrades` | selhávající automatické aktualizace | — |
| `security.ssl_certs` (seznam cest) | blížící se konec certifikátu; uvedený soubor, který nelze přečíst | — |
| `user_load.enabled` | uživatel, který zatěžuje stroj | `cpu_percent: 200`, `rss_mb: 16384`, `ignore_users` |
| `network_suid.enabled` | SUID/SGID soubory na síťových souborových systémech připojených bez `nosuid` (vypnuto), prochází po částech, jen hlásí | `paths`, `exclude`, `interval_minutes: 60` |
| `cluster_host.enabled` | údaje o přihlašovacích a správcovských uzlech HPC do hlášení (zátěž, největší uživatelé, čidla IPMI); nikdy nález | `interval_sec: 300`, `ipmi`, `easybuild_test_script` |
| `ai.monitor_sessions` | kdo spouští AI nástroje a lokální modely | `allowed_users`, `allowed_tools`, `ignore_tools` |
| `backup.repos.enabled` | repozitáře restic, borg a rsnapshot na tomto stroji: stáří posledního běhu, čtené ze souborů, které nástroj při běhu mění (heslo není třeba) | `repos: [{name, kind: restic\|borg\|rsnapshot, path, max_age_hours}]`, `max_age_hours: 30` |
| `backup.pbs.enabled` | Proxmox Backup Server: stáří posledních záloh | `max_age_hours: 30`, `datastores: {jméno: hodiny}`, `ignore_groups` |
| `hw_metrics.enabled` | **nic nehlásí**, jen posílá metriky disků, SMART, ECC a teploty pro trendy | **zapnuto**; `interval_sec: 600` |

**OOM v kontejnerech** (agent 2026.12.110 a novější). Kontejner nemá vlastní log jádra, agent proto čte čítač `oom_kill` z jeho cgroup (`/sys/fs/cgroup/memory.events`, cgroup v2), bez roota. Když log jádra nejde přečíst ani přes `journalctl`, ani přes `dmesg`, po třech selháních v řadě jeden `INFO` řekne, že se OOM na stroji nehlídá, a `dmesg` se pak zkouší jednou za hodinu; hlídejte v tom případě virtualizačního hostitele.

**Nenačtené repozitáře** (RHEL a odvozené, agent 2026.12.111 a novější, se `check_system_updates`). Repozitář, který dnf nenačte, nahlásí agent samostatným nálezem `agent_package_repository` (`INFO`, nejvýš deset jmen); jeho aktualizace do té doby nejsou vidět. Poznámka „podpis neověřen“ znamená problém s GPG, typicky u repozitáře s `repo_gpgcheck=1`. Agent sám žádný klíč neimportuje: používá jen ty, které pro repozitář přijal root (`sudo dnf makecache` a potvrdit) a které smí číst. Kde to dnf dovolí, spouští ho agent bez seznamů souborů, což šetří CPU a na některých strojích i paměť; agent běžící pod rootem spouští dnf beze změny.

Od agenta 2026.12.112 dělá na RHEL kontrolu aktualizací root pomocník (`sentinel-agent-updates@`): vidí stejné repozitáře a přijaté klíče jako správce a jen čte. Když pomocník není k dispozici, zkontroluje agent aktualizace pod svým účtem jako dřív.

!!! tip "Hystereze"
    `storage`, `memory` a `temperature` neskáčou tam a zpět kolem prahu. Nahoru se přejde až po `confirm_count` měřeních po sobě (výchozí 2), dolů až pod práh mínus `hysteresis` (výchozí 5). Oba klíče se dávají do příslušné sekce.

!!! warning "`systemd_ignore_units` nahrazuje výchozí seznam"
    Výchozí seznam ignoruje `session-*.scope`, `user@*.service` a `user-*.slice` (uživatelské relace, které běžně padají s pokaždé jiným číslem). Když nastavíte vlastní seznam, tyto vzory do něj doplňte. Naopak `systemd_severity` výchozí úrovně **rozšiřuje** (má přednost).

**Kontroly průniku.** Tři přepínače v `checks.security` hledají, co po sobě nechává útočník. Dokud je nenastavíte, jsou vypnuté:

```yaml
checks:
  security:
    monitor_suspicious: true
    monitor_outbound: true
    monitor_priv_groups: true
    suspicious_remote_ports: [8333]    # přidá se k vestavěnému seznamu
    promisc_allowed: [br0]             # rozhraní, která záměrně poslouchají veškerý provoz
```

| Přepínač | Co hlásí | Dobré vědět |
|---|---|---|
| `monitor_suspicious` | stopy z tabulky výše, nové SUID soubory a moduly jádra, opakovaně neúspěšné `sudo`/`su`, rozhraní v promiskuitním režimu | u souborů, SUID souborů a modulů je první běh základ: co už na stroji je, bere se jako v pořádku |
| `monitor_outbound` | navázané spojení, jehož protější strana má port typický pro reverse shell a těžební pooly (např. 1337, 3333, 4444, 5555, 6667, 9999), a program, když je známý | `WARNING`. Rozhoduje jen port, takže se ohlásí i legitimní služba na takovém portu a také klient, který se k vám **z** takového portu náhodou připojí. Vestavěné porty odebrat nejde. Od agenta 2026.12.120 zase funguje se současným `ss` |
| `monitor_priv_groups` | nového člena skupiny `sudo`, `wheel`, `docker`, `adm`, `lxd` nebo `root` | `WARNING`. Čte `/etc/group`: členy z adresáře (LDAP) a primární skupinu účtu nevidí |

- **`promisc_allowed`** bere přesná jména rozhraní, žádné vzory, a patří k `monitor_suspicious`. Porty mostu (kontejnery, virtuální stroje) se přeskakují samy. Rozhraní uveďte, jen když víte, co na něm poslouchá, typicky most síťové sondy.
- **Co se stalo, zůstane den vidět** (agent 2026.12.120). Nový SUID soubor, modul jádra, člen skupiny nebo série neúspěšných `sudo` nezmizí s dalším cyklem a pozdější události téhož druhu se k nim přidají.
- **Na odsazení záleží.** Bezpečnostní přepínač zapsaný v jiné sekci nedělá nic. Od agenta 2026.12.120 se to hlásí (`agent_self_config`, `misplaced`).
- `suid_scan_exclude` vynechá přípojné body z hledání SUID souborů, například `[/var/lib/docker]`.

**Co přeskakuje `suspicious_ignore`** (agent 2026.12.119). Je to seznam v `checks.security`:

* **Absolutní cesta bez mezer** označuje program nebo adresář se vším pod ním. Porovnává se se spustitelným souborem procesu nebo se skriptem, který spouští interpret, nikdy s ostatními argumenty.
* **Jakákoli jiná položka** (jméno, úryvek, příkaz s argumenty) odpovídá kterékoli části příkazové řádky. Příkazovou řádku si místní uživatel píše sám, takže kdo položku zná nebo uhodne, může proces schovat. Takové položky agent hlásí jako `INFO` nález se závažností `low` (`agent_self_config`, `suspicious_ignore`); nahraďte je cestami.

Položka s cestou pořád důvěřuje tomu, kdo do té cesty může zapisovat: vyhněte se `/tmp`, `/var/tmp`, `/dev/shm` a domovským adresářům a uvádějte skutečnou cestu, ne symlink. Podrobnosti jsou v `SECURITY.md` agenta.

### Vypnutí kontroly

Jeden vypínač podle názvu kontroly neexistuje: každá kontrola čte vlastní klíč pod `checks:` (tabulka výše). Kontrola, jejíž klíč není nastaven, je **vypnutá**. Bez konfigurace běží tyto: `hardware.monitor_readonly_remount`, `hw_metrics`, `posture` návnadový soubor (`decoy.enabled`) a ochrana agenta `agent_protect.integrity`, `settings`, `config`, `config_copies`, `package_rights`, `unit`, `restart`, `event_loss`, `tamper`, `log_integrity`, `audit_writing` a `token_reads`. Takový klíč vypnete nastavením na `false`. Odchylka hodin, ochrana správcovské adresy, schválené reakce a kontrola záznamu reakcí (`agent_audit_log`) vypínač nemají.

### Závažnost

Agent závažnost srovná centrálně, takže ji jednotlivé kontroly ani config nemohou obejít:

| Výsledek | Kdy |
|---|---|
| `CRITICAL` | jen znaky útoku: reverse shell, těžba, spuštění z `/tmp` nebo smazaného souboru, rootkit přes `/etc/ld.so.preload`, účet s UID 0 mimo roota, SUID soubor v dočasném adresáři, web shell, přečtený návnadový soubor, zásah do agenta nebo do systémových logů, zdroj zabanovaný za hádání hesel |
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
# Co je na této instalaci špatně: konfigurace, práva souboru s tokenem, adresář stavu, spojení se Sentinelem
# (certifikát, firewall), hodiny. Funguje i s rozbitou konfigurací; token se nikdy nevypisuje a nic se
# s ním neposílá. Návratový kód 1, když něco selže.
sudo python3 /opt/sentinel-agent/sentinel_agent.py --doctor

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

**Kontrola instalace** (agent 2026.12.127). `--check-config` upozorní na neznámé, překlepnuté a špatně typované volby (stejná upozornění jsou po startu v žurnálu). `--doctor` spuštěný jako root zkouší s právy služby a ukáže verzi, službu, root pomocníky a chybějící programy. `--check <jméno>` spustí jednu kontrolu. Okomentovaný příklad je `/opt/sentinel-agent/agent_config.example.yaml`. Konfigurace, která není platný YAML, nemá token nebo má špatnou sekci, skončí kódem 78 a služba se nerestartuje.

Hlídaná služba s `expect: active` se hlásí, i když je jen zastavená; selhaná nebo restartující se služba přinese poslední řádky žurnálu se zamaskovanými tajemstvími (`checks.service_journal_lines`, výchozí 5, 0 = žádné).

**Na příkazové řádce** (agent 2026.12.128). `--issues` vypíše nejhorší nálezy první a od kdy trvají, `--json` je vytiskne pro skripty; bez práva číst stav poradí použít `sudo`. `--list-checks` ukáže, co je zapnuté, čemu chybí program a co je pozastavené, `--version` verzi. `--test` nově posílá varování místo kritického nálezu, funguje i bez terminálu, umí `--no-wait` a řekne, když se nic nedoručilo.

Teplota procesoru se čte ze senzoru procesoru; jiný určí `checks.temperature.sensor`. Kde se dřív četl jiný senzor, může se hodnota po aktualizaci lišit.

### Změna konfigurace bez restartu

Agent čte config **při startu a na signál SIGHUP** — sám změny nesleduje.

```bash
sudo systemctl reload sentinel-agent   # balíček 2026.12.128; starší: systemctl kill -s HUP --kill-who=main sentinel-agent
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

### Ochrana proti zásahům

Co agent zjišťuje o sobě a o lozích, které by zachytily útočníka (vše jen čtení; každou věc jde vypnout v `checks.agent_protect`):

| Nález (`plugin`) | Význam | Zůstává kritický | Přepínač / nastavení |
|---|---|---|---|
| `agent_self_integrity` | soubory balíčku agenta se liší od balíčku (`rpm -V` / `dpkg --verify`) | ano | `integrity` |
| `agent_self_config` | změna konfigurace (jen názvy klíčů; hlásí se hodinu, pak se zavře) nebo čitelná pro ostatní | ne | `config` |
| `agent_self_unit` | jednotka ztratila `RefuseManualStop`, watchdog, nebo má neočekávaný drop-in | ne | `unit`, `allowed_dropins`, `allowed_unit_paths` |
| `agent_self_restart` | předchozí běh neskončil čistě (WARNING), nebo byl agent ručně zastaven a znovu spuštěn (WARNING, s tím, kdo byl přihlášen), nebo restartován aktualizací balíčku (INFO, stará a nová verze); vypnutí systému je tiché | ne | `restart` |
| `agent_self_tamper` / `tracer` | k agentovi je přes `ptrace` připojený jiný proces | ano | `tamper` |
| `agent_self_tamper` / `injected` | v agentovi je namapovaný spustitelný kód z `/tmp`, `/dev/shm`, domovského adresáře, memfd nebo ze smazaného nesystémového souboru | ano | `tamper`, `allowed_mapped_paths` |
| `agent_self_tamper` / `preload` | agent běží s `LD_PRELOAD` | ano | `tamper` |
| `agent_self_tamper` / `token_reads` | jiný program přečetl konfiguraci s tokenem (potřebuje pravidlo auditu, viz níže) | ne | `token_reads`, `token_readers` |
| `agent_log_integrity` / `files` | `wtmp`, `btmp`, `lastlog`, logy auth/secure/audit/messages zkrácené nebo smazané na místě (rotace logrotate se pozná) | ano | `log_integrity`, `log_files` |
| `agent_log_integrity` / `services` | `journald`, `rsyslog`, `syslog-ng` nebo `auditd` běžel a je zastavený nebo zakázaný | ne | `log_integrity`, `log_services` |
| `agent_audit_writing` / `audit_log` | auditní log se nezapisuje: `auditd` je zapnutý a běží, ale jeho log se nezapsal déle než 7 dní nebo neexistuje (WARNING) | ne | `audit_writing` |
| `agent_audit_log` | místní záznam reakcí (`reactions.log`) byl změněn | ano | — |
| `agent_check_breaker` | kontroly pozastavené po opakovaném selhání nebo zpomalení | ne | `agent_core.check_breaker` |
| `agent_event_loss` | události zahozené z offline bufferu při výpadku | ne | `event_loss` |
| `agent_server_route` | agent se déle než hodinu nedostal k Sentinelu první ze svých [cest](#cesty-k-serveru) (nízká) | ne | — (jen s `routes`) |
| `agent_transport_security` | spojení se Sentinelem není chráněné: `verify_tls: false` nebo `allow_insecure_http` (INFO) | ne | `settings` |
| `agent_state_file` | stavový soubor nešel přečíst: agent začal s novými výchozími stavy | ne | `settings` |

**Auditní log se nezapisuje** (agent 2026.12.104 a novější): bere se jen čas změny souboru logu uvedeného v `auditd.conf`, jednou za hodinu, a před nahlášením se musí shodnout dvě kontroly; zkontrolujte volné místo na disku a `journalctl -u auditd`. V kontejnerech a při `write_logs = no`, `log_format = NOLOG` nebo `local_events = no` se nehlásí nic. Vypnete `checks.agent_protect.audit_writing: false`.

**Čtení tokenu** vidí jen auditní podsystém jádra. Hlídání přidejte jednou; bez něj kontrola mlčí:

```
auditctl -w /etc/sentinel/agent_config.yaml -p r -k sentinel_agent_cfg
# trvale: stejný řádek (bez „auditctl“) v /etc/audit/rules.d/sentinel-agent.rules
```

Čtení samotným agentem, jeho potomky a programy z `token_readers` je v pořádku.

**Kritické systémové soubory.** Kromě `passwd`, `shadow` a `sudoers` agent nově hlídá `group`, `gshadow`, `sudoers.d/*`, `sshd_config` a `sshd_config.d/*.conf`,
`pam.d/*`, `security/*.conf`, `login.defs`, `nsswitch.conf`, `profile`, `profile.d/*.sh`, `environment`, `ld.so.preload`, `ld.so.conf*`, místní jednotky systemd
a konfiguraci `journald`, `rsyslog` a `auditd`. Změna od správce balíčků se nehlásí; změna z Ansiblu ano (nález řekne, že soubor nese jeho poznámku) a **nový soubor** v těchto adresářích také.
`checks.security.critical_files_extended: false` vrátí původní tři soubory, `extra_critical_files` přidá absolutní cesty, `critical_files_ignore` cesty vyřadí (absolutní vzory glob), které něco jiného pořád vytváří a odstraňuje, třeba skupina balíčků instalovaná a odinstalovaná úlohou každou hodinu; zbytek adresáře se hlídá dál. Když aktualizace agenta přidá vzor,
soubory, které odpovídají, se jednou beze hlášení vezmou za základ.

**Záznam reakcí.** Každá reakce v režimu `execute` se připíše do `reactions.log` ve stavovém adresáři (0600): spouštěč, kroky, výsledek, id schválení
a hash předchozí řádky. Změněná, odstraněná nebo vložená řádka řetěz přeruší a hlásí se. Řetěz nemůže ručit za *nejnovější* řádku, proto hodinové hlášení nese počet
záznamů a hash konce: server tak drží otisk mimo stroj. (`chattr +a` se nepoužívá: potřebuje oprávnění, které jednotka záměrně nemá.)

**Adresy, které se nebanují nikdy.** Kromě lokálních adres, adres stroje a `protected_networks` agent nikdy nezabanuje výchozí bránu, servery DNS z `resolv.conf`

Je-li blokace v režimu `execute`, agent každou hodinu kontroluje adresy, ze kterých jsou lidé přihlášeni (`who`), a když některou nic nechrání, ohlásí nález „Ochrana správce před blokací“, aby překlep v hesle nezamkl správce venku.
a adresu serveru Sentinel.

**Jistič kontrol.** Každá kontrola běží zvlášť: ta, která vyhodí výjimku nebo `failures`krát (3) po sobě překročí `slow_sec` (výchozí 120 s), se na `pause_min` (60) minut
pozastaví, ostatní běží dál a pozastavení se ohlásí jednou. Dřív výjimka v jedné kontrole ukončila celý cyklus včetně heartbeatu.

## Řešení problémů

| Příznak | Příčina | Co dělat |
|---|---|---|
| Služba hned skončí, v žurnálu `missing required key(s)` | chybí `sentinel_api.url` nebo `token` | doplňte config, `systemctl kill -s TERM sentinel-agent` (unit odmítá `systemctl restart`; Restart=always agenta do 10 s spustí znovu) |
| `Configuration file target missing` | neexistuje `/etc/sentinel/agent_config.yaml` | vytvořte ho, viz [Minimální konfigurace](#minimalni-konfigurace) |
| Stroj není v Sentinelu vůbec | špatná URL/token, firewall nepustí odchozí HTTPS, první minutu čeká `boot_delay_sec` | `journalctl -u sentinel-agent`: hledejte `Failed to push`; ověřte `curl https://sentinel.example.com/` ze stroje |
| `401`/`403` při odesílání | neplatný nebo zrušený token; přeinstalovaný stroj se schváleným záznamem a sdíleným tokenem | viz [Přeinstalace stroje](../admin/agents.md#preinstalace-stroje); zkontrolujte, jestli `/var/lib/sentinel-agent/agent_token` neobsahuje starý vlastní token |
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
- **Hlavní proces není root.** Běží jako `sentinel-agent` bez jediné capability. Co vyžaduje roota (chráněné soubory, sken SUID, SMART, seznam procesů, reakce), dělají dva malé helpery spouštěné přes socket s pevným seznamem operací; viz [Zabezpečení instalace](../admin/hardening.md). Když helper neodpoví, kontrola si ponechá výchozí stav, nic nevyvozuje a po třech selháních nahlásí, že neběží.
- **Stav jen pro roota.** `state.json` (`0600`) obsahuje aktivní nálezy a výchozí stavy integrity — běžný uživatel z něj nesmí poznat, co monitoring ví. Kód i unit z balíčku běžní uživatelé nečtou.
- **Výchozí stavy přežijí restart.** Otisky kritických souborů, SSH klíčů, SUID souborů a modulů jádra se ukládají, takže restart agenta neotevře okno, ve kterém by se změna „ztratila“.
- **Hlídá sám sebe.** Jednou za hodinu ověří soubory vlastního balíčku (`rpm -V` / `dpkg --verify`; změna je CRITICAL), otiskne svou konfiguraci (změna se hlásí s NÁZVY klíčů, nikdy s hodnotami; oprávnění širší než 0640 se hlásí), zkontroluje, že jeho jednotka systemd má pořád `RefuseManualStop`, watchdog a žádný neočekávaný drop-in, a při každém startu řekne, jestli předchozí běh skončil nečistě (pád, SIGKILL, výpadek proudu).
- **Úzký sandbox.** Jednotka spouští Python bez proměnných prostředí `PYTHON*` (`-E`; ne `-I` ani `-s`, které na RHEL zahodí i balíčky z `/usr/local`), má prázdnou sadu capabilities, povoluje jen sockety UNIX, IPv4, IPv6 a netlink, zakazuje nové jmenné prostory a core dumpy a omezuje paměť (1 GB), CPU (jedno jádro) a počet úloh.
- **Tajemství se redigují.** Sebrané důkazy a příkazové řádky AI sezení procházejí redakcí tajemství (tokeny, hesla), než opustí stroj.

## Návnadový soubor

K čemu návnada je a jak ji vyzkoušet: [Pasti](../admin/traps.md#navnadovy-soubor).

Agent zapíše `/root/.recovery-api.conf` (jen pro roota) se smyšlenou adresou obnovy a tokenem a jeho přečtení nahlásí jako kritický nález. Nic neposlouchá ani se nespouští. Ve výchozím stavu zapnuto; `checks.decoy.enabled: false` soubor odstraní. V zálohách a antiviru nad `/root` ho vynechte. Když nastavíte `checks.decoy.url` na `http://<alert>:8080/recover`, nahlásí Sentinel Alert použití tokenu.

**Programy, které smějí návnadu číst** (agent 2026.12.103 a novější). `checks.decoy.ignore_exe` vyjmenovává programy, typicky zálohovacího démona, přesnou absolutní cestou, jak ji uvádí `exe=` v auditním záznamu (rozvinutá, ne symbolický odkaz). Ve výchozím stavu prázdné.

```yaml
checks:
  decoy:
    ignore_exe:
      - /usr/sbin/bareos-fd
```

Přečtení se pak nenahlásí (jen řádek v žurnálu), pouze když platí všechno z tohoto; jinak se hlásí jako dřív:

- každé přečtení od poslední kontroly má auditní záznam s uid 0 a uvedeným `exe` (je potřeba auditd a zapnuté `audit`); jediná výjimka kvůli `dailyaidecheck` v Debianu: uvedené `/usr/bin/aide` (přesně tato cesta) se počítá i pod systémovým účtem `_aide` (agent 2026.12.108),
- soubor programu i jeho adresáře patří rootovi a zapisovat do nich smí jen root,
- čtoucí proces stále běží právě z tohoto souboru hostitele, pod jeho kořenovým adresářem a uživatelským jmenným prostorem — už skončený proces (např. `tar` spuštěný zálohovací úlohou) nevyhoví,
- přečtení se zjistí do 9 minut.

Na návnady kontejnerů se to nevztahuje.

**Zamčená audit pravidla** (agent 2026.12.108 a novější). Po `auditctl -e 2` nejde sledování přidat a přečtení se hlásí bez údaje, kdo četl. Předem to řekne jedno varování (`agent_decoy_watch`), a OK, jakmile sledování je nebo už není potřeba. Přidejte `-w /root/.recovery-api.conf -p r -k <klíč z varování>` do `/etc/audit/rules.d/` před zamčením a restartujte, nebo nastavte `checks.decoy.audit: false`.

**Kontejnery na hostiteli Proxmox.** Má-li hostitel pro návnady kontejnerů auditní pravidla s klíči `decoy_ct<vmid>` (nastavují se mimo agenta), agent hostitele nahlásí, kdo je četl (`agent_decoy_read`, cíl `containers`). Vypíná se `checks.decoy.containers: false`.

**Management uzly s Overwatchem** (agent 2026.12.092 a Overwatch 2026.12.015 a novější): Overwatch běží bez roota, proto soubor klade a kontroluje balíček agenta přes samostatný socket, který nic jiného neumí; služba agenta může zůstat vypnutá. Kde agent běží, patří soubor i hlášení agentovi. Nastavení se bere z `checks.decoy` v `/etc/sentinel-overwatch/config.yaml`; soubor musí patřit rootovi a skupina ani ostatní do něj nesmí zapisovat, jinak se neudělá nic (důvod je v journalu). `--once` a `--dry-run` Overwatche návnadu nekontrolují, takže zkušební běh nespotřebuje alarm.
