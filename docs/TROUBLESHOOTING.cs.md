# Řešení potíží

Časté potíže součástí Sentinelu. Nejdřív aktualizujte na současnou verzi; vlastní část o potížích má i stránka každé součásti.

---

## Sentinel Commander (port 5050)

### Služba nenaběhne

```bash
journalctl -u sentinel-commander -n 50 --no-pager
cd /opt/sentinel-commander && sudo venv/bin/python3 -m sentinel --check-config
```

| Co vidíte | Příčina | Co dělat |
|---|---|---|
| `ModuleNotFoundError: sentinel` | spuštěno jiným Pythonem | použijte jednotku z balíčku, nebo `venv/bin/python3 -m sentinel` v `/opt/sentinel-commander` |
| `does not start: ...` se jménem adresáře nebo souboru | účet služby nemůže číst svou konfiguraci | opravte práva, která jmenuje |
| `Address already in use` | port drží jiný proces | `ss -ltnp 'sport = :5050'` ho ukáže; zastavte ho přes jeho službu, nebo změňte port |
| `database disk image is malformed`, `no such table` | poškozená databáze | nemažte ji: [obnovte poslední zálohu](admin/backups.md#obnova) s `--databases-only` |

### Web je pomalý nebo neodpovídá

```bash
ss -ltn | grep :5050          # Recv-Q of the listening socket should stay 0
journalctl -u sentinel-commander --since "1 hour ago" --no-pager
ls /var/lib/sentinel-commander/sentinel_state.db*     # -wal and -shm exist while it runs; never delete them
```

Častou příčinou je pomalý disk (SD karta) při mnoha hlášeních agentů, viz [Zdroje](admin/resources.md).

### AI chat nebo analýza neodpovídá

Sentinel funguje i bez modelu; chybí jen chat a AI analýzy. Volá jedno API kompatibilní s OpenAI, viz [AI](admin/ai.md).

1. S `ai_gateway.enabled: true`: `curl -s http://127.0.0.1:5057/health` (`503` = žádný backend není k dispozici), potom `journalctl -u sentinel-ai-gateway`.
2. Bez brány: zkontrolujte `ollama_url`, `ollama_model` a `ollama_api_key` v `config.yaml` a že server na té adrese běží.
3. Počítadlo **AI fronta** otevře, co čeká a co běží.
4. `journalctl -u sentinel-commander` ukáže chybu volání.

### Všechno vypadá v pořádku, ale detektory mlčí

| Nález samotného Sentinelu | Význam | Co dělat |
|---|---|---|
| `detectors_missing` | detektor zapnutý v `config.yaml` se nenačetl | nainstalujte znovu jeho balíček, viz [Pluginy](components/plugins.md) |
| `stale_input` | log, který detektor čte, se `input_stale_hours` nezměnil | opravte zdroj dat, nebo detektor vypněte |

```bash
ls -la --time-style=+%F_%R /var/log/sentinel-commander/logs/   # čas poslední změny každého vstupního logu
```

### Neškodný řádek logu se stále vrací

`system_detector` hlásí řádky odpovídající `sys_err_keywords`, pokud neodpovídají vzoru k ignorování. Vlastní vzory přidejte **navíc** k vestavěným:

```yaml
lifecycle:
  sys_err_ignore_patterns_extra:
    - 'myapp\[\d+\]: .*retrying'
```

`sys_err_ignore_patterns` vestavěnou sadu **nahrazuje**, na přidání jedné položky ji nepoužívejte.

### Skripty dostávají `403`

Požadavek s cookie relace z prohlížeče potřebuje hlavičku `X-CSRF-Token`. Skripty mají používat API klíč, viz [API](dev/api.md).

### Zamčeno druhým faktorem

Superadmin ho může vypnout jinému účtu. Po přihlášení na web v konzoli prohlížeče:

```javascript
fetch('/api/2fa/disable', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({username: 'name'})})
```

Jen když se nemůže přihlásit žádný superadmin: zastavte službu, upravte databázi, zkontrolujte ji a službu spusťte.

```bash
sudo systemctl stop sentinel-commander
db=/var/lib/sentinel-commander/sentinel_state.db
sudo -u sentinel-commander sqlite3 "$db" ".backup '/var/lib/sentinel-commander/before-2fa.db'"
sudo -u sentinel-commander sqlite3 "$db" "DELETE FROM user_totp WHERE username='name';"
sudo -u sentinel-commander sqlite3 "$db" "DELETE FROM user_passkeys WHERE username='name';"   # od 2026.12.201
sudo -u sentinel-commander sqlite3 "$db" "PRAGMA quick_check;"      # musí vypsat ok
sudo systemctl start sentinel-commander
```

Až bude vše fungovat, `before-2fa.db` smažte.

---

## sentinel-agent

### Stroj je offline nebo chybí

```bash
journalctl -u sentinel-agent -n 50 --no-pager
sudo python3 /opt/sentinel-agent/sentinel_agent.py --doctor    # zkontroluje konfiguraci, spojení a token
```

| Příčina | Co dělat |
|---|---|
| Špatný nebo starý token | zaregistrujte stroj znovu, nebo vložte současný token |
| Firewall blokuje odchozí HTTPS | povolte stroji spojení na Sentinel |
| Těsně po startu | agent před prvním kolem čeká `intervals.boot_delay_sec` (90 s) |
| Certifikát, kterému agent nevěří | nastavte `sentinel_api.ca_bundle`, ověření nikdy nevypínejte |

### Stroj každých pár minut zmizí a vrátí se

Další hlášení přijde až po doběhnutí všech kontrol. Kontrola trvající minuty (pomalý svazek, správce balíčků čekající na repozitář) způsobí, že to server vzdá dřív. Nález *Délka kola agenta* jmenuje nejpomalejší kontroly; upravte je nebo vypněte v `/etc/sentinel/agent_config.yaml`.

### Hodně nálezů hned po restartu stroje

Služby potřebují čas naběhnout. Prodlužte čekání:

```yaml
intervals:
  boot_delay_sec: 120
```

### Agent se restartuje dokola

1. Vaše vlastní jednotka v `/etc/systemd/system/sentinel-agent.service` překrývá tu z balíčku: `systemctl show sentinel-agent -p FragmentPath` musí ukázat `/usr/lib/...`. Svou kopii odstraňte a spusťte `systemctl daemon-reload`.
2. Zkontrolujte konfiguraci přes `--doctor`.

---

## Sentinel Alert

| Co vidíte | Co dělat |
|---|---|
| Poloha nebo poskytovatel *Neznámý*, prázdný glóbus | v `/var/lib/sentinel-alert/` chybí GeoIP databáze, viz [Alert](components/alert.md) |
| Na strojích přibývají neúspěšná přihlášení roota | sběr se připojuje tam, kde klíč Alertu není povolen: nastavte `[collector] monitor_hosts`, nebo `enabled = false` |
| Nefunguje sběr přes SSH nebo router | klíč z `ssh_key` není na druhé straně |

---

## sentinel-hw

Viz [řešení potíží robota](components/hw.md#reseni-potizi).

---

## Okno dokumentace je prázdné

Stránky jsou z balíčku `sentinel-docs` (`/opt/sentinel-docs`). Nainstalujte ho, nebo v `config.yaml` nastavte `docs_dir` na adresář se soubory Markdown.

---

## Příkazy pro diagnostiku

```bash
# Běží to (přihlašovací stránka odpovídá); s TLS použijte https a jméno z certifikátu
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:5050/login

# Stav; klíč potřebuje rozsah read
curl -s -H "X-API-Key: <key>" http://localhost:5050/api/status_check | python3 -m json.tool

# Všechny služby Sentinelu
systemctl list-units 'sentinel*'

# Čekající nálezy podle kanálu a závažnosti (jen čtení)
sudo sqlite3 -readonly /var/lib/sentinel-commander/sentinel_state.db \
  "SELECT channel_type, severity, count(*) FROM problems WHERE status='active' GROUP BY 1, 2;"

# Metriky pro Prometheus; token je v adrese
curl -s 'http://localhost:5050/metrics?token=<scrape_token>'
```
