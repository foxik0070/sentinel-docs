# Frontend

Tato stránka vysvětluje, jak je postavené webové rozhraní Sentinelu: jaké soubory existují, jak se stránka načítá, jak přicházejí živé aktualizace a jak přidat novou funkci UI od serverové cesty až po test.

Frontend je záměrně jednoduchý: **žádný build nástroj, žádný framework, žádné npm v provozu**. Je to jedna šablona Jinja2, několik souborů čistého JavaScriptu se sdíleným globálním prostorem a jeden stylopis. Část HTML skládá server v Pythonu (například karty nálezů), JavaScript stahuje JSON a vykresluje zbytek.

!!! info "Kde je kód"
    Všechny cesty na této stránce jsou relativní k balíku `sentinel/` v repozitáři Sentinel. Celkový obraz serveru najdete v [Architektuře](architecture.md), endpointy, které UI volá, v [API](api.md).

## Mapa souborů

| Soubor | Co dělá |
|---|---|
| `templates/index.html` | Kostra jednostránkové aplikace: hlavička, postranní panel, všechna okna, chat. Načítá každý skript s `defer` a `?v=<subversion>` |
| `templates/login.html` | Přihlašovací stránka (samostatná, bez skriptů aplikace) |
| `static/i18n.js` | Slovník překladů (`cs` a `en`), `t()`, `applyI18n()`, přepínač jazyka a `MutationObserver`, který překládá HTML ze serveru |
| `static/script-base.js` | Sdílené základy načítané hned po i18n: toasty, formát času, pomocníci pro závažnost, vlastní dialogy (`_uiConfirm`, `_uiPrompt`), klávesnice a tlačítko Zpět v oknech, registrace service workeru |
| `static/script-core.js` | Obal `fetch` s CSRF, spojení Socket.IO, odznak spojení, motiv, dotazování na stav (`updateStatus`), chat |
| `static/script-modals.js` | Seznamy nálezů podle kategorie (`openIssuesModal`, `refreshModalIssuesContent`), čekající akce, připojení klienti |
| `static/script-messages.js` | Zprávy mezi lidmi (`openMessages`), počet nepřečtených v záhlaví |
| `static/script-agents.js` | Agenti a satelity: registrace, tabulka agentů, detail agenta |
| `static/script-ui.js` | Dashboard, grafy, nástroje, nastavení, notifikace, detail fronty a spojení, mnoho menších oken |
| `static/script-overview.js` | Přehled (dlaždice, „Co teď řešit“, souhrn) z `/api/overview`; `_mainTab()` přepíná mezi přehledem, chatem a Security Center |
| `static/script-status.js` | Čtyři odznaky v záhlaví, okno „Stav částí“ a čísla v nabídce; počítá je z dat, která stránka už má, bez vlastního požadavku |
| `static/script-seccenter.js` | Security Center: stránka a okno jednoho stroje; pohled je uložený v adrese (`#security?…`) |
| `static/script-incidents.js` | Jednotný seznam incidentů s filtry, uloženými pohledy a postranním panelem s radou, akcemi a časovou osou; odkazy `#issue/<klíč>` a `#find/<text>` |
| `static/script-nav.js` | Paleta příkazů (Ctrl+K), karta hostu, lišta ikon |
| `static/script-duty.js` | Služby dne: odznak a měsíc; načítá se, jen když jsou služby nastavené |
| `static/script-mobile.js` | Rozložení pro telefon: spodní lišta, gesta na kartách |
| `static/script-docs.js` | Vestavěný prohlížeč dokumentace (menu, hledání, kapitoly, Mermaid) |
| `static/style.css` | Všechny styly: CSS proměnné, světlý/tmavý režim, barvy závažnosti, rozložení, zlomy pro telefon |
| `static/sw.js` | Service worker pro instalovatelnou aplikaci (PWA) |
| `static/socket.io.js` | Klient Socket.IO |
| `static/chart.min.js`, `qrcode.min.js`, `sortable.min.js` | Knihovny třetích stran (grafy, QR kódy pro 2FA a telefony, přetahování) |
| `static/vendor/` | Knihovny třetích stran načítané na vyžádání: `mermaid-<verze>.js`, `highlight-<verze>.js` (zvýraznění kódu), `leaflet-<verze>.js` + `world-countries.geojson` (mapa agentů), `swagger-ui-bundle-<verze>.js` (`/api/docs`) |
| `static/fa.min.css`, `static/webfonts/` | Písmo s ikonami, servírované lokálně |
| `static/icons/`, `favicon.svg` | Ikony aplikace (PWA, záložka prohlížeče) |
| `routes/*.py` | Blueprinty Flasku; některé vracejí kusy HTML (viz [HTML ze serveru](#html-ze-serveru)) |
| `theme.py` | Předvolby motivů a vlastní barvy uživatele, server je vkládá do stránky |
| `finding_advice.py` | Texty „Proč to vadí“ a „Co s tím“ podle detektoru, v obou jazycích |
| `docs_view.py`, `routes/docs.py` | Serverová část prohlížeče dokumentace |

!!! warning "Generované soubory"
    `script-*.min.js`, `i18n.min.js` a `style.min2.css` se **generují při startu** a git je ignoruje. Nikdy je neupravujte; upravte zdrojový soubor a restartujte.

    `chart.min.js`, `qrcode.min.js`, `sortable.min.js` a vše ve `static/vendor/` jsou **verzované soubory třetích stran**. Sentinel je neumí vyrobit znovu. Nikdy je nemažte zástupným vzorem jako `static/*.min.js`; pro vynucení nového vygenerování mažte jen `script-*.min.js` a `i18n.min.js`.

## Jak se stránka načítá

```mermaid
sequenceDiagram
    participant B as Prohlížeč
    participant F as Flask
    participant S as Socket.IO
    B->>F: GET /
    F-->>B: index.html + CSS motivu
    B->>F: GET /static/*.min.js?v=…
    F-->>B: skripty (cache 1 rok)
    B->>B: i18n, base, core, …
    B->>S: připojení
    B->>F: GET /api/status_check
    F-->>B: počty, odznaky
    B->>F: GET /api/overview
    F-->>B: data přehledu
```

1. `GET /` vyžaduje přihlášení (`@requires_auth`). Server vykreslí `index.html` s rolí uživatele, CSRF tokenem v tagu `<meta>` a motivem uživatele jako inline CSS, takže stránka neprobliká výchozím tmavým motivem.
2. Skripty se načítají s `defer` v pevném pořadí: knihovny, `i18n.min.js`, `script-base.min.js`, `script-core.min.js`, pak skripty jednotlivých funkcí. Všechny sdílejí globální prostor, takže funkci definovanou v jednom souboru lze volat z jiného nebo z atributu `onclick`.
3. Každá statická URL nese `?v=<subversion>`. Statické soubory se posílají s `Cache-Control: immutable` na rok; nová verze změní řetězec dotazu a prohlížeč stáhne nový soubor.
4. Při `DOMContentLoaded` použije `i18n.js` zvolený jazyk a začne sledovat DOM, `script-core.js` otevře spojení Socket.IO a začne se dotazovat na stav.

### Minifikace při startu

Když Sentinel startuje (`python -m sentinel`), zmenší skripty a stylopis pomocí `rjsmin` a `rcssmin` (oba v `requirements.txt`):

| Zdroj | Výsledek |
|---|---|
| `script-core.js`, `script-ui.js`, … (každý `script-*.js`) | `script-*.min.js` |
| `i18n.js` | `i18n.min.js` |
| `style.css` | `style.min2.css` |

Když minifikace selže (například chybí minifikátor), **zkopírují se nezmenšené soubory pod očekávanými jmény**. Pomalejší stránka je lepší než stránka, kde každý skript vrací 404.

Seznam souborů je v `__main__.py`. Když přidáte nový `script-*.js`, přidejte ho do tohoto seznamu **i** do `index.html`; test kontroluje, že každý `.min.js`, na který šablona odkazuje, někdo vyrábí (viz [Hlídací testy](contributing.md#hlidaci-testy)).

## Živé aktualizace

Sentinel kombinuje kanál s odesíláním ze serveru a pravidelné dotazování:

| Mechanismus | Použití |
|---|---|
| Události Socket.IO `new_alert`, `issue_resolved` | Něco se změnilo: hned obnovit počty ve stavu |
| Událost Socket.IO `people_message` | V konverzaci je něco nového; text v ní není, stránka si ho načte z `/api/messages` |
| Událost Socket.IO `ai_alert` | AI upozornění |
| Událost Socket.IO `new_issue` | Posílá se u každého nového nálezu; webové UI ji neposlouchá (pokryje to dotazování), mobilní aplikace ji používá pro upozornění na pozadí |
| Dotazování přes `setInterval` | Stav každých 30 s, otevřený seznam nálezů každé 3 s, čekající akce a klienti každých 5 s, přehled každých 60 s |
| `BroadcastChannel('sentinel_status')` | Obnoví se i ostatní záložky téhož prohlížeče |

```mermaid
flowchart LR
    D[Detektor / agent] --> SP[save_problem]
    SP --> DB[(SQLite)]
    SP --> E[Socket.IO emit]
    E --> C[script-core.js]
    C --> U[updateStatus]
    U --> A["/api/status_check"]
    T[Časovač 3 s] --> R[refreshModal…]
    R --> H["/api/modal_issues"]
    H --> M[Obsah okna]
```

Událost Socket.IO nese málo dat. Je to signál; prohlížeč se pak zeptá API na aktuální stav. Když socket spadne (proxy, uspání, síť), dotazování drží stránku správnou, jen pomaleji. Ztracené spojení hlásí první odznak v záhlaví; stav socketu ukazuje řádek *Připojení a server* v okně „Stav částí“.

!!! note "Socket.IO za reverzní proxy"
    Klient začíná s long pollingem a přepne na WebSocket. Proxy musí předávat hlavičku `Upgrade`; viz návod k nasazení.

!!! note "Socket vyžaduje přihlášení"
    Server odmítne spojení Socket.IO bez platné relace, API klíče nebo jména a hesla (Basic) a přijímá jen požadavky ze stejného původu (výjimky v `socketio_allowed_origins`). Stránka používá svou session cookie, takže v `script-core.js` není potřeba nic navíc. Viz [API — události Socket.IO](api.md#udalosti-socketio).

### Obnova, která neztratí rozdělanou práci

Otevřená okna překreslují obsah každých pár sekund náhradou `innerHTML`. Bez péče by to zavíralo nabídky a zahazovalo rozepsaný text. `refreshModalIssuesContent(true)` proto:

1. **Přeskočí** automatickou obnovu, když uživatel pracuje: fokus v poli, textové oblasti nebo výběru, text ve filtru, otevřená paleta barev, nabídka odložení nebo nabídka akcí, rozbalený inline detail nebo běžící výsledek AI.
2. **Zapamatuje si stav před překreslením a po něm ho obnoví**:
    - které sbalitelné skupiny (`<details data-group-key="…">`) byly otevřené či zavřené,
    - otevřené řádky inline komentáře, jejich text, pozici kurzoru a fokus,
    - pozici posunu obsahu okna i vnitřních posuvných oblastí.

Stejný vzor použijte v každém novém okně, které se samo obnovuje: dejte rozbalovacím prvkům **stabilní klíč** (`data-group-key`, id odvozené z klíče nálezu), před náhradou HTML posbírejte stav a po ní ho obnovte.

## HTML ze serveru

Karty nálezů se neskládají v JavaScriptu. `routes/issues_render.py` je vykresluje v Pythonu (`generate_modal_issues_html`) a `/api/modal_issues/<channel>` vrací `{"html": "…"}`. Logika karty (závažnost, kategorie, doba trvání, štítky, komentáře, nabídka akcí) je tak na jednom místě pro všechny seznamy.

Pravidla pro HTML skládané v Pythonu:

- **Escapujte každou hodnotu** z dat pomocí `html.escape()`. Řádky logů, názvy hostů i komentáře jsou nedůvěryhodné.
- **Každý `onclick="fn(…)"` musí jmenovat funkci, která v JavaScriptu existuje.** Hlídá to test.
- **Text k překladu** nese `data-i18n="klic"` a jako obsah český text. Python jazyk uživatele nezná; prohlížeč kus HTML přeloží při vložení (viz níže). Samotné texty nálezů lokalizuje server podle parametru `?lang=`.

## Otázky na uživatele

Nepoužívejte `confirm()` a `prompt()` prohlížeče; `tests/test_ui_dialogs.py` je odmítne. `script-base.js` má náhrady, které vracejí promise:

```javascript
if (!(await _uiConfirm(text, {danger: true, okText: t('dlg_delete')}))) return;
const name = await _uiPrompt(text, '', {okText: t('dlg_save')});   // null = zrušeno
```

- **Vždy `await`.** Promise je vždy pravdivý, bez něj by akce proběhla bez odpovědi.
- Stránka se během otázky nezastaví. Co z ní potřebujete, přečtěte **před** otázkou.
- `okText` pojmenuje akci (*Smazat*, *Zablokovat*), ne „OK“. `danger: true` označí akci, kterou nejde vrátit, a dá výběr na *Zrušit*.
- Když jde akce vrátit, neptejte se: proveďte ji a nabídněte v toastu **Zpět**.

## Překlady (i18n)

UI je celé česky (výchozí) a anglicky. Jazyk se ukládá pro každý prohlížeč do `localStorage` pod `sentinel_lang`.

| Kde je text | Jak se překládá |
|---|---|
| JavaScript | `t('klic')` nebo `t('klic', {n: 5})` pro zástupné symboly `{n}` |
| Statické HTML v `index.html` | `data-i18n="klic"`, `data-i18n-placeholder="klic"`, `data-i18n-title="klic"` |
| HTML ze serveru | Stejné atributy; `MutationObserver` nad `document.body` přeloží každý přidaný uzel, když jazyk není čeština |

`t()` hledá klíč v aktuálním jazyce, pak v češtině a nakonec vrátí samotný klíč. Přepnutí jazyka znovu použije překlady a vyvolá událost `sentinel:lang`, takže kód, který skládá text v JavaScriptu, se může překreslit.

!!! tip "Klíče v obou jazycích"
    Každý nový klíč přidejte do **obou** bloků `cs` i `en` v `i18n.js` se stejnými `{zástupnými symboly}`. Test `test_i18n_klice` selže, když použitý klíč v některém jazyce chybí nebo se zástupné symboly liší.

## Styly a motivy

`style.css` stojí na CSS proměnných na `:root` (výchozí je tmavý režim) a jejich přepisech pod `body.light-mode`.

| Proměnné | Význam |
|---|---|
| `--bg`, `--panel`, `--card-bg`, `--input-bg`, `--border` | Plochy |
| `--text`, `--text-main`, `--text-muted` | Text |
| `--accent`, `--success`, `--error`, `--warning` | Akcenty a stavy |
| `--sev-critical`, `--sev-high`, `--sev-medium`, `--sev-low` | Barvy závažnosti, používají je třídy `.sev-*`, čipy, odznaky a proužky karet |

Motivy pocházejí z `theme.py`: předvolby (`auto`, `dark`, `light` a několik barevných) a volitelné vlastní barvy uživatele. Server vkládá zvolené proměnné jako inline CSS. `auto` se řídí operačním systémem (`prefers-color-scheme`) a přepne se živě, když se přepne systém.

Když přidáváte styly:

- používejte proměnné, nikdy natvrdo zadané barvy, aby fungoval každý motiv;
- nikdy nenechávejte význam jen na barvě: závažnost má vždy i ikonu a textový štítek;
- zkontrolujte rozložení na šířce telefonu (kolem 390 px); zlom pro telefon je 768 px.

## Bezpečnostní hlavičky

Každá odpověď dostává bezpečnostní hlavičky z `chat_service.py`:

| Hlavička | Hodnota (shrnutí) |
|---|---|
| `Content-Security-Policy` | `default-src 'self'`; `script-src 'self' 'unsafe-inline'`; `style-src 'self' 'unsafe-inline'`; `font-src 'self'`; `img-src 'self' data: blob:`; `connect-src 'self' ws: wss:`; `frame-ancestors 'none'` — žádné CDN povolené není |
| `X-Frame-Options` | `DENY` |
| `X-Content-Type-Options` | `nosniff` |

Praktické důsledky:

- `fetch()` i WebSockety dosáhnou jen na samotný server Sentinelu. Volání API třetích stran z prohlížeče jsou blokovaná; je-li potřeba, dělejte je na serveru.
- Nové knihovny servírujte **lokálně** ze `static/` nebo `static/vendor/`; skript nebo styl z CDN CSP zablokuje. UI musí fungovat i v sítích bez přístupu k internetu.
- Stejné pravidlo platí pro mapu agentů: místo dlaždic kreslí Leafletem přibalené obrysy států (Natural Earth) a polohu agentů zjišťuje server z lokální databáze GeoLite2 (`geoip_db`).
- Požadavky měnící stav (`POST`, `PUT`, `DELETE`) potřebují CSRF token. Obal `fetch` v `script-core.js` přidá hlavičku `X-CSRF-Token` automaticky, používejte tedy obyčejné `fetch()`.

## Instalovatelná aplikace (PWA)

| Část | Chování |
|---|---|
| `/manifest.webmanifest` | Generuje ho `routes/main.py`: název (s názvem instance), ikony, barvy. Posílá se bez přihlášení |
| `/sw.js` | Posílá se z kořene, aby řídil celou aplikaci. Registruje ho `script-base.js` jen v zabezpečeném kontextu (HTTPS nebo localhost) |
| Cache | **Jen** verzované statické soubory (`/static/…?v=…`). HTML stránky a odpovědi API se nikdy neukládají: monitorovací nástroj nesmí ukazovat stará data jako aktuální |
| Bez sítě | Neúspěšná navigace na stránku ukáže krátkou stránku „server není dostupný“ s tlačítkem pro nový pokus |

## Vestavěný prohlížeč dokumentace

Sentinel ukazuje tuto dokumentaci přímo v UI (nabídka *Nástroje → Dokumentace*). Markdown pochází z balíku `sentinel-docs`; nic se nestahuje z internetu.

```mermaid
flowchart LR
    MD[docs/*.md] --> DV[docs_view.py]
    MK[mkdocs.yml nav] --> DV
    DV --> R["/api/docs/*"]
    R --> JS[script-docs.js]
    JS --> V[Okno dokumentace]
    JS -. líně .-> MM["vendor/mermaid"]
```

- `docs_view.py` najde adresář dokumentace (`DOCS_DIR` v configu), sestaví menu z `nav` v `mkdocs.yml` včetně českých názvů, vykreslí stránku pomocí Python-Markdown a prohledává text. Český obsah je v `*.cs.md`; když stránka českou verzi nemá, ukáže se anglická s upozorněním.
- `routes/docs.py` poskytuje `/api/docs/nav`, `/api/docs/page`, `/api/docs/search` a `/api/docs/asset`.
- `script-docs.js` kreslí menu, seznam kapitol se scroll-spy, hledání a přímé odkazy `#docs/<stranka>:<kapitola>`.
- Bloky kódu označené `mermaid` vykreslí knihovna Mermaid ze `static/vendor/`. Skript se **načte, jen když stránka diagram obsahuje**.

!!! note "Podporovaný Markdown"
    Prohlížeč používá Python-Markdown s `tables`, `fenced_code`, `toc`, `admonition`, `attr_list`, `def_list` a `footnotes`. Funkce MkDocs Material, například záložky obsahu, se tam nevykreslí, proto je dokumentace nepoužívá.

## Přidání funkce UI od začátku do konce

Příklad přidá tlačítko, které ukáže, kolik nálezů má host. Stejné kroky platí pro jakoukoli funkci.

```mermaid
flowchart LR
    A[1 Cesta] --> B[2 Šablona]
    B --> C[3 JavaScript]
    C --> D[4 Klíče i18n]
    D --> E[5 Testy]
    E --> F[6 Restart, kontrola]
```

**1. Cesta.** Přidejte endpoint do blueprintu, kterému oblast patří (zde `routes/issues_*.py`). Chraňte ho a u všeho, co mění stav, kontrolujte roli.

```python
@bp.route('/api/issues/host_count/<host>')
@requires_auth
def api_issues_host_count(host):
    n = sum(1 for i in state.get_active_issues() if i.get('host') == host)
    return jsonify({"host": host, "count": n})
```

**2. Šablona.** Přidejte prvek do `templates/index.html`. Text dostane klíč `data-i18n` a jako obsah český text.

```html
<button onclick="showHostCount('web01')" data-i18n-title="hc_title" title="Počet nálezů">
  <i class="fa-solid fa-hashtag"></i> <span data-i18n="hc_button">Nálezy hostu</span>
</button>
```

**3. JavaScript.** Funkci dejte do skriptu té oblasti (zde `script-ui.js`). Používejte `fetch()` (obal s CSRF je automatický), `t()` pro texty a escapujte hodnoty, které vkládáte jako HTML.

```javascript
async function showHostCount(host) {
    const r = await fetch(`/api/issues/host_count/${encodeURIComponent(host)}`);
    if (!r.ok) { showToast(t('api_error'), 'error'); return; }
    const d = await r.json();
    showToast(t('hc_result', {host: d.host, n: d.count}), 'info');
}
```

Nový soubor skriptu potřebuje tři věci: soubor, položku v seznamu minifikace v `__main__.py` a tag `<script defer>` v `index.html`.

**4. Klíče překladů.** Přidejte klíče do obou bloků `static/i18n.js`:

```javascript
// cs: { …
    hc_button: 'Nálezy hostu',
    hc_title: 'Počet nálezů',
    hc_result: '{host}: {n} nálezů',
// en: { …
    hc_button: 'Host findings',
    hc_title: 'Number of findings',
    hc_result: '{host}: {n} findings',
```

**5. Testy.** Přidejte test cesty (nastavení testovacího klienta Flasku viz `tests/test_routes.py`) a spusťte celou sadu. Zbytek zkontrolují existující hlídací testy automaticky: cíl `onclick` existuje, klíče jsou v obou jazycích se shodnými zástupnými symboly a každý `.min.js` ze šablony se vyrábí.

```bash
SENTINEL_DB_DIR=$(mktemp -d) python -m pytest tests/ -q
```

**6. Kontrola v prohlížeči.** Restartujte Sentinel (skripty se minifikují při startu), načtěte stránku znovu, vyzkoušejte oba jazyky, světlý i tmavý motiv a šířku telefonu. Sledujte konzoli prohlížeče: `ReferenceError` nebo porušení CSP znamená, že něco chybí.

## Viz také

- [Přispívání](contributing.md): vývojové prostředí, testy, verzování
- [Architektura](architecture.md): serverové komponenty a tok dat
- [API](api.md): endpointy, které používá UI
- [Detektory a pluginy](../components/plugins.md): psaní detektoru
