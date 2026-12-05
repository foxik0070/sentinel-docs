# Sentinel Aegis

**Typ:** Pasivní síťová sonda (IDS) — transparentní L2 bridge  
**Stav:** návrh — zatím není postavená; stránka popisuje zamýšlenou architekturu  
**Platforma:** minimální Debian na vyhrazeném hardwaru, nativní instalace (bez kontejnerů)

Sentinel Aegis je vyhrazená sonda zapojená **mezi router a vnitřní switch**. Kontroluje veškerý provoz v reálném čase při plné rychlosti linky, nemění IP adresaci ani směrování a své nálezy posílá do ekosystému Sentinelu i s kontextem konkrétního zařízení v LAN.

Odpovídá na otázku, kterou agenti na hostech zodpovědět neumí: **co se děje na drátě** — mezi zařízeními, na kterých žádný agent neběží (IoT, kamery, telefony, spotřebiče).

---

## Cíle

| Cíl | Jak |
|---|---|
| **Neviditelnost** | Sonda se chová jako kabel: L2 bridge bez IP adresy na přemostěných portech |
| **Žádný dopad na výkon** | Pakety se ke kontrole kopírují (`AF_PACKET`, režim IDS); nic nečeká na dokončení kontroly |
| **Hloubková inspekce** | Skenování portů, komunikace se známými C2 servery, podezřelé DNS dotazy, signatury malwaru, anomálie uvnitř LAN |
| **Kontext** | Každé upozornění nese jméno zařízení v LAN (z DHCP), ne jen IP adresu |
| **Aktivní obrana** | Blokuje **router** (seznam adres s časovým limitem, zahazování v tabulce raw) — sonda sama nikdy nesedí v cestě provozu jako IPS |

---

## Topologie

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
|           (kopie AF_PACKET)                  |
|                   v                          |
|        [ Suricata IDS + agent Aegis ]        |
+----------------------------------------------+
     |  (port C — jen správa)
     v
[ Switch ] ---> servery, NAS, IoT, pracovní stanice
```

### Proč bridge, a ne router

1. **IP i MAC adresy zůstanou.** Router dál vidí všechna zařízení a přiděluje adresy přes DHCP; v síti se nic nepřečíslovává.
2. **Snadné obejití.** Při údržbě nebo poruše stačí spojit router se switchem napřímo — síť běží dál bez jakékoli změny konfigurace.
3. **Nesouměrná obrana.** Sonda jen čte kopie paketů. O zablokování adresy požádá router (přes jeho API) a ten ji zahodí v hardwaru.

---

## Součásti

### Bridge a nastavení síťových karet

`systemd-networkd` sestaví `br0` ze dvou portů pro provoz; bridge **nemá IP adresu**. Hardwarové offloady (GRO, LRO, TSO, GSO, kontrolní součty) vypne na přemostěných portech jednorázová služba spuštěná před Suricatou — jinak karta pakety slučuje a IDS je už nevidí tak, jak tekly po drátě.

### Suricata IDS

Suricata pasivně naslouchá na `br0` (`af-packet`, `tpacket-v3`, shlukování podle toků) a zapisuje události do `eve.json` (upozornění, DNS, TLS, HTTP, SSH, toky). Sady pravidel:

1. **ET Open** — známé hrozby, trojské koně, exploit kity, skenování.
2. **abuse.ch** (SSLBL, Feodo Tracker) — známé C2 servery a botnety.
3. **Vlastní pravidla** — DNS dotazy mimo lokální resolver, IoT zařízení komunikující na neobvyklé porty nebo do neobvyklých zemí, brute force na lokální služby.

### Agent Aegis

Démon v Pythonu, který z `eve.json` dělá nálezy pro Sentinel:

| Modul | Úloha |
|---|---|
| **Čtení a parsování** | Sleduje `eve.json` (přežije rotaci logu), zahazuje šum nízké priority a známé plané poplachy |
| **Obohacení o kontext** | Přiřadí IP → jméno zařízení z DHCP leases routeru; externí adresy kontroluje proti lokální cache / reputační službě |
| **AI třídění** (volitelné) | Nejasné anomálie (podivný user agent, divný DNS dotaz) pošle jako JSON souhrn lokálnímu LLM, které používá Sentinel; to ohodnotí závažnost a navrhne akci — méně zbytečných notifikací |
| **Notifikace** | Posílá strukturovaná upozornění do `sentinel-alert` (mapa útoků) a do Sentinelu |
| **Aktivní blokování** | Při kritickém skóre nebo po potvrzení v aplikaci přidá adresu do seznamu na routeru s časovým limitem (např. 24 h) |

---

## Hardware

1 Gbps s hloubkovou inspekcí vyžaduje skutečné síťové karty (nejlépe Intel) a procesor s AES-NI a vektorovými instrukcemi. **USB síťové adaptéry použít nejde** — latence a ztráty paketů.

| | Mini PC (doporučeno) | Malé PC | ARM deska |
|---|---|---|---|
| CPU | třída Intel N100 / N150, 4 jádra | desktopový Core i3/i5 | 8jádrový ARM (třída RK3588) |
| Síťové karty | 3–4 × Intel 2,5 GbE | vestavěná + PCIe Intel dvou/čtyřportová | 2 × 2,5 GbE + 1 GbE |
| RAM | 8–16 GB | 8–16 GB | 8 GB |
| Spotřeba | pasivní, ~10 W | aktivní, ~20–25 W | pasivní, ~5–7 W |

Sondu zapojte na UPS: leží v cestě celé sítě.

---

## Bezpečnost samotné sondy

Zařízení, které vidí veškerý provoz, nesmí být snadný cíl.

- **Oddělený port pro správu.** Přemostěné porty nemají IP; správa jde jen přes třetí port ve správcovské VLAN.
- **Firewall na sondě.** Příchozí SSH na portu pro správu jen z důvěryhodných adres.
- **Tajemství** (přístup k API routeru, API klíče) v souboru `secrets.env` s právy `600`.

---

## Ověření

| Test | Očekávaný výsledek |
|---|---|
| Propustnost (`iperf3` přes bridge) | ~940 Mbps na 1 GbE, bez ztrát |
| Latence (`ping` na router přes bridge) | o méně než 0,2 ms víc než přímý kabel |
| Detekce (`curl -A "BlackSun" http://testmynids.org/uid/index.html` z LAN) | událost v `eve.json` a notifikace během pár sekund |
| Zahozené pakety (`ethtool -S`, Suricata `capture.kernel_drops`) | 0 |

---

## Plán

1. **Hardware a pasivní bridge** — instalace, `br0`, ověření 1 Gbps.
2. **Suricata a logování** — vypnuté offloady, ET Open, týden ladění planých poplachů.
3. **Agent Aegis a notifikace** — čtení `eve.json`, jména z DHCP, napojení na `sentinel-alert` a Sentinel.
4. **AI třídění a aktivní blokování** — hodnocení lokálním LLM, automatické i jednoklikové blokování na routeru.
