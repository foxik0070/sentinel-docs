# What is Sentinel

Sentinel is **central monitoring for your infrastructure**. Think of it as a front desk that has eyes on every machine, reads every report, and calls you only when something happens that you really need to know about.

## How it works — in one picture

```mermaid
flowchart LR
    subgraph Machines["Your machines"]
        A1["Agent<br/>on server 1"]
        A2["Agent<br/>on server 2"]
        L["Logs and metrics<br/>(collectors, monitoring)"]
    end
    subgraph S["Sentinel"]
        P["Data intake"]
        D["Detectors<br/>(read logs)"]
        N["Findings<br/>(incidents)"]
        T["Predictions<br/>and trends"]
        AI["AI assistant"]
    end
    U1["📱 Phone<br/>(app, Home Assistant)"]
    U2["✉️ E-mail"]
    U3["💻 Web interface"]
    A1 -- "every minute" --> P
    A2 --> P
    L --> D
    P --> N
    D --> N
    P --> T
    N --> U1
    N --> U2
    N --> U3
    T --> U3
    AI --> U3
```

1. **Agents** run on every monitored machine. Every minute they check disks, services, logins, security, temperatures and dozens of other things and send the result to Sentinel.
2. **Detectors** inside Sentinel read logs from other sources (monitoring, ticket system, service logs) and look for problems.
3. Both produce **findings** — each finding is one concrete thing ("disk full on server X") with a **severity** and a **category**.
4. Sentinel sends **notifications** only to people who want them and only when they make sense. The rest goes into a **daily digest**.
5. From long-term data it computes **predictions** — what will break soon (disk full in 9 days, SSD wearing out).

## What Sentinel does

| Area | What it does |
|---|---|
| **Machine monitoring** | disks, memory, services, temperatures, updates, reboots, network, backups, disk wear |
| **Security** | root logins, failed logins, suspicious processes, changes to important files, new network ports, attacks |
| **Clarity** | every finding in Czech or English, with an explanation and a suggested step |
| **Notifications** | phone (Sentinel App, Home Assistant, ntfy), e-mail, Teams; everyone chooses what reaches them and when |
| **Predictions** | when space runs out, when a disk wears out, what changed against last week |
| **AI assistant** | chat over the current state — "what changed overnight?", "why is this server slow?" |
| **Automatic response** | optionally blocks an attacker or ends a forbidden process (dry run by default) |

## What Sentinel is made of

```mermaid
flowchart TB
    S["<b>Sentinel</b><br/>core: intake, findings, notifications, web UI, AI"]
    AG["<b>Agent</b><br/>on every machine"]
    AL["<b>Alert</b><br/>network security dashboard"]
    CO["<b>Console</b><br/>terminal client"]
    PL["<b>Detectors</b><br/>packages with log rules"]
    DO["<b>Documentation</b><br/>this guide"]
    AG --> S
    AL --> S
    PL --> S
    CO --> S
    DO --> S
```

Every part installs from its own package (`.deb` or `.rpm`) and upgrades independently. See **Components** for details.

!!! note "Where Sentinel runs"
    Sentinel is one service on one server (web interface on port 5050). Agents connect to it on their own — Sentinel does not connect to your machines unless you switch on [actions over SSH](../components/auto-response.md#server-autonomy), so it needs no passwords or keys for your servers.

## Next step

Continue with [First steps](first-steps.md) — logging in and finding your way around. The way of one problem through Sentinel is in [How it works](how-it-works.md).
