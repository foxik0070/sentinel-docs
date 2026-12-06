# Automatic Response to Security Findings

Sentinel can react to a security finding on its own: collect evidence, propose a
containment action, or carry one out. This page explains what it does, how it is
configured and — most importantly — which safeguards exist and why.

!!! warning "Default is dry-run"
    Automatic intervention is **off by default**. The response is evaluated and
    logged, but nothing is executed until an administrator deliberately switches
    the mode. Enable it only once dry-run has shown how often it would trigger
    and against whom.

## Where it runs, and why there

The response runs **in the agent, on the affected host** — not from the server
over SSH.

The agent is already on the machine, so it needs no credentials to act, and it
keeps working when the server cannot reach the node. That is exactly the moment
a response matters most: if the path from the server is what broke, an
SSH-driven response would be unavailable precisely when it is needed.

## Two layers

### Evidence collection — read-only

A finding on its own only says *something changed*. Who was logged in, from
where, what was running, and how the file actually looks are the facts that
decide whether it was a legitimate change — and they disappear within minutes.

Collection therefore runs at detection time and **changes nothing**: no writes,
no shell, and only read-only programs. A failure of collection never takes down
the report of the finding itself.

All collected text passes through secret redaction before it leaves the host.
Pattern-based redaction is best-effort, so the size limits are deliberately
low: the less text leaves the machine, the smaller the surface for a leak.

### Intervention — gated

Intervention is split into a **decision** part, which runs nothing and is
therefore fully testable, and an **execution** part with a single gate. Without
`mode: execute`, the execution path does nothing beyond a journal entry.

The shipped playbook, `compromised_account`, has three steps:

| Step | What it does |
|---|---|
| `ban_source_ips` | Bans the addresses of the account's active sessions |
| `lock_shell` | Adds a notice and `exit 1` to the shell startup files |
| `kill_user_processes` | Terminates **all** of the account's processes |

## Configuration

```yaml
checks:
  security:
    evidence:
      enabled: true
      collect: [files, processes, connections, logins, crontab]

    auto_response:
      mode: dry_run            # log_only | dry_run | propose | execute

      limits:
        max_per_host_per_hour: 3
        max_total_per_hour: 10

      never_lock:
        uid_below: 1000
        users: []              # fill in before switching to execute
        hosts: []              # e.g. management patterns

      undo_dir: /var/lib/sentinel

      playbooks:
        compromised_account:
          triggers:
            - "persistence:authorized_keys"
            - "persistence:cron"
          steps: [ban_source_ips, lock_shell, kill_user_processes]
          message: |
            This account has been locked due to suspicious behaviour.
            Please contact your system administrator.
```

The agent reads its configuration **on SIGHUP**, not on its own. After editing,
send `kill -HUP <agent PID>`.

## Safeguards, and the reasoning behind each

**`dry_run` is the default.** Everything is evaluated and logged; nothing runs.

**An empty `never_lock.users` refuses `execute` outright.** Locking a service
account would blind monitoring at the exact moment of an incident, so the list
has to be a conscious entry rather than a default nobody reviewed.

**The rate limit survives a restart.** It is part of the persisted agent state,
so a crash loop cannot be used to get around it.

**An account whose UID cannot be resolved counts as protected.** If we cannot
tell what kind of account it is, we do not lock it.

**Only key and cron changes trigger the playbook.** They are a strong signal.
Firing on every suspicious-behaviour finding would include routine events, and
each one would lock a user out.

**The message is configuration, not code**, so the contact details belong to the
deployment rather than to the project.

## Consequences to weigh before enabling

These are deliberate trade-offs, not oversights:

- **The lock does not expire.** A false positive keeps the user locked out until
  somebody runs the undo script.
- **Batch jobs are killed too.** On a compute login node that can mean losing
  hours of work the attacker did not cost.
- **Banning the address of an active session can affect others** if the user
  comes through NAT.
- **If the account is not logged in, no address is banned** and the remaining
  steps still run.

## Reversing an intervention

Locking backs up the original shell files and writes an unlock script to
`undo_dir`. Every executed intervention is additionally recorded in the server's
**permanent security history**, with the trigger, the account and the path to
that script — so whoever takes the user's call can see what happened instead of
guessing. That history lives outside the database and survives the finding being
closed or deleted.

Unlocking deliberately does **not** unban addresses and cannot bring killed
processes back. Those are separate, explicit steps.

The full procedure is in `UNLOCK.md` in the agent repository.

!!! note "Unlocking does not fix anything"
    The lock was triggered by a change to SSH keys or cron entries. If the
    account really was compromised and you only unlock it, the attacker keeps
    their access. Verify the change was legitimate — the evidence attached to
    the finding is there for exactly that — before unlocking.

## Why security findings do not close themselves

A finding in the security channel is **not** closed when the source stops
reporting it. "The attack stopped" is not "the attack did not happen", and it is
certainly not "somebody looked at it".

When the source reports OK, the finding records the time it stopped being
observed and stays active until a person acknowledges it. The notification says
so: *no longer occurring — awaiting acknowledgement*, rather than *resolved*.

Which detections count as security findings is set by the channel map, so adding
a detector does not require a code change:

```yaml
channels:
  root:     ["root_monitor", "agent_security_root_monitor"]
  security: ["agent_security_*", "detector_security", "sentinel_alert_*"]
```

Evaluation follows the configured order and the **first match wins** — the
patterns overlap, so order matters.
