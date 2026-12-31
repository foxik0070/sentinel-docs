# AI uvnitř

Tato stránka vysvětluje, jak Sentinel komunikuje s jazykovým modelem: které části kódu model volají, jak se požadavky řadí do fronty, jak se brání tomu, aby se logy a alerty chovaly jako pokyny, a odkud se bere znalostní báze.

!!! info "Pro koho je stránka"
    Pro vývojáře, kteří mění AI funkce. Výběr a nastavení modelu popisuje [AI a jazykový model](../admin/ai.md), schvalování oprav [AI Autofix](../components/autofix.md).

!!! note "Sentinel funguje i bez modelu"
    Detekce, issues, upozornění ani predikce na AI nezávisí. Bez dostupného modelu chybí jen chat, AI analýzy a AI návrhy.

## Backend

Sentinel mluví s modelem **jediným rozhraním kompatibilním s OpenAI**: `POST <ollama_url>` (`/v1/chat/completions`) a `POST <základ>/v1/embeddings`. Obvykle je to [AI brána](../components/ai-gateway.md), která vybírá backend (Ollama, NPU karta, externí API), přepíná při výpadku, řadí dotazy do fronty a řeší zvláštnosti backendů (ignorovaný `response_format`, chybějící stream, bloky `<think>`, řídicí tokeny). Sentinel sám žádný kód pro konkrétní backend nemá.

Se zapnutou `ai_gateway.enabled` nastaví načítání configu (`config._apply_ai_gateway`) `OLLAMA_URL`, `OLLAMA_API_KEY` a `EMBEDDING_OLLAMA_URL` na bránu; po vypnutí platí znovu hodnoty z `ollama_*`. Klíče `hailo_ollama` a `ai_hat` jsou zastaralé: ignorují se a `_validate_config` je ohlásí.

## Klíče configu

| Klíč | Výchozí | Význam |
|---|---|---|
| `ai_gateway.enabled` / `.url` / `.api_key` | vypnuto / prázdné / prázdné | všechna volání modelu přes AI bránu (nahradí tři klíče níže i adresu embeddingů) |
| `ollama_url` | `http://localhost:11434/v1/chat/completions` | chat endpoint modelu (OpenAI API) |
| `ollama_model` | `athene-v2` | název modelu (brána ho může nahradit modelem svého backendu) |
| `ollama_api_key` | prázdný | posílá se jako `Authorization: Bearer` |
| `ollama_num_ctx` | `2048` | velikost kontextu; zároveň výchozí `max_tokens`, když ho volající nezadá |
| `ollama_extra_body` | `{}` | přimíchá se do těla každého požadavku (např. `{chat_template_kwargs: {enable_thinking: false}}`); s bránou raději u backendu |
| `embedding_ollama_url` | prázdný (základ `ollama_url`) | základní URL pro `/v1/embeddings` |
| `ai_timeout_seconds` | `180` | časový limit jednoho volání modelu |
| `worker_threads` | `2` | počet dávkových workerů |
| `auto_severity_enabled` | `false` | nechat model určit závažnost nových issues |
| `auto_remediation_enabled` | `true` | zakládat k novým issues návrhy oprav |
| `auto_remediation_scope` | `critical` | `critical` = jen kritická nebo bezpečnostní issues, `all` = každé řešitelné issue |
| `auto_remediation_repeat_hours` | `24` | během této doby žádný nový návrh pro totéž issue |

## Kde se model volá

Model se dnes volá z několika míst, každé s vlastním HTTP kódem:

| # | Kód | Kdo ho používá | Režim |
|---|---|---|---|
| 1 | `ChatService.execute_ollama()` v `chat_context.py` | nestreamovaný chat, analýzy a souhrny issues v `routes/issues_*.py` a `routes/system_*.py`, denní souhrn, AI evals, `ask_json()` | synchronně, sdílený semafor |
| 2 | `_stream_generator()` v `routes/chat.py` | streamovaný chat `/api/chat/stream` | streamování (SSE), sdílený semafor |
| 3 | `process_single_task()` v `ollama_service.py` | dávková fronta: klasifikace závažnosti, návrhy oprav, analýza pro kanál | workery na pozadí, vlastní semafor |
| 4 | `RAGEngine._get_embedding_ollama()` v `rag.py` | embeddingy znalostní báze (`nomic-embed-text`) | synchronně |
| 5 | `ollama_monitor()` v `ollama_service.py` | kontrola dostupnosti (`/v1/models`) | jen zdraví |
| 6 | `/api/ai/overview`, `/api/ai/gateway/test` v `routes/system_ai.py` | okno AI: `/status`, `/health`, `/v1/models` brány | jen stav |

Všechny používají stejný tvar požadavku (OpenAI chat API); systémový a uživatelský obsah jdou vždy jako samostatné zprávy.

### Souběh

Cesty 1 a 2 sdílejí `ChatService.llm_semaphore` (jeden požadavek najednou). Cesta 3 má vlastní semafor modulu, také s jedním místem. Interaktivní volání a dávková úloha se tedy k modelu mohou dostat ve stejnou chvíli, dvě stejného druhu nikdy. Souběžnost na backendu (NPU karta obslouží jeden dotaz) hlídá brána, která navíc pouští streamované (interaktivní) dotazy před dávkovými.

## Interaktivní chat

```mermaid
sequenceDiagram
    participant B as Prohlížeč
    participant R as routes/chat.py
    participant K as RAG / kontext
    participant M as Model
    B->>R: POST /api/chat/stream {message}
    R->>R: ověření, limit, uložit do historie
    R->>K: aktivní soubor? jinak KB,<br/>alerty, logy
    K-->>R: kontext (zabalený jako nedůvěryhodný)
    R->>R: čekat na llm_semaphore
    R->>M: požadavek, stream=true
    loop tokeny
        M-->>R: kus odpovědi
        R-->>B: data: {"token": "..."}
    end
    R->>R: hledat rizikové příkazy
    R-->>B: data: {"done": true, "warning_html": ...}
    R->>R: zneškodněná odpověď → historie
```

Jak se skládá prompt:

- **S aktivním souborem** (nahraným nebo vybraným ze seznamu logů): obsah souboru (nejvýš 8 192 znaků) zabalený jako nedůvěryhodná data, posledních pár zpráv a otázka.
- **Bez souboru**: historie konverzace, aktivní alerty (`build_alerts_context`), konce logů, na které odkazují aktivní issues (`build_logs_context`), úryvky znalostní báze z RAG, pokud souvisejí, a otázka.
- Systémová zpráva vždy obsahuje pravidlo o nedůvěryhodných datech.

Podrobnosti streamu:

- Každý řádek SSE je `data: {"token": "..."}`; tokeny uvažování u „přemýšlejících“ modelů přicházejí s `"reasoning": true` a do historie se neukládají. Poslední řádek je `{"done": true, "duration": …}`.
- Stream je OpenAI SSE z `ollama_url`; přepnutí mezi backendy (před prvním tokenem) řeší brána.
- Generátor běží až po návratu Flask view, takže nesmí sahat na kontext požadavku (`g`); jméno uživatele se předem zkopíruje do lokální proměnné.
- Po dokončení odpovědi pošle `ai_guard.risky_commands()` každý příkaz z bloků kódu přes bezpečnostní klasifikátor a k rizikovým přidá varování. Do historie jde jen zneškodněná kopie odpovědi, aby se podstrčený pokyn nevracel v dalších dotazech.

Nestreamovaný `/api/chat` používá stejné principy kontextu přes `call_ai_knowledge_base()` a `execute_ollama()`.

## Dávkové úlohy

```mermaid
flowchart LR
    I["nové issue"] --> SV["klasifikace<br/>závažnosti"]
    I --> RP["návrh opravy"]
    D["detektor<br/>enqueue_ai_task"] --> Q
    SV --> Q[("task_queue<br/>SQLite")]
    RP --> Q
    Q --> W["asynchronní workery"]
    W --> M["model"]
    M --> R1["nastavit závažnost"]
    M --> R2["čekající akce<br/>(dry run)"]
    M --> R3["zpráva do kanálu"]
```

- Úlohy jsou řádky SQLite tabulky `task_queue`, vybírají se podle priority a stáří. Přidávají je `enqueue_message()` / `api.enqueue_ai_task()`.
- Každá úloha má `text`, `channel`, `type` a `context`. `context.source` určuje, co se stane s odpovědí:

| `context.source` | Kdo ji zakládá | Kam jde odpověď |
|---|---|---|
| `severity_classify` | `api.py` pro nové issue bez závažnosti, je-li `auto_severity_enabled` | první slovo z `critical/high/medium/low` se zapíše k issue — jen když je jeho závažnost stále prázdná |
| `remediation_request` | `actions.suggest_remediation()` | `process_ai_proposal()` → čekající akce |
| žádný | detektory, propadlé návrhy | prompt z `prompts.<kanál>` s `{line}`; odpověď se pošle do kanálu |

- JSON úlohy dostanou jednořádkovou systémovou zprávu („odpověz jediným JSON objektem“) a `response_format: {"type": "json_object"}`; klasifikace závažnosti systémovou zprávu s požadavkem na jedno slovo. Backendy, které `response_format` ignorují, řeší brána; ta také odstraňuje řídicí tokeny (`<|im_end|>`, `<turn|>`).
- Úloha běžící déle než `2 × ai_timeout_seconds + 30 s` se vrátí do fronty; hlídač navíc vrací úlohy zaseknuté ve stavu `processing`.
- Přepínání mezi backendy je věc brány; když volání selže, úloha selže.

## Nedůvěryhodná data

Text ze sledovaných systémů — řádky logů, zprávy alertů, nahrané soubory — může obsahovat věty, které napsal útočník. `ai_guard.py` má tři vrstvy:

1. **Oddělení.** `wrap_untrusted()` / `untrusted()` vloží text mezi `<<<UNTRUSTED_LOG_DATA` a `UNTRUSTED_LOG_DATA>>>` s poznámkou, že jde o data, ne pokyny. Systémová zpráva dostane `UNTRUSTED_RULE`.
2. **Zneškodnění.** `sanitize()` typické injection fráze („ignore previous instructions“, falešné role `system:`, `curl … | sh`) neodstraní, ale označí jako `[POKUS-O-INJECTION:…]`, odstraní kopie oddělovačů a zkrátí text na 4 000 znaků. Pokud něco našla, blok to uvede.
3. **Nedůvěra k výstupu.** Příkazy v odpovědích se klasifikují (`risky_commands()`), návrhy se nikdy nespustí bez schválení nebo výslovného pravidla v allowlistu.

```mermaid
flowchart LR
    L["logy, alerty,<br/>soubory"] --> G["ai_guard<br/>zabalit + zneškodnit"]
    G --> P["prompt"]
    KB["úryvky KB"] --> P
    T["šablony se<br/>surovým řádkem"] --> P
    P --> M["model"]
    M --> C["risky_commands /<br/>safety.classify"]
```

Kde se dnes balí:

| Zabaleno | Nezabaleno |
|---|---|
| chat: aktivní soubor, kontext alertů, konce logů | úryvky znalostní báze v promptu chatu (včetně naučených z vyřešených issues) |
| analýzy a souhrny issues v `routes/issues_*.py` | prompt klasifikace závažnosti (zpráva alertu se vkládá tak, jak je) |
| vzorky logů pro návrh vzorů (`routes/system_*.py`) | prompty návrhů oprav (`{raw_line}`) a kanálů (`{line}`) v dávkové frontě |

!!! warning "Pravidlo pro nový kód"
    Cokoli, co přichází ze sledovaného stroje, projde před vložením do promptu `ai_guard.untrusted()` a systémová zpráva dostane `ai_guard.UNTRUSTED_RULE`.

`ai_guard.py` také omezuje automatické zásahy: nejvýš `MAX_AI_ACTIONS_PER_HOUR` (10) za klouzavou hodinu a `detect_loop()` zastaví opravu, která od posledního úspěchu selhala třikrát po sobě.

## Návrhy oprav

K novým issues může vzniknout návrh opravy (`actions.maybe_suggest_remediation`), podle nastavení `auto_remediation_*`:

- selhaná služba systemd s rozpoznatelným názvem → `systemctl restart <služba>` se založí **přímo**, bez modelu;
- issues ZFS, mountů a aktualizací → úloha `remediation_request`; model vrátí JSON `{"description", "command"}`.

`process_ai_proposal()` vytáhne JSON, odmítne nevyplněné zástupné znaky jako `<service>`, ohodnotí příkaz pomocí `safety.classify()` a uloží ho jako čekající akci v režimu **dry run**. Automaticky se nikdy neprovede: shoda s pravidlem allowlistu označeným `auto_execute` (v limitu rizika pravidla) se jen zapíše do auditu jako událost `rule_match_simulated` a akce čeká na schválení člověkem. `ai_verify.py` hledá v návrzích hostnames a služby, které Sentinel nezná (možné halucinace), a zobrazí varování. `remediation.py` drží pevné eskalační žebříky (nejdřív pozorovat, pak nejmenší krok, destruktivní kroky jen s člověkem) a `remediation_plan.py` přidává pro detail issue rollback, riziko v kontextu a kontrolu okna údržby.

Celý postup, bezpečnostní klasifikátor a allowlist popisuje [AI Autofix](../components/autofix.md).

## Pomocné moduly

| Modul | Co nabízí | Kde se používá |
|---|---|---|
| `ai_profiles.py` | pojmenované sady parametrů podle úlohy: `classify`, `extract`, `summarize`, `correlate`, `analyze` (`num_ctx`, `max_tokens`, `temperature`) | routy issues, chat služba |
| `ai_runtime.py` | cache odpovědí (15 min, detekce rozporů), směrování `fast`/`strong`, rozpočty tokenů podle úlohy, pokyny pro odmítnutí a jazyk, few-shot z vyřešených incidentů | používá se jen **cache** (`ask_json()` s `task`); rozpočty vrací `/api/ai/runtime_stats`, ale nic spotřebu nezapisuje ani nevynucuje, směrování se nevolá |
| `ai_verify.py` | kontrola halucinací hostnames a názvů `.service` proti známým entitám | návrhy oprav v chatu |
| `ai_evals.py` | regresní testy: prompt + očekávaná klíčová slova, běží na pozadí, drží posledních 10 výsledků; vlastní testy v `/var/lib/sentinel-commander/ai_evals.json` | systémové routy a routy issues |
| `knowledge.py` | kola vyšetřování, runbooky a prevence z vyřešených incidentů, verze promptů, export trénovacích dvojic, export/import KB | routy issues |

## Znalostní báze (RAG)

```mermaid
flowchart LR
    F["knowledge_base_file"] --> CH["úryvky"]
    LR["learned_kb.txt<br/>(vyřešená issues)"] --> CH
    CH --> E["embeddingy"]
    E --> DB[("ChromaDB<br/>data_dir/chroma_db")]
    Q["otázka"] --> S["hledání"]
    DB --> S
    S --> RR["přerovnání<br/>přesné výrazy"]
```

- Zdroje: soubor `knowledge_base_file` a `learned_kb.txt` v datovém adresáři (úryvky naučené z vyřešených issues). V instalaci z balíčku služba nezapisuje vedle programu: nahrané dokumenty ukládá do `learning_knowledge_base` a sestavenou bázi do `knowledge_base.txt` v datovém adresáři. Když už vedle programu znalostní báze je, tlačítko Reindex sestaví jen nahrané dokumenty a čtou se oba soubory.
- Embeddingy používají pevný model `nomic-embed-text` přes `/v1/embeddings` (s bránou na backendu s `embeddings: true`). Pokud model chybí (404), vektorová databáze se vypne.
- Hash úryvku je jeho ID v kolekci `sentinel_kb` (kosinová vzdálenost), takže nezměněné úryvky se znovu neembedují.
- `search()` vezme širší výběr kandidátů, zahodí vše vzdálenější než `RAG_MAX_DISTANCE` (0,6) a přerovná podle přesných výrazů, jako jsou hostnames nebo kódy chyb (`rag_utils.py`). Když nic není dost blízko, nevrátí nic — žádný kontext je lepší než nesouvisející.
- Bez ChromaDB nebo před dokončením indexace se použije textové hledání podle klíčových slov (IDF).

## Testování AI kódu

- Jednotkové testy model nepotřebují: nahraďte `execute_ollama` / `requests.post` mockem.
- `ai_evals.py` měří kvalitu odpovědí nastaveného modelu; spusťte ho po změně promptu nebo modelu.
- `/api/ai/runtime_stats` ukazuje úspěšnost cache a rozpory.

Viz také: [Architektura](architecture.md), [API](api.md), [AI a jazykový model](../admin/ai.md).
