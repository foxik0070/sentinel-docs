# Index of finding kinds

One row for each kind of finding. The kind is the name of the check or detector; the card shows its readable form, see [Findings](findings.md). A `*` stands for the rest of a name. For attacks and what happens by itself see [What it catches](what-it-catches.md).

Most findings close by themselves when the cause is gone. Some [wait for a person](../components/auto-response.md#security-findings-and-how-they-close): an attack that stopped has still happened.

## Agent: signs of an attack {#agent-attacks}

After the colon: which part of the check speaks.

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-agent_security_suspicious_activity"></a>`agent_security_suspicious_activity`: processes | A reverse shell, a miner or a program running from a temporary or deleted place | Cut the machine off the network, keep it running and examine it |
| `agent_security_suspicious_activity`: ld_preload | `/etc/ld.so.preload` is active (a possible rootkit) | Find who put the library there; rebuild the machine if confirmed |
| `agent_security_suspicious_activity`: uid0_accounts | An account other than root has UID 0 | Lock it and find out who made it |
| `agent_security_suspicious_activity`: suid_binaries, suid_baseline | A SUID program in a temporary directory, or a new SUID/SGID file since the first run | Check that a package installed it; otherwise treat the machine as compromised |
| `agent_security_suspicious_activity`: auth_failures | Failed `sudo` or `su` attempts | Ask the user; repeated attempts can be a taken-over account |
| `agent_security_suspicious_activity`: raw_sockets, promisc_interfaces | A process holds a raw socket, or an interface listens to all traffic | Find the program; allow it only when it is a known tool |
| `agent_security_suspicious_activity`: immutable_files | A file in a temporary or startup place cannot be changed (`chattr +i`) | Find out who protected it and why |
| `agent_security_suspicious_activity`: kernel_modules | A new kernel module was loaded | Verify it belongs to a planned change |
| <a id="k-agent_security_file_change"></a>`agent_security_file_change` | SSH keys, cron jobs or critical system files changed | Ask the owner; an unknown change means a compromise |
| <a id="k-agent_security_escalation"></a>`agent_security_escalation` | An account tries to get more rights than it should | Ask the user; lock the account if they do not know about it |
| <a id="k-agent_security_web_roots"></a>`agent_security_web_roots` | A new or changed script, or a web shell, in a web directory; also when the directories cannot be read | Remove the web shell and find how it got there; fix read rights |
| <a id="k-agent_security_outbound_monitor"></a>`agent_security_outbound_monitor` | A connection to a port typical of reverse shells or mining pools | Find the process and the destination |
| <a id="k-agent_security_auth_failures"></a>`agent_security_auth_failures` | Repeated failed logins | Check that no attempt got in; restrict SSH |
| <a id="k-agent_security_auth_ban"></a>`agent_security_auth_ban` | Sources of password guessing were banned | Review and close by hand |
| <a id="k-agent_security_auth_ban_failed"></a>`agent_security_auth_ban_failed` | A ban did not go through | Check fail2ban and block the address yourself |
| <a id="k-agent_decoy_read"></a>`agent_decoy_read` | The decoy file was read (on a Proxmox host also one of a container) | Find who read it; backups and antivirus can do it too |

## Agent: logins, accounts and AI tools {#agent-access}

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-agent_security_root_monitor"></a>`agent_security_root_monitor` | Somebody is logged in as root over SSH | Check that it is one of you |
| <a id="k-agent_security_priv_groups"></a>`agent_security_priv_groups` | A new member of a group that gives rights like root | Confirm it was intended, otherwise remove it |
| <a id="k-agent_security_user_ssh_keys"></a>`agent_security_user_ssh_keys` | Users have SSH keys in home directories where keys are not allowed | Remove them or move them to the managed place |
| <a id="k-agent_ai_session_monitor"></a>`agent_ai_session_monitor` | AI agents run on the machine; a warning when under an account that is not approved | Talk to the user |
| <a id="k-agent_ai_response"></a>`agent_ai_response` | AI processes were ended, or would be in a dry run | Check the list and the mode of the reaction |
| <a id="k-agent_response_approved"></a>`agent_response_approved` | An approved reaction was carried out, or could not be | Check the result on the machine |
| <a id="k-agent_approval_key"></a>`agent_approval_key` | The key that verifies approved account locks is missing or wrong | Copy the public key from the server |

## Agent: network and configuration {#agent-network}

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-agent_network_port_security"></a>`agent_network_port_security` | A new listening port since the first run | Find the program; stop it if it is not planned |
| <a id="k-agent_netconfig_firewall"></a>`agent_netconfig_firewall` | Firewall rules changed | Compare with the planned change |
| <a id="k-agent_netconfig_routes"></a>`agent_netconfig_routes` | Routes or the default route changed | Verify the change, mainly of the default route |
| <a id="k-agent_netconfig_dns"></a>`agent_netconfig_dns` | DNS resolvers or their configuration changed | Verify it was not redirected |
| <a id="k-agent_netconfig_vpn"></a>`agent_netconfig_vpn` | A user's own VPN or tunnel exists | Ask the user; it bypasses network rules |
| <a id="k-agent_netfilter_monitor"></a>`agent_netfilter_monitor` | The connection tracking table is filling up | Find the source of connections or raise the limit |
| <a id="k-agent_network_reachability"></a>`agent_network_reachability` | A target or the gateway does not answer or is slow | Check the target and the link |
| <a id="k-agent_network_http_monitor"></a>`agent_network_http_monitor` | A web check fails, returns another code or is slow | Look at the service |
| <a id="k-agent_network_dns_monitor"></a>`agent_network_dns_monitor` | A test name cannot be resolved | Check the resolver and the network |
| <a id="k-agent_network_ip_monitor"></a>`agent_network_ip_monitor` | The primary IP address changed | Update what relies on the old address |
| <a id="k-agent_network_bandwidth_monitor"></a>`agent_network_bandwidth_monitor` | Traffic on an interface is over the limit | Find what sends so much |
| <a id="k-agent_network_mdns_monitor"></a>`agent_network_mdns_monitor` | Another device uses the same name (mDNS) | Rename one of them |

## Agent: hardware and storage {#agent-hardware}

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-agent_storage_capacity_monitor"></a>`agent_storage_capacity_monitor` | A volume is filling up (space or inodes) or does not answer | Free space, enlarge it or check the network mount |
| <a id="k-agent_mounts_monitor"></a>`agent_mounts_monitor` | A mount point is missing or hangs | Check the mount and the storage server |
| <a id="k-agent_raid_monitor"></a>`agent_raid_monitor` | A RAID array is degraded or rebuilding | Replace the failed disk |
| <a id="k-agent_disk_health_monitor"></a>`agent_disk_health_monitor` | SMART reports failure or bad sectors | Back up and replace the disk |
| <a id="k-agent_ssd_wearout_monitor"></a>`agent_ssd_wearout_monitor` | An SSD is near the end of its life | Plan the replacement |
| <a id="k-agent_filesystem_readonly_monitor"></a>`agent_filesystem_readonly_monitor` | A file system turned read-only | Check the disk or card, back up |
| <a id="k-agent_temperature_monitor"></a><a id="k-agent_fan_monitor"></a>`agent_temperature_monitor`, `agent_fan_monitor` | The processor is hot, or a fan stopped | Check the cooling |
| <a id="k-agent_rpi_power_monitor"></a>`agent_rpi_power_monitor` | Raspberry Pi reports low voltage or throttling | Check the power supply, cable and cooling |
| <a id="k-agent_ups_monitor"></a>`agent_ups_monitor` | The UPS runs on battery or is low | Restore mains power or shut down cleanly |

## Agent: system and services {#agent-system}

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-agent_services_monitor"></a>`agent_services_monitor` | A watched service is not running | Read its journal and start it |
| <a id="k-agent_systemd_global_monitor"></a>`agent_systemd_global_monitor` | Some systemd units failed | Read `systemctl --failed` and repair |
| <a id="k-agent_service_restarts"></a>`agent_service_restarts` | systemd keeps restarting a service | Find why it crashes |
| <a id="k-agent_containers"></a>`agent_containers` | A container has more rights than it needs | Remove the rights or add it to the allowed ones |
| <a id="k-agent_memory_monitor"></a>`agent_memory_monitor` | Memory or swap is nearly full | Find the consumer |
| <a id="k-agent_kernel_oom_monitor"></a>`agent_kernel_oom_monitor` | The kernel killed processes for lack of memory; info when this cannot be watched | Limit the hungry program or add memory |
| <a id="k-agent_kernel_io_monitor"></a>`agent_kernel_io_monitor` | Processes are stuck waiting for a disk | Check disks and network file systems |
| <a id="k-agent_process_zombie_monitor"></a>`agent_process_zombie_monitor` | Too many zombie processes | Restart the parent program |
| <a id="k-agent_kernel_taint_monitor"></a>`agent_kernel_taint_monitor` | The kernel is marked as tainted | Find the cause: a foreign module or an earlier error |
| <a id="k-agent_system_time_sync"></a>`agent_system_time_sync` | The clock is not synchronized | Fix NTP |
| <a id="k-agent_user_load"></a>`agent_user_load` | One user takes too much of a shared machine | Ask them to limit the load |

## Agent: updates, certificates and backups {#agent-maintenance}

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-agent_security_vulnerability_scan"></a>`agent_security_vulnerability_scan` | Updates, mainly security ones, are waiting | Install them |
| <a id="k-agent_package_repository"></a>`agent_package_repository` | A package repository cannot be read, so updates are not known | Fix the repository |
| <a id="k-agent_security_reboot_required"></a>`agent_security_reboot_required` | Installed fixes need a restart | Plan a reboot |
| <a id="k-agent_security_needrestart"></a>`agent_security_needrestart` | Services still use old libraries, or this cannot be checked | Restart the services |
| <a id="k-agent_security_unattended_upgrades"></a>`agent_security_unattended_upgrades` | Automatic updates fail or have not run for long | Check their log |
| <a id="k-agent_security_kernel_cve"></a>`agent_security_kernel_cve` | The kernel version is in a range with a known privilege escalation | Update the kernel |
| <a id="k-agent_security_package_integrity"></a>`agent_security_package_integrity` | Files of installed packages differ from the packages, or could not be checked | Explain each change; reinstall the package |
| <a id="k-agent_security_firewall_fail2ban"></a>`agent_security_firewall_fail2ban` | fail2ban bans unusually many addresses | Look who attacks and what is open |
| <a id="k-agent_ssl_cert_monitor"></a>`agent_ssl_cert_monitor` | A certificate ends soon or cannot be read | Renew it or fix the path |
| <a id="k-agent_backup_repos"></a>`agent_backup_repos` | A restic, borg or rsnapshot backup is old or missing | Run the backup and check it |
| <a id="k-agent_backup_pbs"></a><a id="k-agent_backup_pbs_access"></a>`agent_backup_pbs`, `agent_backup_pbs_access` | A Proxmox Backup Server backup is stale, or the check has no access | Run the backup or give the access |
| <a id="k-agent_security_network_suid"></a>`agent_security_network_suid` | SUID/SGID files on a network file system without `nosuid` | Check the files; mount with `nosuid` |

## Agent: protection of the agent itself {#agent-self}

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-agent_offline"></a>`agent_offline` | The machine has not reported; raised by the server | Check that it is on, reachable and the agent runs |
| <a id="k-agent_self_integrity"></a>`agent_self_integrity` | Files of the agent changed outside the package manager | Treat as tampering; reinstall after examining |
| <a id="k-agent_self_tamper"></a>`agent_self_tamper` | The agent is traced, has foreign code loaded, or another program read its token | Examine the machine and change the token |
| <a id="k-agent_log_integrity"></a>`agent_log_integrity` | Login or audit logs were cut or removed, or logging stopped | Assume tracks are being covered; examine |
| <a id="k-agent_audit_log"></a>`agent_audit_log` | The agent's record of its own reactions was altered | Examine the machine |
| <a id="k-agent_audit_writing"></a>`agent_audit_writing` | auditd runs but writes nothing | Check the disk space and auditd |
| <a id="k-agent_decoy_watch"></a>`agent_decoy_watch` | The audit watch of the decoy file cannot be set | Add the rule to the audit rules |
| <a id="k-agent_self_config"></a><a id="k-agent_self_config_copies"></a>`agent_self_config`, `agent_self_config_copies` | The configuration changed, has wrong rights or settings, or copies with the token are readable | Verify the change; fix rights; delete copies |
| <a id="k-agent_self_unit"></a><a id="k-reporter_self_unit"></a>`agent_self_unit`, `reporter_self_unit` | The systemd unit lost some protection | Remove your overrides or reinstall |
| <a id="k-agent_self_restart"></a>`agent_self_restart` | The agent did not stop cleanly, or was stopped by hand | Find out who or what stopped it |
| <a id="k-agent_self_admin"></a>`agent_self_admin` | A remote session comes from an address the login ban does not protect | Add the network to the protected ones |
| <a id="k-agent_package_rights"></a>`agent_package_rights` | A Sentinel package could not give its service what it needs | Correct the cause and reinstall |
| <a id="k-agent_root_helper"></a>`agent_root_helper` | A check does not run or covers only part of the machine | Read `journalctl -u 'sentinel-agent-root@*'` |
| <a id="k-agent_check_breaker"></a>`agent_check_breaker` | Checks are paused after failing or running too long | See the agent's log |
| <a id="k-agent_cycle_monitor"></a>`agent_cycle_monitor` | A round of checks takes too long | Find the slow check |
| <a id="k-agent_state_file"></a>`agent_state_file` | The state file could not be read; baselines started again | Remember that older changes are not reported |
| <a id="k-agent_transport_security"></a>`agent_transport_security` | The connection to the server is not protected | Use HTTPS with verification |
| <a id="k-agent_server_route"></a>`agent_server_route` | The first route to the server does not work | Repair it; a spare route is in use |
| <a id="k-agent_clock"></a>`agent_clock` | The machine's clock differs from the server's | Fix time synchronization |
| <a id="k-agent_event_loss"></a>`agent_event_loss` | Events were dropped while the server was unreachable | Check what happened in that time yourself |
| <a id="k-agent_upgrade"></a>`agent_upgrade` | Checks failed in the first round after an upgrade | See which ones in the finding |
| <a id="k-agent_reaction_pending"></a>`agent_reaction_pending` | A reaction of the agent waits for approval; raised by the server | Approve or reject it |
| <a id="k-agent_test"></a>`agent_test` | A test event sent by hand (`--test`) | Close it |

## Overwatch: infrastructure servers {#overwatch}

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-overwatch_slurm_uzly_*"></a>`overwatch_slurm_uzly_*` | Cluster nodes are down or drained, one finding per reason | Repair or return the nodes |
| <a id="k-overwatch_slurm_unreachable"></a><a id="k-overwatch_slurm_slurmctld"></a>`overwatch_slurm_unreachable`, `overwatch_slurm_slurmctld` | The job scheduler does not answer | Check the controller service |
| <a id="k-overwatch_slurm_ulohy_*"></a>`overwatch_slurm_ulohy_*` | Job errors in the controller log | Read the log and check the node |
| <a id="k-overwatch_ib_*"></a>`overwatch_ib_*` | An InfiniBand port is not active, or none is | Check the cable, port and switch |
| <a id="k-overwatch_system_sssd"></a>`overwatch_system_sssd` | `sssd` is not running | Start it; logins depend on it |
| <a id="k-overwatch_system_jednotka_*"></a>`overwatch_system_jednotka_*` | A systemd unit failed | Read its journal |
| <a id="k-overwatch_check_*"></a>`overwatch_check_*` | An Overwatch check itself fails; its findings stay open | Fix what the message says |
| <a id="k-overwatch_ai_root"></a>`overwatch_ai_root` | An AI agent runs as root | Stop it and talk to the person |

## Network sensor and Alert {#network-and-alert}

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-aegis_ids"></a>`aegis_ids` | A severe intrusion alert in network traffic | Look at the inside device; was it blocked? |
| <a id="k-aegis_sensor"></a>`aegis_sensor` | The sensor is silent, Suricata does not run, or it sees no traffic | Repair the sensor; you are not protected meanwhile |
| <a id="k-fail2ban_honeypot"></a><a id="k-fail2ban"></a>`fail2ban_honeypot`, `fail2ban` | Somebody hit a trap, or an address was banned | Usually nothing |
| <a id="k-sentinel_alert_decoy"></a>`sentinel_alert_decoy` | The key from a decoy file was used | Treat that host as read by an attacker |
| <a id="k-sentinel_alert_maze"></a>`sentinel_alert_maze` | An attacker plays the decoy game | Nothing; watch what they try |
| <a id="k-service_monitor"></a>`service_monitor` | A service watched by Alert is down | Look at the service |
| <a id="k-port_security"></a>`port_security` | A new device in the local network, or one went offline or came back | Name the device or find whose it is |
| <a id="k-sentinel_alert_honeypot_watch"></a>`sentinel_alert_honeypot_watch` | The honeypot is unusually silent or cannot deliver events | Check the honeypot service |
| <a id="k-sentinel_alert_router_watch"></a>`sentinel_alert_router_watch` | Alert cannot block on the router | Check the key, the login and the router |
| <a id="k-sentinel_alert_router_pull"></a><a id="k-sentinel_alert_router_full"></a>`sentinel_alert_router_pull`, `sentinel_alert_router_full` | The router stopped fetching the block list, or the list is too long | Check the script on the router and the limit |
| <a id="k-sentinel_alert_geoip_db"></a>`sentinel_alert_geoip_db` | GeoIP databases are missing or old | Update them |
| <a id="k-sentinel_alert_backup"></a>`sentinel_alert_backup` | The backup of Alert was not written or cannot be restored | Fix it and make a new one |

## Sentinel Proxy {#proxy}

Details in [findings of the proxy](../components/proxy.md#findings).

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-proxy_queue"></a>`proxy_queue` | Reports wait in the proxy | Check the connection to the server |
| <a id="k-proxy_loss"></a>`proxy_loss` | Something was lost, refused or damaged in the last 24 hours | Read the numbers; check the machines concerned |
| <a id="k-proxy_server"></a>`proxy_server` | The server was unreachable from the proxy | Check the network and the server |
| <a id="k-proxy_certificate"></a>`proxy_certificate` | A certificate of the proxy or the server ends soon | Renew it |
| <a id="k-proxy_refused"></a>`proxy_refused` | The proxy refused requests (unsigned, over a limit, too big) | Find the sender |
| <a id="k-proxy_late_critical"></a>`proxy_late_critical` | Critical findings arrived late after an outage and were not repeated | Check the machine; nothing was opened for them |

## Security Center {#security-center}

See [Security Center](../admin/security-center.md).

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-seccenter"></a>`seccenter`: uid0, no_pw, empty_ssh | A second UID 0 account, an empty password, or SSH accepting empty passwords | Fix at once |
| `seccenter`: root_ssh, pw_ssh | SSH allows root or anyone to log in with a password | Use keys |
| `seccenter`: eol, eol_soon | The operating system is, or soon will be, without fixes | Plan an upgrade |
| `seccenter`: kev, critical_cve | Exploited or critical vulnerabilities with a fix available | Update, exploited ones first |
| `seccenter`: no_firewall, no_fail2ban | No firewall is in force, or fail2ban is not running | Turn it on |

## Predictions and metrics {#trends}

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-hw_trend"></a>`hw_trend` | A disk will fill or wear out, or its error counters grow | Act before the date given |
| <a id="k-sensor_trend"></a>`sensor_trend` | A sensor value heads out of its usual range | Check the cause |
| <a id="k-telemetry_anomaly"></a>`telemetry_anomaly` | A metric is far from its usual value | Look at the chart; ignore if expected |
| <a id="k-telemetry_alert"></a><a id="k-agent_threshold"></a>`telemetry_alert`, `agent_threshold` | A metric crossed a limit set by you | React, or change the rule |

## Logs, checks and other systems {#sources}

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-system_detector"></a>`system_detector` | Out of memory, kernel panic or another error in a system log | Read the line and check the machine |
| <a id="k-services_detector"></a>`services_detector` | A service is listed as failed in a log | Repair the service |
| <a id="k-custom_pattern"></a>`custom_pattern` | A line matched your own pattern | What your pattern is meant for |
| <a id="k-syslog_*"></a>`syslog_*` | A message received by syslog | Read it at the sender |
| <a id="k-grafana_*"></a><a id="k-am_*"></a><a id="k-zabbix_*"></a><a id="k-inbound_webhook"></a>`grafana_*`, `am_*`, `zabbix_*`, `inbound_webhook` | An alert from Grafana, Alertmanager, Zabbix or a webhook | Handle it in the source system; other webhooks may use their own name |
| <a id="k-heartbeat_monitor"></a><a id="k-ssl_expiry_check"></a>`heartbeat_monitor`, `ssl_expiry_check` | A watched address does not answer, or its certificate ends soon | Check the service; renew the certificate |
| <a id="k-dns_monitor"></a>`dns_monitor` | A domain does not resolve or its record changed | Confirm a planned change; otherwise investigate |
| <a id="k-ssh_update_check"></a><a id="k-ssh_host_key"></a>`ssh_update_check`, `ssh_host_key` | Updates found over SSH, or the host key differs so the check does not run | Update; verify the key before accepting it |
| <a id="k-auto_remediation"></a>`auto_remediation` | An automatic repair failed | Repair by hand |
| <a id="k-root_login"></a>`root_login` | Root login from an unknown key or address | Verify who it was |
| <a id="k-file_integrity_monitor"></a>`file_integrity_monitor` | A file watched by the server changed, vanished or returned | Verify the change |
| <a id="k-sentinel_api_watch"></a>`sentinel_api_watch` | Somebody touched a trap address or credential of the Sentinel API | Find the source and block it |

## Health of Sentinel {#sentinel-health}

These belong to the server itself ("Sentinel self-check"); the message carries the name in brackets or describes the detector. See [self-check](../admin/self-check.md).

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-disk_low"></a><a id="k-db_large"></a><a id="k-wal_large"></a>`disk_low`, `db_large`, `wal_large` | Little disk space, or a large database or its log | Free space; check retention |
| <a id="k-db_integrity"></a><a id="k-audit_chain"></a>`db_integrity`, `audit_chain` | The database or the audit chain is damaged | Stop changes, restore or investigate |
| <a id="k-backup_old"></a><a id="k-backup_unverified"></a><a id="k-backup_failed"></a><a id="k-backup_plain"></a>`backup_old`, `backup_unverified`, `backup_failed`, `backup_plain` | Backups are old, do not verify, fail or are not encrypted | Fix the backup; set a public key |
| <a id="k-vuln_data_old"></a><a id="k-vuln_no_data"></a>`vuln_data_old`, `vuln_no_data` | Vulnerability data are old or missing for some machines | Check the download |
| <a id="k-webhooks_failing"></a><a id="k-notify_app_down"></a><a id="k-notify_app_phones"></a>`webhooks_failing`, `notify_app_down`, `notify_app_phones` | Messages do not get out, or paired phones are unknown | Check the receiver; pair again |
| <a id="k-ai_gateway_down"></a>`ai_gateway_down` | The AI gateway does not answer | Check the gateway |
| <a id="k-cert_expiring"></a>`cert_expiring` | The web certificate ends soon | Renew it |
| <a id="k-process_memory"></a><a id="k-process_threads"></a><a id="k-process_cpu"></a><a id="k-queue_stuck"></a>`process_memory`, `process_threads`, `process_cpu`, `queue_stuck` | Sentinel uses too much, or its tasks are stuck | Read its log; restart if needed |
| <a id="k-restart_loop"></a><a id="k-runs_as_root"></a>`restart_loop`, `runs_as_root` | Sentinel restarts often, or a component runs as root | Find the cause; return to its own account |
| <a id="k-config_not_loaded"></a><a id="k-log_unread"></a>`config_not_loaded`, `log_unread` | The configuration or a log could not be processed | Fix the error named |
| <a id="k-fim_unreadable"></a>`fim_unreadable` | Watched files cannot be read | Give read rights or remove them |
| <a id="k-agent_pending"></a><a id="k-agents_unsigned"></a>`agent_pending`, `agents_unsigned` | New machines wait for approval, or machines do not sign requests | Approve only known ones; turn signing on |
| <a id="k-admins_no_2fa"></a><a id="k-phone_keys_unused"></a>`admins_no_2fa`, `phone_keys_unused` | Administrators without a second factor, or unused phone keys | Turn on TOTP; delete old keys |
| <a id="k-duty_config"></a><a id="k-duty_old"></a><a id="k-duty_people"></a>`duty_config`, `duty_old`, `duty_people` | The duty roster is wrong, stale or lacks people | Fix the roster |
| <a id="k-detectors_missing"></a>`detectors_missing` | Detectors from the configuration did not load | Install them or fix the configuration |
| <a id="k-detector_failing"></a><a id="k-bad_ok_match"></a>`detector_failing`, `bad_ok_match` | A detector keeps failing, or its success pattern is unusable | Fix the detector or the pattern |
| <a id="k-stale_input"></a>`stale_input` | A log a detector reads has stopped bringing data | Repair the data source |

## Insecure installation {#installation}

Also self-checks of the server, see [self-check](../admin/self-check.md).

| Kind | What it means | What to do |
|---|---|---|
| <a id="k-weak_secret_key"></a><a id="k-initial_password"></a><a id="k-plaintext_password"></a>`weak_secret_key`, `initial_password`, `plaintext_password` | An unsafe secret key, the first password still set, or a password stored in plain text | Change them |
| <a id="k-plain_http"></a><a id="k-ldap_plain"></a>`plain_http`, `ldap_plain` | The web or LDAP runs without encryption | Turn on TLS |
| <a id="k-config_readable"></a><a id="k-secret_files"></a><a id="k-data_dir_open"></a>`config_readable`, `secret_files`, `data_dir_open` | Other users can read the configuration, secrets or data | Tighten the rights |
