# Sentinel Proxy

![proxy](../assets/visuals/proxy.webp)

**Sentinel Proxy** je malá služba pro stroje v oddělené síti. Jejich [agenti](agent.md) posílají hlášení do proxy a ta je předá Sentinelu. Stroje nepotřebují k Sentinelu žádnou cestu, na firewallu stačí jedno pravidlo místo mnoha a neprojde nic než hlášení: ani webové rozhraní, ani přihlášení, ani jiná adresa.

!!! info "Ve vývoji"
    Sentinel Proxy je ve vývoji a veřejný balíček zatím nemá. Sentinel 2026.12.196 a novější ho už podporuje; dokud je `agent_relays` prázdné, nic se nemění. Stránka popisuje, jak části spolupracují.

```mermaid
flowchart LR
    subgraph Net["Oddělená síť"]
        A1["agent"]
        A2["agent"]
    end
    A1 -->|"HTTPS 8443<br/>podepsané hlášení"| P["Sentinel Proxy<br/>fronta na disku"]
    A2 --> P
    P -->|"HTTPS 443<br/>totéž hlášení"| S["Sentinel<br/>ověří každého agenta"]
```

- **Proxy o ničem nerozhoduje.** Každý stroj si hlášení podepisuje sám a Sentinel ho sám ověří. Proxy přidá jen vlastní podepsanou poznámku: kdy hlášení přišlo a z jaké adresy.
- **Když Sentinel neběží**, hlášení s nálezy počkají na disku proxy a doručí se později.
- **V Sentinelu je to vidět.** Seznam agentů i detail stroje ukazují vedle adresy *přes proxy* a její jméno.

## Co proxy může a nemůže

Záleží na tom, když proxy někdo ovládne.

| Může | Nemůže |
|---|---|
| číst hlášení, která přes ni jdou, i ta, která čekají na disku | vymyslet nebo změnit hlášení stroje |
| hlášení zdržet nebo zahodit | otevřít nebo zavřít nálezy tím, že pošle staré hlášení znovu |
| uvést falešnou adresu stroje; Sentinel proto vedle ní píše *přes proxy* | vydávat se svým klíčem za jiný stroj |
| přečíst token agenta, který ho posílá; se `sign_requests: only` se token neposílá | dostat se v Sentinelu k čemukoli jinému než k adrese pro hlášení |
| dát agentovi falešnou odpověď, třeba že hlášení bylo přijato | oklamat Sentinel v tom, co stroj podepsal |

Jedna mezera zůstává: token, který vydá sám Sentinel (registrace sdíleným tokenem, [rotace](../admin/agents.md#rotace-tokenu)), projde v odpovědi přes proxy. Stroje za proxy registrujte s vlastním tokenem.

## Co potřebujete

| Část | Požadavek |
|---|---|
| Stroj, který vidí do obou sítí | stačí kontejner: 1 CPU, 256 MB paměti, 256 MB disku na frontu, Python 3.9 nebo novější |
| Certifikát na jméno proxy | agenti mu musí věřit: veřejná autorita, nebo vlastní v `ca_bundle` |
| Sentinel Commander | 2026.12.196 nebo novější. Starší přijme jen živá hlášení; uložená počkají v proxy |
| Agenti | všichni, kdo hlášení podepisují (výchozí stav). Seznam cest v pořadí umí agent 2026.12.124 a novější |
| Přesný čas | na proxy i na serveru; rozdíl nad 5 minut zastaví doručování uložených hlášení |

## První instalace

Celý příklad od prázdného kontejneru po posledního agenta. Jména a adresy nahraďte svými a držte se pořadí: za každým krokem je napsáno, co máte vidět.

### Příklad

| Stroj | Jméno a adresa | Kdo se kam připojuje |
|---|---|---|
| Sentinel | `sentinel.example.org`, `198.51.100.20` | přijímá spojení na portu 443; k proxy ani k agentům se nikdy nepřipojuje |
| Proxy, kontejner v obou sítích | `proxy.example.org`, v Sentinelu `proxy-1`; `192.0.2.10` směrem k agentům, `203.0.113.10` směrem k Sentinelu | přijímá agenty na `192.0.2.10:8443`, připojuje se k `198.51.100.20:443` |
| První agent | `web-01`, `192.0.2.21` | připojuje se k `proxy.example.org:8443` |
| Ostatní agenti | `web-02` a další, síť `192.0.2.0/24` | stejně |

Oba certifikáty v příkladu jsou od veřejné autority. Ostatní případy popisují části [Let's Encrypt](#certifikat-od-lets-encrypt) a [Sentinel s certifikátem podepsaným sám sebou](#sentinel-s-certifikatem-podepsanym-sam-sebou).

### Krok za krokem

#### 1. Jméno a firewall

Dejte proxy jméno, které agenti přeloží na adresu. Povolte agenti → proxy na portu 8443 a proxy → Sentinel na portu 443, nic víc.

*Co máte vidět:* `getent hosts proxy.example.org` na `web-01` vypíše `192.0.2.10` a `ip route get 198.51.100.20` na proxy říká `src 203.0.113.10`. Když je po cestě překlad adres, vidí Sentinel jinou adresu; krok 3 potřebuje tu, kterou vidí on.

#### 2. Zaregistrujte proxy v Sentinelu

Přihlaste se jako **superadmin** a otevřete **Stroje → Správa Agentů**, záložka **Agenti**, tlačítko **Registrovat**. Zadejte jméno `proxy-1`, stiskněte **Vygenerovat token** a token zkopírujte.

*Co máte vidět:* *Token pro proxy-1:* a 64 znaků. Sentinel je ukáže jen jednou. `proxy-1` je v seznamu *Bez spojení*, až do kroku 7. Ostatní role i klíč API s právem na akce dostanou odpověď `403`.

#### 3. Povolte jí předávat hlášení

V `/etc/sentinel/config.yaml` na Sentinelu, pak `systemctl restart sentinel-commander`:

```yaml
trusted_proxies: ["127.0.0.1", "::1", "203.0.113.10"]   # adresa, kterou vidí Sentinel; co tam je, nechte
agent_relays: ["proxy-1"]                               # jméno z kroku 2
```

*Co máte vidět:* Sentinel se znovu otevře a vypadá stejně jako předtím. Nastavení se projeví v kroku 8.

#### 4. Nainstalujte proxy

Zatím bez balíčku: zkopírujte adresář se zdrojovými soubory `sentinel-proxy` na stroj proxy a jako root spusťte v adresáři nad ním:

```bash
useradd -r -M -d /var/lib/sentinel-proxy -s /sbin/nologin sentinel-proxy
cp -r sentinel-proxy /opt/sentinel-proxy && chown -R root:root /opt/sentinel-proxy && chmod -R a+rX,go-w /opt/sentinel-proxy
install -d -m 750 -g sentinel-proxy /etc/sentinel-proxy
install -d -m 700 -o sentinel-proxy -g sentinel-proxy /var/lib/sentinel-proxy
install -m 640 -g sentinel-proxy /opt/sentinel-proxy/proxy.example.conf /etc/sentinel-proxy/proxy.conf
install -m 755 /opt/sentinel-proxy/service/sentinel-proxy /usr/bin/sentinel-proxy
install -m 644 /opt/sentinel-proxy/service/sentinel-proxy.service /etc/systemd/system/
systemctl daemon-reload
```

Služba dostane vlastního uživatele a neběží jako root.

*Co máte vidět:* `systemctl is-active sentinel-proxy` říká `inactive`: zatím nic neběží.

#### 5. Token a certifikát

Na proxy. Certifikát musí být na jméno `proxy.example.org`:

```bash
cd /etc/sentinel-proxy
install -m 640 -g sentinel-proxy /dev/null key && cat > key     # vložte token, Enter, Ctrl+D
install -m 644 -g sentinel-proxy /cesta/k/fullchain.pem cert.pem
install -m 640 -g sentinel-proxy /cesta/k/private.key cert.key
```

*Co máte vidět* po `stat -c '%a %U:%G %n' *`:

```text
640 root:sentinel-proxy cert.key
644 root:sentinel-proxy cert.pem
640 root:sentinel-proxy key
640 root:sentinel-proxy proxy.conf
```

#### 6. Konfigurace

Soubor `/etc/sentinel-proxy/proxy.conf`:

```ini
[proxy]
name = proxy-1
key_file = /etc/sentinel-proxy/key
server = https://sentinel.example.org
certificate = /etc/sentinel-proxy/cert.pem
certificate_key = /etc/sentinel-proxy/cert.key
sources = 192.0.2.0/24
```

Kontrola pošle Sentinelu jedno podepsané hlášení proxy, takže ji od té chvíle zná jako stroj, který se hlásí: pokračujte dalším krokem, jinak ji nahlásí jako mlčící.

*Co máte vidět* po `sentinel-proxy --check` (v českém prostředí jsou stejné věty česky):

```text
The configuration is correct: proxy-1, port 8443.
The certificate of the proxy is valid until 2027-03-27.
The server sentinel.example.org:443 answers and its certificate is right.
Sentinel accepts the proxy proxy-1: its token, approval, agent_relays and clock are right.
```

Chybu kontrola pojmenuje a nic se nespustí, například `configuration error: /etc/sentinel-proxy/key: everybody on this machine can read or change it (chmod o= /etc/sentinel-proxy/key)`. Ověřování certifikátů vypnout nejde.

#### 7. Spusťte službu

`systemctl enable --now sentinel-proxy`

*Co máte vidět* v `journalctl -u sentinel-proxy`: jediný řádek, a do minuty je `proxy-1` v Sentinelu *Připojeno*:

```text
INFO sentinel_proxy: Sentinel Proxy 2026.12.001 on 0.0.0.0:8443
```

Když je token špatný, v logu je `the server refused the report of the proxy: 401`.

#### 8. Napřed jeden agent

Na `web-01` v `/etc/sentinel/agent_config.yaml`; jeho `token` zůstává, jak je:

```yaml
sentinel_api:
  url: https://proxy.example.org:8443
  sign_requests: only                    # token nikdy neopustí stroj
```

*Co máte vidět:* `python3 /opt/sentinel-agent/sentinel_agent.py --doctor` skončí těmito řádky. `404` je tu správně, proxy nemá žádnou webovou stránku:

```text
[OK  ] connection          the server answers (HTTP 404, 61 ms)

No problem found.
```

Pak `systemctl restart sentinel-agent`. Do několika minut Sentinel ukáže `web-01` online s `192.0.2.21 · přes proxy proxy-1`. Když místo toho ukazuje adresu proxy, vraťte se k `trusted_proxies` v kroku 3.

#### 9. Vyzkoušejte výpadek

Než se na proxy spolehnete, na pár minut zablokujte cestu z proxy k Sentinelu a pak ji zase otevřete.

*Co máte vidět* v logu proxy. Důvod za `away:` závisí na tom, jak jste cestu zablokovali, číslo je počet uložených hlášení a může být i 0:

```text
WARNING sentinel_proxy: the server is away: [Errno 111] Connect call failed ('198.51.100.20', 443)
INFO sentinel_proxy: the server is back, 2 request(s) wait
```

Sentinel hodinu ukazuje nález `proxy_server` s časy výpadku. `proxy_loss` se objevit nesmí.

#### 10. Ostatní agenti

Stejně jako v kroku 8. Pak zavřete jejich přímou cestu k Sentinelu.

*Co máte vidět:* každý stroj za proxy má vedle adresy *přes proxy proxy-1*.

Agent, který smí používat víc cest, třeba dvě proxy, dostane místo `url` seznam [`sentinel_api.routes`](agent.md#cesty-k-serveru).

### Celé soubory

`/etc/sentinel-proxy/proxy.conf` na proxy:

```ini
[proxy]
name = proxy-1
key_file = /etc/sentinel-proxy/key
server = https://sentinel.example.org
# jen když má Sentinel certifikát podepsaný sám sebou nebo od vaší autority:
# server_ca = /etc/sentinel-proxy/sentinel-ca.pem
certificate = /etc/sentinel-proxy/cert.pem
certificate_key = /etc/sentinel-proxy/cert.key
sources = 192.0.2.0/24
```

Část `/etc/sentinel/config.yaml` na Sentinelu:

```yaml
trusted_proxies: ["127.0.0.1", "::1", "203.0.113.10"]
agent_relays: ["proxy-1"]
```

Část `/etc/sentinel/agent_config.yaml` na `web-01`:

```yaml
sentinel_api:
  url: https://proxy.example.org:8443
  token: <token stroje web-01, ne proxy>
  hostname: web-01
  sign_requests: only
  # jen když je certifikát proxy od vaší vlastní autority:
  # ca_bundle: /etc/sentinel/proxy-ca.pem
```

### Certifikát od Let's Encrypt

Certifikát pro `proxy.example.org` získejte programem `certbot`. Obvyklé ověření přes HTTP potřebuje port 80 proxy dostupný z internetu; proxy v uzavřené síti použije ověření přes DNS.

Služba běží pod vlastním uživatelem a do `/etc/letsencrypt` nevidí. Čte kopie, a to jen při startu. Obnova proto musí soubory zkopírovat a službu restartovat. Vytvořte `/etc/letsencrypt/renewal-hooks/deploy/sentinel-proxy`:

```sh
#!/bin/sh
set -e
NAME=proxy.example.org
[ "${RENEWED_LINEAGE##*/}" = "$NAME" ] || exit 0
cd /etc/sentinel-proxy
install -m 644 -g sentinel-proxy "$RENEWED_LINEAGE/fullchain.pem" cert.pem
install -m 640 -g sentinel-proxy "$RENEWED_LINEAGE/privkey.pem" cert.key
systemctl try-restart sentinel-proxy
```

Nastavte mu právo ke spuštění a jednou ho spusťte ručně. V kroku 5 to nahradí poslední dva příkazy:

```bash
chmod 755 /etc/letsencrypt/renewal-hooks/deploy/sentinel-proxy
RENEWED_LINEAGE=/etc/letsencrypt/live/proxy.example.org /etc/letsencrypt/renewal-hooks/deploy/sentinel-proxy
```

*Co máte vidět:* žádný výpis, v `/etc/sentinel-proxy` nové `cert.pem` a `cert.key` a `sentinel-proxy --check` říká datum nového certifikátu. Certbot skript spustí po každé obnově; u jiných certifikátů na stroji neudělá nic. Zastavená služba zůstane zastavená.

### Sentinel s certifikátem podepsaným sám sebou

`sentinel-proxy --check` říká `cannot be used: self-signed certificate`. Zkopírujte na proxy certifikát Sentinelu, nikdy ne jeho klíč. Když ho vytvořil `sentinel-tls`, je to `/etc/sentinel/tls/sentinel.crt`:

```bash
install -m 644 sentinel.crt /etc/sentinel-proxy/sentinel-ca.pem
openssl x509 -in /etc/sentinel-proxy/sentinel-ca.pem -noout -ext subjectAltName
```

Druhý příkaz vypíše jména a adresy v certifikátu. **Adresa v `server` musí být jednou z nich**, jinak kontrola říká `certificate is not valid for '…'`. Pak v `proxy.conf`, s portem, když Sentinel nenaslouchá na 443:

```ini
server = https://sentinel.example.org:5050
server_ca = /etc/sentinel-proxy/sentinel-ca.pem
```

*Co máte vidět:* `sentinel-proxy --check` říká `answers and its certificate is right`. Když Sentinel dostane nový certifikát, potřebuje proxy novou kopii a restart; do té doby hlášení čekají ve frontě. U certifikátu od vaší vlastní autority patří do `server_ca` certifikát té autority.

### Cesta zpět

Návrat agenta k přímému spojení:

1. Povolte ve firewallu stroj → Sentinel na portu 443.
2. V jeho konfiguraci vraťte `url: https://sentinel.example.org`. `ca_bundle` pro proxy odeberte, nebo ho nahraďte tím pro Sentinel. Token zůstává, `sign_requests: only` může zůstat.
3. Ověřte ho přes `--doctor` a agenta restartujte.

*Co máte vidět:* s prvním přímým hlášením zmizí *přes proxy*.

Když chcete odebrat i samotnou proxy, počkejte, až bude zpátky poslední agent a nic nebude čekat: `ls /var/lib/sentinel-proxy/queue | wc -l` vypíše `0`. Pak `systemctl disable --now sentinel-proxy`, v seznamu agentů smažte `proxy-1`, odeberte ji z `agent_relays` a její adresu z `trusted_proxies` a restartujte Sentinel.

## Nastavení v Sentinelu

| Nastavení | Výchozí | Význam |
|---|---|---|
| `agent_relays` | prázdné | jména strojů, které smějí předávat hlášení ostatních, tak jak jsou v seznamu agentů. Prázdné = nikdo |
| `agent_relay_max_age_hours` | `72` | jak staré smí být uložené hlášení, když dorazí (1 až 168). Nikdy méně než `queue_hours` v proxy, jinak se její poslední hlášení odmítnou |
| `trusted_proxies` | stroj sám | přidejte adresu proxy, aby Sentinel viděl adresy strojů, a ne adresu proxy |

Čtou se při startu Sentinelu.

## Nastavení proxy

| Nastavení | Výchozí | Význam |
|---|---|---|
| `name`, `key_file` | povinné | jméno proxy v Sentinelu a soubor s jejím tokenem |
| `server`, `server_ca` | povinné; autority systému | adresa Sentinelu (`https://`), soubor s vlastní certifikační autoritou |
| `certificate`, `certificate_key` | povinné | co vidí agenti: celý řetěz a jeho klíč |
| `sources` | povinné | adresy a sítě, které se smějí připojit |
| `listen`, `port` | `0.0.0.0`, `8443` | kde proxy naslouchá |
| `paths` | `agent` | co projde: `agent`, `aegis`, `overwatch`. Poslední dvě posílají token a potřebují `forward_tokens = yes` |
| `forward_tokens` | `no` | předávat tokeny dál. Nikdy se neukládají |
| `max_body_mb` | `4` | největší hlášení |
| `requests_per_minute`, `connections_per_source` | `120`, `10` | limity jedné adresy |
| `nat_sources`, `nat_requests_per_minute` | — , `600` | části `sources`, kde je za jednou adresou mnoho strojů (NAT): polovina spojení a fronty, vlastní mez požadavků |
| `queue_mb`, `queue_requests`, `queue_hours` | `256`, `20000`, `72` | limity fronty; jedna adresa smí využít čtvrtinu prvních dvou |
| `data_dir` | `/var/lib/sentinel-proxy` | jediné místo, kam služba zapisuje |

Po změně: `sentinel-proxy --check && systemctl restart sentinel-proxy`. Fronta zůstane.

Obnovený certifikát proxy (stejné soubory) se načte do minuty bez restartu. `sentinel-proxy --status` ukáže, co čeká, kdy Sentinel naposledy odpověděl, poslední výpadek a co se ztratilo. `--check` navíc pošle podepsané hlášení a řekne, zda Sentinel proxy přijímá. Jednotka je `Type=notify` s watchdogem.

!!! warning "Fronta je na disku čitelná"
    Uložená hlášení nejsou šifrovaná, soubory smí číst jen služba. Myslete na to při volbě disku a jeho zálohy.

## Když Sentinel neběží

1. Proxy ukládá hlášení s nálezy. Hlášení, která říkají jen „žiju“, neukládá.
2. Agent dostane odpověď `503` a své události si také nechá (nejvýš 500), stejně jako bez proxy.
3. Až se Sentinel vrátí, jdou napřed živá hlášení, za nimi uložená, nejstarší první.
4. Plná fronta odmítá nová hlášení, stará nemaže. Co čeká déle než `queue_hours`, se smaže, spočítá a nahlásí jako ztracené.

### Doručeno později

Uložené hlášení říká, co platilo dřív. Sentinel porovná, kdy ho stroj podepsal:

- **Stroj od té doby nic neřekl:** nálezy se otevírají a zavírají jako obvykle.
- **Stroj mezitím řekl něco novějšího:** hlášení jde jen do historie stroje, označené *doručeno později*, s časem stroje a jménem proxy. Nic se neotevře ani nezavře.

Uložené hlášení nikdy neudělá ze stroje online a nemění jeho naměřené hodnoty.

### Kritický nález, který dorazil později

Stroj, který někdo během výpadku ovládl, svůj poslední poplach možná už nezopakuje. Sentinel proto počká deset minut. Z kritických nálezů, které stroj sám nezopakoval, založí **jeden nález pro ten stroj**, *Kritické nálezy z doby výpadku* (kritický), se seznamem toho, co a kdy přišlo.

**Zavře ho jen člověk.** Prověřte přímo stroj, ne jen jeho současný stav v Sentinelu: přihlášení, procesy a stav agenta v době výpadku.

### Proxy se odmlčela

Když se proxy přestane hlásit, vznikne **jeden nález**, *Agent se nehlásí* pro proxy. Říká, kolik strojů je za ní, a některé jmenuje. Stroje se ukazují *Bez spojení*, ale vlastní nálezy nedostanou. Stroj, který mlčí i po návratu proxy, dostane vlastní nález.

Když je proxy v údržbě, nehlásí se nic, ani ona, ani stroje za ní. Když její hlášení vypnete zvonkem, hlásí se zase každý stroj za ní zvlášť.

## Nálezy

| Nález | Kdy |
|---|---|
| `proxy_queue` | hlášení čekají: varování nad 50 % limitu fronty, kritický nad 90 %; varování i tehdy, když Sentinel uložená hlášení nepřijímá |
| `proxy_loss` | za posledních 24 hodin se hlášení ztratila, byla odmítnuta nebo poškozena, s počty a důvody |
| `proxy_server` | proxy se v poslední hodině nedostala k Sentinelu, jak dlouho a kdy. Výpadek do 10 minut, jediný za den, nebo způsobený restartem samotného Sentinelu zůstane jen jako záznam bez upozornění |
| `proxy_certificate` | certifikát proxy nebo Sentinelu končí do 21 dní, kritický do 7 |
| `proxy_refused` | proxy v poslední hodině odmítla požadavky: bez podpisu, příliš mnoho, příliš velké, bez paměti nebo místa. Adresy jsou v jejím logu |
| `proxy_late_critical` | zakládá sám Sentinel: [kritické nálezy z doby výpadku](#kriticky-nalez-ktery-dorazil-pozdeji); zavře ho jen člověk |
| `agent_server_route` | od agenta s více cestami: první nepoužil déle než hodinu (nízký) |

## Řešení potíží

| Co vidíte | Co s tím |
|---|---|
| `unknown method or path` v logu | špatná adresa u agenta: patří tam adresa proxy bez cesty |
| Nic nechodí | `sentinel-proxy --check`, `journalctl -u sentinel-proxy` |
| `not in sources` | přidejte síť agenta do `sources` |
| `no signature` | agent má `sign_requests: off`; nastavte `only` |
| Agent píše `503` | Sentinel neběží, agent si události nechává |
| `the server is away: … certificate …` | proxy nevěří certifikátu Sentinelu: `server_ca`, nebo jiné jméno v `server` |
| `it does not know them` | tato verze Sentinelu uložená hlášení neumí; čekají nejvýš `queue_hours` |
| `refused unknown` | jméno proxy není v `agent_relays`, nebo proxy není schválená |
| `refused bad` | v `key_file` je starý nebo špatný token |
| `refused skew` | hodiny proxy a Sentinelu se rozcházejí |
| `too old for the server` | nastavte `agent_relay_max_age_hours` aspoň na `queue_hours` |
| Všechny stroje mají adresu proxy | přidejte proxy do `trusted_proxies` v Sentinelu |
