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
                    v2026.12.196
```

**Hybridní AI log monitor a analyzátor pro enterprise Linux infrastrukturu**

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

## Co bylo nového ve v2026.12.189, agent 120, Alert 085 (2026-12-27)

Spolu s Aegis 017, AI bránou 020, Overwatch 019, konzolí 009 a docs 098.

**Před upgradem a po něm**

- **AI brána:** nejdřív spusťte `--check-config`. Neznámé jméno v `routes` nově zabrání startu. Vlastní server s úplným doménovým jménem potřebuje `external: false`. Viz [AI brána](../components/ai-gateway.md#externi-backendy).
- **Server:** `web.secret_key` ponechaný podle vzoru nebo kratší než 32 znaků se už nepoužije. Server si vygeneruje vlastní a všichni se jednou znovu přihlásí.
- **Server za reverzní proxy:** uveďte proxy v `trusted_proxies`. Jedna adresa smí mít otevřených nejvýš 128 spojení (`security.max_connections_per_address`).
- **Aegis:** nová sonda nic neukládá, dokud ji superadmin nepotvrdí; používané sondy pokračují. Viz [Aegis](../components/aegis.md#bezpecnost-sondy).
- **Agent:** podívejte se po nálezu o bezpečnostním nastavení ve špatné sekci konfigurace. Takové nastavení nikdy nefungovalo. Viz [Agent](../components/agent.md#kontroly).
- **Alert:** kde už bylo 2FA zapnuté, nastavte `totp_ldap = true`, má-li kód chránit i správce z LDAP. Viz [Alert](../components/alert.md#konfigurace).

**Co je nové**

- **[Okno Blacklist](../components/alert-router.md#okno-blacklist-v-sentinelu):** všechno, co blokuje router, Aegis a samy stroje, s důvodem, začátkem a koncem, hledáním, exportem a prověřením jedné adresy. Cizím službám se adresa pošle, jen když si o to řeknete.
- **[Vážné závady se oznamují jako kritické](../user/notifications.md#zavady-oznamovane-jako-kriticke):** mrtvý disk, chybějící záloha nebo mlčící stroj se dostanou i k těm, kdo chtějí jen kritické zprávy. Zpráv proto může chodit víc než dřív.
- **[Nedoručené zprávy](../user/notifications.md#nedorucene-zpravy)** čekají až den a přijdou jedním souhrnem.
- **[Součást, která běží jako root](../admin/self-check.md#soucast-bezi-jako-root)**, má nález (server, agenti a sondy Aegis).
- **Aegis:** nálezy o [mlčící nebo slepé sondě](../components/aegis.md#v-sentinelu) a přísnější pravidla pro to, [co se nikdy neblokuje automaticky](../components/aegis.md#co-se-nikdy-neblokuje-automaticky).
- **Detektory:** nálezy mlčícího zdroje zůstávají otevřené, selhávající detektor má nález a logy psané po částech lze číst, až jsou úplné (`snapshot_settle_seconds`). Viz [Detektory](../components/plugins.md#logy-prepisovane-cele).
- **Agent:** nový SUID soubor, modul jádra nebo člen skupiny zůstane den vidět, SUID soubory se hledají i na dalších místních souborových systémech a `monitor_outbound` zase funguje se současným `ss`.
- **Alert:** zásahy se do automatické blokace sčítají jen za 24 hodin. Router, který si seznam stahuje, dostane až 12 500 adres. Volná databáze poskytovatelů DB-IP se použije, když chybí GeoLite2; od Alertu 087 se [obnovuje sama](../components/alert.md#instalace).
- **AI brána:** backend, který odmítne (špatný klíč, chybějící model, kvóta), nahradí další a odpověď useknutá uprostřed končí chybou.
- **Overwatch:** `--check-config` vypíše chybné hodnoty a `scheduler.enabled: false` vypne jen kontroly plánovače.
- **Konzole:** co selhalo, hlásí jako selhané; Ignorovat a Smazat se napřed zeptají (`y`).

---

## Co bylo nového ve v2026.12.185 – v2026.12.186, agent 117 – 119, Alert 082 (2026-12-26)

Spolu s docs 097.

- **MQTT přes TLS** (server 186), ve výchozím stavu vypnuté, ověřování certifikátu zapnuté. Viz [Kanály notifikací](../admin/channels.md#tls).
- **Security Center** hlásí zneužívané a kritické zranitelnosti i u strojů bez aktuálního bezpečnostního stavu (server 186). Viz [Security Center](../admin/security-center.md#nalezy-a-notifikace).
- **Agent 119, zkontrolujte `suspicious_ignore`:** absolutní cesta nově odpovídá jen spuštěnému programu; ostatní položky fungují jako dřív a hlásí se jako nález. Viz [Agent](../components/agent.md#kontroly).
- **Agent 118:** zombie procesy se hlásí, jen když přetrvávají (`zombie_cycles`, výchozí 3), i s rodiči.
- **Agent 117:** zdroj, kterému blokace vypršela a dál selhává, se zablokuje znovu.
- **Kód dvoufázového ověření platí jen jednou** (server 185, Alert 082); dvoufázové přihlášení funguje v instalaci serveru z balíčku.
- **Server 185:** HTTPS na TLS 1.2 nabízí jen ověřené šifry s forward secrecy, hlavička `Server` neuvádí verze. Kód už neuvádí konkrétní aplikace jako služby s omezeným dopadem: vlastní vyjmenujte pod `low_impact_services` ([Autofix](../components/autofix.md)).
- **Releasy:** každý release nese seznam změn své verze a starší releasy zůstávají. Dokumentace je součástí Sentinel Commanderu. Viz [Repozitář balíčků a vydávání](../admin/repository.md).

---

## Co bylo nového ve v2026.12.184, agent 116, Alert 081 (2026-12-26)

Spolu s AI bránou 018, Overwatch 017 a docs 095.

- **Alert, před upgradem:** LDAP účet bez přidělené role nemá přístup (dřív byl čtenář). Doplňte čtenáře do `[ldap] viewers`, nebo nastavte `default_role = viewer`. Viz [Alert](../components/alert.md#prihlaseni-a-role).
- **Alert: krátké blokace.** Adresa, která poslala jen relace, které umí webová stránka vyvolat v prohlížeči návštěvníka, se blokuje na `short_block_seconds` (1 hodinu) a do blocklist feedu se nedostane. Viz [Blokace na routeru](../components/alert-router.md#co-se-na-seznam-dostane-a-na-jak-dlouho).
- **Agent: bany jen ze žurnálu.** Na strojích, kde je zdrojem log soubor, se neúspěšná přihlášení hlásí, ale žádná adresa se nebanuje. AI procesy se poznávají podle programu. Ukončení AI sezení může vyžadovat podepsané schválení. Viz [Automatická reakce](../components/auto-response.md).
- **Server: zálohy obsahují konfiguraci a klíče** už ve výchozím stavu a stáhne je jen přihlášený člověk, ne API klíč. Viz [Zálohy](../admin/backups.md).
- **Server: přístup.** Nálezy ROOT a AI sezení zůstávají u těch, kdo je smějí číst; hlášení sond a stavu clusteru se ověřují dřív, než se čtou.
- **Server: aktualizace z balíčku `sentinel`** zachová přístup daný přes ACL a vypíše pravidla sudoers a polkit ke kontrole. Viz [Aktualizace](../admin/rename.md).
- **Overwatch 017:** plánovač úloh, který neodpovídá, se ohlásí a netváří se jako zdravý.
- **AI brána 018:** odpověď bez textového obsahu (volání nástrojů) už není chyba.

---

## Co bylo nového ve v2026.12.182 – v2026.12.183, agent 115, Alert 080 (2026-12-26)

Spolu s konzolí 008, AI bránou 017, Aegis 015, Overwatch 016 a docs 093.

- **Balíček serveru se přejmenoval na `sentinel-commander`** i se službou, cestami a uživatelem; `/etc/sentinel` zůstává. Před aktualizací si přečtěte [Aktualizace z balíčku sentinel](../admin/rename.md).
- **Bezpečnostní opravy, aktualizujte všechny komponenty:** API klíče, přístup účtů bez role, změny vlastnictví v instalačních skriptech balíčků, příkazy roota u agenta, limity přihlášení a pasti v Alertu, nedůvěryhodný text v konzoli, přesměrování, limity na sondách Aegis. Podrobnosti jsou v historii změn každé komponenty.
- **Před upgradem:**
    - LDAP účet, který není v žádném seznamu a nemá roli, **nemá přístup** (dřív byl viewer); `ldap.default_role: viewer` to vrátí. Viz [Přístup a role](../admin/access.md);
    - API klíč funguje, jen dokud jeho autor má účet, nejvýš s jeho současnými právy; nepřihlásí se do Alertu a nenastaví 2FA;
    - `/api/ansible/run` je odstraněno;
    - Alert, konzole a AI brána potřebují Python 3.11 nebo novější; Ubuntu 22.04 se pro ně nepodporuje;
    - Overwatch už ve výchozím stavu nepovažuje žádné jméno adresy za VPN: nastavte `overwatch.root_vpn.ptr_patterns` nebo `networks`, jinak jsou přihlášení roota rozpoznaná jen takto kritická.
- **Nový zdroj balíčků:** podepsané balíčky jsou na <https://repo.foxik-iot.cz/sentinel> a starší verze tam zůstávají. Na každém stroji jednou přidejte repozitář a odstraňte starou definici. Viz [Instalace](../admin/installation.md#1-pridejte-repozitar-balicku) a [Repozitář balíčků a vydávání](../admin/repository.md).
- **Po upgradu agenta (115):** root a systémové účty se nikdy nezamykají; existující soubor `authorized_keys2` se jednou ohlásí jako změněný, ověřte, kdo ho tam dal. Pokud balíček varuje před `/var/lib/sentinel-agent/.local`, stroj před smazáním prozkoumejte.
- **Konzole (008):** navržená akce se zobrazí celá a musí se potvrdit.
- **Server (182):** výsledek dávky automatických aktualizací přežije restart Sentinelu; stroj s přerušenou aktualizací se ukáže jako *výsledek neznámý*.

---

## Co bylo nového ve v2026.12.180 – v2026.12.181, agent 112 – 114 (2026-12-25)

- **Podepsaná schválení (181, agent 114):** schválený zámek účtu ověřuje root pomocník agenta, jakmile je na stroji veřejný klíč serveru; ukončení AI sezení takto ověřené není. Bany za neúspěšná přihlášení mají volitelný vlastní hodinový strop. Viz [Automatická reakce](../components/auto-response.md).
- **Přesnější zranitelnosti (181):** podverze RHEL, proudy modulů a RHEL 10; seznamy symbolů jádra se neposuzují. Viz [Zranitelnosti](../admin/vulnerabilities.md).
- **Aktualizace serveru (181):** `sentinel-update` nejdřív dokončí přerušenou instalaci `dpkg`; na stroje zkopírujte novou verzi.
- **Menší opravy (180):** předpověď disku po dlouhé rovině; stažený soubor zranitelností bez použitelného obsahu je chyba; nepoužitelný `ok_match` otevře nález.
- **Kontrola aktualizací (agent 112, 113):** na RHEL běží v root pomocníkovi, takže vidí stejné repozitáře jako správce.

---

## Co bylo nového ve v2026.12.179, agent 110 – 111 (2026-12-25)

- **Detektory bez nových dat (179):** nález za každý detektor místo jednoho seznamu, volitelně po souborech (`stale_per_file`) a s řádkem o úspěchu (`ok_match`). Ignorovaný starý souhrnný nález `SENTINEL|stale_input` drží celou kontrolu vypnutou, dokud ho z ignorovaných neodeberete. Viz [Pluginy](../components/plugins.md).
- **Agent (110, 111):** OOM se hlídá i v kontejnerech; na RHEL se hlásí nenačtené repozitáře a kontrola aktualizací stojí méně. Viz [Agent](../components/agent.md).

---

## Co bylo nového ve v2026.12.176 – v2026.12.178 (2026-12-25)

- **Aktuální data o zranitelnostech (176, 177):** data pro Debian a Ubuntu pocházela ze souborů, které OSV neaktualizuje od října 2024; chyběla novější CVE a opravené verze. Nyní se čtou udržované soubory, takže může přibýt nálezů bez opravy. Ubuntu se stahuje jednou týdně (asi 1 GB; na běh jsou potřeba asi 2 GB volného místa). Viz [Zranitelnosti](../admin/vulnerabilities.md).
- **Méně falešných výsledků (177, 178):** nástroje a hlavičky starého, neběžícího jádra se už neposuzují jako běžící; předpověď disku neohlašuje „zaplní se za 2 dny“ u disku, který se pravidelně čistí; stroje, které přestaly posílat seznam balíčků, po 7,5 dne vypadnou z výsledků zranitelností.
- **Nálezy, které smí zavřít jen člověk (178)** (přečtení návnady, změna souboru, ban), zůstanou i po restartu.

---

## Co bylo nového ve v2026.12.163 – v2026.12.175 (2026-12-24 – 2026-12-25)

- **Bezpečí dat (175):** služba už před startem nemaže write-ahead log databáze, čímž se mohla ztratit nejnovější data. Pokud jste si unit soubor napsali nebo zkopírovali sami, ten řádek `ExecStartPre` odstraňte.
- **Změny souborů a bany (167, 168, 170):** změna SSH klíčů, cronu nebo systémových souborů zůstává otevřená, dokud ji nezavře člověk, a říká, kdo u toho byl; záplava změn už nevytlačí první důkazy; vámi zavřený nález o banu nebo restartu agenta se pro tutéž událost nevrátí.
- **Agenti (163):** když se offline agent znovu ozve, přijde oznámení o obnovení; nálezy offline agentů už nevyprší stářím.
- **Štítek oprávnění (163):** u verze každé komponenty: **bez roota**, **omezený root**, **root** nebo **neznámá oprávnění**, měřeno na jejím vlastním stroji.
- **Stabilita (164, 166, 169):** *Restart* ve webu na serveru z balíčku funguje; mlčící HTTPS klient už server nezablokuje; průměry telemetrie se počítají pro každý stroj zvlášť; ověření zálohy odhalí i poškozený archiv.
- **Drobnosti:** detail agenta má funkční Ping a grafy telemetrie (171); certifikát za reverzní proxy lze hlídat přes `selfcheck.cert_file` (175); nová instalace zapíná jen detektory dodávané se Sentinelem (174).
- **Bezpečnostní opravy, po upgradu zkontrolujte:**
  - zástupný znak v povolovacím pravidle zastupuje méně než dřív: žádnou syntaxi shellu a jedno slovo nezačínající `-` (165, 170) — projděte svá pravidla;
  - sdílený registrační token už neplatí pro schválené stroje (171);
  - vypnutí 2FA vyžaduje aktuální kód; test URL a nastavení SSH jsou jen pro administrátory (164);
  - špatná hesla z místního účtu serveru se počítají proti tomu účtu; pokud pod takovým účtem běží vaše reverzní proxy, viz `security.whitelist` (173).

---

## Co bylo nového ve v2026.12.151 – v2026.12.162 (2026-12-19 – 2026-12-23)

- **Před upgradem (162):** LDAPS nyní ověřuje certifikát serveru. U privátního nebo self-signed certifikátu nastavte `ldap.ca_cert`, jinak přihlášení přes LDAP selže.
- **Bezpečnostní opravy (154, 157, 159 – 162), aktualizaci doporučujeme:** escapování hodnot od klientů a agentů, data ROOT skrytá nižším rolím, bany přihlášení i z privátních sítí, sledovaný stroj už nezavře kritický nález, instalační skript balíčku nenásleduje odkazy.
- **Senzory Aegis a hlásiče Overwatch potřebují schválení (159):** nové potvrzuje superadmin.
- **Návnady (153, 154):** nálezy o přečtení návnadového souboru nebo použití návnadového klíče; zavře je jen člověk.
- **Dále:** **Schválit vybrané** v seznamu agentů a konec opakovaných oznámení „Automaticky vyřešeno“ (151); log databáze už nezůstává obrovský (152); API se souhrnem clusterů (154, 155); oznámení pojmenovává závažnost (156).

---

## Co bylo nového ve v2026.12.145 – v2026.12.150 (2026-12-18 – 2026-12-19)

- **Běží pod neprivilegovaným uživatelem (145, 147, 148):** balíček vytvoří uživatele `sentinel` a služba je přísněji v sandboxu.
- **Nové stroje čekají na schválení (146):** stroj registrovaný sdíleným tokenem je přijat až po schválení superadminem. Registrace funguje i s podepsanými požadavky. Viz [Agenti](../admin/agents.md).
- **Každodenní práce (150):** **Zavřít** více nálezů najednou s poznámkou; *Změny za 24 h* v centru událostí; je vidět, kdo nález zavřel; export **SBOM** (CycloneDX); `GET /api/v1/status` pro dashboardy; týdenní ověření zálohy.
- **Zátěž (149):** dávka událostí už nespustí stovky vláken; samokontrola hlásí vysoké vytížení CPU a agenty s nepodepsanými požadavky.

---

## Co bylo nového ve v2026.12.142 – v2026.12.144 (2026-12-17 – 2026-12-18)

- **Jednotné přihlášení do Alertu (144):** s `sso.enabled`, `alert_url` a tajemstvím sdíleným s Alertem (`[sso] secret`, 32+ znaků) je v uživatelské nabídce *Otevřít Alert*. Sentinel podepíše jednorázový lístek s platností 60 sekund a pošle prohlížeč do Alertu, který založí vlastní relaci. admin a superadmin jsou v Alertu admin, ostatní viewer. Viz [Konfigurace](../admin/configuration.md).
- **Restart agenta už není neviditelný (142):** agent 2026.12.064 říká, jak byl zastaven, a nález *Restarty agenta* to teď uvádí: *zastaven a znovu spuštěn ručně* (varování, s tím, kdo byl v tu chvíli přihlášen) nebo *restartován aktualizací balíčku* (verze stará → nová, informace). Vypnutí systému zůstává tiché. Přidané české i anglické texty.
- **Úklid kódu beze změny chování (143):** pryč funkce, které nic nevolá, asi 60 řádků HTML tlačítek, která se v kartě nálezu sestavila a zahodila, 85 nepoužitých importů a nepoužité proměnné. Lint v CI je teď blokující.
- **Čtyři největší soubory rozdělené podle témat (143):** `routes/issues.py`, `routes/system.py`, `state_issues.py` a `chat_service.py` jsou nyní sady menších modulů (`issues_*`, `system_*`, `state_issues_*`, `chat_*`). Každá cesta (416) i každé jméno na úrovni modulu zůstává na svém místě, takže pluginů ani konfigurace se to netýká.
- **Repozitář (143):** pryč interaktivní instalátory (`install.sh`, `sentinel_init.py`), `setup.py` a `check.sh`; instalace z balíčku, nebo ze zdrojů s virtuálním prostředím podle INSTALL.md (Python 3.10+).

---

## Co bylo nového ve v2026.12.117 – v2026.12.141 (2026-12-16 – 2026-12-17)

- **Bezpečnější instalace (117):** čerstvá instalace už nepřijímá `admin/admin`: náhodné první heslo se zapíše do `/var/lib/sentinel/initial_admin_password` (práva 600). Bez `config.yaml` web poslouchá na `127.0.0.1`; `web.host` (a `[server] host`, `[honeypot] host` Alertu) přijme adresu, jméno nebo jméno síťového rozhraní. Hodinová samokontrola hlásí `SENTINEL|insecure_install|…` (stále platí první heslo, holé HTTP na síťové adrese, čitelné heslo, otevřený datový adresář, LDAP bez šifrování). Balíček přináší `sentinel-tls` a vzorovou konfiguraci nftables / firewalld, kterou nikdy sám nezapne.
- **Protokol agenta (119 – 122):** podepsané požadavky agentů (`agent_protocol.signature`: `off`, `verify`, `require`), rotace tokenů (`token_rotate_days`), **nouzové pozastavení** všech reakcí (`pause_reactions`), schopnosti, které každý agent oznamuje, a **reakce čekající na schválení** (`response.approval.mode: require`; okno *Infrastruktura → Reakce čekající na schválení*). Limity na API klíč a rozsah (`security.api_key_rate_limits`). Viz [Protokol agenta](../dev/agent-protocol.md).
- **Zranitelnosti (125 – 129, 139, 140):** seznam balíčků od agentů se porovnává s offline advisory OSV, seznamem CISA KEV a skóre EPSS, které si Sentinel stahuje sám (Debian, Ubuntu, Rocky, RHEL). Vypsán je každý stroj, i ten bez seznamu balíčků. Stránka pro každé CVE (závažnost, EPSS, KEV, popis stažený na vyžádání, opravené verze, postižené stroje), pohled **Podle CVE**, filtr *lze opravit / zatím bez opravy*, CSV. Viz [Zranitelnosti](../admin/vulnerabilities.md).
- **Security Center (131 – 135):** stav každého stroje (konec podpory, firewall, fail2ban, skutečné nastavení SSH, účty bez hesla, jádro), skóre rizika, okno stroje s tím, co dělat, přijatá rizika, hodinové nálezy a **stroje bez agenta** (`agentless_scan`: prosté TCP spojení na běžné porty, bez přihlášení). Stará záložka Security Center v Alertu zmizela. Viz [Security Center](../admin/security-center.md).
- **Audit, zálohy, osobní údaje (136 – 138):** **auditní záznam** s řetězcem hashů (každý záznam nese hash předchozího, okno ho ověří), odhlášení osoby všude, **zálohy** všech databází s ověřením a volitelným plánem, **retence** upravitelná z okna a **osobní údaje** (export a vymazání uživatele Sentinelu). Viz [Audit](../admin/audit.md) a [Zálohy a retence](../admin/backups.md).
- **Oprávnění a rozsah strojů, samokontrola (141):** 12 oprávnění a rozsah strojů a clusterů pro každého uživatele (ve výchozím stavu vypnuto, `user_scope`); řídí se jím každá cesta, živé události i notifikace. **Samokontrola** zdraví samotného Sentinelu (14 hodinových kontrol). Viz [Oprávnění](../admin/permissions.md) a [Samokontrola](../admin/self-check.md).
- **Bezpečnostní oprava (141):** každý přihlášený uživatel mohl podle jména vstoupit do místností Socket.IO `auth` a `root` a dostávat události ROOT; už nemůže.
- **Opravy:** přihlášení přes LDAP s `ldap.use_ssl: true` mluvilo nešifrovaně (124, 130); nález *Zablokované zdroje útoků* zavře jen člověk (127); autonomní aktualizace nechávají na pokoji stroje, které bývají vypnuté (128); `--check-config` přijímá `web.password_hash` (124); známý externí přístup roota jde vypsat v `root_known_external` (123).

---

## Co bylo nového ve v2026.12.113 – v2026.12.116 (2026-12-15 – 2026-12-16)

- **Audit root:** pod strojem jsou jen aktivní relace a poslední 3 ukončené, zbytek je za **Celá historie**. Okno ROOT nad hlášeními vypisuje všechny aktivní root relace (kdo, odkud, který stroj, klíč).
- **Aktualizace už nejsou „nízké“:** čekající bezpečnostní aktualizace s advisory Critical (typicky jádro) je WARNING s vysokou závažností místo snížení na INFO.
- **Odkaz do Alertu:** `alert_url` přidá u každé IP adresy v detailu incidentu tlačítko „V Alertu“; nabídka nad adresou v Alertu má „Nálezy v Sentinelu“ (`/#find/<text>` otevře seznam incidentů vyfiltrovaný tím textem).
- **Bezpečnostní audit:** API klíč se porovnává v konstantním čase a neexistuje vestavěný výchozí klíč; cookie relace je přes HTTPS `Secure` a `hsts_seconds` (ve výchozím stavu vypnuté) přidá HSTS; Flask, requests a dnspython jsou aktualizované a nepoužívané `paramiko` odstraněno; jednotky v balíčcích jsou v sandboxu (viz [Alert](../components/alert.md) a [Údržba](../admin/maintenance.md)).
- **Alert 2026.12.043 – 044 (bezpečnostní audit):** certifikáty Pi-hole a SIEMu se ověřují (`verify_tls`, `ca_bundle`); honeypot omezuje souběžné relace (200 celkem, 10 z adresy), takže záplava nemůže vyčerpat proces; text zvenčí (názvy ISP, hostname v LAN, cizí intel) je všude escapovaný; API token smí číst jen admin; stránky se schématem API nejsou veřejné; přihlašovací cookie je přes HTTPS `Secure`.

## Co bylo nového ve v2026.12.105 – v2026.12.112 (2026-12-12 – 2026-12-14)

- **Blokace na mostu sondy Aegis** místo routeru nebo spolu s ním; veřejná stránka `/status` zrušena.
- **Zařízení → Overwatch** má stejnou tabulku jako agenti: stav, verze, OS, uzly, incidenty, odezva.
- **AI odpovídá v jazyce rozhraní** (chat, analýzy, runbooky …). `/api/v1/issues` nese navíc srozumitelný `text` a název `detector` v jazyce podle `?lang=`. Historie změn je anglicky i česky.
- **Root audit:** relace se už nezakládá znovu s každým hlášením; nález přihlášení roota jmenuje osobu (vlastník klíče, uživatel VPN, neznámý klíč, heslo); historie relací je po osobách (aktivní + poslední tři ukončené) s oknem celé historie osoby (filtry, CSV).
- **Bezpečnostní audit:**
  - admin si už nemůže přidělit superadmina — celý config, jeho zálohy a nastavení, která určují, kdo se přihlásí a kam jdou data a příkazy (LDAP, SSH, adresář logů, adresa AI, server MQTT/SMTP), jsou jen pro superadmina, stejně jako **povolené příkazy**;
  - **surové soubory logů jsou pro adminy** (prohlížeč logů, analýza logů, logy v kontextu chatu); viewer neanalyzuje incident ROOT;
  - odhlášení a odvolání relace platí i po restartu; CSRF bez výjimek, cookie relace `SameSite=Lax`;
  - HW proxy používá vlastní `hw.web_user` / `hw.web_pass`, nikdy účet Sentinelu;
  - certifikát RT se ověřuje (`rt.ca_bundle`, `rt.verify_tls`);
  - sdílený registrační token vydá nový token místo uloženého.
- Statické soubory minifikuje jeden modul (`python -m sentinel.assets`) — při startu, po instalaci balíčku i při `make build`.

## Co bylo nového ve v2026.12.100 – v2026.12.104 (2026-12-10 – 2026-12-11)

- **Aegis — blokace na routeru.** Okno Aegis má záložku Blokace: zapnutí, nabídky do Home Assistantu, automatická blokace závažných alertů a blacklistů, doba (výchozí 30 dní), ruční přidání a seznam s odblokováním. Blokaci provádí Sentinel Alert (jediný, kdo zapisuje do routeru) přes servisní token. Závažné alerty se blokují samy jen u vnějšího útočníka nebo v kritické kategorii; ostatní se nabídnou. Karta nálezu ukazuje, že je adresa zablokovaná, do kdy a proč.
- **Akce z Home Assistantu:** upozornění nese tlačítka Zablokovat / Odblokovat / Analyzovat; volání `POST /api/aegis/ha/<akce>/<token>` s hlavičkou `X-HA-Key` (`aegis_blocking.ha_key`) a jednorázovým tokenem.
- **Vše za přihlášením:** `/status` a `/status.json` jen po přihlášení nebo s API klíčem. Tlačítko v liště se jmenuje „Stav služeb“.
- **Home Assistant (MQTT)** dostává stejné počty jako lišta v UI (nově i infra a RT) a čísla Aegis podle okna Aegis: alerty za 24 h bez ztlumených, závažné, ztlumené a počet blokací.

## Co bylo nového ve v2026.12.082 – v2026.12.089 (2026-12-08 – 2026-12-09)

| Změna | Popis |
|---|---|
| **AI brána** (083) | Nová sekce `ai_gateway` (`enabled`, `url`, `api_key`): všechna volání modelu — chat, analýzy, embeddingy znalostní báze — jdou na [sentinel-ai-gateway](../components/ai-gateway.md), která vybírá backend, přepíná při výpadku, řadí dotazy do fronty a řeší zvláštnosti backendů |
| **Okno AI** (083–084) | Tlačítko **AI** v horní liště nahradilo odznaky fronty a znalostní báze: Přehled (režim, backendy brány, chování AI), Backend (zapnutí brány, adresa, klíč jen pro zápis, test spojení; superadmin), Fronta, Znalostní báze |
| **AI jen přes OpenAI rozhraní** (085) | Odstraněno: přímé volání hailo-ollamy a přepínač modelu Hailo (`/api/hailo-ollama/*`), embeddingy na AI HAT+, nativní formát Ollamy a spouštění lokální binárky `ollama`. `hailo_ollama` a `ai_hat` se ignorují a hlásí jako zastaralé; instalátor nabízí bránu nebo přímé OpenAI API. JSON úlohy žádají `response_format: json_object` |
| **Údaje u IP adres** (082) | Jméno z DNS (ověřený PTR), uživatel VPN a typ; u veřejných adres země a poskytovatel z lokální GeoLite2 — v textech nálezů, upozorněních, u klientů, relací a v auditu uživatelů (`ip_info`, `geoip_asn_db`) |
| **Root pro adminy** (082) | Počty, seznamy, přehled, upozornění a živé události kanálu Root vidí admin i superadmin |
| **Moje servery** (082) | Pravidla upozornění pro servery, o které se staráte; ostatní servery lze omezit na Vysokou a Kritickou, nebo jen Kritickou |
| **Opravy** (085–088) | `/api/v1/ingest/bulk` už nepadá na HTTP 500; délku odpovědi omezí `ollama_num_ctx`, když volající nezadá `max_tokens`; balíček RPM uznává Python 3.13, kde je systémová sqlite starší než 3.35, nainstaluje `pysqlite3-binary`, a `/opt/Sentinel` je čitelný pro webový server (statické soubory) |
| **Náhled počtů v liště** (089) | Náhled po najetí myší na počty třídí stejně jako lišta a okna — RT tikety už nejsou u Záznamů z logů; `/api/v1/issues` nese pole `seznam` |
| **Agent 2026.12.038–039** | Neúspěšná přihlášení se počítají po spojeních: klíče odmítnuté před úspěšným přihlášením (SSH agent nabízí víc klíčů) nejsou selhání; hlásí se i management stroje (výjimky jen `auth_failures.ignore_ips`); hlášení uvede vlastníka nejčastěji zkoušeného klíče z `authorized_keys` |

## Co bylo nového ve v2026.12.078 – v2026.12.081 (2026-12-07 – 2026-12-08)

| Změna | Popis |
|---|---|
| **Dílčí hlášení** (078) | Hlášení s `"partial": true` a každé hlášení od zařízení alert/hw už nezavírají dřívější nálezy zařízení jen tím, že je vynechají |
| **Ingest s gzipem, bez posílání configu** (079) | Příjem přijímá `Content-Encoding: gzip` (do 16 MB), takže `sentinel_api.gzip: true` v agentovi funguje. Vzdálené posílání configu agentům (`POST /api/agents/<hostname>/config`, `config_update`) odstraněno; config agenta přichází z balíčku a správy konfigurace. Pevná verze python-engineio |
| **Zavření okna zůstane v aplikaci** (080) | Zavření okna mohlo vrátit historii o krok víc a skončit na přihlašovací stránce — opraveno |
| **Nové okno AI analýzy** (080–081) | Vždy vepředu; štítky s klíčem nálezu, zdrojem logu a dobou trvání, průběh čekání, čitelná odpověď (nadpisy vč. číslovaných oddílů, tučné písmo, kód, seznamy), akce Kopírovat / Analyzovat znovu / Zavřít |
| **Událost Socket.IO `new_issue`** (080) | Každý nový nález se pošle přihlášeným spojením (kanál ROOT jen superadminům); mobilní aplikace ji používá pro upozornění na pozadí |
| **Agent 2026.12.036–037** | Balíčkový unit `Type=notify`, `WatchdogSec=1200s`, `Restart=always`, `RefuseManualStop=yes` (načtení configu `systemctl kill -s HUP`, restart `systemctl kill -s TERM`); při SIGTERM ohlásí zastavení; první hlášení hned po startu; `NOTIFY_SOCKET` nedědí podprocesy kontrol |
| **Alert 2026.12.017** | Poloha a ISP jen z lokálních GeoLite2-City / GeoLite2-ASN (žádné ip-api.com, bez nich „Unknown“); Security Center → Home Assistant přes webhook automatizace (`ha_url` + `ha_webhook_id`, bez tokenu); hlášení mostu jsou dílčí |
| **Overhealth 2026.12.002** | Dosažitelné stroje dostanou hlavičku `SERVER:` ve stavových sekcích i bez nálezu, takže dřívější nálezy se uzavřou při dalším běhu; `stale_hours: 0` jen pro událostní soubory |
| **HW robot** | Fialový stav `offline`, když je Sentinel nedostupný (už ne zelená); volitelný heartbeat s `sentinel_api.hostname` + `token` ukáže zařízení jako ONLINE |
| **Aplikace 2026.12.001–002** | Přihlašovací údaje (API klíč nebo Basic) u spojení Socket.IO, žádná přednastavená adresa serveru; upozornění na nové nálezy na pozadí přes `new_issue` |

## Co bylo nového ve v2026.12.073 – v2026.12.077 (2026-12-07)

| Změna | Popis |
|---|---|
| **Socket.IO jen po přihlášení** | Živé aktualizace potřebují relaci, API klíč nebo jméno a heslo; soukromé zprávy posílá jen admin; jen stejný původ (`socketio_allowed_origins` pro výjimky) |
| **Audit root přihlášení** | `/api/root_audit` jen pro admina, superadmina a rozsah `read:root` |
| **Poctivý Autofix** | Shoda s pravidlem `auto_execute` se jen zaznamená, akce čeká na schválení. Staré „provedené“ simulace jsou přeznačené na `simulated`. Prázdný allowlist nepustí nic. Zařazení návrhu z chatu se ptá na cílový stroj |
| **Pattern Editor funguje** | Zapnuté vlastní vzory se porovnávají s řádky svého detektoru a zakládají nálezy |
| **Bez třetích stran** | Offline mapa (přibalené obrysy států, lokální GeoLite2 přes `geoip_db`), přibalené highlight.js, Leaflet a Swagger UI, CSP bez CDN; specifikace OpenAPI se skládá ze skutečných rout |
| **Agent se nehlásí** | Agent, který mlčí > 180 s, založí nález s vysokou závažností a upozorněním; agent 2026.12.036 ohlásí zastavení, takže se ruční zastavení pozná od zmizení. Balíčkový unit agenta má watchdog a odmítá `systemctl stop` |

## Co bylo nového ve v2026.12.069 – v2026.12.072 (2026-12-06)

| Změna | Popis |
|---|---|
| **Predikce senzorů** | Denní souhrny všech metrik senzorů infrastruktury (365 dní); okno Predikce & Trendy přepíná *Hardware agentů* / *Senzory infrastruktury*. Druh a skupinu metriky určují pravidla v configu (`metric_kinds`, `metric_groups`), běžný rozsah se odvozuje z historie, zamrzlé a nezapojené senzory se vyřazují |
| **Závažnost na každé kartě** | Karta nálezu začíná barevným štítkem závažnosti (Kritická / Vysoká / Střední / Nízká) a stejně barevným proužkem vlevo, za ním kategorie; text se už nezkracuje na 120 znaků |
| **Nová dokumentace** | Přepsaná podle rolí (Začínáme, Pro uživatele, Pro správce, Komponenty, Pro vývojáře, Reference), světlý moderní prohlížeč a diagramy vykreslené přímo ve vestavěné dokumentaci |

## Co bylo nového ve v2026.12.065 – v2026.12.068 (2026-12-05)

| Změna | Popis |
|---|---|
| **Záložky Přehled a Chat** | Přehled už není v historii chatu, takže stránka při načtení neskáče; nové odpovědi chatu ukáže odznak |
| **Čísla, která sedí** | Lišta, přehled i seznamy třídí jednou funkcí; RT tikety mají vlastní dlaždici (*Kritické RT tikety, po SLA*) a mezi incidenty se nepočítají |
| **Stručnější přehled** | *Od poslední návštěvy* a *Hosty × kategorie* jako jednořádkové souhrny s detailem po kliknutí; *Vyřešeno za 24 h* otevře historii, *Agenti offline* filtrovanou tabulku agentů |
| **Odeslané notifikace** | Historie toho, co se skutečně odeslalo (příjemce, cíl, druh, text, výsledek), 30 dní |
| **Agent 2026.12.032–034** | Kontrola AI sezení už nečeká každý cyklus na DNS; automatická reakce banuje do všech ssh jailů (např. ssh-remote + ssh-local) místo jediného `sshd` |

## Co bylo nového ve v2026.12.057 – v2026.12.064 (2026-12-05)

| Změna | Popis |
|---|---|
| **Nové okno Predikce & Trendy** | Co nastane (disk plný za N dní, konec životnosti SSD, přibývající sektory), co se mění proti minulému týdnu, stabilní metriky jedním řádkem, detail stroje s grafy a čárkovaným odhadem. Viz [Uživatelská dokumentace](../user/overview.md) |
| **Kategorie notifikací Predikce** | Předpovědi se stávají nálezy v nové kategorii *Predikce*, výchozí denní souhrn; počítá je stejný kód jako okno |
| **Opravené #recurring** | Počítala se potvrzení agenta (každou minutu), takže každý trvající nález byl po třech minutách „opakovaný“ se závažností *high*. Nově znamená, že se nález vrátil poté, co byl za 24 hodin aspoň dvakrát vyřešený, a závažnost nemění. Data opravila jednorázová migrace |
| **Srozumitelné nálezy všude** | Revize všech nálezů za 30 dní: výstupy Icinga/Nagios, porty, služby, kapacita disků, dostupnost, neobvyklé hodnoty („Teplota na X je 67 °C, obvykle kolem 58,5 °C …“) se skutečným strojem místo kategorie metriky. Titulky notifikací říkají co a kde |
| **Hlavním zdrojem je agent** | Nálezy collectoru, které duplikují agenta (restart/aktualizace, kapacita disku, selhané služby, teplota, porty), se pro stroj s agentem, který hlásil za posledních 30 minut, nezakládají (`agent_primary_detectors`) |
| **Selhané jednotky podle závažnosti** (agent 2026.12.031) | low/medium/high/critical podle jednotky — selhaný `dnf-makecache` přijde jako nízký; `checks.system.systemd_severity` úrovně rozšiřuje |
| **Svazky** (agent 2026.12.031) | Výchozí limit 30 s místo 5 s; všechny svazky se testují najednou |
| **Doba cyklu agenta** (agent 2026.12.030) | Agent měří každé kolo kontrol a hlásí, když je pomalejší než `intervals.cycle_warn_sec` (150 s), včetně nejpomalejších kontrol |
| **Odznak doby trvání** | „trvá 16 dní“ místo „×23967“ (počet potvrzení) |

## Co bylo nového ve v2026.12.054 – v2026.12.056 (2026-12-05)

| Změna | Popis |
|---|---|
| **Detektory bez dat se hlásí** | `SENTINEL|stale_input`, když se vstupní logy načteného detektoru nezměnily `input_stale_hours` (výchozí 24); u zdrojů, které píší jen při události, `stale_hours: 0`. Viz [Sentinel Plugins](../components/plugins.md) |
| **Teams opakuje i zprávy detektorů** | Zprávy, které detektory posílají přímo do Teams, se při chybě zahodily; teď jdou do stejné fronty opakování jako ostatní notifikace |
| **Seznam klientů bez dotazu na třetí stranu** | Okno připojených klientů se z prohlížeče ptalo externí služby na poskytovatele každého klienta; CSP stránky to vždy blokovala a IP adresy uživatelů by jinak odcházely třetí straně. Odstraněno |
| **Tišší log** | Agent aktivní nález potvrzuje každý cyklus; na INFO se loguje jen nový nález nebo změna, potvrzení jde na DEBUG |

## Co bylo nového ve v2026.12.053 (2026-12-05)

| Změna | Popis |
|---|---|
| **Lidské názvy detektorů** | Karty, detail incidentu, filtr notifikací i souhrny ukazují např. „Opotřebení a sektory disku“ místo AGENT_SSD_WEAROUT_MONITOR, česky i anglicky. Detektor z jiného balíčku si název nese sám (`display_name`) a může dodat srozumitelné texty (`popis`). Viz [Sentinel Plugins](../components/plugins.md) |
| **Souhrny v jazyce uživatele** | Denní souhrn i souhrn automaticky vyřešených se řídí jazykem z nastavení notifikací |
| **Texty i pro detektory logů** | Honeypot, fail2ban, výpadek stroje, chyby v systémovém logu, neobvyklé hodnoty metrik, dostupnost služeb, útoky na přihlášení |
| **Ignorované nálezy** | Okno Ignorované ukazuje detektor, host, od kdy, jestli se nález pořád hlásí a jeho poslední text. Jednou měsíčně přijde připomínka nálezů ignorovaných déle než 30 dní, které se stále hlásí |
| **Oprava: zrušení ignorování** | „Zrušit ignorování“ mazalo klíč jen v paměti, v databázi zůstal a ignorování se vrátilo |

## Co bylo nového ve v2026.12.051 – v2026.12.052 (2026-12-05)

| Funkce | Podrobnosti |
|---|---|
| **Srozumitelná hlášení** | Nálezy agentů se zobrazují jako krátká věta — co · kde · co dělat — česky nebo anglicky: notifikace v jazyce zvoleném v nastavení notifikací, karty a detail incidentu v jazyce rozhraní. Funguje i se staršími agenty |
| **Přísný model závažnosti** (agent 2026.12.028) | CRITICAL jen pro známky útoku (interaktivní reverse shell, těžba kryptoměn, rootkit, další účet s UID 0, SUID v dočasném adresáři). Vše ostatní nejvýš WARNING, údržba INFO |
| **Kategorie Údržba** | Čekající aktualizace, potřeba restartu, needrestart, unattended-upgrades, CVE jádra a certifikáty už nejsou bezpečnostní incident. Ve výchozím stavu jdou jen do denního souhrnu |
| **Podrobnosti změn souborů** | Změny `authorized_keys`, cronu, `passwd`, `shadow` a `sudoers` říkají, které klíče, řádky nebo účty přibyly či ubyly, kdy a kdo byl přihlášený. Změny ze správce balíčků se nehlásí |

---

## Co bylo nového ve v2026.12.047 – v2026.12.050 (2026-12-04)

| Funkce | Podrobnosti |
|---|---|
| **Trend opotřebení hardwaru** | Agenti posílají každých 10 minut zaplnění disků, SMART sektory a opotřebení SSD, ECC chyby a teplotu CPU; Sentinel drží denní souhrn 180 dní a hlásí disk, který se zaplní do 14 dní, vadné sektory nebo ECC chyby přibývající za 7 dní a SSD blížící se konci životnosti — s odhadem. Hodnoty jsou v grafech karty hostu |
| **Trvalá úprava configu** | Když se tentýž nález agenta opakuje (3× za 30 dní), detail incidentu navrhne přesnou změnu `agent_config.yaml` / role v Ansiblu jako YAML výřez ke zkopírování — povolené porty, ignorované adresy pro root, služby spouštěné časovačem, selhané jednotky, výjimky pro SSH klíče, testovací jméno DNS, prahy teploty |
| **Méně automatických návrhů oprav** | `auto_remediation_scope: critical` (výchozí) navrhuje jen u kritických a bezpečnostních incidentů; tentýž incident nový návrh nedostane dřív než po `auto_remediation_repeat_hours` (24). Dosud přes tisíc návrhů měsíčně vypršelo nepřečteno |
| **Zálohy PBS** | Kontrola agenta pro Proxmox Backup Server: nejnovější snapshot každé skupiny musí být mladší než limit (po datastore) |
| **Dlouhé seznamy incidentů** | Po dávkách 50 s tlačítkem „Zobrazit další“ |

---

## Co bylo nového ve v2026.12.034 – v2026.12.046 (2026-12-04)

Přepracované webové rozhraní v šesti etapách a změny agenta a alertu z provozu.

### Rozhraní

| Funkce | Podrobnosti |
|---|---|
| **Přehled** | Pod krátkým popisem Sentinel Commanderu nahoře v chatu: dlaždice (kritické, bezpečnost, agenti offline, zásahy autonomie), trend po hodinách, **od poslední návštěvy**, heatmapa hostů × kategorie. Roluje se s chatem a je vidět celý |
| **Všechny incidenty v jednom seznamu** | Filtr podle závažnosti a kategorie, uložené pohledy, detail v postranním panelu s **časovou osou** (vznik, opakování, potvrzení, komentáře, akce, autonomie) |
| **Zpět místo potvrzování** | Ignorovat, vyřešit i smazat se provede hned; požadavek odejde po 8 s a do té doby jde vrátit |
| **Paleta příkazů** | `Ctrl+K` nebo `/`: příkazy, hosty, incidenty a stránky dokumentace v jednom poli |
| **Karta hostu** | Stav agenta, verze, OS, AI sezení, aktivní incidenty a grafy telemetrie za 24 h pro jeden host |
| **Tabulka agentů** | Stav, verze ve srovnání se zbytkem flotily, OS, aktivní incidenty s nejvyšší závažností, poslední odezva; řazení, hledání, rychlé filtry, seskupení podle clusteru. Jeden dotaz místo dotazu na každého agenta |
| **Telefon** | Spodní lišta (Chat, Incidenty, Agenti, Nástroje), okna přes celou obrazovku, systémové Zpět zavře horní okno, gesta na kartách incidentů, agenti jako karty |
| **Instalace jako aplikace (PWA)** | Manifest a service worker; ukládají se jen verzované statické soubory, nikdy stránky ani data |
| **Motivy** | Nová výchozí předvolba `auto` podle světlého/tmavého režimu zařízení; kontrast všech motivů ověřen proti WCAG AA |
| **Klávesnice a přístupnost** | `Esc` zavře jen horní okno, fokus zůstává v okně, viditelný fokus, závažnost barvou, ikonou i textem |
| **Horní lišta** | Název instance vede na repozitář Sentinelu; dokumentace je pod ikonou knihy |

### Konfigurace

| Nastavení | Podrobnosti |
|---|---|
| `lifecycle.sys_err_ignore_patterns_extra` | Vlastní vzory šumu z logů **navíc** k výchozí sadě (viz Řešení problémů) |
| `documentation_url` | Ve výchozím stavu prázdné — dokumentace je vestavěná (balíček `sentinel-docs`); samostatný web byl zrušen |

### Agent (sentinel-agent 2026.12.019 – 2026.12.024)

| Změna | Podrobnosti |
|---|---|
| **Jen balíček** | Žádná samoaktualizace z gitu; nové verze jen jako `.deb`/`.rpm` (ručně nebo z Ansiblu). `git_auto_update` se ignoruje |
| **Aktualizace podle závažnosti (RHEL)** | Každý čekající balíček jednou, s číslem advisory; Critical → CRITICAL, Important → WARNING. Nedostupný repozitář už nehlásí „vše aktuální“ |
| **Aktualizace s lhůtou (Debian)** | Bezpečnostní aktualizace je WARNING až po `update_grace_hours` (48 h) — běžný cyklus unattended-upgrades není nález |
| **Restart po jádře na RHEL** | Hlásí se, když je nainstalované novější jádro než běžící |
| **SSH klíče uživatelů** | `forbid_user_ssh_keys`: na sdílených login strojích je nález každý `~/.ssh/authorized_keys`; u změny rootových klíčů se uvede otisk přidaného klíče |
| **Odolnější konfigurace** | Prázdné sekce agenta nezastaví; přijímá `CRIT`/`WARN`; `dns_test_domain` pro izolované sítě |

### sentinel-alert (2026.12.014)

`[collector] enabled = false` vypne veškerý sběr přes SSH ze vzdálených hostů.

### Nová komponenta (návrh)

**[Sentinel Aegis](../components/aegis.md)** — pasivní síťová sonda (transparentní bridge se Suricatou) pro provoz mezi zařízeními, na kterých žádný agent neběží.

---

## Co bylo nového ve v2026.11.015 – v2026.12.033 (2026-12-03)

### Notifikace podle uživatele

Notifikace už nejsou jedna sada přepínačů pro celou instanci. Každý `admin` a `superadmin` si je nastaví sám v uživatelské nabídce → **Notifikace** (*Co mi chodí*).

| Funkce | Detail |
|---|---|
| **Osobní cíle** | Vlastní **Home Assistant** a **e-mail**. Odebírat lze i reporty (denní, týdenní, AI přehled); chodí e-mailem, případně i do Home Assistantu. Uživatel dostane jen to, co smí vidět v UI (kanál ROOT jen `superadmin`), a role se ověřuje při každém odeslání |
| **Home Assistant jen přes webhook** | Sentinel volá `POST <ha_url>/api/webhook/<id>` a **neposílá žádný přístupový token**. Long-lived token HA nejde omezit a dával by serveru Sentinelu plnou vládu nad uživatelovým Home Assistantem; kdo získá ID webhooku, umí jen spustit jednu automatizaci. ID webhooku se ukládá šifrovaně a API ho nikdy nevrací. Tokeny uložené staršími verzemi se při startu jednorázově smažou a Home Assistant zůstane u dotčených účtů vypnutý, dokud nezadají ID webhooku. V dialogu nastavení je ukázková automatizace v YAML. Přesměrování se nenásleduje |
| **E-mail** | Používá SMTP server instance (`smtp:` v `config.yaml`, nastavuje administrátor). Uživatel zadává jen adresu |
| **Kategorie** | `security`, `root`, `agent`, `infra` a `autonomy`, k tomu minimální závažnost, tiché hodiny a filtr hostů/clusterů (vzory jako `web*`). Nové účty začínají s `security` a `autonomy` — root relace jsou záznam pro audit, ne důvod budit telefon |
| **Stavy po detektorech** | Každá kategorie i každý detektor (včetně kontrol agenta) má vlastní stav: **Zapnuto** (podle minimální závažnosti), **Jen critical** (výchozí pro vše, co nikdo výslovně nezvolil), **Denní souhrn** a **Vypnuto**. Záznamy se ukládají vždy; stav rozhoduje jen o tom, co se odešle |
| **Critical projde vždy** | Critical projde přes ztlumenou kategorii, ztlumený detektor i tiché hodiny. Platí jen viditelnost (ROOT pro `superadmin`) a filtr hostů. Jedinou výjimkou je výslovné **Vypnuto** u dané kategorie nebo detektoru — úplné vypnutí je vědomá volba u konkrétní položky |
| **Denní souhrn** | Detektor ve stavu *Denní souhrn* se sbírá a jednou denně přijde jedna zpráva s počty podle detektoru a posledním příkladem, v hodinu `notify_digest_hour` (výchozí 8:00). Critical jde i tak hned. Hodí se na očekávané události (zásahy honeypotu, bany fail2ban). Když odeslání selže, položky zůstanou ve frontě na příště |
| **Seskupování nárazů** | Na každý osobní cíl (uživatel × Home Assistant / e-mail) odejde první zpráva hned; další během následujících 2 minut se sesbírají a odejdou jako jedna („📦 N hlášení“). Critical jdou okamžitě, ale nejvýš 3 za okno. Reporty se neseskupují |
| **Tlačítko Test** | Každý cíl jde z dialogu vyzkoušet ještě před uložením |

Doručování za celou instanci zůstává administrátorovi: **Microsoft Teams** (kategorie z `notify_channels`, výchozí `security` a `clusters`) a **MQTT**; **SMTP** je server pro osobní e-maily. Slack, obecné odchozí webhooky (včetně lifecycle webhooku issue), PagerDuty, Opsgenie, anotace Grafany, ntfy, Gotify, Telegram, Discord, Matrix a Home Assistant za celou instanci byly **odstraněny**; jejich klíče v `config.yaml` se ignorují. Příchozí webhooky (Grafana, Alertmanager, Zabbix) jsou beze změny.

!!! warning "Změna chování — čtěte před upgradem"
    Globální přepínače kanálů a integrací zmizely. Starý blok `homeassistant:` v `config.yaml` se už nečte — odstraňte ho i s `tokenem`. Každý, kdo o notifikace stojí, si je nastaví ve svém účtu; Home Assistant potřebuje automatizaci s webhookem (ukázka je v okně nastavení).

### Autonomní reakce

| Funkce | Detail |
|---|---|
| **Výchozí stav vypnuto** | Nastavuje se v bloku `autonomy:` v `config.yaml`. Bez `enabled: true` se nic autonomně nespouští a položka **Autonomie** v menu chybí |
| **Bezpečnostní aktualizace v dávkách** | Nález agenta o bezpečnostních aktualizacích spustí na hostu přes SSH `/usr/local/sbin/sentinel-update`: aktualizují se všechny balíčky, bez restartu, a uživatel `sentinel` smí přes sudo spustit jen tento skript. Nálezy se sbírají do dávky (`batch_delay_s`), každý host se aktualizuje nejvýš jednou za `cooldown_hours` (ověřuje se znovu těsně před spuštěním), v jedné dávce nejvýš `max_hosts_per_run` hostů — zbytek přejde do další dávky — a hosty odpovídající `exclude_hosts` se přeskočí. Po startu se do dávky zařadí i už aktivní nálezy |
| **Jedna souhrnná zpráva** | Dávka pošle **jednu** notifikaci za všechny hosty: počet aktualizovaných balíčků, chyby a kdo chce restart. Jde do nové kategorie **Autonomie**, která se automaticky zapne uživatelům, kteří odebírají `security` |
| **Historie** | Pohled Autonomie ukazuje každý zásah i s výstupem |
| **Jednorázová automatická oprava** | Restart služby a `mount -a` se nově spouští jen se zapnutou autonomií. *Akce & AI návrhy* se v menu ukážou jen s `auto_remediation_enabled: true` |

### Incidenty a bezpečnostní nálezy

| Funkce | Detail |
|---|---|
| **Člověka potřebuje jen critical** | Bezpečnostní nález se závažností low, medium nebo high, který přestane být hlášen, se vyřeší sám (například když agent nahlásí, že jsou aktualizace nainstalované). Incidenty critical dál čekají na ruční potvrzení. Automatická vyřešení chodí **jednou souhrnnou zprávou** za všechny hosty v okně 10 minut a zahrnují jen nálezy, které trvaly aspoň 10 minut |
| **Označit za vyřešené** | Nová první položka v nabídce akcí issue zapíše, kdo a kdy issue vyřešil, a přesune ho do historie. Na rozdíl od ignorování ho detektor založí znovu, pokud problém trvá |
| **Analyzovat s logy** | Pošle incident modelu i s koncem logu, na který ukazuje (`ANALYZE_LOG_CHARS`, výchozí 3 000 znaků). Výsledek se otevře v dialogu hned a uloží se jako komentář |
| **Dlouhé komentáře se sbalí** | Komentář delší než 160 znaků ukazuje náhled s odkazem na rozbalení |
| **Přístup ze stroje samotného** | Přístup z `127.0.0.1` se dál zapisuje do bezpečnostního logu a auditu, ale nezakládá bezpečnostní nález. Přepíná se přes `alert_loopback` |
| **Token agenta pro každý host** | Sdílený `auto_register_token` zaregistruje jen **nový** host; odpověď nese `issued_token`, který si agent uloží a dál používá. U už registrovaného hostu platí sdílený token jen do chvíle, kdy se poprvé ohlásí vlastním tokenem, takže se sdíleným tokenem už nejde posílat data za jiný stroj. Při registraci se ověřuje formát hostname |
| **Tester vzorů odstraněn** | `/api/patterns/test` a záložka Patterns zmizely; endpoint vyhodnocoval libovolné regulární výrazy. Token pro `/metrics` se porovnává v konstantním čase |

### Audit a forenzní analýza

| Funkce | Detail |
|---|---|
| **Vlastní časové okno** | Forenzní pohled přijímá vedle předvoleb i *od–do* (`since`/`until` v API) a ukazuje statistiky okna: stroje, aktéry, varování a histogram událostí v čase. Pohledy jsou záložky vedle sebe |
| **Čtou se i zrotované logy** | Bezpečnostní historie čte i zrotované a zabalené soubory `security.log`, od nejnovějšího a se stropem napříč soubory |
| **Čitelná tabulka** | Hlavičky sloupců, lepkavý řádek hlavičky a zalamování na úzké obrazovce; závažnost ukazuje i barevná tečka u času |
| **Korelace časové osy** | *Porovnání s časovou osou útoku* (v pohledu Audit a forenzní analýza) vezme hlášení odjinud, vytáhne z něj adresy, účty, uzly, otisky klíčů a časy a porovná je s root auditem, auditem API, nálezy a sezeními. Indikátory bez shody se vypíší zvlášť — označují mezery v pokrytí |

### Veřejná stavová stránka

`/status` (HTML) a `/status.json` jsou přepsané. Ukazují jen necitlivé údaje: celkový stav a stav tří kategorií (infrastruktura, monitorované stroje, bezpečnost) podle nejvyšší závažnosti, počty podle závažnosti, agenty online z celku, nedostupné agenty, čas posledních dat a trend za 24 h (nová a vyřešená, graf po hodinách). **Neukazují** jména strojů, adresy, texty hlášení, verze ani kanály ROOT a RT. Česky i anglicky (`?lang=cs|en`, jinak podle prohlížeče), světlý i tmavý režim, telefon, obnova každou minutu.

### Vestavěná dokumentace

Ikona knihy v hlavičce (a odznak instance) otevře tuto dokumentaci **přímo v Sentinelu**: menu z `mkdocs.yml` balíčku `sentinel-docs`, fulltextové hledání, obrázky a tabulky, v jazyce UI. Panel kapitol vedle textu zvýrazňuje právě čtenou kapitolu (na telefonu sbalený nad textem), když stránka není přeložená a ukazuje se v druhém jazyce, objeví se upozornění, a odkaz `#docs/<stránka>:<kapitola>` vede přímo na kapitolu (dá se poslat, přežije obnovení stránky). Zdrojový adresář je `docs_dir` (výchozí `/opt/sentinel-docs/docs`). Samostatný web s dokumentací už není potřeba.

### Rozhraní

| Funkce | Detail |
|---|---|
| **Celé UI česky i anglicky** | Zhruba tisíc pevně zapsaných českých textů (šablona, skripty, karty issue skládané serverem) nově jde přes překlady. Přepnutí jazyka hned překreslí seznamy, včetně uvítání v chatu a hodinového souhrnu |
| **Vzhled podle uživatele** | Uživatelská nabídka → *Vzhled*: předvolby Tmavý, Světlý, Půlnoc, Terminál, Sépie a Vysoký kontrast, nebo vlastní barvy (akcent, pozadí, panely, text, tlumený text, ohraničení, pole, karty) s živým náhledem. Ukládá se k účtu na serveru, takže platí na každém zařízení a server ho vkládá přímo do stránky — při načtení neproblikne výchozí motiv |
| **Nová horní lišta** | Tři zóny v jednom řádku: vlevo identita, uprostřed stavové odznaky, vpravo centrum událostí, dokumentace a **uživatelská nabídka** (role, nastavení, motiv, jazyk, upozornění v prohlížeči, zvuk, odhlášení). Pod 1 300 px jdou stavové odznaky do druhého řádku přes celou šířku; na telefonu se tento řádek posouvá do boku. Hodiny s datem v hlavičce ukazují čas v zóně prohlížeče |
| **Levý panel** | Rychlé akce jsou v rozbalovacích skupinách (Incidenty, Bezpečnost a audit, Infrastruktura, Automatizace a AI, Nástroje) a stav skupin se pamatuje. Skupiny logů se otevírají z Infrastruktury v dialogu. Málo používané nástroje zmizely z *Monitoring & Nástroje* |
| **RT tikety jako tabulka** | Tikety z Request Trackeru jsou kompaktní tabulka místo plných karet issue: souhrn (tikety, nepřiřazené, po SLA, nové, nejstarší), filtry (fronta, stav, jen nepřiřazené, jen po SLA, hledání v předmětu, vlastníkovi a čísle), řádky s odkazem do RT, stavem, frontou, předmětem, vlastníkem, stářím a SLA (překročení červeně, jinak zbývající čas), seřazené od tiketů po SLA. Klik na řádek rozbalí plnou kartu s akcemi |
| **Telefon** | Uživatelská nabídka je přes celou šířku pod tlačítkem, dokumentace má tlačítko *Obsah* s výsuvným panelem, stránka nikdy není širší než displej, akce karty issue jsou pod textem a nabídka akcí se umisťuje tak, aby se neořízla |
| **Časy v jazyce UI** | Všechny zobrazené časy se převádějí z UTC na místní čas a formátují podle jazyka UI, ne podle nastavení prohlížeče |

### Telemetrie

| Funkce | Detail |
|---|---|
| **Normální rozsahy** | Hodnota v absolutním normálním rozsahu metriky není anomálie, i když statisticky odskočí od průměru. Výchozí: napětí sítě 207–253 V (230 V ±10 %). Nastavuje se přes `telemetry_normal_ranges` |

### Opravy důležité pro provoz

| Oprava | Detail |
|---|---|
| **LDAP po reloadu configu** | LDAP se po hot-reloadu konfigurace správně znovu inicializuje |
| **Klidnější log** | Vnitřní self-check už nezapisuje `InsecureRequestWarning` každých 30 sekund |
| **DNS kontroly v balíčku** | `dnspython` je nově závislost, takže DNS kontroly běží i z balíčkové instalace |
| **Upgrade balíčku restartuje službu** | `postinst` / `%post` spustí `daemon-reload` a restartuje Sentinel, pokud běží nebo je povolený, takže po upgradu nezůstane běžet starý proces se starými skripty. První instalace službu nespouští |
| **Selhání auditu API se hlásí** | Selhání auditu volání API se zaloguje, místo aby se tiše zahodilo |
| **AI upozornění říká, co se stalo** | Nález AI procesu od agenta se ukáže jako výrazný pruh a zapíše se do chatu; „procesy byly ukončeny“ se objeví jen tehdy, když agent skutečně zasáhl, ne v `dry_run` |
| **První správce** | Účet z `config.yaml` (`web.username`) je `superadmin`, takže čerstvá instance s LDAPem umí přidělit role. Role jde měnit přímo v seznamu uživatelů. API klíče mají popisky *vytvořen / použit / platí do* a nikdy nepoužitý klíč je označený *nikdy* |
| **Testy: 1 297 → 1 655** | |

---

## Co bylo nového ve v2026.11.012 – v2026.11.014 (2026-11-15)

| Funkce | Detail |
|---|---|
| **Ignorování issue konečně drží** | Dosud znamenalo „schovat na jednom místě": klíč šel do JSON souboru, který znal jen `chat_service`, a ten se uplatnil **až při výpisu**. Detektor tentýž klíč při dalším běhu založil znovu, notifikace odešla a v počtech byl vidět. Mechanismy na to byly **tři** a žádný u zdroje. Ignorace je nově v databázi a kontroluje ji `save_problem()` — jediné místo, kudy issue vzniká — takže ignorovaný klíč se neuloží, neodešle notifikaci ani se nezapočítá. Co bylo ignorované dřív, se jednorázově převezme, takže se po upgradu nezačne hlásit |
| **Akce u issue jsou seskupené** | U karty bylo **jedenáct ikon** vedle sebe bez uspořádání, takže nešlo poznat, co issue změní a co jen ukáže. Dvě nejčastější zůstaly inline, zbytek je v nabídce dělené podle účinku: *zjistit víc* / *upravit* / *přestat hlásit* / *ostatní*. Ignorování a mazání se nově ptají a říkají, co se stane |
| **Schválená akce šla na název clusteru, ne na stroj** | Záchyt s `cluster = OTHER` (výchozí pro hosty bez mapování) a `node = rpi` předával do SSH cluster, takže se spustilo `ssh other`. Na instanci bez `infrastructure_mapping` to potkalo **každou** schválenou akci. Cíl se nově hledá: mapování → `localhost` → `node` akce → cluster; když nic nedá stroj, akce se odmítne srozumitelnou hláškou |
| **MQTT z balíčku nejelo** | `paho-mqtt` chyběl v `requirements.txt` — instaloval ho jen `install.sh`, takže u ruční instalace fungovalo a u balíčku (vlastní venv) ne. V UI se navíc nedalo odlišit „chybí knihovna" od „broker je nedostupný"; obojí vypadalo jako *nepřipojeno* |
| **Chybějící minifikátor nechal prázdné UI** | Šablona načítá `script-*.min.js`. Když se minifikace přeskočí a soubory neexistují, Flask vrátí HTML chybovou stránku, prohlížeč ji odmítne kvůli MIME typu a **nenačte se žádný skript**. `rjsmin`/`rcssmin` jsou nově závislosti a když minifikace přesto selže, zkopírují se nezmenšené soubory pod očekávanými jmény — pomalejší je lepší než rozbité |
| **Podpětí jen ze skutečných síťových senzorů** | `ha_detector` bral každou entitu se slovem `voltage` za síťové napětí, takže napěťová větev desky (0–12 V) na vypnutém stroji hlásila „podpětí 0.0 V". Nově potřebuje výslovný seznam, nebo **historii**: entita musí někdy ukázat aspoň 100 V |
| **Testy: 1 284 → 1 294** | Plus 15 v `sentinel-plugins` a 158 v `sentinel-alert` |

!!! warning "Změna chování"
    `cluster = UNKNOWN` bez node se nově odmítne. Dřív se příkaz spustil **na serveru samotném** — spouštět cizí příkaz lokálně jen proto, že neznáme cíl, je horší než odmítnutí.

---

## Co bylo nového ve v2026.11.009 – v2026.11.011 (2026-11-15)

| Funkce | Detail |
|---|---|
| **Detektory jsou samostatný balíček** | Sentinel si nově nechává jen základ: `base.py` (odkud pochází `api.BaseDetector`) a dva detektory, bez kterých nemá smysl běžet — `system_detector` a `services_detector`. Zbylých deset se přestěhovalo do repozitáře `sentinel-plugins` a instaluje se vlastním `.deb`/`.rpm`. Oprava detektoru tak neznamená vydat celý Sentinel a vydání Sentinelu nepřepíše detektory, které si někdo doplnil. Viz [Sentinel Plugins](../components/plugins.md) |
| **`plugin_dir` smí být seznam** | Dřív to byl jediný adresář, což je přesně ten důvod, proč se detektory pro dané pracoviště musely kopírovat **do** adresáře Sentinelu — uspořádání, které stálo za dvěma provozními incidenty. Nově se hledá v uvedeném pořadí; jediný řetězec se chová jako dřív |
| **Hailo: JSON úlohy vracejí JSON** | `hailo-ollama` ignoruje `format` i `response_format`, takže remediace a klasifikace závažnosti chodily zabalené v markdownu a `process_ai_proposal()` je neuparsoval. Jediná páka, která zabírá, je system zpráva podle `context.source`; musí být jednořádková, protože LF v `content` rozbíjí vnitřní rendering hailo-ollamy. Měřeno s produkčním promptem: tři případy ze tří bez ní nevrátily JSON, s ní všechny a rychleji |
| **Řídicí tokeny ven** | Malé modely občas propustí vlastní řídicí značku do odpovědi (`<turn\|>`, `<\|im_end\|>`). Odstraňují se teď ze všech odpovědí, ne jen z Hailo cesty. Filtr je úzký, takže běžného `<br>` se nedotkne |
| **Balíčky pro šest komponent** | `.deb` a `.rpm` pro Sentinel, agenta, alert, overhealth, konzoli a pluginy, vydávané jako release a do Debian/RPM registry. Viz [Deployment](../admin/installation.md) |
| **Překlep v configu už neshodí službu** | `plugin_dir` zapsaný jako seznam vyhodil `TypeError` ve `_validate_config()`. Ta se volá při `import sentinel.config`, takže výjimka zabila celou aplikaci — a se `Restart=always` je z toho smyčka restartů bez webu a bez příjmu od agentů. Validace i kontrola schématu jsou nově ošetřené: když selžou, zaloguje se to a konfigurace se použije dál. Diagnostika nemá právo zabít to, co diagnostikuje. Cesty se navíc kontrolují typově: `plugin_dir` bere řetězec nebo seznam řetězců, `log_dir` a `data_dir` jen řetězec, cokoliv jiného je `error` a jede se s výchozí hodnotou |
| **`--check-config`** | `python3 -m sentinel --check-config` vypíše nálezy validace, `plugin_dir` a počet detektorů; vrací nenulový kód při chybě nebo chybějícím souboru. Ověřování importem `sentinel.config` je přesně to, co nestačí — validace je záměrně nekritická, takže import projde i u rozbitého configu |
| **Testy: 1 260 → 1 275** | Plus 10 v `sentinel-plugins`, který má nově vlastní sadu, a 102 v `sentinel-agent` |

!!! warning "Pořadí při povýšení"
    `sentinel-plugins` nainstalovat **dřív**, než se povýší na v2026.11.010. Detektor, který `config.yaml` vyžaduje a jeho soubor není nikde v `plugin_dir`, založí `SENTINEL|detectors_missing` (critical).

---

## Co bylo nového ve v2026.11.005 – v2026.11.008 (2026-11-13)

| Vlastnost | Detail |
|---|---|
| **Scope `read:root` — přehled bez práva zápisu** | Role se odvozuje ze **scope klíče**, ne od jeho vlastníka. Na `admin`/`superadmin` ale mapovaly jedině scopy, které umí i zapisovat, takže nástroj, který z principu jen čte, musel volit mezi úplným přehledem a menším rozsahem škody při úniku klíče. Nový `read:root` zůstává v roli `viewer` a viditelnost kanálu ROOT řeší samostatným oprávněním. Vydat ho smí i `admin` — ROOT už v UI vidí, takže čtecí klíč se stejným rozsahem není eskalace |
| **Verze serveru v `status_check`** | `GET /api/status_check` vrací `version`. Klienti do té doby odhadovali schopnosti serveru podle toho, jestli v datech našli konkrétní pole — fungovalo to, ale byla to detekce po hmatu |
| **Surová pole v `/api/v1/issues`** | `first_seen`, `occurrence_count`, `plugin_name`, `db_severity`, `acknowledged_by` a `snoozed_until`. Bez nich si klient neuměl spočítat stáří problému ani ho seřadit podle skutečné závažnosti a musel si je dobírat druhým voláním. Pole `severity` zůstává odvozené z kanálu kvůli mobilní aplikaci, pravá hodnota z DB je vedle jako `db_severity` |
| **`?include_ignored=1`** | Vrátí i ignorované issues, označené příznakem `ignored`. Záměrně opt-in: bez parametru se chování nemění, aby se stávajícím klientům neobjevily položky, které si jejich uživatel schoval |
| **Dvě tlačítka u karet issue nedělala nic** | Ikona „Přidat komentář (inline)" a tečka barevného štítku vykreslovaly `onclick` na funkce, které ve frontendu vůbec neexistovaly. Klik skončil chybou v konzoli — bez hlášky a bez požadavku na server. Backend byl přitom u obou hotový. Nový test teď prochází všechny `on*="fn(…)"` atributy a ověřuje, že ke každému existuje funkce |
| **Komentáře přímo v kartě** | Daly se přečíst jen po rozkliknutí odznaku s číslem, takže kdo seznam přelétl, nevěděl, že k problému někdo něco napsal. Nově se kreslí v kartě vlastní barvou; poslední tři, zbytek za odkazem do modalu. Načítají se jedním dotazem pro celý seznam |
| **Rozepsaný komentář přežije obnovu** | Modal se překresluje každé 3 sekundy a řádek pro komentář se vykresluje zavřený, takže obnova ho zavřela i s textem. Víc než tři vteřiny psaní se nedalo stihnout. Obnova teď pamatuje otevřené řádky, jejich obsah, pozici kurzoru i fokus |
| **Testy: 1 229 → 1 260** | Nové pokrývají scope `read:root` (hlavně to, že neumí zapisovat), surová pole a `include_ignored`, komentáře v kartě a existenci funkcí za `onclick` |

---

## Co bylo nového ve v2026.10.001 – v2026.11.004 (2026-11-12)

| Vlastnost | Detail |
|---|---|
| **Prompt injection: logy jako data, ne jako pokyny** | `ai_guard.wrap_untrusted()` existoval, ale používala ho jen diagnostika, knowledge a analýza incidentů. Chat ho obcházel — ocas logů, řádky alertů, obsah otevřeného souboru i hláška pro autofix šly do promptu holé, ve stejné zprávě jako otázka uživatele, takže řádek „ignore previous instructions" z logu model nijak neodlišil od pokynu. Všechny cesty jsou teď ohraničené, system prompty nesou `UNTRUSTED_RULE` a odpověď ukládaná do historie prochází `sanitize()` |
| **Ohraničení platí pro všechny prompty** | Po opravě chatu zbylo asi 15 míst, kde `last_line` nebo obsah logu šel do modelu holý — eskalace, remediace, řetěz příčin, návrh patternů, denní digest, re-analýza, root cause, hromadná analýza, clustery, runbook, postmortem. Všechna procházejí `ai_guard.untrusted()`. Neobalené zůstává jen to, co z logů nepochází: telemetrie, trend, komentáře přihlášených uživatelů a statické evaly |
| **Varování u rizikových příkazů v odpovědi** | `ai_guard.risky_commands()` prožene code bloky i inline příkazy z odpovědi přes `safety.classify()`; u rizikových se pod odpovědí ukáže varování. Model sám nic nespustí, ale uživatel příkaz zkopíruje — autofix risk skóre měl, volný chat ne |
| **Přehled „AI uživatelé"** | Nový pohled: kdo na strojích pouští AI, jakým nástrojem, s jakým modelem a jak dlouho. Pokrývá interaktivní CLI agenty, lokální LLM runtimy, MCP servery a procesy držící spojení na API poskytovatele, které nejde poznat podle jména. Data chodí od agenta mimo tabulku issues, takže nic nealertuje a nic nevisí |
| **Identita sezení** | Sezení se pozná podle `(host, pid, started_at)`. Samotný pid se po restartu stroje recykluje, čas startu procesu se mezi polly nemění — opakovaný poll proto řádek jen potvrdí. `started_at` se ukládá jako prázdný řetězec, ne `NULL`: dva `NULL` se v `UNIQUE` indexu nerovnají a sezení bez známého času startu by se dedupovat nedalo |
| **Skládací přehled po technologiích** | Modal se skládá po úrovních **technologie → agent → uživatel → sezení**, každá s počtem „běží / celkem". Při stovkách souběžných procesů je plochý seznam nečitelný. Co uživatel zavře, zůstane zavřené i po obnovení |
| **Počet v hlavičce nesedel na obsah** | Odznak počítal všechna běžící sezení, ale endpoint je protahoval stropem na stroj, který nerozlišoval stav — stroj se stovkami procesů jich vrátil jen tolik, kolik je strop. Strop nyní platí jen na ukončená sezení, běžící projdou vždy |
| **Sezení po spadlém agentovi** | Sezení se uzavírá tím, že chybí v dalším snímku svého stroje. Když agent přestane hlásit úplně, žádný snímek nepřijde a sezení zůstanou „běžící" navždy. Nově se uzavře, co nikdo nepotvrdil déle než `ai_sessions_stale_minutes` (30) |
| **Self-service API klíče** | Uživatel si spravuje vlastní dlouhodobé klíče pro skripty (`X-API-Key`); tajná část se ukáže jen jednou, při vytvoření. Klíč v URL je omezený — query stringy končí v logách proxy i prohlížeče |
| **Integrace s Request Trackerem** | Výpis tiketů s filtrem podle fronty a textu, komentář se záznamem autora, převzetí tiketu a změna stavu |
| **Méně šumu z detektorů** | Vyřešené záchyty disku mizí, loopback porty se neberou jako nové, teplota kontejnerů se neměří proti hostiteli a známé hlášky už nezakládají issues |
| **Remediation plan i pro viewer** | Role `viewer` si směla nechat vygenerovat plán, ale ne ho zobrazit. K tomu validace parametrů u `logs/view` a oprava výchozí role při přihlášení přes LDAP |
| **Testy: 1 188 → 1 229** | Nové pokrývají úložiště AI sezení (identita, uzavírání, retence), ohraničení nedůvěryhodných dat a detektory s méně šumem |

---

## Co bylo nového ve v2026.09.001 – v2026.09.016 (2026-09-08)

| Vlastnost | Detail |
|---|---|
| **Zamrzání procesu při `close()` DB spojení (kritické)** | Instance s velkou databází padala několikrát denně a mezitím bylo UI nedostupné. `sqlite3.Connection.close()` **neuvolňuje GIL** a Sentinel nedržel žádné trvalé DB spojení — každé `close()` bylo *poslední* a SQLite pod ním provedl plný WAL checkpoint, po jehož dobu byl zmrazený celý proces. Oprava: `state_base._ensure_keeper()` otevře při startu jedno spojení a drží ho. Naměřeno na 111MB databázi: `close()` z 0,233 s na 0,000 s |
| **Jedno zamrznutí, tři projevy** | Tentýž GIL vysvětlil všechno: web vlákno se nedostalo k `accept()` (accept fronta rostla ke 128, pak `Connection refused`), watchdog vlákno neodeslalo ping (SIGABRT po 300 s) a signal handler nedoběhl (SIGTERM ignorován 91 s → SIGKILL) |
| **File Integrity Monitoring — doimplementován** | FIM měl config, dokumentaci i testy, ale **žádnou implementaci**; volal ho jen mrtvý `scheduler.py` smazaný ve v2026.08.003. `watcher.fim_check()` nyní počítá SHA-256 sledovaných souborů proti baseline v `kv_settings['fim_state']`, běží každou minutu z hlavní smyčky a zakládá issue `FIM_CHANGE\|<cesta>` v kanálu `security` se severity `high` |
| **Root audit přestal vkládat znovu** | Agent cesta při **každém** hlášení zavřela a znovu vložila všechny aktivní relace — jeden stroj vyrobil 126 řádků za 36 minut a tabulka narostla na 105 000 řádků. Relace se nyní sesouhlasí podle `(server, tty, čas přihlášení)`: trvající se potvrdí, nová vloží, nehlášená uzavře. Přírůstek klesl na nulu |
| **Délka relace konečně měří délku relace** | `connected_at` se resetoval při každém pollu, takže „délka" ukazovala dobu od posledního hlášení. Nyní drží **skutečný čas přihlášení** vyparsovaný z hlášení agenta |
| **Zapomenuté root relace expirují** | Relace, které detektor přestal hlásit, zůstávaly `is_active=1` napořád — denní pruning maže jen `is_active=0`, takže je přeskočil (záznamy 67 dní staré se pořád tvářily jako aktivní). Nový `root_audit.last_seen` a minutový sweep řízený `root_audit_stale_minutes` (výchozí 30) |
| **Rozlišení detektor vs. agent** | Obě cesty píšou do `root_audit`, ale do `server` ukládají něco jiného: detektor název clusteru, agent hostname. Nový sloupec `root_audit.origin` je odliší; u detektorových záznamů **je** cluster přímo hodnota `server`, což zároveň opravilo cluster padající do `INFRA` (pravidlo s doménou na holé jméno clusteru nesedělo) |
| **Historie seskupená a limitovaná po clusterech** | Modal historie relací sdružuje záznamy do sbalitelných sekcí **cluster → server**. Globální `LIMIT 100` dával celé okno jedinému rušnému clusteru; nově je to posledních `root_audit_history_per_cluster` (výchozí 30) **na cluster**, aktivní relace se ukazují vždy |
| **„Chyba komunikace" pod hotovou odpovědí** | Odpověď se vykreslila celá a hláška naskočila **pod ní**; nginx logoval `upstream prematurely closed connection` na `/api/chat/stream`. SSE generátor se vyhodnocuje **až po návratu view**, kdy Flask request kontext neexistuje — hned za událostí `done` ale volal `log_event(..., user=g.username)`, což vyhodí `RuntimeError`, generátor umře a spojení se utne uprostřed streamu. Jméno se nyní zachytí před definicí generátoru; stejná chyba byla ve streamu výpisu SSH příkazu v `actions.py`. Test prochází těla obou generátorů a hlídá, že na `g` nesahají |
| **Chat odpovídal z KB místo z issues** | Streamovaná větev chatu — ta, kterou používá webové UI — skládala kontext jen z historie, knowledge base a otázky: **aktivní issues v něm nebyly vůbec**. Na dotaz o aktuálních problémech model odpověděl z jediného, co měl — z KB dokumentů o účtech a kvótách. Starší neproudová větev přehled alertů posílala, takže UI mělo *méně* kontextu než cesta, kterou nahradilo. `ChatService.build_alerts_context()` je nyní sdílená pro obě |
| **Fronta požadavků ukazovala jinou frontu** | Modal vypisoval paměťový čítač jako „AI fronta", ale seznam bral z DB tabulky `task_queue` — dvě nesouvisející věci, takže hlásil „AI fronta: 1" nad „Fronta je prázdná", i když požadavek skutečně běžel. Nyní vypisuje reálně běžící AI požadavky, se stavem `waiting` (čeká na semafor) odlišeným od `processing` |
| **Únik čítače AI fronty** | `chat_queue_depth` se zvyšoval před `llm_semaphore.acquire()` a snižoval až za ním — jakákoli výjimka mezi tím nechala čítač napořád nahoře. Tentýž `finally` uvolňoval semafor, který se možná nezamkl, čímž tiše rostl limit souběžnosti |
| **`ollama_extra_body`** | Nová volba, která přimíchá extra pole do těla OpenAI `/v1` požadavku. Potřebná pro reasoning modely: `qwen3-32b` bez `chat_template_kwargs.enable_thinking=false` posílá `<think>` bloky **uvnitř `content`** (ne v `reasoning_content`), takže by skončily v chatu, v denním digestu i v auto-klasifikaci severity |
| **Návrh autofixu jako syrový text** | Modely píšou do JSON stringů shellové regexy (`"grep -i 'a\|b'"`); `\|` není platná JSON escape sekvence, `json.loads` selhal a návrh se ukázal doslova s příkazem `N/A`. `extract_json()` to nyní zkusí znovu s osamocenými lomítky zdvojenými, platné escapy zůstávají |
| **Vymyšlené stroje bez uvozujícího slova** | `ai_verify` označil halucinovaný stroj jen tam, kde ho model uvedl („na stroji web-server-03"). Holé „zkontroluj db-master-01" prošlo, protože každý token s pomlčkou a bez tečky se zahazoval jako příkaz. Takový token nyní projde, má-li **číselný segment**; `read-only`, `dry-run` a `self-signed` zůstávají odfiltrované. Hostname regex pracuje unicodově |
| **Testy: 1 087 → 1 165** | Včetně 11 dlouhodobě padajících, které nikdy nebyly zelené: 9 FIM testů mířilo na funkci, která nikdy neexistovala, 2 testy `ai_verify` pokrývaly výše popsanou mezeru v detekci |

---

## Co je nového ve v2026.08.006 (2026-08-19)

| Funkce | Detail |
|---|---|
| **Oprava watchdog ABRT pádu (kritické)** | Sentinel padal každých 5–38 min s `Failed with result 'watchdog'`. Příčina: neblokující socket pro systemd notify — při přetížení WebSocket vlákny kernel vracel `EAGAIN`, pings se ztrácely, systemd po 120 s poslal SIGABRT. Oprava: `sock.settimeout(1.0)` — send čeká max 1 s, pak obnoví socket |
| **Konfigurovatelná cluster detekce** | `host_cluster_rules` v config.yaml — seznam pravidel `{pattern, cluster}` pro mapování hostname na clustery. Priorita: explicitní pole `cluster` → prefix `[CLUSTERNAME]` v `last_line` → konfigurační pravidla → `default_cluster`. Žádné hardkódované názvy clusterů |
| **`api.get_cluster_from_host()`** | Sdílená funkce v `sentinel/api.py` — pluginy ji volají místo svých hardkódovaných `_cluster_from_host()` metod. `detector_icinga` a `detector_who` migrovány |
| **`ignored_host_services`** | Nový parametr v konfiguraci `detector_icinga` — potlačuje specifické služby na specifických hostech (`service_pattern@host_pattern`). Eliminuje false positives pro služby, které na daném typu nodu neběží |
| **Stale ROOT relace po restartu** | `detector_who`: po restartu byl `_scan_prev` prázdný → stale relace z DB se nikdy neuzavřely. Opraveno seedováním z `api.get_active_keys()` na začátku prvního scanu |
| **Slurmctld debounce** | `detector_cluster`: `Slurmctld ping: DOWN` se hlásí až po `slurmctld_threshold` (výchozí 2) po sobě jdoucích DOWN skanech — transientní výpadky pingu nevytvářejí issues |
| **Oprava tlačítek issues** | Tlačítka smazat/ignorovat v modal oknech nově volají přímé REST endpointy (`/api/issues/<key>/delete`, `/api/issues/<key>/ignore`) místo routování přes chat |
| **2-úrovňové seskupení issues** | Incident Matrix a všechny modály seskupují issues do stromu CLUSTER → DETEKTOR. Cluster složky vždy otevřené, detektorové složky se sbalí při ≥5 issues |
| **Zachování stavu složek** | Auto-refresh modalu (3 s) nově trackuje explicitně zavřené složky — zůstanou zavřené přes obnovení |
| **Agent systemd unit names** | `agent_systemd_global_monitor`: flag `--plain` + parsování z pozice `[1]` — zobrazuje skutečná jména jednotek místo `●, ●, ●` |
| **Nasazení chybějících pluginů** | Bylo nasazených jen 4/15 pluginů. `deploy-auto.sh` nově synchronizuje všechny `detector_*.py` a chrání je před smazáním |
| **Odstraněny Teams test notifikace** | `__main__.py` už neposílá na neexistující kanál `tests` při startu/stopu |

---

## Co je nového ve v2026.08.003 (2026-08-17)

| Funkce | Detail |
|---|---|
| **Issue lifecycle auto-close** | Čtyři mechanismy: strop stáří pro event-typy, rekonciliace detektorů (HA, kapacita), periodický auto-recheck a přísnější matchování v `system_detector` (regexy s hranicemi slov + konfigurovatelný ignore-list). Produkce: **47 → 21 aktivních issues** |
| **Reasoning modely v chatu** | Detekce API klíče pro v1 rozhraní; `reasoning_content` streamovaný s příznakem `reasoning`, vykreslovaný do ztlumeného bloku nad odpovědí |
| **Opravy mobilního UI** | Issue karty a modal na mobilu byly nečitelné/oříznuté — sdílené CSS třídy, sekundární akce schovány pod 480 px, `.issue-msg` vyloučen z badge truncation |
| **Smazán mrtvý `scheduler.py`** | Modul nikdo neimportoval; odkazoval na tři neexistující symboly. Dvě reálné opravy (konstanta retence, napojení auto-rechecku) v něm tiše uvízly. Funkční úlohy přesunuty do smyčky `chat_service.py` a nového `issue_lifecycle.py` |
| **Tři plánované úlohy konečně běží** | Hodinový vtip, kontrola DNS, denní AI digest — existovaly, ale plán měly jen v mrtvém modulu |
| **Opravy memory leaků** | Hodinové prořezání `_GEO_CACHE` a GC `user_sessions` nyní běží (byly to jediné úklidové cesty, obě uvízlé v mrtvém scheduleru) |
| **Testy: 1 050 → 1 087** | Nový `test_issue_lifecycle.py` (21 testů); celkem 1 087 |

---

## Co je nového ve v2026.08.001 (2026-08-03)

| Funkce | Detail |
|---|---|
| **Testy: 938 → 1 050** | 112 nových testů pokrývajících knowledge base, infra audit a dependency mapping |
| **80/100 AI roadmap položek** | Nárůst ze 66/100 ve v2026.07 |
| **3 kritické SSH bugy opraveny** | SSH diagnostika + remediace nefungovaly 30. 7. – 1. 8.; zcela vyřešeno |
| **`knowledge.py`** | Runbooky, prevention hinty, tréninkové páry, přenos KB mezi instancemi |
| **`infra_audit.py`** | Detekce config driftu, zombie procesy, expirace certů, post-reboot checklist, kontrola přesnosti dokumentace |
| **`dependencies.py`** | Graf závislostí hostů, výpočet blast-radius, simulace odstavení |
| **`host-setup.md`** | Nový průvodce: příprava monitorovaných hostů pro AI diagnostiku (sentinel user, sudoers, journal group) |

---

## Co je nového ve v2026.07.001 (2026-07-31)

### AI vrstva — 21 nových modulů

| Modul | Co dělá |
|---|---|
| `ai_guard.py` | Obrana proti prompt-injection v obsahu logů, hodinový limit akcí, detekce smyčky |
| `ai_verify.py` | Kontrola halucinací — ověřuje AI tvrzení proti známé infrastruktuře |
| `ai_profiles.py` | Profily kontextového okna dle typu úlohy (triage, hloubková analýza, chat) |
| `ai_runtime.py` | Cache odpovědí, konzistence, token budget, routing modelů |
| `diagnostics.py` | Pevný katalog read-only příkazů — AI vybírá ID příkazů, nikdy raw shell; spustí a interpretuje reálný výstup |
| `fix_verify.py` | Verifikace opravu ~15 min po každém pokusu; selhání se zaznamenají jako anti-vzory |
| `remediation.py` | Stupňovitý žebříček: observe → reload → restart → reboot |
| `remediation_plan.py` | Rollback, kontextové hodnocení rizika, dry-run mód, fronta práce |
| `policy.py` | Vysvětlení blokace, návrhy allowlistu/auto-execute |
| `escalation.py` | Eskalace s kontextem (co bylo zkuseno a proč to selhalo) |
| `correlate.py` | Změnová korelace, kauzální řetězce, cross-host vzory |
| `incident_analysis.py` | Společný jmenovatel, timeline incidentu, detekce kaskád, seřazené hypotézy |
| `trend_detect.py` | Tichá degradace (regrese + r²), detekce chybějících signálů |
| `baseline.py` | Per-host normální profil, sezónnost, audit auth logů |
| `alert_quality.py` | Těžba false-alarmů z historických dat |
| `playbooks.py` | Postupy naučené z manuálních oprav — buduje institucionální paměť |
| `foresight.py` | Kapacitní prognóza, týdenní infrastrukturní výhled |
| `unmatched.py` | Náhodné vzorkování log řádků, které žádný plugin nezachytí |
| `rag_utils.py` | Komprese, hybridní vyhledávání, citace, správa chunků |
| `knowledge.py` | (preview ve v07, stabilní ve v08) |
| `infra_audit.py` | (preview ve v07, stabilní ve v08) |

### Rozsah

- Testy: **317 → 938** (+621 nových testů pokrývajících celou AI vrstvu)
- AI roadmap: **66/100** dokončeno
- Kompletní audit trail každé AI akce
- Všechny AI moduly plně integrovány do údržbové smyčky (`chat_service.py` + `issue_lifecycle.py`)

---

## Co je nového ve v2026.06.024 (oproti v2026.06.005)

### Bezpečnostní hardening

| Funkce | Detail |
|---|---|
| **2FA / TOTP** | Kompletní stack: pyotp (RFC 6238), QR enrollment (Google Authenticator / Authy), dvoukrokový login flow, DB tabulka `user_totp`, admin může 2FA komukoliv deaktivovat |
| **bcrypt hashování hesel** | `web.password_hash: "$2b$12$..."` má prioritu před plaintextem; tlačítko „Hash hesla" v Settings vygeneruje hash; viewer heslo analogicky |
| **CSRF ochrana** | Token v session + SameSite=Strict cookie + globální `fetch` wrapper přidává `X-CSRF-Token` ke všem POST/PUT/DELETE |
| **Brute-force ochrana** | Form login i Basic auth: IP ban po 5 selháních na 300 s; auto-registrace agentů limitována na 10/min per IP |
| **XSS hardening** | Všechny AI odpovědi escapovány přes `html.escape()` před `innerHTML` — obsah logů je pod kontrolou útočníka |
| **SSH hardening** | `ssh_utils.py`: `accept-new` + `UserKnownHostsFile` místo `StrictHostKeyChecking=no`; `ssh-keyscan` při registraci agenta; known_hosts UI (zobrazit / rescan / smazat klíče) |
| **API key scopes** | Jemné: `read:issues`, `write:actions`, `admin:users` — se zpětnou kompatibilitou |
| **Práce se secrets** | `{SECRET:ENV_VAR}` substituce v config.yaml (proměnné po použití smazány z `os.environ`); `/api/config/view` maskuje password/token/secret/api_key jako `***` |
| **Kontrola sessions** | Absolutní 12h timeout (`security.session_max_hours`), refresh role z DB každých 5 min, revokované sessions přežijí restart (DB) |
| **Audit trail** | Tabulka `config_audit` (kdo, kdy, IP, jaké klíče), audit 403/401 přístupů, prohlížeč audit trailu v Settings |
| **SSRF + validace vstupů** | `/api/admin/validate_url` odmítá privátní IP rozsahy; regex validace hostname na všech SSH/ingest endpointech; `int_param()` kontrola mezí na 20+ endpointech |
| **Security self-check** | `/api/admin/security_check` vrací bezpečnostní známku A/B/C/D |

### Notifikace a integrace

| Funkce | Detail |
|---|---|
| **Odchozí kanály** | Pro celou instanci: MS Teams · MQTT · SMTP server. Pro každého uživatele zvlášť (nastaví si sám v UI): Home Assistant přes **webhook automatizaci, bez přístupového tokenu** · e-mail. Filtry per uživatel: kategorie, minimální závažnost, hosty, tiché hodiny, stav po detektorech (zapnuto / jen critical / denní souhrn / vypnuto) — critical projde, pokud u dané položky není výslovně vypnutý |
| **Příchozí webhooky** | `/api/inbound/grafana` (legacy + unified alerting) · `/api/inbound/alertmanager` (Prometheus AM) · `/api/inbound/zabbix` (Media Type flat JSON) |
| **Spolehlivost** | Retry fronta s exponenciálním backoffem (30 s/120 s/300 s, max 3 pokusy); throttling per severity (critical/security/root 15 min, high 1 h, medium/low 4 h) |
| **Granularita** | Per-detektor 🔔 toggle, per-kanál toggle, jméno instance v prefixu všech titulků (`[Instance] CHANNEL alert`) |
| **Gitea issue sync** | Kritické issues automaticky zakládány v Gitea repozitáři (`GITEA_URL/TOKEN/REPO`) |
| **Grafana anotace** | `_send_grafana_annotation()` při critical/security alertu |
| **Prometheus** | `GET /metrics` scrape endpoint + pushgateway export self-metrik Sentinelu |

### Analytika a AI

| Funkce | Detail |
|---|---|
| **Health score per host** | `/api/agents/<hostname>/health_score` — kompozitní 0–100 se známkou A–D |
| **Předpověď issues** | `/api/analytics/forecast` — lineární regrese, výhled 7 dní |
| **SLA & fatigue reporty** | Tabulka resolution-time, alert-fatigue graf, widget flapping issues, změny od posledního přihlášení |
| **AI kapacitní plánování** | `/api/reports/capacity_plan` — telemetrie agregovaná per host, AI vrací karty HOST/PROBLÉM/DOPORUČENÍ/PRIORITA |
| **Auto-clustering** | `/api/analyze/auto_clusters` — seskupení issues dle pluginu/hostu v 30min oknech, AI pojmenuje root cause |
| **AI postmortem** | `/api/issues/<key>/postmortem` — AI generovaný Markdown postmortem incidentu |
| **Auto-severity & duplikáty** | Severity přiřazená LLM, automatická detekce duplikátů |
| **Týdenní digest** | Obsahuje flapping issues a průměrnou dobu řešení |

### Správa flotily agentů

| Funkce | Detail |
|---|---|
| **Batch SSH** | `POST /api/ssh/batch` — paralelní SSH přes ThreadPoolExecutor (10 vláken, max 50 hostů, 15 s per-host timeout), allowlist kontrolován |
| **Per-agent thresholdy** | `check_agent_thresholds()` vynucováno při každém ingest payloadu; quick-buttons CPU > 90 %, RAM > 90 %, Disk > 85 % |
| **HW metriky přes SSH** | síť (`/proc/net/dev`), GPU (nvidia-smi/rocm-smi), SMART (smartctl), UPS (apcaccess/upsc) |
| **CVE scanner** | `apt list --upgradable` / `dnf --security check-update` per agent |
| **Inventář balíčků** | `dpkg-query` / `rpm -qa` s live filtrem v detailu agenta |
| **QR registrace** | Token modal generuje QR `{hostname, token, ingest_url}`; kopírování tokenu jedním klikem; hromadná rotace tokenů (`/api/agents/rotate_all_tokens`) |
| **Okna údržby** | Snooze pravidla per host; detail agenta zobrazuje vlastní okna |
| **Version drift alert** | Issue při registraci agenta s buildem starším 30 dní; délka offline trackována v telemetrii |

### Provoz a spolehlivost

| Funkce | Detail |
|---|---|
| **Health endpointy** | `/healthz` (Kubernetes/UptimeKuma JSON probe, 503 při chybě DB) · přepracovaná veřejná stránka `/status` (auto-refresh 30 s) |
| **Správa konfigurace** | jsonschema validace kritických klíčů · backup/restore s automatickými snapshoty před restore (drží 10) · diff snapshotů endpoint + UI |
| **Hot reload** | SIGHUP reloaduje config **i** watcher patterns **i** pluginy; `/api/admin/log_level` mění log level za běhu |
| **Graceful shutdown** | SIGTERM flushne telemetry buffer + publikuje MQTT `sentinel/status: offline` |
| **Zálohy** | `/api/admin/backup/download` (tar.gz) + `/api/admin/backup/s3` (upload na S3/MinIO) |
| **File Integrity Monitoring** | SHA-256 hash kritických souborů kontrolován každou minutu → security issue při změně |
| **Ansible runner** | `/api/ansible/run` — validovaná cesta playbooku, streamovaný výstup |
| **Syntetické checky** | HTTP health checky (`SYNTHETIC_CHECKS`), heartbeat URL monitoring, expirace SSL certifikátů (< 14 dní → security issue) |
| **Self-monitoring** | Self-metriky RAM/vlákna/fronta/load každou minutu · memory watchdog (RSS > 1,5 GB → warning) · alert na backlog AI fronty · alert na velikost DB · no-agent alert · profilace startu |

### Výkon

- **Issues cache** s TTL 5 s + double-checked `threading.Lock`; invalidace při zápisu
- **Dávkování zápisu telemetrie** (buffer flushovaný periodicky), dashboard sparklines dotaz cachován 5 min
- **Kompozitní DB indexy** (`idx_problems_plugin_ch_ts`, `idx_issue_hist_plugin_ts`, severity + telemetrie)
- **WAL tuning** — `wal_autocheckpoint=200`, `synchronous=NORMAL`, explicitní checkpoint po prune; VACUUM po > 10 k smazaných řádcích; 90denní retence historie issues
- **HTTP cachování** — ETag + `max-age` + 304 conditional GET pro statiku; `defer` + `preload` načítání skriptů; gzip
- **SocketIO backpressure** — omezená fronta na frontend (500, drop-oldest); dedup WS zpráv v 1s okně
- **Virtual scroll** — issues stránkované po 50 s tlačítkem „Načíst více"

### UI / UX

- Tab **Runbooks** v Tools s CRUD + runbook modalem
- **Moderní interaktivní grafy** — min/max/avg badge, přerušovaná průměrová linie, bohaté tooltipy (dashboard trend, donut s celkovým počtem uprostřed, alert timeline, agent sparklines)
- **Fullscreen overlay issue**, inline komentáře, barevné štítky, drag & drop záložky, mobilní swipe (vpravo = acknowledge, vlevo = delete)
- **Kopie issue jako Markdown**, hromadný CSV export (`Alt+E`), hromadný acknowledge (`Alt+A`), export chatu do Markdownu
- **Přístupnost** — ARIA `role="dialog"`, `aria-modal`, `aria-labelledby` na všech modalech, Escape pro zavření
- **DB management panel** v Settings — velikost, počty záznamů, tlačítka „Prune nyní" a „Agregovat telemetrii"
- **Chat** — kontextové chips s navrženými dotazy, LIVE tag (obohacuje prompt o kontext aktivních issues), Markdown rendering
- **Časová zóna** — `DISPLAY_TZ`, `/api/timezone/info`, `/api/timezone/convert`

### Inženýrská kvalita

- **1 294 automatizovaných testů** (v2026.11.014) — route, security, integrační, AI vrstva, issue lifecycle, benchmark
- **CI pipeline** — Gitea Actions (`pytest` + `node --check` + `make build`), `pre-push` git hook, `make ci`
- **Linting** — ruff (Python), ESLint s `no-redeclare=error` (JS), pinované `requirements.txt`
- **Refaktoring** — `notifier.py` (všechny odchozí kanály), `issue_lifecycle.py` (auto-zavírání issues) a `ssh_utils.py` extrahovány z `chat_service.py`; maintenance smyčka integrována přímo v `chat_service.py`
- **CONTRIBUTING.md** — diagram architektury, vývojový workflow, bezpečnostní pravidla

---

## Přehled funkcí

| Oblast | Schopnosti |
|---|---|
| **AI inference** | Hailo-10H NPU (hailo-ollama) · CPU Ollama · external API · runtime přepínání modelu |
| **RAG znalostní báze** | ChromaDB + nomic-embed-text · BM25 TF×IDF fallback · vlastní upload (.md/.txt/.pdf/.docx/.csv) · reindex jedním klikem |
| **AI bezpečnost** | Obrana proti prompt-injection · hodinový limit akcí · detekce smyčky · kontrola halucinací · audit trail (`ai_guard.py`, `ai_verify.py`) |
| **AI diagnostika** | Pevný read-only katalog příkazů — AI vybírá ID, nikdy raw shell; spustí a interpretuje reálný výstup (`diagnostics.py`) |
| **AI verifikace** | Kontrola opravy ~15 min po každé remediaci; selhání se ukládají jako anti-vzory (`fix_verify.py`) |
| **AI remediace** | Stupňovitý žebříček: observe → reload → restart → reboot · rollback · dry-run · hodnocení rizika (`remediation.py`, `remediation_plan.py`) |
| **AI korelace** | Kauzální řetězce · změnová korelace · cross-host vzory · detekce kaskád · timelines incidentů · seřazené hypotézy (`correlate.py`, `incident_analysis.py`) |
| **AI baselining** | Per-host normální profil · sezónnost · tichá degradace (regrese + r²) · chybějící signály (`baseline.py`, `trend_detect.py`) |
| **AI prognózy** | Kapacitní prognóza · týdenní výhled · těžba false-alarmů · vzorkování nezachycených logů (`foresight.py`, `alert_quality.py`, `unmatched.py`) |
| **Znalostní báze** | Runbooky · prevention hinty · tréninkové páry · přenos KB mezi instancemi (`knowledge.py`) |
| **Infra audit** | Config drift · zombie procesy · expirace certů · post-reboot checklist · blast-radius závislostí (`infra_audit.py`, `dependencies.py`) |
| **Hybridní telemetrie** | Pull (inotify logy) + Push (agenti přes Bearer token) · více IP adres na agenta · tracking verze agenta (SHA) · version drift badge v detailu agenta |
| **Autofix** | AI navrhne opravu → admin Schválit/Zamítnout → SSH exec na mgmt nodu · allowlist příkazů · autonomní exec |
| **Prediktivní analytika** | TTC (Time-To-Critical) pro disky · Mann-Kendall trend test · předpověď lineární regresí · kapacitní plánování |
| **Bezpečnostní profiler** | Brute-force, sudo abuse, CVE scan, neoprávněné porty, honeypot, FIM, expirace SSL |
| **Notifikace** | Instance: Teams + MQTT · per uživatel: Home Assistant (webhook) + e-mail · 3 příchozí webhooky · retry fronta · throttle per severity · seskupování nárazů · denní souhrn |
| **Prometheus** | `GET /metrics` scrape + pushgateway export; auth přes scrape_token |
| **Dashboard** | Stat karty · interaktivní min/max/avg grafy · trend chart · donut · health trend · flapping widget · live hodiny |
| **Autentizace** | viewer / admin / superadmin · LDAP (lldap + OpenLDAP) · **2FA/TOTP** · **bcrypt** · rate-limit + IP ban · **CSRF** |
| **Workflow issues** | `active` → `acknowledged` → `validating` → `resolved` · eskalační pravidla · 2-úrovňové seskupení CLUSTER→DETEKTOR |
| **Auto-remediace** | Jednorázová SSH oprava · allowed_commands s `auto_execute` · AUTOFAIL issues · SSH jump host (ProxyJump) · Ansible runner |
| **Plugin hot-reload** | `POST /api/plugins/reload` · SIGHUP plný reload · Pattern Editor s regex testerem + AI návrhy patternů |
| **Telemetrie** | Detekce anomálií (3σ) · pevné thresholdy · per-agent thresholdy · InfluxDB export · heatmap · health score historie |
| **Topologie** | Mapa topologie agentů · graf závislostí pluginů · SNMP CDP/LLDP · Canvas force-directed graf |
| **SSH akce** | Jump host (ProxyJump) · SSH modal (admin+) · streaming výstup (SSE) · **batch SSH** · správa known_hosts |
| **API dokumentace** | `GET /api/docs` — Swagger UI · `GET /api/openapi.json` — OpenAPI 3.0 spec |
| **Hailo TUI** | `hailo_models.py` — Unicode TUI správce modelů: htop-style CPU/Mem bary, RX/TX, NPU arch+FW, TPS benchmark graf |
| **UI i18n** | Čeština (výchozí) · angličtina toggle · `localStorage` persistence · konfigurace časové zóny |
| **Bezpečnost** | Symlink containment · limit uploadů (5 MB) · secure_filename · timing-safe ověření tokenů · CSP hlavičky · maskování secrets · SSRF guard |

---

## Architektura

```
  Log soubory ──inotify──▶ watcher.py ──▶ plugins[] ──▶ api.report_problem()
  Vzdálení agenti ──POST──▶ /api/v1/agent/ingest            │
  Grafana/AM/Zabbix ──POST──▶ /api/inbound/*                │
                                                            ▼
                                                   state.py (SQLite WAL)
                                                            │
                         ┌──────────────────────────────────┤
                         ▼                                  ▼
               ollama_service.py                   Flask + SocketIO :5050
               (AI worker pool)                    (chat_service.py + routes/)
                         │                                  │
         ┌───────────────┼───────────────┐         ┌────────┴────────┐
         ▼               ▼               ▼         ▼                 ▼
  hailo-ollama      Ollama CPU      external   issue_lifecycle   notifier.py
  (NPU :8000)       (:11434)        API        + maintenance    (Teams/MQTT/uživ.)
```

### Hlavní moduly

| Soubor | Zodpovědnost |
|---|---|
| `chat_service.py` | Flask/SocketIO app factory, RBAC, WebSocket |
| `auth.py` | Autentizace, LDAP, 2FA/TOTP, bcrypt, sessions, ověření API klíčů |
| `state.py` (`state_base/issues/agents`) | SQLite WAL orchestrace — issues, telemetrie, agenti |
| `watcher.py` | inotify filesystem eventy, hot config reload, FIM |
| `plugin_manager.py` | Dynamické načítání pluginů, routing patternů, hot-reload |
| `ollama_service.py` | AI worker thread pool, přepínání modelů |
| `rag.py` | ChromaDB, nomic-embed-text, BM25 fallback |
| `actions.py` | Lifecycle autofixu — create, approve, reject, SSH exec |
| `notifier.py` | Všechny odchozí notifikace + retry fronta + throttling |
| `issue_lifecycle.py` | Auto-zavírání issues: strop stáří, rekonciliace detektorů, periodický auto-recheck |
| `ssh_utils.py` | Centrální SSH bezpečnost — `build_ssh_cmd()`, sken host klíčů |
| `analytics.py` | TTC, Mann-Kendall, Z-Score, health score, forecast |
| `topology.py` | Topologie agentů, SNMP CDP/LLDP |
| `routes/` | Flask Blueprints: main, issues, agents, actions, system, export, integrations, chat |

### AI vrstva (v2026.07+)

| Soubor | Zodpovědnost |
|---|---|
| `ai_guard.py` | Obrana proti prompt-injection, limit akcí, detekce smyčky |
| `ai_verify.py` | Kontrola halucinací proti známé infrastruktuře |
| `ai_profiles.py` | Profily kontextového okna dle typu úlohy |
| `ai_runtime.py` | Cache odpovědí, konzistence, token budget, routing modelů |
| `diagnostics.py` | Pevný katalog read-only příkazů — AI vybírá ID, nikdy raw shell |
| `fix_verify.py` | Verifikace opravy po remediaci; selhání se ukládají jako anti-vzory |
| `remediation.py` | Stupňovitý žebříček remediace s rollbackem |
| `remediation_plan.py` | Hodnocení rizika, dry-run, fronta práce |
| `policy.py` | Vysvětlení blokace, návrhy allowlistu/auto-execute |
| `escalation.py` | Eskalace s kontextem předchozích pokusů |
| `correlate.py` | Změnová korelace, kauzální řetězce, cross-host vzory |
| `incident_analysis.py` | Timeline, detekce kaskád, seřazené hypotézy |
| `trend_detect.py` | Tichá degradace, chybějící signály |
| `baseline.py` | Per-host normální profil, sezónnost, audit auth logů |
| `alert_quality.py` | Těžba false-alarmů z historických dat |
| `playbooks.py` | Postupy naučené z manuálních oprav |
| `foresight.py` | Kapacitní prognóza, týdenní výhled |
| `unmatched.py` | Vzorkování nezachycených log řádků |
| `rag_utils.py` | Komprese, hybridní vyhledávání, citace, správa chunků |
| `knowledge.py` | Runbooky, prevention hinty, přenos KB |
| `infra_audit.py` | Config drift, zombie procesy, certifikáty, post-reboot check |
| `dependencies.py` | Graf závislostí hostů, blast-radius, simulace odstavení |

---

## Datové toky

### A. Ingest & detekce

1. Log řádek zapsán do `/var/log/sentinel/logs/` → inotify event
2. `watcher.py` čte nové řádky přes `mmap`
3. `PluginManager` routuje řádky na odpovídající detektory dle masky souboru
4. Detektor generuje unikátní klíč (např. `DISK_FULL|server01|/data`)
5. Stav zapsán do tabulky `problems` → task vložen do `task_queue`
6. Push cesta: agenti POSTují `/api/v1/agent/ingest` (nebo `/api/v1/ingest/bulk` pro dávky); pole `metrics` se kontroluje proti per-agent thresholdům

### B. AI inference + RAG

1. AI worker vyzvedne task z `task_queue`
2. Načte prompt šablonu dle kanálu (security, clusters, infra, root, icinga)
3. RAG: ChromaDB dotaz → relevantní kontext vložen do system promptu
4. Prompt odeslán do Ollama (NPU/CPU/external)
5. Pokud odpověď obsahuje remediation skript → `actions.py` vytvoří `pending` akci

### C. Zpětnovazební smyčka remediace

1. `actions.py` vytvoří DB záznam s navrženým SSH příkazem
2. Frontend dostane WebSocket event `new_action`
3. Admin s rolí `admin` nebo `superadmin` klikne Schválit nebo Zamítnout
4. Při schválení: SSH připojení na management node → vykonání příkazu (allowlist pre-validován)
5. STDOUT/STDERR zalogován → incident přechází do stavu `validating`

### D. Notifikační pipeline

1. Issue uloženo → `notifier.notify()` — jediná cesta odesílání: Teams (kategorie z `notify_channels`), pak osobní cíle všech uživatelů, jejichž filtry sedí
2. Pro každého uživatele: viditelnost (ROOT jen `superadmin`), kategorie, stav detektoru, minimální závažnost, tiché hodiny a filtr hostů — critical projde, pokud není výslovně vypnutý
3. Aplikuje se throttle per severity (critical 15 min … low 4 h)
4. Selhání jdou do retry fronty (backoff 30 s → 120 s → 300 s)
5. Nárazy se seskupují pro každý osobní cíl (okno 2 minuty); položky v *denním souhrnu* odejdou jednou denně v `notify_digest_hour`

---

## Workflow issues

```
  detekováno ──▶  active  ──▶  acknowledged (tlačítko ✓✓)
                    │                │
                    │           validating ──▶ resolved
                    │
                    └──▶ (auto-resolved detektorem nebo expiry pravidlem)
```

**Eskalační pravidla:** Pokud issue zůstane `active` nebo `acknowledged` déle než N hodin bez vyřešení, severity se automaticky zvýší na další úroveň.

Kritické issues lze zrcadlit do **Gitea**.

---

## Instalace

```bash
git clone <repo> /opt/Sentinel
sudo bash /opt/Sentinel/install.sh        # Debian/Ubuntu/RHEL/Rocky/Pi OS
sudo python3 /opt/Sentinel/sentinel_init.py   # interaktivní konfigurační wizard
sudo systemctl enable --now sentinel
```

Setup wizard odmítá výchozí hesla, generuje systemd unit s `WatchdogSec=900` a WAL-checkpoint `ExecStartPre` a vytváří `/var/lib/sentinel`.

### Klíčová konfigurace (config.yaml)

```yaml
web:
  port: 5050
  password_hash: "$2b$12$..."      # bcrypt — má prioritu před plaintext `password`

security:
  login_max_attempts: 5
  login_ban_time: 300
  session_max_hours: 12

ollama:
  url: "http://localhost:11434"
  model: "llama3.2"
  workers: 3

hailo_ollama:
  enabled: false
  url: "http://localhost:8000"

ldap:
  enabled: false
  host: "ldaps://ldap.example.com"
  base_dn: "dc=example,dc=com"

prometheus:
  enabled: true
  scrape_token: "{SECRET:PROM_TOKEN}"   # substituce z env proměnné

telemetry_alerts:
  cpu_critical: 95
  disk_critical: 95
  temp_critical: 85

fim:
  enabled: true
  paths: [/etc/passwd, /etc/shadow, /etc/ssh/sshd_config]

host_cluster_rules:
  - pattern: node1
    cluster: COMPUTE
  - pattern: storage
    cluster: STORAGE
default_cluster: INFRA
```

---

## Požadavky

- Python 3.13+ · Flask · Flask-SocketIO · ChromaDB · paho-mqtt
- `pyotp` (2FA) · `qrcode` + `pillow` (QR enrollment) · `bcrypt` · `jsonschema`
- Ollama s `nomic-embed-text` (pro embeddingy)
- **Volitelně:** Hailo AI HAT 2+ s hailo-ollama 5.3.0 pro NPU inferenci

---

## Ekosystém komponent

| Komponenta | Popis | Port |
|---|---|---|
| **Sentinel** | Centrální server (tato dokumentace) | 5050 |
| **sentinel-agent** | Push agent na každém monitorovaném nodu | — |
| **sentinel-overhealth** | SSH pull orchestrátor (cron) | — |
| **sentinel-plugins** | 11 detektorových pluginů | — |
| **sentinel-alert** | Standalone síťový bezpečnostní dashboard (vč. MikroTik + PiHole) | 5056 |
| **sentinel-hw** | Fyzický RPi robot | 5055 |
| **sentinel-app** | Android mobilní klient | — |
| **sentinel-console** | TUI terminálový klient | — |
