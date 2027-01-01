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

Otevřete z levé nabídky (**Stroje → Zařízení**), z **Provozu → Agenti a zařízení** v záhlaví nebo dlaždicí **Agenti bez spojení**.

| Sloupec | Význam |
|---|---|
| **Stav** | Připojeno / Bez spojení (zelená / červená tečka), nebo *Čeká na schválení* u stroje, který se zaregistroval sám: není připojený ani bez spojení a Sentinel jeho data zatím nepřijímá |
| **Host** | jméno a adresa stroje; *přes proxy* a její jméno, když poslední hlášení přišlo přes [Sentinel Proxy](../components/proxy.md) |
| **Verze** | verze agenta; „✓ aktuální“, nebo upozornění, když se liší od většiny flotily |
| **Systém** | distribuce a verze |
| **Incidenty** | počet aktivních nálezů podle závažnosti |
| **Odezva** | kdy se agent naposledy ozval |

- Sloupce se dají **řadit** kliknutím na záhlaví.
- **Hledání** a **filtry** (stav, verze) jsou nad tabulkou. Pod tabulkou je „Zobrazeno X z Y“; když filtr něco skrývá, ukáže se upozornění s tlačítkem **Zobrazit vše**.
- Když některý stroj čeká na schválení, je nahoře pruh s jeho jménem a navíc filtr *Čeká na schválení*. [Jak ho schválit](../admin/agents.md#stroj-ceka-na-schvaleni).
- Při víc skupinách se agenti **seskupí podle clusteru**.
- Na telefonu je místo tabulky seznam karet.

Kliknutím na řádek otevřete **detail agenta**: aktivní nálezy s celým textem, systém, verze, grafy a poslední hlášení.

## Ostatní klienti (záložka Doplňky) {#clients}

Od Sentinelu 2027.01.001 vypisuje záložka **Doplňky** v okně Zařízení i to, co se k Sentinelu připojuje dál: nástěnné displeje, telefony s aplikací Sentinel, hodinky, [Sentinel Beacon](../components/beacon.md), [konzoli](../components/console.md) a další API klíče. Hardwarové panely zůstávají ve vlastní tabulce pod tím.

| Sloupec | Co říká |
|---|---|
| **Klient**, **Typ** | jméno, jak se přihlašuje a platforma |
| **Vlastník** | čí je klíč nebo účet |
| **Verze** | jen tam, kde ji klient sdělí; aplikace svou verzi a verzi hodinek hlásí od 2027.01.003 |
| **Poslední kontakt**, **Stav** | *připojen* (do 10 minut), *nedávno* (do 7 dnů), *neozývá se*, *zatím se neozval*, *spárován* nebo *klíč vypršel* |

Superadmin vidí všechny klienty, ostatní své. Tlačítko v řádku otevře místo, kde se klient spravuje (displeje, API klíče, notifikace nebo klíče telefonů). Že se klient neozývá, nikdy nezpůsobí nález.

## Offline agent

Když se agent déle než 3 minuty nehlásí, Sentinel založí nález **Agent se nehlásí** (kategorie Agenti, vysoká závažnost) a pošle upozornění podle vašich filtrů. Nález rozliší dvě situace:

- **byl zastaven** — agent se před odmlčením rozloučil (zastavení služby nebo vypínání systému); pokud to nebyl plánovaný zásah, zjistěte, kdo ho zastavil;
- **zmizel bez rozloučení** — stroj je vypnutý, nedostupný po síti, nebo agent spadl.

Jakmile se agent znovu ohlásí, nález se sám vyřeší. Restart při aktualizaci balíčku se vrátí dřív a nic neohlásí. Pokud je stroj vypnutý záměrně (údržba, testovací stroj), vypněte u něj hlášení výpadku spojení ikonou **zvonku** v řádku agenta, nebo ho dejte do údržby.

Když se odmlčí [proxy](../components/proxy.md#proxy-se-odmlcela), vznikne pro ni jeden nález s počtem strojů za ní, ne nález pro každý stroj.

!!! tip "Agent je bez spojení — co zkontrolovat"
    1. Běží stroj? (`ping`)
    2. Běží služba agenta? (`systemctl status sentinel-agent`)
    3. Dosáhne stroj na Sentinel? `sudo python3 /opt/sentinel-agent/sentinel_agent.py --doctor` ověří spojení i token. Ručně: `curl -o /dev/null -w '%{http_code}' https://<sentinel>:5050/login` → 200; s vlastním certifikátem přidejte `--cacert /cesta/k/certifikatu.pem` (kopie, kterou používá agent, `sentinel_api.ca_bundle`), nikdy `-k`.
    4. Log agenta: `journalctl -u sentinel-agent -n 50`
