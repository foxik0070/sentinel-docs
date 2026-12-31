# Troubleshooting

Common problems of the Sentinel components. Update to the current version first; every component page has its own troubleshooting section too.

---

## Sentinel Commander (port 5050)

### The service does not start

```bash
journalctl -u sentinel-commander -n 50 --no-pager
cd /opt/sentinel-commander && sudo venv/bin/python3 -m sentinel --check-config
```

| What you see | Cause | What to do |
|---|---|---|
| `ModuleNotFoundError: sentinel` | started with another Python | use the unit of the package, or `venv/bin/python3 -m sentinel` in `/opt/sentinel-commander` |
| `does not start: ...` naming a directory or file | the service account cannot read its configuration | fix the rights it names |
| `Address already in use` | another process holds the port | `ss -ltnp 'sport = :5050'` shows the process; stop it by its own service, or change the port |
| `database disk image is malformed`, `no such table` | damaged database | do not delete it: [restore the last backup](admin/backups.md#restoring) with `--databases-only` |

### The web page is slow or does not answer

```bash
ss -ltn | grep :5050          # Recv-Q of the listening socket should stay 0
journalctl -u sentinel-commander --since "1 hour ago" --no-pager
ls /var/lib/sentinel-commander/sentinel_state.db*     # -wal and -shm exist while it runs; never delete them
```

A slow disk (an SD card) under many reports of agents is a common cause; see [Resources](admin/resources.md).

### AI chat or analysis gives no answer

Sentinel works without a model; only chat and AI analyses are missing. It calls one OpenAI-compatible API, see [AI](admin/ai.md).

1. With `ai_gateway.enabled: true`: `curl -s http://127.0.0.1:5057/health` (`503` = no backend is available), then `journalctl -u sentinel-ai-gateway`.
2. Without the gateway: check `ollama_url`, `ollama_model` and `ollama_api_key` in `config.yaml`, and that the server behind the address runs.
3. The **AI queue** counter opens what waits and what runs.
4. `journalctl -u sentinel-commander` shows the error of the call.

### Everything looks fine, but detectors say nothing

| Finding of Sentinel itself | Meaning | What to do |
|---|---|---|
| `detectors_missing` | a detector enabled in `config.yaml` was not loaded | install its package again, see [Plugins](components/plugins.md) |
| `stale_input` | the log a detector reads has not changed for `input_stale_hours` | repair the source of the data, or disable the detector |

```bash
ls -la --time-style=+%F_%R /var/log/sentinel-commander/logs/   # time of the last change of every input log
```

### A harmless log line keeps coming back

`system_detector` reports lines that match `sys_err_keywords` unless they match an ignore pattern. Add your own patterns **on top of** the built-in ones:

```yaml
lifecycle:
  sys_err_ignore_patterns_extra:
    - 'myapp\[\d+\]: .*retrying'
```

`sys_err_ignore_patterns` **replaces** the built-in set, so do not use it to add one entry.

### Scripts get `403`

A request with a browser session cookie needs the `X-CSRF-Token` header. Scripts should use an API key, see [API](dev/api.md).

### Locked out by the second factor

A superadmin can switch it off for another account. Signed in to the web page, in the console of the browser:

```javascript
fetch('/api/2fa/disable', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({username: 'name'})})
```

Only when no superadmin can sign in: stop the service, change the database, check it, start the service.

```bash
sudo systemctl stop sentinel-commander
db=/var/lib/sentinel-commander/sentinel_state.db
sudo -u sentinel-commander sqlite3 "$db" ".backup '/var/lib/sentinel-commander/before-2fa.db'"
sudo -u sentinel-commander sqlite3 "$db" "DELETE FROM user_totp WHERE username='name';"
sudo -u sentinel-commander sqlite3 "$db" "DELETE FROM user_passkeys WHERE username='name';"   # from 2026.12.201
sudo -u sentinel-commander sqlite3 "$db" "PRAGMA quick_check;"      # must print ok
sudo systemctl start sentinel-commander
```

Delete `before-2fa.db` when everything works.

---

## sentinel-agent

### A machine is offline or missing

```bash
journalctl -u sentinel-agent -n 50 --no-pager
sudo python3 /opt/sentinel-agent/sentinel_agent.py --doctor    # checks the configuration, the connection and the token
```

| Cause | What to do |
|---|---|
| Wrong or old token | register the machine again, or paste the current token |
| The firewall blocks outgoing HTTPS | allow the machine to reach Sentinel |
| Just after a start | the agent waits `intervals.boot_delay_sec` (90 s) before its first round |
| A certificate the agent does not trust | set `sentinel_api.ca_bundle`, never switch the verification off |

### A machine goes offline and back every few minutes

The next report comes only after all checks have finished. A check that takes minutes (a slow mount, a package manager waiting for a repository) makes the server give up first. The finding *Agent cycle time* names the slowest checks; tune or disable them in `/etc/sentinel/agent_config.yaml`.

### Many findings right after a restart of the machine

Services need time to come up. Raise the wait:

```yaml
intervals:
  boot_delay_sec: 120
```

### The agent restarts in a loop

1. A unit of your own in `/etc/systemd/system/sentinel-agent.service` overrides the one of the package: `systemctl show sentinel-agent -p FragmentPath` must show `/usr/lib/...`. Remove your copy and run `systemctl daemon-reload`.
2. Check the configuration with `--doctor`.

---

## Sentinel Alert

| What you see | What to do |
|---|---|
| Location or provider *Unknown*, empty globe | the GeoIP databases are missing in `/var/lib/sentinel-alert/`, see [Alert](components/alert.md) |
| Failed root logins pile up on machines | the collection connects where the key of Alert is not authorised: set `[collector] monitor_hosts`, or `enabled = false` |
| SSH collection or the router do not work | the key named by `ssh_key` is not on the other side |

---

## sentinel-hw

See [the troubleshooting of the robot](components/hw.md#troubleshooting).

---

## The documentation window is empty

The pages come from the package `sentinel-docs` (`/opt/sentinel-docs`). Install it, or set `docs_dir` in `config.yaml` to the directory with the Markdown files.

---

## Commands for a diagnosis

```bash
# Is it running (the login page answers); with TLS use https and the name in the certificate
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:5050/login

# State; the key needs the scope read
curl -s -H "X-API-Key: <key>" http://localhost:5050/api/status_check | python3 -m json.tool

# All Sentinel services
systemctl list-units 'sentinel*'

# Findings waiting, by channel and severity (read only)
sudo sqlite3 -readonly /var/lib/sentinel-commander/sentinel_state.db \
  "SELECT channel_type, severity, count(*) FROM problems WHERE status='active' GROUP BY 1, 2;"

# Prometheus metrics; the token goes in the address
curl -s 'http://localhost:5050/metrics?token=<scrape_token>'
```
