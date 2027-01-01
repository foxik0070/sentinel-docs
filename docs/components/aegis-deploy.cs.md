# Nasazení Aegis

Tato stránka ukazuje krok za krokem, jak postavit sondu Aegis: na NanoPi R5S nebo podobné desce, na mini PC, nebo jako virtuální stroj na Proxmox VE či VMware ESXi. Co Aegis dělá a jak zapadá do Sentinelu, popisuje [Sentinel Aegis](aegis.md).

!!! warning "Sonda stojí v cestě celé sítě"
    Během sestavování mostu síť za ním nejde. Všechno připravte se sondou připojenou jen portem pro správu a mezi router a switch ji zapojte až úplně na konci. Mějte po ruce krátký propojovací kabel: přímé propojení routeru se switchem síť kdykoli obnoví.

## Přehled

| Krok | Co uděláte | Stejné na všech platformách? |
|---|---|---|
| 1 | Připravit stroj (Debian 12/13 nebo Ubuntu 24.04, tři síťové porty) | podle platformy — viz [Platformy](#platformy) |
| 2 | Pojmenovat porty, vypnout offloady, sestavit most `br0` | ano |
| 3 | Nainstalovat a nastavit Suricatu | ano, nastavení paměti podle RAM |
| 4 | Nainstalovat `sentinel-agent` a zaregistrovat ho v Sentinelu | ano |
| 5 | Nainstalovat `sentinel-aegis` | ano |
| 6 | Zapojit sondu do cesty a ověřit | ano |

Tři porty:

| Název na této stránce | Vede k | IP adresa |
|---|---|---|
| `aeg-mt` | routeru | žádná (port mostu) |
| `aeg-sw` | switchi | žádná (port mostu) |
| port pro správu (např. `eth0`) | správcovské síti nebo libovolnému portu LAN | ano — SSH a odchozí spojení do Sentinelu |

Názvy `aeg-mt` a `aeg-sw` jsou výchozí v konfiguraci `sentinel-aegis` (`uplink_port: aeg-mt`). Fungují i jiné; pak nastavte `ports` a `uplink_port` v `/etc/sentinel-aegis/config.yaml`.

## Platformy

### NanoPi R5S (referenční)

| | |
|---|---|
| CPU / RAM | RK3568, 4 × Cortex-A55, 4 GB |
| Porty | 2 × 2,5 GbE (PCIe) pro most, 1 × 1 GbE (SoC) pro správu |
| Systém | obraz Debianu 12/13 od výrobce desky, nebo Armbian; na eMMC |
| Propustnost | 1 Gb/s s IDS na třech jádrech |

1. Nahrajte obraz systému na eMMC (nástroj výrobce nebo `dd` ze SD karty), nabootujte a aktualizujte: `apt update && apt full-upgrade`.
2. Oba porty 2,5 GbE jsou na PCIe — použijte je pro most. Port 1 GbE je pro správu.
3. **Hardwarový watchdog** — když deska zamrzne, restartuje se, místo aby síť zůstala přerušená:

```ini
# /etc/systemd/system.conf.d/watchdog.conf
[Manager]
RuntimeWatchdogSec=30s
RebootWatchdogSec=2min
```

4. **Komprimovaný swap v RAM** (`apt install systemd-zram-generator`) — dá Suricatě rezervu při načítání pravidel:

```ini
# /etc/systemd/zram-generator.conf
[zram0]
zram-size = 2048
compression-algorithm = zstd
swap-priority = 100
```

5. Se 4 GB RAM prořežte sadu pravidel (viz [Pravidla a paměť](#pravidla-a-pamet)).

!!! note "Kořen jen pro čtení u obrazů výrobce"
    Některé obrazy výrobce používají překryvný kořen (systémový oddíl jen pro čtení plus zapisovatelný datový oddíl). Tyto oddíly neslučujte ani neměňte jejich velikost — deska pak nemusí nabootovat. Balíčky instalujte normálně, zapíšou se do zapisovatelné vrstvy.

### Alternativní desky

Poslouží každá deska, která má **dva PCIe (ne USB) ethernetové porty** pro most, třetí port pro správu a dost paměti.

| Deska | Porty | RAM | Poznámka |
|---|---|---|---|
| NanoPi R6S / R6C | 2 × 2,5 GbE + 1 GbE | 8 GB | RK3588S, plná sada ET Open se vejde; větší rezerva než R5S |
| NanoPi R4S | 2 × 1 GbE | 4 GB | chybí třetí port — správa přes VLAN na mostu nebo USB adaptér **jen pro správu** |
| Radxa E52C / podobné routery s RK3582/RK3588 | 2 × 2,5 GbE | 4–8 GB | jako R6S; ověřte, že jsou oba porty na PCIe |
| Raspberry Pi 5 + dvouportová PCIe karta | 2 × 1/2,5 GbE (karta) + vestavěný | 8 GB | karta na PCIe HAT; vestavěný port pro správu |
| Mini PC (Intel N100/N150) | 3–4 × Intel i226 2,5 GbE | 8–16 GB | doporučeno nad 1 Gb/s; balíčky x86, žádné zvláštnosti ARM |

Na mini PC je postup stejný jako na desce; část o watchdogu vynechte, pokud ho BIOS nenabízí (`ls /dev/watchdog*`).

### Proxmox VE

Hostitel potřebuje kromě vlastního portu pro správu **dva volné fyzické porty** pro most. Dvě možnosti:

#### Mosty na hostiteli (jednodušší)

Na hostiteli vytvořte dva linuxové mosty bez IP adresy, každý s jedním fyzickým portem:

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

Použijte `ifreload -a`. Na portech hostitele vypněte offloady, aby VM viděl pakety tak, jak šly po drátě:

```bash
ethtool -K enp2s0 gro off lro off tso off gso off
ethtool -K enp3s0 gro off lro off tso off gso off
```

(Stejné řádky přidejte jako `post-up` do `/etc/network/interfaces`, aby vydržely restart.)

Vytvořte VM (Debian 12/13, 2–4 vCPU, 4–8 GB RAM, disk 16 GB) se třemi síťovými zařízeními:

| Zařízení VM | Most hostitele | Model | Firewall |
|---|---|---|---|
| net0 | `vmbr0` (správa) | VirtIO | podle potřeby |
| net1 | `vmbr10` (router) | VirtIO, multiqueue = počet vCPU | **vypnutý** |
| net2 | `vmbr11` (switch) | VirtIO, multiqueue = počet vCPU | **vypnutý** |

Firewall Proxmoxu musí být na net1 a net2 vypnutý — filtroval by předávaný provoz.

#### PCIe passthrough (bez režie)

Předejte VM celou síťovou kartu (nebo oba porty dvouportové karty): *Hardware → Add → PCI Device*, IOMMU zapnuté v BIOSu a v parametrech jádra (`intel_iommu=on` / `amd_iommu=on`). VM pak vidí skutečné porty a postup je stejný jako na mini PC.

VM pak nejde přesunout na jiný uzel a karta není k dispozici hostiteli.

Uvnitř VM pojmenujte porty podle MAC adresy (krok 2 níže) a pokračujte normálně.

!!! warning "Restart hostitele přeruší síť"
    Se sondou ve VM znamená aktualizace nebo restart hostitele Proxmox výpadek sítě za sondou. Nastavte VM start při spuštění (*Options → Start at boot*) s pořadím 1.

### VMware ESXi

1. **Dva standardní vSwitche**, každý s jedním fyzickým uplinkem a bez portu VMkernel:
- `vSwitch-aegis-mt` — uplink `vmnicX`, kabel k routeru
- `vSwitch-aegis-sw` — uplink `vmnicY`, kabel ke switchi
2. Na každém vSwitchi **port group** (VLAN ID `0`, nebo `4095`, pokud kabel nese VLAN tagy, které chcete vidět).
3. **Security** na obou port groups (nebo vSwitchích) — všechny tři na **Accept**:

| Nastavení | Proč |
|---|---|
| Promiscuous mode | VM musí přijímat rámce pro cizí MAC adresy |
| MAC address changes | most ve VM používá vlastní MAC |
| Forged transmits | VM předává rámce se zdrojovou MAC jiných zařízení |

Na distribuovaném switchi (vDS 6.7+) lze místo promiscuous mode použít **MAC learning** — menší zátěž hostitele.
4. Vytvořte VM (Debian 12/13, 2–4 vCPU, 4–8 GB RAM) se třemi adaptéry **VMXNET3**: síť pro správu, `vSwitch-aegis-mt`, `vSwitch-aegis-sw`.
5. Uvnitř VM pojmenujte porty podle MAC adresy (krok 2) a pokračujte normálně.

Případně předejte VM síťovou kartu přes *DirectPath I/O*; VM pak nemůže používat vMotion ani snapshoty s pamětí.

!!! tip "Ve virtuálu jen hlásit"
    Ve VM zvažte blokaci na routeru (Sentinel → Aegis → Blokace → *Router*) místo na mostu sondy. Když se VM zastaví, v cestě nic zablokované nezůstane.

## Krok 2 — Most a offloady

Sonda používá `systemd-networkd`. Na Debianu převeďte porty mostu z `ifupdown`/NetworkManageru (port pro správu nechte, kde je) a zapněte networkd: `systemctl enable --now systemd-networkd`.

**Porty pojmenujte** podle hardwarové cesty (desky) nebo MAC adresy (VM, mini PC) a ve stejném souboru vypněte offloady. Cestu zjistíte příkazem `udevadm info /sys/class/net/<port> | grep ID_PATH=`.

```ini
# /etc/systemd/network/05-aeg-mt.link
[Match]
# VM nebo mini PC: místo Path= použijte MACAddress=aa:bb:cc:dd:ee:01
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

Stejně vytvořte `06-aeg-sw.link` pro port ke switchi. Pak most a jeho porty — nikde žádné adresy:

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

Restartujte (názvy z `.link` platí od startu) a zkontrolujte:

```bash
ip -br link                 # aeg-mt, aeg-sw and br0 are UP
bridge link                 # aeg-mt and aeg-sw are "master br0"
ip -br addr show br0        # no IPv4/IPv6 address
ethtool -k aeg-mt | grep -E 'generic-receive|large-receive|segmentation'   # all off
```

## Krok 3 — Suricata

```bash
apt install suricata suricata-update jq
```

Vytvořte vlastní konfiguraci (soubor distribuce zůstane netknutý) — `/etc/suricata/aegis.yaml` s těmito částmi změněnými proti výchozímu `suricata.yaml`:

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

Na čtyřjádrové desce připněte workery mimo jádro, které obsluhuje systém a démon `sentinel-aegis` (jádro 0):

```yaml
threading:
  set-cpu-affinity: yes
  cpu-affinity:
    - management-cpu-set: {cpu: [0]}
    - receive-cpu-set: {cpu: [0]}
    - worker-cpu-set: {cpu: [1, 2, 3], mode: balanced, prio: {default: high}}
```

Nasměrujte službu na tento soubor:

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

**Bez roota** (doporučeno): Suricata rozebírá všechno, co projde bridgem. Balíček obsahuje drop-in, se kterým běží pod vlastním uživatelem; postup je v [README sondy](https://github.com/foxik0070/sentinel-aegis#suricata-without-root) (anglicky). Příkazový socket se přitom přesune do `/run/suricata/command.socket`.

**Logy v RAM** (volitelné, šetří eMMC/SD — `eve.json` se zapisuje nepřetržitě):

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

Rotaci `eve.json` nastavte krátkou (denně, pár kopií), aby se tmpfs nezaplnil. Démon `sentinel-aegis` soubor sleduje i přes rotaci.

### Pravidla a paměť

Plná sada ET Open (asi 60 000 pravidel) potřebuje po načtení 2,5–2,8 GB RAM. Dva důsledky:

1. **Se 4 GB vypněte nepotřebné skupiny pravidel** — `/etc/suricata/disable.conf`:

```text
group:emerging-scada.rules
group:emerging-voip.rules
group:emerging-games.rules
group:emerging-icmp_info.rules
group:emerging-deleted.rules
group:modbus-events.rules
group:dnp3-events.rules
```

a v `/etc/suricata/update.yaml`:

```yaml
suricata-conf: /etc/suricata/aegis.yaml
disable-conf: /etc/suricata/disable.conf
```

2. **Pravidla aktualizujte se zastavenou Suricatou.** Živé přenačtení načte druhou kopii pravidel vedle první a ta se do 4 GB nevejde. Použijte tuto jednotku (Sentinel ji spouští i z okna Aegis — *Nástroje → Aktualizovat pravidla*):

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

Aktualizace trvá minutu až dvě; mezitím kontrola neběží, ale provoz mostem teče dál.

S 8 GB a více se plná sada vejde a prořezávání můžete vynechat.

```bash
systemctl daemon-reload
suricata-update
systemctl enable --now var-log-suricata.mount suricata suricata-rules.timer
tail -f /var/log/suricata/suricata.log      # "Engine started" and no errors
```

## Krok 4 — Agent Sentinelu

Démon `sentinel-aegis` posílá hlášení s tokenem agenta Sentinelu na stejném stroji a agent zároveň hlídá samotnou sondu (disk, služby, přihlášení). Nainstalujte ho z balíčku jako na kterýkoli jiný stroj — viz [Nasazení agentů](../admin/agents.md).

V konfiguraci agenta označte most jako záměrně naslouchající veškerému provozu, jinak agent hlásí promiskuitní rozhraní:

```yaml
# /etc/sentinel/agent_config.yaml
checks:
  security:
    promisc_allowed: [br0]
```

Restartujte agenta (`systemctl kill -s TERM sentinel-agent`; jednotka ho znovu spustí) a ověřte, že se sonda objevila v Sentinelu mezi agenty.

## Krok 5 — sentinel-aegis

Nainstalujte balíček z repozitáře balíčků ([Instalace](../admin/installation.md#1-pridejte-repozitar-balicku)):

```bash
apt install sentinel-aegis
```

Konfigurace `/etc/sentinel-aegis/config.yaml` funguje beze změn, když se porty jmenují `aeg-mt`/`aeg-sw` a vnitřní sítě jsou privátní rozsahy. Jinak nastavte:

```yaml
home_networks: [192.168.0.0/16, 10.0.0.0/8, 172.16.0.0/12]
ports: [aeg-mt, aeg-sw, br0, eth0]
uplink_port: aeg-mt
```

Vyzkoušejte, co by poslal, a pak ho spusťte:

```bash
cd /opt/sentinel-aegis && python3 -m sentinel_aegis --once | jq '.suricata, .ports'
systemctl enable --now sentinel-aegis
journalctl -u sentinel-aegis -f        # one report per minute, no errors
```

Do minuty se v nabídce Sentinelu objeví **Bezpečnost → Aegis — síťová sonda**. Superadmin pak otevře okno Aegis a u nové sondy stiskne **Potvrdit**; do té doby se [její data neukládají](aegis.md#bezpecnost-sondy).

## Krok 6 — Zapojení a ověření

1. Připojte `aeg-mt` k routeru a `aeg-sw` ke switchi (tam, kde byl kabel router–switch).
2. Z počítače za switchem ověřte, že síť funguje (DHCP, internet).
3. Proveďte testy:

| Test | Očekávaný výsledek |
|---|---|
| Propustnost: `iperf3` ze stroje za sondou na stroj před ní | blízko rychlosti linky (~940 Mb/s na 1 GbE), bez opakovaných přenosů |
| Zpoždění: `ping` na router zpoza sondy | o méně než 0,2 ms víc než přes přímý kabel |
| Detekce: `curl -A "BlackSun" http://testmynids.org/uid/index.html` z LAN | alert v `eve.json` a v okně Aegis do minuty |
| Zahozené pakety: okno Aegis → záložka HW, nebo `jq 'select(.event_type=="stats").stats.capture' /var/log/suricata/stats.json` | `kernel_drops` zůstává 0 |

4. Několik dní sledujte alerty IDS, v okně Aegis ztlumte neškodné signatury a pak rozhodněte, kde blokovat (okno Aegis → Blokace).

## Aktualizace a údržba

| Co | Jak |
|---|---|
| Pravidla Suricaty | denně časovačem; na vyžádání z okna Aegis |
| `sentinel-aegis`, `sentinel-agent` | z repozitáře balíčků (`apt-get update && apt-get install --only-upgrade sentinel-aegis sentinel-agent` / `dnf upgrade sentinel-aegis sentinel-agent`) |
| Aktualizace systému | naplánujte krátký výpadek, nebo sondu při restartu přemostěte kabelem |
| Vyřazení sondy | propojte router se switchem přímo; v síti není potřeba nic měnit |
