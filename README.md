# Sentinel Docs
![sentinel-docs](docs.png)
![License: PolyForm Noncommercial 1.0.0](https://img.shields.io/badge/License-PolyForm%20Noncommercial%201.0.0-cyan.svg)
![MkDocs](https://img.shields.io/badge/MkDocs-Material-blue)
![Languages](https://img.shields.io/badge/languages-EN%20%2B%20CS-green)

**Documentation for the complete Sentinel ecosystem.**


MkDocs + Material theme with bilingual (EN / CS) support via the i18n plugin. Covers all Sentinel modules with user guides, technical references, API docs, deployment guides, and troubleshooting.

---

## Contents

Organised by role, every page in English (`*.md`) and Czech (`*.cs.md`):

| Section | Directory | What is inside |
|---|---|---|
| Home | `index.md` | welcome page, which part is for whom |
| Getting started | `getting-started/` | what Sentinel is, first steps, glossary |
| For users | `user/` | overview, findings, notifications, predictions, agents, AI chat |
| For administrators | `admin/` | installation, configuration, deploying agents, access and roles, notification channels, AI, maintenance |
| Components | `components/` | agent, automatic response, detectors, overhealth, alert, aegis, console, app, HW robot, autofix |
| For developers | `dev/` | architecture, database, agent protocol, AI layer, frontend, contributing, API reference |
| Reference | `reference/`, `TROUBLESHOOTING.md`, `host-setup.md` | version history, troubleshooting, host preparation |

Diagrams are Mermaid code blocks; Sentinel's built-in viewer renders them with a bundled library.

---

## Built into Sentinel

Sentinel can show this documentation itself, in a modal with the navigation
menu, full-text search and both languages — no separate web server needed.

Install the `sentinel-docs` package (files go to `/opt/sentinel-docs`) and
Sentinel picks it up automatically. A different location can be set in
Sentinel's `config.yaml`:

```yaml
docs_dir: /path/to/sentinel-docs/docs   # string or list, first match wins
```

The menu comes from `nav` in `mkdocs.yml` (Czech titles from
`nav_translations`), Czech pages from `*.cs.md` with fallback to English.

## Local Development

### Requirements

- Python 3.9+
- MkDocs + Material + plugins

### Install

```bash
git clone https://github.com/foxik0070/sentinel-docs /opt/sentinel-docs
cd /opt/sentinel-docs
python install_docs.py         # interactive: installs venv, configures nginx + systemd
```

Or manually:

```bash
pip install mkdocs mkdocs-material mkdocs-static-i18n mkdocs-minify-plugin
mkdocs serve                   # http://localhost:8000
```

### Build static site

```bash
mkdocs build                   # outputs to site/
```

---

## Language Switch

The docs support English (default) and Czech (`/cs/`). Switch language using the button next to the search bar, or navigate directly:

- English: `https://sentinel-docs.example.com/`
- Czech: `https://sentinel-docs.example.com/cs/`

### nginx note

If `/cs/` returns 404, add to your nginx vhost:

```nginx
port_in_redirect off;
absolute_redirect off;
```

---

## Structure

```
docs/
├── index.md / index.cs.md
├── getting-started/
├── user/
├── admin/
├── components/
├── dev/
├── reference/
├── TROUBLESHOOTING.md
├── host-setup.md
└── stylesheets/
mkdocs.yml
```

---

## License

[PolyForm Noncommercial 1.0.0](LICENSE). You may use, study and modify the software for any noncommercial purpose (personal use, research, education, public institutions). Commercial use, including selling it or offering it as a paid service, requires written permission from the author.

Contributions are welcome as pull requests; the author decides what is merged.

Copyright © 2026 foxik0070.
