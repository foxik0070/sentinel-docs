# AI Autofix a akce

Autofix je část Sentinelu, která **navrhne příkaz, jak nález opravit**, a po schválení člověkem ho spustí přes SSH. Jazykový model jen navrhuje — nic se nespustí, dokud administrátor neklikne na **Spustit**.

## K čemu to je

- Spadla služba a chcete ji restartovat bez otevírání terminálu.
- Chcete druhý názor: „jaký příkaz by tohle opravil?“
- Chcete mít každý zásah **na jednom místě a s auditem** — kdo co kde spustil a s jakým výsledkem.

Autofix **není** autopilot. Samostatné autonomní reakce jsou jinde: bezpečnostní aktualizace v bloku `autonomy:` (viz [Konfigurace](../admin/configuration.md)) a [Automatická reakce](auto-response.md) agenta.

## Jak to funguje

```mermaid
flowchart LR
    F["Nález"] --> P["Návrh<br/>(AI nebo pevné pravidlo)"]
    P --> C["Bezpečnostní klasifikátor<br/>skóre 0–100"]
    C --> Q["Fronta<br/>Akce & AI návrhy"]
    Q -->|admin: Spustit| X["SSH na cílový stroj"]
    Q -->|bez rozhodnutí 15 min| E["vypršel"]
    X --> V["Ověření<br/>po ~15 min"]
```

1. **Vznikne nález.** U vybraných druhů Sentinel návrh vytvoří sám (viz tabulka níže); u kteréhokoli nálezu si ho můžete vyžádat ručně akcí **Autofix** (kouzelná hůlka).
2. **Návrh.** U spadlé služby systemd je příkaz pevný: `systemctl restart <služba>` — bez AI. U problémů se ZFS, připojením disků a aktualizacemi se ptá jazykového modelu, který musí odpovědět JSONem `{"description", "command"}`. Odpověď s nevyplněným zástupným textem typu `<service_name>` se zahodí.
3. **Bezpečnostní klasifikátor.** Každý příkaz dostane skóre rizika 0–100 a seznam důvodů. Dostane také **simulaci**: příkaz jen pro čtení, který ukáže současný stav, jejž by návrh změnil (u `systemctl restart nginx` je to `systemctl status nginx; journalctl -u nginx -n 50`). Simulace se jen zobrazí, nespouští se.
4. **Fronta.** Návrh čeká v okně **Akce & AI návrhy**. Každý návrh vzniká v režimu **dry-run** (nanečisto).
5. **Rozhodnutí člověka.** Admin klikne na **Spustit** a potvrdí. Teprve teď se pro tuto jednu akci dry-run zruší.
6. **Spuštění.** Sentinel najde cílový stroj, znovu ověří příkaz proti allowlistu i klasifikátoru a spustí ho přes SSH (limit 30 s).
7. **Ověření.** Když příkaz skončil úspěšně a patří k nálezu, Sentinel si pokus zapamatuje a asi po 15 minutách zkontroluje, jestli se nález vrátil.

### Co vytvoří návrh automaticky

| Nález | Návrh | Používá AI |
|---|---|---|
| Spadlá služba systemd (jméno jde přečíst z hlášení) | `systemctl restart <služba>` | ne |
| Problém se ZFS poolem | bezpečná diagnostika (`zpool status`, scrub, clear) | ano |
| Problém s připojením / souborovým systémem | znovupřipojení nebo kontrola | ano |
| Čekající aktualizace | neinteraktivní aktualizace | ano |
| cokoli jiného | nic automaticky — použijte akci **Autofix** | — |

I u těchto druhů vznikne návrh jen tehdy, když:

- `auto_remediation_enabled` je `true` (výchozí);
- nález je **kritický** nebo v kategorii **bezpečnost** — nebo je nastaveno `auto_remediation_scope: all`;
- tentýž nález **neměl návrh za posledních 24 hodin** (`auto_remediation_repeat_hours`) — v jakémkoli stavu, i vypršelý;
- pro něj už nečeká jiný návrh.

!!! tip "Návrh vám utekl?"
    Nevyřízený návrh vyprší po **15 minutách**. Kvůli pravidlu 24 hodin tentýž nález brzy nový automatický návrh nedostane — otevřete nález a použijte **Autofix** ručně.

### Bezpečnostní klasifikátor

Skóre je součet pravidel, která sedí (nejvýš 100):

| Váha pravidla | Příklady |
|---|---|
| 80 — katastrofa | `rm -rf /`, `mkfs`, `dd of=/dev/sda`, `wipefs`, fork bomba, `curl … \| sh` |
| 50 — vysoké | `reboot`, `shutdown`, `iptables -F`, `ufw disable`, zastavení SSH, `userdel`, `chmod -R 777`, změny sudoers, `DROP TABLE` |
| 25 — střední | `apt/dnf install` nebo `upgrade`, rekurzivní `rm`, přesměrování do `/etc`, `/boot`, `/sys` |
| 10 — nízké | řetězení příkazů (`&&`, `;`, `\|\|`), dosazení příkazu `$(…)` |

Příkaz složený jen z nástrojů pro čtení (`ls`, `df`, `systemctl status`, `journalctl`, `ss`, `ping`, `smartctl` …) bez přesměrování dostane **0**.

| Skóre | Barva v UI | Co se stane po Spustit |
|---|---|---|
| 0–29 | zelená | spustí se |
| 30–69 | žlutá — zkontrolujte pečlivě | spustí se |
| **70–100** | červená | **nespustí se nikdy** — i po schválení skončí jako záznam dry-run |

!!! info "Reboot sám o sobě blokovaný není"
    `reboot` má skóre 50 — žlutá, admin ho tedy spustit může. Klasifikátor blokuje jen kombinace a opravdu ničivé příkazy. Co smí běžet vůbec, rozhoduje **allowlist**.

### Kam příkaz půjde

Sentinel hledá cíl v tomto pořadí:

```mermaid
flowchart LR
    A["Název clusteru<br/>v infrastructure_mapping"] -->|nalezen| M["jeho mgmt_node"]
    A -->|ne| L["prázdný / localhost / manual"]
    L -->|ano| H["localhost"]
    L -->|ne| N["node akce<br/>(skutečný stroj)"]
    N -->|chybí| K["název clusteru<br/>jako hostname"]
    K -->|název skupiny| R["odmítnuto"]
```

1. Má-li cluster akce záznam v `infrastructure_mapping`, příkaz jde na `mgmt_node` toho záznamu.
2. Cluster prázdný, `localhost` nebo `manual` → samotný server Sentinelu (starší akce; nové mají stroj vždy).
3. Jinak **stroj z nálezu** (`node`).
4. Bez node se jako hostname použije název clusteru — pokud to není název skupiny (`OTHER`, `INFRA`, `UNKNOWN`). Pak se akce **odmítne** hláškou, ať doplníte `infrastructure_mapping` nebo node, místo pokusu o `ssh other`.

!!! note "Queue z okna Autofix se ptá na stroj"
    Tlačítko **Queue** v okně Autofix se zeptá na cílový stroj a akci založí pro něj. Bez platného hostname se nic nezařadí. (Před v2026.12.075 vznikla akce s cílem `manual` a běžela by na samotném serveru Sentinelu.)

### Ověření

| Výsledek po ~15 min | Význam |
|---|---|
| **zabralo** | nález se vyřešil nebo se od zásahu znovu nenahlásil |
| **nezabralo** | nález se po zásahu nahlásil znovu; příkaz se zapamatuje jako odmítnutý návrh, takže příští návrh se stejným příkazem ukáže varování |
| **nejasné** | chybí použitelné časy, nebo uplynuly víc než 4 hodiny |

Příkaz, který proběhl, ale vrátil nenulový kód, se zapíše rovnou jako **nezabralo**. Pokusy jsou vidět v okně **Žebřík zásahů** u nálezu.

## Instalace

Autofix je součástí balíčku `sentinel-commander` — nic dalšího se neinstaluje. Potřebuje:

1. **SSH klíč** služby Sentinel: výchozí `/opt/sentinel-commander/conf/.id_ed25519` (`ssh_execution.key_path`). SSH běží v dávkovém režimu — bez dotazu na heslo — přihlášení klíčem tedy musí fungovat.
2. **Veřejný klíč na cílových strojích** pro uživatele z `ssh_execution.user`.
3. **U uživatele jiného než root sudoers** na cílových strojích. Sentinel před privilegované příkazy (`systemctl restart`, `mount`, `sentinel-update`, `journalctl --vacuum`, `reboot` …) doplní `sudo -n`. Postup krok za krokem: [Příprava hostů](../host-setup.md).

Klíče hostitelů se ukládají do `/var/lib/sentinel-commander/known_hosts`. První připojení klíč přijme, další ho ověřují.

## Konfigurace

```yaml
# /etc/sentinel/config.yaml
auto_remediation_enabled: true      # automatické návrhy + položka menu „Akce & AI návrhy“
auto_remediation_scope: critical    # critical = jen kritické a bezpečnostní nálezy; all = všechny podporované
auto_remediation_repeat_hours: 24   # žádný nový automatický návrh pro tentýž nález během této doby

ssh_execution:
  key_path: /opt/sentinel-commander/conf/.id_ed25519
  user: root                        # jiný než root → privilegované příkazy dostanou „sudo -n“
  jump_host: ""                     # volitelný bastion, např. "jump@bastion.example.com" (ProxyJump)
  auth_sock: ""                     # SSH_AUTH_SOCK ssh-agenta se zašifrovaným klíčem

low_impact_services: [mediaserver]  # volitelné: vaše služby, jejichž restart má omezený dopad

infrastructure_mapping:             # volitelné: celou skupinu směrovat přes jeden řídicí stroj
  - name: cluster-a
    mgmt_node: mgmt-a.example.com
    hosts: [node-01, node-02]
```

| Klíč | Výchozí | Význam |
|---|---|---|
| `auto_remediation_enabled` | `true` | `false` = žádné automatické návrhy a položka menu zmizí; ruční akce Autofix funguje dál |
| `auto_remediation_scope` | `critical` | `critical` nebo `all`; jiná hodnota se bere jako `critical` |
| `auto_remediation_repeat_hours` | `24` | nejmenší odstup automatických návrhů pro jeden nález |
| `ssh_execution.key_path` | `/opt/sentinel-commander/conf/.id_ed25519` | soukromý klíč (použije se, jen když soubor existuje); když ve výchozím umístění není, instalace z balíčku použije `/var/lib/sentinel-commander/ssh/id_ed25519` |
| `ssh_execution.user` | `root` | uživatel SSH |
| `ssh_execution.jump_host` | prázdné | ProxyJump |
| `ssh_execution.auth_sock` | prázdné | cesta k soketu ssh-agenta |
| `infrastructure_mapping` | `[]` | skupiny strojů a jejich řídicí stroj |
| `low_impact_services` | `[]` | vlastní služby, jejichž restart má omezený dopad (Sentinel 185): snižují riziko zásahu stejně jako vestavěné cache a exportéry metrik; porovnává se jako část příkazu |

Prompty pro AI lze přepsat pod `prompts:` klíči `remediation_systemd`, `remediation_zfs`, `remediation_mount`, `remediation_update`, `remediation` (obecný) a `chat_autofix` (okno Autofix). Zástupné značky: `{node}`, `{cluster}`, `{raw_line}`; v `chat_autofix` `{clean_msg}`.

### Allowlist (povolené příkazy)

Allowlist je uložený v databázi a upravuje se v UI (**Akce & AI návrhy** → ikona štítu *Přidat do Allowed Commands*) nebo přes API. Pravidlo je **glob vzor** pro celý příkaz:

| Vzor | Sedí na | Nesedí na |
|---|---|---|
| `systemctl restart *` | `systemctl restart nginx` | `systemctl restart x && curl …` — přidané `&`, `\|`, `;`, `>` … se odmítne, pokud ho neobsahuje sám vzor |
| `journalctl --vacuum-time=7d` | přesně tohle | nic jiného |

| Kde | Prázdný allowlist |
|---|---|
| **Spustit** akci z fronty | každý příkaz se odmítne |
| **SSH na stroj** (okno SSH, hromadné SSH) | každý příkaz se odmítne |

!!! warning "Než se na Autofix spolehnete, vyplňte allowlist"
    Allowlist je **fail-closed**: bez pravidel — nebo když se pravidla nedají přečíst z databáze — neprojde nic, ani schválená akce. Když allowlist příkaz odmítne, chybová hláška vysvětlí proč a kde to jde, nabídne povolenou alternativu. Hvězdička v pravidle nikdy neodpovídá cestě s `..`.

Pravidlo lze označit i jako **Auto-execute** (*Přidat + Auto-execute*) s `risk_max` (výchozí 30). U návrhů Autofixu se nic nespustí samo: když AI návrh na takové pravidlo sedí a má skóre nejvýš `risk_max`, Sentinel jen zapíše do auditu událost `rule_match_simulated` a akce zůstane ve frontě **čekající**, dokud admin neklikne na **Spustit**. Starší verze takové shody zapisovaly jako „provedeno“, ačkoli proběhl jen dry-run; tyto záznamy byly přeznačeny na stav `simulated`. Stejný příznak je i podmínkou samostatné, ve výchozím stavu vypnuté autonomní opravy selhaných služeb a svazků (`autonomy.enabled`), která příkaz skutečně spustí — viz [Automatická reakce](auto-response.md#automaticka-oprava-sluzby-a-svazku).

## Běžné použití

### Vyžádat si opravu

1. Otevřete nález a zvolte **Autofix** (kouzelná hůlka).
2. Okno ukáže: vysvětlení, příkaz (s tlačítkem kopírovat), **Risk** (skóre a důvody), **Jistotu AI** (vlastní odhad modelu, 0–100), varování, když odpověď zmiňuje stroje, které Sentinel nezná, a varování, když už byl stejný příkaz dřív odmítnut.
3. Ohodnoťte návrh 👍 / 👎 — 👎 se zapamatuje a příště se ukáže.
4. **Re-analyze** se zeptá znovu. **Queue** (admin) se zeptá na cílový stroj a zařadí příkaz do fronty pro tento stroj.

O analýzu si může říct kterákoli role; zařazení a spuštění smí jen **admin** nebo **superadmin**.

### Práce s frontou

Menu **Automatizace a AI → Akce & AI návrhy**. Každý řádek ukazuje stroj a cluster, příkaz, důvod, štítek rizika a simulaci. Tlačítka:

| Tlačítko | Co udělá |
|---|---|
| ▶ **Spustit nyní** | potvrzovací okno se strojem, příkazem a rizikem → spustí |
| ✎ **Upravit příkaz** | změna příkazu před spuštěním (štítek rizika se nepřepočítá, ale klasifikátor příkaz při spuštění zkontroluje znovu) |
| ↻ **Znovu analyzovat s AI** | nová analýza Autofix z původního hlášení |
| 👁 **Označit jako zkontrolované** | opustí frontu bez spuštění |
| 🛡 **Přidat do Allowed Commands** | vytvoří z příkazu pravidlo allowlistu |
| ⚡ **Přidat + Auto-execute** | totéž s příznakem Auto-execute (u návrhů Autofixu jen označí shodu) |
| 🗑 **Smazat** | odstraní návrh |

### Žebřík zásahů

Akce nálezu **Žebřík zásahů** ukáže pevné pořadí kroků od nejmírnějšího po nejsilnější pro čtyři situace: spadlá služba, plný disk, nedostatek paměti a nedostupný stroj. Model vybírá jen situaci — příkazy jsou z pevného katalogu, takže nemůže skočit rovnou na reboot. Vyšší krok se doporučí, až když se ten předchozí **ověřeně** neosvědčil; kroky jako `reboot` jsou vždy označené jako vyžadující člověka.

### SSH na stroj

Admin může spustit příkaz přímo z detailu agenta (**SSH**). Výstup přichází průběžně. Každý dílčí příkaz (oddělený `;`) musí projít klasifikátorem **i** allowlistem. Každé spuštění se zapíše s uživatelem, strojem, příkazem a výsledkem.

### Audit

Každý krok akce — vznik, úprava příkazu, dry-run, shoda s pravidlem Auto-execute (`rule_match_simulated`), spuštění, selhání, kontrola — se zapisuje do auditu akce s tím, kdo to udělal a kdy. Celkový audit vrací `GET /api/actions/audit_log`.

## API

| Metoda | Cesta | Role | Účel |
|---|---|---|---|
| GET | `/api/v1/actions` | kdokoli | fronta; výchozí `?status=pending&mode=dry_run`, `all` filtr vypne |
| POST | `/api/v1/actions/<id>/execute` | admin | zrušit dry-run a spustit |
| POST | `/api/v1/actions/<id>/review` | admin | označit jako zkontrolované (bez spuštění) |
| POST | `/api/v1/actions/<id>/update-command` | admin | změnit příkaz čekající akce |
| POST | `/api/v1/actions/<id>/delete` | admin | smazat |
| GET | `/api/v1/actions/<id>/audit` | kdokoli | audit jedné akce |
| GET | `/api/actions/audit_log` | kdokoli | celkový audit (`?limit=`, max 500) |
| GET / POST | `/api/v1/allowed-commands` | kdokoli / admin | seznam / nové pravidlo (`pattern`, `description`, `auto_execute`, `risk_max`, `note`) |
| PUT / DELETE | `/api/v1/allowed-commands/<id>` | admin | úprava / smazání pravidla |
| GET / POST | `/api/v1/allowed-commands/export`, `/import?mode=merge\|replace` | admin | export / import jako JSON |
| POST | `/api/ssh/execute`, `/api/ssh/stream` | admin | jeden příkaz na jednom stroji (stream = průběžný výstup) |
| POST | `/api/ssh/batch` | admin | jeden příkaz až na 50 strojích, 15 s na stroj |
| POST | `/api/issues/<key>/remediation_plan` | kdokoli | žebřík zásahů nálezu |

Víc v [referenci API](../dev/api.md).

## Řešení potíží

| Příznak | Příčina | Co dělat |
|---|---|---|
| Nevznikají žádné automatické návrhy | výchozí rozsah jsou jen kritické a bezpečnostní nálezy; podporované jsou jen čtyři druhy nálezů | použijte **Autofix** ručně, nebo nastavte `auto_remediation_scope: all` |
| V menu chybí **Akce & AI návrhy** | `auto_remediation_enabled: false` | nastavte `true` a restartujte |
| Návrh z fronty zmizel | po 15 minutách vypršel | zeptejte se znovu přes **Autofix** |
| Výsledek začíná `[DRY RUN: … safety.is_blocked]` | příkaz má skóre 70 a víc | použijte užší příkaz |
| Výsledek `[BLOCKED-244] Command not in allowlist` | na celý příkaz nesedí žádné pravidlo allowlistu, nebo je allowlist prázdný | přidejte pravidlo, nebo použijte alternativu z hlášky |
| Výsledek začíná `[BLOCKED] Neznam cilovy host` | cluster akce je název skupiny a akce nemá stroj | doplňte `infrastructure_mapping`, nebo spusťte příkaz přes **SSH na stroj** |
| **Queue** v okně Autofix nic neudělá, hláška *Zadejte cílový stroj* | stroj nebyl zadán nebo hostname není platné | zadejte hostname stroje z nálezu |
| `SSH Timeout (30s)` | stroj je nedostupný nebo příkaz trvá déle než 30 s | ověřte dostupnost; dlouhé úlohy spouštějte jinak |
| `Permission denied (publickey)` | klíč na stroji není, nebo je špatná cesta v `key_path` | nahrajte veřejný klíč; zkontrolujte `ssh_execution.key_path` |
| `sudo: a password is required` | uživatel jiný než root nemá sudoers pro tento příkaz | přidejte příkaz do sudoers — [Příprava hostů](../host-setup.md) |
| `Host key verification failed` | klíč stroje se změnil (reinstalace) | ověřte nový klíč a smažte starý řádek z `/var/lib/sentinel-commander/known_hosts` |
| Okno SSH nebo **Spustit** u schválené akce odmítá každý příkaz | allowlist je prázdný (nebo se nedal přečíst) | přidejte pravidla pro potřebné příkazy |
| Akce sedí na pravidlo Auto-execute, ale neproběhla | záměr — shoda se jen zaznamená (`rule_match_simulated`) | schvalte ji tlačítkem **Spustit** |
| Staré akce mají stav `simulated` | byly zapsané jako provedené pravidlem Auto-execute, ale proběhl jen dry-run | nic; nikdy nespustily |

Běh, který nic nespustil (`DEBUG_MODE`, výstup začíná `[DRY RUN`), má od Sentinelu 2026.12.203 stav **Simulováno**: nepočítá se jako provedený a nález zůstane, kde byl.
