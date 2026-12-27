# Oprávnění a rozsah strojů

Kdo smí co vidět a u kterých strojů. Ve výchozím stavu vypnuté: dokud to nezapnete, každý uživatel vidí to, co dovoluje jeho
role, úplně jako dřív.

## Model

U každého uživatele se nastavují dvě věci (**Nastavení → Uživatelé a role**, ikona zámku u uživatele, jen superadmin):

- **Oprávnění**: která okna a funkce smí používat.
- **Rozsah strojů**: které stroje a clustery smí vidět.

| Oprávnění | Otevírá |
|---|---|
| `overview` | přehled, počty v záhlaví a v nabídce, stav |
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

Správa (uživatelé, konfigurace, audit, zálohy, API klíče, integrace) v tabulce není: zůstává roli (`admin`, `superadmin`).
Osobní věci (vlastní notifikace, 2FA, motiv, jazyk, relace) má každý uživatel vždy.

**Výchozí stav podle role**

| Role | Bez nastavení | S nastavením |
|---|---|---|
| `superadmin` | vše, nejde omezit | totéž |
| `admin` | vše | co je nastaveno; bez rozsahu = všechny stroje |
| `viewer`, noví uživatelé | jako před touto funkcí | co je nastaveno; **bez rozsahu = žádný stroj** |

**Nový uživatel** (LDAP i lokální, ne administrátor) dostane při prvním přihlášení minimum: `overview` a `incidents.read`
a žádný stroj, dokud mu superadmin nějaké nepřidá. **Stávající uživatelé si chování ponechají**, dokud jim superadmin něco
nenastaví; zámek u nich ukáže „oprávnění zatím nenastavena“ a **Vrátit na dosavadní chování** nastavení odstraní. Začít
pomůžou pojmenované sady: *Minimum*, *Správce clusteru* (přehled, incidenty s potvrzováním, agenti, zranitelnosti, reporty),
*Vše*.

Správce clusteru je nejlépe `admin` s rozsahem strojů a potřebnými oprávněními. `viewer` je podle role jen ke čtení; oprávnění
`incidents.act` mu dá potvrzování a komentáře, nic, co mění nastavení.

## Rozsah strojů

Jeden vzor na řádek: jméno stroje (`login*`, `web1.example.org`; `*` a `?` fungují, na velikosti písmen nezáleží) nebo cluster
(`cluster:alpha`). Nález, stroj, zranitelnost, root relace nebo hlásič mimo rozsah pro uživatele **neexistuje**: chybí
v seznamech, počtech, hledání, živých událostech i notifikacích a přímá adresa odpoví *nenalezeno*. Nálezy bez stroje (vlastní
nálezy Sentinelu, RT tikety, sonda) uživatel s rozsahem strojů nevidí.

Co se podle strojů rozdělit nedá, je pro uživatele s rozsahem strojů zavřené (administrátora bez rozsahu, ale s méně oprávněními,
drží jen oprávnění): analytiky, předpovědi a reporty počítané přes všechny stroje, exporty, AI chat nad všemi daty, audit, zálohy,
nastavení, API klíče a reakce. Menu ukáže jen to, co smí.

Živé události (Socket.IO) a notifikace se řídí stejným pravidlem: osoba s rozsahem strojů dostává jen události a notifikace
svých strojů a žádné pravidelné reporty, které pokrývají všechny stroje.

## API klíče

I klíč může mít rozsah strojů (**Nastavení → Uživatelé a role → API klíče**, pole *Stroje/clustery*, nebo `hosts` v
`POST /api/apikeys`). Klíč pak vidí jen tyto stroje, ať smí jeho vlastník cokoli; platí stejná pravidla jako u osoby. Klíč bez
rozsahu se chová jako dřív. Uživatel s rozsahem strojů klíče vytvářet nesmí.

## Zapnutí

```yaml
user_scope:
  enabled: true            # výchozí false
  new_users: minimal       # minimal (výchozí) nebo legacy: noví uživatelé dostanou minimum, nebo se chovají jako dřív
```

Zapněte a pak nastavte oprávnění uživatelům, které chcete omezit. Vše se zapisuje do [auditu](audit.md)
(`user_perms_set`, `user_perms_reset`).

## Jak se to kontroluje

Každá cesta aplikace má místo v tabulce (jaké oprávnění a zda jde o data strojů). Cesta, kterou nikdo nezařadil, je pro omezeného
uživatele **zavřená** a test selže, když nějaká chybí. Druhý test zavolá každou cestu `GET` jako osoba a jako klíč s rozsahem
strojů, s daty jiného stroje podstrčenými všude, a selže, pokud některá odpověď obsahuje jejich stopu.

## API

| Metoda | Cesta | Role | Popis |
|---|---|---|---|
| GET | `/api/users/perms` | superadmin | uživatelé s oprávněními a rozsahem, seznam oprávnění, pojmenované sady, zda je funkce zapnutá |
| POST | `/api/users/perms` | superadmin | `{username, perms|set, scope}` |
| DELETE | `/api/users/perms/<user>` | superadmin | zpět na dosavadní chování |
