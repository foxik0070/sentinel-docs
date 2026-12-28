# Samokontrola Sentinelu

Sentinel jednou za hodinu sleduje vlastní zdraví a zakládá nález (`SENTINEL|health|<id>`, kategorie infrastruktura) pro to, co se
rozbije potichu a ukáže se až ve chvíli, kdy na tom záleží. Vedle běží kontrola instalace (je bezpečně nastavená) a detektorů
(jsou načtené a dostávají data).

| Nález | Co říká | Výchozí limit |
|---|---|---|
| `disk_low` | málo místa na disku databází (vysoká pod 5 %) | 15 % |
| `db_large` | databáze je velká | 4096 MB |
| `wal_large` | write-ahead log se nezmenšuje | 256 MB |
| `db_integrity` | SQLite `quick_check` selhal (jednou denně) | |
| `backup_old` | plánované zálohy jsou zapnuté, ale nejnovější je příliš stará nebo chybí | 2x interval |
| `backup_unverified` | nejnovější záloha neprojde kontrolou (kontrolní součty, integrita SQLite); jednou týdně na kopii, živá data se nedotknou | `backup_verify_days: 7` |
| `audit_chain` | řetěz [auditu](audit.md) je porušený nebo useknutý z konce | |
| `vuln_data_old` | data o zranitelnostech se nikdy nestáhla, nebo jsou starší než 3x obnova | |
| `webhooks_failing` | poslední odchozí webhooky všechny selhaly | 5 v řadě |
| `ai_gateway_down` | AI brána neodpovídá na `/health` | |
| `notify_app_down` | [služba pro aplikaci v telefonu](../components/notify.md) 15 minut neodpovídá, odmítá klíč zdroje nebo odmítá všechny zprávy (špatné hodiny); vysoká, [oznamuje se jako kritická](../user/notifications.md#zavady-oznamovane-jako-kriticke) | 15 min |
| `cert_expiring` | certifikát webu brzy vyprší (vysoká pod 3 dny) | 14 dní |
| `process_memory`, `process_threads` | proces drží hodně paměti nebo vláken | 3072 MB, 400 |
| `process_cpu` | proces od poslední kontroly využil víc než limit jednoho jádra | 150 % |
| `restart_loop` | Sentinel se za 24 hodin spustil příliš často | 5 |
| `queue_stuck` | úlohy čekají nebo běží příliš dlouho | 30 min |
| `agent_pending` | stroj se zaregistroval sám a [čeká na schválení](agents.md#stroj-ceka-na-schvaleni) (vysoká); další stroje se ohlásí jménem, mnoho najednou v jedné zprávě | |
| `agents_unsigned` | stroj poslal poslední hlášení bez podpisu (token putuje nešifrovaně); nezobrazuje se při vypnutém podepisování a Alert s hardwarovými čidly se vynechává | |
| `config_not_loaded` | uložený `config.yaml` se nenačetl a platí předchozí (vysoká) | |
| `vuln_no_data` | pro systém některých strojů nejsou data o zranitelnostech | |
| `duty_config` | v sekci `duty` je chyba; [služby](duty.md) jsou vypnuté | |
| `duty_old` | tabulka služeb se nepřečetla (Google, klíč nebo sdílení); hned, když chybí list tohoto měsíce nebo v něm nejde rozpoznat žádné datum | 24 h |
| `duty_people` | něco je špatně s lidmi ve službě: zkratka bez přihlašovacího jména, neexistující účet, člověk bez upozornění, dny bez jména (jen ty samotné jsou *nízká*) | |
| `runs_as_root` | server, agent nebo sonda Aegis běží jako root (vysoká), viz [níže](#soucast-bezi-jako-root) | |

Nález se sám zavře, když problém zmizí. Každý nález říká, co dělat.

```yaml
selfcheck:
  enabled: true          # false vypne celou kontrolu
  disk_warn_pct: 15
  db_size_warn_mb: 4096
  wal_warn_mb: 256
  rss_warn_mb: 3072
  threads_warn: 400
  cpu_warn_pct: 150
  restarts_per_day: 5
  cert_days: 14
  queue_stuck_minutes: 30
  integrity_hours: 24
  backup_verify_days: 7
```

Kontrola, která sama selže, neřekne nic (ostatní běží dál).

## Součást běží jako root

Žádná část Sentinelu už roota nepotřebuje. Když balíček nedokáže dát svému uživateli to, co služba potřebuje, nechá ji běžet pod rootem, aby fungovala. Od Sentinelu 2026.12.189 je to nález se závažností *vysoká*. Jmenuje Sentinel Commander, agenty, kteří jsou online, a sondy Aegis, které hlásí, že běží jako root (nejvýš deset jmen).

Co udělat na uvedeném stroji:

1. Nainstalujte balíček znovu. Vypíše důvod:

    ```bash
    sudo apt-get install --reinstall sentinel-agent     # nebo: sudo dnf reinstall sentinel-agent
    ```

    U serveru je to balíček `sentinel-commander`, u sondy `sentinel-aegis`.
2. Odstraňte důvod: obvykle nešel vytvořit uživatel, chybí balíček `acl` (`setfacl`), nebo na sondě chybí polkit či je moc starý.
3. Balíček nainstalujte ještě jednou a uživatele ověřte přes `systemctl show -p User sentinel-agent`. Pokud jste `User=root` napsali do vlastního drop-inu nebo jednotky, odstraňte ho.

- Nález se zavře při nejbližší hodinové kontrole poté, co součást ohlásí, že už jako root neběží.
- Agent vedle sondy Aegis starší než 2026.12.006 zůstává rootem záměrně: nejdřív aktualizujte sondu.
- **Alert, Overwatch, AI brána a konzole pokryté nejsou.** Svá práva Sentinelu nehlásí; ověřte je přes `systemctl show -p User <jednotka>`.
- Nález nepatří mezi ty, které se [oznamují jako kritické](../user/notifications.md#zavady-oznamovane-jako-kriticke). Ve výchozím nastavení ho uvidíte v seznamu, ale zpráva nepřijde.

Víc o právech jednotlivých služeb je v [Zabezpečení instalace](hardening.md).
