# Sentinel Aegis

![aegis](../assets/visuals/aegis.png)

Sentinel Aegis is a **network sensor**: a small computer placed between the router and the switch that inspects all traffic on the network and reports what it sees to Sentinel. It also covers devices you cannot install an agent on — cameras, smart plugs, phones, TVs.

!!! info "Aegis is optional"
    Sentinel works without it. The Aegis icon, window and findings appear only after a sensor has reported to Sentinel; in Sentinel Alert, Aegis markings appear only when the router integration and its service token are configured.

## What it is for

The Sentinel agent sees only inside the machine it runs on. Alert sees who knocks on your public services. Neither of them sees **what devices inside the network say to each other** and where they send data.

| Question | Who answers it |
|---|---|
| Is a server's disk full, is a service crashing? | Sentinel agent |
| Who is attacking my services from outside? | Sentinel Alert |
| Is a camera sending data to a suspicious server? | **Aegis** |
| Is someone on the LAN scanning other devices' ports? | **Aegis** |
| Which devices talk to the internet, how much, and to which domains? | **Aegis** |

## How it works

```mermaid
flowchart LR
    I["Internet"] --- R["Router<br/>DHCP, firewall"]
    R --- PA["traffic port 1"]
    subgraph AE["Aegis sensor"]
        PA === BR["bridge br0<br/>no IP address"] === PB["traffic port 2"]
        BR -.->|packet copies| SU["Suricata IDS"]
        SU -->|eve.json| AG["sentinel-aegis daemon"]
        MG["management port"]
    end
    PB --- SW["Switch"]
    SW --- D["servers, NAS,<br/>IoT, computers"]
    AG -->|"HTTPS, outbound only"| S["Sentinel"]
    S -->|"block (service token)"| AL["Sentinel Alert"]
    AL -->|address list| R
```

1. **Traffic flows through the bridge.** The router and the switch are connected through two ports of the sensor. The Linux kernel forwards the packets; the bridge has no IP address, so nothing on the inspected network can reach the sensor.
2. **Suricata reads a copy.** Inspection runs alongside, not in the path: slow inspection does not slow the network and a Suricata crash does not cut it.
3. **Suricata writes events** (alerts, flows, DNS, TLS, HTTP, SSH, statistics) to `eve.json`.
4. **The `sentinel-aegis` daemon** reads new events every 60 seconds, aggregates them (traffic per device, DNS and TLS names, IDS alerts) and adds the sensor's health (Suricata state, dropped packets, temperatures, memory). It sends everything to Sentinel over HTTPS with the token of the `sentinel-agent` on the same machine. The sensor never accepts incoming connections.
5. **Sentinel** shows the data in the Aegis window, creates findings for severe alerts and decides about blocking.

## In Sentinel

The shield icon in the top bar opens the **Aegis window**:

| Tab | What it shows |
|---|---|
| **Overview & traffic** | sensor state, traffic over time, top talkers, noteworthy events |
| **IDS alerts** | Suricata alerts in plain language, filter by severity and device, mute a signature |
| **Network devices** | devices seen on the network (address, MAC, traffic, DNS names) |
| **HW & NPU** | sensor health: temperatures, CPU, memory, dropped packets, Suricata rules |
| **Tools** | look up an IP address or domain, update rules on the sensor, AI explanation of an alert |
| **Blocks** | where and what is blocked, switches for automatic blocking |

**Findings.** Only severity 1 alerts become findings (key `AEGIS|<sensor>|sid:<signature>`); the rest stays in the Aegis window. A muted signature creates no finding and is left out of the counts.

## Blocking

The sensor itself does not need to block. Sentinel decides, and the block happens where you choose in the **Blocks** tab:

| Where to block | How | When to use it |
|---|---|---|
| **Router** (default) | Sentinel asks Sentinel Alert, which adds the address to the `blocked_ips` list on the MikroTik router with a timeout | a router with an API is available |
| **Sensor bridge** | the sensor drops the traffic itself with one nftables table on the bridge | no router that can block, or as a second layer |
| **Both** | both of the above | maximum coverage |

What gets blocked:

- **Automatically:** inbound traffic from addresses on public reputation lists (Spamhaus DROP, DShield, CINS, …) and the outside address of a severe (severity 1) alert. Both can be switched off in the Blocks tab.
- **From Home Assistant:** a severe alert arrives as a notification with the actions *Block* / *Unblock* and *Analyze*.
- **By hand** from the Aegis window.

Only public addresses are blocked, never your own network. `aegis_blocking.never_block` in Sentinel's configuration adds networks that must never be blocked. Blocks expire after 30 days by default.

!!! tip "Blocking on the bridge protects only what is behind the sensor"
    The bridge can drop only traffic that passes through it. A device connected on the router side of the sensor is not protected by it.

### Configuration for router blocking

In Sentinel (`/etc/sentinel/config.yaml`):

```yaml
aegis_blocking:
  alert_url: "http://127.0.0.1:5056"
  service_token: "<long random string>"   # same value as in sentinel-alert
  never_block: []                          # CIDR networks never to block
  ha_key: "<long random string>"          # only for Home Assistant actions
```

When Alert serves HTTPS (`sentinel-alert-tls --dir /etc/sentinel-alert/tls --owner sentinel-alert`), use `alert_url: "https://127.0.0.1:5056"` and `verify_tls: /path/to/alert.crt` — a copy of its certificate that the user `sentinel` can read. A reverse proxy in front of Alert must be switched to HTTPS at the same time.

In Sentinel Alert (`/etc/sentinel/sentinel-alert.conf`), section `[mikrotik]`: `host`, SSH access to the router and the same `service_token`. The token allows only block, unblock and listing blocked addresses — nothing else on Alert or the router. In Alert, blocks made for Aegis are marked blue with the label AEGIS.

## Hardware

1 Gb/s with deep inspection needs real network cards and enough memory: Suricata with the full ET Open ruleset (about 60 000 rules) takes 2.5–2.8 GB of RAM. **USB network adapters are not suitable** — latency and packet loss.

| | NanoPi R5S (reference) | ARM board with 8 GB | Mini PC (recommended above 1 Gb/s) |
|---|---|---|---|
| CPU | RK3568, 4 × A55 | RK3588(S) class, 8 cores | Intel N100 / N150, 4 cores |
| Network ports | 2 × 2.5 GbE + 1 × 1 GbE | 2 × 2.5 GbE (+1 GbE) | 3–4 × Intel 2.5 GbE |
| RAM | 4 GB — enough with a trimmed ruleset | 8 GB | 8–16 GB |
| Power | passive, ~5 W | passive, ~7 W | passive, ~10 W |

A virtual machine on Proxmox VE or VMware ESXi works too, if the host has two free physical network cards. Step-by-step instructions for all variants are in [Deploying Aegis](aegis-deploy.md).

## Security of the sensor

A device that sees all traffic must not be an easy target.

- **The bridge has no IP address.** Management goes only through the third port, ideally in a management network.
- **Outbound only.** The daemon only sends to Sentinel; it opens no listening port. From Sentinel's reply it accepts two requests only — update the rules and the list of addresses to block on the bridge; anything else is refused.
- **Locked-down service.** The daemon runs as the user `sentinel-aegis` in a `Type=notify` unit with a watchdog (a hung daemon is restarted; blocking rules stay in nftables), with one capability (`CAP_NET_ADMIN` for nft), read access by ACL to exactly the files it needs, a read-only system and a 300 MB memory cap.
- **A new sensor must be confirmed.** Its host has to be an approved agent, otherwise the report is refused. Until a superadmin presses **Confirm** in the Aegis window, its findings are stored but it cannot cause blocking, offer blocks or receive the block list and commands. Sensors known before the upgrade stay confirmed.
- **Never cuts the network off.** Whatever list Sentinel sends, the daemon never drops the default gateways, the name servers, its own addresses, the Sentinel server or networks named in `never_block` in the sensor's config. Addresses left out are shown in the **Blocks** tab with the reason.

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| Network down after connecting the sensor | bridge not built or ports swapped | connect the router to the switch directly with a cable; check with `bridge link` that both ports are in `br0` |
| No Aegis icon in Sentinel | the daemon is not reporting | `systemctl status sentinel-aegis`, `journalctl -u sentinel-aegis`; the `sentinel-agent` on the sensor must be registered (the daemon uses its token) |
| Suricata reports nothing | card offloads on, or listening on the wrong interface | `ethtool -k <port>`: GRO/LRO/TSO/GSO off; `interface: br0` in the Suricata configuration |
| Dropped packets (`kernel_drops` > 0) | weak CPU or small buffer | bigger `ring-size`, workers on separate cores, stronger hardware |
| Sensor reboots by itself during a rules update | not enough memory for two rule sets | update the rules with Suricata stopped (see [Deploying Aegis](aegis-deploy.md#rules-and-memory)) |
| No traffic in a VM | the hypervisor drops foreign MAC addresses | ESXi: allow Promiscuous mode, MAC address changes, Forged transmits; Proxmox: VM firewall off on those interfaces |
| Too many alerts | default rules without tuning | mute known harmless signatures in the IDS alerts tab; disable unneeded rule groups |
| Agent on the sensor reports a promiscuous interface | the bridge listens to all traffic on purpose | `checks.security.promisc_allowed: [br0]` in the agent configuration |
