# Přehled

Přehled je první obrazovka po přihlášení. Odpovídá na otázku **„je všechno v pořádku, a když ne, co mám teď řešit?“** — bez klikání.

![Přehled s vymyšlenými daty](../assets/screens/dashboard.webp)

## Záhlaví

| Prvek | Co dělá |
|---|---|
| **Název instance** | odkaz na repozitář projektu |
| **V provozu** (první odznak) | zelené *V provozu*, když server, agenti i ostatní části odpovídají. Jinak řekne, co je špatně: *Spojení přerušeno*, jména strojů, které neodpovídají nebo čekají na schválení, *Overwatch se nehlásí*, *Síťová sonda se nehlásí*, *MQTT odpojeno*, nebo *Potíže* a jejich počet. Kliknutí otevře okno dané části; při více potížích najednou, nebo když žádné nejsou, otevře **Provoz**. |
| **Kritické** | počet kritických nálezů, nebo *Nic kritického*. Kliknutí je otevře. |
| **Nepřečtené** / **Události** | centrum událostí: poslední upozornění, denní AI přehled a rozbalovací seznam *Změny za 24 h* (otevřené a zavřené nálezy, nové a ztichlé stroje). Odznak počítá nepřečtené aktivní nálezy s vysokou a kritickou závažností; když žádný není, stojí na něm *Události*. |
| **Provoz** | stav jednotlivých částí, viz níže |
| **Služba** | kdo má službu a do kdy, viz [níže](#kdo-ma-sluzbu); jen když ji správce nastavil |
| **Hledání (Ctrl+K)** | paleta příkazů — hosty, nálezy, akce, stránky dokumentace |
| **Uživatelská nabídka** | jen osobní nastavení: *Moje notifikace*, druhý faktor (2FA), vzhled, režim, jazyk, upozornění v prohlížeči, zvuk alertu (u posledních čtyř je vidět stav) a odhlášení |

Do šířky 1300 px se odznaky přesunou do druhého řádku. Na úzkém telefonu mají text jen první dva odznaky, ostatní ukazují ikonu.

### Provoz {#stav-casti}

Jedna dlaždice pro každou běžící věc se stavem slovy; co nefunguje, je první. Dlaždice otevírá své okno; části, které vaše instalace nemá, se neukazují.

| Dlaždice | Co ukazuje |
|---|---|
| **Připojení a server** | stav spojení (s časem prohlížeče) a na druhém řádku připojené uživatele |
| **Agenti a zařízení** | agenti připojení, bez spojení nebo čekající na schválení |
| **AI a znalostní báze** | [okno AI](../admin/ai.md#okno-ai), čekající dotazy; na druhém řádku AI uživatelé na strojích |
| **Servery a clustery** | co hlásí Overwatch |
| **Síťová sonda** | [Aegis](../components/aegis.md#v-sentinelu) |
| **MQTT** | připojeno či ne (admin) |

Počty nálezů jsou v levé nabídce; podržením myši nebo dlouhým stiskem kanálu se ukáže náhled.

## Zprávy

Obálka v záhlaví otevře [Zprávy](messages.md) mezi lidmi: společný kanál, soukromé konverzace a diskuse u nálezů. Číslo říká, kolik jich je nepřečtených.

## Kdo má službu

Když to správce [nastavil](../admin/duty.md), horní lišta říká, kdo má službu a do kdy; mimo hodiny služby ukazuje další. V telefonu je tam jen ikona. Kliknutím na ni nebo volbou **Služby** v menu otevřete celý měsíc: zvýrazněný je dnešek a vaše dny, šipkami se mění měsíc. Služby se plánují v tabulce Google, otevře ji **Plánovat v tabulce**. Změna se tu projeví do hodiny.

Ve službě na úrovni L2 dostáváte kritické nálezy bez ohledu na vlastní nastavení a na jejím začátku jednu zprávu o těch, které jsou ještě otevřené (správce to mohl nastavit jinak). Potřebujete aspoň jednu cestu v [Moje notifikace](notifications.md).

## Levá nabídka

| Položka | Co v ní je |
|---|---|
| **Přehled**, **AI chat** | dvě hlavní obrazovky; příště se otevře ta, kterou jste použili naposledy |
| **Služby** | měsíc služeb; jen když jsou nastavené |
| **Nálezy** | všechny incidenty, záznamy z logů a z agentů, security, root, RT tikety, ignorované |
| **Bezpečnost** | [Security Center](../admin/security-center.md), [Zranitelnosti](../admin/vulnerabilities.md), [Blacklist](../components/alert-router.md#okno-blacklist-v-sentinelu), Aegis, ke schválení, forenzní analýza, AI uživatelé |
| **Stroje** | [zařízení](agents.md), infrastruktura, LOG viewer, skupiny logů, dashboard |
| **Analýzy a AI** | akce a AI návrhy, autonomie, predikce a trendy, monitoring a nástroje, report |
| **Správa** | role, lokální účty, nastavení, integrace, displeje, [zálohy a retence](../admin/backups.md), [deník akcí](../admin/audit.md), info o serveru |

Otevřená je vždy jen jedna skupina. **Dokumentace** (a **Otevřít Alert**, když je nastaveno) je dole v nabídce. Mezi 851 a 1199 px je z nabídky pruh ikon, který se po otevření skupiny rozšíří.

Čísla vpravo jsou počty aktivních nálezů ; u *Zařízení* jsou to připojená zařízení ze všech, bez těch, která čekají na schválení. Číslo u *AI chat* počítá nové zprávy. Vidíte jen položky, které vaše role smí používat. Viewer bez vlastních [oprávnění](../admin/permissions.md) nabídku nemá: záložky **Přehled** a **Chat** jsou nad hlavní plochou a seznamy nálezů otevře z **Provozu**.

Na telefonu je dole lišta (Chat, Incidenty, Agenti, Nabídka); **Nabídka** otevře tuto nabídku. Záložky **Přehled** a **Chat** jsou nad hlavní plochou.

## Dlaždice

```mermaid
flowchart LR
    D1["Kritické"] --> O1["seznam kritických"]
    D2["Bezpečnost"] --> O2["bezpečnostní nálezy"]
    D3["Kritické RT tikety"] --> O3["seznam tiketů"]
    D4["Agenti bez spojení"] --> O4["tabulka agentů<br/>(filtr Bez spojení)"]
    D6["Zásahy autonomie 24 h"] --> O6["okno Autonomie"]
    D5["Vyřešeno za 24 h"] --> O5["historie za 1 den"]
```

*Kritické* a *Bezpečnost* uvádějí i počet nových za 24 hodin, *Agenti bez spojení* jména strojů. Dlaždice pro RT tikety a autonomii se ukazují jen tam, kde se používají.

!!! info "Proč dlaždice ukazuje 0, i když vidím nálezy?"
    Každý nález patří **právě do jedné** skupiny (tikety RT, root, bezpečnost, agenti, infrastruktura). Kritický tiket RT se proto nepočítá do dlaždice Kritické, ale do Kritické RT tikety. Tak se čísla nikdy nesčítají dvakrát.

## Co teď řešit

Když se některý stroj zaregistroval sám, je nahoře pruh **Čeká na schválení** s jeho jménem. Superadmin v něm má tlačítko **Schválit**, viz [Stroj čeká na schválení](../admin/agents.md#stroj-ceka-na-schvaleni).

Nejvýš osm nálezů, nejzávažnější první a mezi stejně závažnými nejstarší. Potvrzené, odložené a ignorované nálezy ani RT tikety tu nejsou.

- **Filtry:** *Vše*, *Bezpečnost* (i s přihlášeními roota), *Provoz* (všechno ostatní) a *Jen nové* (posledních 24 hodin).
- **Vyřešit** nález zavře; 8 sekund to jde vrátit.
- **Odložit** ho skryje na 1, 4, 24 nebo 72 hodin, do rána (8:00) nebo do pondělí; i to jde vrátit.
- **Detail**, nebo kliknutí kamkoli do řádku, otevře [detail nálezu](findings.md#detail-nalezu).
- **Zobrazit všechny nálezy** pod seznamem otevře všechny.

*Vyřešit* a *Odložit* vidí role **admin** a **superadmin**.

## Souhrn

Tlačítko **Souhrn** ukáže nebo skryje spodní část; volba se pamatuje. Na telefonu je zpočátku skrytá.

- **Hostů s nálezy** — tři nejvíc zasažené stroje; kliknutím otevřete úplnou tabulku *Hosty × kategorie*. Buňka ukazuje nejvyšší závažnost toho stroje v té kategorii; kliknutí otevře nálezy tohoto stroje s touto závažností a kategorií.
- **Nová hlášení za 24 h** — sloupce po hodinách. Najetím myší uvidíte přesný počet.
- **Od poslední návštěvy** — kolik nálezů přibylo a kolik se vyřešilo od vašeho posledního otevření. Kliknutím zobrazíte seznam.

Přehled se obnovuje sám každou minutu.

## Karta hostu

Kliknutím na jméno stroje (kdekoli v aplikaci) otevřete **kartu hostu**: verze agenta, systém, poslední hlášení, aktivní nálezy, grafy metrik a predikce.
