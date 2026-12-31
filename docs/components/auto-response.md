# Automatic Response

Sentinel can react to a finding on its own: collect evidence, ban an attacker, lock a suspicious account, terminate a forbidden process or install updates. **By default none of this is carried out** — everything is only evaluated, with a record of what would have happened. This page explains what each response does, how to enable it and which safeguards it has.

## What it is for

Responses come in two kinds: some run **in the agent, directly on the machine**, others **in Sentinel, on the server**.

| Response | Where it runs | What it does | Default |
|---|---|---|---|
| [Evidence collection](#evidence-collection) | agent | when SSH keys or cron change, attaches who was logged in, what was running and what the file looks like | on (read-only) |
| [Compromised account](#playbook-compromised-account) | agent | bans addresses, locks the shell, kills the account's processes | no section = nothing; with the section `dry_run` |
| [Forbidden AI processes](#playbook-ai-processes) | agent | terminates running AI tools and local models | off; once enabled `dry_run` |
| [Autonomy: updates](#server-autonomy) | Sentinel | on a security update report, updates the packages on the machine | off |
| [Autonomy: repairs](#server-autonomy) | Sentinel | restart of a failed service, `mount -a` | off |
| [AI fix proposals](#ai-fix-proposals) | Sentinel | proposes a command, **a human runs it** | on (proposals only) |

!!! warning "Enable step by step"
    Let every response run in dry-run mode first and see how often and against whom it would act. Only then switch to live execution.

## How it works

### Responses in the agent

```mermaid
flowchart LR
    N["Finding<br/>(keys changed, escalation)"] --> D["Evidence<br/>(read-only)"]
    D --> L{"Hourly<br/>limit hit?"}
    L -->|exhausted| Z["record only"]
    L -->|free| P["Plan<br/>(trigger, protected accounts)"]
    P --> M{"Mode<br/>execute?"}
    M -->|no| Z
    M -->|yes| X["Action<br/>+ unlock script"]
    X --> S["Report<br/>to Sentinel"]
    Z --> S
```

1. **Finding.** The suspicious activity check (`security.monitor_suspicious`) detects a change in `authorized_keys`, or one of the `escalation:*` offences listed in the playbook is found. A change in cron is only reported.
2. **Evidence.** The agent immediately collects what disappears within minutes — who is logged in, processes, connections, recent logins, the file content. It changes nothing.
3. **Limit.** If the hourly limit of actions is exhausted, no plan is built and only the reason is recorded.
4. **Plan.** The agent works out what it would do. An account covered by the safeguards (list, low UID, protected machine) is skipped. Planning runs nothing.
5. **Gate.** The only place that changes state. Without `execute` it does nothing.
6. **Report.** The plan, result and evidence travel with the finding to Sentinel. Sentinel writes an executed action — and a refused plan as well — to the permanent security history.

!!! tip "Why in the agent, not from the server over SSH"
    The agent is already on the machine, needs no credentials to act and keeps working when the server cannot reach the machine. That is exactly when a response matters most.

### Modes

The mode is set with the `mode` key — globally, or separately for each playbook (the playbook wins). Locking accounts is stricter: the general `mode` does not switch it on, see [the playbook](#playbook-compromised-account).

| Mode | What happens |
|---|---|
| `log_only` | nothing is carried out, only recorded |
| `dry_run` | **default**. Nothing is carried out; the finding carries what would have happened |
| `propose` | nothing is carried out (behaves like `dry_run`) |
| `execute` | the action is really carried out |

An unknown value (a typo, say) is treated as `dry_run` — a config mistake must not run anything.

### Waiting for an administrator

Some detections are certain (a rootkit hook), others only suspicious (a changed `authorized_keys` may be an administrator at
work). In `execute` mode the agent normally acts at once. With `response.approval.mode: require` it makes its plan as always
but **does not run it**: the plan goes to Sentinel as a proposal and an administrator approves or rejects it in
*Security → Reactions waiting for approval* (a finding on the host tells that something waits). After approval the
agent runs the plan it proposed itself on its next report, through all its usual checks (protected addresses, `never_lock`,
the pause switch).

```yaml
response:
  approval:
    mode: require                 # auto (default: as before) | require
    immediate_triggers: []        # certain detections that never wait, e.g. ["persistence:authorized_keys"]
    max_age_hours: 24             # an older approval is not run; a rejected plan is not proposed again for this long
```

- Approving **does not send a plan to the agent**: it only names the proposal. A request to the server can therefore never make an
  agent run something it did not plan.
- Nothing is run without the server: against a Sentinel older than 2026.12.120 a reaction that needs approval waits and the
  finding says so.
- **Bans of failed logins never wait** and the hourly `limits` do not apply to them; they have an optional cap of their
  own, `playbooks.auth_failures_ban.max_per_hour`.
- **The root helper verifies an approved account lock** (agent 2026.12.114, Sentinel 2026.12.181) once the server's
  public key is installed: copy `approval_signing.pub` from the server's data directory to `/etc/sentinel/approval.pub`
  on the host (owner root, mode 0644). Without it the helper relies on the agent and the finding `agent_approval_key`
  says so; with it an unsigned or expired approval is refused. The ending of AI sessions
  (`ai_processes`) is verified the same way (agent 2026.12.116, Sentinel 2026.12.184). A signature names one account: a
  proposal covering processes of several accounts is not signed, so with the key installed it is not carried out.
- Approve and reject are for administrators; a decision is final, a second click changes nothing. Undecided proposals expire after 48 hours.

## Evidence collection

A finding on its own only says "something changed". Data from that moment helps decide whether the change was legitimate. The agent collects it for the SSH key and cron change finding.

| Item | Contents |
|---|---|
| `files` | content of the changed files (at most 5) — `authorized_keys` holds public keys, so you can see **which** key was added |
| `processes` | processes of the affected account (`ps`) |
| `connections` | open TCP connections (`ss -tnp`) |
| `logins` | last 20 logins (`last`) |
| `crontab` | the account's crontab |

```yaml
checks:
  security:
    monitor_suspicious: true      # without it key and cron changes are not watched
    evidence:
      enabled: true               # default true
      collect: [files, processes, connections, logins, crontab]
```

Collection uses read-only commands only and its failure never takes down the report of the finding. All text passes through secret redaction and is truncated (40 lines, 4,000 characters per item) — the less text leaves the machine, the lower the risk of a leak.

## Playbook: compromised account

It is triggered **only by strong signals**: a changed `authorized_keys` (`persistence:authorized_keys`) and the `escalation:*` offences (`sudo_denied`, `reverse_shell`, `exploit`, `suid`, `new_uid0`, `authorized_keys`). A crontab never locks anyone. If it fired on every suspicion, it would lock users out on routine events too.

Nothing is locked until **both** are set on the playbook itself: its own `mode: execute` and the trigger listed in `live_triggers`.

| Step | What it does |
|---|---|
| `ban_source_ips` | bans via fail2ban the addresses the account is logged in from **right now** |
| `lock_shell` | appends a notice and `exit 1` to `~/.bashrc` and `~/.bash_profile` (backing up the originals) |
| `kill_user_processes` | kills **all** of the account's processes (`pkill -9 -u`) |

!!! warning "`lock_shell` stops only an interactive bash login"
    A command over ssh (where `.bashrc` returns early for non-interactive shells), `bash --norc`, another shell and SFTP still work, and keys, password and crontab stay as they are. To shut an account out, use `usermod --expiredate 1 <account>` (undo: `usermod --expiredate "" <account>`).

### Configuration

```yaml
checks:
  security:
    monitor_suspicious: true
    auto_response:
      mode: dry_run                 # log_only | dry_run | propose | execute

      limits:
        max_per_host_per_hour: 3
        max_total_per_hour: 10

      never_lock:
        uid_below: 1000             # system accounts are never locked
        users: [backup, "svc-*"]    # MUST be filled in before execute; names or wildcards
        hosts: ['mgmt-*']           # machines where nothing is ever locked

      undo_dir: /var/lib/sentinel   # unlock scripts of an agent running as root; with the root helper they are in /var/lib/sentinel-agent-root

      fail2ban_jails: [ssh-remote, ssh-local]   # default: all jails with "ssh" in the name
      protected_networks: [192.0.2.0/24]        # addresses that are never banned

      playbooks:
        compromised_account:
          mode: dry_run             # its own: the general mode does not switch account locking on
          triggers:
            - "persistence:authorized_keys"
            - "escalation:reverse_shell"
          live_triggers: []         # no trigger locks anybody until it is listed here too
          steps: [ban_source_ips, lock_shell, kill_user_processes]
          message: |
            This account has been locked due to suspicious behaviour.
            Please contact your system administrator.
```

Without the `auto_response` section no plan is built at all (evidence is still collected). Steps missing from `steps` are not carried out.

### Which jails are used for banning

1. `fail2ban_jails` (a list), if set;
2. otherwise `fail2ban_jail` (a single jail, older key);
3. otherwise **all fail2ban jails with `ssh` in their name**.

A non-existent jail is reported as a step error, not as a silent success. If a jail calls an action that does not finish (the target service is unreachable), the agent verifies the address is in the jail and reports success with a warning.

!!! tip "Custom wrapper"
    If `/usr/local/sbin/sentinel-f2b` exists on the machine, the agent bans through it (`sentinel-f2b ban <jail> <IP>`) instead of calling `fail2ban-client` directly. The wrapper can have its own protections; exit code `3` means "I deliberately did nothing" and is not treated as an error.

### Safeguards and why they exist

| Safeguard | Why |
|---|---|
| default `dry_run` | nothing runs until an administrator consciously turns it on |
| an empty `never_lock.users` **refuses `execute`** | locking a service account would blind monitoring at the exact moment of an incident |
| an account with UID below `uid_below` or without a `passwd` entry is never locked | if we cannot tell what kind of account it is, we do not touch it |
| the hourly limit survives an agent restart | it cannot be bypassed by a restart loop |
| loopback, link-local, the machine's own address, `protected_networks` and ranges (CIDR) are never banned | banning yourself or the management network is worse than not banning the attacker |
| the lock does not follow symlinks, checks the file owner, refuses hardlinks and does not lock without a backup | otherwise a user could make the agent (root) write into someone else's file |
| the notice lives in the config | contact details belong to the deployment, not the code |

### Consider beforehand

- **The lock does not expire on its own.** A false finding keeps the user locked out until somebody runs the unlock script.
- **Batch jobs are killed too.** On a shared machine that can mean hours of lost work.
- **Banning an address can affect others** when the user comes through NAT.
- **If the account is not logged in, nothing is banned** and the remaining steps run anyway.
- **The action applies to that one machine only.** A key planted in a shared home directory works on every machine that mounts it.

### Reversing an action

```mermaid
sequenceDiagram
    participant U as User
    participant A as Administrator
    participant S as Sentinel
    participant H as Machine
    U->>A: I cannot log in
    A->>S: finding in Security + evidence
    A->>A: was the change legitimate?
    A->>H: /var/lib/sentinel-agent-root/unlock-<account>-<time>.sh
    A->>H: fail2ban-client unban <IP>
    A->>S: acknowledge / resolve finding
```

1. **Find the action.** In Sentinel: **Security → Audit & forensics** (executed and refused actions), or the finding in the Security list with its evidence. On the server every executed action is in `/var/log/sentinel-commander/security.log` (event `auto_response`) — with the trigger, account, steps and path to the unlock script. This history survives even deleting the finding.
2. **Decide whether the change was legitimate.** Does the user recognise the added key? Did they log in from their usual address?
3. **Unlock** on the affected machine with the `unlock-<account>-<time>.sh` script from `/var/lib/sentinel-agent-root` (the path is in the record of the action). It restores the original shell files from the backup; if a backup is missing, it says so and leaves that file alone.
4. **Unban addresses separately** (`fail2ban-client unban <IP>`) — the script deliberately does not do it. Killed processes do not come back.
5. If it was a false alarm on a service account, add it to `never_lock.users` and send the agent SIGHUP.

!!! warning "Unlocking alone fixes nothing"
    If the account really was compromised and you only unlock it, the attacker keeps their access. Verify the change against the evidence first. The detailed procedure is in `UNLOCK.md` in the agent repository.

## Playbook: banning brute-force sources

Sources that keep failing to log in are banned into the machine's fail2ban jails (the same jails and safeguards as
the compromised-account playbook), without waiting for an account to be compromised. **Off unless configured.**

```yaml
checks:
  security:
    auth_failures:
      enabled: true               # the failed logins are counted per source address
    auto_response:
      playbooks:
        auth_failures_ban:
          mode: dry_run           # dry_run (only the journal says what would be banned) or execute
          threshold: 100          # failed logins from ONE address within auth_failures.window_minutes
          max_per_cycle: 20       # at most this many new bans per run
```

* A connection that eventually logged in does not count (a client trying several keys first).
* **Bans need the journal** (agent 2026.12.116). Only entries journald itself marks as written by `sshd` running as root count towards a ban; a log file can be written by any local user. On hosts whose source is a log file (rsyslog only, or a quiet journal with `log_path`) failed logins are still reported, but **no address is banned automatically**.
* Never banned: addresses of the machine itself, the gateway, the DNS servers, the Sentinel server and everything in
  `auto_response.protected_networks`. The reason is written to the journal.
* How long a ban lasts is the `bantime` of the jail; the agent only adds the address. In `dry_run`, and when
* A source whose ban ran out is banned again while it keeps failing (agent 2026.12.117; before, it was skipped for 24 hours).
  `pause_reactions` is on at the server, nothing is banned.
* Unlike the account playbook, this one does **not** need `never_lock.users`: it touches no account.

What you see in Sentinel: a **critical** finding *Blocked attack sources* (security list) that names the addresses
banned in the last 24 hours. The finding **never closes by itself**. When no new ban happened for 24 hours the agent
reports OK, the finding is marked as not visible any more, and it stays until a person resolves it. The same holds
for the 48-hour clock of stale findings and for the automatic re-check. If a ban fails, a separate warning *Source ban
failed* names the addresses.

## Playbook: AI processes

For machines where running AI tools is forbidden. It builds on the AI session check (`checks.ai.monitor_sessions`) — without it there is nothing to terminate.

| Category | What belongs here | Terminated |
|---|---|---|
| `cli` | command-line AI assistants | yes |
| `runtime` | local model runtimes (e.g. Ollama, vLLM) | yes |
| `mcp` | MCP servers | yes |
| `api` | processes recognised only by a connection to a provider's API | **never** (highest risk of a mistake) |

Since agent 2026.12.116 an AI process is recognised by its program (process name, executable, `argv[0]`, the script or module of an interpreter, the jar of `java -jar`, the package of `npx`/`uvx`), not by any argument: reading a log whose path contains a tool's name is not an AI session.

```yaml
checks:
  ai:
    monitor_sessions: true
    allowed_tools: []               # tools that are never terminated

response:                           # note: top-level section, not checks.security
  playbooks:
    ai_processes:
      enabled: true
      mode: dry_run                 # its own mode, independent of account locking
      categories: [cli, runtime, mcp]
      grace_seconds: 5              # wait after SIGTERM, then SIGKILL
      notify_user: true             # tell the user in their terminal what happened
      support_contact: helpdesk@example.com
```

What happens in `execute` mode:

1. The agent verifies the PID still belongs to the same process (start time) — otherwise it does not terminate it.
2. It sends `SIGTERM`, waits `grace_seconds`, and only then `SIGKILL`.
3. It prints an English notice with the contact from `support_contact` to the user's own terminal.
4. Sentinel receives an `agent_ai_response` finding (WARNING). In `dry_run` the finding says what **would** be terminated; in `log_only` it arrives as OK.

!!! warning "Really everything is terminated"
    All found sessions in the selected categories are terminated, **including the administrator's**. PID 1 and the agent itself are never terminated. A runtime running as a service with `Restart=always` comes back — the playbook does not stop the service; that is an operational decision.

This playbook does not require `never_lock.users` — that applies to account locking only.

## Server autonomy

Sentinel acts on a finding by itself and **announces every action** in the **Autonomy** notification category. Without `autonomy.enabled: true` nothing runs autonomously and the **Automation & AI → Autonomy** menu is hidden.

```mermaid
sequenceDiagram
    participant A as Agent
    participant S as Sentinel
    participant H as Machine
    A->>S: security updates pending
    S->>S: into batch (waits batch_delay_s)
    S->>H: SSH: sudo sentinel-update
    H-->>S: SENTINEL_UPDATE status=ok upgraded=12 reboot=no
    S->>S: write to Autonomy history
    S-->>S: one summary notification per batch
```

Autonomy starts only from findings of Sentinel's own detectors (updates also from agent scans). A finding that came from a webhook, syslog, an agent push or an Overwatch reporter never restarts a service. An SSH target must be a plain host name or address.

### Package updates

Triggered by a report of pending security updates (the agent's `agent_security_vulnerability_scan` check). After Sentinel starts, reports that are already active are added to the batch as well. Sentinel collects machines into a batch and updates **all packages, without rebooting the machine**. A needed reboot is only announced.

```yaml
# /etc/sentinel/config.yaml on the server
autonomy:
  enabled: true
  updates:
    enabled: true
    exclude_hosts: ['db-*']   # patterns of machines that are not updated
    cooldown_hours: 6         # one machine at most once in this period
    failure_cooldown_hours: 12  # after a FAILED try the machine waits this long (default 12)
    max_hosts_per_run: 10     # the rest goes to the next batch
    batch_delay_s: 120        # how long to collect reports before starting
```

Preparation on each machine:

```bash
# the deploy/sentinel-update script from the Sentinel repository
install -o root -g root -m 0755 sentinel-update /usr/local/sbin/sentinel-update
# sudoers: the Sentinel user may run this script only
echo 'sentinel ALL=(root) NOPASSWD: /usr/local/sbin/sentinel-update' > /etc/sudoers.d/sentinel-update
```

Sentinel connects over SSH with the user and key from `ssh_execution` and calls only this script. The script detects `apt` or `dnf` itself, does not run concurrently with another installation and returns its last line in a machine-readable form.

If `dpkg` was left half configured (the machine went down during an installation), the script (Sentinel 2026.12.181) runs
`dpkg --configure -a` before updating. Copy the new version to the machines that already use it.

### Automatic service and volume repair

Only with `autonomy.enabled: true`. For findings of the log detectors on the server:

| Finding | Command |
|---|---|
| failed service | `systemctl restart <service>` |
| unmounted volume | `mount -a` |

The command runs only when:

- it is in the allowed commands list with the **auto_execute** option,
- the command safety classifier does not block it,
- the limit of 10 actions per hour is not exhausted and it is not a repeatedly failing action,
- it has not been tried for this finding yet (each finding only once).

Success moves the finding into the validating state. Failure creates a new critical finding prefixed `AUTOFAIL`.

## AI fix proposals

This is not an automatic action — AI only **proposes** a command, which waits for approval in **Automation & AI → Actions & AI Proposals**. Details in [AI Autofix](autofix.md).

| Key (server) | Default | Meaning |
|---|---|---|
| `auto_remediation_enabled` | `true` | create fix proposals for new findings |
| `auto_remediation_scope` | `critical` | `critical` = only critical and security findings, `all` = every actionable one |
| `auto_remediation_repeat_hours` | `24` | no new proposal for the same finding before this time |

## Security findings and how they close

When a source stops reporting a security finding:

- a **critical** finding **does not close on its own**. The time it stopped being visible is recorded and the finding waits for a human. The notification says "no longer ongoing — awaiting acknowledgement", because "the attack stopped" is not "there was no attack";
- **the others** (low to high) resolve on their own and arrive in a summary message.

Some kinds are **closed by a person only**, whatever their severity, also after a restart or when acknowledged
(2026.12.178): an address ban made by the agent, a changed file, a read of the decoy file and the use of its token.

Which detections count as security is decided by the channel mapping in the server config. It is evaluated in order and the first match wins:

```yaml
channels:
  root:     ["root_monitor", "agent_security_root_monitor"]
  security: ["agent_security_*", "agent_network_port_security", "detector_security", "sentinel_alert_*"]
```

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| The finding says "mode dry_run, nothing runs" | default mode | after verifying, set `mode: execute` on the playbook, add the trigger to `live_triggers` and send the agent SIGHUP |
| Still nothing in `execute`: "never_lock.users is empty" | safeguard against locking a service account | fill in `never_lock.users` |
| "per-host limit exhausted" | `limits.max_per_host_per_hour` | wait an hour or adjust the limit |
| "trigger … not in playbook configuration" | the trigger is missing from `triggers` | add `persistence:authorized_keys` / `escalation:…` |
| "no active session, nothing to ban" | the attacker is no longer logged in | expected; the other steps ran |
| "jail … not on this machine" / "no ssh jail" | different jail names | set `fail2ban_jails` |
| Address "skipped" | loopback, the machine's address or `protected_networks` | expected — protection against banning yourself |
| Lock "SUSPICIOUS: path is a symlink" | a file in the home directory is a symlink or hardlink | deliberately not locked; investigate the account manually |
| An agent config change has no effect | the agent reads its config only on SIGHUP | `systemctl kill -s HUP --kill-who=main sentinel-agent` |
| An AI process came back after termination | it runs as a service with `Restart=always` | stop or disable the service manually |
| The Autonomy menu is missing | `autonomy.enabled` is not `true`, or you lack the admin role | enable it in the server config and restart Sentinel |
| A machine that is switched on only now and then gets no messages | by design | a machine whose agent is offline is not tried at all, and an update that fails because the machine cannot be reached is only logged; real failures are announced in one readable line |
| Update failed, `status=locked` | another installation is running on the machine | try later; `cooldown_hours` counts only from a successful update |
| Update failed over SSH | missing script or sudoers, wrong key in `ssh_execution` | check `ssh <machine> sudo -n /usr/local/sbin/sentinel-update` |
