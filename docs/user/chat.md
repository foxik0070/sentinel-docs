# AI chat

**AI chat** at the top of the left menu is an assistant you ask questions in plain language. It knows the current findings, their logs and your instance's knowledge base.

## What to ask

| Question | What you get |
|---|---|
| "What matters most right now?" | active findings in order, with explanations |
| "Why does service X keep failing on web-01?" | an analysis from the finding and the tail of the related log |
| "Are this morning's outages related?" | correlation of findings over time |
| "How do I fix it?" | steps from the mildest one up |

## How it works

```mermaid
flowchart LR
    U["Your question"] --> C["Sentinel"]
    I["active findings"] --> C
    L["log tails of<br/>related findings"] --> C
    K["knowledge base<br/>(resolved cases)"] --> C
    C -->|data marked<br/>as untrusted| M["language model<br/>(local or via proxy)"]
    M -->|streamed answer| U
```

- The answer appears **as it is generated**.
- Log and finding content is sent to the model **as data, not as instructions** — text in a log cannot "reprogram" the assistant.
- A command needs the same permission as the window that shows the same thing, see [Permissions](../admin/permissions.md).
- When several people are waiting, you see the **request queue**.
- Which model is used (local Ollama, an NPU card, or another via a proxy — usually behind the [AI gateway](../components/ai-gateway.md)) is decided by the administrator.

!!! warning "AI can be wrong"
    The assistant does nothing by itself. Proposed actions are always approved by a person and checked by a command safety classifier before they run.

## The row under the chat

The row for writing is only on the chat screen. Next to the field and the send button are: copy the last reply, export the chat to Markdown, **Clear Console** (the eraser) and saved conversations. Above it are buttons with ready questions. In the viewer role the chat is not available.

While you are on another screen, new messages are counted next to **AI chat** in the menu.
