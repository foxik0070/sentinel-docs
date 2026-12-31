# What to do when it does not work

Start with the same three commands every time; most causes show up in them.

```bash
systemctl status sentinel-commander --no-pager        # state, restarts, the last log lines
journalctl -u sentinel-commander -p warning -n 50 --no-pager
sudo /opt/sentinel-commander/venv/bin/python -m sentinel --check-config
```

`NRestarts` shows how many times systemd had to start the service again:
`systemctl show sentinel-commander -p NRestarts --value`. After an upgrade it should be `0`.

## Sentinel does not start

| Symptom in the log | Cause | What to do |
|---|---|---|
| `Permission denied` on the certificate key | the service runs as the user `sentinel-commander` and cannot read `/etc/sentinel/tls.key` | the key must be readable by the group `sentinel-commander` (the package does it on install and upgrade): `sudo chgrp sentinel-commander /etc/sentinel/tls.key && sudo chmod g+r /etc/sentinel/tls.key`, then `sudo systemctl restart sentinel-commander` |
| `Config file missing` or a parse error | `/etc/sentinel/config.yaml` is absent or has a YAML mistake | run `--check-config` (above); the file must be readable by the group `sentinel-commander` (`sudo chgrp sentinel-commander /etc/sentinel/config.yaml && sudo chmod g+r /etc/sentinel/config.yaml`) |
| `unable to open database file`, `readonly database` | `/var/lib/sentinel-commander` is not writable for the service user | `sudo chown -R sentinel-commander: /var/lib/sentinel-commander` |
| `Address already in use` | another process holds the port (5050 by default) | `ss -ltnp 'sport = :5050'` shows it; stop that process or change `web.port` |
| restarts every few seconds | any of the above; look at the first error after the start | `journalctl -u sentinel-commander -b --no-pager | head -60` |

!!! tip
    After a package upgrade, check `systemctl is-active sentinel-commander`, open the page over HTTPS and look at
    `NRestarts`. An upgrade that leaves the service without access to its key or database fails exactly here.

## The page opens but is empty or slow

- **Static files missing or `Static assets: 0 minified`:** run `sudo /opt/sentinel-commander/venv/bin/python -m sentinel.assets --force` and restart the service.
- **The page loads and nothing updates:** a reverse proxy in front must pass WebSocket (`Upgrade` and `Connection` headers).
- **Slow:** see [Resources and load](resources.md): the self-check findings `process_cpu`, `process_memory` and `db_large` say which part.

## Machines are offline

1. On the machine: `systemctl status sentinel-agent` and `journalctl -u sentinel-agent -n 30`.
2. `Could not resolve` or a timeout: the machine cannot reach Sentinel (DNS, firewall, the address in `sentinel_api.url`).
3. `unauthorized` in the Sentinel log: a wrong token, or a clock that is more than 5 minutes off. The agent corrects its signing time by itself from a refusal; the finding **Machine clock** says that the machine's own time is wrong (check NTP).
4. The machine is registered but waiting: it needs approval in **Agents**.

## Rolling back an upgrade

Install the previous version of the package; the data in `/var/lib/sentinel-commander` is kept.

```bash
# Debian / Ubuntu
sudo apt install sentinel-commander=<previous-version>-1      # versions: apt list -a sentinel-commander
# Red Hat family
sudo dnf downgrade sentinel-<previous-version>
```

Then check `systemctl status sentinel-commander` and `NRestarts`. A database restored from a backup is described in
[Backups and Retention](backups.md).
