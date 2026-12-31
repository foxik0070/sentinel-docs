# Zdroje a zátěž

Co stojí Sentinel a jeho části stroj, na kterém běží, které limity ho chrání a jak dimenzovat server.

## Naměřená spotřeba

Průměry od posledního startu (dvě malé instalace po několika desítkách agentů: jedna na Raspberry Pi 5 se 4 jádry, druhá na serveru se
4 jádry):

| Služba | CPU (průměr) | Paměť | Vlákna |
|---|---|---|---|
| `sentinel-commander` | 2-5 % jednoho jádra | 250-320 MB | 41-43 |
| `sentinel-alert` | pod 1 % | 95-135 MB | 8-16 |
| `sentinel-ai-gateway` | pod 1 % | 50-55 MB | 1-3 |
| `sentinel-agent` | pod 1 % | 40 MB | 1 |

Velké stroje se stovkami jader: agent používá 70-90 MB a v průměru asi 2 % jednoho jádra.

## Zátěžový test (kolik agentů unese jeden Sentinel)

Zátěžový skript (není součástí balíčků) simuluje agenty, kteří hlásí jako skuteční. Výsledek na záměrně slabém stroji
(**1 jádro, 512 MB**, kontejner sdílející hostitele, čísla jsou tedy jen orientační):

| Simulovaní agenti (hlásí po 60 s) | Požadavků za s | CPU Sentinelu | Paměť | Doba odpovědi (medián / p95) |
|---|---|---|---|---|
| 25 | 0,4 | 1 % | 133 MB | 40 / 52 ms |
| 200 | 3,3 | 10 % (špička 15 %) | 136-139 MB | 46 / 91 ms |
| 800 (400 agentů po 30 s) | 12,9 | 48 % (špička 73 %) | 139-156 MB | 352 ms / 4,1 s |

Nic nebylo odmítnuto a nic se nerestartovalo. Do několika stovek agentů stačí jedno jádro; kolem 800 se odpovědi
zpomalují, takže server této velikosti dostane dvě a více jader. Limity příjmu jsou **30 požadavků za minutu na ověřeného
agenta** (`security.rate_limit_ingest_host`; skutečný agent posílá jeden za minutu) a **600 za minutu z jedné zdrojové
adresy** jako ochrana proti záplavě (`security.rate_limit_ingest`), takže mnoho agentů za jednou adresou (NAT,
přeposílač) není odmítnuto společně; jeden upovídaný agent dostane odpověď 429.

## Limity služeb

Jednotky z balíčků nesou limity, které zastaví zběhlý proces a normální běh se jich nedotkne:

| Služba | Paměť (měkký / tvrdý) | Úlohy | CPU |
|---|---|---|---|
| `sentinel-commander` | 60 % / 75 % stroje | 1024 | váha 50, bez stropu |
| `sentinel-alert` | 30 % / 50 % | 1024 | váha 50, strop 150 % |
| `sentinel-ai-gateway` | 25 % / 40 % | 256 | váha 50, strop 100 % |
| `sentinel-agent` | 1 GB | 512 | váha 50, strop 100 % |

Všechny služby běží také s `Nice=5` a `IOWeight=50`, takže ustoupí práci stroje, když je vytížený. Procenta paměti
potřebují systemd 240 a novější (RHEL 8 je ignoruje; agent si drží absolutní limit).

## Těžké kontroly agenta

Ověření balíčků (`rpm -Va`, `debsums`) a sken SUID/SGID běží s nejnižší prioritou CPU a IO a čekají, dokud je load na
jádro nad `intervals.load_shed_ratio` (viz agent). Práci na každou událost (oznámení, automatická náprava,
synchronizace issue, analýza alertů Aegis) spouští Sentinel v malých omezených fondech, takže nárazová dávka událostí
nespustí stovky vláken.

## Sledování

Self-check hlásí proces, který drží příliš mnoho paměti či vláken nebo dlouho zatěžuje procesor (`process_memory`,
`process_threads`, `process_cpu`, viz [Self-check](self-check.cs.md)). Každý agent posílá svou zátěž jako metriky
`agent_cpu_pct`, `agent_rss_mb` a `agent_threads`.
