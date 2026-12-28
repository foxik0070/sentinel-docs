# Zálohy a retence

Menu **Nástroje → Zálohy a retence** (jen superadmin).

## Zálohy

**Vytvořit zálohu** zapíše jeden `.tar.gz` do `<state dir>/backups/` (práva 0600). Obsahuje konzistentní kopii každé
databáze Sentinelu (stav, zranitelnosti, audit, historie notifikací) pořízenou online zálohou SQLite, takže služba běží
dál, a `manifest.json` se sha256 každého souboru. **Ověřit** archiv znovu přečte, porovná kontrolní součty a spustí
`integrity_check` nad každou databází, aniž by sáhlo na živá data. **Stáhnout** a **Smazat** dělají, co říkají; vše se
zapisuje do [auditu](audit.md).

Archiv obsahuje i to, co po ztrátě disku nejde vyrobit znovu: `config.yaml`, tajemství pro relace (`secret_key`), klíč
pro podpis schválení (`approval_signing.key` a `.pub`) a `known_hosts`. **Archiv je proto stejně citlivý jako ony**
(práva 0600, jen superadmin). `include_config: false` je všechny vynechá. Ostatní soubory z `/etc/sentinel` (klíče TLS, klíč Googlu pro [služby dne](duty.md),
nastavení agenta nebo Alertu) v záloze nejsou.

```yaml
backup:
  enabled: true          # plánované zálohy (kontrola každou hodinu); výchozí vypnuto
  interval_hours: 24
  keep: 7                # nejstarší se mažou
  include_config: true   # výchozí; false = jen databáze
  dir: /var/backups/sentinel   # výchozí <state dir>/backups
```

**Ve výchozím stavu leží zálohy na stejném disku jako data.** Taková záloha nepřežije disk. Archivy kopírujte jinam (stáhněte je po přihlášení do webového rozhraní, API klíčem to nejde, nebo nasměrujte `dir` na připojené
vzdálené úložiště).

## Obnova

Záměrně ne tlačítkem: za běhu služby jsou databáze otevřené. Zastavte službu a pak:

```bash
cd /opt/sentinel-commander && sudo venv/bin/python3 -m sentinel --restore-backup /cesta/k/sentinel_backup_RRRRMMDD_HHMMSS.tar.gz
```

Archiv se nejdřív ověří (poškozený se odmítne) a nahrazené soubory zůstanou jako `*.pre-restore`. Spustí-li obnovu
root, obnovené databáze si ponechají dosavadního vlastníka, takže je služba dál otevře. Obnovují se jen databáze:
konfigurace a klíče se nikdy nepřepíšou potichu. Potřebné rozbalte ručně, vraťte je uživateli služby a ponechte práva
0600. Klíč pro podpis schválení patří do datového adresáře (`data_dir`, výchozí `/opt/sentinel-commander/data`); na
jiném místě si server vytvoří nový klíč a stroje se starou veřejnou částí jeho schválení odmítnou. Udělejte to před
opětovným spuštěním služby:

```bash
sudo tar -xzf <archiv> -C /var/lib/sentinel-commander secret_key known_hosts
sudo tar -xzf <archiv> -C /opt/sentinel-commander/data approval_signing.key approval_signing.pub
sudo chown sentinel-commander: /var/lib/sentinel-commander/{secret_key,known_hosts} /opt/sentinel-commander/data/approval_signing.{key,pub}
```

## Retence

Totéž okno ukazuje, jak dlouho se jednotlivá data drží, kolik je řádků a nejstarší z nich. Tři doby jde změnit přímo
tam (po potvrzení, protože starší data se **při dalším úklidu smažou**): surová telemetrie (`db_retention_days`),
vyřešené a ignorované nálezy (`problem_retention_days`) a historie nálezů (`issue_history_retention_days`). Změna se
projeví hned a zapíše se do `config.yaml`; kde je config pro službu jen ke čtení (spravuje ho nasazovací nástroj), okno
napíše, že platí jen v paměti, a klíč je pak nutné nastavit i ve spravovaném configu. Audit API volání nastavuje
`api_audit.retention_days`; audit AI dotazů (90 dní) a ukončené root relace (30 dní) jsou pevné. Audit log retenci
záměrně nemá (log, který zapomíná, není důkaz).

## Osobní údaje (GDPR)

Dole v okně, pro uživatele Sentinelu (ne pro lidi na sledovaných serverech):

- **Exportovat údaje** stáhne vše, co je k osobě přiřazeno, jako JSON; hashe hesel, 2FA seedy, tokeny a webhooky jsou
  zamaskované.
- **Vymazat uživatele** (jméno pro potvrzení opíšete; nejde vrátit) osobu odhlásí, **smaže** její osobní záznamy (role,
  relace, 2FA, nastavení notifikací, záznam přihlášení, lokální účet) a jméno všude jinde (komentáře, kdo co vyřešil
  nebo vytvořil, audit AI dotazů…) nahradí jedním náhodným pseudonymem `deleted-xxxxxxxx`, takže historie zůstane
  čitelná, ale už na osobu neukazuje. Které tabulky nesou jméno, se čte ze schématu databáze, takže se pokryjí i tabulky
  přidané později.

Odmítne se: účet z `config.yaml`, vy sami a poslední superadmin. **Záměrně se nemění:** audit log (řetěz hashů nejde
upravit; o výmazu eviduje pseudonym, nikdy jméno, ale dřívější záznamy jméno nesou, což je obvyklý právní důvod držení
bezpečnostního logu), jména lidí na sledovaných serverech (root relace, AI relace) a API klíče, které osoba vytvořila
(fungují dál, nahradí se jen „vytvořil“). Dříve pořízené zálohy data obsahují, dokud se nesmažou nebo nevyprší.

## API

| Metoda | Cesta | Popis |
|---|---|---|
| GET | `/api/backups` | zálohy, plán a přehled retence |
| POST | `/api/backups` | vytvořit zálohu hned |
| GET | `/api/backups/<name>` | stažení — jen přihlášený superadmin, API klíče a klientský klíč dostanou 403 |
| DELETE | `/api/backups/<name>` | smazání |
| POST | `/api/backups/<name>/verify` | ověření kontrolních součtů a integrity databází |
| GET | `/api/gdpr/users` | známí uživatelé Sentinelu |
| GET | `/api/gdpr/export?username=` | údaje osoby jako JSON |
| POST | `/api/gdpr/erase` | `{username, confirm}`: výmaz a pseudonymizace |
