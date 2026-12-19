# Detektory a pluginy

**Detektor** je malý soubor v Pythonu, který čte log a z řádků, které znamenají „něco je špatně“, dělá v Sentinelu **nálezy**. Tahle stránka vysvětluje, odkud se detektory berou, jak je zapnout a jak napsat vlastní.

## K čemu to je

Ne všechno pohlídá agent. Některá data existují jen jako log: výstup sběrače, který se na stroje přihlašuje přes SSH ([Overhealth](overhealth.md)), události ze strojů s Windows, stav Home Assistantu, logy vaší vlastní aplikace. Detektor takový log přečte a rozhodne:

- **je tu problém?** → založí (nebo potvrdí) nález,
- **problém pominul?** → nález uzavře.

Sentinel s sebou veze dva základní detektory. Dalších deset je ve volitelném balíčku `sentinel-plugins`. Vlastní detektory můžete přidat, aniž byste sahali do Sentinelu.

| Kde | Co tam je |
|---|---|
| Sentinel (`/opt/Sentinel/sentinel/plugins`) | `base.py` (rozhraní `BaseDetector`), `system_detector`, `services_detector` |
| balíček `sentinel-plugins` (`/opt/sentinel-plugins`) | 10 volitelných detektorů z tabulky níže |
| váš adresář (např. `/opt/sentinel-custom`) | vaše detektory nebo jiný balíček detektorů |

## Jak to funguje

```mermaid
flowchart LR
    C["Sběrač<br/>(Overhealth, příjem<br/>z Windows, vaše aplikace)"] -->|zapíše| L["log soubor<br/>v log_dir"]
    L -->|změna| W["Sentinel<br/>sleduje log_dir"]
    W -->|nové řádky| D["detektor<br/>process()"]
    D -->|report_problem| F["nález<br/>(karta)"]
    D -->|resolve_problem| R["uzavřeno"]
    F --> N["upozornění"]
```

1. Něco zapíše log soubor do **`log_dir`** (výchozí `/var/log/sentinel/logs`). Sledují se jen soubory, jejichž jméno končí na **`.log`**.
2. Sentinel změnu zaznamená a přečte **nové řádky** od minula. Soubor, který sběrač pokaždé nahradí celý (tak to dělá Overhealth), se čte pokaždé od začátku.
3. Pro každou položku v `detectors`, jejíž `match_pattern` odpovídá **jménu souboru**, zavolá Sentinel metodu detektoru `process(lines, file_path)`.
4. Když detektor najde problém, zavolá `api.report_problem(klic, data)`. **Klíč** je identita nálezu: tentýž klíč znovu jen potvrdí existující nález, jiný klíč založí novou kartu.
5. **Nový** nález se objeví v rozhraní a Sentinel pošle upozornění podle vašeho nastavení ([Kanály upozornění](../admin/channels.md)).
6. Když problém pomine, detektor zavolá `api.resolve_problem(klic)` a nález se uzavře. Pokud to detektor neudělá nikdy, nález později uzavřou pravidla životního cyklu (viz [Nálezy](../user/findings.md)).

### Kde Sentinel hledá soubory detektorů

```mermaid
flowchart LR
    CFG["config.yaml<br/>plugin: port_detector"] --> D1{"1. adresář<br/>v plugin_dir"}
    D1 -->|nalezen| OK["načten"]
    D1 -->|tady není| D2{"2. adresář"}
    D2 -->|nalezen| OK
    D2 -->|nikde| M["log: nenalezen v:<br/>nález detectors_missing"]
```

- `plugin_dir` může být **jeden adresář** (řetězec) nebo **seznam**. Prochází se v uvedeném pořadí.
- Mají-li dva adresáře soubor se stejným jménem, **vyhrává první**. Chcete-li vestavěný detektor nahradit vlastní verzí, dejte svůj adresář v seznamu dřív.

## Instalace

Repozitář balíčků se nastavuje jednou, postupem v [Instalaci](../admin/installation.md). Potom:

```bash
sudo apt-get install sentinel-plugins     # Debian / Ubuntu
sudo dnf install sentinel-plugins         # RHEL / Rocky / Alma
```

Detektory se nainstalují do **`/opt/sentinel-plugins`**. Instalace balíčku sama **nic nezapne** — detektory je ještě potřeba uvést v `config.yaml` (další kapitola).

!!! tip "Nejdřív balíček, pak detektory v configu"
    Detektor uvedený v `config.yaml`, jehož soubor není v žádném z adresářů `plugin_dir`, založí nález **SENTINEL · detectors_missing** (kritický).

Další balíčky detektorů fungují stejně: nainstalujte je do vlastního adresáře a ten přidejte do `plugin_dir`.

## Konfigurace

Všechno je v `/etc/sentinel/config.yaml`. Stačí soubor uložit — Sentinel načte konfiguraci i detektory znovu bez restartu.

### Základní klíče

```yaml
log_dir: /var/log/sentinel/logs          # odkud detektory čtou logy
plugin_dir:                              # kde hledat soubory detektorů (v tomto pořadí)
  - /opt/Sentinel/sentinel/plugins       # základ, který veze Sentinel
  - /opt/sentinel-plugins                # balíček sentinel-plugins
  - /opt/sentinel-custom                 # vaše detektory (volitelně)
input_stale_hours: 24                    # nahlásit detektor, jehož vstup se tak dlouho nezměnil

detectors:
  - plugin: port_detector                # jméno souboru bez .py
    match_pattern: ports.log             # jméno souboru v log_dir, lze použít * a ?
    enabled: true                        # nepovinné, výchozí true
    stale_hours: 24                      # nepovinné, přebije input_stale_hours, 0 = nekontrolovat
    params:                              # nepovinné, nastavení tohoto detektoru
      allowed_ports:
        "*": [22, 443]
```

| Klíč | Výchozí | Význam |
|---|---|---|
| `log_dir` | `/var/log/sentinel/logs` | adresář s logy; sleduje se i s podadresáři |
| `plugin_dir` | `[/opt/Sentinel/sentinel/plugins, /opt/sentinel-plugins]` | řetězec nebo seznam adresářů |
| `detectors[].plugin` | — | jméno souboru bez `.py` (povinné) |
| `detectors[].match_pattern` | — | které soubory detektor dostane (povinné); porovnává se jen se jménem souboru, ne s cestou |
| `detectors[].enabled` | `true` | `false` = nenačítat |
| `detectors[].stale_hours` | hodnota `input_stale_hours` | `0` = nehlídat čerstvost vstupu tohoto detektoru |
| `detectors[].params` | `{}` | předá se detektoru jako `self.config_params` |
| `input_stale_hours` | `24` | viz [Provoz](#provoz) |
| `agent_primary_detectors` | `[audit_detector, capacity_detector, services_detector, temperature_detector, port_detector]` | detektory, jejichž nálezy se zahodí, když má stroj vlastního agenta |
| `agent_primary_minutes` | `30` | jak nedávno se musel agent ozvat, aby se počítal |

Položka bez `plugin` nebo bez `match_pattern` se ignoruje.

### Vestavěné detektory (vždy k dispozici)

| Detektor | Čte | Hlásí (klíč) | Uzavře se, když |
|---|---|---|---|
| `system_detector` | `system.log` (chyby z journalu od Overhealth) | `OOM_KILL\|stroj` (došla paměť), `KERNEL_PANIC\|stroj` (kernel panic nebo zamrznutí, seznam Root), `SYS_ERR\|stroj` (ostatní chyby) | jde o události: vyprší po `lifecycle.event_issue_max_age_hours` (48) |
| `services_detector` | `services.log` | `SERVICE_FAILED\|stroj\|jednotka` — spadlá služba systemd (WARNING) | stroj je znovu uveden bez té služby (viz poznámka níže) |

Nastavení těchto dvou:

| Klíč | Výchozí | Význam |
|---|---|---|
| `ignored_failed_services` | `[motd-news.service, apt-news.service]` | služby, které `services_detector` nikdy nehlásí |
| `lifecycle.sys_err_keywords` | slova jako `error`, `fail`, `critical`, `timeout`, `denied` | regulární výrazy, podle kterých je řádek chyba (nahradí výchozí seznam) |
| `lifecycle.sys_err_ignore_patterns` | seznam známých neškodných hlášek | regulární výrazy k ignorování (**nahradí** výchozí seznam) |
| `lifecycle.sys_err_ignore_patterns_extra` | `[]` | regulární výrazy k ignorování **navíc** k výchozímu seznamu — používejte tenhle |

### 10 volitelných detektorů (`sentinel-plugins`)

| Detektor | Čte | Hlásí (klíč) | Uzavře se sám |
|---|---|---|---|
| `audit_detector` | `audit.log` | `SEC_UPDATE\|stroj` čekající aktualizace, `CVE_HIGH\|stroj` zranitelnosti s vysokým rizikem (debsecan), `REBOOT_REQ\|stroj` je potřeba restart | ano, když je počet 0 / restart už není potřeba |
| `availability_detector` | `availability.log` | `DOWN\|stroj` — stroj neodpovídá na ping (CRITICAL) | ano, při `STATUS: UP` |
| `capacity_detector` | `capacity.log` | `DISK_FULL\|stroj\|připojení` — souborový systém nad prahem sběrače (85 %) | ano, když je stroj znovu uveden bez toho připojení (viz poznámka níže) |
| `storage_detector` | `storage.log` | `ZFS_ISSUE\|stroj` — ZFS pool není zdravý (CRITICAL) | ano, při `STATUS: HEALTHY` |
| `temperature_detector` | `temperature.log` | `TEMP_HIGH\|stroj` — WARNING od 75 °C, CRITICAL od 85 °C | ano, pod 75 °C |
| `port_detector` | `ports.log` (`ss -tuln`) | `PORTS\|stroj` — změnil se seznam naslouchajících portů (WARNING, bezpečnost) | ano, když je seznam zase stabilní |
| `security_detector` | soubor se `secure` nebo `security` ve jménu, běžně `secure.log` | `SECURE_ATTACK_UNBANNED\|stroj` — jedna veřejná IP s aspoň 5 neúspěšnými přihlášeními v jedné dávce | ne (pravidla životního cyklu) |
| `ha_detector` | `homeassistant.log` | `HA_UPDATE\|entita`, `HA_BACKUP_FAIL\|entita`, `HA_ALERT\|entita` (baterie, teplota, napětí, proud) | ano, když entita už v potížích není |
| `detector_windows` | `windows-*.log` (zapisuje Sentinel z `/api/ingest/windows`) | vytížení CPU / RAM / disku, neúspěšná přihlášení, systémové chyby a pády (`PERF\|WIN\|…`, `SECURITY\|WIN\|…`, `BSOD\|WIN\|…`, `SYSERR\|WIN\|…`) | výkonové nálezy ano, ostatní ne |
| `detector_universal_security` | libovolný log ve stylu auth/syslog, který mu přidělíte | `SEC\|skupina\|hash` — chybná hesla, sudo se špatným heslem, instalace/odebrání balíčku rootem, „POSSIBLE BREAK-IN ATTEMPT“ | ne; řádek navíc posílá do fronty AI a do Teams |

!!! tip "Kdy se nález uzavře sám a kdy ne"
    Od Overhealth 2026.12.002 dostane každý dosažitelný stroj ve **stavových** souborech (`capacity.log`, `storage.log`, `services.log`, `temperature.log`, `ports.log`, `audit.log`) hlavičku `SERVER: <host>`, i když nemá co hlásit. Hlavička bez dalších řádků detektoru řekne, že stroj prošel bez nálezu, takže služba, která zase běží, nebo uklizený disk svůj nález uzavře při dalším běhu. **Nedosažitelný** stroj v těchto souborech dál chybí; jeho nálezy zůstanou, dokud se znovu neohlásí nebo je neuzavře vypršení v životním cyklu (výchozí 24 h, `lifecycle.stale_ttl_by_severity`). **Událostní** soubory (`system.log`, `secure.log`, security) uvádějí jen to, co se stalo, takže jejich nálezy vyprší podle pravidel životního cyklu.

Co znamenají čísla v `audit.log`: `UPDATES` je počet **všech** čekajících aktualizací z `apt-get -s upgrade` (text nálezu jim říká bezpečnostní), `VULN` počítá řádky s vysokým rizikem z `debsecan`. Na stroji bez `apt-get` je počet vždy 0.

### Nastavení detektorů

| Detektor | Kde | Klíč | Výchozí | Význam |
|---|---|---|---|---|
| `port_detector` | `params` | `allowed_ports` | — | porty, které se nikdy nepočítají jako změna; `"*"` = všechny stroje, nebo jméno stroje; jednotlivé porty i rozsahy `"5900-5999"` |
| `availability_detector` | `lifecycle` | `default_down_servers` | `[]` (žádný vestavěný seznam) | stroje, které jsou normálně **vypnuté**: hlásí `UNEXPECTED_UP\|stroj` (INFO), když naběhnou, a nic, když jsou dole |
| `temperature_detector` | nejvyšší úroveň | `temperature_hosts` | `[]` (všechny) | jen tyto stroje (vzory) mají vlastní čidlo; ostatní se přeskočí a jejich staré nálezy uzavřou |
| `temperature_detector` | `params` | `warn_limit` / `crit_limit` | 75 / 85 | °C; nesmyslná dvojice (warn není pod crit) se nahradí výchozími |
| `security_detector` | `params` | `min_attempts` | 5 | počet pokusů z jedné veřejné adresy, než se ohlásí (IPv4 i IPv6; privátní, loopback, link-local a carrier-grade NAT se nikdy nepočítají) |
| `ha_detector` | nejvyšší úroveň `ha_thresholds` | `battery_low_pct` | 30 | slabá baterie (%); entita je baterie, když má `device_class` `battery` |
| | | `battery_entities` | `[]` | další globy entit, které jsou baterie |
| | | `disk_temp_critical_c` | 70 | teplota disku |
| | | `server_temp_critical_c` | 60 | teplota serveru |
| | | `rpi_temp_warning_c` | 60 | teplota jednodeskového počítače |
| | | `voltage_min_v` | 220 | mez podpětí |
| | | `voltage_mains_floor_v` | 100 | čidlo se bere jako síťové napětí, jakmile někdy ukázalo aspoň tolik |
| | | `voltage_entities` | `[]` | vzory entit, které měří síťové napětí (když jsou zadané, platí jen ony) |
| | | `current_max_a` | 8 | vysoký odběr proudu |
| | | `print_failure_pct` | 60 | pravděpodobnost selhání 3D tisku |
| | | `ignore_entities` | `[]` | vzory entit k ignorování |
| `detector_windows` | `params` | `failed_login_warn` / `failed_login_crit` | 5 / 20 | neúspěšná přihlášení za 10 minut |
| | | `cpu_warn`, `ram_warn` | 90 | vytížení v % (CRITICAL od 97) |
| | | `disk_warn` / `disk_crit` | 90 / 97 | zaplnění disku v % |
| | | `audit_logon_types` | `[10]` | typy přihlášení do root auditu: 10 = RDP; typ 3 (síťové, sdílené složky) je proud, za kterým nikdo nesedí, přidejte ho jen pokud ho chcete |

### Úplný příklad

```yaml
plugin_dir: [/opt/Sentinel/sentinel/plugins, /opt/sentinel-plugins]
input_stale_hours: 24

detectors:
  # data z Overhealth
  - {plugin: availability_detector, match_pattern: availability.log}
  - {plugin: audit_detector,        match_pattern: audit.log}
  - {plugin: port_detector,         match_pattern: ports.log,
     params: {allowed_ports: {"*": [22, 443]}}}
  - {plugin: temperature_detector,  match_pattern: temperature.log}
  - {plugin: services_detector,     match_pattern: services.log}
  - {plugin: capacity_detector,     match_pattern: capacity.log}
  - {plugin: storage_detector,      match_pattern: storage.log}
  # událostní soubory se zapisují jen při události -> čerstvost nekontrolovat
  - {plugin: system_detector,       match_pattern: system.log,   stale_hours: 0}
  - {plugin: security_detector,     match_pattern: secure.log,   stale_hours: 0}
  # stroje s Windows
  - {plugin: detector_windows,      match_pattern: "windows-*.log", stale_hours: 0}
```

!!! tip "Agent má přednost"
    Má-li stroj [agenta Sentinelu](agent.md), disky, služby, porty, teploty a aktualizace hlásí agent sám. Nálezy detektorů ze seznamu `agent_primary_detectors` se u takového stroje neukládají a už uložené uzavře hodinový úklid. Když agent zmlkne na déle než `agent_primary_minutes`, detektor hlášení zase převezme.

## Provoz

### Znovunačtení detektorů bez restartu

Soubory detektorů (i se změněným kódem) se načtou znovu, když:

- **uložíte `config.yaml`**,
- superadmin klikne na **Reload pluginů** (v okně API klíčů),
- někdo s právy admina zavolá `POST /api/plugins/reload`.

Odpověď volání API vypíše načtené detektory a jejich vzory.

### Co hledat v logu

```bash
journalctl -u sentinel --since today | grep PluginManager
```

| Řádek v logu | Význam |
|---|---|
| `PluginManager: Loaded 'port_detector' for 'ports.log'` | načten, vše v pořádku |
| `Plugin 'x.py' nenalezen v: /adr1, /adr2` | soubor `x.py` není v žádném z vypsaných adresářů |
| `KRITICKÉ — nenačteno 1/12 detektorů: x` | souhrn: kolik detektorů z configu se nenačetlo |
| `Plugin 'x' is missing 'Detector' class` | soubor nemá třídu jménem `Detector` |
| `'x' vyžaduje chybějící moduly: …` | detektor deklaruje modul Pythonu, který není nainstalovaný |
| `Error loading 'x': …` | soubor nejde naimportovat (syntaktická chyba, selhaný import) |
| `Runtime error in plugin x: …` | `process()` na některých řádcích vyhodil výjimku |

### Sentinel hlídá své detektory

| Nález | Závažnost | Kdy | Co dělat |
|---|---|---|---|
| **SENTINEL · detectors_missing** | kritická | detektor z configu se nenačetl | v logu hledejte `nenalezen v:`, zkontrolujte `plugin_dir` a nainstalovaný balíček |
| **SENTINEL · stale_input** | střední | kontrola jednou za hodinu: žádný vstupní soubor načteného detektoru se nezměnil za `input_stale_hours` (nebo `stale_hours` detektoru) | běží sběrač? U zdroje, který zapisuje jen při nálezu, nastavte `stale_hours: 0` |

Detektor, ke kterému zatím neexistuje žádný odpovídající soubor, kontrola čerstvosti přeskočí.

### Vlastní vzory (Pattern Editor)

Na jednoduché pravidlo „tenhle řádek znamená problém“ nepotřebujete soubor detektoru. Vzor založený v Pattern Editoru (nebo přes `POST /api/patterns`) má název, regulární výraz, detektor, ke kterému patří (pole `plugin`), a kanál. **Zapnutý** vzor se porovnává s týmiž novými řádky, které dostává jeho detektor:

| Vlastnost | Hodnota |
|---|---|
| Klíč nálezu | `PATTERN|<id vzoru>|<název souboru>` — jeden nález na vzor a soubor |
| Text | `<název vzoru>: <poslední shodný řádek>` |
| Kanál | zvolený (`agent`, `security`, `infra` nebo `root`); cokoli jiného spadne do `agent` |
| Závažnost | warning |
| Uzavře se | ne samotným vzorem — pravidly životního cyklu nebo ručně |

Vzory se znovu načítají nejvýš jednou za 30 sekund; vypnutím vzoru přestanou vznikat nové shody. Vzor s neplatným regulárním výrazem se přeskočí. Vzor vidí jen řádky souborů, které už čte některý záznam v `detectors`.

## Vlastní detektor

Potřebujete: adresář pro své detektory, jeden soubor `.py` s třídou jménem `Detector` a jednu položku v `config.yaml`.

### Krok 1 — poznejte svůj log

Rozmyslete si, jak řádky vypadají. V příkladu aplikace zapisuje `/var/log/sentinel/logs/myapp.log`:

```text
web-01 INFO request served
web-01 ERROR database connection refused
web-02 INFO request served
```

!!! tip "Log musí být v log_dir a končit na .log"
    Sentinel sleduje jen soubory `*.log` v `log_dir`. Loguje-li vaše aplikace jinam, nechte ji zapisovat (nebo kopírovat, nebo přes symlink adresáře) do `log_dir`. Když Sentinel soubor uvidí poprvé, začne na jeho **konci** — starší řádky nehlásí.

### Krok 2 — vytvořte detektor

```bash
sudo mkdir -p /opt/sentinel-custom
sudo nano /opt/sentinel-custom/app_errors.py
```

```python
"""app_errors — reports application errors from myapp.log.

Line format:  <host> <LEVEL> <message>
              web-01 ERROR database connection refused
"""
from datetime import datetime, timezone
from sentinel import api


class Detector(api.BaseDetector):
    # Optional: human name shown in the UI (cs / en)
    display_name = {"cs": "Chyby aplikace", "en": "Application errors"}

    def __init__(self, name, config_params=None):
        super().__init__(name, config_params)
        # params: from config.yaml (detectors -> params)
        self.min_errors = int(self.config_params.get("min_errors", 1))

    def process(self, lines, file_path):
        errors = {}   # host -> list of error messages
        seen = set()  # hosts that appeared in this batch

        for line in lines:
            parts = line.strip().split(None, 2)
            if len(parts) < 3:
                continue                      # empty or malformed line
            host, level, message = parts
            seen.add(host)
            if level.upper() in ("ERROR", "CRITICAL"):
                errors.setdefault(host, []).append(message)

        for host in seen:
            key = f"APP_ERROR|{host}"         # identity of the finding
            found = errors.get(host, [])
            if len(found) >= self.min_errors:
                api.report_problem(key, {
                    "status": "active",
                    "plugin_name": self.name,
                    "host": host,
                    "channel_type": "infra",
                    "severity": "WARNING",
                    "last_value": len(found),
                    "last_line": f"{len(found)} application errors, last: {found[-1]}",
                    "log_file": file_path,
                    "last_seen": datetime.now(timezone.utc).isoformat(),
                })
            else:
                prev = api.get_problem(key)
                if prev and prev.get("status") in ("active", "acknowledged"):
                    api.resolve_problem(key)  # problem is gone -> close it

    def popis(self, zprava, lang):
        """Optional: readable text for the raw message, or None."""
        if "application errors" not in zprava:
            return None
        if lang == "en":
            return "The application is logging errors. " + zprava
        return "Aplikace zapisuje chyby. " + zprava
```

Pravidla:

| Pravidlo | Proč |
|---|---|
| jméno souboru = jméno detektoru (`app_errors.py` → `plugin: app_errors`) | Sentinel soubor hledá podle jména |
| třída se musí jmenovat **`Detector`** a dědit **`api.BaseDetector`** | jinak „missing 'Detector' class“ |
| import přes `from sentinel import api` | funguje z libovolného adresáře; `api.BaseDetector` pochází z `base.py` v Sentinelu |
| `__init__(self, name, config_params=None)` volá `super().__init__` | pak jsou nastavené `self.name` a `self.config_params` |
| `process(self, lines, file_path)` | `lines` = seznam nových řádků (s `\n`), `file_path` = celá cesta k souboru |
| nepouštějte ven výjimky kvůli běžně špatnému vstupu | výjimka přeskočí zbytek dávky a v logu se ukáže jen jako „Runtime error“ |

### Co patří do `report_problem`

`api.report_problem(klic, data)` bere **klíč** a **slovník** (ne pojmenované argumenty).

| Pole | Povinné | Význam |
|---|---|---|
| `last_line` | **ano** | text nálezu; bez něj se nic neuloží |
| `status` | doporučené | `"active"`; `"resolved"`, `"ok"`, `"cleared"` nebo `"recovered"` místo toho nález uzavřou |
| `host` | doporučené | stroj, ke kterému nález patří |
| `channel_type` | doporučené | `security` → seznam Security, `root` → seznam Root, cokoli jiného (např. `infra`) → infrastruktura |
| `severity` | nepovinné | např. `CRITICAL`, `WARNING`, `INFO` |
| `plugin_name` | doporučené | `self.name`; bez něj ho Sentinel odhaduje podle volajícího modulu |
| `last_value`, `log_file`, `last_seen`, další pole | nepovinné | uloží se s nálezem a jsou vidět v jeho detailu |

Další užitečné funkce v `api`:

| Funkce | Co dělá |
|---|---|
| `api.resolve_problem(klic)` | uzavře nález (totéž co `api.mark_resolved(klic)`) |
| `api.get_problem(klic)` | uložený nález jako slovník, nebo `None` |
| `api.get_active_keys(prefix)` | klíče aktivních nálezů začínající `prefix` |
| `api.reconcile_issues(prefixy, nahlasene_klice, host=None)` | uzavře aktivní nálezy s těmito prefixy, které teď nahlášené **nebyly** — jen pro detektory, které v jedné dávce vidí **celý** stav |
| `api.stable_key_hash(text)` | krátký stabilní hash pro skládání klíčů (nepoužívejte `hash()` z Pythonu, ten se po každém restartu mění) |
| `api.get_infrastructure_label(file_path)` | označení skupiny z `infrastructure_mapping` podle jména souboru (výchozí `OTHER`) |
| `api.save_telemetry_snapshot(kategorie, {metrika: hodnota})` | uloží čísla pro grafy |
| `api.log(zprava)` | zapíše řádek do logu Sentinelu |

Potřebuje-li detektor další modul Pythonu, uveďte ho na začátku souboru: `REQUIREMENTS = ["psutil"]`. Když modul chybí, detektor se přeskočí se srozumitelným řádkem v logu; modul nainstalujte do prostředí Sentinelu (`/opt/Sentinel/venv/bin/pip install psutil`).

### Krok 3 — zapněte ho

```yaml
plugin_dir:
  - /opt/Sentinel/sentinel/plugins
  - /opt/sentinel-plugins
  - /opt/sentinel-custom
detectors:
  - plugin: app_errors
    match_pattern: "myapp*.log"
    params:
      min_errors: 2
```

Uložte soubor a podívejte se do logu:

```bash
journalctl -u sentinel -n 50 | grep app_errors
# PluginManager: Loaded 'app_errors' for 'myapp*.log'
```

Pak přidejte zkušební řádky a sledujte, jak se objeví karta:

```bash
echo "web-01 ERROR test from admin" | sudo tee -a /var/log/sentinel/logs/myapp.log
echo "web-01 ERROR test from admin" | sudo tee -a /var/log/sentinel/logs/myapp.log
```

!!! tip "Sentinel musí soubor přečíst"
    Běží-li Sentinel pod jiným uživatelem než root, musí mít adresář i soubor `.py` čitelné (např. `chmod 755` na adresář, `644` na soubor).

### Krok 4 — otestujte ho

Test bez běžícího Sentinelu: funkce `api` se nahradí atrapami (mock), takže se nic nezapisuje do databáze. Uložte ho vedle detektoru jako `test_app_errors.py`:

```python
import importlib.util
import os
import sys
import unittest
from unittest import mock

SENTINEL_ROOT = os.environ.get("SENTINEL_ROOT", "/opt/Sentinel")
DETECTOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_errors.py")
sys.path.insert(0, SENTINEL_ROOT)

# Load the file the same way Sentinel does: as sentinel.plugins.<name>
spec = importlib.util.spec_from_file_location("sentinel.plugins.app_errors", DETECTOR)
app_errors = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = app_errors
spec.loader.exec_module(app_errors)


class TestAppErrors(unittest.TestCase):
    def run_detector(self, lines, existing=None):
        det = app_errors.Detector("app_errors", {"min_errors": 2})
        api = app_errors.api
        with mock.patch.object(api, "report_problem") as report, \
             mock.patch.object(api, "resolve_problem") as resolve, \
             mock.patch.object(api, "get_problem", return_value=existing):
            det.process(lines, "/var/log/sentinel/logs/myapp.log")
        return report, resolve

    def test_two_errors_create_finding(self):
        report, _ = self.run_detector([
            "web-01 ERROR database connection refused\n",
            "web-01 ERROR database connection refused\n",
        ])
        key, data = report.call_args.args
        self.assertEqual(key, "APP_ERROR|web-01")
        self.assertEqual(data["last_value"], 2)

    def test_one_error_is_below_limit(self):
        report, _ = self.run_detector(["web-01 ERROR timeout\n"])
        report.assert_not_called()

    def test_clean_batch_resolves_open_finding(self):
        _, resolve = self.run_detector(["web-01 INFO all good\n"],
                                       existing={"status": "active"})
        resolve.assert_called_once_with("APP_ERROR|web-01")

    def test_readable_text(self):
        det = app_errors.Detector("app_errors")
        self.assertIsNone(det.popis("something else", "en"))
        self.assertTrue(det.popis("3 application errors, last: x", "en").startswith("The application"))


if __name__ == "__main__":
    unittest.main()
```

Spusťte ho Pythonem Sentinelu. Import Sentinelu otevírá adresář jeho databáze, takže buď spouštějte jako root, nebo nasměrujte `SENTINEL_DB_DIR` do pomocného adresáře:

```bash
cd /opt/sentinel-custom
mkdir -p /tmp/sentinel-test-db
SENTINEL_DB_DIR=/tmp/sentinel-test-db /opt/Sentinel/venv/bin/python -m unittest -v test_app_errors.py
```

Testy by v provozu neměly zůstávat v adresáři uvedeném v `plugin_dir` — držte je v repozitáři se zdrojáky a kopírujte jen detektor.

### Srozumitelné názvy a texty

Obě možnosti jsou nepovinné:

- **`display_name = {"cs": "…", "en": "…"}`** — název na kartách, v detailu nálezu, ve filtru upozornění, v upozorněních i souhrnech. Bez něj se název odvodí ze jména souboru (`detector_disk_io` → „Disk io“).
- **`popis(self, zprava, lang)`** — dostane surový `last_line` a jazyk uživatele (`"cs"` nebo `"en"`) a vrátí srozumitelnou větu, nebo `None`, aby zůstal původní text.

### Dobré klíče

| Ano | Ne |
|---|---|
| `TYP\|stroj` nebo `TYP\|stroj\|věc` (`DISK_FULL\|web-01\|/data`) | dávat do klíče měnící se čísla nebo časy — každá hodnota by udělala novou kartu |
| jeden klíč na problém, který jde opravit samostatně | jeden klíč na všechno na stroji — nejde pak uzavřít jen část |
| uzavřít nález, když problém pomine | spoléhat jen na vypršení v životním cyklu |

## Řešení problémů

| Příznak | Příčina | Co dělat |
|---|---|---|
| Nález **SENTINEL · detectors_missing**, v logu `nenalezen v:` | soubor není v žádném adresáři `plugin_dir` | nainstalujte `sentinel-plugins`, zkontrolujte překlepy v `plugin:` a adresáře v `plugin_dir` |
| Balíček je nainstalovaný, detektor pořád chybí | `plugin_dir` neobsahuje `/opt/sentinel-plugins` | přidejte adresář do seznamu |
| `missing 'Detector' class` | třída se jmenuje jinak | přejmenujte ji na `Detector` |
| `vyžaduje chybějící moduly` | modul z `REQUIREMENTS` není nainstalovaný | `/opt/Sentinel/venv/bin/pip install <modul>` a znovu načíst |
| `Error loading` | syntaktická chyba nebo selhaný import v souboru | spusťte `python3 -m py_compile soubor.py`, opravte, znovu uložte `config.yaml` |
| Detektor je načtený, ale nic nehlásí | soubor není v `log_dir`, nekončí na `.log`, nebo `match_pattern` neodpovídá jeho **jménu** | zkontrolujte `ls log_dir` a vzor; nový soubor se čte od konce |
| `Runtime error in plugin x` | výjimka uvnitř `process()` | špatné řádky přeskakujte přes `continue`; celou hlášku najdete v logu |
| Nález se nikdy neuzavře | detektor nevolá `resolve_problem` | doplňte větev s uzavřením; do té doby ho uzavřou pravidla životního cyklu |
| `SERVICE_FAILED` nebo `DISK_FULL` zůstává po opravě | Overhealth starší než 2026.12.002 stroj bez nálezu neuvádí, nebo je stroj teď nedosažitelný | aktualizujte Overhealth; jinak počkejte na vypršení v životním cyklu (výchozí 24 h) nebo nález uzavřete ručně |
| Při každém běhu nová karta | klíč obsahuje měnící se hodnotu | skládejte klíč jen ze stálých částí |
| **SENTINEL · stale_input** u detektoru | jeho vstupní soubor se 24 h nezměnil | zkontrolujte sběrač; u zdrojů, které píší jen při události (`system.log`, `secure.log`, události Windows), nastavte `stale_hours: 0` |
| Nález detektoru u stroje s agentem hned zmizí | totéž hlásí agent (`agent_primary_detectors`) | je to záměr; chcete-li obojí, vyřaďte detektor ze seznamu |
| `port_detector` hlásí změnu po každém restartu služby | služba pokaždé otevře jiný port | přidejte port nebo rozsah do `allowed_ports` |
| Stroj hlásí „nečekaně naběhl“ místo „nedostupný“ | jeho jméno je v `lifecycle.default_down_servers` nebo v malém vestavěném seznamu detektoru (`DEFAULT_DOWN_SERVERS` v `availability_detector.py`) | odeberte ho ze seznamu v configu nebo přejmenujte záznam stroje |
