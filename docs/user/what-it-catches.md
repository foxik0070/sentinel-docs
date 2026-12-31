# What it catches and what happens then

For each attack or fault: which part sees it, what happens by itself, and what is left for a person. For the parts themselves see [Components](../components/index.md).

!!! info "How to read “by itself”"
    Sentinel always opens a finding and sends notifications by your settings. The column says what happens **besides** that. *Optional* means that it does nothing until you switch it on; most reactions start as a dry run, which only writes down what would have been done. See [Automatic Response](../components/auto-response.md).

## Attacks

| What happens | Who sees it | By itself | What a person does |
|---|---|---|---|
| Somebody guesses passwords over SSH | agent (`security.auth_failures`) | optional: the address is banned in fail2ban of that machine (`auth_failures_ban`) | check that none of the attempts got in; close the finding, a ban finding never closes alone |
| Somebody connects to a [trap](../admin/traps.md) from the internet | Alert (honeypot) | optional (`[mikrotik] auto_block`, home mode): blocked on the router after 3 hits within 24 hours | usually nothing |
| Traffic from an address on a public list of attackers | Aegis | the address is blocked on the router or on the bridge of the sensor, once blocking is set up | nothing; unblock when it was somebody you know |
| A severe intrusion alert in network traffic | Aegis | the outside address is blocked, with [exceptions](../components/aegis.md#what-is-never-blocked-automatically); in doubtful cases it is only offered to a person | look at the device inside: did it answer, is it up to date |
| A decoy file is read | agent, Overwatch | nothing | treat the account as compromised until you know who read it; it can be a backup or an antivirus |
| The key from the decoy file is used | Alert | nothing | the same, with the address it came from |
| `authorized_keys` or cron was changed | agent (`security.monitor_suspicious`) | evidence is collected; optional: the account is locked, its processes ended, its addresses banned | ask the owner of the account; if they do not know about it, keep it locked and examine the machine |
| Reverse shell, crypto mining, a program running from `/tmp` or from a deleted file | agent (`security.monitor_suspicious`) | nothing | disconnect the machine, keep it running for the examination |
| Rootkit through `/etc/ld.so.preload`, another account with UID 0, a SUID file in a temporary directory | agent (`security.monitor_suspicious`) | nothing | the same; rebuild the machine if it is confirmed |
| A web shell in the web directories | agent (`security.monitor_web_roots`) | nothing | remove the script, find how it got there, change the passwords the site uses |
| A new listening port, a new member of a privileged group, a connection to a port typical of reverse shells | agent (`monitor_ports`, `monitor_priv_groups`, `monitor_outbound`) | nothing | was it a planned change? if not, find the program or the person |
| Root logs in | agent (`security.monitor_root_logins`) | nothing | check that it was one of you |
| The files of the agent or system logs were altered | agent (self-protection) | nothing | somebody may be covering tracks: compare with the time of an upgrade, then examine the machine |
| An AI tool runs where it is forbidden | agent (`ai.monitor_sessions`) | optional: the process is ended (`ai_processes`) | talk to the user |
| A package with a known vulnerability is installed | Sentinel, from the package list of the agent (`checks.inventory`) | nothing | update; start with those that are exploited, see [Vulnerabilities](../admin/vulnerabilities.md) |

## Faults

| What happens | Who sees it | By itself | What a person does |
|---|---|---|---|
| A disk is filling up | agent (`storage`); [predictions](predictions.md) say when it will be full | closes when there is space again | free space or make the disk bigger |
| A disk is wearing out, an array is degraded | agent (`storage.monitor_disk_health`, `monitor_wearout`, `monitor_raid`) | nothing | replace the disk, check the backups first |
| A service failed or keeps restarting | agent (`services`, `system.*`) | nothing; for findings of log detectors optional `systemctl restart` | read the journal of the service |
| A volume is not mounted or does not answer | agent (`mounts`) | for findings of log detectors optional `mount -a` | check the network and the storage server |
| Memory ran out and a process was killed | agent (`kernel.monitor_oom`) | nothing | find what took it; see the user load on the machine |
| Too hot, a fan stopped, on battery | agent (`temperature`, `hardware.*`) | nothing | check the cooling or the power |
| A machine fell silent | Sentinel, after 3 minutes | closes when the machine reports again | is it switched off, or only the agent or the network? |
| Security updates wait | agent (`security.check_system_updates`) | optional: Sentinel updates the machine, never reboots it | update, plan the reboot |
| A certificate is about to end | agent (`security.ssl_certs`) | nothing | renew it |
| A backup is old | agent (`backup.*`) | nothing | run it and try to restore something from it |
| A web page or service on the network does not answer | agent (`network.http_checks`), Alert (service checks) | closes when it answers again | look at the service |
| An unknown device appears on the network | Alert (LAN scanner) | nothing | name it, or find out whose it is |

## When the watching itself breaks

A watcher that is dead looks like a quiet day. Its silence is therefore a finding too.

| What broke | How you learn about it |
|---|---|
| Aegis sees no traffic, Suricata stopped, the sensor is silent | a high finding, [announced as critical](notifications.md#failures-announced-as-critical) |
| the honeypot is unusually quiet, or its events do not reach the database | a finding from Alert, see [Traps](../admin/traps.md#when-the-trap-itself-fails) |
| a log that a detector reads has stopped growing | a finding for that source |
| the notification service or a webhook does not answer | [self-check](../admin/self-check.md) of Sentinel |
| Sentinel Proxy is silent or lost reports | [its findings](../components/proxy.md#findings) |
| Sentinel itself is down | **nothing inside can tell you**; watch its address from another place |

## What it does not do

- It does not replace backups, updates or a firewall.
- It does not look into encrypted traffic. Aegis sees who talks to whom, and what is not encrypted.
- Most checks of the agent are **off** until you switch them on. The names in brackets are the switches under `checks:` in [its configuration](../components/agent.md#checks).
- A check that takes the first run as a baseline (files, SUID programs, ports) does not know that something bad was there already. Install the agent on a clean machine.
