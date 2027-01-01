# Nálezy

Nález (incident, issue) je **jedna konkrétní věc, která není v pořádku**. Tahle kapitola vysvětluje, jak nález vzniká, jak ho číst a co s ním můžete dělat.

Co znamená každý druh nálezu a co s ním: [Rejstřík nálezů](finding-index.md).

![Detail nálezu, vymyšlená data](../assets/screens/issue-detail.webp)

## Odkud se nález bere

```mermaid
flowchart LR
    A["Agent na stroji<br/>(každou minutu)"] -->|stav kontrol| S
    D["Detektor v Sentinelu<br/>(čte logy)"] -->|řádek s problémem| S
    X["Alert, HW, webhooky"] -->|hlášení| S
    S{"Sentinel<br/>uložení nálezu"} -->|ignorovaný?| I["zahodit"]
    S -->|nový| N["karta + upozornění"]
    S -->|už existuje| P["jen potvrdit<br/>(čas posledního výskytu)"]
```

- **Agent** hlásí, co zjistí přímo na stroji (disky, služby, bezpečnost, aktualizace).
- **Detektor** najde problém v logu, který Sentinel čte (monitoring, tikety, logy služeb).
- Hlásí-li totéž agent i detektor, platí **agent** — duplicita se nezaloží.

## Životní cyklus

```mermaid
stateDiagram-v2
    [*] --> Aktivní: zdroj nahlásí
    Aktivní --> Aktivní: potvrzení (každý cyklus)
    Aktivní --> Vyřešený: zdroj přestane hlásit / ručně
    Aktivní --> Ignorovaný: dál nehlásit
    Vyřešený --> Aktivní: problém se vrátí
    Vyřešený --> [*]
```

Nález se **sám vyřeší**, když ho zdroj přestane hlásit (kromě druhů, které [zavírá jen člověk](../components/auto-response.md#security-findings-and-how-they-close)). Vrátí-li se během 24 hodin a už byl aspoň dvakrát vyřešený, dostane štítek **#recurring** (opakovaný).

## Jak číst kartu

```
┌─▌ KRITICKÁ  BEZPEČNOST   před 3 min · Útoky na přihlášení · web-01 ─────┐
│▌  Opakovaná neúspěšná přihlášení, nejvíc z 203.0.113.7                  │
│▌                                              trvá 2 h   ↗   ⋮          │
└─────────────────────────────────────────────────────────────────────────┘
```

| Část | Význam |
|---|---|
| **Barevný pruh vlevo** | barva závažnosti — poznáte ji i bez čtení |
| **Štítek závažnosti** | KRITICKÁ / VYSOKÁ / STŘEDNÍ / NÍZKÁ |
| **Štítek kategorie** | Bezpečnost, Root, Agenti, Infrastruktura, Údržba, Predikce, Security Center |
| **Čas a detektor** | kdy nález vznikl a co ho zjistilo (lidský název) |
| **Text** | krátký nadpis: co se stalo a čeho se to týká, v jazyce, který máte zvolený. Celý nález je v detailu |
| **trvá …** | jak dlouho problém trvá |
| **↗** | detail nálezu |
| **⋮** | nabídka akcí |

### Závažnost

| Závažnost | Kdy | Upozornění |
|---|---|---|
| 🟥 **Kritická** | znamení útoku: reverse shell, těžba kryptoměn, rootkit, účet s UID 0, SUID soubor v /tmp, proces spuštěný ze smazaného souboru | vždy hned |
| 🟧 **Vysoká** | vážná porucha nebo bezpečnostní podezření | podle vašeho nastavení |
| 🟨 **Střední** | běžná porucha — spadlá služba, plný disk | podle vašeho nastavení |
| ⬜ **Nízká** | údržba, informace | obvykle jen v denním souhrnu |

Provozní a hardwarové problémy jsou nejvýš **vysoké** — kritická je vyhrazená útokům, aby neztratila význam. Nejhorší z nich se přesto [oznamují jako kritické](notifications.md#zavady-oznamovane-jako-kriticke) a od verze 2026.12.196 se tak všude i ukazují.

### Adresy ve zprávách

Za IP adresou v textu nálezu nebo upozornění je to, co se o ní ví, třeba `192.0.2.17 (vpn-jnovak.example.com · VPN jnovak)` nebo `203.0.113.5 (veřejná · Německo · Example ISP)`:

- **jméno z DNS** (záznam PTR ověřený dopředným dotazem — jinak je označený jako nesouhlasící),
- **uživatel VPN** odvozený ze jména (`vpn-<login>.…`),
- **typ** — interní, VPN nebo veřejná; u veřejných adres i země a poskytovatel z lokální databáze GeoLite2.

U veřejných adres se jméno z DNS ve výchozím stavu nehledá (reverzní dotaz by skončil na DNS serveru, který může ovládat útočník). Stejné údaje se ukazují u připojených klientů, aktivních relací a v auditu uživatelů. Nastavení: `ip_info` v [Konfiguraci](../admin/configuration.md).

## Seznamy nálezů

V levé nabídce pod **Nálezy** najdete seznamy podle druhu (Všechny incidenty, Záznamy z Logů, Záznamy z Agentů, Security záznamy, Root záznamy, RT Tikety, Ignorované). Seznam:

- se načítá **po dávkách 50** — tlačítko *Zobrazit dalších 50* je dole;
- má **hledání** (při textovém hledání se prohledává vše najednou, i původní zpráva, kterou karta neukazuje);
- ukazuje, kolik karet ze všech prošlo filtrem (*12 z 80*);
- seskupuje karty podle stroje nebo clusteru (skupiny jdou sbalit).

V seznamu `j`/`k` volí kartu, `a` ji potvrdí a `r` ji znovu ověří (uvnitř seznamu tyto klávesy neobnovují stav ani neotevírají nástroje). Když je automatické obnovování pozastavené, říká to poznámka s tlačítkem pro obnovení.

## Akce

Na kartě je přímo ikona **komentáře** (napíšete poznámku pro kolegy, zobrazí se fialově v kartě). Ostatní je v nabídce **⋮**:

| Skupina | Akce | Co udělá |
|---|---|---|
| **Vyřešit** | Označit za vyřešené | nález zmizí ze seznamu |
| **Zjistit víc** | Žebřík zásahů, Podobné incidenty, Analyzovat s logy, Ověřit platnost, Závislosti, SSH na stroj | postup řešení od nejmírnějšího kroku, dřívější podobné případy, AI vysvětlení z logů, okamžitá kontrola, zda problém trvá |
| **Upravit** | Přidat tag, Barevný štítek | vlastní značení |
| **Přestat hlásit** | Dál nehlásit, Označit jako planý poplach, Smazat záznam | viz níže |
| **Ostatní** | Sdílet | odkaz na nález |

Akce, které mění stav, vidí jen role **admin** a **superadmin**. Vyřešení, ignorování a smazání se na nic neptá: nález hned zmizí a po dobu **8 sekund** ho vrátí **Zpět** ve zprávě.

Kde vrácení není, aplikace se napřed zeptá ve vlastním okně. Tlačítko v něm říká, co se stane, třeba *Smazat vše* nebo *Zablokovat*. **Zrušit**, Esc a tlačítko Zpět v prohlížeči znamenají ne.

!!! tip "Na telefonu"
    Kartu stačí potáhnout prstem: **doprava = vyřešit**, **doleva = ignorovat**. Jedno potažení udělá jednu věc a obojí jde 8 s vrátit.

!!! warning "Vyřešit vs. ignorovat vs. smazat"
    - **Vyřešit** — nález zmizí; pokud problém trvá, zdroj ho do minuty založí znovu.
    - **Dál nehlásit** — nález se přestane **zakládat** úplně. Sentinel si přesto pamatuje, kdy se naposledy objevil; v okně Ignorované uvidíte „stále se hlásí“ a jednou měsíčně dostanete připomínku u ignorovaných, které se pořád vracejí. Ignoraci lze v tom okně zrušit. Když jeho závažnost stoupne nad tu, kterou jste ignorovali, vrátí se sám. Zpátky ho vrátí i něco nového pod stejným nálezem: další spadlá služba, disk, jednotka systemd nebo změněný soubor. Ignorujete-li ho pak znovu, platí to pro vše, co v něm zrovna je. Ignorování ze starších verzí se první den po aktualizaci učí, co kryje, a do té doby kryje vše. Nález, který vyjmenovává věci jen v textu (kontejnery, opakované restarty služeb, úložiště záloh), se ignoruje celý.
    - **Planý poplach** — zaznamená, že hlášení bylo chybné (pomáhá ladit detektory a AI).
    - **Smazat záznam** — odstraní záznam; trvá-li problém, vznikne znovu.

### Okno AI analýzy

**Analyzovat s logy** v nabídce karty a **Rozebrat s AI** v detailu hned otevřou toto okno, vždy před ostatními:

- **Štítky** nahoře: klíč nálezu, zdroj logu (soubor logu poslaný modelu, nebo upozornění, že log nebyl k dispozici) a jak dlouho analýza trvala.
- Během čekání **průběh** s uplynulým časem — malý model může počítat i minuty.
- **Odpověď** je naformátovaná: nadpisy (i číslované oddíly jako „1. Co se stalo“), tučné písmo, kód a seznamy.
- Akce **Kopírovat** (odpověď do schránky), **Analyzovat znovu** a **Zavřít**.

Zavření okna (tlačítkem, Esc nebo tlačítkem Zpět v prohlížeči) zavře jen okno; z aplikace nikdy neodejde.

## Detail nálezu

Ikona **↗** na kartě nebo řádek v části [Co teď řešit](overview.md#co-ted-resit) otevře detail po straně. Odshora ukazuje:

1. závažnost, stroj a nález [rozebraný ke čtení](#text-nalezu);
2. **Proč to vadí** a **Co s tím** — jednu větu a několik kroků. Jsou napsané pro časté detektory, pro každé slabé místo ze [Security Center](../admin/security-center.md), útoky v síti, firewall, UPS a uzly mimo provoz a popisují druh problému, ne váš konkrétní stroj. Nález jiného detektoru je nemá;
3. tlačítka;
4. kategorii, detektor, první a poslední výskyt a počet; když je připojený Alert, i odkazy do něj pro adresy v textu;
5. u opakovaného nálezu z agenta případně **návrh trvalé úpravy konfigurace agenta**, aby se plané hlášení nevracelo;
6. časovou osu (vznik, potvrzení, komentáře, zásahy, vyřešení).

### Text nálezu

Dlouhá zpráva se ukazuje po částech, aby to důležité bylo první:

- **nadpis** na jeden řádek: co se stalo;
- **zbytek věty**, když nějaký je;
- **údaje** se jmény: kdo, kdy, kde, kolik;
- **položky**, třeba změněné soubory, s řádky, které přibyly (**+**), ubyly (**−**) nebo se změnily (**~**). *Dalších nevypsaných: 5* znamená, že ostatní stroj neposlal;
- **rada**, když ji Sentinel zná;
- **Původní zpráva**, sbalená na konci: přesně to, co stroj poslal. Text nad 8000 znaků se zkrátí a řekne to.

Sentinel rozebírá jen zprávy, které zná. Ostatní nálezy zůstanou větou. Když záleží na podrobnosti, třeba na celém otisku klíče, otevřete původní zprávu.

Nález *Nový stroj čeká na schválení* tu má tlačítko **Přejít ke schválení**.

### Tlačítka

| Tlačítko | Co udělá | Kdo |
|---|---|---|
| **Vyřešeno** | nález zmizí ze seznamu | admin |
| **Odložit** | skryje nález na 1, 4, 24 nebo 72 hodin, do rána (8:00) nebo do pondělí | admin |
| **Rozebrat s AI** | otevře [okno AI analýzy](#okno-ai-analyzy) | admin |
| **Další → Dál nehlásit** | nález se přestane zakládat | admin |
| **Další → Přidat komentář** | poznámka pro kolegy | admin, operator |
| **Další → Kopírovat odkaz** | odkaz na tento nález | všichni |
| **Další → Smazat záznam** | odstraní záznam | admin |

Vyřešení, odložení, ignorování a smazání jde 8 sekund vrátit. Víc nálezů najednou lze odložit z lišty výběru v seznamu (na 1, 4, 24 nebo 72 hodin, Sentinel 2027.01.001), s tlačítkem **Zpět**. Odložené nálezy v seznamu ukáže tlačítko *Zobraz odložené* nad ním.

**Odkaz na nález.** *Kopírovat odkaz* dá adresu, která končí `#issue/<klíč>`. Otevře detail toho nálezu, pokud ho role čtenáře smí vidět; kdo není přihlášen, nejdřív se přihlásí. Kde prohlížeč kopírování nedovolí (nešifrované HTTP), ukáže se adresa ve zprávě.

## Plánované změny

Běh ansiblu nebo údržba po sobě nechají na každém stroji nález „změnily se sledované soubory“. Od Sentinelu 2026.12.200 je [aplikace v telefonu](../components/app.md) (2026.12.012) umí potvrdit najednou. Správce vidí skupinu s přihlášeními a soubory, napíše poznámku a potvrdí; web tuto volbu nemá.

Skupina jsou dva a víc nálezů se stejnými přihlášeními přes SSH v době změn, nejvýš hodinu od sebe. Uzavřou se jen vypsané nálezy a každý jen tehdy, když se mezitím nezměnil. Nikdy se nenabídne změna, u které nikdo nebyl vidět přihlášený, klíč roota, nový účet, účet, ze kterého se stal root, a nález, který někdo převzal.

## Historie

**Analýzy a AI → Monitoring & Nástroje → záložka Historie** ukazuje vyřešené nálezy (výchozí 30 dní, volba 24 h / 7 / 30 / 90 dní, filtr podle stroje a textu). Dlaždice „Vyřešeno za 24 h“ otevře historii za 1 den.
