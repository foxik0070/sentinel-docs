# What's new — version history

```
                   ##
               ++########++
              ++++###+++++++
             +++++++++++-++-.
            ++++++#++++++-+-
             ++######+++++--
             +++  ####+  -+-
              ++++######++-
              ++++#######+-#
               ++++######++-+.-+
              ++++++###+++##+---++#
            +++++++++###+#######++++++++
         -+++++++++++###+#####+#+++++----..-
      ++-++++++++#######+######++++++++--..  .
     ---++++##+++#####++####++++#++++---.....
    --+++++############++###++++#+++---........
   --++++++##++##########++++++++++----.........
   --+++++#####++#####+#+++++++++++++-.-.........
   --++++#####+########++++++-+++++-++--------.-..
   ++++##########+####++++++-+++++++-+++---------.

        S E N T I N E L   C O M M A N D E R
                    v2026.12.196
```

**Hybrid AI Log Monitor & Analyzer for Linux Infrastructure**

---

## What's New in v2026.12.198

- **Limits of users:** a superadmin chooses which clusters, machines and windows a user sees; everybody sees everything until then. The window of users is new. Machines written on an API key now apply everywhere. See [Permissions](../admin/permissions.md).
- **Messages between people:** a common channel, private conversations and discussions at findings. See [Messages](../user/messages.md). The old live chat between browsers of administrators is gone.
- **Notifications of messages for everybody:** operators and viewers can switch them on, by the same six ways, a phone included. They may use Home Assistant only at servers the administrator [allowed](../admin/channels.md#hosts-in-the-internal-network) in the new list `notify_ha_hosts`; without it the old list goes on.
- **Sentinel itself:** its own findings are a [category](../user/notifications.md#3-categories) that superadmins get by default. The [self-check](../admin/self-check.md) keeps a finding until a new check passes, and tells about a way to the phones that cannot be used.
- **Fewer and clearer messages:** a short outage of a proxy, or one caused by a restart of Sentinel, is only a record. Times are local and titles on the phone are not cut.
- **Safer:** commands of the chat follow the permissions, a login fails closed when the database cannot be read, an API key makes no superadmin, an ignored finding that got worse comes back.
- **Second factor and phone keys:** administrators without a second factor are reminded, nobody is locked out. Keys of phones end after 90 days unless the application renews them. See [Access and roles](../admin/access.md).
- **Aegis blocks only the certain:** known attackers from the public lists and whoever attacks over a real connection; the rest is offered. See [Aegis](../components/aegis.md).
- **Root logins over SSH:** also commands without a terminal; an unknown address or key is a finding. See [Access and roles](../admin/access.md#root-logins-over-ssh).
- **Fewer writes:** about 70 % less written to the disk.

---

## What's New in agent 125, Alert 091, docs 104 (2026-12-28)

- **Agent 125:** a finding about SUID files in a temporary directory that only root can enter ends within a minute after the files are gone; until now it could last for a day and come back. In a container the load is compared with the processors of the whole host, so the large scans no longer wait there for a day.
- **Alert 091:** the small globe in the application on the phone shows only the globe and the source of its data. The buttons and the legend come with the whole screen.
- **Package repository:** it keeps [the last three versions](../admin/repository.md#versions) of every component.
- **Documentation:** new chapters [How it works](../getting-started/how-it-works.md), [What it catches and what happens then](../user/what-it-catches.md) and [Traps](../admin/traps.md) with safe tests.

## What's New in v2026.12.196, Alert 090, notify 2026.12.001, app 008

Together with docs 103.

- **Notifications to the application on the phone, without a VPN:** Sentinel encrypts each message for your phone and the new service [sentinel-notify](../components/notify.md) carries it. The service cannot read it and nothing goes back. See [Adding a phone](../user/notifications.md#adding-a-phone).
- **More ways:** besides Home Assistant and e-mail also ntfy, your own chat in Teams and a webhook. Each category has a main way and a backup of your choice. Nothing changes until you switch a new way on.
- **Duty of the day:** Sentinel reads who is on duty from a Google table, shows it in the header, and sends that person critical findings whatever their own settings say. Off until an administrator [sets it up](../admin/duty.md).
- **Findings that are easier to read:** a short title, then who, when and where, then the items. The original message is one click away. Messages have the same form. See [The text of a finding](../user/findings.md#the-text-of-a-finding). *Why it matters* and *What to do* are new also for the weak spots of Security Center, attacks in the network, the firewall and the UPS.
- **New machines:** a machine that registered itself is neither online nor offline, it *waits for approval*. It is announced by its name and a superadmin approves it [with one button](../admin/agents.md#a-machine-waiting-for-approval).
- **API keys:** records name the person and the key, for example `jan (phone)`. Personal notifications cannot be changed with a key any more. See [API keys](../admin/access.md#api-keys).
- **Application 008:** made for on-call work. More Sentinels in one application, a schedule with a calendar, reminders, the globe and numbers of Alert, duties, a widget, a light and a dark look. It comes as a signed APK and has a new package name: sign in and pair again, then remove the old application. See [App](../components/app.md#installation).
- **Alert 090:** a service can be paused; the last report of a heartbeat service survives a restart, so a restart causes no false alarm. The application on the phone shows the globe and the numbers. Changed permissions in Sentinel end the sessions in Alert.
- **Machines in a separated network:** Sentinel can take their reports through [Sentinel Proxy](../components/proxy.md): the setting `agent_relays`, the note *via proxy*, *delivered late* in the history, and one finding for a silent proxy. The proxy itself is in development and has no public package yet. Without the setting nothing changes.
- **One severity:** a finding announced as critical is critical also in the lists, the detail and exports.
- **API:** findings have `view` for reading, machines `load` with the fullest disk, new addresses for phones, the duty and Alert. See the [API reference](../dev/api.md#the-finding-for-reading-view).

## What's New in v2026.12.195, Alert 089, console 010 (2026-12-27)

Together with docs 102.

- **Overview:** *What to deal with now* lists the most severe findings with the buttons Resolve, Snooze and Details. See [Overview](../user/overview.md).
- **Header and menu:** four badges say what is running, what is critical and what is unread; the state of the single parts is in the window *Parts*. The menu is regrouped and shows counts. Backups, the audit and this documentation are under *Tools*, the Blacklist under *Security*.
- **Finding detail:** for the frequent detectors it says why the finding matters and what to do. A link to a finding can be copied.
- **Security Center** is a page with its own address: choose the columns, share the view, export what you see.
- **My notifications:** each category has a main way and a backup for critical findings. If messages come to you twice, press *Send once*. Nothing changes until you choose. See [Notifications](../user/notifications.md#2-which-way-it-goes).
- **Dialogs:** questions are asked in the application's own window and the button says what will happen. On a phone one swipe on a finding does one thing: right resolves, left ignores, both can be undone.
- **Fixed:** snoozing until morning or until Monday works; the text filter in the list of findings stays after a refresh.
- **Alert 089:** services that do not work come first, with the reason and since when; new state *unstable*; better readability.
- **Console 010:** one language on every screen, keys `V`, `O`, `A`, `N` for a finding, `Ctrl+Z` takes an action back. Some keys moved, `?` shows them.

## What's New in v2026.12.194, agent 123, Alert 088 (2026-12-27)

Together with docs 101.

- **The configuration directory (server 194):** when the service may not enter `/etc/sentinel`, it refuses to start and says why, instead of running on default values.
- **A finding you closed stays closed (server 194, agent 123):** a changed configuration of an agent is not raised again for the same change, also when the finding showed several things at once.
- **Smaller rights of the root helpers (agent 123):** the helper that reads keeps only the capabilities reading needs, those that intervene cannot load modules, reboot or touch hardware.
- **A quieter audit log (agent 123):** the checks of zombies and I/O hangs no longer run `ps`. On RHEL 10 and Debian 13 with an audit rule for refused access it filled the audit log.
- **Alert 088:** the free DB-IP city database [refreshes itself](../components/alert.md#installation) once a month like the provider one, its source is named under the globe, and the bottom of the map is no longer cut off on wide screens.

## What's New in v2026.12.193, agent 122 (2026-12-27)

Together with docs 100.

- **Fewer messages (server 193):** an attack from outside that was blocked by itself is only in the overview and the daily digest. A message still comes when the block failed, when one of your own devices talks to the address or when an attack succeeded.
- **Known deployments (server 193, agent 122):** with `deployment_logins` set, changes of system files made by your deployment are not announced one by one. Off by default, see [Channels](../admin/channels.md#changes-by-a-known-deployment).
- **Containers:** a new kernel module is announced once for all containers of one machine.
- **The daily digest** names the machines.
- **Knowledge base:** passwords, tokens and keys that are recognised in documents are hidden, also in the search. Build the knowledge base again and change those passwords: the documents still hold them.
- **Proxmox (agent 122):** `lxc-attach`, run with every command in a container, is no longer reported as a program without a file.

## What's New in v2026.12.190 – v2026.12.192, agent 121, Alert 086 – 087 (2026-12-27)

Together with docs 099.

- **Check your knowledge base (server 192):** `build_kb.py` run without `--no-meta` used to copy the configuration of the server into it and hid only some of its secrets. Every signed-in user can search the knowledge base. If yours was built that way, build it again. The configuration is no longer put there.
- **Knowledge base in a package installation (server 192):** documents can be uploaded and *Reindex* works. A knowledge base next to the program stays and both are read. See [AI](../dev/ai.md).
- **Trends of sensors (server 192)** are compared with the usual values of each sensor, so also a temperature or oxygen that moves by a fifth within an hour is reported.
- **Security Center** counts a vulnerability once per machine (server 192).
- **A slow disk no longer stops the whole server** (server 191), and an Aegis finding about an attack closes an hour after its attackers were blocked and stayed quiet.
- **Blocks missing on the router** are added back every hour (server 190, Alert 086).
- **Agent 121:** an I/O hang and promiscuous mode are reported only when they last to the next round, and failed logins are read with much less load.
- **Alert 087:** the free DB-IP provider database [refreshes itself](../components/alert.md#installation) once a month from `download.db-ip.com`. `[geoip] asn_refresh = false` turns it off.

---

## What Was New in v2026.12.189, agent 120, Alert 085 (2026-12-27)

Together with Aegis 017, AI gateway 020, Overwatch 019, console 009 and docs 098.

**Before and after upgrading**

- **AI gateway:** run `--check-config` first. An unknown name in `routes` now stops the start. Your own server with a full domain name needs `external: false`. See [AI gateway](../components/ai-gateway.md#external-backends).
- **Server:** a `web.secret_key` left as in the example, or shorter than 32 characters, is no longer used. The server generates its own and everybody signs in once again.
- **Server behind a reverse proxy:** list the proxy in `trusted_proxies`. One address can hold at most 128 open connections (`security.max_connections_per_address`).
- **Aegis:** a new sensor stores nothing until a superadmin confirms it; sensors in use go on. See [Aegis](../components/aegis.md#security-of-the-sensor).
- **Agent:** look for the finding about security settings in the wrong section of the configuration. Such settings never worked. See [Agent](../components/agent.md#checks).
- **Alert:** where 2FA was already on, set `totp_ldap = true` if the code is to protect LDAP administrators too. See [Alert](../components/alert.md#configuration).

**What is new**

- **[Blacklist window](../components/alert-router.md#the-blacklist-window-in-sentinel):** everything the router, Aegis and the machines block, with the reason, start and end, search, export and an audit of one address. The address goes to outside services only when you ask for it.
- **[Serious failures are announced as critical](../user/notifications.md#failures-announced-as-critical):** a dead disk, a missing backup or a silent machine reaches also those who want critical messages only. You may get more messages than before.
- **[Undelivered messages](../user/notifications.md#messages-that-could-not-be-delivered)** wait for up to a day and arrive as one summary.
- **[A component that runs as root](../admin/self-check.md#a-component-runs-as-root)** has a finding (server, agents and Aegis sensors).
- **Aegis:** findings about [a silent or blind sensor](../components/aegis.md#in-sentinel) and stricter rules for [what is never blocked automatically](../components/aegis.md#what-is-never-blocked-automatically).
- **Detectors:** findings of a silent source stay open, a failing detector has a finding, and logs written in pieces can be read once they are complete (`snapshot_settle_seconds`). See [Detectors](../components/plugins.md#logs-that-are-rewritten-as-a-whole).
- **Agent:** a new SUID file, kernel module or group member stays visible for a day, SUID files are searched for on other local file systems too, and `monitor_outbound` works again with the current `ss`.
- **Alert:** hits add up to an automatic block within 24 hours only. A router that fetches its list gets up to 12 500 addresses. The free DB-IP provider database is used when the GeoLite2 one is missing; since Alert 087 it [refreshes itself](../components/alert.md#installation).
- **AI gateway:** a backend that refuses (wrong key, missing model, quota) is replaced by the next one, and an answer cut in the middle ends with an error.
- **Overwatch:** `--check-config` names wrong values, and `scheduler.enabled: false` switches off only the scheduler checks.
- **Console:** what failed is reported as failed; Ignore and Delete ask first (`y`).

---

## What Was New in v2026.12.185 – v2026.12.186, agent 117 – 119, Alert 082 (2026-12-26)

Together with docs 097.

- **MQTT over TLS** (server 186), off by default, certificate verification on. See [Notification channels](../admin/channels.md#tls).
- **Security Center** reports exploited and critical vulnerabilities also for machines without a current security posture (server 186). See [Security Center](../admin/security-center.md#findings-and-notifications).
- **Agent 119, check your `suspicious_ignore`:** an absolute path now matches only the program that runs; other entries work as before and are reported as a finding. See [Agent](../components/agent.md#checks).
- **Agent 118:** zombie processes are reported only when they stay (`zombie_cycles`, default 3), with their parents.
- **Agent 117:** a source whose ban ran out is banned again while it keeps failing.
- **Two-factor codes are accepted once** (server 185, Alert 082); two-factor sign-in works in a package installation of the server.
- **Server 185:** HTTPS on TLS 1.2 offers only forward-secret authenticated ciphers, the `Server` header names no versions. The code no longer names particular applications as services with limited impact: list your own under `low_impact_services` ([Autofix](../components/autofix.md)).
- **Releases:** every release carries the change list of its version and older releases are kept. The documentation is built into Sentinel Commander. See [Package repository and releases](../admin/repository.md).

---

## What Was New in v2026.12.184, agent 116, Alert 081 (2026-12-26)

Together with AI gateway 018, Overwatch 017 and docs 095.

- **Alert, before upgrading:** an LDAP account without an assigned role gets no access (it was a viewer). Add readers to `[ldap] viewers`, or set `default_role = viewer`. See [Alert](../components/alert.md#login-and-roles).
- **Alert: short blocks.** An address that sent only sessions a web page can cause in a visitor's browser is blocked for `short_block_seconds` (1 hour) and left out of the blocklist feed. See [Blocking on the router](../components/alert-router.md#what-gets-onto-the-list-and-for-how-long).
- **Agent: bans only from the journal.** On hosts whose source is a log file, failed logins are reported but no address is banned. AI processes are recognised by the program. Ending AI sessions can require a signed approval. See [Automatic response](../components/auto-response.md).
- **Server: backups hold the config and the keys** by default and are downloaded by a signed-in person only, not with an API key. See [Backups](../admin/backups.md).
- **Server: access.** ROOT findings and AI sessions stay with those who may read them; sensor and cluster status reports are checked before they are read.
- **Server: upgrading from the package `sentinel`** keeps access given by ACL and reports sudoers and polkit rules to check. See [Upgrading](../admin/rename.md).
- **Overwatch 017:** a job scheduler that does not answer is reported instead of looking healthy.
- **AI gateway 018:** an answer without text content (tool calls) is no longer an error.

---

## What Was New in v2026.12.182 – v2026.12.183, agent 115, Alert 080 (2026-12-26)

Together with console 008, AI gateway 017, Aegis 015, Overwatch 016 and docs 093.

- **The server's package is renamed to `sentinel-commander`**, with its service, paths and user; `/etc/sentinel` stays. See [Upgrading from the package sentinel](../admin/rename.md) before you upgrade.
- **Security fixes, update all components:** API keys, access of accounts without a role, ownership changes in the package install scripts, root commands of the agent, login and trap limits in Alert, untrusted text in the console, redirects, limits on Aegis sensors. Details are in each component's change history.
- **Before upgrading:**
    - an LDAP account that is in no user list and has no role gets **no access** (it was a viewer); `ldap.default_role: viewer` restores that. See [Access and roles](../admin/access.md);
    - an API key works only while its creator has an account, with at most their current rights; it cannot sign in to Alert or set up 2FA;
    - `/api/ansible/run` is removed;
    - Alert, console and AI gateway need Python 3.11 or newer; Ubuntu 22.04 is not supported for them;
    - Overwatch no longer treats any address name as VPN by default: set `overwatch.root_vpn.ptr_patterns` or `networks`, otherwise root logins recognised only that way are critical.
- **New package source:** signed packages come from <https://repo.foxik-iot.cz/sentinel>, and older versions stay available there. Add the repository once on every machine and remove the old definition. See [Installation](../admin/installation.md#1-add-the-package-repository) and [Package repository and releases](../admin/repository.md).
- **After upgrading the agent (115):** root and system accounts are never locked; an existing `authorized_keys2` file is reported once as changed, check who put it there. If the package warns about `/var/lib/sentinel-agent/.local`, inspect the machine before removing it.
- **Console (008):** a proposed action is shown in full and must be confirmed.
- **Server (182):** the result of an automatic update batch survives a restart of Sentinel; a host whose update was interrupted is shown as *result unknown*.

---

## What Was New in v2026.12.180 – v2026.12.181, agent 112 – 114 (2026-12-25)

- **Signed approvals (181, agent 114):** an approved account lock is verified by the agent's root helper once the server's public key is on the host; ending AI sessions is not verified this way. Bans of failed logins have an optional hourly limit of their own. See [Automatic response](../components/auto-response.md).
- **More accurate vulnerabilities (181):** RHEL minor releases, module streams and RHEL 10; kernel symbol lists are not judged. See [Vulnerabilities](../admin/vulnerabilities.md).
- **Server updates (181):** `sentinel-update` first finishes an interrupted `dpkg` installation; copy the new version to the machines.
- **Smaller fixes (180):** the disk forecast after a long flat stretch; a downloaded vulnerability file with nothing usable is an error; an unusable `ok_match` opens a finding.
- **Update check (agent 112, 113):** on RHEL it runs in the root helper, so it sees the same repositories as the administrator.

---

## What Was New in v2026.12.179, agent 110 – 111 (2026-12-25)

- **Detectors without new data (179):** one finding per detector instead of one list, optionally per file (`stale_per_file`) and with a success line (`ok_match`). An ignored old summary finding `SENTINEL|stale_input` keeps the whole check off until you remove it from the ignored ones. See [Plugins](../components/plugins.md).
- **Agent (110, 111):** OOM kills are watched in containers too; on RHEL, repositories that did not load are reported and the update check costs less. See [Agent](../components/agent.md).

---

## What Was New in v2026.12.176 – v2026.12.178 (2026-12-25)

- **Current vulnerability data (176, 177):** the Debian and Ubuntu data came from files OSV has not updated since October 2024; newer CVEs and fixed versions were missing. The maintained files are read now, so there may be more findings without a fix. Ubuntu is downloaded once a week (about 1 GB; about 2 GB of free disk space is needed for the run). See [Vulnerabilities](../admin/vulnerabilities.md).
- **Fewer false results (177, 178):** tools and headers of an old, not running kernel are no longer judged as the running one; disk forecasts no longer announce "full in 2 days" on a disk that is cleaned regularly; machines that stopped sending a package list drop out of the vulnerability results after 7.5 days.
- **Findings only a person may close (178)** (decoy read, file change, ban) stay after a restart.

---

## What Was New in v2026.12.163 – v2026.12.175 (2026-12-24 – 2026-12-25)

- **Data safety (175):** the service no longer removes the database's write-ahead log before start, which could lose the newest data. If you wrote or copied a unit file yourself, remove that `ExecStartPre` line.
- **File changes and bans (167, 168, 170):** a change of SSH keys, cron jobs or system files stays open until a person closes it and says who was there; a flood of changes no longer pushes out the first evidence; a ban or agent-restart finding you closed does not come back for the same event.
- **Agents (163):** when an offline agent reports again, a recovery notification is sent; findings of offline agents no longer expire by age.
- **Rights badge (163):** next to each component's version: **no root**, **limited root**, **root** or **rights unknown**, measured on its own host.
- **Stability (164, 166, 169):** *Restart* in the web interface works on the packaged server; a silent HTTPS client no longer blocks the server; telemetry averages are computed per machine; backup verification also catches a damaged archive.
- **Smaller changes:** the agent detail has a working Ping and telemetry graphs (171); a certificate behind a reverse proxy can be watched with `selfcheck.cert_file` (175); a new installation enables only the detectors that ship with Sentinel (174).
- **Security fixes, check after upgrading:**
  - a wildcard in an allow rule stands for less than before: no shell syntax, and one word not starting with `-` (165, 170) — check your rules;
  - the shared registration token no longer works for approved machines (171);
  - turning 2FA off needs the current code; URL test and SSH settings are for administrators only (164);
  - wrong passwords from a local account of the server now count against that account; if your reverse proxy runs under such an account, see `security.whitelist` (173).

---

## What Was New in v2026.12.151 – v2026.12.162 (2026-12-19 – 2026-12-23)

- **Before upgrading (162):** LDAPS now checks the server certificate. With a private or self-signed certificate set `ldap.ca_cert`, otherwise LDAP logins fail.
- **Security fixes (154, 157, 159 – 162), update recommended:** escaping of values from clients and agents, ROOT data hidden from lower roles, login bans also on private networks, a monitored machine can no longer close a critical finding, the package install script no longer follows links.
- **Aegis sensors and Overwatch reporters need approval (159):** a superadmin confirms new ones.
- **Decoys (153, 154):** findings about a read decoy file or a used decoy key; only a person closes them.
- **Also:** **Approve selected** in the agents list and no more repeated "Resolved automatically" notifications (151); the database log file no longer stays huge (152); cluster summary API (154, 155); notification severity is labelled (156).

---

## What Was New in v2026.12.145 – v2026.12.150 (2026-12-18 – 2026-12-19)

- **Runs as an unprivileged user (145, 147, 148):** the package creates the user `sentinel`, and the service is sandboxed more strictly.
- **New machines wait for approval (146):** a machine that registers with the shared token is accepted only after a superadmin approves it. Registration also works with signed requests. See [Agents](../admin/agents.md).
- **Daily work (150):** **Close** several findings at once with a note; *Changes in 24 h* in the event centre; who closed a finding is shown; **SBOM** export (CycloneDX); `GET /api/v1/status` for dashboards; weekly backup verification.
- **Load (149):** a burst of events no longer starts hundreds of threads; a self-check reports high CPU use and agents whose requests are not signed.

---

## What Was New in v2026.12.142 – v2026.12.144 (2026-12-17 – 2026-12-18)

- **Single sign-on to Alert (144):** with `sso.enabled`, `alert_url` and a secret shared with Alert (`[sso] secret`, 32+ characters), the user menu has *Open Alert*. Sentinel signs a one-time ticket that lives 60 seconds and sends the browser to Alert, which starts its own session. admin and superadmin become admin in Alert, everybody else a viewer. See [Configuration](../admin/configuration.md).
- **A restart of the agent is no longer invisible (142):** agent 2026.12.064 tells how it was stopped, and the finding *Agent restarts* now says so: *stopped and started again by hand* (warning, with who was logged in at that moment) or *restarted by a package update* (version old to new, informational). A system shutdown stays silent. Czech and English texts added.
- **Code cleanup, no change in behaviour (143):** removed functions nothing calls, about 60 lines of HTML buttons built and thrown away in the issue card builder, 85 unused imports and unused variables. The lint step of the CI is blocking now.
- **The four largest files are split by topic (143):** `routes/issues.py`, `routes/system.py`, `state_issues.py` and `chat_service.py` are now sets of smaller modules (`issues_*`, `system_*`, `state_issues_*`, `chat_*`). Every route (416) and every module-level name stays where it was, so plugins and configurations are not affected.
- **Repository (143):** the interactive installers (`install.sh`, `sentinel_init.py`), `setup.py` and `check.sh` are gone; install from the package, or from source with a virtual environment as in INSTALL.md (Python 3.10+).

---

## What Was New in v2026.12.117 – v2026.12.141 (2026-12-16 – 2026-12-17)

- **Safer installation (117):** a fresh installation no longer accepts `admin/admin`: a random first password is written to `/var/lib/sentinel/initial_admin_password` (mode 600). Without a `config.yaml` the web interface listens on `127.0.0.1`; `web.host` (and Alert's `[server] host`, `[honeypot] host`) takes an address, a name or the name of a network interface. The hourly self-check reports `SENTINEL|insecure_install|…` (initial password still in use, plain HTTP on a network address, readable password, open data directory, plain LDAP). The package brings `sentinel-tls` and a sample nftables / firewalld configuration that it never activates.
- **Agent protocol (119 – 122):** signed agent requests (`agent_protocol.signature`: `off`, `verify`, `require`), token rotation (`token_rotate_days`), an **emergency pause** of all reactions (`pause_reactions`), capabilities announced by each agent, and **reactions waiting for approval** (`response.approval.mode: require`; window *Infrastructure → Reactions waiting for approval*). Limits per API key and scope (`security.api_key_rate_limits`). See [Agent protocol](../dev/agent-protocol.md).
- **Vulnerabilities (125 – 129, 139, 140):** the package inventory from agents is matched against offline OSV advisories, the CISA KEV list and EPSS scores that Sentinel downloads itself (Debian, Ubuntu, Rocky, RHEL). Every machine is listed, also those without a package list. A page per CVE (severity, EPSS, KEV, description fetched on demand, fixed versions, affected machines), a **By CVE** view, a filter *can be fixed / no fix yet*, CSV. See [Vulnerabilities](../admin/vulnerabilities.md).
- **Security Center (131 – 135):** the posture of every machine (end of support, firewall, fail2ban, effective SSH settings, accounts without a password, kernel), a risk score, a window per machine with what to do, accepted risks, hourly findings and **machines without an agent** (`agentless_scan`: a plain TCP connect to common ports, no login). The old Security Center tab of Alert is gone. See [Security Center](../admin/security-center.md).
- **Audit, backups, personal data (136 – 138):** an **audit log** with a hash chain (each record carries the hash of the previous one; the window verifies it), log out a person everywhere, **backups** of all databases with verification and an optional schedule, **retention** editable from the window, and **personal data** (export and erasure of a Sentinel user). See [Audit](../admin/audit.md) and [Backups and retention](../admin/backups.md).
- **Permissions and machine scope, self-check (141):** 12 permissions and a scope of machines and clusters per user (off by default, `user_scope`); every route, the live events and the notifications follow it. A **self-check** of Sentinel's own health (14 hourly checks). See [Permissions](../admin/permissions.md) and [Self-check](../admin/self-check.md).
- **Security fix (141):** any logged-in user could join the Socket.IO rooms `auth` and `root` by name and receive ROOT events; no longer.
- **Fixes:** LDAP login with `ldap.use_ssl: true` spoke plain LDAP (124, 130); the finding *Blocked attack sources* is closed only by a person (127); autonomous updates leave machines that are mostly off alone (128); `--check-config` accepts `web.password_hash` (124); known external root access can be listed in `root_known_external` (123).

---

## What Was New in v2026.12.113 – v2026.12.116 (2026-12-15 – 2026-12-16)

- **Root audit:** under a machine only the active sessions and the last 3 ended ones are shown, the rest is behind **Full history**. The ROOT window lists every active root session (who, from where, which machine, key) above the reports.
- **Updates are no longer "low":** a pending security update with a Critical advisory (typically a kernel) is a WARNING with high severity instead of being lowered to INFO.
- **Link to Alert:** `alert_url` adds an "In Alert" button next to every IP address in an incident detail; Alert's address menu has "Findings in Sentinel" (`/#find/<text>` opens the incident list filtered by the text).
- **Security audit:** the API key is compared in constant time and there is no built-in default key; the session cookie is `Secure` over HTTPS and `hsts_seconds` (off by default) adds HSTS; Flask, requests and dnspython were updated and the unused `paramiko` removed; the packaged units are sandboxed (see [Alert](../components/alert.md) and [Maintenance](../admin/maintenance.md)).
- **Alert 2026.12.043 – 044 (security audit):** Pi-hole and SIEM certificates are verified (`verify_tls`, `ca_bundle`); the honeypot limits simultaneous sessions (200 total, 10 per address) so a flood cannot exhaust the process; text from outside (ISP names, LAN hostnames, third-party intel) is escaped everywhere; the API token is admin-only; the API schema pages are not public; the login cookie is `Secure` over HTTPS.

## What Was New in v2026.12.105 – v2026.12.112 (2026-12-12 – 2026-12-14)

- **Blocking on the Aegis bridge** as an alternative to (or together with) the router; the public `/status` dashboard was removed.
- **Devices → Overwatch** has the same table as agents: status, version, OS, nodes, incidents, response time.
- **AI answers in the UI language** (chat, analyses, runbooks …). `/api/v1/issues` also carries a readable `text` and the `detector` name in the language of `?lang=`. The changelog exists in English and Czech.
- **Root audit:** a session is no longer recorded again with every report; the root login finding names the person (key owner, VPN user, unknown key, password); the session history is grouped by person (active + last three ended) with a full-history window per person (filters, CSV).
- **Security audit:**
  - an admin can no longer raise themselves to superadmin — the full config, its backups and the settings deciding who logs in and where data and commands go (LDAP, SSH, log directory, AI address, MQTT/SMTP server) are superadmin only, and so are **allowed commands**;
  - **raw log files are for admins** (log viewer, log analysis, logs in the chat context); a viewer cannot analyse a ROOT incident;
  - logout and session revocation hold also after a restart; CSRF without exceptions, session cookie `SameSite=Lax`;
  - the HW proxy uses its own `hw.web_user` / `hw.web_pass`, never the Sentinel account;
  - the RT certificate is verified (`rt.ca_bundle`, `rt.verify_tls`);
  - the shared registration token issues a fresh token instead of handing out a stored one.
- Static files are minified by one module (`python -m sentinel.assets`) at startup, after package installation and by `make build`.

## What Was New in v2026.12.100 – v2026.12.104 (2026-12-10 – 2026-12-11)

- **Aegis — blocking on the router.** The Aegis window has a Blocking tab: on/off, offers to Home Assistant, automatic blocking of severe alerts and blacklists, duration (default 30 days), manual add and a list with unblock. Sentinel Alert does the blocking (the only writer to the router) via a service token. Severe alerts are blocked automatically only for an external attacker or a critical category; others are offered. The finding card shows that the address is blocked, until when and why.
- **Actions from Home Assistant:** the notification carries Block / Unblock / Analyze buttons; the call is `POST /api/aegis/ha/<action>/<token>` with the `X-HA-Key` header (`aegis_blocking.ha_key`) and a one-time token.
- **Everything behind login:** `/status` and `/status.json` only after login or with an API key. The header button is now called "Service status".
- **Home Assistant (MQTT)** gets the same counts as the UI header (now also infra and RT) and Aegis numbers matching the Aegis window: alerts in 24 h without muted ones, severe, muted and the number of blocks.

## What Was New in v2026.12.082 – v2026.12.089 (2026-12-08 – 2026-12-09)

| Change | Description |
|---|---|
| **AI gateway** (083) | New `ai_gateway` section (`enabled`, `url`, `api_key`): all model calls — chat, analyses, knowledge-base embeddings — go to [sentinel-ai-gateway](../components/ai-gateway.md), which picks the backend, fails over, queues requests and handles backend quirks |
| **AI window** (083–084) | The **AI** button in the top bar replaces the queue and knowledge-base badges: Overview (mode, the gateway's backends, AI behaviour), Backend (gateway on/off, address, write-only key, connection test; superadmin), Queue, Knowledge base |
| **AI only over the OpenAI interface** (085) | Removed: direct hailo-ollama calls and the Hailo model switcher (`/api/hailo-ollama/*`), AI HAT+ embeddings, the native Ollama format and running a local `ollama` binary. `hailo_ollama` and `ai_hat` are ignored and reported as obsolete; the installer offers the gateway or a direct OpenAI API. JSON tasks ask for `response_format: json_object` |
| **Information next to IP addresses** (082) | DNS name (verified PTR), VPN user and type; for public addresses country and ISP from local GeoLite2 — in finding texts, notifications, clients, sessions and the user audit (`ip_info`, `geoip_asn_db`) |
| **Root for admins** (082) | Root counts, lists, overview, notifications and live events are visible to admins as well as superadmins |
| **My servers** (082) | Per-user notification rules for the servers you look after; other servers can be limited to High and Critical, or Critical only |
| **Fixes** (085–088) | `/api/v1/ingest/bulk` no longer fails with HTTP 500; answer length is capped by `ollama_num_ctx` when the caller sets no `max_tokens`; the RPM package accepts Python 3.13, installs `pysqlite3-binary` where the system sqlite is older than 3.35, and `/opt/Sentinel` is readable for the web server (static files) |
| **Top-bar count preview** (089) | The hover preview of the counts sorts findings the same way as the bar and the windows — RT tickets no longer appear under log records; `/api/v1/issues` carries a `seznam` field |
| **Agent 2026.12.038–039** | Failed logins are counted per connection: keys refused before a successful login (an SSH agent offering several keys) are not failures; management hosts are reported too (only `auth_failures.ignore_ips` are exceptions); the report names the owner of the most tried key from `authorized_keys` |

## What Was New in v2026.12.078 – v2026.12.081 (2026-12-07 – 2026-12-08)

| Change | Description |
|---|---|
| **Partial reports** (078) | Reports with `"partial": true` and every report from alert/hw devices no longer close the device's earlier findings by omission |
| **Gzip ingest, no config push** (079) | The ingest accepts `Content-Encoding: gzip` (up to 16 MB), so `sentinel_api.gzip: true` in the agent works. Remote agent config push (`POST /api/agents/<hostname>/config`, `config_update`) was removed; agent config comes from the package and configuration management. python-engineio is pinned |
| **Closing a window stays in the app** (080) | Closing a modal could navigate back one step too many and end on the login page — fixed |
| **New AI analysis window** (080–081) | Always in front; chips with the finding key, log source and duration, progress while waiting, readable answer (headings incl. numbered sections, bold, code, lists), actions Copy / Analyze again / Close |
| **`new_issue` Socket.IO event** (080) | Every new finding is sent to logged-in connections (ROOT channel only to superadmins); the mobile app uses it for background notifications |
| **Agent 2026.12.036–037** | Packaged unit `Type=notify`, `WatchdogSec=1200s`, `Restart=always`, `RefuseManualStop=yes` (reload with `systemctl kill -s HUP`, restart with `systemctl kill -s TERM`); announces a stop on SIGTERM; first report right after start; `NOTIFY_SOCKET` is not inherited by check subprocesses |
| **Alert 2026.12.017** | Location and ISP only from local GeoLite2-City / GeoLite2-ASN (no ip-api.com, missing → "Unknown"); Security Center → Home Assistant via webhook automation (`ha_url` + `ha_webhook_id`, no token); bridge reports are partial |
| **Overhealth 2026.12.002** | Reachable machines get a `SERVER:` header in the state sections even when healthy, so earlier findings close on the next run; `stale_hours: 0` only for event files |
| **HW robot** | Purple `offline` state when Sentinel is unreachable (no longer green); optional heartbeat with `sentinel_api.hostname` + `token` shows the device ONLINE |
| **App 2026.12.001–002** | Credentials (API key or Basic) on the Socket.IO connection, no preset server address; background notifications about new findings via `new_issue` |

## What Was New in v2026.12.073 – v2026.12.077 (2026-12-07)

| Change | Description |
|---|---|
| **Socket.IO requires login** | Live updates need a session, an API key or Basic credentials; private messages are sent by admins only; same-origin only (`socketio_allowed_origins` for exceptions) |
| **Root login audit** | `/api/root_audit` only for admin, superadmin and the `read:root` scope |
| **Honest Autofix** | A match with an `auto_execute` rule is only recorded; the action waits for approval. Old "executed" simulations are relabelled `simulated`. An empty allowlist lets nothing through. Queuing a proposal from the chat asks for the target machine |
| **Pattern Editor works** | Enabled custom patterns are matched against the lines of their detector and create findings |
| **No third parties** | Offline map (bundled country outlines, local GeoLite2 via `geoip_db`), bundled highlight.js, Leaflet and Swagger UI, CSP without CDNs; the OpenAPI spec is generated from the real routes |
| **Agent not reporting** | A silent agent (> 180 s) creates a high-severity finding with a notification; agent 2026.12.036 announces a stop, so a manual stop is told apart from a disappearance. The packaged agent unit has a watchdog and refuses `systemctl stop` |

## What Was New in v2026.12.069 – v2026.12.072 (2026-12-06)

| Change | Description |
|---|---|
| **Sensor predictions** | Daily summaries of all infrastructure sensor metrics (365 days); the Predictions & Trends window switches between *Agent hardware* and *Infrastructure sensors*. Metric kinds and groups come from config rules (`metric_kinds`, `metric_groups`); the usual range is derived from history; frozen and unconnected sensors are excluded |
| **Severity on every card** | Each finding card starts with a coloured severity label (Critical / High / Medium / Low) and a matching left stripe, followed by the category; the full message is shown, no longer cut at 120 characters |
| **New documentation** | Rewritten by role (Getting started, For users, For administrators, Components, For developers, Reference), a light modern viewer and diagrams rendered directly in the built-in documentation |

## What Was New in v2026.12.065 – v2026.12.068 (2026-12-05)

| Change | Description |
|---|---|
| **Overview and Chat tabs** | The overview no longer lives in the chat history, so the page no longer jumps on load; a badge shows new chat replies |
| **Numbers that agree** | Top bar, overview and lists use one classification; RT tickets have their own tile (*Critical RT tickets, past SLA*) and are not counted among incidents |
| **Shorter overview** | *Since your last visit* and *Hosts × categories* are one-line summaries with details on click; *Resolved in 24 h* opens the history, *Agents offline* the filtered agents table |
| **Sent notifications** | History of what was actually sent (recipient, target, kind, text, result) for 30 days |
| **Agent 2026.12.032–034** | AI session check no longer waits on DNS every cycle; automatic response bans into every ssh jail (e.g. ssh-remote + ssh-local) instead of a single `sshd` |

## What Was New in v2026.12.057 – v2026.12.064 (2026-12-05)

| Change | Description |
|---|---|
| **Predictions & Trends rebuilt** | What will happen (disk full in N days, SSD end of life, growing sectors), what is changing against last week, stable metrics as one line, host detail with charts and a dashed forecast. See [User Documentation](../user/overview.md) |
| **Predictions notification category** | Forecasts become findings in the new *Predictions* category, daily digest by default; computed by the same code as the window |
| **#recurring fixed** | It counted the agent's confirmations (one a minute), so every lasting finding became "recurring" with severity *high* after three minutes. Now it means the finding came back after being resolved at least twice in 24 hours, and it no longer raises the severity. A one-time migration cleaned the data |
| **Readable findings everywhere** | Review of all findings of the last 30 days: Icinga/Nagios outputs, ports, services, disk capacity, availability, unusual metric values ("Temperature on X is 67 °C, usually around 58.5 °C …"), with the real host instead of the metric category. Notification titles say what and where |
| **Agent is the primary source** | Collector findings that duplicate the agent (reboot/updates, disk capacity, failed services, temperature, ports) are not created for a host whose agent reported in the last 30 minutes (`agent_primary_detectors`) |
| **Failed units by severity** (agent 2026.12.031) | low/medium/high/critical per unit — a failing `dnf-makecache` arrives as low; `checks.system.systemd_severity` extends the levels |
| **Mounts** (agent 2026.12.031) | Default limit 30 s instead of 5 s; all mounts are probed at once |
| **Agent cycle time** (agent 2026.12.030) | The agent measures each round of checks and reports when it is slower than `intervals.cycle_warn_sec` (150 s), naming the slowest checks |
| **Card duration badge** | "for 16 days" instead of "×23967" (a count of confirmations) |

## What Was New in v2026.12.054 – v2026.12.056 (2026-12-05)

| Change | Description |
|---|---|
| **Detectors without data are reported** | `SENTINEL|stale_input` when a loaded detector's input logs have not changed for `input_stale_hours` (default 24); `stale_hours: 0` per detector for event-only sources. See [Sentinel Plugins](../components/plugins.md) |
| **Teams retries detector messages** | Messages detectors send directly to Teams were dropped on error; they now use the same retry queue as other notifications |
| **No third-party lookup in the client list** | The connected-clients window queried an external service for each client's provider from the browser; the page's CSP always blocked it and it would have sent users' IP addresses to a third party. Removed |
| **Quieter log** | An agent re-confirms an active finding every cycle; only a new finding or a change is logged at INFO, re-confirmations go to DEBUG |

## What Was New in v2026.12.053 (2026-12-05)

| Change | Description |
|---|---|
| **Human detector names** | Cards, incident detail, notification filter and digests show e.g. "Disk wear and sectors" instead of AGENT_SSD_WEAROUT_MONITOR, in Czech or English. A detector from another package carries its own name (`display_name`) and can supply readable texts (`popis`). See [Sentinel Plugins](../components/plugins.md) |
| **Digests in the user's language** | The daily digest and the auto-resolved summary follow the language in the notification settings |
| **Readable texts for log detectors** | Honeypot, fail2ban, host offline, system log errors, unusual metric values, service availability, login attacks |
| **Ignored findings** | The Ignored window shows the detector, host, since when, whether it is still reported and its last text. Once a month a reminder lists findings ignored for over 30 days that are still reported |
| **Fix: un-ignore** | "Stop ignoring" removed the key only in memory; it stayed in the database and came back |

## What Was New in v2026.12.051 – v2026.12.052 (2026-12-05)

| Feature | Detail |
|---|---|
| **Readable findings** | Agent findings are shown as a short sentence — what · where · what to do — in Czech or English: notifications in the language chosen in the notification settings, cards and incident detail in the UI language. Works with older agents too |
| **Strict severity model** (agent 2026.12.028) | CRITICAL only for signs of an attack (interactive reverse shell, crypto miner, rootkit, extra UID 0 account, SUID in a temp directory). Everything else at most WARNING; maintenance is INFO |
| **Maintenance category** | Pending updates, reboot needed, needrestart, unattended-upgrades, kernel CVEs and certificates are no longer security incidents. By default they go only to the daily digest |
| **File change details** | Changes of `authorized_keys`, cron, `passwd`, `shadow` and `sudoers` say which keys, lines or accounts were added or removed, when, and who was logged in. Changes made by the package manager are not reported |

---

## What Was New in v2026.12.047 – v2026.12.050 (2026-12-04)

| Feature | Detail |
|---|---|
| **Hardware wear trends** | Agents send disk usage, SMART sectors and SSD wear, ECC errors and CPU temperature every 10 minutes; Sentinel keeps a daily summary for 180 days and reports a disk that will be full within 14 days, bad sectors or ECC errors growing over 7 days, and an SSD reaching end of rated life — with an estimate. The values are charted in the host card |
| **Permanent config fix** | When the same agent finding repeats (3× in 30 days), the incident detail proposes the exact `agent_config.yaml` / Ansible role change as a YAML snippet to copy — allowed ports, ignored root addresses, timer-driven services, failed units, SSH key exceptions, DNS test name, temperature limits |
| **Fewer automatic fix proposals** | `auto_remediation_scope: critical` (default) proposes fixes only for critical and security incidents; the same incident gets no new proposal within `auto_remediation_repeat_hours` (24). Before, over a thousand proposals a month expired unread |
| **PBS backups** | Agent check for Proxmox Backup Server: the newest snapshot of every group must be younger than the limit (per datastore) |
| **Long incident lists** | Shown in batches of 50 with "Show more" |

---

## What Was New in v2026.12.034 – v2026.12.046 (2026-12-04)

A redesign of the web interface in six stages, plus agent and alert changes from production.

### Interface

| Feature | Detail |
|---|---|
| **Overview** | Under a short Sentinel Commander intro at the top of the chat: tiles (critical, security, agents offline, autonomy actions), hourly trend, **since your last visit**, host × category heatmap. It scrolls with the chat and is shown in full |
| **All incidents in one list** | Filter by severity and category, saved views, detail in a side panel with a **timeline** (creation, repeats, acknowledgement, comments, actions, autonomy) |
| **Undo instead of confirm** | Ignore, resolve and delete act immediately; the request leaves after 8 s and can be undone until then |
| **Command palette** | `Ctrl+K` or `/`: commands, hosts, incidents and documentation pages in one field |
| **Host card** | Agent state, version, OS, AI sessions, active incidents and 24 h telemetry charts for one host |
| **Agents table** | Status, version compared with the rest of the fleet, OS, active incidents with the worst severity, last seen; sorting, search, quick filters, grouping by cluster. One request instead of one per agent |
| **Phone** | Bottom bar (Chat, Incidents, Agents, Tools), dialogs as full-screen sheets, system Back closes the top dialog, swipe on incident cards, agent rows as cards |
| **Install as an app (PWA)** | Manifest and service worker; only versioned static files are cached, never pages or data |
| **Themes** | New default `auto` follows the device's light/dark setting; contrast of all themes checked against WCAG AA |
| **Keyboard & accessibility** | `Esc` closes only the top dialog, focus stays in the dialog, visible focus, severity shown by colour, icon and text |
| **Top bar** | The instance name links to the Sentinel repository; documentation is under the book icon |

### Configuration

| Setting | Detail |
|---|---|
| `lifecycle.sys_err_ignore_patterns_extra` | Your own log-noise patterns **in addition** to the built-in set (see [Troubleshooting](../TROUBLESHOOTING.md)) |
| `documentation_url` | Empty by default — documentation is built in (`sentinel-docs` package); the separate website was discontinued |

### Agent (sentinel-agent 2026.12.019 – 2026.12.024)

| Change | Detail |
|---|---|
| **Package only** | No git self-update any more; new versions come only as `.deb`/`.rpm` (by hand or from Ansible). `git_auto_update` is ignored |
| **Updates by severity (RHEL)** | Each pending package once, with advisory ID; Critical → CRITICAL, Important → WARNING. A failing repository no longer reports "everything up to date" |
| **Updates with a grace period (Debian)** | Security updates become a WARNING only after `update_grace_hours` (48 h) — the normal unattended-upgrades cycle is not a finding |
| **Reboot needed on RHEL** | Reported when a newer kernel is installed than the one running |
| **User SSH keys** | `forbid_user_ssh_keys`: on shared login hosts any `~/.ssh/authorized_keys` is a finding; changes to root's keys name the fingerprint of the added key |
| **Robust configuration** | Empty sections no longer stop the agent; `CRIT`/`WARN` accepted; `dns_test_domain` for isolated networks |

### sentinel-alert (2026.12.014)

`[collector] enabled = false` turns off all SSH collection from remote hosts.

### New component (design)

**[Sentinel Aegis](../components/aegis.md)** — a passive network probe (transparent bridge with Suricata) for traffic between devices that run no agent.

---

## What Was New in v2026.11.015 – v2026.12.033 (2026-12-03)

### Notifications per user

Notifications are no longer one set of switches for the whole instance. Every `admin` and `superadmin` configures their own under the user menu → **Notifications** (*What I receive*).

| Feature | Detail |
|---|---|
| **Personal targets** | Your own **Home Assistant** and **e-mail**. Reports (daily, weekly, AI digest) can be subscribed to as well; they go by e-mail and optionally to Home Assistant. You only receive what you are allowed to see in the UI (the ROOT channel only as `superadmin`), and the role is checked again at every send |
| **Home Assistant via webhook only** | Sentinel calls `POST <ha_url>/api/webhook/<id>` and sends **no access token**. A long-lived HA token cannot be restricted and would give the Sentinel server full control of the user's Home Assistant; whoever learns a webhook ID can only trigger one automation. The webhook ID is stored encrypted and never returned by the API. Tokens saved by earlier versions are deleted once at startup and Home Assistant stays off for those accounts until a webhook ID is entered. The settings dialog includes an example automation in YAML. Redirects are not followed |
| **E-mail** | Uses the instance SMTP server (`smtp:` in `config.yaml`, set by an administrator). The user only enters an address |
| **Categories** | `security`, `root`, `agent`, `infra` and `autonomy`, plus a minimum severity, quiet hours and a host/cluster filter (patterns such as `web*`). New accounts start with `security` and `autonomy` — root sessions are an audit record, not a reason to wake a phone |
| **Per-detector states** | Every category and every detector (agent checks included) has its own state: **On** (follows the minimum severity), **Critical only** (the default for anything not chosen explicitly), **Daily digest** and **Off**. Records are always stored; the state decides only what is sent |
| **Critical always gets through** | A critical item passes a muted category, a muted detector and quiet hours. Only visibility (ROOT for `superadmin`) and the host filter apply. The one exception is an explicit **Off** on that particular category or detector — turning something off completely is a deliberate choice per item |
| **Daily digest** | A detector set to *Daily digest* is collected and sent once a day as one message with counts per detector and the latest example, at `notify_digest_hour` (default 8:00). Critical items still go out immediately. Useful for expected events (honeypot hits, fail2ban bans). If sending fails, the items stay queued for the next run |
| **Bursts are grouped** | Per personal target (user × Home Assistant / e-mail) the first message goes out immediately; anything else within the next 2 minutes is collected and sent as one message ("📦 N reports"). Critical items go out immediately, but at most 3 per window. Reports are never grouped |
| **Test button** | Each target can be tested from the dialog before saving |

Instance-wide delivery stays with the administrator: **Microsoft Teams** (categories from `notify_channels`, default `security` and `clusters`) and **MQTT**; **SMTP** is the server used for personal e-mail. Slack, generic outbound webhooks (including the issue lifecycle webhook), PagerDuty, Opsgenie, Grafana annotations, ntfy, Gotify, Telegram, Discord, Matrix and the instance-wide Home Assistant were **removed**; their keys in `config.yaml` are ignored. Inbound webhooks (Grafana, Alertmanager, Zabbix) are unchanged.

!!! warning "Behaviour change — read before upgrading"
    The global per-channel and per-integration switches are gone. The old `homeassistant:` block in `config.yaml` is not read any more — remove it together with its `token`. Every user who wants notifications sets them up in their own account; Home Assistant needs a webhook automation (an example is shown in the settings dialog).

### Autonomous reactions

| Feature | Detail |
|---|---|
| **Off by default** | Configured in the `autonomy:` block of `config.yaml`. Without `enabled: true` nothing runs autonomously and the **Autonomy** menu entry is hidden |
| **Security updates in batches** | A security update finding from the agent triggers `/usr/local/sbin/sentinel-update` on the host over SSH: all packages are upgraded, nothing is rebooted, and the `sentinel` user may run only that script through sudo. Findings are collected into a batch (`batch_delay_s`), a host is updated at most once per `cooldown_hours` (checked again right before running), at most `max_hosts_per_run` hosts per batch — the rest move to the next batch — and hosts matching `exclude_hosts` are skipped. Findings already active at startup are queued too |
| **One summary message** | A batch produces **one** notification for all hosts: packages upgraded, failures and which hosts want a reboot. It goes to the new **Autonomy** category, which is switched on automatically for users who receive `security` |
| **History** | The Autonomy view lists every intervention with its output |
| **Single-step auto-remediation** | Service restarts and `mount -a` now run only with autonomy enabled. *Actions & AI Proposals* appears in the menu only with `auto_remediation_enabled: true` |

### Incidents and security findings

| Feature | Detail |
|---|---|
| **Only critical needs a human** | A security finding of severity low, medium or high that stops being reported resolves itself (for example once the agent reports that updates are installed). Critical incidents still wait for manual acknowledgement. Automatic resolutions are announced in **one summary message** for all hosts per 10-minute window, and only findings that lasted at least 10 minutes are included |
| **Mark as resolved** | A new first item in the issue action menu records who resolved it and when, and moves the issue to history. Unlike ignoring, the detector raises it again if the problem persists |
| **Analyse with logs** | Sends the incident to the model together with the tail of the log it points to (`ANALYZE_LOG_CHARS`, default 3 000 characters). The result opens in a dialog immediately and is stored as a comment |
| **Long comments collapse** | Comments over 160 characters show a preview with an expand link |
| **Local access** | Access from the machine itself (`127.0.0.1`) is still written to the security log and audit, but no longer raises a security finding. Switch with `alert_loopback` |
| **Agent token per host** | The shared `auto_register_token` only registers a **new** host; the response carries `issued_token`, which the agent stores and uses from then on. For an already registered host the shared token is accepted only until it reports with its own token for the first time, so the shared token can no longer be used to send data on behalf of another machine. Hostnames are validated on registration |
| **Pattern tester removed** | `/api/patterns/test` and the Patterns tab are gone; the endpoint evaluated arbitrary regular expressions. The `/metrics` token is compared in constant time |

### Audit and forensics

| Feature | Detail |
|---|---|
| **Custom time window** | The forensics view accepts *from–to* (`since`/`until` in the API) in addition to the preset windows, and shows window statistics: hosts, actors, warnings and a histogram of events over time. Views are tabs side by side |
| **Rotated logs are read** | The security history also reads rotated and compressed `security.log` files, newest first, with a limit across files |
| **Readable table** | Column headers, a sticky header row and wrapping on narrow screens; severity is also shown as a coloured dot next to the time |
| **Timeline correlation** | *Compare with an attack timeline* (in the Audit & Forensics view) takes a report from elsewhere, extracts addresses, accounts, nodes, key fingerprints and times, and matches them against the root audit, API audit, findings and sessions. Indicators with no match are listed separately — they mark gaps in coverage |

### Public status page

`/status` (HTML) and `/status.json` were rewritten. They show only non-sensitive data: overall state and the state of three categories (infrastructure, monitored hosts, security) by highest severity, counts per severity, agents online out of the total, unreachable agents, time of the last data and a 24-hour trend (new and resolved, hourly chart). **No** hostnames, addresses, message texts, versions, or the ROOT and RT channels. Czech and English (`?lang=cs|en`, otherwise from the browser), light and dark mode, mobile layout, refresh every minute.

### Built-in documentation

The book icon in the header (and the instance badge) opens this documentation **inside Sentinel**: menu from the `mkdocs.yml` of the `sentinel-docs` package, full-text search, images and tables, in the UI language. A chapter panel next to the text highlights the chapter being read (collapsed above the text on a phone), a note appears when a page is not translated and is shown in the other language, and `#docs/<page>:<chapter>` links straight to a chapter (shareable, survives a reload). The source directory is `docs_dir` (default `/opt/sentinel-docs/docs`). A separate documentation website is no longer required.

### Interface

| Feature | Detail |
|---|---|
| **Full Czech and English UI** | Around a thousand hard-coded Czech strings (template, scripts, server-rendered issue cards) now go through translations. Switching the language re-renders lists immediately, including the chat greeting and the hourly summary |
| **Appearance per user** | User menu → *Appearance*: presets Dark, Light, Midnight, Terminal, Sepia and High contrast, or custom colours (accent, background, panels, text, muted text, borders, inputs, cards) with a live preview. Stored with the account on the server, so it applies on every device and is embedded into the page — no flash of the default theme on load |
| **New top bar** | Three zones in one row: identity on the left, status badges in the middle, and on the right the event centre, documentation and the **user menu** (role, settings, theme, language, browser notifications, sound, sign-out). Below 1 300 px the status badges move to a second full-width row; on a phone that row scrolls sideways. A clock with date in the header uses the browser time zone |
| **Left panel** | Quick actions are in collapsible groups (Incidents, Security & audit, Infrastructure, Automation & AI, Tools) and the group state is remembered. Log groups open from Infrastructure in a dialog. Rarely used tools were removed from *Monitoring & Tools* |
| **RT tickets as a table** | Request Tracker tickets are a compact table instead of full issue cards: summary (tickets, unassigned, over SLA, new, oldest), filters (queue, status, unassigned only, over SLA only, search in subject, owner and number), rows with a link into RT, status, queue, subject, owner, age and SLA (breach in red, otherwise time left), sorted over-SLA first. Clicking a row expands the full card with actions |
| **Mobile** | The user menu spans the full width under its button, the documentation has a *Contents* button with a slide-in panel, the page is never wider than the screen, issue card actions sit under the text, and the issue action menu is positioned so it is never clipped |
| **Times in the UI language** | All displayed times are converted from UTC to local time and formatted in the UI language rather than the browser locale |

### Telemetry

| Feature | Detail |
|---|---|
| **Normal ranges** | A value inside a metric's absolute normal range is not an anomaly even when it deviates statistically from the average. Default: mains voltage 207–253 V (230 V ±10 %). Configure with `telemetry_normal_ranges` |

### Fixes that matter to operators

| Fix | Detail |
|---|---|
| **LDAP after config reload** | LDAP is re-initialised correctly after a configuration hot-reload |
| **Quieter log** | The internal self-check no longer writes `InsecureRequestWarning` every 30 seconds |
| **DNS checks in the package** | `dnspython` is now a dependency, so DNS checks run from the packaged install |
| **Package upgrade restarts the service** | `postinst` / `%post` runs `daemon-reload` and restarts Sentinel if it is running or enabled, so an upgrade never leaves the old process serving old scripts. A first install does not start the service |
| **API audit failures are reported** | A failure of the API call audit is logged instead of being silently dropped |
| **AI alerts say what happened** | An AI process finding from an agent is shown as a prominent banner and recorded in the chat; "processes were terminated" appears only when the agent really acted, not in `dry_run` |
| **First administrator** | The account from `config.yaml` (`web.username`) is `superadmin`, so a fresh instance with LDAP can assign roles. Roles can be changed directly in the user list. API keys show *created / used / valid until* labels, and a key never used is marked *never* |
| **Tests: 1 297 → 1 655** | |

---

## What Was New in v2026.11.012 – v2026.11.014 (2026-11-15)

| Feature | Detail |
|---|---|
| **Ignoring an issue finally sticks** | It used to mean "hide it in one place": the key went into a JSON file that only `chat_service` knew, applied **when listing**. The detector recreated the same key on its next run, the notification went out and it counted again. There were **three** overlapping mechanisms and none at the source. Ignoring now lives in the database and is checked by `save_problem()` — the single place an issue is created — so an ignored key is never stored, never notifies and never counts. What was ignored before is migrated once, so nothing starts shouting after the upgrade |
| **Issue actions are grouped** | A card carried **eleven icons** side by side with no order, so you could not tell what changes the issue from what merely shows it. The two most used stay inline; the rest moved into a menu split by effect: *find out more* / *edit* / *stop reporting* / *other*. Ignoring and deleting now ask first and say what will happen |
| **Approved action reached the cluster name, not the host** | A capture with `cluster = OTHER` (the default for unmapped hosts) and `node = rpi` passed the cluster into SSH, so it ran `ssh other`. On an instance without `infrastructure_mapping` that hit **every** approved action. The target is now resolved as mapping → `localhost` → the action's `node` → cluster; if none yields a host the action is refused with a clear message |
| **MQTT did not work from the package** | `paho-mqtt` was missing from `requirements.txt` — `install.sh` installed it separately, so a manual install worked and the package (own venv) did not. The UI also could not tell "library missing" from "broker unreachable"; both looked like *not connected* |
| **A missing minifier left a blank UI** | The template loads `script-*.min.js`. When minification is skipped and the files do not exist, Flask returns an HTML error page, the browser refuses it on MIME grounds and **no script loads at all**. `rjsmin`/`rcssmin` are now dependencies, and if minification still fails the unminified files are copied under the expected names — slower beats broken |
| **Undervoltage only from real mains sensors** | `ha_detector` treated every entity named `voltage` as mains, so a motherboard rail (0–12 V) on a powered-off machine reported "undervoltage 0.0 V". It now needs an explicit whitelist, or **history**: the entity must at some point have shown at least 100 V |
| **Tests: 1 284 → 1 294** | Plus 15 in `sentinel-plugins` and 158 in `sentinel-alert` |

!!! warning "Behaviour change"
    `cluster = UNKNOWN` without a node is now refused. It used to run the command **on the server itself** — executing someone else's command locally just because the target is unknown is worse than refusing.

---

## What Was New in v2026.11.009 – v2026.11.011 (2026-11-15)

| Feature | Detail |
|---|---|
| **Detectors are a separate package** | Sentinel now keeps only the base: `base.py` (the source of `api.BaseDetector`) and the two detectors it makes no sense to run without — `system_detector` and `services_detector`. The other ten moved to the `sentinel-plugins` repository and install from their own `.deb`/`.rpm`. A detector fix no longer means releasing all of Sentinel, and a Sentinel release no longer overwrites detectors somebody added. See [Sentinel Plugins](../components/plugins.md) |
| **`plugin_dir` may be a list** | It used to be a single directory, which is what forced site-specific detectors to be copied **into** Sentinel's directory — the arrangement behind two production incidents. Directories are now searched in the order given; a plain string behaves as before |
| **Hailo: JSON tasks return JSON** | `hailo-ollama` ignores both `format` and `response_format`, so remediation and severity classification came back wrapped in markdown and `process_ai_proposal()` could not parse them. A system message keyed on `context.source` is the only lever that works; it has to be single-line, because an LF in `content` breaks hailo-ollama's internal rendering. Measured with the production prompt: three cases out of three returned no JSON without it, valid JSON — and faster — with it |
| **Control tokens stripped** | Small models occasionally leak their own control markers into the reply (`<turn\|>`, `<\|im_end\|>`). They are now removed from every response, not just the Hailo path. The filter is narrow, so ordinary `<br>` survives |
| **Packages for six components** | `.deb` and `.rpm` for Sentinel, agent, alert, overhealth, console and plugins, published as releases and into a Debian/RPM registry. See [Deployment](../admin/installation.md) |
| **A config typo no longer takes the service down** | `plugin_dir` written as a list raised `TypeError` inside `_validate_config()`. That function runs on `import sentinel.config`, so the exception killed the whole application — and with `Restart=always` that is a restart loop with no web and no agent intake. Validation and schema checking are now guarded: if they fail, it is logged and the configuration is used anyway. Diagnostics must not kill what they diagnose. Paths are also type-checked: `plugin_dir` accepts a string or a list of strings, `log_dir` and `data_dir` only a string, anything else is an `error` and the default is used |
| **`--check-config`** | `python3 -m sentinel --check-config` prints the validation findings, `plugin_dir` and the detector count, and exits non-zero on an error or a missing file. Verifying by importing `sentinel.config` is exactly what does not work — validation is deliberately non-fatal, so the import succeeds on a broken config |
| **Tests: 1 260 → 1 275** | Plus 10 in `sentinel-plugins`, which now has its own suite, and 102 in `sentinel-agent` |

!!! warning "Upgrade order"
    Install `sentinel-plugins` **before** upgrading to v2026.11.010. A detector that `config.yaml` requires but whose file is nowhere in `plugin_dir` raises `SENTINEL|detectors_missing` (critical).

---

## What Was New in v2026.11.005 – v2026.11.008 (2026-11-13)

| Feature | Detail |
|---|---|
| **`read:root` scope — full view without write access** | The role is derived from the **key's scope**, not from its owner. But only scopes that also grant writing mapped to `admin`/`superadmin`, so a read-only tool had to choose between the complete picture and a smaller blast radius if the key leaked. The new `read:root` stays in the `viewer` role and handles ROOT visibility as a separate permission. An `admin` may issue it — they already see ROOT in the UI, so a read-only key with the same reach is not an escalation |
| **Server version in `status_check`** | `GET /api/status_check` now returns `version`. Until then clients guessed the server's capabilities from whether a particular field was present — it worked, but it was detection by touch |
| **Raw fields in `/api/v1/issues`** | `first_seen`, `occurrence_count`, `plugin_name`, `db_severity`, `acknowledged_by` and `snoozed_until`. Without them a client could not compute a problem's age or sort by real severity, and had to fetch them with a second call. `severity` stays derived from the channel for the mobile app; the real DB value sits beside it as `db_severity` |
| **`?include_ignored=1`** | Returns ignored issues too, marked with an `ignored` flag. Deliberately opt-in: without the parameter nothing changes, so existing clients do not suddenly show items their user has hidden |
| **Two buttons on issue cards did nothing** | The "add inline comment" icon and the colour-label dot rendered `onclick` handlers for functions that did not exist in the frontend at all. The click ended in a console error — no message, no request to the server — while both backends were finished. A new test now walks every `on*="fn(…)"` attribute and checks that the function exists |
| **Comments shown on the card** | They could only be read by opening the badge, so anyone scanning the list did not know somebody had already written something. They now render on the card in their own colour: the last three, the rest behind a link to the modal. Loaded with a single query for the whole list |
| **A comment being typed survives the refresh** | The modal re-renders every 3 seconds and the comment row renders closed, so the refresh closed it along with the text. More than three seconds of typing was impossible. The refresh now remembers open rows, their contents, the caret position and focus |
| **Tests: 1 229 → 1 260** | Covering the `read:root` scope (above all that it cannot write), the raw fields and `include_ignored`, comments on the card, and the existence of functions behind `onclick` |

---

## What Was New in v2026.10.001 – v2026.11.004 (2026-11-12)

| Feature | Detail |
|---|---|
| **Prompt injection: logs as data, not instructions** | `ai_guard.wrap_untrusted()` existed, but only diagnostics, knowledge and incident analysis used it. Chat bypassed it — the log tail, alert lines, the open file's contents and the autofix message all went into the prompt bare, in the same message as the user's question, so an "ignore previous instructions" line from a log was indistinguishable from an instruction. All paths are now fenced, system prompts carry `UNTRUSTED_RULE`, and the reply stored in history goes through `sanitize()` |
| **Fencing applies to every prompt** | After the chat fix about 15 places remained where `last_line` or log content reached the model bare — escalation, remediation, cause chain, pattern suggestions, the daily digest, re-analysis, root cause, bulk analysis, clusters, runbooks, postmortems. All now go through `ai_guard.untrusted()`. Only what does not come from logs stays unfenced: telemetry, trends, comments by signed-in users, and static evals |
| **Warning on risky commands in replies** | `ai_guard.risky_commands()` runs code blocks and inline commands from the reply through `safety.classify()`; risky ones get a warning under the answer. The model runs nothing itself, but the user copies the command — autofix had a risk score, free chat did not |
| **"AI users" overview** | A new view: who runs AI on which machine, with which tool and model, and for how long. It covers interactive CLI agents, local LLM runtimes, MCP servers, and processes holding a connection to a provider API that cannot be recognised by name. The data arrives from the agent outside the issue table, so nothing alerts and nothing lingers |
| **Session identity** | A session is identified by `(host, pid, started_at)`. A pid is recycled after a reboot; a process start time does not change between polls — so a repeated poll only confirms the row. `started_at` is stored as an empty string rather than `NULL`: two `NULL`s are not equal in a `UNIQUE` index, so a session with an unknown start time could not be deduplicated |
| **Collapsible overview by technology** | The modal nests **technology → agent → user → session**, each level carrying a "running / total" count. With hundreds of concurrent processes a flat list is unreadable. What the user collapses stays collapsed across refreshes |
| **Header count did not match the view** | The badge counted every running session, but the endpoint capped rows per host without distinguishing state — a host with hundreds of processes returned only the cap. The cap now applies to finished sessions only; running ones always pass |
| **Sessions left behind by a dead agent** | A session is closed by being absent from its host's next snapshot. If an agent stops reporting altogether, no snapshot arrives and its sessions stay "running" forever. Anything unconfirmed for longer than `ai_sessions_stale_minutes` (30) is now closed |
| **Self-service API keys** | Users manage their own long-lived keys for scripts (`X-API-Key`); the secret is shown once, at creation. Passing a key in the URL is restricted — query strings end up in proxy and browser logs |
| **Request Tracker integration** | Ticket listing with queue and text filters, commenting with the author recorded, taking ownership, and status changes |
| **Less detector noise** | Resolved disk findings disappear, loopback ports are no longer treated as new, container temperature is not measured against the host, and known messages no longer raise issues |
| **Remediation plan for viewers** | The `viewer` role could have a plan generated but not displayed. Plus parameter validation on `logs/view` and a fix to the default role assigned on LDAP login |
| **Tests: 1 188 → 1 229** | New ones cover the AI session store (identity, closing, retention), untrusted-data fencing, and the quieter detectors |

---

## What Was New in v2026.09.001 – v2026.09.016 (2026-09-08)

| Feature | Detail |
|---|---|
| **Process freeze on DB `close()` (critical)** | An instance with a large database died several times a day and its UI was unreachable in between. `sqlite3.Connection.close()` does **not** release the GIL, and Sentinel held no long-lived DB connection — so every per-request `close()` was the *last* connection and SQLite ran a full WAL checkpoint under it, freezing the whole process. Fix: `state_base._ensure_keeper()` opens one connection at startup and keeps it open. Measured on a 111 MB database: `close()` went from 0.233 s to 0.000 s |
| **One freeze, three symptoms** | The same GIL hold explained all of it: the web thread never reached `accept()` (accept queue grew toward 128, then `Connection refused`), the watchdog thread never sent a ping (SIGABRT after 300 s), and the signal handler never ran (SIGTERM ignored for 91 s → SIGKILL) |
| **File Integrity Monitoring — implemented** | FIM had config, documentation and tests but **no implementation**; its only caller was the dead `scheduler.py` removed in v2026.08.003. `watcher.fim_check()` now hashes watched files (SHA-256) against a baseline in `kv_settings['fim_state']`, runs every minute from the main loop, and raises `FIM_CHANGE\|<path>` issues in the `security` channel with severity `high` |
| **Root audit stops re-inserting** | The agent path closed and re-inserted every active session on **every** report — one host produced 126 rows in 36 minutes and the table reached 105 000 rows. Sessions are now reconciled by `(server, tty, login time)`: an ongoing session is confirmed, a new one inserted, an unreported one closed. Row growth dropped to zero |
| **Session length finally means session length** | `connected_at` used to be reset on every poll, so "duration" showed time since the last report. It now holds the **actual login time** parsed from the agent's message |
| **Stale root sessions expire** | Sessions a detector stops reporting stayed `is_active=1` forever — daily pruning only deletes `is_active=0`, so it skipped them (records 67 days old were still shown as active). New `root_audit.last_seen` plus a per-minute sweep controlled by `root_audit_stale_minutes` (default 30) |
| **Detector vs. agent origin** | Both paths write to `root_audit` but store different things in `server`: a detector writes the cluster name, an agent the hostname. New `root_audit.origin` column tells them apart; for detector records the cluster **is** the `server` value, which also fixed one cluster falling into `INFRA` (a domain-based rule never matched the bare cluster name) |
| **History grouped and limited per cluster** | The session history modal groups records into collapsible **cluster → server** sections. The global `LIMIT 100` gave the whole window to one busy cluster; it is now the last `root_audit_history_per_cluster` (default 30) **per cluster**, with active sessions always shown |
| **`ollama_extra_body`** | New config key that merges extra fields into the OpenAI `/v1` request body. Needed for reasoning models: `qwen3-32b` without `chat_template_kwargs.enable_thinking=false` emits `<think>` blocks **inside `content`** (not `reasoning_content`), which would land in chat, in the daily digest and in auto-severity classification |
| **Invented hosts detected without a lead-in word** | `ai_verify` only flagged a hallucinated machine when the model introduced it ("on machine web-server-03"). A bare "check db-master-01" passed, because any hyphenated token without a dot was discarded as a command. Such a token now passes when it has a **numeric segment**; `read-only`, `dry-run` and `self-signed` stay filtered. The hostname regex is Unicode-aware |
| **Plugin log modal** | New `/api/plugins/<name>/log` endpoint and a **Log** button in the Detectors & Plugins table |
| **Agent version badge** | The agent detail modal compares an agent's version against the most common version among online agents and shows ✓ current or ⬆ newer |
| **"Communication error" under a finished answer** | The answer rendered in full and the error appeared **below** it; nginx logged `upstream prematurely closed connection` on `/api/chat/stream`. An SSE generator is evaluated **after the view returns**, when Flask's request context is gone — but right after emitting `done` it called `log_event(..., user=g.username)`, which raises `RuntimeError`, kills the generator and cuts the connection mid-stream. The username is now captured before the generator is defined; the same bug was in the SSH-output stream in `actions.py`. A test walks both generator bodies and fails if they touch `g` |
| **Chat answered from the KB instead of from issues** | The streaming chat path — the one the web UI uses — assembled context from conversation history, knowledge base and the question only: **active issues were not in it at all**. Asked to analyse current problems, the model answered from the only thing it had, KB documents about user accounts and storage quotas. The older non-streaming path did send an alert summary, so the UI had *less* context than the path it replaced. `ChatService.build_alerts_context()` is now shared by both |
| **Request queue showed a different queue** | The modal printed the in-memory counter as "AI queue" but listed rows from the DB `task_queue` — two unrelated things, so it reported "AI queue: 1" above "Queue is empty" while a request really was running. It now lists the actual in-flight AI requests, with `waiting` (queued on the semaphore) distinguished from `processing` |
| **AI queue counter leaked** | `chat_queue_depth` was incremented before `llm_semaphore.acquire()` and decremented after it — any exception in between left the counter up forever. The same `finally` released a semaphore that may never have been acquired, silently raising the concurrency limit |
| **Autofix suggestion shown as raw text** | Models write shell regexes into JSON strings (`"grep -i 'a\|b'"`); `\|` is not a valid JSON escape, so `json.loads` failed and the suggestion appeared verbatim with command `N/A`. `extract_json()` now retries with lone backslashes doubled, leaving valid escapes intact |
| **Tests: 1 087 → 1 165** | Includes 11 long-failing tests that were never green: 9 FIM tests targeted a function that had never existed, 2 `ai_verify` tests covered the detection gap above |

---

## What's New in v2026.08.006 (2026-08-19)

| Feature | Detail |
|---|---|
| **Watchdog ABRT crash fix (critical)** | Sentinel crashed every 5–38 min with `Failed with result 'watchdog'`. Root cause: non-blocking socket for systemd notify — under WebSocket thread load, `EAGAIN` was silently swallowed, all pings lost, systemd sent SIGABRT after 120 s. Fix: `sock.settimeout(1.0)` — send waits max 1 s, then recovers the socket. Pings never get dropped |
| **Configurable cluster detection** | `host_cluster_rules` in config.yaml — list of `{pattern, cluster}` rules for mapping hostnames to clusters. Priority: explicit `cluster` field → `[CLUSTERNAME]` prefix in `last_line` → config rules → `default_cluster`. No hardcoded cluster names |
| **`api.get_cluster_from_host()`** | Shared function in `sentinel/api.py` — plugins call it instead of their own hardcoded `_cluster_from_host()` methods. `detector_icinga` and `detector_who` migrated |
| **`ignored_host_services`** | New param in `detector_icinga` config — suppresses specific services on specific hosts (`service_pattern@host_pattern`). Eliminates false positives for services that don't run on certain node types |
| **Stale ROOT sessions after restart** | `detector_who`: after restart, `_scan_prev` was empty → stale sessions from DB never closed. Fixed by seeding from `api.get_active_keys()` at first scan |
| **Slurmctld debounce** | `detector_cluster`: `Slurmctld ping: DOWN` reported only after `slurmctld_threshold` (default 2) consecutive DOWN scans — transient ping failures no longer create issues |
| **Issue buttons fix** | Delete/ignore buttons in issue modals now call direct REST endpoints (`/api/issues/<key>/delete`, `/api/issues/<key>/ignore`) instead of routing through chat |
| **2-level issue grouping** | Incident Matrix and all modals group issues into CLUSTER → DETECTOR tree. Cluster folders always open, detector folders collapse at ≥5 issues |
| **Folder state preserved** | Modal auto-refresh (3 s) now tracks explicitly closed folders — they stay closed across refreshes |
| **Agent systemd unit names** | `agent_systemd_global_monitor`: `--plain` flag + position `[1]` parsing — shows actual unit names instead of `●, ●, ●` |
| **Missing plugins deployed** | Only 4/15 plugins were deployed. `deploy-auto.sh` now syncs all `detector_*.py` and protects them from deletion |
| **Teams test notifications removed** | `__main__.py` no longer sends to non-existent `tests` channel on startup/shutdown |

---

## What's New in v2026.08.003 (2026-08-17)

| Feature | Detail |
|---|---|
| **Issue lifecycle auto-close** | Four mechanisms: age cap for event-type issues, detector reconciliation (HA, capacity), periodic auto-recheck, and tighter `system_detector` matching (word-boundary regexes + configurable ignore-list). Production: **47 → 21 active issues** |
| **Reasoning models in chat** | API key detection for v1 interface; `reasoning_content` streamed with a `reasoning` flag and rendered in a muted block above the answer |
| **Mobile UI fixes** | Issue cards and modal on mobile were clipped/unreadable — shared CSS classes, secondary actions hidden under 480 px, `.issue-msg` excluded from badge truncation |
| **Dead `scheduler.py` removed** | Module was never imported; it referenced three non-existent symbols. Two real fixes (retention constant, auto-recheck hookup) were silently stuck inside it. Functional tasks moved to `chat_service.py` loop and new `issue_lifecycle.py` |
| **Three scheduled tasks now actually run** | Hourly joke, DNS check, daily AI digest — all existed but were only scheduled in the dead module |
| **Memory leak fixes** | `_GEO_CACHE` hourly prune and `user_sessions` GC now run (were the only cleanup paths, both stuck in dead scheduler) |
| **Tests: 1 050 → 1 087** | New `test_issue_lifecycle.py` (21 tests); total 1 087 |

---

## What's New in v2026.08.001 (2026-08-03)

| Feature | Detail |
|---|---|
| **Tests: 938 → 1 050** | 112 new tests covering knowledge base, infra audit, and dependency mapping modules |
| **80/100 AI roadmap items** | Up from 66/100 in v2026.07 |
| **3 critical SSH bugs fixed** | SSH broken July 30–Aug 1 in diagnostics + remediation; fully resolved |
| **`knowledge.py`** | Runbooks, prevention hints, training pairs, KB transfer to/from other instances |
| **`infra_audit.py`** | Config drift detection, zombie process auditing, cert expiry, post-reboot checklist, docs accuracy check |
| **`dependencies.py`** | Inferred host dependency graph, blast-radius calc, simulated shutdown impact |
| **`host-setup.md`** | New guide: preparing monitored hosts for AI diagnostics (sentinel user, sudoers, journal group) |

---

## What's New in v2026.07.001 (2026-07-31)

### AI Layer — 21 New Modules

| Module | What it does |
|---|---|
| `ai_guard.py` | Prompt-injection defence for log content, hourly action cap, loop detection |
| `ai_verify.py` | Hallucination check — validates AI claims against known infrastructure |
| `ai_profiles.py` | Context-window profiles per task type (triage, deep analysis, chat) |
| `ai_runtime.py` | Response cache, consistency guard, token budget, model routing |
| `diagnostics.py` | Fixed read-only command catalog — AI picks command IDs, never writes raw shell; executes and interprets real output |
| `fix_verify.py` | Post-fix verification ~15 min after each remediation attempt; failures fed back as anti-patterns |
| `remediation.py` | Graduated ladder: observe → reload → restart → reboot |
| `remediation_plan.py` | Rollback, contextual risk assessment, dry-run mode, work queue |
| `policy.py` | Block explanation, allowlist/auto-execute proposals |
| `escalation.py` | Escalation with context (what was already tried + why it failed) |
| `correlate.py` | Change correlation, causal chains, cross-host patterns |
| `incident_analysis.py` | Common denominator finder, incident timeline, cascade detection, ranked hypotheses |
| `trend_detect.py` | Silent degradation (regression + r²), missing-signal detection |
| `baseline.py` | Per-host normal profile, seasonality detection, auth-log audit |
| `alert_quality.py` | False-alarm mining from historical data |
| `playbooks.py` | Procedures learned from manual fixes — builds institutional memory |
| `foresight.py` | Capacity forecast, weekly infrastructure outlook |
| `unmatched.py` | Random sampling of log lines that no plugin catches |
| `rag_utils.py` | Compression, hybrid search, citations, chunk management |
| `knowledge.py` | (preview in 07, promoted to stable in 08) |
| `infra_audit.py` | (preview in 07, promoted to stable in 08) |

### Scale

- Tests: **317 → 938** (+621 new tests covering the full AI layer)
- AI roadmap: **66/100** items complete
- Full decision audit trail for every AI action
- All AI modules fully integrated into the maintenance loop (`chat_service.py` + `issue_lifecycle.py`)

---

## What's New in v2026.06.024 (since v2026.06.005)

### Security Hardening

| Feature | Detail |
|---|---|
| **2FA / TOTP** | Full stack: pyotp (RFC 6238), QR code enrollment (Google Authenticator / Authy), two-step login flow, `user_totp` DB table, admin can disable 2FA per user |
| **bcrypt password hashing** | `web.password_hash: "$2b$12$..."` takes priority over plaintext; "Hash password" button in Settings generates the hash; viewer password analogous |
| **CSRF protection** | Token in session + SameSite=Strict cookie + global `fetch` wrapper adds `X-CSRF-Token` to every POST/PUT/DELETE |
| **Brute-force protection** | Form login + Basic auth: IP ban after 5 failed attempts for 300 s; auto-register rate limit 10/min per IP |
| **XSS hardening** | All AI replies escaped via `html.escape()` before `innerHTML` — log content is attacker-controlled |
| **SSH hardening** | `ssh_utils.py`: `accept-new` + `UserKnownHostsFile` instead of `StrictHostKeyChecking=no`; `ssh-keyscan` on agent registration; known_hosts UI (view / rescan / delete keys) |
| **API key scopes** | Fine-grained: `read:issues`, `write:actions`, `admin:users` — with backwards compatibility |
| **Secrets handling** | `{SECRET:ENV_VAR}` substitution in config.yaml (vars deleted from `os.environ` after use); `/api/config/view` masks password/token/secret/api_key as `***` |
| **Session control** | Absolute 12 h timeout (`security.session_max_hours`), role refresh from DB every 5 min, revoked sessions persisted in DB |
| **Audit trail** | `config_audit` table (who, when, IP, which keys), 403/401 access audit, audit trail viewer in Settings |
| **SSRF + input validation** | `/api/admin/validate_url` rejects private IP ranges; hostname regex validation on all SSH/ingest endpoints; `int_param()` bounds-checking on 20+ endpoints |
| **Security self-check** | `/api/admin/security_check` returns security grade A/B/C/D |

### Notifications & Integrations

| Feature | Detail |
|---|---|
| **Outbound channels** | Instance-wide: MS Teams · MQTT · SMTP server. Per user (each sets their own in the UI): Home Assistant via a **webhook automation, no access token** · e-mail. Filters per user: categories, minimum severity, hosts, quiet hours, per-detector state (on / critical only / daily digest / off) — critical gets through unless explicitly turned off for that item |
| **Inbound webhooks** | `/api/inbound/grafana` (legacy + unified alerting) · `/api/inbound/alertmanager` (Prometheus AM) · `/api/inbound/zabbix` (Media Type flat JSON) |
| **Reliability** | Retry queue with exponential backoff (30 s/120 s/300 s, max 3 attempts); per-severity throttling (critical/security/root 15 min, high 1 h, medium/low 4 h) |
| **Gitea issue sync** | Critical issues automatically opened in a Gitea repository |
| **Prometheus** | `GET /metrics` scrape endpoint + pushgateway export |

### Analytics, Agent Fleet, Operations

- Health score per host (A–D grade), 7-day issue forecast, SLA & alert-fatigue reports
- Batch SSH (50 hosts, ThreadPoolExecutor), per-agent thresholds, CVE scanner, package inventory
- `/healthz` probe, config backup/restore with snapshots, SIGHUP hot-reload, FIM, Ansible runner
- Composite DB indexes, WAL tuning, HTTP caching (ETag + 304), SocketIO backpressure, virtual scroll

### Engineering Quality

- **1 294 automated tests** (v2026.11.014) — route, security, integration, AI layer, issue lifecycle, benchmark
- CI pipeline — `pytest` + `node --check` + `make build`, `pre-push` git hook
- Linting — ruff (Python), ESLint, pinned `requirements.txt`

---

## Feature Overview

| Area | Capabilities |
|---|---|
| **AI Inference** | Hailo-10H NPU (hailo-ollama) · CPU Ollama · external API · runtime model switch |
| **RAG Knowledge Base** | ChromaDB + nomic-embed-text · BM25 TF×IDF fallback · custom file upload (.md/.txt/.pdf/.docx/.csv) · one-click reindex |
| **AI Safety** | Prompt-injection defence · hourly action cap · loop detection · hallucination check · full audit trail (`ai_guard.py`, `ai_verify.py`) |
| **AI Diagnostics** | Fixed read-only command catalog — AI picks IDs, never raw shell; executes and interprets real output (`diagnostics.py`) |
| **AI Verification** | Post-fix check ~15 min after each remediation; failures flagged as anti-patterns (`fix_verify.py`) |
| **AI Remediation** | Graduated ladder: observe → reload → restart → reboot · rollback · dry-run · contextual risk (`remediation.py`, `remediation_plan.py`) |
| **AI Correlation** | Causal chains · change correlation · cross-host patterns · cascade detection · incident timelines · ranked hypotheses (`correlate.py`, `incident_analysis.py`) |
| **AI Baselining** | Per-host normal profile · seasonality · silent degradation (regression + r²) · missing signals (`baseline.py`, `trend_detect.py`) |
| **AI Foresight** | Capacity forecast · weekly outlook · false-alarm mining · unmatched log sampling (`foresight.py`, `alert_quality.py`, `unmatched.py`) |
| **Knowledge Base** | Runbooks · prevention hints · training pairs · KB transfer between instances (`knowledge.py`) |
| **Infra Audit** | Config drift · zombie processes · cert expiry · post-reboot checklist · docs accuracy check · dependency blast-radius (`infra_audit.py`, `dependencies.py`) |
| **Hybrid Telemetry** | Pull (inotify logs) + Push (agents via Bearer token) · multiple IPs per agent · agent version tracking (SHA) · version drift badge in agent detail |
| **Autofix** | AI proposes fix → admin Approve/Reject → SSH exec on mgmt node · allowed-commands allowlist · autonomous exec |
| **Predictive Analytics** | TTC (Time-To-Critical) for disks · Mann-Kendall trend test · linear regression forecast · capacity planning |
| **Security Profiler** | Brute-force, sudo abuse, CVE scan, unauthorised ports, honeypot, FIM, SSL expiry |
| **Notifications** | Instance: Teams + MQTT · per user: Home Assistant (webhook) + e-mail · 3 inbound webhooks · retry queue · per-severity throttle · grouping of bursts · daily digest |
| **Prometheus** | `GET /metrics` scrape + pushgateway export; auth via scrape_token |
| **Dashboard** | Stat cards · interactive min/max/avg charts · trend chart · donut · health trend · flapping widget · live clock |
| **Auth** | viewer / admin / superadmin · LDAP (lldap + OpenLDAP) · **2FA/TOTP** · **bcrypt** · rate-limit + IP ban · **CSRF** |
| **Issue Workflow** | `active` → `acknowledged` → `validating` → `resolved` · escalation rules · 2-level CLUSTER→DETECTOR grouping |
| **Auto-Remediation** | One-shot SSH fix · allowed_commands with `auto_execute` · AUTOFAIL issues · SSH jump host (ProxyJump) · Ansible runner |
| **Plugin Hot-Reload** | `POST /api/plugins/reload` · SIGHUP full reload · Pattern Editor with regex tester + AI pattern suggestions |
| **Telemetry** | Anomaly detection (3σ) · fixed thresholds · per-agent thresholds · InfluxDB export · heatmap · health score history |
| **Topology** | Agent topology map · plugin dependency graph · SNMP CDP/LLDP · Canvas force-directed graph |
| **SSH Actions** | Jump host (ProxyJump) · SSH modal (admin+) · streaming output (SSE) · **batch SSH** · known_hosts management |
| **API Docs** | `GET /api/docs` — Swagger UI · `GET /api/openapi.json` — OpenAPI 3.0 spec |
| **Hailo TUI** | `hailo_models.py` — Unicode TUI model manager: htop-style CPU/Mem bars, RX/TX, NPU arch+FW, TPS benchmark |
| **UI i18n** | Czech (default) · English toggle · `localStorage` persistence · timezone display config |
| **Security** | Symlink containment · upload limit (5 MB) · secure_filename · timing-safe token verify · CSP headers · secrets masking · SSRF guard |

---

## Architecture

```
  Log files ──inotify──▶ watcher.py ──▶ plugins[] ──▶ api.report_problem()
  Remote agents ──POST──▶ /api/v1/agent/ingest              │
  Grafana/AM/Zabbix ──POST──▶ /api/inbound/*                │
                                                            ▼
                                                   state.py (SQLite WAL)
                                                            │
                         ┌──────────────────────────────────┤
                         ▼                                  ▼
               ollama_service.py                   Flask + SocketIO :5050
               (AI worker pool)                    (chat_service.py + routes/)
                         │                                  │
         ┌───────────────┼───────────────┐         ┌────────┴────────┐
         ▼               ▼               ▼         ▼                 ▼
  hailo-ollama      Ollama CPU      external   issue_lifecycle   notifier.py
  (NPU :8000)       (:11434)        API        + maintenance    (Teams/MQTT/users)
```

### Core modules

| File | Responsibility |
|---|---|
| `chat_service.py` | Flask/SocketIO app factory, RBAC, WebSocket |
| `auth.py` | Authentication, LDAP, 2FA/TOTP, bcrypt, sessions, API key verify |
| `state.py` (`state_base/issues/agents`) | SQLite WAL orchestration — issues, telemetry, agents |
| `watcher.py` | inotify filesystem events, hot config reload, FIM |
| `plugin_manager.py` | Dynamic plugin loading, pattern routing, hot-reload |
| `ollama_service.py` | AI worker thread pool, model switching |
| `rag.py` | ChromaDB, nomic-embed-text, BM25 fallback |
| `actions.py` | Autofix lifecycle — create, approve, reject, SSH exec |
| `notifier.py` | All outbound notifications + retry queue + throttling |
| `issue_lifecycle.py` | Issue auto-close: age cap, detector reconciliation, periodic auto-recheck |
| `ssh_utils.py` | Central SSH security — `build_ssh_cmd()`, host key scanning |
| `analytics.py` | TTC, Mann-Kendall, Z-Score, health score, forecast |
| `topology.py` | Agent topology builder, SNMP CDP/LLDP |
| `routes/` | Flask Blueprints: main, issues, agents, actions, system, export, integrations, chat |

### AI layer modules (v2026.07+)

| File | Responsibility |
|---|---|
| `ai_guard.py` | Prompt-injection defence, action cap, loop detection |
| `ai_verify.py` | Hallucination check against known infrastructure |
| `ai_profiles.py` | Context-window profiles per task type |
| `ai_runtime.py` | Response cache, consistency, token budget, model routing |
| `diagnostics.py` | Fixed read-only command catalog — AI picks IDs, not raw shell |
| `fix_verify.py` | Post-fix verification; failures feed back as anti-patterns |
| `remediation.py` | Graduated remediation ladder with rollback |
| `remediation_plan.py` | Risk assessment, dry-run, work queue |
| `policy.py` | Block explanation, allowlist/auto-execute proposals |
| `escalation.py` | Escalation with prior-attempt context |
| `correlate.py` | Change correlation, causal chains, cross-host patterns |
| `incident_analysis.py` | Timeline, cascade detection, ranked hypotheses |
| `trend_detect.py` | Silent degradation, missing signals |
| `baseline.py` | Per-host normal profile, seasonality, auth-log audit |
| `alert_quality.py` | False-alarm mining from historical data |
| `playbooks.py` | Procedures learned from manual fixes |
| `foresight.py` | Capacity forecast, weekly outlook |
| `unmatched.py` | Sampling of uncaught log lines |
| `rag_utils.py` | Compression, hybrid search, citations, chunking |
| `knowledge.py` | Runbooks, prevention hints, KB transfer |
| `infra_audit.py` | Config drift, zombies, certs, post-reboot check |
| `dependencies.py` | Host dependency graph, blast-radius, shutdown simulation |

---

## Data Flow

### A. Ingest & Detection

1. Log line written to `/var/log/sentinel/logs/` → inotify event
2. `watcher.py` reads new lines via `mmap`
3. `PluginManager` routes lines to matching detectors by file mask
4. Detector generates unique key (e.g. `DISK_FULL|server01|/data`)
5. State written to `problems` table → task pushed to `task_queue`
6. Push path: agents POST `/api/v1/agent/ingest` (or `/api/v1/ingest/bulk` for batches); `metrics` payload is checked against per-agent thresholds

### B. AI Inference + RAG

1. AI worker fetches task from `task_queue`
2. Loads prompt template by channel (security, clusters, infra, root, icinga)
3. RAG: ChromaDB query → relevant context injected into system prompt
4. Prompt dispatched to Ollama (NPU/CPU/external)
5. If response contains remediation script → `actions.py` creates `pending` action

### C. Remediation Feedback Loop

1. `actions.py` creates DB record with proposed SSH command
2. Frontend emits `new_action` WebSocket event to Web UI
3. Admin with `admin` or `superadmin` clicks Approve or Reject
4. On Approve: SSH connection to management node → command execution (allowlist pre-validated)
5. STDOUT/STDERR logged → incident enters `validating` state

### D. Notification Pipeline

1. Issue saved → `notifier.notify()` — the single dispatch path: Teams (categories from `notify_channels`), then the personal targets of every user whose filters match
2. Per user: visibility (ROOT only for `superadmin`), category, detector state, minimum severity, quiet hours and host filter — critical passes unless explicitly turned off
3. Per-severity throttle applied (critical 15 min … low 4 h)
4. Failures enter the retry queue (30 s → 120 s → 300 s backoff)
5. Bursts are grouped per personal target (2-minute window); *daily digest* items are sent once a day at `notify_digest_hour`

---

## Issue Workflow

```
  detected ──▶  active  ──▶  acknowledged (✓✓ button)
                   │                │
                   │           validating ──▶ resolved
                   │
                   └──▶ (auto-resolved by detector or expiry rule)
```

**Escalation rules:** If an issue stays `active` or `acknowledged` for more than N hours without resolution, its severity is automatically raised to the next level.

Critical issues can be mirrored into **Gitea**.

---

## Installation

```bash
git clone <repo> /opt/Sentinel
sudo bash /opt/Sentinel/install.sh        # Debian/Ubuntu/RHEL/Rocky/Pi OS
sudo python3 /opt/Sentinel/sentinel_init.py   # interactive config wizard
sudo systemctl enable --now sentinel
```

The setup wizard refuses default passwords, generates the systemd unit with `WatchdogSec=900` and a WAL-checkpoint `ExecStartPre`, and creates `/var/lib/sentinel`.

### Key configuration (config.yaml)

```yaml
web:
  port: 5050
  password_hash: "$2b$12$..."      # bcrypt — preferred over plaintext `password`

security:
  login_max_attempts: 5
  login_ban_time: 300
  session_max_hours: 12

ollama:
  url: "http://localhost:11434"
  model: "llama3.2"
  workers: 3

hailo_ollama:
  enabled: false
  url: "http://localhost:8000"

ldap:
  enabled: false
  host: "ldaps://ldap.example.com"
  base_dn: "dc=example,dc=com"

prometheus:
  enabled: true
  scrape_token: "{SECRET:PROM_TOKEN}"   # env-var substitution

telemetry_alerts:
  cpu_critical: 95
  disk_critical: 95
  temp_critical: 85

fim:
  enabled: true
  paths: [/etc/passwd, /etc/shadow, /etc/ssh/sshd_config]

host_cluster_rules:
  - pattern: node1
    cluster: COMPUTE
  - pattern: storage
    cluster: STORAGE
default_cluster: INFRA
```

---

## Requirements

- Python 3.13+ · Flask · Flask-SocketIO · ChromaDB · paho-mqtt
- `pyotp` (2FA) · `qrcode` + `pillow` (QR enrollment) · `bcrypt` · `jsonschema`
- Ollama with `nomic-embed-text` (for embeddings)
- **Optional:** Hailo AI HAT 2+ with hailo-ollama 5.3.0 for NPU inference

---

## Component Ecosystem

| Component | Description | Port |
|---|---|---|
| **Sentinel** | Central server (this doc) | 5050 |
| **sentinel-agent** | Push agent on each monitored node | — |
| **sentinel-overhealth** | SSH pull orchestrator (cron) | — |
| **sentinel-plugins** | 11 detector plugins | — |
| **sentinel-alert** | Standalone network security dashboard (incl. MikroTik + PiHole) | 5056 |
| **sentinel-hw** | Physical RPi robot | 5055 |
| **sentinel-app** | Android mobile client | — |
| **sentinel-console** | TUI terminal client | — |
