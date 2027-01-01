# Sentinel Aegis

![aegis](../assets/visuals/aegis.webp)

Sentinel Aegis is a **network sensor**: a small computer placed between the router and the switch that inspects all traffic on the network and reports what it sees to Sentinel. It also covers devices you cannot install an agent on — cameras, smart plugs, phones, TVs.

!!! info "Aegis is optional"
    Sentinel works without it. The Aegis menu item, window and findings appear only after a sensor has reported to Sentinel; in Sentinel Alert, Aegis markings appear only when the router integration and its service token are configured.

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

**Security → Aegis — network sensor** in the menu, or **Status → Network sensor** in the header, opens the **Aegis window**:

| Tab | What it shows |
|---|---|
| **Overview & traffic** | sensor state, traffic over time, top talkers, noteworthy events |
| **IDS alerts** | Suricata alerts in plain language, filter by severity and device, mute a signature |
| **Network devices** | devices seen on the network (address, MAC, traffic, DNS names) |
| **HW & NPU** | sensor health: temperatures, CPU, memory, dropped packets, Suricata rules |
| **Tools** | look up an IP address or domain, update rules on the sensor, AI explanation of an alert |
| **Blocks** | where and what is blocked, switches for automatic blocking |
| **Sensor settings** | superadmin: [home networks, exceptions and report interval](#settings-of-a-sensor-from-sentinel) |

**Findings.** Only severity 1 alerts become findings (key `AEGIS|<sensor>|sid:<signature>`); the rest stays in the Aegis window. A muted signature creates no finding and is left out of the counts.

**Findings about the sensor itself** (Sentinel 2026.12.189). A dead sensor would look like a quiet network, so its silence is a finding of its own, severity *high* and [announced as critical](../user/notifications.md#failures-announced-as-critical):

| Key ends with | When | What to check |
|---|---|---|
| `sensor:silent` | no report for more than 15 minutes | power and network of the sensor, `systemctl status sentinel-aegis` |
| `sensor:suricata` | Suricata has not been running for 5 minutes | `systemctl status suricata`, memory, the log of Suricata |
| `sensor:blind` | the event log is missing or cannot be read, or Suricata has written no event for more than 30 minutes; it must last 5 minutes | the bridge and cables, free space where the logs are, the rights of the user `sentinel-aegis` to the log |

- A running rules update raises none of the last two. *Blind* needs sentinel-aegis 2026.12.017; an older sensor does not send the age of the last event.
- Each closes by itself when the sensor works again. Until then its IDS findings stay open: normally a finding closes when its signature is quiet for 6 hours, but silence means nothing from a sensor that sees nothing.

**Checking the sensor** (2026.12.019). `python3 -m sentinel_aegis --check`, run from `/opt/sentinel-aegis` with the rights of the service, says `OK` or `FAIL` line by line for configuration, rights and connection and stores nothing; `--version` prints the version. When none of the configured `ports` is in a bridge, the network cards of the bridges are reported too. Device names need `dhcp: {extended: yes}` in the EVE output of Suricata.

## Settings of a sensor from Sentinel

From Sentinel 2027.01.001 with sentinel-aegis 2027.01.001 a superadmin can change three settings of a confirmed sensor in the Aegis window, tab **Sensor settings**. The sensor gets them in the reply to its report, so no new connection is needed.

| Setting | Effect |
|---|---|
| **Home networks** | replaces the list of the sensor's file for counting devices; the networks of the file stay protected from blocking |
| **Never blocked** | added to `never_block` of the file, never replaces it |
| **Report interval** | replaces the value of the file, 10 to 150 seconds |

An empty field means the local file applies; **Back to local settings** empties all three. Ports, interfaces, paths, the connection and the switch of blocking can only be set in the file on the sensor.

The sensor checks everything again, whatever the server says:

- one wrong entry refuses the whole change, and the window shows the reason;
- a private network may be as wide as its range, a public one at most /16 (IPv4) or /32 (IPv6); at most 32 home networks and 100 exceptions;
- nothing is taken over a connection that does not check the certificate (`verify_tls: false`, or plain `http` to another machine);
- `remote_settings: false` in the sensor's file refuses all of it.

The sensor keeps the last accepted values in `/var/lib/sentinel-aegis/remote_settings.json` and uses them after a restart, also while Sentinel is unreachable or after Sentinel went back to an older version. To get rid of them without Sentinel set `remote_settings: false` and reload the service.

Changes are written to the audit log. **Remove sensor** next to the name of a retired sensor (superadmin) removes it and closes its findings; if it reports again, it waits for confirmation.

## Blocking

The sensor itself does not need to block. Sentinel decides, and the block happens where you choose in the **Blocks** tab:

| Where to block | How | When to use it |
|---|---|---|
| **Router** (default) | Sentinel asks Sentinel Alert, which adds the address to the `blocked_ips` list on the MikroTik router with a timeout | a router with an API is available |
| **Sensor bridge** | the sensor drops the traffic itself with one nftables table on the bridge | no router that can block, or as a second layer |
| **Both** | both of the above | maximum coverage |

What gets blocked:

- **Automatically:** an address from outside on public reputation lists (Spamhaus DROP, DShield, CINS, …), already on its first packet, and the source of a severe (severity 1) alert that attacks over an established connection. Both can be switched off in the Blocks tab.
- **From Home Assistant:** a severe alert arrives as a notification with the actions *Block* / *Unblock* and *Analyze*.
- **By hand** from the Aegis window.

Everything that is blocked, with the reason and the end, is in the [Blacklist window](alert-router.md#the-blacklist-window-in-sentinel).

Blocks expire after 30 days by default.

!!! tip "Blocking on the bridge protects only what is behind the sensor"
    The bridge can drop only traffic that passes through it. A device connected on the router side of the sensor is not protected by it.

### What is never blocked automatically

| Never blocked from Sentinel, not even by hand | Why |
|---|---|
| private and other non-public addresses | the block would hit your own network |
| the server's own public addresses, its default gateway and the IPv6 networks it is in (a whole /56) | Sentinel finds them itself |
| the public addresses of your own services: the names in `notify_internal_hosts`, `notify_ha_hosts` and in the configured addresses of Alert, the documentation, Home Assistant, Gitea and the AI gateway | behind address translation the server does not carry your public address itself; it looks these names up in its DNS, at most once an hour |
| public DNS resolvers it knows and the name servers the server itself uses | without DNS everything stops |
| `trusted_proxies` | your reverse proxies |
| `aegis_blocking.home_networks` | your other public networks; list them here (CIDR). **Write your public address here when none of the names above has it** |
| `aegis_blocking.never_block` | anything else you must not lose, such as a partner or a provider |

Without a person, Sentinel also never blocks:

- **a place your device connects to**, not even for malware and command and control: a web page can make a browser ask a shared address that other sites use too. Look at the device first of all;
- **the source of a severe alert that did not really establish the connection**: the address on a single packet can be forged. Addresses on the reputation lists are the exception, their rules match the first packet; the list of protected addresses above holds for them too;
- a severe attack for which the sensor did not send the direction and the packet counts of the connection (the fields `direction` and `flow`; an older sensor or Suricata 6);
- **an address a person unblocked**, until somebody blocks it by hand again;
- for a severe alert: DNS traffic and a signature its author does not rate major or critical.

A severe alert left out this way is **offered** in Home Assistant when offers are on, and a person decides. So is an address on a reputation list that your device talks to. At most 10 offers an hour are sent; further alerts come as a message without buttons. An address blocked by the lists sends no message, it is in the Aegis window. At most 120 addresses an hour are blocked automatically.

### Configuration for router blocking

In Sentinel (`/etc/sentinel/config.yaml`):

```yaml
aegis_blocking:
  alert_url: "http://127.0.0.1:5056"
  service_token: "<long random string>"   # same value as in sentinel-alert
  never_block: []                          # CIDR networks never to block
  home_networks: []                        # your own public networks (CIDR)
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
- **Outbound only.** The daemon only sends to Sentinel; it opens no listening port. From Sentinel's reply it accepts only a request to update the rules, the list of addresses to block on the bridge and [three settings](#settings-of-a-sensor-from-sentinel), each checked by the sensor; anything else is refused.
- **Locked-down service.** The daemon runs as the user `sentinel-aegis` in a `Type=notify` unit with a watchdog (a hung daemon is restarted; blocking rules stay in nftables), with one capability (`CAP_NET_ADMIN` for nft), read access by ACL to exactly the files it needs, a read-only system and a 300 MB memory cap.
- **A new sensor must be confirmed.** Its host has to be an approved agent, otherwise the report is refused. Until a superadmin presses **Confirm** next to the sensor's name in the Aegis window, Sentinel keeps only its name and version: its data and alerts are thrown away, not stored for later (since Sentinel 2026.12.189). Nothing else announces a waiting sensor, so open the window after you connect one. Sensors already in use before the upgrade go on; one that was not confirmed still has its data stored, but it cannot cause or offer blocks and gets no block list.
- **Never cuts the network off.** Whatever list Sentinel sends, the daemon never drops the default gateways, the name servers, its own addresses, the Sentinel server or networks named in `never_block` in the sensor's config. Addresses left out are shown in the **Blocks** tab with the reason.

After a change of the configuration `sudo systemctl reload sentinel-aegis` reads it again (2026.12.020); a file that cannot be used leaves the previous settings. The settings in effect are written to the log at the start.

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| Network down after connecting the sensor | bridge not built or ports swapped | connect the router to the switch directly with a cable; check with `bridge link` that both ports are in `br0` |
| No Aegis item in Sentinel's menu | the daemon is not reporting | `systemctl status sentinel-aegis`, `journalctl -u sentinel-aegis`; the `sentinel-agent` on the sensor must be registered (the daemon uses its token) |
| Suricata reports nothing | card offloads on, or listening on the wrong interface | `ethtool -k <port>`: GRO/LRO/TSO/GSO off; `interface: br0` in the Suricata configuration |
| Dropped packets (`kernel_drops` > 0) | weak CPU or small buffer | bigger `ring-size`, workers on separate cores, stronger hardware |
| Sensor reboots by itself during a rules update | not enough memory for two rule sets | update the rules with Suricata stopped (see [Deploying Aegis](aegis-deploy.md#rules-and-memory)) |
| No traffic in a VM | the hypervisor drops foreign MAC addresses | ESXi: allow Promiscuous mode, MAC address changes, Forged transmits; Proxmox: VM firewall off on those interfaces |
| Sensor connected, but no data in the window | the sensor is not confirmed | a superadmin presses **Confirm** in the Aegis window |
| Too many alerts | default rules without tuning | mute known harmless signatures in the IDS alerts tab; disable unneeded rule groups |
| Agent on the sensor reports a promiscuous interface | the bridge listens to all traffic on purpose | `checks.security.promisc_allowed: [br0]` in the agent configuration |
