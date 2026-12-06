# Sentinel Agent

**Typ:** Push-only monitorovací daemon  
**Kompatibilita:** Debian · Ubuntu · RHEL 8/9/10 · Rocky Linux · AlmaLinux  
**Python:** systémový `python3`, verze 3.6 a novější (RHEL 8 má 3.6)  
**Distribuce:** jen balíček `.deb` / `.rpm` — žádný git, žádný virtualenv, žádná samoaktualizace

Sentinel Agent je **odlehčený stavový daemon** běžící jako root na každém monitorovaném nodu. Tiše provádí 45 registrovaných kontrol — zdraví hardware, stav služeb, bezpečnostní události, stav sítě, kapacitu disků — a posílá na centrální Sentinel server pouze **změny stavu** (delta) přes outbound HTTPS.

Klíčovým principem návrhu je **nulová inbound expozice**: agent nikdy neotevírá naslouchající port, nikdy nepřijímá připojení. Útočník, který zkompromituje Sentinel server, nemůže přes agenta pivotovat zpět na monitorované nody. Provoz teče pouze jedním směrem.

---

## Architektura

```
  ┌──────────────────────────────────────────────────┐
  │                 Monitorovaný node                │
  │                                                  │
  │  Kernel Space & Subsystems                       │
  │  /sys/class/thermal · /proc/mdstat · /dev/kmsg   │
  │  netfilter · statvfs · smartctl · dmesg          │
  │            │                                     │
  │            ▼ Sběr raw metrik                     │
  │  Sentinel Agent Daemon (root)                    │
  │  · 45 registrovaných kontrol, sekvenčně          │
  │  · Stavový delta filtr (in-memory cache)         │
  │  · Retry buffer pro offline stavy               │
  │  · Boot delay (90 s stabilizace)                │
  │            │                                     │
  └────────────│─────────────────────────────────────┘
               │ HTTPS POST — pouze outbound
               ▼
     Sentinel Core /api/v1/agent/ingest
```

---

## Hlavní kontroly

Tabulka uvádí ty nejdůležitější; úplný seznam je v README agenta.

| Rutina | Co monitoruje | Spouštěč |
|---|---|---|
| `agent_services_monitor` | systemctl is-active (N-confirm guard) | změna stavu služby |
| `agent_mounts_monitor` | ismount() check dle konfigurace | zmizení mountu |
| `agent_network_port_security` | `ss -tlpn` baseline + detekce nového portu (pouze TCP — UDP byl příliš hlučný) | port přidán/odebrán |
| `agent_security_root_monitor` | `who` SSH sessions — IP parsována regexem, ignoreIP seznam | nová root session |
| `agent_security_vulnerability_scan` | RHEL: `dnf check-update --security` určuje, **co** čeká, `dnf updateinfo` doplní závažnost a číslo advisory (každý balíček jednou). Debian: řádky `apt-get -s upgrade` z bezpečnostního zdroje | RHEL: Critical → CRITICAL, Important → WARNING, jinak INFO. Debian: WARNING, jakmile bezpečnostní aktualizace čeká déle než `update_grace_hours` (48 h) |
| `agent_security_reboot_required` | Debian: `/var/run/reboot-required`. RHEL: nejnovější nainstalované jádro je jiné než běžící | opravy neplatí do restartu |
| `agent_backup_pbs` | Proxmox Backup Server: nejnovější snapshot každé skupiny v každém datastore (limit po datastore — synchronizovaná kopie bývá o den pozadu) | zálohy přestanou přibývat |
| `hw_metrics` (nic nehlásí) | zaplnění disků, SMART sektory a opotřebení SSD, ECC chyby, teplota CPU každých 10 min jako metriky | trend vyhodnocuje Sentinel (disk se brzy zaplní, přibývají vadné sektory / ECC chyby) |
| `agent_security_user_ssh_keys` | uživatelé v `/home` s `~/.ssh/authorized_keys` (jen s `forbid_user_ssh_keys`) | změní se seznam uživatelů |
| `agent_security_firewall_fail2ban` | fail2ban-client status (>50 banů threshold) | počet banů roste |
| `agent_temperature_monitor` | `/sys/class/thermal`, `/sys/class/hwmon` | překročení thresholdu |
| `agent_storage_capacity_monitor` | statvfs() disk % + inode usage | překročení thresholdu |
| `agent_raid_monitor` | `/proc/mdstat` (degraded/recovery) | změna stavu pole |
| `agent_ssd_wearout_monitor` | `smartctl -A` atribut opotřebení ≤10% | opotřebení pod limitem |
| `agent_kernel_oom_monitor` | `dmesg` OOM counter | OOM událost |
| `agent_process_zombie_monitor` | `ps -eo state` (počet Z) | zombie procesy |
| `agent_system_time_sync` | `timedatectl` NTP sync check | sync selže |
| `agent_network_dns_monitor` | `socket.gethostbyname()` test | DNS překlad selže |
| `agent_systemd_global_monitor` | `systemctl list-units --state=failed --plain` | nalezena failed unit — `--plain` a poziční parsování, jinak se odrážka četla jako název unit a issues ukazovaly `●, ●, ●` |
| `agent_kernel_io_monitor` | `ps -eo state` (D stav ≥2) | I/O stall detekován |
| `agent_netfilter_monitor` | `/proc/sys/net/netfilter` conntrack % | conntrack se plní |
| `agent_disk_health_monitor` | `smartctl -H` na fyzických discích (PASSED/FAILED) | zdraví disku selže |
| `agent_kernel_taint_monitor` | `/proc/sys/kernel/tainted` (non-zero) | kernel tainted |
| `agent_ssl_cert_monitor` | `openssl x509 -enddate` (warn ≤14d, crit ≤3d) | certifikát brzy expiruje |
| `agent_memory_monitor` | `/proc/meminfo` MemAvailable, swap nezávisle | nízká paměť |

---

## Stavový delta filtr

Agent přenáší data pouze pokud se něco **změní**. Žádný spam, žádné duplikáty.

```
[ Sběr metrik ]
       │
       ▼
[ Porovnání s cache last_reported_states ]
       │
       ├── Stejné jako dříve → zahazuj, žádný síťový provoz
       │
       └── Změna → POST JSON na /api/v1/agent/ingest
                    aktualizace cache
```

**Re-afirmace aktivních issues:** jediná výjimka z delta pravidla — všechna aktuálně **aktivní** issues se přeposílají každý cyklus. Bez toho by restart Sentinel serveru agentní issues „zapomněl" a auto-resolvnul, přestože problém trvá.

`boot_delay_sec` (výchozí 90 s) potlačí všechny alerty při startu nodu, aby nedocházelo k false positives ze služeb, které ještě nenaběhly.

---

## Wire protokol

```http
POST /api/v1/agent/ingest
Authorization: Bearer <api_key>
Content-Type: application/json

{
  "hostname": "hpc-node-04",
  "agent_version": "<git-sha>",
  "os_name": "Rocky Linux 9.8 (Blue Onyx)",
  "os_id": "rocky",
  "channel": "agents",
  "ip_addresses": ["10.0.0.4", "172.16.0.1"],
  "timestamp": "2026-06-02T18:42:00+02:00",
  "data": {
    "cpu": 94.2,
    "ram_used": 87.1,
    "message": "CPU critical: 94.2%",
    "severity": "CRITICAL"
  }
}
```

Server sleduje verzi agenta přes `agent_version` (git SHA), u starších agentů spadne na `version` a `agent_sha`. Detail modal ji porovná s nejčastější verzí mezi online agenty a ukáže ✓ aktuální nebo ⬆ novější.

`os_name` a `os_id` (z `/etc/os-release`) umožní AI vrstvě navrhovat příkazy a cesty odpovídající distribuci — bez nich autofix v heterogenní flotile míchal `apt` a `dnf`.

---

## Instalace

Agent se distribuuje **výhradně jako balíček**. Žádný git, žádný virtualenv ani samoaktualizace: nová verze přichází instalací novějšího balíčku — ručně nebo ze správy konfigurace (Ansible).

```bash
# Debian / Ubuntu — registry balíčků (podepsané)
curl -s https://<registry>/api/packages/<vlastnik>/debian/repository.key \
  | gpg --dearmor -o /etc/apt/keyrings/sentinel.gpg
echo "deb [signed-by=/etc/apt/keyrings/sentinel.gpg] https://<registry>/api/packages/<vlastnik>/debian stable main" \
  > /etc/apt/sources.list.d/sentinel.list
apt-get update && apt-get install sentinel-agent

# RHEL / Rocky / Alma — soubor z releasu
dnf install ./sentinel-agent-<verze>-1.noarch.rpm
```

Co balíček instaluje:

| Cesta | Obsah |
|---|---|
| `/opt/sentinel-agent/` | kód agenta, spouští ho systémový `python3` |
| `/usr/lib/systemd/system/sentinel-agent.service` | systemd unit — **nedávejte** vlastní unit do `/etc/systemd/system`, ten balíčkový přebije |
| `/etc/sentinel/agent_config.yaml` | konfigurace (`0600`, root) |
| `/var/lib/sentinel/` | stav: cache delta filtru, uložené události, výchozí stavy integrity, vlastní token agenta |

Aktualizace balíčku službu restartuje sama (scriptlet balíčku). Bez přístupu k registry stačí zkopírovat `.rpm`/`.deb` na stroj a nainstalovat soubor.

`sentinel_agent_init.py` zůstává jako interaktivní pomocník, který napíše první `agent_config.yaml`; správa konfigurace má celý soubor generovat sama.

### Manuální spuštění

```bash
# Všechny kontroly jednou, události vypíše jako JSON, nic neodešle
sudo python3 /opt/sentinel-agent/sentinel_agent.py --dry-run

# Aktivní problémy, jak je vidí agent
sudo python3 /opt/sentinel-agent/sentinel_agent.py --issues
```

---

## Konfigurace

```yaml
# /etc/sentinel/agent_config.yaml
agent_core:
  state_file: /var/lib/sentinel/state.json
  max_pending_events: 500        # události držené, když Sentinel není dostupný

sentinel_api:
  url: https://sentinel.example.com/
  token: <your-agent-token>
  hostname: node-04              # jméno zobrazené v Sentinelu
  verify_tls: true

intervals:
  metrics_push_sec: 60
  heartbeat_sec: 30
  boot_delay_sec: 90             # hned po startu se nic nehlásí
  cycle_warn_sec: 150            # hlásit, když jedno kolo kontrol trvá déle (držte pod limitem serveru 180 s)

checks:
  services:
    - {name: sshd, severity: CRITICAL}
    - {name: postfix, severity: WARNING}
  mounts:
    - {path: /home, severity: CRITICAL}
  mount_timeout_seconds: 30      # svazky se testují najednou; kontrola trvá nejvýš tento limit
  system:
    monitor_global_systemd: true
    systemd_severity:            # rozšiřuje výchozí úrovně (critical: ssh, journald, síť;
      low: ['bluemap-*.service']  # high: *.mount, cron, čas, firewall, jednotky ze services;
      critical: ['munge.service'] # low: dnf-makecache, apt-daily, man-db…; ostatní medium)
  storage: {enabled: true, paths: [/, /home], warn_percent: 85, crit_percent: 95}
  temperature: {enabled: true, warning: 75.0, critical: 85.0}
  kernel: {monitor_taint: true, monitor_io_hangs: true}
  network:
    monitor_dns: true
    dns_test_domain: one.one.one.one   # v izolované síti vnitřní jméno
  security:
    monitor_root_logins: true
    root_login_ignore_ips: []          # např. všechny adresy správcovských strojů
    monitor_ports: true
    allowed_ports: ['5900-5999']       # jednotlivé porty i rozsahy
    check_system_updates: true
    update_grace_hours: 48             # Debian: čekající bezpečnostní aktualizace hlásit až po této době
    forbid_user_ssh_keys: false        # sdílené login stroje: klíče v domovských adresářích jsou nález
    forbid_user_ssh_keys_allow: []     # služební účty, které klíče mít smí — jejich změny se dál sledují
    auth_failures: {enabled: false, threshold: 20, window_minutes: 60}
  user_load: {enabled: false, cpu_percent: 200, rss_mb: 16384, ignore_users: [root]}
  hw_metrics: {enabled: true, interval_sec: 600}   # čísla pro trend opotřebení v Sentinelu
  backup:
    pbs: {enabled: false, max_age_hours: 30, datastores: {}}   # jen na PBS serveru
  ai: {monitor_sessions: false, allowed_users: []}

response:
  fail2ban_jails: [ssh-remote, ssh-local]   # jaily, do kterých automatická reakce banuje; výchozí: všechny jaily fail2ban s „ssh“ v názvu
  playbooks:
    ai_processes: {enabled: false, mode: dry_run}
```

Poznámky:

- **Závažnost** v `services`/`mounts` je `CRITICAL` nebo `WARNING`; přijímají se i zkratky `CRIT`/`WARN`.
- **Prázdná sekce** (`agent_core:` bez obsahu) se bere jako `{}` — agenta už nezastaví.
- Konfigurace se čte při startu a na **SIGHUP** (`systemctl kill -s HUP --kill-who=main sentinel-agent`). Změna `url` nebo `token` vyžaduje restart.
- `git_auto_update` ze starších konfigurací se ignoruje; agent to jednou zaloguje.

---

## Bezpečnostní model

```
  Monitorovaný node
  ────────────────────────────────────────
  Agent → pouze HTTPS outbound

  ✗ Žádné otevřené porty
  ✗ Žádný inbound provoz
  ✗ Žádné SSH zpět na Sentinel server

  ✓ API klíč je jednosměrný
  ✓ Firewall může blokovat vše
    kromě outbound HTTPS
```
