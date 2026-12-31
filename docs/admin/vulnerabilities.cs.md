# Zranitelnosti

Které známé zranitelnosti postihují software nainstalovaný na vašich strojích a které z nich už mají opravu.
Jen pro administrátory: výsledek je mapou útočné plochy.

## Jak to funguje

1. Agent vypíše nainstalované balíčky (název, verze, architektura a u Debianu a Ubuntu zdrojový balíček). Seznam pošle,
   když se změnil, po startu a nejméně jednou denně; jinak jen krátký otisk. **Na stroji se nic nemění.**
2. Sentinel si veřejná data stahuje **sám**, jednou denně (Ubuntu jednou týdně, viz níže), a drží je v samostatném databázovém souboru
   (`<state db>_vulns.db`): upozornění OSV pro systémy, které opravdu provozujete, seznam zranitelností zneužívaných
   v praxi od CISA (KEV) a skóre pravděpodobnosti zneužití EPSS. Nic o vašich strojích se neodesílá; stahování používá
   obecný user agent.
3. Sentinel porovná každou nainstalovanou verzi s verzí, která problém opravuje, podle pravidel správce balíčků
   (řazení rpm a dpkg včetně epoch a `~`) a výsledek ukáže v **Bezpečnost → Zranitelnosti**.

| Systém | Zdroj dat |
|---|---|
| Debian | OSV, soubor `Debian` (všechna vydání); porovnává se **zdrojový** balíček |
| Ubuntu LTS | OSV, soubor `Ubuntu` (všechna vydání), stahuje se týdně; porovnává se **zdrojový** balíček |
| Rocky Linux | OSV `Rocky Linux:<major>` |
| Red Hat Enterprise Linux | OSV `Red Hat:enterprise_linux:<major>::*` (všechny repozitáře daného vydání) |
| cokoli jiného | uvedeno jako „bez zdroje dat“; nic se nehodnotí |

**RHEL a podverze** (Sentinel 2026.12.181 a novější):

* oprava obsažená v sestavení nainstalované podverze (i z rozšířené podpory) se už nepočítá kvůli opravě v pozdější
  podverzi; když podverze žádnou opravu nemá, nález zůstává;
* oprava jen v jiném proudu modulu (např. MariaDB 10.11 při nainstalované 10.3) zůstává jako nález **bez opravy**;
* seznamy symbolů jádra (`kernel-abi-stablelists`) se neposuzují.

### Data pro Ubuntu

Jediný udržovaný soubor pro Ubuntu má asi 1 GB, proto se s ním zachází jinak (Sentinel 2026.12.177 a novější):

* stahuje se **jednou týdně** a importuje ho samostatný proces s nejnižší prioritou procesoru i disku, který po
  skončení paměť vrátí;
* po dobu běhu potřebuje vedle databáze asi **2 GB volného místa**; databáze naroste zhruba o **120 MB na každé vydání
  Ubuntu**;
* nezdařený pokus ponechá stará data, nezdrží ostatní systémy a zopakuje se za den;
* bez stroje s Ubuntu se nic nestahuje.

Od verzí 2026.12.176 (Debian) a 2026.12.177 (Ubuntu) se čtou udržované soubory; dřívější soubory po vydáních se od
října 2024 neaktualizují. Po upgradu může přibýt nálezů bez opravy: dřív chyběly.

## Zapnutí

Na každém stroji v konfiguraci agenta (potřebuje agenta 2026.12.055 nebo novější):

```yaml
checks:
  inventory:
    enabled: true
    interval_hours: 6      # jak často se seznam čte (nejméně 1)
```

Sentinel nepotřebuje nic: bez sekce `vulnerabilities` je zapnutý a data stahuje jen pro systémy, které poslaly seznam.
Stroj se Sentinelem musí dosáhnout na adresy pro stažení (nebo použijte nastavení níže).

## Jak číst okno

* Jeden řádek na každý stroj s agentem. Stroj, který neposlal seznam balíčků (inventář je tam vypnutý), je v seznamu
  také a říká to, aby se stroj bez dat nepletl se strojem, který je v pořádku.
* Jeden řádek na stroj: počty podle závažnosti, kolik je v **KEV** (zneužívá se v praxi: opravte jako první) a kolik
  má opravu.
* Po otevření stroje seznam: CVE, závažnost, balíček, nainstalovaná a opravená verze, EPSS (pravděpodobnost zneužití
  v příštích 30 dnech). Výchozí filtr ukazuje, co **lze opravit**; „oprava zatím není“ znamená, že ji distribuce
  nevydala.
* Pořadí: nejdřív KEV, pak závažnost, pak EPSS.

Co je dobré vědět:

* Hodnotí se jen **běžící jádro** (`uname -r`); starší jádro, které zůstalo nainstalované, nález není. Hlavičky
  jádra a vývojové balíčky se nehodnotí nikdy (nejsou to spouštěný kód).
* Více balíčků jednoho jádra se počítá jako jeden nález.
* Zranitelnost se u balíčku ukáže **jednou**, s nejnovější opravou, i když ji uvádí víc repozitářů.
* Závažnost je ta, kterou uvádí distribuce (Important, Moderate … nebo urgence Debianu pro dané vydání). Kde žádnou
  neuvádí, odvodí se ze skóre CVSS 3.x upozornění (od 9,0 kritická, 7,0 vysoká, 4,0 střední, níž nízká). Co nemá ani
  jedno, se ukáže jako **bez hodnocení**: zdroj to prostě nehodnotí. Mnoho záznamů u Debianu je „nízkých“ nebo bez
  opravy, kterou už nikdy nedostanou.
* Balíčky modulů RHEL 8: upozornění opravené v *modulovém* sestavení se použije jen na modulové sestavení se stejným
  úvodním číslem verze. Větve lišící se jen druhým číslem (perl 5.26 a 5.30) se nerozlišují, takže tam může být pár
  falešných nálezů.
* Balíček nainstalovaný z jiného vydání (třeba bookworm na trixie) se posuzuje podle vydání stroje a může se ohlásit
  jako zranitelný, i když není.

Stroj, který **7,5 dne** neposlal seznam balíčků (například zrušený kontejner), vypadne z výsledků, počtů i příznaků
v Security Center (2026.12.178). Nic se nemaže; s dalším hlášením se vrátí.

## Stránka jedné zranitelnosti

Každé CVE v seznamech zranitelností, v Security Center stroje a na záložce **Podle CVE** je odkaz. Otevře stránku té
zranitelnosti: závažnost, pravděpodobnost zneužití (EPSS), zda je na seznamu CISA aktivně zneužívaných (KEV),
**popis**, vaše stroje, které ji mají (klik otevře stroj v Security Center), opravené verze podle distribuce, advisory
a tlačítka na **cve.org** a **NVD** (i další odkazy z advisory).

Dlouhý popis se v lokálních datech nedrží (jen jednořádkové shrnutí). Stahuje se **na vyžádání** z API OSV
(`api.osv.dev`; posílá se jen id) a ukládá do cache. Offline, nebo s `fetch_details: false`, stránka ukáže lokální
shrnutí a řekne to.

Okno má dva pohledy: **Stroje** a **Podle CVE** (každé CVE, které postihuje aspoň jeden stroj, a kolik).

- **Dlaždice přehledu** (kritická, vysoká, střední, nízká, KEV, lze opravit, zatím bez opravy): klik otevře seznam podle CVE
  s tímto filtrem.
- **Stav opravy:** *Lze opravit* (distribuce vydala opravenou verzi, aktualizujte balíček), *Zatím bez opravy* (není na co
  aktualizovat; sledujte vydání nebo zmírněte riziko vypnutím služby či omezením přístupu) a *Vše*, každé s počtem. Totéž
  ovládání, spolu s filtry závažnosti (s počty), KEV a hledáním, je v pohledu jednoho stroje a na záložce **Zranitelnosti**
  stroje v Security Center.
- **Jeden nález na řádek:** závažnost, CVE s popisem, balíček s tím, na co aktualizovat (`nainstalováno → opraveno`)
  a pravděpodobnost zneužití (pruh EPSS). **Seskupit podle balíčku** ukáže jeden řádek na balíček (kolik CVE jedna
  aktualizace uzavře); klik ho rozbalí.
- Řazení podle sloupců, CSV, načítání dalších řádků, hlavičky, které zůstanou vidět při rolování.

## Nastavení (`vulnerabilities`)

| Klíč | Výchozí | Význam |
|---|---|---|
| `enabled` | `true` | ukládat seznamy a stahovat data; `false` vypne celou funkci |
| `refresh_hours` | `24` | jak často se data stahují (nový druh systému to spustí hned); Ubuntu nejvýš jednou týdně |
| `osv_base`, `kev_url`, `epss_url`, `osv_api` | veřejné adresy | jiné adresy `https://` (lokální zrcadlo) |
| `fetch_details` | `true` | stáhnout dlouhý popis CVE na vyžádání při otevření jeho stránky; `false` = jen lokální data |

Superadmin může stažení spustit tlačítkem **Aktualizovat data**. Na každou zranitelnost se nezakládá nález: tisíce
nálezů by pohřbily všechno ostatní. Dívejte se do okna a do API.

Tlačítko **SBOM** v okně zranitelností (a v detailu jednoho stroje) stáhne balíčky a nalezené zranitelnosti jako soubor CycloneDX 1.5. Jen pro správce.

## API

| Metoda | Cesta | Role | Popis |
|---|---|---|---|
| GET | `/api/vulns/overview` | admin | Stroje s počty; stav dat |
| GET | `/api/vulns/host/<host>` | admin | Nálezy jednoho stroje, nejnaléhavější první |
| GET | `/api/vulns/cves` | admin | Každé CVE postihující aspoň jeden stroj, s počtem strojů |
| GET | `/api/vulns/cve/<id>` | admin | Stránka jednoho CVE nebo id advisory (popis, KEV, EPSS, opravené verze, stroje) |
| POST | `/api/vulns/refresh` | superadmin | Spustit stažení hned |
| GET | `/api/sbom/cyclonedx` | admin | SBOM všech strojů (nebo `?host=`) jako CycloneDX 1.5 JSON, s nalezenými zranitelnostmi |
