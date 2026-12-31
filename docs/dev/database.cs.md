# Databáze

Sentinel drží celý svůj stav — nálezy, historii, agenty, uživatele, metriky — v **SQLite**. Žádný databázový server se neinstaluje. Tato stránka popisuje soubory, proč se databáze otevírá právě takhle, hlavní tabulky, jak dlouho se data drží a jak bezpečně zálohovat, prohlížet a rozšiřovat schéma.

Schéma je definované na jednom místě: `init_db()` v `sentinel/state_base.py` (plus `notify_log.py` pro vlastní soubor). V případě pochybností platí příkazy `CREATE TABLE` v tomto kódu.

## Soubory

| Soubor | Obsah |
|---|---|
| `/var/lib/sentinel-commander/sentinel_state.db` | hlavní databáze (všechny tabulky níže) |
| `sentinel_state.db-wal`, `sentinel_state.db-shm` | žurnál WAL a index sdílené paměti; existují, dokud služba běží — **za běhu je nikdy nemažte** |
| `/var/lib/sentinel-commander/sentinel_state_notify_log.db` | historie odeslaných notifikací (`notify_log`) |
| `<data_dir>/chroma_db/` | znalostní báze AI (vektorové úložiště ChromaDB), ne SQLite k dotazování |
| `/var/lib/sentinel-commander/secret_key`, `client_api_key` | nejsou to databáze, ale stav: klíč pro podpis relací a klientský API klíč |

Adresář lze změnit proměnnou prostředí **`SENTINEL_DB_DIR`** (používají ji testy a CI). Když adresář nejde vytvořit, Sentinel použije `log_dir`.

!!! warning "Databáze patří mimo log_dir"
    `log_dir` sleduje inotify. Databáze uvnitř by budila watcher při každém zápisu (`-wal`/`-shm`) a soupeřila se zápisy logů o diskové I/O, což umí zastavit celý proces. Výchozí `/var/lib/sentinel-commander` leží mimo.

Jméno souboru s historií notifikací se odvozuje od hlavního souboru (`<jméno>_notify_log.db`), takže leží vždy vedle něj.

## WAL a spojení keeper

```mermaid
flowchart LR
    T1["webový požadavek"] --> C1["krátké spojení"]
    T2["ingest agenta"] --> C2["krátké spojení"]
    T3["údržba"] --> C3["krátké spojení"]
    K["keeper<br/>(otevřený po<br/>celý běh)"]
    C1 --> DB[("sentinel_state.db<br/>+ -wal, -shm")]
    C2 --> DB
    C3 --> DB
    K --> DB
```

**Režim WAL** (`PRAGMA journal_mode=WAL`) dovoluje čtenářům pracovat, zatímco jeden zapisovatel zapisuje. Každé spojení ze `state_base._get_conn()` se otevírá s:

| Nastavení | Hodnota | Proč |
|---|---|---|
| `journal_mode` | `WAL` | souběžné čtení během zápisu |
| `wal_autocheckpoint` | 100 stránek | soubor `-wal` zůstává malý |
| `busy_timeout` | 30 000 ms | čekat na zámek místo chyby `SQLITE_BUSY` |
| `isolation_level=None`, `check_same_thread=False` | — | režim autocommit; spojení smí používat i pracovní vlákna |

Uvnitř procesu zápisy navíc serializuje **`state.db_lock`** (re-entrantní zámek). Kód, který zapisuje, by ho měl držet:

```python
from sentinel import state

with state.db_lock:
    conn = state._get_conn()
    try:
        conn.execute("UPDATE agents SET notes=? WHERE hostname=?", (text, host))
        conn.commit()
    finally:
        conn.close()
```

**Proč existuje keeper.** Většina kódu si pro každou operaci otevře krátké spojení a zavře ho. Když se zavírá *poslední* spojení k databázi ve WAL, SQLite provede checkpoint — a `sqlite3.Connection.close()` neuvolňuje GIL Pythonu. Na velké databázi to zmrazilo celý proces: webový server přestal přijímat spojení a přestal chodit ping pro systemd watchdog. `_ensure_keeper()` proto **při importu otevře jedno spojení a nikdy ho nezavře**, takže žádné běžné `close()` není poslední. Checkpointy dál probíhají uvnitř `execute()` (přes `wal_autocheckpoint`), kde se GIL uvolňuje.

Důležité jsou dvě podrobnosti:

- Samotné `sqlite3.connect()` soubor neotevře; keeper proto spustí skutečný dotaz (`SELECT 1 FROM sqlite_master`), jinak by nedržel nic.
- Když se keeper nepodaří založit, zapíše se to do logu a Sentinel pokračuje bez něj; import kvůli tomu nespadne.

!!! tip "Rychlá kontrola"
    Za běhu služby leží vedle databáze `sentinel_state.db-wal` a `-shm`. To znamená, že keeper drží databázi otevřenou.

Unit systemd z balíčku před startem na databázi nesahá: po pádu si SQLite log `-wal` obnoví samo (od 2026.12.175).

## Hlavní tabulky

!!! note "problems = nálezy"
    UI mluví o *nálezu* (issue); tabulka se jmenuje **`problems`**. Jsou v ní jen **otevřené** nálezy. Vyřešený nález se zkopíruje do `issue_history` a z `problems` se smaže.

### Nálezy

| Tabulka | K čemu | Klíčové sloupce |
|---|---|---|
| `problems` | otevřené nálezy | `key` (PK, např. `AGENT|web01|agent_disk_monitor`), `status` (`active` / `acknowledged` / `validating`), `channel_type`, `severity`, `host`, `plugin_name`, `last_line`, `first_seen`, `last_seen`, `occurrence_count`, `snoozed_until`, `cleared_at`, `acknowledged_by/at`, `assigned_to`, `merged_into`, `details` (JSON posledního hlášení) |
| `issue_history` | vyřešené nálezy (archiv) | `key`, `channel_type`, `host`, `plugin_name`, `last_line`, `first_seen`, `last_seen`, `resolved_at`, `resolve_reason`, `resolved_by` |
| `ignored_issues` | klíče, které se nikdy neukládají | `key` (PK), `reason`, `created_by`, `created_at`, `hits`, `last_hit`, `last_line` |
| `issue_tags`, `issue_comments` | štítky (vč. `recurring`) a komentáře k nálezu | `problem_key`, `tag` / `text`, `created_by` / `author` |
| `suppress_rules` | skrytí nálezů podle vzoru stroje a pluginu (uplatní se při výpisu) | `host_pattern`, `plugin_pattern`, `expires_at` |
| `false_positive_patterns` | zahození odpovídajících hlášení před uložením | `plugin_name`, `host_pattern`, `msg_pattern`, `hit_count` |
| `snooze_rules` | okna údržby | `channels`, `start_hour`, `end_hour`, `days`, `hosts`, `enabled` |
| `custom_patterns` | vzory z Pattern Editoru | `name`, `plugin`, `pattern`, `channel`, `enabled` |
| `issue_user_order` | ruční pořadí karet pro každého uživatele | `username`, `channel`, `issue_key`, `position` |

### Agenti a metriky

| Tabulka | K čemu | Klíčové sloupce |
|---|---|---|
| `agents` | registrovaní agenti | `hostname` (unikátní), `token`, `token_issued`, `status` (`ONLINE`/`OFFLINE`), `last_seen`, `ip_addresses`, `agent_version`, `os_name`, `os_id`, `agent_group`, `labels`, `maintenance_until`, `heartbeat_timeout`, `category`, `stopped_at`, `stop_reason` (poslední ohlášené zastavení agenta), `newest_signed` (čas nejnovějšího přijatého podpisu), `via_proxy` (proxy posledního hlášení), `offline_waits` (mlčí, zatím neohlášeno) |
| `agent_relay_nonces` | uložené požadavky, které proxy už doručila | PK (`host`, `nonce`), `until` |
| `agent_late_criticals` | kritické nálezy, které přišly přes proxy později; drží se 8 dní | PK (`host`, `key`, `target`, `message`), `plugin`, `proxy`, `signed_at`, `came_at`, `done_at` (prázdné = čeká), `told` |
| `telemetry` | surové časové řady | `timestamp`, `category` (stroj nebo zdroj), `metric`, `value` |
| `hw_daily` | denní souhrn hardwarových metrik agentů (zaplnění disku, SMART, ECC, teplota) | PK (`host`, `metric`, `day`), `vmin`, `vmax`, `vsum`, `n`, `vlast` |
| `metric_daily` | denní souhrn ostatních metrik senzorů | PK (`category`, `metric`, `day`), stejné sloupce hodnot |
| `agent_thresholds` | prahy pro agenta, kontrolované při ingestu | `hostname`, `metric_pattern`, `above`, `below`, `channel` |
| `agent_config_queue` | pozůstatek: vzdálené posílání configu bylo ve v2026.12.079 odstraněno, tabulka se stále zakládá, ale už se do ní nezapisuje | `hostname`, `config_json`, `delivered_at` |
| `root_audit` | root relace na strojích | `server`, `ip`, `tty`, `connected_at`, `last_seen`, `disconnected_at`, `is_active`, `origin` (`agent` / `detector` / `journal`: přihlášení přes SSH, řádek na den), `logins` |
| `root_login_known`, `root_login_hosts` | dvojice adresy a klíče naučené v prvních dnech stroje; kdy který stroj začal | PK (`ip`, `who`), `host`, `since`, `rejected` |
| `ai_sessions` | AI nástroje běžící na strojích, hlášené agenty | unikátní (`host`, `pid`, `started_at`), `username`, `tool`, `category`, `model`, `cmdline`, `first_seen`, `last_seen`, `ended_at`, `is_active` |
| `overwatch_nodes` | stavy uzlů hlášené monitory management uzlů | unikátní (`cluster`, `node`), `state`, `healthy`, `last_seen` |
| `health_snapshots` | celkové skóre zdraví v čase | `timestamp`, `score`, `issues_count`, `agents_online` |

`hw_daily` a `metric_daily` existují proto, že surová telemetrie se drží jen dny, kdežto trendy opotřebení a zaplnění potřebují týdny. Aktualizují se spolu s telemetrií, jednou za pět minut (`min`, `max`, součet a počet za den), průměr je tedy `vsum / n`.

### Uživatelé, přístup a audit

| Tabulka | K čemu | Klíčové sloupce |
|---|---|---|
| `user_roles` | role přidělené v Sentinelu | `username` (unikátní), `role` |
| `user_audit` | každý uživatel, který se kdy přihlásil (lokálně i přes LDAP) | `username` (PK), `auth_source`, `first_seen`, `last_login`, `last_ip`, `login_count`, `online_seconds` |
| `active_sessions` | živé webové relace | `session_uuid`, `username`, `role`, `ip`, `created_at`, `last_seen` |
| `user_totp` | tajemství TOTP | `username`, `totp_secret`, `enabled` |
| `api_keys` | API klíče (ukládá se jen hash) | `name`, `key_hash` (unikátní), `scope`, `expires_at`, `last_used` |
| `api_audit` | záznam požadavků na API (když je zapnutý `api_audit`); úspěšná hlášení agentů, sondy a Overwatche a dotazy na stav se nezapisují | `ts`, `method`, `path`, `status`, `ip`, `username`, `key_ref` |
| `kv_settings` | drobná nastavení klíč/hodnota (pozice v logách, přepínače UI, základ FIM, …) | `key` (PK), `value` |
| `config_history` | snímky `config.yaml` | `timestamp`, `content`, `content_hash` |
| `sentinel_errors` | záznamy úrovně ERROR ze Sentinelu samotného | `timestamp`, `source`, `message`, `traceback` |

### Notifikace

| Tabulka | K čemu | Klíčové sloupce |
|---|---|---|
| `user_notify` | nastavení notifikací každého uživatele (JSON), zašifrované ID webhooku Home Assistantu a ostatní zašifrované tajné hodnoty cest | `username` (PK), `settings`, `ha_token_enc`, `secrets_enc` |
| `user_phones` | telefony spárované pro upozornění: jen veřejné klíče | `id` (PK), `username`, `name`, `public_key`, `state`, `created` |
| `notify_digest` | položky čekající na denní souhrn uživatele; po odeslání se smažou | `username`, `ts`, `plugin`, `title`, `body` |
| `notify_log` *(vlastní soubor)* | každý skutečný pokus o odeslání | `ts`, `username`, `target`, `kind`, `channel`, `severity`, `title`, `ok`, `error` |
| `notify_outbox` *(vlastní soubor)* | zprávy, které se zatím nepodařilo doručit; nejvýš 500, po 24 hodin | `username`, `target`, `kind`, `channel`, `severity`, `host`, `title`, `body`, `created`, `attempts`, `next_run` |
| `app_events` *(vlastní soubor)* | která zpráva o nálezu šla na které telefony, aby ji konec nálezu mohl nahradit | `event` (PK), `username`, `ref`, `title`, `devices`, `created`, `closed` |
| `webhook_deliveries` | odchozí volání webhooků | `url`, `event`, `status_code`, `ok`, `latency_ms` |

### Akce a AI

| Tabulka | K čemu |
|---|---|
| `actions`, `action_audit` | návrhy oprav (příkaz, riziko, nanečisto, stav) a jejich auditní stopa |
| `allowed_commands` | povolené příkazy (při prvním startu naplněné bezpečnými výchozími) |
| `fix_attempts` | provedené opravy čekající na ověření |
| `auto_remediation_log`, `autonomy_log`, `ssh_execute_log` | záznamy automatických i ručních spuštění |
| `task_queue` | fronta práce pro AI (`priority`, `payload`, `status`, `worker_id`) |
| `ai_audit`, `ai_feedback` | rozhodnutí AI a jejich hodnocení uživateli |
| `runbooks`, `wiki_pages`, `prompt_library`, `comment_templates` | uložené texty pro UI a AI |

## Jak dlouho se data drží

Pročišťování běží samo: noční úloha ve 3:00 v `chat_service.daily_cleanup_loop`, denní úloha watchdogu agentů, hodinové kontroly v hlavní smyčce a úklid při zápisu v některých modulech.

| Data | Drží se | Nastavení |
|---|---|---|
| surová telemetrie | 2 dny; řádky starší 24 h se zprůměrují po metrikách a hodinách | `db_retention_days`, `telemetry_aggregate_after_hours` |
| `hw_daily` | 180 dní | — |
| `metric_daily` | 365 dní | — |
| `issue_history` | 90 dní | `issue_history_retention_days` |
| neotevřené řádky, které zůstaly v `problems` | 30 dní | `problem_retention_days` |
| otevřené nálezy bez nových hlášení | 48 / 24 / 12 / 6 h podle závažnosti (u potvrzených ×2) | `lifecycle.stale_ttl_by_severity`, `lifecycle.stale_ack_multiplier` |
| `root_audit` | ukončené relace 30 dní; relace bez potvrzení se uzavřou po 30 min | `root_audit_stale_minutes` |
| `ai_sessions` | 30 dní a nejvýš 30 ukončených sezení na stroj (běžící zůstávají vždy); nepotvrzená se uzavřou po 30 min | `ai_sessions_retention_days`, `ai_sessions_history_per_host`, `ai_sessions_stale_minutes` |
| `api_audit` | 30 dní | `api_audit.retention_days` |
| `overwatch_nodes` | 14 dní | `overwatch_node_retention_days` |
| `ai_audit`, `action_audit` | 90 dní | — |
| `health_snapshots` | 30 dní | — |
| `sentinel_errors` | 7 dní | — |
| `config_history` | posledních 5 různých verzí | — |
| `notify_log` | 30 dní | — |
| `task_queue` | nejvýš 50 čekajících úloh (první se zahodí ta s nejnižší prioritou) | — |

Velká mazání běží po dávkách 1000 řádků, aby zapisovatelé nečekali dlouho. `VACUUM` běží jednou týdně (neděle 3:00) a po pročištění, které smazalo víc než 10 000 řádků.

## Záloha a obnova

Databázi lze zálohovat **za běhu Sentinelu** přes online zálohovací API SQLite — vznikne konzistentní kopie včetně obsahu WAL:

```bash
sudo sqlite3 /var/lib/sentinel-commander/sentinel_state.db ".backup '/var/backups/sentinel-$(date +%F).db'"
sudo sqlite3 /var/lib/sentinel-commander/sentinel_state_notify_log.db ".backup '/var/backups/sentinel-notify-$(date +%F).db'"
```

!!! danger "Za běhu služby nekopírujte soubor .db přes cp"
    Poslední změny mohou být zatím jen v `-wal`; prostá kopie hlavního souboru může být neúplná nebo nekonzistentní. Použijte `.backup`, nebo službu nejdřív zastavte.

Co dál zálohovat: `/etc/sentinel/`, `/var/lib/sentinel-commander/secret_key` (bez něj přestanou platit stávající relace a všechno, co je jím zašifrované: ID webhooků Home Assistantu, tajné hodnoty osobních webhooků, ntfy a Teams, klíč zdroje aplikace v telefonu; telefony je pak potřeba připojit znovu) a `<data_dir>/chroma_db/` (kopírovat se zastavenou službou).

**Obnova:**

```bash
sudo systemctl stop sentinel-commander
sudo cp /var/backups/sentinel-2026-01-31.db /var/lib/sentinel-commander/sentinel_state.db
sudo rm -f /var/lib/sentinel-commander/sentinel_state.db-wal /var/lib/sentinel-commander/sentinel_state.db-shm
sudo chown sentinel-commander:sentinel-commander /var/lib/sentinel-commander/sentinel_state.db   # uživatel služby
sudo systemctl start sentinel-commander
```

Smazání starých `-wal`/`-shm` je důležité: žurnál předchozí databáze se nesmí uplatnit na obnovený soubor. Při startu `init_db()` starší zálohu automaticky převede na aktuální schéma (viz [Migrace schématu](#migrace-schematu)).

Více o provozu: [Údržba](../admin/maintenance.md).

## Prohlížení přes sqlite3

Čtení živé databáze je bezpečné, pokud zůstanete jen u čtení:

```bash
sudo sqlite3 -readonly /var/lib/sentinel-commander/sentinel_state.db
```

```sql
.headers on
.mode column
.timeout 5000

-- otevřené nálezy podle kanálu
SELECT channel_type, count(*) FROM problems GROUP BY channel_type;

-- deset nejnovějších nálezů
SELECT key, status, severity, last_seen FROM problems ORDER BY last_seen DESC LIMIT 10;

-- agenti, kteří zmlkli
SELECT hostname, status, last_seen FROM agents WHERE status != 'ONLINE';

-- proč se nálezy za poslední den uzavřely
SELECT resolve_reason, count(*) FROM issue_history
 WHERE resolved_at > datetime('now', '-1 day') GROUP BY resolve_reason;

-- všechny tabulky a počet jejich sloupců
SELECT name, (SELECT count(*) FROM pragma_table_info(name)) AS columns
  FROM sqlite_master WHERE type = 'table' ORDER BY name;
```

!!! warning "Pravidla pro živou databázi"
    - Změny dělejte raději přes **webové UI nebo API** (vyřešení, ignorování, role). Ty zapisují i historii, audit a mezipaměti v procesu; přímý `UPDATE` / `DELETE` to všechno obejde.
    - Za běhu služby nikdy nemažte `-wal` / `-shm` a nespouštějte ručně `VACUUM`.
    - V interaktivní relaci nenechávejte otevřenou zápisovou transakci — Sentinel čeká na zámek nejvýš 30 s a pak zápis selže.
    - `sqlite3` spouštějte jako root nebo jako uživatel služby. Když databázi otevřete, zatímco je služba **zastavená**, soubor `-wal` vytvořený rootem nemusí být pro uživatele služby zapisovatelný; před startem zkontrolujte vlastníka.

Časy jsou většinou řetězce ISO 8601 v UTC (`2026-01-31T12:00:00+00:00`); některé tabulky používají formát SQLite `datetime('now')` (`2026-01-31 12:00:00`, také UTC). Porovnávejte stejné se stejným.

## Migrace schématu

Žádný migrační framework ani tabulka s verzí schématu neexistuje. `init_db()` běží při každém startu a je napsaná **idempotentně** — další spuštění nad aktuální databází nic nezmění:

1. Nové tabulky: `CREATE TABLE IF NOT EXISTS …`, nové indexy: `CREATE INDEX IF NOT EXISTS …`.
2. Nové sloupce: načíst existující sloupce přes `PRAGMA table_info(<tabulka>)` a `ALTER TABLE … ADD COLUMN` jen když sloupec chybí (nebo `ALTER` zkusit a `sqlite3.OperationalError` „duplicate column“ ignorovat).
3. Hned po přidání sloupce doplnit data, např. zkopírovat hodnotu z JSON `details` přes `json_extract`.
4. Jednorázové opravy dat se píšou tak, aby druhé spuštění nenašlo co měnit (`WHERE`, které po prvním běhu už nic nevybere), a jsou obalené `try/except sqlite3.OperationalError`.

Příklad přidání sloupce:

```python
c.execute("PRAGMA table_info(agents)")
cols = {r[1] for r in c.fetchall()}
if 'rack' not in cols:
    c.execute("ALTER TABLE agents ADD COLUMN rack TEXT DEFAULT NULL")
```

Zásady:

- Jen **přidávat**: nové tabulky, nové sloupce s povoleným `NULL` nebo s výchozí hodnotou. Sloupce nepřejmenovávat ani nemazat — starší verze spuštěná nad stejným souborem (návrat zpět) musí dál fungovat.
- Nový sloupec musí mít výchozí hodnotu ve významu „neznámo“ a kód musí zvládnout `NULL` v řádcích zapsaných před migrací.
- V identitě s `UNIQUE` nepoužívejte `NULL` — dva `NULL` se v SQLite nikdy nerovnají, takže deduplikace selže. Ukládejte prázdný řetězec (jako `ai_sessions.started_at`).
- Ke každému novému dotazu nad velkou tabulkou (`telemetry`, `issue_history`, `api_audit`) přidejte index.
- Napište test, který spustí `init_db()` dvakrát a také nad databází se starým schématem.
- Samostatný soubor (jako `notify_log`) se hodí pro data, kam se hodně připisuje z mnoha vláken, aby nesoupeřila se zápisy nálezů o zámek hlavní databáze.

Související stránky: [Architektura](architecture.md), [Údržba](../admin/maintenance.md).
