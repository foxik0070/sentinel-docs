# Detectors & Plugins

A **detector** is a small Python file that reads a log and turns lines that mean "something is wrong" into **findings** in Sentinel. This page explains where detectors come from, how to switch them on and how to write your own.

## What it is for

Not everything can be watched by an agent. Some data only exists as a log: logs of your own application, events sent by another system. A detector reads such a log and decides:

- **is there a problem?** → it creates (or confirms) a finding,
- **is the problem gone?** → it closes the finding.

Sentinel ships with two basic detectors. You can add your own without touching Sentinel itself. Local checks of a machine are done by the [Sentinel agent](agent.md), not by detectors.

!!! warning "The `sentinel-plugins` package is discontinued"
    The package with the optional detectors (and the [Overhealth](overhealth.md) collector that fed most of them) is no longer developed or published. Watch machines with the [agent](agent.md); on infrastructure servers the read-only [Sentinel Overwatch](https://github.com/foxik0070/sentinel-overwatch) may be used instead. For other logs write [your own detector](#writing-your-own-detector). If you still have the package installed, see [Removing the package](#removing-the-sentinel-plugins-package).

| Where | What is in it |
|---|---|
| Sentinel (`/opt/sentinel-commander/sentinel/plugins`) | `base.py` (the `BaseDetector` interface), `system_detector`, `services_detector` |
| your own directory (e.g. `/opt/sentinel-custom`) | your detectors |

## How it works

```mermaid
flowchart LR
    C["Collector<br/>(your app, another<br/>system, Windows ingest)"] -->|writes| L["log file<br/>in log_dir"]
    L -->|change| W["Sentinel<br/>watches log_dir"]
    W -->|new lines| D["detector<br/>process()"]
    D -->|report_problem| F["finding<br/>(card)"]
    D -->|resolve_problem| R["closed"]
    F --> N["notification"]
```

1. Something writes a log file into **`log_dir`** (default `/var/log/sentinel-commander/logs`). Only files whose name ends in **`.log`** are watched.
2. Sentinel notices the change and reads the **new lines** since the last time. A file that the collector replaces as a whole (see [Logs that are rewritten as a whole](#logs-that-are-rewritten-as-a-whole)) is read from the beginning every time.
3. For every entry in `detectors` whose `match_pattern` matches the **file name**, Sentinel calls the detector's `process(lines, file_path)`.
4. The detector calls `api.report_problem(key, data)` when it finds a problem. The **key** is the identity of the finding: the same key again only confirms the existing finding, a different key creates a new card.
5. A **new** finding appears in the UI and Sentinel sends a notification according to your settings ([Notification channels](../admin/channels.md)).
6. When the problem is gone, the detector calls `api.resolve_problem(key)` and the finding closes. If a detector never does that, the finding is closed later by the lifecycle rules (see [Findings](../user/findings.md)).

### Where Sentinel looks for detector files

```mermaid
flowchart LR
    CFG["config.yaml<br/>plugin: app_errors"] --> D1{"1st directory<br/>in plugin_dir"}
    D1 -->|found| OK["loaded"]
    D1 -->|not here| D2{"2nd directory"}
    D2 -->|found| OK
    D2 -->|not anywhere| M["log: not found in:<br/>finding detectors_missing"]
```

- `plugin_dir` can be **one directory** (a string) or a **list**. Directories are searched in the given order.
- If two directories contain a file with the same name, the **first one wins**. To replace a built-in detector with your own version, put your directory earlier in the list.

## Removing the sentinel-plugins package

```bash
sudo apt-get remove sentinel-plugins     # Debian / Ubuntu
sudo dnf remove sentinel-plugins         # RHEL / Rocky / Alma
```

Then edit `/etc/sentinel/config.yaml`:

1. remove only `/opt/sentinel-plugins` from `plugin_dir`; keep the other directories,
2. delete or disable (`enabled: false`) every entry in `detectors` whose detector is neither built in nor your own: `audit_detector`, `availability_detector`, `capacity_detector`, `storage_detector`, `temperature_detector`, `port_detector`, `security_detector`, `ha_detector`, `detector_windows`, `detector_universal_security`.

A detector that stays enabled without its file is logged as `Plugin 'x.py' not found` and `not loaded`, and creates the critical finding **SENTINEL · detectors_missing**. Findings the removed detectors left open close by the lifecycle rules, or close them by hand. Events sent to `/api/ingest/windows` are still written to `windows-*.log`, but Sentinel ships no detector that reads them.

## Configuration

Everything is in `/etc/sentinel/config.yaml`. Saving the file is enough — Sentinel reloads the configuration and the detectors without a restart.

### Basic keys

```yaml
log_dir: /var/log/sentinel-commander/logs          # where detectors read logs from
plugin_dir:                              # where to look for detector files (in this order)
  - /opt/sentinel-commander/sentinel/plugins       # base shipped with Sentinel
  - /opt/sentinel-custom                 # your own detectors (optional)
input_stale_hours: 24                    # report a detector whose input has not changed this long

detectors:
  - plugin: app_errors                   # file name without .py
    match_pattern: myapp.log             # file name in log_dir, * and ? allowed
    enabled: true                        # optional, default true
    stale_hours: 24                      # optional, overrides input_stale_hours, 0 = do not check
    params:                              # optional, settings for this detector
      min_errors: 2
```

| Key | Default | Meaning |
|---|---|---|
| `log_dir` | `/var/log/sentinel-commander/logs` | directory with the logs; watched including subdirectories |
| `plugin_dir` | `[/opt/sentinel-commander/sentinel/plugins, /opt/sentinel-plugins]` (the second one is left over from the discontinued package; a missing directory does no harm) | string or list of directories |
| `detectors[].plugin` | — | name of the file without `.py` (required) |
| `detectors[].match_pattern` | — | which file names the detector gets (required); compared with the file name only, not the path |
| `detectors[].enabled` | `true` | `false` = do not load |
| `detectors[].stale_hours` | value of `input_stale_hours` | `0` = do not check freshness of this detector's input; an own value above 0 also reports a missing input file |
| `detectors[].stale_per_file` | `false` | `true` = judge every file matching `match_pattern` on its own (otherwise one fresh file is enough) |
| `detectors[].ok_match` | — | regular expression of a success line; the input is fresh only if such a line arrived within `stale_hours` |
| `detectors[].params` | `{}` | passed to the detector as `self.config_params` |
| `input_stale_hours` | `24` | see [Operation](#operation) |
| `snapshot_logs` | `[]` | file name patterns of logs rewritten as a whole, see [below](#logs-that-are-rewritten-as-a-whole) |
| `snapshot_settle_seconds` | `0` | how long such a log must stay unchanged before it is read; `0` = read at once |
| `agent_primary_detectors` | `[audit_detector, capacity_detector, services_detector, temperature_detector, port_detector]` | detectors whose findings are dropped when the machine has its own agent |
| `agent_primary_minutes` | `30` | how recently the agent must have reported to count |

An entry without `plugin` or without `match_pattern` is ignored.

### Built-in detectors (always available)

| Detector | Reads | Reports (key) | Closes when |
|---|---|---|---|
| `system_detector` | `system.log` (journal errors) | `OOM_KILL\|host` (out of memory), `KERNEL_PANIC\|host` (kernel panic or lockup, Root list), `SYS_ERR\|host` (other errors) | these are events: they expire after `lifecycle.event_issue_max_age_hours` (48) |
| `services_detector` | `services.log` | `SERVICE_FAILED\|host\|unit` — a failed systemd service (WARNING) | the host is listed again without that service (a `SERVER: <host>` header with no line for it) |

Settings for these two:

| Key | Default | Meaning |
|---|---|---|
| `ignored_failed_services` | `[motd-news.service, apt-news.service]` | services `services_detector` never reports |
| `lifecycle.sys_err_keywords` | words like `error`, `fail`, `critical`, `timeout`, `denied` | regular expressions that make a line an error (replaces the default list) |
| `lifecycle.sys_err_ignore_patterns` | a list of known harmless messages | regular expressions to ignore (**replaces** the default list) |
| `lifecycle.sys_err_ignore_patterns_extra` | `[]` | regular expressions to ignore **in addition** to the default list — use this one |

Neither of them has a data source of its own: something has to write `system.log` / `services.log` into `log_dir`. If nothing does, disable them (`enabled: false`) and remove old copies of those files, otherwise **SENTINEL · stale_input** is raised.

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
journalctl -u sentinel-commander --since today | grep PluginManager
```

| Log line | Meaning |
|---|---|
| `PluginManager: Loaded 'port_detector' for 'ports.log'` | loaded, everything is fine |
| `Plugin 'x.py' not found in: /dir1, /dir2` | the file `x.py` is in none of the listed directories |
| `CRITICAL — not loaded 1/12 detectors: x` | summary: how many detectors from the config did not load |
| `Plugin 'x' is missing 'Detector' class` | the file has no class called `Detector` |
| `'x' requires missing modules: …` | the detector declares a Python module that is not installed |
| `Error loading 'x': …` | the file cannot be imported (syntax error, failed import) |
| `Runtime error in plugin x: …` | `process()` raised an exception on some lines |

### Sentinel watches its detectors

| Finding | Severity | When | What to do |
|---|---|---|---|
| **SENTINEL · detectors_missing** | critical | a detector in the config did not load | look for `not found in:` in the log, check `plugin_dir` and the installed package |
| **SENTINEL · stale_input** (one per detector) | medium | checked hourly: no input file of the detector has changed, the file is missing (only with an own `stale_hours`), or no `ok_match` line arrived | is the collector running and not failing? For a source that only writes when it finds something, set `stale_hours: 0` |
| **SENTINEL · detector_failing** (one per detector) | high | `process()` ended with an error three times in a row, so nobody evaluates the log (Sentinel 2026.12.189) | read the error in the finding, fix the detector or its settings; the first success closes it |
| **SENTINEL · bad_ok_match** | medium | the `ok_match` of a detector cannot be used | fix the expression in `config.yaml` |

Without an own `stale_hours`, a detector with no file at all is skipped. The finding key is `SENTINEL|stale_input|<detector>` (plus the file name with `stale_per_file`).

`ok_match` catches a script that fails but keeps writing to its log:

```yaml
  - plugin: app_errors
    match_pattern: myapp.log
    stale_hours: 2
    ok_match: '^STATUS: OK'      # this line must arrive at least once in 2 h
```

- The time of success is taken from the file's time of change and stored, so a restart of Sentinel does not refresh it.
- For an append-only log the newly arriving lines are checked. A file the collector rewrites completely belongs in `snapshot_logs`, otherwise a rewrite of the same length may go unnoticed.
- When first configured, the end of the file (last 256 KiB) is searched.
- The first 2000 characters of a line are checked. An invalid expression, or one with nested repetitions (such as `(a+)+`), is ignored and logged, and only the file's time of change is checked.
- `ok_match` also uncovers a log Sentinel **is not allowed to read**. Its time of change can be seen, so by age alone it looks healthy; without a readable success line the finding opens.

**While a source is silent, its findings stay open** (Sentinel 2026.12.189). Findings nobody confirms are normally closed after some time. A detector with an open `stale_input` finding is left out of that: no news from it does not mean the problem is gone.

A source of several files, where each must be fresh and end well:

```yaml
detectors:
  - plugin: app_errors
    match_pattern: myapp-*.log
    stale_hours: 2               # each file at least every 2 h
    stale_per_file: true         # one fresh file does not cover for the others
    ok_match: '^STATUS: OK'
```

With `stale_per_file` only files that exist are judged. A file that was deleted is not missed as long as another one matches the pattern.

### Logs that are rewritten as a whole

Some collectors do not append: each run writes the whole current state again. Name such files in `snapshot_logs`. Sentinel then reads them from the beginning at every change, also when the new content is as long as the old one, and problems missing from the new state can be closed.

```yaml
snapshot_logs:                   # patterns of the file name, not the path
  - status.log
  - inventory-*.log
snapshot_settle_seconds: 5       # read when nothing was written for 5 s
```

- A collector that writes the file in pieces can be caught halfway, and what is not written yet looks solved. `snapshot_settle_seconds` waits until nothing has been added for that long. Set it longer than the pauses between the writes, and much shorter than the interval of the collector: a file that never rests is never read.
- The setting is one for all files in `snapshot_logs`. It does nothing for other logs.
- Best of all, write to a temporary file in the same directory (with a name not ending in `.log`) and rename it. A renamed file is complete, so Sentinel reads it at once, without waiting.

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

Decide what the lines look like. In this example the application writes `/var/log/sentinel-commander/logs/myapp.log`:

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

If your detector needs an extra Python module, declare it at the top of the file: `REQUIREMENTS = ["psutil"]`. If the module is missing, the detector is skipped with a clear log line; install the module into Sentinel's environment (`/opt/sentinel-commander/venv/bin/pip install psutil`).

### Step 3 — switch it on

```yaml
plugin_dir:
  - /opt/sentinel-commander/sentinel/plugins
  - /opt/sentinel-custom
detectors:
  - plugin: app_errors
    match_pattern: "myapp*.log"
    params:
      min_errors: 2
```

Save the file and check the log:

```bash
journalctl -u sentinel-commander -n 50 | grep app_errors
# PluginManager: Loaded 'app_errors' for 'myapp*.log'
```

Then append a test line and watch the card appear:

```bash
echo "web-01 ERROR test from admin" | sudo tee -a /var/log/sentinel-commander/logs/myapp.log
echo "web-01 ERROR test from admin" | sudo tee -a /var/log/sentinel-commander/logs/myapp.log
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

SENTINEL_ROOT = os.environ.get("SENTINEL_ROOT", "/opt/sentinel-commander")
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
            det.process(lines, "/var/log/sentinel-commander/logs/myapp.log")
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
SENTINEL_DB_DIR=/tmp/sentinel-test-db /opt/sentinel-commander/venv/bin/python -m unittest -v test_app_errors.py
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
| Finding **SENTINEL · detectors_missing**, log says `not found in:` | the file is in none of the `plugin_dir` directories | remove or disable the entry of a discontinued detector; check the spelling of `plugin:` and the directories in `plugin_dir` |
| `missing 'Detector' class` | the class has a different name | rename it to `Detector` |
| `requires missing modules` | a module from `REQUIREMENTS` is not installed | `/opt/sentinel-commander/venv/bin/pip install <module>` and reload |
| `Error loading` | syntax error or failed import in the file | run `python3 -m py_compile file.py`, fix, save `config.yaml` again |
| Detector loaded, but never reports | the file is not in `log_dir`, does not end in `.log`, or `match_pattern` does not match its **name** | check `ls log_dir` and the pattern; remember a new file is read from its end |
| `Runtime error in plugin x` | exception inside `process()` | handle bad lines with `continue`; check the full message in the log |
| Finding never closes | the detector does not call `resolve_problem` | add the resolve branch; until then the lifecycle rules close it |
| A new card on every run | the key contains a changing value | build the key only from stable parts |
| **SENTINEL · stale_input** for a detector | its input has not changed for 24 h, is missing, or had no `ok_match` line | check the collector and its errors; for event-only sources (`system.log`) set `stale_hours: 0` |
| Finding from a detector disappears right away on a machine with an agent | the agent reports the same thing (`agent_primary_detectors`) | this is intended; remove the detector from the list if you want both |
