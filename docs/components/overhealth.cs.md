# Sběrač Overhealth

**Sentinel Overhealth** je sběrač: přihlásí se na vaše stroje přes SSH, spustí sadu příkazů, které nic nemění, a výsledky zapíše do log souborů, které pak čtou [detektory](plugins.md) Sentinelu. Na sledované stroje není potřeba nic instalovat.

## K čemu to je

Doporučený způsob, jak hlídat stroj, je [agent Sentinelu](agent.md). Overhealth je pro stroje, kam agenta instalovat nechcete (nebo nemůžete), ale přes SSH se na ně dostanete:

- jeden program na serveru Sentinelu, nic na cílových strojích,
- jedno SSH spojení na stroj a běh, všechny příkazy v něm,
- výsledky skončí v `/var/log/sentinel/logs/` jako obyčejné log soubory,
- detektory z balíčku `sentinel-plugins` z nich udělají nálezy.

Má-li stroj agenta i Overhealth, platí agent a duplicitní nálezy ze sběrače se zahodí (viz [Detektory a pluginy](plugins.md)).

## Jak to funguje

```mermaid
flowchart LR
    T["časovač<br/>(např. každých 55 min)"] --> O["Overhealth<br/>na serveru Sentinelu"]
    H["/etc/hosts"] -->|seznam strojů| O
    O -->|ping + SSH| M["stroje"]
    O -->|REST, volitelně| HA["Home Assistant"]
    O -->|atomický zápis| L["*.log v<br/>/var/log/sentinel/logs"]
    L --> D["detektory"] --> F["nálezy"] --> N["upozornění"]
```

1. Časovač systemd (nebo cron) spustí Overhealth. Proběhne jednou a skončí.
2. Overhealth načte seznam strojů z **`/etc/hosts`** na serveru, kde běží.
3. U každého stroje, souběžně (výchozí 20 najednou):
    1. jeden **ping** → `availability.log` řekne `STATUS: UP` nebo `HOST_DOWN`;
    2. jedno **SSH** spojení jako `root` s vlastním klíčem; celý skript příkazů se pošle na standardní vstup (`bash -s`);
    3. výstup se rozdělí na sekce (`===SYSTEM===`, `===PORTS===`, …).
4. Volitelně stáhne stav vybraných entit z Home Assistantu.
5. Až jsou hotové všechny stroje, zapíše se každý typ logu **atomicky**: nejdřív do `/var/log/sentinel/logs/.collect_tmp/`, pak se přesune přes starý soubor. Sentinel nikdy nečte napůl zapsaný soubor.
6. Sentinel zaznamená nahrazené soubory, přečte je od začátku a předá detektorům.

### Jeden běh krok za krokem

```mermaid
sequenceDiagram
    participant O as Overhealth
    participant M as stroj
    participant S as Sentinel
    O->>M: ping (2 s)
    O->>M: ssh root@stroj "bash -s" + skript
    M-->>O: výstup se značkami ===SEKCE===
    O->>O: roztřídí sekce podle typu logu
    O->>S: nahradí *.log v adresáři logů
    S->>S: detektory čtou soubory
```

Stroj, který neodpoví na ping, se přes SSH zkouší stejně — některé sítě ping blokují.

## Co sbírá

| Log soubor | Příkaz na stroji | Detektor |
|---|---|---|
| `availability.log` | `ping -c 1 -W 2` (ze serveru) | `availability_detector` |
| `system.log` | `journalctl --since "60 minutes ago" -p 0..4` (emerg až warning) | `system_detector` |
| `services.log` | `systemctl list-units --state=failed` (jen `.service`) | `services_detector` |
| `capacity.log` | `df -hl`, jen souborové systémy **nad 85 %** (tmpfs, loop, cdrom, udev, efivar se přeskočí) | `capacity_detector` |
| `ports.log` | `ss -tuln` | `port_detector` |
| `temperature.log` | nejvyšší hodnota z `/sys/class/thermal/thermal_zone*/temp` | `temperature_detector` |
| `security.log` | `fail2ban-client status` pro každý jail (je-li fail2ban nainstalovaný) | — |
| `secure.log` | neúspěšná přihlášení přes SSH (`Invalid user`, `Failed password`) z posledních 1000 řádků `/var/log/auth.log`, nebo z journalu za poslední hodinu | `security_detector` |
| `audit.log` | `UPDATES:` počet čekajících aktualizací (`apt-get -s upgrade`), `VULN:` zranitelnosti s vysokým rizikem (`debsecan`, je-li nainstalovaný), `REBOOT: REQUIRED` (existuje-li `/var/run/reboot-required`) | `audit_detector` |
| `storage.log` | `zpool status -x` (je-li nainstalovaný ZFS); `STATUS: HEALTHY`, když jsou všechny pooly zdravé | `storage_detector` |
| `homeassistant.log` | REST API Home Assistantu `/api/states`, jen entity, které používá `ha_detector` | `ha_detector` |

Kontroly v `audit.log` používají `apt-get` a `debsecan`, takže mají smysl jen na strojích s Debianem a Ubuntu.

### Jak soubory vypadají

Každý stroj má blok, který začíná `SERVER: <jméno>`:

```text
SERVER: web-01
/dev/sda1        40G   36G  2.1G  95% /
SERVER: db-01
/dev/nvme0n1p2  200G  180G   20G  90% /var/lib/postgresql
```

```text
SERVER: web-01
STATUS: UP
SERVER: backup-01
[2026-12-06 10:00:02] HOST_DOWN: backup-01
```

!!! tip "Stavové a událostní sekce"
    Od verze 2026.12.002 dostane každý dosažitelný stroj svou hlavičku `SERVER: <název>` ve **stavových** sekcích — `capacity.log`, `storage.log`, `services.log`, `temperature.log`, `ports.log` a `audit.log` — i když nemá co hlásit. Hlavička bez dalších řádků detektoru řekne, že je stroj v pořádku, takže dřívější nález (spadlá služba, plný disk) se při dalším běhu uzavře a tyto soubory se přepisují při každém běhu.

    **Událostní** sekce — `system.log`, `secure.log` a `security.log` — uvádějí jen to, co se stalo. Sekce, která je prázdná na **všech** strojích, se nezapíše vůbec a starý soubor zůstane, jak byl, takže `stale_hours: 0` by měly mít jen jejich detektory.

## Instalace

Repozitář balíčků se nastavuje jednou, postupem v [Instalaci](../admin/installation.md). Overhealth instalujte **na server Sentinelu** — zapisuje do `/var/log/sentinel/logs`, výchozího `log_dir` Sentinelu.

### 1. Nainstalujte balíček

```bash
sudo apt-get install sentinel-overhealth     # Debian / Ubuntu
sudo dnf install sentinel-overhealth         # RHEL / Rocky / Alma
```

Potřebuje jen Python 3 (standardní knihovnu), klienta OpenSSH a `ping`. Nainstaluje:

| Cesta | Co |
|---|---|
| `/opt/sentinel-overhealth/sentinel_orchestrator.py` | sběrač |
| `/opt/sentinel-overhealth/conf/` | místo pro SSH klíč (po instalaci prázdné) |
| `/usr/lib/systemd/system/sentinel-overhealth.service` | jednorázová služba (`Type=oneshot`, běží jako root, `-c` = výstup bez barev) |

Časovač balíček **neinstaluje** — vytvoříte ho v kroku 5.

### 2. Vytvořte SSH klíč

Sběrač vždy používá `/opt/sentinel-overhealth/conf/id_ed25519`:

```bash
sudo ssh-keygen -t ed25519 -N "" -C sentinel-overhealth \
     -f /opt/sentinel-overhealth/conf/id_ed25519
```

### 3. Povolte klíč na každém stroji

Sběrač se přihlašuje jako **`root`**. Zkopírujte veřejný klíč na každý stroj:

```bash
sudo ssh-copy-id -i /opt/sentinel-overhealth/conf/id_ed25519.pub root@web-01
```

!!! warning "Tenhle klíč otevírá roota na všech strojích"
    Soukromý klíč nechte čitelný jen pro roota (`chmod 600`). Na strojích můžete omezit, odkud se klíč smí použít, např. v `/root/.ssh/authorized_keys`: `from="192.0.2.10" ssh-ed25519 AAAA… sentinel-overhealth`. Pozor: sběrač neověřuje klíče hostitelů (`StrictHostKeyChecking=no`).

### 4. Uveďte stroje v `/etc/hosts`

Sběrač **nemá vlastní konfigurační soubor**. Vezme každé jméno z druhého sloupce `/etc/hosts` na serveru, kromě:

- řádků začínajících `#`, adres `127.*` a `localhost`,
- jmen obsahujících `nas`, `qnap`, `mikrotik` a několik dalších názvů zařízení (přesný seznam je v `parse_hosts()` ve skriptu).

```text
# /etc/hosts na serveru Sentinelu
192.0.2.21   web-01
192.0.2.22   db-01
192.0.2.30   backup-01
```

Každé jméno se použije pro ping i pro `ssh root@<jméno>`.

### 5. Spouštějte ho pravidelně

Vytvořte časovač pro službu z balíčku:

```ini
# /etc/systemd/system/sentinel-overhealth.timer
[Unit]
Description=Run Sentinel Overhealth regularly

[Timer]
OnBootSec=2min
OnUnitActiveSec=55min
AccuracySec=10s

[Install]
WantedBy=timers.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now sentinel-overhealth.timer
```

!!! tip "Proč 55 minut"
    `system.log` bere chyby z journalu za **posledních 60 minut**. Běh každých 55 minut nechá malý překryv, takže žádná chyba nepropadne mezerou. Spouštíte-li ho mnohem častěji, tytéž chyby z journalu přijdou znovu a jen potvrdí existující nálezy.

### 6. Zapněte detektory

V `/etc/sentinel/config.yaml` (podrobnosti v [Detektorech a pluginech](plugins.md)):

```yaml
detectors:
  - {plugin: availability_detector, match_pattern: availability.log}
  - {plugin: audit_detector,        match_pattern: audit.log}
  - {plugin: port_detector,         match_pattern: ports.log}
  - {plugin: temperature_detector,  match_pattern: temperature.log}
  - {plugin: services_detector,     match_pattern: services.log}
  - {plugin: capacity_detector,     match_pattern: capacity.log}
  - {plugin: storage_detector,      match_pattern: storage.log}
  # událostní soubory: zapisují se jen při události
  - {plugin: system_detector,       match_pattern: system.log,   stale_hours: 0}
  - {plugin: security_detector,     match_pattern: secure.log,   stale_hours: 0}
```

## Konfigurace

| Co | Kde | Hodnota |
|---|---|---|
| seznam strojů | `/etc/hosts` na serveru | každé jméno kromě loopbacku a názvů zařízení |
| SSH klíč | `/opt/sentinel-overhealth/conf/id_ed25519` | pevná cesta |
| SSH uživatel | ve skriptu | `root` |
| výstupní adresář | ve skriptu | `/var/log/sentinel/logs` |
| souběžná spojení | `-w N` / `--workers N` | 20 |
| výstup bez barev | `-c` / `--clean` | používá ho služba |
| čas na navázání SSH | ve skriptu | 4 s |
| časový limit na jeden stroj | ve skriptu | 45 s |
| Home Assistant | `homeassistant.url` a `homeassistant.token` v `/etc/sentinel/config.yaml` | volitelné |

### Home Assistant (volitelné)

Obsahuje-li `/etc/sentinel/config.yaml` blok `homeassistant` s `url` a `token`, sběrač stáhne stavy entit a ponechá jen ty, které `ha_detector` vyhodnocuje (aktualizace, zálohy, slabé baterie, teploty disků, napětí). Bez bloku se tento krok tiše přeskočí.

```yaml
homeassistant:
  url: http://192.0.2.50:8123
  token: <long-lived-access-token>
```

Sentinel sám tento token nepoužívá a při startu o něm zapíše do logu varování. Použijte token uživatele Home Assistantu s co nejmenšími právy.

## Provoz

### Ruční spuštění

```bash
# přes systemd, přesně jako časovač
sudo systemctl start sentinel-overhealth
journalctl -u sentinel-overhealth -n 50

# přímo, s barevným výstupem a víc spojeními
sudo python3 /opt/sentinel-overhealth/sentinel_orchestrator.py --workers 40
```

### Co znamená výstup

| Řádek | Význam |
|---|---|
| `[INFO] Identified 12 unique infrastructure targets.` | kolik strojů se vzalo z `/etc/hosts` |
| `[OK] Successfully multiplexed telemetry … for: web-01` | stroj odpověděl přes SSH |
| `[ERROR] Node db-01 failed: SSH Exec Failed or Stream Empty (Exit Code: 255)` | SSH nefungovalo (klíč, síť, jméno) |
| `[ERROR] Node db-01 failed: SSH Execution Timeout (>45s)` | stroj nestihl doběhnout do 45 s |

### Kontrola výsledků

```bash
ls -la /var/log/sentinel/logs/                        # časy souborů
systemctl list-timers sentinel-overhealth.timer        # příští běh
```

## Řešení problémů

| Příznak | Příčina | Co dělat |
|---|---|---|
| `Identified 0 unique infrastructure targets` | `/etc/hosts` obsahuje jen loopback, nebo jména odpovídají filtru zařízení | přidejte stroje do `/etc/hosts` na serveru |
| `Exit Code: 255` u stroje | klíč není v `authorized_keys` roota, přihlášení roota přes SSH není povolené, nebo se jméno nepřeloží | zkuste `sudo ssh -i /opt/sentinel-overhealth/conf/id_ed25519 root@<jméno> true` |
| `SSH Execution Timeout (>45s)` | pomalý stroj (`apt-get`, `debsecan` trvají dlouho) | zkontrolujte stroj; v tomto běhu se přeskočí, ostatních se to netýká |
| Stroj je `DOWN`, ale SSH funguje | ping se po cestě blokuje | povolte ICMP, nebo nálezy `availability_detector` u toho stroje ignorujte |
| Soubory v `/var/log/sentinel/logs` se nemění | časovač není zapnutý, nebo běh selhává | `systemctl list-timers`, `journalctl -u sentinel-overhealth` |
| Nemění se jen `system.log`, `secure.log` nebo `security.log` | v té sekci nemá žádný stroj žádnou událost — normální | nastavte těm detektorům `stale_hours: 0` |
| **SENTINEL · stale_input** v Sentinelu | vstup detektoru se 24 h nezměnil | běží časovač? U souborů, které se píší jen při události, nastavte `stale_hours: 0` |
| Nález zůstává po opravě problému | Overhealth starší než 2026.12.002 (zdravý stroj v souboru chyběl), stroj je nedosažitelný, nebo nález pochází z událostní sekce (`system.log`, `secure.log`) | aktualizujte Overhealth; událostní nálezy vyprší podle pravidel životního cyklu, nebo nález uzavřete ručně |
| `audit.log` hlásí vždy `UPDATES: 0` | stroj nemá `apt-get` (např. RHEL) | na takových strojích hlídejte aktualizace [agentem](agent.md) |
| Chybí `homeassistant.log` | v `/etc/sentinel/config.yaml` chybí `homeassistant.url`/`token`, nebo Home Assistant neodpověděl do 5 s | zkontrolujte blok a adresu; chyby tohoto kroku se nevypisují |
| Overhealth běží, ale Sentinel nereaguje | `log_dir` Sentinelu není `/var/log/sentinel/logs`, nebo nejsou nastavené detektory | srovnejte `log_dir`; uveďte detektory v `config.yaml` |
| Permission denied při zápisu | spuštěno bez roota | použijte službu z balíčku (běží jako root) nebo `sudo` |
