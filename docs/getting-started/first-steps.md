# First steps

This guide walks you through everything you need for everyday work in ten minutes. Nothing to install — a browser is enough.

## 1. Log in

1. Open the Sentinel address your administrator gave you (for example `https://sentinel.example.com:5050`).
2. Log in with your company account (LDAP) or the account your administrator created.
3. If two-factor authentication is on, enter the code from the app on your phone.

!!! note "What you see depends on your role"
    | Role | Allowed to |
    |---|---|
    | **viewer** | read only — overview, findings, charts |
    | **admin** | also resolve findings, approve actions, set up notifications |
    | **superadmin** | also manage users and settings, and see root logins |

## 2. Find your way around

```mermaid
flowchart TB
    H["<b>Header</b> — what is running · critical findings · events · Status · search (Ctrl+K) · user menu"]
    subgraph Body[" "]
        direction LR
        M["<b>Left menu</b><br/>Overview · AI chat · Findings · Security · Machines · Analytics & AI · Administration"]
        subgraph Main["Main area"]
            T1["<b>Overview</b><br/>tiles, what to deal with now, summary"]
            T2["<b>AI chat</b><br/>AI assistant"]
        end
    end
    H --> Body
```

- The **header** says whether everything runs and how many findings are critical. **Status** opens the state of the single parts. Click a badge to see more.
- The **left menu** leads to finding lists, security views, machines and tools, with counts of findings (on a phone open it with **Menu** in the bar at the bottom). This documentation is under **Documentation** at the bottom of the menu; in the viewer role, which has no menu, it is in the user menu.
- **Overview** is the default screen — the state at a glance.
- **AI chat** is the assistant you can ask about the state of your infrastructure.

!!! tip "Quick search"
    Press **Ctrl+K** (⌘K on a Mac) and start typing — a host, a finding, an action or a documentation page. Pick with the arrow keys, open with Enter.

## 3. Read the overview

The **Overview** shows tiles:

| Tile | Meaning | Click |
|---|---|---|
| **Critical** | number of critical findings (signs of an attack or a serious failure) | opens them |
| **Security** | security findings | opens them |
| **Critical RT tickets (past SLA)** | tickets past their deadline (only where a ticket system is connected) | ticket list |
| **Agents offline** | how many machines stopped reporting | agents table filtered to offline |
| **Resolved in 24 h** | what resolved by itself or by hand | history |

Below the tiles is **What to deal with now**: the most severe findings, each with the buttons **Resolve**, **Snooze** and **Details**. Under it, **Summary** holds the most affected machines, a chart of new reports by hour and what changed since your last visit.

More in [Overview](../user/overview.md).

## 4. Open your first finding

1. Click a row in **What to deal with now**: its detail opens. All findings are under **Findings → All incidents** in the left menu.
2. In the list each finding is a **card**. Top left is a coloured **severity** label, next to it the **category**, then the time and the detector.

    | Label | Meaning |
    |---|---|
    | 🟥 **CRITICAL** | sign of an attack (reverse shell, planted account…) — act now |
    | 🟧 **HIGH** | serious — handle today |
    | 🟨 **MEDIUM** | ordinary failure — take a look |
    | ⬜ **LOW** | maintenance, information — the daily digest is enough |

3. The card text says **what happened and what to do** — for example "Disk /var on web-01 is 91 % full".
4. The **↗** icon opens the detail: why it matters, what to do, the buttons **Resolved** and **Snooze**, and the timeline. The **⋮** icon holds actions: resolve, investigate, edit, stop reporting.

More in [Findings](../user/findings.md).

## 5. Set up notifications

Without this, nothing reaches your phone or e-mail.

1. Open the user menu in the header → **My notifications**.
2. Set up a way: the [application on the phone](../components/app.md#pair-the-phone), **Home Assistant** (address and webhook ID), **e-mail** or [another one](../user/notifications.md#1-ways). The **Send test** button sends a message; check that it arrived.
3. With both turned on, choose in the table **Which way it goes** the main way and the backup for each category.
4. Under **What I receive** choose categories, then the minimum severity.
5. Save.

More in [Notifications](../user/notifications.md).

!!! success "Done"
    You can now read the overview, open a finding and receive notifications. The rest of the documentation goes deeper — come back when you need something.

## Where next

- [Findings — cards and actions in depth](../user/findings.md)
- [Notifications — what, when and where](../user/notifications.md)
- [Predictions and trends](../user/predictions.md)
- [Glossary](glossary.md)
