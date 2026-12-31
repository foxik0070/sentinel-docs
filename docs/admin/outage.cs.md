# Co dělat, když to nefunguje

Začněte pokaždé týmiž třemi příkazy; většina příčin v nich vyjde najevo.

```bash
systemctl status sentinel-commander --no-pager        # stav, restarty, poslední řádky logu
journalctl -u sentinel-commander -p warning -n 50 --no-pager
sudo /opt/sentinel-commander/venv/bin/python -m sentinel --check-config
```

`NRestarts` říká, kolikrát musel systemd službu spustit znovu: `systemctl show sentinel-commander -p NRestarts --value`.
Po aktualizaci má být `0`.

## Sentinel nenastartuje

| Příznak v logu | Příčina | Co udělat |
|---|---|---|
| `Permission denied` u klíče certifikátu | služba běží jako uživatel `sentinel-commander` a nepřečte `/etc/sentinel/tls.key` | klíč musí číst skupina `sentinel-commander` (balíček to nastaví při instalaci i aktualizaci): `sudo chgrp sentinel-commander /etc/sentinel/tls.key && sudo chmod g+r /etc/sentinel/tls.key`, pak `sudo systemctl restart sentinel-commander` |
| `Config file missing` nebo chyba parsování | `/etc/sentinel/config.yaml` chybí nebo má chybu v YAML | spusťte `--check-config` (výše); soubor musí číst skupina `sentinel-commander` (`sudo chgrp sentinel-commander /etc/sentinel/config.yaml && sudo chmod g+r /etc/sentinel/config.yaml`) |
| `unable to open database file`, `readonly database` | `/var/lib/sentinel-commander` není zapisovatelný pro uživatele služby | `sudo chown -R sentinel-commander: /var/lib/sentinel-commander` |
| `Address already in use` | port (výchozí 5050) drží jiný proces | `ss -ltnp 'sport = :5050'` ho ukáže; zastavte ho nebo změňte `web.port` |
| restart každých pár sekund | kterákoli z příčin výše; hledejte první chybu po startu | `journalctl -u sentinel-commander -b --no-pager | head -60` |

!!! tip
    Po aktualizaci balíčku zkontrolujte `systemctl is-active sentinel-commander`, otevřete stránku přes HTTPS a podívejte se na
    `NRestarts`. Aktualizace, po které služba nemá přístup ke svému klíči nebo databázi, selže právě tady.

## Stránka se otevře, ale je prázdná nebo pomalá

- **Chybí statické soubory nebo `Static assets: 0 minified`:** spusťte `sudo /opt/sentinel-commander/venv/bin/python -m sentinel.assets --force` a službu restartujte.
- **Stránka se načte a nic se neobnovuje:** reverzní proxy před Sentinelem musí propouštět WebSocket (hlavičky `Upgrade` a `Connection`).
- **Pomalé:** viz [Zdroje a zátěž](resources.md): nálezy samokontroly `process_cpu`, `process_memory` a `db_large` říkají, která část.

## Stroje jsou offline

1. Na stroji: `systemctl status sentinel-agent` a `journalctl -u sentinel-agent -n 30`.
2. `Could not resolve` nebo vypršení času: stroj se nedostane k Sentinelu (DNS, firewall, adresa v `sentinel_api.url`).
3. `unauthorized` v logu Sentinelu: špatný token, nebo hodiny o více než 5 minut vedle. Agent si čas podpisu z odmítnutí opraví sám; nález **Hodiny stroje** říká, že vlastní čas stroje je špatný (zkontrolujte NTP).
4. Stroj je zaregistrovaný, ale čeká: potřebuje schválení v **Agentech**.

## Návrat k předchozí verzi

Nainstalujte předchozí verzi balíčku; data v `/var/lib/sentinel-commander` zůstanou.

```bash
# Debian / Ubuntu
sudo apt install sentinel-commander=<předchozí-verze>-1     # verze: apt list -a sentinel-commander
# rodina Red Hat
sudo dnf downgrade sentinel-<předchozí-verze>
```

Potom zkontrolujte `systemctl status sentinel-commander` a `NRestarts`. Obnova databáze ze zálohy je v
[Zálohy a retence](backups.md).
