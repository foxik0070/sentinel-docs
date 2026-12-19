# Contributing

This page is for anyone who wants to change Sentinel or one of its components: how the code is split into repositories, how to set up a development environment, how to run the tests, how versions and packages work and how to write commit messages.

!!! tip "New to the code?"
    Read [Architecture](architecture.md) first for the big picture, then [Frontend](frontend.md) if you work on the web UI, or [Detectors & Plugins](../components/plugins.md) if you want to write a detector.

## Repositories

Sentinel is not one repository but a set of components that talk to each other over HTTP. Each has its own repository, tests and version.

| Repository | Purpose | Language |
|---|---|---|
| `Sentinel` | The central server: web UI, API, findings, notifications, AI chat | Python (Flask) |
| `sentinel-agent` | Daemon on every monitored machine; runs checks and sends results to Sentinel | Python |
| `sentinel-alert` | Security node: fail2ban and honeypot events, attack map, service checks | Python (FastAPI) |
| `sentinel-plugins` | Optional log detectors, installed as a separate package | Python |
| `sentinel-docs` | This documentation (MkDocs); also shown inside Sentinel | Markdown |
| `sentinel-console` | Terminal client (TUI) for Sentinel | Python (Textual) |
| `sentinel-overhealth` | Pull collector: logs into machines over SSH and writes logs for detectors | Python |
| `sentinel-hw` | Hardware status display for a Raspberry Pi (LEDs, buttons) | Python |
| `sentinel-app` | Mobile and desktop client | Flutter |
| `sentinel-aegis` | Network sensor daemon (Suricata on an inline bridge, reports to Sentinel) | — |
| `sentinel-ai-gateway` | One OpenAI-compatible endpoint in front of several model backends (in development, no release yet) | Python |

```mermaid
flowchart LR
    AG[sentinel-agent] -->|HTTPS| S[Sentinel]
    AL[sentinel-alert] -->|HTTPS| S
    OH[sentinel-overhealth] -->|logs| S
    PL[sentinel-plugins] -.->|detectors| S
    DO[sentinel-docs] -.->|docs| S
    S --> UI[Web UI]
    S --> CO[console / app]
    S --> HW[sentinel-hw]
```

## Development setup

### Requirements

- Linux (the server and the agent read `/proc`, systemd and similar).
- Python 3.10 or newer for the server (the oldest Python is set by the strictest dependency; NumPy 2.2 needs 3.10). The agent itself runs on much older interpreters.
- Git. Node.js is only needed for the optional JavaScript checks.

### Sentinel server

```bash
git clone <repository-url>/Sentinel.git
cd Sentinel
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
pip install pytest
```

!!! warning "Always set `SENTINEL_DB_DIR` for tests"
    The database directory defaults to `/var/lib/sentinel`. Importing `sentinel.state` opens a connection there. On a development machine that directory usually does not exist or is not writable, so point it to a temporary directory:

    ```bash
    export SENTINEL_DB_DIR=$(mktemp -d)
    ```

    Tests that need a database create their own temporary SQLite file, so this never touches real data.

### Running Sentinel locally

Sentinel reads its configuration from `/etc/sentinel/config.yaml`. A writable copy in `<data_dir>/config.yaml` (default `/opt/Sentinel/data/config.yaml`) takes precedence when it exists. Use a throwaway virtual machine or container for this, not a machine with a real installation.

```bash
sudo mkdir -p /etc/sentinel /var/log/sentinel/logs
sudo cp config.yaml.example /etc/sentinel/config.yaml
sudo editor /etc/sentinel/config.yaml      # set web.password, web.secret_key, paths
python -m sentinel --check-config          # 0 = OK, 1 = problems found
SENTINEL_DB_DIR=$(mktemp -d) python -m sentinel
```

Then open `http://localhost:5050/` and log in with `web.username` and `web.password`. That local account is a superadmin.

Useful settings for a test config:

| Key | Suggestion |
|---|---|
| `web.port` | `5050` (default) |
| `log_dir` | a directory you can write test logs into |
| `plugin_dir` | a list: the repository's `sentinel/plugins` plus a checkout of `sentinel-plugins` if you need its detectors |
| `ldap.enabled` | `false` |
| AI backend | leave pointing at nothing if you do not work on AI features; the UI still works |

Static files are minified when Sentinel starts, so restart it after changing JavaScript or CSS (see [Frontend](frontend.md#minification-at-startup)).

### Other components

| Repository | Setup |
|---|---|
| `sentinel-agent` | `pip install -r requirements.txt -r requirements-dev.txt` |
| `sentinel-alert` | `pip install -r requirements.txt -r requirements-dev.txt` (includes `pytest-asyncio`) and `httpx` |
| `sentinel-plugins` | needs a Sentinel checkout: next to it (`../Sentinel`) or set `SENTINEL_SRC=/path/to/Sentinel` |
| `sentinel-docs` | `pip install mkdocs-material mkdocs-static-i18n` plus the plugins listed in `mkdocs.yml` |
| `sentinel-console` | `pip install -r requirements.txt` |

## Running tests

| Repository | Command | Notes |
|---|---|---|
| `Sentinel` | `SENTINEL_DB_DIR=$(mktemp -d) python -m pytest tests/ -q` | the full suite; this is what CI runs |
| `Sentinel` | `bash tests/run_tests.sh` | a quick subset (safety, config, state, security, lifecycle…) |
| `sentinel-agent` | `python -m pytest` | `pytest.ini` sets `testpaths = tests`; the agent is built without reading its config file |
| `sentinel-alert` | `python -m pytest tests/ -q` | needs `pytest-asyncio`; without it async tests fail |
| `sentinel-plugins` | `python -m pytest tests/ -q` | skipped (not failed) when no Sentinel checkout is found |
| `sentinel-docs` | `python -m pytest -q tests` | runs `mkdocs build --strict`: broken links, missing pages and bad anchors fail |
| `sentinel-console` | `python -m pytest tests/ -q` | |
| `sentinel-hw` | `python -m pytest tests/ -q` | hardware is mocked, runs without a Raspberry Pi |

Some Sentinel tests skip themselves when an optional dependency (for example `chromadb` or `flask_socketio`) is missing. A skip is fine locally; CI installs everything from `requirements.txt`.

### Continuous integration

The Sentinel repository has a workflow in `.gitea/workflows/ci.yml` that runs on every push and pull request:

1. install `requirements.txt` and `pytest`,
2. `node --check` on the main scripts,
3. `ruff check` (warnings only),
4. `pip-audit` on the requirements (warnings only),
5. the full test suite with `SENTINEL_DB_DIR` pointing to a temporary directory.

`make test` runs a similar set locally (JavaScript syntax, ESLint `no-redeclare`, ruff, `tests/run_tests.sh`).

### Test guards

Several tests do not test one function but guard a whole class of mistakes. When one of them fails, it usually points at a real bug that would otherwise only show up in the browser.

| Test | What it guards |
|---|---|
| `tests/test_onclick_handlers.py` | Every `onclick="fn(…)"` (and other `on*` handlers) in templates, JavaScript and HTML built in Python names a function that exists in the frontend. Otherwise a click ends in a silent `ReferenceError` |
| `tests/test_i18n_klice.py` | Both languages in `i18n.js` have the same keys, every key used via `t('…')` or `data-i18n` exists, and `{placeholders}` match |
| `tests/test_config.py::…test_every_template_min_asset_is_generated` | Every `.min.js` the template loads is produced at startup (or exists as a file). A missing one would leave the UI blank |
| `tests/test_config.py::…test_minifiers_in_requirements` | `rjsmin` and `rcssmin` are in `requirements.txt` |
| `tests/test_config.py::…test_every_read_key_is_in_known_keys` | Every key the config loader reads is also in `_KNOWN_KEYS`. Otherwise the loader skips it as "unknown" and the option silently does nothing |
| `tests/test_ui_escaping.py` | Values inserted into server-rendered HTML are escaped |
| `sentinel-docs/tests/test_docs.py` | The documentation builds with `--strict` |

!!! note "Adding a config option"
    Read it in `config.py` **and** add its name to `_KNOWN_KEYS`, add it with a comment to `config.yaml.example` and document it. The known-keys test catches the second step if you forget it.

## Coding guidelines

- **Small, focused changes.** Change what the task needs; do not reformat or refactor unrelated code in the same commit.
- **Follow the surrounding style.** The code base mixes English and Czech identifiers and comments; keep whatever the file already uses.
- **Security basics:**
    - no credentials in code or examples; the config supports `{SECRET:ENV_VAR}` placeholders,
    - build SSH commands only through `ssh_utils`, never by string concatenation,
    - escape every value in HTML built in Python (`html.escape()`),
    - protect new endpoints with `@requires_auth` and check `g.user_role` for anything that changes state.
- **A test for every fix.** Write the test that reproduces the bug first, then fix it.
- **Diagnostics must not crash the service.** Validation and self-checks log problems and continue with safe defaults.

## Versioning

All components use **calendar versions** in the form `YYYY.MM.NNN`, for example `2026.12.004`: year, month and a sequence number within that month. The number says *when* a release was made, not how big the change is; it is not semantic versioning.

| Repository | Where the version is |
|---|---|
| `Sentinel` | `VERSION` in `sentinel/config.py` |
| `sentinel-agent`, `sentinel-docs`, `sentinel-overhealth` | `VERSION` file in the repository root |
| `sentinel-alert` | `VERSION` in `conf.py` |
| `sentinel-plugins` | `VERSION` in `version.py` |

Each component keeps its **own** sequence, so different components having different numbers is normal. Every release adds an entry at the top of the component's `HISTORY.md` (where it has one) describing what changed for the user:

```markdown
## v2026.12.005

- **Short title of the change** — what the user sees and why it matters.
```

A release goes in this order: finish and test the change, bump the version in its single source, add the `HISTORY.md` entry, commit, tag `v<version>`, build packages.

## Packages

Components are distributed as `.deb` and `.rpm` packages. Because the code is pure Python, **one architecture-independent package per format** (`noarch` RPM, `all` deb) covers every supported distribution; only the dependency metadata differs.

Components fall into three classes by where their dependencies come from:

| Class | Dependencies | What the package does |
|---|---|---|
| native | available in distribution repositories | declares them as package dependencies; installs without network access |
| venv | only on PyPI | the post-install script creates a virtual environment in the install directory and installs `requirements.txt` into it |
| files | none | only copies files (for example detectors) |

What this means for contributors:

- **A new Python dependency of a venv-class component must go into `requirements.txt`**, pinned. Anything installed by hand or by an install script only is missing from the package's environment.
- Packages contain the code, a systemd unit and default data, never local configuration, databases, keys, `.git` or `__pycache__`.
- Configuration lives in `/etc/…` and runtime data in `/var/lib/…`; code must not write next to itself.
- Where a component is installed from a package, update it with a package, not by copying files over it. The package manager would otherwise put the old files back on the next upgrade.

## Commit messages

Describe **the change**, not the environment it was tested in.

| Good | Bad |
|---|---|
| `fix: findings list keeps open comment rows on refresh` | `fix: works on web01 now` |
| `feat(agent): range syntax in allowed_ports` | `deployed to 12 servers, 400 alerts less` |
| `docs: API reference for /api/overview` | `quick fix for the box in room 2` |

- First line: a short summary with a type prefix (`fix:`, `feat:`, `docs:`, `test:`, `chore:`), optionally a scope.
- Body (optional): *why* the change was needed and what behaviour changes.
- Never include hostnames, IP addresses, user names, internal paths of a deployment, package versions of production machines or operational numbers (counts of alerts, servers, users). The repositories are public; commit history is very hard to clean once pushed.
- Never commit secrets, databases, real configuration files or logs. Check `git diff --staged` before committing.

## See also

- [Frontend](frontend.md)
- [Architecture](architecture.md)
- [API](api.md)
- [Detectors & Plugins](../components/plugins.md)
