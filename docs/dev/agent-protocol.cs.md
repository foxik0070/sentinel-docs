# Protokol agenta

Tato stránka popisuje, jak se data dostávají **do** Sentinelu: co agent posílá, jak to server zpracuje a jak napsat vlastní kontrolu nebo posílat události ze skriptu.

!!! info "Pro koho je stránka"
    Pro vývojáře, kteří rozšiřují `sentinel-agent`, píší vlastního odesílatele událostí nebo hledají, proč issue vzniklo, nevzniklo nebo zmizelo. Instalace a konfigurace agenta je v [Agent](../components/agent.md), úplný seznam endpointů v [API](api.md).

## Přehled

```mermaid
flowchart LR
    C["checks/*<br/>@register_check"] --> D["delta filtr"]
    D --> A["aktivní problémy<br/>+ stavový soubor"]
    A --> P["odeslání<br/>(změny + potvrzení)"]
    P -->|HTTPS POST| I["/api/v1/agent/ingest"]
    I --> PR["problems<br/>(issues)"]
    I --> T["telemetrie"]
    I --> H["hw_daily"]
    I --> S["ai_sessions"]
```

Agent jednou za cyklus spustí všechny kontroly. Kontrola vrací **události**. Nové jsou jen události se změněnou zprávou; trvající problémy se posílají znovu v každém cyklu. Server z událostí dělá issues, ukládá číselné metriky a drží agenta ve stavu online.

## Vstupní endpointy

| Endpoint | Ověření | Kdo ho používá | Co dělá |
|---|---|---|---|
| `POST /api/v1/agent/ingest` | `Authorization: Bearer <token agenta>` | sentinel-agent, most sentinel-alert, vaše skripty | plný příjem: události, metriky, AI sezení, heartbeat |
| `POST /api/v1/ingest/bulk` | token **v každé položce** | dávkoví odesílatelé | až 100 strojů v jednom požadavku, jen události |
| `POST /api/ingest/windows` | `Authorization: Bearer <windows_ingest_key>` | sběrač z Windows | připisuje události do logu, který čte detektor |
| `POST /api/agents/register` | přihlášený superadmin | UI / skripty správce | zaregistruje hostname, vrátí jeho token |
| `POST /api/sentinel-hw/register` | přihlášený superadmin | UI | zaregistruje HW zařízení (kategorie `hw`), vrátí token |

Všechny příjmové endpointy mají limit požadavků na IP klienta (akce `ingest`). Při překročení vrací `429`.

## Ověření

Každý agent má **vlastní token**, uložený s jeho hostname v tabulce `agents`. Server ověřuje dvojici `hostname` + token; token jednoho stroje pro jiný neplatí.

Token lze získat dvěma způsoby:

1. **Ruční registrace.** Superadmin zaregistruje hostname v UI (nebo `POST /api/agents/register`) a token zkopíruje do `sentinel_api.token` v configu agenta.
2. **Automatická registrace.** Config serveru obsahuje `auto_register_token` (prázdný = vypnuto). Config agenta nese tento sdílený token. Při prvním hlášení server nový hostname zaregistruje (čeká na schválení), vygeneruje mu vlastní token a vrátí ho jako `issued_token`. Agent si ho uloží a dál používá jen ten.

```mermaid
sequenceDiagram
    participant A as Agent
    participant S as Sentinel
    A->>S: ingest, Bearer <sdílený token>
    S->>S: neznámý hostname → registrace, nový token
    S-->>A: 200 {"issued_token": "..."}
    A->>A: uložit do agent_token (0600)
    A->>S: další ingest, Bearer <vlastní token>
    S->>S: token_issued = 1
    Note over S: sdílený token je pro tento hostname odmítnut
```

Pravidla, která je dobré znát:

- Sdílený token zaregistruje jen **platný** hostname (písmena, číslice, `.`, `_`, `-`, nejvýš 64 znaků, bez `..`).
- Sdílený token platí jen pro hostname bez záznamu, nebo se záznamem, který čeká na schválení a vlastní token nepoužil (každý takový požadavek dostane nově vydaný token). **Schválený** záznam — i ručně registrovaný — nebo záznam, který už vlastní token použil, je **odmítnut** (`401`). Totéž platí pro požadavek podepsaný sdíleným tokenem a pro hlásiče Overwatch.
- Takový stroj se znovu zapojí tak, že správce záznam smaže, nebo mu vygeneruje nový token; v obou případech je třeba odstranit uložený `agent_token` (viz [Přeinstalace stroje](../admin/agents.md#preinstalace-stroje)).
- Vydaný token se ukládá do souboru `agent_token` ve stejném adresáři jako stavový soubor (výchozí `/var/lib/sentinel-agent/agent_token`, starší instalace `/var/lib/sentinel/agent_token`), práva `0600`. Pokud soubor existuje, **má přednost** před `sentinel_api.token` z configu — nástroj pro správu konfigurace tak může dál zapisovat sdílený token, aniž by cokoli rozbil.
- Agent vydaný token převezme, jen když má aspoň 32 znaků a liší se od současného.

Chybějící hostname nebo token, neznámá dvojice i odmítnutý sdílený token vrací `401 {"status": "unauthorized"}`.

**Rotace.** Je-li `agent_protocol.token_rotate_days` větší než 0 (výchozí 0 = vypnuto), může odpověď na úspěšné hlášení nést v `issued_token` nový token. Dostane ho jen agent, který v `capabilities` uvádí `token_rotation` a už se ohlásil vlastním tokenem. Předchozí token platí ještě 1 hodinu; na požadavek s ním server znovu pošle aktuální token.

### Přes proxy

[Sentinel Proxy](../components/proxy.md) předá bajty požadavku beze změny a přidá jednu hlavičku, podepsanou vlastním tokenem agenta:

```
X-Sentinel-Relay: v1 id=<jméno> ts=<odesláno> recv=<přijato> stored=<0|1> addr=<adresa klienta> sig=<64 hex>
```

`sig` je HMAC-SHA256 z těchto řádků spojených `\n`: `relay-v1`, `id`, `ts`, `recv`, `stored`, `addr`, `POST`, cesta, SHA-256 těla, SHA-256 hodnoty `X-Sentinel-Signature`. Server ji přijme od schváleného stroje uvedeného v `agent_relays`, nejvýš 300 s starou, a odpoví hlavičkou stejného jména:

| Odpověď | Význam |
|---|---|
| `ok` | obálka platí, stavový kód patří k požadavku agenta |
| `duplicate` | tento uložený požadavek už byl přijat |
| `refused <unknown, bad, skew nebo old>` | obálka se nepřijala. Živý požadavek pak pokračuje, jako by tam nebyla |

Při `stored=1` se podpis agenta porovnává s `recv` místo současného času a nonce s tabulkou v databázi. Nálezy se změní, jen když je požadavek novější než všechno, co stroj dosud podepsal; jinak jdou jeho události jen do historie stroje.

## Obsah požadavku

```json
{
  "timestamp": "2026-12-07T10:15:02.123456+00:00",
  "hostname": "web-01",
  "agent_version": "2026.12.035",
  "os_name": "Debian GNU/Linux 12 (bookworm)",
  "os_id": "debian",
  "events": [
    {
      "plugin": "agent_storage_capacity_monitor",
      "target": "/var",
      "status": "WARNING",
      "message": "Disk usage on /var is over the warning limit."
    },
    {
      "plugin": "agent_systemd_global_monitor",
      "target": "unit_matrix",
      "status": "WARNING",
      "message": "Failed systemd units: medium: backup.service",
      "severity": "medium",
      "code": "failed_units",
      "params": {"units": {"medium": ["backup.service"]}}
    }
  ],
  "metrics": {
    "agent_cycle_sec": 3,
    "disk_used_pct:/var": 87.4,
    "temp_cpu": 52
  },
  "ai_sessions": []
}
```

### Pole nejvyšší úrovně

| Pole | Typ | Povinné | Význam |
|---|---|---|---|
| `hostname` | řetězec | ano | identita stroje; součást každého klíče issue |
| `events` | pole | ne | změny a potvrzení (alias `alerts`) |
| `timestamp` | ISO 8601 | ne | kdy data vznikla; server z něj počítá zpoždění dat (alias `data_timestamp`) |
| `agent_version` | řetězec | ne | zobrazuje se v tabulce agentů (aliasy `version`, `agent_sha`); ukládá se nejvýš 40 znaků |
| `os_name` | řetězec | ne | `PRETTY_NAME` z `/etc/os-release` |
| `os_id` | řetězec | ne | `ID` z `/etc/os-release` |
| `metrics` | objekt | ne | `název → číslo`; ukládá se do telemetrie, viz [Metriky](#metriky) |
| `ai_sessions` | pole | ne | strukturovaný seznam běžících AI nástrojů, viz [AI sezení](#ai-sezeni) |
| `partial` | boolean | ne | `true` = požadavek nese jednotlivé události, ne celý stav; nálezy, které v něm chybí, se nesrovnávají (viz níže) |
| `stopping` | objekt | ne | `{"reason": "..."}` — agent ohlašuje, že se zastavuje; viz [Heartbeat a offline](#heartbeat-a-offline) |

Prázdný seznam `events` je platný požadavek: je to **heartbeat** a drží agenta online.

### Pole události

| Pole | Typ | Povinné | Význam |
|---|---|---|---|
| `plugin` | řetězec | ano | název kontroly, např. `agent_storage_capacity_monitor` (alias `check_name`). Server ho převede na malá písmena. Určuje kanál. |
| `target` | řetězec | agent: ano | na co se kontrola dívala (`/var`, `sshd`, `cycle`). Agent používá `plugin:target` jako svůj místní klíč. |
| `status` | řetězec | ano | `OK` / `ok` / `resolved` issue uzavře, cokoli jiného (`WARNING`, `CRITICAL`, `INFO`, `active`) ho drží otevřené |
| `message` | řetězec | ano | text pro člověka. Musí být **stálý** — bez čísel, která se mění každý cyklus. |
| `severity` | řetězec | ne | `low`, `medium`, `high` nebo `critical` (na velikosti písmen nezáleží). Jiné hodnoty se ignorují. |
| `code` | řetězec | ne | strojově čitelný druh nálezu (`failed_units`, `file_changed`) |
| `params` | objekt | ne | data ke `code`; Sentinel z `code` + `params` složí čitelnou větu v jazyce uživatele |
| `evidence` | objekt | ne | důkazy sebrané na stroji |
| `auto_response` | objekt | ne | plán a výsledek automatického zásahu na stroji |
| `details` | cokoli | ne | volná data navíc (most sentinel-alert sem dává původní událost) |

Celý objekt události se ukládá k issue jako `details`, takže `code`, `params` i cokoli dalšího zůstanou k dispozici.

!!! warning "Pole `key` neexistuje"
    Klíč issue skládá server: `AGENT|<hostname>|<plugin>`. `target` v něm **není**. Dvě události téhož pluginu s různým targetem na jednom stroji aktualizují **totéž issue** — vyhraje poslední. Pokud potřebujete oddělená issues, použijte různé názvy pluginů.

### Odpověď

| Pole | Kdy | Význam |
|---|---|---|
| `status` | vždy | `success` |
| `processed` | vždy | počet událostí v požadavku |
| `issued_token` | automatická registrace | vlastní token stroje; uložte a používejte ho |

Chybové odpovědi: `400` (tělo není JSON objekt), `401`, `413` (tělo v gzipu je po rozbalení větší než 8 MB), `429`, `500` (s `message`).

Tělo smí být komprimované s `Content-Encoding: gzip`; server ho rozbalí (nejvýš 8 MB). Server nikdy neposílá konfiguraci zpět — config agenta spravuje jeho balíček a vaše správa konfigurace.

### Od stavu k issue

| Stav události | Co udělá server |
|---|---|
| `OK`, `resolved` | vyřeší `AGENT|host|plugin` |
| `OK` u **kritického bezpečnostního** issue | nevyřeší: označí „už neprobíhá“ a čeká na potvrzení člověkem |
| cokoli jiného | založí nebo aktualizuje issue (`save_problem`); platnou `severity` uloží |
| cokoli jiného, stroj v údržbě | přeskočí — nic se neuloží |

Po zpracování událostí server **srovná stav**: každé aktivní issue `AGENT|host|*`, které v tomto požadavku nebylo nahlášeno jako aktivní, dostane `missing_count + 1`. Když dosáhne `auto_resolve_missing_count` (výchozí 3), issue se vyřeší automaticky. Proto agent trvající problémy posílá znovu v každém cyklu.

Srovnání se **přeskočí** u požadavků s `"partial": true` a u každého požadavku od zařízení kategorie `alert` nebo `hw`. Tito producenti posílají po jedné události, takže chybějící nález neznamená, že pominul.

### Kanál a závažnost

Kanál se určí z názvu pluginu podle mapy `channels` v configu serveru. Vyhrává první shoda v pořadí:

| Kanál | Výchozí vzory |
|---|---|
| `root` | `root_monitor`, `agent_security_root_monitor` |
| `maintenance` | kontroly aktualizací, nutného restartu, certifikátů, zombie procesů a kernel taint |
| `security` | `agent_security_*`, `agent_network_port_security`, `detector_security`, `sentinel_alert_*` |
| `agent` | vše ostatní (`channel_default`) |

Pokud událost nenese platnou `severity`, zobrazená závažnost se odvodí: stav `CRITICAL` → `critical`, kanál `security` nebo `root` → `high`, `maintenance` → `low`, jinak `medium`.

### Metriky

`metrics` je plochý objekt čísel. Server:

1. uloží snímek telemetrie (drží se krátce, slouží pro grafy a detekci anomálií),
2. vyhodnotí prahová pravidla agenta,
3. zapíše hardwarové metriky do denního souhrnu `hw_daily` (min/max/součet/poslední za den, drží se 180 dní) a vyhodnotí z něj trendy.

Metriky pro `hw_daily` se poznají podle prefixu:

| Metrika | Význam |
|---|---|
| `disk_used_pct:<cesta>` | zaplnění disku v % |
| `smart_realloc:<disk>` | realokované sektory |
| `smart_pending:<disk>` | sektory čekající na realokaci |
| `smart_media_errors:<disk>` | chyby integrity média (NVMe) |
| `smart_wear_used_pct:<disk>` | opotřebení SSD v % |
| `edac_ce:<řadič>` | opravitelné chyby paměti (ECC) |
| `temp_cpu` | teplota CPU ve °C |

Další metriky, které agent posílá: `agent_cycle_sec`, `agent_check_sec:<kontrola>` (jen kontroly, které trvaly 10 s a víc) a `ai_sessions` (počet).

### AI sezení

`ai_sessions` je seznam objektů s poli `pid`, `user`, `tool`, `category`, `model`, `cwd`, `cmdline`, `remote` a `started_at`. Server je drží ve vlastní tabulce, mimo issues.

- Identita sezení je `(host, pid, started_at)`. Opakované hlášení jen aktualizuje `last_seen`.
- Sezení, které chybí v dalším seznamu téhož stroje, se uzavře.
- **Prázdný seznam znamená „nic neběží“** a uzavře všechna sezení stroje. Když jste se nedívali, klíč vynechte — přesně to dělá agent, když je AI kontrola vypnutá.
- Pokud stroj přestane hlásit úplně, sezení nepotvrzená déle než `ai_sessions_stale_minutes` (30) se uzavřou.

## Strana agenta

### Cyklus

```mermaid
flowchart LR
    R["run_cycle()<br/>všechny kontroly"] --> AP["_apply_and_push()"]
    AP --> ST["aktivní problémy<br/>uložit stav"]
    ST --> PU["push_to_sentinel()"]
    PU --> W["čekat<br/>metrics_push_sec"]
    W --> R
```

1. Hned po startu agent pošle jednu OK událost `agent_core_updater` (restart při aktualizaci balíčku se tak vrátí dřív, než vyprší limit heartbeatu na serveru), a pak čeká `intervals.boot_delay_sec` (výchozí 90 s), aby se služby stihly rozběhnout.
2. V každém cyklu spustí všechny kontroly v registrovaném pořadí a změří, jak dlouho která trvala.
3. Aktualizuje registr aktivních problémů a uloží stavový soubor.
4. Odešle nové události a potvrzení všech trvajících problémů.
5. Počká `intervals.metrics_push_sec` (výchozí 60 s).

Doba mezi dvěma hlášeními je tedy **doba cyklu + `metrics_push_sec`**.

### Delta filtr

`should_report(key, message)` vrací `True`, jen když se zpráva pro daný klíč liší od posledně nahlášené. Kontrola ho volá, než přidá událost. Proto musí být zpráva stálá: `"Disk usage on /var is 87 %"` by byla „nová“ každý cyklus, `"Disk usage on /var is over the warning limit."` se nahlásí jednou. Čísla patří do `params` nebo `metrics`.

!!! tip "Jeden klíč na kontrolu"
    Dvě kontroly nesmí nikdy používat stejný klíč delta filtru — každá by přepisovala poslední zprávu té druhé a obě by hlásily každý cyklus. Test v repozitáři agenta hlídá doslovné klíče proti duplicitám.

### Aktivní problémy a potvrzování

Každá událost mimo OK se uloží do `active_issues` pod `plugin:target` — **celá událost** včetně `code`, `params` a `severity`. V každém cyklu agent pošle všechny aktivní problémy, které nebyly součástí změn tohoto cyklu. Server při každém hlášení přepíše uložené detaily, takže kdyby se znovu posílal jen `status` a `message`, smazal by se čitelný popis; proto se drží celá událost.

Vypnutá kontrola už nikdy nepošle OK. Pro kontroly uvedené v `PLUGIN_GATES` (plugin → přepínač v configu) proto agent jejich aktivním problémům pošle OK událost *„Check disabled in agent config“*.

### Stavový soubor

Výchozí `/var/lib/sentinel/state.json` (`agent_core.state_file`), práva `0600`, adresář `0750`. Přežije restart, takže restart ani znovu nepošle všechny přechody na OK, ani nevynuluje základní otisky integrity.

| Klíč | Obsah |
|---|---|
| `hostname` | stav se ignoruje, pokud patří jinému hostname |
| `issues` | aktivní problémy (celé události) |
| `reported_states` | poslední zpráva pro každý klíč delta filtru |
| `pending_events` | dosud nedoručené události |
| `response_history` | nedávné automatické zásahy (strop za hodinu) |
| `baselines` | otisky souborů, SUID soubory, moduly jádra, privilegované skupiny, firewall, routy, DNS, snímky souborů |

`sentinel-agent --issues` vypíše aktivní problémy z tohoto souboru; `--dry-run` jednou spustí všechny kontroly a vypíše události jako JSON, nic neodešle a stav nezmění.

### Záložní fronta

Když odeslání selže, události se uchovají v `pending_events` (nejvýš `agent_core.max_pending_events`, výchozí 500; nejstarší se zahodí) a stavový soubor se hned uloží. Při dalším úspěšném odeslání jde fronta první, sloučená s novými událostmi; přesné duplicity (`plugin`, `target`, `status`, `message`) se zahodí, různé přechody zachovají pořadí.

### Politika závažnosti

Před odesláním projde každá událost funkcí `apply_severity_policy()` v `checks/__init__.py`:

| Událost | Výsledek |
|---|---|
| `OK`, `INFO` | beze změny |
| pluginy údržby (aktualizace, nutný restart, certifikáty, zombie, kernel taint) | `INFO` |
| `CRITICAL` od pluginu + targetu, který je veden jako známka útoku (reverse shell, těžba, `ld.so.preload`, další účet s UID 0, SUID v `/tmp`) | zůstává `CRITICAL` |
| jakékoli jiné `CRITICAL` | `WARNING` |

Hodnoty z configu jako `CRIT` a `WARN` předtím normalizuje `norm_severity()`.

### Načtení configu

`SIGHUP` znovu načte config (prahy, zapnuté kontroly). Nastavení spojení (`sentinel_api.url`, token) se čte jen při startu — mění se restartem. Agent soubor **nesleduje**; po úpravě pošlete signál sami, např. `systemctl kill -s HUP sentinel-agent`.

### Heartbeat a offline

Každý úspěšný příjem nastaví agenta na `ONLINE` a aktualizuje `last_seen`. Hlídač na serveru běží každých 60 s a nastaví `OFFLINE`, když je `last_seen` starší než vlastní `heartbeat_timeout` agenta, jinak globální `agent_heartbeat_timeout` (výchozí **180 s**). Doba cyklu + `metrics_push_sec` musí být hluboko pod touto hodnotou; pomalý cyklus agent sám hlásí nad `intervals.cycle_warn_sec` (150 s).

Při přechodu ONLINE → OFFLINE hlídač založí i nález `AGENT|<hostname>|agent_offline` (kanál Agenti, závažnost vysoká, upozornění podle filtrů). Když se agent znovu ohlásí, nález se sám vyřeší. Agenti s nastaveným „ignorovat offline“ nebo v údržbě nález nedostanou.

Při `SIGTERM` agent (od 2026.12.036) pošle poslední požadavek `{"hostname": "...", "events": [], "stopping": {"reason": "..."}}` s limitem 3 s. Důvod je `system shutdown`, když se systém vypíná, jinak `SIGTERM (systemctl stop/restart)`. Server jen zapíše čas a důvod (`agents.stopped_at`, `agents.stop_reason`) a nic dalšího z požadavku nezpracuje. Nevrátí-li se agent do vypršení limitu, nález říká, že agent **byl zastaven**; bez ohlášení říká, že **zmizel bez rozloučení** (pád, síť, vypnutý stroj).

## Životní cyklus události

```mermaid
sequenceDiagram
    participant C as Kontrola
    participant A as Agent
    participant S as Sentinel
    participant U as UI
    C->>A: WARNING "Disk /var nad limitem"
    A->>A: delta filtr: nové → aktivní
    A->>S: ingest (událost)
    S->>S: save_problem AGENT|web-01|plugin
    S-->>U: new_alert
    loop každý cyklus
        A->>S: potvrzení (stejná událost)
        S->>S: missing_count = 0
    end
    C->>A: OK "Disk /var zpět pod limitem"
    A->>A: odebrat z aktivních
    A->>S: ingest (OK)
    S->>S: mark_resolved
    S-->>U: issue_resolved
```

Pokud agent problém prostě přestane zmiňovat (třeba kontrola spadla), server issue vyřeší po třech hlášeních bez něj.

## Jak napsat novou kontrolu agenta

Příklad přidá kontrolu, která varuje, když se soubor příliš dlouho nezměnil — třeba časová značka, kterou zapisuje noční úloha.

**1. Vyberte místo.** Kontroly jsou metody mixin tříd v `checks/` (`SystemChecks`, `StorageChecks`, …), které `SentinelAgent` dědí. Metodu přidejte do existujícího mixinu. Nový modul by navíc potřeboval import a novou bázovou třídu v `sentinel_agent.py`.

**2. Napište metodu** a zaregistrujte ji dekorátorem `@register_check(pořadí)`. Pořadí určuje pozici v cyklu; použijte volné číslo.

```python
# checks/system.py, uvnitř třídy SystemChecks
    @register_check(235)
    def check_file_age(self):
        """Warns when a watched file has not changed for too long."""
        events = []
        cfg = self.config.get('checks', {}).get('file_age', {}) or {}
        if not cfg.get('enabled', False):          # off by default
            return events
        for path, max_hours in (cfg.get('files') or {}).items():
            try:
                age_h = (time.time() - os.path.getmtime(path)) / 3600.0
            except OSError:
                status, msg = "WARNING", "Watched file %s is missing." % path
            else:
                if age_h > float(max_hours):
                    status = "WARNING"
                    msg = "File %s has not changed for more than %s h." % (path, max_hours)
                else:
                    status, msg = "OK", "File %s is up to date." % path
            # stable text → reported only on change
            if self.should_report("file_age:%s" % path, msg):
                events.append({
                    "plugin": "agent_file_age_monitor",
                    "target": path,
                    "status": status,
                    "message": msg,
                    "code": "file_age",
                    "params": {"path": path, "max_hours": max_hours},
                })
        return events
```

Pravidla, která příklad dodržuje:

- **Výchozí stav vypnuto**, zapíná se přepínačem v configu.
- **Stálá zpráva**, čísla v `params`.
- **Jedinečný klíč delta filtru** (`file_age:<cesta>`).
- **Kompatibilita s Pythonem 3.6** — agent běží i na starých systémech. Místo `text=True` použijte `universal_newlines=True`, místo `capture_output` `stdout=subprocess.PIPE`; `subprocess.run` vždy předejte `timeout`.
- **Nepoužívejte `CRITICAL`** pro provozní problémy — politika závažnosti z něj stejně udělá `WARNING`.

**3. Zaregistrujte přepínač** v `PLUGIN_GATES` v `sentinel_agent.py`, aby se aktivní problém po vypnutí kontroly uzavřel:

```python
    "agent_file_age_monitor": ("file_age", "enabled"),
```

**4. Nastavte ji** v `/etc/sentinel/agent_config.yaml`:

```yaml
checks:
  file_age:
    enabled: true
    files:
      /var/lib/backup/last_success: 26
```

**5. Napište test** do `tests/`. Fixture `agent` v `tests/conftest.py` sestaví agenta bez čtení skutečného configu.

```python
# tests/test_file_age.py
import os
import time

from checks import registered_check_names


def test_registered():
    assert "check_file_age" in registered_check_names()


def test_old_file_warns_once(agent, tmp_path):
    f = tmp_path / "stamp"
    f.write_text("x")
    old = time.time() - 30 * 3600
    os.utime(str(f), (old, old))
    agent.config = {"checks": {"file_age": {"enabled": True, "files": {str(f): 26}}}}

    events = agent.check_file_age()
    assert [(e["plugin"], e["status"]) for e in events] == [("agent_file_age_monitor", "WARNING")]
    assert agent.check_file_age() == []        # same message → delta filter


def test_disabled_sends_nothing(agent):
    agent.config = {"checks": {"file_age": {"enabled": False}}}
    assert agent.check_file_age() == []
```

V repozitáři agenta spusťte `python3 -m pytest -q` a na testovacím stroji `sentinel-agent --dry-run`, abyste viděli skutečné události.

**6. Volitelně na straně serveru.** Název pluginu skončí v kanálu `agent`. Pro lidský název a přeloženou větu ke `code`/`params` rozšiřte katalog názvů a textů v Sentinelu (`nalezy_text.py`).

## Posílání událostí z vlastního skriptu

Odesílatelem může být jakýkoli program, který umí HTTPS. Potřebuje zaregistrovaný hostname a jeho token.

```bash
SENTINEL=https://sentinel.example.com
TOKEN=<your-agent-token>

curl -sS "$SENTINEL/api/v1/agent/ingest" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
        "hostname": "backup-job",
        "events": [{
          "plugin": "script_backup",
          "target": "nightly",
          "status": "WARNING",
          "severity": "medium",
          "message": "Nightly backup did not finish."
        }]
      }'
# {"processed":1,"status":"success"}
```

Issue uzavřete odesláním stejného `plugin` se `"status": "OK"`.

!!! warning "Použijte samostatnou identitu"
    Srovnání stavu funguje po hostname: každé hlášení (po třech hlášeních) vyřeší aktivní issues, které nezmiňuje. Když skript a agent sdílejí jeden hostname, hlášení jednoho postupně řeší issues toho druhého. Dejte skriptu vlastní hostname (např. `backup-job`) a pokud nehlásí každých pár minut, zvyšte této identitě heartbeat timeout nebo jí v UI nastavte „ignorovat offline“. Skript, který posílá jednotlivé události místo celého stavu, má navíc posílat `"partial": true`; jeho hlášení pak nic nevyřeší tím, že to vynechají.

Pro mnoho strojů najednou je `POST /api/v1/ingest/bulk` s `{"alerts": [{"hostname": "...", "token": "...", "events": [...]}]}` (nejvýš 100 položek). Zpracuje jen události a heartbeat: žádné metriky, AI sezení, závažnost, srovnání stavu ani automatickou registraci. Platí stejné brány jako u jednotlivého příjmu: stroj musí být schválený, nálezy stroje v údržbě se neukládají a počítá se limit na stroj. Položka nemůže nést podpis požadavku, takže při `agent_protocol.signatures: require` endpoint odmítne každou položku.

## Další odesílatelé

**Most sentinel-alert** (`bridge.py`). Posílá na stejný endpoint pod vlastním zaregistrovaným hostname a tokenem (proměnné `SENTINEL_URL`, `SENTINEL_TOKEN`, `SENTINEL_AGENT_HOSTNAME` nebo stránka nastavení). Své události překládá takto:

| Událost sentinel-alert | `plugin` | Stav |
|---|---|---|
| zásah honeypotu | `fail2ban_honeypot` | `active`, `severity` z configu — vyšší, když útočník něco dělal (údaje, příkazy, stahování) nebo přišel z privátní adresy |
| ban | `fail2ban` | `active` |
| kontrola služby | `service_monitor` | `ok` když běží, jinak `active` |
| zařízení v LAN nové / offline / online | `port_security` | `active` / `active` / `ok` |

Každých 60 s posílá i heartbeat (`sentinel_alert`, `ok`). Každý požadavek nese jedinou událost a `"partial": true`, `check_name` je jen náhradou za `plugin`, takže všechny události jednoho druhu sdílejí na stroji jedno issue.

**sentinel-hw.** Zařízení registruje superadmin (`/api/sentinel-hw/register`, kategorie `hw`, uloží se i adresa webového rozhraní). Zařízení události neposílá; issues a metriky čte ze Sentinelu pomocí API klíče. Jsou-li nastavené `sentinel_api.hostname` a `sentinel_api.token` (z registrace), pošle po každém úspěšném dotazu prázdné dílčí hlášení (`{"hostname": "...", "partial": true, "events": []}`), takže se ukazuje jako ONLINE. Stav online se řídí stejnou tabulkou `agents` a stejnými pravidly heartbeatu jako u agenta.

**Sběrač z Windows.** `POST /api/ingest/windows` s `Authorization: Bearer <windows_ingest_key>` (prázdný klíč = endpoint vypnutý, špatný klíč = `403`). Tělo `{"host": "...", "events": [{...}, ...]}`, nejvýš 500 událostí na požadavek. Z událostí nevznikají issues přímo: každá se připíše jako řádek JSON do `<log_dir>/windows-<host>.log` odkud ho může číst jen váš vlastní detektor; žádný dodávaný to nedělá.

## Známá omezení

- `target` není součástí klíče issue na serveru (viz [Obsah požadavku](#obsah-pozadavku)).

Viz také: [Architektura](architecture.md), [API](api.md), [Agent](../components/agent.md).
