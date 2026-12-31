# Komponenty

Sentinel není jeden program, ale skupina spolupracujících částí. **Povinný je jen Sentinel** (server). Ostatní přidáte podle toho, co chcete hlídat.

## Mapa

```mermaid
flowchart LR
    subgraph Stroje["Sledované stroje"]
        AG["Agent"]
    end
    LOG[("logy")]
    subgraph Sit["Síť"]
        AL["Alert<br/>(útoky, blokace)"]
        AE["Aegis<br/>(síťová sonda)"]
    end
    S["<b>Sentinel</b><br/>nálezy · predikce · AI · upozornění"]
    DET["Detektory<br/>(pluginy)"]
    AG -->|HTTPS| S
    AG -.->|oddělená síť| PX["Sentinel Proxy"] -.-> S
    LOG --> DET --> S
    AE -->|HTTPS| S
    AL -->|HTTPS| S
    S --> GW["AI brána"]
    S --> UI["Webové UI"]
    S --> APP["Aplikace (Android)"]
    S -->|šifrovaně| NS["sentinel-notify"] --> APP
    S --> CON["Konzole (TUI)"]
    S --> HW["HW robot (RPi)"]
    S --> DB["Nástěnný displej"]
    S --> BC["Beacon (lišta)"]
    S --> NOT["Upozornění<br/>Home Assistant · e-mail<br/>ntfy · Teams · webhook"]
```

## Přehled

| Komponenta | Co dělá | Kde běží | Nutná? |
|---|---|---|---|
| [Agent](agent.md) | každou minutu zkontroluje stroj a pošle výsledek | každý sledovaný stroj | doporučená |
| [Automatická reakce](auto-response.md) | volitelné zásahy agenta a Sentinelu (blokace, ukončení procesu) | agent / Sentinel | ne (výchozí nanečisto) |
| [Detektory a pluginy](plugins.md) | čtou logy a hledají v nich problémy | server Sentinelu | podle zdrojů |
| [Overwatch](https://github.com/foxik0070/sentinel-overwatch) | hlásič postavený na kódu agenta, jen čte; potřebuje balíček `sentinel-agent` | infrastrukturní servery, kde nesmí běžet služba agenta | ne |
| [Alert](alert.md) | bezpečnostní dashboard sítě — útoky, blokace, honeypot | libovolný stroj | ne |
| [Aegis](aegis.md) | síťová sonda (IDS) — vidí i zařízení bez agenta | malá deska, mini PC nebo VM mezi routerem a switchem | ne |
| [Konzole](console.md) | ovládání Sentinelu z terminálu | počítač správce | ne |
| [Aplikace](app.md) | klient pro Android: nálezy, upozornění, pohotovost | telefon | ne |
| [Dashboard](dashboard.md) | nástěnný displej jednoho nebo více Sentinelů jen pro čtení | Raspberry Pi nebo malý server | ne |
| [Beacon](beacon.md) | ikona v liště a oznámení na počítači; zatím nevydán | počítač s Windows nebo Linuxem | ne |
| [Služba upozornění](notify.md) | nosí šifrovaná upozornění do aplikace bez VPN | vlastní kontejner dostupný z internetu | ne |
| [Sentinel Proxy](proxy.md) | předává hlášení agentů z oddělené sítě; ve vývoji, veřejný balíček zatím není | stroj nebo kontejner, který vidí do obou sítí | ne |
| [HW robot](hw.md) | robot s Raspberry Pi: stav světlem, očima, zvukem a vibrací | Raspberry Pi | ne |
| [AI Autofix](autofix.md) | AI návrhy oprav se schválením člověkem | server Sentinelu | ne |
| [AI brána](ai-gateway.md) | jeden OpenAI koncový bod před modely — výběr backendu, záložní cesta, fronta | server Sentinelu (nebo jiný stroj) | doporučeno s AI |

Sběrač [Overhealth](overhealth.md) a balíček `sentinel-plugins` skončily.

## Jak putuje informace

```mermaid
sequenceDiagram
    participant Z as Zdroj (agent / detektor / alert)
    participant S as Sentinel
    participant U as Vy
    Z->>S: hlášení (stav, zpráva, závažnost)
    S->>S: ignorovaný? duplicita? už existuje?
    S->>S: uložit nález, přeložit do srozumitelné věty
    S-->>U: upozornění (podle vašich filtrů)
    U->>S: otevřete kartu, vyřešíte / ignorujete
    Z->>S: problém zmizel → nález se vyřeší sám
```

!!! tip "S čím začít"
    1. **Sentinel** na server ([Instalace](../admin/installation.md)).
    2. **Agent** na stroje, které chcete hlídat ([Nasazení agentů](../admin/agents.md)).
    3. Volitelně **Alert**, pokud chcete vidět útoky ze sítě.
