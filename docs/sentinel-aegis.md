# Sentinel Aegis

**Type:** Passive network probe (IDS) — transparent Layer 2 bridge  
**Status:** design — not built yet; this page describes the intended architecture  
**Platform:** Debian minimal on dedicated hardware, native install (no containers)

Sentinel Aegis is a dedicated probe placed **between the router and the internal switch**. It inspects all traffic in real time at full line rate without changing IP addressing or routing, and feeds its findings into the Sentinel ecosystem with the context of the LAN device involved.

It answers a question the host agents cannot: **what is happening on the wire** — between devices that run no agent at all (IoT, cameras, phones, appliances).

---

## Goals

| Goal | How |
|---|---|
| **Transparency** | The probe behaves like a cable: a Layer 2 bridge with no IP address on the bridged ports |
| **No performance impact** | Packets are copied for inspection (`AF_PACKET`, IDS mode); nothing waits for the inspection to finish |
| **Deep inspection** | Port scans, traffic to known command-and-control servers, suspicious DNS queries, malware signatures, anomalies inside the LAN |
| **Context** | Every alert names the LAN device (DHCP lease name), not just an IP address |
| **Active defence** | Blocking is done by the **router** (address list with a timeout, dropped in the raw table) — the probe itself never sits in the forwarding path as an IPS |

---

## Topology

```text
[ Internet ]
     |
[ Router ]  (DHCP, firewall, VPN)
     |
     v
+----------------------------------------------+
|               SENTINEL AEGIS                 |
|  [ port A ] <== L2 bridge (br0) ==> [ port B ]|
|                   |                          |
|           (AF_PACKET copy)                   |
|                   v                          |
|        [ Suricata IDS + Aegis agent ]        |
+----------------------------------------------+
     |  (port C — management only)
     v
[ Switch ] ---> servers, NAS, IoT, workstations
```

### Why a bridge and not a router

1. **IP and MAC addresses stay as they are.** The router still sees every device and hands out DHCP leases; nothing in the network is renumbered.
2. **Trivial bypass.** For maintenance or on failure, connect the router to the switch directly — the network keeps working with no reconfiguration.
3. **Asymmetric defence.** The probe only reads copies of packets. It asks the router (over its API) to block an address; the router drops it in hardware.

---

## Components

### Bridge and NIC tuning

`systemd-networkd` builds `br0` from the two traffic ports; the bridge has **no IP address**. Hardware offloads (GRO, LRO, TSO, GSO, checksum offload) are switched off on the bridged ports by a oneshot unit that runs before Suricata — otherwise the card merges packets and the IDS no longer sees them as they were on the wire.

### Suricata IDS

Suricata listens passively on `br0` (`af-packet`, `tpacket-v3`, flow clustering) and writes events to `eve.json` (alerts, DNS, TLS, HTTP, SSH, flows). Rule sets:

1. **ET Open** — known threats, trojans, exploit kits, scans.
2. **abuse.ch** (SSLBL, Feodo Tracker) — known command-and-control servers and botnets.
3. **Local rules** — DNS queries bypassing the local resolver, IoT devices talking to unusual ports or countries, brute force against local services.

### Aegis agent

A Python daemon that turns `eve.json` into Sentinel findings:

| Module | Role |
|---|---|
| **Tailer & parser** | Follows `eve.json` (survives log rotation), drops low-priority noise and known false positives |
| **Context enricher** | Maps IP → device name from the router's DHCP leases; checks external addresses against a local cache / reputation service |
| **AI triage** (optional) | Sends unclear anomalies (odd user agent, strange DNS query) as a JSON summary to the local LLM used by Sentinel, which rates severity and suggests an action — fewer pointless notifications |
| **Notifier** | Posts structured alerts to `sentinel-alert` (threat map) and to Sentinel |
| **Active blocker** | At a critical score, or after confirmation in the app, adds the address to a router address list with a timeout (e.g. 24 h) |

---

## Hardware

1 Gbps with deep inspection needs real network cards (Intel preferred) and a CPU with AES-NI and vector instructions. **USB Ethernet adapters are not usable** — latency and packet loss.

| | Mini PC (recommended) | Small form factor PC | ARM board |
|---|---|---|---|
| CPU | Intel N100 / N150 class, 4 cores | desktop Core i3/i5 | 8-core ARM (RK3588 class) |
| NICs | 3–4 × Intel 2.5 GbE | onboard + PCIe Intel dual/quad port | 2 × 2.5 GbE + 1 GbE |
| RAM | 8–16 GB | 8–16 GB | 8 GB |
| Power | passive, ~10 W | active, ~20–25 W | passive, ~5–7 W |

Put the probe on a UPS: it sits in the path of the whole network.

---

## Security of the probe itself

A device that sees all traffic must not be an easy target.

- **Separate management port.** The bridged ports have no IP; management goes only through the third port in a management VLAN.
- **Firewall on the probe.** Inbound SSH on the management port only from trusted addresses.
- **Secrets** (router API credentials, API keys) in a `secrets.env` file with mode `600`.

---

## Validation

| Test | Expected result |
|---|---|
| Throughput (`iperf3` across the bridge) | ~940 Mbps on 1 GbE, no loss |
| Latency (`ping` to the router through the bridge) | < 0.2 ms more than a direct cable |
| Detection (`curl -A "BlackSun" http://testmynids.org/uid/index.html` from the LAN) | event in `eve.json` and a notification within seconds |
| Drops (`ethtool -S`, Suricata `capture.kernel_drops`) | 0 |

---

## Roadmap

1. **Hardware and passive bridge** — install, `br0`, verify 1 Gbps.
2. **Suricata and logging** — offloads off, ET Open, one week of tuning false positives.
3. **Aegis agent and notifications** — `eve.json` reader, DHCP names, connection to `sentinel-alert` and Sentinel.
4. **AI triage and active blocking** — local LLM rating, automatic and one-click blocking on the router.
