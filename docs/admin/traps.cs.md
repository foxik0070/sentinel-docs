# Pasti

Past je něco, na co nemá nikdo důvod sáhnout. Kdo na ni sáhne, zabloudil, skenuje síť, nebo útočí, takže planých poplachů je málo. Sentinel má tři druhy:

| Past | Kde | Koho chytá | Ve výchozím stavu |
|---|---|---|---|
| [Honeypot](#honeypot): falešné služby | [Alert](../components/alert.md) | útočníky z internetu | zapnutý, SSH na 2222 a HTTP na 8080 |
| [Bludiště](#bludiste): nekonečná „obnova klíče“ | uvnitř honeypotu | útočníky, kteří jdou dál, hlavně automatické | zapnuté, v SSH pasti pro polovinu adres |
| [Návnadový soubor](#navnadovy-soubor): vymyšlené přístupové údaje | každý stroj s agentem | toho, kdo už je na stroji jako root | zapnutý |

```mermaid
flowchart LR
    I["Útočník<br/>z internetu"] --> H["Honeypot<br/>SSH, HTTP…"]
    H --> M["Bludiště<br/>nikdy nekončí"]
    R["Útočník<br/>na stroji"] --> F["Návnadový soubor<br/>/root/.recovery-api.conf"]
    F -->|použije klíč| M
    H -->|nízká / střední| S["Sentinel"]
    H -.->|volitelně| B["blokace na routeru"]
    F -->|kritická| S
    M -->|nález| S
```

## Honeypot

Alert otevře služby, které vypadají jako skutečné, a jen zapisuje, kdo přišel.

| Služba | Co vidí návštěvník |
|---|---|
| SSH (2222) | pozdrav; s `ssh_capture` celé přihlášení a shell, viz níže |
| HTTP (8080) | žádost o jméno a heslo |
| `ftp`, `telnet`, `smtp`, `vnc`, `mysql`, `redis` | pozdrav dané služby |
| `rdp`, `smb` | otevřený port bez jakékoli odpovědi; zapíše se jen spojení |
| `minecraft` | server, který odpoví do seznamu serverů a přihlášení odmítne |

Poslední tři řádky jsou vypnuté, dokud je nevypíšete v `[honeypot] extra_services`. Používají obvyklé porty (21, 23, 25, 5900, 3306, 6379, 3389, 445, 25565), takže na nich nesmí běžet skutečná služba.

```ini
# /etc/sentinel/sentinel-alert.conf
[honeypot]
enabled = true
ssh_port = 2222
http_port = 8080
ssh_capture = true               # potřebuje asyncssh; bez něj jen pozdrav
extra_services = telnet,redis    # prázdné = žádné
```

**SSH s `ssh_capture`.** Přijme se každé jméno a heslo. Návštěvník dostane shell, který si pamatuje příkazy a na ty nejběžnější odpovídá připravenými texty. **Nic se nespouští**: ze vstupu nevede žádná cesta k programu. Relace skončí po minutě ticha, spojení nejpozději po třech minutách.

**Co následuje po zásahu:**

1. K adrese se doplní země a poskytovatel a uloží se s tím, co poslala.
2. Sentinel dostane nález `fail2ban_honeypot`, nízký; střední, když v poslaném textu jsou typické příkazy útočníka nebo je text dlouhý. Příkazy napsané v SSH pasti jsou v Alertu, závažnost nezvyšují.
3. S `[mikrotik] auto_block = true` (domácí režim) se adresa po 3 zásazích během 24 hodin zablokuje na routeru, na rok. Když vše, co poslala, mohla způsobit webová stránka v prohlížeči nevinného návštěvníka, trvá blokace hodinu.

**Soukromé adresy past nechytá.** Honeypot spojení z vaší vlastní sítě zavře bez odpovědi a nic nezapíše. SSH past s ním mluví, ale také ho nezapíše. Jedinou výjimkou je bludiště přes HTTP, protože návnadový soubor čte někdo zevnitř.

### Bezpečnost

- Z balíčku běží honeypot jako samostatná služba `sentinel-alert-honeypot` pod účtem bez práv a hesla ani klíče z konfigurace Alertu nedostane.
- Nejvýš 200 spojení najednou, 10 z jedné adresy, takže záplava Alert nepoloží.
- Na past směrujte jen její porty, nikdy webové rozhraní Alertu.

## Bludiště

Kdo v SSH pasti najde program `recover` nebo na HTTP honeypotu adresu `/recover`, dostane nabídku „obnovy nouzového klíče“ ukrytého ve třech trezorech. První dva se dají vyřešit. **Třetí nikdy nekončí.** Útočník, často automatický, tráví čas tam místo na vašich strojích. Části klíče jsou vymyšlené a nic neotevírají.

Sentinel dostane nález, když začne hrát někdo z internetu, nejvýš jednou za 6 hodin.

```ini
[honeypot]
maze = true          # false = vypnuto
maze_share = 50      # kolik procent adres ho v SSH pasti najde
lure = false         # true = hra se sama ukáže a je delší
```

### Hra tam, kam se útočníci dívají

Útočníci často spustí pár příkazů a soubory si nevypíšou, takže hru neuvidí. S `lure = true` (od Alertu 2026.12.098, ve výchozím stavu vypnuto, vyžaduje `maze`) dostanou adresy z `maze_share` jiný stroj; ostatní adresy a [pokus s výzvou](../components/alert.md#trap-evaluation) zůstávají beze změny.

- Po prvním příkazu spojení, kterým se útočník po stroji rozhlíží, ukáže jeden řádek na hru. Klient, který posílá jediný příkaz, ho dostane na chybovém výstupu, takže výstup příkazu zůstane stejný. Interaktivní shell ho ukáže po přihlášení a v `cat /etc/motd`.
- Několik běžných příkazů odpoví věrohodně místo `command not found`. Stále se nic nespouští.
- Hra je bohatší: čtyři trezory s východem a pátý bez konce, příběh, vzkazy a nápovědy (`recover story`, `read`, `status`, `hint`), přes SSH i na `/recover`. Stejné vzkazy nesou poštovní stránky webového bludiště.

## Falešné grafické karty

```ini
[honeypot]
fake_gpu = true      # výchozí false
```

Od Alertu 2026.12.098. SSH past odpovídá jako stroj se dvěma nečinnými grafickými kartami, s odpovídajícím procesorem a pamětí a s adresářem, který vypadá jako trénování modelu. Je to jen text: nic neběží, nepočítá a nic se nedá stáhnout. Funguje i bez `lure` a platí pro každou relaci; vyžaduje `ssh_capture`.

`lure` a `fake_gpu` mění, co útočník vidí. Zapínejte je jen mezi měřeními výzvy, jinak porovnáváte různé pasti.

## Webové bludiště {#web-maze}

Vymyšlená firma na HTTP pasti (od Alertu 2026.12.098, ve výchozím stavu vypnuté): web s nástroji pro zaměstnance, partnerské API s hostovským tokenem, úložiště zdrojových kódů, sestavovací server, objektové úložiště, trezor, adresář lidí a archiv pošty. Je určené pro útočné AI agenty a skripty: každá stránka prozradí přístupový údaj a cestu ke dvěma dalším službám, bez konce. Žádná odměna ani shell tam není; nic se nespouští ani nestahuje a nic z požadavku se neobjeví v odpovědi. Přístupový údaj použitý z jiné adresy obě adresy propojí.

```ini
[honeypot]
web_maze = true      # výchozí false
web_maze_hold = 0    # kolik minut se zdroj nechá být před automatickou blokací (nejvýš 1440)
```

- Se zapnutým bludištěm odpovídají `/`, `/robots.txt`, `/staff`, `/api` a stránky firmy jejím obsahem; všechny ostatní adresy jako dosud, `/recover` také.
- Alert vede jeden záznam na zdroj a návštěvu místo jednoho na každý požadavek: jak hluboko se dostal, kolik požadavků, které služby a propojené adresy. Ukazuje to detail adresy a živý log a v exportovaném blocklistu se počítá jako jeden zásah.
- Zátěž je omezená: nejvýš 2000 zdrojů v paměti, po 6 hodinách ticha se zapomínají, 60 stránek za minutu na jeden (pak `429`), 4 kB na odpověď.
- Automatická blokace počítá každý požadavek jako bez bludiště. S `web_maze_hold` nad 0 se blokace zdroje, který do bludiště vstoupil, pošle až po tolika minutách; čekající blokace přežije restart. Bany z fail2ban a pravidla playbooků nečekají. Útočník zůstane déle nezablokovaný, proto použijte jen tehdy, když past nevede nikam dál.
- Soukromé adresy odpověď nedostanou, stejně jako jinde v pasti; zkoušejte zvenčí a nejdřív si přečtěte upozornění u [zkoušení pastí](#testing-the-traps-safely).

## Návnadový soubor

Agent uloží soubor `/root/.recovery-api.conf`, čitelný jen pro roota. Vypadá jako přístupové údaje k obnově systému: adresa a klíč. Klíč nic neotevírá, ale nese v sobě jméno stroje.

- **Když někdo soubor přečte**, přijde asi do pěti minut kritický nález. Když běží auditd, řekne i to, který účet a program ho četl. Nález uzavírá jen člověk.
- **Když někdo klíč použije** na honeypotu, Alert ohlásí, ze kterého stroje klíč je a ze které adresy přišel. K tomu musí soubor odkazovat na váš Alert:

```yaml
# /etc/sentinel/agent_config.yaml
checks:
  decoy:
    enabled: true                                  # false soubor odstraní
    url: http://alert.example.org:8080/recover     # HTTP honeypot vašeho Alertu
    secret: "<dlouhý náhodný řetězec>"             # volitelné, stejné jako decoy_secret v Alertu
```

**Tajemství.** Bez něj si klíč se jménem libovolného stroje vymyslí každý, kdo zná formát. S ním je klíč podepsaný. V Alertu je to `[honeypot] decoy_secret`; dokud ho nemají všichni agenti, nastavte tam `decoy_accept_unsigned = true`.

**Soubor vynechte ze záloh a antivirové kontroly** adresáře `/root`, jinak spustí poplach. Program, který ho číst musí, patří do `checks.decoy.ignore_exe`; podmínky jsou u [agenta](../components/agent.md#navnadovy-soubor).

**Soubor se zapisuje jednou.** Po změně `url` nebo `secret` ho smažte; agent během několika minut zapíše nový.

**Nefunguje** na svazku připojeném s `noatime`: agent pozná čtení podle času posledního přístupu.

## Jak pasti bezpečně vyzkoušet {#testing-the-traps-safely}

Napřed to řekněte kolegům a dělejte to, když nikdo neřeší skutečný incident.

!!! warning "Nezablokujte se"
    Zkouška z internetu je skutečný zásah. Adresu, ze které přijdete, dejte předem do `[mikrotik] auto_block_ignore` a restartujte Alert. Používejte jen vymyšlená jména a hesla: vše, co napíšete, se uloží.

| Past | Jak | Co máte vidět |
|---|---|---|
| HTTP honeypot | zvenku, třeba z telefonu bez Wi-Fi: `curl -i http://<veřejná adresa>:8080/` | `401`, se zapnutým `web_maze` stránka vymyšlené firmy; nový záznam v Alertu, nález v Sentinelu |
| SSH past | zvenku: `ssh -p 2222 test@<veřejná adresa>`, libovolné heslo, pak `id` a `exit` | výzva serveru; v Alertu záznam s příkazy |
| Bludiště | i zevnitř: `curl http://<alert>:8080/recover`, pak `curl http://<alert>:8080/recover/look` | text hry; ze soukromé adresy **žádný** nález |
| Návnadový soubor | na jednom zkušebním stroji: `sudo cat /root/.recovery-api.conf` | asi do pěti minut kritický nález *Přečtený návnadový soubor* |
| Klíč z návnady | s adresou a klíčem z toho souboru: `curl "<adresa>?token=<klíč>"` | nález *Použitý návnadový klíč* se jménem stroje; stejný stroj a adresa nejvýš jednou za hodinu |

Po zkoušce nálezy uzavřete s poznámkou, že šlo o zkoušku. Nález o návnadě zůstane otevřený, dokud to neuděláte.

Když zkouška honeypotu zevnitř nic neukáže, je to správně, viz výše. Zevnitř zkontrolujte `systemctl status sentinel-alert-honeypot`.

## Když selže past sama

Mrtvá past vypadá jako noc bez útoků. Alert ji proto hlídá a pošle nález `sentinel_alert_honeypot_watch`:

| Nález | Kdy |
|---|---|
| vysoký | zásahy se 5 minut nedostanou do databáze |
| střední | nezvyklé ticho: aspoň 2 hodiny a třikrát déle než její delší pauzy v minulosti; potřebuje týden historie a aspoň 20 zásahů denně |

S `[honeypot] enabled = false` se nehlídá nic.
