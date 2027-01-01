# Backups and retention

Menu **Administration → Backups and retention** (superadmin only).

## Backups

**Create backup** writes one archive into `<state dir>/backups/` (mode 0600). It holds a consistent copy of every
Sentinel database (state, vulnerabilities, audit, notification history), taken with SQLite's online backup, so the
service keeps running, and a `manifest.json` with the sha256 of each file. **Download** and **Delete** do what they say; all of it is
recorded in the [audit](audit.md).

```yaml
backup:
  enabled: true          # scheduled backups (checked hourly); default off
  interval_hours: 24
  keep: 7                # the oldest are deleted
  public_key: "age1..."  # encrypts the backups, see below; without it they are plain
  include_config: true   # default; false = databases only
  dir: /var/backups/sentinel   # default <state dir>/backups
```

**By default the backups are on the same disk as the data.** Such a backup does not survive the disk. Copy the archives elsewhere (download them signed in to the web interface; an API key cannot download them, or point `dir` at a
mounted remote location).

### What is in a backup

| | Encrypted (`public_key` is set) | Plain |
|---|---|---|
| databases | yes | yes |
| `config.yaml`, `secret_key`, approval signing key, `known_hosts` | yes | yes |
| the rest of `/etc/sentinel` (TLS keys, `ai-gateway.yaml`, the Google key of the [duty](duty.md)), the SSH key, the data directory, uploaded documents | yes | no, only listed |
| files that the configuration names elsewhere (certificates, CA), drop-ins of the service | yes, restored beside | no, only listed |

A plain archive is as sensitive as the files in it; set a key. The service has no root rights and stores only what it may read.
The window **lists every file that is missing in the newest backup and why**. To add one that the service may not read, let its
group read it, for example:

```bash
sudo chgrp sentinel-commander /etc/sentinel/ai-gateway.yaml && sudo chmod 640 /etc/sentinel/ai-gateway.yaml
```

Not in any backup: the configuration of a reverse proxy and its certificates, the knowledge base index (it is built again), and other
machines such as the notification service.

### Encrypting backups

The archive is encrypted for a **public** key; only the **private** key opens it, and that one never stays on the server. The format is
that of the tool [age](https://age-encryption.org) (X25519, ChaCha20-Poly1305), so the archive opens even without Sentinel.

1. Make the pair. Either on the server, in a terminal:

    ```bash
    cd /opt/sentinel-commander && sudo venv/bin/python3 -m sentinel --new-backup-key
    ```

    It shows the private key **once** and writes the public one into `config.yaml`. Or run `age-keygen -o sentinel-backup.txt` on your own computer
    and put the line `public key` into `backup.public_key`.
2. Store the private key in your vault, at least in two places outside the server. **Without it no backup can be opened, by anybody.**
3. When a tool such as Ansible writes `config.yaml`, add `backup.public_key` there too, or it disappears.
4. In the window compare the fingerprint of the key, press **Create backup** and look at what is missing. Then try the check with the key
   once (below).

The fingerprint of the key is in the name of the archive too: `sentinel_backup_<time>.<fingerprint>.tar.gz.age`. The small file `.json`
next to it says when it was made and what is missing in it; it holds no contents and a restore does not need it.

- **A new key:** run the command again. Older archives stay readable with the old private key; keep it until they are gone. Both keys may be in one
  key file, one to a line.
- **Plain archives from before** go one by one by `keep`. To be rid of them sooner, delete them in the window.
- **When a backup cannot be encrypted, none is made** and the finding `backup_failed` says why. A plain one is never made instead.
- The public key encrypts, it does not sign: anybody who knows it can make an archive that opens. Restore only archives whose origin you know.

### Checking a backup

**Verify** in the window (and the [self-check](self-check.md) once a week) reads the whole archive without touching the live data. In a plain one it
compares the checksums and runs SQLite's `integrity_check` on every database. An encrypted one cannot be opened on the server: it checks that the file has
not changed since it was made. The databases were checked before they were encrypted. That the key really opens it can only be shown with the private key, best on
another machine with Sentinel installed:

```bash
sudo venv/bin/python3 -m sentinel --check-backup FILE --identity KEYFILE
```

## Restoring

Deliberately not a button: the databases are open while the service runs.

1. Install the package `sentinel-commander` of the same or a newer version (on the same machine it is there).
2. Copy the archive and the file with the private key to the machine, for example to `/root`.
3. Stop the service: `sudo systemctl stop sentinel-commander`.
4. Restore:

    ```bash
    cd /opt/sentinel-commander && sudo venv/bin/python3 -m sentinel --restore-backup /root/FILE.tar.gz.age --identity /root/KEYFILE
    ```

    Where Sentinel has already been set up or started, it refuses; add `--replace`. The replaced files stay as `*.pre-restore`.
5. Read what it says at the end: which files were not in the backup, and which wait in `<state dir>/restored-outside` because they lay outside the
   directories of Sentinel. Copy those by hand.
6. Where it names files with an access list (ACL), install the package again; it sets the lists.
7. `sudo systemctl start sentinel-commander`, sign in and look at the findings and at **Backups and retention**.
8. Delete the private key from the machine, and later the `*.pre-restore` files.

The whole archive is unpacked and verified first; when anything is wrong (another key, a damaged part, no space), nothing is written. Owners and modes come
back as they were. `--databases-only` restores the databases alone and leaves the configuration and the keys of the machine as they are: for a damaged
database. A plain archive is restored by the same command without `--identity`.

Without Sentinel: `age -d -i KEYFILE FILE.tar.gz.age | tar -xz`.

After restoring a database older than the pairing of a phone, the phone looks connected but gets nothing. Everybody should look into **My notifications** and pair a missing phone again; Sentinel reports it as `notify_app_phones` within about an hour and a week later ends the old pairing itself. When `secret_key` is not the original one, enter the source key of the notification service again and pair all phones again.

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
| POST | `/api/backups/<name>/verify` | verify checksums and database integrity; for an encrypted one `not_verified` says what needs the private key |
| GET | `/api/gdpr/users` | known Sentinel users |
| GET | `/api/gdpr/export?username=` | the person's data as JSON |
| POST | `/api/gdpr/erase` | `{username, confirm}`: erase and pseudonymize |
