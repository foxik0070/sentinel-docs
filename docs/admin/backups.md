# Backups and retention

Menu **Security → Backups and retention** (superadmin only).

## Backups

**Create backup** writes one `.tar.gz` into `<state dir>/backups/` (mode 0600). It holds a consistent copy of every
Sentinel database (state, vulnerabilities, audit, notification history), taken with SQLite's online backup, so the
service keeps running, and a `manifest.json` with the sha256 of each file. **Verify** re-reads the archive, compares the
checksums and runs SQLite's `integrity_check` on every database without touching the live data. **Download** and
**Delete** do what they say; all of them are recorded in the [audit](audit.md).

The configuration is **not** included unless you set `include_config: true`: it holds secrets, and the archive is then
as sensitive as the config.

```yaml
backup:
  enabled: true          # scheduled backups (checked hourly); default off
  interval_hours: 24
  keep: 7                # the oldest are deleted
  include_config: false
  dir: /var/backups/sentinel   # default <state dir>/backups
```

A backup on the same disk does not survive the disk. Copy the archives elsewhere (download them, or point `dir` at a
mounted remote location).

## Restoring

Deliberately not a button: the databases are open while the service runs. Stop the service, then:

```bash
python -m sentinel --restore-backup /path/to/sentinel_backup_YYYYMMDD_HHMMSS.tar.gz
```

The archive is verified first (a damaged one is refused), the replaced files are kept as `*.pre-restore`, and a
`config.yaml` inside the archive is never restored silently; copy it by hand if you want it.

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
| GET | `/api/backups/<name>` | download |
| DELETE | `/api/backups/<name>` | delete |
| POST | `/api/backups/<name>/verify` | verify checksums and database integrity |
| GET | `/api/gdpr/users` | known Sentinel users |
| GET | `/api/gdpr/export?username=` | the person's data as JSON |
| POST | `/api/gdpr/erase` | `{username, confirm}`: erase and pseudonymize |
