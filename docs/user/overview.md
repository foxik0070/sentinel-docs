# Overview

The overview is the first screen after login. It answers **"is everything fine, and if not, what do I deal with now?"** — without clicking.

![The overview with invented data](../assets/screens/dashboard.webp)

## Header

| Element | What it does |
|---|---|
| **Instance name** | link to the project repository |
| **Running** (first badge) | green *Running* when the server, the agents and the other parts respond. Otherwise it says what is wrong: *Connection lost*, the names of machines that are not responding or are waiting for approval, *Overwatch not reporting*, *Network sensor not reporting*, *MQTT disconnected*, or *Problems* with their number. A click opens the window of that part; with more problems at once, or none, it opens **Status**. |
| **Critical** | number of critical findings, or *Nothing critical*. A click opens them. |
| **Unread** / **Events** | the event center: recent alerts, the daily AI overview and a collapsible *Changes in 24 h* list (findings opened and closed, new and quiet machines). The badge counts unread active findings of high and critical severity; with none it says *Events*. |
| **Status** | the state of the single parts, see below |
| **On duty** | who is on duty and until when, see [below](#who-is-on-duty); only when your administrator has set it up |
| **Search (Ctrl+K)** | command palette — hosts, findings, actions, documentation pages |
| **User menu** | personal settings only: *My notifications*, second factor (2FA), appearance, mode, language, browser notifications, alert sound (the last four show their state) and log out |

Up to 1300 px width the badges move to a second row. On a narrow phone only the first two badges have a text, the others show an icon.

### Status

One tile for each thing that runs, with its state in words; what does not work comes first. Each tile opens its window; parts your installation does not have are left out.

| Tile | What it shows |
|---|---|
| **Connection and server** | state of the connection (with the browser time) and, on a second line, connected users |
| **Agents and devices** | agents online, offline or waiting for approval |
| **AI and knowledge base** | [the AI window](../admin/ai.md#the-ai-window), waiting requests; on a second line AI users on the machines |
| **Servers and clusters** | what Overwatch reports |
| **Network sensor** | [Aegis](../components/aegis.md#in-sentinel) |
| **MQTT** | connected or not (admin) |

Numbers of findings are in the left menu; rest the mouse on a channel or long-press it to see a preview.

## Messages

The envelope in the header opens [Messages](messages.md) between people: the common channel, private conversations and discussions at findings. The number says how many are unread.

## Who is on duty

When your administrator has [set it up](../admin/duty.md), the header says who is on duty and until when; outside the hours it names the next duty. On a phone there is only an icon. Click it, or choose **Duty** in the menu, to see the whole month: today and your own days are highlighted, the arrows change the month. The duty is planned in a Google table, **Plan in the table** opens it. A change there appears here within an hour.

On duty at level L2 you get critical findings whatever your own settings say, and when the duty starts, one message about those still open (your administrator may have chosen otherwise). You need at least one way set up in [My notifications](notifications.md).

## Left menu

| Item | What is in it |
|---|---|
| **Overview**, **AI chat** | the two main screens; the last one you used opens next time |
| **Duty** | the month of duties; only when they are set up |
| **Findings** | all incidents, records from logs and agents, security, root, RT tickets, ignored |
| **Security** | [Security Center](../admin/security-center.md), [Vulnerabilities](../admin/vulnerabilities.md), [Blacklist](../components/alert-router.md#the-blacklist-window-in-sentinel), Aegis, approvals, forensics, AI users |
| **Machines** | [devices](agents.md), infrastructure, log viewer, log groups, dashboard |
| **Analytics & AI** | actions and AI proposals, autonomy, predictions and trends, monitoring and tools, report |
| **Administration** | roles, local accounts, settings, integrations, displays, [backups and retention](../admin/backups.md), [action journal](../admin/audit.md), server information |

One group is open at a time. **Documentation** (and **Open Alert** when set up) is at the bottom of the menu. Between 851 and 1199 px the menu is a bar of icons that widens when a group is opened.

The numbers on the right are counts of active findings ; at *Devices* it is devices online out of all, without those waiting for approval. The number at *AI chat* counts new messages. You see only the items your role may use. A viewer without [permissions](../admin/permissions.md) of their own has no menu: the tabs **Overview** and **Chat** are above the main area and the lists of findings open from **Status**.

On a phone there is a bar at the bottom (Chat, Incidents, Agents, Menu); **Menu** opens this menu. The tabs **Overview** and **Chat** are above the main area.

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

When a machine registered itself, the strip **Waiting for approval** with its name is at the top. A superadmin has the button **Approve** there, see [A machine waiting for approval](../admin/agents.md#a-machine-waiting-for-approval).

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
