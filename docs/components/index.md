# Components

Sentinel is not one program but a group of cooperating parts. **Only Sentinel itself** (the server) is required. Add the others depending on what you want to watch.

## Map

```mermaid
flowchart LR
    subgraph Machines["Monitored machines"]
        AG["Agent"]
    end
    subgraph Collect["Collection without an agent"]
        OH["Overhealth<br/>(SSH collector)"]
        LOG[("logs")]
    end
    subgraph Net["Network"]
        AL["Alert<br/>(attacks, bans)"]
        AE["Aegis<br/>(network sensor)"]
    end
    S["<b>Sentinel</b><br/>findings · predictions · AI · notifications"]
    DET["Detectors<br/>(plugins)"]
    AG -->|HTTPS| S
    OH --> LOG --> DET --> S
    AE -->|HTTPS| S
    AL -->|HTTPS| S
    S --> GW["AI gateway"]
    S --> UI["Web UI"]
    S --> APP["App (Android)"]
    S --> CON["Console (TUI)"]
    S --> HW["HW robot (RPi)"]
    S --> NOT["Notifications<br/>phone · e-mail · Teams"]
```

## Overview

| Component | What it does | Where it runs | Required? |
|---|---|---|---|
| [Agent](agent.md) | checks the machine every minute and sends the result | every monitored machine | recommended |
| [Automatic response](auto-response.md) | optional agent and Sentinel actions (ban, end a process) | agent / Sentinel | no (dry run by default) |
| [Detectors & plugins](plugins.md) | read logs and look for problems | Sentinel server | depends on sources |
| [Overhealth](overhealth.md) | collects machine state over SSH and writes logs for detectors | one machine with SSH access | no (where an agent cannot run) |
| [Alert](alert.md) | network security dashboard — attacks, bans, honeypot | any machine | no |
| [Aegis](aegis.md) | network sensor (IDS) — sees devices without an agent | small board, mini PC or VM between router and switch | no |
| [Console](console.md) | controlling Sentinel from a terminal | administrator's computer | no |
| [App](app.md) | Android client | phone | no |
| [HW robot](hw.md) | Raspberry Pi robot: status by light, eyes, sound and vibration | Raspberry Pi | no |
| [AI Autofix](autofix.md) | AI fix proposals approved by a person | Sentinel server | no |
| [AI gateway](ai-gateway.md) | one OpenAI-compatible endpoint in front of the models — backend choice, failover, queue | Sentinel server (or another machine) | recommended with AI |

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
