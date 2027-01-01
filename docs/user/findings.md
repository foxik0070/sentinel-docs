# Findings

A finding (incident, issue) is **one concrete thing that is not right**. This chapter explains how a finding is created, how to read it and what you can do with it.

What every kind of finding means and what to do about it: [Index of findings](finding-index.md).

![The detail of a finding, invented data](../assets/screens/issue-detail.webp)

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
│▌  Repeated failed logins, most from 203.0.113.7                         │
│▌                                            lasts 2 h   ↗   ⋮           │
└─────────────────────────────────────────────────────────────────────────┘
```

| Part | Meaning |
|---|---|
| **Coloured stripe on the left** | severity colour — visible without reading |
| **Severity label** | CRITICAL / HIGH / MEDIUM / LOW |
| **Category label** | Security, Root, Agents, Infrastructure, Maintenance, Predictions, Security Center |
| **Time and detector** | when it appeared and what found it (human name) |
| **Text** | a short title: what happened and to what, in your chosen language. The whole finding is in the detail |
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

Operational and hardware problems are at most **high** — critical is reserved for attacks so it keeps its meaning. The worst of them are still [announced as critical](notifications.md#failures-announced-as-critical), and since 2026.12.196 shown so everywhere.

### Addresses in messages

An IP address in the text of a finding or notification is followed by what is known about it, for example `192.0.2.17 (vpn-jnovak.example.com · VPN jnovak)` or `203.0.113.5 (public · Germany · Example ISP)`:

- **name from DNS** (PTR record, verified by a forward lookup — otherwise marked as not matching),
- **VPN user** derived from the name (`vpn-<login>.…`),
- **type** — internal, VPN or public; for public addresses also the country and ISP from the local GeoLite2 database.

For public addresses the DNS name is not looked up by default (the reverse lookup would end at a DNS server the attacker may control). The same information is shown for connected clients, active sessions and the user audit. Settings: `ip_info` in [Configuration](../admin/configuration.md).

## Finding lists

Under **Findings** in the left menu you find lists by kind (All incidents, Log Records, Agent Records, Security Records, Root Records, RT Tickets, Ignored). A list:

- loads **in batches of 50** — the button *Show 50 more* is at the bottom;
- has **search** (a text search covers everything at once, also the original message that the card does not show);
- shows how many cards of all pass the filter (*12 of 80*);
- groups cards by machine or cluster (groups can be collapsed).

In the list `j`/`k` choose a card, `a` acknowledges it and `r` checks it again (inside the list these keys do not refresh the status or open the tools). A note says when the automatic refresh is paused, with a button to refresh.

## Actions

The card has a **comment** icon directly on it (write a note for colleagues; it shows in purple on the card). Everything else is in the **⋮** menu:

| Group | Action | What it does |
|---|---|---|
| **Resolve** | Mark as resolved | the finding leaves the list |
| **Investigate** | Remediation ladder, Similar incidents, Analyze with logs, Verify it still applies, Dependencies, SSH to the machine | steps from the mildest fix up, earlier similar cases, AI explanation from logs, an immediate check whether the problem persists |
| **Edit** | Add tag, Color label | your own marking |
| **Stop reporting** | Ignore permanently, Mark as false alarm, Delete record | see below |
| **Other** | Share | link to the finding |

Actions that change state are visible only to **admin** and **superadmin**. Resolve, ignore and delete ask nothing: the finding disappears at once and for **8 seconds** a message with **Undo** takes it back.

Where there is no undo, the application asks first, in its own dialog. The button names the action, for example *Delete all* or *Block*. **Cancel**, Esc and the browser's Back mean no.

!!! tip "On a phone"
    Just swipe the card: **right = resolve**, **left = ignore**. One swipe does one thing, and both can be undone for 8 s.

!!! warning "Resolve vs. ignore vs. delete"
    - **Resolve** — the finding disappears; if the problem persists, the source creates it again within a minute.
    - **Ignore permanently** — the finding is no longer **created** at all. Sentinel still remembers when it last appeared; the Ignored window shows "still reporting", and once a month you get a reminder about ignored findings that keep coming back. You can lift the ignore in that window. When its severity rises above the one you ignored, it comes back by itself. Something new under the same finding brings it back too: another failed service, disk, systemd unit or changed file. If you ignore it again, that covers everything it holds at that moment. For the first day after the upgrade an ignore from an older version learns what it covers, and covers everything until then. A finding that lists things only in its text (containers, services that keep restarting, backup repositories) is ignored as a whole.
    - **False alarm** — records that the report was wrong (helps tune detectors and the AI).
    - **Delete record** — removes the record; if the problem persists, it comes back.

### AI analysis window

**Analyze with logs** in the card's menu and **Analyze with AI** in the detail open this window right away, in front of everything else:

- **Chips** at the top: the finding key, the log source (the log file sent to the model, or a warning that no log was available) and how long the analysis took.
- While waiting, a **progress** bar with the elapsed time — a small model can take minutes.
- The **answer** is formatted: headings (including numbered sections such as "1. What happened"), bold text, code and lists.
- Actions **Copy** (the answer to the clipboard), **Analyze again** and **Close**.

Closing the window (button, Esc or the browser's Back) only closes it; it never leaves the application.

## Finding detail

The **↗** icon on a card or a row in [What to deal with now](overview.md#what-to-deal-with-now) opens the detail at the side. From the top it shows:

1. the severity, the machine and the finding [taken apart for reading](#the-text-of-a-finding);
2. **Why it matters** and **What to do** — one sentence and a few steps. They are written for the frequent detectors, for each weak spot of [Security Center](../admin/security-center.md), attacks in the network, the firewall, the UPS and nodes out of service, and describe the kind of problem, not your particular machine. A finding of another detector does not have them;
3. the buttons;
4. the category, the detector, the first and last time it was seen and the count; links to Alert for the addresses in the text, when Alert is connected;
5. for a recurring agent finding possibly a **suggested permanent change to the agent configuration** so the false report stops coming back;
6. the timeline (created, acknowledged, comments, actions, resolved).

### The text of a finding

A long message is shown in parts, so that the important thing comes first:

- a **title** of one line: what happened;
- the **rest of the sentence**, when there is any;
- **facts** with their names: who, when, where, how many;
- **items**, for example the changed files, with the lines that were added (**+**), removed (**−**) or changed (**~**). *Not listed: 5 more* means that the machine did not send the others;
- **advice**, when Sentinel knows any;
- **Original message**, folded at the end: exactly what the machine sent. A text over 8000 characters is cut and says so.

Sentinel takes apart only messages it knows. Any other finding keeps its sentence. When a detail matters, for example a whole key fingerprint, open the original message.

The finding *A new machine is waiting for approval* has the button **Go to the approval** here.

### Buttons

| Button | What it does | Who |
|---|---|---|
| **Resolved** | the finding leaves the list | admin |
| **Snooze** | hides the finding for 1, 4, 24 or 72 hours, until morning (8:00) or until Monday | admin |
| **Analyze with AI** | opens the [AI analysis window](#ai-analysis-window) | admin |
| **More → Ignore permanently** | the finding is no longer created | admin |
| **More → Add a comment** | a note for colleagues | admin, operator |
| **More → Copy link** | a link to this finding | everyone |
| **More → Delete record** | removes the record | admin |

Resolving, snoozing, ignoring and deleting can be undone for 8 seconds. Several findings can be put off at once from the selection bar of a list (1, 4, 24 or 72 hours, Sentinel 2027.01.001), with **Undo**. Snoozed findings are shown in a list by the button *Show snoozed* above it.

**Link to a finding.** *Copy link* gives an address ending with `#issue/<key>`. It opens the detail of that finding, if the reader's role may see it; whoever is not signed in signs in first. Where the browser does not allow copying (plain HTTP), the address is shown in a message.

## Planned changes

An ansible run or a maintenance leaves one "watched files changed" finding on every machine. From Sentinel 2026.12.200 the [phone application](../components/app.md) (2026.12.012) can confirm such findings together. An administrator sees the group with its logins and files, writes a note and confirms; the web page does not offer this.

A group is two or more findings with the same SSH logins around the changes, at most an hour apart. Only the listed findings are closed, each only while it is unchanged. Never offered: a change nobody was seen logged in for, a key of root, a new account, an account that became root, and findings somebody has acknowledged.

## History

**Analytics & AI → Monitoring & Tools → History tab** shows resolved findings (default 30 days, choice of 24 h / 7 / 30 / 90 days, filter by machine and text). The "Resolved in 24 h" tile opens the history for 1 day.
