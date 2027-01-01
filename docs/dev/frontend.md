# Frontend

This page explains how the Sentinel web interface is built: which files exist, how a page loads, how live updates arrive and how to add a new UI feature from the server route all the way to a test.

The frontend is deliberately simple: **no build tool, no framework, no npm in production**. It is one Jinja2 template, a handful of plain JavaScript files that share the global scope, and one stylesheet. Python renders some HTML on the server (for example finding cards), JavaScript fetches JSON and renders the rest.

!!! info "Where the code lives"
    All paths on this page are relative to the `sentinel/` package in the Sentinel repository. For the overall picture of the server see [Architecture](architecture.md), for the endpoints the UI calls see [API](api.md).

## File map

| File | What it does |
|---|---|
| `templates/index.html` | The single page application shell: header, sidebar, all modals, the chat. Loads every script with `defer` and `?v=<subversion>` |
| `templates/login.html` | Login page (separate, no application scripts) |
| `static/i18n.js` | Translation dictionary (`cs` and `en`), `t()`, `applyI18n()`, the language toggle and the `MutationObserver` that translates server HTML |
| `static/script-base.js` | Shared basics loaded right after i18n: toasts, time formatting, severity helpers, own dialogs (`_uiConfirm`, `_uiPrompt`), keyboard and Back handling in modals, service worker registration |
| `static/script-core.js` | CSRF fetch wrapper, Socket.IO connection, connection badge, theme, status polling (`updateStatus`), chat |
| `static/script-modals.js` | Finding lists per category (`openIssuesModal`, `refreshModalIssuesContent`), pending actions, connected clients |
| `static/script-messages.js` | Messages between people (`openMessages`), the number of unread in the header |
| `static/script-agents.js` | Agents and satellites: registration, agent table, agent detail |
| `static/script-ui.js` | Dashboard, charts, tools, settings, notifications, queue and connection details, many smaller windows |
| `static/script-overview.js` | Overview (tiles, "What to deal with now", summary) from `/api/overview`; `_mainTab()` switches between the overview, the chat and Security Center |
| `static/script-status.js` | The four badges in the header, the window "Status" and the numbers in the menu; computed from data the page already has, no request of its own |
| `static/script-seccenter.js` | Security Center: the page and the window of one machine; the view is kept in the address (`#security?…`) |
| `static/script-incidents.js` | Unified incident list with filters, saved views and a side panel with advice, actions and a timeline; links `#issue/<key>` and `#find/<text>` |
| `static/script-nav.js` | Command palette (Ctrl+K), host card, icon sidebar |
| `static/script-duty.js` | Duty of the day: the badge and the month; loaded only when the duty is set up |
| `static/script-mobile.js` | Phone layout: bottom bar, gestures on cards |
| `static/script-docs.js` | Built-in documentation viewer (menu, search, chapters, Mermaid) |
| `static/style.css` | All styles: CSS variables, light/dark, severity colours, layout, phone breakpoints |
| `static/sw.js` | Service worker for the installable app (PWA) |
| `static/socket.io.js` | Socket.IO client |
| `static/chart.min.js`, `qrcode.min.js`, `sortable.min.js` | Third-party libraries (charts, QR codes for 2FA and phones, drag and drop) |
| `static/vendor/` | Third-party libraries loaded on demand: `mermaid-<version>.js`, `highlight-<version>.js` (code highlighting), `leaflet-<version>.js` + `world-countries.geojson` (agent map), `swagger-ui-bundle-<version>.js` (`/api/docs`) |
| `static/fa.min.css`, `static/webfonts/` | Icon font served locally |
| `static/icons/`, `favicon.svg` | Application icons (PWA, browser tab) |
| `routes/*.py` | Flask blueprints; some return HTML fragments (see [Server-rendered HTML](#server-rendered-html)) |
| `theme.py` | Theme presets and per-user custom colours, injected into the page by the server |
| `finding_advice.py` | The texts "Why it matters" and "What to do" by detector, in both languages |
| `docs_view.py`, `routes/docs.py` | Server side of the documentation viewer |

!!! warning "Generated files"
    `script-*.min.js`, `i18n.min.js` and `style.min2.css` are **generated at startup** and ignored by git. Never edit them; edit the source file and restart.

    `chart.min.js`, `qrcode.min.js`, `sortable.min.js` and everything in `static/vendor/` are **versioned third-party files**. Sentinel cannot regenerate them. Never delete them with a wildcard such as `static/*.min.js`; to force regeneration remove only `script-*.min.js` and `i18n.min.js`.

## How a page loads

```mermaid
sequenceDiagram
    participant B as Browser
    participant F as Flask
    participant S as Socket.IO
    B->>F: GET /
    F-->>B: index.html + theme CSS
    B->>F: GET /static/*.min.js?v=…
    F-->>B: scripts (cached 1 year)
    B->>B: i18n, base, core, …
    B->>S: connect
    B->>F: GET /api/status_check
    F-->>B: counts, badges
    B->>F: GET /api/overview
    F-->>B: overview data
```

1. `GET /` requires login (`@requires_auth`). The server renders `index.html` with the user's role, a CSRF token in a `<meta>` tag and the user's theme as inline CSS, so the page does not flash the default dark theme first.
2. Scripts are loaded with `defer` in a fixed order: libraries, `i18n.min.js`, `script-base.min.js`, `script-core.min.js`, then the feature scripts. All of them share the global scope, so a function defined in one file can be called from another or from an `onclick` attribute.
3. Every static URL carries `?v=<subversion>`. Static files are served with `Cache-Control: immutable` for a year; a new version changes the query string and the browser downloads the new file.
4. On `DOMContentLoaded`, `i18n.js` applies the chosen language and starts watching the DOM, `script-core.js` opens the Socket.IO connection and polls the status.

### Minification at startup

When Sentinel starts (`python -m sentinel`), it minifies the scripts and the stylesheet with `rjsmin` and `rcssmin` (both in `requirements.txt`):

| Source | Generated |
|---|---|
| `script-core.js`, `script-ui.js`, … (every `script-*.js`) | `script-*.min.js` |
| `i18n.js` | `i18n.min.js` |
| `style.css` | `style.min2.css` |

If minification fails (for example a minifier is missing), the **unminified files are copied under the expected names**. A slower page is better than a page where every script returns 404.

The list of files lives in `__main__.py`. When you add a new `script-*.js`, add it to that list **and** to `index.html`; a test checks that every `.min.js` referenced by the template is produced (see [Test guards](contributing.md#test-guards)).

## Live updates

Sentinel combines a push channel with polling:

| Mechanism | Used for |
|---|---|
| Socket.IO events `new_alert`, `issue_resolved` | Something changed: refresh the status counts right away |
| Socket.IO event `people_message` | Something is new in a conversation; it has no text, the page reads it from `/api/messages` |
| Socket.IO event `ai_alert` | AI alerts |
| Socket.IO event `new_issue` | Sent for every new finding; the web UI does not listen to it (polling covers it), the mobile app uses it for background notifications |
| `setInterval` polling | Status every 30 s, open finding list every 3 s, pending actions and clients every 5 s, overview every 60 s |
| `BroadcastChannel('sentinel_status')` | Other tabs of the same browser refresh too |

```mermaid
flowchart LR
    D[Detector / agent] --> SP[save_problem]
    SP --> DB[(SQLite)]
    SP --> E[Socket.IO emit]
    E --> C[script-core.js]
    C --> U[updateStatus]
    U --> A["/api/status_check"]
    T[Timer 3 s] --> R[refreshModal…]
    R --> H["/api/modal_issues"]
    H --> M[Modal body]
```

The Socket.IO event carries little data. It is a signal; the browser then asks the API for the current state. If the socket drops (proxy, sleep, network), polling keeps the page correct, only slower. The first badge in the header reports a lost connection; the row *Connection and server* in the window "Status" shows the state of the socket.

!!! note "Socket.IO behind a reverse proxy"
    The client starts with long polling and upgrades to WebSocket. The proxy must forward the `Upgrade` header; see the deployment guide.

!!! note "The socket requires login"
    The server refuses a Socket.IO connection without a valid session, API key or Basic credentials, and accepts only same-origin requests (exceptions in `socketio_allowed_origins`). The page uses its session cookie, so nothing extra is needed in `script-core.js`. See [API — Socket.IO events](api.md#socketio-events).

### Refresh without losing what the user is doing

Open modals redraw their content every few seconds by replacing `innerHTML`. Without care, that would close menus and throw away half-typed text. `refreshModalIssuesContent(true)` therefore:

1. **Skips** the automatic refresh while the user is working: focus in an input, textarea or select, text typed in a filter, an open colour picker, snooze menu or action menu, an expanded inline detail, or a running AI result.
2. **Remembers state before redrawing and restores it after**:
    - which collapsible groups (`<details data-group-key="…">`) were open or closed,
    - open inline comment rows, their text, caret position and focus,
    - the scroll position of the modal body and of inner scrollable areas.

Follow the same pattern in any new window that refreshes itself: give expandable elements a **stable key** (`data-group-key`, an id derived from the finding key), collect state before replacing HTML, restore it after.

## Server-rendered HTML

Finding cards are not built in JavaScript. `routes/issues_render.py` renders them in Python (`generate_modal_issues_html`) and `/api/modal_issues/<channel>` returns `{"html": "…"}`. This keeps the card logic (severity, category, duration, tags, comments, menu of actions) in one place for every list.

Rules for HTML built in Python:

- **Escape every value** that comes from data with `html.escape()`. Log lines, host names and comments are untrusted.
- **Every `onclick="fn(…)"` must name a function that exists in JavaScript.** A test enforces this.
- **Text that should be translated** carries `data-i18n="key"` with the Czech text as content. Python does not know the user's language; the browser translates the fragment when it is inserted (see below). Finding texts themselves are localised on the server from the `?lang=` parameter.

## Questions to the user

Do not use the browser's `confirm()` and `prompt()`; `tests/test_ui_dialogs.py` refuses them. `script-base.js` has replacements that return a promise:

```javascript
if (!(await _uiConfirm(text, {danger: true, okText: t('dlg_delete')}))) return;
const name = await _uiPrompt(text, '', {okText: t('dlg_save')});   // null = cancelled
```

- **Always `await`.** A promise is always true, so without it the action would run with no answer.
- The page does not stop while the question is open. Read what you need from the page **before** asking.
- `okText` names the action (*Delete*, *Block*), not "OK". `danger: true` marks an action that cannot be undone and puts the focus on *Cancel*.
- When the action can be undone, do not ask: do it and offer **Undo** in a toast.

## Translations (i18n)

The UI is fully available in Czech (default) and English. The language is stored per browser in `localStorage` under `sentinel_lang`.

| Where the text is | How it is translated |
|---|---|
| JavaScript | `t('key')` or `t('key', {n: 5})` for `{n}` placeholders |
| Static HTML in `index.html` | `data-i18n="key"`, `data-i18n-placeholder="key"`, `data-i18n-title="key"` |
| HTML from the server | Same attributes; a `MutationObserver` on `document.body` translates every added node when the language is not Czech |

`t()` looks the key up in the current language, falls back to Czech and finally to the key itself. Switching the language re-applies translations and fires a `sentinel:lang` event, so code that builds text in JavaScript can redraw.

!!! tip "Keys in both languages"
    Add every new key to **both** the `cs` and the `en` block of `i18n.js`, with the same `{placeholders}`. The test `test_i18n_keys` fails if a used key is missing in either language or the placeholders differ.

## Styles and themes

`style.css` is organised around CSS variables on `:root` (dark is the default) and overrides under `body.light-mode`.

| Variables | Meaning |
|---|---|
| `--bg`, `--panel`, `--card-bg`, `--input-bg`, `--border` | Surfaces |
| `--text`, `--text-main`, `--text-muted` | Text |
| `--accent`, `--success`, `--error`, `--warning` | Accents and states |
| `--sev-critical`, `--sev-high`, `--sev-medium`, `--sev-low` | Severity colours, used by `.sev-*` classes, chips, badges and card stripes |

Themes come from `theme.py`: presets (`auto`, `dark`, `light` and a few coloured ones) plus optional custom colours per user. The server injects the chosen variables as inline CSS. `auto` follows the operating system (`prefers-color-scheme`) and switches live when the system does.

When you add styles:

- use the variables, never hard-coded colours, so every theme works;
- never encode meaning only by colour: severity always has an icon and a text label as well;
- check the layout on a phone width (around 390 px); the phone breakpoint is 768 px.

## Security headers

Every response gets security headers from `chat_service.py`:

| Header | Value (summary) |
|---|---|
| `Content-Security-Policy` | `default-src 'self'`; `script-src 'self' 'unsafe-inline'`; `style-src 'self' 'unsafe-inline'`; `font-src 'self'`; `img-src 'self' data: blob:`; `connect-src 'self' ws: wss:`; `frame-ancestors 'none'` — no CDN is allowed |
| `X-Frame-Options` | `DENY` |
| `X-Content-Type-Options` | `nosniff` |

Practical consequences:

- `fetch()` and WebSockets can only reach the Sentinel server itself. Calls to third-party APIs from the browser are blocked; do them on the server if needed.
- Serve new libraries **locally** from `static/` or `static/vendor/`; a script or stylesheet from a CDN is blocked by the CSP. The UI must work on networks without internet access.
- The agent map follows the same rule: it draws bundled country outlines (Natural Earth) with Leaflet instead of loading map tiles, and agent locations come from the server's local GeoLite2 database (`geoip_db`).
- State-changing requests (`POST`, `PUT`, `DELETE`) need the CSRF token. The fetch wrapper in `script-core.js` adds the `X-CSRF-Token` header automatically, so use plain `fetch()`.

## Installable app (PWA)

| Part | Behaviour |
|---|---|
| `/manifest.webmanifest` | Generated by `routes/main.py`: name (with the instance name), icons, colours. Served without login |
| `/sw.js` | Served from the root so it controls the whole app. Registered by `script-base.js` only in a secure context (HTTPS or localhost) |
| Caching | **Only** versioned static files (`/static/…?v=…`). HTML pages and API responses are never cached: a monitoring tool must not show old data as current |
| Offline | A page navigation that fails shows a short "server unreachable" page with a retry button |

## Built-in documentation viewer

Sentinel shows this documentation inside the UI (*Documentation* at the bottom of the left menu). The Markdown comes from the `sentinel-docs` package; nothing is fetched from the internet.

```mermaid
flowchart LR
    MD[docs/*.md] --> DV[docs_view.py]
    MK[mkdocs.yml nav] --> DV
    DV --> R["/api/docs/*"]
    R --> JS[script-docs.js]
    JS --> V[Docs modal]
    JS -. lazy .-> MM["vendor/mermaid"]
```

- `docs_view.py` finds the docs directory (`DOCS_DIR` in the config), builds the menu from `nav` in `mkdocs.yml` including Czech titles, renders a page with Python-Markdown and searches the text. Czech content comes from `*.cs.md`; when a page has no Czech version, the English one is shown with a notice.
- `routes/docs.py` exposes `/api/docs/nav`, `/api/docs/page`, `/api/docs/search` and `/api/docs/asset`.
- `script-docs.js` draws the menu, the chapter list with scroll-spy, search and deep links `#docs/<page>:<chapter>`.
- Code blocks marked `mermaid` are rendered by the Mermaid library from `static/vendor/`. The script is **loaded only when a page contains a diagram**.

!!! note "Supported Markdown"
    The viewer uses Python-Markdown with `tables`, `fenced_code`, `toc`, `admonition`, `attr_list`, `def_list` and `footnotes`. MkDocs Material features such as content tabs are not rendered there, so the docs avoid them.

## Adding a UI feature end to end

The example adds a button that shows how many findings a host has. The same steps apply to any feature.

```mermaid
flowchart LR
    A[1 Route] --> B[2 Template]
    B --> C[3 JavaScript]
    C --> D[4 i18n keys]
    D --> E[5 Tests]
    E --> F[6 Restart, check]
```

**1. Route.** Add the endpoint to the blueprint that owns the area (here `routes/issues_*.py`). Protect it and check the role for anything that changes state.

```python
@bp.route('/api/issues/host_count/<host>')
@requires_auth
def api_issues_host_count(host):
    n = sum(1 for i in state.get_active_issues() if i.get('host') == host)
    return jsonify({"host": host, "count": n})
```

**2. Template.** Add the element to `templates/index.html`. Text gets a `data-i18n` key with the Czech text as content.

```html
<button onclick="showHostCount('web01')" data-i18n-title="hc_title" title="Počet nálezů">
  <i class="fa-solid fa-hashtag"></i> <span data-i18n="hc_button">Nálezy hostu</span>
</button>
```

**3. JavaScript.** Put the function into the script of that area (here `script-ui.js`). Use `fetch()` (the CSRF wrapper is automatic), `t()` for text and escape values you insert as HTML.

```javascript
async function showHostCount(host) {
    const r = await fetch(`/api/issues/host_count/${encodeURIComponent(host)}`);
    if (!r.ok) { showToast(t('api_error'), 'error'); return; }
    const d = await r.json();
    showToast(t('hc_result', {host: d.host, n: d.count}), 'info');
}
```

A new script file needs three things: the file, an entry in the minification list in `__main__.py` and a `<script defer>` tag in `index.html`.

**4. Translation keys.** Add the keys to both blocks of `static/i18n.js`:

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

**5. Tests.** Add a route test (see `tests/test_routes.py` for the Flask test client set-up) and run the whole suite. The existing guards check the rest automatically: the `onclick` target exists, the keys exist in both languages with matching placeholders, and every `.min.js` in the template is produced.

```bash
SENTINEL_DB_DIR=$(mktemp -d) python -m pytest tests/ -q
```

**6. Check in a browser.** Restart Sentinel (scripts are minified at startup), reload the page, try both languages, a light and a dark theme and a phone width. Watch the browser console: a `ReferenceError` or a CSP violation there means something is missing.

## See also

- [Contributing](contributing.md): development setup, tests, versioning
- [Architecture](architecture.md): server components and data flow
- [API](api.md): endpoints used by the UI
- [Detectors & Plugins](../components/plugins.md): writing a detector
