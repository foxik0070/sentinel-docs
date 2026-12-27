# Upozornění

Upozornění (notifikace) jsou zprávy, které vám Sentinel pošle **mimo aplikaci** — na telefon přes Home Assistant nebo e-mailem. Každý uživatel si je nastavuje sám. Upozornění mají role **admin** a **superadmin**.

## Jak Sentinel rozhoduje, jestli vám zprávu pošle

```mermaid
flowchart LR
    N(["Nový nález"]) --> F{"podmínky<br/>1–3?"}
    F -->|ne| X(["nic"])
    F -->|ano| C{"kritický?"}
    C -->|ano| G["odeslat<br/>(seskupení)"]
    C -->|ne| D{"na denní<br/>souhrn?"}
    D -->|ano| DIG(["denní souhrn"])
    D -->|ne| K{"podmínky<br/>4–6?"}
    K -->|ano| G
    K -->|ne| X
```

1. Máte roli **admin** nebo **superadmin**.
2. Stroj odpovídá vašemu **filtru hostů** (prázdný filtr = všechny stroje).
3. Kategorie ani detektor nejsou **úplně vypnuté** a kategorie má cestu, kudy jít.
4. Kategorie je **zapnutá**.
5. Závažnost je aspoň vaše **minimální závažnost**.
6. Nejste v **tichých hodinách**.

**Kritický nález, který splní podmínky 1–3, projde vždy**, i v tichých hodinách.

### Závady oznamované jako kritické

Většina kategorií posílá ve výchozím stavu jen kritické zprávy a agent si *kritickou* nechává pro znaky útoku. O mrtvém disku by se tak nikdo nedozvěděl. Od Sentinelu 2026.12.189 se proto tyto závady **oznamují** jako kritické. Samotnému nálezu závažnost zůstává.

- stroj, jehož agent se nehlásí;
- síťová sonda, která mlčí, neběží na ní Suricata nebo nevidí provoz;
- degradované pole RAID, disk, který neprošel kontrolou zdraví, vadné sektory nebo opotřebované SSD;
- disk nad kritickým prahem, souborový systém přepnutý jen na čtení, chybějící připojený svazek;
- hlídaná služba, která neběží;
- zastaralá nebo chybějící záloha (restic, borg, rsnapshot, Proxmox Backup Server);
- v samotném Sentinelu: málo místa na disku, poškozená databáze, stará nebo neověřená záloha, detektor, který se nenačetl nebo opakovaně selhává.

Vaše volba má přednost: detektor, který jste přepnuli na **jen kritické** nebo **denní souhrn**, se posuzuje podle skutečné závažnosti, takže přes něj tyto závady hned nepřijdou. Vypnutý detektor, kategorie nebo stroj neposílá nic. Nález se závažností *nízká* se nezvyšuje nikdy.

## Nastavení krok za krokem

Uživatelská nabídka v záhlaví → **Moje notifikace**. Totéž najdete přes Ctrl+K.

### 1. Cíl

| Cíl | Co vyplnit |
|---|---|
| **Home Assistant** | adresa vašeho Home Assistantu a ID webhooku. V HA založte automatizaci se spouštěčem *Webhook* a akcí *notify* na telefon. ID webhooku se uloží šifrovaně a zpět se už nezobrazí. |
| **E-mail** | adresa; odesílá se přes SMTP server nastavený správcem |

Tlačítko **Poslat test** pošle zkušební zprávu.

### 2. Kudy to chodí

Tabulka má řádek pro každou kategorii a sloupec pro každou cestu, Home Assistant a e-mail. Kliknutím se volba změní:

| Volba | Význam |
|---|---|
| **Hlavní** | zprávy kategorie chodí tudy, každá jen jednou |
| **Záloha** | použije se jen u **kritického** nálezu, když odeslání hlavní cestou selže |
| **Ne** | touto cestou nechodí nic |

- **Žádná cesta.** Když je v obou sloupcích *Ne*, z kategorie nechodí nic, ani kritické nálezy; tabulka to napíše.
- **Obě cesty.** Když jsou zapnuté obě cesty a u kategorie jste nic nevybrali, chodí každá zpráva dvakrát. Tabulka takovou kategorii označí; **Posílat jednou** udělá z jedné cesty hlavní a z druhé zálohu. *Posílat vše jednou* to udělá u všech.
- **Zapnutí druhé cesty** z ní udělá zálohu té první, takže zprávy nezačnou chodit dvakrát.
- **Útoky s tlačítkem Blokovat** chodí do Home Assistantu, tlačítko umí jen on. Když odeslání tam selže nebo útoků přijde víc, než kolik se jich za hodinu posílá (10), přijde zpráva bez tlačítka cestou zvolenou pro bezpečnost, nebo počká na další pokus. Řádek se ukazuje jen tam, kde se tyto zprávy používají.
- **Denní souhrn** a **Reporty** chodí vždy jednou cestou a zálohu nemají. Bez vaší volby je to e-mail, a když není zapnutý, Home Assistant.

**Uložit** uloží celé okno. Zpráva, která to potvrdí, má tlačítko **Zpět**; to vrátí nastavení, jaké bylo před tímto uložením. Funguje, dokud neuložíte znovu.

!!! info "Co znamená neúspěšné odeslání"
    Odeslání selže, když Home Assistant nebo poštovní server zprávu odmítne nebo neodpoví. Pak se použije záloha. **Jestli zpráva dorazila až do telefonu, Sentinel nepozná**: když ji Home Assistant přijme a telefon je vypnutý nebo má automatizace chybu, počítá se jako odeslaná a záloha se nepoužije. Celou cestu ověříte tlačítkem **Poslat test**.

### 3. Kategorie

Jejich nastavení otevře tlačítko **Co mi chodí — kategorie a detektory**. Každá kategorie má tři stavy:

| Stav | Co dostanete |
|---|---|
| **Zapnuto** | všechna hlášení od zvolené minimální závažnosti |
| **Jen kritické** | jen kritická (výchozí pro nezvolené kategorie) |
| **Vypnuto** | nic, ani kritická |

| Kategorie | Co do ní patří | Výchozí |
|---|---|---|
| **Bezpečnost** | útoky, podezřelé procesy, změny citlivých souborů | zapnuto |
| **Root** | přihlášení roota (admin a superadmin) | jen kritické |
| **Agenti** | hlášení agentů ze strojů | jen kritické |
| **Infrastruktura** | služby, disky, dostupnost, monitoring | jen kritické |
| **Autonomie** | automatické zásahy a jejich výsledek | zapnuto |
| **Údržba** | aktualizace, restart po novém jádře | denní souhrn |
| **Predikce** | odhady z trendů (disk se zaplní, SSD dosluhuje) | denní souhrn |
| **Security Center** | slabá místa strojů (systém bez podpory, root přes SSH, zneužívaná zranitelnost s opravou, bez firewallu …) | denní souhrn; kritická (další UID 0, prázdné heslo) hned v Bezpečnosti |

### 4. Jednotlivé detektory

Pod každou kategorií můžete upravit konkrétní detektory: **zapnuto / denní souhrn / jen kritické / vypnuto**. Hodí se třeba pro detektor, který má vlastní upozorňování jinde.

### 5. Minimální závažnost

Nízká / Střední / Vysoká / Kritická — slabší hlášení se nepošlou.

### 6. Hosty

Seznam vzorů (např. `web-*`, `db01`). Prázdný = všechny stroje. Hodí se, když odpovídáte jen za část infrastruktury.

### 7. Moje servery

Servery, o které se staráte, každý s vlastním pravidlem: jméno nebo vzor (`web-*`), kategorie, které z něj chcete dostávat (nic nezaškrtnuto = jako ve výchozím nastavení), a minimální závažnost. **Moje servery mají přednost před výchozím nastavením** výše.

**Ostatní servery** — co dostáváte ze všech ostatních strojů: *podle výchozího nastavení*, *jen Vysoká a Kritická*, nebo *jen Kritická*. Hodí se, když ze svých serverů chcete všechno a od ostatních jen vážné problémy. Kritická hlášení chodí vždy, pokud kategorie není úplně vypnutá nebo bez cesty.

### 8. Tiché hodiny

Od–do (např. 22:00–07:00). V té době se běžná hlášení neposílají; **kritická ano**.

### 9. Jazyk a pravidelné přehledy

- **Jazyk** — čeština nebo angličtina; v něm přijdou texty nálezů, kategorie i závažnost.
- **Denní report**, **týdenní report**, **AI denní přehled** — volitelné souhrnné zprávy. Kudy chodí, určuje řádek *Reporty* v tabulce.

## Seskupování

Když najednou přijde série hlášení (restart, výpadek sítě), nechodí desítky zpráv:

- první zpráva odejde **hned**,
- další během **2 minut** se sesbírají a odejdou **jednou zprávou**,
- kritické jdou hned, ale nejvýš **3 za okno** — i záplava chybně kritických se tak seskupí.

## Denní souhrn

Jedna zpráva denně (výchozí v **8:00**, správce může změnit) se vším, co jste poslali „do souhrnu“: údržba, predikce a detektory přepnuté na Denní souhrn. Kritická hlášení do souhrnu nikdy nejdou — ta chodí hned. Nálezy, které jsou v době odeslání vyřešené, se vynechají; když žádný nezbude, souhrn nepřijde.

## Jak vypadá zpráva

```
⚠️ [Sentinel] Spadlé služby — web-01
Na web-01 neběží služba nginx.service (selhala před 4 min).
Kategorie: Infrastruktura · Závažnost: střední
```

## Historie odeslaných

Tlačítko **Odeslané notifikace** (dole v Moje notifikace) ukazuje, co a kdy vám Sentinel poslal za posledních 30 dní, včetně neúspěšných pokusů. Když zpráva nedorazí, tady zjistíte, jestli ji Sentinel vůbec odeslal. *Odeslaná* znamená, že ji Home Assistant nebo poštovní server přijal, ne že dorazila do telefonu.

### Nedoručené zprávy

Když cíl neodpovídá, jde kritický nález záložní cestou, pokud jste ji zvolili; v textu pak stojí, že hlavní cesta selhala. Jinak zpráva počká a Sentinel to zkusí znovu po 30 sekundách, 2, 5 a pak každých 15 minut.

- Zpráva čeká **nejvýš 24 hodin**, i přes restart Sentinelu. Pak se zahodí a log řekne, kolik jich bylo.
- Čeká **nejvýš 500 zpráv**. Když je jich víc, zahazují se napřed nejstarší nekritické.
- Jakmile cíl odpoví, přijde všechno, co čekalo, **jednou zprávou**: napřed kritické nálezy, nejvýš 15 řádků a počet zbylých. Reporty chodí zvlášť. Jednotlivá zpráva opožděná aspoň o 10 minut uvede, kdy vznikla.
- Když cíl vypnete, čekající zprávy pro něj se zahodí.

Platí to pro Home Assistant, e-mail a kanál Teams.

!!! tip "Nedostávám nic"
    1. Je vyplněný a zapnutý cíl? Dorazila zpráva z **Poslat test**?
    2. Máte roli admin nebo superadmin?
    3. Není kategorie na „Jen kritické“ a nejste v tichých hodinách?
    4. Má kategorie v tabulce **Kudy to chodí** hlavní cestu?
    5. Podívejte se do **Odeslaných notifikací**.
