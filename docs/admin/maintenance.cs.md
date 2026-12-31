# Údržba

## Aktualizace

```bash
sudo apt-get update && sudo apt-get install --only-upgrade sentinel-commander sentinel-docs
sudo dnf upgrade sentinel-commander sentinel-docs
```

Balíček po aktualizaci službu **restartuje sám**. Novinky každé verze jsou v [Co je nového](../reference/whats-new.md) a v `/opt/sentinel-commander/HISTORY.md`.

!!! warning "Instalace z balíčku = aktualizace jen balíčkem"
    Kód v `/opt/sentinel-commander` nepřepisujte ručně (rsync, kopírování). Správce balíčků o takové změně neví a při další aktualizaci ji tiše vrátí.

## Co zálohovat

| Cesta | Obsah | Jak |
|---|---|---|
| `/etc/sentinel/` | konfigurace | kopie souborů |
| `/var/lib/sentinel-commander/sentinel_state.db` | nálezy, historie, agenti, uživatelé, metriky | `sqlite3 … ".backup '/zaloha/sentinel.db'"` |
| `/var/lib/sentinel-commander/sentinel_state_notify_log.db` | historie odeslaných upozornění | totéž |
| `<data_dir>/chroma_db/` | znalostní báze AI | kopie adresáře při zastavené službě |

```bash
# Konzistentní záloha databáze za běhu
sudo sqlite3 /var/lib/sentinel-commander/sentinel_state.db ".backup '/var/backups/sentinel-$(date +%F).db'"
```

**Obnova:** zastavte službu, vraťte soubory, spusťte službu.

## Jak dlouho se data drží

| Data | Výchozí | Klíč |
|---|---|---|
| telemetrie (surová) | 2 dny, pak hodinové průměry | `db_retention_days`, `telemetry_aggregate_after_hours` |
| denní souhrny HW | 180 dní | — |
| denní souhrny senzorů | 365 dní | — |
| historie nálezů | 90 dní | `issue_history_retention_days` |
| odeslaná upozornění | 30 dní | — |

## Jak poznat, že je Sentinel zdravý

```bash
systemctl status sentinel-commander                 # active (running), počet restartů
journalctl -u sentinel-commander -p warning --since today
curl -s -H "X-API-Key: <klíč se scope read>" http://localhost:5050/api/v1/status
```

Sentinel hlídá i sám sebe a problémy zakládá jako nálezy kategorie Infrastruktura s hostem **SENTINEL**:

| Nález | Význam | Co dělat |
|---|---|---|
| `detectors_missing` | detektor z configu se nenačetl | zkontrolujte `plugin_dir` a zda soubor existuje; položku zrušeného detektoru vypněte; v logu hledejte „not found in:“ |
| `stale_input` | vstup detektoru se nezměnil déle než 24 h, chybí, nebo nepřišel řádek o úspěchu (`ok_match`) | běží sběrač a nekončí chybou? Pokud detektor zdroj nemá, nastavte mu `stale_hours: 0` nebo ho vypněte |

Služba běží pod systemd watchdogem: když se proces zasekne, systemd ho po 15 minutách restartuje.

## Sandbox služeb

Jednotka, která je součástí každého balíčku, službu omezuje; nenahrazujte ji vlastní kopií, doplňky dávejte do drop-inu (`systemctl edit <název>`). Vlastní nebo zkopírovaná jednotka služby `sentinel-commander` nesmí při startu mazat write-ahead log databáze SQLite (`sentinel_state.db-wal`): může se tím ztratit nejnovější data (balíčková jednotka to od 2026.12.175 nedělá).

| Služba | Omezení | Zapisovatelné |
|---|---|---|
| `sentinel-commander` | jaderné moduly a parametry, cgroupy, hodiny, SUID, realtime, personality (bez `NoNewPrivileges`: Sentinel může běžet pod neprivilegovaným účtem a používá `ping` a `sudo systemctl restart`) | vše, kam smí účet zapisovat |
| `sentinel-agent` | `NoNewPrivileges`, jádro, cgroupy, hodiny, SUID, realtime, odebrané nepoužívané capabilities, jen sockety UNIX/INET/INET6/netlink, žádné nové jmenné prostory ani core dumpy, 1 GB / jedno jádro / 512 úloh, Python `-E` | celý souborový systém (kontroluje `/tmp` a mění firewall) |
| `sentinel-alert` | jako výše a navíc `ProtectSystem=strict`, `ProtectHome=read-only`, `PrivateTmp`, soukromý runtime adresář | `/etc/sentinel`, `/var/lib/sentinel-alert`, socket událostí honeypotu v `/run/sentinel-alert-ipc`, `[db] backup_dir` (drop-in zapsaný balíčkem) |
| `sentinel-ai-gateway` | jako výše a navíc `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp` | nic |

Když funkce potřebuje další zapisovatelnou cestu (například `[db] backup_dir` Alertu na jiném svazku), přidejte ji v drop-inu: `ReadWritePaths=/cesta`. Příznak chybějící cesty: „Read-only file system“ v `journalctl -u <název>`. `systemd-analyze security <název>` ukáže výslednou míru vystavení.

## Logy

| Co | Kde |
|---|---|
| Sentinel | `journalctl -u sentinel-commander` |
| agent | `journalctl -u sentinel-agent` (na stroji) |
| vstupní logy detektorů | `log_dir` (výchozí `/var/log/sentinel-commander/logs`) |

Opakovaná potvrzení od agentů se logují jen při změně stavu — log tak neroste s počtem strojů.
