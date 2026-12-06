# Agenti

**Agent** je malý program na sledovaném stroji. Každou minutu projde kontroly a výsledek pošle Sentinelu. Tady je, jak agenty sledovat v aplikaci. Instalace a nastavení agenta jsou v části pro správce.

## Jak agent komunikuje

```mermaid
sequenceDiagram
    participant A as Agent (stroj)
    participant S as Sentinel
    loop každý cyklus (~60 s)
        A->>A: kontroly (disky, služby, bezpečnost, aktualizace…)
        A->>S: HTTPS: stav + změny + metriky
        S-->>A: OK
    end
    Note over S: chybí hlášení > 3 min → agent offline
```

Agent se **vždy připojuje sám** k Sentinelu (odchozí HTTPS). Sentinel se na stroje nepřipojuje a nepotřebuje na nich otevřený port.

## Tabulka agentů

Otevřete z levé nabídky (**Infrastruktura → Správa agentů**, nebo odznak agentů v horní liště) nebo dlaždicí **Agenti offline**.

| Sloupec | Význam |
|---|---|
| **Stav** | online / offline (zelená / červená tečka) |
| **Host** | jméno stroje |
| **Verze** | verze agenta; „✓ aktuální“, nebo upozornění, když se liší od většiny flotily |
| **Systém** | distribuce a verze |
| **Incidenty** | počet aktivních nálezů podle závažnosti |
| **Odezva** | kdy se agent naposledy ozval |

- Sloupce se dají **řadit** kliknutím na záhlaví.
- **Hledání** a **filtry** (stav, verze) jsou nad tabulkou. Pod tabulkou je „Zobrazeno X z Y“; když filtr něco skrývá, ukáže se upozornění s tlačítkem **Zobrazit vše**.
- Při víc skupinách se agenti **seskupí podle clusteru**.
- Na telefonu je místo tabulky seznam karet.

Kliknutím na řádek otevřete **detail agenta**: aktivní nálezy s celým textem, systém, verze, grafy a poslední hlášení.

## Offline agent

Když se agent přestane hlásit, Sentinel založí nález v kategorii Agenti. Pokud je stroj vypnutý záměrně (údržba, testovací stroj), můžete u něj hlášení offline vypnout ikonou **zvonku** v řádku agenta.

!!! tip "Agent je offline — co zkontrolovat"
    1. Běží stroj? (`ping`)
    2. Běží služba agenta? (`systemctl status sentinel-agent`)
    3. Dosáhne stroj na Sentinel? (`curl -k https://<sentinel>:5050/api/status_check`)
    4. Log agenta: `journalctl -u sentinel-agent -n 50`
