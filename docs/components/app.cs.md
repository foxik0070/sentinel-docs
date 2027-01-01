# Aplikace Sentinel (Android)

![app](../assets/visuals/app.webp)

**Sentinel App** je klient Sentinelu pro Android; v telefonu má tento název a jako ikonu robota z obrázku. Slouží k řešení nálezů mimo počítač: upozornění řekne, co se stalo, nález řekne, proč to vadí a co s tím, a pár klepnutí to vyřídí. Slova a barvy jsou stejné jako na webu, v češtině i angličtině.

Stránka popisuje verzi **2026.12.015**, o [hodinkách](#hodinky) verzi **2026.12.018**. Funguje se Sentinelem **2026.12.196** nebo novějším; [správa](#sprava) podepsaná telefonem potřebuje **2026.12.204**.

## Jak to funguje

```mermaid
flowchart LR
    subgraph Telefon
        UI["Aplikace"]
    end
    UI -->|"v síti nebo přes VPN:<br/>všechno"| S["Sentinel"]
    S -->|"zašifrovaná upozornění"| N["sentinel-notify"]
    N -->|"kdekoli,<br/>bez VPN"| UI
```

- **V síti Sentinelu nebo přes VPN** umí aplikace všechno, co nabízí: nálezy, blokace, schválení, údržbu, dotazy na AI.
- **Jinde** chodí jen upozornění přes vaši vlastní [službu upozornění](notify.md), jakmile [telefon spárujete](#sparovani-telefonu). Číst pak můžete, měnit ne.
- **Zpátky do Sentinelu o vás nejde nic**: ani jestli upozornění přišlo, ani jestli jste ho otevřeli.

## Co potřebujete

- Android 8 nebo novější.
- Účet v Sentinelu. Viewer může číst; ke změnám je potřeba role admin nebo superadmin. Tyto dvě role dostávají [upozornění](../user/notifications.md) na nálezy; od Sentinelu 2026.12.198 si telefon spáruje i operátor a viewer, ale jen pro zprávy od lidí.
- Pro upozornění mimo síť službu [sentinel-notify](notify.md), kterou nastaví správce.

## Instalace

Aplikace není v Google Play. Od verze 2026.12.008 je u každého [vydání na GitHubu](https://github.com/foxik0070/sentinel-app/releases) podepsané APK; stejný soubor je v repozitáři balíčků `repo.foxik-iot.cz`.

1. Stáhněte `sentinel-app-<verze>.apk`.
2. Ověřte, kdo ho podepsal (níže).
3. Soubor v telefonu otevřete a povolte **instalaci neznámých aplikací** pro aplikaci, ze které ho otevíráte.
4. Až se Android zeptá, povolte oznámení.

**Podpis ověřte** na počítači před první instalací. `apksigner` je součást nástrojů Android SDK (build tools):

```bash
apksigner verify --print-certs sentinel-app-<verze>.apk
```

Na řádku *certificate SHA-256 digest* musí být přesně:

```text
e69926a26fa1cba76fee7965d65afa226cb1551898020c6d50cf5591233a7f9b
```

Když se liší, soubor neinstalujte. Aktualizace se instaluje přes starou verzi a Android sám odmítne tu, která je podepsaná jiným klíčem.

Od verze 2026.12.011 aplikace novější verzi nabídne sama: po spuštění si přečte repozitář balíčků, ověří SHA-256 staženého souboru a předá ho Androidu, který se před instalací zeptá. O telefonu se nic neposílá; vypíná se ve **Více → Vzhled a jazyk**.

!!! warning "Měli jste verzi starší než 2026.12.008"
    Nová aplikace má jiné jméno balíčku (`cz.foxikiot.sentinel`), Android ji proto nainstaluje **vedle** staré. V nové se přihlaste a [spárujte telefon](#sparovani-telefonu), starou pak odeberte. Nic se nepřenáší.

### Hodinky s Wear OS { #hodinky }

Na hodinkách (od verze 2026.12.018) je **dlaždice**, **komplikace** a malá **aplikace**, kterou otevře klepnutí na jednu z nich. Aplikace ukazuje počty za každý Sentinel, poslední kritické nálezy, službu dne a vaši příští, útoky a blokace Alertu s glóbem zdrojových zemí a stroje offline. Z hodinek se nedá nic měnit.

Hodinky dostávají všechno z telefonu přes Wearable Data Layer: žádnou adresu, jméno uživatele, heslo ani klíč. V telefonu se v **Více → Hodinky** volí Sentinely, oddíly a jejich pořadí, zavibrování na nový kritický nález s tichými hodinami a to, zda se posílají jména a texty; se zapnutým zámkem aplikace se neposílají, dokud to nedovolíte. Co hodinky ukazují, přečte každý vedle vás. Odhlášení to z hodinek smaže.

Čísla starší než 45 minut se ukážou jako pomlčka. Sentinel bez aktuálních čísel je vyjmenovaný a nic pak není zelené.

Potřeba jsou dva soubory ze složky [`apk-watch/`](https://repo.foxik-iot.cz/sentinel/apk-watch/latest.json) repozitáře balíčků (`https://repo.foxik-iot.cz/sentinel/apk-watch/<soubor>`):

| Soubor | Kam |
|---|---|
| `sentinel-app-watch-<verze>.apk` | do telefonu **místo** běžného sestavení (stejná aplikace i klíč, data zůstanou) |
| `sentinel-watch-<verze>.apk` | do hodinek (Wear OS 3 nebo novější) |

Knihovnu od Googlu (Play services, Wearable Data Layer) obsahuje jen sestavení s hodinkami a potřebuje v telefonu služby Google Play. Data jdou přes Bluetooth, bez něj přes servery Googlu, šifrovaná mezi konci.

Aplikace do hodinek se instaluje přes `adb` po Wi-Fi, počítač a hodinky v jedné síti:

1. Na hodinkách: Nastavení → Systém → Informace, sedmkrát klepnout na **Číslo sestavení**; pak Nastavení → Možnosti pro vývojáře → **Ladění ADB** a **Bezdrátové ladění** → **Spárovat nové zařízení**.
2. `adb pair <adresa>:<port pro párování>` a opsat kód, který hodinky ukazují.
3. `adb connect <adresa>:<port>` (port ze stránky Bezdrátové ladění, ne ten pro párování), potom `adb -s <adresa>:<port> install -r sentinel-watch-<verze>.apk`.
4. Jednou dovolit hodinkové aplikaci instalovat vlastní aktualizace: `adb -s <adresa>:<port> shell appops set cz.foxikiot.sentinel REQUEST_INSTALL_PACKAGES allow`.
5. Vypnout bezdrátové ladění. V telefonu otevřít Sentinel, potom přidat dlaždici (na ciferníku potáhnout → **+**) a komplikaci (úprava ciferníku).

**Aktualizace.** Telefonu se sestavením s hodinkami se nabízí jen to; ruční instalace běžného APK přes něj posílání ukončí. Hodinkovou aplikaci aktualizuje telefon: po startu aplikace, je-li zapnutá kontrola aktualizací, a tlačítkem **Aktualizovat teď** ve **Více → Hodinky**. Hodinky nainstalují jen balíček stejného jména, podepsaný stejným klíčem a vyšší verze. Bez dotazu to chce Android 12 nebo novější a krok 4; bez kroku 4 aktualizace čeká a hodinková aplikace to řekne.

Čísla obnovuje zhruba každou půlhodinu služba aplikace na pozadí (zapnutá upozornění) a otevření aplikace.

### Vlastní sestavení

Potřebujete Flutter 3.38 nebo novější a vlastní podpisový klíč: složku se souborem `sentinel-app.p12` (klíč pod aliasem `sentinel-app`) a souborem `passphrase`. Bez klíče se vydání nesestaví.

```bash
git clone https://github.com/foxik0070/sentinel-app
cd sentinel-app
flutter pub get
SENTINEL_SIGNING=/cesta/ke/klici flutter build apk --release --target-platform android-arm,android-arm64
# výsledek: build/app/outputs/flutter-apk/app-release.apk
```

Aplikaci podepsanou vaším klíčem nejde aktualizovat tou zveřejněnou ani naopak: před změnou tu první odeberte. `flutter run` nahraje do připojeného telefonu ladicí sestavení; nainstaluje se vedle zveřejněné aplikace.

### Přihlášení

1. Vyplňte **název** (třeba *Domov*), **adresu** (`https://sentinel.example.org`), **uživatelské jméno** a **heslo**.
2. Když má Sentinel vlastní certifikát, aplikace ukáže jeho otisk. Porovnejte ho se serverem a potvrďte. Od té doby přijme jen tento certifikát; když se změní, řekne to a zeptá se znovu.
3. Klepněte na **Přihlásit**.

- **Účet s dvoufázovým ověřením** musí použít **Přihlásit se klíčem**. [Klíč API](../admin/access.md#api-klice) vytvoříte na webu; ke změnám potřebuje rozsah `write`.
- **S přihlášením jen klíčem** nejde v aplikaci měnit vlastní cesty upozornění: Sentinel k tomu chce jméno a heslo. Rozvrh v telefonu funguje.
- **Superadminovi** si aplikace vytvoří klíč s rozsahem `write` pro tento telefon sama. Ostatní účty se přihlašují jménem a heslem.
- S nešifrovaným `http://` jde heslo po síti čitelně. Aplikace vás varuje; používejte ho jen v síti, které věříte.
- **Další Sentinel** přidáte ve **Více → Přidat Sentinel**. Přihlášení, klíče, certifikáty a uložená data má každý zvlášť.
- **Jiná adresa nebo jiné jméno** je pro aplikaci jiný Sentinel: uložené nálezy, upozornění a párování toho dosavadního se z telefonu smažou. Aplikace to předem řekne.

### Spárování telefonu

1. V Sentinelu na webu otevřete **Moje notifikace → Aplikace v telefonu → Přidat telefon**. Ukáže se QR kód.
2. V aplikaci otevřete **Více → Upozornění a rozvrh** a v části *Upozornění bez VPN* klepněte na **Spárovat telefon**. Kód naskenujte.
3. Aplikace řekne, který Sentinel chce posílat upozornění a přes jakou službu. Potvrďte to.
4. Porovnejte **otisk** v telefonu a na webu. Když je stejný, potvrďte ho **napřed v aplikaci, pak na webu**. Když se liší, párování zrušte. Bez potvrzení za 30 minut skončí.
5. Na webu zvolte v tabulce [Kudy to chodí](../user/notifications.md#2-kudy-to-chodi), co má do aplikace chodit.

Bez fotoaparátu, nebo když máte web otevřený ve stejném telefonu, udělejte snímek obrazovky s kódem a zvolte **Načíst z obrázku**. Aplikace si obrázek nenechává; po spárování ho smažte. Starší párování platí, dokud nové v aplikaci nepotvrdíte. Každý Sentinel se páruje zvlášť. **Zrušit párování** je na stejném místě; telefon, který už nemáte, odpojíte na webu v *Moje notifikace*.

!!! tip "Baterie"
    Android může spojení uspat a upozornění pak přijdou pozdě. Aplikace ukáže radu, která vede na správné místo: vypněte pro ni úsporu baterie. Její trvalé oznámení je potřeba, drží spojení otevřené. Viz [Co běží na pozadí](#co-bezi-na-pozadi).

### Přidat displej

**Více → Přidat displej** naskenuje QR kód nového [Sentinel Dashboardu](dashboard.md); vyberte Sentinel a potvrďte otiskem. Displej dostane klíč, který smí jen číst obrazovku. Aplikace 2026.12.014 a Sentinel Commander 2026.12.203 nebo novější, správce bez omezení.

## Každodenní použití

### Připojeno, nebo jen upozornění { #rezimy }

Tečka se slovem v záhlaví každé hlavní obrazovky říká, jak je aplikace připojená. S více Sentinely ukazuje nejvážnější stav, řádek pod ní řekne, kterého se týká, a přepínač Sentinelů ukazuje stav každého z nich. Klepnutí stav vysvětlí a nabídne, co s ním.

| Režim | Kdy | Co funguje |
|---|---|---|
| **Připojeno** | Sentinel odpovídá | všechno |
| **Jen upozornění** | na Sentinel se nedá připojit, na službu upozornění ano | čtení toho, co je uložené v telefonu; nová upozornění chodí |
| **Bez spojení** | neodpovídá nic | čtení posledního uloženého stavu |
| **Zamčeno** | přihlášení je uložené a platí, jen tento Sentinel ještě nikdo neodemkl | odemkněte ho otiskem nebo heslem |
| **Přihlášení neplatí** | Sentinel odmítl uložené přihlášení | přihlaste se znovu |
| **Certifikát nesedí** | certifikát není ten, který jste potvrdili | než ho potvrdíte, porovnejte jeho otisk |

Co kde funguje:

| | V síti Sentinelu nebo přes VPN | Jinde, spárovaný telefon | Jinde, nespárovaný |
|---|---|---|---|
| Nová upozornění, i kritická | ano | ano | ne |
| Čtení nálezů | všechny | ty, které přišly, a poslední uložený stav | poslední uložený stav |
| Vyřešit, ignorovat, odložit, blokovat, schválit, údržba | ano | ne | ne |
| Alert, Security Center, záznamy, dotazy na AI | ano | ne | ne |
| Rozvrh, vlastní připomínky | ano | ano | ano |

### Záložky

| Záložka | Co v ní najdete |
|---|---|
| **Nálezy** | všechny aktivní nálezy, nejzávažnější první, s filtry podle závažnosti a hledáním. Stejný problém na více strojích je jeden řádek; kritické nálezy se nikdy nespojují. Řádek nahoře říká, kolik návrhů čeká na schválení. |
| **Bezpečnost** | co čeká na rozhodnutí, adresy zablokované samy za 24 hodin, [Security Center](../admin/security-center.md), zneužívané zranitelnosti, čekající aktualizace; nástroje: prověřit adresu, Blacklist, Aegis |
| **Alert** | glóbus a čísla [Sentinel Alertu](alert.md), viz [níže](#zalozka-alert) |
| **Stroje** | stroje a jejich nálezy; stránka stroje ukazuje jeho stav, nejplnější disk, aktualizace, zranitelnosti a historii |
| **Více** | hledání obrazovky nebo stroje, dotazy na AI, upozornění a rozvrh, připomínky, kdo má [službu](../admin/duty.md), zámek, vzhled a jazyk, Sentinely, přehledy a všechny ostatní obrazovky |

### Víc Sentinelů

Přepínač v záhlaví zvolí jeden Sentinel, nebo *Vše*. Ve *Vše* nese každý řádek jméno svého Sentinelu na jeho barvě a seznam končí řádkem o těch, které neodpovídají. Obrazovka zůstává u Sentinelu, pro který se otevřela, a každá otázka před změnou ho jmenuje.

**Služby.** Když má Sentinel nastavené služby dne, je ve **Více** řádek s tím, kdo má službu teď. Klepnutí otevře **Služby**: měsíc den po dni, s vyznačeným dneškem a vašimi dny. Když tabulku nejde přečíst, aplikace řekne, z kdy údaje jsou.

**Všechny obrazovky** ve **Více** mají také události a zařízení v síti, zranitelnosti podle CVE, hledání v záznamech, bezpečnostní log, zásahy, které agenti udělali sami, přihlášení roota podle osoby a stav AI. Knihovny, které aplikace používá, a jejich licence jsou ve **Vzhled a jazyk → Licence**.

### Záložka Alert

Nahoře je glóbus s útoky a tři čísla: útoky dnes, za poslední hodinu a včera. Pod ním je panel; vytažením nahoru zvětšíte seznam, stažením dolů glóbus. Glóbus jde také zvětšit na celou obrazovku. Klepnutí na adresu otevře, co se o ní ví. Panel má až čtyři části; *Past* a *Zařízení* tam jsou, jen když je Alert má:

| Část | Co ukazuje |
|---|---|
| **Živě** | útočníci za posledních 24 hodin, jak přicházejí, a kdo z nich je zablokovaný |
| **Statistiky** | dnešek proti včerejšku ve stejnou dobu, poslední hodina, útoky za 30 dní, země a sítě za 7 dní |
| **Past** | jestli [past](alert.md) funguje, neobvykle dlouho mlčí, má nedoručené události nebo je vypnutá; kam útočníci zkoušeli za 24 hodin a co psali za 7 dní |
| **Zařízení** | zařízení v síti Alertu, kolik jich je připojeno a která jsou nová |

Všechno jde přes Sentinel. Telefon nemá do Alertu žádné heslo a nic v něm změnit nemůže. Je potřeba Alert 2026.12.090 nebo novější a správce ho musí [připojit](alert.md#globus-a-cisla-pro-telefon). Telefon se musí dostat na adresu Alertu a věřit jeho certifikátu, jinak se glóbus neukáže; čísla fungují i bez něj. Účty, které vidí jen některé stroje, Alert otevřít nemohou.

### Widget

Widget na plochu ukazuje dvě čísla za všechny vaše Sentinely dohromady: **kritické nálezy** a **stroje bez spojení**, s časem, kdy platila. Jména neukazuje. Stroj, který smí být vypnutý, se nepočítá.

Čísla se načítají, dokud běží aplikace nebo její služba na pozadí: po každém upozornění, jinak nejvýš jednou za 30 minut. Mimo síť Sentinelu zůstanou poslední čísla; stará zešednou.

### Řešení nálezu

- **Vyřešit** a **Ignorovat** jsou v každém řádku; pár sekund je **Vrátit** vezme zpět, stejně jako odložení. Podržením řádku jich vyberete víc. Hromadně jde vyřešit jen to, co je vidět.
- Klepnutím na řádek otevřete **detail**: proč to vadí, co s tím, údaje a položky jako [na webu](../user/findings.md#text-nalezu), sbalený původní text a časová osa.
- V detailu jde nález také odložit, převzít (na webu *potvrdit*), okomentovat, označit štítkem, přiřadit sobě, změnit mu závažnost, označit ho za planý poplach, prověřit adresu nebo se zeptat AI.
- Znaky, které nejsou vidět nebo obracejí pořadí textu, se píšou jako jejich číslo, třeba v příkazu, který čeká na schválení.

Každá změna blokací, schválení a údržby chce otisk prstu nebo PIN telefonu, i když je aplikace odemčená. Telefon bez zámku obrazovky tyto změny udělat nemůže. Když během změny vypadne spojení, aplikace řekne, jestli se provedla, neprovedla, nebo že to máte zkontrolovat.

Chat jen odpovídá na dotazy. Příkazy fungují jen na webu.

### Upozornění a rozvrh

Ve **Více → Upozornění a rozvrh** určíte pro každý Sentinel zvlášť, kdy smí telefon zvonit. Nastavení zůstává v telefonu; tiché hodiny z *Moje notifikace* pro aplikaci neplatí.

| Nastavení | Význam |
|---|---|
| **Týden** | hodiny pro každý den, i přes půlnoc. Zkratky: *Po–pá 8–16*, *Pořád*, *Nikdy* |
| **Kalendář a výjimky** | den nebo více dní jako *Volno*, *Pohotovost* (zvoní celý den) nebo *Vlastní hodiny*, s poznámkou. Výjimka má přednost před týdnem. České svátky se mohou počítat jako volno |
| **Mimo hodiny** | *Kritické projdou, ostatní tiše*, nebo *Vše tiše*. Tiché zprávy se uloží a na začátku dalších hodin přijde souhrn |
| **Připomenout neotevřený kritický nález** | po 15 minutách (nebo 5, 30, 60, nebo vůbec), nejvýš třikrát |
| **Použít stejně pro ostatní** | zkopíruje nastavení k ostatním Sentinelům |

- Když máte [službu](../admin/duty.md) na úrovni L2, kritické nálezy zvoní vždy, i při *Vše tiše*. Dny vaší služby jsou v kalendáři.
- **Kudy to chodí** je stejná tabulka jako na webu a platí pro vás všude. Nová cesta se zapíná jen na webu.
- **Co je vidět na zamčeném telefonu, určuje Android.** Když skrývá citlivý obsah, je tam jen závažnost a název Sentinelu. Když v něm povolíte zobrazovat veškerý obsah, **přečte text na zamčené obrazovce kdokoli**; žádná aplikace tomu nezabrání.
- **Zvuk** každé závažnosti se nastavuje v systémovém nastavení Androidu; aplikace vás tam dovede.
- **Červený řádek** hlásí *kritická upozornění nezazvoní*, když by Android nechal telefon potichu: upozornění aplikace, Sentinelu nebo ta kritická jsou vypnutá, nemají zvuk, nebo je telefon v režimu Nerušit bez výjimky pro ně. **Nastavení Androidu** v něm vede na správné místo.
- **Kritická zpráva, kterou Android nechal bez zvuku, se neztratí.** Až bude zvuk zpátky, jednou zazvoní, pokud jste ji mezitím neotevřeli. V tichých hodinách rozvrhu počká na jejich konec.
- **Jeden nález má jedno oznámení.** Připomínka ho nahradí. Když byl telefon vypnutý, řekne jeden řádek, kolik kritických nálezů čeká.
- Vlastní **připomínky** (jednou, denně, ve vybraných dnech, měsíčně) zazvoní vždy, i bez sítě. *Připomenout později* udělá totéž s nálezem.

Bez spárování jsou další dvě možnosti, obě jen v síti Sentinelu nebo přes VPN: **Hlásit kritické nálezy**, dokud je aplikace spuštěná, a **Přímé spojení na pozadí**, které drží spojení i při zavřené aplikaci.

Každý Sentinel jde **uspat** (jeho oznámení → Uspat upozornění) na čas, nebo dokud ho nezapnete; *Kritické pouštět* je ve výchozím stavu vypnuté.

### Co běží na pozadí

- **Jedna služba** s jedním spojením pro každý Sentinel, který má upozornění zapnutá. Její trvalé oznámení je vidět pořád.
- **Nedrží telefon vzhůru.** Jen kolem zprávy nebo pokusu o spojení ho nechá vzhůru, nejvýš 30 sekund.
- **Zkontroluje se každých 15 minut** a po každé změně sítě a znovu se spustí, když ji Android ukončí.
- **Když aplikaci v nastavení Androidu vynuceně zastavíte**, neběží nic, dokud ji znovu neotevřete. Nepřijde žádné upozornění, ani kritické. Aplikace pak řekne *Upozornění neběžela* a od kdy do kdy; co přišlo mezitím, je v **Nálezech**.

Aplikace chce čtyři oprávnění: oznámení, běh bez úspory baterie, přesné budíky (připomínky včas) a fotoaparát (jen na párovací kód).

### Zámek

S **Více → Zámek a otisk** chce aplikace otisk prstu nebo PIN telefonu při spuštění a po **5 minutách** mimo ni. Od Androidu 13 také skryje obsah v přehledu spuštěných aplikací. I vypnutí zámku chce otisk. Dokud je aplikace zamčená, nejde změnit adresu Sentinelu ani potvrdit změněný certifikát.

Každá změna blokací, schválení a údržby chce otisk nebo PIN i bez zámku. Hesla a klíče jsou v úložišti klíčů Androidu.

!!! warning "Ztracený telefon"
    Na webu telefon odpojte v *Moje notifikace*, smažte jeho klíč v **Správa → Nastavení → REST API klíče** (sám skončí po 90 dnech bez prodloužení, server 2026.12.198), a pokud jste se přihlašovali heslem, změňte ho.

### Správa z telefonu { #sprava }

Verze 2026.12.015. Tohle potvrzuje [klíč telefonu](../admin/access.md#klic-telefonu), který otevře váš otisk; první taková akce telefon zaregistruje jménem, heslem a kódem.

| Kde | Co |
|---|---|
| **Stroje** | stroje čekající na schválení jsou nahoře s tlačítky **Schválit** a **Zamítnout** (superadmin) |
| Stránka stroje | **Smí být vypnutý**, **Odebrat stroj** |
| **Více → Můj účet a zařízení** | vaše relace na webu a API klíče (zrušení, nikdy vytvoření), spárované telefony (zkouška, odebrání), zálohy a **Zálohovat nyní**, nástěnné displeje (nastavení a odebrání) |
| **Moje upozornění** | zkušební upozornění |

Nově také, s obvyklým přihlášením: rozbor nálezu od AI (jen ke čtení, uloží se jako komentář), incidenty, plánované údržby, runbooky, potlačení pravidla IDS (zrušit jde jen na webu), skupina, poznámka a dostupnost stroje, přijetí rizika v Security Center, vypnutí a zapnutí tichých hodin, RT tikety, dokumentace a restart služby s varováním.

### Jen na webu { #supports }

Nastavení serveru, uživatelé, klíče SSH, vytváření klíčů API, povolené příkazy, prompty, pluginy, detekční vzory a obnova či stažení záloh. Webové rozhraní funguje i v telefonu.

### Novinky 2026.12.010

Seznam nálezů si pamatuje filtry, hledání a řazení (závažnost, nejnovější, stroj) a umí skrýt převzaté a odložené. *Vybrat* a *Vybrat vše* dovolí vyřešit, ignorovat, odložit nebo převzít více nálezů najednou. Údržba stroje nebo skupiny trvá 30 minut, 1 hodinu, 4 hodiny nebo do rána. Staré stránky Bezpečnost a Stroje se načtou znovu a řeknou, z kdy jsou.

## Řešení potíží

| Co vidíte | Příčina | Co s tím |
|---|---|---|
| *Přihlášení selhalo* | špatné jméno, heslo nebo klíč, nebo je zapnuté dvoufázové ověření | s dvoufázovým ověřením použijte **Přihlásit se klíčem** |
| Kód se při párování odmítne | platí 10 minut a jen jednou | nechte si na webu ukázat nový |
| *Čeká na potvrzení na webu* | otisk nebyl potvrzen v Sentinelu | potvrďte ho v *Moje notifikace* |
| Upozornění chodí pozdě | Android aplikaci uspal | vypněte pro ni úsporu baterie |
| Telefon je spárovaný a nic nechodí | kategorie nejde do aplikace, nebo je podle rozvrhu ticho | *Kudy to chodí*, *Kdy upozorňovat*; **Poslat test** na webu |
| *Sentinel se neozývá* | ten Sentinel přestal dávat službě vědět, že žije, nebo správce cestu vypnul | zkontrolujte server a jeho cestu na internet |
| *Párování skončilo* | telefon byl odpojen, nebo účet přišel o roli admin | spárujte ho znovu |
| *Kritická upozornění nezazvoní* | v Androidu jsou vypnutá nebo potichu, nebo je telefon v režimu Nerušit | **Nastavení Androidu** v červeném řádku |
| *Upozornění neběžela* | aplikace byla vynuceně zastavena, nebo Android službu nenechal běžet | podívejte se do **Nálezů**; aplikaci nezastavujte a vypněte pro ni úsporu baterie |
| *Upozornění nechodí* | telefon nemůže použít uložené přihlášení nebo párování; zkouší to znovu každých 15 minut | když to trvá, přihlaste se a telefon znovu spárujte |
| *Telefon má vypnuté zvonění* | zvonění je vypnuté v Androidu | zapněte ho; do té doby nezazvoní ani kritická |
| *Fotoaparát není povolený nebo chybí* | oprávnění bylo odmítnuto, nebo telefon fotoaparát nemá | povolte fotoaparát v nastavení Androidu, nebo použijte **Načíst z obrázku** |
| *Zamčeno* | tento Sentinel od spuštění aplikace nikdo neodemkl | odemkněte ho; neznamená to špatné přihlášení |
| *K vašemu nastavení je potřeba jméno a heslo* | jste přihlášeni jen klíčem | přihlaste se jménem a heslem, nebo cesty změňte na webu |
| *Android neumí přečíst uložené přihlášení* | úložiště klíčů Androidu klíč ztratilo, třeba po obnově telefonu | přihlaste se a telefon znovu spárujte |
| *K tomuto Sentinelu není připojený Alert* | Alert není v Sentinelu nastavený | řekněte to [správci](alert.md#globus-a-cisla-pro-telefon) |
| *Odmítnuté zprávy* | zprávy, které neprošly kontrolou podpisu, zařízení nebo platnosti | zkontrolujte čas v telefonu a na serveru; když se to opakuje, řekněte to správci |
| *Neprovedeno: Sentinel není dosažitelný* | jste mimo jeho síť | připojte se k VPN |
