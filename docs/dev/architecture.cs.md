# Architektura

Tato stránka vysvětluje, jak Sentinel funguje uvnitř: která vlákna běží, jak se z řádku logu nebo z hlášení agenta stane nález (issue), jak odcházejí notifikace a jak se načítá konfigurace. Je určena vývojářům, kteří chtějí měnit jádro nebo psát detektor. Databáze má vlastní stránku [Databáze](database.md).

!!! note "Pojmy na této stránce"
    **Issue** (nález) = jeden řádek v tabulce `problems`, určený **klíčem**, např. `AGENT|web01|agent_disk_monitor`.
    **Detektor** (plugin) = třída v Pythonu, která čte řádky logu a hlásí nálezy.
    **Agent** = `sentinel-agent` na sledovaném stroji, posílá hlášení přes HTTPS.
    **Kanál** = kategorie nálezu (`security`, `root`, `agent`, `infra`, `maintenance`, `prediction`, …).

## Přehled

Sentinel je **jeden proces Pythonu** (`python -m sentinel`) spouštěný systemd. Všechno — webový server, sledování logů, AI workery, údržba — běží jako vlákna uvnitř tohoto procesu a sdílí jednu databázi SQLite.

```mermaid
flowchart LR
    subgraph IN["Vstupy"]
        L["soubory logů<br/>v log_dir"]
        A["agenti<br/>HTTPS ingest"]
        X["webhooky, syslog,<br/>SNMP trapy"]
    end
    subgraph P["proces sentinel"]
        W["watcher<br/>(inotify)"]
        PM["plugin_manager<br/>+ detektory"]
        R["routes/<br/>(Flask)"]
        S["state<br/>save_problem"]
        N["notifier"]
        AI["AI workery"]
        M["údržbové<br/>smyčky"]
    end
    DB[("SQLite<br/>sentinel_state.db")]
    L --> W --> PM --> S
    A --> R --> S
    X --> S
    S --> DB
    S --> N
    S -.-> AI
    M --> DB
    N --> T["aplikace v telefonu, Home Assistant,<br/>e-mail, ntfy, Teams, webhook"]
```

### Vlákna

| Vlákno | Kde se spouští | Co dělá |
|---|---|---|
| hlavní vlákno | `__main__.main()` | smyčka po 1 s: ukládá pozice v logách, kontrola integrity souborů, kontrola živosti, hodinové a dvouminutové úlohy, vlastní kontrola webu |
| `SystemdWatchdog` | `__main__` | posílá systemd každých 5 s `WATCHDOG=1` — nic jiného |
| `Observer` (knihovna watchdog) | `__main__` | události inotify pro `log_dir` (řádky logů) a adresář configu (hot reload) |
| `InitialScan` | `__main__` | jednorázově zpracuje řádky zapsané, když služba neběžela |
| `TelemetryFlush` | `__main__` | každých 5 s porovná nové body s pravidly, do DB je zapíše jednou za 5 minut a při ukončení |
| `Agent-Watchdog` | import `state_agents` | každých 60 s označí mlčící agenty `OFFLINE` a založí nález `AGENT|<host>|agent_offline`; denní pročištění, týdenní `VACUUM` |
| ChatService | `chat_service.start_chat_service()` | webový server Flask + Socket.IO (`async_mode='threading'`) a jeho úlohy na pozadí (níže) |
| `Sentinel-Supervisor` | `ollama_service.start_threads()` | asyncio pool AI workerů, čte tabulku `task_queue` |
| `Sentinel-Monitor` | `ollama_service.start_threads()` | každých 300 s ověří, že AI backend odpovídá |
| `NotifierRetry`, `NotifyDigest` | import `notifier` | fronta opakování neodeslaných zpráv; denní souhrn v `notify_digest_hour` |
| přijímače | `__main__` | syslog, SNMP trapy, SNMP polling, topologie — jen když jsou zapnuté v configu |

Úlohy webového serveru (`ChatService`) na pozadí:

| Úloha | Interval | Co dělá |
|---|---|---|
| `daily_cleanup_loop` | krok 30 s | ve 3:00 pročištění a agregace, každých 60 s pravidla snooze + auto-recheck + eskalace, hodinově kontroly DNS, denní/týdenní reporty, AI souhrn |
| `broadcast_alerts_loop` | průběžně | posílá události z fronty do prohlížečů přes Socket.IO |
| `action_cleanup_loop` | 60 s | expiruje staré čekající akce |
| `mqtt_telemetry_loop` | 15 s | publikuje telemetrii do MQTT, když je MQTT zapnuté |
| `ssh_update_check_loop` | podle configu | volitelná kontrola aktualizací přes SSH |

Na požádání vznikají i krátkodobá vlákna: jedno na každou notifikaci, automatickou nápravu, přeindexování RAG, pročištění historie, `VACUUM`, reporty.

### Pořadí startu

```mermaid
flowchart LR
    C["import config<br/>load_config()"] --> D["import state<br/>init_db() + keeper"]
    D --> P["load_plugins()"]
    P --> R["RAG init<br/>(na pozadí)"]
    R --> W["webový server,<br/>AI workery"]
    W --> O["Observer<br/>+ InitialScan"]
    O --> Y["READY=1<br/>hlavní smyčka"]
```

1. `sentinel.config` spustí `load_config()` už při importu, takže konfigurace existuje dřív než cokoli jiného.
2. `sentinel.state` založí nebo zmigruje schéma (`init_db()`) a otevře trvalé spojení keeper — viz [Databáze](database.md#wal-a-spojeni-keeper).
3. Načtou se detektory a zmenší statické JS/CSS (při selhání se pod očekávanými jmény zapíšou nezmenšené kopie, aby se UI načetlo).
4. Startuje webový server, AI pool, přijímače a pozorovatel inotify; předtím se obnoví pozice v logách z minulého běhu, takže se staré řádky nepřehrají znovu.
5. Sentinel ohlásí systemd `READY=1` (unit je `Type=notify`) a vstoupí do hlavní smyčky.

### Watchdogy a samoléčení

**Žádný health endpoint**, který by volal systemd, neexistuje. Proces udržují naživu dva nezávislé mechanismy:

| Mechanismus | Jak funguje | Co se stane při selhání |
|---|---|---|
| systemd watchdog | vlákno `SystemdWatchdog` posílá každých 5 s `WATCHDOG=1`; unit z balíčku má `WatchdogSec=900s` | když zamrzne celý proces, systemd ho ukončí (`SIGABRT`) a spustí znovu; `faulthandler` vypíše zásobníky všech vláken do journalu |
| vlastní kontrola webu | hlavní smyčka každých 30 s volá `GET /api/status_check` na `127.0.0.1` s hlavičkou `X-Sentinel-Self-Check` (200 nebo 401 = živý), s limitem 20 s | 5. selhání: zápis využití RAM; 9.: výpis vláken; 10.: zpráva do Teams a proces skončí, systemd ho spustí znovu |
| živost klíčových vláken | hlavní smyčka hlídá AI supervisor, vlákno webového serveru a observer | když některé umře, proces skončí a systemd ho spustí znovu (`Restart=always`) |

!!! tip "Výpis vláken bez restartu"
    `faulthandler` je zaregistrovaný i pro `SIGUSR1`:
    `sudo kill -USR1 $(systemctl show -p MainPID --value sentinel-commander)` — zásobníky všech vláken se objeví v `journalctl -u sentinel-commander`.

!!! warning "Sentinel nemá obsluhu SIGHUP"
    Na rozdíl od agenta se Sentinel po `SIGHUP` nepřenačítá; výchozí akce proces ukončí (a systemd ho spustí znovu). Změny konfigurace zachytí sledování souboru — viz [Načítání konfigurace](#nacitani-konfigurace).

`SIGTERM` / `SIGINT` nastaví `state.shutdown_event`, uloží pozice v logách a zastaví observer.

## Cesta řádku logu

Aplikace nebo jiný systém zapisuje soubory logů do `log_dir` (výchozí `/var/log/sentinel-commander/logs`). Sentinel zareaguje na událost inotify a předá nové řádky detektorům.

```mermaid
sequenceDiagram
    participant F as soubor logu
    participant W as watcher.LogHandler
    participant PM as plugin_manager
    participant D as Detektor
    participant API as api.report_problem
    participant S as state.save_problem
    participant N as notifier
    F->>W: inotify modified / moved
    W->>W: čtení od poslední pozice
    W->>PM: dispatch(cesta, řádky)
    PM->>D: process(řádky, cesta)
    D->>API: report_problem(klíč, data)
    API->>S: save_problem(klíč, data)
    S->>S: upsert do problems
    S-->>N: nový nález → notify (vlákno)
    API->>API: návrh nápravy, duplicity,<br/>hledání tajemství
```

Krok za krokem:

1. **watcher.py** — `LogHandler` přijme soubory podle vzorů sledování (`*.log`) a přeskočí ignorované (`*.swp`, …). Čte jen to, co přibylo od poslední známé pozice. Soubor menší než poslední pozice byl zrotovaný a čte se od začátku. Soubory typu „snímek“ (`snapshot_logs`), které sběrač pokaždé přepíše celé, se čtou vždy celé.
2. Pozice v logách se ukládají do `kv_settings` (`watcher.offsets`) každých 60 s a při ukončení. Soubor viděný poprvé se nečte od začátku — jeho historie není aktuální problém.
3. **plugin_manager.dispatch()** porovná **jméno** souboru s `match_pattern` každého načteného detektoru (`*` a `?` jako v shellu) a při shodě zavolá `process(lines, file_path)`. Výjimka v detektoru se zaloguje a ostatní detektory nezastaví. Z řádků souboru, který nesleduje žádný detektor, si `unmatched.py` odloží vzorek.
4. Detektor zavolá **`api.report_problem(key, data)`**. `status` `ok` / `resolved` nález naopak vyřeší. Známé vzory falešných poplachů se zahodí už tady.
5. **`state.save_problem()`** je jediné místo, kde nálezy vznikají — používají ho i agenti, webhooky, syslog a vnitřní kontroly. Viz další oddíl.
6. U nového nálezu `report_problem` ještě nabídne návrh nápravy (`actions.maybe_suggest_remediation`), hledá podobné aktivní nálezy, prohledá text kvůli uniklým tajemstvím a se zapnutým `auto_severity_enabled` zařadí klasifikaci závažnosti přes AI.

Jak napsat detektor: [Detektory a pluginy](../components/plugins.md).

### Uvnitř save_problem

```mermaid
flowchart LR
    I["save_problem(klíč, data)"] --> G{"ignorovaný<br/>klíč?"}
    G -->|ano| H["započítat zásah,<br/>nic neukládat"]
    G -->|ne| A{"stroj pokrývá<br/>agent?"}
    A -->|ano| R["vyřešit jako<br/>agent_primary"]
    A -->|ne| U["INSERT … ON CONFLICT<br/>UPDATE problems"]
    U --> NW{"nový?"}
    NW -->|ano| Z["notifikace, MQTT,<br/>štítky, recurring"]
```

- **Ignorované klíče** (`ignored_issues`) se kontrolují první, takže ignorovaný nález nikdy nevytvoří řádek, počet ani notifikaci; aktualizují se jen `hits` / `last_hit` (nejvýš jednou za hodinu).
- **Přednost má agent**: u detektorů ze seznamu `agent_primary_detectors` se nález o stroji, jehož agent se ozval za posledních `agent_primary_minutes`, neuloží (hlavním zdrojem je agent).
- **Upsert** ponechá `first_seen`, obnoví `last_seen`, `details` a `last_line`, zvyšuje `occurrence_count`, dokud je nález otevřený, a nezruší stav `acknowledged`.
- Jen **nový** nález (bez otevřeného řádku s tímto klíčem) spustí notifikaci, MQTT událost `alerts/new`, automatické štítky z `auto_tags`, callbacky životního cyklu a štítek `recurring` (když byl tentýž klíč za posledních 24 hodin aspoň dvakrát vyřešen).

## Cesta hlášení agenta

Agenti posílají přibližně jednou za minutu JSON na `POST /api/v1/agent/ingest` (`routes/agents.py`). Formát popisuje [Protokol agenta](agent-protocol.md).

```mermaid
sequenceDiagram
    participant AG as agent
    participant R as routes/agents ingest
    participant ST as state
    participant DB as SQLite
    AG->>R: POST /api/v1/agent/ingest
    R->>R: rozbalení gzipu (Content-Encoding: gzip), kontrola tokenu, rate limit
    R->>ST: heartbeat, IP, verze, OS
    R->>ST: metriky → telemetrie, prahy
    R->>ST: metriky → hw_daily (trend)
    R->>ST: ai_sessions → save_ai_sessions
    loop každá událost
        R->>ST: save_problem / mark_resolved
    end
    R->>ST: reconcile_agent_issues (ne u dílčích hlášení)
    ST->>DB: zápisy
    R-->>AG: 200 (+ issued_token)
```

| Část hlášení | Kam jde |
|---|---|
| `hostname` + `Authorization: Bearer` | ověření tokenu proti `agents`; sdílený `auto_register_token` zaregistruje **nový** stroj a vrátí mu vlastní token (`issued_token`) |
| (každý požadavek) | `agents.last_seen`, `status='ONLINE'`, IP adresy, zpoždění dat, `agent_version`, `os_name` / `os_id` |
| `metrics` | `telemetry` (+ `metric_daily` pro kategorie mimo agenty), prahy pro agenta (`agent_thresholds`), denní souhrn `hw_daily` a kontrola trendu hardwaru (nálezy `HW_TREND|…`) |
| `ai_sessions` | tabulka `ai_sessions`; prázdný seznam je platné „nic neběží“ a uzavře otevřená sezení |
| `events` | jeden nález na událost, klíč `AGENT|<stroj>|<plugin>`; kanál určí `utils.channel_for_plugin()` (`CHANNEL_MAP` v configu, vyhrává první shoda v pořadí `CHANNEL_MAP_ORDER`); `severity` od agenta se uloží beze změny |
| události v kanálu `root` | `root_audit` (relace se párují podle serveru, tty a času přihlášení) |
| klíče, které v hlášení chybí | uzavře `reconcile_agent_issues()` po `auto_resolve_missing_count` hlášeních — **ne** u hlášení s `"partial": true` a u zařízení kategorie `alert` / `hw` |
| `stopping` | `agents.stopped_at`, `agents.stop_reason`; nic dalšího z požadavku se nezpracuje |

Zvláštní pravidla:

- **Režim údržby** (`agents.maintenance_until` v budoucnosti): události se neukládají.
- **Bezpečnost, stav OK**: bezpečnostní nález se závažností `critical` se **neuzavře** — nastaví se jen `cleared_at` a nález čeká na člověka („útok přestal“ neznamená „útok nebyl“). Nižší závažnosti se uzavřou a sesbírají do jedné zprávy „automaticky vyřešeno“.
- Odpověď může nést `issued_token`. Server agentům konfiguraci neposílá.
- **Agent se nehlásí**: vlákno `Agent-Watchdog` přepne agenta, jehož `last_seen` je starší než jeho limit heartbeatu (výchozí 180 s), na `OFFLINE` a jen při tomto přechodu ONLINE → OFFLINE založí `AGENT|<host>|agent_offline` (Agenti, vysoká, s upozorněním). Agenti s „ignorovat offline“ nebo v údržbě se přeskočí. Další hlášení agenta nález vyřeší. Text rozliší ohlášené zastavení (`stopping`) od agenta, který zmizel bez rozloučení.

## Životní cyklus nálezu

```mermaid
stateDiagram-v2
    [*] --> active: save_problem
    active --> acknowledged: potvrzení
    acknowledged --> active: zrušení potvrzení
    active --> validating: provedena oprava
    validating --> active: znovu nahlášen
    active --> history: vyřešen
    acknowledged --> history: vyřešen
    validating --> history: vyřešen
    history --> [*]: smazán po 90 dnech
```

- **active / acknowledged / validating** jsou otevřené stavy (`problems.status`). Odložení (snooze) stav nemění; nastaví `snoozed_until` a do té doby nález skryje ze seznamů.
- **Vyřešené** nálezy v `problems` nezůstávají: `mark_resolved()` zkopíruje řádek do `issue_history` (s `resolve_reason` a `resolved_by`) a smaže ho. Další hlášení se stejným klíčem založí nový nález.
- Bezpečnostní nález, který zdroj přestal hlásit, dostane `cleared_at`; nekritické se pak vyřeší automaticky, kritické jen člověkem.

Kdo nálezy uzavírá automaticky:

| Mechanismus | Kde | Pravidlo (výchozí hodnoty) |
|---|---|---|
| zdroj hlásí OK | `report_problem`, ingest agenta | stav `ok` / `resolved` |
| párování agenta | `reconcile_agent_issues` | klíč chybí v hlášení agenta |
| detektory s úplným stavem | `api.reconcile_issues` | klíč chybí v úplném průchodu (jen detektory, které vidí celý stav) |
| stáří bez hlášení | `resolve_stale_problems`, hodinově | bez hlášení 48 / 24 / 12 / 6 h podle závažnosti critical / high / medium / low (jinak 24 h); u potvrzených ×2 — `lifecycle.stale_ttl_by_severity` |
| strop událostí | `resolve_aged_event_issues`, hodinově | `SYS_ERR`, `OOM_KILL`, `KERNEL_PANIC` starší než 48 h podle `first_seen` |
| auto-recheck | `issue_lifecycle.auto_recheck_pass`, každých 60 s | otevřený ≥ 6 h a zdroj mlčí (agent online, ale mlčí > 15 min, jiné zdroje > 45 min); nejisté případy zůstávají otevřené |
| duplicity agenta | `resolve_agent_duplicates`, hodinově | nález collectoru o stroji, který pokrývá agent |

Pravidla ověření drží `issue_lifecycle.evaluate()`; tatáž funkce obsluhuje tlačítko „ověřit“ v UI. Je deterministická — bez AI.

## Třídění a texty

Tři malé moduly zajišťují, že každá část UI i každá notifikace říká totéž:

| Modul | Na co odpovídá |
|---|---|
| `utils.channel_for_plugin()` | do kterého kanálu patří kontrola agenta (podle `CHANNEL_MAP`) |
| `channels.issue_list(issue)` | do kterého **seznamu** nález patří: `security`, `root`, `agent`, `infra` nebo `rt` (volitelný detektor ticketovacího systému). Počty v nabídce, přehled i okna incidentů volají tuto jedinou funkci, takže se jejich čísla nemohou rozejít |
| `user_notify.channel_category()` / `derive_severity()` | kategorie a závažnost notifikace (když ji zdroj neposlal: `security`/`root` → high, `maintenance` → low, jinak medium) |
| `finding_text.text()` / `detector_name()` | srozumitelná věta (česky/anglicky) ze surové zprávy agenta nebo detektoru a čitelný název detektoru. Neznámá zpráva se vrátí beze změny. Texty se skládají až při zobrazení nebo odeslání, uložená data zůstávají původní zprávou |

## Cesta notifikací

`notifier.notify()` je **jediná** cesta, kudy notifikace ze Sentinelu odcházejí — nové nálezy, eskalace, souhrny i reporty.

```mermaid
flowchart LR
    S["nový nález"] --> T{"throttle<br/>podle klíče"}
    T --> L["text v jazyce<br/>uživatele"]
    L --> I["kanál instance<br/>(Teams)"]
    L --> U["filtry uživatele<br/>user_notify"]
    U --> G["seskupení<br/>2 min"]
    G --> O["aplikace, Home Assistant,<br/>e-mail, ntfy, Teams, webhook"]
    U --> D["denní souhrn<br/>notify_digest"]
    I --> LOG[("notify_log")]
    O --> LOG
```

1. **Throttle** podle klíče nálezu: 15 min pro `security` / `root`, jinak 1 h. Když selžou všechny cíle, throttle se uvolní, aby prošlo opakování.
2. **Kanál instance**: Teams, pro kanály uvedené v `notify_channels` (a všechny reporty).
3. **Osobní cíle** (`user_notify.py`): každý admin/superadmin si nastaví vlastní cesty (aplikace v telefonu přes `notify_app.py`, Home Assistant, e-mail; webhook, ntfy a vlastní chat v Teams přes `notify_web.py`), hlavní cestu a zálohu pro každou kategorii a filtry — kategorie zapnuto / jen kritické / vypnuto, ztlumení nebo souhrn u jednotlivého detektoru, minimální závažnost, tiché hodiny, vzory strojů. Kategorii `root` vidí admin i superadmin; pravidla pro jednotlivé servery (`servers`) mají přednost před výchozím nastavením a `others_min_severity` omezí ostatní servery. `maintenance` a `prediction` jdou ve výchozím stavu do denního souhrnu.
4. **Seskupení**: pro každý cíl jde první zpráva hned, další během 120 s odejdou jako jedna. Kritické jdou hned, nejvýš 3 za okno.
5. **Opakování**: neodeslaná zpráva se uloží do `notify_outbox` (nejvýš 500 zpráv, 24 h, přežije restart) a zkouší se znovu po 30 s, 2, 5 a pak každých 15 min (`NotifierRetry`). Jen když ji nejde uložit, zůstane v paměti na další tři pokusy.
6. **Denní souhrn**: záznamy nasbírané v `notify_digest` se odešlou jednou denně v `notify_digest_hour` (výchozí 8).
7. Každý skutečný pokus o odeslání se zapíše do `notify_log` (samostatný soubor, 30 dní).

MQTT (`alerts/new`) publikuje zvlášť `save_problem`; je to strojový kanál, ne notifikace pro lidi.

## Načítání konfigurace

```mermaid
flowchart LR
    F["config.yaml"] --> Y["yaml.safe_load"]
    Y --> S["{SECRET:VAR}<br/>z prostředí"]
    S --> G["globály modulu<br/>(výchozí zůstanou)"]
    G --> V["validace<br/>(nikdy nepadá)"]
    V --> K["přepsání z<br/>kv_settings"]
```

- Soubor je `/etc/sentinel/config.yaml`. Když existuje `config.yaml` v datovém adresáři (výchozí `/opt/sentinel-commander/data`), má tato zapisovatelná kopie přednost.
- Hodnoty tvaru `{SECRET:JMENO}` se nahradí z proměnných prostředí, které se pak z prostředí procesu odstraní.
- Každý klíč se zkopíruje do globální proměnné v `sentinel.config`; chybějící klíč si ponechá výchozí hodnotu.
- **Validace Sentinel nikdy nezastaví.** `_validate_config()` (neznámé klíče, výchozí heslo, port, typy cest, LDAP, detektory) a volitelná kontrola JSON schématem zapisují nálezy do `config.VALIDATION_WARNINGS` a do logu; hodnota špatného typu se nahradí výchozí. `python -m sentinel --check-config` nálezy vypíše a při chybách vrátí 1 — použijte ho před nasazením.
- Přepínače integrací změněné v UI (Teams, MQTT) se ukládají do `kv_settings` a mají přednost před souborem.

**Hot reload**: observer sleduje adresář souboru configu (a souboru znalostní báze). Po změně `config.yaml` (debounce 10 s, pak 1 s čekání na dokončení zápisu) Sentinel spustí `load_config()`, znovu zkompiluje vzory sledování, přenačte všechny detektory, znovu inicializuje LDAP a uloží snímek do `config_history`. Změna souboru znalostní báze spustí přeindexování RAG na pozadí. Adresa/port webu, HTTPS a tajný klíč vyžadují restart.

!!! warning "Config čtěte v okamžiku volání"
    `load_config()` přepisuje globální proměnné modulu. Uvnitř funkcí používejte `config.JMENO`; `from sentinel.config import JMENO` si hodnotu uloží jednou a přenačtení nikdy neuvidí.

Konfigurační klíče pro správce: [Konfigurace](../admin/configuration.md).

## Kde se zapojuje AI

AI je volitelná; bez modelu Sentinel dál detekuje, ukládá i posílá notifikace. Práce pro AI se řadí do fronty, nikdy se nedělá přímo v cestě příjmu dat:

- `api.enqueue_ai_task()` a adaptér `ollama_queue` vkládají úlohy do tabulky `task_queue` (priorita podle kanálu, duplicity se zahodí, nejvýš 50 čekajících).
- Vlákno `Sentinel-Supervisor` provozuje `worker_threads` asynchronních workerů, které volají model přes OpenAI API (obvykle AI bránu, která hlídá souběžnost backendů).
- Chat, souhrny, korelace, návrhy oprav a RAG (znalostní báze v ChromaDB) popisuje [AI uvnitř](ai.md).

## Rozložení balíku

| Modul | Odpovědnost |
|---|---|
| `__main__.py` | vstupní bod, `--check-config`, start, hlavní smyčka, oznámení pro systemd, vlastní kontroly |
| `config.py` | výchozí hodnoty, `load_config()`, validace, přepsání z DB |
| `watcher.py` | sledování logů přes inotify, pozice v logách, hot reload configu/KB, kontrola integrity souborů |
| `plugin_manager.py` | načítání detektorů z `plugin_dir` (seznam, vyhrává první shoda), `dispatch()`, vlastní kontroly `detectors_missing` a `stale_input` |
| `plugins/base.py`, `api.py` | `BaseDetector` a API pro detektory (`report_problem`, `resolve_problem`, telemetrie, root audit) |
| `state.py` | fasáda — re-exportuje `state_base`, `state_issues`, `state_agents`; ostatní moduly volají `state.save_problem()` apod. |
| `state_base.py` | cesta k DB, spojení, keeper, schéma a migrace v `init_db()`, `task_queue` |
| `state_issues.py`, `state_issues_*.py` | nálezy (`save_problem`, vyřešení, ignorování, snooze, štítky, komentáře), telemetrie, akce, relace, API klíče |
| `state_agents.py` | registr agentů, watchdog heartbeatu, root audit, nastavení (`kv_settings`), audit uživatelů |
| `state_audit.py`, `state_forensics.py`, `state_overwatch.py` | audit API, forenzní dotazy, hlášení od monitorů management uzlů |
| `issue_lifecycle.py` | pravidla ověření a auto-recheck |
| `channels.py` | jediný třídič do seznamů |
| `finding_text.py` | srozumitelné texty česky/anglicky a názvy detektorů |
| `notifier.py` | jediná cesta notifikací: throttle, seskupení, opakování, souhrny |
| `user_notify.py` | osobní cíle, filtry, denní souhrn |
| `notify_app.py`, `notify_web.py`, `outbound.py` | aplikace v telefonu, osobní webhook, ntfy a Teams; požadavky na vnější adresy a jejich meze |
| `finding_view.py` | nález jako nadpis, údaje a položky |
| `duty.py`, `duty_config.py`, `duty_people.py` | služby dne z tabulky Google |
| `notify_log.py` | historie odeslaných notifikací (vlastní soubor DB) |
| `hw_trend.py` | souhrny `hw_daily` z metrik agenta a nálezy trendu opotřebení/zaplnění |
| `metrics_daily.py` | souhrny `metric_daily` pro metriky senzorů mimo agenty |
| `predictions.py` | okno „Predikce a trendy“ a predikce senzorů z denních souhrnů |
| `chat_service.py`, `chat_*.py` | aplikace Flask/Socket.IO, údržbové smyčky, chat, reporty |
| `ollama_service.py`, `rag.py`, `ai_*.py` | AI backend, pool workerů, znalostní báze, ochrany AI |
| `actions.py`, `safety.py`, `remediation*.py`, `fix_verify.py` | návrhy oprav, klasifikátor příkazů, ověření oprav |
| `auth.py` | přihlášení, LDAP, TOTP, role, scopy API klíčů |
| `syslog_receiver.py`, `snmp_trap.py`, `snmp_poll.py`, `topology.py` | volitelné přijímače a pollery |
| `routes/` | Flask blueprinty: `main` (přihlášení, dashboard), `issues` (rozdělené na `issues_*.py`), `agents` (vč. ingestu), `actions`, `system` (`system_*.py`), `export`, `forensics`, `integrations` (vč. příchozích webhooků), `chat`, `windows_ingest`, `rt` (volitelný ticketovací systém), `overwatch`, `docs` |
| `static/`, `templates/` | front end (JS, CSS, šablony Jinja, i18n) |

HTTP API popisuje stránka [API](api.md).
