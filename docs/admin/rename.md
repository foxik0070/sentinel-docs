# Upgrading from the package `sentinel`

Since 2026.12.183 the server's package is called **`sentinel-commander`**. The agent, Alert and the other packages keep their names.

This is a clean cut: the old service name and the old paths do not work afterwards. No alias and no links are left behind.

## What changes

| Before | After |
|---|---|
| package `sentinel` | `sentinel-commander` |
| `sentinel.service` | `sentinel-commander.service` |
| `/opt/Sentinel` | `/opt/sentinel-commander` |
| `/var/lib/sentinel` | `/var/lib/sentinel-commander` |
| `/var/log/sentinel` | `/var/log/sentinel-commander` |
| user and group `sentinel` | `sentinel-commander` |
| `/etc/logrotate.d/sentinel-security` | `/etc/logrotate.d/sentinel-commander-security` |
| `/etc/sudoers.d/sentinel-restart` | `/etc/sudoers.d/sentinel-commander-restart` |

**Unchanged:** `/etc/sentinel` (settings and certificates of the server and of the other components), the account `sentinel` that the server signs in to over SSH on monitored hosts, `/usr/local/sbin/sentinel-update` there, the Python module (`python -m sentinel`).

## Before you start

1. Make a backup of the database ([Maintenance](maintenance.md)).
2. Find everything of your own that names the old paths or the service: Ansible roles, backup jobs, monitoring, log shippers, cron jobs, scripts, a list of watched services in `agent_config.yaml`. They must be changed (see the list below).
3. Nothing but the server may run as the user `sentinel` on this machine while it upgrades (a shell, an SSH session, a timer): the move refuses and names the processes.
4. The upgrade builds a new Python environment next to the old one: it needs network access and about as much free space as `/opt/Sentinel/venv` takes.

## If `/opt/Sentinel` is a mount

A bind mount (or any other mount) on `/opt/Sentinel` makes the move refuse (`file systems are mounted below the old paths`). Replace it with a symlink for the upgrade. This works only when the mounted directory is on the **same file system as `/opt`**; on a different one the move refuses too, and the data has to be moved back to the system disk first.

The example uses `/srv/sentinel` as the mounted directory. Before installing:

```bash
sudo systemctl stop sentinel
sudo umount /opt/Sentinel && sudo rmdir /opt/Sentinel
sudo ln -s /srv/sentinel /opt/Sentinel
# comment out the line of this mount in /etc/fstab
sudo systemctl start sentinel
```

Then upgrade as below. The upgrade moves the data **out** of `/srv/sentinel` into `/opt/sentinel-commander`. To have it in its place again, restore the mount at the new path afterwards:

```bash
sudo systemctl stop sentinel-commander
sudo mv /srv/sentinel /srv/sentinel.left           # what did not move; check it before deleting
sudo mv /opt/sentinel-commander /srv/sentinel
sudo mkdir /opt/sentinel-commander
sudo mount --bind /srv/sentinel /opt/sentinel-commander
# in /etc/fstab: /srv/sentinel /opt/sentinel-commander none bind 0 0
sudo rm -f /opt/Sentinel                           # the symlink, if it is still there
sudo systemctl start sentinel-commander
```

The same applies to any `/opt/Sentinel` that is a symlink: what is in it is moved, the link and its directory stay, and the report says so. Remove the link when you no longer need it (the `rm` above).

## The upgrade

```bash
# Debian, Ubuntu
sudo apt-get update && sudo apt-get install sentinel-commander
sudo apt-get purge sentinel        # once the new one runs; deletes no data

# RHEL and derivatives (the old package is removed by the same transaction)
sudo dnf install sentinel-commander
```

On Debian `apt upgrade` does not do this: the package has a new name. On RHEL `dnf upgrade` does (the new package obsoletes the old one), so update your automation **before** the package reaches the machine.

What the package does, in this order:

1. builds the new Python environment while the old service keeps running;
2. stops `sentinel.service` and masks it, so that nothing starts it on data in transit (a `sentinel.service` of your own in `/etc/systemd/system` is moved aside);
3. moves (renames, never copies or deletes) data, logs and your own files from `/opt/Sentinel`. Program files (`.py`, `.so`, `.pth`) that the package did not install move only from the plugin directories (`sentinel/plugins` and those `config.yaml` names); others stay where they were and are reported;
4. hands their ownership to `sentinel-commander`, gives it the same ACL entries that the user or group `sentinel` has there ([see below](#acl-entries)), rewrites the three old paths in `/etc/sentinel/config.yaml`;
5. carries your drop-ins of `sentinel.service` over, updates local units and logrotate files that use the old paths, and keeps a copy of everything it changed in `/var/lib/sentinel-commander-migration/backup`;
6. starts `sentinel-commander.service` and watches it;
7. names the files it did not change that still mention the old paths (`file:line`) — change those yourself.

A path in a unit or drop-in that points to a file which stayed at the old place (program code the package did not install, an old agent's file) is left as it was, and the unit and path are named: move the file and change the path yourself.

The report also lists, with "check", the sudoers and polkit rules (`/etc/sudoers`, `/etc/sudoers.d`, `/etc/polkit-1/rules.d`) that still name the user `sentinel`. They are never changed. A rule for a remote SSH account `sentinel` (this machine is a monitored host too) is correct; a rule meant for the server must now name `sentinel-commander`.

### ACL entries

A directory that another program writes into (a root script writing logs, say: files `root:root` 0640, default ACL `group:sentinel`) is readable by the server only through the old group. Wherever a file or directory **that the upgrade handles** (data, logs, the moved files under `/opt/sentinel-commander`, `/etc/sentinel`, `/etc/sentinel-kb`) has an ACL entry for the user or group `sentinel`, the same entry is added for `sentinel-commander`, in the access ACL and in the default ACL. The old entries stay, and the report names the places. Going back removes the added entries.

Directories elsewhere are not touched: add the entry there yourself, for example `sudo setfacl -R -m g:sentinel-commander:rX -d -m g:sentinel-commander:rX /srv/logs`. A script that still writes to the old path `/var/log/sentinel` has to be changed to the new one.

After a successful upgrade, and on every installation of the package, `/var/log/sentinel-commander` is closed to "everybody else". A log collector that read it that way needs an ACL entry or membership of the group `sentinel-commander`.

Check afterwards:

```bash
systemctl status sentinel-commander
systemctl show sentinel-commander -p NRestarts     # 0
```

## When it fails

The old server is put back and keeps running, with its data where it was. Fix what the message says and run it again:

```bash
sudo dpkg --configure sentinel-commander       # Debian, Ubuntu
sudo dnf reinstall sentinel-commander          # RHEL
```

Until it succeeds, do **not** remove or purge the package `sentinel` on Debian.

On RHEL, if not everything could be put back, the old service is not started and a copy of the old program and its unit stays in `/opt/Sentinel.rpm-keep`. Do not delete it; follow the message and run `dnf reinstall sentinel-commander` again.

The move refuses to start (and leaves everything as it is) when a file exists both at the old and at the new place, when something is mounted on or below an old path ([`/opt/Sentinel` as a mount](#if-optsentinel-is-a-mount)), or when the two places are on different file systems.

If a file exists at both places while the server is being put back (something started the old server in the meantime and it created an empty database), nothing is overwritten: the message names the two paths and both services stay stopped. Remove or rename the one created in the meantime and run the command again.

## Going back

```bash
sudo apt-get remove sentinel-commander         # RHEL: sudo dnf remove sentinel-commander
sudo python3 /var/lib/sentinel-commander-migration/migrate.py revert
# Debian with the old package not purged: the old service runs again.
# Otherwise install the previous version and start it:
sudo apt-get install sentinel=2026.12.182-1    # RHEL: sudo dnf install sentinel-2026.12.182
sudo systemctl enable --now sentinel
```

Data written by the new version goes back with the rest. The database itself is not converted back; take the backup if the older version has trouble with it.

## Change your own automation

- Package name, service name, paths and user as in the table above (`systemctl`, `journalctl -u`, `apt-mark hold`, dnf excludes).
- Templates of `config.yaml`: `log_dir`, `data_dir`, `knowledge_base_file`, `plugin_dir`, `ssh.key_path`, `geoip_db`. A value that still names a moved path is read as the new one and reported at start, so that a forgotten template does not stop the server.
- Files in `/etc/sentinel` must be readable by the group `sentinel-commander`. On an upgraded machine the server user is also a member of the old group `sentinel`, so a template that still sets it keeps working.
- Drop-ins: `/etc/systemd/system/sentinel-commander.service.d/`. Files left in `sentinel.service.d/` have no effect.
- Services watched by an agent on the server's machine: `sentinel` → `sentinel-commander`.
- Backups and log shippers: `/var/lib/sentinel-commander`, `/var/log/sentinel-commander`, `/opt/sentinel-commander/data`. The log directory is no longer readable by every local account.
