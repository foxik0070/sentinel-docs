# Detektory a pluginy

**Detektor** je malý soubor v Pythonu, který čte log a z řádků, které znamenají „něco je špatně“, dělá v Sentinelu **nálezy**. Tahle stránka vysvětluje, odkud se detektory berou, jak je zapnout a jak napsat vlastní.

## K čemu to je

Ne všechno pohlídá agent. Některá data existují jen jako log: logy vaší vlastní aplikace, události z jiného systému. Detektor takový log přečte a rozhodne:

- **je tu problém?** → založí (nebo potvrdí) nález,
- **problém pominul?** → nález uzavře.

Sentinel s sebou veze dva základní detektory. Vlastní můžete přidat, aniž byste sahali do Sentinelu. Místní kontroly stroje dělá [agent Sentinelu](agent.md), ne detektory.

!!! warning "Balíček `sentinel-plugins` skončil"
    Balíček s volitelnými detektory (i sběrač [Overhealth](overhealth.md), který pro většinu z nich sbíral data) se už nevyvíjí ani nevydává. Stroje hlídejte [agentem](agent.md); na infrastrukturních serverech lze místo něj použít [Sentinel Overwatch](https://github.com/foxik0070/sentinel-overwatch), který jen čte. Pro jiné logy napište [vlastní detektor](#vlastni-detektor). Máte-li balíček ještě nainstalovaný, viz [Odstranění balíčku](#odstraneni-balicku-sentinel-plugins).

| Kde | Co tam je |
|---|---|
| Sentinel (`/opt/sentinel-commander/sentinel/plugins`) | `base.py` (rozhraní `BaseDetector`), `system_detector`, `services_detector` |
| váš adresář (např. `/opt/sentinel-custom`) | vaše detektory |

## Jak to funguje

```mermaid
flowchart LR
    C["Sběrač<br/>(vaše aplikace, jiný<br/>systém, příjem z Windows)"] -->|zapíše| L["log soubor<br/>v log_dir"]
    L -->|změna| W["Sentinel<br/>sleduje log_dir"]
    W -->|nové řádky| D["detektor<br/>process()"]
    D -->|report_problem| F["nález<br/>(karta)"]
    D -->|resolve_problem| R["uzavřeno"]
    F --> N["upozornění"]
```

1. Něco zapíše log soubor do **`log_dir`** (výchozí `/var/log/sentinel-commander/logs`). Sledují se jen soubory, jejichž jméno končí na **`.log`**.
2. Sentinel změnu zaznamená a přečte **nové řádky** od minula. Soubor, který sběrač pokaždé nahradí celý (viz [Logy přepisované celé](#logy-prepisovane-cele)), se čte pokaždé od začátku.
3. Pro každou položku v `detectors`, jejíž `match_pattern` odpovídá **jménu souboru**, zavolá Sentinel metodu detektoru `process(lines, file_path)`.
4. Když detektor najde problém, zavolá `api.report_problem(klic, data)`. **Klíč** je identita nálezu: tentýž klíč znovu jen potvrdí existující nález, jiný klíč založí novou kartu.
5. **Nový** nález se objeví v rozhraní a Sentinel pošle upozornění podle vašeho nastavení ([Kanály upozornění](../admin/channels.md)).
6. Když problém pomine, detektor zavolá `api.resolve_problem(klic)` a nález se uzavře. Pokud to detektor neudělá nikdy, nález později uzavřou pravidla životního cyklu (viz [Nálezy](../user/findings.md)).

### Kde Sentinel hledá soubory detektorů

```mermaid
flowchart LR
    CFG["config.yaml<br/>plugin: app_errors"] --> D1{"1. adresář<br/>v plugin_dir"}
    D1 -->|nalezen| OK["načten"]
    D1 -->|tady není| D2{"2. adresář"}
    D2 -->|nalezen| OK
    D2 -->|nikde| M["log: not found in:<br/>nález detectors_missing"]
```

- `plugin_dir` může být **jeden adresář** (řetězec) nebo **seznam**. Prochází se v uvedeném pořadí.
- Mají-li dva adresáře soubor se stejným jménem, **vyhrává první**. Chcete-li vestavěný detektor nahradit vlastní verzí, dejte svůj adresář v seznamu dřív.

## Odstranění balíčku sentinel-plugins

```bash
sudo apt-get remove sentinel-plugins     # Debian / Ubuntu
sudo dnf remove sentinel-plugins         # RHEL / Rocky / Alma
```

Potom upravte `/etc/sentinel/config.yaml`:

1. z `plugin_dir` odeberte jen `/opt/sentinel-plugins`, ostatní adresáře ponechte,
2. smažte nebo vypněte (`enabled: false`) každou položku v `detectors`, jejíž detektor není vestavěný ani váš: `audit_detector`, `availability_detector`, `capacity_detector`, `storage_detector`, `temperature_detector`, `port_detector`, `security_detector`, `ha_detector`, `detector_windows`, `detector_universal_security`.

Detektor, který zůstane zapnutý bez svého souboru, se zapíše do logu jako `Plugin 'x.py' not found` a `not loaded` a založí kritický nález **SENTINEL · detectors_missing**. Nálezy, které po odstraněných detektorech zůstaly otevřené, uzavřou pravidla životního cyklu, nebo je uzavřete ručně. Události poslané na `/api/ingest/windows` se dál zapisují do `windows-*.log`, ale Sentinel žádný detektor, který by je četl, neveze.

## Konfigurace

Všechno je v `/etc/sentinel/config.yaml`. Stačí soubor uložit — Sentinel načte konfiguraci i detektory znovu bez restartu.

### Základní klíče

```yaml
log_dir: /var/log/sentinel-commander/logs          # odkud detektory čtou logy
plugin_dir:                              # kde hledat soubory detektorů (v tomto pořadí)
  - /opt/sentinel-commander/sentinel/plugins       # základ, který veze Sentinel
  - /opt/sentinel-custom                 # vaše detektory (volitelně)
input_stale_hours: 24                    # nahlásit detektor, jehož vstup se tak dlouho nezměnil

detectors:
  - plugin: app_errors                   # jméno souboru bez .py
    match_pattern: myapp.log             # jméno souboru v log_dir, lze použít * a ?
    enabled: true                        # nepovinné, výchozí true
    stale_hours: 24                      # nepovinné, přebije input_stale_hours, 0 = nekontrolovat
    params:                              # nepovinné, nastavení tohoto detektoru
      min_errors: 2
```

| Klíč | Výchozí | Význam |
|---|---|---|
| `log_dir` | `/var/log/sentinel-commander/logs` | adresář s logy; sleduje se i s podadresáři |
| `plugin_dir` | `[/opt/sentinel-commander/sentinel/plugins, /opt/sentinel-plugins]` (druhý zbyl po zrušeném balíčku; chybějící adresář nevadí) | řetězec nebo seznam adresářů |
| `detectors[].plugin` | — | jméno souboru bez `.py` (povinné) |
| `detectors[].match_pattern` | — | které soubory detektor dostane (povinné); porovnává se jen se jménem souboru, ne s cestou |
| `detectors[].enabled` | `true` | `false` = nenačítat |
| `detectors[].stale_hours` | hodnota `input_stale_hours` | `0` = nehlídat čerstvost vstupu tohoto detektoru; vlastní hodnota větší než 0 hlásí i chybějící vstupní soubor |
| `detectors[].stale_per_file` | `false` | `true` = posuzovat každý soubor odpovídající `match_pattern` samostatně (jinak stačí jeden čerstvý) |
| `detectors[].ok_match` | — | regulární výraz řádku o úspěchu; vstup je čerstvý, jen když takový řádek přišel během `stale_hours` |
| `detectors[].params` | `{}` | předá se detektoru jako `self.config_params` |
| `input_stale_hours` | `24` | viz [Provoz](#provoz) |
| `snapshot_logs` | `[]` | vzory jmen logů, které se přepisují celé, viz [níže](#logy-prepisovane-cele) |
| `snapshot_settle_seconds` | `0` | jak dlouho se takový log nesmí měnit, než se přečte; `0` = číst hned |
| `agent_primary_detectors` | `[audit_detector, capacity_detector, services_detector, temperature_detector, port_detector]` | detektory, jejichž nálezy se zahodí, když má stroj vlastního agenta |
| `agent_primary_minutes` | `30` | jak nedávno se musel agent ozvat, aby se počítal |

Položka bez `plugin` nebo bez `match_pattern` se ignoruje.

### Vestavěné detektory (vždy k dispozici)

| Detektor | Čte | Hlásí (klíč) | Uzavře se, když |
|---|---|---|---|
| `system_detector` | `system.log` (chyby z journalu) | `OOM_KILL\|stroj` (došla paměť), `KERNEL_PANIC\|stroj` (kernel panic nebo zamrznutí, seznam Root), `SYS_ERR\|stroj` (ostatní chyby) | jde o události: vyprší po `lifecycle.event_issue_max_age_hours` (48) |
| `services_detector` | `services.log` | `SERVICE_FAILED\|stroj\|jednotka` — spadlá služba systemd (WARNING) | stroj je znovu uveden bez té služby (hlavička `SERVER: <host>` bez řádku s ní) |

Nastavení těchto dvou:

| Klíč | Výchozí | Význam |
|---|---|---|
| `ignored_failed_services` | `[motd-news.service, apt-news.service]` | služby, které `services_detector` nikdy nehlásí |
| `lifecycle.sys_err_keywords` | slova jako `error`, `fail`, `critical`, `timeout`, `denied` | regulární výrazy, podle kterých je řádek chyba (nahradí výchozí seznam) |
| `lifecycle.sys_err_ignore_patterns` | seznam známých neškodných hlášek | regulární výrazy k ignorování (**nahradí** výchozí seznam) |
| `lifecycle.sys_err_ignore_patterns_extra` | `[]` | regulární výrazy k ignorování **navíc** k výchozímu seznamu — používejte tenhle |

Ani jeden z nich nemá vlastní zdroj dat: něco musí zapisovat `system.log` / `services.log` do `log_dir`. Pokud to nic nedělá, vypněte je (`enabled: false`) a staré kopie těch souborů smažte, jinak vznikne **SENTINEL · stale_input**.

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
journalctl -u sentinel-commander --since today | grep PluginManager
```

| Řádek v logu | Význam |
|---|---|
| `PluginManager: Loaded 'port_detector' for 'ports.log'` | načten, vše v pořádku |
| `Plugin 'x.py' not found in: /adr1, /adr2` | soubor `x.py` není v žádném z vypsaných adresářů |
| `CRITICAL — not loaded 1/12 detectors: x` | souhrn: kolik detektorů z configu se nenačetlo |
| `Plugin 'x' is missing 'Detector' class` | soubor nemá třídu jménem `Detector` |
| `'x' requires missing modules: …` | detektor deklaruje modul Pythonu, který není nainstalovaný |
| `Error loading 'x': …` | soubor nejde naimportovat (syntaktická chyba, selhaný import) |
| `Runtime error in plugin x: …` | `process()` na některých řádcích vyhodil výjimku |

### Sentinel hlídá své detektory

| Nález | Závažnost | Kdy | Co dělat |
|---|---|---|---|
| **SENTINEL · detectors_missing** | kritická | detektor z configu se nenačetl | v logu hledejte `not found in:`, zkontrolujte `plugin_dir` a nainstalovaný balíček |
| **SENTINEL · stale_input** (jeden za detektor) | střední | kontrola jednou za hodinu: žádný vstupní soubor detektoru se nezměnil, soubor chybí (jen s vlastním `stale_hours`), nebo nepřišel řádek `ok_match` | běží sběrač a nekončí chybou? U zdroje, který zapisuje jen při nálezu, nastavte `stale_hours: 0` |
| **SENTINEL · detector_failing** (jeden za detektor) | vysoká | `process()` třikrát po sobě skončil chybou, takže log nikdo nevyhodnocuje (Sentinel 2026.12.189) | přečtěte chybu v nálezu, opravte detektor nebo jeho nastavení; první úspěch nález zavře |
| **SENTINEL · bad_ok_match** | střední | `ok_match` detektoru nejde použít | opravte výraz v `config.yaml` |

Bez vlastního `stale_hours` se detektor, ke kterému neexistuje žádný soubor, přeskočí. Klíč nálezu je `SENTINEL|stale_input|<detektor>` (se `stale_per_file` ještě jméno souboru).

`ok_match` pozná skript, který končí chybou, ale dál do logu zapisuje:

```yaml
  - plugin: app_errors
    match_pattern: myapp.log
    stale_hours: 2
    ok_match: '^STATUS: OK'      # tento řádek musí přijít aspoň jednou za 2 h
```

- Čas úspěchu se bere z času změny souboru a ukládá se, takže ho restart Sentinelu neobnoví.
- U logu, ke kterému se jen přidává, se hodnotí nově příchozí řádky. Soubor, který sběrač pokaždé přepisuje celý, uveďte v `snapshot_logs`, jinak přepsání stejně dlouhým obsahem nemusí být zaznamenáno.
- Po prvním nastavení se prohledá konec souboru (posledních 256 KiB).
- Z řádku se posuzuje prvních 2000 znaků. Neplatný výraz nebo výraz s vnořeným opakováním (např. `(a+)+`) se ignoruje, zapíše do logu a hlídá se jen čas změny souboru.
- `ok_match` odhalí i log, který Sentinel **nesmí číst**. Čas jeho změny vidět je, takže podle stáří vypadá zdravě; bez čitelného řádku o úspěchu se nález otevře.

**Dokud zdroj mlčí, jeho nálezy zůstávají otevřené** (Sentinel 2026.12.189). Nálezy, které nikdo nepotvrzuje, se běžně po čase zavřou. Detektor s otevřeným nálezem `stale_input` se z toho vynechává: že od něj nic nepřichází, neznamená, že problém pominul.

Zdroj z několika souborů, kde musí být každý čerstvý a skončit dobře:

```yaml
detectors:
  - plugin: app_errors
    match_pattern: myapp-*.log
    stale_hours: 2               # každý soubor aspoň jednou za 2 h
    stale_per_file: true         # jeden čerstvý soubor nezakryje ostatní
    ok_match: '^STATUS: OK'
```

Se `stale_per_file` se posuzují jen soubory, které existují. Smazaný soubor nikomu nechybí, dokud vzoru odpovídá nějaký jiný.

### Logy přepisované celé

Některé sběrače nepřidávají: každý běh zapíše celý současný stav znovu. Takové soubory uveďte v `snapshot_logs`. Sentinel je pak při každé změně čte od začátku, i když je nový obsah stejně dlouhý jako starý, a problémy, které v novém stavu chybí, se mohou zavřít.

```yaml
snapshot_logs:                   # vzory jména souboru, ne cesty
  - status.log
  - inventory-*.log
snapshot_settle_seconds: 5       # číst, až se 5 s nic nezapsalo
```

- Sběrač, který soubor píše po částech, lze zastihnout uprostřed, a co ještě není zapsané, vypadá jako vyřešené. `snapshot_settle_seconds` počká, až se tak dlouho nic nepřidá. Nastavte ho delší, než jsou pauzy mezi zápisy, a mnohem kratší než interval sběrače: soubor, který se nikdy neustálí, se nikdy nepřečte.
- Nastavení je jedno pro všechny soubory v `snapshot_logs`. Pro ostatní logy nic nedělá.
- Nejlepší je zapisovat do dočasného souboru ve stejném adresáři (se jménem, které nekončí na `.log`) a pak ho přejmenovat. Přejmenovaný soubor je úplný, takže ho Sentinel přečte hned, bez čekání.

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

Rozmyslete si, jak řádky vypadají. V příkladu aplikace zapisuje `/var/log/sentinel-commander/logs/myapp.log`:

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

Potřebuje-li detektor další modul Pythonu, uveďte ho na začátku souboru: `REQUIREMENTS = ["psutil"]`. Když modul chybí, detektor se přeskočí se srozumitelným řádkem v logu; modul nainstalujte do prostředí Sentinelu (`/opt/sentinel-commander/venv/bin/pip install psutil`).

### Krok 3 — zapněte ho

```yaml
plugin_dir:
  - /opt/sentinel-commander/sentinel/plugins
  - /opt/sentinel-custom
detectors:
  - plugin: app_errors
    match_pattern: "myapp*.log"
    params:
      min_errors: 2
```

Uložte soubor a podívejte se do logu:

```bash
journalctl -u sentinel-commander -n 50 | grep app_errors
# PluginManager: Loaded 'app_errors' for 'myapp*.log'
```

Pak přidejte zkušební řádky a sledujte, jak se objeví karta:

```bash
echo "web-01 ERROR test from admin" | sudo tee -a /var/log/sentinel-commander/logs/myapp.log
echo "web-01 ERROR test from admin" | sudo tee -a /var/log/sentinel-commander/logs/myapp.log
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

SENTINEL_ROOT = os.environ.get("SENTINEL_ROOT", "/opt/sentinel-commander")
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
            det.process(lines, "/var/log/sentinel-commander/logs/myapp.log")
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
SENTINEL_DB_DIR=/tmp/sentinel-test-db /opt/sentinel-commander/venv/bin/python -m unittest -v test_app_errors.py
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
| Nález **SENTINEL · detectors_missing**, v logu `not found in:` | soubor není v žádném adresáři `plugin_dir` | položku zrušeného detektoru smažte nebo vypněte; zkontrolujte překlepy v `plugin:` a adresáře v `plugin_dir` |
| `missing 'Detector' class` | třída se jmenuje jinak | přejmenujte ji na `Detector` |
| `requires missing modules` | modul z `REQUIREMENTS` není nainstalovaný | `/opt/sentinel-commander/venv/bin/pip install <modul>` a znovu načíst |
| `Error loading` | syntaktická chyba nebo selhaný import v souboru | spusťte `python3 -m py_compile soubor.py`, opravte, znovu uložte `config.yaml` |
| Detektor je načtený, ale nic nehlásí | soubor není v `log_dir`, nekončí na `.log`, nebo `match_pattern` neodpovídá jeho **jménu** | zkontrolujte `ls log_dir` a vzor; nový soubor se čte od konce |
| `Runtime error in plugin x` | výjimka uvnitř `process()` | špatné řádky přeskakujte přes `continue`; celou hlášku najdete v logu |
| Nález se nikdy neuzavře | detektor nevolá `resolve_problem` | doplňte větev s uzavřením; do té doby ho uzavřou pravidla životního cyklu |
| Při každém běhu nová karta | klíč obsahuje měnící se hodnotu | skládejte klíč jen ze stálých částí |
| **SENTINEL · stale_input** u detektoru | vstupní soubor se 24 h nezměnil, chybí, nebo nepřišel řádek `ok_match` | zkontrolujte sběrač a jeho chyby; u zdrojů, které píší jen při události (`system.log`), nastavte `stale_hours: 0` |
| Nález detektoru u stroje s agentem hned zmizí | totéž hlásí agent (`agent_primary_detectors`) | je to záměr; chcete-li obojí, vyřaďte detektor ze seznamu |
