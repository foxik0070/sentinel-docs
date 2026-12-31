# AI Autofix and Actions

Autofix is the part of Sentinel that **proposes a command to fix a finding** and, after a human approves it, runs that command over SSH. The language model only suggests — nothing is executed without an administrator clicking **Execute**.

## What it is for

- A service crashed and you want to restart it without opening a terminal.
- You want a second opinion: "what command would fix this?"
- You want every intervention **in one place, with an audit trail** — who ran what, where and with what result.

Autofix is **not** an autopilot. Autonomous reactions are separate features: security updates in the `autonomy:` block (see [Configuration](../admin/configuration.md)) and the agent's [Automatic response](auto-response.md).

## How it works

```mermaid
flowchart LR
    F["Finding"] --> P["Proposal<br/>(AI or fixed rule)"]
    P --> C["Safety classifier<br/>score 0–100"]
    C --> Q["Queue<br/>Actions & AI proposals"]
    Q -->|admin: Execute| X["SSH to target host"]
    Q -->|no decision 15 min| E["expired"]
    X --> V["Verification<br/>after ~15 min"]
```

1. **A finding appears.** For selected types Sentinel creates a proposal by itself (see the table below); for any finding you can also ask for one manually with the **Autofix** (magic wand) action.
2. **Proposal.** For a failed systemd service the command is fixed: `systemctl restart <service>` — no AI involved. For ZFS, mount and update problems the language model is asked and must answer with JSON `{"description", "command"}`. A reply with an unfilled placeholder such as `<service_name>` is discarded.
3. **Safety classifier.** Every command gets a risk score from 0 to 100 and a list of reasons. It also gets a **simulation**: a read-only command that shows the current state the proposal would change (for `systemctl restart nginx` it is `systemctl status nginx; journalctl -u nginx -n 50`). The simulation is only displayed, it does not run.
4. **Queue.** The proposal waits in **Actions & AI proposals**. Every proposal is created in **dry-run** mode.
5. **Human decision.** An admin clicks **Execute** and confirms. Only now is dry-run lifted for this one action.
6. **Execution.** Sentinel finds the target host, checks the command against the allowlist and the classifier once more, and runs it over SSH (30 s limit).
7. **Verification.** If the command finished successfully and belongs to a finding, Sentinel remembers the attempt and checks after about 15 minutes whether the finding came back.

### What creates a proposal automatically

| Finding | Proposal | Uses AI |
|---|---|---|
| Failed systemd service (name readable from the report) | `systemctl restart <service>` | no |
| ZFS pool problem | a safe diagnostic (`zpool status`, scrub, clear) | yes |
| Mount / filesystem problem | remount or check | yes |
| Pending updates | non-interactive upgrade | yes |
| anything else | nothing automatic — use the **Autofix** action | — |

Even for these types a proposal is created only when:

- `auto_remediation_enabled` is `true` (default);
- the finding is **critical** or in the **security** category — or `auto_remediation_scope: all` is set;
- the same finding has had **no proposal in the last 24 hours** (`auto_remediation_repeat_hours`) — in any state, including expired;
- there is no pending proposal for it already.

!!! tip "Missed a proposal?"
    An unhandled proposal expires after **15 minutes**. Thanks to the 24-hour rule, the same finding will not get a new automatic one soon — open the finding and use **Autofix** manually.

### Safety classifier

The score adds up the rules that match (capped at 100):

| Rule weight | Examples |
|---|---|
| 80 — catastrophic | `rm -rf /`, `mkfs`, `dd of=/dev/sda`, `wipefs`, fork bomb, `curl … \| sh` |
| 50 — high | `reboot`, `shutdown`, `iptables -F`, `ufw disable`, stopping SSH, `userdel`, `chmod -R 777`, sudoers changes, `DROP TABLE` |
| 25 — medium | `apt/dnf install` or `upgrade`, recursive `rm`, redirect into `/etc`, `/boot`, `/sys` |
| 10 — low | chained commands (`&&`, `;`, `\|\|`), command substitution `$(…)` |

A command made only of read-only tools (`ls`, `df`, `systemctl status`, `journalctl`, `ss`, `ping`, `smartctl` …) without redirections gets **0**.

| Score | Colour in the UI | What happens on Execute |
|---|---|---|
| 0–29 | green | runs |
| 30–69 | yellow — check carefully | runs |
| **70–100** | red | **never runs** — even after approval it ends as a dry-run record |

!!! info "Reboot is not blocked by itself"
    `reboot` scores 50 — yellow, so an admin can run it. The classifier blocks only combinations and truly destructive commands. What may run at all is decided by the **allowlist**.

### Where the command goes

Sentinel looks for the target in this order:

```mermaid
flowchart LR
    A["Cluster name<br/>in infrastructure_mapping"] -->|found| M["its mgmt_node"]
    A -->|no| L["empty / localhost / manual"]
    L -->|yes| H["localhost"]
    L -->|no| N["node of the action<br/>(the real host)"]
    N -->|missing| K["cluster name<br/>as hostname"]
    K -->|group name| R["rejected"]
```

1. If the action's cluster has an entry in `infrastructure_mapping`, the command goes to that entry's `mgmt_node`.
2. Cluster empty, `localhost` or `manual` → the Sentinel server itself (older actions; new ones always carry a host).
3. Otherwise the **host from the finding** (`node`).
4. Without a node, the cluster name is used as a hostname — unless it is a group name (`OTHER`, `INFRA`, `UNKNOWN`). Then the action is **rejected** with a message asking you to add `infrastructure_mapping` or a node, instead of trying `ssh other`.

!!! note "Queue from the Autofix window asks for the host"
    The **Queue** button in the Autofix window asks for the target host and creates the action for that host. Without a valid hostname nothing is queued. (Before v2026.12.075 the action was created with the target `manual` and would have run on the Sentinel server itself.)

### Verification

| Result after ~15 min | Meaning |
|---|---|
| **worked** | the finding was resolved or has not been reported since the fix |
| **failed** | the finding was reported again after the fix; the command is remembered as a rejected suggestion, so the next proposal with the same command shows a warning |
| **uncertain** | no usable timestamps, or more than 4 hours passed |

A command that ran but returned a non-zero code is recorded as **failed** straight away. Attempts are visible in the finding's **Remediation ladder** window.

## Installation

Autofix is part of the `sentinel-commander` package — nothing extra to install. What it needs:

1. **An SSH key** for the Sentinel service: default `/opt/sentinel-commander/conf/.id_ed25519` (`ssh_execution.key_path`). SSH runs in batch mode — no password prompts — so key login must work.
2. **The public key on target hosts** for the user from `ssh_execution.user`.
3. **For a non-root user, sudoers** on the target hosts. Sentinel prefixes privileged commands (`systemctl restart`, `mount`, `sentinel-update`, `journalctl --vacuum`, `reboot` …) with `sudo -n`. Step-by-step: [Host Setup](../host-setup.md).

Host keys are stored in `/var/lib/sentinel-commander/known_hosts`. The first connection accepts the key, later connections verify it.

## Configuration

```yaml
# /etc/sentinel/config.yaml
auto_remediation_enabled: true      # automatic proposals + "Actions & AI proposals" menu item
auto_remediation_scope: critical    # critical = only critical and security findings; all = every supported finding
auto_remediation_repeat_hours: 24   # no new automatic proposal for the same finding within this time

ssh_execution:
  key_path: /opt/sentinel-commander/conf/.id_ed25519
  user: root                        # non-root → privileged commands get "sudo -n"
  jump_host: ""                     # optional bastion, e.g. "jump@bastion.example.com" (ProxyJump)
  auth_sock: ""                     # SSH_AUTH_SOCK of an ssh-agent holding an encrypted key

low_impact_services: [mediaserver]  # optional: your services whose restart has limited impact

infrastructure_mapping:             # optional: route a whole group through one management host
  - name: cluster-a
    mgmt_node: mgmt-a.example.com
    hosts: [node-01, node-02]
```

| Key | Default | Meaning |
|---|---|---|
| `auto_remediation_enabled` | `true` | `false` = no automatic proposals and the menu item is hidden; the manual Autofix action still works |
| `auto_remediation_scope` | `critical` | `critical` or `all`; any other value falls back to `critical` |
| `auto_remediation_repeat_hours` | `24` | minimum gap between automatic proposals for one finding |
| `ssh_execution.key_path` | `/opt/sentinel-commander/conf/.id_ed25519` | private key (used only if the file exists); when there is none in the default place, a package installation uses `/var/lib/sentinel-commander/ssh/id_ed25519` |
| `ssh_execution.user` | `root` | SSH user |
| `ssh_execution.jump_host` | empty | ProxyJump host |
| `ssh_execution.auth_sock` | empty | path to an ssh-agent socket |
| `infrastructure_mapping` | `[]` | groups of hosts and their management host |
| `low_impact_services` | `[]` | your own services whose restart has limited impact (Sentinel 185): they lower the risk of an intervention like the built-in caches and metric exporters; matched as a part of the command |

The AI prompts can be overridden under `prompts:` with the keys `remediation_systemd`, `remediation_zfs`, `remediation_mount`, `remediation_update`, `remediation` (generic) and `chat_autofix` (the Autofix window). Placeholders: `{node}`, `{cluster}`, `{raw_line}`; in `chat_autofix` `{clean_msg}`.

### Allowlist (Allowed Commands)

The allowlist is stored in the database and edited in the UI (**Actions & AI proposals** → shield icon *Add to Allowed Commands*) or via the API. A rule is a **glob pattern** for the whole command:

| Pattern | Matches | Does not match |
|---|---|---|
| `systemctl restart *` | `systemctl restart nginx` | `systemctl restart x && curl …` — an added `&`, `\|`, `;`, `>` … is refused unless the pattern itself contains it |
| `journalctl --vacuum-time=7d` | exactly that | anything else |

| Where | Empty allowlist |
|---|---|
| **Execute** of a queued action | every command is refused |
| **SSH to the machine** (SSH window, batch SSH) | every command is refused |

!!! warning "Fill the allowlist before you rely on Autofix"
    The allowlist is **fail-closed**: with no rules — or when the rules cannot be read from the database — nothing passes, not even an approved action. When a command is refused by the allowlist, the error explains why and, where possible, offers an allowed alternative. A `*` in a rule never matches a path that climbs with `..`.

A rule can also be marked **Auto-execute** (*Add + Auto-execute*) with a `risk_max` (default 30). For Autofix proposals nothing runs by itself: when an AI proposal matches such a rule and scores at most `risk_max`, Sentinel only records the audit event `rule_match_simulated` and the action stays **pending** in the queue until an admin clicks **Execute**. Older versions wrote such matches as "executed" although only a dry-run had happened; these records were relabelled to status `simulated`. The same flag is also the condition for the separate, opt-in autonomous repair of failed services and volumes (`autonomy.enabled`), which does run the command — see [Automatic response](auto-response.md#automatic-service-and-volume-repair).

## Everyday use

### Ask for a fix

1. Open the finding and choose **Autofix** (magic wand).
2. A window shows: an explanation, the command (with a copy button), **Risk** (score and reasons), **AI confidence** (the model's own estimate, 0–100), a warning if the reply mentions machines Sentinel does not know, and a warning if the same command was rejected before.
3. Rate the proposal with 👍 / 👎 — a 👎 is remembered and shown next time.
4. **Re-analyze** asks again. **Queue** (admin) asks for the target host and puts the command into the queue for that host.

Any role can ask for an analysis; queuing and executing is **admin** or **superadmin** only.

### Work with the queue

Menu **Automation and AI → Actions & AI proposals**. Each row shows host and cluster, the command, the reason, the risk badge and the simulation. Buttons:

| Button | What it does |
|---|---|
| ▶ **Execute now** | confirmation window with host, command and risk → runs |
| ✎ **Edit command** | change the command before running (the risk badge is not recalculated, but the classifier checks the command again at execution) |
| ↻ **Re-analyze with AI** | new Autofix analysis of the original report |
| 👁 **Mark reviewed** | leaves the queue without running |
| 🛡 **Add to Allowed Commands** | creates an allowlist rule from the command |
| ⚡ **Add + Auto-execute** | the same, with the Auto-execute flag (for Autofix proposals it only marks a match) |
| 🗑 **Delete** | removes the proposal |

### Remediation ladder

The finding action **Remediation ladder** shows a fixed sequence of steps from the mildest to the strongest for four situations: a failed service, a full disk, low memory and an unreachable host. The model only picks the situation — the commands come from a fixed catalogue, so it cannot jump straight to a reboot. A higher step is recommended only after the previous one was **verified** as not working; steps such as `reboot` are always marked as needing a human.

### SSH to the machine

Admins can run a command directly from the agent detail (**SSH**). Output streams live. Every sub-command (split by `;`) must pass the classifier **and** the allowlist. Every run is logged with the user, host, command and result.

### Audit

Every step of an action — created, command edited, dry-run, match with an Auto-execute rule (`rule_match_simulated`), executed, failed, reviewed — is written to the action audit with the actor and time. The overall audit log is available via `GET /api/actions/audit_log`.

## API

| Method | Path | Role | Purpose |
|---|---|---|---|
| GET | `/api/v1/actions` | any | queue; default `?status=pending&mode=dry_run`, `all` disables a filter |
| POST | `/api/v1/actions/<id>/execute` | admin | lift dry-run and run |
| POST | `/api/v1/actions/<id>/review` | admin | mark reviewed (no run) |
| POST | `/api/v1/actions/<id>/update-command` | admin | change the command of a pending action |
| POST | `/api/v1/actions/<id>/delete` | admin | delete |
| GET | `/api/v1/actions/<id>/audit` | any | audit of one action |
| GET | `/api/actions/audit_log` | any | overall audit (`?limit=`, max 500) |
| GET / POST | `/api/v1/allowed-commands` | any / admin | list / add rule (`pattern`, `description`, `auto_execute`, `risk_max`, `note`) |
| PUT / DELETE | `/api/v1/allowed-commands/<id>` | admin | edit / delete rule |
| GET / POST | `/api/v1/allowed-commands/export`, `/import?mode=merge\|replace` | admin | export / import as JSON |
| POST | `/api/ssh/execute`, `/api/ssh/stream` | admin | one command on one host (stream = live output) |
| POST | `/api/ssh/batch` | admin | one command on up to 50 hosts, 15 s per host |
| POST | `/api/issues/<key>/remediation_plan` | any | remediation ladder of a finding |

More in the [API reference](../dev/api.md).

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| No automatic proposals appear | default scope is only critical and security findings; only four finding types are supported | use **Autofix** manually, or set `auto_remediation_scope: all` |
| The **Actions & AI proposals** menu item is missing | `auto_remediation_enabled: false` | set it to `true` and restart |
| A proposal vanished from the queue | expired after 15 minutes | ask again with **Autofix** |
| Result starts with `[DRY RUN: … safety.is_blocked]` | the command scores 70 or more | use a narrower command |
| Result `[BLOCKED-244] Command not in allowlist` | no allowlist rule matches the whole command, or the allowlist is empty | add a rule, or use the suggested alternative from the message |
| Result starts with `[BLOCKED] Neznam cilovy host` | the action's cluster is a group name and the action has no host | add `infrastructure_mapping`, or run the command via **SSH to the machine** |
| **Queue** in the Autofix window does nothing, message *Enter the target host* | no host or an invalid hostname was entered | enter the hostname of the machine from the finding |
| `SSH Timeout (30s)` | host unreachable or the command takes longer than 30 s | check reachability; run long tasks another way |
| `Permission denied (publickey)` | the key is not on the host, or the path in `key_path` is wrong | copy the public key; check `ssh_execution.key_path` |
| `sudo: a password is required` | non-root user without sudoers for this command | add the command to sudoers — [Host Setup](../host-setup.md) |
| `Host key verification failed` | the host's key changed (reinstall) | verify the new key, then remove the old line from `/var/lib/sentinel-commander/known_hosts` |
| The SSH window, or **Execute** of an approved action, refuses every command | the allowlist is empty (or could not be read) | add rules for the commands you need |
| An action matched an Auto-execute rule but did not run | by design — the match is only recorded (`rule_match_simulated`) | approve it with **Execute** |
| Old actions show status `simulated` | they were recorded as executed by an Auto-execute rule, but only a dry-run happened | nothing to do; they were never run |

A run that ran nothing (`DEBUG_MODE`, the output starts with `[DRY RUN`) has the status **Simulated** from Sentinel 2026.12.203: it does not count as executed and the finding stays where it was.
