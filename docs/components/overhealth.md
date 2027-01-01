# Overhealth Collector (discontinued)

!!! warning "Discontinued"
    **Sentinel Overhealth** — the collector that logged into machines over SSH and wrote logs for detectors — is no longer developed or published. The same applies to the [`sentinel-plugins`](plugins.md) package that read most of those logs.

## What to use instead

- Local checks of a machine are done by the [Sentinel agent](agent.md) ([Deploying agents](../admin/agents.md)). It only makes outgoing HTTPS connections; nothing logs into the machine.
- Infrastructure servers where the full agent service must not run may use [Sentinel Overwatch](https://github.com/foxik0070/sentinel-overwatch), a read-only reporter built on the agent's code.

## Removing it

On the server where Overhealth ran:

```bash
sudo systemctl disable --now sentinel-overhealth.timer   # or remove your cron entry
sudo rm /etc/systemd/system/sentinel-overhealth.timer
sudo apt-get remove sentinel-overhealth                  # RHEL: sudo dnf remove sentinel-overhealth
sudo systemctl daemon-reload
```

Then:

1. **Remove its SSH key.** Delete the line of the `sentinel-overhealth` key from `/root/.ssh/authorized_keys` on every machine, and whatever is left in `/opt/sentinel-overhealth/conf/`.
2. Delete `/etc/sentinel/overhealth.conf`, if you created it.
3. In `/etc/sentinel/config.yaml` disable the detectors that read its files — see [Removing the sentinel-plugins package](plugins.md#removing-the-sentinel-plugins-package); this includes the built-in `system_detector` and `services_detector` if nothing else writes their logs.
4. Delete its old files in `log_dir` (`/var/log/sentinel-commander/logs`), so they are not mistaken for current data.
