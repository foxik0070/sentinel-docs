# Index of finding kinds

One row for each kind of finding. The kind is the name of the check or detector; the card shows its readable form, see [Findings](findings.md). A `*` stands for the rest of a name. For attacks and what happens by itself see [What it catches](what-it-catches.md).

Most findings close by themselves when the cause is gone. Some [wait for a person](../components/auto-response.md#security-findings-and-how-they-close): an attack that stopped has still happened.

## Agent: signs of an attack {#agent-attacks}

After the colon: which part of the check speaks.

| Kind | What it means | What to do |
|---|---|---|
| `agent_security_suspicious_activity`: processes | A reverse shell, a miner or a program running from a temporary or deleted place | Cut the machine off the network, keep it running and examine it |
| `agent_security_suspicious_activity`: ld_preload | `/etc/ld.so.preload` is active (a possible rootkit) | Find who put the library there; rebuild the machine if confirmed |
| `agent_security_suspicious_activity`: uid0_accounts | An account other than root has UID 0 | Lock it and find out who made it |
| `agent_security_suspicious_activity`: suid_binaries, suid_baseline | A SUID program in a temporary directory, or a new SUID/SGID file since the first run | Check that a package installed it; otherwise treat the machine as compromised |
| `agent_security_suspicious_activity`: auth_failures | Failed `sudo` or `su` attempts | Ask the user; repeated attempts can be a taken-over account |
| `agent_security_suspicious_activity`: raw_sockets, promisc_interfaces | A process holds a raw socket, or an interface listens to all traffic | Find the program; allow it only when it is a known tool |
| `agent_security_suspicious_activity`: immutable_files | A file in a temporary or startup place cannot be changed (`chattr +i`) | Find out who protected it and why |
| `agent_security_suspicious_activity`: kernel_modules | A new kernel module was loaded | Verify it belongs to a planned change |
| `agent_security_file_change` | SSH keys, cron jobs or critical system files changed | Ask the owner; an unknown change means a compromise |
| `agent_security_escalation` | An account tries to get more rights than it should | Ask the user; lock the account if they do not know about it |
| `agent_security_web_roots` | A new or changed script, or a web shell, in a web directory; also when the directories cannot be read | Remove the web shell and find how it got there; fix read rights |
| `agent_security_outbound_monitor` | A connection to a port typical of reverse shells or mining pools | Find the process and the destination |
| `agent_security_auth_failures` | Repeated failed logins | Check that no attempt got in; restrict SSH |
| `agent_security_auth_ban` | Sources of password guessing were banned | Review and close by hand |
| `agent_security_auth_ban_failed` | A ban did not go through | Check fail2ban and block the address yourself |
| `agent_decoy_read` | The decoy file was read (on a Proxmox host also one of a container) | Find who read it; backups and antivirus can do it too |

## Agent: logins, accounts and AI tools {#agent-access}

| Kind | What it means | What to do |
|---|---|---|
| `agent_security_root_monitor` | Somebody is logged in as root over SSH | Check that it is one of you |
| `agent_security_priv_groups` | A new member of a group that gives rights like root | Confirm it was intended, otherwise remove it |
| `agent_security_user_ssh_keys` | Users have SSH keys in home directories where keys are not allowed | Remove them or move them to the managed place |
| `agent_ai_session_monitor` | AI agents run on the machine; a warning when under an account that is not approved | Talk to the user |
| `agent_ai_response` | AI processes were ended, or would be in a dry run | Check the list and the mode of the reaction |
| `agent_response_approved` | An approved reaction was carried out, or could not be | Check the result on the machine |
| `agent_approval_key` | The key that verifies approved account locks is missing or wrong | Copy the public key from the server |

## Agent: network and configuration {#agent-network}

| Kind | What it means | What to do |
|---|---|---|
| `agent_network_port_security` | A new listening port since the first run | Find the program; stop it if it is not planned |
| `agent_netconfig_firewall` | Firewall rules changed | Compare with the planned change |
| `agent_netconfig_routes` | Routes or the default route changed | Verify the change, mainly of the default route |
| `agent_netconfig_dns` | DNS resolvers or their configuration changed | Verify it was not redirected |
| `agent_netconfig_vpn` | A user's own VPN or tunnel exists | Ask the user; it bypasses network rules |
| `agent_netfilter_monitor` | The connection tracking table is filling up | Find the source of connections or raise the limit |
| `agent_network_reachability` | A target or the gateway does not answer or is slow | Check the target and the link |
| `agent_network_http_monitor` | A web check fails, returns another code or is slow | Look at the service |
| `agent_network_dns_monitor` | A test name cannot be resolved | Check the resolver and the network |
| `agent_network_ip_monitor` | The primary IP address changed | Update what relies on the old address |
| `agent_network_bandwidth_monitor` | Traffic on an interface is over the limit | Find what sends so much |
| `agent_network_mdns_monitor` | Another device uses the same name (mDNS) | Rename one of them |

## Agent: hardware and storage {#agent-hardware}

| Kind | What it means | What to do |
|---|---|---|
| `agent_storage_capacity_monitor` | A volume is filling up (space or inodes) or does not answer | Free space, enlarge it or check the network mount |
| `agent_mounts_monitor` | A mount point is missing or hangs | Check the mount and the storage server |
| `agent_raid_monitor` | A RAID array is degraded or rebuilding | Replace the failed disk |
| `agent_disk_health_monitor` | SMART reports failure or bad sectors | Back up and replace the disk |
| `agent_ssd_wearout_monitor` | An SSD is near the end of its life | Plan the replacement |
| `agent_filesystem_readonly_monitor` | A file system turned read-only | Check the disk or card, back up |
| `agent_temperature_monitor`, `agent_fan_monitor` | The processor is hot, or a fan stopped | Check the cooling |
| `agent_rpi_power_monitor` | Raspberry Pi reports low voltage or throttling | Check the power supply, cable and cooling |
| `agent_ups_monitor` | The UPS runs on battery or is low | Restore mains power or shut down cleanly |

## Agent: system and services {#agent-system}

| Kind | What it means | What to do |
|---|---|---|
| `agent_services_monitor` | A watched service is not running | Read its journal and start it |
| `agent_systemd_global_monitor` | Some systemd units failed | Read `systemctl --failed` and repair |
| `agent_service_restarts` | systemd keeps restarting a service | Find why it crashes |
| `agent_containers` | A container has more rights than it needs | Remove the rights or add it to the allowed ones |
| `agent_memory_monitor` | Memory or swap is nearly full | Find the consumer |
| `agent_kernel_oom_monitor` | The kernel killed processes for lack of memory; info when this cannot be watched | Limit the hungry program or add memory |
| `agent_kernel_io_monitor` | Processes are stuck waiting for a disk | Check disks and network file systems |
| `agent_process_zombie_monitor` | Too many zombie processes | Restart the parent program |
| `agent_kernel_taint_monitor` | The kernel is marked as tainted | Find the cause: a foreign module or an earlier error |
| `agent_system_time_sync` | The clock is not synchronized | Fix NTP |
| `agent_user_load` | One user takes too much of a shared machine | Ask them to limit the load |

## Agent: updates, certificates and backups {#agent-maintenance}

| Kind | What it means | What to do |
|---|---|---|
| `agent_security_vulnerability_scan` | Updates, mainly security ones, are waiting | Install them |
| `agent_package_repository` | A package repository cannot be read, so updates are not known | Fix the repository |
| `agent_security_reboot_required` | Installed fixes need a restart | Plan a reboot |
| `agent_security_needrestart` | Services still use old libraries, or this cannot be checked | Restart the services |
| `agent_security_unattended_upgrades` | Automatic updates fail or have not run for long | Check their log |
| `agent_security_kernel_cve` | The kernel version is in a range with a known privilege escalation | Update the kernel |
| `agent_security_package_integrity` | Files of installed packages differ from the packages, or could not be checked | Explain each change; reinstall the package |
| `agent_security_firewall_fail2ban` | fail2ban bans unusually many addresses | Look who attacks and what is open |
| `agent_ssl_cert_monitor` | A certificate ends soon or cannot be read | Renew it or fix the path |
| `agent_backup_repos` | A restic, borg or rsnapshot backup is old or missing | Run the backup and check it |
| `agent_backup_pbs`, `agent_backup_pbs_access` | A Proxmox Backup Server backup is stale, or the check has no access | Run the backup or give the access |
| `agent_security_network_suid` | SUID/SGID files on a network file system without `nosuid` | Check the files; mount with `nosuid` |

## Agent: protection of the agent itself {#agent-self}

| Kind | What it means | What to do |
|---|---|---|
| `agent_offline` | The machine has not reported; raised by the server | Check that it is on, reachable and the agent runs |
| `agent_self_integrity` | Files of the agent changed outside the package manager | Treat as tampering; reinstall after examining |
| `agent_self_tamper` | The agent is traced, has foreign code loaded, or another program read its token | Examine the machine and change the token |
| `agent_log_integrity` | Login or audit logs were cut or removed, or logging stopped | Assume tracks are being covered; examine |
| `agent_audit_log` | The agent's record of its own reactions was altered | Examine the machine |
| `agent_audit_writing` | auditd runs but writes nothing | Check the disk space and auditd |
| `agent_decoy_watch` | The audit watch of the decoy file cannot be set | Add the rule to the audit rules |
| `agent_self_config`, `agent_self_config_copies` | The configuration changed, has wrong rights or settings, or copies with the token are readable | Verify the change; fix rights; delete copies |
| `agent_self_unit`, `reporter_self_unit` | The systemd unit lost some protection | Remove your overrides or reinstall |
| `agent_self_restart` | The agent did not stop cleanly, or was stopped by hand | Find out who or what stopped it |
| `agent_self_admin` | A remote session comes from an address the login ban does not protect | Add the network to the protected ones |
| `agent_package_rights` | A Sentinel package could not give its service what it needs | Correct the cause and reinstall |
| `agent_root_helper` | A check does not run or covers only part of the machine | Read `journalctl -u 'sentinel-agent-root@*'` |
| `agent_check_breaker` | Checks are paused after failing or running too long | See the agent's log |
| `agent_cycle_monitor` | A round of checks takes too long | Find the slow check |
| `agent_state_file` | The state file could not be read; baselines started again | Remember that older changes are not reported |
| `agent_transport_security` | The connection to the server is not protected | Use HTTPS with verification |
| `agent_server_route` | The first route to the server does not work | Repair it; a spare route is in use |
| `agent_clock` | The machine's clock differs from the server's | Fix time synchronization |
| `agent_event_loss` | Events were dropped while the server was unreachable | Check what happened in that time yourself |
| `agent_upgrade` | Checks failed in the first round after an upgrade | See which ones in the finding |
| `agent_reaction_pending` | A reaction of the agent waits for approval; raised by the server | Approve or reject it |
| `agent_test` | A test event sent by hand (`--test`) | Close it |

## Overwatch: infrastructure servers {#overwatch}

| Kind | What it means | What to do |
|---|---|---|
| `overwatch_slurm_uzly_*` | Cluster nodes are down or drained, one finding per reason | Repair or return the nodes |
| `overwatch_slurm_unreachable`, `overwatch_slurm_slurmctld` | The job scheduler does not answer | Check the controller service |
| `overwatch_slurm_ulohy_*` | Job errors in the controller log | Read the log and check the node |
| `overwatch_ib_*` | An InfiniBand port is not active, or none is | Check the cable, port and switch |
| `overwatch_system_sssd` | `sssd` is not running | Start it; logins depend on it |
| `overwatch_system_jednotka_*` | A systemd unit failed | Read its journal |
| `overwatch_check_*` | An Overwatch check itself fails; its findings stay open | Fix what the message says |
| `overwatch_ai_root` | An AI agent runs as root | Stop it and talk to the person |

## Network sensor and Alert {#network-and-alert}

| Kind | What it means | What to do |
|---|---|---|
| `aegis_ids` | A severe intrusion alert in network traffic | Look at the inside device; was it blocked? |
| `aegis_sensor` | The sensor is silent, Suricata does not run, or it sees no traffic | Repair the sensor; you are not protected meanwhile |
| `fail2ban_honeypot`, `fail2ban` | Somebody hit a trap, or an address was banned | Usually nothing |
| `sentinel_alert_decoy` | The key from a decoy file was used | Treat that host as read by an attacker |
| `sentinel_alert_maze` | An attacker plays the decoy game | Nothing; watch what they try |
| `service_monitor` | A service watched by Alert is down | Look at the service |
| `port_security` | A new device in the local network, or one went offline or came back | Name the device or find whose it is |
| `sentinel_alert_honeypot_watch` | The honeypot is unusually silent or cannot deliver events | Check the honeypot service |
| `sentinel_alert_router_watch` | Alert cannot block on the router | Check the key, the login and the router |
| `sentinel_alert_router_pull`, `sentinel_alert_router_full` | The router stopped fetching the block list, or the list is too long | Check the script on the router and the limit |
| `sentinel_alert_geoip_db` | GeoIP databases are missing or old | Update them |
| `sentinel_alert_backup` | The backup of Alert was not written or cannot be restored | Fix it and make a new one |

## Sentinel Proxy {#proxy}

Details in [findings of the proxy](../components/proxy.md#findings).

| Kind | What it means | What to do |
|---|---|---|
| `proxy_queue` | Reports wait in the proxy | Check the connection to the server |
| `proxy_loss` | Something was lost, refused or damaged in the last 24 hours | Read the numbers; check the machines concerned |
| `proxy_server` | The server was unreachable from the proxy | Check the network and the server |
| `proxy_certificate` | A certificate of the proxy or the server ends soon | Renew it |
| `proxy_refused` | The proxy refused requests (unsigned, over a limit, too big) | Find the sender |
| `proxy_late_critical` | Critical findings arrived late after an outage and were not repeated | Check the machine; nothing was opened for them |

## Security Center {#security-center}

See [Security Center](../admin/security-center.md).

| Kind | What it means | What to do |
|---|---|---|
| `seccenter`: uid0, no_pw, empty_ssh | A second UID 0 account, an empty password, or SSH accepting empty passwords | Fix at once |
| `seccenter`: root_ssh, pw_ssh | SSH allows root or anyone to log in with a password | Use keys |
| `seccenter`: eol, eol_soon | The operating system is, or soon will be, without fixes | Plan an upgrade |
| `seccenter`: kev, critical_cve | Exploited or critical vulnerabilities with a fix available | Update, exploited ones first |
| `seccenter`: no_firewall, no_fail2ban | No firewall is in force, or fail2ban is not running | Turn it on |

## Predictions and metrics {#trends}

| Kind | What it means | What to do |
|---|---|---|
| `hw_trend` | A disk will fill or wear out, or its error counters grow | Act before the date given |
| `sensor_trend` | A sensor value heads out of its usual range | Check the cause |
| `telemetry_anomaly` | A metric is far from its usual value | Look at the chart; ignore if expected |
| `telemetry_alert`, `agent_threshold` | A metric crossed a limit set by you | React, or change the rule |

## Logs, checks and other systems {#sources}

| Kind | What it means | What to do |
|---|---|---|
| `system_detector` | Out of memory, kernel panic or another error in a system log | Read the line and check the machine |
| `services_detector` | A service is listed as failed in a log | Repair the service |
| `custom_pattern` | A line matched your own pattern | What your pattern is meant for |
| `syslog_*` | A message received by syslog | Read it at the sender |
| `grafana_*`, `am_*`, `zabbix_*`, `inbound_webhook` | An alert from Grafana, Alertmanager, Zabbix or a webhook | Handle it in the source system; other webhooks may use their own name |
| `heartbeat_monitor`, `ssl_expiry_check` | A watched address does not answer, or its certificate ends soon | Check the service; renew the certificate |
| `dns_monitor` | A domain does not resolve or its record changed | Confirm a planned change; otherwise investigate |
| `ssh_update_check`, `ssh_host_key` | Updates found over SSH, or the host key differs so the check does not run | Update; verify the key before accepting it |
| `auto_remediation` | An automatic repair failed | Repair by hand |
| `root_login` | Root login from an unknown key or address | Verify who it was |
| `file_integrity_monitor` | A file watched by the server changed, vanished or returned | Verify the change |
| `sentinel_api_watch` | Somebody touched a trap address or credential of the Sentinel API | Find the source and block it |

## Health of Sentinel {#sentinel-health}

These belong to the server itself ("Sentinel self-check"); the message carries the name in brackets or describes the detector. See [self-check](../admin/self-check.md).

| Kind | What it means | What to do |
|---|---|---|
| `disk_low`, `db_large`, `wal_large` | Little disk space, or a large database or its log | Free space; check retention |
| `db_integrity`, `audit_chain` | The database or the audit chain is damaged | Stop changes, restore or investigate |
| `backup_old`, `backup_unverified`, `backup_failed`, `backup_plain` | Backups are old, do not verify, fail or are not encrypted | Fix the backup; set a public key |
| `vuln_data_old`, `vuln_no_data` | Vulnerability data are old or missing for some machines | Check the download |
| `webhooks_failing`, `notify_app_down`, `notify_app_phones` | Messages do not get out, or paired phones are unknown | Check the receiver; pair again |
| `ai_gateway_down` | The AI gateway does not answer | Check the gateway |
| `cert_expiring` | The web certificate ends soon | Renew it |
| `process_memory`, `process_threads`, `process_cpu`, `queue_stuck` | Sentinel uses too much, or its tasks are stuck | Read its log; restart if needed |
| `restart_loop`, `runs_as_root` | Sentinel restarts often, or a component runs as root | Find the cause; return to its own account |
| `config_not_loaded`, `log_unread` | The configuration or a log could not be processed | Fix the error named |
| `fim_unreadable` | Watched files cannot be read | Give read rights or remove them |
| `agent_pending`, `agents_unsigned` | New machines wait for approval, or machines do not sign requests | Approve only known ones; turn signing on |
| `admins_no_2fa`, `phone_keys_unused` | Administrators without a second factor, or unused phone keys | Turn on TOTP; delete old keys |
| `duty_config`, `duty_old`, `duty_people` | The duty roster is wrong, stale or lacks people | Fix the roster |
| `detectors_missing` | Detectors from the configuration did not load | Install them or fix the configuration |
| `detector_failing`, `bad_ok_match` | A detector keeps failing, or its success pattern is unusable | Fix the detector or the pattern |
| `stale_input` | A log a detector reads has stopped bringing data | Repair the data source |

## Insecure installation {#installation}

Also self-checks of the server, see [self-check](../admin/self-check.md).

| Kind | What it means | What to do |
|---|---|---|
| `weak_secret_key`, `initial_password`, `plaintext_password` | An unsafe secret key, the first password still set, or a password stored in plain text | Change them |
| `plain_http`, `ldap_plain` | The web or LDAP runs without encryption | Turn on TLS |
| `config_readable`, `secret_files`, `data_dir_open` | Other users can read the configuration, secrets or data | Tighten the rights |
