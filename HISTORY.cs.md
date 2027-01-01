# Historie změn

## 2027.01.001

### Změny

- Sentinel 2027.01.001: nové cesty v menu (Zařízení, Správa), klienti v okně Zařízení; Co je nového pro komponenty 2027.01 (CS+EN).
- Test Co je nového čte i verze z roku 2027.
- Sentinel 2027.01.001: nastavení sondy Aegis ze Sentinelu a odebrání sondy, povinný druhý faktor, `/healthz`, hromadné odložení, `failures` u `heartbeat_urls` (CS+EN).
- Nové stránky (CS+EN): první hodina, bezpečné výchozí nastavení a co je vypnuté, Sentinel Overwatch.
- Aplikace: hodinky s Wear OS a jejich instalace. Údržba: návrat na předchozí verzi.
- Co je nového: Sentinel 205 a 206 a s nimi vydané komponenty.
- Rejstřík nálezů: každý druh má kotvu (`k-<druh>`), na kterou lze odkázat.
- Test: „Co je nového“ uvádí verzi každé komponenty superprojektu; kotvy rejstříku.

## 2026.12.109

### Změny

- Automatická reakce: co `lock_shell` nezastaví a jak účet opravdu odstavit (CS+EN).

## 2026.12.108

### Změny

- Stránky zkontrolované proti vydanému kódu komponent a opravené (CS+EN): cesty v nabídkách, Python 3.11 pro server
  (Ubuntu 24.04), kdy se zamyká účet, počet kontrol a výchozí seznam portů agenta, stránka konzole přepsaná podle dnešního rozhraní, návratový kód a meze brány, nasazení Aegis, vlastní aktualizace
  aplikace, stránky pro vývojáře.
- Sentinel Alert 2026.12.098: webové bludiště je vydané; hra tam, kam se útočníci dívají, a bohatší, falešné grafické
  karty, stránka vyhodnocení pasti a jejich nastavení (`web_maze`, `web_maze_hold`, `lure`, `fake_gpu`, `notice_since`)
  (CS+EN).
- Sentinel Commander 2026.12.204, aplikace 2026.12.015 a Sentinel Dashboard 2026.12.005: okno „Displeje“, potvrzení akcí
  klíčem telefonu, správa z aplikace, nové cesty API a úprava okna údržby (CS+EN).

## 2026.12.107

### Opravy

- Stránka o výpadcích: rada při nedostupné databázi předá data uživateli `sentinel-commander`, ne `sentinel`.
### Změny

- Sentinel Commander 2026.12.203: chybějící cesty API, `inbound_webhook.require_signed`, stav běhu „simulováno“, přidání
  nástěnné obrazovky (QR kód a kód, „Přidat displej“, aplikace), okno „Provoz“, aplikace pro Android TV (CS+EN).
- Statistiky přenosu upozornění pro superadmina (Sentinel Commander 2026.12.203, sentinel-notify 2026.12.004): co se počítá,
  jak dlouho se to drží a že Sentinel se nově dozví počty a časy o svých telefonech (CS+EN).

## 2026.12.106

### Změny

- Co je nového pro Sentinel Commander 201 a 202, agenta 128, Alert 095, Aegis 020, bránu 023, notify 003 a Overwatch 021 i s tím, co zkontrolovat před aktualizací (CS+EN).
- Přístupové klíče, klíč nástěnné obrazovky a `GET /api/display`, plánované změny, záložka Doplňky, reload agenta a Aegis, otisky klíčů a kontrola `Host` v AI bráně, poznámka k MISP v Alertu (CS+EN).
- Zabezpečení instalace: tabulka, co může a nemůže ten, kdo ovládne jednu součást.
- Spárování nástěnné obrazovky s QR kódem: volba `dashboard`, stránka `/dashboard/approve`, co QR kód nese (CS+EN).
- Krátká stránka o tlačítku SBOM je součástí stránky Zranitelnosti.
- Kresby jsou místo PNG bezeztrátové WebP, zhruba poloviční.
- `mkdocs.yml` už nenese nastavení zrušeného webu (vnější ikona a písma, hodnocení stránky, zástupná adresa repozitáře,
  minifikace a data stránek).
- Test parsuje ukázky YAML a INI ve stránkách.
- Nové stránky Sentinel Dashboard (instaluje se z repozitáře balíčků, s malou aplikací pro Android TV, na televizi zatím nevyzkoušenou) a, označené jako nevydané, Sentinel Beacon a webové bludiště Alertu (CS+EN).

## 2026.12.105

### Změny

- Co je nového pro příští vydání všech součástí i s tím, co zkontrolovat před aktualizací; nové volby na stránkách součástí (CS+EN).
- Řešení potíží a Příprava hostů česky.
- Nová stránka Rejstřík nálezů: co nález znamená a co s ním (CS+EN).
- Snímky přehledu, nálezu a upozornění; tabulka kompatibility verzí.
- Vydání před 27. 12. 2026 přesunuta z Co je nového do archivu.
- Řešení problémů je napsané znovu pro současnou verzi: bez rad ke starým vydáním, bez mazání databáze a zabíjení čehokoli, co drží port, s bezpečným postupem při ztrátě druhého faktoru.
- Proxy: instalace bez balíčku, dokud balíček není.
- Testy vnitřních odkazů a kotev, kterým stačí Python; testy běží v CI.
- Nová stránka Po kompromitaci: co a kde odvolat nebo změnit (CS+EN).
- Přehled API: chybějící endpointy (schválení strojů, audit, zálohy, osobní údaje, relace, Security Center, CVE, jednotné přihlášení, souhrn clusteru); konfigurace: chybějící klíče (CS+EN).
- Testy: stejná stavba obou jazyků, jen syntaxe, kterou vestavěný prohlížeč umí, jen příkladové adresy a jména, přehled API a klíče konfigurace proti zdrojáku serveru, je-li po ruce.
- Změny druhé dávky všech součástí v Co je nového a na jejich stránkách; popsán je každý klíč vzorové konfigurace serveru a 26 hodin u `auto_resolve_hours` (CS+EN).

### Opravy

- Příprava hostů: řádek v sudoers povoloval `/bin/mount` s libovolnými argumenty, což dává roota; povolený je jen výpis a `mount -a`.
- Stavová stránka `/status` a `/status.json` byla v serveru 2026.12.105 odstraněna; stránky používají `/api/v1/status`.
- Agent bez spojení: kontrola spojení už neradí `curl -k` přes nešifrované HTTP.

## 2026.12.104

### Změny

- Nové kapitoly: Jak to funguje (cesta jednoho nálezu), Co zachytí a co se potom stane (útoky a poruchy, co se stane samo a co udělá člověk), Pasti (honeypot, bludiště, návnadový soubor a jak je bezpečně vyzkoušet) (CS+EN).
- Aplikace v telefonu: režimy „Připojeno“ a „jen upozornění“, co funguje mimo síť, víc Sentinelů, záložka Alert (CS+EN).
- Služba upozornění: co její provozovatel vidí a nevidí, reverzní proxy krok za krokem, odebrání, víc řešení problémů (CS+EN).
- Sentinel 198: omezení uživatelů a nové okno uživatelů, nová stránka o zprávách mezi lidmi, upozornění na zprávy pro operátory a lidi jen se čtením, servery Home Assistantu, které smějí použít, API zpráv a omezení, `notify_ha_hosts`, kategorie „Sentinel sám“, co přibylo ve vlastní kontrole, telefony po obnově ze zálohy; aktualizace jen přes `sentinel-update` v přípravě hostů; starý živý chat na stránkách už není (CS+EN).
- Co je nového: agent 125, Alert 091 (CS+EN).
- Sentinel 198: co Aegis blokuje sám, připomenutí druhého faktoru, klíče telefonů, přihlášení roota přes SSH a ta naučená, webhooky (CS+EN).
- Zálohy: šifrování veřejným klíčem, co v záloze je a není, její kontrola a obnova na prázdném stroji krok za krokem, pro Sentinel i Alert (CS+EN).

### Opravy

- Repozitář balíčků drží poslední tři verze komponenty; stránky tvrdily, že se nic nikdy neodebírá.
- Alert: bez přihlášení nikdo nevidí nic, ani glóbus; databáze je jen pro správce.
- Instalace: konfiguraci serveru smí číst účet jeho služby; podle starých příkazů ji četl jen root.
- Honeypot: co zvyšuje závažnost zásahu a že se spojení ze soukromých adres nezapisují.

## 2026.12.103

### Změny

- Nová stránka o Sentinel Proxy (ve vývoji): první instalace jako celý příklad s tím, co máte po každém kroku vidět, obnova certifikátu Let's Encrypt, Sentinel s certifikátem podepsaným sám sebou, cesta zpět, nastavení, co se děje při výpadku, její nálezy; cesty agenta k serveru (CS+EN).
- Nová stránka o službách dne a nová stránka o službě upozornění sentinel-notify (CS+EN).
- Stránka o aplikaci v telefonu je napsaná znovu pro verzi 008: instalace podepsaného APK a ověření podpisu, záložka Alert, widget, služby, zámek, párování z obrázku, co běží na pozadí (CS+EN).
- Upozornění: všechny cesty (aplikace v telefonu, Home Assistant, e-mail, ntfy, vlastní chat v Teams, webhook), přidání telefonu, stroje ve vnitřní síti (CS+EN).
- Nálezy rozebrané ke čtení, stroje čekající na schválení, kdo má službu (CS+EN).
- Alert: pozastavení služby, hlášení přes restart, glóbus a čísla pro telefon (CS+EN).
- Klíče API v záznamech a co klíčem změnit nejde (CS+EN).
- API, databáze, samokontrola a konfigurace: co přidává Sentinel 196. Co je nového: Sentinel 196, Alert 090, notify 001, aplikace 008 (CS+EN).

### Opravy

- Stránky tvrdily, že karta nálezu ukazuje celou zprávu a že se nový stroj schvaluje zaškrtnutím.
- Stránka o aplikaci popisovala záložky a režim na pozadí, které už nejsou.

## 2026.12.102

### Změny

- Nové rozhraní Sentinel Commanderu: přehled, záhlaví a nabídka, detail nálezu, stránka Security Center, cesty upozornění, dialogy (CS+EN).

### Opravy

- Kritické zprávy se posílají i v tichých hodinách; stránka říkala, že je jde vypnout.

## 2026.12.101

### Změny

- Alert: databáze měst DB-IP se obnovuje sama a zdroj je uveden pod glóbem (CS+EN).

## 2026.12.100

### Změny

- Známá nasazení (`deployment_logins`): méně zpráv o změnách systémových souborů (CS+EN).

## 2026.12.099

### Changes

- Alert: databáze poskytovatelů se obnovuje sama. Kam instalace z balíčku ukládá znalostní bázi a nahraný klíč SSH (CS+EN).
- Agent: změna kritického souboru z Ansiblu se hlásí; stránky tvrdily opak (CS+EN).

## 2026.12.098

### Changes

- Okno Blacklist a prověření adresy: důvody, hledání, export, co se posílá které cizí službě (CS+EN).
- Závady oznamované jako kritické, zprávy čekající na doručení, nález o součásti běžící jako root (CS+EN).
- Aegis: potvrzení nové sondy, nálezy o mlčící nebo slepé sondě, co se nikdy neblokuje automaticky (CS+EN).
- AI brána: `external` a `--check-config`. Co je nového: Sentinel 189, agent 120, Alert 085 a ostatní komponenty (CS+EN).

### Improvements

- Detektory: mlčící zdroje, `snapshot_logs` a `snapshot_settle_seconds` s příklady (CS+EN).
- Agent: kontroly průniku a `promisc_allowed` i s jejich omezeními (CS+EN).
- Alert: volnou databázi poskytovatelů je nutné obnovovat ručně; `totp_ldap` (CS+EN).

### Fixes

- Zastaralá tvrzení: které chyby backendu vedou k dalšímu backendu, opakované odesílání zpráv, data nepotvrzené sondy, velikost seznamu pro router, jméno okna Zařízení (CS+EN).

## 2026.12.097

### Changes

- MQTT přes TLS, kód dvoufázového ověření jen jednou, `suspicious_ignore` a `zombie_cycles` agenta, opakované blokace, Co je nového (CS+EN).

### Improvements

- Jak se zveřejňují releasy a jejich popisy; dokumentace je součástí Sentinel Commanderu (CS+EN).

### Fixes

- Security Center a stroje bez aktuálního bezpečnostního stavu; jméno balíčku a cesta ke vzorovému firewallu v návodu k zabezpečení (CS+EN).

## 2026.12.096

- Sentinel 185: `low_impact_services` v Autofixu (CS+EN).

## 2026.12.095

- Alert 081: krátké blokace a `short_block_seconds`, co vynechává blocklist feed a export IOC; LDAP účty potřebují přidělenou roli (`default_role`, `role_request_contact`) (CS+EN).
- Agent 116: z log souboru se žádná adresa nebanuje; AI procesy se poznávají podle programu (CS+EN).
- Sentinel 184: API AI sezení vyžaduje správce nebo `read:root`, limity příjmu ze sond a stavu clusteru, stažení záloh (CS+EN).
- Co je nového: Sentinel 184, agent 116, Alert 081, AI brána 018, Overwatch 017 (CS+EN).
- Příklady a poznámky k měření používají neutrální hodnoty a neuvádějí konkrétní instalace (CS+EN).

## 2026.12.094

- Zálohy (Sentinel 184): konfigurace a klíče jsou v archivu už ve výchozím stavu, upozornění na stejný disk, jejich ruční obnova (klíč pro podpis schválení patří do datového adresáře); archiv stáhne jen přihlášený člověk (CS+EN).
- Auto-response (Sentinel 184): schválení ukončení AI sezení se podepisují a root pomocník je ověřuje; jeden účet na návrh (CS+EN).
- Aktualizace z balíčku `sentinel` (Sentinel 184): pravidla sudoers a polkit jmenující uživatele `sentinel` se vypíší ke kontrole; cesty v jednotkách k souborům, které zůstaly na místě, se nepřepisují; na RHEL zůstane `/opt/Sentinel.rpm-keep`, když se nepodaří vrátit všechno (CS+EN).
- Aktualizace (Sentinel 184): položky ACL uživatele nebo skupiny `sentinel` dostane i `sentinel-commander`; adresář logů je uzavřen ostatním účtům; `/opt/Sentinel` jako odkaz už na RHEL neshodí instalaci. Denní souhrn: vyřešené nálezy se vynechávají (CS+EN).
- Návod k aktualizaci: co dělat, když je `/opt/Sentinel` připojený (přesun odmítne; na dobu aktualizace symbolický odkaz, potom mount na nové cestě) (CS+EN).

## 2026.12.093

- Instalace z repozitáře balíčků <https://repo.foxik-iot.cz/sentinel> (otisk klíče, apt i dnf, kopie bez přístupu, podpisy); registr Gitea a stahování z releasů se už nepopisují (CS+EN).
- Nová stránka *Repozitář balíčků a vydávání*: rozložení, podpisy, ověření, starší verze, postup vydání, omezení (CS+EN).
- Python 3.11 nebo novější pro Alert, konzoli a AI bránu, bez Ubuntu 22.04; repozitář serveru na GitHubu se jmenuje `Sentinel-Commander` (CS+EN).
- Účty LDAP bez role nemají přístup; API klíče se řídí právy svého autora (CS+EN).
- Dnešní bezpečnostní opravy (Sentinel 182–183, agent 115, Alert 080, konzole 008, brána 017, Aegis 015): API klíče, přístup účtů bez role, změny vlastnictví v instalačních skriptech, příkazy roota u agenta, limity přihlášení a pasti v Alertu, nedůvěryhodný text v konzoli. Aktualizujte všechny komponenty; podrobnosti jsou v jejich historiích změn.

## 2026.12.092

- Skript pro router: použitá verze se drží v dočasné položce address-listu; předchozí skript stahoval celý seznam při každém plánovaném běhu (CS+EN).
- Co je nového: Sentinel 180–181, agent 112–114; ukončení AI sezení podpis nekryje; `sentinel-update` dokončí přerušenou instalaci `dpkg` (CS+EN).

## 2026.12.091

- Podepsaná schválení; párování zranitelností podle podverze RHEL, proudů modulů a RHEL 10 (CS+EN).

## 2026.12.090

- Agent 110–111: OOM v kontejnerech, nález o nenačteném repozitáři, levnější dnf; Co je nového: Sentinel 179 (CS+EN).

## 2026.12.089

- Detektory bez nových dat (Sentinel 179): nález za každý detektor, `stale_per_file`, řádek o úspěchu `ok_match` (CS+EN).

## 2026.12.088

- Co je nového: doplněn Sentinel 145 – 178 (CS+EN).
- Údržba: vlastní unit nesmí při startu mazat write-ahead log SQLite (CS+EN).

## 2026.12.087

- Zranitelnosti: udržovaná data pro Debian a Ubuntu, týdenní stahování Ubuntu a jeho nároky na disk, mlčící stroje po 7,5 dne vypadnou (CS+EN).
- Druhy nálezů, které zavírá jen člověk; předpověď zaplnění disku; dávkové čtení root helperu agenta (CS+EN).
- Návnadový soubor: výjimka pro AIDE a varování o zamčených audit pravidlech. Alert: `[honeypot] enabled`, `[home] lookup` (CS+EN).

## 2026.12.086

- Instalace: Sentinel na loopbacku za TLS reverse proxy, denní obnova certbotem s deploy hookem, hlídání certifikátu agentem, `/opt/<balíček>` jako bind mount (CS+EN).
- Agenti: přechod z git checkoutu na balíček a jaký token stroj potřebuje (CS+EN).

## 2026.12.085

- `sentinel-plugins` a Overhealth označeny jako ukončené: co použít místo nich, jak je odstranit a které detektory vypnout; vyřazeny z návodů k instalaci, nastavení a údržbě (CS+EN).

## 2026.12.084

- Stahování blokací routerem: opravený skript (nešel spustit), klíč v souboru, interval 5 minut, vyzkoušeno na routeru s RouterOS 7 (CS+EN).

## 2026.12.083

- Blokace Alertu na routeru: vypnutí posílání přes SSH (`push = false`) a hlášení routeru, který si přestal stahovat (CS+EN).

## 2026.12.082

- Blokace Alertu na routeru: po restartu routeru se posílají znovu; experimentální stahování všech blokací routerem (skript na routeru neotestovaný); ukázkové útoky ve feedu nejsou (CS+EN).
- Agenti: sdílený registrační token už neplatí pro schválené stroje; popsána přeinstalace stroje, rotace tokenů, ignore_exe u návnady a nález „auditní log se nezapisuje“ (CS+EN).

## 2026.12.081

- Nová stránka: blokace Alertu na routeru MikroTik — posílání přes SSH, práva účtu, vlastní klíč, pravidlo na routeru, ověření a řešení potíží a co blocklist feed obsahuje a co ne (CS+EN).
- Stránka Alertu: události z webhooku se do blocklist feedu nedostanou (CS+EN).

## 2026.12.080

- Alert: sandbox služby je `ProtectSystem=strict`; kam smí zapisovat a jak otevřít jiný adresář záloh (CS+EN).

## 2026.12.079

- Protokol agenta a API: komprimované tělo smí mít nejvýš 8 MB; příklad pro nginx nastavuje X-Real-IP (CS+EN).

## 2026.12.078

- Návnada na management uzlech bez roota, socket návnadového helperu, vrácení skupiny konfigurace agenta před startem, vlastní klíč k routeru v Alertu, Alert přes HTTPS ze Sentinelu (CS+EN).

## 2026.12.077

- Viditelnost kanálu Root, pravidla relací a 2FA; příjem syslogu a SNMP s `allowed_sources` a limitem; z čeho vychází autonomie; blokace v Alertu, události z webhooku a podepsané tokeny návnad (CS+EN).

## 2026.12.076

- Které části běží jako root, s jakými právy a proč (CS+EN); stránky agenta a Aegisu odpovídají dnešním účtům.
- Potvrzení nové sondy Aegis, odznak ROOT a kontroly hromadného příjmu.

## 2026.12.075

- Návnadová hra v Alertu a návnadový soubor agenta (CS+EN).

## 2026.12.074

- Alert: zálohy, jejich kontrola po každé noci a postup obnovy; DB-IP Lite jako volná náhrada souborů GeoLite2 s uvedením zdroje.
- Agent: jak vypnout kontrolu a schválení několika čekajících strojů najednou.

## 2026.12.073

- Zdokumentováno `/api/v1/status`.
- Zdokumentována kontrola `backup_unverified`.
- Zdokumentovány *Změny za 24 h* v centru událostí a tlačítko SBOM.
- Alert: zdokumentována pravidla blokace podle zemí a ASN.
- Alert: zdokumentována fronta blokací, které se nedostaly k routeru.
- Zdokumentován export SBOM (`/api/sbom/cyclonedx`).
- API: zdokumentován `/api/digest/changes`.
- API: zdokumentován `/api/issues/bulk_resolve`.
- Zdokumentován `--doctor` agenta.
- Zdokumentována volba agenta `containers`.
- Zdokumentována volba agenta `backup.repos`.
- Zdokumentována volba agenta `system.monitor_service_restarts`.
- Nová stránka **Co dělat, když to nefunguje** (Sentinel nenastartuje, prázdná stránka, stroje offline, návrat k předchozí verzi).
- Popsána kontrola adresy správce vůči blokaci.
- Popsána oprava času u podepsaných požadavků.
- Volby agenta `security.auth_failures.unit` a `log_path`: popsáno automatické určení.
- Zdokumentována volba agenta `checks.agent_protect.package_restart_note`.

## 2026.12.072

- Do stránky Samokontrola přidána kontrola `agents_unsigned`.
- Limit příjmu od agentů je teď na ověřeného agenta (30/min) s velkorysou ochranou na adresu (600/min, dřív 120/min na adresu): popsáno na stránce API a ve Zdrojích a zátěži.
- Nová stránka **Zdroje a zátěž**: naměřená spotřeba služeb, zátěžový test příjmu od agentů (25 až 800 agentů na jednom jádře), limity jednotek a chování těžkých kontrol. Zdokumentovány volby `intervals.load_shed_ratio`/`load_shed_max_defer` a self-check `process_cpu`.

## 2026.12.071

- Instalace na RHEL: repozitář používá dva klíče (registr pro metadata, release klíč Sentinelu pro balíčky) s `gpgcheck=1`; starý text tvrdil, že soubory rpm nejsou podepsané.

## 2026.12.070

- Zabezpečení instalace: pod jakým uživatelem běží Sentinel, AI brána a agent.

## 2026.12.069

- Sentinel 146: stroj, který se zaregistruje sám sdíleným tokenem, čeká na schválení (stránka agenta, tabulka self-checku s `agent_pending`).

## 2026.12.068

- Alert 055: sekce *Blocklist feed* na stránce Alertu (klíče pro příjemce, `/feed/*`, volby `[feed]`, co ven jde a co nikdy).

## 2026.12.067

- Agent 067: kontrola `security.monitor_web_roots` (web shelly) na stránce agenta; AI brána: minimální délka klíče 16 na síťové adrese.

## 2026.12.066

- Agent 066: `never_lock.users` přijímá zástupné znaky (`svc-*`); stránka o automatické reakci to ukazuje v příkladu.

## 2026.12.065

- Alert 054: volitelná značka v SSH pasti (`notice`, `notice_share`). Stránka agenta ukazuje aktuální ukázkovou `agent_version`.

## 2026.12.064

- Alert 053: záloha souborů nastavení, falešné služby VNC/MySQL/Redis, tlačítko pro stažení IOC. Opravené stránky aplikace (2026.12.006) a konzole (česky nebo anglicky).

## 2026.12.063

- Alert 052: `ssh_capture` (SSH honeypot se zachycením příkazů), `escalation` (eskalující blokace), export IOC `/api/ioc`.

## 2026.12.062

- Jednotné přihlášení do Alertu (Sentinel 144, Alert 051): `sso` v konfiguraci, `[sso]` v tabulce Alertu, co je nového pro 142–144; vývojářské stránky odpovídají rozdělení modulů.

## 2026.12.061

- Stránka agenta: ruční restart i restart aktualizací balíčku se hlásí (agent 064, Sentinel 142).

## 2026.12.060

- Reference API: 24 chybějících cest (sonda Aegis, lokální účty, hlasiče overwatch, historie a osoby root auditu) a `/api/aegis/ingest`.
- Konfigurace: 23 chybějících klíčů (souhrny a reporty, životní cyklus incidentů, eskalační a SLA pravidla, heartbeaty, DNS kontroly, cíle SLO, InfluxDB); dva klíče, které kód čte, ale nepoužívá, jsou tak pojmenované.
- Co je nového: verze 117 – 141. Stránka konzole: přihlášení API klíčem, hledání configu, nová okna. Stránky overhealth, pluginy a brána aktualizovány dříve v tomto vydání.
- Odstraněny pozůstatky hostovaného webu: starý instalátor `install_docs.py` a sekce o přesměrování nginx v řešení potíží.

## 2026.12.059

- Stránka Overhealth: soubor nastavení a `exclude`, pravidla SSH klíče, návratové kódy; sběr z Home Assistantu odstraněn.

## 2026.12.058

- Stránka Pluginy: nové parametry detektorů (limity teploty, `min_attempts`, `battery_entities`, `audit_logon_types`).

## 2026.12.057

- Stránka AI Gateway: limity generování, jména klientů, aktivní sonda, počítání tokenů ze streamu.

## 2026.12.056

- Nové stránky: Oprávnění a rozsah strojů, Samokontrola.
- Komponenty: zabezpečení a motivy webu HW, watchdog a chráněné adresy Aegis, motivy Alertu.

## 2026.12.055

- Stránka Zranitelnosti: filtr stavu opravy, dlaždice, seskupení.

## 2026.12.054

- Stránka agenta: změna konfigurace se hlásí hodinu.

## 2026.12.053

- Stránka Zranitelnosti: stránka CVE, pohled Podle CVE, `fetch_details`.

## 2026.12.052

- Stránka Zálohy: osobní údaje (GDPR) a upravitelná retence.

## 2026.12.051

- Nová stránka Zálohy a retence.

## 2026.12.050

- Nová stránka Audit a relace.

## 2026.12.049

- Security Center: stroje bez agenta (síťový pohled).

## 2026.12.048

- Security Center: nástroje seznamu, okno stroje, skupina menu Bezpečnost.

## 2026.12.047

- Alert: záložka Security Center je pryč (je to Security Center Sentinelu).

## 2026.12.046

- Security Center: nálezy a notifikace.

## 2026.12.045

- Agent: `critical_files_ignore`.

## 2026.12.044

- Nová stránka Security Center; nastavení agenta `checks.posture`.

## 2026.12.043

- Zranitelnosti: závažnost z CVSS, stroje bez seznamu balíčků v seznamu.

## 2026.12.042

- Autonomní aktualizace: stroje, které jsou vypnuté, se nezkouší a nehlásí (Sentinel 2026.12.128).

## 2026.12.041

- Playbook pro blokování zdrojů hrubé síly (agent 2026.12.056).

## 2026.12.040

- Nová stránka Zranitelnosti (administrátoři): seznam balíčků z agentů porovnaný s offline daty OSV/KEV/EPSS ve Sentinelu; nastavení agenta `checks.inventory`; API `/api/vulns/*`.

## 2026.12.039

- Známý externí přístup (`root_known_external`); nastavení swapu agenta.

## 2026.12.038

- Stránka agenta: ochrana proti zásahům (nálezy, pravidlo auditu pro čtení tokenu, kritické soubory, záznam reakcí, jistič).

## 2026.12.037

- Jednotka agenta: Python se spouští jen s `-E`.

## 2026.12.036

- Jednotka agenta: Python se spouští s `-E -s` (ne `-I`).

## 2026.12.035

- Reakce čekající na schválení (agent a server), limity API klíčů, ostree souborové systémy.

## 2026.12.034

- Protokol agenta: podepsané požadavky, připnutí certifikátu, rotace tokenů, přepínač pozastavení (konfigurace agenta a serveru).

## 2026.12.033

- „Zabezpečení instalace“: odkud balíčky pocházejí (podpisy, závislosti se zámkem hashů, SBOM a audit).

## 2026.12.032

- Agent: holé HTTP se odmítá, kontroly sebe sama, užší jednotka (klíče configu, bezpečnostní model, tabulka sandboxu).

## 2026.12.031

- Nová stránka „Zabezpečení instalace“ (počáteční heslo, rozhraní, TLS, vzorový firewall, nálezy samokontroly); klíče `[server]` a `[honeypot]` Alertu.

## 2026.12.030

- Novinky: Alert 2026.12.043–044 (bezpečnostní audit).

## 2026.12.029 — Bezpečnostní audit

- Nová sekce „Sandbox služeb“ (Údržba), config klíče `alert_url`, `hsts_seconds`, `verify_tls` a `ca_bundle` v `[pihole]`/`[siem]` Alertu, `[sentinel] public_url`. Novinky pro Sentinel 113–116.

## 2026.12.028 — Bezpečnostní audit a úklid

- Role: surové logy pro adminy; povolené příkazy a nastavení přihlašování, dat a cílů příkazů pro superadmina. Nové sekce configu `rt` (ověřování certifikátu) a `hw` (přihlášení HW proxy). Novinky Sentinelu 105–112.

## 2026.12.027 — Nasazení Aegis

- Nová stránka *Nasazení Aegis*: NanoPi R5S a alternativní desky, mini PC, Proxmox VE (mosty nebo passthrough), VMware ESXi; most, Suricata, pravidla a paměť, agent, ověření. Stránka Aegis popisuje vydanou sondu.

## 2026.12.025 — Stav a Alert

- Stavová stránka za přihlášením; přihlašování v Alertu; blokace z Aegis.

## 2026.12.024 — Licence

- Licence změněna na PolyForm Noncommercial 1.0.0 (dřív MIT).

## 2026.12.014–2026.12.019 — Dokumentace podle rolí

- Přepsáno podle rolí: *Začínáme*, *Pro uživatele*, *Pro správce*, *Komponenty*, *Pro vývojáře*, *Reference*. Každá stránka komponenty ověřena proti kódu; diagramy z lokální knihovny; staré příručky vyřazeny.

## 2026.12.001–2026.12.013 — Vestavěná dokumentace

- Dokumentace je vestavěná v Sentinelu (ikona knihy) z tohoto balíčku; hostovaný web zrušen.
- Průběžně srovnávaná s vydáními Sentinelu, agenta a Alertu v prosinci 2026 (predikce, kategorie upozornění, srozumitelné nálezy, konfigurace agenta).
- `tests/test_docs.py` staví dokumentaci ve striktním režimu (rozbité odkazy a kotvy selžou).
