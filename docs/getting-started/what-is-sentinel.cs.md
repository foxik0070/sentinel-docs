# Co je Sentinel

Sentinel je **centrální dohled nad infrastrukturou**. Představte si ho jako službu na vrátnici, která má oči na každém stroji, čte všechny hlášenky a volá vám, jen když se děje něco, co opravdu potřebujete vědět.

## Jak to funguje — v jednom obrázku

```mermaid
flowchart LR
    subgraph Stroje["Vaše stroje"]
        A1["Agent<br/>na serveru 1"]
        A2["Agent<br/>na serveru 2"]
        L["Logy a měření<br/>(sběr, monitoring)"]
    end
    subgraph S["Sentinel"]
        P["Příjem dat"]
        D["Detektory<br/>(čtou logy)"]
        N["Nálezy<br/>(incidenty)"]
        T["Predikce<br/>a trendy"]
        AI["AI asistent"]
    end
    U1["📱 Telefon<br/>(aplikace, Home Assistant)"]
    U2["✉️ E-mail"]
    U3["💻 Webové rozhraní"]
    A1 -- "každou minutu" --> P
    A2 --> P
    L --> D
    P --> N
    D --> N
    P --> T
    N --> U1
    N --> U2
    N --> U3
    T --> U3
    AI --> U3
```

1. **Agenti** běží na každém sledovaném stroji. Každou minutu zkontrolují disky, služby, přihlášení, bezpečnost, teploty a desítky dalších věcí a pošlou výsledek Sentinelu.
2. **Detektory** v Sentinelu čtou logy z dalších zdrojů (monitoring, tiketový systém, logy služeb) a hledají v nich problémy.
3. Z obojího vznikají **nálezy** — každý nález je jedna konkrétní věc („na serveru X je plný disk“), se **závažností** a **kategorií**.
4. Sentinel z nálezů posílá **upozornění** jen tomu, kdo je chce, a jen v tu chvíli, kdy dávají smysl. Ostatní posbírá do **denního souhrnu**.
5. Z dlouhodobých dat počítá **predikce** — co se brzy pokazí (disk se zaplní za 9 dní, SSD dosluhuje).

## Co Sentinel umí

| Oblast | Co dělá |
|---|---|
| **Dohled nad stroji** | disky, paměť, služby, teploty, aktualizace, restarty, síť, zálohy, opotřebení disků |
| **Bezpečnost** | přihlášení roota, neúspěšná přihlášení, podezřelé procesy, změny důležitých souborů, nové síťové porty, útoky |
| **Srozumitelnost** | každý nález česky nebo anglicky, s vysvětlením a doporučeným krokem |
| **Upozornění** | telefon (aplikace Sentinel, Home Assistant, ntfy), e-mail, Teams; každý si nastaví, co a kdy mu chodí |
| **Predikce** | odhad, kdy dojde místo, kdy se opotřebí disk, co se mění proti minulému týdnu |
| **AI asistent** | chat nad aktuálním stavem — „co se v noci změnilo?“, „proč je tenhle server pomalý?“ |
| **Automatická reakce** | volitelně zablokuje útočníka nebo ukončí nepovolený proces (výchozí jen nanečisto) |

## Z čeho se Sentinel skládá

```mermaid
flowchart TB
    S["<b>Sentinel</b><br/>jádro: příjem dat, nálezy, upozornění, webové rozhraní, AI"]
    AG["<b>Agent</b><br/>na každém stroji"]
    AL["<b>Alert</b><br/>bezpečnostní dashboard sítě"]
    CO["<b>Konzole</b><br/>terminálový klient"]
    PL["<b>Detektory</b><br/>balíčky s pravidly pro logy"]
    DO["<b>Dokumentace</b><br/>tento návod"]
    AG --> S
    AL --> S
    PL --> S
    CO --> S
    DO --> S
```

Každá část se instaluje vlastním balíčkem (`.deb` nebo `.rpm`) a aktualizuje se nezávisle. Podrobnosti najdete v kapitole **Komponenty**.

!!! note "Kde Sentinel běží"
    Sentinel je jedna služba na jednom serveru (webové rozhraní na portu 5050). Agenti se k němu připojují sami — dokud nezapnete [zásahy přes SSH](../components/auto-response.md#autonomie-serveru), Sentinel se na stroje nepřipojuje, takže nepotřebuje žádná hesla ani klíče k vašim serverům.

## Další krok

Pokračujte na [První kroky](first-steps.md) — přihlášení a orientace v rozhraní. Cestu jednoho problému Sentinelem popisuje stránka [Jak to funguje](how-it-works.md).
