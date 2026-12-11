# Sentinel Aegis

Sentinel Aegis is a **design for a network probe**: a small computer placed between the router and the switch that reads all traffic on the network and looks for attacks in it. It also sees devices you cannot install an agent on — cameras, smart plugs, phones, TVs.

!!! warning "This is a design, not a shipped product"
    Aegis **does not exist yet as software or a package**. This page describes the intended architecture, hardware and deployment procedure. None of it can be installed via `apt` / `dnf` today; configuration examples are illustrations of the design, not ready-made files.

## What it is for

The Sentinel agent sees only inside the machine it runs on. Alert sees who knocks on your public services. Neither of them sees **what devices inside the network say to each other** and where they send data.

| Question | Who answers it |
|---|---|
| Is a server's disk full, is a service crashing? | Sentinel agent |
| Who is attacking my services from outside? | Sentinel Alert |
| Is a camera sending data to a suspicious server? | **Aegis** |
| Is someone on the LAN scanning other devices' ports? | **Aegis** |
| Is some device bypassing the local DNS server? | **Aegis** |

| Goal | How the design meets it |
|---|---|
| **Invisibility** | the probe behaves like a cable: an L2 bridge with no IP address on the ports traffic flows through |
| **No network slowdown** | packets are only copied for inspection; nothing waits for the inspection to finish |
| **Deep inspection** | port scans, connections to known botnet command servers, suspicious DNS queries, malware signatures, anomalies on the LAN |
| **Understandable context** | every finding names the device (from DHCP), not just an IP address |
| **Active defence** | the **router** blocks (an address list with a timeout) — the probe itself never stands in the packets' path |

## How it works

```mermaid
flowchart LR
    I["Internet"] --- R["Router<br/>DHCP, firewall"]
    R --- PA["port A"]
    subgraph AE["Sentinel Aegis"]
        PA === BR["bridge br0<br/>no IP"] === PB["port B"]
        BR -.->|packet copies| SU["Suricata IDS"]
        SU -->|eve.json| AG["Aegis agent"]
        MG["port C<br/>management only"]
    end
    PB --- SW["Switch"]
    SW --- D["servers, NAS,<br/>IoT, computers"]
    AG -->|findings| AL["Sentinel Alert"]
    AG -->|findings| S["Sentinel"]
    AG -.->|block address| R
```

1. **Traffic flows through the bridge.** The router and the switch are connected through two ports of the probe. The Linux kernel forwards the packets; the probe has no IP address on these ports.
2. **Suricata gets a copy.** Inspection runs alongside, not in the path — slow inspection does not slow the network and a Suricata crash does not cut it.
3. **Suricata writes events** (alerts, DNS, TLS, HTTP, SSH, flows) to the `eve.json` file.
4. The **Aegis agent** reads the file, filters out noise, adds the device name to the IP address and sends the finding to Sentinel Alert and to Sentinel.
5. **On a serious finding** (or after a human confirms it) the agent asks the router through its API to block the address for a while. The router drops it, not the probe.

### From packet to block

```mermaid
sequenceDiagram
    participant Z as Device on the LAN
    participant SU as Suricata
    participant AG as Aegis agent
    participant R as Router
    participant S as Sentinel / Alert
    Z->>SU: connection to a known command server (copy)
    SU->>AG: alert in eve.json
    AG->>R: who is 192.0.2.45? (DHCP)
    R-->>AG: camera-entrance
    AG->>S: finding: camera-entrance talks to a command server
    alt critical score or confirmation
        AG->>R: add address to the block list, 24 h
        R-->>AG: done
    end
```

### Why a bridge and not a router

1. **Addresses stay as they are.** The router still sees every device and hands out addresses via DHCP. Nothing is renumbered.
2. **Easy bypass.** For maintenance or on failure, connect the router to the switch directly with a cable — the network keeps working with no configuration change.
3. **Asymmetric defence.** The probe only reads packet copies. It asks the router to block, and the router does it in hardware.

## Components

### Bridge and network cards

`systemd-networkd` builds the `br0` bridge from the two ports traffic flows through; the bridge **has no IP address**. The network card's hardware "accelerators" (GRO, LRO, TSO, GSO, checksums) are switched off on these ports by a oneshot service that runs before Suricata. Otherwise the card would merge packets into bigger blocks and Suricata would not see them as they went over the wire.

```ini
# design example: /etc/systemd/network/10-br0.netdev
[NetDev]
Name=br0
Kind=bridge
```

### Suricata IDS

Suricata listens passively on `br0` (`af-packet` mode, `tpacket-v3`, flow-based load splitting) and writes to `eve.json`. Rule sets:

| Set | What it looks for |
|---|---|
| **ET Open** | known threats, trojans, exploit kits, scans |
| **abuse.ch** (SSLBL, Feodo Tracker) | known command servers and botnets |
| **local rules** | DNS queries bypassing the local resolver, IoT devices on unusual ports or in unusual countries, password guessing against local services |

### Aegis agent

A Python service that turns `eve.json` into findings for Sentinel:

| Module | Task |
|---|---|
| **Reader and parser** | follows `eve.json` (survives log rotation), drops noise and known false positives |
| **Context enrichment** | IP → device name from the router's DHCP; checks external addresses against a local cache or a reputation service |
| **AI triage** (optional) | sends an unclear anomaly (odd user agent, strange DNS query) as a summary to the local language model Sentinel uses; it rates severity and suggests an action — fewer pointless notifications |
| **Sending** | structured findings to Sentinel Alert (globe) and to Sentinel |
| **Blocking** | at a critical score or after confirmation in the app, adds the address to a router list with a timeout (e.g. 24 h) |

!!! info "How findings would reach Alert"
    Sentinel Alert can already accept an external event through its inbound webhook (`POST /api/webhook/<api_token>` with a `msg` field and optionally `ip`, `port`, `protocol`). An event with a public IP is drawn on the globe. The webhook never triggers automatic blocking, though — that would be the router's job, on the agent's decision. See [Sentinel Alert](alert.md).

## Deployment options

| Option | For whom | What to watch out for |
|---|---|---|
| **Dedicated hardware** (recommended) | permanent deployment | the probe sits in the path of the whole network — put it on a UPS |
| **Virtual machine** (Proxmox VE, VMware ESXi) | those who already have a server with two free network cards | a hypervisor restart cuts the network; switch accelerators off on the host and in the VM |

### Hardware

1 Gb/s with deep inspection needs real network cards (Intel preferred) and a CPU with AES-NI and vector instructions. **USB network adapters are not usable** — latency and packet loss.

| | Mini PC (recommended) | Small desktop PC | ARM board |
|---|---|---|---|
| CPU | Intel N100 / N150 class, 4 cores | desktop Core i3/i5 | 8-core ARM (RK3588 class) |
| Network cards | 3–4 × Intel 2.5 GbE | onboard + PCIe Intel dual/quad port | 2 × 2.5 GbE + 1 GbE |
| RAM | 8–16 GB | 8–16 GB | 8 GB |
| Power | passive, ~10 W | active, ~20–25 W | passive, ~5–7 W |

An ARM board has no hardware bypass: if it freezes or loses power, the network is cut. The design relies on a hardware watchdog, a UPS and a good power supply.

### Virtual machine

- The host needs **two separate physical network cards** (one to the router, one to the switch) and a third interface for management.
- **Proxmox VE:** two separate bridges with no IP address on the host, or passing the whole network card to the VM (PCIe passthrough) — zero overhead, but the VM can no longer be moved to another node.
- **VMware ESXi:** two vSwitches; on both port groups allow *Promiscuous Mode*, *MAC Address Changes* and *Forged Transmits*; VMXNET3 adapters in the VM.
- Without a router API, the device name comes from local DNS (PTR), from passively observed DHCP / mDNS and from the ARP cache.
- The recommended mode in a VM is **report only**, no blocking — the risk of cutting off the network by mistake is higher here.

!!! tip "Probe outage = network outage"
    Keep a short patch cable or coupler next to the probe and connect the router to the switch directly during maintenance. The alternative is a network card with a bypass relay that joins both ports when power is lost.

## Security of the probe

A device that sees all traffic must not be an easy target.

- **Separate management port.** The bridge ports have no IP; management goes only through the third port in a management VLAN.
- **Firewall on the probe.** Inbound SSH on the management port only from trusted addresses.
- **Secrets** (router API access, keys) in a `secrets.env` file with mode `600`.

## Verification after deployment

| Test | Expected result |
|---|---|
| Throughput (`iperf3` across the bridge) | ~940 Mb/s on 1 GbE, no loss |
| Latency (`ping` to the router through the bridge) | less than 0.2 ms more than a direct cable |
| Detection (`curl -A "BlackSun" http://testmynids.org/uid/index.html` from the LAN) | event in `eve.json` and a notification within seconds |
| Dropped packets (`ethtool -S`, Suricata `capture.kernel_drops`) | 0 |

## Plan

1. **Hardware and passive bridge** — install, `br0`, verify 1 Gb/s.
2. **Suricata and logs** — switch accelerators off, ET Open, a week of tuning false positives.
3. **Aegis agent and notifications** — reading `eve.json`, names from DHCP, connection to Sentinel Alert and Sentinel.
4. **AI triage and blocking** — rating by a local language model, automatic and one-click blocking on the router.

## Troubleshooting (expected)

Since the probe does not exist yet, these are problems the design anticipates.

| Symptom | Cause | What to do |
|---|---|---|
| Network down after connecting the probe | bridge not built or ports swapped | connect the router to the switch directly; check with `bridge link` that both ports are in `br0` |
| Suricata reports nothing | card accelerators on, or listening on the wrong interface | `ethtool -k <port>`, switch off GRO/LRO/TSO/GSO; interface `br0` in the configuration |
| Dropped packets (`kernel_drops` > 0) | weak CPU or small buffer | bigger `ring-size`, spread load over cores, stronger hardware |
| Slow network through the probe | USB adapter, or inspection in the path (IPS) | only PCIe / onboard cards; IDS mode, not IPS |
| No traffic in a VM | ESXi drops foreign MAC addresses | allow Promiscuous Mode, MAC Address Changes, Forged Transmits |
| Too many false positives | default rules without tuning | watch for a week, suppress known false signatures |
