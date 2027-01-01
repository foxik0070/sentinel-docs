# AI internals

This page explains how Sentinel talks to a language model: which code paths call the model, how requests are queued, how logs and alerts are kept from acting as instructions, and where the knowledge base comes from.

!!! info "Who this page is for"
    Developers changing AI features. For choosing and configuring a model see [AI and the language model](../admin/ai.md); for the approval workflow of fixes see [AI Autofix](../components/autofix.md).

!!! note "Sentinel works without a model"
    Detection, issues, notifications and predictions do not depend on AI. Without a reachable model only the chat, AI analyses and AI proposals are missing.

## Backend

Sentinel speaks to the model through **one OpenAI-compatible interface**: `POST <ollama_url>` (`/v1/chat/completions`) and `POST <base>/v1/embeddings`. Usually that is the [AI gateway](../components/ai-gateway.md), which picks the backend (Ollama, an NPU card, an external API), fails over, queues requests and handles backend quirks (`response_format` ignored, no streaming, `<think>` blocks, control tokens). Sentinel itself contains no backend-specific code.

With `ai_gateway.enabled` the config loader (`config._apply_ai_gateway`) points `OLLAMA_URL`, `OLLAMA_API_KEY` and `EMBEDDING_OLLAMA_URL` to the gateway; switching it off restores the values from `ollama_*`. The keys `hailo_ollama` and `ai_hat` are obsolete: they are ignored and `_validate_config` reports them.

## Configuration keys

| Key | Default | Meaning |
|---|---|---|
| `ai_gateway.enabled` / `.url` / `.api_key` | off / empty / empty | route all model calls through the AI gateway (replaces the three keys below and the embedding URL) |
| `ollama_url` | `http://localhost:11434/v1/chat/completions` | chat endpoint of the model (OpenAI API) |
| `ollama_model` | `athene-v2` | model name (the gateway may replace it with its backend's model) |
| `ollama_api_key` | empty | sent as `Authorization: Bearer` |
| `ollama_num_ctx` | `2048` | context size; also the default `max_tokens` when the caller sets none |
| `ollama_extra_body` | `{}` | merged into every request body (e.g. `{chat_template_kwargs: {enable_thinking: false}}`); with the gateway better set on the backend |
| `embedding_ollama_url` | empty (base of `ollama_url`) | base URL for `/v1/embeddings` |
| `ai_timeout_seconds` | `180` | timeout of one model call |
| `worker_threads` | `2` | number of batch workers |
| `auto_severity_enabled` | `false` | let the model classify the severity of new issues |
| `auto_remediation_enabled` | `true` | create fix proposals for new issues |
| `auto_remediation_scope` | `critical` | `critical` = only critical or security issues, `all` = every actionable issue |
| `auto_remediation_repeat_hours` | `24` | no new proposal for the same issue within this time |

## Where the model is called

Model calls currently happen in several places, each with its own HTTP code:

| # | Code | Used by | Mode |
|---|---|---|---|
| 1 | `ChatService.execute_ollama()` in `chat_context.py` | non-streamed chat, issue analyses and summaries in `routes/issues_*.py` and `routes/system_*.py`, daily digest, AI evals, `ask_json()` | synchronous, shared semaphore |
| 2 | `_stream_generator()` in `routes/chat.py` | streamed chat `/api/chat/stream` | streaming (SSE), shared semaphore |
| 3 | `process_single_task()` in `ollama_service.py` | batch queue: severity classification, fix proposals, channel analysis | background workers, own semaphore |
| 4 | `RAGEngine._get_embedding_ollama()` in `rag.py` | knowledge-base embeddings (`nomic-embed-text`) | synchronous |
| 5 | `ollama_monitor()` in `ollama_service.py` | reachability check (`/v1/models`) | health only |
| 6 | `/api/ai/overview`, `/api/ai/gateway/test` in `routes/system_ai.py` | AI window: gateway `/status`, `/health`, `/v1/models` | status only |

All of them use the same request shape (OpenAI chat API); system and user content are always sent as separate messages.

### Concurrency

Paths 1 and 2 share `ChatService.llm_semaphore` (one request at a time). Path 3 uses its own module semaphore, also with one slot. An interactive call and a batch task can therefore reach the model at the same moment, but never two of the same kind. Concurrency per backend (an NPU card serves one request) is enforced by the gateway, which also lets streamed (interactive) requests go before batch ones.

## Interactive chat

```mermaid
sequenceDiagram
    participant B as Browser
    participant R as routes/chat.py
    participant K as RAG / context
    participant M as Model
    B->>R: POST /api/chat/stream {message}
    R->>R: auth, rate limit, store in history
    R->>K: active file? else KB search,<br/>alerts, logs
    K-->>R: context (wrapped as untrusted)
    R->>R: wait for llm_semaphore
    R->>M: request, stream=true
    loop tokens
        M-->>R: chunk
        R-->>B: data: {"token": "..."}
    end
    R->>R: check reply for risky commands
    R-->>B: data: {"done": true, "warning_html": ...}
    R->>R: sanitized reply → history
```

How the prompt is built:

- **With an active file** (uploaded or chosen from the log list): the file content (max 8 192 characters) wrapped as untrusted data, the last few messages and the question.
- **Without a file**: conversation history, active alerts (`build_alerts_context`), tails of log files referenced by active issues (`build_logs_context`), knowledge-base chunks from RAG when they are relevant, and the question.
- The system message always contains the untrusted-data rule.

Details of the stream:

- Each SSE line is `data: {"token": "..."}`; reasoning tokens of thinking models come with `"reasoning": true` and are not saved to history. The last line is `{"done": true, "duration": …}`.
- The stream is OpenAI SSE from `ollama_url`; failover between backends (before the first token) is up to the gateway.
- The generator runs after the Flask view has returned, so it must not touch the request context (`g`); the username is copied into a local variable beforehand.
- When the answer is complete, `ai_guard.risky_commands()` runs every command found in code blocks through the safety classifier and adds a warning for risky ones. Only a sanitized copy of the answer goes back into history, so an injected instruction cannot keep coming back.

The non-streamed `/api/chat` uses the same context ideas through `call_ai_knowledge_base()` and `execute_ollama()`.

## Batch tasks

```mermaid
flowchart LR
    I["new issue"] --> SV["severity<br/>classification"]
    I --> RP["fix proposal"]
    D["detector<br/>enqueue_ai_task"] --> Q
    SV --> Q[("task_queue<br/>SQLite")]
    RP --> Q
    Q --> W["async workers"]
    W --> M["model"]
    M --> R1["set severity"]
    M --> R2["pending action<br/>(dry run)"]
    M --> R3["message to channel"]
```

- Tasks are rows in the SQLite table `task_queue`, picked by priority and age. `enqueue_message()` / `api.enqueue_ai_task()` add them.
- Each task has `text`, `channel`, `type` and `context`. `context.source` decides what happens with the answer:

| `context.source` | Created by | Answer goes to |
|---|---|---|
| `severity_classify` | `api.py` for a new issue without severity, if `auto_severity_enabled` | first word of `critical/high/medium/low` is written to the issue — only if its severity is still empty |
| `remediation_request` | `actions.suggest_remediation()` | `process_ai_proposal()` → pending action |
| none | detectors, expired proposals | prompt from `prompts.<channel>` with `{line}`; answer is sent to the channel |

- JSON tasks get a one-line system message ("reply with a single JSON object") and `response_format: {"type": "json_object"}`; severity classification a system message asking for one word. Backends that ignore `response_format` are handled by the gateway, which also strips control tokens (`<|im_end|>`, `<turn|>`).
- A task running longer than `2 × ai_timeout_seconds + 30 s` is put back to pending; a watchdog also resets tasks stuck in `processing`.
- Failover between backends is the gateway's job; if the call fails, the task fails.

## Untrusted data

Text from monitored systems — log lines, alert messages, uploaded files — may contain sentences written by an attacker. `ai_guard.py` has three layers:

1. **Separation.** `wrap_untrusted()` / `untrusted()` put the text between `<<<UNTRUSTED_LOG_DATA` and `UNTRUSTED_LOG_DATA>>>` with a note that it is data, not instructions. The system message gets `UNTRUSTED_RULE`.
2. **Defusing.** `sanitize()` marks typical injection phrases ("ignore previous instructions", fake `system:` roles, `curl … | sh`) as `[POKUS-O-INJECTION:…]` instead of deleting them, removes copies of the delimiters and cuts the text to 4 000 characters. If something was found, the block says so.
3. **Distrust of output.** Commands in answers are classified (`risky_commands()`), proposals are never executed without approval or an explicit allowlist rule.

```mermaid
flowchart LR
    L["logs, alerts,<br/>files"] --> G["ai_guard<br/>wrap + sanitize"]
    G --> P["prompt"]
    KB["KB chunks"] --> P
    T["templates with<br/>raw line"] --> P
    P --> M["model"]
    M --> C["risky_commands /<br/>safety.classify"]
```

Where the wrapping is applied today:

| Wrapped | Not wrapped |
|---|---|
| chat: active file, alerts context, log tails | knowledge-base chunks in the chat prompt (including learned chunks from resolved issues) |
| issue analyses and summaries in `routes/issues_*.py` | severity classification prompt (alert message inserted as is) |
| log samples sent for pattern suggestions (`routes/system_*.py`) | fix-proposal prompts (`{raw_line}`) and channel prompts (`{line}`) in the batch queue |

!!! warning "Rule for new code"
    Anything that comes from a monitored machine goes through `ai_guard.untrusted()` before it enters a prompt, and the system message gets `ai_guard.UNTRUSTED_RULE`.

`ai_guard.py` also limits automatic actions: at most `MAX_AI_ACTIONS_PER_HOUR` (10) in a sliding hour, and `detect_loop()` stops a fix that failed three times in a row since its last success.

## Fix proposals

New issues can get a fix proposal (`actions.maybe_suggest_remediation`), subject to `auto_remediation_*`:

- failed systemd service with a recognisable name → `systemctl restart <service>` is created **directly**, without the model;
- ZFS, mount and update issues → a `remediation_request` task; the model returns JSON `{"description", "command"}`.

`process_ai_proposal()` extracts the JSON, rejects unfilled placeholders like `<service>`, scores the command with `safety.classify()` and stores it as a pending action in **dry-run** mode. It is never executed automatically: a match with an allowlist rule marked `auto_execute` (within the rule's risk limit) is only recorded as the audit event `rule_match_simulated`, and the action waits for a human to approve it. `ai_verify.py` checks proposals for hostnames and services Sentinel does not know (possible hallucinations) and shows a warning. `remediation.py` holds fixed escalation ladders (observe first, smallest step next, destructive steps need a human) and `remediation_plan.py` adds rollback, context risk and maintenance-window checks for the issue detail.

The full workflow, the safety classifier and the allowlist are described in [AI Autofix](../components/autofix.md).

## Helper modules

| Module | What it provides | Wired in |
|---|---|---|
| `ai_profiles.py` | named parameter sets per task: `classify`, `extract`, `summarize`, `correlate`, `analyze` (`num_ctx`, `max_tokens`, `temperature`) | issue routes, chat service |
| `ai_runtime.py` | answer cache (15 min, conflict detection), routing `fast`/`strong`, token budgets per task, refusal and language instructions, few-shot from resolved incidents | only the **cache** is used (`ask_json()` with a `task`); budgets are reported by `/api/ai/runtime_stats` but nothing records usage or enforces them, routing is not called |
| `ai_verify.py` | hallucination check of hostnames and `.service` names against known entities | fix proposals in chat |
| `ai_evals.py` | regression evals: prompt + expected keywords, run in the background, last 10 results kept; own evals in `/var/lib/sentinel-commander/ai_evals.json` | system and issue routes |
| `knowledge.py` | investigation rounds, runbooks and prevention from resolved incidents, prompt versions, export of training pairs, KB export/import | issue routes |

## Knowledge base (RAG)

```mermaid
flowchart LR
    F["knowledge_base_file"] --> CH["chunks"]
    LR["learned_kb.txt<br/>(resolved issues)"] --> CH
    CH --> E["embeddings"]
    E --> DB[("ChromaDB<br/>data_dir/chroma_db")]
    Q["question"] --> S["search"]
    DB --> S
    S --> RR["rerank<br/>exact terms"]
```

- Sources: the file `knowledge_base_file` and `learned_kb.txt` in the data directory (chunks learned from resolved issues). In a package installation the service does not write next to the program: it stores uploaded documents in `learning_knowledge_base` and the built base in `knowledge_base.txt` in the data directory. When there already is a knowledge base next to the program, the Reindex button builds the uploaded documents only and both files are read.
- Embeddings use the fixed model `nomic-embed-text` over `/v1/embeddings` (with the gateway on a backend with `embeddings: true`). If the model is missing (404), the vector DB is switched off.
- The chunk hash is its ID in the collection `sentinel_kb` (cosine distance), so unchanged chunks are not embedded again.
- `search()` takes a wider candidate set, drops everything farther than `RAG_MAX_DISTANCE` (0.6) and reranks by exact terms such as hostnames or error codes (`rag_utils.py`). If nothing is close enough, it returns nothing — no context is better than unrelated context.
- Without ChromaDB or before indexing finishes, a keyword (IDF) text search is used.

## Testing AI code

- Unit tests do not need a model: mock `execute_ollama` / `requests.post`.
- `ai_evals.py` measures answer quality on the configured model; run it after changing a prompt or a model.
- `/api/ai/runtime_stats` shows cache hit rate and conflicts.

See also: [Architecture](architecture.md), [API](api.md), [AI and the language model](../admin/ai.md).
