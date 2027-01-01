# Change history

## 2027.01.001

### Changes

- Sentinel 2027.01.001: new menu paths (Devices, Administration), the clients in the Devices window; What's New of the 2027.01 components (CS+EN).
- The test of What's New reads versions of 2027.
- Sentinel 2027.01.001: settings of an Aegis sensor from Sentinel and removing a sensor, required second factor, `/healthz`, bulk snooze, `failures` of `heartbeat_urls` (CS+EN).
- New pages (CS+EN): the first hour, safe defaults and what is off, Sentinel Overwatch.
- Application: the Wear OS watch and its installation. Maintenance: going back to the previous version.
- What's new: Sentinel 205 and 206 and the components released with them.
- Index of findings: every kind has an anchor (`k-<kind>`) that can be linked to.
- Test: "What's new" names the version of every component of the superproject; the index anchors.

## 2026.12.109

### Changes

- Automatic response: what `lock_shell` does not stop, and how to shut an account out (CS+EN).

## 2026.12.108

### Changes

- Pages checked against the released code of the components and corrected (CS+EN): menu paths, Python 3.11 for the server
  (Ubuntu 24.04), when an account is locked, check count and port baseline of the agent, the console page rewritten for the current interface, gateway exit code and limits, Aegis deployment, app
  self-update, developer pages.
- Sentinel Alert 2026.12.098: the web maze is released; the lure and the richer decoy game, fake graphics cards, the
  trap evaluation page and their settings (`web_maze`, `web_maze_hold`, `lure`, `fake_gpu`, `notice_since`) (CS+EN).
- Sentinel Commander 2026.12.204, app 2026.12.015 and Sentinel Dashboard 2026.12.005: the window "Displays", confirming actions
  with the key of a phone, administration from the app, the new API routes and editing a maintenance window (CS+EN).

## 2026.12.107

### Fixes

- Outage page: the advice for a database that cannot be opened gives the data to the user `sentinel-commander`, not `sentinel`.
### Changes

- Sentinel Commander 2026.12.203: the missing API routes, `inbound_webhook.require_signed`, the run status "simulated", adding a
  wall display (QR code and code, "Add a display", the app), the window "Status", the Android TV application (CS+EN).
- Statistics of the notification transfers for the superadmin (Sentinel Commander 2026.12.203, sentinel-notify 2026.12.004):
  what is counted, how long it is kept, and that Sentinel now learns counts and times about its phones (CS+EN).

## 2026.12.106

### Changes

- What's new for Sentinel Commander 201 and 202, agent 128, Alert 095, Aegis 020, gateway 023, notify 003 and Overwatch 021, with what to check before upgrading (CS+EN).
- Passkeys, the key of a wall display and `GET /api/display`, planned changes, the tab Add-ons, reload of the agent and of Aegis, hashed keys and the `Host` check of the AI gateway, the MISP note of Alert (CS+EN).
- Securing the installation: a table of what somebody who controls one component can and cannot do.
- Pairing of a wall display with its QR code: the setting `dashboard`, the page `/dashboard/approve`, what the QR code holds (CS+EN).
- The short page about the SBOM button is part of the Vulnerabilities page.
- The drawings are lossless WebP instead of PNG, about half the size.
- `mkdocs.yml` no longer carries the settings of the removed web page (external favicon and fonts, rating, placeholder
  repository address, minify and page dates).
- A test parses the YAML and INI samples of the pages.
- New pages Sentinel Dashboard (installed from the package repository, with a small Android TV application not tried on a television yet) and, marked as not released, Sentinel Beacon and the web maze of Alert (CS+EN).

## 2026.12.105

### Changes

- What's new for the next release of all components, with what to check before upgrading; the new settings on the pages of the components (CS+EN).
- Troubleshooting and Host setup in Czech.
- New page Index of findings: what a finding means and what to do (CS+EN).
- Screenshots of the overview, a finding and the notifications; a table of compatibility of versions.
- Releases before 2026-12-27 moved from What's new to an archive.
- Troubleshooting is written anew for the current version: no advice of old releases, no deleting of the database or killing whatever holds a port, a safe way out when the second factor is lost.
- Proxy: installation without a package, as long as there is no package.
- Tests of the internal links and anchors that need only Python; the tests run in CI.
- New page After a compromise: what to revoke or change and where (CS+EN).
- API reference: the missing endpoints (approval of machines, audit, backups, personal data, sessions, Security Center, CVEs, single sign-on, cluster summary); configuration: the missing keys (CS+EN).
- Tests: same shape of both languages, only syntax the built-in viewer renders, only example addresses and hosts, API reference and configuration keys against the source of the server when it is at hand.
- Changes of the second batch of all components in What's new and on their pages; every setting of the server's sample configuration is described, and the 26 hours of `auto_resolve_hours` (CS+EN).

### Fixes

- Host setup: the sudoers line allowed `/bin/mount` with any arguments, which gives root; only the listing and `mount -a` are allowed.
- The status page `/status` and `/status.json` was removed in 2026.12.105 of the server; the pages use `/api/v1/status`.
- Offline agent: the check of the connection no longer advises `curl -k` over plain HTTP.

## 2026.12.104

### Changes

- New chapters: How it works (the way of one finding), What it catches and what happens then (attacks and faults, what happens by itself, what a person does), Traps (honeypot, maze, decoy file and how to test them safely) (CS+EN).
- Application on the phone: the modes "Connected" and "notifications only", what works outside the network, more Sentinels, the Alert tab (CS+EN).
- Notification service: what its operator can and cannot see, the reverse proxy step by step, removal, more troubleshooting (CS+EN).
- Sentinel 198: limits of users and the new window of users, a new page about messages between people, notifications of messages for operators and viewers, the Home Assistant servers they may use, the API of messages and limits, `notify_ha_hosts`, the category "Sentinel itself", what the self-check adds, phones after restoring a backup; upgrades only over `sentinel-update` in Host Setup; the old live chat is gone from the pages (CS+EN).
- What's new: agent 125, Alert 091 (CS+EN).
- Sentinel 198: what Aegis blocks by itself, reminder of the second factor, keys of phones, root logins over SSH and the learned ones, webhooks (CS+EN).
- Backups: encryption for a public key, what is and is not in a backup, checking it, a step-by-step restore on an empty machine, for Sentinel and Alert (CS+EN).

### Fixes

- The package repository keeps the last three versions of a component; the pages said that nothing is ever removed.
- Alert: without a login nobody sees anything, not even the globe; the database is for administrators only.
- Installation: the configuration of the server is readable by its service account; the old commands left it readable by root only.
- Honeypot: what raises the severity of a hit, and that connections from private addresses are not recorded.

## 2026.12.103

### Changes

- New page about Sentinel Proxy (in development): first installation as a worked example with what you should see after every step, renewal of a Let's Encrypt certificate, a self-signed Sentinel, the way back, settings, what happens in an outage, its findings; routes of the agent to the server (CS+EN).
- New page about the duty of the day, and a new page about the notification service sentinel-notify (CS+EN).
- The page about the application on the phone is written anew for version 008: installing the signed APK and checking its signature, the Alert tab, the widget, duties, the lock, pairing from a picture, what runs in the background (CS+EN).
- Notifications: all ways (application on the phone, Home Assistant, e-mail, ntfy, own Teams chat, webhook), adding a phone, hosts in the internal network (CS+EN).
- Findings taken apart for reading, machines waiting for approval, who is on duty (CS+EN).
- Alert: pausing a service, reports across a restart, the globe and the numbers for the phone (CS+EN).
- API keys in records and what they cannot change (CS+EN).
- API, database, self-check and configuration: what Sentinel 196 adds. What's new: Sentinel 196, Alert 090, notify 001, app 008 (CS+EN).

### Fixes

- The pages said that a finding shows its whole message on the card and that a new machine is approved by a check mark.
- The page about the application described tabs and a background mode that no longer exist.

## 2026.12.102

### Changes

- The new interface of Sentinel Commander: overview, header and menu, finding detail, Security Center page, ways of notifications, dialogs (CS+EN).

### Fixes

- Critical messages are sent in quiet hours too; the page said they can be turned off.

## 2026.12.101

### Changes

- Alert: the DB-IP city database refreshes itself, and the attribution is under the globe (CS+EN).

## 2026.12.100

### Changes

- Known deployments (`deployment_logins`): fewer messages about changes of system files (CS+EN).

## 2026.12.099

### Changes

- Alert: the provider database refreshes itself. Where a package installation stores the knowledge base and an uploaded SSH key (CS+EN).
- Agent: a change of a critical file made by Ansible is reported; the pages said it was not (CS+EN).

## 2026.12.098

### Changes

- The Blacklist window and the address audit: reasons, search, export, what is sent to which outside service (CS+EN).
- Failures announced as critical, messages waiting for delivery, the finding about a component that runs as root (CS+EN).
- Aegis: confirming a new sensor, findings about a silent or blind sensor, what is never blocked automatically (CS+EN).
- AI gateway: `external` and `--check-config`. What's new: Sentinel 189, agent 120, Alert 085 and the other components (CS+EN).

### Improvements

- Detectors: silent sources, `snapshot_logs` and `snapshot_settle_seconds` with examples (CS+EN).
- Agent: the intrusion checks and `promisc_allowed`, with their limits (CS+EN).
- Alert: the free provider database has to be refreshed by hand; `totp_ldap` (CS+EN).

### Fixes

- Outdated statements: which backend errors move on to the next backend, repeated sending of messages, data of an unconfirmed sensor, the size of the router's list, the name of the Devices window (CS+EN).

## 2026.12.097

### Changes

- MQTT over TLS, two-factor codes accepted once, `suspicious_ignore` and `zombie_cycles` of the agent, repeated bans, What's new (CS+EN).

### Improvements

- How releases and their notes are published; the documentation is built into Sentinel Commander (CS+EN).

### Fixes

- Security Center and machines without a current posture; package name and firewall sample path in the hardening guide (CS+EN).

## 2026.12.096

- Sentinel 185: `low_impact_services` in Autofix (CS+EN).

## 2026.12.095

- Alert 081: short blocks and `short_block_seconds`, what the blocklist feed and IOC export leave out; LDAP accounts need an assigned role (`default_role`, `role_request_contact`) (CS+EN).
- Agent 116: no address is banned from a log file; AI processes are recognised by the program (CS+EN).
- Sentinel 184: AI sessions API needs admin or `read:root`, limits of sensor and cluster status ingest, backup download (CS+EN).
- Examples and measurement notes use neutral values and leave out the particular installations (CS+EN).
- What's new: Sentinel 184, agent 116, Alert 081, AI gateway 018, Overwatch 017 (CS+EN).

## 2026.12.094

- Backups (Sentinel 184): config and keys are in the archive by default, same-disk warning, restoring them by hand (the approval signing key goes to the data directory); an archive is downloaded by a signed-in person only (CS+EN).
- Auto-response (Sentinel 184): approvals of ending AI sessions are signed and verified by the root helper; one account per proposal (CS+EN).
- Upgrading from the package `sentinel` (Sentinel 184): sudoers and polkit rules naming the user `sentinel` are listed to be checked; unit paths to files that stayed behind are not rewritten; on RHEL `/opt/Sentinel.rpm-keep` stays when not everything could be put back (CS+EN).
- Upgrading (Sentinel 184): ACL entries of the user or group `sentinel` are given to `sentinel-commander` too; the log directory is closed to other accounts; a linked `/opt/Sentinel` no longer fails on RHEL. Daily digest: resolved findings are left out (CS+EN).
- Upgrade guide: what to do when `/opt/Sentinel` is a mount (the move refuses; symlink for the upgrade, then the mount at the new path) (CS+EN).

## 2026.12.093

- Installation from the package repository <https://repo.foxik-iot.cz/sentinel> (key fingerprint, apt and dnf, offline copy, signatures); the Gitea registry and release downloads are no longer described (CS+EN).
- New page *Package repository and releases*: layout, signatures, verification, older versions, release flow, limits (CS+EN).
- Python 3.11 or newer for Alert, console and AI gateway, without Ubuntu 22.04; the server repository on GitHub is `Sentinel-Commander` (CS+EN).
- LDAP accounts without a role get no access; API keys follow the rights of their creator (CS+EN).
- Today's security fixes (Sentinel 182–183, agent 115, Alert 080, console 008, gateway 017, Aegis 015): API keys, access of accounts without a role, ownership changes in package scripts, root commands of the agent, login limits and trap limits in Alert, untrusted text in the console. Upgrade all components; details in their change histories.

## 2026.12.092

- Router script: the applied version is kept in a timed address-list entry; the previous script fetched the whole list on every scheduled run (CS+EN).
- What's new: Sentinel 180–181, agent 112–114; signatures do not cover ending AI sessions; `sentinel-update` finishes an interrupted `dpkg` installation (CS+EN).

## 2026.12.091

- Signed approvals; vulnerability matching by RHEL minor release, module streams and RHEL 10 (CS+EN).

## 2026.12.090

- Agent 110–111: OOM in containers, the unloaded-repository finding, lighter dnf; What's new: Sentinel 179 (CS+EN).

## 2026.12.089

- Detectors without new data (Sentinel 179): one finding per detector, `stale_per_file`, success line `ok_match` (CS+EN).

## 2026.12.088

- What's new: added Sentinel 145 – 178 (CS+EN).
- Maintenance: a hand-written unit must not delete the SQLite write-ahead log at start (CS+EN).

## 2026.12.087

- Vulnerabilities: maintained Debian and Ubuntu data, weekly Ubuntu download and its disk cost, silent machines drop out after 7.5 days (CS+EN).
- Kinds of findings only a person closes; disk forecast; batched reads of the agent's root helper (CS+EN).
- Decoy file: the AIDE exception and the warning about locked audit rules. Alert: `[honeypot] enabled`, `[home] lookup` (CS+EN).

## 2026.12.086

- Installation: Sentinel on loopback behind a TLS reverse proxy, daily certbot renewal with a deploy hook, the agent watching the certificate, `/opt/<package>` as a bind mount (CS+EN).
- Agents: moving from a git checkout to the package and which token the machine needs (CS+EN).

## 2026.12.085

- `sentinel-plugins` and Overhealth marked as discontinued: what to use instead, how to remove them and which detectors to disable; taken out of the installation, configuration and maintenance instructions (CS+EN).

## 2026.12.084

- Router fetching the block list: script fixed (it did not run), key kept in a file, 5 minute interval, tried on a RouterOS 7 router (CS+EN).

## 2026.12.083

- Alert blocking on the router: switching the SSH push off (`push = false`) and the report of a router that stopped fetching (CS+EN).

## 2026.12.082

- Alert blocking on the router: blocks sent again after a router reboot; experimental fetching of all blocks by the router (script not tested on a router); demo attacks are not in the feed (CS+EN).
- Agents: the shared registration token no longer works for approved machines; how to reinstall a host, token rotation, decoy ignore_exe and the "audit log not written" finding are documented (CS+EN).

## 2026.12.081

- New page: Alert blocking on the MikroTik router — the push over SSH, account rights, own key, the router rule, checking and troubleshooting, and what the blocklist feed does and does not contain (CS+EN).
- Alert page: webhook events do not get into the blocklist feed (CS+EN).

## 2026.12.080

- Alert: the service sandbox is `ProtectSystem=strict`; what it may write and how to open another backup directory (CS+EN).

## 2026.12.079

- Agent protocol and API: a compressed body may be at most 8 MB; nginx example sets X-Real-IP (CS+EN).

## 2026.12.078

- Decoy on management nodes without root, the decoy helper socket, the agent configuration group restored before start, own router key in Alert, Alert over HTTPS from Sentinel (CS+EN).

## 2026.12.077

- ROOT channel visibility, session and 2FA rules; syslog and SNMP receivers with `allowed_sources` and a rate limit; what autonomy starts from; Alert blocking, webhook events and signed decoy tokens (CS+EN).

## 2026.12.076

- Which parts run as root and with what rights, and why (CS+EN); agent and Aegis pages updated to their current accounts.
- Confirming a new Aegis sensor, the ROOT badge, and the checks of the bulk ingest.

## 2026.12.075

- Alert's decoy game and the agent's decoy file (CS+EN).

## 2026.12.074

- Alert: backups, their check after every night and the restore procedure; DB-IP Lite as a free replacement for the GeoLite2 files, with attribution.
- Agent: how to switch a check off, and approving several waiting machines at once.

## 2026.12.073

- `/api/v1/status` documented.
- Self-check `backup_unverified` documented.
- Event centre *Changes in 24 h* and the SBOM button documented.
- Alert: country and ASN blocking rules documented.
- Alert: queue of blocks that could not reach the router documented.
- SBOM export (`/api/sbom/cyclonedx`) documented.
- API: `/api/digest/changes` documented.
- API: `/api/issues/bulk_resolve` documented.
- Agent `--doctor` documented.
- Agent option `containers` documented.
- Agent option `backup.repos` documented.
- Agent option `system.monitor_service_restarts` documented.
- New page **What to do when it does not work** (Sentinel does not start, empty page, offline machines, rolling back an upgrade).
- Check of the administrator's address against the ban described.
- Clock correction of signed requests described.
- Agent options `security.auth_failures.unit` and `log_path`: automatic detection documented.
- Agent option `checks.agent_protect.package_restart_note` documented.

## 2026.12.072

- Self-check `agents_unsigned` added to the Self-check page.
- The agent ingest limit is now per authenticated agent (30/min) with a generous per-address flood guard (600/min, was 120/min per address): documented in the API page and in Resources and load.
- New page **Resources and load**: measured use of the services, a load test of the agent ingest (25 to 800 agents on one core), the limits of the units and the heavy-check behaviour. New option `intervals.load_shed_ratio`/`load_shed_max_defer` and self-check `process_cpu` documented.

## 2026.12.071

- Installation on RHEL: the repository uses two keys (registry for the metadata, the Sentinel release key for the packages) with `gpgcheck=1`; the old text said the rpm files are not signed.

## 2026.12.070

- Securing the installation: which user Sentinel, the AI gateway and the agent run as.

## 2026.12.069

- Sentinel 146: a machine that registers itself with the shared token waits for approval (agent page, self-check table with `agent_pending`).

## 2026.12.068

- Alert 055: the *Blocklist feed* section on the Alert page (keys per recipient, `/feed/*`, `[feed]` options, what leaves and what never does).

## 2026.12.067

- Agent 067: the `security.monitor_web_roots` check (web shells) in the agent page; AI gateway: minimum key length 16 on a network address.

## 2026.12.066

- Agent 066: `never_lock.users` accepts wildcards (`svc-*`); the automatic response page shows it in the example.

## 2026.12.065

- Alert 054: the optional notice in the SSH trap (`notice`, `notice_share`). The agent page shows the current sample `agent_version`.

## 2026.12.064

- Alert 053: backup of the settings files, VNC/MySQL/Redis fake services, IOC download button. App page (2026.12.006) and console page (Czech or English) corrected.

## 2026.12.063

- Alert 052: `ssh_capture` (SSH honeypot with command capture), `escalation` (escalating blocks), IOC export `/api/ioc`.

## 2026.12.062

- Single sign-on to Alert (Sentinel 144, Alert 051): `sso` in the configuration, `[sso]` in the Alert table, what's new for 142–144; developer pages follow the split modules.

## 2026.12.061

- Agent page: a restart by hand or by a package update is reported (agent 064, Sentinel 142).

## 2026.12.060

- API reference: the 24 routes that were missing (Aegis sensor, local accounts, overwatch reporters, root audit history and people) and `/api/aegis/ingest`.
- Configuration: 23 keys that were missing (digests and reports, incident lifecycle, escalation and SLA rules, heartbeats, DNS checks, SLO targets, InfluxDB); two keys that the code reads but never uses are named as such.
- What's new: versions 117 – 141. Console page: API key login, config lookup, new windows. Overhealth, plugins, gateway pages updated earlier in this release.
- Removed the hosted-site leftovers: the legacy installer `install_docs.py` and the nginx redirect section of the troubleshooting page.

## 2026.12.059

- Overhealth page: settings file and `exclude`, SSH key rules, exit codes; Home Assistant collection removed.

## 2026.12.058

- Plugins page: new detector parameters (temperature limits, `min_attempts`, `battery_entities`, `audit_logon_types`).

## 2026.12.057

- AI Gateway page: generation limits, client names, active probe, streamed token counting.

## 2026.12.056

- New pages: Permissions and Machine Scope, Self-check.
- Components: HW web UI security and themes, Aegis watchdog and protected addresses, Alert themes.

## 2026.12.055

- Vulnerabilities page: fix status filter, tiles, grouping.

## 2026.12.054

- Agent page: a configuration change is reported for one hour.

## 2026.12.053

- Vulnerabilities page: the CVE page, the By CVE view, `fetch_details`.

## 2026.12.052

- Backups page: personal data (GDPR) and editable retention.

## 2026.12.051

- New page Backups and Retention.

## 2026.12.050

- New page Audit and Sessions.

## 2026.12.049

- Security Center: machines without an agent (network view).

## 2026.12.048

- Security Center: list tools, machine window, menu group Security.

## 2026.12.047

- Alert: the Security Center tab is gone (it is the Security Center of Sentinel).

## 2026.12.046

- Security Center: findings and notifications.

## 2026.12.045

- Agent: `critical_files_ignore`.

## 2026.12.044

- New page Security Center; agent setting `checks.posture`.

## 2026.12.043

- Vulnerabilities: severity from CVSS, machines without inventory listed.

## 2026.12.042

- Autonomous updates: machines that are off are not tried and not reported (Sentinel 2026.12.128).

## 2026.12.041

- Playbook for banning brute-force sources (agent 2026.12.056).

## 2026.12.040

- New page Vulnerabilities (administrators): inventory from agents matched against offline OSV/KEV/EPSS data in Sentinel; agent setting `checks.inventory`; API `/api/vulns/*`.

## 2026.12.039

- Known external access (`root_known_external`); swap settings of the agent.

## 2026.12.038

- Agent page: protection against tampering (findings, audit rule for token reads, critical files, record of reactions, circuit breaker).

## 2026.12.037

- Agent unit: Python started with `-E` only.

## 2026.12.036

- Agent unit: Python started with `-E -s` (not `-I`).

## 2026.12.035

- Reactions waiting for approval (agent and server), API-key limits, ostree filesystems.

## 2026.12.034

- Agent protocol: signed requests, certificate pin, token rotation, pause switch (agent and server configuration).

## 2026.12.033

- "Securing the installation": where the packages come from (signatures, hash-locked dependencies, SBOM and audit).

## 2026.12.032

- Agent: plain HTTP refused, self-protection checks, narrower unit (configuration keys, security model, sandbox table).

## 2026.12.031

- New page "Securing the installation" (initial password, listen interface, TLS, sample firewall, self-check findings); Alert `[server]` and `[honeypot]` keys.

## 2026.12.030

- What's new: Alert 2026.12.043–044 (security audit).

## 2026.12.029 — Security audit

- New "Sandbox of the services" section (Maintenance), config keys `alert_url`, `hsts_seconds`, Alert `[pihole]`/`[siem]` `verify_tls` and `ca_bundle`, `[sentinel] public_url`. What's new for Sentinel 113–116.

## 2026.12.028 — Security audit and cleanup

- Roles: raw logs for admins; allowed commands and the settings deciding logins, data and command targets for the superadmin. New config sections `rt` (certificate verification) and `hw` (HW proxy login). What's new for Sentinel 105–112.

## 2026.12.027 — Aegis deployment

- New page *Aegis deployment*: NanoPi R5S and alternative boards, mini PC, Proxmox VE (bridges or passthrough), VMware ESXi; bridge, Suricata, rules and memory, agent, verification. The Aegis page describes the released sensor.

## 2026.12.025 — Status and Alert

- The status page is behind login; Alert authentication; blocking from Aegis.

## 2026.12.024 — License

- License changed to PolyForm Noncommercial 1.0.0 (was MIT).

## 2026.12.014–2026.12.019 — Documentation by role

- Rewritten by role: *Getting started*, *For users*, *For administrators*, *Components*, *For developers*, *Reference*. Every component page checked against the code; diagrams drawn from a local library; old handbooks retired.

## 2026.12.001–2026.12.013 — Built-in documentation

- The documentation is built into Sentinel (book icon) from this package; the hosted web site was retired.
- Kept in step with the Sentinel, agent and Alert releases of December 2026 (predictions, notification categories, readable findings, agent configuration).
- `tests/test_docs.py` builds the documentation in strict mode (broken links and anchors fail).
