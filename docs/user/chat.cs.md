# Chat s AI

**AI chat** nahoře v levé nabídce je asistent, kterému píšete otázky běžnou řečí. Zná aktuální nálezy, jejich logy a znalostní bázi vaší instance.

## Na co se ptát

| Otázka | Co dostanete |
|---|---|
| „Co je teď nejdůležitější?“ | seřazené aktivní nálezy s vysvětlením |
| „Proč padá služba X na web-01?“ | rozbor z nálezu a konce příslušného logu |
| „Souvisí spolu výpadky z rána?“ | korelace nálezů v čase |
| „Jak to opravit?“ | postup od nejmírnějšího kroku |

## Jak to funguje

```mermaid
flowchart LR
    U["Vaše otázka"] --> C["Sentinel"]
    I["aktivní nálezy"] --> C
    L["konec logů<br/>souvisejících nálezů"] --> C
    K["znalostní báze<br/>(vyřešené případy)"] --> C
    C -->|data označená<br/>jako nedůvěryhodná| M["jazykový model<br/>(lokální nebo přes proxy)"]
    M -->|odpověď po částech| U
```

- Příkaz potřebuje stejné oprávnění jako okno, které ukazuje totéž, viz [Oprávnění](../admin/permissions.md).
- Odpověď se vypisuje **průběžně**, jak ji model generuje.
- Obsah logů a nálezů se modelu posílá **jako data, ne jako pokyny** — text v logu tedy nemůže asistenta „přeprogramovat“.
- Když na odpověď čeká víc lidí, uvidíte **frontu požadavků**.
- Jaký model se používá (lokální Ollama, NPU karta, nebo jiný přes proxy — obvykle za [AI bránou](../components/ai-gateway.md)), určuje správce.

!!! warning "AI se může mýlit"
    Asistent nic neprovede sám. Návrhy zásahů vždy schvaluje člověk a před spuštěním je kontroluje bezpečnostní klasifikátor příkazů.

## Řádek pod chatem

Řádek pro psaní je jen na obrazovce chatu. Vedle pole a tlačítka pro odeslání jsou: zkopírovat poslední odpověď, export chatu do Markdown, **Vymazat konzoli** (guma) a uložené konverzace. Nad ním jsou tlačítka s hotovými otázkami. V roli viewer chat dostupný není.

Když jste na jiné obrazovce, nové zprávy se počítají u položky **AI chat** v nabídce.
