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
    H["<b>Top bar</b> — instance name · counts of findings by kind · search (Ctrl+K) · event centre · documentation · user menu"]
    subgraph Body[" "]
        direction LR
        M["<b>Left menu</b><br/>Incidents · Security · Infrastructure · Automation & AI · Tools"]
        subgraph Main["Main area"]
            T1["<b>Overview</b> tab<br/>tiles, trend, summaries"]
            T2["<b>Chat</b> tab<br/>AI assistant"]
        end
    end
    H --> Body
```

- The **top bar** shows counts of active findings. Click a number to open those findings.
- The **left menu** leads to finding lists, security views, agents and tools (on a phone it is a bar at the bottom).
- **Overview** is the default tab — the state on one screen.
- **Chat** is the AI assistant you can ask about the state of your infrastructure.

!!! tip "Quick search"
    Press **Ctrl+K** (⌘K on a Mac) and start typing — a host, a finding, an action or a documentation page. Pick with the arrow keys, open with Enter.

## 3. Read the overview

The **Overview** tab shows tiles:

| Tile | Meaning | Click |
|---|---|---|
| **Critical** | number of critical findings (signs of an attack or a serious failure) | opens them |
| **Security** | security findings | opens them |
| **Critical RT tickets** | tickets past their deadline (only where a ticket system is connected) | ticket list |
| **Agents offline** | how many machines stopped reporting | agents table filtered to offline |
| **Resolved in 24 h** | what resolved by itself or by hand | history |
| **New reports in 24 h** | chart by hour | — |

Below the tiles are two lines: **Since your last visit** (what appeared, what was resolved) and **Hosts × categories** (where it is worst). Click for details.

## 4. Open your first finding

1. Click **Incidents → All incidents** in the left menu (or a number in the top bar).
2. Each finding is a **card**. Top left is a coloured **severity** label, next to it the **category**, then the time and the detector.

    | Label | Meaning |
    |---|---|
    | 🟥 **CRITICAL** | sign of an attack (reverse shell, planted account…) — act now |
    | 🟧 **HIGH** | serious — handle today |
    | 🟨 **MEDIUM** | ordinary failure — take a look |
    | ⬜ **LOW** | maintenance, information — the daily digest is enough |

3. The card text says **what happened and what to do** — for example "Disk /var on web-01 is 91 % full".
4. The **↗** icon opens the detail (timeline, comments, suggestions). The **⋮** icon holds actions: resolve, find out more, change, stop reporting.

More in [Findings](../user/findings.md).

## 5. Set up notifications

Without this, nothing reaches your phone or e-mail.

1. Click the **bell** in the top bar (next to the Online status) → **My notifications** tab.
2. Fill in a target: **Home Assistant** (address and webhook ID) or **e-mail**. The **Test** button checks that a message arrives.
3. Under **What I receive** choose categories and the minimum severity.
4. Save.

More in [Notifications](../user/notifications.md).

!!! success "Done"
    You can now read the overview, open a finding and receive notifications. The rest of the documentation goes deeper — come back when you need something.

## Where next

- [Findings — cards and actions in depth](../user/findings.md)
- [Notifications — what, when and where](../user/notifications.md)
- [Predictions and trends](../user/predictions.md)
- [Glossary](glossary.md)
