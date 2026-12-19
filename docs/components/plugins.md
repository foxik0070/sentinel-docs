# Detectors & Plugins

A **detector** is a small Python file that reads a log and turns lines that mean "something is wrong" into **findings** in Sentinel. This page explains where detectors come from, how to switch them on and how to write your own.

## What it is for

Not everything can be watched by an agent. Some data only exists as a log: the output of a collector that logs into machines over SSH ([Overhealth](overhealth.md)), events from Windows machines, the state of Home Assistant, logs of your own application. A detector reads such a log and decides:

- **is there a problem?** → it creates (or confirms) a finding,
- **is the problem gone?** → it closes the finding.

Sentinel ships with two basic detectors. The other ten are in the optional `sentinel-plugins` package. You can add your own detectors without touching Sentinel itself.

| Where | What is in it |
|---|---|
| Sentinel (`/opt/Sentinel/sentinel/plugins`) | `base.py` (the `BaseDetector` interface), `system_detector`, `services_detector` |
| `sentinel-plugins` package (`/opt/sentinel-plugins`) | the 10 optional detectors from the table below |
| your own directory (e.g. `/opt/sentinel-custom`) | your detectors, or another detector package |

## How it works

```mermaid
flowchart LR
    C["Collector<br/>(Overhealth, Windows<br/>ingest, your app)"] -->|writes| L["log file<br/>in log_dir"]
    L -->|change| W["Sentinel<br/>watches log_dir"]
    W -->|new lines| D["detector<br/>process()"]
    D -->|report_problem| F["finding<br/>(card)"]
    D -->|resolve_problem| R["closed"]
    F --> N["notification"]
```

1. Something writes a log file into **`log_dir`** (default `/var/log/sentinel/logs`). Only files whose name ends in **`.log`** are watched.
2. Sentinel notices the change and reads the **new lines** since the last time. A file that the collector replaces as a whole (Overhealth does this) is read from the beginning every time.
3. For every entry in `detectors` whose `match_pattern` matches the **file name**, Sentinel calls the detector's `process(lines, file_path)`.
4. The detector calls `api.report_problem(key, data)` when it finds a problem. The **key** is the identity of the finding: the same key again only confirms the existing finding, a different key creates a new card.
5. A **new** finding appears in the UI and Sentinel sends a notification according to your settings ([Notification channels](../admin/channels.md)).
6. When the problem is gone, the detector calls `api.resolve_problem(key)` and the finding closes. If a detector never does that, the finding is closed later by the lifecycle rules (see [Findings](../user/findings.md)).

### Where Sentinel looks for detector files

```mermaid
flowchart LR
    CFG["config.yaml<br/>plugin: port_detector"] --> D1{"1st directory<br/>in plugin_dir"}
    D1 -->|found| OK["loaded"]
    D1 -->|not here| D2{"2nd directory"}
    D2 -->|found| OK
    D2 -->|not anywhere| M["log: nenalezen v:<br/>finding detectors_missing"]
```

- `plugin_dir` can be **one directory** (a string) or a **list**. Directories are searched in the given order.
- If two directories contain a file with the same name, the **first one wins**. To replace a built-in detector with your own version, put your directory earlier in the list.

## Installation

The package repository is set up once, as described in [Installation](../admin/installation.md). Then:

```bash
sudo apt-get install sentinel-plugins     # Debian / Ubuntu
sudo dnf install sentinel-plugins         # RHEL / Rocky / Alma
```

The detectors are installed into **`/opt/sentinel-plugins`**. Installing the package does **not** switch anything on by itself — you still have to list the detectors in `config.yaml` (next section).

!!! tip "Install the package before you list its detectors"
    A detector listed in `config.yaml` whose file is in none of the `plugin_dir` directories creates the finding **SENTINEL · detectors_missing** (critical).

Additional detector packages work the same way: install them into their own directory and add that directory to `plugin_dir`.

## Configuration

Everything is in `/etc/sentinel/config.yaml`. Saving the file is enough — Sentinel reloads the configuration and the detectors without a restart.

### Basic keys

```yaml
log_dir: /var/log/sentinel/logs          # where detectors read logs from
plugin_dir:                              # where to look for detector files (in this order)
  - /opt/Sentinel/sentinel/plugins       # base shipped with Sentinel
  - /opt/sentinel-plugins                # the sentinel-plugins package
  - /opt/sentinel-custom                 # your own detectors (optional)
input_stale_hours: 24                    # report a detector whose input has not changed this long

detectors:
  - plugin: port_detector                # file name without .py
    match_pattern: ports.log             # file name in log_dir, * and ? allowed
    enabled: true                        # optional, default true
    stale_hours: 24                      # optional, overrides input_stale_hours, 0 = do not check
    params:                              # optional, settings for this detector
      allowed_ports:
        "*": [22, 443]
```

| Key | Default | Meaning |
|---|---|---|
| `log_dir` | `/var/log/sentinel/logs` | directory with the logs; watched including subdirectories |
| `plugin_dir` | `[/opt/Sentinel/sentinel/plugins, /opt/sentinel-plugins]` | string or list of directories |
| `detectors[].plugin` | — | name of the file without `.py` (required) |
| `detectors[].match_pattern` | — | which file names the detector gets (required); compared with the file name only, not the path |
| `detectors[].enabled` | `true` | `false` = do not load |
| `detectors[].stale_hours` | value of `input_stale_hours` | `0` = do not check freshness of this detector's input |
| `detectors[].params` | `{}` | passed to the detector as `self.config_params` |
| `input_stale_hours` | `24` | see [Operation](#operation) |
| `agent_primary_detectors` | `[audit_detector, capacity_detector, services_detector, temperature_detector, port_detector]` | detectors whose findings are dropped when the machine has its own agent |
| `agent_primary_minutes` | `30` | how recently the agent must have reported to count |

An entry without `plugin` or without `match_pattern` is ignored.

### Built-in detectors (always available)

| Detector | Reads | Reports (key) | Closes when |
|---|---|---|---|
| `system_detector` | `system.log` (journal errors from Overhealth) | `OOM_KILL\|host` (out of memory), `KERNEL_PANIC\|host` (kernel panic or lockup, Root list), `SYS_ERR\|host` (other errors) | these are events: they expire after `lifecycle.event_issue_max_age_hours` (48) |
| `services_detector` | `services.log` | `SERVICE_FAILED\|host\|unit` — a failed systemd service (WARNING) | the host is listed again without that service (see the note below) |

Settings for these two:

| Key | Default | Meaning |
|---|---|---|
| `ignored_failed_services` | `[motd-news.service, apt-news.service]` | services `services_detector` never reports |
| `lifecycle.sys_err_keywords` | words like `error`, `fail`, `critical`, `timeout`, `denied` | regular expressions that make a line an error (replaces the default list) |
| `lifecycle.sys_err_ignore_patterns` | a list of known harmless messages | regular expressions to ignore (**replaces** the default list) |
| `lifecycle.sys_err_ignore_patterns_extra` | `[]` | regular expressions to ignore **in addition** to the default list — use this one |

### The 10 optional detectors (`sentinel-plugins`)

| Detector | Reads | Reports (key) | Closes by itself |
|---|---|---|---|
| `audit_detector` | `audit.log` | `SEC_UPDATE\|host` pending upgrades, `CVE_HIGH\|host` high-risk vulnerabilities (debsecan), `REBOOT_REQ\|host` reboot required | yes, when the count is 0 / reboot no longer required |
| `availability_detector` | `availability.log` | `DOWN\|host` — machine does not answer ping (CRITICAL) | yes, on `STATUS: UP` |
| `capacity_detector` | `capacity.log` | `DISK_FULL\|host\|mount` — filesystem over the collector's threshold (85 %) | yes, when the host is listed again without that mount (see the note below) |
| `storage_detector` | `storage.log` | `ZFS_ISSUE\|host` — ZFS pool not healthy (CRITICAL) | yes, on `STATUS: HEALTHY` |
| `temperature_detector` | `temperature.log` | `TEMP_HIGH\|host` — WARNING from 75 °C, CRITICAL from 85 °C | yes, below 75 °C |
| `port_detector` | `ports.log` (`ss -tuln`) | `PORTS\|host` — the list of listening ports changed (WARNING, security) | yes, when the list is stable again |
| `security_detector` | a file with `secure` or `security` in its name, normally `secure.log` | `SECURE_ATTACK_UNBANNED\|host` — one public IP with at least 5 failed logins in one batch | no (lifecycle rules) |
| `ha_detector` | `homeassistant.log` | `HA_UPDATE\|entity`, `HA_BACKUP_FAIL\|entity`, `HA_ALERT\|entity` (battery, temperature, voltage, current) | yes, when the entity is no longer in trouble |
| `detector_windows` | `windows-*.log` (written by Sentinel from `/api/ingest/windows`) | CPU / RAM / disk usage, failed logins, system errors and crashes (`PERF\|WIN\|…`, `SECURITY\|WIN\|…`, `BSOD\|WIN\|…`, `SYSERR\|WIN\|…`) | performance findings yes, others no |
| `detector_universal_security` | any auth/syslog-style log you route to it | `SEC\|group\|hash` — failed passwords, sudo with a wrong password, package install/remove by root, "POSSIBLE BREAK-IN ATTEMPT" | no; also sends the line to the AI queue and to Teams |

!!! tip "When a finding closes by itself, and when it does not"
    Since Overhealth 2026.12.002 every reachable machine gets a `SERVER: <host>` header in the **state** files (`capacity.log`, `storage.log`, `services.log`, `temperature.log`, `ports.log`, `audit.log`) even when there is nothing to report. A header without further lines tells the detector the machine passed cleanly, so a service that runs again or a disk that was cleaned up closes its finding on the next run. A machine that is **unreachable** is still missing from these files; its findings stay until it reports again or the lifecycle expiry closes them (default 24 h, `lifecycle.stale_ttl_by_severity`). The **event** files (`system.log`, `secure.log`, security) list only what happened, so their findings expire by the lifecycle rules.

What the `audit.log` numbers mean: `UPDATES` is the number of **all** pending upgrades from `apt-get -s upgrade` (the finding text calls them security updates), `VULN` counts high-risk lines from `debsecan`. On a machine without `apt-get` the count is always 0.

### Detector settings

| Detector | Where | Key | Default | Meaning |
|---|---|---|---|---|
| `port_detector` | `params` | `allowed_ports` | — | ports that never count as a change; `"*"` = all hosts, or a host name; single ports and ranges `"5900-5999"` |
| `availability_detector` | `lifecycle` | `default_down_servers` | `[]` (no built-in list) | hosts that are normally **off**: they report `UNEXPECTED_UP\|host` (INFO) when they come up, and nothing when they are down |
| `temperature_detector` | top level | `temperature_hosts` | `[]` (all) | only these hosts (globs) have their own sensor; others are skipped and their old findings closed |
| `temperature_detector` | `params` | `warn_limit` / `crit_limit` | 75 / 85 | °C; a nonsense pair (warn not below crit) falls back to the defaults |
| `security_detector` | `params` | `min_attempts` | 5 | attempts from one public address before it is reported (IPv4 and IPv6; private, loopback, link-local and carrier-grade NAT ranges never count) |
| `ha_detector` | top level `ha_thresholds` | `battery_low_pct` | 30 | low battery (%); an entity counts as a battery when its `device_class` is `battery` |
| | | `battery_entities` | `[]` | extra globs of entities that are batteries |
| | | `disk_temp_critical_c` | 70 | disk temperature |
| | | `server_temp_critical_c` | 60 | server temperature |
| | | `rpi_temp_warning_c` | 60 | single-board computer temperature |
| | | `voltage_min_v` | 220 | undervoltage limit |
| | | `voltage_mains_floor_v` | 100 | a sensor counts as mains voltage once it has shown at least this much |
| | | `voltage_entities` | `[]` | globs of entities that measure mains voltage (if set, only these) |
| | | `current_max_a` | 8 | high current |
| | | `print_failure_pct` | 60 | 3D print failure probability |
| | | `ignore_entities` | `[]` | globs of entities to ignore |
| `detector_windows` | `params` | `failed_login_warn` / `failed_login_crit` | 5 / 20 | failed logins in 10 minutes |
| | | `cpu_warn`, `ram_warn` | 90 | usage in % (CRITICAL from 97) |
| | | `disk_warn` / `disk_crit` | 90 / 97 | disk usage in % |
| | | `audit_logon_types` | `[10]` | logon types that go to the root audit: 10 = RDP; 3 (network, shared folders) is a stream nobody sits behind, add it only if you want it |

### Complete example

```yaml
plugin_dir: [/opt/Sentinel/sentinel/plugins, /opt/sentinel-plugins]
input_stale_hours: 24

detectors:
  # data from Overhealth
  - {plugin: availability_detector, match_pattern: availability.log}
  - {plugin: audit_detector,        match_pattern: audit.log}
  - {plugin: port_detector,         match_pattern: ports.log,
     params: {allowed_ports: {"*": [22, 443]}}}
  - {plugin: temperature_detector,  match_pattern: temperature.log}
  - {plugin: services_detector,     match_pattern: services.log}
  - {plugin: capacity_detector,     match_pattern: capacity.log}
  - {plugin: storage_detector,      match_pattern: storage.log}
  # event files are written only when something happens -> do not check freshness
  - {plugin: system_detector,       match_pattern: system.log,   stale_hours: 0}
  - {plugin: security_detector,     match_pattern: secure.log,   stale_hours: 0}
  # Windows machines
  - {plugin: detector_windows,      match_pattern: "windows-*.log", stale_hours: 0}
```

!!! tip "Agent first"
    If a machine has a [Sentinel agent](agent.md), the agent reports disks, services, ports, temperatures and updates itself. Findings of the detectors in `agent_primary_detectors` for such a machine are not stored, and ones already stored are closed by an hourly cleanup. When the agent goes silent for `agent_primary_minutes`, the detector takes over again.

## Operation

### Reloading detectors without a restart

Detector files are read again (including changed code) when:

- you **save `config.yaml`**,
- a superadmin clicks **Reload plugins** (in the API keys window),
- someone calls `POST /api/plugins/reload` with admin rights.

The answer of the API call lists the loaded detectors and their patterns.

### What to look for in the log

```bash
journalctl -u sentinel --since today | grep PluginManager
```

| Log line | Meaning |
|---|---|
| `PluginManager: Loaded 'port_detector' for 'ports.log'` | loaded, everything is fine |
| `Plugin 'x.py' nenalezen v: /dir1, /dir2` | **"not found in"** — the file `x.py` is in none of the listed directories |
| `KRITICKÉ — nenačteno 1/12 detektorů: x` | summary: how many detectors from the config did not load |
| `Plugin 'x' is missing 'Detector' class` | the file has no class called `Detector` |
| `'x' vyžaduje chybějící moduly: …` | "requires missing modules" — the detector declares a Python module that is not installed |
| `Error loading 'x': …` | the file cannot be imported (syntax error, failed import) |
| `Runtime error in plugin x: …` | `process()` raised an exception on some lines |

### Sentinel watches its detectors

| Finding | Severity | When | What to do |
|---|---|---|---|
| **SENTINEL · detectors_missing** | critical | a detector in the config did not load | look for `nenalezen v:` in the log, check `plugin_dir` and the installed package |
| **SENTINEL · stale_input** | medium | checked hourly: no input file of a loaded detector has changed for `input_stale_hours` (or the detector's `stale_hours`) | is the collector running? For a source that only writes when it finds something, set `stale_hours: 0` |

A detector for which no matching file exists yet is skipped by the freshness check.

### Custom patterns (Pattern Editor)

For a simple "this line means trouble" rule you do not need a detector file. A pattern created in the Pattern Editor (or with `POST /api/patterns`) has a name, a regular expression, the detector it belongs to (field `plugin`) and a channel. An **enabled** pattern is matched against the same new lines its detector receives:

| Property | Value |
|---|---|
| Key of the finding | `PATTERN|<pattern id>|<file name>` — one finding per pattern and file |
| Text | `<pattern name>: <last matching line>` |
| Channel | the chosen one (`agent`, `security`, `infra` or `root`); anything else falls back to `agent` |
| Severity | warning |
| Closes | not by the pattern itself — by the lifecycle rules or by hand |

Patterns are re-read at most every 30 seconds; disabling a pattern stops new matches. A pattern with an invalid regular expression is skipped. The pattern only sees lines of files that some detector entry in `detectors` already reads.

## Writing your own detector

You need: a directory for your detectors, one `.py` file with a class called `Detector`, and one entry in `config.yaml`.

### Step 1 — know your log

Decide what the lines look like. In this example the application writes `/var/log/sentinel/logs/myapp.log`:

```text
web-01 INFO request served
web-01 ERROR database connection refused
web-02 INFO request served
```

!!! tip "The log must be in log_dir and end in .log"
    Sentinel only watches `*.log` files in `log_dir`. If your application logs elsewhere, make it write (or copy, or symlink the directory) into `log_dir`. When Sentinel sees a file for the first time, it starts at its **end** — older lines are not reported.

### Step 2 — create the detector

```bash
sudo mkdir -p /opt/sentinel-custom
sudo nano /opt/sentinel-custom/app_errors.py
```

```python
"""app_errors — reports application errors from myapp.log.

Line format:  <host> <LEVEL> <message>
              web-01 ERROR database connection refused
"""
from datetime import datetime, timezone
from sentinel import api


class Detector(api.BaseDetector):
    # Optional: human name shown in the UI (cs / en)
    display_name = {"cs": "Chyby aplikace", "en": "Application errors"}

    def __init__(self, name, config_params=None):
        super().__init__(name, config_params)
        # params: from config.yaml (detectors -> params)
        self.min_errors = int(self.config_params.get("min_errors", 1))

    def process(self, lines, file_path):
        errors = {}   # host -> list of error messages
        seen = set()  # hosts that appeared in this batch

        for line in lines:
            parts = line.strip().split(None, 2)
            if len(parts) < 3:
                continue                      # empty or malformed line
            host, level, message = parts
            seen.add(host)
            if level.upper() in ("ERROR", "CRITICAL"):
                errors.setdefault(host, []).append(message)

        for host in seen:
            key = f"APP_ERROR|{host}"         # identity of the finding
            found = errors.get(host, [])
            if len(found) >= self.min_errors:
                api.report_problem(key, {
                    "status": "active",
                    "plugin_name": self.name,
                    "host": host,
                    "channel_type": "infra",
                    "severity": "WARNING",
                    "last_value": len(found),
                    "last_line": f"{len(found)} application errors, last: {found[-1]}",
                    "log_file": file_path,
                    "last_seen": datetime.now(timezone.utc).isoformat(),
                })
            else:
                prev = api.get_problem(key)
                if prev and prev.get("status") in ("active", "acknowledged"):
                    api.resolve_problem(key)  # problem is gone -> close it

    def popis(self, zprava, lang):
        """Optional: readable text for the raw message, or None."""
        if "application errors" not in zprava:
            return None
        if lang == "en":
            return "The application is logging errors. " + zprava
        return "Aplikace zapisuje chyby. " + zprava
```

The rules:

| Rule | Why |
|---|---|
| file name = detector name (`app_errors.py` → `plugin: app_errors`) | Sentinel finds the file by name |
| the class must be called **`Detector`** and inherit **`api.BaseDetector`** | otherwise "missing 'Detector' class" |
| import with `from sentinel import api` | works from any directory; `api.BaseDetector` comes from Sentinel's `base.py` |
| `__init__(self, name, config_params=None)` calls `super().__init__` | `self.name` and `self.config_params` are then set |
| `process(self, lines, file_path)` | `lines` = list of new lines (with `\n`), `file_path` = full path of the file |
| do not let exceptions escape for normal bad input | an exception skips the rest of the batch and only shows up as "Runtime error" in the log |

### What goes into `report_problem`

`api.report_problem(key, data)` takes a **key** and a **dictionary** (not named arguments).

| Field | Required | Meaning |
|---|---|---|
| `last_line` | **yes** | the text of the finding; without it nothing is stored |
| `status` | recommended | `"active"`; `"resolved"`, `"ok"`, `"cleared"` or `"recovered"` close the finding instead |
| `host` | recommended | the machine the finding belongs to |
| `channel_type` | recommended | `security` → Security list, `root` → Root list, anything else (e.g. `infra`) → infrastructure |
| `severity` | optional | e.g. `CRITICAL`, `WARNING`, `INFO` |
| `plugin_name` | recommended | `self.name`; without it Sentinel guesses it from the calling module |
| `last_value`, `log_file`, `last_seen`, other fields | optional | stored with the finding and visible in its detail |

Other useful functions in `api`:

| Function | What it does |
|---|---|
| `api.resolve_problem(key)` | closes a finding (same as `api.mark_resolved(key)`) |
| `api.get_problem(key)` | the stored finding as a dictionary, or `None` |
| `api.get_active_keys(prefix)` | keys of active findings starting with `prefix` |
| `api.reconcile_issues(prefixes, reported_keys, host=None)` | closes active findings with these prefixes that were **not** reported now — only for detectors that see the **complete** state in one batch |
| `api.stable_key_hash(text)` | a short stable hash for building keys (do not use Python's `hash()`, it changes after every restart) |
| `api.get_infrastructure_label(file_path)` | group label from `infrastructure_mapping` by file name (default `OTHER`) |
| `api.save_telemetry_snapshot(category, {metric: value})` | stores numbers for charts |
| `api.log(msg)` | writes a line into Sentinel's log |

If your detector needs an extra Python module, declare it at the top of the file: `REQUIREMENTS = ["psutil"]`. If the module is missing, the detector is skipped with a clear log line; install the module into Sentinel's environment (`/opt/Sentinel/venv/bin/pip install psutil`).

### Step 3 — switch it on

```yaml
plugin_dir:
  - /opt/Sentinel/sentinel/plugins
  - /opt/sentinel-plugins
  - /opt/sentinel-custom
detectors:
  - plugin: app_errors
    match_pattern: "myapp*.log"
    params:
      min_errors: 2
```

Save the file and check the log:

```bash
journalctl -u sentinel -n 50 | grep app_errors
# PluginManager: Loaded 'app_errors' for 'myapp*.log'
```

Then append a test line and watch the card appear:

```bash
echo "web-01 ERROR test from admin" | sudo tee -a /var/log/sentinel/logs/myapp.log
echo "web-01 ERROR test from admin" | sudo tee -a /var/log/sentinel/logs/myapp.log
```

!!! tip "Sentinel must be able to read the file"
    If Sentinel runs as a non-root user, the directory and the `.py` file must be readable by it (e.g. `chmod 755` on the directory, `644` on the file).

### Step 4 — test it

A test without a running Sentinel: the `api` functions are replaced with mocks, so nothing is written to the database. Put it next to the detector as `test_app_errors.py`:

```python
import importlib.util
import os
import sys
import unittest
from unittest import mock

SENTINEL_ROOT = os.environ.get("SENTINEL_ROOT", "/opt/Sentinel")
DETECTOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_errors.py")
sys.path.insert(0, SENTINEL_ROOT)

# Load the file the same way Sentinel does: as sentinel.plugins.<name>
spec = importlib.util.spec_from_file_location("sentinel.plugins.app_errors", DETECTOR)
app_errors = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = app_errors
spec.loader.exec_module(app_errors)


class TestAppErrors(unittest.TestCase):
    def run_detector(self, lines, existing=None):
        det = app_errors.Detector("app_errors", {"min_errors": 2})
        api = app_errors.api
        with mock.patch.object(api, "report_problem") as report, \
             mock.patch.object(api, "resolve_problem") as resolve, \
             mock.patch.object(api, "get_problem", return_value=existing):
            det.process(lines, "/var/log/sentinel/logs/myapp.log")
        return report, resolve

    def test_two_errors_create_finding(self):
        report, _ = self.run_detector([
            "web-01 ERROR database connection refused\n",
            "web-01 ERROR database connection refused\n",
        ])
        key, data = report.call_args.args
        self.assertEqual(key, "APP_ERROR|web-01")
        self.assertEqual(data["last_value"], 2)

    def test_one_error_is_below_limit(self):
        report, _ = self.run_detector(["web-01 ERROR timeout\n"])
        report.assert_not_called()

    def test_clean_batch_resolves_open_finding(self):
        _, resolve = self.run_detector(["web-01 INFO all good\n"],
                                       existing={"status": "active"})
        resolve.assert_called_once_with("APP_ERROR|web-01")

    def test_readable_text(self):
        det = app_errors.Detector("app_errors")
        self.assertIsNone(det.popis("something else", "en"))
        self.assertTrue(det.popis("3 application errors, last: x", "en").startswith("The application"))


if __name__ == "__main__":
    unittest.main()
```

Run it with Sentinel's Python. Importing Sentinel opens its database directory, so either run as root or point `SENTINEL_DB_DIR` to a scratch directory:

```bash
cd /opt/sentinel-custom
mkdir -p /tmp/sentinel-test-db
SENTINEL_DB_DIR=/tmp/sentinel-test-db /opt/Sentinel/venv/bin/python -m unittest -v test_app_errors.py
```

Test files should not stay in a directory listed in `plugin_dir` in production — keep them in a source repository and copy only the detector.

### Human-readable names and texts

Both hooks are optional:

- **`display_name = {"cs": "…", "en": "…"}`** — the name shown on cards, in the finding detail, in the notification filter, in notifications and digests. Without it the name is derived from the file name (`detector_disk_io` → "Disk io").
- **`popis(self, zprava, lang)`** — gets the raw `last_line` and the user's language (`"cs"` or `"en"`) and returns a readable sentence, or `None` to keep the original text.

### Good keys

| Do | Do not |
|---|---|
| `TYPE\|host` or `TYPE\|host\|thing` (`DISK_FULL\|web-01\|/data`) | put changing numbers or times into the key — every value would make a new card |
| one key per problem that can be fixed separately | one key for everything on a host — you cannot close parts of it |
| close the finding when the problem is gone | rely only on lifecycle expiry |

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| Finding **SENTINEL · detectors_missing**, log says `nenalezen v:` | the file is in none of the `plugin_dir` directories | install `sentinel-plugins`, check the spelling of `plugin:` and the directories in `plugin_dir` |
| Package installed, detector still missing | `plugin_dir` does not contain `/opt/sentinel-plugins` | add the directory to the list |
| `missing 'Detector' class` | the class has a different name | rename it to `Detector` |
| `vyžaduje chybějící moduly` | a module from `REQUIREMENTS` is not installed | `/opt/Sentinel/venv/bin/pip install <module>` and reload |
| `Error loading` | syntax error or failed import in the file | run `python3 -m py_compile file.py`, fix, save `config.yaml` again |
| Detector loaded, but never reports | the file is not in `log_dir`, does not end in `.log`, or `match_pattern` does not match its **name** | check `ls log_dir` and the pattern; remember a new file is read from its end |
| `Runtime error in plugin x` | exception inside `process()` | handle bad lines with `continue`; check the full message in the log |
| Finding never closes | the detector does not call `resolve_problem` | add the resolve branch; until then the lifecycle rules close it |
| `SERVICE_FAILED` or `DISK_FULL` stays after the fix | Overhealth older than 2026.12.002 does not list a host with nothing to report, or the machine is unreachable now | update Overhealth; otherwise wait for the lifecycle expiry (24 h by default) or close the finding by hand |
| A new card on every run | the key contains a changing value | build the key only from stable parts |
| **SENTINEL · stale_input** for a detector | its input file has not changed for 24 h | check the collector; for event-only sources (`system.log`, `secure.log`, Windows events) set `stale_hours: 0` |
| Finding from a detector disappears right away on a machine with an agent | the agent reports the same thing (`agent_primary_detectors`) | this is intended; remove the detector from the list if you want both |
| `port_detector` reports a change after every restart of a service | the service opens a different port each time | add the port or range to `allowed_ports` |
| A host reports "unexpectedly up" instead of "down" | its name is in `lifecycle.default_down_servers` or in the detector's small built-in list (`DEFAULT_DOWN_SERVERS` in `availability_detector.py`) | remove it from the config list or rename the host entry |
