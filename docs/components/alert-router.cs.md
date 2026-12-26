# Alert: blokace na routeru MikroTik

Jak se adresy, které chce Alert blokovat, dostanou na router s RouterOS. Nastavení je uvedené i na [stránce Alertu](alert.md#konfigurace).

## Jak to funguje dnes

Ve výchozím stavu Alert na router **posílá**: přihlásí se přes SSH a přidává nebo maže záznamy v seznamu adres `blocked_ips`. Router si sám nic nestahuje (opačný směr viz [router si stahuje](#router-si-vsechny-blokace-stahuje-sam-experimentalni)). Seznam adresy jen shromažďuje; zahazovat je musí **pravidlo firewallu na routeru**.

```mermaid
flowchart LR
    S["honeypot, fail2ban, threat intel,<br/>ruční blokace, Sentinel"] --> A["Sentinel Alert"]
    A -->|SSH, vlastní klíč| R["router: seznam blocked_ips"]
    R --> F["pravidlo firewallu: drop"]
    A -.->|router nedostupný| Q["block_queue.json"]
    Q -.->|odešle se později| R
```

Alert také každých 30 sekund čte seznamy adres a pravidla filter a NAT a ukazuje je v záložce **Local Network**.

## Nastavení

### 1. Klíč jen pro router

Dejte Alertu pro router samostatný klíč. Nikdy nepoužívejte klíč, kterým se přihlašuje na servery, ani klíč správce.

```bash
sudo install -d -o sentinel-alert -g sentinel-alert -m 750 /etc/sentinel/sentinel-alert
sudo ssh-keygen -t ed25519 -N '' -C sentinel-alert-router -f /etc/sentinel/sentinel-alert/id_router
sudo chown sentinel-alert:sentinel-alert /etc/sentinel/sentinel-alert/id_router*
```

### 2. Uživatel na routeru

Zkopírujte `id_router.pub` na router (Files) a pod svým správcovským účtem tam spusťte následující. `192.0.2.10` zastupuje adresu stroje s Alertem:

```routeros
/user group add name=sentinel-alert policy=ssh,read,write
/user add name=sentinel-user group=sentinel-alert address=192.0.2.10 password="<dlouhé náhodné heslo>"
/user ssh-keys import public-key-file=id_router.pub user=sentinel-user
```

| Právo | K čemu ho Alert potřebuje |
|---|---|
| `ssh` | přihlášení |
| `read` | výpis seznamů adres a pravidel filter a NAT |
| `write` | přidávání a mazání záznamů a zapnutí či vypnutí pravidla z webu |

Jiné právo se nepoužívá. `address=` dovolí účtu přihlášení jen ze stroje s Alertem; jakmile má SSH klíč, SSH jeho heslo odmítá ([manuál RouterOS: User](https://manual.mikrotik.com/docs/authentication-authorization-accounting/user/)). Klíče Ed25519 vyžadují aktuální RouterOS 7.

!!! warning "`write` je velké oprávnění"
    RouterOS neumí omezit účet na jeden seznam adres: s právem `write` může držitel klíče měnit konfiguraci routeru. Podle toho stroj s Alertem chraňte.

### 3. Konfigurace Alertu

```ini
# /etc/sentinel/sentinel-alert.conf
[mikrotik]
host = 192.0.2.1
ssh_user = sentinel-user
ssh_key = /etc/sentinel/sentinel-alert/id_router
# automatická blokace (jen s [mode] type = home)
auto_block = true
# nikdy neblokovat: vlastní sítě a adresy
auto_block_ignore = 192.0.2.0/24, 198.51.100.7
```

Restartujte: `sudo systemctl restart sentinel-alert`. Bez `ssh_key` v této sekci použije Alert sdílený `[scanner] ssh_key`. Host key routeru se uloží při prvním spojení (`/var/lib/sentinel-alert/known_hosts`) a dál se ověřuje. Název seznamu `blocked_ips` změnit nejde.

### 4. Pravidlo na routeru

Bez něj se neblokuje nic. Příklad pro router, jehož internetová strana je v seznamu rozhraní `WAN`:

```routeros
/ip firewall filter add chain=input in-interface-list=WAN src-address-list=blocked_ips action=drop comment="sentinel blocked"
/ip firewall filter add chain=forward in-interface-list=WAN src-address-list=blocked_ips action=drop comment="sentinel blocked"
```

`add` zařadí pravidlo na **konec**: obě přesuňte nad všechna pravidla, která povolují provoz z internetu (včetně přesměrovaných portů). Spojení už obsluhovaná přes FastTrack pravidly filter neprocházejí. Vlastní adresy mějte v `auto_block_ignore`, ať se nezamknete.

Podporované je jen IPv4: Alert zapisuje do `/ip firewall address-list`.

## Co se na seznam dostane a na jak dlouho

| Komentář na routeru | Zdroj | Doba |
|---|---|---|
| `sentinel-honeypot` | zásahy honeypotu, po `auto_block_threshold` | trvalý záznam, denní údržba (04:30) ho smaže po `honeypot_block_days` (365) |
| `sentinel-auto` | ban z fail2ban (hned), útoky na proxy (po prahu) | 1 týden, nebo kroky `escalation` |
| `sentinel-geo` | pravidla zemí / ASN | 4 týdny |
| `sentinel-threatintel` | známí útočníci (`intel_autoblock`) | 4 týdny |
| `geo:…` | ručně spuštěná blokace zemí | 4 týdny |
| nastaví playbook | akce playbooku `block` | 4 týdny |
| `sentinel`, `sentinel-bulk` nebo vlastní od volajícího | ruční a hromadná blokace, Sentinel přes `service_token` | 1 týden, pokud nezvolíte jinak |
| `short-…` (za předponou obvyklý komentář) | adresa poslala jen relace, které umí webová stránka vyvolat v prohlížeči návštěvníka (viz níže) | `short_block_seconds`, výchozí 1 hodina |

- Adresa, která už na seznamu je, si ponechá svůj záznam i zbývající čas; jen trvalá blokace nahradí časově omezenou.
- **Krátké blokace** (2026.12.081). Webová stránka umí přimět prohlížeč návštěvníka, aby se připojil k honeypotu, a návštěvník by byl zablokován. Relace, které lze takto v prohlížeči vyvolat (HTTP s `User-Agent` prohlížeče nebo s useknutými hlavičkami, TLS, WebRTC/TURN, spojení bez dat), se na všech portech značí `browser-like`. Do automatických, threat-intel a playbookových blokací se počítají jako dřív, ale když adresa neposlala nic jiného, blokace trvá jen `[mikrotik] short_block_seconds` (výchozí 3600, 60 až 86400) a komentář začíná `short-`. Jediná jiná relace z adresy, i pozdější, znamená běžnou dobu. Krátká blokace nikdy nenahradí ani nezkrátí jinou a každá jiná ji nahradí.
- Záznamy s časovým limitem router **neukládá: po restartu zmizí** ([manuál RouterOS: Address lists](https://manual.mikrotik.com/docs/firewall-and-quality-of-service/firewall/address-lists/)). Alert si o svých blokacích vede vlastní záznam a restart pozná podle uptime routeru (ověřuje se každých 30 s): stále platné blokace pošle znovu se zbývajícím časem, po 100 v jednom příkazu, zhruba do minuty od chvíle, kdy router odpovídá. Whitelistované a odblokované adresy neposílá. Záznam, který na routeru smažete ručně **bez** restartu, zůstane smazaný; smazaný těsně před restartem (v posledních 30 s) se může vrátit.

**Whitelist.** Adresa z `auto_block_ignore` se nepřidá nikdy, ani automaticky, ručně či hromadně. Doplnění sítě tam neodstraní záznamy, které už na routeru jsou: odblokujte je.

**Router nedostupný.** Blokace, kterou nešlo odeslat, čeká ve `/var/lib/sentinel-alert/block_queue.json` (nejvýše 500 adres, jeden den, přežije restart) a odešle se, až router zase odpoví. Příkaz, který router odmítl, se do fronty nedává. **Odblokování frontu nemá**: když selže, zopakujte ho.

**Odblokování.** V sekci routeru v záložce **Local Network** (správce), nebo `POST /api/mikrotik/unblock` s `{"ip": "203.0.113.5"}`. Taková adresa se do restartu Alertu automaticky znovu nezablokuje. Mění se jen `blocked_ips`. Ručně na routeru:

```routeros
/ip firewall address-list remove [find list=blocked_ips address="203.0.113.5"]
```

## Ověření

1. Ve webu zablokujte zkušební adresu `203.0.113.5`.
2. Na routeru: `/ip firewall address-list print where list=blocked_ips`.
3. Počítadla pravidel rostou se skutečným provozem: `/ip firewall filter print stats`.
4. Zkušební adresu odblokujte.

```bash
journalctl -u sentinel-alert | grep -E 'mikrotik|router watch'
curl -s -H "X-API-Token: <api_token>" http://127.0.0.1:5056/api/mikrotik/data   # connected, last_error, pending_blocks
```

Se zapnutým `auto_block` přijde po 10 minutách trvajícího selhání (klíč, spojení, odmítnutá blokace) upozornění a v Sentinelu vznikne nález; hlásí se i náprava.

| Příznak | Co zkontrolovat |
|---|---|
| `Permission denied` | jméno uživatele, naimportovaný veřejný klíč, `address=` účtu, čitelnost klíče pro `sentinel-alert` |
| Timeout nebo odmítnuté spojení | `host`, služba SSH routeru a její povolené adresy, pravidla `input` na routeru |
| Změnil se host key (router přeinstalován) | ověřte, že je to opravdu váš router, pak `sudo -u sentinel-alert ssh-keygen -R 192.0.2.1 -f /var/lib/sentinel-alert/known_hosts` |
| Přihlášení funguje, blokace ne | skupině chybí `write` |
| Adresa je na seznamu a útočí dál | pravidlo drop chybí, je vypnuté nebo pod pravidlem accept |
| Adresa na seznamu není | je ve whitelistu, `auto_block` vypnutý, režim `work`, nedosažený práh, nebo se router právě restartoval (v journalu `the router was restarted`) |

## Blocklist feed: stahování místo posílání

Alert má také [blocklist feed](alert.md#blocklist-feed) (ve výchozím stavu vypnutý), který si stáhne kdokoli s tokenem. **Není to kopie `blocked_ips`** a posílání nenahrazuje (všechny blokace viz [předposlední oddíl](#router-si-vsechny-blokace-stahuje-sam-experimentalni)).

| Ve feedu je | Ve feedu není |
|---|---|
| veřejné adresy z honeypotu a sledování proxy za `ttl_days` (30), s aspoň `min_hits` (3) zásahy nebo `min_services` (2) službami | ruční a hromadné blokace, bany z fail2ban, blokace z threat intel, zemí a playbooků, události z příchozího webhooku |
| | soukromé adresy, `auto_block_ignore`, zachycené přihlašovací údaje a příkazy, ukázkové útoky vygenerované správcem |
| | adresy, které poslaly jen relace `browser-like` (viz [krátké blokace](#co-se-na-seznam-dostane-a-na-jak-dlouho)) |

Odblokování na routeru adresu z feedu neodstraní.

```bash
curl -H "Authorization: Bearer <token>" https://alert.example.org/feed/blocklist.txt
```

### Příklad pro RouterOS

!!! warning "Na routeru neotestováno"
    Skript je sestavený podle manuálu RouterOS ([Fetch](https://manual.mikrotik.com/docs/system-information-and-utilities/fetch/), [Scripting](https://manual.mikrotik.com/docs/developer-guides/scripting/)) a **na routeru spuštěn nebyl**. Vyzkoušejte ho nejdřív na zkušebním zařízení.

```routeros
:local url "https://alert.example.org/feed/blocklist.txt"
:local auth "Authorization: Bearer <token>"
:local body ([/tool fetch url=$url http-header-field=$auth check-certificate=yes output=user as-value]->"data")
:if ([:len $body] >= 64512) do={ :error "feed truncated" }
:foreach row in=[:deserialize value=$body from=dsv delimiter=" " options=dsv.plain] do={
    :local ip [:toip ($row->0)]
    :if ([:typeof $ip] = "ip") do={
        :onerror e in={ /ip firewall address-list add list=sentinel_feed address=$ip timeout=1d } do={}
    }
}
```

- Skript čte stažené jen jako data. **Stažený soubor nikdy nespouštějte přes `/import`**: provedlo by se cokoli, co server poslal.
- Ponechte `check-certificate=yes` (ve výchozím stavu fetch neověřuje). Jméno v certifikátu musí souhlasit; u vlastní certifikační autority naimportujte její certifikát přes `/certificate/import`.
- Plní samostatný seznam `sentinel_feed`; ten potřebuje vlastní pravidla drop, stejná jako výše s `src-address-list=sentinel_feed`.
- Záznam vydrží den; skript spouštějte z `/system scheduler`, např. každou hodinu. Vypršelá adresa, která ve feedu stále je, se vrátí při dalším spuštění.
- `output=user` pojme nejvýše 63 KiB a zbytek tiše ořízne, proto kontrola délky. `/tool fetch` není dostupný v device-mode `home`.
- Token je čitelný z konfigurace routeru. Každému routeru dejte vlastní, ať ho můžete zrušit.

## Router si všechny blokace stahuje sám (experimentální)

Místo aby Alert zapisoval do routeru, může se router Alertu na blokace ptát sám. Ve výchozím stavu vypnuto; posílání přes SSH popsané výše běží vedle toho dál. Nejdřív nechte běžet obojí a oba seznamy porovnejte, potom [posílání vypněte](#vypnuti-posilani-pres-ssh).

!!! note "Vyzkoušeno na jednom routeru"
    Skript běžel na malém routeru s RouterOS 7 a několika tisíci záznamy, ruční spuštění i z plánovače, s politikami `read,write,test`. Neověřené zůstává chování po restartu routeru, `:toip` na neplatném vstupu a starší verze RouterOS.

```ini
# /etc/sentinel/sentinel-alert.conf
[feed]
# nezávislé na `enabled`, které zveřejňuje seznam útočníků
router = true
```

Vytvořte klíč typu *router* (okno nastavení, zaškrtávátko *router*, nebo `POST /api/feed/tokens` s `{"name": "gw", "scope": "router"}`). Čte jen seznam pro router a klíč příjemce ho číst nemůže. Posílá se pouze v hlavičce.

Seznam je záznam Alertu o jeho blokacích: automatické, ruční, hromadné, podle zemí, z threat intel a z playbooků, bez odblokovaných, vypršelých, whitelistovaných, soukromých a IPv6 adres. Při prvním startu Alert převezme záznamy, které už v `blocked_ips` jsou.

| Požadavek | Odpověď |
|---|---|
| `GET /feed/router/version` | `<revize>-<hodina>`; mění se s každou blokací i odblokováním a nejméně jednou za hodinu |
| `GET /feed/router?page=1&v=<verze>` | `SAB1 <verze> <stránek>`, řádky `<IPv4> <sekundy>` (nejvýše 7 dní, každým stažením se obnoví), `END <řádků>`; 1000 řádků na stránku, 5 stránek |
| `GET /feed/router/ack?v=<verze>&n=<počet>` | router hlásí, co použil; zobrazí se u klíče a v `GET /api/feed/tokens` |

Skript uložený na routeru jako `/system script` s názvem `sentinel`:

Klíč je v souboru, ne ve skriptu: RouterOS při přidání skriptu zapíše celý zdroj do logu a `/export` skripty obsahuje. Uložte klíč bez konce řádku do souboru `sentinel-token.txt` (nahrajte ho, nepište ho do terminálu).

```routeros
:if ([/system script job print count-only as-value where script=[:jobname]] > 1) do={ :error "busy" }
# the version already applied: kept in a timed address-list entry (globals of a scheduled run do not persist)
:local s [/ip firewall address-list find where list="sentinel_feed_state"]
:local sGen ""
:local sHour ""
:if ([:len $s] > 0) do={
    :set sGen [/ip firewall address-list get [:pick $s 0] comment]
    :set sHour [:pick $sGen ([:find $sGen "-"] + 1) [:len $sGen]]
}
:local u "https://alert.example.org/feed/router"
:local h ("Authorization: Bearer " . [/file get sentinel-token.txt contents])
:local get do={ :return ([/tool fetch url=$1 http-header-field=$2 check-certificate=yes-without-crl output=user as-value]->"data") }
:onerror e in={
    :local v [$get ("$u/version") $h]
    :if ($v != $sGen) do={
        :local hr [:pick $v ([:find $v "-"] + 1) [:len $v]]
        :local want [:toarray ""]
        :local p 1
        :local pages 1
        :while ($p <= $pages) do={
            :local r [:deserialize value=[$get ("$u\?page=$p&v=$v") $h] from=dsv delimiter=" " options=dsv.plain]
            :local last ([:len $r] - 1)
            :if (($r->0->0) != "SAB1" || ($r->0->1) != $v || ($r->$last->0) != "END" || [:tonum ($r->$last->1)] != ($last - 1)) do={ :error "bad feed" }
            :set pages [:tonum ($r->0->2)]
            :if ($pages > 5) do={ :error "too big" }
            :foreach x in=[:pick $r 1 $last] do={
                :local a [:toip ($x->0)]
                :local t [:tonum ($x->1)]
                :if ([:typeof $a] = "ip" && $t > 0 && $t <= 604800) do={ :set ($want->[:tostr $a]) $t }
            }
            :set p ($p + 1)
        }
        :local have [:toarray ""]
        :foreach e in=[/ip firewall address-list print as-value where list=sentinel_feed] do={ :set ($have->($e->"address")) ($e->".id") }
        :foreach ip,t in=$want do={
            :onerror x in={
                :local i ($have->$ip)
                :if ([:typeof $i] = "nothing") do={
                    /ip firewall address-list add list=sentinel_feed address=[:toip $ip] timeout=[:totime $t]
                } else={
                    :if ($hr != $sHour) do={ /ip firewall address-list set $i timeout=[:totime $t] }
                }
            } do={ :log warning "sentinel $ip: $x" }
        }
        :if ([:len $have] < 100 || [:len $want] * 2 >= [:len $have]) do={
            :foreach ip,i in=$have do={
                :if ([:typeof ($want->$ip)] = "nothing") do={ :onerror x in={ /ip firewall address-list remove $i } do={} }
            }
        }
        :if ([:len $s] > 0) do={ /ip firewall address-list set [:pick $s 0] comment=$v timeout=1d } else={ /ip firewall address-list add list=sentinel_feed_state address=192.0.2.1 comment=$v timeout=1d }
        $get ("$u/ack\?v=$v&n=" . [:len $want]) $h
    }
} do={ :log warning "sentinel sync: $e" }
```

```routeros
/system scheduler add name=sentinel start-time=startup interval=5m on-event=sentinel
```

Pravidla: nejdřív accept pro vaše adresy správy (seznam `sentinel_never`, který spravuje jen správce routeru), **až potom** drop:

```routeros
/ip firewall filter add chain=input src-address-list=sentinel_never action=accept
/ip firewall filter add chain=input in-interface-list=WAN src-address-list=sentinel_feed action=drop
/ip firewall filter add chain=forward in-interface-list=WAN src-address-list=sentinel_feed action=drop
```

Pokud router už zahazuje v `/ip firewall raw` (před NAT), přidejte stejnou dvojici accept a drop tam: `chain=prerouting in-interface=<WAN>`. Platí pak i pro přesměrované porty a filtrační pravidla nejsou potřeba.

`filter add` přidá pravidla na **konec**: přesuňte všechna tři v tomto pořadí nad každé pravidlo, které přijímá provoz z internetu (i přesměrované porty), jinak drop nemusí blokovat nic.

- Skript čte stažené jen jako data; do firewallu jde pouze hodnota typu IP adresa. **Stažený soubor nikdy nespouštějte přes `/import`.**
- Ponechte ověření certifikátu (`check-certificate`): ve výchozím stavu fetch neověřuje. Jméno v certifikátu musí souhlasit, vlastní autoritu je nutné naimportovat a router potřebuje správný čas (NTP). `yes-without-crl` nekontroluje odvolání.
- Rozbitá nebo uříznutá odpověď nic nezmění; záznamy dožijí podle timeoutů. Je-li Alert nedostupný déle než 7 dní, skončí i trvalé blokace.
- Pojistka: při 100 a více záznamech seznam, který spadl pod polovinu, nic nemaže. Po hromadném odblokování smažte `sentinel_feed` ručně.
- Blokace i odblokování se na router dostanou v rámci intervalu plánovače. Změřeno na malém routeru s RouterOS 7 s několika tisíci záznamy: běh beze změny je okamžitý, běh po změně trvá asi 25 sekund při čtvrtině CPU; proto 5 minut. Po restartu seznam znovu naplní první spuštění.
- `/tool fetch` není dostupný v device-mode `home`.
- Na internet vystavte jen `/feed/`.

### Když se router přestane ptát

Klíč routeru, který se už použil a pak 10 minut zůstane nepoužitý, se ohlásí: upozornění, živý log a nález v Sentinelu. Znovu se ohlásí, až se router 10 minut ptá bez delší přestávky, takže ojedinělý dotaz poplach neukončí. Zrušení klíče nebo vypnutí `router` sledování klíče ukončí. Po restartu dá Alert routeru dalších 10 minut. Nález je s vypnutým posíláním *high*, dokud posílání běží, *medium*.

Hlídají se jen dotazy: router, který se ptá, ale seznam neumí použít, se neohlásí (porovnejte čas a počet u klíče).

### Vypnutí posílání přes SSH

```ini
[mikrotik]
# výchozí true
push = false
[feed]
router = true
```

S `push = false` se Alert k routeru vůbec nepřihlašuje; `host`, `ssh_user` ani `ssh_key` nejsou potřeba. Blokace je záznam Alertu: vyprší, ctí `auto_block_ignore` i odblokování, je vidět v záložce **Local Network** a na `/api/mikrotik/blocked` a denní údržba dál maže staré blokace z honeypotu. `auto_block` funguje jako dřív.

- Udělejte to až po ověření skriptu na routeru a pravidel pro `sentinel_feed`: od té chvíle nic jiného neblokuje.
- Blokovat lze jen **veřejné IPv4** adresy; ostatní se odmítnou.
- Pravidla filter a NAT routeru se už neukazují a nejdou přepínat z webu.
- `push = false` bez `router = true` neblokuje nic (při startu to řekne journal).
- Co už na routeru v `blocked_ips` je, zůstane do vypršení; trvalé záznamy, dokud je nesmažete, a odblokování v Alertu se jich už netýká. Vyexportujte, co potřebujete, smažte seznam a jeho pravidlo a potom odeberte účet i klíč:

```routeros
/ip firewall address-list remove [find list=blocked_ips]
/user remove sentinel-user
```

- Zpět k posílání: nastavte znovu `push = true`. Blokace vzniklé mezitím se do `blocked_ips` pošlou až po nejbližším restartu routeru.
