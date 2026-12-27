# Přehled

Přehled je první obrazovka po přihlášení. Odpovídá na otázku **„je všechno v pořádku, a když ne, kde?“** — bez klikání.

## Horní lišta

| Prvek | Co dělá |
|---|---|
| **Název instance** | odkaz na repozitář projektu |
| **Počty nálezů** | barevná čísla podle druhu (kritické, bezpečnost, agenti, infrastruktura, RT). Kliknutí otevře seznam právě těchto nálezů — číslo v liště a počet v okně se vždy shodují. |
| **Hledání (Ctrl+K)** | paleta příkazů — hosty, nálezy, akce, stránky dokumentace |
| **AI** | jedno okno pro AI: přehled modelu a AI brány, nastavení backendu, fronta dotazů a znalostní báze; počet čekajících dotazů je vidět na tlačítku (admin) |
| **Centrum událostí** (schránka) | poslední upozornění, denní AI přehled a rozbalovací seznam *Změny za 24 h* (otevřené a zavřené nálezy, nové a ztichlé stroje); nepřečtené se počítají na ikoně |
| **Zvonek** (vedle stavu Online) | otevře Notifikace & Integrace — vaše osobní upozornění |
| **Kniha** | tato dokumentace |
| **Uživatelská nabídka** | správa rolí, nastavení (admin), vzhled a motiv, jazyk, upozornění v prohlížeči, zvuk alertu, odhlášení |

Pod šířkou 1300 px se stav přesune do druhého řádku; na telefonu je navigace dole.

## Záložky Přehled a Chat

Hlavní plocha má dvě záložky. **Přehled** se obnovuje sám každých pár sekund, **Chat** je samostatný a při obnově přehledu neposkakuje. Poslední vybraná záložka se pamatuje.

## Dlaždice

```mermaid
flowchart LR
    D1["Kritické"] --> O1["seznam kritických"]
    D2["Bezpečnost"] --> O2["bezpečnostní nálezy"]
    D3["Kritické RT tikety"] --> O3["tikety po termínu"]
    D4["Agenti offline"] --> O4["tabulka agentů<br/>(filtr offline)"]
    D5["Vyřešeno za 24 h"] --> O5["historie za 1 den"]
```

!!! info "Proč dlaždice ukazuje 0, i když vidím nálezy?"
    Každý nález patří **právě do jedné** skupiny (tikety RT, root, bezpečnost, agenti, infrastruktura). Kritický tiket RT se proto nepočítá do dlaždice Kritické, ale do Kritické RT tikety. Tak se čísla nikdy nesčítají dvakrát.

## Od poslední návštěvy

Jeden řádek: kolik nálezů přibylo a kolik se vyřešilo od vašeho posledního otevření. Kliknutím zobrazíte seznam.

## Hosty × kategorie

Stručně tři nejvíc zasažené stroje; kliknutím otevřete úplnou tabulku stroj × kategorie s počty. Číslo v buňce otevře nálezy toho stroje v té kategorii.

## Graf nových hlášení

Sloupce po hodinách za posledních 24 hodin. Najetím myší uvidíte přesný počet.

## Karta hostu

Kliknutím na jméno stroje (kdekoli v aplikaci) otevřete **kartu hostu**: verze agenta, systém, poslední hlášení, aktivní nálezy, grafy metrik a predikce.
