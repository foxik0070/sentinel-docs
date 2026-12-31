# Oprávnění a rozsah strojů

Kdo smí co vidět a u kterých strojů. Od Sentinelu 2026.12.198 je funkce vždy zapnutá, sama ale nikoho neomezuje: každý uživatel,
i nový, vidí všechno, co dovoluje jeho role, dokud ho superadmin neomezí.

## Model

U každého uživatele se nastavují dvě věci (uživatelská nabídka → **Správa rolí**, řádek uživatele, **Upravit**; jen superadmin):

- **Oprávnění**: která okna a funkce smí používat.
- **Rozsah strojů**: které stroje a clustery smí vidět.

| Oprávnění | Otevírá |
|---|---|
| `overview` | přehled, počty v záhlaví a v nabídce, stav. Přehled ukazuje i **seznam nálezů** na strojích, které uživatel smí vidět, i bez `incidents.read` |
| `incidents.read` | seznamy a detail nálezů, historie |
| `incidents.act` | potvrzovat, komentovat a štítkovat nálezy (ignorování a mazání zůstává roli) |
| `agents` | agenti a stroje, telemetrie, topologie, mapa |
| `vulns` | Zranitelnosti a Security Center |
| `root` | root audit a root nálezy |
| `infra` | infrastruktura (Overwatch, zařízení, Aegis) |
| `reports` | grafy a reporty |
| `ai` | chat a AI analýzy |
| `export` | exporty a CSV |
| `reactions` | schvalování a provádění reakcí a akcí |
| `forensics` | forenzní hledání |
| `admin` | nastavení, logy a audit (co smí měnit, dál určuje role) |

Uživatelé, role a cizí klíče API zůstávají roli (`superadmin`). Osobní věci (vlastní notifikace, [zprávy](../user/messages.md),
2FA, motiv, jazyk, relace) má každý uživatel vždy.

Příkazy v [chatu AI](../user/chat.md) potřebují kromě `ai` i stejné oprávnění jako okno, které ukazuje totéž.

Oprávnění otevře okno, nikdy nedá víc než role: `viewer` s `incidents.act` pořád nemění žádné nastavení. `superadmin` omezit
nejde. Alert se otevře jen roli `admin` nebo `superadmin`; kdo má omezení, potřebuje k němu i `infra`.

## Okno uživatelů

Jeden krátký řádek na uživatele: role, co vidí a poslední přihlášení; zbytek se ukáže po rozbalení. Okno má hledání, filtr podle
role a počet. Změna i odebrání role se nejdřív zeptá a člověka odhlásí.

**Upravit** otevře omezení:

1. **Stroje**: *Vidí všechny stroje*, i ty, které teprve přibudou, nebo *Vidí jen vybrané*. Okno nabízí clustery a stroje, které
   server zná, a umí v nich hledat; vzory jmen jsou pod *Vzory jmen (pro pokročilé)*.
2. Sentinel hned řekne, **které stroje uživatel uvidí** a které jméno nic neodpovídá. Stejné pravidlo pak hlídá data.
3. **Okna a funkce**: *Vše, co dovoluje role*, nebo jen vybrané. Začít pomůžou pojmenované sady: *Minimum*, *Správce clusteru*
   (přehled, incidenty s potvrzováním, agenti, zranitelnosti, reporty), *Vše*.
4. **Uložit** platí hned, i pro otevřené stránky. **Vrátit na vše** omezení zruší.

Omezený člověk si v uživatelské nabídce přečte, co vidí. Zavřená okna v nabídce nejsou a zkratka na ně řekne proč.

## Rozsah strojů

Jeden vzor na řádek: jméno stroje (`login*`, `web1.example.org`; `*` a `?` fungují, na velikosti písmen nezáleží) nebo cluster
(`cluster:alpha`). Nález, stroj, zranitelnost, root relace nebo hlásič mimo rozsah pro uživatele **neexistuje**: chybí
v seznamech, počtech, hledání, živých událostech i notifikacích a přímá adresa odpoví *nenalezeno*. Nálezy bez stroje (vlastní
nálezy Sentinelu, RT tikety, sonda) uživatel s rozsahem strojů nevidí.

Nález nebo zpráva o více strojích se ukáže jen tomu, kdo smí vidět všechny.

Co ukazuje všechny stroje najednou, zůstává uživateli s rozsahem strojů zavřené, ať má oprávnění jakákoli: chat s AI, reporty,
grafy a předpovědi, exporty, reakce, forenzní hledání, blacklist, Alert, audit, zálohy a nastavení.

Samotné oprávnění `agents` ukáže stroje bez jejich nálezů. Vše, co se ptá AI, potřebuje `ai`; postmortem se bez něj sestaví ze
šablony. Root nálezy i jejich počty potřebují `root`, i u administrátora.

Živé události (Socket.IO) a notifikace se řídí stejným pravidlem: osoba s rozsahem strojů dostává jen události a notifikace
svých strojů a žádné pravidelné reporty, které pokrývají všechny stroje. Zpráva, která čekala, se před odesláním kontroluje znovu.

Když Sentinel omezení z databáze nepřečte, omezený člověk nevidí nic a nic mu nepřijde, místo aby viděl všechno.

## API klíče

I klíč může mít rozsah strojů (uživatelské menu → **Správa rolí**, oddíl **Moje API klíče**, pole *Stroje/clustery*, nebo `hosts` v
`POST /api/apikeys`). Klíč pak vidí jen tyto stroje, ať smí jeho vlastník cokoli; platí stejná pravidla jako u osoby. Klíč bez
rozsahu vidí to, co jeho vlastník. Uživatel s rozsahem strojů klíče vytvářet nesmí.

!!! warning "Klíče, u kterých jsou zapsané stroje"
    Před verzí 2026.12.198 se stroje u klíče nebraly v úvahu tam, kde byla funkce vypnutá. Teď platí všude; po aktualizaci si klíče
    zkontrolujte.

## Konfigurace

Nastavovat není potřeba nic. V `config.yaml` jde změnit:

```yaml
user_scope:
  enabled: true            # výchozí true; false omezení vypne, každý vidí, co dovoluje jeho role
  new_users: minimal       # noví uživatelé začnou s přehledem a nálezy a bez strojů; bez tohoto řádku vidí vše
```

**Aktualizace ze starší verze:** omezení uložená v době, kdy byla funkce vypnutá, neplatí, dokud je superadmin neotevře a neuloží.
Okno uživatelů je vyjmenuje.

Vše se zapisuje do [auditu](audit.md) (`user_perms_set`, `user_perms_reset`).

## Jak se to kontroluje

Každá cesta aplikace má místo v tabulce (jaké oprávnění a zda jde o data strojů). Cesta, kterou nikdo nezařadil, je pro omezeného
uživatele **zavřená** a test selže, když nějaká chybí. Druhý test zavolá každou cestu `GET` jako osoba a jako klíč s rozsahem
strojů, s daty jiného stroje podstrčenými všude, a selže, pokud některá odpověď obsahuje jejich stopu.

## API

| Metoda | Cesta | Role | Popis |
|---|---|---|---|
| GET | `/api/users/perms` | superadmin | uživatelé s oprávněními a rozsahem, seznam oprávnění, pojmenované sady, zda je funkce zapnutá |
| POST | `/api/users/perms` | superadmin | `{username, perms, scope}` nebo `set` místo `perms`; `null` znamená vše |
| POST | `/api/users/perms/preview` | superadmin | `{scope}`: které stroje otevře, nic se neuloží |
| DELETE | `/api/users/perms/<user>` | superadmin | zpět na vše, co dovoluje role |
