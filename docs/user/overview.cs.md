# Přehled

Přehled je první obrazovka po přihlášení. Odpovídá na otázku **„je všechno v pořádku, a když ne, co mám teď řešit?“** — bez klikání.

![Přehled s vymyšlenými daty](../assets/screens/dashboard.webp)

## Záhlaví

| Prvek | Co dělá |
|---|---|
| **Název instance** | odkaz na repozitář projektu |
| **V provozu** (první odznak) | zelené *V provozu*, když server, agenti i ostatní části odpovídají. Jinak řekne, co je špatně: *Spojení přerušeno*, jména strojů, které neodpovídají nebo čekají na schválení, *Overwatch se nehlásí*, *Síťová sonda se nehlásí*, *MQTT odpojeno*, nebo *Potíže* a jejich počet. Kliknutí otevře okno dané části; při více potížích najednou, nebo když žádné nejsou, otevře **Stav částí**. |
| **Kritické** | počet kritických nálezů, nebo *Nic kritického*. Kliknutí je otevře. |
| **Nepřečtené** / **Události** | centrum událostí: poslední upozornění, denní AI přehled a rozbalovací seznam *Změny za 24 h* (otevřené a zavřené nálezy, nové a ztichlé stroje). Odznak počítá nepřečtené aktivní nálezy s vysokou a kritickou závažností; když žádný není, stojí na něm *Události*. |
| **Stav částí** | stav jednotlivých částí, viz níže |
| **Služba** | kdo má službu a do kdy, viz [níže](#kdo-ma-sluzbu); jen když ji správce nastavil |
| **Hledání (Ctrl+K)** | paleta příkazů — hosty, nálezy, akce, stránky dokumentace |
| **Uživatelská nabídka** | správa rolí, nastavení a *Integrace* (admin), *Moje notifikace* (admin), vzhled a motiv, jazyk, upozornění v prohlížeči, zvuk alertu, odhlášení; pro roli viewer i tato dokumentace |

Do šířky 1300 px se odznaky přesunou do druhého řádku. Na úzkém telefonu mají text jen první dva odznaky, ostatní ukazují ikonu.

### Stav částí

Každá část má jeden řádek a ten otevře její okno. Části, které vaše instalace nemá, se neukazují.

| Řádek | Co otevře |
|---|---|
| **Připojení a server** | stav spojení a serveru |
| **Připojení uživatelé** | kdo je připojený |
| **Agenti a zařízení** | okno zařízení: agenti, Overwatch, uzly Alert, spolupracovníci |
| **AI a znalostní báze** | [okno AI](../admin/ai.md#okno-ai); v řádku je vidět počet čekajících dotazů |
| **Overwatch: servery a clustery** | infrastrukturní servery a clustery |
| **Aegis: síťová sonda** | [okno Aegis](../components/aegis.md#v-sentinelu) |
| **AI uživatelé** | kdo na strojích používá jaký AI nástroj (admin) |
| **Nálezy: bezpečnost / z agentů / z logů**, **Root přihlášení**, **RT tikety** | seznam těchto nálezů. Když na čísle podržíte myš, uvidíte pět nejzávažnějších. |
| **Čas prohlížeče** | jen ukazuje čas |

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
| **Bezpečnost** | [Security Center](../admin/security-center.md), [Zranitelnosti](../admin/vulnerabilities.md), [Blacklist](../components/alert-router.md#okno-blacklist-v-sentinelu), Aegis, reakce čekající na schválení, Root Audit, audit a forenzní analýza, AI uživatelé |
| **Stroje** | agenti, infrastruktura, info o serveru, dashboard, logy |
| **Automatizace a AI** | akce a AI návrhy, autonomie, predikce a trendy |
| **Nástroje** | monitoring a nástroje, report, [zálohy a retence](../admin/backups.md), [audit](../admin/audit.md), **Dokumentace** |

Čísla vpravo jsou počty aktivních nálezů ; u *Správy Agentů* jsou to připojená zařízení ze všech, bez těch, která čekají na schválení. Číslo u *AI chat* počítá nové zprávy. Vidíte jen položky, které vaše role smí používat. Viewer bez vlastních [oprávnění](../admin/permissions.md) nabídku nemá: záložky **Přehled** a **Chat** jsou nad hlavní plochou a seznamy nálezů otevře ze **Stavu částí**.

Na telefonu je dole lišta (Chat, Incidenty, Agenti, Nástroje); **Nástroje** otevřou tuto nabídku. Záložky **Přehled** a **Chat** jsou nad hlavní plochou.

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
