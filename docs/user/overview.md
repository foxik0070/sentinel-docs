# Overview

The overview is the first screen after login. It answers **"is everything fine, and if not, where?"** — without clicking.

## Top bar

| Element | What it does |
|---|---|
| **Instance name** | link to the project repository |
| **Finding counts** | coloured numbers by kind (critical, security, agents, infrastructure, RT). A click opens exactly those findings — the number in the bar and the count in the window always match. |
| **Search (Ctrl+K)** | command palette — hosts, findings, actions, documentation pages |
| **AI** | one window for AI: overview of the model and the AI gateway, backend settings, the request queue and the knowledge base; the number of waiting requests is shown on the button (admin) |
| **Event centre** (inbox) | recent alerts, the daily AI overview and a collapsible *Changes in 24 h* list (findings opened and closed, new and quiet machines); unread ones are counted on the icon |
| **Bell** (next to the Online status) | opens Notifications & Integrations — your personal notifications |
| **Book** | this documentation |
| **User menu** | role management, settings (admin), appearance and theme, language, browser notifications, alert sound, log out |

Below 1300 px width the status moves to a second row; on a phone the navigation is at the bottom.

## Overview and Chat tabs

The main area has two tabs. **Overview** refreshes itself every few seconds, **Chat** is separate and does not jump when the overview refreshes. The last chosen tab is remembered.

## Tiles

```mermaid
flowchart LR
    D1["Critical"] --> O1["critical findings"]
    D2["Security"] --> O2["security findings"]
    D3["Critical RT tickets"] --> O3["tickets past deadline"]
    D4["Agents offline"] --> O4["agents table<br/>(offline filter)"]
    D5["Resolved in 24 h"] --> O5["history for 1 day"]
```

!!! info "Why does a tile show 0 when I can see findings?"
    Every finding belongs to **exactly one** group (RT tickets, root, security, agents, infrastructure). A critical RT ticket therefore counts towards Critical RT tickets, not Critical. That way numbers are never counted twice.

## Since your last visit

One line: how many findings appeared and how many were resolved since you last opened Sentinel. Click for the list.

## Hosts × categories

The three most affected machines in short; click for the full host × category table with counts. A number in a cell opens that host's findings in that category.

## New reports chart

Bars per hour for the last 24 hours. Hover to see the exact count.

## Host card

Click a machine name (anywhere in the app) to open the **host card**: agent version, OS, last report, active findings, metric charts and predictions.
