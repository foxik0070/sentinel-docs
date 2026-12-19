# Přispívání

Tato stránka je pro každého, kdo chce měnit Sentinel nebo některou z jeho komponent: jak je kód rozdělený do repozitářů, jak připravit vývojové prostředí, jak spouštět testy, jak fungují verze a balíčky a jak psát zprávy commitů.

!!! tip "Jste v kódu noví?"
    Nejdřív si přečtěte [Architekturu](architecture.md) pro celkový obraz, pak [Frontend](frontend.md), pokud pracujete na webovém UI, nebo [Detektory a pluginy](../components/plugins.md), pokud chcete napsat detektor.

## Repozitáře

Sentinel není jeden repozitář, ale sada komponent, které spolu mluví přes HTTP. Každá má vlastní repozitář, testy a verzi.

| Repozitář | Účel | Jazyk |
|---|---|---|
| `Sentinel` | Centrální server: webové UI, API, nálezy, notifikace, AI chat | Python (Flask) |
| `sentinel-agent` | Démon na každém sledovaném stroji; spouští kontroly a posílá výsledky Sentinelu | Python |
| `sentinel-alert` | Bezpečnostní uzel: události fail2ban a honeypotu, mapa útoků, kontroly služeb | Python (FastAPI) |
| `sentinel-plugins` | Volitelné detektory logů, instalované jako samostatný balíček | Python |
| `sentinel-docs` | Tato dokumentace (MkDocs); zobrazuje se i přímo v Sentinelu | Markdown |
| `sentinel-console` | Terminálový klient (TUI) pro Sentinel | Python (Textual) |
| `sentinel-overhealth` | Sběrač typu pull: přihlásí se na stroje přes SSH a zapisuje logy pro detektory | Python |
| `sentinel-hw` | Hardwarový ukazatel stavu pro Raspberry Pi (LED, tlačítka) | Python |
| `sentinel-app` | Mobilní a desktopový klient | Flutter |
| `sentinel-aegis` | Démon síťové sondy (Suricata na mostu v cestě provozu, hlásí Sentinelu) | — |
| `sentinel-ai-gateway` | Jeden endpoint kompatibilní s OpenAI před několika backendy modelů (ve vývoji, zatím bez vydání) | Python |

```mermaid
flowchart LR
    AG[sentinel-agent] -->|HTTPS| S[Sentinel]
    AL[sentinel-alert] -->|HTTPS| S
    OH[sentinel-overhealth] -->|logy| S
    PL[sentinel-plugins] -.->|detektory| S
    DO[sentinel-docs] -.->|dokumentace| S
    S --> UI[Webové UI]
    S --> CO[console / app]
    S --> HW[sentinel-hw]
```

## Vývojové prostředí

### Požadavky

- Linux (server i agent čtou `/proc`, systemd a podobně).
- Python 3.10 nebo novější pro server (nejstarší Python určuje nejpřísnější závislost; NumPy 2.2 vyžaduje 3.10). Samotný agent běží i na mnohem starších interpretech.
- Git. Node.js je potřeba jen pro volitelné kontroly JavaScriptu.

### Server Sentinel

```bash
git clone <repository-url>/Sentinel.git
cd Sentinel
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
pip install pytest
```

!!! warning "Pro testy vždy nastavte `SENTINEL_DB_DIR`"
    Adresář databáze je ve výchozím stavu `/var/lib/sentinel`. Import `sentinel.state` v něm otevře spojení. Na vývojovém stroji tento adresář obvykle neexistuje nebo do něj nejde zapisovat, nasměrujte ho proto do dočasného adresáře:

    ```bash
    export SENTINEL_DB_DIR=$(mktemp -d)
    ```

    Testy, které databázi potřebují, si vytvářejí vlastní dočasný soubor SQLite, takže se nikdy nedotknou skutečných dat.

### Spuštění Sentinelu lokálně

Sentinel čte konfiguraci z `/etc/sentinel/config.yaml`. Zapisovatelná kopie v `<data_dir>/config.yaml` (výchozí `/opt/Sentinel/data/config.yaml`) má přednost, pokud existuje. Použijte k tomu jednorázový virtuální stroj nebo kontejner, ne stroj se skutečnou instalací.

```bash
sudo mkdir -p /etc/sentinel /var/log/sentinel/logs
sudo cp config.yaml.example /etc/sentinel/config.yaml
sudo editor /etc/sentinel/config.yaml      # nastavte web.password, web.secret_key, cesty
python -m sentinel --check-config          # 0 = OK, 1 = nalezeny problémy
SENTINEL_DB_DIR=$(mktemp -d) python -m sentinel
```

Pak otevřete `http://localhost:5050/` a přihlaste se pomocí `web.username` a `web.password`. Tento lokální účet je superadmin.

Užitečná nastavení pro testovací config:

| Klíč | Doporučení |
|---|---|
| `web.port` | `5050` (výchozí) |
| `log_dir` | adresář, do kterého můžete zapisovat testovací logy |
| `plugin_dir` | seznam: `sentinel/plugins` z repozitáře a klon `sentinel-plugins`, pokud potřebujete jeho detektory |
| `ldap.enabled` | `false` |
| AI backend | pokud nepracujete na AI funkcích, nechte ho nikam nemířit; UI funguje i tak |

Statické soubory se minifikují při startu Sentinelu, po změně JavaScriptu nebo CSS ho tedy restartujte (viz [Frontend](frontend.md#minifikace-pri-startu)).

### Ostatní komponenty

| Repozitář | Příprava |
|---|---|
| `sentinel-agent` | `pip install -r requirements.txt -r requirements-dev.txt` |
| `sentinel-alert` | `pip install -r requirements.txt -r requirements-dev.txt` (obsahuje `pytest-asyncio`) a `httpx` |
| `sentinel-plugins` | potřebuje klon Sentinelu: vedle sebe (`../Sentinel`), nebo nastavte `SENTINEL_SRC=/cesta/k/Sentinel` |
| `sentinel-docs` | `pip install mkdocs-material mkdocs-static-i18n` a pluginy uvedené v `mkdocs.yml` |
| `sentinel-console` | `pip install -r requirements.txt` |

## Spouštění testů

| Repozitář | Příkaz | Poznámky |
|---|---|---|
| `Sentinel` | `SENTINEL_DB_DIR=$(mktemp -d) python -m pytest tests/ -q` | celá sada; právě tu spouští CI |
| `Sentinel` | `bash tests/run_tests.sh` | rychlá podmnožina (safety, config, state, security, lifecycle…) |
| `sentinel-agent` | `python -m pytest` | `pytest.ini` nastavuje `testpaths = tests`; agent se staví bez čtení svého configu |
| `sentinel-alert` | `python -m pytest tests/ -q` | potřebuje `pytest-asyncio`; bez něj asynchronní testy selžou |
| `sentinel-plugins` | `python -m pytest tests/ -q` | přeskočí se (neselže), když nenajde klon Sentinelu |
| `sentinel-docs` | `python -m pytest -q tests` | spouští `mkdocs build --strict`: rozbité odkazy, chybějící stránky a špatné kotvy selžou |
| `sentinel-console` | `python -m pytest tests/ -q` | |
| `sentinel-hw` | `python -m pytest tests/ -q` | hardware je nahrazený mocky, běží bez Raspberry Pi |

Některé testy Sentinelu se samy přeskočí, když chybí volitelná závislost (například `chromadb` nebo `flask_socketio`). Lokálně je přeskočení v pořádku; CI instaluje vše z `requirements.txt`.

### Průběžná integrace

Repozitář Sentinel má workflow v `.gitea/workflows/ci.yml`, který běží při každém push a pull requestu:

1. instalace `requirements.txt` a `pytest`,
2. `node --check` nad hlavními skripty,
3. `ruff check` (jen varování),
4. `pip-audit` nad závislostmi (jen varování),
5. celá sada testů se `SENTINEL_DB_DIR` mířícím do dočasného adresáře.

`make test` spustí lokálně podobnou sadu (syntaxe JavaScriptu, ESLint `no-redeclare`, ruff, `tests/run_tests.sh`).

### Hlídací testy

Několik testů netestuje jednu funkci, ale hlídá celou třídu chyb. Když některý selže, obvykle ukazuje na skutečnou vadu, která by se jinak projevila až v prohlížeči.

| Test | Co hlídá |
|---|---|
| `tests/test_onclick_handlers.py` | Každý `onclick="fn(…)"` (a další obsluhy `on*`) v šablonách, JavaScriptu i HTML skládaném v Pythonu jmenuje funkci, která ve frontendu existuje. Jinak klik skončí tichým `ReferenceError` |
| `tests/test_i18n_klice.py` | Oba jazyky v `i18n.js` mají stejné klíče, každý klíč použitý přes `t('…')` nebo `data-i18n` existuje a `{zástupné symboly}` sedí |
| `tests/test_config.py::…test_every_template_min_asset_is_generated` | Každý `.min.js`, který šablona načítá, se při startu vyrábí (nebo existuje jako soubor). Chybějící by nechal UI prázdné |
| `tests/test_config.py::…test_minifiers_in_requirements` | `rjsmin` a `rcssmin` jsou v `requirements.txt` |
| `tests/test_config.py::…test_every_read_key_is_in_known_keys` | Každý klíč, který loader configu čte, je i v `_KNOWN_KEYS`. Jinak ho loader přeskočí jako „neznámý“ a volba tiše nic nedělá |
| `tests/test_ui_escaping.py` | Hodnoty vkládané do HTML ze serveru jsou escapované |
| `sentinel-docs/tests/test_docs.py` | Dokumentace se postaví s `--strict` |

!!! note "Přidání volby configu"
    Načtěte ji v `config.py` **a** přidejte její jméno do `_KNOWN_KEYS`, přidejte ji s komentářem do `config.yaml.example` a zdokumentujte. Pokud druhý krok zapomenete, zachytí to test známých klíčů.

## Zásady pro kód

- **Malé, cílené změny.** Měňte, co úkol potřebuje; v témže commitu nepřeformátovávejte ani nerefaktorujte nesouvisející kód.
- **Držte okolní styl.** Kód míchá anglické a české identifikátory a komentáře; zachovejte to, co soubor už používá.
- **Základy bezpečnosti:**
    - žádné přihlašovací údaje v kódu ani v příkladech; config podporuje zástupné symboly `{SECRET:ENV_VAR}`,
    - příkazy SSH skládejte jen přes `ssh_utils`, nikdy spojováním řetězců,
    - escapujte každou hodnotu v HTML skládaném v Pythonu (`html.escape()`),
    - nové endpointy chraňte `@requires_auth` a u všeho, co mění stav, kontrolujte `g.user_role`.
- **Ke každé opravě test.** Nejdřív napište test, který chybu reprodukuje, pak ji opravte.
- **Diagnostika nesmí shodit službu.** Validace a vlastní kontroly problémy zalogují a pokračují s bezpečnými výchozími hodnotami.

## Verzování

Všechny komponenty používají **kalendářní verze** ve tvaru `YYYY.MM.NNN`, například `2026.12.004`: rok, měsíc a pořadové číslo v rámci měsíce. Číslo říká, *kdy* vydání vzniklo, ne jak velká je změna; nejde o sémantické verzování.

| Repozitář | Kde je verze |
|---|---|
| `Sentinel` | `VERSION` v `sentinel/config.py` |
| `sentinel-agent`, `sentinel-docs`, `sentinel-overhealth` | soubor `VERSION` v kořeni repozitáře |
| `sentinel-alert` | `VERSION` v `conf.py` |
| `sentinel-plugins` | `VERSION` ve `version.py` |

Každá komponenta má **vlastní** řadu, takže různá čísla u různých komponent jsou normální. Každé vydání přidá záznam na začátek `HISTORY.md` komponenty (pokud ho má), který popisuje, co se změnilo pro uživatele:

```markdown
## v2026.12.005

- **Krátký název změny** — co uživatel uvidí a proč na tom záleží.
```

Vydání jde v tomto pořadí: dokončit a otestovat změnu, zvýšit verzi v jejím jediném zdroji, přidat záznam do `HISTORY.md`, commit, tag `v<verze>`, sestavit balíčky.

## Balíčky

Komponenty se distribuují jako balíčky `.deb` a `.rpm`. Protože je kód čistý Python, pokryje **jeden balíček nezávislý na architektuře pro každý formát** (`noarch` RPM, `all` deb) všechny podporované distribuce; liší se jen metadata závislostí.

Komponenty se dělí do tří tříd podle toho, odkud pocházejí jejich závislosti:

| Třída | Závislosti | Co balíček dělá |
|---|---|---|
| native | dostupné v repozitářích distribuce | deklaruje je jako závislosti balíčku; instaluje se bez přístupu k síti |
| venv | jen na PyPI | poinstalační skript vytvoří virtuální prostředí v instalačním adresáři a nainstaluje do něj `requirements.txt` |
| files | žádné | jen kopíruje soubory (například detektory) |

Co to znamená pro přispěvatele:

- **Nová závislost Pythonu u komponenty třídy venv musí být v `requirements.txt`**, s pevnou verzí. Cokoli instalovaného ručně nebo jen instalačním skriptem v prostředí balíčku chybí.
- Balíčky obsahují kód, unit systemd a výchozí data, nikdy lokální konfiguraci, databáze, klíče, `.git` ani `__pycache__`.
- Konfigurace patří do `/etc/…` a běhová data do `/var/lib/…`; kód nesmí zapisovat vedle sebe.
- Kde je komponenta nainstalovaná z balíčku, aktualizujte ji balíčkem, ne kopírováním souborů přes ni. Správce balíčků by jinak při příštím upgradu vrátil staré soubory.

## Zprávy commitů

Popisujte **změnu**, ne prostředí, ve kterém byla vyzkoušená.

| Dobře | Špatně |
|---|---|
| `fix: findings list keeps open comment rows on refresh` | `fix: works on web01 now` |
| `feat(agent): range syntax in allowed_ports` | `deployed to 12 servers, 400 alerts less` |
| `docs: API reference for /api/overview` | `quick fix for the box in room 2` |

- První řádek: krátké shrnutí s prefixem typu (`fix:`, `feat:`, `docs:`, `test:`, `chore:`), volitelně s oblastí.
- Tělo (volitelné): *proč* byla změna potřeba a jaké chování se mění.
- Nikdy neuvádějte názvy hostů, IP adresy, uživatelská jména, interní cesty nasazení, verze balíčků produkčních strojů ani provozní čísla (počty upozornění, serverů, uživatelů). Repozitáře jsou veřejné; historii commitů je po push velmi těžké vyčistit.
- Nikdy necommitujte tajemství, databáze, skutečné konfigurační soubory ani logy. Před commitem zkontrolujte `git diff --staged`.

## Viz také

- [Frontend](frontend.md)
- [Architektura](architecture.md)
- [API](api.md)
- [Detektory a pluginy](../components/plugins.md)
