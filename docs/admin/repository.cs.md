# Repozitář balíčků a vydávání

Podepsané balíčky `.deb` a `.rpm` veřejných komponent jsou na <https://repo.foxik-iot.cz/sentinel>. Tady je, co tam leží, co je podepsané, jak to ověřit a jak se tam verze dostane. Jak repozitář přidat na stroj, popisuje [Instalace](installation.md#1-pridejte-repozitar-balicku).

Komponenty v repozitáři: `sentinel-commander`, `sentinel-agent`, `sentinel-alert`, `sentinel-console`, `sentinel-docs`, `sentinel-ai-gateway`, `sentinel-aegis`, `sentinel-overwatch`, `sentinel-dashboard`.

## Rozložení

| Cesta | Obsah |
|---|---|
| `/index.html` | stručný návod k instalaci |
| `/sentinel-release.asc`, `/FINGERPRINT.txt` | veřejný release klíč a jeho otisk |
| `/sentinel.repo` | definice repozitáře pro `dnf` |
| `/rpm/*.rpm` | balíčky RPM (`noarch`), každý podepsaný uvnitř |
| `/rpm/repodata/` | metadata RPM; `repomd.xml` s podpisem `repomd.xml.asc` |
| `/deb/pool/` | balíčky `.deb` (`all`), každý s odděleným podpisem `.deb.asc` |
| `/deb/dists/stable/` | metadata apt: `InRelease`, `Release` s `Release.gpg`, `main/binary-*/Packages` a `by-hash/` |
| `/sbom/*.sbom.cdx.json` | seznamy závislostí (CycloneDX) |

## Co je podepsané

Vše podepisuje jeden klíč: RSA 4096, *Sentinel Release Signing*, platí do 2028-12-15.

```
A221 EB81 4566 FCCE 99B1  9EBF 240E E2E1 1D07 03AC
```

Otisk porovnejte s touto stránkou nebo s README projektu, ne jen s `FINGERPRINT.txt`: ten soubor přichází ze stejného serveru jako klíč.

| Co | Podpis | Kdo ho ověří |
|---|---|---|
| `.rpm` | uvnitř balíčku | `dnf` s `gpgcheck=1` |
| metadata RPM | `repomd.xml.asc` | `dnf` s `repo_gpgcheck=1` |
| metadata apt | `InRelease`, `Release.gpg` | `apt` se `signed-by`; metadata nesou SHA-256 každého `.deb` |
| samostatný `.deb` | `.deb.asc` | **vy**, když soubor kopírujete ručně |
| `/sbom/`, `index.html`, `sentinel.repo` | žádný | — (chrání je jen HTTPS) |

Soukromý klíč **na serveru repozitáře není**. Server jen vydává statické soubory; balíčky a metadata se podepisují na vydávacím stroji před nahráním. Kdo ovládne server, nevyrobí balíček, který těmito kontrolami projde.

## Ověření staženého souboru

```bash
gpg --show-keys --fingerprint sentinel-release.asc        # nejdřív porovnejte otisk

# RPM
sudo rpm --import sentinel-release.asc
rpm -K sentinel-agent-<verze>-1.noarch.rpm                # musí vypsat "digests signatures OK"

# DEB
gpg --import sentinel-release.asc
gpg --verify sentinel-agent_<verze>-1_all.deb.asc sentinel-agent_<verze>-1_all.deb
```

## Verze

Verze je kalendářní číslo `RRRR.MM.NNN`: rok, měsíc a pořadí v měsíci, pro každou komponentu zvlášť. Číslo za pomlčkou (`-1`) je revize balíčku: roste, když se změnilo jen balení, ne program.

Zveřejněný soubor se nikdy nepřepisuje. **Repozitář drží poslední tři verze každé komponenty**; s novou verzí nejstarší zmizí. Kdybyste se mohli potřebovat vrátit dál, schovejte si nainstalované soubory balíčků: odebraná verze už stáhnout nejde.

## Návrat na starší verzi

Nejdřív si přečtěte historii změn komponenty a zazálohujte data ([Zálohy](backups.md)). Návrat s databází, kterou už novější verze upravila, není otestovaný. Repozitář nabízí poslední tři verze; starší balíček musíte mít ve vlastní kopii.

```bash
# Debian / Ubuntu
apt list -a sentinel-agent
sudo apt-get install sentinel-agent=<verze>-1
sudo apt-mark hold sentinel-agent                  # jinak příští aktualizace vrátí novou

# RHEL a odvozené
dnf list --showduplicates sentinel-agent
sudo dnf downgrade sentinel-agent-<verze>-1
sudo dnf versionlock add sentinel-agent            # potřebuje plugin versionlock
```

Jakmile vyjde opravená verze, přidržení zrušte (`apt-mark unhold`, `dnf versionlock delete`).

## Jak vzniká vydání

```mermaid
flowchart TD
    A[testy komponenty] --> B[kontrola úniků ve zdrojích]
    B --> C[zveřejnění zdrojů jedním čistým commitem<br>GitHub a veřejný Git repozitář]
    C --> D[sestavení .deb a .rpm]
    D --> E[kontrola obsahu, audit závislostí, SBOM]
    E --> F[podpis na vydávacím stroji]
    F --> G[podepsaná metadata na vydávacím stroji]
    G --> H[nahrání: nejdřív balíčky, indexy nakonec]
    H --> P[balíčky starší než poslední tři verze odejdou]
    P --> I[tag verze v&lt;verze&gt;]
```

Neúspěšný krok vydání zastaví. Nevydá se nic s necommitnutými změnami, se změněným kódem pod nezměněným číslem verze, s tajemstvím nebo interním jménem ve zdrojích či balíčku, ani se závislostí se známou zranitelností, pro kterou existuje oprava (kromě vyjmenovaných výjimek).

Veřejný zdrojový repozitář drží jeden commit na komponentu, bez historie; změny všech verzí jsou v jeho `HISTORY.md`. Git servery dostávají zdroje, tag verze a release se seznamem změn té verze (její oddíl z `HISTORY.md`); starší releasy zůstávají. Balíčky jsou jen v repozitáři balíčků; release nenese žádné soubory kromě APK pro Android (aplikace a aplikace dashboardu pro Android TV). Než se zveřejní cokoli nového, zkontroluje se to, co už veřejné je.

Tato dokumentace nemá vlastní web: je součástí Sentinel Commanderu (balíček `sentinel-docs`, *Dokumentace* dole v levé nabídce).

## Omezení

- **Metadata nevyprší** (`Valid-Until` se nenastavuje). Zastaralé zrcadlo nebo napadený server může dál vydávat stará, správně podepsaná metadata a stroj nepozná, že existují novější verze.
- **Poslední tři verze jdou dál nainstalovat**, i ty s chybami opravenými později. Oprava je vždy novější verze. Sledujte historie změn a nedržte přidržení déle, než je nutné.
- **Jeden klíč** podepisuje balíčky i metadata. Když unikne, musí se nový klíč rozdat na všechny stroje.
- **`.deb` instalovaný ze souboru `apt` neověřuje.** Podpis zkontrolujte sami.
- Soubory SBOM podepsané nejsou.
