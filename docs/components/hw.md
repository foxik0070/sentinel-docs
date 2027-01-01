# HW Robot (Sentinel HW)

![hw](../assets/visuals/hw.webp)

Sentinel HW is a small **Raspberry Pi robot** that shows the state of your infrastructure with light, animated eyes, sound and vibration. You see at a glance from across the room whether everything is fine — without opening a dashboard.

## What it is for

- A permanent "traffic light" on the desk or in the server room: green = all right, red = security problem.
- A new finding is announced by itself — flash, sound, vibration, optionally a voice.
- When nobody is in the room it dims down and does not disturb.

It is an addition to Sentinel, not a replacement for notifications: it only shows what Sentinel already knows. For alerts on your phone or e-mail use the [notification channels](../admin/channels.md).

## How it works

```mermaid
flowchart LR
    S["Sentinel<br/>port 5050"] -->|"every 30 s<br/>/api/v1/issues<br/>/api/status_check"| R["sentinel.py<br/>on the Raspberry Pi"]
    S -->|"every 60 s<br/>/api/metrics"| R
    R --> L["LED ring"]
    R --> D["display: eyes"]
    R --> B["buzzer + vibration"]
    R --> T["voice (optional)"]
    W["Web UI :5055"] <--> R
```

1. Every **30 seconds** the robot downloads the active findings from Sentinel with an **API key**.
2. It sorts each finding into a **category** and the worst one sets the state of the whole robot.
3. The state decides the colour and pulsing of the LEDs and the expression of the eyes on the display.
4. When a finding appears that it has not seen before, it raises an alert (see [New finding](#new-finding)).
5. Every **60 seconds** it also downloads metrics (CPU, RAM, disk) for the metrics screen.
6. A small **web UI** on port 5055 lets you configure and test everything from a browser.

### States and colours

The worst category wins: **security > root > agent > infra > ok**.

| State | When | LEDs | Eyes |
|---|---|---|---|
| `security` | a finding in the security category | red, fastest pulse | red, angry |
| `root` | a finding in the root category | orange-red | angry |
| `agent` | a finding from an agent (key `AGENT\|…` or category agent) | orange | squinted |
| `infra` | any other finding | yellow, slow pulse | squinted |
| `ok` | no active finding | green, calm | normal, green |
| `offline` | Sentinel cannot be reached (network, wrong URL or key) | purple | purple, label **OFFLINE** |
| `idle` | nobody in the room for `presence_timeout` seconds | very dim dark blue | dark blue |
| `boot` | start-up | blue animation + three-tone melody | blue |

```mermaid
stateDiagram-v2
    [*] --> boot
    boot --> ok
    ok --> infra: finding
    infra --> security: worse finding
    security --> ok: all resolved
    ok --> idle: nobody in the room
    idle --> ok: movement
    ok --> offline: Sentinel unreachable
    offline --> ok: connected again
```

!!! note "Unreachable Sentinel is not green"
    When a poll fails (network, wrong URL or key), the robot switches to **offline** — purple, with OFFLINE on the display — until the next successful poll. The web UI shows the connection on the **Overview** (Přehled) tab and the log says `SentinelAPI poll error`.

### New finding { #new-finding }

1. The display shows the finding full screen for **10 seconds** — category, host and text. Touch closes it early.
2. The LEDs flash 4× in the category colour.
3. The buzzer plays a tone by category: security = aggressive alarm, root = medium alarm, others = general alert.
4. The vibration motor runs for 0.5 s.
5. With voice and `announce_status: true` it says *"Nový incident: security na web-01"* (Czech or English by `device.language`, Czech by default).

When several new findings arrive at once, the worst one is announced.

## Hardware

| Part | Model | Note |
|---|---|---|
| Computer | Raspberry Pi Zero 2 W | microSD 16 GB+, 5 V / 2.5 A supply |
| Display | 2.0" IPS SPI ST7789, 320×240 | the version with an exposed chip-select pin |
| LED ring | 8× WS2812B (NeoPixel) | 5 V |
| Buzzer | KY-006, passive | PWM |
| Vibration | ERM vibration module | |
| Touch | TTP223, capacitive | under the top wall |
| Presence | RCWL-0516 microwave radar | sees through plastic |
| Light | BH1750 (I2C) | automatic brightness |
| Voice (optional) | MAX98357A I2S amplifier + 4 Ω / 2–3 W speaker | moves the LEDs to GPIO 12 |

Every part is optional — whatever is `enabled: false` or fails to start is simply skipped. The wiring diagrams are in `WIRING.md` in the sentinel-hw repository.

## Installation

The robot is not distributed as a package; it is installed from the source code on the Raspberry Pi.

1. **System.** Flash *Raspberry Pi OS Lite 64-bit* with Raspberry Pi Imager; in the advanced options set Wi-Fi, SSH and the user.
2. **Code and dependencies.**

    ```bash
    git clone <sentinel-hw repository> ~/sentinel-hw
    cd ~/sentinel-hw
    ./install.sh
    ```

    The script installs system packages (Python, Pillow, `i2c-tools`, `espeak-ng`, fonts), turns on SPI and I2C, creates `./venv` with the dependencies and prepares the service `sentinel-hw` for the current user and directory.

3. **API key.** In the Sentinel web UI: **Administration → Settings → REST API keys** → scope `read`. Details in [Access and roles](../admin/access.md#api-keys).
4. **Configuration.**

    ```bash
    cp config.yaml.example config.yaml
    nano config.yaml        # sentinel_api.url, api_key, web_ui password, enabled parts, pins
    ```

5. **Start.**

    ```bash
    sudo systemctl enable --now sentinel-hw
    journalctl -u sentinel-hw -f
    ```

    For a first try you can also run it in the foreground: `venv/bin/python sentinel.py`.

6. **Web UI.** Open `http://<robot address>:5055` and log in with `web_ui.username` and the password whose hash is in the configuration.

### Registering in Sentinel (optional)

A **superadmin** can add the robot to Sentinel: open **Machines → Devices** → **Add-ons** tab (called *Collaborators* before Sentinel 2026.12.201) → register a HW device → enter a name starting with `sentinel-hw-` (e.g. `sentinel-hw-office`) and the web UI address (`http://192.0.2.50:5055`).

- The robot then appears in the list of HW devices and its row opens live data (state, light, presence).
- Sentinel shows a **token** after registration. The robot reads findings with the API key from step 3; the token is only for the optional **heartbeat**. Put the registered name into `sentinel_api.hostname` and the token into `sentinel_api.token`: after each successful poll the robot then sends an empty partial report to `/api/v1/agent/ingest`, so Sentinel shows the device as ONLINE. Without them the device stays OFFLINE in Sentinel's list, although the robot works.
- For live data Sentinel logs in to the robot's web UI with the login from the `hw` section of its config (`hw.web_user` / `hw.web_pass`, the robot's `web_ui.username` / `web_ui.password`). The Sentinel account itself is never sent to the robot. Without that section the live view stays empty; the robot itself works normally.

## Configuration

Everything is in `config.yaml` in the robot's directory. It is read at start; changes made in the web UI are saved there directly.

```yaml
device:
  name: "Sentinel HW #1"

web_ui:
  enabled: true
  port: 5055
  username: admin
  password_hash: ""               # from: python3 hwtool.py hash-password; without a password nobody can log in

sentinel_api:
  enabled: true
  url: "https://sentinel.example.com"   # Sentinel itself, e.g. http://192.0.2.10:5050
  api_key: "<your-token>"
  hostname: ""                    # optional: name from the registration in Sentinel
  token: ""                       # optional: token from the registration (heartbeat)
  interval: 30                    # seconds between downloads
  timeout: 10                     # HTTP timeout

behavior:
  idle_dim: true                  # dim when nobody is around (needs the radar)
  auto_brightness: true           # brightness by ambient light (needs the light sensor)
  alert_on_critical: true         # buzzer + vibration in fallback monitoring
  announce_status: false          # speak about new findings and display modes
```

| Key | Default in the example | Meaning |
|---|---|---|
| `web_ui.password_hash` | empty | hash of the web password, see [Web UI](#web-ui). A readable `web_ui.password` still works; while neither is set, or it is one of `sentinel`, `admin`, `password`, `CHANGE_ME`, the web UI **refuses every login** |
| `sentinel_api.url` | `http://localhost:5050` | address of Sentinel (the web/API port, 5050 by default) |
| `sentinel_api.api_key` | — | REST API key, sent as `X-API-Key` |
| `sentinel_api.hostname`, `sentinel_api.token` | empty | name and token from the registration in Sentinel; when both are set the robot sends a heartbeat after each successful poll |
| `sentinel_api.interval` | `30` | how often to download findings |
| `hardware.radar.presence_timeout` | `60` | seconds without movement → `idle` |
| `hardware.leds.brightness` | `0.3` | LED brightness 0–1, used only with `auto_brightness: false` |
| `hardware.display.eye_type` | `oval` | `oval` or `round` |
| `hardware.tts.engine` | `espeak` | `espeak` or `piper` |

### Pins

| Part | Key | Default GPIO |
|---|---|---|
| Display | `cs_pin`, `dc_pin`, `reset_pin`, `backlight_pin` | 8, 24, 25, 22 (SPI: SCK 11, MOSI 10) |
| LEDs | `leds.pin` | 18 (12 with voice) |
| Buzzer | `buzzer.pin` | 13 |
| Vibration | `motor.pin` | 26 |
| Touch | `touch.pin` | 16 |
| Radar | `radar.pin` | 27 |
| Light | `light_sensor.i2c_bus` | 1 |

The **Sensors** tab of the web UI checks the pins: collisions, valid range, PWM and NeoPixel pins (12 or 18).

### Each LED separately

```yaml
hardware:
  leds:
    individual:
      0: {enabled: true,  react_to: [security, root], link_to: null}
      1: {enabled: true,  react_to: [security, root, agent, infra, ok, idle, boot], link_to: null}
      2: {enabled: false, react_to: [], link_to: null}   # always off
      3: {enabled: true,  react_to: [], link_to: 0}      # copies LED 0
```

- **`react_to`** — in which states the LED lights up (`security`, `root`, `agent`, `infra`, `ok`, `offline`, `idle`, `boot`). In other states it is off.
- **`link_to`** — the number of another LED (0–7) whose colour it copies; its own `react_to` is then ignored.

### Fallback monitoring without Sentinel

With `sentinel_api.enabled: false` the robot can check targets itself:

```yaml
monitoring:
  interval: 30
  targets:
    - {name: "Web", type: http, url: "http://192.0.2.20/health", timeout: 5}
    - {name: "Router", type: ping, host: "192.0.2.1", timeout: 2}
```

### Voice

1. Connect the MAX98357A and **move the LEDs from GPIO 18 to GPIO 12** (`leds.pin: 12`) — GPIO 18 is taken by I2S.
2. In `/boot/firmware/config.txt` (older systems `/boot/config.txt`) add `dtparam=i2s=on` and `dtoverlay=hifiberry-dac`, reboot, test with `speaker-test -c 2 -t wav`.
3. Choose the engine:

    | Engine | Voice | Setup |
    |---|---|---|
    | `espeak` | robotic | already installed by `install.sh`; `espeak_voice: cs` or `en`, `rate: 140` |
    | `piper` | natural | `venv/bin/pip install piper-tts`, download a voice model (`.onnx` + `.onnx.json`) to `/usr/share/piper/`, set `piper_model` |

4. Set `tts.enabled: true` and, to hear announcements, `behavior.announce_status: true`.

## Upgrading to 2026.12.006

After `git pull` run `sudo bash install.sh`: it installs the restricted unit, which also restarts a hung program. The web page asks for the current password to change the login or the address of Sentinel, a session ends after 12 hours. `sentinel_api.ca_bundle` is for a server with its own certificate; with `behavior.calm_acknowledged: true` acknowledged findings are dimmed and raise no alarm.

## Everyday use

### Touch

A tap on the top of the robot switches the display:

| Mode | Display |
|---|---|
| 0 | **Eyes** — expression by state (default) |
| 1 | **Findings** — list with coloured categories |
| 2 | **Metrics** — CPU, RAM, disk from Sentinel |
| 3 | **Info** — IP address, light in lux, presence |

During a new-finding notification, a tap closes it and switches to the list of findings.

### Web UI

| Tab | Content |
|---|---|
| **Přehled** (Overview) | state, connection to Sentinel, light, presence, findings |
| **LEDs** | each LED: enabled, `react_to`, `link_to` |
| **Senzory** (Sensors) | turning parts on and off, pins, pin check |
| **Oči** (Eyes) | eye shape and expression |
| **Chování** (Behaviour) | dimming, automatic brightness, voice announcements |
| **Připojení** (Connection) | Sentinel URL and API key, device name, web UI password |
| **Logy** (Logs) | the last 500 log lines |
| **Testy** (Tests) | a button for each part (LEDs, buzzer, vibration, voice, display, sensors) and a full self-test |

Login is protected: after **5 failed attempts within 5 minutes** from one address the login is blocked for a while. After the robot restarts you log in again.

**Security of the web UI.**

- There is no default password. Store the password as a hash: `python3 hwtool.py hash-password` asks for it twice and prints `web_ui.password_hash` for the config (scrypt, no extra module; a bcrypt hash is accepted too). A readable `web_ui.password` still works for older installations, is logged as a warning and is replaced by a hash when you change the password in the UI (at least 10 characters).
- The page never receives the API key, the token or the password hash (it shows `********`; leaving it unchanged keeps the value), and the exported configuration has none of them. The configuration file is written with mode `0600`.
- Every change carries the CSRF token of the page, and the cookie is `SameSite=Strict`.
- Optional HTTPS: `python3 hwtool.py make-cert`, then `web_ui.tls: {enabled: true, cert: ..., key: ...}`. If TLS is enabled but the files are missing, the web UI does not start (it never falls back to plain HTTP). `web_ui.host` sets the address to listen on.
- The page uses the same themes as Sentinel (auto, dark, light, midnight, terminal, sepia, contrast); the switch is in the header. The version of the robot (`VERSION`) is shown there too and is sent to Sentinel with every heartbeat.

Web UI API (needs login): `GET/POST /api/config`, `GET /api/live`, `GET /api/logs`, `GET /api/export` (download `config.yaml`), `GET /api/pins/validate`, `POST /api/test/<part>`.

### Trying it without hardware

```bash
python tests/run_local.py --mock-api     # simulated hardware + fake Sentinel on port 5000
curl -X POST http://localhost:5000/inject -H "Content-Type: application/json" \
     -d '{"scenario": "security"}'       # security | multi | ok | clear
python -m pytest tests/ -v               # automated tests
```

The web UI then runs on `http://localhost:5055` — `config.yaml` with a web password (see above) must exist.

### Settings of 2026.12.006

`device.language` (`cs`/`en`) sets the texts of the display and the voice. `behavior.sound_min_severity` (`medium`, `high`, `critical`; empty = all) limits which new findings make a sound, `dnd.critical: true` lets critical ones sound in quiet hours and `behavior.signal_connection: true` signals a lost and restored connection; all off by default. The page shows that saved settings wait for a restart (*Restart and apply*), the connection test names what fails, and `-c <file>` picks another settings file.

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| Web UI: *Login is disabled* | `web_ui.username` is empty, or there is no password or a default one | `python3 hwtool.py hash-password`, put `password_hash` into `config.yaml`, restart the service |
| Web UI: *Příliš mnoho pokusů* (too many attempts) | 5 failed logins in 5 minutes | wait 5 minutes |
| Purple with OFFLINE on the display | the robot cannot reach Sentinel | check **Overview** → connection, `sentinel_api.url`, the API key; `journalctl -u sentinel-hw` shows `SentinelAPI poll error` |
| The robot works, but Sentinel lists the device as OFFLINE | no heartbeat: `sentinel_api.hostname` / `token` empty or not matching the registration | fill in the name and token from the registration and restart the robot |
| `401` in the log | wrong or deleted API key | create a new key with scope `read` |
| Metrics screen empty | `/api/metrics` not reachable with this key | check the key and URL |
| A part does nothing, log shows `… init failed` | wrong pin, missing library, part not connected | check wiring and pins (**Sensors** tab), use the **Tests** tab |
| Display black | SPI off, or wrong chip-select / DC pins | `sudo raspi-config` → Interface → SPI; check `cs_pin`, `dc_pin` |
| Light sensor does not work | I2C off | turn on I2C, check with `i2cdetect -y 1` |
| LEDs stopped after enabling voice | LEDs and I2S share GPIO 18 | move LEDs to GPIO 12 (`leds.pin: 12`) |
| Always dim / `idle` | radar sees nobody, or `presence_timeout` too short | check the radar placement, raise the timeout, or `idle_dim: false` |
| Live view in Sentinel empty | Sentinel cannot log in to the robot's web UI | see *Registering in Sentinel* |
| Service does not start | `config.yaml` missing (it is read from the robot's directory) | `cp config.yaml.example config.yaml` |
