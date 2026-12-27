# Sentinel App (Android)

![app](../assets/visuals/app.png)

Sentinel App je **klient pro Android**: nálezy, AI chat, agenti a fronta akcí v telefonu. Mluví se stejným serverem jako webové UI, přes jeho REST API.

!!! warning "Aplikace zaostává za serverem"
    Aplikace je ve verzi **2026.12.006**. Vydání 2026.12 opravila připojení (přihlašovací údaje u spojení Socket.IO, žádná přednastavená adresa serveru) a upozornění na nové nálezy na pozadí a přidala motivy ze Sentinelu a čtecí obrazovky Zranitelnosti, Security Center a Aegis sondy (Více → Bezpečnost). APK se z repozitáře nesestavuje ani nevydává. Jinak je funkčně stále na úrovni 2026.06.022 a pozdější vydání Sentinelu nesleduje. Co umí, shrnuje [Co aplikace umí](#supports). Novější funkce — záložka Přehled, kategorie a historie notifikací, Predikce & Trendy s předpověďmi, karta hostu, vestavěná dokumentace — jsou **jen ve webovém UI**. Na telefonu funguje i webové UI (mobilní rozvržení, z prohlížeče jde nainstalovat jako aplikace).

## K čemu to je

- Rychlý pohled, co je špatně, když nejste u počítače.
- Potvrdit, odložit nebo ignorovat nález z kapsy.
- Schválit čekající akci z fronty.
- Přímé zprávy mezi administrátory, kteří jsou online.

Pro spolehlivé upozornění, když se něco rozbije, nastavte [notifikační kanály](../admin/channels.md) Sentinelu — nezávisí na tom, jestli aplikace běží.

## Jak to funguje

```mermaid
flowchart LR
    subgraph Telefon
        UI["Obrazovky aplikace"]
        BG["Služba na pozadí<br/>(volitelná, 24/7)"]
    end
    UI -->|"REST každých 30 s<br/>X-API-Key nebo jméno+heslo"| S["Sentinel"]
    BG -->|"Socket.IO (X-API-Key nebo jméno+heslo)<br/>přítomnost každých 60 s"| S
    S -->|"new_issue, přímé zprávy"| BG
```

1. **Přihlášení.** Zadáte URL serveru (přednastavená adresa není — pole začíná `https://`), jméno a heslo. Aplikace je ověří na `/api/status_check`.
2. **API klíč.** Když klíč nezadáte, aplikace si zkusí vytvořit vlastní (`mobile-<zařízení>`). Sentinel to dovolí jen **superadminovi**; u ostatních rolí aplikace posílá jméno a heslo s každým požadavkem.
3. **Obnovování.** Dokud aplikace běží, stahuje nálezy každých **30 sekund** (nastavitelné 10–120 s). Po dvou neúspěších za sebou přejde do režimu **offline**: přehled zešedne, objeví se pruh *SPOJENÍ ZTRACENO — OFFLINE* a zobrazí se poslední data z mezipaměti. Neodhlásí vás.
4. **Upozornění na kritické nálezy** při otevřené aplikaci vznikají z tohoto obnovování: když přibude nový kritický nález a *Systémové notifikace* jsou zapnuté, telefon ukáže notifikaci.
5. **Služba na pozadí** (volitelná) drží spojení Socket.IO, každých 60 s hlásí, že jste online (v připojených klientech jste jako *(Mobil)*), a doručuje **přímé zprávy** od ostatních adminů jako notifikace. Od aplikace 2026.12.002 (se Sentinelem 2026.12.080 a novějším) poslouchá i událost Socket.IO `new_issue` a ukáže notifikaci u každého nového nálezu, i když je aplikace zavřená. Nálezy kanálu ROOT dostávají jen spojení superadminů. Sentinel spojení přijme jen s přihlášením, takže aplikace posílá v hlavičkách spojení svůj API klíč (`X-API-Key`) nebo jméno a heslo (Basic). Přímé zprávy smějí posílat jen admini a superadmini.

## Instalace

### 1. Získejte APK

Hotový soubor `sentinel_client-latest.apk` je ve složce `release/` repozitáře **sentinel-app**. Nebo si ho sestavte sami (Flutter SDK):

```bash
flutter pub get
flutter build apk --release --no-tree-shake-icons
# výsledek: build/app/outputs/flutter-apk/app-release.apk
```

### 2. Nainstalujte ho do telefonu

1. Zkopírujte APK do telefonu (kabel, cloud, e-mail sobě).
2. Otevřete ho. Android se zeptá, jestli povolit **instalaci neznámých aplikací** pro aplikaci, kterou jste ho otevřeli (správce souborů, prohlížeč) — povolte.
3. Potvrďte instalaci. Na Androidu 13 a novějším povolte notifikace, až se zeptá.

Aplikace není v Google Play — aktualizace se instalují stejně, přes starou verzi.

### 3. Připravte API klíč (doporučeno)

Ve webovém UI: **Nastavení → REST API klíče** → název (např. `telefon-jnovak`), scope a případně platnost. Klíč se zobrazí **jen jednou**. Scopy a kdo je smí vydat, popisuje [Přístup a role](../admin/access.md#api-klice).

| Chcete | Scope |
|---|---|
| jen číst nálezy | `read` (nebo `read:root`, když chcete vidět i kanál Root) |
| i potvrzovat, ignorovat, schvalovat akce | `write` (vydá jen superadmin) |

### 4. Přihlaste se

1. **Server URL** — např. `https://sentinel.example.com` (nebo `http://192.0.2.10:5050` uvnitř vaší sítě).
2. **Uživatelské jméno** a **Heslo** — váš účet v Sentinelu. Jsou povinné vždy.
3. Volitelně klepněte na **Rozšířené nastavení** a vložte **API klíč**. Když je *Rozšířené nastavení* otevřené, pole klíče je povinné — bez klíče ho zase zavřete.
4. Klepněte na **Přihlásit**.

!!! tip "Server s vlastním certifikátem"
    Používá-li Sentinel certifikát podepsaný sám sebou, aplikace ukáže **Neznámý certifikát serveru** s jeho otiskem. Porovnejte ho se serverem a klepněte na **Důvěřovat**. Od té chvíle aplikace přijímá **jen tento** certifikát — když se změní, zeptá se znovu.

!!! warning "Dvoufázové ověření"
    Se zapnutým 2FA se cesta přes jméno a heslo odmítne (neumí se zeptat na kód). Přihlaste se s **API klíčem** — klíč se ověřuje přednostně, takže přihlášení pak projde.

Po prvním přihlášení aplikace nabídne **odemykání biometrikou** (otisk prstu / obličej). Je volitelné; bez něj se aplikace otevře rovnou s uloženým přihlášením.

## Konfigurace

Vše se nastavuje v záložce **Nastavení** aplikace:

| Nastavení | Výchozí | Význam |
|---|---|---|
| Jazyk | jazyk telefonu | čeština / angličtina |
| Tmavý režim | — | světlý / tmavý motiv |
| Biometrika | vypnuto | odemknutí otiskem nebo obličejem při spuštění |
| Systémové notifikace | vypnuto | notifikace při každém novém kritickém nálezu |
| Běh na pozadí 24/7 | vypnuto | služba na pozadí: přítomnost online, nové nálezy a přímé zprávy i se zavřenou aplikací (víc baterie) |
| Testovat notifikace | — | tlačítko, které ukáže zkušební notifikaci |
| Interval obnovování | 30 s | 10 / 15 / 30 / 60 / 120 s |
| API klíč | — | změna nebo odebrání uloženého klíče |
| Odhlásit | — | smaže uložené heslo (URL, jméno a API klíč zůstanou) |

!!! warning "Co telefon ukládá"
    Aplikace si v soukromém úložišti drží URL, jméno, **heslo** a API klíč. Když telefon ztratíte, smažte jeho klíč ve webovém UI (**Nastavení → REST API klíče**) a změňte heslo.

## Běžné použití

### Spodní lišta

| Záložka | Co tam najdete |
|---|---|
| **Status** | přehled: počty kritických / varovných nálezů, agenti online/offline, doba běhu, rozložení podle detektorů, poslední nálezy |
| **Chat** | AI chat se Sentinelem |
| **Root** | root audit — root relace |
| **Agenti** | seznam a detail agentů |
| **Alarmy** | uzly sentinel-alert |
| **Akce** | fronta navržených akcí — obnovuje se každých 5 s |
| **Analytika** | predikce (starší pohled) |
| **Info** | připojení klienti; přímá zpráva jinému adminovi |
| **Nastavení** | viz výše |
| **Více** | vše ostatní, ve skupinách (níže) |

### Více

| Skupina | Obrazovky |
|---|---|
| Monitoring | prohlížeč logů, historie zdraví, třídění, reporty, teplotní mapa, historie nálezů, topologie, mapa, analytika |
| Akce | audit akcí, povolené příkazy, SSH, report |
| Incidenty | ignorované, pravidla odložení a potlačení, falešné poplachy, vzory |
| Systém | historie konfigurace, historie, changelog, notifikace, integrace, detektory, fronta, RAG |
| Správa | znalostní báze, uživatelé, HW zařízení, šablony komentářů, API klíče, editor konfigurace, systémové chyby, relace, SSH klíč, graf detektorů, štítky, auditní stopa, wiki, globální hledání, prompty |

### Detail nálezu

Klepněte na nález. V záhlaví je řada akcí (posouvá se do strany): **Autofix**, potvrdit, ignorovat, smazat, označit jako falešný poplach, odložit, přiřadit, komentáře, štítky, závislosti, podobné nálezy, sloučit, AI souhrn a korelace. Akce správce potřebují správnou roli (nebo klíč se správným scopem).

### Co aplikace umí { #supports }

| Funkce Sentinelu | V aplikaci |
|---|---|
| Nálezy: seznam, detail, potvrzení, odložení, ignorování, smazání, komentáře, štítky | ano |
| AI chat, návrh Autofix, AI souhrn a korelace | ano |
| Fronta akcí: spustit, upravit, označit jako zkontrolované, smazat | ano |
| Agenti, root audit, uzly sentinel-alert, HW zařízení | ano |
| Ignorované nálezy (seznam, zrušení) | ano |
| Záložka Přehled, centrum událostí, historie notifikací | ne — webové UI |
| Osobní nastavení notifikací a kategorie (Údržba, Predikce …) | ne — webové UI |
| Predikce & Trendy s předpověďmi a detailem stroje | ne — aplikace má jen starší pohled na predikce |
| Přehled AI uživatelů, karta hostu, vestavěná dokumentace | ne — webové UI |

## Řešení potíží

| Příznak | Příčina | Co dělat |
|---|---|---|
| *Přihlášení selhalo: Neplatné údaje* | špatné jméno/heslo, nebo URL vede na přihlašovací stránku místo API | zkontrolujte URL (včetně `https://` a portu) a účet |
| Tlačítko přihlášení nic nedělá, pole je označené jako povinné | *Rozšířené nastavení* je otevřené s prázdným API klíčem | zavřete ho nebo vložte klíč |
| Přihlášení selže se správným heslem | účet má 2FA | přihlaste se s API klíčem |
| Znovu se objevuje *Neznámý certifikát serveru* | certifikát serveru se změnil | porovnejte nový otisk a pak **Důvěřovat** |
| Přehled šedý, *SPOJENÍ ZTRACENO — OFFLINE* | dvě neúspěšná obnovení za sebou (síť, VPN, server neběží) | zkontrolujte síť; aplikace se sama vzpamatuje při dalším úspěšném obnovení |
| Pomalé načítání, „blikání“ online/offline | bez klíče se u každého požadavku ověřuje jméno a heslo (LDAP) | použijte API klíč |
| Nepřišla notifikace o kritickém nálezu | *Systémové notifikace* vypnuté; se zavřenou aplikací navíc vypnutý běh na pozadí 24/7, nebo server starší než 2026.12.080 (bez události `new_issue`) | zapněte je, zapněte běh na pozadí 24/7, aktualizujte Sentinel; pro spolehlivá upozornění použijte [notifikační kanály](../admin/channels.md) |
| Přímé zprávy nechodí se zavřenou aplikací | běh na pozadí 24/7 je vypnutý, nebo ho systém kvůli baterii zastavil | zapněte ho; vyjměte aplikaci z optimalizace baterie |
| Přímé zprávy nedorazí nikdy | odesílatel není admin ani superadmin, nebo je aplikace starší než 2026.12.001 a připojuje se bez přihlášení (Sentinel to od v2026.12.075 odmítá) | posílejte z účtu admina; aktualizujte aplikaci |
| Obrazovka ukazuje prázdné hodnoty nebo `?` | obrazovka používá API, které se v novějších verzích Sentinelu změnilo | tuto funkci používejte ve webovém UI |
| Akce vrací chybu | role nebo scope klíče nedovoluje zápis | použijte klíč se scopem `write` nebo účet s rolí admin |
