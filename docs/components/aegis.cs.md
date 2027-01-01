# Sentinel Aegis

![aegis](../assets/visuals/aegis.webp)

Sentinel Aegis je **síťová sonda**: malý počítač zapojený mezi router a switch, který prohlíží veškerý provoz v síti a hlásí Sentinelu, co v něm vidí. Pokryje i zařízení, na která agenta nainstalovat nejde — kamery, chytré zásuvky, telefony, televize.

!!! info "Aegis je volitelný"
    Sentinel funguje i bez něj. Položka v nabídce, okno a nálezy Aegis se objeví, až když se Sentinelu ohlásí první sonda; v Sentinel Alert se značení Aegis ukazuje jen tehdy, když je nastavené napojení na router a jeho servisní token.

## K čemu slouží

Agent Sentinelu vidí jen dovnitř stroje, na kterém běží. Alert vidí, kdo klepe na vaše veřejné služby. Ani jeden nevidí, **co si zařízení uvnitř sítě říkají** a kam posílají data.

| Otázka | Kdo odpoví |
|---|---|
| Je plný disk serveru, padá služba? | agent Sentinelu |
| Kdo útočí zvenku na mé služby? | Sentinel Alert |
| Posílá kamera data na podezřelý server? | **Aegis** |
| Skenuje někdo v LAN porty ostatních zařízení? | **Aegis** |
| Která zařízení komunikují s internetem, kolik a s jakými doménami? | **Aegis** |

## Jak funguje

```mermaid
flowchart LR
    I["Internet"] --- R["Router<br/>DHCP, firewall"]
    R --- PA["port provozu 1"]
    subgraph AE["Sonda Aegis"]
        PA === BR["most br0<br/>bez IP adresy"] === PB["port provozu 2"]
        BR -.->|kopie paketů| SU["Suricata IDS"]
        SU -->|eve.json| AG["démon sentinel-aegis"]
        MG["port pro správu"]
    end
    PB --- SW["Switch"]
    SW --- D["servery, NAS,<br/>IoT, počítače"]
    AG -->|"HTTPS, jen ven"| S["Sentinel"]
    S -->|"blokace (servisní token)"| AL["Sentinel Alert"]
    AL -->|seznam adres| R
```

1. **Provoz teče přes most.** Router a switch jsou propojené přes dva porty sondy. Pakety předává jádro Linuxu; most nemá IP adresu, takže se na sondu z prohlížené sítě nedá dostat.
2. **Suricata čte kopii.** Kontrola běží vedle, ne v cestě: pomalá kontrola síť nezpomalí a pád Suricaty ji nepřeruší.
3. **Suricata zapisuje události** (alerty, toky, DNS, TLS, HTTP, SSH, statistiky) do `eve.json`.
4. **Démon `sentinel-aegis`** každých 60 sekund načte nové události, sloučí je (provoz po zařízeních, jména z DNS a TLS, alerty IDS) a přidá stav sondy (Suricata, zahozené pakety, teploty, paměť). Vše pošle Sentinelu přes HTTPS s tokenem `sentinel-agent` na stejném stroji. Sonda nikdy nepřijímá příchozí spojení.
5. **Sentinel** data zobrazí v okně Aegis, ze závažných alertů založí nálezy a rozhoduje o blokaci.

## V Sentinelu

**Bezpečnost → Aegis — síťová sonda** v nabídce, nebo **Provoz → Síťová sonda** v záhlaví, otevře **okno Aegis**:

| Záložka | Co ukazuje |
|---|---|
| **Přehled a provoz** | stav sondy, provoz v čase, nejaktivnější zařízení, pozoruhodné události |
| **Alerty IDS** | alerty Suricaty srozumitelně, filtr podle závažnosti a zařízení, ztlumení signatury |
| **Zařízení v síti** | zařízení viděná v síti (adresa, MAC, provoz, jména z DNS) |
| **HW a NPU** | stav sondy: teploty, CPU, paměť, zahozené pakety, pravidla Suricaty |
| **Nástroje** | vyhledání IP adresy nebo domény, aktualizace pravidel na sondě, vysvětlení alertu pomocí AI |
| **Blokace** | kde a co je blokované, přepínače automatické blokace |
| **Nastavení sondy** | superadmin: [domácí sítě, výjimky a interval hlášení](#nastaveni-sondy-ze-sentinelu) |

**Nálezy.** Nálezem se stane jen alert závažnosti 1 (klíč `AEGIS|<sonda>|sid:<signatura>`); ostatní zůstávají v okně Aegis. Ztlumená signatura nález nezakládá a nezapočítává se.

**Nálezy o samotné sondě** (Sentinel 2026.12.189). Mrtvá sonda by vypadala jako klidná síť, proto má její mlčení vlastní nález se závažností *vysoká*, který se [oznamuje jako kritický](../user/notifications.md#zavady-oznamovane-jako-kriticke):

| Klíč končí na | Kdy | Co zkontrolovat |
|---|---|---|
| `sensor:silent` | víc než 15 minut nepřišlo hlášení | napájení a síť sondy, `systemctl status sentinel-aegis` |
| `sensor:suricata` | Suricata už 5 minut neběží | `systemctl status suricata`, paměť, log Suricaty |
| `sensor:blind` | log událostí chybí nebo nejde číst, případně Suricata víc než 30 minut nezapsala žádnou událost; musí to trvat 5 minut | most a kabely, volné místo tam, kde jsou logy, práva uživatele `sentinel-aegis` k logu |

- Probíhající aktualizace pravidel nevyvolá ani jeden z posledních dvou. *Blind* potřebuje sentinel-aegis 2026.12.017; starší sonda stáří poslední události neposílá.
- Každý se sám zavře, až sonda zase funguje. Do té doby zůstávají její nálezy IDS otevřené: běžně se nález zavře, když je jeho signatura 6 hodin zticha, ale ticho sondy, která nic nevidí, nic neznamená.

**Kontrola sondy** (2026.12.019). `python3 -m sentinel_aegis --check`, spuštěné z `/opt/sentinel-aegis` s právy služby, vypíše po řádcích `OK` nebo `FAIL` pro konfiguraci, práva a spojení a v Sentinelu nic neuloží; `--version` vypíše verzi. Není-li žádný z nastavených `ports` v mostu, hlásí se i síťové karty mostů. Názvy zařízení potřebují `dhcp: {extended: yes}` ve výstupu EVE Suricaty.

## Nastavení sondy ze Sentinelu

Od Sentinelu 2027.01.001 se sentinel-aegis 2027.01.001 může superadmin v okně Aegis, na záložce **Nastavení sondy**, změnit tři nastavení potvrzené sondy. Sonda je dostane v odpovědi na své hlášení, žádné nové spojení není potřeba.

| Nastavení | Účinek |
|---|---|
| **Domácí sítě** | nahradí seznam ze souboru sondy pro počítání zařízení; sítě ze souboru zůstávají chráněné před blokací |
| **Výjimky z blokace** | přidají se k `never_block` ze souboru, nikdy ho nenahradí |
| **Interval hlášení** | nahradí hodnotu ze souboru, 10 až 150 sekund |

Prázdné pole znamená, že platí místní soubor; **Vrátit místní nastavení** vyprázdní všechna tři. Porty, rozhraní, cesty, spojení a vypínač blokace se nastavují jen v souboru na sondě.

Sonda všechno zkontroluje znovu, ať server říká cokoli:

- jedna chybná položka odmítne celou změnu a okno ukáže důvod;
- soukromá síť může být široká jako celý její rozsah, veřejná nejvýš /16 (IPv4) nebo /32 (IPv6); nejvýš 32 domácích sítí a 100 výjimek;
- přes spojení, které neověřuje certifikát, se nepřijme nic (`verify_tls: false`, nebo prosté `http` na jiný stroj);
- `remote_settings: false` v souboru sondy odmítne všechno.

Poslední přijaté hodnoty si sonda ukládá do `/var/lib/sentinel-aegis/remote_settings.json` a použije je i po restartu, také když je Sentinel nedostupný nebo se vrátil na starší verzi. Bez Sentinelu se jich zbavíte nastavením `remote_settings: false` a znovunačtením služby.

Změny se zapisují do auditního záznamu. Tlačítko **Odebrat sondu** u jména vyřazené sondy (superadmin) ji odebere a zavře její nálezy; když se ozve znovu, čeká na potvrzení.

## Blokace

Sonda sama blokovat nemusí. Rozhoduje Sentinel a blokace proběhne tam, kde zvolíte v záložce **Blokace**:

| Kde blokovat | Jak | Kdy použít |
|---|---|---|
| **Router** (výchozí) | Sentinel požádá Sentinel Alert a ten přidá adresu na routeru MikroTik do seznamu `blocked_ips` s časovým limitem | je k dispozici router s API |
| **Most sondy** | sonda provoz zahodí sama jednou tabulkou nftables na mostu | router blokovat neumí, nebo jako druhá vrstva |
| **Obojí** | obě předchozí | největší pokrytí |

Co se blokuje:

- **Automaticky:** adresa zvenčí z veřejných seznamů reputace (Spamhaus DROP, DShield, CINS, …), už při prvním paketu, a zdroj závažného alertu (závažnost 1), který útočí navázaným spojením. Obojí lze v záložce Blokace vypnout.
- **Z Home Assistantu:** závažný alert přijde jako notifikace s akcemi *Zablokovat* / *Odblokovat* a *Analyzovat*.
- **Ručně** z okna Aegis.

Všechno, co je zablokované, s důvodem a koncem, je v [okně Blacklist](alert-router.md#okno-blacklist-v-sentinelu).

Blokace ve výchozím stavu vyprší po 30 dnech.

!!! tip "Blokace na mostu chrání jen to, co je za sondou"
    Most může zahodit jen provoz, který jím prochází. Zařízení připojené na straně routeru tím chráněné není.

### Co se nikdy neblokuje automaticky

| Ze Sentinelu se neblokuje nikdy, ani ručně | Proč |
|---|---|
| privátní a jiné neveřejné adresy | blokace by zasáhla vaši vlastní síť |
| vlastní veřejné adresy serveru, jeho výchozí brána a sítě IPv6, ve kterých je (celá /56) | Sentinel je zjistí sám |
| veřejné adresy vašich vlastních služeb: jména z `notify_internal_hosts`, `notify_ha_hosts` a z adres Alertu, dokumentace, Home Assistantu, Gitey a brány AI v nastavení | za překladem adres server svou veřejnou adresu na sobě nemá; přeloží tato jména svým DNS, nejvýš jednou za hodinu |
| veřejné DNS resolvery, které zná, a jmenné servery, které používá sám server | výpadek DNS postihne všechno |
| `trusted_proxies` | vaše reverzní proxy |
| `aegis_blocking.home_networks` | vaše další veřejné sítě; vypište je sem (CIDR). **Vaši veřejnou adresu sem napište, když ji žádné z uvedených jmen nemá** |
| `aegis_blocking.never_block` | cokoli dalšího, o co nesmíte přijít, třeba partner nebo poskytovatel |

Bez člověka Sentinel navíc nikdy nezablokuje:

- **cíl, na který se připojuje vaše zařízení**, ani u malwaru a řídicích serverů: stránka na webu umí přimět prohlížeč k požadavku na sdílenou adresu, za kterou jsou i cizí weby. Zkontrolujte hlavně to zařízení;
- **zdroj závažného alertu, který spojení doopravdy nenavázal**: adresu jednoho paketu lze podvrhnout. Výjimkou jsou adresy ze seznamů reputace, jejich pravidla reagují na první paket; seznam chráněných adres výše platí i pro ně;
- závažný útok, u kterého sonda neposlala směr a počty paketů spojení (pole `direction` a `flow`; starší sonda nebo Suricata 6);
- **adresu, kterou člověk odblokoval**, dokud ji zase někdo ručně nezablokuje;
- u závažného alertu: provoz DNS a signaturu, kterou její autor neoznačil jako major nebo critical.

Takto vynechaný závažný alert se při zapnutých nabídkách **nabídne** v Home Assistantu a rozhodne člověk. Stejně tak adresa ze seznamu reputace, se kterou mluví vaše zařízení. Nabídek odejde nejvýš 10 za hodinu, další alerty přijdou jako zpráva bez tlačítek. Adresa zablokovaná podle seznamů zprávu neposílá, je v okně Aegis. Automaticky se zablokuje nejvýš 120 adres za hodinu.

### Nastavení blokace na routeru

V Sentinelu (`/etc/sentinel/config.yaml`):

```yaml
aegis_blocking:
  alert_url: "http://127.0.0.1:5056"
  service_token: "<dlouhý náhodný řetězec>"   # stejná hodnota jako v sentinel-alert
  never_block: []                              # sítě CIDR, které nikdy neblokovat
  home_networks: []                            # vaše vlastní veřejné sítě (CIDR)
  ha_key: "<dlouhý náhodný řetězec>"          # jen pro akce z Home Assistantu
```

Když Alert běží přes HTTPS (`sentinel-alert-tls --dir /etc/sentinel-alert/tls --owner sentinel-alert`), použijte `alert_url: "https://127.0.0.1:5056"` a `verify_tls: /cesta/alert.crt` — kopii jeho certifikátu, kterou uživatel `sentinel` přečte. Reverzní proxy před Alertem je potřeba přepnout na HTTPS současně.

V Sentinel Alert (`/etc/sentinel/sentinel-alert.conf`), sekce `[mikrotik]`: `host`, SSH přístup k routeru a stejný `service_token`. Token dovoluje jen blokovat, odblokovat a vypsat blokované adresy — nic jiného na Alertu ani na routeru. V Alertu jsou blokace pro Aegis vyznačené modře se štítkem AEGIS.

## Hardware

1 Gb/s s hloubkovou kontrolou potřebuje skutečné síťové karty a dost paměti: Suricata s plnou sadou ET Open (asi 60 000 pravidel) zabere 2,5–2,8 GB RAM. **USB síťové adaptéry se nehodí** — zpoždění a ztráta paketů.

| | NanoPi R5S (referenční) | ARM deska s 8 GB | Mini PC (doporučeno nad 1 Gb/s) |
|---|---|---|---|
| CPU | RK3568, 4 × A55 | třída RK3588(S), 8 jader | Intel N100 / N150, 4 jádra |
| Síťové porty | 2 × 2,5 GbE + 1 × 1 GbE | 2 × 2,5 GbE (+1 GbE) | 3–4 × Intel 2,5 GbE |
| RAM | 4 GB — stačí s prořezanou sadou pravidel | 8 GB | 8–16 GB |
| Napájení | pasivní, ~5 W | pasivní, ~7 W | pasivní, ~10 W |

Funguje i virtuální stroj na Proxmox VE nebo VMware ESXi, pokud má hostitel dvě volné fyzické síťové karty. Postup krok za krokem pro všechny varianty je v [Nasazení Aegis](aegis-deploy.md).

## Bezpečnost sondy

Zařízení, které vidí veškerý provoz, nesmí být snadný cíl.

- **Most nemá IP adresu.** Správa jde jen přes třetí port, ideálně ve správcovské síti.
- **Jen odchozí spojení.** Démon jen posílá Sentinelu; neotevírá žádný port. Z odpovědi Sentinelu přijme jen požadavek na aktualizaci pravidel, seznam adres k blokaci na mostu a [tři nastavení](#nastaveni-sondy-ze-sentinelu), která si sama zkontroluje; cokoli jiného odmítne.
- **Uzavřená služba.** Démon běží jako uživatel `sentinel-aegis` v jednotce `Type=notify` s watchdogem (zaseknutý démon se restartuje, pravidla v nftables zůstávají), s jedinou capability (`CAP_NET_ADMIN` pro nft), čtením přes ACL jen u souborů, které potřebuje, systémem jen pro čtení a limitem paměti 300 MB.
- **Novou sondu je nutné potvrdit.** Její stroj musí být schválený agent, jinak je hlášení odmítnuto. Dokud superadmin v okně Aegis vedle jména sondy nestiskne **Potvrdit**, Sentinel si nechává jen její jméno a verzi: data a alerty zahazuje, neukládá je na později (od Sentinelu 2026.12.189). Na čekající sondu nic jiného neupozorní, po zapojení proto okno otevřete. Sondy používané už před upgradem pokračují; u nepotvrzené se data dál ukládají, ale nemůže vyvolat ani nabídnout blokaci a nedostává seznam blokovaných adres.
- **Nikdy neodpojí síť.** Ať Sentinel pošle jakýkoli seznam, démon nikdy neblokuje výchozí brány, DNS servery, vlastní adresy, server Sentinelu ani sítě z `never_block` v configu sondy. Vynechané adresy ukáže záložka **Blokace** s důvodem.

Po změně konfigurace ji `sudo systemctl reload sentinel-aegis` načte znovu (2026.12.020); soubor, který nejde použít, ponechá předchozí nastavení. Platná nastavení se při startu zapíšou do logu.

## Řešení problémů

| Příznak | Příčina | Co udělat |
|---|---|---|
| Po zapojení sondy nejde síť | most není sestavený nebo jsou prohozené porty | propojte router se switchem přímo kabelem; `bridge link` ukáže, zda jsou oba porty v `br0` |
| V nabídce Sentinelu chybí Aegis | démon nehlásí | `systemctl status sentinel-aegis`, `journalctl -u sentinel-aegis`; `sentinel-agent` na sondě musí být registrovaný (démon používá jeho token) |
| Suricata nic nehlásí | zapnuté offloady karty, nebo poslech na špatném rozhraní | `ethtool -k <port>`: GRO/LRO/TSO/GSO vypnuté; `interface: br0` v konfiguraci Suricaty |
| Zahozené pakety (`kernel_drops` > 0) | slabé CPU nebo malý buffer | větší `ring-size`, workery na samostatných jádrech, silnější hardware |
| Sonda se při aktualizaci pravidel sama restartuje | na dvě sady pravidel nestačí paměť | aktualizovat pravidla se zastavenou Suricatou (viz [Nasazení Aegis](aegis-deploy.md#pravidla-a-pamet)) |
| Ve virtuálu není žádný provoz | hypervisor zahazuje cizí MAC adresy | ESXi: povolit Promiscuous mode, MAC address changes, Forged transmits; Proxmox: vypnout firewall VM na těchto rozhraních |
| Sonda je zapojená, ale v okně nejsou data | sonda není potvrzená | superadmin stiskne **Potvrdit** v okně Aegis |
| Příliš mnoho alertů | výchozí pravidla bez vyladění | v záložce Alerty IDS ztlumit známé neškodné signatury; vypnout nepotřebné skupiny pravidel |
| Agent na sondě hlásí promiskuitní rozhraní | most poslouchá veškerý provoz záměrně | `checks.security.promisc_allowed: [br0]` v konfiguraci agenta |
