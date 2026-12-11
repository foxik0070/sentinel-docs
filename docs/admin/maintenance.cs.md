# Údržba

## Aktualizace

```bash
sudo apt-get update && sudo apt-get install --only-upgrade sentinel sentinel-plugins sentinel-docs
sudo dnf upgrade sentinel sentinel-plugins sentinel-docs
```

Balíček po aktualizaci službu **restartuje sám**. Novinky každé verze jsou v [Co je nového](../reference/whats-new.md) a v `/opt/Sentinel/HISTORY.md`.

!!! warning "Instalace z balíčku = aktualizace jen balíčkem"
    Kód v `/opt/Sentinel` nepřepisujte ručně (rsync, kopírování). Správce balíčků o takové změně neví a při další aktualizaci ji tiše vrátí.

## Co zálohovat

| Cesta | Obsah | Jak |
|---|---|---|
| `/etc/sentinel/` | konfigurace | kopie souborů |
| `/var/lib/sentinel/sentinel_state.db` | nálezy, historie, agenti, uživatelé, metriky | `sqlite3 … ".backup '/zaloha/sentinel.db'"` |
| `/var/lib/sentinel/sentinel_state_notify_log.db` | historie odeslaných upozornění | totéž |
| `<data_dir>/chroma_db/` | znalostní báze AI | kopie adresáře při zastavené službě |

```bash
# Konzistentní záloha databáze za běhu
sudo sqlite3 /var/lib/sentinel/sentinel_state.db ".backup '/var/backups/sentinel-$(date +%F).db'"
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
systemctl status sentinel                 # active (running), počet restartů
journalctl -u sentinel -p warning --since today
curl -s -H "X-API-Key: <klíč se scope read>" http://localhost:5050/status.json
```

Sentinel hlídá i sám sebe a problémy zakládá jako nálezy kategorie Infrastruktura s hostem **SENTINEL**:

| Nález | Význam | Co dělat |
|---|---|---|
| `detectors_missing` | detektor z configu se nenačetl | zkontrolujte `plugin_dir` a nainstalovaný balíček detektorů; v logu hledejte „nenalezen v:“ |
| `stale_input` | vstupní logy detektoru se nezměnily déle než 24 h | běží sběrač? Pokud detektor zdroj nemá, nastavte mu `stale_hours: 0` nebo ho vypněte |

Služba běží pod systemd watchdogem: když se proces zasekne, systemd ho po 15 minutách restartuje.

## Logy

| Co | Kde |
|---|---|
| Sentinel | `journalctl -u sentinel` |
| agent | `journalctl -u sentinel-agent` (na stroji) |
| vstupní logy detektorů | `log_dir` (výchozí `/var/log/sentinel/logs`) |

Opakovaná potvrzení od agentů se logují jen při změně stavu — log tak neroste s počtem strojů.
