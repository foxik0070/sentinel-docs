# První kroky

Tenhle návod vás za deset minut provede vším, co potřebujete pro běžnou práci. Nic nemusíte instalovat — stačí prohlížeč.

## 1. Přihlášení

1. Otevřete adresu Sentinelu, kterou vám dal správce (například `https://sentinel.example.com:5050`).
2. Přihlaste se svým firemním účtem (LDAP) nebo účtem, který vám založil správce.
3. Pokud máte zapnuté dvoufázové ověření, zadejte kód z aplikace v telefonu.

!!! note "Co uvidíte, záleží na roli"
    | Role | Co smí |
    |---|---|
    | **viewer** | jen číst — přehled, nálezy, grafy |
    | **admin** | navíc řešit nálezy, schvalovat akce, nastavit si upozornění |
    | **superadmin** | navíc spravovat uživatele, nastavení a vidět přihlášení roota |

## 2. Orientace na obrazovce

```mermaid
flowchart TB
    H["<b>Záhlaví</b> — co je v provozu · kritické nálezy · události · Stav částí · hledání (Ctrl+K) · uživatelská nabídka"]
    subgraph Telo[" "]
        direction LR
        M["<b>Levá nabídka</b><br/>Přehled · AI chat · Nálezy · Bezpečnost · Stroje · Automatizace a AI · Nástroje"]
        subgraph Hlavni["Hlavní plocha"]
            T1["<b>Přehled</b><br/>dlaždice, co teď řešit, souhrn"]
            T2["<b>AI chat</b><br/>AI asistent"]
        end
    end
    H --> Telo
```

- **Záhlaví** říká, jestli je všechno v provozu a kolik nálezů je kritických. **Stav částí** otevře stav jednotlivých částí. Kliknutím na odznak zjistíte víc.
- **Levá nabídka** vede na seznamy nálezů, bezpečnostní přehledy, stroje a nástroje a ukazuje počty nálezů (na telefonu ji otevřou **Nástroje** v liště dole). Tato dokumentace je v **Nástroje → Dokumentace**; v roli viewer, která nabídku nemá, je v uživatelské nabídce.
- **Přehled** je výchozí obrazovka — stav na první pohled.
- **AI chat** je asistent, kterému můžete psát otázky o stavu infrastruktury.

!!! tip "Rychlé hledání"
    Stiskněte **Ctrl+K** (na Macu ⌘K) a začněte psát — host, nález, akci nebo stránku dokumentace. Šipkami vyberete, Enterem otevřete.

## 3. Přečtěte si přehled

V **Přehledu** vidíte dlaždice:

| Dlaždice | Co znamená | Kliknutí |
|---|---|---|
| **Kritické** | počet kritických nálezů (znamení útoku nebo vážné poruchy) | otevře je |
| **Bezpečnost** | bezpečnostní nálezy | otevře je |
| **Kritické RT tikety (po SLA)** | tikety po termínu (jen kde je zapojený tiketový systém) | seznam tiketů |
| **Agenti bez spojení** | kolik strojů se přestalo hlásit | tabulka agentů s filtrem Bez spojení |
| **Vyřešeno za 24 h** | co se samo nebo ručně vyřešilo | historie |

Pod dlaždicemi je **Co teď řešit**: nejzávažnější nálezy, každý s tlačítky **Vyřešit**, **Odložit** a **Detail**. Pod ním je v části **Souhrn** přehled nejvíc zasažených strojů, graf nových hlášení po hodinách a co se změnilo od poslední návštěvy.

Podrobně v kapitole [Přehled](../user/overview.md).

## 4. Otevřete první nález

1. Klikněte na řádek v části **Co teď řešit**: otevře se jeho detail. Všechny nálezy jsou v levé nabídce pod **Nálezy → Všechny incidenty**.
2. V seznamu je každý nález **karta**. Vlevo nahoře je barevný štítek **závažnosti**, vedle **kategorie**, pak čas a detektor.

    | Štítek | Význam |
    |---|---|
    | 🟥 **KRITICKÁ** | znamení útoku (reverse shell, podvržený účet…) — řešit hned |
    | 🟧 **VYSOKÁ** | vážná věc — řešit dnes |
    | 🟨 **STŘEDNÍ** | běžná porucha — podívat se |
    | ⬜ **NÍZKÁ** | údržba, informace — stačí v denním souhrnu |

3. Text karty říká, **co se stalo a co s tím** — například „Disk /var na web-01 je zaplněný na 91 %“.
4. Ikonou **↗** otevřete detail: proč to vadí, co s tím, tlačítka **Vyřešeno** a **Odložit** a časovou osu. Ikonou **⋮** najdete akce: vyřešit, zjistit víc, upravit, přestat hlásit.

Podrobně v kapitole [Nálezy](../user/findings.md).

## 5. Nastavte si upozornění

Bez nastavení vám nic nechodí na telefon ani do e-mailu.

1. V záhlaví otevřete uživatelskou nabídku → **Moje notifikace**.
2. Nastavte cestu: [aplikaci v telefonu](../components/app.md#sparovani-telefonu), **Home Assistant** (adresa a ID webhooku), **e-mail** nebo [jinou](../user/notifications.md#1-cesty). Tlačítko **Poslat test** pošle zprávu; ověřte, že dorazila.
3. Když máte zapnuté obojí, vyberte v tabulce **Kudy to chodí** u každé kategorie hlavní cestu a zálohu.
4. V okně **Co mi chodí** zvolte kategorie, potom minimální závažnost.
5. Uložte.

Podrobně v kapitole [Upozornění](../user/notifications.md).

!!! success "Hotovo"
    Teď umíte číst přehled, otevřít nález a dostávat upozornění. Zbytek dokumentace jde do hloubky — vracejte se k ní, když budete něco potřebovat.

## Kam dál

- [Nálezy — vše o kartách a akcích](../user/findings.md)
- [Upozornění — co, kdy a kam](../user/notifications.md)
- [Predikce a trendy](../user/predictions.md)
- [Slovníček pojmů](glossary.md)
