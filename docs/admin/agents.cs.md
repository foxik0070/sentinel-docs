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

**Varianta A — ručně pro každý stroj:** Infrastruktura → Správa agentů → **Registrovat agenta**, zadejte jméno stroje. Sentinel vypíše token (jen superadmin). Token si hned zkopírujte do configu agenta.

**Varianta B — sdílený registrační token** (pro hromadné nasazení):

```yaml
# /etc/sentinel/config.yaml na serveru
auto_register_token: <náhodný řetězec>   # python3 -c "import secrets; print(secrets.token_hex(16))"
```

Agent se tímto tokenem při prvním hlášení zaregistruje a dostane **vlastní token**, který si uloží. Sdílený token pak pro ten stroj přestane platit — nikdo se s ním nemůže vydávat za už registrovaný stroj.

### 2. Nainstalujte balíček

```bash
sudo apt-get install sentinel-agent        # Debian / Ubuntu (repozitář viz Instalace)
sudo dnf install sentinel-agent            # RHEL a odvozené
```

Agent běží na systémovém Pythonu (balíček `.rpm` od 3.6, `.deb` od 3.9) a nepotřebuje přístup k internetu.

### 3. Nastavte agenta

```yaml
# /etc/sentinel/agent_config.yaml  (práva 0600, root)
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

Do minuty se stroj objeví v tabulce agentů jako **online**.

## Změna konfigurace agenta

Agent čte config jen při startu a na signál **SIGHUP**:

```bash
sudo systemctl kill -s HUP sentinel-agent      # načte config bez restartu
sudo systemctl kill -s TERM sentinel-agent     # restart (nutný po změně sentinel_api.url nebo tokenu)
```

`systemctl restart sentinel-agent` balíčkový unit odmítne (viz níže); po `kill -s TERM` systemd agenta do 10 s spustí znovu.

!!! tip "Návrhy úprav od Sentinelu"
    U nálezu, který se opakuje a je planý (např. jednotka, která na tom stroji vždy selže), nabídne detail nálezu **návrh trvalé úpravy configu agenta** — hotový úryvek YAML.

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

## Automatická reakce

Agent umí volitelně reagovat (zablokovat útočníka přes fail2ban, ukončit podezřelý proces). **Výchozí je režim nanečisto** — nic se neprovede, jen zapíše. Podrobně v [Automatické reakci](../components/auto-response.md).
