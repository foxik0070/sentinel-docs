# Služba upozornění (sentinel-notify)

![notify](../assets/visuals/notify.webp)

**sentinel-notify** je malá služba, která nosí upozornění ze Sentinelu do [aplikace Sentinel](app.md) v telefonu. Telefonu stačí internet, nepotřebuje VPN, a samotný Sentinel zůstává zavřený. Služba stojí mezi nimi a to, co nosí, nepřečte. Nepoužívá Firebase ani jinou službu Googlu.

!!! info "Veřejný balíček teprve vyjde"
    sentinel-notify 2026.12.001 zatím nemá veřejný balíček, vyjde spolu s verzí 2026.12.008 aplikace. Sentinel 2026.12.196 a novější ho už podporuje a dokud ho superadmin nenastaví, nic se nemění.

```mermaid
flowchart LR
    S1["Sentinel"] -->|"HTTPS, klíč zdroje<br/>zašifrovaný obsah"| N["sentinel-notify"]
    S2["další Sentinel"] -->|"HTTPS, klíč zdroje"| N
    N -->|"spojení otevírá<br/>telefon"| P1["telefon A"]
    N --> P2["telefon B"]
```

- **Jen jedním směrem.** Zprávy jdou ze Sentinelu do telefonu, zpátky se nic neposílá. Sentinel se nikdy nedozví, jestli jste zprávu otevřeli; o telefonech se dozví jen [počty a časy](#statistiky).
- **Zašifrované pro každý telefon.** Sentinel obsah zašifruje klíčem daného telefonu a podepíše. Soukromý klíč telefon nikdy neopustí. Zprávu se špatným podpisem, pro jiný telefon nebo po konci platnosti aplikace odmítne.
- **Víc Sentinelů** může používat jednu službu. Každý má vlastní klíč a vidí jen svoje telefony.

## Co vidí provozovatel služby

| Kdo službu provozuje, vidí | Nevidí |
|---|---|
| názvy zdrojů a telefonů | nadpis a text zprávy |
| který zdroj posílá kterému telefonu, kdy, jestli je to naléhavé, jak dlouho zpráva platí a zaokrouhlenou velikost | stroj, kterého se zpráva týká, a její závažnost (jen naléhavá ano nebo ne) |
| které zprávy patří ke stejné události | soukromé klíče; klíče a párovací kódy jsou uložené jen jako otisky (SHA-256) |
| kdy je telefon připojený a které zprávy na něj čekají | jestli člověk zprávu četl a co s ní udělal |
| adresy klientů, v logu proxy | účet v Sentinelu, kterému telefon patří |
| čísla po telefonech a hodinách (doručeno a jak rychle, vypršelo, zahozeno, odmítnuté požadavky) a kdy byl telefon naposledy připojený | které zprávy číslo patří |

Z toho si může odvodit víc: třeba jak dlouho byl nález otevřený, protože zpráva o jeho konci patří ke stejné události, nebo kdo má službu, protože její dny se do 6 dnů posílají znovu.

- **Nemůže** zprávu přečíst, změnit ani podvrhnout. Aplikace ukáže jen to, co její Sentinel podepsal pro tento telefon. Službu, která místo klíče telefonu podstrčí svůj, odhalí porovnání otisků, proto ho nevynechávejte.
- **Může** zprávu zdržet nebo zahodit a nikdo by to nepoznal.
- **Kdo ukradne klíč zdroje**, může vypsat a smazat telefony toho zdroje, zakládat párování a tvrdit, že Sentinel žije. Zprávu vyrobenou s tímto klíčem telefony odmítnou, protože podpisový klíč Sentinel nikdy neopustí.

Zprávu služba smaže, jakmile ji telefon má, jinak na konci platnosti (nejvýš 7 dní). V logu služby nejsou klíče, obsah ani adresy klientů.

## Statistiky

Superadmin Sentinelu je vidí v **Notifikace & Integrace → Aplikace v telefonu → Statistiky** (Sentinel Commander 2026.12.203 a
sentinel-notify 2026.12.004 nebo novější): jestli služba odpovídá, poslední úspěšné odeslání a po telefonech i celkem kdo je
připojený nebo kdy byl naposledy, čekající zprávy, doručené, vypršelé a zahozené zprávy za 24 hodin a 7 dní, medián a nejhorší
zpoždění, odmítnuté požadavky a graf po hodinách nebo dnech. Každý Sentinel vidí jen své telefony.

Služba drží čísla po telefonech a hodinách **8 dní**, jeden čas posledního připojení na telefon a u čekající zprávy čas, kdy ji
převzala. Žádná historie jednotlivých zpráv, žádný obsah, klíče ani adresy. Sentinel z toho nic neukládá, ptá se jen při
otevřeném okně.

## Co potřebujete

| Část | Požadavek |
|---|---|
| Sentinel Commander | 2026.12.196 nebo novější; musí se ke službě dostat přes HTTPS |
| Aplikace Sentinel | 2026.12.008 nebo novější |
| Stroj pro službu | nejlépe vlastní kontejner: 1 CPU, 256 MB paměti, 2 GB disku, bez přístupu do vnitřní sítě, Python 3.11 nebo novější (Debian 12, Ubuntu 24.04, RHEL 9 a novější) |
| Adresa dostupná telefonům z internetu | doménové jméno, certifikát, kterému Android věří (třeba Let's Encrypt), a proxy, třeba nginx nebo Caddy |

!!! warning "Myslete na záložní cestu"
    Když vypadne síť, ve které služba běží, nedoručí se nic. Sentinel také nepozná, že je telefon vypnutý nebo ztracený. Pro to, co nesmíte zmeškat, zvolte zálohu v [Moje notifikace](../user/notifications.md#2-kudy-to-chodi) a nespoléhejte jen na telefon.

## Instalace

Repozitář balíčků se na stroji nastavuje jednou, viz [Instalace](../admin/installation.md#1-pridejte-repozitar-balicku). Potom:

```bash
sudo apt install sentinel-notify             # nebo: sudo dnf install sentinel-notify
sudo sentinel-notify check-config
sudo systemctl enable --now sentinel-notify
sleep 2; curl -s http://127.0.0.1:5058/v1/health
```

Měli byste vidět:

```text
Nastavení je v pořádku: 127.0.0.1:5058, data v /var/lib/sentinel-notify
{"ok": true}
```

Balíček si sestaví vlastní prostředí Pythonu (potřebuje přístup na PyPI), založí uživatele `sentinel-notify` a konfiguraci a sám nic nespustí. Služba neběží jako root.

### Proxy

Služba poslouchá jen na `127.0.0.1:5058`; před ní stojí proxy s certifikátem. Port 5058 nesmí být nikdy otevřený do internetu, nemá TLS. Příklady pro nginx a Caddy přinese balíček v `/opt/sentinel-notify/service/`.

S nginxem na Debianu nebo Ubuntu, když jméno `notify.example.org` vede na stroj a porty 80 a 443 jsou otevřené:

```bash
sudo apt install nginx certbot python3-certbot-nginx
sudo certbot certonly --nginx -d notify.example.org --deploy-hook "systemctl reload nginx"
sudo cp /opt/sentinel-notify/service/nginx.example.conf /etc/nginx/sites-available/sentinel-notify
sudo sed -i 's/notify\.example\.org/<vaše jméno>/' /etc/nginx/sites-available/sentinel-notify
sudo ln -s ../sites-available/sentinel-notify /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

Na RHEL patří soubor do `/etc/nginx/conf.d/sentinel-notify.conf` a SELinux potřebuje `sudo setsebool -P httpd_can_network_connect 1`. Caddy si certifikát obstará sám.

Z počítače **mimo** vaši síť pak musí `curl https://notify.example.org/v1/health` odpovědět `{"ok": true}` bez varování o certifikátu.

Jiná proxy musí:

- předávat WebSocket (`Upgrade` a `Connection`),
- nechat tiché spojení otevřené déle než 4 minuty (nginx: `proxy_read_timeout 10m`),
- povolit tělo o velikosti 2 MiB,
- posílat adresu klienta v `X-Forwarded-For`.

Když proxy běží na jiném stroji (tady `192.0.2.10`, služba je na `192.0.2.20`):

1. V `/etc/sentinel-notify/notify.conf` nastavte `listen = 192.0.2.20` a `trusted_proxies = 192.0.2.10`.
2. Jednotka povoluje jen samotný stroj. Spusťte `sudo systemctl edit sentinel-notify` a zapište tam sekci `[Service]` a pod ni řádek `IPAddressAllow=192.0.2.10`.
3. `sudo systemctl restart sentinel-notify`

Spojení mezi nimi není šifrované, nesmí proto opustit síť, které věříte. Ve firewallu hostitele také zakažte přístup z kontejneru do vnitřní sítě.

### Připojení Sentinelu

1. Na stroji se službou vytvořte klíč pro svůj Sentinel: `sudo sentinel-notify source add "Domov"`. Ukáže se jednou. Služba musí být předtím aspoň jednou spuštěná, jinak příkaz řekne, že adresář neexistuje.
2. V Sentinelu jako superadmin otevřete **Notifikace & Integrace → Aplikace v telefonu**, zadejte `https://notify.example.org` a klíč, zapněte a uložte. Podrobnosti jsou v [Kanálech upozornění](../admin/channels.md#aplikace-v-telefonu).
3. Každý si potom [přidá svůj telefon](../user/notifications.md#pridani-telefonu). **Poslat test** u telefonu pošle první zprávu.

## Konfigurace

`/etc/sentinel-notify/notify.conf`:

| Nastavení | Výchozí | Význam |
|---|---|---|
| `listen`, `port` | `127.0.0.1`, `5058` | adresa pro proxy |
| `trusted_proxies` | `127.0.0.1, ::1` | kdo smí v `X-Forwarded-For` říct adresu klienta; adresy nebo sítě oddělené čárkou |
| `data_dir` | `/var/lib/sentinel-notify` | jediné místo, kam služba zapisuje; pro jiné nastavte i `ReadWritePaths` v jednotce |

## Provoz

### Zdroje

Zdroj je jeden Sentinel, který smí posílat. Jeho klíč vzniká jen na stroji se službou, nikdy po síti:

```bash
sudo sentinel-notify source list            # --json pro skripty (2026.12.003)
sudo sentinel-notify source rename "Home" "Office"   # 2026.12.003, klíč i telefony zůstanou
sudo sentinel-notify source revoke "Home"    # smaže klíč, jeho telefony a čekající zprávy
```

Klíč zdroje lze svázat s adresami (2026.12.002): `source add "Office" --from 192.0.2.0/24`, u existujícího `source from "Home" 203.0.113.7`; `any` vazbu zruší. Veřejnou adresu v `listen` služba odmítne a pod 100 MB volného místa nepřijímá nové zprávy.

Od 2026.12.002: `source revoke` se nejdřív zeptá (ve skriptech `--yes`). Když klíč unikne, `sudo sentinel-notify source rotate "Home"` vytvoří nový a telefony zůstanou; zadejte ho v Sentinelu, pak zkontrolujte `device list` a neznámé telefony odeberte přes `device remove <id>`. `status` ukáže velikost databáze, čekající zprávy a součty bez identit.

### Záloha a aktualizace

Všechno je v `/var/lib/sentinel-notify/notify.db`. Bez něj je potřeba každý telefon spárovat znovu. Kopie za běhu služby (balíček `sqlite3`):

```bash
sudo -u sentinel-notify sqlite3 /var/lib/sentinel-notify/notify.db ".backup /var/lib/sentinel-notify/backup.db"
```

Od 2026.12.002 obojí umí program sám: `sudo sentinel-notify backup /root/notify-backup.db`; při obnově službu zastavte, spusťte `sudo sentinel-notify restore /root/notify-backup.db` a službu zase spusťte.

Při obnově službu zastavte, smažte `notify.db`, `notify.db-wal` a `notify.db-shm`, zálohu zkopírujte do `notify.db` (vlastník `sentinel-notify`, práva `0600`) a službu spusťte. Telefon smazaný až po záloze zase funguje: smažte ho znovu.

Aktualizace přijde s aktualizacemi systému a službu restartuje, pokud běžela. Čekající zprávy ji přežijí a telefony se připojí samy. Kopii databáze nechte jen správcům: jsou v ní názvy telefonů a zašifrované zprávy, které čekaly.

Odebrání balíčku službu zastaví, konfiguraci a data nechá. Napřed cestu vypněte v Sentinelu, jinak bude hlásit, že služba nefunguje.

### Limity

| Limit | Hodnota |
|---|---|
| Telefony jednoho zdroje | 50 |
| Zprávy čekající na jeden telefon | 500; napřed se zahazuje nejstarší, která není naléhavá, naléhavé se doručují přednostně |
| Platnost zprávy | nejvýš 7 dní |
| Velikost zprávy | 16 KiB po zašifrování |
| Požadavky s jedním klíčem | 120 za minutu |
| Požadavky z jedné adresy bez platného klíče | 10 za minutu |
| Paměť | 192 MB, pak ji systemd restartuje; s 50 telefony asi 40 MB |

## Řešení potíží

| Co vidíte | Co s tím |
|---|---|
| Sentinel odmítá adresu služby | Musí být `https://` a bez cesty. Když jméno vede na vnitřní adresu, uveďte ho v [`notify_internal_hosts`](../admin/channels.md#stroje-ve-vnitrni-siti) |
| Sentinel hlásí [`notify_app_down`](../admin/self-check.md) | Zkontrolujte službu, proxy a certifikát, klíč zdroje a hodiny serveru (smějí se lišit nejvýš o 5 minut) |
| Služba se nespustí | `journalctl -u sentinel-notify`, `sudo sentinel-notify check-config` |
| `adresář … neexistuje` | Spusťte jednou službu, adresář vytvoří systemd |
| Dohled nad `/v1/health` dostává 401 | Musí posílat GET, ne HEAD |
| `belongs to root` | `sudo chown -R sentinel-notify: /var/lib/sentinel-notify` |
| Telefony se každou minutu připojují znovu | Proxy zavírá tichá spojení: `proxy_read_timeout 10m` |
| Telefon se nepřipojí, `curl` funguje | Proxy nepředává `Upgrade` a `Connection` |
| Mnoho klientů najednou dostává 429 | Služba vidí místo jejich adres adresu proxy: zkontrolujte `trusted_proxies` a `X-Forwarded-For` |
| 502 z proxy, služba běží | Proxy je na jiném stroji a chybí `IPAddressAllow` |
| 401 | Klíč byl zrušen nebo špatně opsán; telefon je potřeba spárovat znovu |
| 409 při párování | Už 50 telefonů, nebo 5 otevřených párování (počkejte 10 minut) |
| Telefon hlásí, že Sentinel mlčí | Ten Sentinel přestal dávat vědět, že žije: zkontrolujte ho a jeho cestu na internet |
| Upozornění chodí pozdě nebo vůbec, služba běží | Viz [Aplikace: řešení potíží](app.md#reseni-potizi) |
