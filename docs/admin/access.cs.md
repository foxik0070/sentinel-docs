# Přístup a role

## Role

| Role | Co smí |
|---|---|
| **viewer** | číst přehled, nálezy, grafy, dokumentaci |
| **operator** | navíc pracovat s tikety RT |
| **admin** | navíc řešit a ignorovat nálezy, schvalovat akce, nastavení, osobní upozornění, čtecí API klíče, kanál **Root** (přihlášení roota), okno AI, surové soubory logů (prohlížeč logů, analýza logů, logy v kontextu chatu) |
| **superadmin** | navíc správa rolí, registrace agentů, nastavení AI brány, všechny API klíče, povolené příkazy (allowlist), nastavení, která určují, kdo se přihlásí a kam jdou data a příkazy (LDAP, SSH, adresář logů, adresa AI, server MQTT/SMTP), záloha a obnova celého configu |

Kanál **Root** je rolím nižším než admin skrytý všude: v seznamech nálezů, historii, exportech, analytice, kontextu pro AI, detailu podle klíče, v navrhovaných akcích i počtech detektorů. API klíč ho vidí jen s rozsahem `read:root`.

Viewer nemůže komentovat nález. Nastavení nebo odebrání role uživatele odhlásí a odhlášení či zrušení relace ukončí i její živé spojení.

## Jak Sentinel určí roli

```mermaid
flowchart LR
    L["Přihlášení"] --> Q{"Účet z config.yaml?"}
    Q -->|web.username| SA["superadmin"]
    Q -->|web.viewer_username| V["viewer"]
    Q -->|ne| D{"Role uložená v Sentinelu<br/>(okno Role)?"}
    D -->|ano| R["ta role"]
    D -->|ne| G{"Jméno v seznamech<br/>ldap.*_users?"}
    G -->|ano| R2["role podle seznamu"]
    G -->|ne| V2["okno: požádat o roli<br/>(nebo viewer: ldap.default_role)"]
```

- Lokální účet z `web.username` je vždy **superadmin** — kdo má přístup ke configu, má k serveru stejně plný přístup. Tímto účtem nastavíte role ostatním.
- Změna role se projeví **do 5 minut** i přihlášenému uživateli; odhlašovat ho není potřeba.

## LDAP

```yaml
ldap:
  enabled: true
  host: ldap.example.com
  port: 636
  use_ssl: true
  base_dn: dc=example,dc=com
  search_user_dn: ou=people
  user_login_attr: uid
  bind_dn: uid=sentinel,ou=services,dc=example,dc=com   # účet pro vyhledání uživatele
  bind_password: <heslo>
  superadmin_users: [jnovak]
  admin_users: [pdvorak, mmala]
  operator_users: []
  viewer_users: []
```

LDAP účet, který není v žádném seznamu a nemá roli ve Správě rolí, **nemá přístup**: po přihlášení uvidí jen okno s výzvou, ať požádá superadmina o roli, a objeví se ve Správě rolí. Po přidělení role stačí stránku obnovit. `role_request_contact` v sekci `ldap` (e-mail nebo `https://` URL) přidá do okna odkaz. `default_role: viewer` v sekci `ldap` pustí čtení každému účtu z adresáře.

!!! tip "Role bez úpravy configu"
    **Správa → Role** (jen superadmin): u každého uživatele výběr role. Uložená role má přednost před seznamy v configu.

## Dvoufázové ověření (2FA)

Nabídka vašeho účtu → **Druhý faktor (2FA)** (správci také **Správa → Nastavení** → **2FA**): zvolte aktivaci, naskenujte QR kód aplikací (Google Authenticator, Aegis, FreeOTP…) a potvrďte kódem. Při dalším přihlášení se po hesle zeptá na kód. Funguje pro lokální i LDAP účty. Kód platí jen jednou (Sentinel 2026.12.185): pro další přihlášení nebo vypnutí 2FA hned po přihlášení počkejte na další kód.

Správcům ho Sentinel připomíná (od verze 2026.12.198): kdo má roli admin nebo superadmin a nemá druhý faktor, uvidí po přihlášení oznámení s tlačítkem, které otevře nastavení. Zavřením ho v daném prohlížeči odloží o týden. Kontrola stavu k tomu drží jeden nález nízké závažnosti `admins_no_2fa` s počtem takových účtů, bez jmen. Pokud ho [nevyžadujete](#dvoufazove-overeni-2fa) (viz níže), nikdo není zablokován ani omezen. Druhý faktor, který vyžaduje samotný LDAP server, Sentinel nevidí, takže se počítá i takový účet.

**Vyžadování.** Od Sentinelu 2027.01.001 dělá `security.require_admin_2fa_after: RRRR-MM-DD` v konfiguraci (ve výchozím stavu vypnuto) druhý faktor od toho dne povinným:

- před tím dnem oznámení po přihlášení uvádí datum;
- od toho dne může `admin` nebo `superadmin` bez druhého faktoru jen jej nastavit (a odhlásit se): zbytek webu, API se jménem a heslem a živé aktualizace odmítají a samotným heslem nejde spárovat klíč telefonu. Po zapnutí obnovte stránku;
- API klíčů a dříve spárovaných klíčů telefonů se to netýká, rolí `viewer` a `operator` také ne;
- účet, po němž druhý faktor chce jen LDAP server, se počítá jako bez něj a musí si ho nastavit i v Sentinelu;
- hodnota, která není datum, nic nevyžaduje a hlásí ji kontrola stavu.

Natrvalo se nikdo nezamkne: nastavení zůstává dostupné a odstraněním klíče z konfigurace požadavek skončí.

2FA se nastavuje a zapíná jen v prohlížeči. Dokud je zapnuté, nelze ho nastavit znovu. Socket.IO s jménem a heslem se řídí stejnými pravidly jako REST API: účet s 2FA potřebuje přihlášení přes web nebo API klíč a neúspěšné pokusy se počítají do blokace přihlášení.

### Přístupový klíč (passkey) místo kódu

Přístupový klíč (otisk prstu, obličej, telefon nebo bezpečnostní klíč) může při přihlášení nahradit kód (Sentinel 2026.12.201). Heslo se zadává vždy, to klíč nikdy nenahrazuje.

- **Potřebuje** zapnuté 2FA s ověřovací aplikací (zůstává jako záloha) a stránku otevřenou přes HTTPS s důvěryhodným certifikátem a jménem serveru, ne IP adresou.
- **Přidání:** nabídka vašeho účtu → **Druhý faktor (2FA)** → **Přidat klíč**, zadejte název a své heslo. Nejvýš 10 na účet; **Odebrat** chce heslo také.
- **Přihlášení:** po hesle zvolte **Použít přístupový klíč** místo opisování kódu. Klíč funguje jen na adrese, na které vznikl; pro jiné jméno téhož serveru přidejte další.
- Vypnutím 2FA se přístupové klíče smažou. Spravuje je jen přihlášený člověk ve webu, nikdy API klíč.

## API klíče

Pro skripty, monitoring a mobilní aplikaci. **Správa → Nastavení** → **REST API klíče** → zvolte jméno a rozsah. V **Správa → Role** lze klíč navíc omezit na stroje a povolit mu zprávy; platnost se nastavuje jen přes API (`expires_at`). Klíč se zobrazí **jen jednou**.

| Rozsah (scope) | Odpovídá roli | Kdo smí vydat |
|---|---|---|
| `read`, `read:issues` | viewer | admin |
| `read:root` | viewer + kanál Root | admin |
| `read:display` | jen `GET /api/display`, pro [nástěnnou obrazovku](#klic-nastenne-obrazovky) | admin |
| `write`, `write:actions` | admin | superadmin |
| `admin:users` | superadmin | superadmin |

```bash
curl -H "X-API-Key: <klíč>" https://sentinel.example.com/api/v1/issues
```

Klíč nikdy nesmí víc než ten, kdo ho vytvořil: řídí se jeho aktuální rolí, oprávněními a stroji, přestane fungovat, když je jeho účet zakázán nebo zanikne, a se smazáním účtu se smaže. Nesmí se jmenovat jako uživatel, neumí spravovat klíče a nepřihlásí se do Alertu. Ani klíč s `admin:users` nezaloží a nepovýší superadmina ani mu nezmění heslo.

**V záznamech** je klíč veden pod jménem toho, kdo ho vytvořil, a pod svým názvem: `jan (telefon)`. Platí to pro audit, převzaté a vyřešené nálezy, komentáře a příkazy. Klíč bez tvůrce je veden jako `apikey:<název>`.

**Osobní notifikace klíčem změnit nejde**, jen po přihlášení jménem a heslem. Ukradený klíč tak vaše zprávy nepřesměruje.

U každého klíče vidíte, kdy byl vytvořen, kdy naposledy použit a do kdy platí. Nepoužívaný klíč smažte.

### Klíč nástěnné obrazovky {#klic-nastenne-obrazovky}

Obrazovka na zdi drží svůj klíč trvale, proto od Sentinelu 2026.12.202 může mít klíč, který neumí skoro nic: rozsah **`read:display`**. Smí volat jen [`GET /api/display`](../dev/api.md#co-dostane-nastenna-obrazovka); každou jinou adresu i živé události odmítnou. Platí pro něj oprávnění a omezení na stroje jeho tvůrce a právo na zprávy mít nemůže.

Odpověď obsahuje počty, pět nejnovějších kritických a vysokých nálezů, stroje s nejplnějším diskem a teplotou procesoru, službu a čísla z Alertu. Kanál ROOT v ní není a z textů se odstraní IP, MAC a e-mailové adresy. Jména strojů, názvy nálezů a jména ve službě na obrazovce jsou: umístěte ji tam, kde je smí někdo číst.

### Spárování nástěnné obrazovky {#sparovani-nastenne-obrazovky}

Nástěnná obrazovka je samostatná služba [**sentinel-dashboard**](../components/dashboard.md). Od Sentinelu 2026.12.203 a dashboardu 2026.12.002 se nová připojí bez úprav souborů a bez psaní čehokoli na ní: první obrazovka ukáže QR kód a krátký kód, platný 10 minut.

- **Web:** otevřete **Správa → Displeje**, záložku **Přidat displej**, tlačítkem přejděte na její stránku, opište kód, vyberte platnost klíče (365, 90 nebo 30 dní) a zadejte své heslo. Sentinel najde dashboard v místní síti (`avahi-utils` a `avahi-daemon` na obou), jinak se zeptá na adresu.
- **Aplikace:** **Více → Přidat displej**, naskenujte QR kód, vyberte Sentinel a potvrďte otiskem (aplikace 2026.12.014 nebo novější).

Dashboard dostane klíč `read:display` (zrušíte ho v **Správa → Nastavení → REST API klíče**) a tajemství pro schvalování dalších obrazovek. Přidat ho smí jen `admin` nebo `superadmin` bez omezení na některá oprávnění či stroje, nikdy klíčem API. Každé přidání se zaznamená. `dashboard: {pairing: false}` v `config.yaml` to vypne.

**Další obrazovky** připojeného dashboardu se schvalují na `/dashboard/approve` (vede tam **Správa → Displeje**, záložka **Schválit obrazovku**): opište kód obrazovky, zvolte název, režim (veřejná: bez jmen a adres), jazyk a ostatní, zadejte heslo, do 3 minut stiskněte **Pokračovat na dashboard** a potvrďte, která obrazovka žádá. Dashboard nastavený ručně potřebuje v sekci `dashboard` v `config.yaml` `url` a `secret` (aspoň 32 náhodných znaků, stejné jako jeho `secret_file`; `url` musí být `https`).

### Nastavení displejů {#okno-displeje}

**Správa → Displeje** (Sentinel Commander 2026.12.204; `admin` nebo `superadmin` bez omezení) od 2026.12.205 displej mění a odebírá jen `superadmin` nebo ten, kdo ho přidal. Okno vypíše každý nástěnný displej s názvem, posledním ozváním, verzí a adresou a dovolí nastavit:

| Nastavení | Volby |
|---|---|
| Název | vlastní, jinak název klíče |
| Jazyk, velikost textu | jako na displeji, nebo vaše volba |
| Úsporný režim, noční hodiny, zvuk | jako na displeji, zapnuto či vypnuto, nebo zvolené hodiny |
| Animace | otáčení glóbu, pulzy útoků |
| Zobrazuje se | hodiny, nálezy, útoky, služba, stroje, podrobnosti |
| Veřejný režim | bez jmen strojů a lidí; displej umí jen zpřísnit |

**Uložit** nastavení zapíše a displej si ho vyzvedne s dalším dotazem, do půl minuty; jeho klíč dál jen čte. **Odebrat displej** zruší jeho klíč (vlastní, superadmin libovolný). Potřebuje [sentinel-dashboard](../components/dashboard.md) 2026.12.005; starší běží jako dřív a okno to řekne. Když displej ukazuje více Sentinelů, platí nastavení toho, který ho přidal jako první.

## Potvrzení akcí klíčem telefonu {#klic-telefonu}

Akce superadmina chtějí člověka, ale klíč, který má telefon, je nejvýš správce. Posílat s každou akcí heslo s druhým faktorem nejde. Od Sentinelu Commander 2026.12.204 proto [aplikace](../components/app.md#sprava) (2026.12.015) každou takovou akci podepíše klíčem, který telefon neopustí a který Android otevře jen na otisk prstu.

**Registrace, jednou pro telefon a Sentinel:** první taková akce se zeptá na jméno, heslo a s 2FA na kód. Nic jiného se nepřijme, klíč API ani relace; špatné odpovědi se počítají jako neúspěšná přihlášení. Jen `admin` a `superadmin`, každý nejvýš 5 klíčů. Telefon potřebuje bezpečnou čtečku otisků; bez ní aplikace funguje po staru. Server neověřuje, kde klíč vznikl: věří tomu, kdo prošel plným přihlášením.

**Co podpis smí**, s právy, která účet má v tu chvíli:

| Co | Akce |
|---|---|
| Stroje | schválit, odebrat, „smí být vypnutý“ |
| Vlastní relace na webu | seznam, odhlášení |
| API klíče | seznam, zrušení (vlastní, superadmin všechny); nikdy vytvoření |
| Vlastní telefony s aplikací | seznam, zkouška, odebrání |
| Osobní upozornění | zkušební zpráva |
| Zálohy (superadmin) | seznam, **Zálohovat nyní**; stažení, obnova ani smazání ne |
| Nástěnné displeje | [nastavení](#okno-displeje) a odebrání |

Každá jiná adresa ho odmítne. Podpis platí jednou, 60 sekund a jen pro právě tento požadavek.

**Zrušení klíče:** menu vašeho účtu → **Druhý faktor (2FA)** vypíše vaše klíče telefonů; superadmin vidí všechny. Klíč přestane platit i tehdy, když je účet zakázán nebo smazán, změní se heslo nebo se druhý faktor zapne, vypne či nastaví znovu. U účtu LDAP nelze změnu hesla v adresáři poznat: zakažte účet v Sentinelu nebo klíče odeberte. Audit zaznamená `phone_key_add`, `phone_key_delete` a `phone_key_use`.

## Ochrana přihlášení

```yaml
security:
  login_max_attempts: 5      # po 5 neúspěšných pokusech…
  login_ban_time: 300        # …blokace adresy na 5 minut
  whitelist: [127.0.0.1]     # adresy, které se neblokují
```

Od Sentinelu 2026.12.201 se blokace drží v databázi, takže ji restart služby nezruší; skončí po `login_ban_time`. Odkaz ani stránka jiného webu vás už neodhlásí.

Aktivní relace a historii přihlášení najdete v Nastavení (**Aktivní sessions**) a v auditu uživatelů.

## Přihlášení roota přes SSH {#prihlaseni-roota-pres-ssh}

Od agenta 2026.12.126 jsou v root auditu i přihlášení bez terminálu (příkaz přes SSH, kopírování souborů, nasazení): jeden řádek denně pro stroj, adresu a klíč, s počtem přihlášení. Nálezem je jen dvojice adresy a klíče, kterou Sentinel nezná, a to jedním pro všechny stroje. Známé je:

- co stojí v [`deployment_logins`](channels.md) nebo `root_known_external`,
- co stroj ohlásil v prvních 7 dnech (`root_login_learn_days`),
- co jste u nálezu dali ignorovat.

**Naučené dvojice si jednou projděte.** Dříve ukradený klíč, který někdo použije v těchto prvních dnech, se naučí jako každý jiný. Otevřete **Root audit → Naučená přihlášení** a u toho, co neznáte, zvolte **Odmítnout**: další takové přihlášení bude nález. Odmítnutí klíč nezruší, odeberte ho na strojích z `authorized_keys`.
