# Agents

An **agent** is a small program on a monitored machine. Every minute it runs its checks and sends the result to Sentinel. This page shows how to watch agents in the app. Installing and configuring the agent is covered in the administrators section.

## How an agent communicates

```mermaid
sequenceDiagram
    participant A as Agent (machine)
    participant S as Sentinel
    loop every cycle (~60 s)
        A->>A: checks (disks, services, security, updates…)
        A->>S: HTTPS: state + changes + metrics
        S-->>A: OK
    end
    Note over S: no report for > 3 min → agent offline
```

The agent **always connects to Sentinel by itself** (outbound HTTPS). Sentinel never connects to machines and needs no open port on them.

## Agents table

Open it from the left menu (**Infrastructure → Manage Agents**, or the agents badge in the top bar) or via the **Agents offline** tile.

| Column | Meaning |
|---|---|
| **State** | online / offline (green / red dot) |
| **Host** | machine name |
| **Version** | agent version; "✓ current", or a warning when it differs from most of the fleet |
| **OS** | distribution and version |
| **Incidents** | number of active findings by severity |
| **Response** | when the agent last reported |

- Click a header to **sort**.
- **Search** and **filters** (state, version) are above the table. Below it is "Showing X of Y"; when a filter hides something, a notice with a **Show all** button appears.
- With more than one group, agents are **grouped by cluster**.
- On a phone a list of cards replaces the table.

Click a row to open the **agent detail**: active findings with full text, OS, version, charts and last report.

## Offline agent

When an agent stops reporting, Sentinel creates a finding in the Agents category. If a machine is off on purpose (maintenance, test machine), you can turn off offline reports for it with the **bell** icon in the agent's row.

!!! tip "Agent is offline — what to check"
    1. Is the machine running? (`ping`)
    2. Is the agent service running? (`systemctl status sentinel-agent`)
    3. Can the machine reach Sentinel? (`curl -k https://<sentinel>:5050/api/status_check`)
    4. Agent log: `journalctl -u sentinel-agent -n 50`
