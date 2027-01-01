# Služby dne

Sentinel umí přečíst, kdo má službu, z tabulky Google, ve které ji lidé plánují, a ukázat to v horní liště všem přihlášeným. Kritický nález pak dostane i ten, kdo má službu (úroveň L2), ať má vlastní hodiny nastavené jakkoli. Sentinel tabulku jen čte, plánuje se dál v ní. Bez sekce `duty` v `config.yaml` nic z toho není: ani položka v menu, ani požadavky na Google.

## Jak tabulka vypadá

Pro každý měsíc jeden list pojmenovaný rokem a měsícem (`202612`). V řádcích 4 až 34 je ve sloupci A datum, ve sloupci C zkratka člověka na úrovni L1 a ve sloupci D na úrovni L2. To všechno se dá níže změnit.

- Datum může mít kolem oddělovačů mezery nebo být bez roku (`16. 12.`). Když má list první měsíc (`12/31/2026`), Sentinel to pozná z celého listu.
- Sloučená buňka platí pro všechny své řádky. Když je datum v listu dvakrát, má službu každý, kdo je u něj zapsaný.
- V jedné buňce může být víc lidí oddělených `/`, `,`, `;`, `+` nebo novým řádkem. Službu mají všichni.

## Klíč

1. V [konzoli Google Cloud](https://console.cloud.google.com/) založte projekt, nebo použijte existující, a zapněte v něm **Google Sheets API**.
2. V **IAM & Admin → Service Accounts** vytvořte servisní účet. Žádnou roli v projektu nepotřebuje.
3. Na jeho kartě **Keys** zvolte **Add key → Create new key → JSON**. Soubor se stáhne jen jednou.
4. Otevřete tabulku, **Sdílet**, a zadejte adresu servisního účtu (`…@….iam.gserviceaccount.com`) jako **Čtenář**. Tabulku nezveřejňujte.
5. Nahrajte soubor na server tak, aby ho četla jen služba:

```bash
install -m 0640 -o root -g sentinel-commander key.json /etc/sentinel/duty-google.json
```

Klíč patří jen do tohoto souboru, nikdy do `config.yaml`. Sentinel ho nezapisuje do logu, databáze ani zálohy, kopii si proto uložte k ostatním klíčům. Když unikne, smažte ho na kartě **Keys** a vytvořte nový.

Server se musí dostat přímo na `oauth2.googleapis.com` a `sheets.googleapis.com`, port 443. Proxy z prostředí serveru se nepoužije.

## Nastavení

```yaml
duty:
  url: "https://docs.google.com/spreadsheets/d/<id>/edit"
  key_file: /etc/sentinel/duty-google.json
  people:
    ABC: login1
    DEF: login2
```

| Volba | Výchozí | Význam |
|---|---|---|
| `url` | povinné | Adresa tabulky zkopírovaná z prohlížeče |
| `key_file` | povinné | Celá cesta ke klíči |
| `people` | prázdné | Zkratka v tabulce: přihlašovací jméno. Zkratky jako `NO` nebo `ON` musí být v uvozovkách |
| `sheet` | `"%Y%m"` | Název listu pro měsíc |
| `range` | `"A4:D34"` | Čtené buňky, nejvýš 1000 řádků |
| `columns` | `{date: A, l1: C, l2: D}` | Sloupce s datem a úrovněmi; jedna úroveň může chybět |
| `date_formats` | `["%d.%m.%Y", "%d/%m/%Y", "%d. %m. %Y", "%Y-%m-%d"]` | Jak jsou zapsaná data |
| `hours` | `"08:00-16:00"` | Hodiny služby v čase serveru; konec před začátkem znamená další den |
| `days` | `[mon, tue, wed, thu, fri]` | Dny, kdy se služba čeká. Jiný den platí, jen když je v tabulce někdo zapsaný |
| `notify` | `{l2: critical}` | Která úroveň dostává ve službě nálezy a od jaké závažnosti. `{}` = nikdo, služba se jen ukazuje |

Chyba v sekci server nezastaví: služby se vypnou a log i nález řeknou, co je špatně.

## Lidé

Přihlašovací jméno je to, kterým se člověk přihlašuje, z LDAP nebo z místního účtu Sentinelu. Na velikosti písmen nezáleží. Zkratka, která sama obsahuje oddělovač, třeba `A/B`, musí být v `people` celá. Jméno se bere z LDAP; když LDAP neodpovídá, zůstane poslední známé, jinak se ukáže přihlašovací jméno. V buňce může být i přímo přihlašovací jméno. Podle tabulky nikdy nevznikne účet ani role.

Superadmin vidí všechny zkratky a co je s nimi špatně v okně **Služby**, část **Zkratky a účty**. Totéž je v jednom nálezu; čtou ho i prohlížející, proto jsou v něm zkratky a počty, ne přihlašovací jména:

| Problém | Co s tím |
|---|---|
| Zkratka bez přihlašovacího jména | Doplňte ji do `people`, nebo opravte tabulku |
| Přihlašovací jméno bez účtu | Opravte `people`; jméno není v LDAP ani mezi účty Sentinelu |
| Zablokovaný účet | Povolte ho, nebo naplánujte někoho jiného |
| Má službu, ale nemá nastavená upozornění | Člověk si zvolí cestu v **Moje notifikace** |
| Má službu, ale jeho role upozornění nedostává | Upozornění chodí jen rolím admin a superadmin |
| Řádky se jménem, ale bez data toho měsíce | Opravte datum v řádku s uvedeným číslem |
| Pracovní dny bez zapsané služby | Někoho zapište. O svátku nález ignorujte: jen kvůli těmto dnům žádná zpráva nechodí a po posledním z nich se nález zavře sám |

## Kdo dostane zprávu

Kdo má službu, dostane nález dané závažnosti bez ohledu na vlastní nastavení: hodiny, kategorie, nejnižší závažnost ani filtr **Jen hosty / clustery** službu neomezují. Jde hlavní cestou té kategorie, a když se odeslání nepovede, záložní; když kategorie nevede nikam, použije se hlavní cesta jiné. Role a přidělené stroje platí dál. Kdo zprávu dostává už tak, nedostane ji dvakrát, ani hned, ani v denním souhrnu. Pro ostatní se nic nemění.

Kdo má aplikaci v telefonu, dostane do ní i dny svých služeb, šifrované jako ostatní zprávy.

### Na začátku služby

Když služba začne, dostane člověk jednu zprávu o otevřených kritických nálezech: kolik jich je a prvních pět i se stroji. Odložené, ignorované a potvrzené nálezy a ty, které vidět nesmí, v ní nejsou. Když není otevřené nic, zpráva nepřijde. Posílá se jednou za den každému člověku, i když se Sentinel spustí až během služby nebo když ho do ní někdo zapíše během dne. Počítají se nálezy ohlášené jako kritické, i když je jejich vlastní závažnost nižší (třeba stroj, který neodpovídá).

## Když se čtení nepovede

Sentinel čte tento a příští měsíc jednou za hodinu a po změně `config.yaml`. Když se čtení nepovede, platí poslední kopie a okno řekne, z kdy je. Po 24 hodinách bez úspěšného čtení vznikne nález. Když zmizí list tohoto měsíce nebo v něm nejde přečíst žádné datum, vznikne nález hned a platí poslední kopie téhož měsíce. Bez kopie to řekne horní lišta rovnou, jiný měsíc Sentinel místo něj nikdy nepoužije. Chybějící list příštího měsíce není chyba.

| Hlášení | Obvyklá příčina |
|---|---|
| Google neodpovídá | Server se na Google přímo nedostane |
| Google klíč odmítá | Klíč byl smazán, nebo jdou špatně hodiny serveru |
| Servisní účet nesmí tabulku číst | Tabulka s ním není sdílená, nebo není zapnuté Google Sheets API |
| Tabulka neexistuje | Špatná `url` |

`GET /api/duty?month=2026-12` vrací totéž co okno, viz [popis API](../dev/api.md). Přihlašovací jména jsou jen v odpovědi pro superadmina.
