# Automatická reakce

Sentinel umí na nález zareagovat sám: posbírat důkazy, zablokovat útočníka, uzamknout podezřelý účet, ukončit zakázaný proces nebo doinstalovat aktualizace. **Ve výchozím stavu se nic z toho neprovádí** — vše jen vyhodnotí a zapíše, co by se stalo. Tahle stránka vysvětluje, co která reakce dělá, jak se zapíná a jaké má pojistky.

## K čemu je

Reakce jsou dvojího druhu: některé běží **v agentovi přímo na stroji**, jiné **v Sentinelu na serveru**.

| Reakce | Kde běží | Co udělá | Výchozí stav |
|---|---|---|---|
| [Sběr důkazů](#sber-dukazu) | agent | při změně SSH klíčů nebo cronu přiloží k nálezu, kdo byl přihlášen, co běželo a jak soubor vypadá | zapnuto (jen čte) |
| [Kompromitovaný účet](#playbook-kompromitovany-ucet) | agent | zablokuje adresy, uzamkne shell, ukončí procesy účtu | nastavení chybí = nic; s nastavením `dry_run` |
| [Zakázané AI procesy](#playbook-ai-procesy) | agent | ukončí běžící AI nástroje a lokální modely | vypnuto; po zapnutí `dry_run` |
| [Autonomie: aktualizace](#autonomie-serveru) | Sentinel | na hlášení o bezpečnostních aktualizacích aktualizuje balíčky na stroji | vypnuto |
| [Autonomie: opravy](#autonomie-serveru) | Sentinel | restart spadlé služby, `mount -a` | vypnuto |
| [AI návrhy oprav](#ai-navrhy-oprav) | Sentinel | navrhne příkaz, **provede ho až člověk** | zapnuto (jen návrhy) |

!!! warning "Zapínejte postupně"
    Každou reakci nejdřív nechte běžet v režimu nanečisto a podívejte se, jak často a na koho by zasáhla. Teprve pak přepněte na ostrý běh.

## Jak funguje

### Reakce v agentovi

```mermaid
flowchart LR
    N["Nález<br/>(změna klíčů, eskalace)"] --> D["Sběr důkazů<br/>(jen čtení)"]
    D --> L{"Strop zásahů<br/>za hodinu?"}
    L -->|vyčerpán| Z["jen zápis"]
    L -->|volno| P["Plán<br/>(spouštěč, chráněné účty)"]
    P --> M{"Režim<br/>execute?"}
    M -->|ne| Z
    M -->|ano| X["Zásah<br/>+ odemykací skript"]
    X --> S["Hlášení<br/>do Sentinelu"]
    Z --> S
```

1. **Nález.** Kontrola podezřelé aktivity (`security.monitor_suspicious`) zjistí změnu v `authorized_keys`, nebo se najde některý z přestupků `escalation:*` uvedených v playbooku. Změna cronu se jen hlásí.
2. **Důkazy.** Agent hned posbírá, co za pár minut zmizí — kdo je přihlášen, procesy, spojení, poslední přihlášení, obsah souboru. Nic nemění.
3. **Strop.** Pokud byl vyčerpán limit zásahů za hodinu, plán se nesestaví a jen se zapíše důvod.
4. **Plán.** Agent sestaví, co by udělal. Účet chráněný pojistkami (seznam, nízké UID, chráněný stroj) se vynechá. Plánování nic nespouští.
5. **Brána.** Jediné místo, které mění stav. Bez režimu `execute` neprovede nic.
6. **Hlášení.** Plán, výsledek a důkazy jdou s nálezem do Sentinelu. Ten provedený zásah — i odmítnutý plán — zapíše do trvalé bezpečnostní historie.

!!! tip "Proč v agentovi, a ne ze serveru přes SSH"
    Agent na stroji už je, k zásahu nepotřebuje žádné přihlašovací údaje a funguje i ve chvíli, kdy server na stroj nedosáhne. Právě tehdy na reakci záleží nejvíc.

### Režimy

Režim se nastavuje klíčem `mode` — globálně, nebo zvlášť pro každý playbook (playbook má přednost). Zamykání účtů je přísnější: obecný `mode` ho nezapne, viz [playbook](#playbook-kompromitovany-ucet).

| Režim | Co se stane |
|---|---|
| `log_only` | nic se neprovede, jen zapíše |
| `dry_run` | **výchozí**. Nic se neprovede; nález nese, co by se bylo stalo |
| `propose` | nic se neprovede (chová se jako `dry_run`) |
| `execute` | zásah se skutečně provede |

Neznámá hodnota (třeba překlep) se bere jako `dry_run` — chyba v configu nesmí nic spustit.

### Čekání na správce

Některé detekce jsou jisté (háček rootkitu), jiné jen podezřelé (změněný `authorized_keys` může být práce správce). V režimu
`execute` agent normálně jedná hned. S `response.approval.mode: require` plán sestaví jako vždy, ale **nespustí ho**: odejde
do Sentinelu jako návrh a správce ho schválí nebo zamítne v okně *Bezpečnost → Reakce čekající na schválení* (na stroji
je o tom nález). Po schválení agent při dalším hlášení spustí plán, který si sám navrhl, přes všechny své obvyklé kontroly
(chráněné adresy, `never_lock`, přepínač pozastavení).

```yaml
response:
  approval:
    mode: require                 # auto (výchozí: jako dřív) | require
    immediate_triggers: []        # jisté detekce, které nečekají, např. ["persistence:authorized_keys"]
    max_age_hours: 24             # starší schválení se nespustí; zamítnutý plán se po tuto dobu nenavrhuje znovu
```

- Schválení **neposílá agentovi plán**: jen pojmenuje návrh. Požadavek na server tedy nikdy nepřiměje agenta spustit něco, co sám neplánoval.
- Bez serveru se nic nespustí: proti Sentinelu starším než 2026.12.120 reakce, která potřebuje schválení, čeká a nález to říká.
- **Bany za neúspěšná přihlášení nikdy nečekají** a hodinové `limits` pro ně neplatí; mají volitelný vlastní strop
  `playbooks.auth_failures_ban.max_per_hour`.
- **Root pomocník ověřuje schválený zámek účtu** (agent 2026.12.114, Sentinel 2026.12.181), jakmile je nainstalovaný
  veřejný klíč serveru: zkopírujte `approval_signing.pub` z datového adresáře serveru na stroj do
  `/etc/sentinel/approval.pub` (vlastník root, práva 0644). Bez něj se pomocník spoléhá na agenta a hlásí to nález
  `agent_approval_key`; s ním se nepodepsané nebo prošlé schválení odmítne. Stejně se ověřuje ukončení AI sezení
  (`ai_processes`; agent 2026.12.116, Sentinel 2026.12.184). Podpis jmenuje jeden účet: návrh s procesy více účtů se
  nepodepíše, takže se s nainstalovaným klíčem neprovede.
- Schvalovat a zamítat smí správce; rozhodnutí je konečné, druhé kliknutí nic nemění. Nerozhodnuté návrhy po 48 hodinách vyprší.

## Sběr důkazů

Nález sám říká jen „něco se změnilo“. Rozhodnout, jestli šlo o legitimní změnu, pomohou údaje z té chvíle. Agent je sbírá u nálezu změny SSH klíčů a cronu.

| Položka | Co obsahuje |
|---|---|
| `files` | obsah změněných souborů (nejvýš 5) — u `authorized_keys` jde o veřejné klíče, takže je vidět, **který** klíč přibyl |
| `processes` | procesy dotčeného účtu (`ps`) |
| `connections` | otevřená TCP spojení (`ss -tnp`) |
| `logins` | posledních 20 přihlášení (`last`) |
| `crontab` | crontab účtu |

```yaml
checks:
  security:
    monitor_suspicious: true      # bez toho se změny klíčů a cronu nesledují
    evidence:
      enabled: true               # výchozí true
      collect: [files, processes, connections, logins, crontab]
```

Sběr používá jen čtecí příkazy a jeho chyba nikdy neshodí hlášení nálezu. Veškerý text projde redakcí tajemství a je oříznutý (40 řádků, 4 000 znaků na položku) — čím méně textu opustí stroj, tím menší riziko úniku.

## Playbook: kompromitovaný účet

Spouští se **jen silnými signály**: změnou `authorized_keys` (`persistence:authorized_keys`) a přestupky `escalation:*` (`sudo_denied`, `reverse_shell`, `exploit`, `suid`, `new_uid0`, `authorized_keys`). Crontab nikdy nikoho nezamkne. Kdyby se spouštěl na každé podezření, zamykal by uživatele i při běžných událostech.

Nic se nezamkne, dokud nejsou **obě** věci nastavené přímo na playbooku: vlastní `mode: execute` a spouštěč uvedený v `live_triggers`.

| Krok | Co udělá |
|---|---|
| `ban_source_ips` | zablokuje přes fail2ban adresy, ze kterých je účet **právě** přihlášen |
| `lock_shell` | připojí do `~/.bashrc` a `~/.bash_profile` hlášku a `exit 1` (původní soubory zazálohuje) |
| `kill_user_processes` | ukončí **všechny** procesy účtu (`pkill -9 -u`) |

!!! warning "`lock_shell` zastaví jen interaktivní přihlášení do bashe"
    Příkaz přes ssh (kde `.bashrc` u neinteraktivního shellu skončí předčasně), `bash --norc`, jiný shell a SFTP fungují dál a klíče, heslo i crontab zůstávají, jak jsou. Chcete-li účet opravdu odstavit, použijte `usermod --expiredate 1 <účet>` (vrácení: `usermod --expiredate "" <účet>`).

### Konfigurace

```yaml
checks:
  security:
    monitor_suspicious: true
    auto_response:
      mode: dry_run                 # log_only | dry_run | propose | execute

      limits:
        max_per_host_per_hour: 3
        max_total_per_hour: 10

      never_lock:
        uid_below: 1000             # systémové účty se nezamykají
        users: [backup, "svc-*"]    # NUTNÉ vyplnit před execute; jména nebo zástupné znaky
        hosts: ['mgmt-*']           # stroje, kde se nezamyká nikdy

      undo_dir: /var/lib/sentinel   # odemykací skripty agenta běžícího jako root; s root pomocníkem jsou v /var/lib/sentinel-agent-root

      fail2ban_jails: [ssh-remote, ssh-local]   # výchozí: všechny jaily s "ssh" v názvu
      protected_networks: [192.0.2.0/24]        # adresy, které se nikdy nezablokují

      playbooks:
        compromised_account:
          mode: dry_run             # vlastní: obecný režim zamykání účtů nezapne
          triggers:
            - "persistence:authorized_keys"
            - "escalation:reverse_shell"
          live_triggers: []         # žádný spouštěč nikoho nezamkne, dokud není i tady
          steps: [ban_source_ips, lock_shell, kill_user_processes]
          message: |
            Účet byl uzamčen kvůli podezřelému chování.
            Kontaktujte prosím správce systému.
```

Bez sekce `auto_response` se plán vůbec nesestavuje (důkazy se sbírají dál). Kroky, které v `steps` nejsou, se neprovedou.

### Do kterých jailů se blokuje

1. `fail2ban_jails` (seznam), pokud je nastaven;
2. jinak `fail2ban_jail` (jeden jail, starší klíč);
3. jinak **všechny jaily fail2ban, které mají v názvu `ssh`**.

Neexistující jail se nahlásí jako chyba kroku, ne jako tichý úspěch. Pokud jail volá akci, která nedoběhne (cílová služba je nedostupná), agent ověří, že adresa v jailu je, a hlásí úspěch s varováním.

!!! tip "Vlastní obálka"
    Existuje-li na stroji `/usr/local/sbin/sentinel-f2b`, agent blokuje přes ni (`sentinel-f2b ban <jail> <IP>`) místo přímého `fail2ban-client`. Obálka může mít vlastní ochrany; návratový kód `3` znamená „záměrně jsem nic neudělal“ a nebere se jako chyba.

### Pojistky a proč existují

| Pojistka | Proč |
|---|---|
| výchozí `dry_run` | nic se nespustí, dokud to správce vědomě nezapne |
| prázdné `never_lock.users` **odmítne `execute`** | zamknutí služebního účtu by oslepilo monitoring přesně ve chvíli incidentu |
| účet s UID pod `uid_below` nebo bez záznamu v `passwd` se nezamyká | když nevíme, co je to za účet, nesaháme na něj |
| strop zásahů za hodinu přežije restart agenta | nedá se obejít smyčkou restartů |
| nikdy se neblokuje loopback, link-local, adresa samotného stroje, `protected_networks`, rozsah (CIDR) | zablokovat sám sebe nebo správu je horší než nezablokovat útočníka |
| zámek nesleduje symlinky, kontroluje vlastníka souboru, odmítá hardlinky a bez zálohy nezamyká | uživatel by jinak mohl agenta (root) přimět zapsat do cizího souboru |
| hláška je v configu | kontakt patří nasazení, ne kódu |

### Co zvážit předem

- **Zámek nevyprší sám.** Planý nález drží uživatele uzamčeného, dokud někdo nespustí odemykací skript.
- **Ukončí se i dávkové úlohy.** Na sdíleném stroji to může znamenat ztrátu hodin práce.
- **Zablokování adresy může zasáhnout i jiné**, pokud uživatel chodí přes NAT.
- **Když účet není přihlášen, nezablokuje se nic** a zbylé kroky se přesto provedou.
- **Zásah platí jen na tom jednom stroji.** Klíč podstrčený do sdíleného domovského adresáře funguje na všech strojích, které ho připojují.

### Vrácení zásahu

```mermaid
sequenceDiagram
    participant U as Uživatel
    participant A as Správce
    participant S as Sentinel
    participant H as Stroj
    U->>A: nemůžu se přihlásit
    A->>S: nález v Security + důkazy
    A->>A: byla změna legitimní?
    A->>H: /var/lib/sentinel-agent-root/unlock-<účet>-<čas>.sh
    A->>H: fail2ban-client unban <IP>
    A->>S: potvrdit / vyřešit nález
```

1. **Najděte zásah.** V Sentinelu: **Bezpečnost → Audit a forenzní analýza** (provedené i odmítnuté zásahy), nebo nález v seznamu Security s přiloženými důkazy. Na serveru je každý provedený zásah v `/var/log/sentinel-commander/security.log` (událost `auto_response`) — se spouštěčem, účtem, kroky a cestou k odemykacímu skriptu. Tato historie přežije i smazání nálezu.
2. **Rozhodněte, jestli byla změna legitimní.** Pozná uživatel přidaný klíč? Přihlašoval se z obvyklé adresy?
3. **Odemkněte** na dotčeném stroji skriptem `unlock-<účet>-<čas>.sh` z `/var/lib/sentinel-agent-root` (cesta je v záznamu zásahu). Vrátí původní shellové soubory ze zálohy; chybí-li záloha, řekne to a soubor nechá být.
4. **Odblokujte adresy zvlášť** (`fail2ban-client unban <IP>`) — skript to záměrně nedělá. Ukončené procesy se nevrátí.
5. Pokud šlo o planý poplach u služebního účtu, přidejte ho do `never_lock.users` a pošlete agentovi SIGHUP.

!!! warning "Odemčení samo nic neřeší"
    Pokud byl účet opravdu kompromitovaný a vy ho jen odemknete, útočník si přístup zachová. Nejdřív ověřte změnu podle důkazů. Podrobný postup je v `UNLOCK.md` v repozitáři agenta.

## Playbook: blokování zdrojů útoku hrubou silou

Zdroje, které se stále neúspěšně přihlašují, se zabanují do fail2ban jailů stroje (stejné jaily a pojistky jako
u playbooku kompromitovaného účtu), aniž by se čekalo na kompromitaci účtu. **Vypnuto, dokud se nenastaví.**

```yaml
checks:
  security:
    auth_failures:
      enabled: true               # neúspěšná přihlášení se počítají podle zdrojové adresy
    auto_response:
      playbooks:
        auth_failures_ban:
          mode: dry_run           # dry_run (jen žurnál řekne, co by se zabanovalo) nebo execute
          threshold: 100          # neúspěšných přihlášení z JEDNÉ adresy za auth_failures.window_minutes
          max_per_cycle: 20       # nejvýš tolik nových banů za jeden průchod
```

* Spojení, které se nakonec přihlásilo, se nepočítá (klient zkoušející nejdřív několik klíčů).
* **Ban potřebuje žurnál** (agent 2026.12.116). Do banu se počítají jen záznamy, které journald sám označí jako zapsané `sshd` běžícím pod rootem; do log souboru může zapsat každý místní uživatel. Na strojích, kde je zdrojem log soubor (jen rsyslog, nebo mlčící žurnál s `log_path`), se neúspěšná přihlášení dál hlásí, ale **žádná adresa se automaticky nezabanuje**.
* Nikdy se neblokuje: adresy samotného stroje, brána, DNS servery, server Sentinelu a vše z
  `auto_response.protected_networks`. Důvod se zapíše do žurnálu.
* Jak dlouho ban trvá, určuje `bantime` jailu; agent adresu jen přidá. V `dry_run` a když je na serveru zapnuté
  `pause_reactions`, se nebanuje nic.
* Zdroj, kterému ban vypršel a dál selhává, se zablokuje znovu (agent 2026.12.117; dřív se 24 hodin přeskakoval).
* Na rozdíl od playbooku účtu **nepotřebuje** `never_lock.users`: na žádný účet nesahá.

Co uvidíte ve Sentinelu: **kritický** nález *Zablokované zdroje útoku* (seznam Bezpečnost) se jmény adres
zabanovaných za posledních 24 hodin. Nález se **nikdy sám nezavře**. Když 24 hodin nevznikl nový ban, agent ohlásí
OK, nález se jen označí jako už neviditelný a zůstane, dokud ho člověk nevyřeší. Platí to i pro 48hodinové hodiny
zastaralých nálezů a pro automatické ověření. Když se ban nepovede, objeví se samostatné varování *Selhalo
zablokování zdroje* se jmény adres.

## Playbook: AI procesy

Pro stroje, kde je spouštění AI nástrojů zakázané. Navazuje na kontrolu AI sezení (`checks.ai.monitor_sessions`) — bez ní nemá co ukončit.

| Kategorie | Co sem patří | Ukončuje se |
|---|---|---|
| `cli` | AI asistenti v příkazové řádce | ano |
| `runtime` | lokální běhová prostředí modelů (např. Ollama, vLLM) | ano |
| `mcp` | MCP servery | ano |
| `api` | procesy poznané jen podle spojení na API poskytovatele | **nikdy** (největší riziko omylu) |

Od agenta 2026.12.116 se AI proces pozná podle programu (název procesu, spustitelný soubor, `argv[0]`, skript nebo modul interpretu, jar u `java -jar`, balíček u `npx`/`uvx`), ne podle libovolného argumentu: čtení logu, v jehož cestě je jméno nástroje, AI sezení není.

```yaml
checks:
  ai:
    monitor_sessions: true
    allowed_tools: []               # nástroje, které se neukončují

response:                           # pozor: kořenová sekce, ne checks.security
  playbooks:
    ai_processes:
      enabled: true
      mode: dry_run                 # vlastní režim, nezávislý na zamykání účtů
      categories: [cli, runtime, mcp]
      grace_seconds: 5              # po SIGTERM čekat, pak SIGKILL
      notify_user: true             # vypsat uživateli do terminálu, co se stalo
      support_contact: helpdesk@example.com
```

Jak to probíhá v režimu `execute`:

1. Agent ověří, že PID patří pořád témuž procesu (čas startu) — jinak ho neukončí.
2. Pošle `SIGTERM`, počká `grace_seconds`, teprve pak `SIGKILL`.
3. Uživateli vypíše na jeho vlastní terminál anglické upozornění s kontaktem z `support_contact`.
4. Do Sentinelu jde nález `agent_ai_response` (WARNING). V `dry_run` nález říká, co **by** se ukončilo; v `log_only` přijde jako OK.

!!! warning "Ukončí se opravdu všechno"
    Ukončují se všechna nalezená sezení ve vybraných kategoriích, **včetně sezení správce**. Proces PID 1 a agent sám se neukončí nikdy. Běhové prostředí spuštěné jako služba s `Restart=always` se vrátí — playbook službu nezastavuje, to je provozní rozhodnutí.

Tento playbook nevyžaduje `never_lock.users` — ten se týká jen zamykání účtů.

## Autonomie serveru

Sentinel sám zasáhne na základě nálezu a **každý zásah oznámí** v kategorii notifikací **Autonomie**. Bez `autonomy.enabled: true` se nic autonomně nespouští a nabídka **Automatizace a AI → Autonomie** není vidět.

```mermaid
sequenceDiagram
    participant A as Agent
    participant S as Sentinel
    participant H as Stroj
    A->>S: bezpečnostní aktualizace čekají
    S->>S: do dávky (čeká batch_delay_s)
    S->>H: SSH: sudo sentinel-update
    H-->>S: SENTINEL_UPDATE status=ok upgraded=12 reboot=no
    S->>S: zápis do historie Autonomie
    S-->>S: jedna souhrnná notifikace za dávku
```

Autonomie vychází jen z nálezů vlastních detektorů Sentinelu (aktualizace také ze skenů agentů). Nález z webhooku, syslogu, zprávy agenta nebo hlásiče Overwatch nikdy nerestartuje službu. Cílem SSH smí být jen prostý název stroje nebo adresa.

### Aktualizace balíčků

Spouští se hlášením o čekajících bezpečnostních aktualizacích (kontrola `agent_security_vulnerability_scan` v agentovi). Po startu Sentinelu se do dávky zařadí i taková hlášení, která už jsou aktivní. Sentinel stroje sbírá do dávky a aktualizuje **všechny balíčky, bez restartu stroje**. Potřeba restartu se jen oznámí.

```yaml
# /etc/sentinel/config.yaml na serveru
autonomy:
  enabled: true
  updates:
    enabled: true
    exclude_hosts: ['db-*']   # vzory strojů, které se neaktualizují
    cooldown_hours: 6         # jeden stroj nejvýš jednou za tuto dobu
    failure_cooldown_hours: 12  # po NEÚSPĚŠNÉM pokusu stroj čeká tak dlouho (výchozí 12)
    max_hosts_per_run: 10     # zbytek jde do další dávky
    batch_delay_s: 120        # jak dlouho sbírat hlášení před spuštěním
```

Příprava na každém stroji:

```bash
# skript deploy/sentinel-update z repozitáře Sentinelu
install -o root -g root -m 0755 sentinel-update /usr/local/sbin/sentinel-update
# sudoers: uživatel Sentinelu smí spustit jen tento skript
echo 'sentinel ALL=(root) NOPASSWD: /usr/local/sbin/sentinel-update' > /etc/sudoers.d/sentinel-update
```

Sentinel se připojí přes SSH s uživatelem a klíčem z `ssh_execution` a zavolá jen tento skript. Skript sám pozná `apt` nebo `dnf`, nepouští se souběžně s jinou instalací a poslední řádek vrátí ve strojově čitelném tvaru.

Když `dpkg` zůstal napůl nakonfigurovaný (stroj se uprostřed instalace vypnul), skript (Sentinel 2026.12.181) před
aktualizací spustí `dpkg --configure -a`. Na stroje, které ho už používají, zkopírujte novou verzi.

### Automatická oprava služby a svazku

Jen při `autonomy.enabled: true`. Pro nálezy detektorů logů na serveru:

| Nález | Příkaz |
|---|---|
| spadlá služba | `systemctl restart <služba>` |
| nepřipojený svazek | `mount -a` |

Příkaz se provede, jen když:

- je v seznamu povolených příkazů s volbou **auto_execute**,
- neblokuje ho bezpečnostní klasifikátor příkazů,
- není vyčerpán strop 10 zásahů za hodinu a nejde o opakovaně neúspěšný zásah,
- pro tentýž nález se o to ještě nepokusil (každý nález jen jednou).

Úspěch přepne nález do stavu ověřování. Neúspěch založí nový kritický nález s předponou `AUTOFAIL`.

## AI návrhy oprav

Nejde o automatický zásah — AI jen **navrhne** příkaz a ten čeká na schválení v **Automatizace a AI → Akce & AI Návrhy**. Podrobně v [AI Autofix](autofix.md).

| Klíč (server) | Výchozí | Význam |
|---|---|---|
| `auto_remediation_enabled` | `true` | vytvářet návrhy oprav k novým nálezům |
| `auto_remediation_scope` | `critical` | `critical` = jen kritické a bezpečnostní nálezy, `all` = všechny řešitelné |
| `auto_remediation_repeat_hours` | `24` | pro tentýž nález nový návrh nejdřív po této době |

## Bezpečnostní nálezy a jejich uzavírání { #security-findings-and-how-they-close }

Když zdroj přestane bezpečnostní nález hlásit:

- **kritický** nález se **nezavře sám**. Zapíše se čas, kdy to přestalo být vidět, a nález čeká na člověka. Notifikace říká „již neprobíhá — čeká na potvrzení“, protože „útok přestal“ není „útok nebyl“;
- **ostatní** (nízké až vysoké) se vyřeší samy a přijdou souhrnnou zprávou.

Některé druhy **zavírá jen člověk** bez ohledu na závažnost, a to i po restartu nebo po potvrzení (2026.12.178):
zablokování adresy agentem, změnu souboru, přečtení návnadového souboru a použití jeho tokenu.

Které detekce jsou bezpečnostní, určuje mapování kanálů v configu serveru. Vyhodnocuje se v pořadí a vyhrává první shoda:

```yaml
channels:
  root:     ["root_monitor", "agent_security_root_monitor"]
  security: ["agent_security_*", "agent_network_port_security", "detector_security", "sentinel_alert_*"]
```

## Řešení problémů

| Příznak | Příčina | Co dělat |
|---|---|---|
| Nález nese „režim dry_run, nic se nespouští“ | výchozí režim | po ověření nastavte `mode: execute` na playbooku, doplňte spouštěč do `live_triggers` a pošlete agentovi SIGHUP |
| V `execute` přesto nic: „never_lock.users je prázdný“ | pojistka proti zamknutí služebního účtu | doplňte `never_lock.users` |
| „strop na stroj vyčerpán“ | `limits.max_per_host_per_hour` | počkejte hodinu, nebo strop upravte |
| „spouštěč … není v konfiguraci playbooku“ | spouštěč chybí v `triggers` | doplňte `persistence:authorized_keys` / `escalation:…` |
| „žádné aktivní sezení, není co zablokovat“ | útočník už není přihlášen | očekávané; ostatní kroky proběhly |
| „jail … na tomto stroji není“ / „žádný ssh jail“ | jiné názvy jailů | nastavte `fail2ban_jails` |
| Adresa „přeskočena“ | loopback, adresa stroje nebo `protected_networks` | očekávané — ochrana proti zablokování sebe |
| Zámek „PODEZŘELÉ: cesta je symlink“ | soubor v domovském adresáři je symlink nebo hardlink | nezamčeno záměrně; prověřte účet ručně |
| Změna configu agenta se neprojevila | agent čte config jen na SIGHUP | `systemctl kill -s HUP --kill-who=main sentinel-agent` |
| AI proces se po ukončení vrátil | běží jako služba s `Restart=always` | službu zastavte nebo zakažte ručně |
| Nabídka Autonomie chybí | `autonomy.enabled` není `true`, nebo nemáte roli admin | zapněte v configu serveru a restartujte Sentinel |
| Stroj, který se zapíná jen občas, nehlásí zprávy | tak je to zamýšleno | stroj s offline agentem se vůbec nezkouší a aktualizace, která selže, protože se na stroj nedá dostat, se jen zapíše do logu; skutečné chyby se ohlásí jednou čitelnou větou |
| Aktualizace selhala, `status=locked` | na stroji běží jiná instalace | zkuste později; `cooldown_hours` se počítá jen od úspěšné aktualizace |
| Aktualizace selhala přes SSH | chybí skript nebo sudoers, špatný klíč v `ssh_execution` | ověřte `ssh <stroj> sudo -n /usr/local/sbin/sentinel-update` |
