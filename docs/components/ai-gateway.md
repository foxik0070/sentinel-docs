# AI Gateway

![ai-gateway](../assets/visuals/ai-gateway.png)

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
5. When the backend does not answer (connection error, HTTP 5xx, timeout), it tries the next one. A backend that fails `fail_threshold` times in a row is skipped for `cooldown_seconds`. A request error (HTTP 4xx) is returned to the client as it is.
6. It cleans the answer (`<think>` blocks, control tokens) and returns it; the header `X-Sentinel-Backend` names the backend that answered.

A streamed request can fail over only before the first token. A backend with `no_stream: true` receives an ordinary request and the gateway returns the answer as a stream of one chunk.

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

Then switch Sentinel to it — in the UI **AI → Backend** (superadmin), or in `config.yaml`:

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
| `api_key` | key of the backend (stays only on the gateway) |
| `max_concurrency`, `timeout` | parallel requests, seconds per request |
| `embeddings` | the backend serves `/v1/embeddings` |
| `extra_body` | extra fields added to every request |
| `no_response_format`, `no_stream` | backend quirks (see above) |
| `strip_think`, `strip_control_tokens` | answer cleaning, on by default (an unfinished `<think>` cut off by the token limit is removed too) |
| `max_tokens_default` | used when the client sends no `max_tokens` (`0` = none). Without a limit a CPU model can generate without end |
| `max_tokens_cap` | the largest value passed on; bigger requests are clamped (`0` = none) |
| `stream_usage` | ask streaming backends for token usage so streamed answers are counted (default on); a backend that rejects it is asked again without it |

A named key (`{name, key}`) shows up as the `client` in `/status` and in `/metrics`, so you can tell which tool uses the gateway. The gateway also asks every backend `GET <url>/models` every `health_probe_seconds`: a dead backend leaves rotation before a request finds out, and a good answer ends its cooldown at once.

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
| the service does not start | `--check-config` (from `/opt/sentinel-ai-gateway`) names the error — missing `backends`, unknown backend in `routes`, network address without `api_keys` or with a key shorter than 16 characters |
| Sentinel shows "Gateway is not responding" | wrong `ai_gateway.url` or the service is stopped |
