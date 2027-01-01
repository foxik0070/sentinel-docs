# Sentinel Overwatch (hlásič, který jen čte)

**Sentinel Overwatch** hlídá stroj, aniž by ho mohl měnit. Je určený pro infrastrukturní servery, kde nesmí běžet celá služba [agenta](agent.md), například správní nebo řídicí uzel výpočetního clusteru. Používá kontroly z nainstalovaného balíčku `sentinel-agent` a hlásí do Sentinelu stejnou cestou.

```mermaid
flowchart LR
    H["stroj: služby, disky,<br/>přihlášení, scheduler"] --> O["Overwatch<br/>(jen čte)"]
    AG["kód sentinel-agent"] -.-> O
    O -->|HTTPS| S["Sentinel"]
```

## Agent, nebo Overwatch

| | Agent | Overwatch |
|---|---|---|
| Kontroly | všechny | stejné, jen bez soupisu AI relací uživatelů |
| Automatické reakce | volitelné | v kódu nahrazené funkcemi, které nedělají nic |
| Dávkový scheduler (Slurm) a InfiniBand | ne | ano |
| Práva | služba s root pomocníky | vlastní uživatel, systém jen pro čtení |

## Co hlásí

- Všechno, co kontroluje agent podle sekce `checks:` v konfiguraci.
- Slurm, kde není scheduler, se přeskočí: uzly ve stavu `down` nebo `drain` s důvodem, zda odpovídá řadič, chyby v `slurmctld.log`. Nález vzniká za důvod, ne za uzel.
- Stav portů InfiniBand a službu `sssd`, kde existuje.
- Kritický nález, když AI agent běží jako root.
- Přihlášení roota: z VPN varování, odjinud kritický nález.

Kontrola, která selže nebo nestihne čas, nic neuzavře.

## Instalace

Přidejte [repozitář balíčků](../admin/installation.md#1-pridejte-repozitar-balicku) a potom:

```bash
sudo apt-get install sentinel-overwatch      # Debian / Ubuntu
sudo dnf install sentinel-overwatch          # RHEL
```

Balíček vyžaduje `sentinel-agent`; **služba** agenta běžet nemusí. Instaluje se do `/opt/sentinel-overwatch` a při první instalaci vytvoří ze vzoru `/etc/sentinel-overwatch/config.yaml` (obsahuje token: ať patří rootovi a nečte ho kdokoli).

```bash
sudoedit /etc/sentinel-overwatch/config.yaml
cd /opt/sentinel-overwatch && sudo python3 -m overwatch --check-config
sudo systemctl enable --now sentinel-overwatch
```

## Konfigurace

Formát je stejný jako u agenta, se sekcemi `sentinel_api` a `checks`, a navíc sekce `overwatch:`. Soubor se čte při startu a po `systemctl reload`.

```yaml
sentinel_api:
  url: https://sentinel.example.org/
  token: <token tohoto stroje>
  hostname: mgmt-01
overwatch:
  scheduler:
    enabled: true
```

Do `token` patří token zaregistrovaný pro tento stroj, nebo sdílený registrační: pak stroj [čeká na schválení](../admin/agents.md#stroj-ceka-na-schvaleni) jako agent.

| Klíč pod `overwatch` | Význam |
|---|---|
| `ai_root` | kritický nález, když AI agent běží jako root (výchozí zapnuto) |
| `root_vpn.ptr_patterns`, `root_vpn.networks` | co se počítá jako přihlášení z VPN |
| `scheduler.enabled`, `.interval`, `.log` | kontroly scheduleru, jak často, cesta k logu řadiče |
| `scheduler.ignore_reasons`, `.ignore_nodes` | záměrné důvody drain, záměrně vynechané uzly |
| `hardware.infiniband` | `false` vypne kontrolu InfiniBandu a uzavře její nálezy |
| `hardware.ignore_ib_ports` | nepoužité porty, které zůstávají dole |
| `command_paths` | další adresáře s příkazy scheduleru |

Úplný seznam je v [README](https://github.com/foxik0070/sentinel-overwatch) projektu. Funguje i [návnadový soubor](agent.md#navnadovy-soubor), přes socket balíčku agenta.

## Kontrola

Spouští se z `/opt/sentinel-overwatch`:

```bash
sudo python3 -m overwatch --check-config   # konfigurace, nic se neposílá
sudo python3 -m overwatch --doctor         # server, hodiny, práva, root pomocník, příkazy
sudo python3 -m overwatch --dry-run        # jeden běh, vypíše události, nic neodešle
```

Když služba neběží, podívejte se do `journalctl -u sentinel-overwatch`. Po aktualizaci `sentinel-agent` ji restartujte: `sudo systemctl restart sentinel-overwatch`.
