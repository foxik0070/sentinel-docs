# Overview

The overview is the first screen after login. It answers **"is everything fine, and if not, what do I deal with now?"** — without clicking.

## Header

| Element | What it does |
|---|---|
| **Instance name** | link to the project repository |
| **Running** (first badge) | green *Running* when the server, the agents and the other parts respond. Otherwise it says what is wrong: *Connection lost*, a machine that is not responding, *Overwatch not reporting*, *Network sensor not reporting*, *MQTT disconnected*, or *Problems* with their number. A click opens the window of that part; with more problems at once, or none, it opens **Parts**. |
| **Critical** | number of critical findings, or *Nothing critical*. A click opens them. |
| **Unread** / **Events** | the event center: recent alerts, the daily AI overview and a collapsible *Changes in 24 h* list (findings opened and closed, new and quiet machines). The badge counts unread active findings of high and critical severity; with none it says *Events*. |
| **Parts** | the state of the single parts, see below |
| **Search (Ctrl+K)** | command palette — hosts, findings, actions, documentation pages |
| **User menu** | role management, settings and *Integrations* (admin), *My notifications* (admin), appearance and theme, language, browser notifications, alert sound, log out; for the viewer role also this documentation |

Up to 1300 px width the badges move to a second row. On a narrow phone the last two badges show only their icon.

### Parts

One row per part, each opens its own window. Parts your installation does not have are left out.

| Row | What it opens |
|---|---|
| **Connection and server** | state of the connection and the server |
| **Connected users** | who is connected |
| **Agents and devices** | the devices window: agents, Overwatch, Alert nodes, collaborators |
| **AI and knowledge base** | [the AI window](../admin/ai.md#the-ai-window); the number of waiting requests is shown in the row |
| **Overwatch: servers and clusters** | infrastructure servers and clusters |
| **Aegis: network sensor** | [the Aegis window](../components/aegis.md#in-sentinel) |
| **AI users** | who uses which AI tool on the machines (admin) |
| **Findings: security / from agents / from logs**, **Root logins**, **RT tickets** | the list of these findings. Rest the mouse on the number to see the five most severe ones. |
| **Browser time** | only shows the time |

## Left menu

| Item | What is in it |
|---|---|
| **Overview**, **AI chat** | the two main screens; the last one you used opens next time |
| **Findings** | all incidents, records from logs and agents, security, root, RT tickets, ignored |
| **Security** | [Security Center](../admin/security-center.md), [Vulnerabilities](../admin/vulnerabilities.md), [Blacklist](../components/alert-router.md#the-blacklist-window-in-sentinel), Aegis, reactions waiting for approval, Root Audit, audit & forensics, AI users |
| **Machines** | agents, infrastructure, server info, dashboard, logs |
| **Automation & AI** | actions and AI proposals, autonomy, predictions and trends |
| **Tools** | monitoring and tools, report, [backups and retention](../admin/backups.md), [audit](../admin/audit.md), **Documentation** |

The numbers on the right are counts of active findings ; at *Manage Agents* it is devices online out of all. The number at *AI chat* counts new messages. You see only the items your role may use. A viewer without [permissions](../admin/permissions.md) of their own has no menu: the tabs **Overview** and **Chat** are above the main area and the lists of findings open from **Parts**.

On a phone there is a bar at the bottom (Chat, Incidents, Agents, Tools); **Tools** opens this menu. The tabs **Overview** and **Chat** are above the main area.

## Tiles

```mermaid
flowchart LR
    D1["Critical"] --> O1["critical findings"]
    D2["Security"] --> O2["security findings"]
    D3["Critical RT tickets"] --> O3["ticket list"]
    D4["Agents offline"] --> O4["agents table<br/>(offline filter)"]
    D6["Autonomy actions 24 h"] --> O6["Autonomy window"]
    D5["Resolved in 24 h"] --> O5["history for 1 day"]
```

*Critical* and *Security* also say how many are new in 24 hours, *Agents offline* names the machines. The tiles for RT tickets and autonomy are shown only where they are in use.

!!! info "Why does a tile show 0 when I can see findings?"
    Every finding belongs to **exactly one** group (RT tickets, root, security, agents, infrastructure). A critical RT ticket therefore counts towards Critical RT tickets, not Critical. That way numbers are never counted twice.

## What to deal with now

Up to eight findings, the most severe first and among equals the oldest first. Acknowledged, snoozed and ignored findings and RT tickets are not here.

- **Filters:** *All*, *Security* (with root logins), *Operations* (everything else) and *New only* (the last 24 hours).
- **Resolve** closes the finding; for 8 seconds it can be undone.
- **Snooze** hides it for 1, 4, 24 or 72 hours, until morning (8:00) or until Monday; this can be undone too.
- **Details**, or a click anywhere in the row, opens the [finding detail](findings.md#finding-detail).
- **Show all findings** under the list opens all of them.

*Resolve* and *Snooze* are shown to **admin** and **superadmin**.

## Summary

The button **Summary** shows or hides the lower part; the choice is remembered. On a phone it is hidden at first.

- **Hosts with findings** — the three most affected machines; click for the full *Hosts × categories* table. A cell shows the highest severity of that machine in that category; a click opens the findings of that machine with that severity and category.
- **New reports in 24 h** — bars per hour. Hover to see the exact count.
- **Since your last visit** — how many findings appeared and how many were resolved since you last opened Sentinel. Click for the list.

The overview refreshes itself every minute.

## Host card

Click a machine name (anywhere in the app) to open the **host card**: agent version, OS, last report, active findings, metric charts and predictions.
