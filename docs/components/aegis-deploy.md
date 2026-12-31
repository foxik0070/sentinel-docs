# Deploying Aegis

This page shows how to build an Aegis sensor step by step: on a NanoPi R5S or a similar board, on a mini PC, or as a virtual machine on Proxmox VE or VMware ESXi. What Aegis does and how it fits into Sentinel is in [Sentinel Aegis](aegis.md).

!!! warning "The sensor sits in the path of the whole network"
    While the bridge is being set up, the network behind it is down. Prepare everything with the sensor connected only through its management port, and put the sensor between the router and the switch at the very end. Keep a short patch cable at hand: connecting the router to the switch directly restores the network at any time.

## Overview

| Step | What you do | Same on every platform? |
|---|---|---|
| 1 | Prepare the machine (Debian 12/13 or Ubuntu 24.04, three network ports) | platform specific — see [Platforms](#platforms) |
| 2 | Name the ports, switch off offloads, build the bridge `br0` | yes |
| 3 | Install and configure Suricata | yes, memory settings depend on RAM |
| 4 | Install `sentinel-agent` and register it with Sentinel | yes |
| 5 | Install `sentinel-aegis` | yes |
| 6 | Put the sensor in line and verify | yes |

The three ports:

| Name used on this page | Connects to | IP address |
|---|---|---|
| `aeg-mt` | the router | none (bridge port) |
| `aeg-sw` | the switch | none (bridge port) |
| management port (e.g. `eth0`) | management network or any LAN port | yes — SSH and the outbound connection to Sentinel |

The names `aeg-mt` and `aeg-sw` are the defaults of the `sentinel-aegis` configuration (`uplink_port: aeg-mt`). Other names work too; then set `ports` and `uplink_port` in `/etc/sentinel-aegis/config.yaml`.

## Platforms

### NanoPi R5S (reference)

| | |
|---|---|
| CPU / RAM | RK3568, 4 × Cortex-A55, 4 GB |
| Ports | 2 × 2.5 GbE (PCIe) for the bridge, 1 × 1 GbE (SoC) for management |
| System | Debian 12/13 image from the board vendor, or Armbian; on eMMC |
| Throughput | 1 Gb/s with IDS on three cores |

1. Flash the system image to eMMC (vendor tool or `dd` from an SD card), boot and update: `apt update && apt full-upgrade`.
2. The two 2.5 GbE ports are on PCIe — use them for the bridge. The 1 GbE port is the management port.
3. **Hardware watchdog** — if the board freezes, it reboots instead of cutting the network for good:

```ini
# /etc/systemd/system.conf.d/watchdog.conf
[Manager]
RuntimeWatchdogSec=30s
RebootWatchdogSec=2min
```

4. **Compressed swap in RAM** (`apt install systemd-zram-generator`) — gives Suricata headroom during rule loading:

```ini
# /etc/systemd/zram-generator.conf
[zram0]
zram-size = 2048
compression-algorithm = zstd
swap-priority = 100
```

5. With 4 GB of RAM, trim the rule set (see [Rules and memory](#rules-and-memory)).

!!! note "Read-only root on vendor images"
    Some vendor images use an overlay root (read-only system partition plus a writable data partition). Do not merge or resize these partitions — the board may stop booting. Install packages normally; they land in the writable layer.

### Alternative boards

Any board works if it has **two PCIe (not USB) Ethernet ports** for the bridge, a third port for management, and enough memory.

| Board | Ports | RAM | Notes |
|---|---|---|---|
| NanoPi R6S / R6C | 2 × 2.5 GbE + 1 GbE | 8 GB | RK3588S, full ET Open fits; more headroom than R5S |
| NanoPi R4S | 2 × 1 GbE | 4 GB | no third port — management over a VLAN on the bridge or a USB adapter **only for management** |
| Radxa E52C / similar RK3582/RK3588 routers | 2 × 2.5 GbE | 4–8 GB | as R6S; check that both ports are PCIe |
| Raspberry Pi 5 + PCIe dual-port card | 2 × 1/2.5 GbE (card) + onboard | 8 GB | card on the PCIe HAT; onboard port for management |
| Mini PC (Intel N100/N150) | 3–4 × Intel i226 2.5 GbE | 8–16 GB | recommended above 1 Gb/s; x86 packages, no ARM specifics |

On a mini PC the steps are the same as on the board; skip the watchdog section if the BIOS does not expose one (`ls /dev/watchdog*`).

### Proxmox VE

The host needs **two free physical ports** for the bridge, in addition to its own management port. Two ways:

#### Host bridges (simpler)

On the host, create two Linux bridges without an IP address, each with one physical port:

```text
# /etc/network/interfaces on the Proxmox host
auto vmbr10
iface vmbr10 inet manual
    bridge-ports enp2s0      # cable to the router
    bridge-stp off
    bridge-fd 0
    bridge-ageing 0          # behave like a hub: forward everything to the VM

auto vmbr11
iface vmbr11 inet manual
    bridge-ports enp3s0      # cable to the switch
    bridge-stp off
    bridge-fd 0
    bridge-ageing 0
```

Apply with `ifreload -a`. Switch off offloads on the host ports so the VM sees packets as they went over the wire:

```bash
ethtool -K enp2s0 gro off lro off tso off gso off
ethtool -K enp3s0 gro off lro off tso off gso off
```

(Add the same lines as `post-up` in `/etc/network/interfaces` to keep them after a reboot.)

Create the VM (Debian 12/13, 2–4 vCPU, 4–8 GB RAM, 16 GB disk) with three network devices:

| VM device | Host bridge | Model | Firewall |
|---|---|---|---|
| net0 | `vmbr0` (management) | VirtIO | as you like |
| net1 | `vmbr10` (router) | VirtIO, multiqueue = vCPU count | **off** |
| net2 | `vmbr11` (switch) | VirtIO, multiqueue = vCPU count | **off** |

The Proxmox firewall must be off on net1 and net2 — it would filter the forwarded traffic.

#### PCIe passthrough (no overhead)

Pass the whole network card (or both ports of a dual-port card) to the VM: *Hardware → Add → PCI Device*, IOMMU enabled in BIOS and on the kernel command line (`intel_iommu=on` / `amd_iommu=on`). The VM then sees real ports and the steps are the same as on a mini PC.

The VM can no longer migrate to another node, and the card is unavailable to the host.

Inside the VM, name the ports by MAC address (step 2 below) and continue normally.

!!! warning "A host restart cuts the network"
    With the sensor in a VM, updating or restarting the Proxmox host means a network outage behind the sensor. Set the VM to start on boot (*Options → Start at boot*) with order 1.

### VMware ESXi

1. **Two standard vSwitches**, each with one physical uplink and no VMkernel port:
- `vSwitch-aegis-mt` — uplink `vmnicX`, cable to the router
- `vSwitch-aegis-sw` — uplink `vmnicY`, cable to the switch
2. On each vSwitch a **port group** (VLAN ID `0`, or `4095` if the cable carries VLAN tags you want to see).
3. **Security** on both port groups (or vSwitches) — all three to **Accept**:

| Setting | Why |
|---|---|
| Promiscuous mode | the VM must receive frames for other MAC addresses |
| MAC address changes | the VM bridge uses its own MAC |
| Forged transmits | the VM forwards frames with other devices' source MAC |

On a distributed switch (vDS 6.7+) you can use **MAC learning** instead of promiscuous mode — less load on the host.
4. Create the VM (Debian 12/13, 2–4 vCPU, 4–8 GB RAM) with three **VMXNET3** adapters: management network, `vSwitch-aegis-mt`, `vSwitch-aegis-sw`.
5. Inside the VM, name the ports by MAC address (step 2) and continue normally.

Alternatively, pass the network card to the VM with *DirectPath I/O*; the VM then cannot use vMotion or snapshots with memory.

!!! tip "Report only in a VM"
    In a VM, consider blocking on the router (Sentinel → Aegis → Blocks → *Router*) rather than on the sensor bridge. If the VM stops, nothing stays blocked on the path.

## Step 2 — Bridge and offloads

The sensor uses `systemd-networkd`. On Debian, switch the bridge ports away from `ifupdown`/NetworkManager (leave the management port where it is) and enable networkd: `systemctl enable --now systemd-networkd`.

**Name the ports** by their hardware path (boards) or MAC address (VMs, mini PCs) and switch off offloads in the same file. Find the path with `udevadm info /sys/class/net/<port> | grep ID_PATH=`.

```ini
# /etc/systemd/network/05-aeg-mt.link
[Match]
# VM or mini PC: MACAddress=aa:bb:cc:dd:ee:01 instead of Path=
Path=platform-3c0000000.pcie-pci-0000:01:00.0
[Link]
Name=aeg-mt
GenericReceiveOffload=false
LargeReceiveOffload=false
TCPSegmentationOffload=false
GenericSegmentationOffload=false
ReceiveChecksumOffload=false
TransmitChecksumOffload=false
```

Create `06-aeg-sw.link` the same way for the switch port. Then the bridge and its ports — no addresses anywhere:

```ini
# /etc/systemd/network/10-br0.netdev
[NetDev]
Name=br0
Kind=bridge
[Bridge]
STP=no
ForwardDelaySec=0
```

```ini
# /etc/systemd/network/20-aeg-mt.network   (and 21-aeg-sw.network with Name=aeg-sw)
[Match]
Name=aeg-mt
[Link]
RequiredForOnline=no
[Network]
Bridge=br0
LinkLocalAddressing=no
IPv6AcceptRA=no
```

```ini
# /etc/systemd/network/30-br0.network
[Match]
Name=br0
[Link]
RequiredForOnline=no
[Network]
LinkLocalAddressing=no
IPv6AcceptRA=no
ConfigureWithoutCarrier=yes
```

Reboot (the `.link` names apply at boot) and check:

```bash
ip -br link                 # aeg-mt, aeg-sw and br0 are UP
bridge link                 # aeg-mt and aeg-sw are "master br0"
ip -br addr show br0        # no IPv4/IPv6 address
ethtool -k aeg-mt | grep -E 'generic-receive|large-receive|segmentation'   # all off
```

## Step 3 — Suricata

```bash
apt install suricata suricata-update jq
```

Create a dedicated configuration (the distribution file stays untouched) — `/etc/suricata/aegis.yaml` with these parts changed from the default `suricata.yaml`:

```yaml
vars:
  address-groups:
    HOME_NET: "[192.168.0.0/16,10.0.0.0/8,172.16.0.0/12]"   # your inside networks
    EXTERNAL_NET: "!$HOME_NET"

af-packet:
  - interface: br0
    threads: 3                 # cores for workers; leave one for the system
    cluster-id: 99
    cluster-type: cluster_flow
    defrag: yes
    use-mmap: yes
    tpacket-v3: yes
    ring-size: 4096
    block-size: 131072

runmode: workers

app-layer:
  protocols:
    tls:
      encryption-handling: bypass   # no point inspecting encrypted payload
      ja3-fingerprints: yes

stream:
  memcap: 128mb
  bypass: yes
  reassembly:
    memcap: 192mb
    depth: 1mb
flow:
  memcap: 128mb

outputs:
  - eve-log:
      enabled: yes
      filetype: regular
      filename: eve.json
      ethernet: yes             # MAC addresses in alerts
      types:
        - alert
        - anomaly
        - dns
        - tls: {extended: yes}
        - http: {extended: yes}
        - dhcp: {extended: yes}
        - ssh
        - flow
  - eve-log:
      enabled: yes
      filetype: regular
      filename: stats.json
      types:
        - stats: {totals: yes, threads: no, deltas: yes}

unix-command:
  enabled: yes
  filename: /run/suricata-command.socket
```

On a 4-core board, pin workers away from the core that handles the system and the `sentinel-aegis` daemon (core 0):

```yaml
threading:
  set-cpu-affinity: yes
  cpu-affinity:
    - management-cpu-set: {cpu: [0]}
    - receive-cpu-set: {cpu: [0]}
    - worker-cpu-set: {cpu: [1, 2, 3], mode: balanced, prio: {default: high}}
```

Point the service at this file:

```ini
# /etc/systemd/system/suricata.service.d/aegis.conf
[Unit]
After=systemd-networkd.service
[Service]
ExecStart=
ExecStart=/usr/bin/suricata -D --af-packet -c /etc/suricata/aegis.yaml --pidfile /run/suricata.pid
# on a 4 GB board; stops Suricata instead of freezing the machine
MemoryMax=3200M
```

**Without root** (recommended): Suricata parses whatever crosses the bridge. The package ships a drop-in that lets it run as its own user; the steps are in the [sensor's README](https://github.com/foxik0070/sentinel-aegis#suricata-without-root). It moves the command socket to `/run/suricata/command.socket`.

**Logs in RAM** (optional, saves eMMC/SD wear — `eve.json` is written continuously):

```ini
# /etc/systemd/system/var-log-suricata.mount
[Unit]
Description=Suricata live logs in RAM
Before=suricata.service
[Mount]
What=tmpfs
Where=/var/log/suricata
Type=tmpfs
Options=defaults,noatime,nosuid,nodev,size=512m,mode=0750
[Install]
WantedBy=local-fs.target
```

Keep log rotation for `eve.json` short (daily, a few copies) so the tmpfs does not fill up. The `sentinel-aegis` daemon follows the file across rotation.

### Rules and memory

The full ET Open set (about 60 000 rules) needs 2.5–2.8 GB of RAM once loaded. Two consequences:

1. **On 4 GB, disable rule groups you do not need** — `/etc/suricata/disable.conf`:

```text
group:emerging-scada.rules
group:emerging-voip.rules
group:emerging-games.rules
group:emerging-icmp_info.rules
group:emerging-deleted.rules
group:modbus-events.rules
group:dnp3-events.rules
```

and in `/etc/suricata/update.yaml`:

```yaml
suricata-conf: /etc/suricata/aegis.yaml
disable-conf: /etc/suricata/disable.conf
```

2. **Update rules with Suricata stopped.** A live reload loads a second copy of the rules next to the first one, which does not fit into 4 GB. Use this unit (Sentinel starts it from the Aegis window too — *Tools → Update rules*):

```ini
# /etc/systemd/system/suricata-rules.service
[Unit]
Description=Update Suricata rules (Suricata stopped)
Wants=network-online.target
After=network-online.target
[Service]
Type=oneshot
ExecStartPre=/bin/systemctl stop suricata.service
ExecStart=-/usr/bin/suricata-update --quiet
ExecStartPost=/bin/systemctl start suricata.service
TimeoutStartSec=30min
```

```ini
# /etc/systemd/system/suricata-rules.timer
[Unit]
Description=Daily Suricata rules update
[Timer]
OnCalendar=*-*-* 04:30
RandomizedDelaySec=30min
Persistent=true
[Install]
WantedBy=timers.target
```

The update takes a minute or two; meanwhile there is no inspection, but traffic keeps flowing through the bridge.

With 8 GB or more, the full set fits and you can skip the trimming.

```bash
systemctl daemon-reload
suricata-update
systemctl enable --now var-log-suricata.mount suricata suricata-rules.timer
tail -f /var/log/suricata/suricata.log      # "Engine started" and no errors
```

## Step 4 — Sentinel agent

The `sentinel-aegis` daemon sends its reports with the token of the Sentinel agent on the same machine, and the agent also watches the sensor itself (disk, services, logins). Install it from a package as on any other machine — see [Deploying agents](../admin/agents.md).

In the agent configuration, mark the bridge as expected to listen to all traffic, otherwise the agent reports a promiscuous interface:

```yaml
# /etc/sentinel/agent_config.yaml
checks:
  security:
    promisc_allowed: [br0]
```

Restart the agent (`systemctl kill -s TERM sentinel-agent`; the unit starts it again) and check that the sensor appears in Sentinel among the agents.

## Step 5 — sentinel-aegis

Install the package from the package repository ([Installation](../admin/installation.md#1-add-the-package-repository)):

```bash
apt install sentinel-aegis
```

The configuration `/etc/sentinel-aegis/config.yaml` works without changes when the ports are named `aeg-mt`/`aeg-sw` and the inside networks are private ranges. Otherwise set:

```yaml
home_networks: [192.168.0.0/16, 10.0.0.0/8, 172.16.0.0/12]
ports: [aeg-mt, aeg-sw, br0, eth0]
uplink_port: aeg-mt
```

Try what it would send, then start it:

```bash
cd /opt/sentinel-aegis && python3 -m sentinel_aegis --once | jq '.suricata, .ports'
systemctl enable --now sentinel-aegis
journalctl -u sentinel-aegis -f        # one report per minute, no errors
```

Within a minute **Security → Aegis — network sensor** appears in Sentinel's menu. A superadmin then opens the Aegis window and presses **Confirm** next to the new sensor; until then [its data are not stored](aegis.md#security-of-the-sensor).

## Step 6 — In line and verification

1. Connect `aeg-mt` to the router and `aeg-sw` to the switch (where the router–switch cable was).
2. Check that the network works from a computer behind the switch (DHCP, internet).
3. Run the tests:

| Test | Expected result |
|---|---|
| Throughput: `iperf3` from a machine behind the sensor to one in front of it | close to line rate (~940 Mb/s on 1 GbE), no retransmissions |
| Latency: `ping` the router from behind the sensor | less than 0.2 ms more than over a direct cable |
| Detection: `curl -A "BlackSun" http://testmynids.org/uid/index.html` from the LAN | an alert in `eve.json` and in the Aegis window within a minute |
| Dropped packets: Aegis window → HW tab, or `jq 'select(.event_type=="stats").stats.capture' /var/log/suricata/stats.json` | `kernel_drops` stays 0 |

4. Watch the IDS alerts for a few days and mute harmless signatures in the Aegis window, then decide where to block (Aegis window → Blocks).

## Updating and maintenance

| What | How |
|---|---|
| Suricata rules | daily by the timer; on demand from the Aegis window |
| `sentinel-aegis`, `sentinel-agent` | from the package repository (`apt-get update && apt-get install --only-upgrade sentinel-aegis sentinel-agent` / `dnf upgrade sentinel-aegis sentinel-agent`) |
| System updates | plan a short outage, or bypass the sensor with the patch cable while rebooting |
| Taking the sensor out | connect the router to the switch directly; nothing on the network needs to change |
