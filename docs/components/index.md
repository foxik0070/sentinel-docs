# Components

Sentinel is not one program but a group of cooperating parts. **Only Sentinel itself** (the server) is required. Add the others depending on what you want to watch.

## Map

```mermaid
flowchart LR
    subgraph Machines["Monitored machines"]
        AG["Agent"]
    end
    LOG[("logs")]
    subgraph Net["Network"]
        AL["Alert<br/>(attacks, bans)"]
        AE["Aegis<br/>(network sensor)"]
    end
    S["<b>Sentinel</b><br/>findings · predictions · AI · notifications"]
    DET["Detectors<br/>(plugins)"]
    AG -->|HTTPS| S
    AG -.->|separated network| PX["Sentinel Proxy"] -.-> S
    LOG --> DET --> S
    AE -->|HTTPS| S
    AL -->|HTTPS| S
    S --> GW["AI gateway"]
    S --> UI["Web UI"]
    S --> APP["App (Android)"]
    S -->|encrypted| NS["sentinel-notify"] --> APP
    S --> CON["Console (TUI)"]
    S --> HW["HW robot (RPi)"]
    S --> DB["Wall display"]
    S --> BC["Beacon (tray)"]
    S --> NOT["Notifications<br/>Home Assistant · e-mail<br/>ntfy · Teams · webhook"]
```

## Overview

| Component | What it does | Where it runs | Required? |
|---|---|---|---|
| [Agent](agent.md) | checks the machine every minute and sends the result | every monitored machine | recommended |
| [Automatic response](auto-response.md) | optional agent and Sentinel actions (ban, end a process) | agent / Sentinel | no (dry run by default) |
| [Detectors & plugins](plugins.md) | read logs and look for problems | Sentinel server | depends on sources |
| [Overwatch](https://github.com/foxik0070/sentinel-overwatch) | read-only reporter built on the agent's code; needs the `sentinel-agent` package | infrastructure servers where the agent service must not run | no |
| [Alert](alert.md) | network security dashboard — attacks, bans, honeypot | any machine | no |
| [Aegis](aegis.md) | network sensor (IDS) — sees devices without an agent | small board, mini PC or VM between router and switch | no |
| [Console](console.md) | controlling Sentinel from a terminal | administrator's computer | no |
| [App](app.md) | Android client: findings, notifications, on-call work | phone | no |
| [Dashboard](dashboard.md) | read-only wall display of one or more Sentinels | Raspberry Pi or a small server | no |
| [Beacon](beacon.md) | tray icon and notifications on a desktop; not released yet | Windows or Linux computer | no |
| [Notification service](notify.md) | carries encrypted notifications to the app without a VPN | a container of its own, reachable from the internet | no |
| [Sentinel Proxy](proxy.md) | passes on reports of agents from a separated network; in development, no public package yet | a machine or container that sees both networks | no |
| [HW robot](hw.md) | Raspberry Pi robot: status by light, eyes, sound and vibration | Raspberry Pi | no |
| [AI Autofix](autofix.md) | AI fix proposals approved by a person | Sentinel server | no |
| [AI gateway](ai-gateway.md) | one OpenAI-compatible endpoint in front of the models — backend choice, failover, queue | Sentinel server (or another machine) | recommended with AI |

The [Overhealth](overhealth.md) collector and the `sentinel-plugins` package are discontinued.

## How information travels

```mermaid
sequenceDiagram
    participant Z as Source (agent / detector / alert)
    participant S as Sentinel
    participant U as You
    Z->>S: report (state, message, severity)
    S->>S: ignored? duplicate? already exists?
    S->>S: store finding, turn it into a plain sentence
    S-->>U: notification (by your filters)
    U->>S: open the card, resolve / ignore
    Z->>S: problem gone → finding resolves by itself
```

!!! tip "Where to start"
    1. **Sentinel** on a server ([Installation](../admin/installation.md)).
    2. **Agent** on the machines you want to watch ([Deploying agents](../admin/agents.md)).
    3. Optionally **Alert** if you want to see attacks from the network.
