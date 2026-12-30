# Jak to funguje

Stránka sleduje jeden problém od chvíle, kdy vznikne, do chvíle, kdy se uzavře. Přehled částí je na stránce [Co je Sentinel](what-is-sentinel.md).

## Cesta nálezu

```mermaid
flowchart LR
    A["Něco se stane<br/>na stroji nebo v síti"] --> B["Některá část to vidí<br/>agent, detektor,<br/>Alert, Aegis"]
    B --> C["Sentinel<br/>nové, nebo známé?"]
    C -->|známé| D["nález<br/>se potvrdí"]
    C -->|nové| E["nález<br/>se závažností"]
    E --> F{"Kdo to chce<br/>vědět?"}
    F -->|hned| G["telefon, e-mail,<br/>Teams, ntfy…"]
    F -->|později| H["denní souhrn"]
    E --> I["volitelná<br/>automatická reakce"]
    G --> J["rozhodne člověk"]
    J --> K["uzavřeno"]
    D -->|"zdroj ho přestane<br/>hlásit"| K
```

1. **Něco je vidět.** [Agent](../components/agent.md) spouští kontroly zhruba jednou za minutu. [Detektory](../components/plugins.md) na serveru čtou logy. [Alert](../components/alert.md) a [Aegis](../components/aegis.md) hlídají síť.
2. **Přijde hlášení.** Části se připojují k Sentinelu, ne naopak. Když Sentinel neodpovídá, agent si nechá až 500 událostí a pošle je později.
3. **Sentinel porovná hlášení** s tím, co už ví. Stejný problém na stejném stroji je jeden nález, i když se hlásí mnohokrát.
4. **Nález dostane závažnost.** Kritická znamená známky útoku. Spadlá služba je nejvýš vysoká, údržba nízká. Viz [Závažnost](../user/findings.md#zavaznost).
5. **Dozvíte se to**, pokud chcete: podle kategorie, závažnosti, stroje a času. Kdo má [službu](../admin/duty.md), dostane kritické nálezy bez ohledu na vlastní nastavení. Viz [Upozornění](../user/notifications.md).
6. **Něco se může stát samo**, jen tam, kde jste to zapnuli. Viz [Co zachytí](../user/what-it-catches.md).
7. **Nález se uzavře.** Běžná porucha se uzavře, když ji zdroj přestane hlásit. Kritický bezpečnostní nález čeká na člověka: „útok přestal“ neznamená „útok nebyl“.

## Jak dlouho to trvá

| Krok | Obvyklý čas |
|---|---|
| agent si všimne změny | do minuty; náročné kontroly (součty balíčků, soubory SUID) běží méně často |
| z mlčícího stroje je nález | 3 minuty (`agent_heartbeat_timeout`, 180 s) |
| porucha, která pominula, se uzavře | po 3 hlášeních bez ní (`auto_resolve_missing_count`) |
| denní souhrn | jednou denně, v 8:00, pokud to nezměníte |

## Kdo se ke komu připojuje

| Odkud | Kam | Proč |
|---|---|---|
| agent, Alert, Aegis, konzole, aplikace | Sentinel | hlášení a čtení; Sentinel tato spojení neotevírá |
| agent v oddělené síti | [Sentinel Proxy](../components/proxy.md) a proxy k Sentinelu | stroje nemusí na Sentinel vidět |
| Sentinel | cesty upozornění, které jste nastavili | zprávy |
| Sentinel | [služba upozornění](../components/notify.md) | šifrované zprávy pro telefon; služba je nepřečte |
| Sentinel | jazykový model, přímo nebo přes [AI bránu](../components/ai-gateway.md) | vysvětlení a chat, když je AI zapnutá |
| Sentinel | stroj, přes SSH | jen s [autonomií serveru](../components/auto-response.md#autonomie-serveru) nebo u schválených příkazů; ve výchozím stavu vypnuto |

## Co funguje, když něco nejede

| Nejede | Co běží dál |
|---|---|
| Sentinel | agenti kontrolují a události si nechají na později; reakce zapnuté v agentovi fungují; nikdo se nic nedozví, dokud Sentinel nenaběhne |
| jazykový model | všechno kromě vysvětlení, návrhů a chatu |
| služba upozornění | ostatní cesty; Sentinel o ní založí nález |
| jeden agent | všechno ostatní; nález řekne, že stroj mlčí |

!!! warning "Někdo musí hlídat Sentinel"
    Sentinel vám sám nemůže říct, že neběží. Hlídejte jeho adresu odjinud, viz [Co dělat, když to nefunguje](../admin/outage.md).

## Dál

- [Co zachytí a co se potom stane](../user/what-it-catches.md)
- [Pasti](../admin/traps.md)
- Pro vývojáře: [Architektura](../dev/architecture.md)
