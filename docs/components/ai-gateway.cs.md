# AI brána

![ai-gateway](../assets/visuals/ai-gateway.webp)

**sentinel-ai-gateway** je jeden koncový bod kompatibilní s OpenAI před několika backendy jazykových modelů. Sentinel na ni posílá všechna volání modelu — chat, analýzy i embeddingy znalostní báze — a brána rozhodne, který backend odpoví.

## K čemu slouží

- Máte víc modelů: malý na NPU kartě, větší na CPU nebo proxy jinde, a chcete napřed ten rychlý a ostatní jako zálohu.
- NPU karta obslouží jeden dotaz najednou — brána dotazy řadí do fronty a interaktivní chat pouští před dávkovými úlohami.
- Backendy se liší: některé ignorují `response_format`, některé neumí stream, přemýšlející modely vkládají do odpovědi bloky `<think>`. Brána to řeší na jednom místě, Sentinel nemusí.

## Jak to funguje

```mermaid
flowchart LR
    S["Sentinel"] -->|"/v1/chat/completions<br/>/v1/embeddings"| G["sentinel-ai-gateway<br/>127.0.0.1:5057"]
    G -->|1.| H["NPU backend"]
    G -->|2.| C["Ollama na CPU"]
    G -->|embeddingy| C
    G -.->|volitelně| X["externí API (klíč)"]
```

1. Přijde dotaz (`X-Priority: interactive` nebo `batch`; bez hlavičky je streamovaný dotaz interaktivní a ostatní dávkové).
2. Brána vezme backendy v pořadí trasy pro daný druh (`chat`, `batch`, `embeddings`).
3. Počká na volné místo u backendu (`max_concurrency`); interaktivní dotazy mají přednost.
4. Upraví dotaz pro backend (model, pole navíc, pokyn k JSON místo `response_format` …) a pošle ho.
5. Když backend neodpoví (chyba spojení, HTTP 5xx, timeout) nebo odmítne z vlastního důvodu (HTTP 401, 403, 404, 408, 429: špatný klíč, chybějící model, kvóta), zkusí další. Backend, který selže `fail_threshold`krát po sobě, se na `cooldown_seconds` vyřadí; 403 a 404 se nepočítají; při více klientech selhání způsobená jedním klientem odstaví backend jen pro něj. Ostatní chyby 4xx se vrátí klientovi tak, jak jsou.
6. Vyčistí odpověď (bloky `<think>`, řídicí tokeny) a vrátí ji; hlavička `X-Sentinel-Backend` říká, který backend odpověděl.

Streamovaný dotaz může přepnout na zálohu jen před prvním kouskem odpovědi. Když se backend přeruší později, stream skončí událostí `error` a bez `[DONE]`. Backend s `no_stream: true` dostane obyčejný dotaz a brána odpověď vrátí jako stream o jednom kousku.

## Instalace

Balíček potřebuje Python 3.11 nebo novější (na RHEL 8/9 `python3.11` nebo `python3.12`; Ubuntu 22.04 se nepodporuje).

Repozitář s balíčky se na stroji nastaví jednou — viz [Instalace](../admin/installation.md). Pak:

```bash
sudo apt install sentinel-ai-gateway        # nebo: sudo dnf install sentinel-ai-gateway
sudoedit /etc/sentinel/ai-gateway.yaml      # při první instalaci vznikne ze vzoru (0600)
cd /opt/sentinel-ai-gateway && sudo venv/bin/python3 -m sentinel_ai_gateway --check-config
sudo systemctl enable --now sentinel-ai-gateway
curl -s http://127.0.0.1:5057/health
```

!!! note "Kontrolu spouštějte z instalačního adresáře"
    `--check-config` musí běžet z `/opt/sentinel-ai-gateway` (služba ho má jako pracovní adresář); odjinud Python modul nenajde.

Pak na ni přepněte Sentinel — v UI **Provoz → AI a znalostní báze → Backend** (superadmin), nebo v `config.yaml`:

```yaml
ai_gateway:
  enabled: true
  url: http://127.0.0.1:5057
```

## Konfigurace

`/etc/sentinel/ai-gateway.yaml`:

```yaml
host: 127.0.0.1          # adresa mimo loopback vyžaduje api_keys
port: 5057
api_keys: []             # klienti posílají Authorization: Bearer <klíč>; položka smí být {name: sentinel, key: "<klíč>"}
max_body_bytes: 4194304  # největší tělo požadavku (0 = bez limitu), větší dostane 413
health_probe_seconds: 30 # každý backend dostane GET <url>/models (0 = nikdy)
max_concurrent_per_key: 8 # kolik požadavků jednoho klíče smí běžet najednou (0 = bez meze), nad to 429

backends:                # pořadí = výchozí záložní cesta
  - name: npu
    type: ollama
    url: http://localhost:8000/v1
    model: <model>
    max_concurrency: 1           # NPU karta obslouží jeden dotaz
    timeout: 300
    max_tokens_cap: 2048         # nikdy nevygeneruje víc, ať klient chce cokoli
    no_response_format: true     # ignoruje response_format → místo něj pokyn k JSON
    no_stream: true              # neumí stream → odpověď jedním kouskem
  - name: cpu
    type: ollama
    url: http://localhost:11434/v1
    model: llama3.2
    max_concurrency: 2
    embeddings: true             # nomic-embed-text pro znalostní bázi
  # - name: externi
  #   type: openai
  #   url: https://llm.example.com/v1
  #   model: <model>
  #   api_key: "<klíč>"
  #   external: true             # výchozí: podle adresy
  #   extra_body: {chat_template_kwargs: {enable_thinking: false}}

routes:                  # volitelné pořadí podle druhu dotazu
  chat: [npu, cpu]
  batch: [cpu, npu]
  embeddings: [cpu]

fail_threshold: 3
cooldown_seconds: 60
```

| Klíč backendu | Význam |
|---|---|
| `name`, `url`, `model` | jméno, základní adresa OpenAI API (`…/v1`), výchozí model |
| `models` | další jména modelů, která backend přijme; neznámý požadovaný model se nahradí `model` |
| `external` | `true` = jiný poskytovatel, `false` = vlastní server; výchozí podle adresy, viz [Externí backendy](#externi-backendy) |
| `api_key` | klíč backendu (zůstává jen v bráně) |
| `max_concurrency`, `timeout` | souběžné dotazy, sekundy na dotaz |
| `embeddings` | backend obsluhuje `/v1/embeddings` |
| `extra_body` | pole přidávaná ke každému dotazu |
| `no_response_format`, `no_stream` | zvláštnosti backendu (viz výše) |
| `strip_think`, `strip_control_tokens` | čištění odpovědi, ve výchozím stavu zapnuté (nedokončené `<think>` useknuté limitem tokenů se odstraní také) |
| `max_tokens_default` | použije se, když klient `max_tokens` nepošle (`0` = žádný). Bez limitu může CPU model generovat bez konce |
| `max_tokens_cap` | největší hodnota, která se předá dál; větší požadavky se zkrátí (`0` = žádný) |
| `stream_usage` | vyžádá od proudových backendů spotřebu tokenů, aby se počítaly i streamované odpovědi (výchozí zapnuto); backend, který to odmítne, se zeptá znovu bez toho |
| `total_timeout` | sekundy na celou odpověď, i kdyby přicházela pomalu (výchozí 1800, `0` = bez meze); čekání ve frontě se nepočítá |
| `allowed_params` | není-li prázdné, předají se jen tyto parametry klienta a k nim `model`, `messages`, `input`, `stream`, `stream_options` a obě pole `max_tokens` |
| `allow_http` | backend `external` musí používat `https` a potřebuje `model`; `true` povolí prosté `http` |

Pojmenovaný klíč (`{name, key}`) se ukáže jako `client` ve `/status` a `/metrics`, takže poznáte, který nástroj bránu používá. Brána také každých `health_probe_seconds` pošle každému backendu `GET <url>/models`: mrtvý backend vypadne z rotace dřív, než ho najde požadavek, a dobrá odpověď hned ukončí vyřazení kvůli selhanému spojení, ne kvůli dotazům, které vypršely nebo byly odmítnuty.

### Práva klíče

Klíč ve tvaru `{name, key}` lze omezit; bez těchto voleb smí všechno:

| Volba klíče | Význam |
|---|---|
| `allow_external: false` | jeho požadavky nikdy nejdou na backend `external` |
| `routes: [chat, batch, embeddings]` | druhy požadavků, které smí poslat |
| `admin: false` | bez `/status` a `/metrics` |
| `interactive: false` | jeho požadavky nikdy nepředbíhají dávkové úlohy ve frontě (2026.12.023) |

Více než 10 špatných klíčů za minutu z jedné adresy dostane `429`. Překlep nebo neznámá volba a hodnota špatného typu zastaví start s kódem 78; před aktualizací spusťte `--check-config`.

### Klíče jako otisky a brána bez klíčů

Od 2026.12.023 nemusí být klíč klienta v souboru: zadejte jeho SHA-256, `{name: sentinel, sha256: "<64 hexadecimálních znaků>"}`. `--new-key` vypíše nový klíč i s takovým řádkem; samotný klíč patří klientovi a ukáže se jen tehdy.

```bash
cd /opt/sentinel-ai-gateway && sudo venv/bin/python3 -m sentinel_ai_gateway --new-key
```

Bez `api_keys` brána odmítne požadavek, jehož `Host` je doménové jméno s tečkou (ochrana proti DNS rebindingu); `localhost`, IP adresy a jednoslovná jména projdou. Klient nebo reverzní proxy, které se na bránu bez klíčů obracejí plným doménovým jménem, po aktualizaci potřebují klíč. `/health` řekne verzi jen požadavku s klíčem.

### Externí backendy

Backend u jiného poskytovatele nesmí dostat dotazy určené vašim vlastním modelům. Označuje ho klíč `external`:

- **Nenastaveno:** rozhoduje adresa. Veřejná IP adresa nebo úplné doménové jméno je externí. Loopback, privátní adresa, jméno bez tečky a jména končící na `.local`, `.lan`, `.internal`, `.localdomain`, `.localhost` nebo `.home.arpa` nejsou.
- **`external: false`** — vlastní server, který má úplné doménové jméno. Bez toho ho brána bere jako cizí.
- **`external: true`** — cizí služba za místní adresou, například proxy.

Když dotaz jmenuje model, který některý z backendů obsluhuje (`model` nebo `models`), externí backend, který ho neobsluhuje, se vynechá, i jako záloha. Když v trase nic jiného není, dotaz skončí chybou `400` (`model_not_in_route`).

!!! warning "Dotaz bez známého modelu může ven odejít"
    Bez jména modelu, nebo s takovým, které žádný backend nezná, se použije celá trasa včetně externích backendů. Pokud žádný text nesmí opustit vaši síť, externí backendy do tras nedávejte.

### Kontrola konfigurace

`--check-config` spusťte po každé změně a **před upgradem na 2026.12.020**: tato verze s neznámým jménem v `routes` (např. `Chat` nebo `embedding`) nenaběhne, starší ho ignorovaly.

```bash
cd /opt/sentinel-ai-gateway && sudo venv/bin/python3 -m sentinel_ai_gateway --check-config
```

Vypíše `configuration OK` s počtem backendů a adresou (návratový kód 0), nebo první chybu (návratový kód 78). Jen čte soubor, jiný ověří `--config <soubor>`. Backendy nevolá; od 2026.12.023 je navíc vypíše s označením `local` nebo `external` a k nim trasy.

`--probe` (2026.12.022) udělá totéž a pak se jednou zeptá každého backendu: dostupný, klíč přijat, modely vypsány; když některý selže, kód 1.

```bash
cd /opt/sentinel-ai-gateway && sudo venv/bin/python3 -m sentinel_ai_gateway --probe
```

Volitelná nastavení téže verze: `audit_log: true` zapíše do žurnálu jeden řádek za každé volání backendu (nikdy text); `max_queue` a `queue_timeout` u backendu omezí, kolik požadavků na něj smí čekat a jak dlouho (0 = bez meze), nad ně se zkusí další backend, jinak je odpověď `503` s `Retry-After`.

## Koncové body

| Koncový bod | Přihlášení | |
|---|---|---|
| `POST /v1/chat/completions` | klíč | OpenAI chat API, umí `stream: true` |
| `POST /v1/embeddings` | klíč | jen backendy s `embeddings: true` |
| `GET /v1/models` | klíč | modely všech backendů |
| `GET /status` | klíč | stav každého backendu: dostupnost, běžící a čekající dotazy, průměrná doba, doba do prvního tokenu, čekání ve frontě, tokeny (i ze streamu), požadavky podle klienta, poslední sonda, poslední chyba |
| `GET /metrics` | klíč | metriky pro Prometheus |
| `GET /health` | žádné | `200`, dokud je aspoň jeden backend dostupný, jinak `503` |

Na adrese mimo loopback musí mít klíč aspoň 16 znaků (`openssl rand -hex 24`), jinak brána nenaběhne. „Klíč“ platí jen při nastaveném `api_keys`; na loopbacku bez klíčů jsou koncové body otevřené místním procesům. Okno **AI** v Sentinelu ukazuje `/status` v záložce Přehled.

## Řešení problémů

| Příznak | Příčina a řešení |
|---|---|
| `/health` vrací `503` | všechny backendy jsou po selháních vyřazené — `GET /status` ukáže `last_error` každého |
| odpovídá druhý backend | první selhává: `last_error` v `/status`, `journalctl -u sentinel-ai-gateway` |
| služba nenaběhne | `--check-config` (z `/opt/sentinel-ai-gateway`) řekne chybu — chybí `backends`, neznámý backend nebo trasa v `routes`, síťová adresa bez `api_keys` nebo s klíčem kratším než 16 znaků |
| `400` s `model_not_in_route` | model patří backendu mimo trasu a zbyly jen externí: přidejte backend do trasy, nebo vlastnímu serveru `external: false` |
| Sentinel ukazuje „Brána neodpovídá“ | špatná `ai_gateway.url` nebo zastavená služba |
