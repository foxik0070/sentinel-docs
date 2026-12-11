# Sentinel Aegis

Sentinel Aegis je **návrh síťové sondy**: malý počítač zapojený mezi router a switch, který čte veškerý provoz v síti a hledá v něm útoky. Vidí i zařízení, na která agent nainstalovat nejde — kamery, chytré zásuvky, telefony, televize.

!!! warning "Jde o návrh, ne hotový produkt"
    Aegis zatím **neexistuje jako software ani balíček**. Tahle stránka popisuje zamýšlenou architekturu, hardware a postup nasazení. Nic z toho se dnes nedá nainstalovat přes `apt` / `dnf`; konfigurační příklady jsou ukázky návrhu, ne hotové soubory.

## K čemu je

Agent Sentinelu vidí jen dovnitř stroje, na kterém běží. Alert vidí, kdo klepe na vaše veřejné služby. Ani jeden ale nevidí, **co si mezi sebou povídají zařízení uvnitř sítě** a kam posílají data.

| Otázka | Kdo na ni odpoví |
|---|---|
| Má server plný disk, padá služba? | agent Sentinelu |
| Kdo útočí zvenku na moje služby? | Sentinel Alert |
| Neposílá kamera data na podezřelý server? | **Aegis** |
| Neskenuje někdo v LAN porty ostatních zařízení? | **Aegis** |
| Neobchází nějaké zařízení místní DNS server? | **Aegis** |

| Cíl | Jak ho návrh splní |
|---|---|
| **Neviditelnost** | sonda se chová jako kabel: L2 most bez IP adresy na protékajících portech |
| **Žádné zpomalení sítě** | pakety se pro kontrolu jen kopírují; nic nečeká, až kontrola doběhne |
| **Hloubková kontrola** | skeny portů, spojení na známé řídicí servery botnetů, podezřelé DNS dotazy, signatury malwaru, anomálie v LAN |
| **Srozumitelný kontext** | u každého nálezu jméno zařízení (z DHCP), ne jen IP adresa |
| **Aktivní obrana** | blokuje **router** (seznam adres s časovým limitem) — sonda sama nikdy nestojí v cestě paketům |

## Jak funguje

```mermaid
flowchart LR
    I["Internet"] --- R["Router<br/>DHCP, firewall"]
    R --- PA["port A"]
    subgraph AE["Sentinel Aegis"]
        PA === BR["most br0<br/>bez IP"] === PB["port B"]
        BR -.->|kopie paketů| SU["Suricata IDS"]
        SU -->|eve.json| AG["Aegis agent"]
        MG["port C<br/>jen správa"]
    end
    PB --- SW["Switch"]
    SW --- D["servery, NAS,<br/>IoT, počítače"]
    AG -->|nálezy| AL["Sentinel Alert"]
    AG -->|nálezy| S["Sentinel"]
    AG -.->|zablokuj adresu| R
```

1. **Provoz teče přes most.** Router a switch jsou propojené přes dva porty sondy. Jádro Linuxu pakety přeposílá dál, sonda nemá na těchto portech žádnou IP adresu.
2. **Suricata dostává kopii.** Kontrola běží vedle, ne v cestě — pomalá kontrola síť nezpomalí a pád Suricaty síť nepřeruší.
3. **Suricata zapisuje události** (výstrahy, DNS, TLS, HTTP, SSH, toky) do souboru `eve.json`.
4. **Aegis agent** soubor čte, odfiltruje šum, k IP adrese doplní jméno zařízení a pošle nález do Sentinel Alertu a do Sentinelu.
5. **Při vážném nálezu** (nebo po potvrzení člověkem) agent požádá router přes jeho API, ať adresu na čas zablokuje. Zahazuje router, ne sonda.

### Od paketu k blokaci

```mermaid
sequenceDiagram
    participant Z as Zařízení v LAN
    participant SU as Suricata
    participant AG as Aegis agent
    participant R as Router
    participant S as Sentinel / Alert
    Z->>SU: spojení na známý řídicí server (kopie)
    SU->>AG: výstraha v eve.json
    AG->>R: kdo je 192.0.2.45? (DHCP)
    R-->>AG: kamera-vchod
    AG->>S: nález: kamera-vchod komunikuje s řídicím serverem
    alt kritické skóre nebo potvrzení
        AG->>R: přidej adresu na seznam blokovaných, 24 h
        R-->>AG: hotovo
    end
```

### Proč most a ne router

1. **Adresy zůstanou, jak jsou.** Router dál vidí všechna zařízení a přiděluje jim adresy přes DHCP. Nic se nepřečíslovává.
2. **Snadné obejití.** Při údržbě nebo poruše spojíte router se switchem přímo kabelem — síť funguje bez jakékoli změny nastavení.
3. **Nesouměrná obrana.** Sonda jen čte kopie paketů. O blokaci požádá router, který ji provede v hardwaru.

## Součásti

### Most a síťové karty

Most `br0` sestaví `systemd-networkd` ze dvou portů, kudy teče provoz; most **nemá IP adresu**. Hardwarové „zrychlovače“ síťové karty (GRO, LRO, TSO, GSO, kontrolní součty) se na těchto portech vypnou jednorázovou službou, která běží před Suricatou. Jinak by karta slučovala pakety do větších bloků a Suricata by je neviděla tak, jak šly po drátě.

```ini
# ukázka návrhu: /etc/systemd/network/10-br0.netdev
[NetDev]
Name=br0
Kind=bridge
```

### Suricata IDS

Suricata poslouchá pasivně na `br0` (režim `af-packet`, `tpacket-v3`, rozdělení podle toků) a zapisuje do `eve.json`. Sady pravidel:

| Sada | Co hledá |
|---|---|
| **ET Open** | známé hrozby, trojské koně, exploit kity, skeny |
| **abuse.ch** (SSLBL, Feodo Tracker) | známé řídicí servery a botnety |
| **vlastní pravidla** | DNS dotazy mimo místní resolver, IoT zařízení na neobvyklých portech nebo v neobvyklých zemích, hádání hesel na místní služby |

### Aegis agent

Služba v Pythonu, která z `eve.json` dělá nálezy pro Sentinel:

| Modul | Úkol |
|---|---|
| **Čtečka a parser** | sleduje `eve.json` (přežije rotaci logu), zahodí šum a známé plané poplachy |
| **Doplnění kontextu** | IP → jméno zařízení z DHCP routeru; vnější adresy ověří proti místní cache nebo službě reputace |
| **AI třídění** (volitelné) | nejasnou anomálii (divný user agent, zvláštní DNS dotaz) pošle jako souhrn místnímu jazykovému modelu, který používá Sentinel; ten ohodnotí závažnost a navrhne akci — méně zbytečných upozornění |
| **Odesílání** | strukturované nálezy do Sentinel Alertu (glóbus) a do Sentinelu |
| **Blokace** | při kritickém skóre nebo po potvrzení v aplikaci přidá adresu na seznam routeru s časovým limitem (např. 24 h) |

!!! info "Kudy by nálezy šly do Alertu"
    Sentinel Alert už dnes umí přijmout událost zvenku přes příchozí webhook (`POST /api/webhook/<api_token>` s polem `msg` a volitelně `ip`, `port`, `protocol`). Událost s veřejnou IP nakreslí na glóbus. Webhook ale nikdy nespouští automatickou blokaci — tu by měl na starost router podle rozhodnutí agenta. Viz [Sentinel Alert](alert.md).

## Možnosti nasazení

| Varianta | Pro koho | Na co dát pozor |
|---|---|---|
| **Samostatný hardware** (doporučeno) | stálé nasazení | sonda je v cestě celé sítě — patří na UPS |
| **Virtuální stroj** (Proxmox VE, VMware ESXi) | kdo už má server se dvěma volnými síťovými kartami | restart hypervizoru přeruší síť; zrychlovače vypnout na hostiteli i ve VM |

### Hardware

1 Gb/s s hloubkovou kontrolou potřebuje skutečné síťové karty (nejlépe Intel) a procesor s AES-NI a vektorovými instrukcemi. **USB síťové adaptéry jsou nepoužitelné** — latence a ztráty paketů.

| | Mini PC (doporučeno) | Malý stolní PC | Deska ARM |
|---|---|---|---|
| CPU | třída Intel N100 / N150, 4 jádra | stolní Core i3/i5 | 8jádrový ARM (třída RK3588) |
| Síťové karty | 3–4 × Intel 2,5 GbE | vestavěná + PCIe Intel dvou/čtyřportová | 2 × 2,5 GbE + 1 GbE |
| RAM | 8–16 GB | 8–16 GB | 8 GB |
| Spotřeba | pasivní, ~10 W | aktivní, ~20–25 W | pasivní, ~5–7 W |

Deska ARM nemá hardwarový bypass: když zamrzne nebo ztratí napájení, síť se přeruší. Návrh počítá s hardwarovým watchdogem, UPS a kvalitním napájecím zdrojem.

### Virtuální stroj

- Hostitel potřebuje **dvě samostatné fyzické síťové karty** (jedna k routeru, druhá ke switchi) a třetí rozhraní pro správu.
- **Proxmox VE:** dva samostatné mosty bez IP adresy na hostiteli, nebo předání celé síťové karty do VM (PCIe passthrough) — nulová režie, ale VM pak nejde přesunout na jiný uzel.
- **VMware ESXi:** dva vSwitche, na obou skupinách portů povolit *Promiscuous Mode*, *MAC Address Changes* a *Forged Transmits*; ve VM adaptéry VMXNET3.
- Bez API routeru se jméno zařízení zjistí z místního DNS (PTR), z pasivně odposlechnutého DHCP / mDNS a z ARP cache.
- Doporučený režim ve VM je **jen hlásit**, nic neblokovat — riziko nechtěného odříznutí sítě je tu vyšší.

!!! tip "Výpadek sondy = výpadek sítě"
    Mějte u sondy připravený krátký patch kabel nebo spojku a při údržbě propojte router se switchem napřímo. Alternativou je síťová karta s bypass relé, která při ztrátě napájení spojí oba porty.

## Bezpečnost sondy

Zařízení, které vidí veškerý provoz, nesmí být snadný cíl.

- **Samostatný port pro správu.** Porty mostu nemají IP; správa jde jen přes třetí port ve správcovské VLAN.
- **Firewall na sondě.** Příchozí SSH na port pro správu jen z důvěryhodných adres.
- **Tajemství** (přístup k API routeru, klíče) v souboru `secrets.env` s právy `600`.

## Ověření po nasazení

| Test | Očekávaný výsledek |
|---|---|
| Propustnost (`iperf3` přes most) | ~940 Mb/s na 1 GbE, bez ztrát |
| Latence (`ping` na router přes most) | o méně než 0,2 ms víc než přímý kabel |
| Detekce (`curl -A "BlackSun" http://testmynids.org/uid/index.html` z LAN) | událost v `eve.json` a upozornění do několika sekund |
| Zahozené pakety (`ethtool -S`, Suricata `capture.kernel_drops`) | 0 |

## Plán

1. **Hardware a pasivní most** — instalace, `br0`, ověření 1 Gb/s.
2. **Suricata a logy** — vypnout zrychlovače, ET Open, týden ladění planých poplachů.
3. **Aegis agent a upozornění** — čtení `eve.json`, jména z DHCP, napojení na Sentinel Alert a Sentinel.
4. **AI třídění a blokace** — hodnocení místním jazykovým modelem, automatická i jednoklikem spuštěná blokace na routeru.

## Řešení problémů (očekávané)

Protože sonda zatím neexistuje, jde o problémy, se kterými návrh počítá.

| Příznak | Příčina | Co dělat |
|---|---|---|
| Síť po zapojení sondy nejde | most nesestaven nebo porty prohozené | spojte router se switchem napřímo; ověřte `bridge link`, že oba porty jsou v `br0` |
| Suricata nehlásí nic | zapnuté zrychlovače karty nebo poslouchá na špatném rozhraní | `ethtool -k <port>`, vypnout GRO/LRO/TSO/GSO; rozhraní `br0` v konfiguraci |
| Zahozené pakety (`kernel_drops` > 0) | slabý procesor nebo malý buffer | větší `ring-size`, rozdělit zátěž na jádra, silnější hardware |
| Pomalá síť přes sondu | USB adaptér nebo zapnutá kontrola v cestě (IPS) | jen PCIe / vestavěné karty; režim IDS, ne IPS |
| Ve VM nechodí provoz | ESXi zahazuje cizí MAC adresy | povolit Promiscuous Mode, MAC Address Changes, Forged Transmits |
| Moc planých poplachů | výchozí pravidla bez ladění | týden sledovat, potlačit známé plané signatury |
