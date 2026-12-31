# Nasazení agentů

Agent je malá služba na každém sledovaném stroji. Instaluje se **výhradně balíčkem** — žádný git, žádná samoaktualizace. Nová verze = novější balíček (ručně nebo z Ansible).

## Postup

```mermaid
sequenceDiagram
    participant Admin
    participant S as Sentinel
    participant A as Stroj
    Admin->>S: 1. registrace (UI) → token
    Admin->>A: 2. instalace balíčku sentinel-agent
    Admin->>A: 3. /etc/sentinel/agent_config.yaml (URL + token)
    Admin->>A: 4. systemctl enable --now sentinel-agent
    A->>S: 5. první hlášení
    S-->>Admin: agent online v tabulce agentů
```

### 1. Získejte token

**Varianta A — ručně pro každý stroj:** Stroje → Správa Agentů → záložka Agenti → **Registrovat**, zadejte jméno stroje. Sentinel vypíše token (jen superadmin). Token si hned zkopírujte do configu agenta.

**Varianta B — sdílený registrační token** (pro hromadné nasazení):

```yaml
# /etc/sentinel/config.yaml na serveru
auto_register_token: <náhodný řetězec>   # python3 -c "import secrets; print(secrets.token_hex(16))"
```

S tímto tokenem se **nový** stroj při prvním hlášení zaregistruje, dostane **vlastní token**, který si uloží, a [čeká, dokud ho superadmin neschválí](#stroj-ceka-na-schvaleni). Od Sentinelu 2026.12.171 platí sdílený token jen pro nový stroj, nebo pro záznam, který ještě čeká na schválení a vlastní token nepoužil. Schválený záznam — i ručně registrovaný — dostane `401`, takže ho nikdo se znalostí sdíleného tokenu nemůže převzít.

### 2. Nainstalujte balíček

```bash
sudo apt-get install sentinel-agent        # Debian / Ubuntu (repozitář viz Instalace)
sudo dnf install sentinel-agent            # RHEL a odvozené
```

Agent běží na systémovém Pythonu (balíček `.rpm` od 3.6, `.deb` od 3.9) a nepotřebuje přístup k internetu.

### 3. Nastavte agenta

```yaml
# /etc/sentinel/agent_config.yaml  (root:sentinel-agent, práva 0640)
sentinel_api:
  url: https://sentinel.example.com/
  token: <token z kroku 1>
  hostname: web-01               # jméno v Sentinelu
  verify_tls: true
checks:
  services:
    - {name: sshd, severity: CRITICAL}
    - {name: nginx, severity: WARNING}
  storage: {enabled: true, paths: [/, /var], warn_percent: 85, crit_percent: 95}
```

Úplný popis všech kontrol je v kapitole [Vzdálený agent](../components/agent.md).

### 4. Spusťte a ověřte

```bash
sudo systemctl enable --now sentinel-agent
sudo python3 /opt/sentinel-agent/sentinel_agent.py --dry-run   # kontroly jednou, nic neodešle
journalctl -u sentinel-agent -n 30
```

Do minuty se stroj objeví v tabulce agentů jako **Připojeno**.

### Stroje v oddělené síti

Stroje, které se k Sentinelu nesmějí dostat přímo, se mohou hlásit přes [Sentinel Proxy](../components/proxy.md). Každý z nich zaregistrujte ručně s vlastním tokenem (možnost A).

### Stroj čeká na schválení

Stroj, který se zaregistruje sám sdíleným tokenem, čeká na člověka. Jeho data se zatím nepřijímají a nic neovlivní: nálezy, prohledávání sítě ani souhrn clusteru. Do té doby není **ani online, ani offline** a má vlastní počet.

Dozvíte se o něm jménem:

- nálezem *Nový stroj čeká na schválení* se závažností vysoká. Do 3 strojů za 10 minut se ohlásí každý svým jménem, další přijdou společně v jedné zprávě s nejvýš 10 jmény,
- pruhem **Čeká na schválení** v části *Co teď řešit* na přehledu a nahoře v okně **Agenti**,
- v denním a týdenním reportu.

**Superadmin** stiskne u stroje **Schválit** a potvrdí to. Tlačítko **Přejít ke schválení** v detailu nálezu otevře stejný seznam. Ostatní vidí jen to, kdo čeká. Schvalujte jen stroje, které znáte, ostatní smažte.

## Změna konfigurace agenta

Agent čte config jen při startu a na signál **SIGHUP**:

```bash
sudo systemctl reload sentinel-agent           # načte config bez restartu (agent 2026.12.128; starší: systemctl kill -s HUP --kill-who=main sentinel-agent)
sudo systemctl kill -s TERM sentinel-agent     # restart (nutný po změně sentinel_api.url nebo tokenu)
```

`systemctl restart sentinel-agent` balíčkový unit odmítne (viz níže); po `kill -s TERM` systemd agenta do 10 s spustí znovu.

!!! tip "Návrhy úprav od Sentinelu"
    U nálezu, který se opakuje a je planý (např. jednotka, která na tom stroji vždy selže), nabídne detail nálezu **návrh trvalé úpravy configu agenta** — hotový úryvek YAML.

## Přeinstalace stroje

Přeinstalovaný stroj přijde o uložený token a sdílený token už pro schválený záznam neplatí. Zvolte jeden postup:

- **Nová registrace sdíleným tokenem.** Smažte stroj v seznamu agentů (superadmin), v `sentinel_api.token` nechte sdílený token, spusťte agenta a stroj znovu schvalte.
- **Ponechání záznamu.** V detailu agenta použijte **Regenerovat token** a nový token zapište do `sentinel_api.token`. Starý token přestane platit.

V obou případech má uložený soubor `agent_token` přednost před configem. Pokud zůstal, smažte ho a agenta restartujte:

```bash
sudo rm -f /var/lib/sentinel-agent/agent_token /var/lib/sentinel/agent_token   # druhá cesta: starší instalace
sudo systemctl kill -s TERM sentinel-agent
```

## Rotace tokenů

```yaml
# /etc/sentinel/config.yaml na serveru
agent_protocol:
  token_rotate_days: 90      # 0 = vypnuto (výchozí)
```

Když je token stroje starší, Sentinel mu vydá nový; agent si ho uloží do `agent_token`, takže token v configu se dál nepoužívá. Stroj, kterému se token ještě nikdy nevyměnil, dostane nový při nejbližším hlášení po zapnutí. Předchozí token platí ještě 1 hodinu a agentovi, který ho dál používá, se znovu pošle aktuální. Rotace se týká jen agentů, kteří ji umějí a už se ohlásili vlastním tokenem.

## Hlídání agenta

| Co se stane | Co udělá systém |
|---|---|
| agent spadne | systemd ho do 10 s spustí znovu (`Restart=always`) |
| agent se zasekne | systemd ho restartuje po 20 minutách bez signálu watchdogu (`Type=notify`, `WatchdogSec=1200s`); agent při startu odebere ze svého prostředí `NOTIFY_SOCKET`, takže příkazy spouštěné kontrolami nemohou watchdog obsloužit za něj |
| někdo zadá `systemctl stop` nebo `systemctl restart` | unit to odmítne (`RefuseManualStop=yes`) — zábrana proti omylu, ne ochrana proti rootovi. Instalační skripty balíčku zábranu na dobu svého příkazu zvednou dočasným drop-inem v `/run` |
| agent se přesto ukončí, nebo zmizí stroj | Sentinel po 3 minutách založí nález **Agent se nehlásí** a rozliší, jestli se agent rozloučil |

!!! warning "Vlastní unit v /etc/systemd/system"
    Unit nebo drop-in v `/etc/systemd/system/sentinel-agent.service*` přebíjí unit z balíčku a tyto pojistky vypne. Správa konfigurace má nasazovat jen `/etc/sentinel/agent_config.yaml`.

Záměrné zastavení (údržba stroje):

```bash
sudo mkdir -p /run/systemd/system/sentinel-agent.service.d
printf '[Unit]\nRefuseManualStop=no\n' | sudo tee /run/systemd/system/sentinel-agent.service.d/stop.conf
sudo systemctl daemon-reload && sudo systemctl stop sentinel-agent
```

Výjimka v `/run` zmizí po restartu stroje. Abyste nedostali upozornění, dejte stroj předem do údržby.

## Aktualizace

```bash
sudo apt-get install --only-upgrade sentinel-agent
sudo dnf upgrade sentinel-agent
```

Balíček službu po aktualizaci restartuje sám. Verzi všech agentů vidíte v tabulce agentů; odlišná verze od většiny flotily je zvýrazněná.

## Přechod z git checkoutu na balíček

Balíček ponechá `/etc/sentinel/agent_config.yaml`. Správný musí být **token tohoto stroje**: schválený záznam nepřijme sdílený `auto_register_token` (agent dostane `401`).

- Checkout už hlásil vlastním tokenem: soubor `agent_token` je v `/var/lib/sentinel/` a agent z balíčku ho při prvním startu přesune do `/var/lib/sentinel-agent/`. Nic dalšího není potřeba.
- Soubor `agent_token` neexistuje a v `sentinel_api.token` je sdílený token: v detailu agenta použijte **Regenerovat token** a nový vložte do `sentinel_api.token`. `sentinel_api.hostname` nechte podle registrace.
- `agent_core.state_file` ukazuje jinam (třeba do checkoutu): nastavení odstraňte a soubor `agent_token` z toho adresáře zkopírujte před prvním startem do `/var/lib/sentinel/` (vlastník root, práva 0600).

```bash
sudo ls -l /var/lib/sentinel/agent_token /var/lib/sentinel-agent/agent_token   # který soubor s tokenem tu je
```

Potom checkout nahraďte. Jednotka ponechaná v `/etc/systemd/system` by přebila tu z balíčku; odstraňte i cron nebo časovač, který spouštěl `git pull`. Byl-li checkout jinde, upravte cestu.

```bash
sudo systemctl disable --now sentinel-agent
sudo rm -rf /etc/systemd/system/sentinel-agent.service /etc/systemd/system/sentinel-agent.service.d
sudo systemctl daemon-reload
sudo mv /opt/sentinel-agent /root/sentinel-agent.git-old     # ponechte, dokud není agent online
sudo apt-get install sentinel-agent                          # nebo: sudo dnf install sentinel-agent
sudo systemctl enable --now sentinel-agent
journalctl -u sentinel-agent -n 30
```

## Automatická reakce

Agent umí volitelně reagovat (zablokovat útočníka přes fail2ban, ukončit podezřelý proces). **Výchozí je režim nanečisto** — nic se neprovede, jen zapíše. Podrobně v [Automatické reakci](../components/auto-response.md).
