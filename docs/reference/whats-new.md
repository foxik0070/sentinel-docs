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
                   v2027.01.001
```

**Hybrid AI Log Monitor & Analyzer for Linux Infrastructure**

---

## What's New in v2027.01.001, agent 2027.01.001, Alert 2027.01.001, gateway 2027.01.001, Aegis 2027.01.001, Overwatch 2027.01.001, console 2027.01.001, HW robot 2027.01.001, notify 2027.01.001, dashboard 2027.01.001, Beacon 2027.01.001

From 2027 a version is year.month.number; the number restarts at 001 every month, so a version is always written in full.

**Check before updating**

- The agent watches more files (file capabilities, users' systemd units, package repositories, polkit rules, shell startup files and others): expect findings about changes it did not see before.
- The knowledge base unit runs as the service account. A unit installed by hand needs `deploy/systemd/README.md`.
- Overwatch installs its configuration as `root:sentinel-overwatch` with mode 0640.

**Sentinel**

- The menu is tidied: one group is open at a time, a new group **Administration**, and the menu of the user holds only personal settings.
- The [Devices window](../user/agents.md#clients) lists displays, phones, watches, Beacon, the console and other clients.
- Settings of an [Aegis](../components/aegis.md) sensor can be changed in Sentinel and a retired sensor removed.
- `/healthz` for a watcher outside, findings put off in bulk, [a required second factor](../admin/access.md) (off by default), `failures` of `heartbeat_urls`.
- A finding about a changed file shows the name of the key of a login, a label only.
- Fixes of blocking (a permanent block reaching the router as a temporary one, a failed router block reported as a success, a mistyped address muting a signature for everybody).

**Other components**

- **Agent 2027.01.001:** a changed watched file names the SSH key and the person also for an older login; containers no longer report the hardware and kernel of their host; nothing queued is lost while the server is unreachable.
- **Alert 2027.01.001:** a service can be edited and its checks paused; fixes of the DNS check, the decoy game and the web maze.
- **Gateway 2027.01.001:** a wrong key sent to `/health` is slowed and limited.
- **Aegis 2027.01.001:** home networks, `never_block` and the report interval from Sentinel (`remote_settings: false` refuses them).
- **Overwatch 2027.01.001:** a wrong configuration no longer stops the start; the scheduler checks can be switched off.
- **Console 2027.01.001:** a command with risk 40 or more needs the name of the machine typed.
- **HW robot 2027.01.001:** an answer without a list of findings is a lost connection, not "no incidents".
- **Notify 2027.01.001:** the log is in the journal under `sentinel-notify`.
- **Dashboard 2027.01.001:** `sentinel-dashboard edit` changes a paired display without pairing it again; `claim_from_console`.
- **Beacon 2027.01.001:** a window with the open findings.

## What's New in application 2027.01.001 to 2027.01.003

- **The watch** has a new look, four more tiles and says which Sentinels it counts.
- During your duty a critical finding can be taken over with **I know about it**.
- Updates of the application have to be signed; the update of the watch from the phone is more reliable.
- **2027.01.003:** the application tells each Sentinel its version and the watch, for the Devices window.

---

## What's New in v2026.12.206, agent 133, gateway 025, Aegis 022, Overwatch 022, console 014, HW robot 008

- **Incoming** tab in **Notifications & Integrations**: last delivery, count and last refusal of every incoming webhook. A compact view of the list of findings.
- **`sentinel-cli`:** `--json`, `issues --host` and `--severity`, exit codes 2 (usage), 3 (server not reachable) and 4 (refused); Czech only with a Czech locale.
- Every `429` answer says when to try again (`Retry-After`).
- **Agent 130–133:** a signed RHEL repository is no longer reported as unverified; containers no longer report the temperature or power of the machine they run on; less CPU for the root helper.
- **Sentinel AI Gateway 025** (fixes since 024: unexpected or interrupted answers of a backend), **Aegis 022** (a damaged state file no longer stops the sensor).
- **Overwatch 022:** `--check-config --json`, `scheduler.log_stale_days`, a node in more partitions gets its worst state.
- **Console 014:** `API_KEY_COMMAND`, a bell on a new critical finding, sorting and panels are remembered.
- **HW robot 008:** more settings on its web page.

## What's New in application 018 (and 017)

- **[Wear OS watch](../components/app.md#watch):** tile, complication and an application on the watch; **More → Watch** on the phone; the watch application updates itself.
- Registering the key of a phone asks for the password again (016).

## What's New in v2026.12.205, dashboard 006

- **Security:** the check of "read only" commands, wrong 2FA codes, removal of phone keys when the second factor changes, and who may change a wall display.
- A value of a wrong type in `config.yaml` no longer stops the start. Batch SSH with `;` runs each command on its own.
- **Dashboard 006:** with several Sentinels, what the controlling one switches off no longer silences the others; pairing fixes.

## What's New in v2026.12.204, app 015, dashboard 005 (docs 108)

- **[Displays](../admin/access.md#displays-window) window:** settings and removal of wall displays (dashboard 2026.12.005).
- **[Key of a phone](../admin/access.md#phone-key):** superadmin actions from the app are confirmed by a fingerprint, with 2FA too.
- **[Administration from the app](../components/app.md#administration)** (2026.12.015): approving machines, sessions, keys, phones, backups, maintenance and more.
- Planned maintenance windows can be edited; the AI analysis answers in the language of who asks; a low finding of Sentinel about itself is escalated to medium at most.

## What's New in Alert 098 (docs 108)

All new traps are off by default and answer with text only.

- **[Web maze](../admin/traps.md#web-maze):** an invented company on the HTTP honeypot for attack agents (`web_maze`, `web_maze_hold`).
- **[Lure and a richer decoy game](../admin/traps.md#maze)** (`lure`) and **[fake graphics cards](../admin/traps.md#fake-graphics-cards)** (`fake_gpu`) in the SSH trap.
- **[Trap evaluation](../components/alert.md#trap-evaluation):** kinds of sessions, the notice experiment (`notice_since`) and the decoy game.

## What's New in v2026.12.203, dashboard 002, notify 004 (docs 107)

- **A new display** without typing on it: **Add a display** in the menu or its QR code in the app, see [Pairing a wall display](../admin/access.md#pairing-a-wall-display). The dashboard serves HTTPS and has an Android TV application that updates itself.
- **Status** replaces the window *Parts*; **statistics of the notification transfers** for the superadmin.
- A run that ran nothing has the status **Simulated**; new `inbound_webhook.require_signed`.
- A machine can no longer close a critical finding about tampered logs or its agent by itself.

## What's New in v2026.12.202 and 201, agent 128, Alert 095, Aegis 020, gateway 023, notify 003, Overwatch 021 (docs 106)

Sentinel Commander 201 and 202 come together with smaller improvements of the other components.

### Before you upgrade

- **AI gateway without keys:** a request whose `Host` is a full domain name is refused. A client or proxy reaching it that way needs a key. See [AI Gateway](../components/ai-gateway.md).
- **Alert with MISP:** values with a mask or a port are matched now; with `intel_autoblock` on, more addresses can be blocked on the router. See [Alert](../components/alert.md).
- **Agent:** the CPU temperature is read from a sensor of the processor and can differ from the old value (`checks.temperature.sensor`).
- **Overwatch:** nodes in state `blocked`, `perfctrs` or `future` are no longer a fault; their findings close.
- **Aegis:** a configuration file named with `-c` that does not exist is an error now.

### Sentinel Commander

- **Passkeys** (fingerprint, face, phone) instead of the TOTP code after the password. See [Access and roles](../admin/access.md#passkeys-instead-of-the-code).
- **Key for a wall display** (`read:display`) that can call only `GET /api/display`. See [API reference](../dev/api.md#what-a-wall-display-gets).
- **Approval of a new wall display** at `/dashboard/approve`, off by default. See [Pairing a wall display](../admin/access.md#pairing-a-wall-display).
- The tab *Collaborators* of the devices window is now **Add-ons**.
- A ban for wrong passwords survives a restart; a link on another site no longer signs you out.
- CSV export with severity, first occurrence and time of resolution (`?resolved_days=N`); the self-check counts undelivered messages; the Windows ingest says how many events it did not take.
- The optional update check over SSH no longer takes a machine without apt for one with no updates.

### Other components

- **Agent 128:** `systemctl reload`, `--issues --json`, `--list-checks`, `--version`, `--test --no-wait`; cheaper root helper; fixed RAID names with `_` and SMART of disks from `sdaa`.
- **Alert 095:** fixes of RSS, CEF, Prometheus rules, trends, MQTT and SIEM errors; filter of certificates ending within 30 days; keyboard focus.
- **Aegis 020:** `systemctl reload`, settings in the log, a truncated log is read from its beginning.
- **AI gateway 023:** keys as SHA-256, `--new-key`, `--version`, respects `Retry-After`, errors in the shape of the OpenAI API.
- **notify 003:** `source rename`, `source list --json`, `--version`.
- **Overwatch 021:** `--check-config --json`, `-v` logs commands, `scheduler.log_stale_days`.

---

## What's New in v2026.12.200 and application 012

- Findings about changed files with the same SSH logins can be confirmed together as a [planned change](../user/findings.md#planned-changes) in the application.
- A lasting weak spot a person resolved is not opened again while it lasts (critical ones are); it stays in the Security Center.
- Whoever resolved a finding gets no notification about it.
- The application has a new look of the list: gestures, groups by age, search everywhere and a setup guide.

---

## What's New in v2026.12.199, agent 127, Alert 094, Aegis 019, gateway 022, app 010, console 012, HW robot 006, notify 002, Overwatch 020 (docs 105)

A release of fixes and hardening after a review of every component.

### Before you upgrade

- **AI gateway:** run `--check-config`. Unknown settings and wrong types stop the start, an `external` backend needs `https` (or `allow_http: true`) and a `model`. See [AI Gateway](../components/ai-gateway.md).
- **Alert:** the certificate of the mail server is checked (own authority: `[alerts] smtp_ca`); the audit log cannot be changed in the database viewer; `setup.sh` offers no default password; in containers `conf/` and `data/` must come as volumes.
- **notify:** a public `listen` address stops the start; copy the nginx example again.
- **HW robot:** run `install.sh` after `git pull`, the unit is new.
- **Aegis:** unknown keys and wrong values of the configuration are listed at start.
- **Sentinel Commander:** the page connects and posts forms to its own server only; check single sign-on to another server after the upgrade.
- **Alert, audit log:** records older than 365 days are now deleted (`[db] audit_retention_days`, 0 = keep for ever; records of unblocks stay). Set it **before** the upgrade if you need the old ones.
- **Alert, new messages:** with alerting on, a failing service (three checks in a row), a certificate with under 14 days left and a new open port of a known device now push; the port also becomes a finding.
- **Agent:** a configuration that is not valid YAML, has no token or a wrong section ends with code 78 and the service stays stopped instead of restarting every 10 seconds. Run `--check-config`.
- **Overwatch:** the service does not start (code 78) while the token is `CHANGE_ME` or empty and no own token was issued; an enabled but not running `slurmctld`, `slurmdbd` or `munge` is now a critical finding.
- **notify:** `source revoke` asks first; add `--yes` in scripts.
- **Scripts:** an unexpected failure of the Sentinel API answers with a short sentence and a code; the detail is only in the server log.

### Sentinel Commander

- Findings are closed after `auto_resolve_hours` exactly, not only the next day; what may come only once a day is left at least 26 hours. Suppression rules and time windows end at the written time, not at the end of the day.
- Attacks seen by the network sensor also arrive by your main way of notification. A long backlog of a log is processed in full after a restart.
- A hidden critical finding stays hidden until it gets worse. Zabbix events with long identifiers are no longer merged; the incoming webhook closes a finding also on `ok`.
- The title of a notification about changed watched files says what changed. Restarts you asked for are not counted as a restart loop.
- The list of findings refreshes by events and every 30 seconds; a lost live connection is tried again until it is back.
- Alerts of a sensor older than 15 minutes (kept during an outage) are recorded without blocking and without a message; repeated reports are stored once.
- Events of Windows machines are accepted from at most 500 names. `sentinel-cli` shows older open findings too and keeps its list in a private directory.
- The documentation search finds words typed without diacritics.
- Keyboard: `j`/`k` choose a card, `a` acknowledges, `r` checks again; a note says when the automatic refresh is paused. Clickable icons, badges and menu items work from the keyboard.
- The sign-in page is in Czech or English and follows the light or dark theme of the system.
- Documentation in the web: the search needs all words and puts titles first, arrows choose a result; code can be copied, pages printed, Back and Forward, task lists. Some windows lead to their pages.
- The detail of an agent shows what it watches, which programs it misses and which checks cannot read their data (agent 127 or newer).
- `GET /api/logs/view` can return only the end of a file (`lines`, up to 20000); `GET /api/v1/issues` says whom a finding is assigned to (`assigned_to`).
- `config.yaml.example` names every setting the server accepts. Socket.IO client 4.8.4 and Mermaid 10.9.8 (fixes of published flaws).

### Agent 127

- `--dry-run` changes nothing. Without root the containers and the evidence of a finding are read through the helper; what cannot be checked is reported as not checked.
- New findings: a connection to the server without verification, a state file that could not be read. The baselines of ports and web scripts survive a restart.
- A wrong configuration at reload keeps the old one. HTTP checks can expect a redirect or an error status. Less writing to the disk, targets are probed side by side.
- `--check-config` warns about unknown, mistyped and wrongly typed settings; a commented example is installed as `/opt/sentinel-agent/agent_config.example.yaml`.
- `--doctor` run as root tests with the rights of the service and also shows the version, the service, the root helpers and missing programs; `--check <name>` runs one check, `--dry-run` ends with a summary per check.
- A service can be expected to run (`expect: active`); a failing one brings its last journal lines with secrets masked (`checks.service_journal_lines`).
- User load is what was used since the previous round; a ping that cannot be run is reported as not checked; the agent says what it watches and what it cannot.

### Alert 094

- A permanent block stays permanent. An unblock the router refuses is shown as failed. Switching a firewall rule asks first and is audited.
- Passwords, tokens and webhooks are no longer sent to the settings window; saving keeps the comments of the configuration.
- Own token of the webhook (`webhook_token`), port 465 for mail, less load on the router and the database.
- Without `[auth] secret` the generated key is kept in `data/auth-secret`: a restart signs nobody out.
- A test message and the last result for every alert channel; "Never block" next to "Unblock" with a list of exceptions; unblocking asks first.
- Settings with described fields in both languages, more sections, a note on what waits for a restart. Full disk (under 500 MB) and failed maintenance or daily report are findings. `setup.sh` and the Dockerfile install the locked dependencies.

### Aegis 019

- Home networks are never dropped, a list of more than 50 000 entries is refused, `blocking: false` turns blocking off.
- Waiting alerts survive a restart; values of URL parameters in alerts are masked.
- `--check` checks configuration, rights and connection, `--version` prints the version; a report that was not taken is explained in words.
- A block that ends years from now no longer makes nft refuse the whole list. The report carries device names, DNS counts, bridge and clock state and what the drop rules dropped.

### AI gateway 022

- Rights of keys (`allow_external`, `routes`, `admin`), `total_timeout`, `allowed_params`; wrong keys are slowed down; `/openapi.json` is gone.
- `--probe` checks every backend once; the journal tells about backends taken out, failed calls, full queues and refusals; optional `audit_log`, `max_queue` and `queue_timeout`.

### Application 010

- Stored findings are encrypted, copied texts are marked as sensitive, the lock may ask after 1 minute.
- With an API key the password is no longer sent with every request. Time limits of requests, fixes of late answers.
- The list of findings keeps filters, search and order; select several findings and resolve, ignore, snooze or take them over; maintenance for 30 minutes, 1 or 4 hours or until the morning.
- Sign-in works with password managers; the wiki and history of changes show tables and code; logs and system errors are easier to read.

### Console 012

- Areas and counts follow the web. New `CA_FILE` and `REFRESH`; after a refused key the console stops asking (`r` tries again).
- Messages and duty (`M`, server 198 or newer), assigning (`w`, `W`, `V`), findings not reported any more (`H`), sorting and filtering of overviews, following a log (`f`), `--list [--json]`, `setup`. A read-only login has no action keys.

### HW robot 006

- The web asks for the current password before a change of the login or the address; sessions end after 12 hours.
- An outage of Sentinel is shown as such; a hung program is restarted by systemd.
- Texts of the display and voice in Czech or English, sounds from a chosen severity, a signal for a lost connection; the web page restarts the service after a change and a connection test names what fails.

### notify 002

- Changes of phones and sources are written to the journal, a source key can be bound to addresses (`source add --from`).
- A not urgent message no longer pushes an urgent one out of a full queue.
- New commands `status`, `device list`, `device remove`, `source rotate`, `backup`, `restore`; urgent messages go first; systemd restarts a service that stops answering.

### Overwatch 020

- The node inventory travels inside the signed report, once an hour when unchanged. A broken configuration ends the service without a restart loop.
- Scheduler and hardware commands no longer get the right of the service to read any file.
- `--doctor` checks the installation, `--check-config` names more mistakes; findings about nodes can become critical (`scheduler.critical_percent`, `critical_after_hours`, off by default).

### Proxy (in development)

- `--check` asks Sentinel about the proxy, `--status`, a renewed certificate without a restart, limits for addresses with many machines. See [Proxy](../components/proxy.md).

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

Older releases: [archive](whats-new-archive.md).
