# Aktualizace z balíčku `sentinel`

Od verze 2026.12.183 se balíček serveru jmenuje **`sentinel-commander`**. Agent, Alert a ostatní balíčky si jména nechávají.

Je to čistý řez: staré jméno služby ani staré cesty potom nefungují. Žádný alias ani odkazy nezůstávají.

## Co se mění

| Dříve | Nyní |
|---|---|
| balíček `sentinel` | `sentinel-commander` |
| `sentinel.service` | `sentinel-commander.service` |
| `/opt/Sentinel` | `/opt/sentinel-commander` |
| `/var/lib/sentinel` | `/var/lib/sentinel-commander` |
| `/var/log/sentinel` | `/var/log/sentinel-commander` |
| uživatel a skupina `sentinel` | `sentinel-commander` |
| `/etc/logrotate.d/sentinel-security` | `/etc/logrotate.d/sentinel-commander-security` |
| `/etc/sudoers.d/sentinel-restart` | `/etc/sudoers.d/sentinel-commander-restart` |

**Beze změny:** `/etc/sentinel` (nastavení a certifikáty serveru i ostatních součástí), účet `sentinel`, pod kterým se server hlásí přes SSH na sledované stroje, tamní `/usr/local/sbin/sentinel-update`, Python modul (`python -m sentinel`).

## Než začnete

1. Zazálohujte databázi ([Údržba](maintenance.md)).
2. Najděte všechno své, co jmenuje staré cesty nebo službu: role Ansible, zálohy, monitoring, sběrače logů, cron, skripty, seznam sledovaných služeb v `agent_config.yaml`. To je potřeba upravit (seznam níže).
3. Během aktualizace smí na stroji pod uživatelem `sentinel` běžet jen server (žádný shell, SSH relace ani časovač): přesun jinak odmítne a procesy vyjmenuje.
4. Aktualizace staví nové Python prostředí vedle starého: potřebuje síť a zhruba tolik volného místa, kolik zabírá `/opt/Sentinel/venv`.

## Když je `/opt/Sentinel` připojený (mount)

Bind mount (i jiné připojení) na `/opt/Sentinel` způsobí, že přesun odmítne začít (`file systems are mounted below the old paths`). Na dobu aktualizace ho nahraďte symbolickým odkazem. Funguje to jen tehdy, když je připojený adresář na **stejném souborovém systému jako `/opt`**; na jiném přesun odmítne také a data je potřeba nejdřív přesunout zpět na systémový disk.

V příkladu je připojeným adresářem `/srv/sentinel`. Před instalací:

```bash
sudo systemctl stop sentinel
sudo umount /opt/Sentinel && sudo rmdir /opt/Sentinel
sudo ln -s /srv/sentinel /opt/Sentinel
# zakomentujte řádek tohoto připojení v /etc/fstab
sudo systemctl start sentinel
```

Potom aktualizujte podle návodu níže. Aktualizace přesune data **pryč** z `/srv/sentinel` do `/opt/sentinel-commander`. Mají-li být znovu na svém místě, obnovte potom mount na nové cestě:

```bash
sudo systemctl stop sentinel-commander
sudo mv /srv/sentinel /srv/sentinel.left           # co se nepřesunulo; před smazáním zkontrolujte
sudo mv /opt/sentinel-commander /srv/sentinel
sudo mkdir /opt/sentinel-commander
sudo mount --bind /srv/sentinel /opt/sentinel-commander
# do /etc/fstab: /srv/sentinel /opt/sentinel-commander none bind 0 0
sudo rm -f /opt/Sentinel                           # odkaz, pokud tam ještě je
sudo systemctl start sentinel-commander
```

Totéž platí pro každé `/opt/Sentinel`, které je symbolickým odkazem: obsah se přesune, odkaz i jeho adresář zůstanou a výpis to uvede. Až odkaz nebudete potřebovat, smažte ho (`rm` výše).

## Aktualizace

```bash
# Debian, Ubuntu
sudo apt-get update && sudo apt-get install sentinel-commander
sudo apt-get purge sentinel        # až nový běží; žádná data nemaže

# RHEL a odvozené (starý balíček odstraní tatáž transakce)
sudo dnf install sentinel-commander
```

Na Debianu to `apt upgrade` neudělá: balíček má nové jméno. Na RHEL `dnf upgrade` ano (nový balíček starý nahrazuje), proto upravte automatizaci **dřív**, než se balíček na stroj dostane.

Co balíček udělá, v tomto pořadí:

1. postaví nové Python prostředí, stará služba mezitím běží;
2. zastaví `sentinel.service` a zamaskuje ji, aby ji nic nespustilo nad stěhovanými daty (vlastní `sentinel.service` v `/etc/systemd/system` odloží stranou);
3. přesune (přejmenuje, nikdy nekopíruje ani nemaže) data, logy a vaše vlastní soubory z `/opt/Sentinel`. Programové soubory (`.py`, `.so`, `.pth`), které nenainstaloval balíček, se přesouvají jen z adresářů pluginů (`sentinel/plugins` a ty, které jmenuje `config.yaml`); ostatní zůstanou na místě a ohlásí se;
4. předá je uživateli `sentinel-commander`, dá mu tytéž položky ACL, jaké tam má uživatel nebo skupina `sentinel` ([viz níže](#polozky-acl)), a v `/etc/sentinel/config.yaml` přepíše tři staré cesty;
5. přenese vaše drop-iny ke `sentinel.service`, upraví místní jednotky a soubory logrotate, které používají staré cesty, a kopii všeho změněného uloží do `/var/lib/sentinel-commander-migration/backup`;
6. spustí `sentinel-commander.service` a chvíli ji sleduje;
7. vypíše soubory, které neměnil a které staré cesty dál zmiňují (`soubor:řádek`) — ty upravte sami.

Cesta v jednotce nebo drop-inu k souboru, který zůstal na starém místě (programový kód, který nenainstaloval balíček, soubor starého agenta), zůstane, jak byla, a jednotka i cesta se vypíší: soubor přesuňte a cestu upravte sami.

Výpis také uvádí, s výzvou ke kontrole, pravidla sudoers a polkit (`/etc/sudoers`, `/etc/sudoers.d`, `/etc/polkit-1/rules.d`), která stále jmenují uživatele `sentinel`. Nikdy se nemění. Pravidlo pro vzdálený SSH účet `sentinel` (stroj je zároveň sledovaný) je v pořádku; pravidlo určené serveru musí nově jmenovat `sentinel-commander`.

### Položky ACL

Adresář, do kterého zapisuje jiný program (například skript roota zapisující logy: soubory `root:root` 0640, výchozí ACL `group:sentinel`), může server číst jen díky staré skupině. Kde má soubor nebo adresář, **se kterým aktualizace pracuje** (data, logy, přesunuté soubory v `/opt/sentinel-commander`, `/etc/sentinel`, `/etc/sentinel-kb`), položku ACL pro uživatele nebo skupinu `sentinel`, přidá se stejná položka pro `sentinel-commander`, v přístupovém i výchozím ACL. Původní položky zůstávají a závěrečný výpis místa uvede. Návrat zpět přidané položky odstraní.

Na adresáře jinde se nesahá: položku tam přidejte sami, například `sudo setfacl -R -m g:sentinel-commander:rX -d -m g:sentinel-commander:rX /srv/logs`. Skript, který dál zapisuje do staré cesty `/var/log/sentinel`, je potřeba přepsat na novou.

Po úspěšné aktualizaci a při každé instalaci balíčku se `/var/log/sentinel-commander` uzavře pro „všechny ostatní“. Sběrač logů, který ho četl tímto způsobem, potřebuje položku ACL nebo členství ve skupině `sentinel-commander`.

Potom zkontrolujte:

```bash
systemctl status sentinel-commander
systemctl show sentinel-commander -p NRestarts     # 0
```

## Když se to nepovede

Starý server se vrátí a běží dál, data jsou tam, kde byla. Opravte, co hlásí zpráva, a spusťte znovu:

```bash
sudo dpkg --configure sentinel-commander       # Debian, Ubuntu
sudo dnf reinstall sentinel-commander          # RHEL
```

Dokud se to nepodaří, balíček `sentinel` na Debianu **neodstraňujte ani nepurgujte**.

Když se na RHEL nepodaří vrátit všechno, stará služba se nespustí a kopie starého programu a jeho jednotky zůstane v `/opt/Sentinel.rpm-keep`. Nemažte ji; řiďte se zprávou a spusťte znovu `dnf reinstall sentinel-commander`.

Přesun se vůbec nezačne (a nic nezmění), když nějaký soubor existuje na starém i novém místě, když je na staré cestě nebo pod ní něco připojeno ([`/opt/Sentinel` jako mount](#kdyz-je-optsentinel-pripojeny-mount)), nebo když jsou obě místa na různých souborových systémech.

Když při vracení existuje nějaký soubor na obou místech (mezitím něco spustilo starý server a ten založil prázdnou databázi), nic se nepřepíše: zpráva obě cesty vypíše a obě služby zůstanou zastavené. To, co vzniklo mezitím, smažte nebo přejmenujte a příkaz spusťte znovu.

## Návrat zpět

```bash
sudo apt-get remove sentinel-commander         # RHEL: sudo dnf remove sentinel-commander
sudo python3 /var/lib/sentinel-commander-migration/migrate.py revert
# Debian, starý balíček ještě není purgovaný: stará služba znovu běží.
# Jinak nainstalujte předchozí verzi a spusťte ji:
sudo apt-get install sentinel=2026.12.182-1    # RHEL: sudo dnf install sentinel-2026.12.182
sudo systemctl enable --now sentinel
```

Data zapsaná novou verzí se vrátí spolu s ostatními. Samotná databáze se zpět nepřevádí; kdyby s ní starší verze měla potíže, použijte zálohu.

## Upravte si automatizaci

- Jméno balíčku, služby, cesty a uživatele podle tabulky (`systemctl`, `journalctl -u`, `apt-mark hold`, výjimky dnf).
- Šablony `config.yaml`: `log_dir`, `data_dir`, `knowledge_base_file`, `plugin_dir`, `ssh.key_path`, `geoip_db`. Hodnota, která stále jmenuje přesunutou cestu, se čte jako nová a při startu se nahlásí, aby zapomenutá šablona server nezastavila.
- Soubory v `/etc/sentinel` musí číst skupina `sentinel-commander`. Na aktualizovaném stroji je uživatel serveru i členem staré skupiny `sentinel`, takže šablona, která ji stále nastavuje, funguje dál.
- Drop-iny: `/etc/systemd/system/sentinel-commander.service.d/`. Soubory ponechané v `sentinel.service.d/` nemají účinek.
- Služby sledované agentem na stroji serveru: `sentinel` → `sentinel-commander`.
- Zálohy a sběrače logů: `/var/lib/sentinel-commander`, `/var/log/sentinel-commander`, `/opt/sentinel-commander/data`. Adresář logů už nečte každý místní účet.
