# HW robot (Sentinel HW)

![hw](../assets/visuals/hw.webp)

Sentinel HW je malý **robot s Raspberry Pi**, který ukazuje stav infrastruktury světlem, animovanýma očima, zvukem a vibrací. Už od dveří poznáte, jestli je všechno v pořádku — bez otevírání přehledu.

## K čemu to je

- Trvalý „semafor“ na stole nebo v serverovně: zelená = vše v pořádku, červená = bezpečnostní problém.
- Nový nález se ohlásí sám — bliknutím, zvukem, vibrací, volitelně hlasem.
- Když v místnosti nikdo není, ztlumí se a neruší.

Je to doplněk Sentinelu, ne náhrada notifikací: ukazuje jen to, co Sentinel už ví. Pro upozornění do telefonu nebo e-mailu použijte [notifikační kanály](../admin/channels.md).

## Jak to funguje

```mermaid
flowchart LR
    S["Sentinel<br/>port 5050"] -->|"každých 30 s<br/>/api/v1/issues<br/>/api/status_check"| R["sentinel.py<br/>na Raspberry Pi"]
    S -->|"každých 60 s<br/>/api/metrics"| R
    R --> L["LED kroužek"]
    R --> D["displej: oči"]
    R --> B["bzučák + vibrace"]
    R --> T["hlas (volitelně)"]
    W["Web UI :5055"] <--> R
```

1. Každých **30 sekund** si robot stáhne ze Sentinelu aktivní nálezy, přihlásí se **API klíčem**.
2. Každý nález zařadí do **kategorie** a ten nejhorší určí stav celého robota.
3. Stav určuje barvu a pulzování LED a výraz očí na displeji.
4. Když se objeví nález, který ještě neviděl, spustí upozornění (viz [Nový nález](#new-finding)).
5. Každých **60 sekund** stahuje i metriky (CPU, RAM, disk) pro obrazovku metrik.
6. Malé **webové UI** na portu 5055 umožní vše nastavit a vyzkoušet z prohlížeče.

### Stavy a barvy

Vyhrává nejhorší kategorie: **security > root > agent > infra > ok**.

| Stav | Kdy | LED | Oči |
|---|---|---|---|
| `security` | nález v kategorii bezpečnost | červená, nejrychlejší pulz | červené, rozzlobené |
| `root` | nález v kategorii root | oranžovočervená | rozzlobené |
| `agent` | nález z agenta (klíč `AGENT\|…` nebo kategorie agent) | oranžová | přimhouřené |
| `infra` | jakýkoli jiný nález | žlutá, pomalý pulz | přimhouřené |
| `ok` | žádný aktivní nález | zelená, klidná | normální, zelené |
| `offline` | Sentinel je nedostupný (síť, špatná URL nebo klíč) | fialová | fialové, nápis **OFFLINE** |
| `idle` | v místnosti nikdo `presence_timeout` sekund | velmi slabá tmavě modrá | tmavě modré |
| `boot` | start | modrá animace + melodie ze tří tónů | modré |

```mermaid
stateDiagram-v2
    [*] --> boot
    boot --> ok
    ok --> infra: nález
    infra --> security: horší nález
    security --> ok: vše vyřešeno
    ok --> idle: nikdo v místnosti
    idle --> ok: pohyb
    ok --> offline: Sentinel nedostupný
    offline --> ok: znovu připojeno
```

!!! note "Nedostupný Sentinel není zelená"
    Když dotaz selže (síť, špatná URL nebo klíč), robot přejde do stavu **offline** — fialová, na displeji OFFLINE — až do dalšího úspěšného dotazu. Spojení ukáže webové UI na záložce **Přehled** a v logu je `SentinelAPI poll error`.

### Nový nález { #new-finding }

1. Displej ukáže nález přes celou obrazovku na **10 sekund** — kategorii, stroj a text. Dotyk ho zavře dřív.
2. LED čtyřikrát bliknou barvou kategorie.
3. Bzučák zahraje tón podle kategorie: security = agresivní alarm, root = střední alarm, ostatní = obecné upozornění.
4. Vibrační motorek běží 0,5 s.
5. S hlasem a `announce_status: true` řekne *„Nový incident: security na web-01“* (česky nebo anglicky podle `device.language`, výchozí je čeština).

Přijde-li najednou víc nových nálezů, ohlásí se ten nejhorší.

## Hardware

| Díl | Model | Poznámka |
|---|---|---|
| Počítač | Raspberry Pi Zero 2 W | microSD 16 GB+, zdroj 5 V / 2,5 A |
| Displej | 2,0" IPS SPI ST7789, 320×240 | verze s vyvedeným pinem chip-select |
| LED kroužek | 8× WS2812B (NeoPixel) | 5 V |
| Bzučák | KY-006, pasivní | PWM |
| Vibrace | vibrační modul ERM | |
| Dotyk | TTP223, kapacitní | pod horní stěnou |
| Přítomnost | mikrovlnný radar RCWL-0516 | vidí přes plast |
| Světlo | BH1750 (I2C) | automatický jas |
| Hlas (volitelně) | zesilovač I2S MAX98357A + reproduktor 4 Ω / 2–3 W | LED se přesunou na GPIO 12 |

Každý díl je volitelný — co má `enabled: false` nebo se nepodaří spustit, se prostě přeskočí. Schémata zapojení jsou v souboru `WIRING.md` v repozitáři sentinel-hw.

## Instalace

Robot se nedistribuuje jako balíček; instaluje se ze zdrojového kódu přímo na Raspberry Pi.

1. **Systém.** Nahrajte *Raspberry Pi OS Lite 64-bit* přes Raspberry Pi Imager; v rozšířených volbách nastavte Wi-Fi, SSH a uživatele.
2. **Kód a závislosti.**

    ```bash
    git clone <repozitář sentinel-hw> ~/sentinel-hw
    cd ~/sentinel-hw
    ./install.sh
    ```

    Skript nainstaluje systémové balíčky (Python, Pillow, `i2c-tools`, `espeak-ng`, fonty), zapne SPI a I2C, vytvoří `./venv` se závislostmi a připraví službu `sentinel-hw` pro aktuálního uživatele a adresář.

3. **API klíč.** Ve webovém UI Sentinelu: **Správa → Nastavení → REST API klíče** → scope `read`. Podrobnosti v [Přístup a role](../admin/access.md#api-klice).
4. **Konfigurace.**

    ```bash
    cp config.yaml.example config.yaml
    nano config.yaml        # sentinel_api.url, api_key, heslo web UI, zapnuté díly, piny
    ```

5. **Spuštění.**

    ```bash
    sudo systemctl enable --now sentinel-hw
    journalctl -u sentinel-hw -f
    ```

    Na první vyzkoušení ho můžete spustit i v popředí: `venv/bin/python sentinel.py`.

6. **Web UI.** Otevřete `http://<adresa robota>:5055` a přihlaste se jménem `web_ui.username` a heslem, jehož otisk je v konfiguraci.

### Registrace v Sentinelu (volitelné)

**Superadmin** může robota přidat do Sentinelu: otevřete **Stroje → Zařízení** → záložka **Doplňky** (před Sentinelem 2026.12.201 *Spolupracovníci*) → registrovat HW zařízení → zadejte jméno začínající `sentinel-hw-` (např. `sentinel-hw-kancelar`) a adresu web UI (`http://192.0.2.50:5055`).

- Robot se pak objeví v seznamu HW zařízení a jeho řádek otevře živá data (stav, světlo, přítomnost).
- Sentinel po registraci ukáže **token**. Nálezy robot čte API klíčem z kroku 3; token slouží jen pro volitelný **heartbeat**. Registrované jméno dejte do `sentinel_api.hostname` a token do `sentinel_api.token`: robot pak po každém úspěšném dotazu pošle prázdné dílčí hlášení na `/api/v1/agent/ingest` a Sentinel zařízení ukazuje jako ONLINE. Bez nich zůstane zařízení v seznamu Sentinelu OFFLINE, přestože robot funguje.
- Pro živá data se Sentinel přihlašuje do web UI robota přihlášením ze sekce `hw` svého configu (`hw.web_user` / `hw.web_pass`, tedy `web_ui.username` / `web_ui.password` robota). Účet Sentinelu se na robota nikdy neposílá. Bez té sekce zůstane živý pohled prázdný; robot sám funguje normálně.

## Konfigurace

Vše je v `config.yaml` v adresáři robota. Čte se při startu; změny z webového UI se do něj ukládají rovnou.

```yaml
device:
  name: "Sentinel HW #1"

web_ui:
  enabled: true
  port: 5055
  username: admin
  password_hash: ""               # z: python3 hwtool.py hash-password; bez hesla se nikdo nepřihlásí

sentinel_api:
  enabled: true
  url: "https://sentinel.example.com"   # samotný Sentinel, např. http://192.0.2.10:5050
  api_key: "<your-token>"
  hostname: ""                    # volitelné: jméno z registrace v Sentinelu
  token: ""                       # volitelné: token z registrace (heartbeat)
  interval: 30                    # sekund mezi stahováním
  timeout: 10                     # timeout HTTP

behavior:
  idle_dim: true                  # ztlumit, když nikdo není (potřebuje radar)
  auto_brightness: true           # jas podle okolního světla (potřebuje čidlo světla)
  alert_on_critical: true         # bzučák + vibrace v záložním monitoringu
  announce_status: false          # hlásit hlasem nové nálezy a režimy displeje
```

| Klíč | Výchozí v příkladu | Význam |
|---|---|---|
| `web_ui.password_hash` | prázdné | otisk hesla webu, viz [Webové UI](#webove-ui). Čitelné `web_ui.password` stále funguje; dokud není ani jedno, nebo je heslo `sentinel`, `admin`, `password` či `CHANGE_ME`, web UI **odmítne každé přihlášení** |
| `sentinel_api.url` | `http://localhost:5050` | adresa Sentinelu (port webu/API, výchozí 5050) |
| `sentinel_api.api_key` | — | REST API klíč, posílá se jako `X-API-Key` |
| `sentinel_api.hostname`, `sentinel_api.token` | prázdné | jméno a token z registrace v Sentinelu; jsou-li vyplněné oba, robot po každém úspěšném dotazu pošle heartbeat |
| `sentinel_api.interval` | `30` | jak často stahovat nálezy |
| `hardware.radar.presence_timeout` | `60` | sekund bez pohybu → `idle` |
| `hardware.leds.brightness` | `0.3` | jas LED 0–1, použije se jen s `auto_brightness: false` |
| `hardware.display.eye_type` | `oval` | `oval` nebo `round` |
| `hardware.tts.engine` | `espeak` | `espeak` nebo `piper` |

### Piny

| Díl | Klíč | Výchozí GPIO |
|---|---|---|
| Displej | `cs_pin`, `dc_pin`, `reset_pin`, `backlight_pin` | 8, 24, 25, 22 (SPI: SCK 11, MOSI 10) |
| LED | `leds.pin` | 18 (12 s hlasem) |
| Bzučák | `buzzer.pin` | 13 |
| Vibrace | `motor.pin` | 26 |
| Dotyk | `touch.pin` | 16 |
| Radar | `radar.pin` | 27 |
| Světlo | `light_sensor.i2c_bus` | 1 |

Záložka **Senzory** ve web UI piny zkontroluje: kolize, platný rozsah, piny pro PWM a NeoPixel (12 nebo 18).

### Každá LED zvlášť

```yaml
hardware:
  leds:
    individual:
      0: {enabled: true,  react_to: [security, root], link_to: null}
      1: {enabled: true,  react_to: [security, root, agent, infra, ok, idle, boot], link_to: null}
      2: {enabled: false, react_to: [], link_to: null}   # vždy zhasnutá
      3: {enabled: true,  react_to: [], link_to: 0}      # kopíruje LED 0
```

- **`react_to`** — ve kterých stavech LED svítí (`security`, `root`, `agent`, `infra`, `ok`, `offline`, `idle`, `boot`). V ostatních je zhasnutá.
- **`link_to`** — číslo jiné LED (0–7), jejíž barvu kopíruje; vlastní `react_to` se pak nebere v úvahu.

### Záložní monitoring bez Sentinelu

S `sentinel_api.enabled: false` umí robot kontrolovat cíle sám:

```yaml
monitoring:
  interval: 30
  targets:
    - {name: "Web", type: http, url: "http://192.0.2.20/health", timeout: 5}
    - {name: "Router", type: ping, host: "192.0.2.1", timeout: 2}
```

### Hlas

1. Připojte MAX98357A a **přesuňte LED z GPIO 18 na GPIO 12** (`leds.pin: 12`) — GPIO 18 zabírá I2S.
2. Do `/boot/firmware/config.txt` (starší systémy `/boot/config.txt`) přidejte `dtparam=i2s=on` a `dtoverlay=hifiberry-dac`, restartujte, vyzkoušejte `speaker-test -c 2 -t wav`.
3. Vyberte engine:

    | Engine | Hlas | Nastavení |
    |---|---|---|
    | `espeak` | robotický | nainstaluje už `install.sh`; `espeak_voice: cs` nebo `en`, `rate: 140` |
    | `piper` | přirozený | `venv/bin/pip install piper-tts`, stáhněte hlasový model (`.onnx` + `.onnx.json`) do `/usr/share/piper/`, nastavte `piper_model` |

4. Nastavte `tts.enabled: true` a pro hlášení i `behavior.announce_status: true`.

## Aktualizace na 2026.12.006

Po `git pull` spusťte `sudo bash install.sh`: nainstaluje omezenou jednotku, která také restartuje zaseknutý program. Web se při změně přihlášení nebo adresy Sentinelu zeptá na současné heslo, relace končí po 12 hodinách. `sentinel_api.ca_bundle` je pro server s vlastním certifikátem; s `behavior.calm_acknowledged: true` jsou potvrzené nálezy ztlumené a nespustí poplach.

## Běžné použití

### Dotyk

Klepnutí na horní stranu robota přepne displej:

| Režim | Displej |
|---|---|
| 0 | **Oči** — výraz podle stavu (výchozí) |
| 1 | **Nálezy** — seznam s barevnými kategoriemi |
| 2 | **Metriky** — CPU, RAM, disk ze Sentinelu |
| 3 | **Info** — IP adresa, světlo v luxech, přítomnost |

Během upozornění na nový nález ho klepnutí zavře a přepne na seznam nálezů.

### Webové UI

| Záložka | Obsah |
|---|---|
| **Přehled** | stav, spojení se Sentinelem, světlo, přítomnost, nálezy |
| **LEDs** | každá LED: zapnutí, `react_to`, `link_to` |
| **Senzory** | zapínání a vypínání dílů, piny, kontrola pinů |
| **Oči** | tvar a výraz očí |
| **Chování** | ztlumení, automatický jas, hlasová hlášení |
| **Připojení** | URL Sentinelu a API klíč, jméno zařízení, heslo web UI |
| **Logy** | posledních 500 řádků logu |
| **Testy** | tlačítko pro každý díl (LED, bzučák, vibrace, hlas, displej, senzory) a úplný autotest |

Přihlášení je chráněné: po **5 neúspěšných pokusech během 5 minut** z jedné adresy se přihlášení na chvíli zablokuje. Po restartu robota se přihlašujete znovu.

**Zabezpečení webu.**

- Výchozí heslo neexistuje. Heslo ukládejte jako otisk: `python3 hwtool.py hash-password` se zeptá dvakrát a vypíše `web_ui.password_hash` do configu (scrypt, bez další závislosti; přijme se i bcrypt otisk). Čitelné `web_ui.password` u starších instalací stále funguje, loguje se jako varování a při změně hesla v UI (nejméně 10 znaků) se nahradí otiskem.
- Stránka nikdy nedostane API klíč, token ani otisk hesla (ukáže `********`, nechání beze změny hodnotu zachová) a exportovaná konfigurace je neobsahuje. Konfigurační soubor se zapisuje s právy `0600`.
- Každá změna nese CSRF token stránky a cookie je `SameSite=Strict`.
- Volitelné HTTPS: `python3 hwtool.py make-cert` a pak `web_ui.tls: {enabled: true, cert: ..., key: ...}`. Je-li TLS zapnuté a soubory chybí, web se nespustí (nikdy se nevrátí k holému HTTP). `web_ui.host` nastaví adresu, na které se naslouchá.
- Stránka používá stejné motivy jako Sentinel (auto, tmavý, světlý, midnight, terminal, sepia, kontrast); přepínač je v hlavičce. Zobrazí se tam i verze robota (`VERSION`), která se s každým heartbeatem posílá Sentinelu.

API webového UI (vyžaduje přihlášení): `GET/POST /api/config`, `GET /api/live`, `GET /api/logs`, `GET /api/export` (stažení `config.yaml`), `GET /api/pins/validate`, `POST /api/test/<díl>`.

### Vyzkoušení bez hardwaru

```bash
python tests/run_local.py --mock-api     # simulovaný hardware + falešný Sentinel na portu 5000
curl -X POST http://localhost:5000/inject -H "Content-Type: application/json" \
     -d '{"scenario": "security"}'       # security | multi | ok | clear
python -m pytest tests/ -v               # automatické testy
```

Webové UI pak běží na `http://localhost:5055` — musí existovat `config.yaml` s nastaveným heslem webu (viz výše).

### Nastavení v 2026.12.006

`device.language` (`cs`/`en`) určuje jazyk textů na displeji a hlasu. `behavior.sound_min_severity` (`medium`, `high`, `critical`; prázdné = vše) omezuje, které nové nálezy zazní, `dnd.critical: true` pustí kritické i v tichých hodinách a `behavior.signal_connection: true` hlásí ztrátu a obnovení spojení; vše je ve výchozím stavu vypnuté. Stránka ukáže, že uložené nastavení čeká na restart, test spojení pojmenuje, co selhává, a `-c <soubor>` vybere jiný soubor nastavení.

## Řešení potíží

| Příznak | Příčina | Co dělat |
|---|---|---|
| Web UI: *Přihlášení je vypnuté* | prázdné `web_ui.username`, chybějící nebo výchozí heslo | `python3 hwtool.py hash-password`, `password_hash` vložte do `config.yaml` a restartujte službu |
| Web UI: *Příliš mnoho pokusů* | 5 neúspěšných přihlášení za 5 minut | počkejte 5 minut |
| Fialová, na displeji OFFLINE | robot se k Sentinelu nedostane | zkontrolujte **Přehled** → spojení, `sentinel_api.url`, API klíč; `journalctl -u sentinel-hw` ukáže `SentinelAPI poll error` |
| Robot funguje, ale Sentinel ukazuje zařízení jako OFFLINE | chybí heartbeat: `sentinel_api.hostname` / `token` prázdné nebo neodpovídají registraci | doplňte jméno a token z registrace a robota restartujte |
| `401` v logu | špatný nebo smazaný API klíč | vytvořte nový klíč se scopem `read` |
| Obrazovka metrik je prázdná | `/api/metrics` s tímto klíčem nejde stáhnout | zkontrolujte klíč a URL |
| Díl nic nedělá, v logu `… init failed` | špatný pin, chybí knihovna, díl není zapojený | zkontrolujte zapojení a piny (záložka **Senzory**), použijte záložku **Testy** |
| Černý displej | vypnuté SPI nebo špatné piny chip-select / DC | `sudo raspi-config` → Interface → SPI; zkontrolujte `cs_pin`, `dc_pin` |
| Čidlo světla nefunguje | vypnuté I2C | zapněte I2C, ověřte `i2cdetect -y 1` |
| Po zapnutí hlasu přestaly svítit LED | LED a I2S sdílejí GPIO 18 | přesuňte LED na GPIO 12 (`leds.pin: 12`) |
| Pořád ztlumený / `idle` | radar nikoho nevidí, nebo je `presence_timeout` moc krátký | zkontrolujte umístění radaru, prodlužte timeout, nebo `idle_dim: false` |
| Živý pohled v Sentinelu je prázdný | Sentinel se nepřihlásí do web UI robota | viz *Registrace v Sentinelu* |
| Služba nenaběhne | chybí `config.yaml` (čte se z adresáře robota) | `cp config.yaml.example config.yaml` |
