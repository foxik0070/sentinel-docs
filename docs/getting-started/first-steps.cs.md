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
    H["<b>Horní lišta</b> — název instance · počty nálezů podle druhu · hledání (Ctrl+K) · centrum událostí · dokumentace · uživatelská nabídka"]
    subgraph Telo[" "]
        direction LR
        M["<b>Levá nabídka</b><br/>Incidenty · Bezpečnost · Infrastruktura · Automatizace a AI · Nástroje"]
        subgraph Hlavni["Hlavní plocha"]
            T1["Záložka <b>Přehled</b><br/>dlaždice, trend, souhrny"]
            T2["Záložka <b>Chat</b><br/>AI asistent"]
        end
    end
    H --> Telo
```

- **Horní lišta** ukazuje počty aktivních nálezů. Kliknutím na číslo otevřete seznam těch nálezů.
- **Levá nabídka** vede na seznamy nálezů, bezpečnostní přehledy, agenty a nástroje (na telefonu je dole jako lišta).
- **Přehled** je výchozí záložka — souhrn stavu na jedné obrazovce.
- **Chat** je AI asistent, kterému můžete psát otázky o stavu infrastruktury.

!!! tip "Rychlé hledání"
    Stiskněte **Ctrl+K** (na Macu ⌘K) a začněte psát — host, nález, akci nebo stránku dokumentace. Šipkami vyberete, Enterem otevřete.

## 3. Přečtěte si přehled

Na záložce **Přehled** vidíte dlaždice:

| Dlaždice | Co znamená | Kliknutí |
|---|---|---|
| **Kritické** | počet kritických nálezů (znamení útoku nebo vážné poruchy) | otevře je |
| **Bezpečnost** | bezpečnostní nálezy | otevře je |
| **Kritické RT tikety** | tikety po termínu (jen kde je zapojený tiketový systém) | seznam tiketů |
| **Agenti offline** | kolik strojů se přestalo hlásit | tabulka agentů s filtrem offline |
| **Vyřešeno za 24 h** | co se samo nebo ručně vyřešilo | historie |
| **Nová hlášení za 24 h** | graf po hodinách | — |

Pod dlaždicemi jsou dva řádky: **Od poslední návštěvy** (co přibylo, co se vyřešilo) a **Hosty × kategorie** (kde je nejhůř). Kliknutím otevřete podrobnosti.

## 4. Otevřete první nález

1. Klikněte na **Incidenty → Všechny incidenty** v levé nabídce (nebo na číslo v horní liště).
2. Každý nález je **karta**. Vlevo nahoře je barevný štítek **závažnosti**, vedle **kategorie**, pak čas a detektor.

    | Štítek | Význam |
    |---|---|
    | 🟥 **KRITICKÁ** | znamení útoku (reverse shell, podvržený účet…) — řešit hned |
    | 🟧 **VYSOKÁ** | vážná věc — řešit dnes |
    | 🟨 **STŘEDNÍ** | běžná porucha — podívat se |
    | ⬜ **NÍZKÁ** | údržba, informace — stačí v denním souhrnu |

3. Text karty říká, **co se stalo a co s tím** — například „Disk /var na web-01 je zaplněný na 91 %“.
4. Ikonou **↗** otevřete detail (časová osa, komentáře, doporučení). Ikonou **⋮** najdete akce: vyřešit, zjistit víc, upravit, přestat hlásit.

Podrobně v kapitole [Nálezy](../user/findings.md).

## 5. Nastavte si upozornění

Bez nastavení vám nic nechodí na telefon ani do e-mailu.

1. Klikněte na **zvonek** v horní liště (vedle stavu Online) → záložka **Moje notifikace**.
2. Vyplňte cíl: **Home Assistant** (adresa a ID webhooku) nebo **e-mail**. Tlačítkem **Test** ověříte, že zpráva dorazí.
3. V části **Co mi chodí** zvolte kategorie a minimální závažnost.
4. Uložte.

Podrobně v kapitole [Upozornění](../user/notifications.md).

!!! success "Hotovo"
    Teď umíte číst přehled, otevřít nález a dostávat upozornění. Zbytek dokumentace jde do hloubky — vracejte se k ní, když budete něco potřebovat.

## Kam dál

- [Nálezy — vše o kartách a akcích](../user/findings.md)
- [Upozornění — co, kdy a kam](../user/notifications.md)
- [Predikce a trendy](../user/predictions.md)
- [Slovníček pojmů](glossary.md)
