# Backups and retention

Menu **Tools → Backups and retention** (superadmin only).

## Backups

**Create backup** writes one `.tar.gz` into `<state dir>/backups/` (mode 0600). It holds a consistent copy of every
Sentinel database (state, vulnerabilities, audit, notification history), taken with SQLite's online backup, so the
service keeps running, and a `manifest.json` with the sha256 of each file. **Verify** re-reads the archive, compares the
checksums and runs SQLite's `integrity_check` on every database without touching the live data. **Download** and
**Delete** do what they say; all of them are recorded in the [audit](audit.md).

The archive also holds what cannot be made again after losing the disk: `config.yaml`, the session secret
(`secret_key`), the approval signing key (`approval_signing.key` and `.pub`) and `known_hosts`. **The archive is
therefore as sensitive as they are** (mode 0600, superadmin only). `include_config: false` leaves all of them out. Other
files of `/etc/sentinel` (TLS keys, the Google key of the [duty](duty.md), configuration of the agent or Alert) are not included.

```yaml
backup:
  enabled: true          # scheduled backups (checked hourly); default off
  interval_hours: 24
  keep: 7                # the oldest are deleted
  include_config: true   # default; false = databases only
  dir: /var/backups/sentinel   # default <state dir>/backups
```

**By default the backups are on the same disk as the data.** Such a backup does not survive the disk. Copy the archives elsewhere (download them signed in to the web interface; an API key cannot download them, or point `dir` at a
mounted remote location).

## Restoring

Deliberately not a button: the databases are open while the service runs. Stop the service, then:

```bash
cd /opt/sentinel-commander && sudo venv/bin/python3 -m sentinel --restore-backup /path/to/sentinel_backup_YYYYMMDD_HHMMSS.tar.gz
```

The archive is verified first (a damaged one is refused), and the replaced files are kept as `*.pre-restore`. Run by
root, the restored databases keep the owner they had, so the service can still open them. Only the databases are
restored: the config and the keys are never replaced silently. Unpack the ones you need by hand, give them back to the
service user and keep them mode 0600. The approval signing key belongs in the data directory (`data_dir`, by default
`/opt/sentinel-commander/data`); in the wrong place the server makes a new key and hosts with the old public half refuse
its approvals. Do this before the service is started again:

```bash
sudo tar -xzf <archive> -C /var/lib/sentinel-commander secret_key known_hosts
sudo tar -xzf <archive> -C /opt/sentinel-commander/data approval_signing.key approval_signing.pub
sudo chown sentinel-commander: /var/lib/sentinel-commander/{secret_key,known_hosts} /opt/sentinel-commander/data/approval_signing.{key,pub}
```

## Retention

The same window shows how long each kind of data is kept, how many rows there are and the oldest one. Three periods can
be changed right there (after a confirmation, because older data is **deleted at the next cleanup**): raw telemetry
(`db_retention_days`), resolved and ignored findings (`problem_retention_days`) and finding history
(`issue_history_retention_days`). The change is applied at once and written to `config.yaml`; where the config file is
read-only for the service (managed by a deployment tool) the window says it applied in memory only, so set the key in
the managed config too. The API call audit is set by `api_audit.retention_days`; AI query audit (90 days) and ended
root sessions (30 days) are fixed. The audit log has no retention on purpose (a log that forgets is not evidence).

## Personal data (GDPR)

At the bottom of the window, for a Sentinel user (not for people on monitored servers):

- **Export data** downloads everything attributed to the person as JSON; password hashes, 2FA seeds, tokens and
  webhooks are masked.
- **Erase user** (you retype the name to confirm; it cannot be undone) logs the person out, **deletes** their personal
  records (role, sessions, 2FA, notification settings, login record, local account) and replaces the name everywhere
  else (comments, who resolved or created something, AI query audit…) with one random pseudonym `deleted-xxxxxxxx`, so
  the history stays readable but no longer points at them. Which tables hold a name is read from the database schema,
  so tables added later are covered.

Refused: the account from `config.yaml`, yourself, and the last superadmin. **Not changed on purpose:** the audit log
(a hash chain cannot be edited; it records the pseudonym of the erasure, never the name, but earlier entries still
carry the name, which is the usual legal basis of keeping a security log), names of people on monitored servers (root
sessions, AI sessions), and API keys the person created (they keep working; only "created by" is replaced). Backups
taken earlier still contain the data until they are deleted or expire.

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/backups` | backups, schedule and the retention overview |
| POST | `/api/backups` | create a backup now |
| GET | `/api/backups/<name>` | download — a signed-in superadmin only, API keys and the client key get 403 |
| DELETE | `/api/backups/<name>` | delete |
| POST | `/api/backups/<name>/verify` | verify checksums and database integrity |
| GET | `/api/gdpr/users` | known Sentinel users |
| GET | `/api/gdpr/export?username=` | the person's data as JSON |
| POST | `/api/gdpr/erase` | `{username, confirm}`: erase and pseudonymize |
