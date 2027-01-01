# Safe defaults and what is off

What a fresh installation does on its own, what waits until you turn it on, and the few things that act as soon as you connect them. Checked against Sentinel Commander 2026.12.206, agent 2026.12.133, Alert 2026.12.098 and Aegis 2026.12.022.

## Acts by itself once connected

Read this part first.

| What | When it acts | How to turn it off |
|---|---|---|
| **Blocking by an Aegis sensor**: addresses on public reputation lists and sources of severe attacks are dropped | as soon as an approved [sensor](../components/aegis.md#blocking) reports; the block is made on the sensor bridge, or on the router when `aegis_blocking` is set up | the two automatic switches in the **Blocks** tab of the Aegis window; `blocking: {enabled: false}` in the sensor's config |
| **Honeypot** of Sentinel Alert: ports 2222 and 8080 listen and write down who came. It blocks nobody | with the package installed and started | `[honeypot] enabled = false` |
| **Decoy file** of the agent: `/root/.recovery-api.conf`, a critical finding when somebody reads it | with the agent running | `checks.decoy.enabled: false` |
| **AI fix proposals**: a command is proposed for critical findings. Nothing runs without a person | when a language model is connected | `auto_remediation_enabled: false` |

## Off until you turn it on

| What | Default | Turned on by |
|---|---|---|
| Autonomy of Sentinel (updates, restart of services over SSH) | off | `autonomy.enabled` |
| Playbook for a compromised account (agent) | nothing; with a section only `dry_run` | `response` with `mode: execute`, see [Automatic response](../components/auto-response.md#modes) |
| Banning sources of failed logins (agent) | off | `auth_failures_ban` with `mode: execute` |
| Ending AI processes (agent) | off | its own playbook |
| Blocking on the router by Alert | off | `[mikrotik] auto_block = true` |
| Blocking known-bad addresses from threat lists (Alert) | off | `[threat] intel_autoblock = true` |
| Reaction rules of Alert | none | you create them |
| Maze additions of the honeypot: `lure`, `fake_gpu`, `web_maze` | off | [Traps](traps.md) |
| Relaying reports through Sentinel Proxy | nobody | `agent_relays` |
| Self-registration of agents | off | `auto_register_token` |
| Incoming webhook | refused | `inbound_webhook.token` |
| Syslog receiver | off | `syslog_receiver.enabled` |
| Checking updates over SSH | off | `ssh_update_check_enabled` |
| Notifications of any kind | none | every person in **My notifications** |
| Notifications to the application | off | a superadmin, [Phone application](channels.md#phone-application) |
| Single sign-on to Alert | off | `sso.enabled` |

## Worth turning on

Some protections are off by default too, because they need something of yours.

| What | Default | Why turn it on |
|---|---|---|
| HTTPS of the server | off | without it passwords cross the network readable, and agents on other machines refuse to start |
| Scheduled backups | off | without them there is nothing to go back to, see [Backups](backups.md) |
| Encryption of backups | off | a plain backup holds what the files hold, see [Encrypting backups](backups.md#encrypting-backups) |
| Two-factor sign-in | off until a person sets it | see [Access and roles](access.md) |

## Phones and wall displays

A phone gets nothing until its owner pairs it and confirms the fingerprint. A [wall display](../components/dashboard.md) gets nothing until an administrator approves the code it shows. Approving is possible by default; `dashboard: {pairing: false}` in `config.yaml` forbids adding new displays. A display only reads.

## Machines

A machine that registers itself with the shared token [waits for approval](agents.md#a-machine-waiting-for-approval) and influences nothing until then. A sensor or machine you have not approved blocks nothing.
