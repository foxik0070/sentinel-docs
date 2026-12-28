# Sentinel Docs
![sentinel-docs](assets/banner.gif)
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
| Getting started | `getting-started/` | what Sentinel is, how it works, first steps, glossary |
| For users | `user/` | overview, findings, what it catches and what happens then, notifications, predictions, agents, AI chat |
| For administrators | `admin/` | installation, configuration, deploying agents, access and roles, notification channels, duty of the day, AI, maintenance, security, traps, package repository |
| Components | `components/` | agent, automatic response, detectors, overhealth (discontinued), alert, aegis, console, app, notification service, proxy, AI gateway, HW robot, autofix |
| For developers | `dev/` | architecture, database, agent protocol, AI layer, frontend, contributing, API reference |
| Reference | `reference/`, `TROUBLESHOOTING.md`, `host-setup.md` | version history, troubleshooting, host preparation |

Diagrams are Mermaid code blocks; Sentinel's built-in viewer renders them with a bundled library.

---

## Built into Sentinel

This documentation has no website: it is built into Sentinel Commander, which shows it in a window with the
navigation menu, full-text search and both languages.

Install the `sentinel-docs` package (files go to `/opt/sentinel-docs`) and
Sentinel picks it up automatically.

Signed packages (the last three versions) are in the package repository <https://repo.foxik-iot.cz/sentinel>.
Add it once; updates then come with the usual system upgrade.

```bash
# RHEL and derivatives
curl -fsSLO https://repo.foxik-iot.cz/sentinel-release.asc
gpg --show-keys --fingerprint sentinel-release.asc       # must match the fingerprint below
sudo install -m 644 sentinel-release.asc /etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel-release
sudo curl -fsSo /etc/yum.repos.d/sentinel.repo https://repo.foxik-iot.cz/sentinel.repo
sudo dnf install sentinel-docs

# Debian and Ubuntu
curl -fsSLO https://repo.foxik-iot.cz/sentinel-release.asc
gpg --show-keys --fingerprint sentinel-release.asc       # must match the fingerprint below
sudo install -D -m 644 sentinel-release.asc /etc/apt/keyrings/sentinel-release.asc
echo "deb [signed-by=/etc/apt/keyrings/sentinel-release.asc] https://repo.foxik-iot.cz/sentinel/deb stable main" \
  | sudo tee /etc/apt/sources.list.d/sentinel.list
sudo apt update && sudo apt install sentinel-docs
```

Fingerprint of the release key:

```
A221 EB81 4566 FCCE 99B1  9EBF 240E E2E1 1D07 03AC
```

A different location can be set in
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
git clone https://github.com/foxik0070/sentinel-docs
cd sentinel-docs
pip install mkdocs mkdocs-material mkdocs-static-i18n mkdocs-minify-plugin
mkdocs serve                   # http://localhost:8000
```

### Build static site

```bash
mkdocs build                   # outputs to site/
```

---

## Languages

English is the default, Czech pages are `*.cs.md` next to them (a page without a Czech version is shown in English). In a static build Czech is under `/cs/`; in Sentinel's built-in viewer the language follows the interface language.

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
