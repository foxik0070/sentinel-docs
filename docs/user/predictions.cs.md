# Predikce a trendy

Predikce odpovídají na otázku **„co se pokazí, když nic neuděláme?“** Nehlásí, co je rozbité teď (to dělají nálezy), ale co se blíží.

## Odkud se data berou

```mermaid
flowchart LR
    A["Agenti<br/>disk, SMART, ECC, teplota"] -->|každý cyklus| T["telemetrie<br/>(2 dny)"]
    T -->|jednou denně| HW["denní souhrn HW<br/>(180 dní)"]
    S["Senzory infrastruktury<br/>(detektory)"] -->|jednou denně| MD["denní souhrn metrik<br/>(365 dní)"]
    HW --> P["výpočet predikce"]
    MD --> P
    P --> O["okno Predikce a trendy"]
    P -->|něco se blíží| I["nález v kategorii Predikce<br/>(výchozí: denní souhrn)"]
```

Krátkodobá telemetrie se drží jen 2 dny, proto si Sentinel každý den uloží souhrn (minimum, průměr, maximum) — z něj se počítá dlouhodobý trend.

## Okno Predikce a trendy

Otevřete ho z levé nabídky (**Automatizace a AI → Predikce & Trendy**). Nahoře vyberete **zdroj** (Hardware agentů / Senzory infrastruktury), **stroj** a **horizont** (7, 30, 90 nebo 365 dní).

### Co nastane

Seznam věcí, které se podle trendu stanou v rámci horizontu:

| Předpověď | Příklad |
|---|---|
| Disk se zaplní | „/var na db01 se zaplní za 9 dní“ |
| Konec životnosti SSD | „SSD na web-02 dosáhne 100 % opotřebení za 40 dní“ |
| Přibývající vadné sektory | „Na /dev/sda přibylo 6 realokovaných sektorů za 7 dní“ |
| Přibývající chyby paměti (ECC) | „Opravitelné chyby ECC rostou“ |
| Senzor opustí běžný rozsah | „Hodnota se blíží hranici běžného rozsahu“ |

Předpověď zaplnění disku vychází z denního průměru a posledního měření (ne z denního maxima) a potřebuje skutečný trend: hned po úklidu žádná není.

Každá položka má **závažnost**, **jistotu** (nízká / střední / vysoká — podle toho, kolik dní dat je k dispozici) a malý graf.

### Co se mění

Metriky, které se oproti minulému týdnu výrazně posunuly, i když zatím nic nehrozí. Stabilní metriky se jen sečtou do jednoho řádku („42 metrik na 12 strojích je stabilních“).

### Detail stroje

Kliknutím na stroj otevřete grafy za **7, 30 nebo 180 dní**. Čárkovaná čára je odhad dalšího vývoje.

!!! note "Nová instalace"
    Spolehlivé předpovědi potřebují aspoň týden denních souhrnů. Do té doby okno ukazuje, kolik dní dat se už sesbíralo.

## Upozornění na predikce

Když predikce zjistí, že se něco blíží, založí **nález v kategorii Predikce**. Výchozí je, že přijde v **denním souhrnu** — můžete si ji přepnout na okamžité upozornění v [nastavení upozornění](notifications.md).
