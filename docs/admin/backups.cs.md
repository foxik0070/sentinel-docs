# Zálohy a retence

Menu **Nástroje → Zálohy a retence** (jen superadmin).

## Zálohy

**Vytvořit zálohu** zapíše jeden archiv do `<state dir>/backups/` (práva 0600). Obsahuje konzistentní kopii každé
databáze Sentinelu (stav, zranitelnosti, audit, historie notifikací) pořízenou online zálohou SQLite, takže služba běží
dál, a `manifest.json` se sha256 každého souboru. **Stáhnout** a **Smazat** dělají, co říkají; vše se zapisuje do
[auditu](audit.md).

```yaml
backup:
  enabled: true          # plánované zálohy (kontrola každou hodinu); výchozí vypnuto
  interval_hours: 24
  keep: 7                # nejstarší se mažou
  public_key: "age1..."  # šifruje zálohy, viz níže; bez něj jsou nešifrované
  include_config: true   # výchozí; false = jen databáze
  dir: /var/backups/sentinel   # výchozí <state dir>/backups
```

**Ve výchozím stavu leží zálohy na stejném disku jako data.** Taková záloha nepřežije disk. Archivy kopírujte jinam (stáhněte je po přihlášení do webového rozhraní, API klíčem to nejde, nebo nasměrujte `dir` na připojené
vzdálené úložiště).

### Co v záloze je

| | Šifrovaná (`public_key` je nastavený) | Nešifrovaná |
|---|---|---|
| databáze | ano | ano |
| `config.yaml`, `secret_key`, klíč pro podpis schválení, `known_hosts` | ano | ano |
| zbytek `/etc/sentinel` (klíče TLS, `ai-gateway.yaml`, klíč Googlu pro [služby dne](duty.md)), klíč SSH, datový adresář, nahrané dokumenty | ano | ne, jen je vypíše |
| soubory, na které konfigurace ukazuje jinam (certifikáty, CA), drop-iny služby | ano, obnoví se stranou | ne, jen je vypíše |

Nešifrovaný archiv je stejně citlivý jako soubory v něm; nastavte klíč. Služba nemá práva roota a uloží jen to, co smí číst. Okno
**vypíše každý soubor, který v nejnovější záloze chybí, a proč**. Soubor, který služba nesmí číst, doplníte tak, že čtení povolíte její
skupině, například:

```bash
sudo chgrp sentinel-commander /etc/sentinel/ai-gateway.yaml && sudo chmod 640 /etc/sentinel/ai-gateway.yaml
```

V žádné záloze není: konfigurace reverzní proxy a její certifikáty, index znalostní báze (vytvoří se znovu) a jiné stroje, třeba služba
upozornění.

### Šifrování záloh

Archiv se šifruje **veřejným** klíčem; otevře ho jen **soukromý** klíč a ten na serveru nikdy nezůstává. Formát je stejný jako u nástroje
[age](https://age-encryption.org) (X25519, ChaCha20-Poly1305), archiv tedy otevřete i bez Sentinelu.

1. Vyrobte dvojici klíčů. Buď na serveru, v terminálu:

    ```bash
    cd /opt/sentinel-commander && sudo venv/bin/python3 -m sentinel --new-backup-key
    ```

    Soukromý klíč ukáže **jednou** a veřejný zapíše do `config.yaml`. Nebo na svém počítači spusťte `age-keygen -o sentinel-backup.txt`
    a řádek `public key` dejte do `backup.public_key`.
2. Soukromý klíč uložte do trezoru, nejméně na dvě místa mimo server. **Bez něj zálohu neotevře nikdo.**
3. Když `config.yaml` zapisuje nástroj jako Ansible, doplňte `backup.public_key` i tam, jinak zmizí.
4. V okně porovnejte otisk klíče, stiskněte **Vytvořit zálohu** a podívejte se, co v ní chybí. Pak jednou vyzkoušejte kontrolu s klíčem
   (níže).

Otisk klíče je i v názvu archivu: `sentinel_backup_<čas>.<otisk>.tar.gz.age`. Malý soubor `.json` vedle něj říká, kdy záloha vznikla a co v ní
chybí; obsah v něm není a obnova ho nepotřebuje.

- **Nový klíč:** spusťte příkaz znovu. Starší archivy dál otevře starý soukromý klíč; schovejte ho, dokud nezmizí. V jednom souboru mohou být oba
  klíče, každý na svém řádku.
- **Dřívější nešifrované archivy** mizí postupně podle `keep`. Chcete-li se jich zbavit dřív, smažte je v okně.
- **Když zálohu nejde zašifrovat, nevznikne žádná** a nález `backup_failed` řekne proč. Nešifrovaná místo ní nikdy nevznikne.
- Veřejný klíč šifruje, nepodepisuje: archiv, který půjde otevřít, vyrobí každý, kdo ho zná. Obnovujte jen archivy, u kterých víte, odkud jsou.

### Kontrola zálohy

**Ověřit** v okně (a jednou týdně [vlastní kontrola](self-check.md)) přečte celý archiv a na živá data nesáhne. U nešifrovaného porovná kontrolní
součty a spustí `integrity_check` nad každou databází. Šifrovaný na serveru otevřít nejde: ověří se, že se soubor od vytvoření nezměnil. Databáze se
zkontrolovaly před zašifrováním. Že ho klíč opravdu otevře, ukáže jen kontrola se soukromým klíčem, nejlépe na jiném stroji s nainstalovaným Sentinelem:

```bash
sudo venv/bin/python3 -m sentinel --check-backup SOUBOR --identity SOUBOR_S_KLICEM
```

## Obnova

Záměrně ne tlačítkem: za běhu služby jsou databáze otevřené.

1. Nainstalujte balíček `sentinel-commander` stejné nebo novější verze (na původním stroji už je).
2. Zkopírujte na stroj archiv a soubor se soukromým klíčem, třeba do `/root`.
3. Zastavte službu: `sudo systemctl stop sentinel-commander`.
4. Obnovte:

    ```bash
    cd /opt/sentinel-commander && sudo venv/bin/python3 -m sentinel --restore-backup /root/SOUBOR.tar.gz.age --identity /root/SOUBOR_S_KLICEM
    ```

    Kde už Sentinel nastavený je nebo běžel, příkaz se odmítne spustit; přidejte `--replace`. Nahrazené soubory zůstanou jako `*.pre-restore`.
5. Přečtěte si konec výpisu: které soubory v záloze nebyly a které čekají v `<state dir>/restored-outside`, protože ležely mimo adresáře Sentinelu. Ty
   zkopírujte ručně.
6. Vypíše-li soubory s přístupovým seznamem (ACL), nainstalujte balíček znovu; seznamy nastaví.
7. `sudo systemctl start sentinel-commander`, přihlaste se a zkontrolujte nálezy a okno **Zálohy a retence**.
8. Soukromý klíč ze stroje smažte, později i soubory `*.pre-restore`.

Celý archiv se nejdřív rozbalí a ověří; když něco nesouhlasí (jiný klíč, poškozená část, málo místa), nezapíše se nic. Vlastníci a práva se vrátí, jak byli.
`--databases-only` obnoví jen databáze a konfiguraci i klíče stroje nechá být: pro poškozenou databázi. Nešifrovaný archiv obnoví tentýž příkaz bez
`--identity`.

Bez Sentinelu: `age -d -i SOUBOR_S_KLICEM SOUBOR.tar.gz.age | tar -xz`.

Po obnově databáze starší než spárování telefonu vypadá telefon připojeně, ale nic nedostává. Každý ať se podívá do **Moje notifikace** a chybějící telefon znovu spáruje; Sentinel to asi do hodiny nahlásí jako `notify_app_phones` a po týdnu staré spárování sám zruší. Když `secret_key` není původní, vložte znovu klíč zdroje služby upozornění a spárujte znovu všechny telefony.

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
| POST | `/api/backups/<name>/verify` | ověření kontrolních součtů a integrity databází; u šifrované `not_verified` říká, na co je potřeba soukromý klíč |
| GET | `/api/gdpr/users` | známí uživatelé Sentinelu |
| GET | `/api/gdpr/export?username=` | údaje osoby jako JSON |
| POST | `/api/gdpr/erase` | `{username, confirm}`: výmaz a pseudonymizace |
