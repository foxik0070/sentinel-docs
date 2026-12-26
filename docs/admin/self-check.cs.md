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
| `cert_expiring` | certifikát webu brzy vyprší (vysoká pod 3 dny) | 14 dní |
| `process_memory`, `process_threads` | proces drží hodně paměti nebo vláken | 3072 MB, 400 |
| `process_cpu` | proces od poslední kontroly využil víc než limit jednoho jádra | 150 % |
| `restart_loop` | Sentinel se za 24 hodin spustil příliš často | 5 |
| `queue_stuck` | úlohy čekají nebo běží příliš dlouho | 30 min |
| `agent_pending` | stroj se zaregistroval sám a čeká na schválení | |
| `agents_unsigned` | stroj poslal poslední hlášení bez podpisu (token putuje nešifrovaně); nezobrazuje se při vypnutém podepisování a Alert s hardwarovými čidly se vynechává | |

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
