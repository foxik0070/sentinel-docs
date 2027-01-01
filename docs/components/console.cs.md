# Konzolový klient (TUI)

![console](../assets/visuals/console.webp)

Sentinel Console je **terminálový přehled** Sentinelu: nálezy, AI chat, agenti a logy v textovém okně ovládaném klávesnicí. Funguje přes SSH, v `tmux` / `screen` i na holé konzoli serveru — prohlížeč není potřeba.

## K čemu to je

- Jste přes SSH na serveru a chcete vidět, co Sentinel hlásí, bez otevírání prohlížeče.
- Chcete nálezy rychle projít klávesnicí: potvrdit, odložit, ignorovat, smazat, i hromadně.
- Chcete se z terminálu zeptat AI Sentinelu.

Na grafy, nastavení a správu použijte webové UI; na telefonu [aplikaci pro Android](app.md).

!!! info "Jazyk rozhraní"
    Texty v konzoli (nadpisy, nápověda, hlášky) jsou česky nebo anglicky. Jazyk se bere z `LANG` v konfiguraci, potom z `SENTINEL_LANG`, nakonec ze systémového locale. Klávesy jsou stejné v každém jazyce.

## Jak to funguje

```mermaid
sequenceDiagram
    participant C as Konzole
    participant S as Sentinel
    C->>S: API klíč v hlavičce, nebo POST /login (jméno + heslo)
    S-->>C: odpověď (s heslem: session cookie a CSRF token)
    loop každých 5 s (REFRESH)
        C->>S: GET /api/v1/issues
        S-->>C: aktivní nálezy
    end
    C->>S: akce (vyřešení, odložení, chat…)
```

1. Po spuštění konzole přečte svůj [konfigurační soubor](#konfigurace) a přihlásí se **API klíčem**, nebo **jednou** jako prohlížeč účtem, který používáte ve webovém UI (lokálním nebo LDAP).
2. S heslem pak pracuje se **session cookie**, takže časté obnovování neposílá heslo pořád dokola. Skončenou session jednou otevře znovu.
3. Každých **5 sekund** (`REFRESH`) stáhne aktivní nálezy.
4. Akce posílá s API klíčem, nebo s CSRF tokenem, stejně jako webové UI.
5. Když server klíč nebo heslo odmítne, konzole se **přestane ptát**, takže špatné heslo vám nezablokuje adresu; `r` to zkusí ještě jednou.

## Instalace

Repozitář s balíčky se na stroji nastavuje jednou — viz [Instalace](../admin/installation.md). Pak:

```bash
sudo apt-get install sentinel-console      # Debian / Ubuntu
sudo dnf install sentinel-console          # RHEL a odvozené
```

Balíček potřebuje Python 3.11 nebo novější (Ubuntu 22.04 se nepodporuje) a při instalaci přístup k internetu: staví si vlastní virtuální prostředí v `/opt/sentinel-console/venv` s `textual`, `httpx` a `rich`. Nainstaluje příkaz **`sentinel-console`**.

### Vytvořte konfiguraci

Průvodce se zeptá na adresu a způsob přihlášení, zapíše soubor s právy 600 a vyzkouší spojení:

```bash
python3 /opt/sentinel-console/sentinel_client_init.py
```

Pak už jen spusťte:

```bash
sentinel-console
```

!!! tip "Přihlaste se API klíčem"
    **API klíč** (Sentinel → Správa → Nastavení → REST API klíče; rozsah `read` pro čtení, `write` pro zásahy) funguje s účty s 2FA, jde omezit na některé stroje a kdykoli odvolat. Heslo zůstane na disku, pokud ho nenecháte prázdné (pak se konzole zeptá při každém spuštění).

## Konfigurace

Použije se první existující soubor: `$SENTINEL_CONSOLE_CONFIG`, pak `~/.config/sentinel/console.conf`, pak `/etc/sentinel/sentinel_client.conf` (formát INI, sekce `[DEFAULT]`):

| Klíč | Výchozí | Význam |
|---|---|---|
| `URL` | `http://localhost:5050` | adresa Sentinelu včetně portu, pokud není za proxy, např. `http://192.0.2.10:5050` |
| `API_KEY` | prázdné | API klíč (i z proměnné `SENTINEL_API_KEY`, která má přednost); s klíčem se heslo nepoužije |
| `USERNAME` | `admin` | váš účet v Sentinelu (lokální nebo LDAP), používá se s heslem |
| `PASSWORD` | prázdné | prázdné = zeptat se při spuštění |
| `LANG` | systém | `cs` nebo `en`; také `SENTINEL_LANG` |
| `CA_FILE` | prázdné | certifikát vlastní autority, pro konzoli i průvodce nastavením |
| `REFRESH` | `5` | sekundy mezi dvěma načteními nálezů, nejméně 2 |

Soubor musí existovat — bez něj se konzole ukončí hláškou *„Config nenalezen“*. Dokud server selhává nebo odpovídá *příliš mnoho požadavků*, ptá se konzole méně často, nejvýš po minutě.

Když požadavek selže, hlavička i okna řeknou proč — *server nedostupný*, *nepřihlášen (špatný klíč nebo heslo)*, *zakázáno pro tuto roli nebo rozsah* — a seznam si ponechá poslední data místo prázdného výpisu.

Co vidíte a smíte, záleží na vaší **roli** v Sentinelu ([Přístup a role](../admin/access.md)): čtenář (viewer) může číst a používat AI chat, akce měnící stav potřebují admina.

## Běžné použití

### Obrazovka

```
 SENTINEL   API KLÍČ   2 kritické   4 nálezy   https://sentinel.example.org    řazení: závažnost

 1 Vše 4   2 Bezpečnost 1   3 Infra 1   4 Agenti 2   5 Root 0

       ZÁVAŽNOST    STROJ      OBLAST  NÁLEZ                                                 STÁŘÍ
 ×14    KRITICKÉ    db-01      AGENT   Disk /var/lib/postgresql je z 93 % plný               2 dny
        KRITICKÉ    web-02     INFRA   Služba nginx neběží                                   12 min
 POT     VYSOKÉ     mail-01    BEZP    Systém už nemá podporu                                9 dní
          NÍZKÉ     cache-01   AGENT   Po aktualizaci se čeká na restart                     3 dny
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ db-01: Disk /var/lib/postgresql je z 93 % plný  naposledy 27.12. 16:02  ×14                      │
│ Proč to vadí: ...                                                                                │
│ Co s tím: ...                                                                                    │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
 V Vyřešit   O Odložit   A Rozebrat s AI   N Dál nehlásit   Mezerník Označit   / Hledat   ? Další klávesy
```

| Část | Význam |
|---|---|
| **Hlavička** | kdo jste (jméno nebo `API KLÍČ`), počet kritických a všech nálezů, nepřečtené zprávy, server, řazení; při selhání požadavku jeho důvod |
| **Oblasti** | Vše, Bezpečnost, Infra, Agenti, Root s počty, stejně jako ve webovém UI |
| **Tabulka** | nálezy, na začátku podle závažnosti; první sloupec: `POT` = potvrzeno, `×3` = nahlášeno třikrát. Úzký terminál vynechá oblast a stáří; sloupec clusteru se objeví, když nálezy pocházejí z více než jednoho |
| **Rámeček pod tabulkou** | vybraný nález, proč vadí a co s tím (se Sentinelem, který text poskytuje) |
| **Spodní řádek** | hlavní klávesy; účet jen pro čtení nemá klávesy akcí |

Boční panel s ostatními klávesami (`p`) a AI chat (`c`) jsou na začátku skryté.

### Klávesové zkratky

**Pohyb a zobrazení**

| Klávesa | Akce |
|---|---|
| `↑` `↓`, `PgUp` `PgDn` | pohyb v tabulce |
| `Tab` / `Shift+Tab` | další / předchozí oblast |
| `1`–`5` | oblast Vše / Bezpečnost / Infra / Agenti / Root |
| `m` nebo `F3` | řazení: závažnost → čas → stroj → oblast |
| `/` nebo `F2` | hledání (stroj, nález, detektor, klíč) |
| `Esc` | zrušit označení, zavřít hledání nebo se vrátit do tabulky |
| `c` | zobrazit / skrýt panel chatu |
| `:` | psát do AI chatu |
| `p` | zobrazit / skrýt boční panel |
| `r` nebo `F5` | obnovit hned |
| `?` nebo `F1` | nápověda |
| `q` nebo `F10` | konec |

**Práce s nálezem** (vybraný řádek)

| Klávesa | Akce |
|---|---|
| `Enter` | detail: časy, stroj, detektor, celá zpráva, komentáře; komentář jde i napsat |
| `v` | vyřešit |
| `o` nebo `s` | odložit na 1, 4, 24 nebo 72 hodin |
| `a` | rozebrat s AI |
| `n` nebo `i` | dál nehlásit |
| `Ctrl+Z` | vzít zpět vyřešení, odložení nebo „dál nehlásit“ (odesílají se po 8 sekundách; ukončení odešle, co ještě čeká) |
| `k` | potvrdit / vzít potvrzení zpět |
| `w` | přiřadit |
| `d` | smazat záznam (nejdřív se zeptá) |
| `f` | AI Autofix — model navrhne příkaz, odpověď se objeví v chatu |

**Označené nálezy**

| Klávesa | Akce |
|---|---|
| `Mezerník` | přidat / odebrat řádek z výběru |
| `Ctrl+A` | vybrat vše v aktuální oblasti a hledání |
| `I` / `D` / `K` | dál nehlásit / smazat / potvrdit výběr |
| `V` / `W` | vyřešit (s poznámkou) / přiřadit výběr |

**AI a přehledy**

| Klávesa | Okno |
|---|---|
| `M` | zprávy mezi lidmi a kdo má službu (server 2026.12.198 nebo novější) |
| `H` | nálezy, které se už nehlásí (`u` hlásit znovu) |
| `x` | AI souhrn aktivních nálezů v aktuální oblasti |
| `z` | AI korelace — co mají nálezy společného |
| `t` | Predikce a trendy |
| `l` | Prohlížeč logů — seznam souborů, obsah s filtrem řádků; `f` soubor sleduje |
| `g` | Agenti — stav, poslední hlášení, počet nálezů, verze |
| `P` | AI návrhy akcí (fronta) |
| `u` | AI uživatelé — kdo kde spouští jaký AI nástroj |
| `R` | Root audit — root relace |
| `h` | Zdraví flotily |
| `e` | Incidenty |
| `b` | SLO / error budget |
| `C` | Zranitelnosti — po strojích: kritické, vysoké, KEV, lze opravit |
| `S` | Security Center — skóre rizika a slabá místa po strojích |
| `E` | Aegis — síťové sondy: online, Suricata, blokace a adresy, které sonda neblokovala |

V přehledech a okně agentů `m` nebo klik na záhlaví řadí, `/` filtruje a `Enter` ukáže celý řádek. `Esc` okno zavře.

### AI chat

Stiskněte `:` (nebo `c` a klikněte do řádku *AI chat — dotaz nebo příkaz…*), napište otázku a stiskněte `Enter`. Odpověď se objeví nad ním. `Esc` vrátí do tabulky.

### Autofix a fronta akcí

- `f` si návrh jen **vyžádá**: příkaz, vysvětlení a riziko se vypíšou do chatu. Nic se nespustí.
- `P` otevře frontu návrhů čekajících na schválení (totéž co **Akce & AI návrhy** ve webovém UI). `e` vybraný spustí, `x` ho označí jako zkontrolovaný (zmizí z fronty bez spuštění). Obojí vyžaduje roli **admin**.

Co se děje po schválení — bezpečnostní klasifikátor, cílový stroj, ověření — popisuje [AI Autofix](autofix.md).

### Z příkazové řádky

`sentinel-console --list [--json]` vypíše nálezy a skončí: 0 žádný, 1 nějaké, 2 vysoký nebo kritický, 3 nelze se zeptat. Dále `setup` (průvodce), `--config <soubor>`, `--version`, `--help`.

## Řešení potíží

| Příznak | Příčina | Co dělat |
|---|---|---|
| `Config nenalezen: …` | konfigurační soubor neexistuje | vytvořte ho (viz Instalace) |
| Hlavička `⛔ PŘIHLÁŠENÍ SELHALO: …` | špatný klíč, jméno nebo heslo, nebo skončila session | zkontrolujte konfiguraci; `r` to zkusí ještě jednou |
| Hlavička `⚠ server nedostupný …` | server neběží, nebo je špatně jméno, port či certifikát | konzole drží poslední data a ptá se méně často; zkontrolujte `URL` a `CA_FILE` |
| Přihlášení selže, i když heslo sedí | účet má **dvoufázové ověření** — konzole kód zadat neumí | přihlaste se API klíčem (`API_KEY` v configu nebo `SENTINEL_API_KEY`), který kód nepotřebuje |
| Adresa zablokovaná (`429` / `Banned` ve webovém UI) | příliš mnoho neúspěšných přihlášení z tohoto stroje | počkejte (výchozí 5 minut), opravte heslo |
| Oblast Root je prázdná | vaše role kanál Root nevidí | obraťte se na správce Sentinelu |
| Chybějí klávesy akcí, dole `jen čtení` | máte roli viewer, nebo má klíč jen rozsah `read` | požádejte o roli admin nebo klíč `write` |
| Divné znaky nebo rozbité rámečky | terminál neumí UTF-8 nebo barvy | použijte terminál s UTF-8, `TERM=xterm-256color` |
