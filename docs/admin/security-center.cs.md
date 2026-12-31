# Security Center

Co je slabé na každém stroji s agentem, v jedné tabulce. Jen pro administrátory: je to mapa slabých míst.

## Odkud se data berou

Agent čte (a nic nemění): operační systém a konec jeho podpory, jádro, zda čeká restart, zda platí firewall
(firewalld, ufw, nftables, iptables), zda běží fail2ban a kolik adres drží, **efektivní** nastavení SSH (`sshd -T`:
`PermitRootLogin`, `PasswordAuthentication`, `PermitEmptyPasswords`) a jména účtů s prázdným heslem nebo s UID 0 kromě
roota. Žádné heslo ani hash se nečte ani neposílá. Obraz se pošle, když se změnil, a nejméně jednou denně; jinak jen
otisk. Sentinel ho spojí s výsledky [Zranitelností](vulnerabilities.md).

## Jak číst stránku

Otevřete ji z levé nabídky (**Bezpečnost → Security Center**). Je to samostatná stránka v hlavní ploše. Tabulka se obnovuje
každou minutu.

* Tlačítka s počty: **Vše**, **Vysoké**, **Střední**, **Nízké**, **V pořádku**. Kliknutím na úroveň se ukážou jen její
  stroje, dalším kliknutím všechny.
* Pod nimi jedno tlačítko za každé slabé místo, které někde existuje (s počtem); funguje stejně.
* Jeden řádek na stroj, nejohroženější první. Záhlaví tabulky a sloupec se jménem stroje zůstávají při posouvání na místě.

| Sloupec | Co ukazuje |
|---|---|
| **Stroj** | jméno |
| **Cluster** | jeho cluster; nabízí se, jen když ho některý stroj má |
| **Riziko** | číslo rizika s barvou úrovně |
| **Systém** | systém a jeho podpora (`podporováno`, `brzy končí` = do 180 dnů, `konec podpory`, `neznámé`) |
| **Firewall** | který platí, nebo *ne* |
| **fail2ban** | zda běží a kolik adres drží |
| **SSH** | jak se jde přihlásit: *heslem*, *jen klíčem*, a zda i root; přesné nastavení ukáže najetí myší |
| **Zneužívané** | zranitelnosti zneužívané v praxi (KEV) |
| **Kritické** | kritické zranitelnosti |
| **Co je slabé** | slabá místa a u kolika je riziko přijaté |

Vybírají se tlačítkem **Sloupce** v záhlaví stránky; výběr si pamatuje prohlížeč. *Výchozí sloupce* je zase ukážou všechny.

Jak se riziko počítá (body se sčítají; od 6 vysoké, 3 až 5 střední, 1 až 2 nízké):

| Slabé místo | Body |
|---|---|
| Jiný účet s UID 0, zneužívaná (KEV) zranitelnost | 4 |
| Účet bez hesla, SSH povoluje prázdná hesla, root heslem přes SSH, systém bez podpory | 3 |
| Kritická zranitelnost, žádný firewall | 2 |
| Podpora končí do 180 dnů, SSH heslem, čeká restart, bez fail2ban | 1 |

Data o konci podpory jsou tabulka uvnitř agenta (Debian, Ubuntu, RHEL, Rocky, AlmaLinux, CentOS, Fedora). Systém,
který nezná, je `neznámé` a nikdy se nepočítá jako podporovaný.

## Seznam: hledání, řazení, filtry, seskupení, export

* **Hledání** přes stroj, systém, cluster a slabé místo (musí sedět všechna slova), **řazení** kliknutím na hlavičku
  sloupce, **filtry** úrovně rizika, systému a clusteru a tlačítko za každé slabé místo.
* **Seskupit podle clusteru** ukáže u každého clusteru hlavičku, kolik strojů je vysokých, středních, nízkých a v pořádku.
* **Sdílet pohled** zkopíruje odkaz přesně na to, co vidíte: hledání, filtry, řazení, seskupení, sloupce i otevřený stroj.
  Jsou v adrese stránky (`#security?level=high&…`), takže funguje i záložka v prohlížeči. Odkaz nenese žádná data a otevře
  se jen administrátorovi. Sloupce z odkazu nezmění vlastní výběr čtenáře.
* **Export** má tři položky, všechny se současnými filtry: *CSV: zobrazené sloupce*, *CSV: všechny údaje* (všechny hodnoty,
  i ze skrytých sloupců) a *Report k tisku*, tisknutelná stránka (vytiskněte do PDF pro dodavatele).
* **Výběr a hromadné akce.** Zaškrtněte stroje a pak **Přijmout riziko** (slabé místo se přijme na všech na daný počet dní
  nebo do vrácení, s **povinnou poznámkou**, která se zapíše do auditu; nález se zavře a slabé místo se už nepočítá do
  rizika, seznam ho ukáže jako přijaté), **Ignorovat nález** (totéž jako ruční ignorování nálezu) nebo **Kopírovat seznam**.

## Jeden stroj podrobně

Klikněte na řádek (nebo na tlačítko **Otevřít v Security Center** u nálezu Security Center) a otevře se okno stroje:

| Záložka | Co ukazuje |
|---|---|
| **Přehled** | systém a konec podpory, jádro, dobu běhu, restart, firewall, fail2ban, nastavení SSH, účty; pod tím každé **slabé místo** s vysvětlením, proč vadí, **příkazy, které ho opraví** (text ke čtení a kopírování, Sentinel je nikdy nespouští; řídí se rodinou systému) a tlačítko pro přijetí rizika; přijatá rizika s poznámkou, kým a do kdy, a **Vrátit** |
| **Zranitelnosti** | všechny zranitelnosti stroje s hledáním, filtrem podle závažnosti, „lze opravit“ a „zneužívané (KEV)“, řazením podle libovolného sloupce a CSV |
| **Balíčky** | celý nainstalovaný seznam s hledáním, řazením a CSV |
| **Nálezy a historie** | aktivní a nedávno vyřešené nálezy stroje a **časová osa postoje** (kdy slabé místo přibylo nebo zmizelo; první zjištění je základ) |
| **AI analýza** | tlačítko, které dá AI postoj a nejhorší zranitelnosti s opravou a ukáže prioritizovaný plán. Co stroj nahlásil, jde modelu jako nedůvěryhodná data; odpověď je návrh |

Vidí to jen administrátoři. Vše, co přichází ze stroje, se zobrazuje jako text.

## API (okno stroje)

| Metoda | Cesta | Role | Popis |
|---|---|---|---|
| GET | `/api/security_center/host/<host>` | admin | Vše o jednom stroji: postoj, slabá místa, příkazy oprav, zranitelnosti, balíčky, nálezy, časová osa |
| POST | `/api/security_center/accept` | admin | `{hosts, flag, note, days}`: přijmout slabé místo (poznámku vyžaduje okno; 0 dní = do vrácení) |
| POST | `/api/security_center/revoke` | admin | `{host, flag}` |
| POST | `/api/security_center/host/<host>/analyze` | admin | AI analýza stroje |

## Stroje bez agenta (síťový pohled)

Stroj, který nemá agenta (NAS, router, stroj vypnutý většinu času), v tabulce není, ale slabinu mít může: otevřený port.
Když je zapnutý **síťový pohled**, Sentinel zkusí obyčejné **TCP spojení** na zhruba 35 běžných portů těchto strojů (bez
přihlášení, bez SSH, bez přihlašovacích údajů, nečte se nic kromě první řádky, kterou pár serverů vypíše) a vypíše je
pod tabulkou: připojeno nebo bez spojení (a kdy byl naposledy vidět), otevřené porty a **rizikové** (telnet, ftp, smb, rdp, vnc,
NFS, rpcbind, databáze, MQTT) označené.

**Bez nastavení je vypnutý** a nikdy se nedotkne adresy mimo `allowed_ranges` ani stroje, který má agenta (podle jména
nebo adresy). Nezakládají se z něj žádné nálezy.

```yaml
agentless_scan:
  enabled: true
  allowed_ranges: ["192.0.2.0/24"]   # povinné: nic mimo se nikdy nezkouší
  hosts_file: /etc/hosts               # stroje k prohlédnutí (jméno a adresa na řádek), a/nebo:
  hosts: ["tiskarna=192.0.2.50"]
  ignore: ["router*"]                  # jména nebo adresy, které vynechat
  interval_hours: 6
  ports: [22, 80, 443]                 # volitelné; výchozí seznam má asi 35 běžných portů
```

## Nálezy a notifikace

Jednou za hodinu Sentinel slabá místa promění v nálezy, **jeden nález na stroj a slabé místo** (klíč
`SECCENTER|<stroj>|<místo>`), vidět v seznamu Bezpečnost:

| Slabé místo | Závažnost | Kam jde |
|---|---|---|
| Jiný účet s UID 0, účet s prázdným heslem | kritická | kategorie Bezpečnost, hned |
| SSH povoluje prázdná hesla, root heslem přes SSH, systém bez podpory, zneužívaná (KEV) zranitelnost **s opravou** | vysoká | kategorie *Security Center* |
| Podpora končí do 180 dnů, kritická zranitelnost **s opravou** | střední | kategorie *Security Center* |
| SSH heslem, bez firewallu, bez fail2ban | nízká | kategorie *Security Center* |

Kategorie *Security Center* chodí ve výchozím stavu v **denním souhrnu** (v Moje notifikace ji lze přepnout na hned).
Nález se **sám zavře**, když slabé místo zmizí (při dalším vyhodnocení po instalaci opravy nebo změně nastavení); lze ho
také ignorovat. Zranitelnost bez opravy nález není. Čekající restart v tom není: hlásí ho sám agent. Bezpečnostní stav, který 3 dny nepřišel,
se nehodnotí. Zneužívaným (KEV) a kritickým zranitelnostem stačí seznam balíčků, takže se hlásí i u stroje bez aktuálního bezpečnostního stavu (Sentinel 2026.12.186); zavřou se, když je novější seznam balíčků už neobsahuje nebo když stroj přestane seznam posílat ([Zranitelnosti](vulnerabilities.md)).

## Nastavení (Sentinel, `security_center`)

| Klíč | Výchozí | Význam |
|---|---|---|
| `enabled` | `true` | zakládat nálezy (okno funguje tak či tak) |
| `exclude_hosts` | `[]` | vzory jmen strojů (`mgmt*`), které nálezy nedostanou; okno je dál ukazuje a už otevřené nálezy se zavřou |
| `exclude_keep` | `[]` | slabá místa hlášená i u strojů z `exclude_hosts`: `kev` (zneužívané zranitelnosti s opravou) a `critical_cve`; od Sentinelu 2026.12.190 |

## Nastavení (agent)

| Klíč | Výchozí | Význam |
|---|---|---|
| `checks.posture.enabled` | `true` | číst a posílat postoj |
| `checks.posture.interval_hours` | `6` | jak často se čte (nejméně 1) |

## API

| Metoda | Cesta | Role | Popis |
|---|---|---|---|
| GET | `/api/security_center` | admin | Stroje s postojem, slabými místy a rizikem; počty pro dlaždice |
