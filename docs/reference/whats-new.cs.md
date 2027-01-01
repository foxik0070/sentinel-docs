# Co je nového — historie verzí

```
                   ##
               ++########++
              ++++###+++++++
             +++++++++++-++-.
            ++++++#++++++-+-
             ++######+++++--
             +++  ####+  -+-
              ++++######++-
              ++++#######+-#
               ++++######++-+.-+
              ++++++###+++##+---++#
            +++++++++###+#######++++++++
         -+++++++++++###+#####+#+++++----..-
      ++-++++++++#######+######++++++++--..  .
     ---++++##+++#####++####++++#++++---.....
    --+++++############++###++++#+++---........
   --++++++##++##########++++++++++----.........
   --+++++#####++#####+#+++++++++++++-.-.........
   --++++#####+########++++++-+++++-++--------.-..
   ++++##########+####++++++-+++++++-+++---------.

        S E N T I N E L   C O M M A N D E R
                   v2027.01.001
```

**Hybridní AI log monitor a analyzátor pro enterprise Linux infrastrukturu**

---

## Co je nového ve v2027.01.001, agent 2027.01.001, Alert 2027.01.001, brána 2027.01.001, Aegis 2027.01.001, Overwatch 2027.01.001, konzole 2027.01.001, HW robot 2027.01.001, notify 2027.01.001, dashboard 2027.01.001, Beacon 2027.01.001

Od roku 2027 je verze rok.měsíc.číslo; číslo začíná každý měsíc znovu od 001, proto se verze vždy píše celá.

**Zkontrolujte před aktualizací**

- Agent hlídá víc souborů (capabilities souborů, uživatelské jednotky systemd, repozitáře balíčků, pravidla polkit, spouštěcí soubory shellu a další): počítejte s nálezy o změnách, které dřív neviděl.
- Jednotka znalostní báze běží pod účtem služby. Ručně nainstalovaná jednotka potřebuje `deploy/systemd/README.md`.
- Overwatch instaluje svou konfiguraci jako `root:sentinel-overwatch` s právy 0640.

**Sentinel**

- Uklizené menu: otevřená je vždy jen jedna skupina, nová skupina **Správa** a uživatelská nabídka má jen osobní nastavení.
- [Okno Zařízení](../user/agents.md#clients) vypisuje displeje, telefony, hodinky, Beacon, konzoli a další klienty.
- Nastavení sondy [Aegis](../components/aegis.md) jde měnit v Sentinelu a vyřazenou sondu odebrat.
- `/healthz` pro vnějšího hlídače, hromadné odložení nálezů, [povinný druhý faktor](../admin/access.md) (ve výchozím stavu vypnuto), `failures` u `heartbeat_urls`.
- Nález o změně souboru ukazuje popis klíče použitého k přihlášení, je to jen popisek.
- Opravy blokování (trvalá blokace došla na router jako dočasná, neúspěšná blokace na routeru se hlásila jako úspěch, překlep v adrese umlčel signaturu všem).

**Ostatní komponenty**

- **Agent 2027.01.001:** změna hlídaného souboru jmenuje klíč SSH a osobu i u staršího přihlášení; kontejnery už nehlásí hardware a jádro svého hostitele; během nedostupnosti serveru se nic z fronty neztratí.
- **Alert 2027.01.001:** službu jde upravit a její kontroly pozastavit; opravy kontroly DNS, návnadové hry a webového bludiště.
- **Brána 2027.01.001:** chybný klíč poslaný na `/health` se zpomaluje a omezuje.
- **Aegis 2027.01.001:** domácí sítě, `never_block` a interval hlášení ze Sentinelu (`remote_settings: false` je odmítne).
- **Overwatch 2027.01.001:** chybná konfigurace už nezastaví start; kontroly scheduleru jde vypnout.
- **Konzole 2027.01.001:** příkaz s rizikem 40 a víc chce napsat jméno stroje.
- **HW robot 2027.01.001:** odpověď bez seznamu nálezů je ztracené spojení, ne „žádné incidenty“.
- **Notify 2027.01.001:** log je v journalu pod `sentinel-notify`.
- **Dashboard 2027.01.001:** `sentinel-dashboard edit` upraví spárovaný displej bez nového párování; `claim_from_console`.
- **Beacon 2027.01.001:** okno s otevřenými nálezy.

## Co je nového v aplikaci 2027.01.001 až 2027.01.003

- **Hodinky** mají nový vzhled, čtyři další dlaždice a říkají, které Sentinely počítají.
- Během služby jde kritický nález převzít tlačítkem **Vím o tom**.
- Aktualizace aplikace musí být podepsané; aktualizace hodinek z telefonu je spolehlivější.
- **2027.01.003:** aplikace hlásí každému Sentinelu svou verzi a hodinky pro okno Zařízení.

---

## Co je nového ve v2026.12.206, agent 133, brána 025, Aegis 022, Overwatch 022, konzole 014, HW robot 008

- Záložka **Příchozí** v **Notifikace a Integrace**: poslední doručení, počet a poslední odmítnutí každého příchozího webhooku. Kompaktní zobrazení seznamu nálezů.
- **`sentinel-cli`:** `--json`, `issues --host` a `--severity`, návratové kódy 2 (použití), 3 (server nedostupný) a 4 (odmítnuto); česky jen s českým locale.
- Každá odpověď `429` říká, kdy to zkusit znovu (`Retry-After`).
- **Agent 130–133:** podepsaný repozitář RHEL se už nehlásí jako neověřený; kontejnery nehlásí teplotu a napájení stroje, na kterém běží; méně CPU pro root pomocníka.
- **Brána 025** (od 024 opravy neočekávaných a přerušených odpovědí backendu), **Aegis 022** (poškozený stavový soubor už nezastaví sondu).
- **Overwatch 022:** `--check-config --json`, `scheduler.log_stale_days`, uzel ve více partitions dostane nejhorší stav.
- **Konzole 014:** `API_KEY_COMMAND`, zvonek při novém kritickém nálezu, řazení a panely se pamatují.
- **HW robot 008:** více nastavení na jeho webové stránce.

## Co je nového v aplikaci 018 (a 017)

- **[Hodinky s Wear OS](../components/app.md#hodinky):** dlaždice, komplikace a aplikace v hodinkách; v telefonu **Více → Hodinky**; hodinková aplikace se aktualizuje sama.
- Registrace klíče telefonu znovu chce heslo (016).

## Co je nového ve v2026.12.205, dashboard 006

- **Bezpečnost:** kontrola příkazů „jen pro čtení“, chybné kódy 2FA, odstranění klíčů telefonů při změně druhého faktoru a kdo smí měnit nástěnný displej.
- Hodnota špatného typu v `config.yaml` už nezastaví start. Hromadné SSH s `;` spouští každý příkaz zvlášť.
- **Dashboard 006:** u více Sentinelů už vypnutí z řídicího neutiší ostatní; opravy párování.

## Co je nového ve v2026.12.204, aplikace 015, dashboard 005 (docs 108)

- **Okno [Displeje](../admin/access.md#okno-displeje):** nastavení a odebrání nástěnných displejů (dashboard 2026.12.005).
- **[Klíč telefonu](../admin/access.md#klic-telefonu):** akce superadmina z aplikace se potvrzují otiskem, fungují i s 2FA.
- **[Správa z aplikace](../components/app.md#sprava)** (2026.12.015): schvalování strojů, relace, klíče, telefony, zálohy, údržby a další.
- Plánované údržby jdou upravit; rozbor od AI odpovídá v jazyce toho, kdo se ptá; nízký nález Sentinelu o sobě se eskaluje nejvýš na střední.

## Co je nového v Alertu 098 (docs 108)

Všechny nové pasti jsou ve výchozím stavu vypnuté a odpovídají jen textem.

- **[Webové bludiště](../admin/traps.md#web-maze):** vymyšlená firma na HTTP pasti pro útočné agenty (`web_maze`, `web_maze_hold`).
- **[Hra na očích a bohatší](../admin/traps.md#hra-tam-kam-se-utocnici-divaji)** (`lure`) a **[falešné grafické karty](../admin/traps.md#falesne-graficke-karty)** (`fake_gpu`) v SSH pasti.
- **[Vyhodnocení pasti](../components/alert.md#trap-evaluation):** druhy relací, pokus s výzvou (`notice_since`) a návnadová hra.

## Co je nového ve v2026.12.203, dashboard 002, notify 004 (docs 107)

- **Nový displej** bez psaní na něm: **Přidat displej** v nabídce nebo QR kód v aplikaci, viz [Spárování nástěnné obrazovky](../admin/access.md#sparovani-nastenne-obrazovky). Dashboard běží na HTTPS a má aplikaci pro Android TV, která se sama aktualizuje.
- **Provoz** nahrazuje okno *Stav částí*; **statistiky přenosu upozornění** pro superadmina.
- Běh, který nic nespustil, má stav **Simulováno**; nová volba `inbound_webhook.require_signed`.
- Stroj už nemůže sám zavřít kritický nález o zásahu do logů nebo agenta.

## Co je nového ve v2026.12.202 a 201, agent 128, Alert 095, Aegis 020, brána 023, notify 003, Overwatch 021 (docs 106)

Sentinel Commander 201 a 202 přicházejí spolu s menšími vylepšeními ostatních součástí.

### Než aktualizujete

- **AI brána bez klíčů:** požadavek, jehož `Host` je plné doménové jméno, se odmítne. Klient nebo proxy, které se tak obracejí, potřebují klíč. Viz [AI brána](../components/ai-gateway.md).
- **Alert s MISP:** hodnoty s maskou nebo portem se nově porovnávají; se zapnutým `intel_autoblock` může být na routeru zablokováno víc adres. Viz [Alert](../components/alert.md).
- **Agent:** teplota procesoru se čte ze senzoru procesoru a může se lišit od dřívější hodnoty (`checks.temperature.sensor`).
- **Overwatch:** uzly ve stavu `blocked`, `perfctrs` nebo `future` už nejsou závada; jejich nálezy se uzavřou.
- **Aegis:** konfigurační soubor zadaný přes `-c`, který neexistuje, je nově chyba.

### Sentinel Commander

- **Přístupové klíče** (passkey: otisk, obličej, telefon) místo kódu TOTP po zadání hesla. Viz [Přístup a role](../admin/access.md#pristupovy-klic-passkey-misto-kodu).
- **Klíč nástěnné obrazovky** (`read:display`), který smí volat jen `GET /api/display`. Viz [Referenci API](../dev/api.md#co-dostane-nastenna-obrazovka).
- **Schválení nové nástěnné obrazovky** na `/dashboard/approve`, ve výchozím stavu vypnuté. Viz [Spárování nástěnné obrazovky](../admin/access.md#sparovani-nastenne-obrazovky).
- Záložka *Spolupracovníci* v okně zařízení se nově jmenuje **Doplňky**.
- Blokace za chybná hesla přežije restart; odkaz na jiném webu vás už neodhlásí.
- Export CSV se závažností, prvním výskytem a časem vyřešení (`?resolved_days=N`); kontrola stavu počítá nedoručené zprávy; příjem z Windows řekne, kolik událostí nepřijal.
- Volitelná kontrola aktualizací přes SSH už nepovažuje stroj bez apt za stroj bez aktualizací.

### Ostatní součásti

- **Agent 128:** `systemctl reload`, `--issues --json`, `--list-checks`, `--version`, `--test --no-wait`; úspornější root pomocník; opravená jména RAID s `_` a SMART disků od `sdaa`.
- **Alert 095:** opravy RSS, CEF, pravidel Prometheus, trendů, chyb MQTT a SIEM; filtr certifikátů končících do 30 dnů; viditelný focus klávesnice.
- **Aegis 020:** `systemctl reload`, nastavení v logu, zkrácený log se čte od začátku.
- **AI brána 023:** klíče jako SHA-256, `--new-key`, `--version`, respektuje `Retry-After`, chyby ve tvaru API OpenAI.
- **notify 003:** `source rename`, `source list --json`, `--version`.
- **Overwatch 021:** `--check-config --json`, `-v` loguje příkazy, `scheduler.log_stale_days`.

---

## Co je nového ve v2026.12.200 a aplikaci 012

- Nálezy o změněných souborech se stejnými přihlášeními přes SSH jde v aplikaci potvrdit najednou jako [plánovanou změnu](../user/findings.md#planovane-zmeny).
- Trvalé slabé místo, které člověk vyřešil, se během jeho trvání znovu neotevře (kritická ano); zůstává v Security Center.
- Kdo nález vyřešil, o tom už nedostane upozornění.
- Aplikace má nově seznam: gesta, skupiny podle stáří, hledání ve všem a průvodce nastavením.

---

## Co je nového ve v2026.12.199, agent 127, Alert 094, Aegis 019, brána 022, aplikace 010, konzole 012, HW robot 006, notify 002, Overwatch 020 (docs 105)

Vydání oprav a zpevnění po revizi všech součástí.

### Než aktualizujete

- **AI brána:** spusťte `--check-config`. Neznámé volby a špatné typy zastaví start, backend `external` potřebuje `https` (nebo `allow_http: true`) a `model`. Viz [AI brána](../components/ai-gateway.md).
- **Alert:** certifikát poštovního serveru se ověřuje (vlastní autorita: `[alerts] smtp_ca`); auditní log nejde měnit v prohlížeči databáze; `setup.sh` nenabízí výchozí heslo; v kontejnerech musí být `conf/` a `data/` jako svazky.
- **notify:** veřejná adresa v `listen` zastaví start; znovu zkopírujte příklad pro nginx.
- **HW robot:** po `git pull` spusťte `install.sh`, jednotka je nová.
- **Aegis:** neznámé klíče a špatné hodnoty konfigurace se vypíšou při startu.
- **Sentinel Commander:** stránka se připojuje a odesílá formuláře jen na svůj server; po aktualizaci ověřte jednotné přihlášení na jiný server.
- **Alert, auditní log:** záznamy starší než 365 dní se nově mažou (`[db] audit_retention_days`, 0 = držet navždy; záznamy o odblokování zůstávají). Potřebujete-li staré, nastavte to **před** aktualizací.
- **Alert, nové zprávy:** se zapnutým upozorňováním nově pošle zprávu služba, která selže třikrát po sobě, certifikát s méně než 14 dny platnosti a nový otevřený port známého zařízení; z portu je i nález.
- **Agent:** konfigurace, která není platný YAML, nemá token nebo má špatnou sekci, skončí kódem 78 a služba zůstane zastavená místo restartů po 10 sekundách. Spusťte `--check-config`.
- **Overwatch:** služba nenastartuje (kód 78), dokud je token `CHANGE_ME` nebo prázdný a vlastní token nebyl vydán; zapnutý, ale neběžící `slurmctld`, `slurmdbd` nebo `munge` je nově kritický nález.
- **notify:** `source revoke` se nejdřív zeptá; ve skriptech přidejte `--yes`.
- **Skripty:** neočekávaná chyba API Sentinelu odpoví krátkou větou a kódem; podrobnosti jsou jen v logu serveru.

### Sentinel Commander

- Nálezy se zavírají přesně po `auto_resolve_hours`, ne až další den; co smí přijít jen jednou denně, má aspoň 26 hodin. Pravidla potlačení a časová okna končí v zapsaný čas, ne na konci dne.
- Útoky ze síťové sondy chodí i vaší hlavní cestou upozornění. Dlouhý zbytek logu se po restartu zpracuje celý.
- Skrytý kritický nález zůstane skrytý, dokud se nezhorší. Události Zabbixu s dlouhými identifikátory se už neslévají; příchozí webhook zavře nález i na `ok`.
- Nadpis upozornění o změně hlídaných souborů říká, co se změnilo. Vyžádané restarty se nepočítají jako smyčka restartů.
- Seznam nálezů se obnovuje událostmi a po 30 sekundách; ztracené živé spojení se zkouší, dokud se neobnoví.
- Alerty sondy starší než 15 minut (držené během výpadku) se zapíšou bez blokace a bez zprávy; opakované hlášení se uloží jednou.
- Události strojů s Windows se přijímají nejvýš od 500 jmen. `sentinel-cli` ukazuje i starší otevřené nálezy a seznam drží v soukromém adresáři.
- Hledání v dokumentaci najde i slova psaná bez diakritiky.
- Klávesnice: `j`/`k` volí kartu, `a` ji potvrdí, `r` ji znovu ověří; poznámka říká, kdy je automatické obnovování pozastavené. Klikací ikony, odznaky a položky nabídky jdou ovládat z klávesnice.
- Přihlašovací stránka je česky nebo anglicky a řídí se světlým či tmavým motivem systému.
- Dokumentace ve webu: hledání chce všechna slova a upřednostní nadpisy, výsledky se vybírají šipkami; kód jde zkopírovat, stránku vytisknout, je Zpět a Vpřed a seznamy úkolů. Některá okna na své stránky vedou.
- Detail agenta ukazuje, co hlídá, které programy mu chybí a které kontroly nepřečtou data (agent 127 nebo novější).
- `GET /api/logs/view` umí vrátit jen konec souboru (`lines`, nejvýš 20000); `GET /api/v1/issues` říká, komu je nález přidělen (`assigned_to`).
- `config.yaml.example` uvádí všechny klíče, které server přijímá. Klient Socket.IO 4.8.4 a Mermaid 10.9.8 (opravy zveřejněných chyb).

### Agent 127

- `--dry-run` nic nemění. Bez roota se kontejnery a důkazy k nálezu čtou přes pomocníka; co zkontrolovat nejde, hlásí se jako nezkontrolované.
- Nové nálezy: spojení se serverem bez ověření, stavový soubor, který nešel přečíst. Výchozí stavy portů a webových skriptů přežijí restart.
- Chybná konfigurace při reloadu ponechá starou. HTTP kontroly mohou čekat přesměrování nebo chybový stav. Méně zápisů na disk, cíle se zkoušejí souběžně.
- `--check-config` upozorní na neznámé, překlepnuté a špatně typované volby; okomentovaný příklad se instaluje jako `/opt/sentinel-agent/agent_config.example.yaml`.
- `--doctor` spuštěný jako root zkouší s právy služby a ukáže i verzi, službu, root pomocníky a chybějící programy; `--check <jméno>` spustí jednu kontrolu, `--dry-run` končí souhrnem po kontrolách.
- U služby lze čekat, že poběží (`expect: active`); selhaná přinese poslední řádky žurnálu se zamaskovanými tajemstvími (`checks.service_journal_lines`).
- Zátěž uživatele je spotřeba od minulého kola; ping, který nejde spustit, se hlásí jako nezkontrolovaný; agent říká, co hlídá a co nemůže.

### Alert 094

- Trvalá blokace zůstane trvalá. Odblokování, které router odmítne, se ukáže jako nezdařené. Přepnutí pravidla firewallu se nejdřív zeptá a zapíše do auditu.
- Hesla, tokeny a webhooky se už neposílají do okna nastavení; uložení zachová komentáře konfigurace.
- Vlastní token webhooku (`webhook_token`), port 465 pro poštu, menší zátěž routeru i databáze.
- Bez `[auth] secret` se vygenerovaný klíč uchová v `data/auth-secret`: restart nikoho neodhlásí.
- U každého kanálu upozornění zkušební zpráva a poslední výsledek; „Nikdy neblokovat“ vedle „Odblokovat“ se seznamem výjimek; odblokování se nejdřív zeptá.
- Nastavení s popsanými poli v obou jazycích, další sekce, poznámka o tom, co čeká na restart. Málo místa (pod 500 MB) a nezdařená údržba či denní report jsou nálezy. `setup.sh` a Dockerfile instalují uzamčené závislosti.

### Aegis 019

- Domácí sítě se nikdy nezahazují, seznam nad 50 000 položek se odmítne, `blocking: false` blokování vypne.
- Čekající alerty přežijí restart; hodnoty parametrů URL v alertech se maskují.
- `--check` ověří konfiguraci, práva a spojení, `--version` vypíše verzi; nepřijaté hlášení se vysvětlí slovy.
- Blokace končící za mnoho let už nezpůsobí, že nft odmítne celý seznam. Hlášení nese názvy zařízení, počty z DNS, stav mostu a hodin a co zahodila pravidla.

### AI brána 022

- Práva klíčů (`allow_external`, `routes`, `admin`), `total_timeout`, `allowed_params`; špatné klíče se zpomalují; `/openapi.json` zmizelo.
- `--probe` jednou zkusí každý backend; žurnál říká o vyřazených backendech, neúspěšných voláních, plných frontách a odmítnutích; volitelně `audit_log`, `max_queue` a `queue_timeout`.

### Aplikace 010

- Uložené nálezy jsou šifrované, zkopírované texty označené jako citlivé, zámek se může ptát po 1 minutě.
- S API klíčem se heslo už neposílá s každým požadavkem. Časové meze požadavků, opravy opožděných odpovědí.
- Seznam nálezů si pamatuje filtry, hledání a řazení; více nálezů lze vybrat a vyřešit, ignorovat, odložit nebo převzít; údržba na 30 minut, 1 nebo 4 hodiny nebo do rána.
- Přihlášení funguje se správci hesel; wiki a historie změn ukazují tabulky a kód; logy a systémové chyby se čtou snáz.

### Konzole 012

- Oblasti a počty odpovídají webu. Nové `CA_FILE` a `REFRESH`; po odmítnutém klíči se konzole přestane ptát (`r` zkusí znovu).
- Zprávy a služby (`M`, server 198 nebo novější), přidělování (`w`, `W`, `V`), nálezy, které se už nehlásí (`H`), řazení a filtr přehledů, sledování logu (`f`), `--list [--json]`, `setup`. Účet jen pro čtení nemá klávesy akcí.

### HW robot 006

- Web se před změnou přihlášení nebo adresy zeptá na současné heslo; relace končí po 12 hodinách.
- Výpadek Sentinelu se ukáže jako výpadek; zaseknutý program restartuje systemd.
- Texty displeje a hlasu česky nebo anglicky, zvuky od zvolené závažnosti, signál při ztrátě spojení; web po změně restartuje službu a test spojení řekne, co selhává.

### notify 002

- Změny telefonů a zdrojů se píší do žurnálu, klíč zdroje lze svázat s adresami (`source add --from`).
- Neurgentní zpráva už nevytlačí urgentní z plné fronty.
- Nové příkazy `status`, `device list`, `device remove`, `source rotate`, `backup`, `restore`; naléhavé zprávy jdou napřed; službu, která přestane odpovídat, restartuje systemd.

### Overwatch 020

- Soupis uzlů jde uvnitř podepsaného hlášení, beze změny jednou za hodinu. Rozbitá konfigurace ukončí službu bez smyčky restartů.
- Příkazy plánovače a hardwaru už nedostávají právo služby číst libovolný soubor.
- `--doctor` zkontroluje instalaci, `--check-config` pojmenuje víc chyb; nálezy o uzlech mohou být kritické (`scheduler.critical_percent`, `critical_after_hours`, výchozí vypnuto).

### Proxy (ve vývoji)

- `--check` se na proxy zeptá Sentinelu, `--status`, obnovený certifikát bez restartu, meze pro adresy s mnoha stroji. Viz [Proxy](../components/proxy.md).

---

## Co je nového ve v2026.12.198

- **Omezení uživatelů:** superadmin zvolí, které clustery, stroje a okna uživatel vidí; do té doby každý vidí vše. Okno uživatelů je nové. Stroje zapsané u klíče API teď platí všude. Viz [Oprávnění](../admin/permissions.md).
- **Zprávy mezi lidmi:** společný kanál, soukromé konverzace a diskuse u nálezů. Viz [Zprávy](../user/messages.md). Starý živý chat mezi prohlížeči správců skončil.
- **Upozornění na zprávy pro všechny:** zapne si je i operátor a viewer, stejnými šesti cestami včetně telefonu. Home Assistant smějí použít jen na serverech, které [povolil správce](../admin/channels.md#stroje-ve-vnitrni-siti) v novém seznamu `notify_ha_hosts`; dokud chybí, platí starý seznam.
- **Sentinel sám:** nálezy o něm mají vlastní [kategorii](../user/notifications.md#3-kategorie), kterou superadmini dostávají ve výchozím stavu. [Vlastní kontrola](../admin/self-check.md) drží nález, dokud nová kontrola neprojde, a řekne o cestě do telefonů, kterou nejde použít.
- **Méně zpráv a srozumitelnější:** krátký výpadek proxy nebo výpadek způsobený restartem Sentinelu je jen záznam. Časy jsou místní a nadpisy v telefonu se neuříznou. Česká stránka píše „Připojeno“ a „Bez spojení“.
- **Bezpečněji:** příkazy v chatu se řídí oprávněními, přihlášení se odmítne, když nejde číst databáze, klíč API nezaloží superadmina a ignorovaný nález, který se zhorší, se vrátí.
- **Druhý faktor a klíče telefonů:** správcům bez druhého faktoru ho Sentinel připomene, nikomu přístup neomezí. Klíče telefonů skončí po 90 dnech, pokud je aplikace neprodlouží. Viz [Přístup a role](../admin/access.md).
- **Aegis blokuje jen jisté:** známé útočníky z veřejných seznamů a toho, kdo útočí přes skutečné spojení; ostatní nabídne. Viz [Aegis](../components/aegis.md).
- **Přihlášení roota přes SSH:** i příkazy bez terminálu; neznámá adresa nebo klíč je nález. Viz [Přístup a role](../admin/access.md#prihlaseni-roota-pres-ssh).
- **Méně zápisů:** na disk jde asi o 70 % méně.

---

## Co je nového: agent 125, Alert 091, docs 104 (2026-12-28)

- **Agent 125:** nález o souborech SUID v dočasném adresáři, kam smí jen root, skončí do minuty po zmizení souborů; dosud mohl trvat až den a vracet se. V kontejneru se zátěž porovnává s procesory celého hostitele, takže velké kontroly tam už nečekají celý den.
- **Alert 091:** malý glóbus v aplikaci v telefonu ukazuje jen glóbus a zdroj dat. Tlačítka a legenda se objeví na celé obrazovce.
- **Repozitář balíčků:** drží [poslední tři verze](../admin/repository.md#verze) každé komponenty.
- **Dokumentace:** nové kapitoly [Jak to funguje](../getting-started/how-it-works.md), [Co zachytí a co se potom stane](../user/what-it-catches.md) a [Pasti](../admin/traps.md) s bezpečnými zkouškami.

## Co je nového ve v2026.12.196, Alert 090, notify 2026.12.001, aplikace 008

Spolu s docs 103.

- **Upozornění do aplikace v telefonu bez VPN:** Sentinel každou zprávu zašifruje pro váš telefon a nese ji nová služba [sentinel-notify](../components/notify.md). Služba ji nepřečte a zpátky nejde nic. Viz [Přidání telefonu](../user/notifications.md#pridani-telefonu).
- **Další cesty:** vedle Home Assistantu a e-mailu také ntfy, vlastní chat v Teams a webhook. Každá kategorie má hlavní cestu a zálohu podle vaší volby. Dokud novou cestu nezapnete, nic se nemění.
- **Služby dne:** Sentinel čte z tabulky Google, kdo má službu, ukáže to v záhlaví a tomu člověku pošle kritické nálezy bez ohledu na jeho vlastní nastavení. Vypnuté, dokud je správce [nenastaví](../admin/duty.md).
- **Nálezy se lépe čtou:** krátký nadpis, pak kdo, kdy a kde, pak položky. Původní zpráva je na jedno kliknutí. Stejnou podobu mají i zprávy. Viz [Text nálezu](../user/findings.md#text-nalezu). *Proč to vadí* a *Co s tím* je nově i u slabých míst ze Security Center, útoků v síti, firewallu a UPS.
- **Nové stroje:** stroj, který se zaregistroval sám, není online ani offline, *čeká na schválení*. Ohlásí se jménem a superadmin ho schválí [jedním tlačítkem](../admin/agents.md#stroj-ceka-na-schvaleni).
- **Klíče API:** záznamy nesou jméno člověka i klíče, třeba `jan (telefon)`. Osobní notifikace už klíčem změnit nejde. Viz [API klíče](../admin/access.md#api-klice).
- **Aplikace 008:** pro práci v pohotovosti. Víc Sentinelů v jedné aplikaci, rozvrh s kalendářem, připomínky, glóbus a čísla Alertu, služby, widget, světlý a tmavý vzhled. Vychází jako podepsané APK a má nové jméno balíčku: přihlaste se a spárujte znovu, starou aplikaci pak odeberte. Viz [Aplikace](../components/app.md#instalace).
- **Alert 090:** službu jde pozastavit; poslední hlášení služby, která se hlásí sama, přežije restart, takže restart nezpůsobí planý poplach. Glóbus a čísla ukazuje aplikace v telefonu. Změna práv v Sentinelu ukončí relace v Alertu.
- **Stroje v oddělené síti:** Sentinel umí přijmout jejich hlášení přes [Sentinel Proxy](../components/proxy.md): nastavení `agent_relays`, poznámka *přes proxy*, *doručeno později* v historii a jeden nález pro proxy, která se odmlčela. Proxy samotná je ve vývoji a veřejný balíček zatím nemá. Bez toho nastavení se nic nemění.
- **Jedna závažnost:** nález oznámený jako kritický je kritický i v seznamech, detailu a exportech.
- **API:** nálezy mají pro čtení `view`, stroje `load` s nejplnějším diskem, nové adresy pro telefony, služby dne a Alert. Viz [popis API](../dev/api.md#nalez-pro-cteni-view).

## Co je nového ve v2026.12.195, Alert 089, konzole 010 (2026-12-27)

Spolu s docs 102.

- **Přehled:** *Co teď řešit* ukazuje nejzávažnější nálezy s tlačítky Vyřešit, Odložit a Detail. Viz [Přehled](../user/overview.md).
- **Záhlaví a nabídka:** čtyři odznaky říkají, co je v provozu, co je kritické a co nepřečtené; stav jednotlivých částí je v okně *Stav částí*. Nabídka je nově seskupená a ukazuje počty. Zálohy, audit a tato dokumentace jsou v *Nástrojích*, Blacklist v *Bezpečnosti*.
- **Detail nálezu:** u častých detektorů říká, proč to vadí a co s tím. Odkaz na nález jde zkopírovat.
- **Security Center** je stránka s vlastní adresou: vyberete sloupce, pohled nasdílíte a exportujete to, co vidíte.
- **Moje notifikace:** každá kategorie má hlavní cestu a zálohu pro kritické nálezy. Pokud vám zprávy chodí dvakrát, stiskněte *Posílat jednou*. Dokud nic nevyberete, nic se nemění. Viz [Upozornění](../user/notifications.md#2-kudy-to-chodi).
- **Dialogy:** na potvrzení se ptá vlastní okno aplikace a tlačítko říká, co se stane. Na telefonu udělá jedno potažení nálezu jednu věc: doprava vyřeší, doleva ignoruje, obojí jde vrátit.
- **Opraveno:** odložení do rána a do pondělí funguje; textový filtr v seznamu nálezů po obnovení zůstává.
- **Alert 089:** služby, které nefungují, jsou první, s důvodem a od kdy; nový stav *kolísá*; lepší čitelnost.
- **Konzole 010:** jeden jazyk na všech obrazovkách, klávesy `V`, `O`, `A`, `N` pro nález, `Ctrl+Z` akci vrátí. Některé klávesy se přesunuly, ukáže je `?`.

## Co je nového ve v2026.12.194, agent 123, Alert 088 (2026-12-27)

Spolu s docs 101.

- **Adresář nastavení (server 194):** když služba nesmí do `/etc/sentinel`, odmítne start a řekne proč. Neběží s výchozími hodnotami.
- **Uzavřený nález zůstane uzavřený (server 194, agent 123):** změna konfigurace agenta se pro stejnou změnu znovu nehlásí, ani když nález ukazoval více věcí najednou.
- **Menší práva pomocníků s rootem (agent 123):** pomocník, který čte, má jen oprávnění potřebná ke čtení. Ti, kteří zasahují, nemohou nahrávat moduly, restartovat stroj ani sahat na hardware.
- **Klidnější auditní log (agent 123):** kontroly zombie procesů a zaseknutého disku už nespouštějí `ps`. Na RHEL 10 a Debianu 13 s auditním pravidlem pro odmítnutý přístup plnil auditní log.
- **Alert 088:** volná databáze měst DB-IP se [obnovuje sama](../components/alert.md#instalace) jednou měsíčně stejně jako databáze poskytovatelů, její zdroj je uveden pod glóbem a na širokých obrazovkách už není uříznutý spodek mapy.

## Co je nového ve v2026.12.193, agent 122 (2026-12-27)

Spolu s docs 100.

- **Méně zpráv (server 193):** útok zvenku, který se zablokoval sám, je jen v přehledu a denním souhrnu. Zpráva dál přijde, když se blokace nepovede, když s adresou komunikuje vaše vlastní zařízení nebo když útok uspěl.
- **Známá nasazení (server 193, agent 122):** s nastavením `deployment_logins` se změny systémových souborů z vašeho nasazení nehlásí jedna po druhé. Ve výchozím stavu vypnuto, viz [Kanály](../admin/channels.md#zmeny-ze-znameho-nasazeni).
- **Kontejnery:** nový modul jádra se ohlásí jednou pro všechny kontejnery jednoho stroje.
- **Denní souhrn** uvádí, kterých strojů se týká.
- **Znalostní báze:** hesla, tokeny a klíče, které Sentinel v dokumentech rozpozná, se skryjí, i při hledání. Sestavte znalostní bázi znovu a hesla vyměňte: v dokumentech zůstávají.
- **Proxmox (agent 122):** `lxc-attach`, který běží při každém příkazu v kontejneru, se už nehlásí jako program bez souboru.

## Co je nového ve v2026.12.190 – v2026.12.192, agent 121, Alert 086 – 087 (2026-12-27)

Spolu s docs 099.

- **Zkontrolujte svou znalostní bázi (server 192):** `build_kb.py` spuštěný bez `--no-meta` do ní dřív kopíroval nastavení serveru a skryl jen část tajemství. Ve znalostní bázi hledá každý přihlášený. Pokud tak vaše vznikla, sestavte ji znovu. Nastavení se do ní už nedává.
- **Znalostní báze v instalaci z balíčku (server 192):** dokumenty lze nahrát a *Reindex* funguje. Znalostní báze vedle programu zůstává a čtou se obě. Viz [AI](../dev/ai.md).
- **Trendy čidel (server 192)** se porovnávají s obvyklými hodnotami každého čidla, takže se ohlásí i teplota nebo kyslík, které se během hodiny změní o pětinu.
- **Security Center** počítá zranitelnost na stroji jen jednou (server 192).
- **Pomalý disk už nezastaví celý server** (server 191) a nález Aegis o útoku se zavře hodinu poté, co byli útočníci zablokováni a zůstal klid.
- **Blokace, které na routeru chybí,** se každou hodinu doplní (server 190, Alert 086).
- **Agent 121:** zaseknuté čekání na disk a promiskuitní režim se hlásí, jen když trvají i v dalším kole, a neúspěšná přihlášení se čtou s mnohem menší zátěží.
- **Alert 087:** volná databáze poskytovatelů DB-IP se [obnovuje sama](../components/alert.md#instalace) jednou měsíčně z `download.db-ip.com`. Vypíná se volbou `[geoip] asn_refresh = false`.

---

Starší vydání: [archiv](whats-new-archive.md).
