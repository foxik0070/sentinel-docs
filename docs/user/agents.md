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

Open it from the left menu (**Machines → Devices**), from **Status → Agents and devices** in the header or via the **Agents offline** tile.

| Column | Meaning |
|---|---|
| **State** | online / offline (green / red dot), or *Waiting for approval* for a machine that registered itself: it is neither online nor offline and Sentinel does not accept its data yet |
| **Host** | machine name and address; *via proxy* and its name when the last report came through [Sentinel Proxy](../components/proxy.md) |
| **Version** | agent version; "✓ current", or a warning when it differs from most of the fleet |
| **OS** | distribution and version |
| **Incidents** | number of active findings by severity |
| **Response** | when the agent last reported |

- Click a header to **sort**.
- **Search** and **filters** (state, version) are above the table. Below it is "Showing X of Y"; when a filter hides something, a notice with a **Show all** button appears.
- When a machine waits for approval, there is a strip with its name at the top and one more filter, *Waiting for approval*. [How to approve it](../admin/agents.md#a-machine-waiting-for-approval).
- With more than one group, agents are **grouped by cluster**.
- On a phone a list of cards replaces the table.

Click a row to open the **agent detail**: active findings with full text, OS, version, charts and last report.

## Other clients (tab Add-ons) {#clients}

From Sentinel 2027.01.001 the tab **Add-ons** of the Devices window also lists what else connects to this Sentinel: wall displays, phones with the Sentinel application, watches, [Sentinel Beacon](../components/beacon.md), the [console](../components/console.md) and other API keys. Hardware panels stay in their own table below.

| Column | What it says |
|---|---|
| **Client**, **Type** | its name, how it signs in and the platform |
| **Owner** | whose key or account it is |
| **Version** | only where the client tells it; the application says its own and the watch's from 2027.01.003 |
| **Last contact**, **Status** | *connected* (within 10 minutes), *recently* (within 7 days), *silent*, *not yet seen*, *paired* or *key expired* |

A superadmin sees all clients, others their own. The button of a row opens where it is managed (displays, API keys, notifications or phone keys). A silent client is never a finding.

## Offline agent

When an agent has not reported for more than 3 minutes, Sentinel creates the finding **Agent not reporting** (Agents category, high severity) and sends a notification according to your filters. The finding tells two situations apart:

- **was stopped** — the agent said goodbye before going silent (service stopped or system shutting down); if this was not planned, find out who stopped it;
- **disappeared without saying goodbye** — the machine is off, unreachable over the network, or the agent crashed.

As soon as the agent reports again, the finding resolves by itself. A restart during a package update comes back sooner and reports nothing. If a machine is off on purpose (maintenance, test machine), turn off offline reports with the **bell** icon in the agent's row, or put it into maintenance.

When a [proxy](../components/proxy.md#a-silent-proxy) goes silent, there is one finding for it with the number of machines behind it, not one for each machine.

!!! tip "Agent is offline — what to check"
    1. Is the machine running? (`ping`)
    2. Is the agent service running? (`systemctl status sentinel-agent`)
    3. Can the machine reach Sentinel? `sudo python3 /opt/sentinel-agent/sentinel_agent.py --doctor` checks the connection and the token. By hand: `curl -o /dev/null -w '%{http_code}' https://<sentinel>:5050/login` → 200; with a certificate of your own add `--cacert /path/to/certificate.pem` (the copy the agent uses, `sentinel_api.ca_bundle`), never `-k`.
    4. Agent log: `journalctl -u sentinel-agent -n 50`
