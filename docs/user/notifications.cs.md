# Upozornění

Notifikace jsou zprávy, které vám Sentinel posílá **mimo aplikaci**: do aplikace Sentinel v telefonu, do Home Assistantu, e-mailem, do ntfy, do vašeho chatu v Microsoft Teams nebo na libovolnou adresu webhookem. Cesty si každý volí sám. Upozornění na nálezy, služby, souhrny a reporty mají role **admin** a **superadmin**. Operátor a viewer si mohou zapnout upozornění na [zprávy od lidí](#zpravy-od-lidi), nic jiného.

![Okno Moje notifikace](../assets/screens/notifications.webp)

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

Většina kategorií posílá ve výchozím stavu jen kritické zprávy a agent si *kritickou* nechává pro znaky útoku. O mrtvém disku by se tak nikdo nedozvěděl. Od Sentinelu 2026.12.189 se proto tyto závady **oznamují** jako kritické. Od verze 2026.12.196 má nález stejnou závažnost všude: v seznamech, detailu, exportech i zprávách.

- stroj, jehož agent se nehlásí;
- síťová sonda, která mlčí, neběží na ní Suricata nebo nevidí provoz;
- degradované pole RAID, disk, který neprošel kontrolou zdraví, vadné sektory nebo opotřebované SSD;
- disk nad kritickým prahem, souborový systém přepnutý jen na čtení, chybějící připojený svazek;
- hlídaná služba, která neběží;
- zastaralá nebo chybějící záloha (restic, borg, rsnapshot, Proxmox Backup Server);
- v samotném Sentinelu: málo místa na disku, poškozená databáze, stará nebo neověřená záloha, detektor, který se nenačetl nebo opakovaně selhává, nefunkční služba pro aplikaci v telefonu.

Vaše volba má přednost: detektor, který jste přepnuli na **jen kritické** nebo **denní souhrn**, se posuzuje podle skutečné závažnosti, takže přes něj tyto závady hned nepřijdou. Vypnutý detektor, kategorie nebo stroj neposílá nic. Nález se závažností *nízká* se nezvyšuje nikdy.

## Nastavení krok za krokem

Uživatelská nabídka v záhlaví → **Moje notifikace**. Totéž najdete přes Ctrl+K.

### 1. Cesty

| Cesta | Co vyplnit |
|---|---|
| **Aplikace v telefonu** | nic se nevyplňuje, telefon přidáte QR kódem (níže). Nabízí se, jen když správce [nastavil službu](../admin/channels.md#aplikace-v-telefonu). |
| **Home Assistant** | adresa vašeho Home Assistantu a ID webhooku. V HA založte automatizaci se spouštěčem *Webhook* a akcí *notify* na telefon. ID webhooku se uloží šifrovaně a zpět se už nezobrazí. |
| **E-mail** | adresa; odesílá se přes SMTP server nastavený správcem |
| **ntfy** | server, téma, a když to server vyžaduje, přístupový token |
| **Teams** | adresa vašeho pracovního postupu (níže) |
| **Webhook** | adresa https, případně klíč k podpisu (níže) |

Adresa webhooku, téma, tokeny a klíč k podpisu jsou uložené zašifrované a zpět se neukazují, stránka jen řekne, že jsou nastavené. Prázdné pole ponechá uloženou hodnotu.

Tlačítko **Poslat test** u každé cesty a u každého telefonu tam pošle zkušební zprávu.

#### Přidání telefonu

1. Otevřete **Moje notifikace** a v části *Aplikace v telefonu* zvolte **Přidat telefon**. Ukáže se QR kód. Platí jednou a 10 minut.
2. V aplikaci v telefonu se k tomuto Sentinelu napřed přihlaste, pokud ještě nejste. Potom v ní otevřete **Více → Upozornění a rozvrh → Spárovat telefon** a kód naskenujte.
3. Sentinel i telefon ukážou **otisk**, pět skupin po čtyřech znacích. Porovnejte je.
    - Jsou stejné: potvrďte ho napřed v aplikaci, pak na webu stiskněte **Souhlasí**. Telefon je připojený.
    - Liší se: stiskněte **Nesouhlasí**. Telefon se smaže. Kód mohl použít někdo jiný; když se to zopakuje, řekněte to správci.
4. Stránka aplikaci zapne. V tabulce **Kudy to chodí** zvolte, co má dostávat, a stiskněte **Uložit**.

Dokud otisk nepotvrdíte, na telefon nic nechodí. Telefon si může přidávat jen jeden člověk naráz; když Sentinel hlásí, že si ho právě přidává někdo jiný, zkuste to za pár minut.

Seznam ukazuje vaše telefony. **Poslat test** pošle zprávu na ten jeden telefon. **Odpojit** hned zastaví všechny zprávy na něj; znovu ho připojíte novým QR kódem. Vidíte jen svoje telefony. Jeden člověk jich může mít nejvýš 10.

- Když se odpojí sama aplikace, Sentinel vám to řekne jinou cestou.
- Když je váš účet zablokován nebo smazán, všechny jeho telefony se odpojí. Administrátorovi, ze kterého se stane operátor nebo viewer, zůstanou, ale chodí na ně už jen zprávy od lidí.

#### ntfy

1. Nainstalujte si do telefonu aplikaci ntfy a přihlaste se k odběru tématu s dlouhým náhodným názvem.
2. V **Moje notifikace** vyplňte server (`https://ntfy.sh` nebo vlastní) a stejné téma.

Na veřejném serveru si **zprávy přečte každý, kdo téma zná**. Když server vyžaduje přihlášení, vyplňte i přístupový token. Po změně serveru je potřeba token zadat znovu. Prioritu určuje závažnost: kritická 5, vysoká 4, střední 3, nízká 2.

#### Teams

1. V Teams otevřete aplikaci **Workflows** a najděte šablonu **Send webhook alerts to a chat**. Šablona, která pouští jen lidi z vaší organizace, nefunguje, protože se Sentinel k Microsoftu nepřihlašuje.
2. Vyberte chat, uložte a zkopírujte adresu, kterou pracovní postup ukáže.
3. Adresu vložte v **Moje notifikace**.

Pracovní postup patří vám: když ho smažete nebo vypnete, zprávy přestanou chodit.

#### Webhook

Sentinel pošle na vaši adresu `POST` s JSON. Příchozí webhooky Slacku a Mattermostu ukážou pole `text`.

| Pole | Význam |
|---|---|
| `version` | `1` |
| `event` | stejná hodnota u všech zpráv o jednom nálezu, i u návratu agenta |
| `severity` | `critical`, `high`, `medium`, `low` nebo `info` |
| `machine` | stroj, prázdné, když je zpráva o více strojích |
| `title` | nadpis |
| `text` | nadpis, text a odkaz, každé na svém řádku |
| `link` | adresa nálezu v Sentinelu, může být prázdná |
| `time` | kdy byla zpráva odeslána, UTC |
| `resolved` | `true`, když se agent vrátil, a v souhrnu uzavřených nálezů |

S klíčem k podpisu má každý požadavek dvě hlavičky: `X-Sentinel-Timestamp` (sekundy Unixu) a `X-Sentinel-Signature`, což je `sha256=` a HMAC-SHA256 z `<čas>.<tělo>` šestnáctkově. Příjemce ho má počítat z těla tak, jak přišlo, a odmítnout čas starší než 5 minut.

#### Co platí pro ntfy, Teams a webhook

- Adresa musí být `https://` s platným certifikátem a veřejná. Adresu ve vnitřní síti musí [povolit správce](../admin/channels.md#stroje-ve-vnitrni-siti). Sentinel nechodí za přesměrováním.
- Na příjemce čeká Sentinel 10 sekund. Pomalý nebo nefunkční příjemce zdrží jen svoje zprávy.
- Jednou cestou jde jednomu člověku nejvýš 60 zpráv za hodinu, včetně testů. Ostatní počkají a přijdou spojené do jedné.
- Odkazy vedou na adresu, na které jste měli Sentinel otevřený při posledním uložení nastavení.

### 2. Kudy to chodí

Tabulka má řádek pro každou kategorii a sloupec pro každou cestu, kterou máte zapnutou. Kliknutím se volba změní:

| Volba | Význam |
|---|---|
| **Hlavní** | zprávy kategorie chodí tudy, každá jen jednou |
| **Záloha** | použije se jen pro **kritický** nález, když hlavní cesta zprávu nepřevezme: odmítne ji nebo neodpoví. Pro všechny cesty stejně |
| **Ne** | touto cestou nechodí nic |

- **Žádná cesta.** Když je ve všech sloupcích *Ne*, z kategorie nechodí nic, ani kritické nálezy; tabulka to napíše.
- **Home Assistant a e-mail bez volby.** Když jsou zapnuté oba a u kategorie jste nic nevybrali, chodí každá zpráva dvakrát. Tabulka takovou kategorii označí; **Posílat jednou** udělá z jedné cesty hlavní a z druhé zálohu. *Posílat vše jednou* to udělá u všech.
- **Zapnutí druhé cesty** z ní udělá zálohu té první, takže zprávy nezačnou chodit dvakrát.
- **Tabulka ukazuje jen cesty, které máte zapnuté.** Cesta přidaná vedle dvou, které jste už měli, nedostává nic, dokud ji nezvolíte.
- **Kdo měl zapnutý Home Assistant i e-mail** a tabulky se nedotkl, dostává totéž co dřív.
- **Pro aplikaci v telefonu tiché hodiny neplatí.** Kdy vás má upozorňovat, nastavíte přímo v ní. Ostatní cesty tiché hodiny dodržují.
- **Když se nález uzavře**, aplikace zprávu o něm nahradí na telefonech, které ji dostaly. Zprávy spojené do jedné zůstanou, jak jsou.
- **Útoky s tlačítkem Blokovat** chodí do Home Assistantu, tlačítko umí jen on. Stejná zpráva bez tlačítka přijde od verze 2026.12.199 i hlavní cestou zvolenou pro bezpečnost, když to není Home Assistant. Když odeslání do Home Assistantu selže nebo útoků přijde víc, než kolik se jich za hodinu posílá (10), přijde zpráva bez tlačítka cestou zvolenou pro bezpečnost, nebo počká na další pokus. Řádek se ukazuje jen tam, kde se tyto zprávy používají.
- **Denní souhrn** a **Reporty** chodí vždy jednou cestou a zálohu nemají. Bez vaší volby je to e-mail, a když není zapnutý, první zapnutá cesta.

**Uložit** uloží celé okno. Ukládat jde jen po přihlášení jménem a heslem; [klíč API](../admin/access.md#api-klice) vaše nastavení změnit nemůže. Zpráva, která to potvrdí, má tlačítko **Zpět**; to vrátí nastavení, jaké bylo před tímto uložením. Funguje, dokud neuložíte znovu.

!!! warning "Sentinel nepozná, jestli k vám zpráva dorazila"
    Zpráva se počítá jako odeslaná, jakmile ji převezme příjemce: služba pro aplikaci, Home Assistant, poštovní server, ntfy, Teams nebo váš webhook. Že je telefon **vypnutý nebo bez signálu, Sentinel nepozná** a zálohu nepoužije. Teams zprávu převezme i tehdy, když pracovní postup potom selže. Celou cestu ověřte tlačítkem **Poslat test**.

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
| **Sentinel sám** | co Sentinel zjistí o sobě: zálohy, databáze, stroje čekající na schválení, nefunkční cesta zpráv ([Vlastní kontrola](../admin/self-check.md)) | stejně jako Infrastruktura; superadmin, který tam nic nevybral, je dostává od střední závažnosti |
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

Od–do (např. 22:00–07:00). V té době se běžná hlášení neposílají; **kritická ano**. Pro aplikaci v telefonu neplatí, ta má [vlastní rozvrh](../components/app.md#upozorneni-a-rozvrh).

### 9. Jazyk a pravidelné přehledy

- **Jazyk** — čeština nebo angličtina; v něm přijdou texty nálezů, kategorie i závažnost.
- **Denní report**, **týdenní report**, **AI denní přehled** — volitelné souhrnné zprávy. Kudy chodí, určuje řádek *Reporty* v tabulce.

### 10. Když máte službu

Když správce nastavil [služby dne](../admin/duty.md) a máte službu na úrovni L2, kritické nálezy vám přijdou bez ohledu na nastavení výše a služba začne jednou zprávou o těch, které jsou ještě otevřené. Potřebujete aspoň jednu zapnutou cestu.

## Zprávy od lidí

Kategorie **Zprávy od lidí** upozorní na soukromou zprávu a na vaše `@jméno` ve společném kanálu nebo u nálezu ([Zprávy](messages.md)). Je zapnutá, chodí **jednou cestou** a nikdy nezvoní jako kritická. **Text je jen v aplikaci v telefonu**, ostatní cesty řeknou, kdo a kde napsal. Co jste mezitím přečetli, se už neposílá.

**Operátor a viewer** mají stejné okno, nabízí ale jen tuto kategorii. Vybírají ze stejných šesti cest včetně telefonu a každý si cestu zapíná sám. O nálezech, souhrnech, službách a reportech jim nikdy nic nepřijde. Omezení na stroje u zpráv nehraje roli, jen diskuse u nálezu, který vidět nesmí, se vynechá.

- **Home Assistant** mohou použít jen na serveru, který [povolil správce](../admin/channels.md#stroje-ve-vnitrni-siti). Okno povolené servery vypíše, nebo řekne, že zatím žádný není. Adresa je pak jen `http(s)://server:port`, bez cesty.
- **Administrátorovi, ze kterého se stane operátor,** cesty zůstanou a co o nálezech čekalo na odeslání, se zahodí. Home Assistant funguje dál, jen když je jeho server povolený. Když se stane znovu administrátorem, nálezy chodí podle dřívějšího nastavení.

## Seskupování

Když najednou přijde série hlášení (restart, výpadek sítě), nechodí desítky zpráv:

- první zpráva odejde **hned**,
- další během **2 minut** se sesbírají a odejdou **jednou zprávou**,
- kritické jdou hned, ale nejvýš **3 za okno** — i záplava chybně kritických se tak seskupí.

## Denní souhrn

Jedna zpráva denně (výchozí v **8:00**, správce může změnit) se vším, co jste poslali „do souhrnu“: údržba, predikce a detektory přepnuté na Denní souhrn. Kritická hlášení do souhrnu nikdy nejdou — ta chodí hned. Nálezy, které jsou v době odeslání vyřešené, se vynechají; když žádný nezbude, souhrn nepřijde.

## Jak vypadá zpráva

```
⚠️ [Sentinel] Podezřelá aktivita — web-01
Změnil se 1 soubor: deploy
Kdo tam byl: jdoe z 192.0.2.10, klíč Ab1Ab1Ab…
Kdy: 27. 12. 2026 15:22
Kde: /etc/sudoers.d
Bezpečnost — závažnost: vysoká
```

Nadpis říká, která kontrola to našla a kde. V telefonu je nadpisem to, co se stalo, když se to vejde do 60 znaků, jinak název kontroly a celý text je pod ním. Časy jsou místní, dnešní bez data. Pod ním je, co se stalo, nejvýš čtyři údaje a čtyři položky; zbytek je v nálezu. Nález, který Sentinel neumí rozebrat, zůstane větou.

## Historie odeslaných

Tlačítko **Odeslané notifikace** (dole v Moje notifikace) ukazuje, co a kdy vám Sentinel poslal za posledních 30 dní, včetně neúspěšných pokusů. Když zpráva nedorazí, tady zjistíte, jestli ji Sentinel vůbec odeslal. *Odesláno* znamená, že zprávu převzal příjemce, ne že jste ji viděli.

### Nedoručené zprávy

Když příjemce neodpovídá, jde kritický nález záložní cestou, pokud jste ji zvolili; v textu pak stojí, že hlavní cesta selhala. Jinak zpráva počká a Sentinel to zkusí znovu po 30 sekundách, 2, 5 a pak každých 15 minut.

- Zpráva čeká **nejvýš 24 hodin**, i přes restart Sentinelu; ukládá se ještě před odesláním. Pak se zahodí a log řekne, kolik jich bylo.
- Čeká **nejvýš 500 zpráv**. Když je jich víc, zahazují se napřed nejstarší nekritické. Kritické se také posílají před ostatními.
- Jakmile odpoví, přijde všechno, co čekalo, **jednou zprávou**: napřed kritické nálezy, nejvýš 15 řádků a počet zbylých. Reporty chodí zvlášť. Jednotlivá zpráva opožděná aspoň o 10 minut uvede, kdy vznikla.
- Když cestu vypnete, čekající zprávy pro něj se zahodí.

Platí to pro všechny cesty i pro kanál Teams. Služba pro aplikaci pak přijatou zprávu drží až 7 dní, než se telefon připojí.

!!! tip "Nedostávám nic"
    1. Je vyplněná a zapnutá nějaká cesta? Dorazila zpráva z **Poslat test**?
    2. Máte roli admin nebo superadmin? Ostatním chodí jen zprávy od lidí.
    3. Není kategorie na „Jen kritické“ a nejste v tichých hodinách?
    4. Má kategorie v tabulce **Kudy to chodí** hlavní cestu?
    5. V aplikaci v telefonu: co říká její rozvrh a nechá ji Android běžet? Viz [Aplikace](../components/app.md#reseni-potizi).
    6. Podívejte se do **Odeslaných notifikací**.
