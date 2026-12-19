# Change history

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
