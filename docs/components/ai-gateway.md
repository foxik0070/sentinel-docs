# AI Gateway

![ai-gateway](../assets/visuals/ai-gateway.webp)

**sentinel-ai-gateway** is one OpenAI-compatible endpoint in front of several language-model backends. Sentinel sends all its model calls to it — chat, analyses and knowledge-base embeddings — and the gateway decides which backend answers.

## What it is for

- You have more than one model: a small one on an NPU card, a larger one on the CPU or a proxy elsewhere, and you want the fast one first and the others as a fallback.
- An NPU card serves one request at a time — the gateway queues requests and lets interactive chat go before batch jobs.
- Backends differ: some ignore `response_format`, some cannot stream, reasoning models put `<think>` blocks into the answer. The gateway handles this in one place, so Sentinel does not have to.

## How it works

```mermaid
flowchart LR
    S["Sentinel"] -->|"/v1/chat/completions<br/>/v1/embeddings"| G["sentinel-ai-gateway<br/>127.0.0.1:5057"]
    G -->|1st| H["NPU backend"]
    G -->|2nd| C["Ollama on CPU"]
    G -->|embeddings| C
    G -.->|optional| X["external API (key)"]
```

1. A request arrives (`X-Priority: interactive` or `batch`; without the header a streamed request is interactive and the rest is batch).
2. The gateway takes the backends in the order of the route for that kind (`chat`, `batch`, `embeddings`).
3. It waits for a free slot of the backend (`max_concurrency`); interactive requests go first.
4. It adjusts the request for the backend (model, extra fields, a JSON instruction instead of `response_format` …) and sends it.
5. When the backend does not answer (connection error, HTTP 5xx, timeout) or refuses for a reason of its own (HTTP 401, 403, 404, 408, 429: a wrong key, a missing model, a quota), it tries the next one. A backend that fails `fail_threshold` times in a row is skipped for `cooldown_seconds`; 403 and 404 do not count; with several clients, failures caused by one client keep the backend away from that client only. Other 4xx errors are returned to the client as they are.
6. It cleans the answer (`<think>` blocks, control tokens) and returns it; the header `X-Sentinel-Backend` names the backend that answered.

A streamed request can fail over only before the first piece of the answer. When a backend breaks off later, the stream ends with an `error` event and without `[DONE]`. A backend with `no_stream: true` receives an ordinary request and the gateway returns the answer as a stream of one chunk.

## Installation

The package needs Python 3.11 or newer (on RHEL 8/9 `python3.11` or `python3.12`; Ubuntu 22.04 is not supported).

The repository with packages is set up once per machine — see [Installation](../admin/installation.md). Then:

```bash
sudo apt install sentinel-ai-gateway        # or: sudo dnf install sentinel-ai-gateway
sudoedit /etc/sentinel/ai-gateway.yaml      # created from the example on first install (0600)
cd /opt/sentinel-ai-gateway && sudo venv/bin/python3 -m sentinel_ai_gateway --check-config
sudo systemctl enable --now sentinel-ai-gateway
curl -s http://127.0.0.1:5057/health
```

!!! note "Run the check from the installation directory"
    `--check-config` has to run from `/opt/sentinel-ai-gateway` (the service has it as its working directory); from elsewhere Python does not find the module.

Then switch Sentinel to it — in the UI **Status → AI and knowledge base → Backend** (superadmin), or in `config.yaml`:

```yaml
ai_gateway:
  enabled: true
  url: http://127.0.0.1:5057
```

## Configuration

`/etc/sentinel/ai-gateway.yaml`:

```yaml
host: 127.0.0.1          # a non-loopback address requires api_keys
port: 5057
api_keys: []             # clients send Authorization: Bearer <key>; an entry may be {name: sentinel, key: "<key>"}
max_body_bytes: 4194304  # largest request body (0 = no limit), a bigger one gets 413
health_probe_seconds: 30 # probe every backend with GET <url>/models (0 = never)
max_concurrent_per_key: 8 # requests one key may have running at once (0 = no limit), over it 429

backends:                # the order is the default fallback order
  - name: npu
    type: ollama
    url: http://localhost:8000/v1
    model: <model>
    max_concurrency: 1           # an NPU card serves one request
    timeout: 300
    max_tokens_cap: 2048         # never generate more than this, whatever the client asks
    no_response_format: true     # ignores response_format → JSON instruction instead
    no_stream: true              # cannot stream → answer as one chunk
  - name: cpu
    type: ollama
    url: http://localhost:11434/v1
    model: llama3.2
    max_concurrency: 2
    embeddings: true             # nomic-embed-text for the knowledge base
  # - name: external
  #   type: openai
  #   url: https://llm.example.com/v1
  #   model: <model>
  #   api_key: "<key>"
  #   external: true             # default: by the address
  #   extra_body: {chat_template_kwargs: {enable_thinking: false}}

routes:                  # optional order per request kind
  chat: [npu, cpu]
  batch: [cpu, npu]
  embeddings: [cpu]

fail_threshold: 3
cooldown_seconds: 60
```

| Backend key | Meaning |
|---|---|
| `name`, `url`, `model` | name, OpenAI-compatible base URL (`…/v1`), default model |
| `models` | other model names the backend accepts; an unknown requested model is replaced with `model` |
| `external` | `true` = another provider, `false` = your own server; default by the address, see [External backends](#external-backends) |
| `api_key` | key of the backend (stays only on the gateway) |
| `max_concurrency`, `timeout` | parallel requests, seconds per request |
| `embeddings` | the backend serves `/v1/embeddings` |
| `extra_body` | extra fields added to every request |
| `no_response_format`, `no_stream` | backend quirks (see above) |
| `strip_think`, `strip_control_tokens` | answer cleaning, on by default (an unfinished `<think>` cut off by the token limit is removed too) |
| `max_tokens_default` | used when the client sends no `max_tokens` (`0` = none). Without a limit a CPU model can generate without end |
| `max_tokens_cap` | the largest value passed on; bigger requests are clamped (`0` = none) |
| `stream_usage` | ask streaming backends for token usage so streamed answers are counted (default on); a backend that rejects it is asked again without it |
| `total_timeout` | seconds for one whole answer, however slowly it arrives (default 1800, `0` = no limit); waiting in the queue does not count |
| `allowed_params` | when not empty, only these parameters of a client are passed on, besides `model`, `messages`, `input`, `stream`, `stream_options` and the two `max_tokens` fields |
| `allow_http` | an `external` backend must use `https` and needs a `model`; `true` allows plain `http` |

A named key (`{name, key}`) shows up as the `client` in `/status` and in `/metrics`, so you can tell which tool uses the gateway. The gateway also asks every backend `GET <url>/models` every `health_probe_seconds`: a dead backend leaves rotation before a request finds out, and a good answer ends at once a cooldown caused by a failed connection, not one caused by requests that timed out or were refused.

### Rights of a key

A key in the form `{name, key}` may be limited; without these settings it may do everything:

| Setting of a key | Meaning |
|---|---|
| `allow_external: false` | its requests are never sent to an `external` backend |
| `routes: [chat, batch, embeddings]` | the kinds of requests it may send |
| `admin: false` | no `/status`, no `/metrics` |
| `interactive: false` | its requests never go ahead of batch jobs in a queue (2026.12.023) |

More than 10 wrong keys a minute from one address get `429`. A mistyped or unknown setting and a value of the wrong type stop the start with exit code 78; run `--check-config` before an upgrade.

### Keys as hashes, and a gateway without keys

From 2026.12.023 the file does not have to hold a client key: give its SHA-256 instead, `{name: sentinel, sha256: "<64 hex characters>"}`. `--new-key` prints a new key with such a line; the key itself goes to the client and is shown only then.

```bash
cd /opt/sentinel-ai-gateway && sudo venv/bin/python3 -m sentinel_ai_gateway --new-key
```

Without `api_keys` a request whose `Host` is a domain name with a dot is refused (protection against DNS rebinding); `localhost`, IP addresses and single-word names pass. A client or reverse proxy that reaches a gateway without keys under a full domain name needs a key after the upgrade. `/health` tells the version only to a request with a key.

### External backends

A backend at another provider must not get requests meant for your own models. The key `external` marks it:

- **Not set:** the address decides. A public IP address or a full domain name is external. The loopback, a private address, a name without a dot and names ending in `.local`, `.lan`, `.internal`, `.localdomain`, `.localhost` or `.home.arpa` are not.
- **`external: false`** — your own server that has a full domain name. Without it the gateway treats that server as foreign.
- **`external: true`** — a foreign service behind a local address, for example a proxy.

When a request names a model that one of the backends serves (`model` or `models`), an external backend that does not serve it is left out, also as a fallback. When nothing else is in the route, the request ends with `400` (`model_not_in_route`).

!!! warning "A request without a known model may still go out"
    With no model name, or one no backend knows, the whole route is used, external backends included. If no text may leave your network, keep external backends out of the routes.

### Checking the configuration

Run `--check-config` after every change and **before an upgrade to 2026.12.020**: that version refuses to start with an unknown name in `routes` (such as `Chat` or `embedding`), which older ones ignored.

```bash
cd /opt/sentinel-ai-gateway && sudo venv/bin/python3 -m sentinel_ai_gateway --check-config
```

It prints `configuration OK` with the number of backends and the address (exit code 0), or the first error (exit code 78). It only reads the file, `--config <file>` checks another one. It does not call the backends; from 2026.12.023 it also lists them, with `local` or `external`, and the routes.

`--probe` (2026.12.022) does the same and then asks every backend once: reachable, key accepted, models listed; exit code 1 when one fails.

```bash
cd /opt/sentinel-ai-gateway && sudo venv/bin/python3 -m sentinel_ai_gateway --probe
```

Optional settings of the same version: `audit_log: true` writes one journal line for every call of a backend (never the text); `max_queue` and `queue_timeout` of a backend limit how many requests may wait for it and how long (0 = no limit), over them the next backend is tried, or the answer is `503` with `Retry-After`.

## Endpoints

| Endpoint | Auth | |
|---|---|---|
| `POST /v1/chat/completions` | key | OpenAI chat API, `stream: true` supported |
| `POST /v1/embeddings` | key | only backends with `embeddings: true` |
| `GET /v1/models` | key | models of all backends |
| `GET /status` | key | state of each backend: availability, running and queued requests, average time, time to the first token, queue wait, tokens (streams included), requests per client, last probe, last error |
| `GET /metrics` | key | Prometheus metrics |
| `GET /health` | none | `200` while at least one backend is available, otherwise `503` |

On a non-loopback address a key must have at least 16 characters (`openssl rand -hex 24`), otherwise the gateway does not start. "Key" applies only when `api_keys` is set; on the loopback without keys all endpoints are open to local processes. Sentinel's **AI** window shows `/status` in the Overview tab.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `/health` returns `503` | all backends are skipped after failures — `GET /status` shows `last_error` of each |
| answers come from the second backend | the first one fails: `last_error` in `/status`, `journalctl -u sentinel-ai-gateway` |
| the service does not start | `--check-config` (from `/opt/sentinel-ai-gateway`) names the error — missing `backends`, unknown backend or route in `routes`, network address without `api_keys` or with a key shorter than 16 characters |
| `400` with `model_not_in_route` | the model belongs to a backend outside the route and only external ones are left: add the backend to the route, or `external: false` to your own server |
| Sentinel shows "Gateway is not responding" | wrong `ai_gateway.url` or the service is stopped |
