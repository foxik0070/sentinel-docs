# Sentinel Ecosystem — Troubleshooting Guide (v2026.11.014)

Common issues and solutions across all Sentinel components.

---

## Sentinel Core (port 5050)

### Service won't start

```bash
journalctl -u sentinel -n 50 --no-pager
```

**Common causes:**

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: sentinel` | Wrong interpreter or venv not activated | Run with `venv/bin/python -m sentinel` |
| `sqlite3.OperationalError: no such table` | DB schema outdated | Delete `sentinel_state.db` and restart (data loss) |
| `pysqlite3 not found` | RHEL/Rocky with old SQLite | `pip install pysqlite3-binary` |
| `Address already in use :5050` | Another process on port | `fuser -k 5050/tcp` |
| `ChromaDB segfault` | SQLite < 3.35 without pysqlite3-binary | See pysqlite3 fix above |

---

### LDAP login fails after config reload

**Symptom:** Login worked before, now returns 401. No error in logs.

**Cause:** `watcher.py` detects config change via `IN_MODIFY` (fires on first byte), reads the file before it's fully written → `ldap_manager` re-initialises with empty config → remains `None`.

**Fix (v2026.06.005 resolved this):** Update to latest version. The fix adds `time.sleep(1.0)` in `ConfigHandler.on_modified()` before reading config. Fallback: direct `ldap3` bind works even if `ldap_manager` is `None`.

**Manual workaround (older versions):**
```bash
sudo systemctl restart sentinel
```

---

### LDAP login fails on OpenLDAP

**Symptom:** Works with lldap, fails with OpenLDAP.

**Cause:** OpenLDAP uses `ldaps://` prefix in the host field and may require a different `user_object_filter`.

**Fix:**
```yaml
ldap:
  host: "ldaps://ldap.example.com"
  base_dn: "dc=example,dc=com"
  user_object_filter: ""   # leave empty for OpenLDAP
```

---

### AI / Autofix produces no response

**Symptom:** Autofix button does nothing, AI chat returns empty.

**Steps:**

1. Check Ollama is running: `curl http://localhost:11434/api/tags`
2. Check queue depth: `GET /api/status` → `queue_depth`
3. Check AI errors: `GET /api/status` → `ai_errors`
4. Check worker logs: `journalctl -u sentinel | grep "AI Worker"`

**Common causes:**

| Cause | Fix |
|---|---|
| Ollama not running | `systemctl start ollama` |
| Model not pulled | `ollama pull llama3.2` |
| External API 400 error | Fixed in v2026.06.004 — update. The `messages` parameter was ignored, causing empty responses. |
| Config `workers: 0` | Set `workers: 1` minimum |

---

### Socket.IO shows "offline" badge behind reverse proxy

**Symptom:** Dashboard shows red "offline" badge despite server running. Seen after adding Nginx/Cloudflare.

**Cause (pre-v2026.06.004):** Transport was `['websocket']` only — fails when proxy doesn't support WebSocket upgrade.

**Fix (v2026.06.004):** Updated to `['polling', 'websocket']` with `upgrade: true`. Update to latest version.

**Manual Nginx fix (older versions):**
```nginx
proxy_http_version 1.1;
proxy_set_header Upgrade $http_upgrade;
proxy_set_header Connection "upgrade";
proxy_read_timeout 86400;
```

---

### Log groups disappear after config reload

**Symptom:** After editing and saving `config.yaml`, custom log groups vanish from the UI.

**Cause (pre-v2026.06.005):** `IN_MODIFY` fires on first written byte. `load_config()` reads an incomplete file → `LOG_GROUPS = {}`.

**Fix:** Update to v2026.06.005. Added `time.sleep(1.0)` delay in config reload handler.

---

### Chat input saved as password by browser

**Symptom:** Browser password manager offers to save the AI chat input as a password.

**Fix (v2026.06.005):** Input type changed to `search` with `autocomplete="new-password"` on all password fields. Update to latest.

---

### AI query hangs forever — only `kill -9` helps

**Symptom:** One AI request (correlate / trend report / active issues) never returns; all subsequent AI calls hang; eventually systemd kills the service on stop timeout.

**Cause (pre-v2026.06.006):** routes acquired `llm_semaphore` *and then* called `execute_ollama()`, which acquires the same `Semaphore(1)` internally — a re-entrant acquire deadlocked the whole AI pipeline.

**Fix (v2026.06.006):** all outer acquires removed; serialisation is owned exclusively by `execute_ollama()`. Ollama HTTP timeout also reduced 600 s → 90 s so a single stuck call cannot hold a worker for 10 minutes.

---

### Web UI goes "offline" under agent ingest load

**Symptom:** Dashboard intermittently unreachable while many agents are pushing; recovers by itself.

**Cause (pre-v2026.06.006):** `get_pending_actions()` performed a DB **write** (prune) on the hot read path of every `/api/status_check` poll; it collided with agent ingest under `db_lock`, request threads piled up, and the accept loop starved.

**Fix (v2026.06.006):** prune moved to the background `action_cleanup_loop`. Also recommended: nginx `limit_conn 10` per IP and serving `/static/` directly (see [Deployment](admin/installation.md)).

---

### Watchdog kills the service with SIGABRT

**Symptom:** `systemd: sentinel.service watchdog timeout` followed by SIGABRT, even though the web UI responded.

**Cause (pre-v2026.06.008):** the watchdog's HTTP self-check ran in the main loop and could be blocked by a slow DB operation.

**Fix (v2026.06.008):** persistent socket + HTTP check moved to its own thread + SQLite `busy_timeout`. `faulthandler.enable()` now dumps all thread tracebacks to the journal on abort for diagnosis.

**Second occurrence (pre-v2026.08.006):** socket was set as non-blocking (`setblocking(False)`). Under heavy WebSocket thread load, kernel returned `EAGAIN` → `BlockingIOError` silently swallowed → all sd_notify pings lost → systemd sent SIGABRT after 120 s. Crashes happened every 5–38 minutes.

**Fix (v2026.08.006):** `sock.settimeout(1.0)` — send waits max 1 s, then recovers the socket. Pings are never silently dropped.

**Third occurrence — the actual root cause (pre-v2026.09.001):** the two fixes above were real but treated symptoms. Crashes continued on the instance with a large database, and between them the UI was unreachable.

`sqlite3.Connection.close()` does **not release the GIL**. Sentinel held no long-lived DB connection — it opened and closed one per request — so every `close()` was the *last* connection to the database and SQLite ran a full WAL checkpoint under it. For the duration of that checkpoint **the entire process is frozen**.

Measured on the production database (111 MB) with a thread ticking every 1 ms:

```
INSERT waiting 6.5 s on a lock   ticks=5992 / expected 6536  -> GIL released
close()                          ticks=   1 / expected  233  -> GIL held
```

One freeze explained three different symptoms, which is why it was mistaken for three bugs:

| Symptom | What was happening |
|---|---|
| UI unreachable | the web thread never got the GIL, so it never reached `accept()` — the accept queue grew toward its 128 backlog, then connections were refused |
| SIGABRT | the watchdog thread never got the GIL either, so no ping was sent; systemd killed the process after 300 s |
| SIGKILL | Python signal handlers need the GIL to run, so SIGTERM was ignored for 91 s until `stop-sigterm timed out` |

**Fix (v2026.09.001):** `state_base._ensure_keeper()` opens one connection at startup and holds it for the life of the process. No per-request `close()` is then the last one, so checkpointing stays inside `execute()`, where the GIL *is* released.

```
without keeper   WAL 52.5 MB | close 0.233 s  -> process frozen
with keeper      WAL 52.5 MB | close 0.000 s  -> no freeze
```

The WAL does not grow without bound — `wal_autocheckpoint` still runs; after 120 000 rows it stayed at 8.8 MB.

**How to check whether your instance is affected:** if `sentinel_state.db-wal` and `-shm` do **not** exist while the service is running, no connection is being held and every `close()` is checkpointing.

```bash
ls /var/lib/sentinel/sentinel_state.db*     # -wal and -shm must be present
ss -ltn | grep :5050                        # Recv-Q is the accept backlog; should stay 0
```

---

### "Communication error" appears below a completed answer

**Symptom:** the chat answer renders in full, and a `⚠️ Communication error or timeout` bubble appears **underneath** it. Intermittent. nginx logs:

```
upstream prematurely closed connection while reading upstream,
request: "POST /api/chat/stream"
```

**Cause (pre-v2026.09.010):** an SSE generator is evaluated **after the view returns**, when Flask's request context no longer exists. Immediately after emitting the `done` event the generator called:

```python
service.log_event("rag_chat_stream", "Streaming response sent",
                  user=g.username, duration_ms=duration * 1000)
```

`g.username` raises `RuntimeError: working outside of request context`, the generator dies and the server cuts the connection mid-stream. The browser sees a read error — but it has already rendered the tokens, so the message lands after the answer.

**Fix (v2026.09.010):** the value is captured into `_stream_user` **before** the generator is defined. The same mistake was present in the SSH command output stream in `actions.py`. A test walks both generator bodies and fails if they reference `g`.

**Rule of thumb:** anything a streaming generator needs from `g`, `request` or `session` must be read into a local variable before the generator is defined.

---

### Everything reports OK but detectors are clearly not running

**Symptom:** the dashboard is green, no issues from log-based detectors, yet the monitored infrastructure obviously has problems. Nothing in the journal.

**Cause:** the detector source files were gone from the plugin directory. The catch is *when* it surfaces — a running process keeps imported modules in memory, so the detectors carry on working for as long as the service is up. **Only a restart exposes the deletion.** After it, `plugin_manager` logs one line per detector it cannot find and carries on; nothing reads the logs, so the stale cleanup resolves all their issues within the hour and the instance looks healthy.

On the affected instance the config asked for 12 detectors, 0 were loaded, and it reported OK for two days.

**Fix (v2026.09.013):** `load_plugins()` compares the enabled detectors in `config.yaml` against those actually loaded and raises `SENTINEL|detectors_missing` (channel `infra`, severity `critical`) naming the missing ones. It clears itself once they are back. Disabled detectors are not counted.

**Diagnosis on an older release:**

```bash
grep -c '^- plugin:' /etc/sentinel/config.yaml                 # how many are configured
journalctl -u Sentinel.service | grep -c 'PluginManager: Loaded'  # how many actually loaded
ls /opt/Sentinel/sentinel/plugins/detector_*.py                # are the sources there at all
```

A `__pycache__` holding `.pyc` files with no matching `.py` next to them is the tell: the modules were imported once and the sources were removed afterwards. The `.pyc` timestamps also say **which version** was last running — worth reading before restoring from a copy that may be older.

> **Detectors kept in a separate repository need their own deploy step.** They are not part of the `Sentinel` package, so no deploy of it will place them. Never `rsync --delete` into the plugin directory either — it would remove the plugins that *do* ship with Sentinel.

### An agent keeps going offline and "reconnecting" every few minutes

**Symptom:** a host shows *"connected and ONLINE"* in the log at a regular interval (for example every 7 minutes) and is offline in between.

**Cause:** the agent sends data only after **all** its checks have finished. If one check takes minutes (a slow mount, a large home-directory scan, a package manager waiting on a repository), the server's heartbeat timeout (180 s) expires before the next push.

A known cause (fixed in agent 2026.12.032): on a host with internal DNS only, the AI session check resolved public AI API names on every cycle and waited for each lookup to time out — about 6 minutes per cycle. The result is now cached for an hour (empty results too) and all names resolve in parallel within 5 s.

**Fix (agent 2026.12.030):** the agent measures every round of checks. Metrics `agent_cycle_sec` and `agent_check_sec:<check>` (checks that took 10 s or more) go to Sentinel, and when a round is slower than `intervals.cycle_warn_sec` (default 150 s) the agent reports **Agent cycle time** with the slowest checks by name — so the cause is visible without logging in to the host. Disable or tune that check in the agent config.

### Automatic response does not block anything

**Symptom:** the agent's response reports *jail sshd na tomto stroji neni* (jail not on this host), or nothing appears in fail2ban.

**Cause:** before agent 2026.12.033 the ban went to a single jail, `sshd` by default. Hosts that name their jails differently (for example `ssh-remote` and `ssh-local`) got no ban at all.

**Fix (agent 2026.12.033):** the ban goes to every jail listed in `response.fail2ban_jails`, or — when unset — to every fail2ban jail with "ssh" in its name. A jail whose action propagates further (a network blackhole service, a blackhole route) does so through fail2ban. If an action hangs, `fail2ban-client` times out; agent 2026.12.034 then checks the jail and reports the ban as done with a warning.

**Check that propagation works** with a documentation address and unban it right away:

```bash
fail2ban-client set ssh-remote banip 192.0.2.66
grep 192.0.2.66 /var/log/fail2ban.log      # "Ban", no "ERROR" / "timed out"
fail2ban-client set ssh-remote unbanip 192.0.2.66
```

An action that times out every time usually means the host cannot reach the target service (check with `curl -m 8 https://<service>/`).

### Detectors loaded but reading frozen logs

**Symptom:** everything looks healthy, yet a group of detectors has reported nothing for days.

**Cause:** the process that fills their input logs stopped (a collector was switched off, a token was revoked, a remote host became unreachable). The detectors are loaded, so `SENTINEL|detectors_missing` stays quiet — they simply keep reading the same files.

**Fix (v2026.12.056):** an hourly check raises `SENTINEL|stale_input` for every loaded detector whose input logs have not changed within `input_stale_hours` (default 24). Decide per detector: restore the data source, disable the detector (`enabled: false`), or — for sources that only write on an event — set `stale_hours: 0`.

**Diagnosis:**

```bash
ls -la --time-style=+%F_%R /var/log/sentinel/logs/   # mtime of every input log
```

---

### Phantom "SSH tunnel" client in the connected list

**Symptom:** a user (usually `admin`) from "SSH tunnel" with "ISP unavailable" that never disconnects and that nobody recognises.

**Cause (pre-v2026.09.015):** Sentinel monitoring itself. The internal watchdog calls its own `/api/status_check` every 30 s authenticating as `WEB_USER`, and `requires_auth` records every authenticated request in the connection tracker. The resulting entry has IP `127.0.0.1`, which the UI renames to "SSH tunnel"; "ISP unavailable" simply follows from a loopback address having no provider to look up. The security-header self-check did the same.

**Fix (v2026.09.015):** both internal calls send `X-Sentinel-Self-Check` and the tracker skips them.

> Adding `127.0.0.1` to `excluded_client_ips` looks simpler and is the wrong fix: **real people reach the UI through an SSH tunnel** and that label exists for them. Excluding loopback would hide them too. A header distinguishes your own call from someone else's; an IP cannot.

---

### Chat answers from the knowledge base instead of from current issues

**Symptom:** asked to analyse active problems, the assistant replies about topics from KB documents (user accounts, storage quotas) rather than the alerts that are actually firing.

**Cause (pre-v2026.09.011):** the streaming chat path — the one the web UI uses — assembled its context from conversation history, knowledge base and the question only. Active issues were not included at all, so the model answered from the only material it had. The older non-streaming path *did* send an alert summary, so the UI had less context than the code path it replaced.

**Fix (v2026.09.016):** `ChatService.build_alerts_context()` is shared by both paths — 15 most recent issues with host, channel and severity, plus the total count. An empty state is stated explicitly, otherwise the model infers problems from the KB.

---

### No modal windows open at all

**Symptom:** Every button that should open a modal silently does nothing; browser console shows `SyntaxError ... redeclaration`.

**Cause (pre-v2026.06.012):** a duplicate `const` declaration in `script-modals.js` made the browser reject the entire minified bundle.

**Fix (v2026.06.012):** renamed + ESLint `no-redeclare=error` in CI prevents regressions. The `.min.js` bundles are not committed; Sentinel generates them from the sources at startup.

---

### POST/PUT/DELETE requests return 403

**Symptom:** Scripted calls using a **session cookie** fail with 403 after upgrading to ≥ v2026.06.012.

**Cause:** CSRF protection — browser-session mutations require the `X-CSRF-Token` header.

**Fix:** use a Bearer API key for scripts (exempt from CSRF), or read the CSRF cookie and send it back as `X-CSRF-Token`.

---

### Locked out by 2FA

**Symptom:** User lost the TOTP device and cannot log in.

**Fix:** any admin can disable 2FA for the user via Settings → 2FA (or `POST /api/2fa/disable`). Last-resort on the server:

```bash
sqlite3 /var/log/sentinel/logs/sentinel_state.db \
  "DELETE FROM user_totp WHERE username='<user>';"
```

---

### Issues grouped under UNKNOWN category

**Symptom:** Some issues land in an `UNKNOWN` group with wrong colors.

**Cause:** detectors stored `"cluster": "UNKNOWN"` in details, and uppercase channel types (`INFO`, `CLUSTERS`) missed the lowercase color map.

**Fix (v2026.06.008 + v2026.06.012):** values normalised; unknown groups map to `OSTATNÍ`/other. Update to latest.

---

### A harmless log line keeps coming back as an issue

`system_detector` reports log lines that match `sys_err_keywords` unless they match one of `sys_err_ignore_patterns` (regular expressions, case-insensitive). Add your own patterns **on top of** the built-in set:

```yaml
lifecycle:
  sys_err_ignore_patterns_extra:
    - 'myapp\[\d+\]: .*retrying'   # an application error you have decided not to track
```

Do not copy the whole default list into `sys_err_ignore_patterns` just to add one entry — that setting **replaces** the built-in set, so you would also take over its maintenance. Patterns are recomputed from the built-in set on every config reload, so a pattern removed from the config stops applying without a restart.

---

## sentinel-agent

### Agent shows as OFFLINE in Sentinel UI

**Symptom:** Agent is running but shows OFFLINE.

**Steps:**

```bash
# Check agent is posting
journalctl -u sentinel-agent -f

# Test connectivity
curl -s -X POST https://sentinel.example.com/api/v1/agent/ingest \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"hostname":"test","channel":"agents","data":{"test":1}}'
```

**Common causes:**

| Cause | Fix |
|---|---|
| Wrong API key | Re-copy token from Sentinel UI |
| Firewall blocking outbound HTTPS | Check `ufw` / `iptables` on agent node |
| `boot_delay_sec` still running | Wait 90 s after node restart |
| Agent version mismatch | update the package (`apt-get install --only-upgrade sentinel-agent` / `dnf upgrade sentinel-agent`); the package restarts the service |

---

### False positives on startup

**Symptom:** Flood of alerts right after node reboot.

**Fix:** Increase `boot_delay_sec` in `agent_config.yaml`:
```yaml
agent:
  boot_delay_sec: 120   # wait 2 min for all services to start
```

---

### Agent issues vanish after Sentinel server restart

**Symptom:** Active agent-reported issues auto-resolve right after the central server restarts, even though the underlying problem persists.

**Cause:** the agent originally pushed only deltas; after a server restart the server "forgot" issues and never received a re-report, so they auto-resolved.

**Fix (2026-06):** the agent now **re-affirms all active issues every cycle**. Update the agent package (`apt-get install --only-upgrade sentinel-agent` / `dnf upgrade sentinel-agent`).

---

### Agent restarts in a loop after a configuration change

Check the journal (`journalctl -u sentinel-agent -n 50`) and then:

1. **Your own unit in `/etc/systemd/system/sentinel-agent.service`** overrides the packaged one in `/usr/lib/systemd/system`. Left over from a manual or git-based install, it typically points to a virtualenv that no longer exists (`203/EXEC`). Remove it, `systemctl daemon-reload`, restart. `systemctl show sentinel-agent -p FragmentPath` must show `/usr/lib/...`.
2. **An empty section** in `agent_config.yaml` (e.g. `agent_core:` after a tool removed its last key) stopped agents older than 2026.12.022. Upgrade the package, or write `agent_core: {}`.

---

## sentinel-alert

### Globe not displaying attacks

**Symptom:** 3D globe is empty, no attack arcs.

**Causes:**

| Cause | Fix |
|---|---|
| `GeoLite2-City.mmdb` missing | Download from MaxMind, place in `data/` |
| All records have `lat=0` | `collector.py` ran before GeoIP was in place. Re-run collector or wait for ISP enrichment. |
| fail2ban SSH key not distributed | `ssh-copy-id -i conf/id_ed25519.pub root@<host>` |

---

### Work mode — USERS panel empty

**Symptom:** Users panel shows no data after running external WHO collector.

**Cause:** `periodic_who_collector` in `tasks.py` was deleting external data every 60 s.

**Fix (2026-05-26):** Update to latest version. The collector now exits immediately in work mode when a WHO file is configured.

---

### Work mode — TOP COUNTRIES empty

**Symptom:** Top Countries panel shows no data in work mode.

**Cause:** `/api/stats/countries` counted only from `attacks` table; work mode data lives in `ban_history`.

**Fix (2026-05-26):** Update to latest. Added `_computeCountriesFromHistory()` fallback.

---

### Hosts log failed root logins from the alert server

The fail2ban collector connects as root over SSH to every host it polls. Without an explicit `[collector] monitor_hosts` it takes **all** hosts from `hosts_file` (`/etc/hosts`), including hosts where its key is not authorised — every 5 minutes each of them logs a failed root login. Either list only the hosts you want in `monitor_hosts`, or switch the collection off with `[collector] enabled = false` (where the Sentinel agent runs on the hosts, it already reports fail2ban itself).

---

## sentinel-overhealth

### Logs not updating

```bash
ls -la /var/log/sentinel/logs/
# Check timestamps — should be updated every 5 min

# Run manually to see errors
sudo ./sentinel_orchestrator.py --workers 5

# Check cron
crontab -l | grep sentinel
```

**Common causes:**

| Cause | Fix |
|---|---|
| SSH key not distributed | `ssh-copy-id -i conf/id_ed25519.pub root@<node>` |
| Node in blacklist pattern | Check `BLACKLIST_PATTERNS` in script |
| Node offline | Check `availability.log` for HOST_DOWN |
| `/var/log/sentinel/logs/` missing | `mkdir -p /var/log/sentinel/logs/` |

---

### "database is locked" errors

**Symptom:** Overhealth logs show `sqlite3.OperationalError: database is locked`.

**Cause:** Multiple concurrent writes from many workers without WAL mode or adequate timeouts.

**Fix:** Sentinel's `state.py` uses WAL mode with batched writes. If running a custom script directly against the DB, add `PRAGMA journal_mode=WAL` and use `timeout=30`.

---

## sentinel-hw (Raspberry Pi)

### Display not working (ST7789)

```bash
# Check SPI enabled
ls /dev/spidev*   # should show /dev/spidev0.0

# Enable SPI
sudo raspi-config nonint do_spi 0
sudo reboot
```

Ensure CS pin version of the display is used (the display requires an explicit CS pin).

### NeoPixels not working with TTS enabled

**Cause:** GPIO 18 is used by both NeoPixel and I2S BCLK (TTS).

**Fix:** Move NeoPixel to GPIO 12:
```yaml
hardware:
  leds:
    pin: 12    # not 18 when TTS is enabled
  tts:
    enabled: true
```

### Web UI unreachable

```bash
journalctl -u sentinel-hw -f
# Check if port 5055 is in use:
ss -tlnp | grep 5055
```

---

## sentinel-docs (MkDocs)

### Build fails with "Navigation warning"

**Cause:** A file listed in `mkdocs.yml` nav doesn't exist.

```bash
cd sentinel-docs
./venv/bin/mkdocs build --strict 2>&1 | grep -i "warn\|error"
```

Fix: Check `mkdocs.yml` nav entries match actual file names in `docs/`.

### i18n plugin errors

```bash
pip install mkdocs-static-i18n
# Ensure docs have both .md and .cs.md versions for each file
```

### Language switch to /cs adds a port to the URL and breaks

**Symptom:** Clicking the CS/EN switcher navigates to `https://sentinel-docs.example.com:8000/cs/` (internal port leaks into the URL) and the page fails to load. Removing the port manually works.

**Cause:** `/cs` (without trailing slash) triggers a **301 redirect** to `/cs/`. With nginx's default `port_in_redirect on`, the redirect `Location` header includes the port nginx is listening on internally — which is not reachable from outside.

**Fix (nginx vhost serving the docs):**

```nginx
server {
    ...
    port_in_redirect off;      # never put the listen port into redirects
    absolute_redirect off;     # send relative Location headers
}
```

If the docs are reverse-proxied (e.g. to `mkdocs serve` or another nginx), also make sure the proxy passes the original host without port:

```nginx
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;   # NOT $host:$server_port
}
```

Also ensure `site_url` in `mkdocs.yml` matches the public domain (`https://sentinel-docs.example.com/`) — fixed in this repo.

---

## Diagnostic Commands

```bash
# Sentinel health check (login page answers = running)
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:5050/login

# Sentinel state (requires an API key with scope read)
curl -s -H "X-API-Key: <key>" http://localhost:5050/status.json | python3 -m json.tool

# Sentinel detailed status (requires an API key with scope read)
curl -s -H "X-API-Key: <key>" http://localhost:5050/api/status_check | python3 -m json.tool

# Check all Sentinel-related services
systemctl list-units 'sentinel*'

# View Sentinel logs (last hour)
journalctl -u sentinel --since "1 hour ago" --no-pager

# Check SQLite WAL mode
sqlite3 /var/log/sentinel/logs/sentinel_state.db "PRAGMA journal_mode;"

# Count active incidents
sqlite3 /var/log/sentinel/logs/sentinel_state.db \
  "SELECT channel_type, severity, count(*) FROM problems \
   WHERE status='active' GROUP BY channel_type, severity;"

# Prometheus metrics
curl -H "Authorization: Bearer <scrape_token>" http://localhost:5050/metrics
```
