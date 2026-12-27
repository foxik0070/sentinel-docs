# Findings

A finding (incident, issue) is **one concrete thing that is not right**. This chapter explains how a finding is created, how to read it and what you can do with it.

## Where findings come from

```mermaid
flowchart LR
    A["Agent on a machine<br/>(every minute)"] -->|check results| S
    D["Detector in Sentinel<br/>(reads logs)"] -->|line with a problem| S
    X["Alert, HW, webhooks"] -->|reports| S
    S{"Sentinel<br/>store finding"} -->|ignored?| I["drop"]
    S -->|new| N["card + notification"]
    S -->|exists| P["confirm only<br/>(last seen time)"]
```

- The **agent** reports what it finds directly on the machine (disks, services, security, updates).
- A **detector** finds a problem in a log Sentinel reads (monitoring, tickets, service logs).
- If an agent and a detector report the same thing, the **agent** wins — no duplicate is created.

## Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Active: source reports
    Active --> Active: confirmation (every cycle)
    Active --> Resolved: source stops reporting / by hand
    Active --> Ignored: ignore permanently
    Resolved --> Active: problem returns
    Resolved --> [*]
```

A finding **resolves by itself** when its source stops reporting it (except the kinds [only a person closes](../components/auto-response.md#security-findings-and-how-they-close)). If it returns within 24 hours after being resolved at least twice, it gets the **#recurring** tag.

## Reading a card

```
┌─▌ CRITICAL  SECURITY   3 min ago · Login attacks · web-01 ──────────────┐
│▌  48 failed logins from 203.0.113.7 within 5 minutes.                   │
│▌  Suggestion: check whether the address is blocked.                     │
│▌                                            lasts 2 h   ↗   ⋮           │
└─────────────────────────────────────────────────────────────────────────┘
```

| Part | Meaning |
|---|---|
| **Coloured stripe on the left** | severity colour — visible without reading |
| **Severity label** | CRITICAL / HIGH / MEDIUM / LOW |
| **Category label** | Security, Root, Agents, Infrastructure, Maintenance, Predictions, Security Center |
| **Time and detector** | when it appeared and what found it (human name) |
| **Text** | the full message as a plain sentence, in your chosen language |
| **lasts …** | how long the problem has lasted |
| **↗** | finding detail |
| **⋮** | actions menu |

### Severity

| Severity | When | Notification |
|---|---|---|
| 🟥 **Critical** | signs of an attack: reverse shell, crypto mining, rootkit, UID 0 account, SUID file in /tmp, process running from a deleted file | always immediately |
| 🟧 **High** | serious failure or security suspicion | according to your settings |
| 🟨 **Medium** | ordinary failure — service down, disk full | according to your settings |
| ⬜ **Low** | maintenance, information | usually only in the daily digest |

Operational and hardware problems are at most **high** — critical is reserved for attacks so it keeps its meaning. The worst of them are still [announced as critical](notifications.md#failures-announced-as-critical).

### Addresses in messages

An IP address in the text of a finding or notification is followed by what is known about it, for example `10.0.3.17 (vpn-jnovak.example.com · VPN jnovak)` or `203.0.113.5 (public · Germany · Example ISP)`:

- **name from DNS** (PTR record, verified by a forward lookup — otherwise marked as not matching),
- **VPN user** derived from the name (`vpn-<login>.…`),
- **type** — internal, VPN or public; for public addresses also the country and ISP from the local GeoLite2 database.

For public addresses the DNS name is not looked up by default (the reverse lookup would end at a DNS server the attacker may control). The same information is shown for connected clients, active sessions and the user audit. Settings: `ip_info` in [Configuration](../admin/configuration.md).

## Finding lists

Under **Incidents** in the left menu you find lists by kind (All incidents, Log records, Agent records, Security, Root, RT tickets, Ignored). A list:

- loads **in batches of 50** — the "Load more" button is at the bottom;
- has **search** (a text search covers everything at once);
- shows "Showing X of Y";
- groups cards by machine or cluster (groups can be collapsed).

## Actions

The card has a **comment** icon directly on it (write a note for colleagues; it shows in purple on the card). Everything else is in the **⋮** menu:

| Group | Action | What it does |
|---|---|---|
| **Resolve** | Mark as resolved | the finding leaves the list |
| **Find out more** | Remediation ladder, Similar incidents, Analyse with logs, Verify validity, Dependencies, SSH to the machine | steps from the mildest fix up, earlier similar cases, AI explanation from logs, an immediate check whether the problem persists |
| **Change** | Add tag, Colour label | your own marking |
| **Stop reporting** | Ignore permanently, Mark as false alarm, Delete record | see below |
| **Other** | Share | link to the finding |

Actions that change state are visible only to **admin** and **superadmin**. Resolve, ignore and delete happen immediately without a confirmation dialog — but an **Undo** bar appears at the bottom and the action can be reverted for **8 seconds**.

!!! tip "On a phone"
    Just swipe the card: **right = resolve**, **left = ignore**. Undo works here too for 8 s.

!!! warning "Resolve vs. ignore vs. delete"
    - **Resolve** — the finding disappears; if the problem persists, the source creates it again within a minute.
    - **Ignore permanently** — the finding is no longer **created** at all. Sentinel still remembers when it last appeared; the Ignored window shows "still reporting", and once a month you get a reminder about ignored findings that keep coming back. You can lift the ignore in that window.
    - **False alarm** — records that the report was wrong (helps tune detectors and the AI).
    - **Delete record** — removes the record; if the problem persists, it comes back.

### AI analysis window

**Analyse with logs** opens a window right away, in front of everything else:

- **Chips** at the top: the finding key, the log source (the log file sent to the model, or a warning that no log was available) and how long the analysis took.
- While waiting, a **progress** bar with the elapsed time — a small model can take minutes.
- The **answer** is formatted: headings (including numbered sections such as "1. What happened"), bold text, code and lists.
- Actions **Copy** (the answer to the clipboard), **Analyze again** and **Close**.

Closing the window (button, Esc or the browser's Back) only closes it; it never leaves the application.

## Finding detail

The detail shows a timeline (created, acknowledged, comments, state changes), the original line from the source, an AI explanation and suggestions. For recurring agent findings it can offer a **suggested permanent change to the agent configuration** so the false report stops coming back.

## History

**Tools → Monitoring & Tools → History tab** shows resolved findings (default 30 days, choice of 24 h / 7 / 30 / 90 days, filter by machine and text). The "Resolved in 24 h" tile opens the history for 1 day.
