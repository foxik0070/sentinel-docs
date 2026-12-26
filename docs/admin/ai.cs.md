# AI a jazykový model

Sentinel používá jazykový model pro chat, vysvětlení nálezů, analýzu s logy, souhrny a návrhy oprav. **Sentinel funguje i bez modelu** — nálezy, upozornění a predikce na AI nezávisí; chybí jen chat a AI analýzy.

## Jedno rozhraní

Sentinel mluví s modelem **jediným rozhraním kompatibilním s OpenAI**: `/v1/chat/completions` pro chat a analýzy, `/v1/embeddings` pro znalostní bázi (model `nomic-embed-text`). Doporučené zapojení je [AI brána](../components/ai-gateway.md) před modely:

```mermaid
flowchart LR
    S["Sentinel"] -->|OpenAI API| G["sentinel-ai-gateway"]
    G --> A["Ollama<br/>(CPU / GPU)"]
    G --> B["hailo-ollama<br/>(NPU karta)"]
    G --> C["proxy (LiteLLM)<br/>nebo jiný poskytovatel"]
    S --> K["znalostní báze<br/>(ChromaDB)"]
```

Brána pro každý dotaz vybere backend, při výpadku přepne na další, řadí dotazy do fronty (NPU karta obslouží jeden najednou; chat má přednost před dávkovými úlohami) a řeší zvláštnosti backendů — NPU backend, který ignoruje `response_format` nebo neumí stream, bloky `<think>` přemýšlejících modelů, řídicí tokeny v odpovědi.

| Možnost | Kdy | Nastavení |
|---|---|---|
| **AI brána** (doporučeno) | víc backendů, NPU karta, záložní cesta | `ai_gateway` |
| **Přímo na jedno OpenAI API** | stačí jedna Ollama nebo proxy | `ollama_url`, `ollama_model`, `ollama_api_key` |

!!! note "Hailo a AI HAT+"
    Sentinel už hailo-ollamu nevolá napřímo. Sekce `hailo_ollama` a `ai_hat` se ignorují a `--check-config` je ohlásí jako zastaralé. NPU kartu přidejte jako backend brány (`type: ollama`, `no_response_format: true`, `no_stream: true`).

## Nastavení

```yaml
# Doporučeno: AI brána — všechna volání modelu (chat, analýzy, embeddingy) jdou přes ni
ai_gateway:
  enabled: true
  url: http://127.0.0.1:5057
  # api_key: <klíč>            # když brána poslouchá ze sítě

# Bez brány: přímo na jedno OpenAI API
ollama_url: http://localhost:11434/v1/chat/completions
ollama_model: llama3.2
ollama_num_ctx: 4096            # délka kontextu; zároveň výchozí strop délky odpovědi
# ollama_api_key: <klíč>
# Přemýšlející modely: vypnout bloky <think> (s bránou raději u backendu)
# ollama_extra_body: {chat_template_kwargs: {enable_thinking: false}}

# Zvláštní adresa pro embeddingy; prázdné = základ ollama_url
embedding_ollama_url: ""
```

Se zapnutou `ai_gateway` brána nahradí `ollama_url`, `ollama_api_key` i adresu embeddingů; ostatní klíče zůstávají v souboru a platí znovu po vypnutí brány. Samotné backendy (modely, klíče, pořadí) se nastavují v bráně, viz [AI brána](../components/ai-gateway.md).

## Okno AI

Tlačítko **AI** v horní liště otevře jedno okno se vším, co se týká AI (nahradilo dřívější odznaky fronty a znalostní báze; počet čekajících dotazů je vidět přímo na tlačítku):

| Záložka | Co ukazuje |
|---|---|
| **Přehled** | režim (brána / přímo), backendy brány — dostupnost, běžící a čekající dotazy, průměrná doba, chyby, poslední chyba — pořadí tras a chování AI (automatická závažnost, návrhy oprav) |
| **Backend** | zapnutí brány, její adresa a klíč (jen pro zápis: prázdné pole uložený klíč ponechá), test spojení se seznamem modelů; přímé nastavení modelu |
| **Fronta** | čekající a běžící AI dotazy, počet workerů |
| **Znalostní báze** | režim, dokumenty, indexované soubory, přeindexování |

Přehled vidí správci, bránu mění jen superadmin. Uložení zapíše sekci `ai_gateway` do `config.yaml`.

## Bezpečnost AI

- V chatu a v analýze nálezu se logy, alerty a nahrané soubory posílají modelu **označené jako nedůvěryhodná data**, aby text v logu nemohl změnit pokyny. Některé vnitřní úlohy (klasifikace závažnosti, návrhy oprav) a úryvky ze znalostní báze takto označené zatím nejsou.
- Model **nic nespouští**. Navržené příkazy projdou bezpečnostním klasifikátorem a schvaluje je člověk.
- Ve výchozím stavu vznikají AI návrhy oprav jen u kritických a bezpečnostních nálezů (`auto_remediation_scope: critical`), u téhož nálezu nejvýš jednou za 24 h.

## Znalostní báze

Vyřešené případy a dokumenty se ukládají do ChromaDB (`<data_dir>/chroma_db`). Chat z ní bere podobné dřívější případy. Embeddingy používají model `nomic-embed-text` přes `/v1/embeddings` — s bránou na backendu označeném `embeddings: true`. Bez embedding modelu zůstane báze prázdná, zbytek AI funguje.

!!! tip "Kontrola"
    Otevřete **AI → Backend → Otestovat**: ukáže, jestli brána odpovídá a jaké modely nabízí. Pak v záložce **Chat** napište „Co je teď nejdůležitější?“. Chyby spojení najdete v `journalctl -u sentinel-commander` (a `journalctl -u sentinel-ai-gateway`).
