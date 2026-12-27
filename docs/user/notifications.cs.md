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
3. Kategorie ani detektor nejsou **úplně vypnuté**.
4. Kategorie je **zapnutá**.
5. Závažnost je aspoň vaše **minimální závažnost**.
6. Nejste v **tichých hodinách**.

**Kritické nálezy projdou vždy** — kromě kategorie nebo detektoru, které jste výslovně vypnuli úplně.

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

Zvonek v horní liště (vedle stavu Online) → **Notifikace & Integrace** → záložka **Moje notifikace**. Totéž najdete přes Ctrl+K.

### 1. Cíl

| Cíl | Co vyplnit |
|---|---|
| **Home Assistant** | adresa vašeho Home Assistantu a ID webhooku. V HA založte automatizaci se spouštěčem *Webhook* a akcí *notify* na telefon. ID webhooku se uloží šifrovaně a zpět se už nezobrazí. |
| **E-mail** | adresa; odesílá se přes SMTP server nastavený správcem |

Tlačítko **Test** pošle zkušební zprávu.

### 2. Kategorie

Každá kategorie má tři stavy:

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

### 3. Jednotlivé detektory

Pod každou kategorií můžete upravit konkrétní detektory: **zapnuto / denní souhrn / jen kritické / vypnuto**. Hodí se třeba pro detektor, který má vlastní upozorňování jinde.

### 4. Minimální závažnost

Nízká / Střední / Vysoká / Kritická — slabší hlášení se nepošlou.

### 5. Hosty

Seznam vzorů (např. `web-*`, `db01`). Prázdný = všechny stroje. Hodí se, když odpovídáte jen za část infrastruktury.

### 6. Moje servery

Servery, o které se staráte, každý s vlastním pravidlem: jméno nebo vzor (`web-*`), kategorie, které z něj chcete dostávat (nic nezaškrtnuto = jako ve výchozím nastavení), a minimální závažnost. **Moje servery mají přednost před výchozím nastavením** výše.

**Ostatní servery** — co dostáváte ze všech ostatních strojů: *podle výchozího nastavení*, *jen Vysoká a Kritická*, nebo *jen Kritická*. Hodí se, když ze svých serverů chcete všechno a od ostatních jen vážné problémy. Kritická hlášení chodí vždy, pokud kategorie není úplně vypnutá.

### 7. Tiché hodiny

Od–do (např. 22:00–07:00). V té době se běžná hlášení neposílají; **kritická ano**, pokud to nevypnete.

### 8. Jazyk a pravidelné přehledy

- **Jazyk** — čeština nebo angličtina; v něm přijdou texty nálezů, kategorie i závažnost.
- **Denní report**, **týdenní report**, **AI denní přehled** — volitelné souhrnné zprávy.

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

Tlačítko **Odeslané notifikace** (dole v Moje notifikace) ukazuje, co a kdy vám Sentinel poslal za posledních 30 dní, včetně neúspěšných pokusů. Když zpráva nedorazí, tady zjistíte, jestli ji Sentinel vůbec odeslal.

### Nedoručené zprávy

Když cíl neodpovídá, zpráva počká a Sentinel to zkusí znovu po 30 sekundách, 2, 5 a pak každých 15 minut.

- Zpráva čeká **nejvýš 24 hodin**, i přes restart Sentinelu. Pak se zahodí a log řekne, kolik jich bylo.
- Čeká **nejvýš 500 zpráv**. Když je jich víc, zahazují se napřed nejstarší nekritické.
- Jakmile cíl odpoví, přijde všechno, co čekalo, **jednou zprávou**: napřed kritické nálezy, nejvýš 15 řádků a počet zbylých. Reporty chodí zvlášť. Jednotlivá zpráva opožděná aspoň o 10 minut uvede, kdy vznikla.
- Když cíl vypnete, čekající zprávy pro něj se zahodí.

Platí to pro Home Assistant, e-mail a kanál Teams.

!!! tip "Nedostávám nic"
    1. Je vyplněný a zapnutý cíl? Prošel **Test**?
    2. Máte roli admin nebo superadmin?
    3. Není kategorie na „Jen kritické“ a nejste v tichých hodinách?
    4. Podívejte se do **Odeslaných notifikací**.
