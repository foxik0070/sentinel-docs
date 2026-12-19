# Vulnerabilities

Which known vulnerabilities affect the software installed on your machines, and which of them already have a fix.
Administrators only: the result is a map of the attack surface.

## How it works

1. An agent lists the installed packages (name, version, architecture and, on Debian and Ubuntu, the source package).
   It sends the list when it changed, after a start and at least once a day; otherwise only a short hash.
   **Nothing is changed on the machine.**
2. Sentinel downloads public advisory data **itself**, once a day, and keeps it in a separate database file
   (`<state db>_vulns.db`): OSV advisories for the systems you actually run, the CISA list of vulnerabilities exploited
   in the wild (KEV) and the EPSS exploit-probability scores. Nothing about your machines is sent out; the downloads
   use a generic user agent.
3. Sentinel compares each installed version with the version that fixes the problem, using the rules of the package
   manager (rpm and dpkg ordering, including epochs and `~`), and shows the result in **Security → Vulnerabilities**.

| System | Data source |
|---|---|
| Debian, Ubuntu | OSV `Debian:<release>`, `Ubuntu:<release>:LTS`; matched on the **source** package |
| Rocky Linux | OSV `Rocky Linux:<major>` |
| Red Hat Enterprise Linux | OSV `Red Hat:enterprise_linux:<major>::*` (all repositories of that major release) |
| anything else | listed as "no data source"; nothing is judged |

## Turning it on

On each machine, in the agent configuration (needs agent 2026.12.055 or newer):

```yaml
checks:
  inventory:
    enabled: true
    interval_hours: 6      # how often the list is read (at least 1)
```

Sentinel needs nothing: with the `vulnerabilities` section absent it is on, and it downloads data only for systems that
sent an inventory. The Sentinel host must be able to reach the download addresses (or use the settings below).

## Reading the window

* One row per machine with an agent. A machine that has not sent a package list (the inventory is off there) is listed
  too and says so, so that a machine without data is not mistaken for a machine that is fine.
* One row per machine: counts per severity, how many are in **KEV** (exploited in practice: fix these first) and how
  many have a fix.
* Open a machine for its list: CVE, severity, package, installed and fixed version, EPSS (probability of exploitation in
  the next 30 days). The default filter shows what **can be fixed**; "no fix yet" means the distribution has not
  released one.
* Order: KEV first, then severity, then EPSS.

Rules worth knowing:

* Only the **running kernel** is judged (`uname -r`); an old kernel that is still installed is not a finding. Kernel
  headers and development packages are never judged (they are not code that runs).
* Several packages of one kernel count as one finding.
* A vulnerability is shown **once per package**, with the newest fix, even when several repositories list it.
* The severity is the one the distribution gives (Important, Moderate … or Debian's urgency per release). Where it
  gives none, it is derived from the CVSS 3.x score of the advisory (9.0 and more critical, 7.0 high, 4.0 medium, below
  low). What has neither is shown as **not rated**: the source simply does not rate it. Many Debian entries are "low" or
  have no fix and will never get one.
* RHEL 8 module packages: an advisory fixed in a *module* build is applied to a module build with the same leading
  version number only. Streams that differ only in the second number (perl 5.26 and 5.30) are not told apart, so a few
  false positives are possible there.
* A package that was installed from another release (for example a bookworm package on trixie) is judged against the
  host's release and may be reported as vulnerable when it is not.

## The page of one vulnerability

Every CVE id in the vulnerability lists, in the Security Center of a machine and on the **By CVE** tab is a link. It
opens the page of that vulnerability: severity, the exploitation probability (EPSS), whether it is on the CISA list of
actively exploited ones (KEV), the **description**, your machines that have it (a click opens the machine in the
Security Center), fixed versions per distribution, the advisories, and buttons to **cve.org** and **NVD** (plus other
references of the advisory).

The long description is not kept in the local data (only a one-line summary is). It is fetched **on demand** from the
OSV API (`api.osv.dev`; only the id is sent) and cached. Offline, or with `fetch_details: false`, the page shows the
local summary and says so.

The window has two views: **Machines** and **By CVE** (every CVE that affects at least one machine, with how many).

- **Overview tiles** (critical, high, medium, low, KEV, can be fixed, no fix yet): a click opens the list by CVE with that
  filter on.
- **Fix status:** *Can be fixed* (the distribution has released a fixed version, update the package), *No fix yet*
  (nothing to update to; watch for the release or reduce the risk by stopping the service or limiting access) and *All*,
  each with its count. The same control, with severity chips (with counts), KEV and search, is in the view of one machine
  and in the **Vulnerabilities** tab of a machine in the Security Center.
- **One finding per row:** severity, the CVE with its description, the package with what to update to
  (`installed → fixed`) and the exploitation probability (EPSS bar). **Group by package** shows one row per package
  (how many CVEs one update closes); a click expands it.
- Sorting by column, CSV, loading of more rows, headers that stay visible while scrolling.

## Settings (`vulnerabilities`)

| Key | Default | Meaning |
|---|---|---|
| `enabled` | `true` | store inventories and download data; `false` turns the whole feature off |
| `refresh_hours` | `24` | how often the data are downloaded (a new kind of system triggers it at once) |
| `osv_base`, `kev_url`, `epss_url`, `osv_api` | public addresses | alternative `https://` addresses (a local mirror) |
| `fetch_details` | `true` | fetch the long description of a CVE on demand when its page is opened; `false` = local data only |

Superadmins can start a download with **Update data**. There is no automatic finding per vulnerability: thousands of
them would bury everything else. The window and the API are the place to look.

## API

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/vulns/overview` | admin | Machines with counts; data status |
| GET | `/api/vulns/host/<host>` | admin | Findings of one machine, most urgent first |
| GET | `/api/vulns/cves` | admin | Every CVE affecting at least one machine, with machine counts |
| GET | `/api/vulns/cve/<id>` | admin | The page of one CVE or advisory id (description, KEV, EPSS, fixed versions, machines) |
| POST | `/api/vulns/refresh` | superadmin | Start a download now |
| GET | `/api/sbom/cyclonedx` | admin | SBOM of all machines (or `?host=`) as CycloneDX 1.5 JSON, with the vulnerabilities found |
