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
    C->>S: POST /login (jméno + heslo)
    S-->>C: session cookie
    C->>S: GET / (přečte CSRF token)
    loop každých 5 s
        C->>S: GET /api/v1/issues
        S-->>C: aktivní nálezy
    end
    C->>S: akce (ack, snooze, chat…) s CSRF tokenem
```

1. Po spuštění konzole přečte `/etc/sentinel/sentinel_client.conf` a **jednou** se přihlásí — buď API klíčem, nebo jako prohlížeč stejným účtem, jaký používáte ve webovém UI (lokálním nebo LDAP).
2. Dál pracuje se **session cookie**, takže časté obnovování neposílá heslo pořád dokola (nezatěžuje LDAP, nehrozí blokace fail2banem).
3. Každých **5 sekund** stáhne aktivní nálezy a sama je roztřídí do kanálů.
4. Akce (potvrzení, odložení, chat …) posílá s CSRF tokenem, stejně jako webové UI.
5. Když přihlášení selže, konzole se **zastaví** — nezkouší to znovu, takže špatné heslo vám nezablokuje adresu.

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
    **API klíč** (Sentinel → Nastavení → REST API klíče; rozsah `read` pro čtení, `write` pro zásahy) funguje s účty s 2FA, jde omezit na některé stroje a kdykoli odvolat. Heslo zůstane na disku, pokud ho nenecháte prázdné (pak se konzole zeptá při každém spuštění).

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
┌─ SENTINEL TUI ─ [WARNING] ─ ALL ─ Sort:TIME ─ Issues:12/12 ─ JNOVAK ─────────┐
│  INFRA ████████░░░░   8   AGENT ██░░░░░░░░░░   2                              │
│  ROOT  ░░░░░░░░░░░░   0   SEC   ██░░░░░░░░░░   2    TOTAL: 12                 │
├──────────────────────────────────────────────────────────────────────────────┤
│ RYCHLÉ AKCE    │ ★    ČAS               SEV   CH    HOST     ZPRÁVA            │
│ (l) Log Viewer │ ×3   2026-12-01 23:44  CRIT  SEC   web-01   48 failed logins  │
│ (g) Agenti     │ ACK  2026-12-01 23:41  HIGH  AGNT  db-01    disk 92 %         │
│ ...            │                                                              │
├────────────────┴─────────────────────────────────────────────────────────────┤
│ AI chat — dotaz nebo příkaz...                                               │
└──────────────────────────────────────────────────────────────────────────────┘
```

| Část | Význam |
|---|---|
| **Hlavička** | celkový stav: `CRITICAL` (něco v SEC nebo ROOT), `WARNING` (jakýkoli nález), `OK`; dál kanál, řazení, zobrazeno/celkem a vaše jméno |
| **Ukazatele** | počet nálezů v INFRA, AGENT, ROOT a SEC |
| **Levý panel** | rychlé akce s klávesami (`p` ho skryje) |
| **Tabulka** | nálezy; sloupec ★: `ACK` = potvrzeno, `×3` = nahlášeno třikrát |
| **Chat** | záznam AI a vstupní řádek (`c` ho skryje) |

**Kanály:** INFRA (vše, co nepatří jinam), AGENT (hlášení agentů), ROOT (root relace), SEC (bezpečnost).

### Klávesové zkratky

**Pohyb a zobrazení**

| Klávesa | Akce |
|---|---|
| `↑` `↓`, `PgUp` `PgDn` | pohyb v tabulce |
| `Tab` / `Shift+Tab` | další / předchozí kanál |
| `1`–`5` | kanál ALL / INFRA / AGENT / ROOT / SEC |
| `o` nebo `F3` | řazení: čas → závažnost → stroj → kanál |
| `/` nebo `F2` | živý filtr (stroj, zpráva, detektor, klíč) |
| `Esc` | zrušit filtr nebo hromadný výběr |
| `c` | zobrazit / skrýt panel chatu |
| `p` | zobrazit / skrýt levý panel |
| `r` nebo `F5` | obnovit hned |
| `?` nebo `F1` | nápověda |
| `q` nebo `F10` | konec |

**Práce s nálezem** (vybraný řádek)

| Klávesa | Akce |
|---|---|
| `Enter` | detail: časy, stroj, detektor, celá zpráva, komentáře; komentář jde i napsat |
| `a` | potvrdit / vzít potvrzení zpět |
| `s` | odložit na 1, 4, 24 nebo 72 hodin |
| `i` | ignorovat |
| `d` | smazat záznam |
| `f` | AI Autofix — model navrhne příkaz, odpověď se objeví v chatu |

**Hromadné akce**

| Klávesa | Akce |
|---|---|
| `Mezerník` | přidat / odebrat řádek z výběru |
| `Ctrl+A` | vybrat vše v aktuálním kanálu a filtru |
| `I` / `D` / `A` | ignorovat / smazat / potvrdit výběr |

**AI a přehledy**

| Klávesa | Okno |
|---|---|
| `x` | AI souhrn aktivních nálezů v aktuálním kanálu |
| `z` | AI korelace — co mají nálezy společného |
| `t` | Predikce a trendy |
| `l` | Prohlížeč logů — seznam souborů, obsah s filtrem řádků |
| `g` | Agenti — stav, poslední hlášení, počet nálezů, verze |
| `n` | AI návrhy akcí (fronta) |
| `u` | AI uživatelé — kdo kde spouští jaký AI nástroj |
| `R` | Root audit — root relace |
| `h` | Zdraví flotily |
| `e` | Incidenty |
| `b` | SLO / error budget |
| `v` | Zranitelnosti — po strojích: kritické, vysoké, KEV, lze opravit |
| `S` | Security Center — skóre rizika a slabá místa po strojích |
| `E` | Aegis — síťové sondy: online, Suricata, blokace a adresy, které sonda neblokovala |

V oknech: `r` načte znovu, `Esc` zavře.

### AI chat

Klikněte myší do řádku *AI chat — dotaz nebo příkaz…* dole, napište otázku a stiskněte `Enter`. Odpověď se objeví nad ním. Kliknutím do tabulky se vrátíte ke klávesovým zkratkám.

### Autofix a fronta akcí

- `f` si návrh jen **vyžádá**: příkaz, vysvětlení a riziko se vypíšou do chatu. Nic se nespustí.
- `n` otevře frontu návrhů čekajících na schválení (totéž co **Akce & AI návrhy** ve webovém UI). `e` vybraný spustí, `x` ho označí jako zkontrolovaný (zmizí z fronty bez spuštění). Obojí vyžaduje roli **admin**.

Co se děje po schválení — bezpečnostní klasifikátor, cílový stroj, ověření — popisuje [AI Autofix](autofix.md).

### Novinky 2026.12.012

`M` zprávy a kdo má službu (server 2026.12.198 nebo novější), `w` přidělí nález, `V` vyřeší a `W` přidělí všechny označené, `H` ukáže nálezy, které se už nehlásí (`u` hlásit znovu). V přehledech `m` nebo klik na záhlaví řadí, `/` filtruje, `Enter` ukáže celý řádek; `f` sleduje log. Okna se zavírají `Esc`. Účet jen pro čtení nemá klávesy akcí.

`sentinel-console --list [--json]` vypíše nálezy a skončí: 0 žádný, 1 nějaké, 2 vysoký nebo kritický, 3 nelze se zeptat. Dále `setup`, `--config <soubor>`, `--version`, `--help`.

## Řešení potíží

| Příznak | Příčina | Co dělat |
|---|---|---|
| `Config nenalezen: /etc/sentinel/sentinel_client.conf` | konfigurační soubor neexistuje | vytvořte ho (viz Instalace) |
| Hlavička `⛔ PŘIHLÁŠENÍ SELHALO` / `AUTH ERROR` | špatné jméno nebo heslo, nebo je server nedostupný | zkontrolujte `URL`, jméno a heslo; konzole to znovu nezkouší, spusťte ji znovu |
| Přihlášení selže, i když heslo sedí | účet má **dvoufázové ověření** — konzole kód zadat neumí | přihlaste se API klíčem (`API_KEY` v configu nebo `SENTINEL_API_KEY`), který kód nepotřebuje |
| Adresa zablokovaná (`429` / `Banned` ve webovém UI) | příliš mnoho neúspěšných přihlášení z tohoto stroje | počkejte (výchozí 5 minut), opravte heslo |
| Chat: `Session vypršela — restartuj klienta` | session vypršela | ukončete `q` a spusťte znovu |
| Chat: `CSRF chyba — restartuj klienta` | CSRF token už neplatí (např. po restartu Sentinelu) | spusťte znovu |
| Tabulka se přestala měnit | vypršela session nebo neběží server — konzole drží poslední data | spusťte znovu; zkontrolujte server |
| Kanál ROOT je prázdný | vaše role kanál Root nevidí | obraťte se na správce Sentinelu |
| `e`, `x`, ignorovat nebo smazat nic nedělá | máte roli viewer | požádejte o roli admin |
| Divné znaky nebo rozbité rámečky | terminál neumí UTF-8 nebo barvy | použijte terminál s UTF-8, `TERM=xterm-256color` |
