# Služba upozornění (sentinel-notify)

![notify](../assets/visuals/notify.png)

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

- **Jen jedním směrem.** Zprávy jdou ze Sentinelu do telefonu, zpátky nejde nic. Sentinel se nikdy nedozví, jestli je telefon zapnutý, připojený, ani jestli jste zprávu otevřeli.
- **Zašifrované pro každý telefon.** Sentinel obsah zašifruje klíčem daného telefonu a podepíše. Soukromý klíč telefon nikdy neopustí. Zprávu se špatným podpisem, pro jiný telefon nebo po konci platnosti aplikace odmítne.
- **Víc Sentinelů** může používat jednu službu. Každý má vlastní klíč a vidí jen svoje telefony.

## Co služba ví

| Vidí | Nevidí |
|---|---|
| názvy zdrojů a telefonů, časy, který zdroj posílá kterému telefonu, zaokrouhlenou velikost, platnost, naléhavá ano nebo ne, které zprávy patří ke stejné události, adresy klientů, kdy je telefon připojený a které zprávy už má | nadpis a text, stroj, kterého se zpráva týká, soukromé klíče |

Z toho si může odvodit víc: třeba jak dlouho byl nález otevřený, protože zpráva o jeho konci patří ke stejné události. Zprávu nemůže přečíst ani podvrhnout, mohla by ji ale zdržet nebo zahodit a nikdo by to nepoznal.

Klíče a párovací kódy ukládá jen jako otisky (SHA-256). Zprávu smaže, jakmile ji telefon má, jinak na konci platnosti (nejvýš 7 dní). V logu nejsou klíče, obsah ani adresy klientů.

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
curl -s http://127.0.0.1:5058/v1/health      # {"ok": true}
```

Balíček si sestaví vlastní prostředí Pythonu (potřebuje přístup na PyPI), založí uživatele `sentinel-notify` a konfiguraci a sám nic nespustí. Služba neběží jako root.

### Proxy

Služba poslouchá jen na `127.0.0.1:5058`; před ní stojí proxy s certifikátem. Příklady pro nginx a Caddy přinese balíček v `/opt/sentinel-notify/service/`. Proxy musí:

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

1. Na stroji se službou vytvořte klíč pro svůj Sentinel: `sudo sentinel-notify source add "Domov"`. Ukáže se jednou.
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
sudo sentinel-notify source list
sudo sentinel-notify source revoke "Home"    # smaže klíč, jeho telefony a čekající zprávy
```

Když klíč unikne, zdroj zrušte, přidejte ho znovu a telefony znovu spárujte.

### Záloha a aktualizace

Všechno je v `/var/lib/sentinel-notify/notify.db`. Bez něj je potřeba každý telefon spárovat znovu. Kopie za běhu služby (balíček `sqlite3`):

```bash
sudo -u sentinel-notify sqlite3 /var/lib/sentinel-notify/notify.db ".backup /var/lib/sentinel-notify/backup.db"
```

Při obnově službu zastavte, smažte `notify.db`, `notify.db-wal` a `notify.db-shm`, zálohu zkopírujte do `notify.db` (vlastník `sentinel-notify`, práva `0600`) a službu spusťte. Telefon smazaný až po záloze zase funguje: smažte ho znovu.

Aktualizace přijde s aktualizacemi systému a službu restartuje. Čekající zprávy ji přežijí a telefony se připojí samy.

### Limity

| Limit | Hodnota |
|---|---|
| Telefony jednoho zdroje | 50 |
| Zprávy čekající na jeden telefon | 500; napřed se zahazuje nejstarší, která není naléhavá |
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
| `belongs to root` | `sudo chown -R sentinel-notify: /var/lib/sentinel-notify` |
| Telefony se každou minutu připojují znovu | Proxy zavírá tichá spojení: `proxy_read_timeout 10m` |
| Telefon se nepřipojí, `curl` funguje | Proxy nepředává `Upgrade` a `Connection` |
| Mnoho klientů najednou dostává 429 | Služba vidí místo jejich adres adresu proxy: zkontrolujte `trusted_proxies` a `X-Forwarded-For` |
| 502 z proxy, služba běží | Proxy je na jiném stroji a chybí `IPAddressAllow` |
| 401 | Klíč byl zrušen nebo špatně opsán; telefon je potřeba spárovat znovu |
| 409 při párování | Už 50 telefonů, nebo 5 otevřených párování (počkejte 10 minut) |
| Telefon hlásí, že Sentinel mlčí | Ten Sentinel přestal dávat vědět, že žije: zkontrolujte ho a jeho cestu na internet |
| Upozornění chodí pozdě nebo vůbec, služba běží | Viz [Aplikace: řešení potíží](app.md#reseni-potizi) |
