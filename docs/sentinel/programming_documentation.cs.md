# Sentinel Commander — Programátorská dokumentace (v2026.09.016)

Určeno pro vývojáře a DevOps inženýry píšící vlastní detekční pluginy, integrující Sentinel s externími nástroji nebo upravující jádro systému.

---

## Architektura pluginů

Sentinel načítá pluginy dynamicky ze složky `plugins/`. Každý plugin musí dědit z `BaseDetector`.

```
Log soubor (disk)
    │ inotify on_modified / on_moved
    ▼
watcher.py ──řádky──▶ plugin_manager.py ──match(regex)──▶ MyDetector.process(lines)
                                                                │
                                              api.report_problem(key, payload)
                                                                │
                                                            state.py (SQLite)
```

### Napsání vlastního detektoru

```python
# plugins/my_detector.py
from datetime import datetime, timezone
from sentinel import api

class Detector(api.BaseDetector):
    def __init__(self, name, config_params=None):
        super().__init__(name, config_params)
        self.threshold = self.config_params.get("threshold", 3)

    def process(self, lines, file_path):
        infra_label = api.get_infrastructure_label(file_path)

        for line in lines:
            if "MY_CRITICAL_EVENT" not in line:
                continue

            key = f"MY_EVENT|{infra_label}|{hash(line)}"

            api.report_problem(key, {
                "status": "active",
                "last_line": line.strip(),
                "channel_type": "infra",
                "severity": "CRITICAL",
                "host": infra_label,
                "cluster": infra_label,
                "log_file": file_path,
                "last_seen": datetime.now(timezone.utc).isoformat(),
                "missing_count": 0
            })

            # Volitelně: zařadit AI analýzu
            api.enqueue_ai_task(f"Analyzuj: {line.strip()}", channel="infra")
```

Registrace v `config.yaml`:

```yaml
detectors:
  my_detector:
    enabled: true
    file_mask: "myapp.log"
    threshold: 5
    notify: true        # per-detektor notifikační toggle
```

---

## Core API (`api.py`)

| Metoda | Popis |
|---|---|
| `report_problem(key, data)` | Vytvoří nebo aktualizuje incident. Stejný klíč = update `last_seen` + `missing_count`. |
| `resolve_problem(key)` | Uzavře incident (auto-heal). Spustí WebSocket event `resolve`. |
| `get_problem(key)` | Vrátí aktuální DB řádek pro klíč, nebo `None`. |
| `enqueue_ai_task(prompt, channel)` | Vloží task do fronty AI workerů. Neblokující. |
| `save_telemetry_snapshot(metric, value, host)` | Zapíše time-series bod (bufferovaný/dávkový zápis). |
| `get_infrastructure_label(file_path)` | Extrahuje `SERVER: <hostname>` kontext z prefixu log řádky. |
| `add_root_audit(server, ip)` | Idempotentní audit root relace s reverzním DNS. |
| `close_root_audit(server, ip)` | Označí odpovídající aktivní záznamy jako odpojené. Detektory, které ji nevolají, pokryje věkový sweep (`root_audit_stale_minutes`). |
| `get_cluster_from_host(hostname)` | Odvodí název clusteru z hostname dle `host_cluster_rules` v configu (v2026.08.006). Sdílená funkce pro všechny pluginy. |
| `notify_teams(message, channel)` | Pošle Teams webhook zprávu přímo (mimo frontu). |

### Notifier (`notifier.py`)

Odchozí notifikace byly extrahovány z `ChatService` do samostatného modulu:

```python
from sentinel import notifier
notifier.notify("alert_key", "security", "host01", "Disk full", severity="critical")
notifier.notify("daily_report", "report", "sentinel", text, kind="report:daily")
```

- Jediná cesta `notifier.notify()`: Teams a MQTT za instanci, pak osobní cíle z `user_notify.prijemci()` (webhook Home Assistantu, e-mail). Home Assistant se volá na `/api/webhook/<id>` bez tokenu — long-lived token nejde omezit a dal by serveru Sentinelu plnou vládu nad uživatelovým HA
- Každý kanál běží přes `_with_retry()` — selhání jdou do retry fronty (deque maxlen 200), kterou vlákno `NotifierRetry` zkouší znovu s backoffem 30 s/120 s/300 s (max 3 pokusy)
- Throttle per severity: `critical/security/root` 15 min · `high` 1 h · `medium/low/agent/infra` 4 h
- Filtry per uživatel (`user_notify.py`): kategorie, stav detektoru (zapnuto / jen critical / denní souhrn / vypnuto), minimální závažnost, tiché hodiny, hosty; nárazy se pro každý cíl seskupují v okně 2 minut, denní souhrn v `notify_digest_hour`
- Jméno instance v prefixu všech titulků: `[Instance] CHANNEL alert`

### Issue Lifecycle (`issue_lifecycle.py`)

Mechanismy pro automatické zavírání issues, které už neplatí, integrované do údržbové smyčky v `chat_service.py`:

- **`resolve_aged_event_issues()`** — archivuje event-typy issues (např. `SYS_ERR|host`) starší než `EVENT_ISSUE_MAX_AGE_HOURS` (výchozí 48). Tyto issues agregují události a obnovují `last_seen` při každé nové události, takže TTL-based úklid na ně nikdy nedosáhne.
- **`reconcile_detector_issues()`** — opt-in per detektor přes `api.reconcile_issues`. Zavírá issues, jejichž klíč nebyl nahlášen v posledním kompletním skenu. Zapnuto jen pro detektory, které vidí celý stav v jednom běhu (`ha_detector`, `capacity_detector`).
- **`auto_recheck_pass()`** — periodicky přehodnocuje aktivní issues pomocí recheck pravidel specifických pro detektor. Zavírá jen issues s verdiktem `RESOLVED`; nejisté případy nechává na manuální posouzení.
- **Vylepšení `system_detector`** — regexy s hranicemi slov a konfigurovatelným ignore-listem nahrazují starý substring match, čímž se redukují falešné pozitivy z benigního šumu v logách.

Údržba na pozadí (FIM, heartbeat URL, self-metriky, session GC, prořezání geo-IP cache, noční prune/VACUUM) běží přímo v `chat_service.py` daily_cleanup_loop.

---

## Hot-reload pluginů

Pluginy lze reloadovat bez restartu daemona:

**Z Web UI:** Settings → tlačítko Plugin hot-reload
**Přes API:** `POST /api/plugins/reload` (vyžaduje `superadmin` API klíč nebo session)
**Signálem:** `kill -HUP <pid>` — reloaduje config + watcher patterns + pluginy

Plugin Manager používá `importlib.util` k načtení každého modulu do izolovaného `sys.modules` namespace, kompiluje regex patterny a instancuje nové detektory.

---

## Pattern Editor (patterny z UI)

Vlastní patterny definované v UI se ukládají do tabulky `custom_patterns` a Plugin Manager je načítá vedle Python pluginů:

```sql
CREATE TABLE custom_patterns (
    id INTEGER PRIMARY KEY,
    name TEXT,
    regex TEXT,
    file_mask TEXT,
    channel TEXT,
    severity TEXT,
    enabled INTEGER DEFAULT 1
);
```

Tyto patterny fungují jako lehké inline detektory — bez Python kódu. Dostupné přes `GET /api/patterns` a `POST /api/patterns`. Editor obsahuje live regex tester a **AI návrhy patternů** (`/api/patterns/suggest`) generované z historických issues.

---

## REST API (externí integrace)

Všechny endpointy vyžadují autentizaci. Metody přijímající JSON potřebují `Content-Type: application/json`. CSRF token (`X-CSRF-Token`) je vyžadován pro browser-session POST/PUT/DELETE; Bearer-token API volání jsou vyjmuta.

### Možnosti autentizace

1. **Session cookie** — získaná přes `POST /api/login` (+ volitelný TOTP krok)
2. **Bearer token** — `Authorization: Bearer <api_key>` s jemnými scopes: `read:issues`, `write:actions`, `admin:users`
3. **Basic Auth** — `Authorization: Basic base64(user:pass)` (pouze agent ingest)

### Klíčové endpointy

| Metoda | Cesta | Auth scope | Popis |
|---|---|---|---|
| POST | `/api/login` | — | `{username, password}` → session cookie (TOTP krok pokud aktivní) |
| GET/POST | `/api/2fa/status\|setup\|enable\|disable` | session | Lifecycle TOTP enrollmentu |
| GET | `/api/v1/issues` | read:issues | Aktivní incidenty jako JSON (vč. `plugin_name`) |
| POST | `/api/v1/agent/ingest` | write | Push telemetrie agenta (+ `metrics` → kontrola thresholdů) |
| POST | `/api/v1/ingest/bulk` | write | Pole alertů v jednom requestu |
| GET | `/api/issues/<key>/markdown` | read:issues | Issue vyrenderované jako Markdown |
| POST | `/api/issues/<key>/postmortem` | read:issues | AI generovaný Markdown postmortem |
| GET | `/api/v1/actions` | read:issues | Seznam pending akcí |
| POST | `/api/v1/actions/<id>/approve` | write:actions | Schválit a SSH-vykonat |
| POST | `/api/v1/actions/<id>/reject` | write:actions | Zamítnout návrh |
| GET | `/api/v1/actions/<id>/output` | read:issues | Stream výstupu (SSE) |
| POST | `/api/ssh/batch` | admin | Paralelní SSH na až 50 hostů |
| POST | `/api/agents/<hostname>/packages` | admin | Inventář balíčků přes SSH |
| GET | `/api/agents/<hostname>/cve_scan` | admin | Čekající security aktualizace |
| GET | `/api/agents/<hostname>/hw_metrics` | admin | net/GPU/SMART/UPS přes SSH |
| GET | `/api/agents/<hostname>/health_score` | read:issues | Kompozitní 0–100 + známka A–D |
| GET/POST/DELETE | `/api/agents/<hostname>/ssh_keys` | admin | Správa known_hosts |
| POST | `/api/agents/rotate_all_tokens` | superadmin | Hromadná rotace tokenů agentů |
| GET | `/api/analytics/resolution_time` | read:issues | SLA statistiky |
| GET | `/api/analytics/flapping` | read:issues | Nejčastěji se opakující issues |
| GET | `/api/analytics/alert_fatigue` | read:issues | False positive statistiky per plugin |
| GET | `/api/analytics/forecast` | read:issues | 7denní předpověď lineární regresí |
| POST | `/api/analyze/auto_clusters` | read:issues | Algoritmické clusterování + AI root cause |
| POST | `/api/reports/capacity_plan` | read:issues | AI kapacitní plánování |
| GET | `/api/predictions/capacity` | read:issues | TTC pro disk/RAM |
| POST | `/api/ansible/run` | admin | Validovaný běh playbooku se streamovaným výstupem |
| GET | `/api/topology/data` | read:issues | Topologie agentů — nodes + edges |
| POST | `/api/plugins/reload` | admin | Hot-reload všech pluginů |
| GET/POST | `/api/patterns` | read/admin | CRUD vlastních patternů |
| POST | `/api/patterns/suggest` | admin | AI návrhy regex patternů |
| POST | `/api/apikeys` | superadmin | Vytvořit API klíč (`{name, scope}`) |
| DELETE | `/api/apikeys/<id>` | superadmin | Revokovat API klíč |
| POST | `/api/config/hash_password` | superadmin | Vygenerovat bcrypt hash |
| GET | `/api/config/history/diff?from=X&to=Y` | superadmin | Diff dvou config snapshotů |
| GET | `/api/admin/backup/download` | superadmin | tar.gz záloha |
| POST | `/api/admin/backup/s3` | superadmin | Upload zálohy na S3/MinIO |
| GET/POST | `/api/admin/log_level` | superadmin | Runtime log level |
| GET | `/api/admin/audit_trail` | superadmin | Config + SSH + action audit |
| GET | `/api/admin/security_check` | superadmin | Bezpečnostní známka A/B/C/D |
| GET | `/api/admin/db_stats` | superadmin | Velikost DB + počty záznamů |
| GET | `/api/timezone/info` · `/api/timezone/convert` | read | Pomocníci pro časovou zónu |
| GET | `/metrics` | scrape_token | Prometheus metrics endpoint |
| GET | `/healthz` | — | K8s/UptimeKuma probe (503 při chybě DB) |
| GET | `/api/docs` | — | Swagger UI |
| GET | `/api/openapi.json` | — | OpenAPI 3.0 spec |
| GET | `/api/kb/reindex` | admin | Spustit RAG reindex |

---

## Příchozí webhooky (Grafana / Alertmanager / Zabbix)

Sentinel přijímá příchozí webhooky z externích monitorovacích nástrojů na třech dedikovaných endpointech:

| Endpoint | Formát |
|---|---|
| `POST /api/inbound/grafana` | Grafana legacy **i** unified alerting payloady |
| `POST /api/inbound/alertmanager` | Formát Prometheus Alertmanager webhooku |
| `POST /api/inbound/zabbix` | Zabbix Media Type flat JSON |

```http
POST /api/inbound/grafana
Authorization: Bearer <api_key>
Content-Type: application/json

{ "alerts": [ { "labels": {"alertname": "DiskFull", "instance": "hpc-node-01"},
                "annotations": {"summary": "disk >90%"}, "status": "firing" } ] }
```

Payload je normalizován a vložen do standardní issue pipeline (stejně jako volání `report_problem()` z detektoru). Auth webhooku podporuje Bearer token i HMAC `X-Hub-Signature-256` s `X-Webhook-Timestamp` replay ochranou.

**Odchozí:** odchozí lifecycle webhooky ani anotace Grafany už nejsou; kritické issues lze synchronizovat do **Gitea** (`GITEA_URL/TOKEN/REPO`).

---

## Funkce přidané ve v2026.09.x

| Funkce | Modul | Účel |
|---|---|---|
| `state_base._ensure_keeper()` | `state_base.py` | Otevře a drží jedno trvalé DB spojení. Bez něj je každé per-request `close()` to poslední a spustí WAL checkpoint, který kvůli nedrženému GIL zmrazí celý proces. Musí provést skutečný dotaz — samotný `connect()` soubor neotevře. |
| `watcher.fim_check()` | `watcher.py` | SHA-256 sledovaných souborů proti baseline v `kv_settings['fim_state']`. Vrací seznam změněných cest, zakládá issue `FIM_CHANGE\|<cesta>`. První běh baseline jen založí; nečitelný soubor ji nepřepíše. |
| `state_agents.parse_root_sessions(msg)` | `state_agents.py` | Rozparsuje hlášení root monitoru na `{tty, ip, since}`. |
| `state_agents.reconcile_root_sessions(conn, host, sessions, now)` | `state_agents.py` | Sesouhlasí hlášené relace se stavem v DB podle `(server, tty, čas přihlášení)`. Vrací `(nové, potvrzené, uzavřené)`. |
| `ChatService.build_alerts_context(limit=15)` | `chat_service.py` | Přehled aktivních issues pro AI kontext. Sdílená pro streamovanou i neproudovou větev chatu — dřív ji posílala jen jedna, takže UI odpovídalo z knowledge base. |
| `ChatService._loads_repaired(candidate)` | `chat_service.py` | Poslední pokus o JSON, kde model použil neplatnou escape sekvenci (shellový regex `'a\|b'`). Zdvojí osamocená lomítka. |
| `config.apply_extra_body(payload)` | `config.py` | Přimíchá `ollama_extra_body` do těla OpenAI `/v1` požadavku. Volat jen na /v1 větvích. |
| `ChatService.build_logs_context(max_files, lines_per_file, max_chars)` | `chat_service.py` | Konec log souborů, ke kterým se vážou aktivní issues, seřazené podle počtu issues. Cesta pochází z databáze, takže prochází `_safe_log_path()` — upravený záznam nesmí nechat model přečíst libovolný soubor. |
| `ChatService.build_alerts_context(limit)` | `chat_service.py` | Přehled aktivních issues; sdílené pro obě větve chatu. |
| `plugin_manager._report_load_result()` | `plugin_manager.py` | Porovná zapnuté detektory z configu proti načteným; rozdíl zapíše jako `SENTINEL\|detectors_missing`. |
| `state_agents.user_audit_login(username, ip, auth_source)` | `state_agents.py` | Zaznamená přihlášení. Volá se z `_complete_login()`, jediného místa, kudy projde každý login. |
| `state_agents.user_audit_add_online(username, seconds)` | `state_agents.py` | Přičte délku skončené relace; nesmyslné hodnoty zahodí. |
| `state_agents.get_user_audit()` | `state_agents.py` | Audit spojený s aktuální rolí a počtem živých relací. Řádky skládá z `cursor.description`, ne přes `row_factory` — `sqlite3` je tu stdlib, kdežto `__main__` podstrčí do `sys.modules` pysqlite3. |

> **Streamovací generátor nesmí sahat na `g`** — běží až po návratu view. Potřebné hodnoty zachyťte předem do lokální proměnné; hlídá to `TestSseGeneratorsAvoidRequestContext`.
>
> **Nikdy druhá osa y na jednom grafu.** Dvě měřítka umí vyrobit libovolnou korelaci. Dvě veličiny porovnávejte jako dva grafy se společnou osou x; hlídá to `TestMetricChartNoDualAxis`.


> **Pozor na `g` ve streamovacích generátorech.** SSE generátor se vyhodnocuje až po návratu view, kdy Flask request kontext neexistuje — `g.username` uvnitř vyhodí `RuntimeError`, generátor umře a spojení se utne uprostřed streamu. Hodnotu zachyťte do lokální proměnné **před** definicí generátoru. Test `TestSseGeneratorsAvoidRequestContext` to hlídá.

## Schéma databáze — klíčové tabulky

### `problems`

```sql
CREATE TABLE problems (
    key          TEXT PRIMARY KEY,
    status       TEXT,           -- active | acknowledged | validating | resolved
    severity     TEXT,           -- critical | high | medium | low
    channel_type TEXT,
    host         TEXT,
    last_line    TEXT,
    last_seen    TEXT,
    missing_count INTEGER DEFAULT 0,
    acknowledged_by TEXT,
    acknowledged_at TEXT,
    depends_on   TEXT            -- JSON seznam závislých issue klíčů
);
```

### `actions` (Autofix)

```sql
CREATE TABLE actions (
    id           INTEGER PRIMARY KEY,
    command      TEXT,
    status       TEXT,   -- pending | running | completed | failed | rejected
    risk_score   INTEGER,
    risk_reasons TEXT,   -- JSON
    mode         TEXT,   -- dry_run | real
    dry_run_output TEXT,
    actor        TEXT,
    created_at   TEXT,
    executed_at  TEXT,
    stdout       TEXT,
    stderr       TEXT
);
```

### `issue_history` (archiv)

`_archive_problem()` kopíruje `first_seen` z `problems`, což umožňuje analytiku doby řešení (`/api/analytics/resolution_time`). Scheduler maže po 90 dnech.

---

## RAG znalostní báze (rag.py + build_kb.py)

### Přidávání dokumentů

```bash
# Rebuild z /opt/Sentinel/knowledge_base/ — interaktivní menu, podpora PDF/DOCX/MD
python3 build_kb.py

# Podporované formáty: .md .txt .pdf .docx .csv
# Nebo upload přímo přes Web UI (Settings → Knowledge Base)
```

### Tok dotazu

1. Dotaz uživatele → `RAGEngine.search(query, top_k=3)`
2. Vektorizace dotazu přes `nomic-embed-text`
3. HNSW nearest-neighbour vyhledávání v ChromaDB
4. Top-K chunky vloženy do system promptu
5. Pokud ChromaDB není dostupná → BM25 TF×IDF fallback přes tokenizované textové bloky

---

## AI worker pool (ollama_service.py)

```
task_queue (DB)
      │
  ┌───┴───────┐
  │ Worker-0  │ ← vyzvedne task, zamkne worker_id
  │ Worker-1  │
  │ Worker-N  │ ← konfigurovatelné přes WORKER_THREADS
  └───────────┘
      │
  Ollama API
  POST /v1/chat/completions   (timeout 90 s)
      │
  Failover: 400 error → legacy /api/chat formát
      │
  Odpověď → připojena k issue v DB
          → emit WebSocket event
```

Workery rotují donekonečna dokud `state.shutdown_event.is_set()`. Tasky se při chybě nikdy automaticky nezařazují znovu (prevence nekonečných retry smyček na špatném vstupu).

> **Pravidlo souběžnosti:** nikdy neberte `llm_semaphore` okolo volání `execute_ollama()` — funkce ho bere interně; re-entrantní acquire trvale zadeadlockuje celou AI pipeline.

---

## Vývojový workflow

```bash
make lint        # ruff + ESLint
make test        # pytest — 181 testů
make ci          # lint + test (stejné jako CI)
make build       # minifikace JS (.min.js nejsou v gitu)
```

- CI běží v Gitea Actions (`.gitea/workflows/ci.yml`): pytest + `node --check` + build
- `pre-push` git hook spouští JS check + pytest lokálně
- Viz `CONTRIBUTING.md` — diagram architektury, vývojový workflow a bezpečnostní pravidla (např. každý nový endpoint potřebuje auth + validaci vstupů + route test)
