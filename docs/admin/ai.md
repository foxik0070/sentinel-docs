# AI and the language model

Sentinel uses a language model for chat, finding explanations, analysis with logs, digests and fix proposals. **Sentinel works without a model** — findings, notifications and predictions do not depend on AI; only chat and AI analyses are missing.

## One interface

Sentinel talks to the model through **one OpenAI-compatible interface**: `/v1/chat/completions` for chat and analyses, `/v1/embeddings` for the knowledge base (model `nomic-embed-text`). The recommended setup is the [AI gateway](../components/ai-gateway.md) in front of the models:

```mermaid
flowchart LR
    S["Sentinel"] -->|OpenAI API| G["sentinel-ai-gateway"]
    G --> A["Ollama<br/>(CPU / GPU)"]
    G --> B["hailo-ollama<br/>(NPU card)"]
    G --> C["proxy (LiteLLM)<br/>or another provider"]
    S --> K["knowledge base<br/>(ChromaDB)"]
```

The gateway picks the backend for each request, fails over to the next one when a backend is down, queues requests (an NPU card serves one at a time; chat goes before batch jobs) and handles backend quirks — an NPU backend that ignores `response_format` or cannot stream, `<think>` blocks of reasoning models, control tokens in the output.

| Option | When | Setting |
|---|---|---|
| **AI gateway** (recommended) | several backends, an NPU card, failover | `ai_gateway` |
| **Directly to one OpenAI-compatible API** | a single Ollama or proxy is enough | `ollama_url`, `ollama_model`, `ollama_api_key` |

!!! note "Hailo and AI HAT+"
    Sentinel no longer calls hailo-ollama directly. The sections `hailo_ollama` and `ai_hat` are ignored and `--check-config` reports them as obsolete. Add the NPU card as a backend of the gateway (`type: ollama`, `no_response_format: true`, `no_stream: true`).

## Settings

```yaml
# Recommended: AI gateway — all model calls (chat, analyses, embeddings) go through it
ai_gateway:
  enabled: true
  url: http://127.0.0.1:5057
  # api_key: <key>             # when the gateway listens on the network

# Without the gateway: directly to one OpenAI-compatible API
ollama_url: http://localhost:11434/v1/chat/completions
ollama_model: llama3.2
ollama_num_ctx: 4096            # context length; also the default cap on answer length
# ollama_api_key: <key>
# "Thinking" models: turn off <think> blocks (with the gateway set it on the backend instead)
# ollama_extra_body: {chat_template_kwargs: {enable_thinking: false}}

# Separate address for embeddings; empty = base of ollama_url
embedding_ollama_url: ""
```

With `ai_gateway` enabled, the gateway replaces `ollama_url`, `ollama_api_key` and the embedding address; the other keys stay in the file and apply again when the gateway is switched off. The backends themselves (models, keys, order) are configured in the gateway, see [AI gateway](../components/ai-gateway.md).

## The AI window

The **AI** button in the top bar opens one window with everything about AI (it replaces the former queue and knowledge-base badges; the number of waiting requests is shown on the button):

| Tab | What it shows |
|---|---|
| **Overview** | mode (gateway / direct), the gateway's backends — availability, running and queued requests, average time, errors, last error — the route order and AI behaviour (automatic severity, fix proposals) |
| **Backend** | turning the gateway on, its address and key (write-only: an empty field keeps the saved key), a connection test with the list of models; the direct model settings |
| **Queue** | AI requests waiting and running, worker count |
| **Knowledge base** | mode, documents, indexed files, re-index |

The overview is for admins, changing the gateway only for a superadmin. Saving writes the `ai_gateway` section into `config.yaml`.

## AI safety

- In the chat and in finding analysis, logs, alerts and uploaded files are sent to the model **marked as untrusted data**, so text in a log cannot change the instructions. Some internal tasks (severity classification, fix proposals) and knowledge-base excerpts are not marked this way yet.
- The model **runs nothing**. Proposed commands pass a safety classifier and are approved by a person.
- By default AI fix proposals are created only for critical and security findings (`auto_remediation_scope: critical`), at most once per 24 h for the same finding.

## Knowledge base

Resolved cases and documents are stored in ChromaDB (`<data_dir>/chroma_db`). The chat draws similar earlier cases from it. Embeddings use the model `nomic-embed-text` over `/v1/embeddings` — with the gateway on a backend marked `embeddings: true`. Without an embedding model the base stays empty; the rest of AI works.

!!! tip "Check"
    Open **AI → Backend → Test**: it shows whether the gateway answers and which models it offers. Then type "What matters most right now?" in the **Chat** tab. Connection errors are in `journalctl -u sentinel-commander` (and `journalctl -u sentinel-ai-gateway`).
