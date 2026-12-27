# Nálezy

Nález (incident, issue) je **jedna konkrétní věc, která není v pořádku**. Tahle kapitola vysvětluje, jak nález vzniká, jak ho číst a co s ním můžete dělat.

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
    Aktivní --> Ignorovaný: ignorovat natrvalo
    Vyřešený --> Aktivní: problém se vrátí
    Vyřešený --> [*]
```

Nález se **sám vyřeší**, když ho zdroj přestane hlásit (kromě druhů, které [zavírá jen člověk](../components/auto-response.md#security-findings-and-how-they-close)). Vrátí-li se během 24 hodin a už byl aspoň dvakrát vyřešený, dostane štítek **#recurring** (opakovaný).

## Jak číst kartu

```
┌─▌ KRITICKÁ  BEZPEČNOST   před 3 min · Útoky na přihlášení · web-01 ─────┐
│▌  Z adresy 203.0.113.7 přišlo 48 neúspěšných přihlášení za 5 minut.     │
│▌  Doporučení: zkontrolujte, zda adresa není zablokovaná.                │
│▌                                              trvá 2 h   ↗   ⋮          │
└─────────────────────────────────────────────────────────────────────────┘
```

| Část | Význam |
|---|---|
| **Barevný pruh vlevo** | barva závažnosti — poznáte ji i bez čtení |
| **Štítek závažnosti** | KRITICKÁ / VYSOKÁ / STŘEDNÍ / NÍZKÁ |
| **Štítek kategorie** | Bezpečnost, Root, Agenti, Infrastruktura, Údržba, Predikce, Security Center |
| **Čas a detektor** | kdy nález vznikl a co ho zjistilo (lidský název) |
| **Text** | celá zpráva srozumitelnou větou, v jazyce, který máte zvolený |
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

Provozní a hardwarové problémy jsou nejvýš **vysoké** — kritická je vyhrazená útokům, aby neztratila význam. Nejhorší z nich se přesto [oznamují jako kritické](notifications.md#zavady-oznamovane-jako-kriticke).

### Adresy ve zprávách

Za IP adresou v textu nálezu nebo upozornění je to, co se o ní ví, třeba `10.0.3.17 (vpn-jnovak.example.com · VPN jnovak)` nebo `203.0.113.5 (veřejná · Německo · Example ISP)`:

- **jméno z DNS** (záznam PTR ověřený dopředným dotazem — jinak je označený jako nesouhlasící),
- **uživatel VPN** odvozený ze jména (`vpn-<login>.…`),
- **typ** — interní, VPN nebo veřejná; u veřejných adres i země a poskytovatel z lokální databáze GeoLite2.

U veřejných adres se jméno z DNS ve výchozím stavu nehledá (reverzní dotaz by skončil na DNS serveru, který může ovládat útočník). Stejné údaje se ukazují u připojených klientů, aktivních relací a v auditu uživatelů. Nastavení: `ip_info` v [Konfiguraci](../admin/configuration.md).

## Seznamy nálezů

V levé nabídce pod **Incidenty** najdete seznamy podle druhu (Všechny incidenty, Záznamy z logů, Záznamy z agentů, Security, Root, RT tikety, Ignorované). Seznam:

- se načítá **po dávkách 50** — tlačítko „Načíst další“ je dole;
- má **hledání** (při textovém hledání se prohledává vše najednou);
- ukazuje „Zobrazeno X z Y“;
- seskupuje karty podle stroje nebo clusteru (skupiny jdou sbalit).

## Akce

Na kartě je přímo ikona **komentáře** (napíšete poznámku pro kolegy, zobrazí se fialově v kartě). Ostatní je v nabídce **⋮**:

| Skupina | Akce | Co udělá |
|---|---|---|
| **Vyřešit** | Označit za vyřešené | nález zmizí ze seznamu |
| **Zjistit víc** | Žebřík zásahů, Podobné incidenty, Analyzovat s logy, Ověřit platnost, Závislosti, SSH na stroj | postup řešení od nejmírnějšího kroku, dřívější podobné případy, AI vysvětlení z logů, okamžitá kontrola, zda problém trvá |
| **Upravit** | Přidat tag, Barevný štítek | vlastní značení |
| **Přestat hlásit** | Ignorovat natrvalo, Označit jako planý poplach, Smazat záznam | viz níže |
| **Ostatní** | Sdílet | odkaz na nález |

Akce, které mění stav, vidí jen role **admin** a **superadmin**. Vyřešení, ignorování a smazání se provede hned bez potvrzovacího okna — dole se ale objeví lišta **Zpět** a po **8 sekund** jde akci vrátit.

!!! tip "Na telefonu"
    Kartu stačí potáhnout prstem: **doprava = vyřešit**, **doleva = ignorovat**. I tady jde 8 s vrátit.

!!! warning "Vyřešit vs. ignorovat vs. smazat"
    - **Vyřešit** — nález zmizí; pokud problém trvá, zdroj ho do minuty založí znovu.
    - **Ignorovat natrvalo** — nález se přestane **zakládat** úplně. Sentinel si přesto pamatuje, kdy se naposledy objevil; v okně Ignorované uvidíte „stále se hlásí“ a jednou měsíčně dostanete připomínku u ignorovaných, které se pořád vracejí. Ignoraci lze v tom okně zrušit.
    - **Planý poplach** — zaznamená, že hlášení bylo chybné (pomáhá ladit detektory a AI).
    - **Smazat záznam** — odstraní záznam; trvá-li problém, vznikne znovu.

### Okno AI analýzy

**Analyzovat s logy** hned otevře okno, vždy před ostatními:

- **Štítky** nahoře: klíč nálezu, zdroj logu (soubor logu poslaný modelu, nebo upozornění, že log nebyl k dispozici) a jak dlouho analýza trvala.
- Během čekání **průběh** s uplynulým časem — malý model může počítat i minuty.
- **Odpověď** je naformátovaná: nadpisy (i číslované oddíly jako „1. Co se stalo“), tučné písmo, kód a seznamy.
- Akce **Kopírovat** (odpověď do schránky), **Analyzovat znovu** a **Zavřít**.

Zavření okna (tlačítkem, Esc nebo tlačítkem Zpět v prohlížeči) zavře jen okno; z aplikace nikdy neodejde.

## Detail nálezu

Detail ukazuje časovou osu (vznik, potvrzení, komentáře, změny stavu), původní řádek ze zdroje, AI vysvětlení a doporučení. Pro opakované nálezy z agenta může nabídnout **návrh trvalé úpravy konfigurace agenta**, aby se plané hlášení nevracelo.

## Historie

**Nástroje → Monitoring & Nástroje → záložka Historie** ukazuje vyřešené nálezy (výchozí 30 dní, volba 24 h / 7 / 30 / 90 dní, filtr podle stroje a textu). Dlaždice „Vyřešeno za 24 h“ otevře historii za 1 den.
