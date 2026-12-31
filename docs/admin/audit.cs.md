# Audit a relace

Kdo co udělal ve Sentinelu, v logu, který ukáže, když ho někdo změnil. **Jen superadmin.** Menu **Nástroje → Audit (kdo co udělal)**.

## Co se zapisuje

| Druh | Příklady |
|---|---|
| nastavení | změny a obnovy konfigurace, integrace, pravidla notifikací, SSH klíče, prompty, znalostní báze, údržba |
| uživatelé | lokální účty, změny rolí, zapnutí a vypnutí 2FA, nové tokeny a rotace tokenů agentů |
| nálezy | vyřešení, odložení, ignorování, smazání, přijatá rizika v Security Center, schvalování a provedení akcí, reakce agentů |
| přihlášení | úspěšná i neúspěšná přihlášení (s adresou), chyby druhého faktoru, odhlášení, zablokované adresy |
| relace | odvolaná relace nebo všechny relace osoby |
| čtení dat | kdo otevřel detail stroje (postoj, zranitelnosti, seznam balíčků), historii root auditu, exporty, zálohy a samotný audit (ověření, export) |

Záznam říká **kdo** (a jeho role), **z které adresy**, **kdy**, **co** a **s čím**. Nikdy neobsahuje heslo, token ani
načtená data, jen skutečnost, že byla načtena. Co se udělalo klíčem API, nese jméno člověka i klíče, třeba `jan (telefon)`.

## Řetěz

Každý záznam nese otisk předchozího. Úprava, vložení nebo smazání záznamu řetěz od toho místa přeruší a **Ověřit
integritu** řekne kde („záznam byl změněn“, „záznam byl odstraněn nebo vložen“). Log je ve vlastním databázovém souboru
(`<state db>_audit.db`). Záznam useknutý z úplného **konce** žádné přerušení nezanechá, proto se jednou za hodinu
zapamatuje a do logu aplikace zapíše hlava řetězu (`audit checkpoint: n=… head=…`); ověření kontroluje, že záznam, který
byl hlavou při posledním kontrolním bodu, je pořád na místě. Log aplikace držte tam, kam útočník s přístupem k databázi
nedosáhne (centrální log server), a důkaz přežije i přepsaný databázový soubor.

Co okno nabízí: hledání (text, ne vzor), filtr podle druhu, stránkování, **CSV** (buňky začínající `=`, `+`, `-` nebo
`@` se escapují, aby je tabulkový procesor nespustil) a **Ověřit integritu**.

## Relace

**Nastavení → Aktivní sessions** ukáže, kdo je přihlášen (adresa, poslední aktivita). **Revoke** ukončí jednu relaci, tlačítko
vedle něj ukončí **všechny relace té osoby** a **Odhlásit všechny ostatní** ukončí všechny relace kromě vaší (po podezření
na únik). Každé z toho se zapíše do auditu.

## API

| Metoda | Cesta | Role | Popis |
|---|---|---|---|
| GET | `/api/audit` | superadmin | `kind`, `actor`, `q`, `since`, `limit`, `offset`; řádky a celkový počet |
| GET | `/api/audit/verify` | superadmin | projde řetěz: `ok`, `n`, `bad_id`, `reason` |
| GET | `/api/audit/export.csv` | superadmin | filtrované řádky jako CSV |
| POST | `/api/sessions/revoke_user` | superadmin | `{username}`: všechny relace účtu kromě volajícího |
| POST | `/api/sessions/revoke_others` | superadmin | všechny relace kromě volajícího |
