# Reference API

Tato stránka popisuje rozhraní HTTP a Socket.IO serveru Sentinel: jak se přihlásit, jakou roli který endpoint vyžaduje a co vracejí nejpoužívanější endpointy. Každá cesta, kterou server registruje, je v některé z tabulek níže. Popisy mají jeden řádek; zdrojem pravdy je kód cest v `sentinel/routes/`.

!!! info "Související stránky"
    Role a účty vysvětluje [Přístup a role](../admin/access.md), registraci agentů [Agenti](../admin/agents.md), odchozí kanály [Kanály notifikací](../admin/channels.md). Jak toto API volá webové rozhraní, popisuje [Frontend](frontend.md).

## Základy

Základní URL
:   `https://sentinel.example.com` — server ve výchozím stavu poslouchá na portu `5050` a obvykle stojí za reverzní proxy s TLS.

Formát
:   JSON na vstupu i výstupu, pokud není uvedeno jinak. Některé pomocné endpointy UI vracejí fragmenty HTML (`{"html": "..."}`), exporty vracejí CSV, Markdown, HTML nebo YAML a streamovací endpointy Server-Sent Events.

Klíče nálezů v cestě
:   Endpointy s `<key_b64>` berou klíč nálezu (například `AGENT|web01|agent_disk_monitor`) zakódovaný v Base64. Výsledek URL-enkódujte, standardní Base64 může obsahovat `/`, `+` a `=`.

Verze
:   `version` v `/api/status_check` je **kalendářní** verzování `YYYY.MM.NNN`, ne semver. Počítadlo se každý měsíc nuluje, porovnávejte ji proto jako n-tici celých čísel. Prázdná hodnota znamená „neznámá“, ne „stará“.

## Autentizace

`requires_auth` ověřuje přístupové údaje v tomto pořadí: API klíč, relace prohlížeče, HTTP Basic. Co se shoduje první, určuje roli požadavku.

| Metoda | Jak ji poslat | Typické použití | CSRF |
|---|---|---|---|
| API klíč | hlavička `X-API-Key: <klíč>` | Skripty, integrace, mobilní aplikace | není potřeba |
| Cookie relace | cookie `session` z `POST /login` | Webové rozhraní | hlavička `X-CSRF-Token` u POST/PUT/DELETE/PATCH |
| HTTP Basic | `Authorization: Basic …` | Záložní cesta pro lokální nebo LDAP účty | není potřeba |
| Token agenta | `Authorization: Bearer <token agenta>` | Jen `/api/v1/agent/ingest` | není potřeba |
| Token webhooku | `Authorization: Bearer`, podpis HMAC nebo `?token=` | Jen `/api/inbound/*` | není potřeba |

```bash
# API klíč (doporučeno pro skripty)
curl -H "X-API-Key: $SENTINEL_KEY" https://sentinel.example.com/api/v1/issues

# HTTP Basic (odmítnuto u účtů se zapnutým 2FA)
curl -u alice:secret https://sentinel.example.com/api/status_check

# Relace jako v prohlížeči: přihlášení formulářem, pak opakované použití cookie.
# Požadavky měnící stav potřebují i CSRF token z <meta name="csrf-token"> hlavní stránky.
curl -c jar.txt -d "username=alice&password=secret" https://sentinel.example.com/login
curl -b jar.txt https://sentinel.example.com/api/status_check
```

Co je dobré vědět:

- **`/api/login` neexistuje.** Přihlášení je HTML formulář `POST /login` (pole `username`, `password`). Se zapnutým 2FA server odpoví druhým formulářem a kód jde na `POST /login/totp` (pole `totp_code`).
- Relace vyprší po `security.session_max_hours` (výchozí 12 h) bez ohledu na aktivitu. Superadmin může relaci zneplatnit (`DELETE /api/sessions/<id>`).
- Roli změněnou superadminem dostane přihlášený uživatel do pěti minut; relace si roli z databáze načítá nejvýš jednou za 5 min.
- HTTP Basic je odmítnuto u účtů se zapnutým TOTP — použijte webové přihlášení nebo API klíč.
- Klientský klíč instance (`/var/lib/sentinel-commander/client_api_key`, používá ho mobilní aplikace) odpovídá roli `superadmin`. Zacházejte s ním jako s heslem roota.
- `ip_whitelist` v `config.yaml` umí omezit každou roli na rozsahy CIDR; požadavek odjinud dostane `403`.
- Klíč posílejte v hlavičce, nikdy v URL. Jedinou výjimkou je `/api/logs/tail/…`, který kvůli streamovacím klientům přijímá i `?api_key=`.

```mermaid
sequenceDiagram
    participant B as Prohlížeč
    participant S as Skript
    participant SV as Sentinel
    participant DB as Databáze
    B->>SV: POST /login (username, password)
    SV->>DB: ověření lokálního účtu / LDAP, načtení role
    alt TOTP zapnuto
        SV-->>B: formulář TOTP
        B->>SV: POST /login/totp (totp_code)
    end
    SV-->>B: Set-Cookie session (role, vznik, id relace)
    B->>SV: POST /api/... + cookie + X-CSRF-Token
    SV->>SV: relace zneplatněna? starší než session_max_hours? CSRF platné?
    SV-->>B: 200 / 401 / 403
    S->>SV: GET /api/v1/issues + X-API-Key
    SV->>DB: verify_api_key -> scope
    SV->>SV: scope -> role (+ viditelnost ROOT)
    SV-->>S: 200 JSON / 401 (špatný klíč) / 429 (příliš mnoho špatných klíčů)
```

Telefon zaregistrovaný k účtu umí také podepsat jednotlivý požadavek (hlavičky `X-Phone-Key`, `X-Phone-Nonce`, `X-Phone-Expires`, `X-Phone-Signature`); přijmou ho jen vyjmenované [akce](../admin/access.md#klic-telefonu) a podepsaný požadavek se posuzuje jen podle podpisu.

### Role a scopy

Role od nejslabší: `viewer` < `operator` < `admin` < `superadmin`. V tabulkách níže **kdokoli** znamená libovolného přihlášeného volajícího (včetně čtecího klíče); **operator** znamená jakoukoli roli kromě `viewer`.

API klíč nedědí roli uživatele, který ho vytvořil. Role se odvozuje ze **scope** klíče:

| Scope | Role požadavku | Vidí kanál ROOT | Kdo ho smí vydat |
|---|---|---|---|
| `read` | `viewer` | ne | admin, superadmin |
| `read:issues` | `viewer` | ne | admin, superadmin |
| `read:root` | `viewer` | **ano** | admin, superadmin |
| `read:display` | jen `GET /api/display` | ne | admin, superadmin |
| `write` | `admin` | ano | superadmin |
| `write:actions` | `admin` | ano | superadmin |
| `admin:users` | `superadmin` | ano | superadmin |
| `admin` (starší) | `superadmin` | ano | superadmin |

!!! warning "Kanál ROOT mizí potichu"
    Se scopem `read` nebo `read:issues` nálezy z kanálu ROOT v odpovědích prostě chybějí — bez chyby a bez příznaku. Když je čtecí nástroj potřebuje vidět, použijte `read:root`. Neznámý scope spadne na `viewer`.

Klíč, který vytvořil člověk, je v záznamech veden pod jeho jménem: `jan (telefon)` v auditním záznamu, u převzatých a vyřešených nálezů, komentářů a příkazů. Práva má podle svého rozsahu, nikdy větší, než má jeho tvůrce teď. Nastavení a data uložená pro uživatele (historie chatu, vzhled, pořadí nálezů, záznam notifikací) má klíč vlastní. Klíč bez tvůrce je veden jako `apikey:<název>`.

Admin vidí a ruší jen klíče, které sám vytvořil; superadmin vidí všechny. Tajemství se vrací jen jednou, při vytvoření.

### Chyby a limity

| Stav | Význam |
|---|---|
| `400` | Neplatný parametr nebo tělo (`{"error": "..."}`) |
| `401` | Nepřihlášeno. Požadavky s `X-Requested-With: XMLHttpRequest` dostanou JSON, ostatní přesměrování na `/login` |
| `403` | Přihlášeno, ale role nestačí, chybí CSRF token (hlavička `X-CSRF-Error: 1`), IP je zablokovaná nebo mimo `ip_whitelist` |
| `404` | Neznámý objekt nebo vypnutá funkce (například `/api/autonomy`) |
| `429` | Překročen limit |
| `500` | Chyba serveru, `{"error": "..."}` |

| Limit | Výchozí | Klíč configu |
|---|---|---|
| Příjem od agentů (`/api/v1/agent/ingest`, `/api/v1/ingest/bulk`) | 600 požadavků/min na IP (ochrana proti záplavě) a 30 požadavků/min na ověřeného agenta | `security.rate_limit_ingest`, `security.rate_limit_ingest_host` |
| Příjem ze sond a stavu clusteru (`/api/aegis/ingest`, `/api/overwatch/ingest`) | 600 požadavků/min na IP; token v hlavičce musí patřit registrovanému stroji dřív, než se čte tělo (token v těle místo hlavičky: tělo nejvýš 64 KB) | — |
| Chat (`/api/chat`, `/api/chat/stream`) | 60 požadavků/min na IP | `security.rate_limit_chat` |
| Nahrání souboru (`/api/upload_file`) | 10 požadavků/min na IP | `security.rate_limit_upload` |
| Neplatné API klíče | 20 za minutu na IP, pak `429` | — |
| Neúspěšná přihlášení | 5 pokusů, pak je IP na 300 s zablokovaná | `security.login_max_attempts`, `security.login_ban_time` |

Adresy v `security.whitelist` limity ani blokace nepostihují.

Neočekávaná chyba odpoví krátkou větou a kódem; podrobnosti jsou jen v logu serveru (2026.12.199). `GET /api/v1/issues` nese také `assigned_to`, komu je nález přidělen.

## Endpointy

### Přihlášení, relace a 2FA

| Method | Path | Role | Popis |
|---|---|---|---|
| GET | `/` | kdokoli | Webové rozhraní (HTML) |
| GET, POST | `/login` | veřejné | Přihlašovací formulář; POST s `username`, `password` |
| POST | `/login/totp` | veřejné | Druhý krok přihlášení s `totp_code` (chráněno proti hádání) |
| POST | `/login/passkey/options` | veřejné, po hesle | Výzva pro přístupový klíč: tělo `{origin}` |
| POST | `/login/passkey` | veřejné, po hesle | Druhý krok přihlášení přístupovým klíčem místo kódu |
| GET | `/logout` | veřejné | Ukončí relaci a přesměruje na `/login` |
| GET | `/api/2fa/status` | kdokoli | Stav 2FA přihlášeného uživatele |
| POST | `/api/2fa/setup` | kdokoli | Nové tajemství TOTP, provisioning URI a QR kód (base64 PNG) |
| POST | `/api/2fa/enable` | kdokoli | Zapne 2FA po ověření prvního kódu |
| POST | `/api/2fa/disable` | kdokoli / admin | Vypne vlastní 2FA s platným `code`; admin smí předat `username` jiného uživatele |
| GET | `/api/2fa/passkeys` | relace webu | Vaše přístupové klíče (název, adresa, vytvoření, poslední použití) |
| POST | `/api/2fa/passkeys/options` | relace webu | Začátek přidání: `{password, origin}`; vyžaduje zapnuté TOTP |
| POST | `/api/2fa/passkeys` | relace webu | Uložení: `{name, credential}` |
| POST | `/api/2fa/passkeys/delete` | relace webu | Odebrání: `{password, id}` |
| POST | `/api/me/phone-keys` | veřejné, plné přihlášení v těle | Registrace [klíče telefonu](../admin/access.md#klic-telefonu): `{username, password, code, public_key, name}` (EC P-256, SPKI, base64); admin nebo superadmin (od 2026.12.204) |
| POST | `/api/me/phone-keys/challenge` | veřejné | `{key_id}` -> `{nonce, expires}` (60 s, jedno použití) |
| GET | `/api/me/phone-keys` | kdokoli | Vaše klíče telefonů; superadmin vidí všechny |
| DELETE | `/api/me/phone-keys/<key_id>` | kdokoli | Odebere klíč (vlastní; superadmin libovolný) |
| GET | `/api/sso/status` | any | Zda je nastavené jednotné přihlášení do Alertu |
| GET | `/api/sso/alert` | any | Přesměruje do Alertu s jednorázovým lístkem; ne s API klíčem |

### Nálezy (issues)

| Method | Path | Role | Popis |
|---|---|---|---|
| GET | `/api/v1/issues` | kdokoli | Aktivní nálezy jako JSON se surovými poli z DB; `?include_ignored=1` přidá ignorované (viz příklad níže); `view` viz [níže](#nalez-pro-cteni-view) |
| GET | `/api/v1/status` | libovolný klíč nebo přihlášení | Jen čísla pro dashboardy a Home Assistant: otevřené nálezy podle závažnosti a stroje online, offline a čekající na schválení (`machines.waiting`; jsou v `machines.total`, ne v `machines.offline`), verze a čas. Bez jmen strojů a textů nálezů; respektuje strojový rozsah klíče |
| GET | `/api/display` | libovolný klíč nebo přihlášení, jediná adresa klíče `read:display` | Vše, co ukazuje [nástěnná obrazovka](#co-dostane-nastenna-obrazovka), s `ETag` (od 2026.12.202) |
| GET, POST | `/dashboard/approve` | admin bez omezení, přihlášení na webu | Stránka (ne JSON), kde se schválí nová [nástěnná obrazovka](../admin/access.md#sparovani-nastenne-obrazovky): kód, nastavení a znovu heslo; `404`, když `dashboard` není nastavený (od 2026.12.202) |
| GET, POST | `/dashboard/link` | admin bez omezení, webové přihlášení | Stránka (ne JSON) **Přidat displej**: kód z obrazovky, adresa (když se displej nenajde), platnost klíče a heslo; bez přihlášení `GET` jen vyzve k přihlášení. `404` s `dashboard.pairing: false` (od 2026.12.203) |
| POST | `/api/dashboard/display-key` | admin bez omezení; ne klíč API | Klíč pro nový displej, pro aplikaci: `{url, days, password}`, `url` je `https` adresa dashboardu, `days` 365, 90 nebo 30; `password` ve webové relaci (aplikace posílá jméno a heslo přes Basic). Odpověď `{id, key, secret, expires_at}`, klíč má rozsah `read:display` (od 2026.12.203) |
| GET | `/api/dashboard/displays` | admin bez omezení, relace webu nebo podpis telefonu | Nástěnné displeje a jejich nastavení (od 2026.12.204) |
| PUT | `/api/dashboard/displays/<key_id>` | admin bez omezení, relace webu nebo podpis telefonu | Uloží nastavení: `name`, `lang`, `size`, `globe`, `pulses`, `weak`, `hide`, `public`, `night`, `sound`; neznámé pole nebo hodnota je `400` |
| GET | `/api/issues/meta` | kdokoli | Kanály, detektory a stavy, které se mezi aktivními nálezy vyskytují |
| GET | `/api/modal_issues/<channel>` | kdokoli | Vykreslené karty nálezů jednoho kanálu (fragment HTML); ROOT jen pro adminy |
| POST | `/api/issues/reorder` | kdokoli | Uloží vlastní pořadí karet v kanálu (`channel`, `order`) |
| GET | `/api/issues/triage` | kdokoli | Nálezy seřazené pro třídění |
| GET | `/api/issues/history` | kdokoli | Vyřešené nálezy (historie); `?lang=` pro `view.title` |
| GET | `/api/issues/ignored` | kdokoli | Ignorované klíče |
| GET | `/api/issues/with_deps` | kdokoli | Nálezy s deklarovanou závislostí (pro graf závislostí) |
| GET | `/api/issues/comment_counts` | kdokoli | Počet komentářů u každého nálezu |
| GET | `/api/issues/<key_b64>/detail` | kdokoli | Nález s celou časovou osou; `advice` (`why`, `steps`) u detektorů, které mají text, jinak `null`; `lang=cs\|en`. Nálezy ROOT vyžadují admina nebo `read:root` |
| GET | `/api/issues/<key_b64>/timeline` | kdokoli | Starší časová osa (jen komentáře a akce) |
| GET | `/api/issues/<key_b64>/incident_timeline` | kdokoli | Chronologie poskládaná ze všech zdrojů |
| GET | `/api/issues/<key_b64>/markdown` | kdokoli | Nález jako Markdown ke zkopírování |
| GET | `/api/issues/<key_b64>/postmortem` | kdokoli | Postmortem v Markdownu vygenerovaný modelem |
| GET | `/api/issues/<key_b64>/similar` | kdokoli | Podobné historické nálezy (textová podobnost) |
| GET | `/api/issues/<key_b64>/changes` | kdokoli | Co se změnilo těsně před vznikem nálezu |
| GET | `/api/issues/<key_b64>/telemetry_context` | kdokoli | Telemetrie kolem okamžiku nálezu (bez volání modelu) |
| GET | `/api/issues/<key_b64>/runbook` | kdokoli | Runbook složený z ověřených oprav |
| GET | `/api/issues/<key_b64>/fix_attempts` | kdokoli | Zaznamenané zásahy a zda zabraly |
| GET, POST, DELETE | `/api/issues/<key_b64>/depends` | kdokoli / admin / admin | Čtení, přidání nebo odebrání závislosti na jiném nálezu |
| GET | `/api/issues/<key_b64>/blocked_by` | kdokoli | Nálezy, které na tomto závisejí |
| GET | `/api/issues/<key_b64>/comments` | kdokoli | Komentáře |
| POST | `/api/issues/<key_b64>/comments` | kdokoli | Přidá komentář |
| DELETE | `/api/issues/comments/<comment_id>` | admin nebo autor | Smaže komentář |
| GET | `/api/issues/<key_b64>/tags` | kdokoli | Štítky nálezu |
| POST | `/api/issues/<key_b64>/tags` | admin | Přidá štítek |
| DELETE | `/api/issues/tags/<tag_id>` | admin | Odebere štítek |
| GET | `/api/issues/tags/all` | kdokoli | Všechny používané štítky |
| GET | `/api/issues/tags/counts` | kdokoli | Počet nálezů u každého štítku |
| POST | `/api/issues/<key_b64>/label_color` | admin | Nastaví barevný štítek karty |
| POST | `/api/issues/<key_b64>/acknowledge` | admin | Potvrdí převzetí |
| POST | `/api/issues/<key_b64>/unacknowledge` | admin | Zruší převzetí |
| POST | `/api/issues/<key_b64>/resolve` | admin | Označí jako vyřešené člověkem; trvá-li problém, detektor ho založí znovu |
| POST | `/api/issues/<key_b64>/recheck` | operator | Deterministicky ověří, zda nález ještě platí |
| POST | `/api/issues/<key_b64>/ignore` | admin | Trvale ignorovat; vynucuje se při zakládání nálezů, takže se nevrátí |
| DELETE | `/api/issues/<key_b64>/ignore` | admin | Zruší ignorování |
| POST | `/api/issues/<key_b64>/delete` | admin | Smaže nález |
| DELETE | `/api/issues/<key_b64>/delete` | admin | Smaže nález (tvar REST) |
| POST | `/api/issues/delete_all/<channel>` | admin | Smaže všechny aktivní nálezy kanálu |
| POST | `/api/issues/<key_b64>/severity` | admin | Přepíše závažnost |
| POST | `/api/issues/<key_b64>/assign` | admin | Přiřadí uživateli |
| POST | `/api/issues/<key_b64>/merge` | admin | Sloučí s jiným nálezem |
| POST | `/api/issues/<key_b64>/false_positive` | admin | Z nálezu vytvoří pravidlo planého poplachu |
| POST | `/api/issues/bulk_acknowledge` | admin | Převezme více nálezů |
| GET | `/api/digest/changes?hours=24` | `incidents.read` | Co se změnilo za posledních 1 až 720 hodin: otevřené a zavřené nálezy (s důvodem, poznámkou a autorem), stroje, které přibyly, a stroje, které umlkly. Fakta z databáze, bez AI; omezeno rozsahem strojů volajícího |
| POST | `/api/issues/bulk_resolve` | admin | Zavře více nálezů jako vyřešené: tělo `{keys: [klíč v base64, nejvýše 200], note}`; poznámka je povinná a zůstává i s autorem v historii |
| POST | `/api/issues/bulk_snooze` | admin | Odloží více nálezů: tělo `{keys: [klíč v base64, nejvýše 200], hours: 0–168}`; `0` odložení zruší. Odpověď `{count, skipped, snoozed}`, `snoozed` = nálezy, které dosud odložené nebyly |
| GET | `/api/issues/planned_changes` | admin | Otevřené nálezy o změněných souborech se stejnými SSH přihlášeními zhruba ve stejnou dobu, nabídnuté k potvrzení najednou: `{groups: [...]}` |
| POST | `/api/issues/planned_changes` | admin | Zavře je jako plánovanou změnu: tělo `{findings: [{key, rev}] (1 až 200), note}`; nález, který se od vypsání změnil, zůstane otevřený |
| POST | `/api/issues/bulk_severity` | admin | Nastaví závažnost více nálezům |
| POST | `/api/issues/bulk_assign` | admin | Přiřadí více nálezů |
| POST | `/api/issues/export_csv` | kdokoli | CSV vybraných nálezů |
| POST | `/api/issues/snooze` | admin | Odloží na `hours` (1–168) |
| POST | `/api/issues/unsnooze` | admin | Zruší odložení |
| GET | `/api/ignored` | kdokoli | Ignorované nálezy: kdo, kdy a zda se ještě hlásí |
| DELETE | `/api/ignored/<key_b64>` | admin | Odebere klíč ze seznamu ignorovaných |
| GET | `/api/snooze/rules` | kdokoli | Pravidla odložení |
| POST | `/api/snooze/rules` | admin | Přidá pravidlo odložení |
| PUT | `/api/snooze/rules/<rule_id>` | admin | Nahradí okno, tělo jako při přidání; zůstane zapnuté či vypnuté (od 2026.12.204) |
| DELETE | `/api/snooze/rules/<rule_id>` | admin | Smaže pravidlo odložení |
| POST | `/api/snooze/rules/<rule_id>/toggle` | admin | Zapne nebo vypne pravidlo odložení |
| GET | `/api/suppress/rules` | kdokoli | Pravidla potlačení |
| POST | `/api/suppress/rules` | admin | Přidá pravidlo potlačení |
| DELETE | `/api/suppress/rules/<rule_id>` | admin | Smaže pravidlo potlačení |
| GET | `/api/false_positives` | admin | Pravidla planých poplachů |
| DELETE | `/api/false_positives/<fp_id>` | admin | Smaže pravidlo planého poplachu |
| GET | `/api/incidents` | kdokoli | Aktivní nálezy seskupené do incidentů podle času vzniku (`window`, `min_size`); ROOT jen pro superadmina |
| POST | `/api/incidents/analyze` | operator | Model ve skupině označí příčinu a následky (`incident_id` nebo `keys`) |
| GET | `/api/overview` | kdokoli | Dlaždice přehledu, trend, heatmapa; `todo`: první nálezy k řešení pro každý filtr (`items`, `filters`, `totals`); `nove_24h`: nové kritické a bezpečnostní nálezy za 24 hodin; `since=<čas ISO>` přidá, co přibylo a zmizelo; `agenti.cekaji`, `agenti.cekaji_hosty`: stroje čekající na schválení |
| GET | `/api/host/<hostname>` | kdokoli | Karta hostu: agent, aktivní nálezy, AI sezení, telemetrie za 24 h; `agent.pending` = čeká na schválení; `?lang=` pro nadpisy nálezů |
| GET | `/api/hosts/<host>/profile` | kdokoli | Jak u tohoto stroje vypadá normální den |
| GET | `/api/hosts/<host>/blast_radius` | kdokoli | Koho zasáhne výpadek tohoto stroje |
| GET | `/api/channel-colors` | kdokoli | Barvy kanálů pro UI |
| GET | `/api/alerts/host_heatmap` | kdokoli | Heatmapa nálezů host × čas |
| GET | `/api/alerts/timeline` | kdokoli | Časová osa nálezů |
| GET | `/api/search` | kdokoli | Fulltextové hledání v nálezech, agentech a wiki |
| GET | `/api/root_audit` | admin | Audit relací roota (posledních N na server, aktivní vždy); také klíče `read:root`, stejně jako kanál ROOT |
| GET | `/api/root_audit/history` | admin | Úplná historie relací roota s filtry a stránkováním; také klíče `read:root`. Filtry: `server`, `ip`, `osoba` (podřetězec vlastníka klíče, otisku nebo uživatele VPN), `person` (přesný klíč osoby `druh\|popisek`), `od` / `do` (datum ISO), `aktivni=1`, `externi=1`, `q` (hledání ve všech sloupcích); stránkování `limit` (1–500, výchozí 50), `offset`. Odpověď: `{total, rows, limit, offset}` |
| GET | `/api/root_audit/people` | admin | Tatáž historie seskupená podle osob: aktivní relace a posledních `recent` ukončených (0–50, výchozí 3); stejné filtry. Odpověď: `{people: [{key, osoba, total, active, servers, first, last, rows, hidden}], total, recent}` |
| GET, POST | `/api/root_audit/learned` | admin (GET také klíče `read:root`) | Přihlášení naučená v prvních dnech strojů: `{rows: [{ip, who, owner, hosts, since, last, logins, rejected}], days}`; `who` je otisk klíče nebo způsob přihlášení. POST `{ip, who, rejected}` dvojici odmítne (další přihlášení bude nález) nebo ji zase uzná |
| GET | `/api/ai_sessions` | admin | Zachycená sezení AI nástrojů; běžící vždy, ukončená se stropem na stroj; také klíče `read:root` |
| GET | `/api/dashboard` | kdokoli | Počítadla a grafy dashboardu |
| GET | `/api/get_status_html` | kdokoli | Blok stavu pro UI (fragment HTML) |

### Analytika a reporty

| Method | Path | Role | Popis |
|---|---|---|---|
| GET | `/api/analytics/resolution_time` | kdokoli | Průměrná doba řešení podle detektoru (`plugin_label`: jeho název pro člověka, `?lang=`) |
| GET | `/api/analytics/slo` | kdokoli | Dostupnost a chybový rozpočet podle hostu |
| GET | `/api/analytics/flapping` | kdokoli | Nejčastěji se vracející nálezy (`plugin_label`) |
| GET | `/api/analytics/alert_fatigue` | kdokoli | Statistika šumu podle detektoru (`plugin_label`) |
| GET | `/api/analytics/changes_recent` | kdokoli | Nové nálezy za poslední okno (výchozí 1 h) |
| GET | `/api/analytics/forecast` | kdokoli | Lineární předpověď počtu nálezů |
| GET | `/api/analytics/health_forecast` | kdokoli | Týdenní výhled, co se nejspíš pokazí příště |
| GET | `/api/analytics/dependencies` | kdokoli | Odvozené vazby mezi stroji se zdrojem a jistotou |
| GET | `/api/analytics/config_drift` | admin | Stroje, které se rozešly s většinou |
| POST | `/api/analytics/docs_check` | kdokoli | Tvrzení v dokumentaci, která už neplatí |
| GET | `/api/analytics/baseline` | kdokoli | Normál hostů, sezónnost, tichá místa |
| GET | `/api/analytics/work_queue` | kdokoli | Fronta práce podle dopadu × jistoty |
| GET | `/api/analytics/incident_patterns` | kdokoli | Společný jmenovatel, systémové problémy, kaskády |
| GET | `/api/analytics/playbooks` | kdokoli | Postupy odvozené z ručních zásahů, které zabraly |
| GET | `/api/analytics/degradation` | kdokoli | Metriky, které rostou, ale práh ještě nepřekročily |
| GET | `/api/analytics/missing_signals` | kdokoli | Metriky, které přestaly chodit |
| GET | `/api/analytics/false_alarms` | kdokoli | Nálezy, které se opakovaně vyřeší samy |
| GET | `/api/fix_attempts/stats` | kdokoli | Kolik zásahů skutečně zabralo |
| POST | `/api/fix_attempts/verify_now` | admin | Vyhodnotí zaznamenané zásahy hned |
| GET | `/api/reports/monthly_trend` | kdokoli | Počty nálezů po měsících za 12 měsíců |
| GET | `/api/reports/sla_compliance` | kdokoli | Podíl nálezů vyřešených v SLA |
| GET | `/api/reports/plugin_efficiency` | kdokoli | Skutečné a plané poplachy podle detektoru. `plugin` je vnitřní název, `plugin_label` název pro člověka (`?lang=`) |
| POST | `/api/reports/capacity_plan` | kdokoli | Kapacitní plán z telemetrie napsaný modelem |
| GET | `/api/health/history` | kdokoli | Historie zdraví instance |

### Akce, autofix a SSH

| Method | Path | Role | Popis |
|---|---|---|---|
| GET | `/api/v1/actions` | kdokoli | Navržené akce; ve výchozím stavu fronta ke schválení (pending a dry run) |
| GET | `/api/v1/actions/<aid>/audit` | kdokoli | Audit životního cyklu jedné akce |
| GET | `/api/actions/audit_log` | kdokoli | Audit všech akcí, od nejnovějších |
| POST | `/api/v1/actions/<aid>/review` | admin | Označí akci dry run jako zkontrolovanou (bez spuštění) |
| POST | `/api/v1/actions/<aid>/execute` | admin | Schválí a spustí |
| POST | `/api/v1/actions/<aid>/update-command` | admin | Upraví příkaz před spuštěním |
| POST | `/api/v1/actions/<aid>/delete` | admin | Zahodí návrh |
| POST | `/api/actions/plan_context` | admin | Co o zásahu víme, než se spustí |
| POST | `/api/issues/<key_b64>/analyze` | kdokoli | Pošle nález i konec jeho logu modelu; výsledek se uloží jako komentář |
| POST | `/api/issues/<key_b64>/reanalyze` | admin | Spustí analýzu znovu |
| POST | `/api/issues/<key_b64>/diagnose` | admin | Model navrhne diagnostické kroky jen pro čtení z pevného katalogu |
| POST | `/api/issues/<key_b64>/diagnose/run` | admin | Spustí schválené kroky a nechá model vyhodnotit výstup |
| POST | `/api/issues/<key_b64>/remediation_plan` | kdokoli | Žebřík zásahů od pozorování po tvrdý restart |
| POST | `/api/issues/<key_b64>/causal_chain` | kdokoli | Strom příčina → následek |
| POST | `/api/issues/<key_b64>/hypotheses` | kdokoli | Více hypotéz s pravděpodobností |
| POST | `/api/issues/<key_b64>/fix_attempt` | admin | Zaznamená zásah; ověří se zhruba za 15 min |
| GET | `/api/v1/allowed-commands` | kdokoli | Povolené příkazy (allowlist) |
| POST | `/api/v1/allowed-commands` | admin | Přidá pravidlo allowlistu |
| PUT | `/api/v1/allowed-commands/<rid>` | admin | Upraví pravidlo |
| DELETE | `/api/v1/allowed-commands/<rid>` | admin | Smaže pravidlo |
| GET | `/api/v1/allowed-commands/export` | admin | Stáhne allowlist jako JSON |
| POST | `/api/v1/allowed-commands/import` | admin | Nahraje allowlist (`merge` nebo `replace`) |
| GET | `/api/allowlist/auto_execute_suggestions` | admin | Pravidla s prokázanou úspěšností, kandidáti na příznak Auto-execute (ten jen zaznamená shodu, nikdy nic nespustí) |
| POST | `/api/ssh/execute` | admin | Spustí jeden povolený příkaz přes SSH |
| POST | `/api/ssh/stream` | admin | Totéž, výstup průběžně jako SSE |
| POST | `/api/ssh/batch` | admin | Jeden příkaz na více hostech paralelně, výsledek pro každý host |
| GET | `/api/autonomy` | admin | Nastavení a historie autonomie (`limit`); `404`, když je autonomie vypnutá |

Stav provedené akce: `executed`, `failed`, `unknown` (bez odpovědi v limitu) nebo `simulated` (nic se nespustilo, `DEBUG_MODE`; od 2026.12.203). Simulovaný běh neposune nález dál.

### Agenti a satelity

| Method | Path | Role | Popis |
|---|---|---|---|
| GET | `/api/agents/list` | kdokoli | Registrovaní agenti (nikdy tokeny) s `cluster` a `issues: {count, worst}`; ROOT se počítá jen adminům; `load` = `{disk, disk_path, age: {disk}}`: nejplnější hlídaný disk v procentech, jeho cesta a stáří hodnoty v sekundách, `{}` = nic se neví. Stroj čekající na schválení má stav `PENDING`. `via_proxy` = jméno [proxy](../components/proxy.md), přes kterou přišlo poslední hlášení, nebo `null` |
| GET | `/api/agents/detail` | kdokoli | Skupiny agentů pro filtry |
| GET | `/api/agents/<hostname>/detail` | kdokoli | Detail agenta; `load` jako v seznamu |
| GET | `/api/agents/<hostname>/issues` | kdokoli | Aktivní nálezy agenta |
| GET | `/api/agents/<hostname>/telemetry` | kdokoli | Řady telemetrie agenta |
| GET | `/api/agents/<hostname>/health_score` | kdokoli | Souhrnné zdraví 0–100 |
| GET | `/api/agents/<hostname>/health-score-legacy` | kdokoli | Starší skóre zdraví s rozpadem |
| GET | `/api/agents/<hostname>/health_history` | kdokoli | Denní počty nálezů (minigraf) |
| GET | `/api/agents/health` | kdokoli | Zdraví všech agentů |
| GET | `/api/agents/compare` | kdokoli | Telemetrie dvou agentů vedle sebe |
| GET | `/api/agents/geomap` | kdokoli | Zeměpisná poloha agentů podle IP |
| GET | `/api/topology/data` | kdokoli | Uzly a hrany pro graf topologie; `?lang=`: název skupiny strojů bez skupiny |
| POST | `/api/agents/register` | superadmin | Zaregistruje nebo upraví agenta, vrátí jeho token |
| POST | `/api/agents/approve` | superadmin | Schválí stroj, který se zaregistroval sám (`hostname`); od té chvíle se jeho hlášení přijímají |
| POST | `/api/agents/delete` | superadmin | Odebere agenta |
| POST | `/api/agents/<hostname>/regenerate-token` | superadmin | Nový token jednoho agenta |
| POST | `/api/agents/rotate_all_tokens` | superadmin | Nové tokeny všech agentů |
| POST | `/api/agents/ignore_offline` | admin | Nehlásit agenta jako offline |
| POST | `/api/agents/<hostname>/maintenance` | admin | Režim údržby (`minutes` nebo `clear`); nálezy se mezitím neukládají |
| POST | `/api/agents/group/<group_name>/maintenance` | admin | Údržba celé skupiny |
| POST | `/api/agents/<hostname>/group` | admin | Nastaví skupinu agenta |
| POST | `/api/agents/<hostname>/notes` | admin | Uloží poznámky |
| GET | `/api/agents/<hostname>/labels` | kdokoli | Štítky |
| POST | `/api/agents/<hostname>/labels` | admin | Nastaví štítky |
| GET | `/api/agents/<hostname>/heartbeat-timeout` | kdokoli | Časový limit heartbeatu agenta |
| POST | `/api/agents/<hostname>/heartbeat-timeout` | admin | Nastaví časový limit heartbeatu |
| GET | `/api/agents/<hostname>/thresholds` | kdokoli | Prahy metrik agenta |
| POST | `/api/agents/<hostname>/thresholds` | admin | Přidá práh |
| DELETE | `/api/agents/thresholds/<tid>` | admin | Smaže práh |
| POST | `/api/agents/<hostname>/ping` | admin | Ping / test portu ze serveru |
| POST | `/api/agents/<hostname>/packages` | admin | Nainstalované balíčky přes SSH |
| POST | `/api/agents/<hostname>/cve_scan` | admin | Čekající bezpečnostní aktualizace přes SSH |
| POST | `/api/agents/<hostname>/hw_metrics` | admin | Síť, GPU, SMART a UPS přes SSH |
| GET | `/api/agents/<hostname>/scheduled_actions` | admin | Plánované akce pro host |
| GET | `/api/agents/<hostname>/ssh_history` | admin | Příkazy SSH spuštěné proti hostu |
| GET | `/api/agents/<hostname>/ssh_history/<record_id>` | admin | Úplný výstup jednoho záznamu SSH |
| GET | `/api/agents/<hostname>/ssh_keys` | admin | Uložené klíče hostu (known_hosts) |
| POST | `/api/agents/<hostname>/ssh_keys/rescan` | admin | Znovu načte klíč hostu |
| DELETE | `/api/agents/<hostname>/ssh_keys` | admin | Smaže uložený klíč hostu |
| GET | `/api/sentinel-alerts/list` | kdokoli | Registrované instance sentinel-alert a jejich stav |
| POST | `/api/sentinel-alert/<hostname>/revoke-token` | superadmin | Nový token instance sentinel-alert |
| POST | `/api/sentinel-alert/<hostname>/set-url` | admin | Nastaví URL webového rozhraní instance sentinel-alert |
| GET | `/api/sentinel-hw/list` | kdokoli | Registrované hardwarové jednotky |
| POST | `/api/sentinel-hw/register` | superadmin | Zaregistruje hardwarovou jednotku |
| POST | `/api/sentinel-hw/<hostname>/revoke-token` | superadmin | Nový token hardwarové jednotky |
| GET | `/api/sentinel-hw/<hostname>/live` | kdokoli | Živá data jednotky, přes server jako proxy |
| POST | `/api/sentinel-hw/<hostname>/delete` | superadmin | Odebere hardwarovou jednotku |
| GET | `/api/overwatch/summary` | kdokoli | Souhrn stavu uzlů clusteru (z příjmu stavu clusteru) |
| GET | `/api/overwatch/nodes` | kdokoli | Uzly clusteru (`cluster`, `jen_vadne=1` jen vadné, `limit`) |
| GET | `/api/overwatch/reporters` | kdokoli | Hlásiče stavu clusteru: `host`, `cluster`, `naposledy`, `stari_s`, `online`, `uzlu`, `vadnych`, `ignorovanych` |
| GET | `/api/overwatch/detail` | kdokoli | Jeden hlásič (`host` povinný, `lang=cs\|en`): stav, přiřazený agent, aktivní nálezy podle oblastí (`issues`) a řady metrik `series`; mimo váš rozsah `404` |

### Síťová sonda Aegis

Routy integrace sondy. Sonda sama hlásí na `/api/aegis/ingest` (viz [Příjem dat a příchozí webhooky](#prijem-dat-a-prichozi-webhooky)); routy níže obsluhují okno Aegis. Ztlumení signatur se uplatňuje v Sentinelu, ne na sondě.

| Method | Path | Role | Popis |
|---|---|---|---|
| GET | `/api/aegis/overview` | kdokoli | Sondy s `age` a `online` (ozvala se do `online_seconds`, 180 s). Admin dostane navíc `alerts` (statistiky za `hours`, 1–720, výchozí 24) a počet zařízení |
| GET | `/api/aegis/series` | kdokoli | Časová řada jedné sondy: `host`, `hours` (1–168, výchozí 24) → `{host, hours, points}` |
| GET | `/api/aegis/alerts` | admin | Alerty IDS. Filtry: `hours` (1–720), `severity` (1–3), `q`, `sid`, `ip`, `suppressed=1` (zahrnout ztlumené), `group=1`, `limit` (1–500, výchozí 100), `offset`. S `?lang=` má každý alert `human` (co pravidlo znamená; u neznámého jeho text); `country` je kód ISO země vnější adresy (prázdné = neznámá, nebo ve skupině více zemí) |
| GET | `/api/aegis/alerts/<alert_id>` | admin | Jeden alert s `src_info`, `dest_info` (údaje o adrese) a `block_ip` (vnější adresa, kterou lze zablokovat, jinak `null`); neznámý `404` |
| POST | `/api/aegis/alerts/<alert_id>/explain` | admin | Vysvětlení alertu od AI, `{lang: "cs"\|"en"}`; odpověď `{reply}` (s escapovaným HTML) |
| GET | `/api/aegis/devices` | admin | Zařízení viděná v síti za posledních `days` (1–7, výchozí 1) s údaji o adrese; jeden řádek na adresu a MAC, i když zařízení vidí více sond |
| GET | `/api/aegis/devices/<ip>` | admin | Jedno zařízení a jeho protistrany (`days` 1–7) |
| GET | `/api/aegis/lookup` | admin | Hledání adresy nebo domény `q` (povinné, prázdné `400`) za posledních `days` (1–30, výchozí 7) |
| GET | `/api/aegis/suppress` | admin | Ztlumené signatury `{items}` |
| POST | `/api/aegis/suppress` | admin | Ztlumí signaturu `{sid, ip, note}`; `ip` omezí ztlumení na jednu adresu; bez `ip` se otevřené nálezy té signatury vyřeší |
| DELETE | `/api/aegis/suppress/<sup_id>` | admin | Zruší ztlumení; neznámé `404` |
| GET | `/api/aegis/commands` | admin | Příkazy čekající na sondu (`host`) `{items}` |
| POST | `/api/aegis/rules_update` | admin | Požádá sondu (`{host}`) o aktualizaci pravidel; doručí se v odpovědi na další příjem; neznámá sonda `404`; odpověď `{status, id}` |
| GET | `/api/aegis/blocks` | admin | Blokace na routeru (`items` s údaji o adrese), bany, které udělaly samy stroje (`login_bans`), a nastavení blokování `settings` |
| POST | `/api/aegis/blocks` | admin | Zablokuje adresu `{ip, days (0–365, výchozí z nastavení), reason, sid}`; odpověď `{ok, error}`, při odmítnutí `400` |
| DELETE | `/api/aegis/blocks/<ip>` | admin | Odblokuje adresu; odpověď `{ok, error}` |
| GET | `/api/aegis/address/<ip>` | admin | [Prověření adresy](../components/alert-router.md#provereni-adresy) z místních zdrojů: `info`, `alert`, `sensor` (30 dní), `findings`, `login_bans`; neplatná adresa `400` |
| POST | `/api/aegis/address/<ip>` | admin | **Odešle adresu** veřejným registrům a reputačním službám, ke kterým má Alert klíč: `registry`, `network`, `abuse`, `geo`, `reputation`, `at`; zdroj, který selhal, má `error`; neveřejná adresa `400`; zapisuje se do auditu |
| POST | `/api/aegis/sensors/trust` | superadmin | Potvrdí sondu `{host}`, nebo potvrzení odebere (`trusted: false`); neznámá `404` |
| DELETE | `/api/aegis/sensors/<host>` | superadmin | Odebere vyřazenou sondu, její čekající příkazy, vzorky a nastavení; zavře její nálezy. Odpověď `{status, closed}`; neznámá `404` |
| GET, POST | `/api/aegis/sensors/<host>/settings` | superadmin | [Nastavení sondy](../components/aegis.md#nastaveni-sondy-ze-sentinelu): POST `{home_networks, never_block, interval}`, chybějící nebo prázdná hodnota znamená soubor sondy; `400` `{error, key, value}` u odmítnuté hodnoty. Odpověď `{settings, rev, sensor, trusted, limits}` |
| POST | `/api/aegis/block_settings` | admin | Uloží nastavení blokování (objekt JSON); odpověď: uložené nastavení |
| POST | `/api/aegis/ha/<action>/<token>` | hlavička `X-HA-Key` + jednorázový token | Tlačítka v notifikaci Home Assistantu; `action` je `block`, `unblock` nebo `analyze`; špatný klíč `401`, neznámá akce `404`, odmítnutý token `400` |
### Notifikace a integrace

Osobní nastavení notifikací má každá role. `operator` a `viewer` dostávají jen zprávy mezi lidmi: jejich odpověď má `messages_only: true`, jen kategorii `messages` a `ha_hosts`, servery Home Assistantu, které smějí použít. Klíč API potřebuje rozsah administrátora, jinak dostane `403`.

| Method | Path | Role | Popis |
|---|---|---|---|
| GET | `/api/me/notify` | kdokoli | Vaše cesty, kategorie, minimální závažnost, tichý režim, reporty, stavy detektorů a `routes`, cesta každé kategorie. `options.way_list` cesty vyjmenuje: `id` (`ha`, `email`, `app`, `webhook`, `ntfy`, `teams_me`), `name` v jazyce podle `?lang=`, `ready` (jde ji zvolit). Tajné hodnoty se nikdy nevracejí, jen `<jméno>_set`. S klíčem API odpovídá za jeho tvůrce |
| POST | `/api/me/notify` | kdokoli, ne klíčem | Uloží vaše nastavení. Tato adresa, `undo` a `test` odpoví klíči API `403` s `code: "key"`. `routes`: `{kategorie: {main, backup}}` s `id` cesty nebo prázdným textem; `digest` a `reports` mají jen `main`; bez `routes` zůstanou uložené. Další pole: `app_on`, `webhook_on`, `ntfy_on`, `ntfy_server`, `teams_me_on`, `page` (adresa, na kterou vedou odkazy). `webhook_url`, `webhook_secret`, `ntfy_topic`, `ntfy_token` a `teams_me_url` se jen zapisují: prázdná hodnota ponechá uloženou, `<jméno>_clear` ji smaže. Odpověď obsahuje `undo`, token pro další endpoint |
| POST | `/api/me/notify/undo` | kdokoli, ne klíčem | Vrátí nastavení před posledním uložením (`undo`: jeho token); `409`, když už to poslední uložení není |
| GET | `/api/me/notify/detectors` | admin | Detektory podle kategorií pro nastavení po detektorech |
| POST | `/api/me/notify/test` | kdokoli, ne klíčem | Testovací zpráva jednou z vašich cest (`target`) |
| GET | `/api/me/phones` | kdokoli, jen relace | Vaše telefony. Tato a následující adresy odmítají klíče API s `403` |
| POST, GET, DELETE | `/api/me/phones/pair` | kdokoli, jen relace | Zahájí párování (odpověď má `uri`, obsah QR kódu), jeho stav s otiskem, zruší ho |
| POST | `/api/me/phones/pair/finish` | kdokoli, jen relace | `{id, same}`: `same: true` otisk potvrdí, `false` telefon smaže |
| DELETE | `/api/me/phones/<id>` | kdokoli, jen relace | Odpojí telefon |
| POST | `/api/me/phones/<id>/test` | kdokoli, jen relace | Testovací zpráva na jeden telefon |
| GET, POST | `/api/integrations/app` | superadmin | Nastavení [služby pro aplikaci v telefonu](../admin/channels.md#aplikace-v-telefonu); klíč zdroje se jen zapisuje |
| POST | `/api/integrations/app/check` | superadmin | Ověří spojení se službou |
| GET | `/api/integrations/app/stats` | superadmin | Statistiky přenosu upozornění: `{problem, reachable, last_sent, needs, stats}`; jen počty a časy. Potřebuje sentinel-notify 2026.12.004 (`problem: "old"` u starší) |
| GET | `/api/duty?month=2026-12` | kdokoli | [Služby dne](../admin/duty.md): kdo má službu teď a plán měsíce. `404`, když služby nejsou nastavené, `400` u špatného měsíce. S klíčem API je `me` jeho tvůrce. Přihlašovací jména a potíže s přiřazením jsou jen v odpovědi pro přihlášeného superadmina |
| GET | `/api/alert/status` | kdokoli | Jestli jde číst glóbus a čísla Alertu: `globe`, `views`, `code` (`off` = nenastaveno, `not_allowed` = účet nebo klíč omezený na některé stroje) |
| POST | `/api/alert/ticket` | kdokoli | Jednorázová adresa glóbu pro aplikaci v telefonu (`look`: `dark`, `light`; `lang`), platí 60 sekund |
| GET | `/api/alert/view/<name>` | kdokoli | Čísla Alertu: `summary`, `stream`, `countries`, `asn`, `trends`, `honeypot`, `devices`. Odpověď má `at`, `max_age` a `data`; `503` s `Retry-After`, když Alert neodpovídá nebo je starší než 2026.12.090 |
| GET | `/api/notify_log` | kdokoli | Odeslané notifikace (`failed=1`, `limit`); superadmin smí předat `all=1`. Operátor, viewer a člověk omezený na stroje dostane jen svoje zprávy a testy |
| GET | `/api/integrations/<name>/status` | kdokoli | Stav `teams`, `mqtt` nebo `smtp` |
| POST | `/api/integrations/<name>/toggle` | admin | Zapne/vypne `teams` nebo `mqtt` |
| POST | `/api/integrations/<name>/save` | admin | Uloží nastavení integrace do paměti i `config.yaml` |
| POST | `/api/integrations/<name>/test` | admin | Pošle skutečnou testovací zprávu |
| GET | `/api/webhooks/deliveries` | admin | Historie doručení odchozích webhooků |
| GET | `/api/rt/tickets` | kdokoli | Tikety z tiketového systému (je-li nastaven) |
| POST | `/api/rt/comment` | operator | Komentář k tiketu |
| POST | `/api/rt/take` | operator | Převzetí tiketu |
| POST | `/api/rt/status` | operator | Změna stavu tiketu |

### Zprávy mezi lidmi

Pro přihlášeného člověka, nebo pro klíč API s právem na zprávy. Co lidé napíšou, je prostý text.

| Method | Path | Role | Popis |
|---|---|---|---|
| GET | `/api/messages` | kdokoli | Konverzace s poslední zprávou a počtem nepřečtených: kanál, soukromé, diskuse u nálezů, které člověk smí vidět |
| GET | `/api/messages/unread` | kdokoli | `{unread}` |
| GET | `/api/messages/people` | kdokoli | Komu jde napsat |
| GET | `/api/messages/duty` | kdokoli | Kdo má teď službu, aby mu šlo napsat |
| GET | `/api/messages/talks/<talk>` | kdokoli | Zprávy jedné konverzace (`before`, `after`, `limit`); `<talk>` je `channel`, číslo, nebo `f:` a klíč nálezu |
| POST | `/api/messages/talks/<talk>` | kdokoli | `{text}` do kanálu nebo do existující soukromé konverzace |
| POST | `/api/messages/private` | kdokoli | `{to, text}` začne nebo pokračuje v soukromé konverzaci |
| POST | `/api/messages/read` | kdokoli | `{talk, id}`: přečteno až po tuto zprávu |
| DELETE | `/api/messages/<id>` | kdokoli | Smaže vlastní zprávu |
| GET | `/api/messages/export` | kdokoli | Kopie vlastních zpráv |

Jeden člověk pošle nejvýš 20 zpráv a komentářů za minutu a 200 za hodinu. Odmítnutí má `code`, například `slow_down` s `retry_after`, nebo `key_right` u klíče bez práva.

### Predikce a telemetrie

| Method | Path | Role | Popis |
|---|---|---|---|
| GET | `/api/predictions/overview` | kdokoli | Co nastane, co se mění, kolik je stabilních (`horizon`, `host`, `lang`) |
| GET | `/api/predictions/host` | kdokoli | Denní řady jednoho stroje a odhad (`host`, `days`, `lang`) |
| GET | `/api/predictions` | kdokoli | Starší seznam predikcí |
| GET | `/api/predictions/capacity` | kdokoli | Čas do zaplnění disku/RAM z lineárního trendu |
| GET | `/api/predictions/capacity_context` | kdokoli | Co růst pohání |
| POST | `/api/predictions/toggle_hidden` | admin | Skryje nebo zobrazí metriku v predikcích |
| POST | `/api/predictions/reset_hidden` | admin | Znovu zobrazí všechny skryté metriky |
| POST | `/api/telemetry/compare` | kdokoli | Porovná výchozí okno s aktuálním |

### AI, chat a znalostní báze

| Method | Path | Role | Popis |
|---|---|---|---|
| POST | `/api/chat` | kdokoli | Zpráva nebo příkaz chatu (`message`); příkazy jen pro adminy odpoví nižším rolím odmítnutím |
| POST | `/api/chat/stream` | kdokoli | Odpověď modelu průběžně jako SSE |
| GET | `/api/chat/pending` | kdokoli | Vlastní odpovědi, které se ještě tvoří nebo je prohlížeč nepotvrdil: `{answers}` |
| POST | `/api/chat/pending/ack` | kdokoli | Potvrdit odpověď jako přečtenou: `{id}` |
| POST | `/api/analyze/active_issues` | admin | Souhrn aktivních nálezů od modelu |
| POST | `/api/analyze/correlate` | admin | Korelace aktivních nálezů modelem |
| POST | `/api/analyze/trend_report` | kdokoli | Report trendů |
| POST | `/api/analyze/auto_clusters` | kdokoli | Algoritmické seskupení, volitelně pojmenované modelem |
| GET | `/api/analyze/daily_digest` | kdokoli | Poslední denní souhrn |
| POST | `/api/analyze/daily_digest` | admin | Vygeneruje souhrn hned |
| POST | `/api/analyze/infra_joke` | kdokoli | Vtip o aktuálním stavu ze šablon |
| GET | `/api/analyze/infra_joke_log` | kdokoli | Posledních 20 vtipů |
| POST | `/api/correlate` | admin | Porovná cizí časovou osu útoku (soubor nebo text) s tím, co Sentinel zaznamenal |
| POST | `/api/correlate/explain` | admin | Shrnutí této korelace modelem |
| POST | `/api/analyze_single_file` | kdokoli | Analýza jednoho logu |
| POST | `/api/analyze_group_complex` | kdokoli | Analýza skupiny logů |
| POST | `/api/set_active_log` | kdokoli | Zvolí log, se kterým chat pracuje |
| POST | `/api/upload_file` | kdokoli | Nahraje soubor k analýze (s limitem) |
| GET | `/api/logs/list` | kdokoli | Soubory v adresáři logů; prázdný seznam, když adresář neexistuje |
| GET, POST | `/api/logs/view` | kdokoli | Obsah jednoho logu (`filename`); `lines` (nejvýš 20000) vrátí jen jeho konec |
| GET | `/api/logs/tail/<filename>` | kdokoli | Konec logu |
| POST | `/api/ai/feedback` | kdokoli | Hodnocení odpovědi |
| GET | `/api/ai/feedback/stats` | kdokoli | Podíl užitečných odpovědí |
| GET | `/api/ai/runtime_stats` | kdokoli | Cache, rozpočet tokenů a nekonzistence |
| GET | `/api/ai/token_stats` | kdokoli | Denní statistika tokenů za 30 dní |
| POST | `/api/ai/explain_block` | kdokoli | Proč byl příkaz zablokován a co použít místo něj |
| GET | `/api/ai/allowlist_suggestions` | admin | Příkazy, které model navrhuje opakovaně a jsou bezpečné |
| GET | `/api/ai/audit` | admin | Co model dostal, co vrátil a co se stalo |
| POST | `/api/ai/eval/run` | admin | Spustí sadu testů modelu na pozadí |
| GET | `/api/ai/eval/results` | kdokoli | Poslední běhy testů |
| GET | `/api/ai/evals/from_incidents` | admin | Testy vygenerované z ověřených oprav |
| GET | `/api/ai/training_export` | admin | Dvojice nález → ověřená oprava |
| GET | `/api/ai/kb/export` | admin | Export naučené znalostní báze |
| POST | `/api/ai/kb/import` | superadmin | Import znalostní báze (ověřuje formát i kontrolní součet) |
| GET | `/api/prompts` | admin | Aktuální prompty |
| PUT | `/api/prompts/<name>` | admin | Vytvoří nebo přepíše prompt |
| DELETE | `/api/prompts/<name>` | admin | Smaže přepsání promptu |
| GET | `/api/benchmark/models` | kdokoli | Modely, které nabízí endpoint modelu |
| POST | `/api/benchmark/run` | admin | Benchmark modelů |
| GET | `/api/ai/overview` | admin | Okno AI: režim, model, stav brány a jejích backendů |
| POST | `/api/ai/gateway` | superadmin | Uloží `ai_gateway` (`enabled`, `url`, `api_key` jen pro zápis, `clear_api_key`) |
| POST | `/api/ai/gateway/test` | superadmin | Otestuje bránu: `/health` a seznam modelů |
| GET | `/api/queue/details` | kdokoli | Běžící požadavky a úlohy ve frontě |
| DELETE | `/api/queue/<item_id>` | admin | Zruší úlohu ve frontě |
| POST | `/api/queue/workers` | admin | Počet workerů |
| GET | `/api/kb/files` | kdokoli | Soubory znalostní báze |
| GET | `/api/kb/search` | kdokoli | Fulltext v souborech znalostní báze |
| POST | `/api/kb/upload` | admin | Nahraje soubor |
| POST | `/api/kb/delete` | admin | Smaže soubor |
| POST | `/api/kb/reindex` | admin | Přeindexuje znalostní bázi |
| POST | `/api/rag/reindex` | admin | Znovu sestaví vektorový index |
| GET | `/api/rag/status` | kdokoli | Stav indexu |
| GET | `/api/rag/info` | kdokoli | Podrobnosti indexu |
| GET | `/api/runbooks` | kdokoli | Runbooky |
| GET | `/api/runbooks/<issue_type_b64>` | kdokoli | Runbook pro typ nálezu |
| POST | `/api/runbooks/generate` | admin | Vygeneruje runbook modelem |
| DELETE | `/api/runbooks/<rb_id>` | admin | Smaže runbook |
| GET | `/api/wiki` | kdokoli | Stránky wiki |
| GET | `/api/wiki/<slug>` | kdokoli | Jedna stránka wiki |
| POST | `/api/wiki` | admin | Uloží stránku wiki |
| DELETE | `/api/wiki/<slug>` | admin | Smaže stránku wiki |
| GET | `/api/comments/templates` | kdokoli | Šablony komentářů |
| POST | `/api/comments/templates` | admin | Přidá šablonu |
| DELETE | `/api/comments/templates/<tid>` | admin | Smaže šablonu |

### Uživatelé, role, API klíče a relace

| Method | Path | Role | Popis |
|---|---|---|---|
| GET | `/api/local_users` | superadmin | Lokální účty plus `config_account`, `min_length` (minimální délka hesla) a povolené `roles` |
| POST | `/api/local_users` | superadmin | Vytvoří účet `{username, password, role (výchozí viewer), note}`; `400` s `{status: "error", message}` při neplatném jménu, slabém heslu nebo existujícím účtu |
| POST | `/api/local_users/<username>/password` | superadmin | Nastaví nové heslo `{password}`; relace účtu se odhlásí (`sessions_revoked`); neznámý účet `404` |
| POST | `/api/local_users/<username>/enabled` | superadmin | Povolí nebo zakáže `{enabled}`; zakázání odhlásí relace; vlastní účet zakázat nelze |
| DELETE | `/api/local_users/<username>` | superadmin | Smaže účet a odhlásí jeho relace; vlastní účet smazat nelze |
| GET | `/api/users/roles` | superadmin | Uživatelé s rolí a auditem (`auth_source`, `last_login`, `login_count`, `online_seconds` …) |
| POST | `/api/users/roles` | superadmin | Nastaví roli (`username`, `role`: viewer, operator, admin, superadmin) |
| DELETE | `/api/users/roles/<username>` | superadmin | Odebere uloženou roli |
| GET | `/api/users/list` | kdokoli | Uživatelé pro výběr řešitele |
| GET | `/api/users/perms` | superadmin | Omezení uživatelů, seznam oprávnění, známé stroje a clustery |
| POST | `/api/users/perms` | superadmin | `{username, perms, scope}`; `null` znamená vše |
| POST | `/api/users/perms/preview` | superadmin | `{scope}`: které stroje otevře, nic se neuloží |
| DELETE | `/api/users/perms/<username>` | superadmin | Zpět na vše, co dovoluje role |
| GET | `/api/security_center` | admin | Postoj každého stroje s agentem, slabá místa a riziko. `action` = musí zasáhnout člověk: další účet s UID 0, účet bez hesla, prázdná hesla přes SSH, nebo zneužívaná zranitelnost s opravou; přijaté riziko se nepočítá |
| GET | `/api/security_center/host/<host>` | admin | Jeden stroj, jeho `findings` a `why`, věta ke každé slabině z `flags` (`?lang=`) |
| GET | `/api/vulns/overview` | admin | Stroje s počty zranitelností a stav dat |
| GET | `/api/sbom/cyclonedx` | admin | SBOM ve formátu CycloneDX 1.5 JSON (ke stažení): všechny stroje s inventářem, které smíte vidět, nebo jeden přes `?host=`. Stroje jsou komponenty typu `device` závislé na svých balíčcích (package URL), nalezené zranitelnosti ukazují na zasažené balíčky |
| GET | `/api/vulns/host/<host>` | admin | Zranitelnosti jednoho stroje (nejdřív KEV, pak závažnost, pak EPSS) |
| POST | `/api/vulns/refresh` | superadmin | Stáhnout data o zranitelnostech hned |
| GET | `/api/vulns/cves` | admin | CVE zdejších strojů |
| GET | `/api/vulns/cve/<ident>` | admin | Jedno CVE nebo advisory: popis, KEV, EPSS, opravené verze, postižené stroje |
| POST | `/api/security_center/accept` | admin | Přijme slabé místo (`hosts`, `flag`, `days` výchozí 30, `note`) |
| POST | `/api/security_center/revoke` | admin | Zruší přijaté riziko (`host`, `flag`) |
| POST | `/api/security_center/host/<host>/analyze` | admin | Nechá model zhodnotit stav jednoho stroje |
| GET | `/api/agent_proposals` | admin | Reakce, které agenti navrhují; `?status=pending/approved/rejected/executed/not_run/closed/expired`, `limit` |
| POST | `/api/agent_proposals/<host>/<id>/<approve\|reject>` | admin | Rozhodnutí o čekajícím návrhu (konečné; 409, když už je rozhodnuto nebo vypršelo) |
| GET | `/api/apikeys` | admin | API klíče (admin jen vlastní, superadmin všechny). Jen metadata |
| POST | `/api/apikeys` | admin | Vytvoří klíč `{name, scope, expires_at, hosts, messages}`; `token` vrátí jen jednou |
| PUT | `/api/apikeys/<key_id>/messages` | vlastník klíče | `{messages: true nebo false}`: právo na zprávy mezi lidmi |
| DELETE | `/api/apikeys/<key_id>` | admin | Zruší klíč (admin jen vlastní) |
| POST | `/api/apikeys/self/renew` | sám klíč se jménem `mobile-…` | Posune konec ještě platného klíče telefonu na 90 dní ode dneška; klíč i jeho práva zůstávají (od 2026.12.198). Bez těla. Vrátí `{status: ok, expires_at: 2027-03-28T12:00:00+00:00, days: 90}`; do týdne od posledního prodloužení jen vrátí konec. Prodloužení se zapíše do auditu. 403 pro jiný klíč nebo člověka. Klíč, který skončil, je odmítnut jako neznámý: pomůže jen přihlášení |
| DELETE | `/api/apikeys/self` | sám klíč, jakékoli právo | Klíč z `X-API-Key` zruší sám sebe a nic jiného (od 2026.12.198). Skončí jeho živá spojení i relace v Alertu a zapíše se to do auditu. Vrátí `{status: ok}`; další volání s ním dopadne jako s neznámým klíčem. Aplikace to volá, když se Sentinel z telefonu odebere. 403 pro přihlášeného člověka a pro sdílený klientský klíč, 503 když nejde zapsat do databáze |
| GET | `/api/clients` | přihlášený člověk, ne klíč API | Displeje, telefony, hodinky, Beacon, konzole a další API klíče: vlastní, superadmin všechny (od 2027.01.001) |
| POST | `/api/clients/self` | vlastní API klíč klienta nebo přihlášení člověka | Klient hlásí `client`, `version`, `name`, `platform` a `watches`; nejvýš 4096 bajtů. `200 {status, again_after_s}`, `400` jmenuje chybné pole (od 2027.01.001) |
| GET | `/api/me/sessions` | přihlášený člověk, ne klíčem | Vaše vlastní relace na webu |
| DELETE | `/api/me/sessions/<sid>` | přihlášený člověk, ne klíčem | Odhlásí jednu vaši relaci |
| GET | `/api/sessions` | superadmin | Aktivní relace |
| DELETE | `/api/sessions/<sid>` | superadmin | Zneplatní relaci |
| POST | `/api/sessions/revoke_user` | superadmin | Odhlásí jeden účet všude (`username`) |
| POST | `/api/sessions/revoke_others` | superadmin | Odhlásí všechny ostatní, ptající se relace zůstane |
| GET | `/api/gdpr/users` | superadmin | Účty, o kterých Sentinel drží osobní údaje |
| GET | `/api/gdpr/export` | superadmin | Osobní údaje jednoho účtu (`?username=`) jako JSON |
| POST | `/api/gdpr/erase` | superadmin | Vymaže osobu (`username`, `confirm` = totéž jméno) |
| GET | `/api/user/theme` | kdokoli | Váš motiv, předvolby a povolené proměnné |
| POST | `/api/user/theme` | kdokoli | Uloží `{preset, custom}` |

### Systém, konfigurace a pluginy

| Method | Path | Role | Popis |
|---|---|---|---|
| GET | `/api/status_check` | kdokoli | Počítadla do záhlaví a nabídky a `version` serveru (příklad níže) |
| GET | `/api/connection/status` | kdokoli | Přehled spojení a serveru |
| GET | `/api/sys_info` | kdokoli | Informace o systému |
| GET | `/api/sys_monitor_html` | kdokoli | Blok monitoru systému (fragment HTML) |
| GET | `/api/metrics` | kdokoli | Interní metriky pro UI: latence AI, připojení klienti |
| GET | `/api/timezone/info` | kdokoli | Nastavené časové pásmo zobrazení |
| POST | `/api/timezone/convert` | kdokoli | Převede čas UTC do pásma zobrazení |
| GET | `/api/changelog` | kdokoli | Seznam změn |
| GET | `/api/openapi.json` | kdokoli | Specifikace OpenAPI, sestavená z registrovaných cest |
| GET | `/api/docs` | kdokoli | Swagger UI nad touto specifikací |
| GET | `/api/config/view` | admin | Konfigurace s maskovanými tajemstvími |
| GET | `/api/config/validate` | kdokoli | Varování ke konfiguraci |
| GET | `/api/config/backup` | admin | Stáhne `config.yaml` |
| POST | `/api/config/restore` | admin | Nahraje nový `config.yaml` (znovu se načte) |
| POST | `/api/config/update` | admin | Změní hodnoty konfigurace |
| GET | `/api/config/history` | admin | Snímky konfigurace |
| GET | `/api/config/history/<sid>` | admin | Jeden snímek |
| GET | `/api/config/history/diff` | admin | Rozdíl dvou snímků (`from`, `to`) |
| GET | `/api/config/diff` | admin | Rozdíl běžící a uložené konfigurace |
| POST | `/api/config/hash_password` | admin | Hash bcrypt hesla pro `config.yaml` |
| POST | `/api/system/restart` | admin | Restartuje službu |
| GET | `/api/system/errors` | admin | Poslední chyby serveru |
| GET | `/api/system/ssh-config` | kdokoli | Nastavení SSH a otisk klíče |
| POST | `/api/system/ssh-config` | admin | Změní nastavení SSH |
| POST | `/api/system/ssh-key` | admin | Nahraje nový soukromý klíč SSH |
| GET | `/api/system/ssh-pubkey` | kdokoli | Veřejný klíč pro `authorized_keys` |
| POST | `/api/system/ssh-test` | admin | Otestuje SSH na host |
| POST | `/api/system/logrotate` | admin | Spustí logrotate pro logy Sentinelu |
| POST | `/api/system/test-url` | admin | Otestuje dostupnost URL |
| POST | `/api/dns/check` | admin | Spustí kontrolu DNS hned |
| GET, POST | `/api/admin/log_level` | admin | Přečte nebo změní úroveň logování za běhu |
| GET | `/api/admin/db_stats` | admin | Velikost databáze a počty řádků |
| GET | `/api/admin/audit_trail` | admin | Jednotný auditní záznam |
| GET | `/api/audit` | superadmin | Auditní záznam; filtry `kind`, `actor`, `q`, `since`, `limit`, `offset` |
| GET | `/api/audit/verify` | superadmin | Ověří, že řetěz auditního záznamu není porušený |
| GET | `/api/audit/export.csv` | superadmin | Auditní záznam jako CSV, stejné filtry |
| GET | `/api/backups` | superadmin | Zálohy, jejich plán, šifrování a retence |
| POST | `/api/backups` | superadmin | Vytvoří zálohu hned |
| GET | `/api/backups/<name>` | superadmin | Stažení; jen přihlášená osoba, API klíče dostanou 403 |
| DELETE | `/api/backups/<name>` | superadmin | Smaže zálohu |
| POST | `/api/backups/<name>/verify` | superadmin | Zkontroluje zálohu |
| POST | `/api/admin/prune` | admin | Pročistí databázi hned |
| POST | `/api/admin/aggregate_telemetry` | admin | Agreguje starou telemetrii hned |
| GET | `/api/admin/security_check` | admin | Kontrola vlastních bezpečnostních hlaviček |
| POST | `/api/admin/validate_url` | admin | Odmítne URL mířící na privátní adresy (kontrola SSRF) |
| POST | `/api/plugins/reload` | admin | Znovu načte detektory |
| POST | `/api/plugins/toggle` | admin | Zapne nebo vypne detektor |
| POST | `/api/plugins/toggle_notify` | admin | Zapne/vypne notifikace detektoru |
| GET | `/api/plugins/stats` | kdokoli | Statistika detektorů (`plugin_label`) |
| GET | `/api/plugins/graph` | kdokoli | Data grafu detektorů |
| GET | `/api/plugins/<plugin_name>/log` | kdokoli | Poslední záznamy jednoho detektoru (`limit`) |
| GET | `/api/patterns` | kdokoli | Vlastní detekční vzory |
| POST | `/api/patterns` | admin | Přidá vzor |
| POST | `/api/patterns/<pid>/toggle` | admin | Zapne nebo vypne vzor |
| DELETE | `/api/patterns/<pid>` | admin | Smaže vzor |
| POST | `/api/patterns/suggest` | admin | Model navrhne vzory z historických nálezů |
| GET | `/api/patterns/unmatched` | admin | Řádky, které vypadají jako problém, ale nic je nezachytilo |
| POST | `/api/patterns/unmatched/suggest` | admin | Model navrhne vzor pro takové řádky |
| GET | `/api/docs/nav` | kdokoli | Menu vestavěné dokumentace (`lang=en`) |
| GET | `/api/docs/page` | kdokoli | Jedna stránka dokumentace jako HTML (`slug`) |
| GET | `/api/docs/search` | kdokoli | Hledání v dokumentaci (`q`) |
| GET | `/api/docs/asset` | kdokoli | Obrázek nebo soubor odkazovaný ze stránky (`p`) |

### Audit a forenzní analýza

Všechny forenzní endpointy jsou jen pro admina. Okno je `hours`, nebo explicitní `since` / `until`.

| Method | Path | Role | Popis |
|---|---|---|---|
| GET | `/api/forensics/summary` | admin | Statistika okna: hosty, aktéři, varování, histogram |
| GET | `/api/forensics/timeline` | admin | Sloučená časová osa relací roota, nálezů, akcí, přihlášení a AI sezení |
| GET | `/api/forensics/security-log` | admin | Trvalá bezpečnostní historie včetně rotovaných souborů |
| GET | `/api/forensics/auto-response` | admin | Automatické reakce, provedené i odmítnuté |
| GET | `/api/forensics/search` | admin | Jeden účet, IP nebo hostname napříč všemi zdroji (`q`) |
| GET | `/api/forensics/export` | admin | Jeden export pro zprávu o incidentu |

### Exporty

| Method | Path | Role | Popis |
|---|---|---|---|
| GET | `/api/export/incidents.csv` | kdokoli | Nálezy jako CSV; `?resolved_days=N` přidá i vyřešené za tu dobu |
| GET | `/api/export/incidents.md` | kdokoli | Nálezy jako Markdown |
| GET | `/api/export/incidents.html` | kdokoli | Nálezy jako report HTML |
| GET | `/api/export/telemetry.csv` | kdokoli | Telemetrie jako CSV |
| GET | `/api/export/audit.csv` | admin | Audit jako CSV |
| GET | `/api/v1/clusters/summary` | any | Uzly plánovače, přihlašovací a management stroje a jejich nálezy po clusterech; ne pro účty omezené na stroje |
| GET | `/api/v1/clusters/<cluster>/summary` | any | Totéž pro jeden cluster |
| GET | `/api/export/grafana_dashboard.json` | kdokoli | Definice dashboardu pro Grafanu |
| GET | `/api/export/prometheus_rules.yaml` | kdokoli | Pravidla alertů pro Prometheus z nastavení SLA a eskalací |
| GET | `/api/export/db_backup` | superadmin | Záloha databáze |
| GET | `/api/history` | kdokoli | Historie vydání serveru (`HISTORY.md`) |

### Příjem dat a příchozí webhooky

Tyto endpointy nepoužívají `requires_auth`; každý má vlastní přístupový údaj.

| Method | Path | Přístupový údaj | Popis |
|---|---|---|---|
| POST | `/api/v1/agent/ingest` | `Authorization: Bearer <token agenta>` | Hlášení agenta: heartbeat, události, metriky, AI sezení (příklad níže). Přes Sentinel Proxy také s `X-Sentinel-Relay`, viz [Přes proxy](agent-protocol.md#pres-proxy) |
| POST | `/api/v1/ingest/bulk` | token u každé položky | Až 100 hlášení agentů v jednom požadavku: `{"alerts": [{hostname, token, events}]}` |
| POST | `/api/overwatch/ingest` | token agenta v `X-Overwatch-Token` (nebo `token` v těle) | Příjem stavu clusteru: zdraví uzlů po clusterech |
| POST | `/api/aegis/ingest` | token agenta hostitele sondy v `X-Aegis-Token` | Hlášení sondy Aegis (objekt JSON s `host`, špatný token `401`, neplatné tělo `400`). Odpověď: `{status, alerts, commands, blocklist?}`; `commands` jsou příkazy čekající na sondu. Nová nepotvrzená sonda dostane `unconfirmed: true` a její data se neukládají |
| POST | `/api/ingest/windows` | `Authorization: Bearer <windows_ingest_key>` | Události z hostů s Windows (`host`, `events`). Odpověď řekne, kolik událostí nepřijal (`dropped`) |
| GET | `/api/inbound/status` | admin | Kdy se který příchozí webhook (`grafana`, `alertmanager`, `webhook`, `zabbix`) naposledy ozval, s počty a chybami od startu (server 206) |
| POST | `/api/inbound/webhook` | token webhooku | Obecný alert: `host`, `plugin`, `message`, `severity`, `status` (`resolved` ho uzavře) |
| POST | `/api/inbound/grafana` | token webhooku | Alerty z Grafany (legacy i unified alerting) |
| POST | `/api/inbound/alertmanager` | token webhooku | Prometheus Alertmanager |
| POST | `/api/inbound/zabbix` | token webhooku | Webhook typu média Zabbix (plochý JSON) |

Limity `/api/inbound/*` (od 2026.12.198): 120 požadavků za minutu z jedné adresy (`429`), 4 MB a 1000 alertů v jednom požadavku; nečitelné tělo vrátí `400`.

**Token webhooku.** Příchozí webhooky se odmítají (`401`), dokud není v `config.yaml` nastaven `inbound_webhook.token`. Požadavek projde, když

- ho nese hlavička `Authorization: Bearer <token>` (od 2026.12.198), nebo
- URL nese `?token=<token>` (reverzní proxy ho může zapsat do logu), nebo
- sedí hlavička `X-Hub-Signature-256: sha256=<HMAC-SHA256 surového těla s tokenem jako klíčem>`.

Volitelně pošlete `X-Webhook-Timestamp: <unixové sekundy>`. Čas se nesmí od času serveru lišit o víc než 5 minut a stejná kombinace token + čas + tělo projde jen jednou (ochrana proti přehrání).

**Povinný podpis.** S `inbound_webhook.require_signed: true` (od 2026.12.203, výchozí vypnuto) samotný token nestačí. Každý požadavek musí mít `X-Webhook-Timestamp` (unixové sekundy, nejvýš 5 minut od serveru), `X-Webhook-Nonce` (8–128 znaků, pokaždé nové) a `X-Webhook-Signature: sha256=<hex HMAC-SHA256 s tokenem jako klíčem z "<timestamp>.<nonce>." a za tím tělo>`. Žádný požadavek tak nejde poslat znovu (použitá čísla si server pamatuje do restartu). Grafana, Alertmanager ani Zabbix to samy neumějí.

```bash
BODY='{"host":"web01","plugin":"disk_full","message":"Disk 95 %","severity":"high"}'
TS=$(date +%s)
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$WEBHOOK_TOKEN" -r | cut -d' ' -f1)
curl -X POST https://sentinel.example.com/api/inbound/webhook \
  -H "Content-Type: application/json" \
  -H "X-Webhook-Timestamp: $TS" -H "X-Hub-Signature-256: sha256=$SIG" \
  -d "$BODY"
```

Závažnosti `critical` a `error` jdou do bezpečnostního kanálu, vše ostatní do kanálu agentů.

### Veřejné endpointy

| Method | Path | Přístupový údaj | Popis |
|---|---|---|---|
| GET | `/metrics` | `?token=<prometheus.scrape_token>` nebo relace | Metriky pro Prometheus |
| GET | `/healthz` | žádné | Pro vnějšího hlídače: `200 {"ok": true}`, nebo `503`, když se zastavila některá sběrná smyčka nebo neodpovídá databáze |
| GET | `/manifest.webmanifest` | žádný | Manifest webové aplikace (název instance, ikony) |
| GET | `/sw.js` | žádný | Service worker; cachuje jen verzované statické soubory, nikdy stránky ani odpovědi API |
| GET | `/no-role` | — | Stránka pro přihlášeného, který nemá roli |

`/metrics` exportuje `sentinel_info`, `sentinel_active_issues_total{channel}`, `sentinel_agent_online{host}`, `sentinel_agents_pending` (stroje čekající na schválení; `sentinel_agent_online` nemají) a `sentinel_telemetry_<kategorie>{type,host}` (poslední hodnota každé metriky za 2 hodiny).

## Příklady

### `GET /api/v1/issues`

```bash
curl -H "X-API-Key: $SENTINEL_KEY" \
  "https://sentinel.example.com/api/v1/issues?include_ignored=1"
```

```json
{
  "status": "ok",
  "issues": [
    {
      "key": "AGENT|web01|agent_storage_capacity_monitor",
      "status": "active",
      "ignored": false,
      "first_seen": "2026-12-01T08:12:40+00:00",
      "firstSeen": "2026-12-01T08:12:40+00:00",
      "occurrence_count": 412,
      "occurrenceCount": 412,
      "plugin_name": "agent_storage_capacity_monitor",
      "pluginName": "agent_storage_capacity_monitor",
      "db_severity": "medium",
      "dbSeverity": "medium",
      "acknowledged_by": "",
      "snoozed_until": "",
      "channel_type": "agent",
      "channelType": "agent",
      "last_seen": "2026-12-07T09:30:02+00:00",
      "lastSeen": "2026-12-07T09:30:02+00:00",
      "missing_count": 0,
      "missingCount": 0,
      "host": "web01",
      "cluster": "HOME",
      "log_file": "agent_storage_capacity_monitor",
      "logFile": "agent_storage_capacity_monitor",
      "last_line": "/var is 91 % full",
      "lastLine": "/var is 91 % full",
      "severity": "WARNING"
    }
  ]
}
```

| Pole | Význam |
|---|---|
| `first_seen` | Kdy byl nález poprvé zaznamenán — základ pro jeho stáří |
| `occurrence_count` | Kolikrát byl potvrzen (roste s každým hlášením, měří tedy spíš trvání než opakování) |
| `plugin_name` | Jméno detektoru; `log_file` nese kvůli kompatibilitě tutéž hodnotu |
| `db_severity` | **Skutečná** závažnost z databáze: `critical`, `high`, `medium`, `low` nebo prázdné |
| `seznam` | Do kterého seznamu nález patří — `security`, `root`, `agent`, `infra` nebo `rt` — podle stejného třídiče jako počty v nabídce a okna nálezů (samotný `channel_type` RT tikety nepozná) |
| `acknowledged_by`, `snoozed_until` | Kdo nález převzal; do kdy je odložený |
| `ignored` | Zda je klíč na seznamu ignorovaných |
| `severity` | Odvozená jen z kanálu (`CRITICAL` pro security a root, jinak `WARNING`), ponechaná kvůli mobilní aplikaci. Řaďte podle `db_severity` |

Každé pole má i dvojče v camelCase (`firstSeen`, `channelType` …), které čte mobilní aplikace. Bez `include_ignored` (hodnoty `1`, `true`, `yes`) se ignorované nálezy vynechají, stejně jako ve starších verzích.

### Nález pro čtení (`view`)

Nálezy mají `view`, nález rozebraný ke čtení, v jazyce podle `?lang=`. `last_line` a `text` zůstávají. Hodnoty posílají stroje: před zobrazením je escapujte.

| Kde | Pole |
|---|---|
| seznam `/api/v1/issues` | `title` (jeden řádek, nejvýš 90 znaků), `group`, `group_title`. Nálezy se stejným neprázdným `group` jsou stejný druh problému, třeba na více strojích; prázdné = nález stojí sám |
| detail `/api/issues/<key>/detail` (`issue.view`) | totéž a `text`, `facts` (`label`, `value`, `kind`), `items` (`name`, `note`, `detail` s řádky `added`, `removed`, `changed`, nebo null), `items_title` (nadpis nad položkami, může být prázdný), `more` (kolik položek stroj nevypsal), `advice`, `raw` (původní zpráva) |
| `/api/issues/history`, `/api/security_center/host/<host>` | `title` |
| `/api/forensics/timeline`, `/api/forensics/security-log` (`events[]`) | `title`, věta pro člověka; jen když je zadané `lang`, ostatní pole zůstávají původním záznamem |
| `/api/v1/clusters/summary` | bez `view`: nálezy mají vedle `text` (zůstává původní zpráva) také `title` |

### Příjem od agenta

```http
POST /api/v1/agent/ingest
Authorization: Bearer <token agenta>
Content-Type: application/json

{
  "timestamp": "2026-12-07T09:30:00+00:00",
  "hostname": "web01",
  "agent_version": "2026.12.035",
  "os_name": "Debian GNU/Linux 12 (bookworm)",
  "os_id": "debian",
  "events": [
    {"plugin": "agent_storage_capacity_monitor", "status": "WARNING",
     "severity": "medium", "message": "/var is 91 % full"},
    {"plugin": "agent_service_monitor", "status": "OK", "message": "all services running"}
  ],
  "metrics": {"disk_pct:/var": 91.0, "agent_cycle_sec": 1.4},
  "ai_sessions": []
}
```

```json
{"status": "success", "processed": 2}
```

- Každá událost se stane nálezem `AGENT|<hostname>|<plugin>`. Stav `OK` nebo `RESOLVED` ho uzavře; nález, který agent přestane hlásit, se uzavře automaticky.
- `metrics` se ukládá jako telemetrie a porovnává s prahy agenta. `ai_sessions` (i prázdný seznam) aktualizuje evidenci AI sezení.
- V režimu údržby se heartbeat aktualizuje, ale nálezy se neukládají.
- Odpověď může nést `issued_token` (viz automatická registrace a rotace tokenů). Vzdálené posílání configu neexistuje: konfiguraci agenta spravuje jeho balíček a vaše správa konfigurace.
- **Komprese.** Tělo poslané s `Content-Encoding: gzip` (volba agenta `sentinel_api.gzip: true`) se rozbalí; velikost po rozbalení je omezena na 8 MB (nad ní `413`).
- **Dílčí hlášení.** Hlášení s `"partial": true` a každé hlášení od zařízení kategorie `alert` nebo `hw` nese jednotlivé události, ne celý stav, takže nálezy, které v něm chybí, se **neuzavírají**.
- **Ohlášené zastavení.** Hlášení `{"hostname": "web01", "stopping": {"reason": "..."}}` (agent ho posílá při SIGTERM) jen zapíše čas a důvod zastavení; nic jiného se z něj nezpracuje. Nevrátí-li se agent do vypršení limitu heartbeatu, nález `agent_offline` řekne, že byl zastaven.
- **Automatická registrace.** Je-li nastaven `auto_register_token`, požadavek ověřený tímto sdíleným tokenem zaregistruje **nový** hostname (čeká na schválení) a odpověď vrátí `issued_token`, který si agent uloží a dál používá. Pro existující záznam platí sdílený token jen dokud čeká na schválení a vlastní token nepoužil; schválený záznam dostane `401` (viz [Přeinstalace stroje](../admin/agents.md#preinstalace-stroje)).
- **Rotace tokenů.** Je-li nastaveno `agent_protocol.token_rotate_days`, může `issued_token` nést i vyměněný token; předchozí platí ještě 1 hodinu.
- Chyby: `401` (chybí hostname nebo token, špatný token), `400` (tělo není objekt), `429` (limit).

### Co dostane nástěnná obrazovka

`GET /api/display` odpoví `{"v": 1, ...}`. Část, kterou účet klíče nesmí vidět nebo která není nastavená, chybí.

| Pole | Obsah |
|---|---|
| `overview` | otevřené nálezy podle závažnosti a nejvýš pět nejnovějších kritických a vysokých: `host`, `severity`, název, druh `kind` z pevného seznamu (`disk`, `offline`, `backup`, `service`, `vulnerability`, `login`, `files`, `attack`, `other`), `first_seen` |
| `agents` | stroje: stav, nejhorší závažnost, nejplnější disk a teplota procesoru |
| `duty` | kdo má službu dnes a zítra, když jsou služby nastavené |
| `history` | stroje online po hodinách za poslední den; ne pro účty omezené na stroje |
| `summary`, `countries`, `places`, `services`, `unread` | čísla z Alertu, místa útoků a hlídané služby, když účet smí Alert vidět; `unread` jmenuje části, které teď neodpověděly |

Z textů se odstraní IP, MAC a e-mailové adresy a kanál ROOT v odpovědi není. Posílejte `ETag` zpět v `If-None-Match`: nezměněná odpověď je prázdná `304`. Limit klíče `read:display` je 60 požadavků za minutu.

### `GET /api/status_check`

```json
{
  "version": "2026.12.070",
  "issues": 3,
  "agent_issues": 5,
  "root_issues": 0,
  "security_issues": 1,
  "rt_issues": 0,
  "rt_enabled": false,
  "ai_sessions": 2,
  "overwatch_nodes": 0,
  "overwatch_bad": 0,
  "pending": 1,
  "rag_ready": true,
  "queue_depth": 0,
  "mqtt_enabled": false,
  "mqtt_connected": false,
  "teams_enabled": true
}
```

Počty nezahrnují ignorované nálezy a třídí se stejně jako okna nálezů. `root_issues` se počítá jen superadminům a klíčům `read:root`; ostatním je `0`. `rt_issues` je počet z tiketového systému, `overwatch_*` z příjmu stavu clusteru.

## Události Socket.IO

Webové rozhraní se připojuje na `/socket.io/` (polling s přechodem na WebSocket). Spojení vyžaduje stejné přihlášení jako REST API; bez něj se odmítne:

| Přihlášení | Jak ho poslat |
|---|---|
| Relace prohlížeče | cookie `session`, kterou prohlížeč pošle sám |
| API klíč | hlavička `X-API-Key`, nebo auth payload Socket.IO `{"api_key": "<klíč>"}` pro klienty, kteří neumí nastavit hlavičky |
| HTTP Basic | hlavička `Authorization: Basic …` |

Přijímají se jen požadavky ze stejného původu. Musí-li se připojit klient z jiného původu, uveďte ho v `socketio_allowed_origins` v `config.yaml` (čte se při startu, viz [Konfigurace](../admin/configuration.md)).

| Událost (server → klient) | Data | Kdy |
|---|---|---|
| `new_alert` | `{key, channel, status}` | Agent nahlásil nález (v jakémkoli stavu) |
| `new_alert` | `{type: "new_action", text}` | Byla navržena nová akce |
| `new_issue` | `{type, key, host, last_line, channel_type, severity, plugin}` | Vznikl nový nález (ne při dalších potvrzeních). Posílá se všem přihlášeným spojením; nálezy kanálu ROOT jen spojením superadminů |
| `ai_alert` | `{key, host, plugin, message, acted, ts}` | Agent zjistil použití AI nástroje; `acted` je true jen po skutečném ukončení procesů |
| `issue_resolved` | `{key, auto: true}` | Nález agenta se uzavřel, protože ho agent přestal hlásit |
| `api_watch_alert` | `{kind, ip, message}` | Podezřelé použití API, například sledovaného přístupového údaje |
| `people_message` | `{talk, id, what}` | V konverzaci, kterou člověk smí číst, se něco změnilo: `new`, `read` nebo `deleted`. Text v ní nikdy není; spojení s klíčem API potřebuje právo na zprávy |

| Událost (klient → server) | Data | Účinek |
|---|---|---|
| `people_viewing` | `{talk}` | Konverzace na obrazovce, `null` pro žádnou; na to, co člověk vidí, ho Sentinel neupozorňuje |
| `ping_presence` | `{room_id, user}` | Heartbeat mobilu, objeví se mezi připojenými klienty |

## Změny proti starší stránce API

Předchozí reference uváděla endpointy, které na současném serveru neexistují. Použijte náhrady:

| Uváděno dříve | Nyní |
|---|---|
| `POST /api/login` (JSON) | `POST /login` (formulář) a `POST /login/totp` |
| `/healthz`, `/api/health`, `GET /api/status` | `GET /api/status_check` (s přihlášením) nebo `GET /api/v1/status` (s přihlášením); `/status` a `/status.json` byly také odstraněny |
| `GET/DELETE /api/v1/issues/<key>`, `…/acknowledge`, `…/tag`, `…/comment`, `…/history` | endpointy `/api/issues/<key_b64>/…` výše |
| `POST /api/v1/issues/batch_analyse` | `POST /api/analyze/active_issues`, `POST /api/incidents/analyze` |
| `/api/v1/agents`, `/api/v1/agents/<hostname>`, `/api/v1/agents/register` | `/api/agents/list`, `/api/agents/<hostname>/detail`, `/api/agents/register`, `/api/agents/delete` |
| `POST /api/v1/actions/<id>/approve`, `/reject`, `GET …/output` | `…/execute`, `…/delete`, `POST /api/ssh/stream` |
| `GET /api/analytics/changes_since_login` | `GET /api/analytics/changes_recent`, `/api/overview?since=` |
| `GET /api/admin/backup/download`, `POST /api/admin/backup/s3` | `GET /api/export/db_backup`, `GET /api/config/backup` |
| `GET /api/export/incidents`, `GET /api/export/telemetry` | `…/incidents.csv`, `…/telemetry.csv` |
| `PUT /api/patterns/<id>` | `POST /api/patterns/<id>/toggle` |
| Socket.IO `resolve`, `agent_status`, `telemetry_update`, `chat_message`, klientské `chat` | `new_alert`, `new_issue` (znovu od v2026.12.080), `issue_resolved`; chat jde přes `POST /api/chat` |
| API klíče jako `Authorization: Bearer` | hlavička `X-API-Key` (Bearer je jen pro tokeny agentů) |
| `POST /api/agents/<hostname>/config`, `config_update` v odpovědi na ingest | odstraněno; konfigurace agenta přichází z balíčku a správy konfigurace |
