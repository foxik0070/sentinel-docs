# Zabezpečení instalace

Co čerstvá instalace udělá sama, co musíte udělat vy a co pak Sentinel kontroluje.

## Co se stane u čerstvé instalace

| Situace | Chování |
|---|---|
| Vůbec žádný `config.yaml` | Webové rozhraní naslouchá jen na `127.0.0.1`. |
| Heslo webu chybí, nebo je to známý zástupný text (`admin`, `CHANGE_ME`, `password` …) | Vygeneruje se náhodné heslo a jednou se zapíše do `/var/lib/sentinel/initial_admin_password` (oprávnění 0600, jen root). Do logu jde název souboru, nikdy heslo. Nastavení skutečného hesla soubor smaže. |
| `viewer_password` prázdné nebo zástupné (`viewer`) | Účet viewer neexistuje. |
| Stávající instalace s vlastní konfigurací | Nic se nemění, kromě předchozích dvou řádků, pokud ještě používá zástupné heslo. |

Účet z `config.yaml` je vlastník instance (superadmin), proto držte jeho heslo v `web.password_hash` (bcrypt),
ne ve `web.password`:

```
python3 -c "import bcrypt,getpass;print(bcrypt.hashpw(getpass.getpass().encode(),bcrypt.gensalt()).decode())"
```

## Pod jakým uživatelem služby běží

- **Sentinel** běží jako uživatel `sentinel` (balíček ho vytvoří při instalaci i upgradu). Data, která zapisuje (`/var/lib/sentinel`, `/var/log/sentinel`, `data`), se mu předají, vlastník configu zůstává a skupina `sentinel` ho smí číst; přidá se sudo pravidlo jen pro restart sebe sama, pokud pro `sentinel` žádné není. Soubory agenta v `/var/lib/sentinel` (`state.json`, `agent_*`, `auth_bans.json`, `reactions.log`, `oom_journal.cursor`) zůstávají rootovi. Když se uživatel nevytvoří, drop-in `10-package-run-as-root.conf` nechá službu na rootovi a instalace vypíše varování.
- **AI brána** běží jako dočasný uživatel (`DynamicUser`); config zůstává `root:root 0600` a do služby se předá jako credential (systemd 247 a novější).
- Agent zůstává záměrně root: čte chráněné soubory a provádí reakce.

## Které rozhraní naslouchá

`web.host` ve Sentinelu, `[server] host` a `[honeypot] host` v Alertu přijímají adresu, jméno stroje nebo
**název síťového rozhraní**:

```yaml
web:
  host: eth1        # první IPv4 adresa eth1; eth0, které směřuje do internetu, nedostane nic
```

```ini
[server]
host = eth1
[honeypot]
host = eth0, eth2      # honeypot smí naslouchat na více (oddělené čárkou)
```

- Webové rozhraní přijme **jednu** adresu; pro více použijte `0.0.0.0` a firewall.
- Jméno, které nejde přeložit (rozhraní neexistuje nebo nemá adresu), způsobí naslouchání na `127.0.0.1`
  a zapíše se do logu: služba, která neposlouchá nikde, je bezpečnější než ta, která omylem poslouchá všude.
- Bez konfiguračního souboru je výchozí `127.0.0.1`; stávající konfigurace bez `host` si ponechá `0.0.0.0`.

## TLS

Přihlašovací údaje a cookie relace nesmějí po síti cestovat čitelně. Příkazy jen zapíšou klíč a certifikát a vypíšou
řádky, které máte doplnit; konfiguraci nemění a nic nerestartují:

```
sentinel-tls            # Sentinel   (balíček sentinel)
sentinel-alert-tls      # Alert      (balíček sentinel-alert)
  --name sentinel.example.org --ip 192.0.2.10 --days 825 --owner sentinel:sentinel
```

Certifikát obsahuje všechna jména a adresy rozhraní stroje. Porovnejte vypsaný otisk s tím, který ukáže varování
prohlížeče. Agenti ověřují server kopií certifikátu (`sentinel_api.ca_bundle`).
Za reverzní proxy, která ukončuje TLS, nastavte raději `web.host: 127.0.0.1`.

## Vzorový firewall

`/usr/share/sentinel/firewall/` a `/usr/share/sentinel-alert/firewall/` obsahují **vzorová** pravidla, která nic
neaktivuje: `nftables-sentinel.nft` a služby pro firewalld (příkazy jsou v `firewalld-README.txt`).
Otevírají webové porty správcovské síti a agentům, porty honeypotu všem (s omezením rychlosti) a nic dalšího.
Zkontrolujte je `nft -c -f <soubor>` a při načítání mějte otevřenou druhou SSH relaci.

## Odkud balíčky pocházejí

- **Podepsané balíčky.** Vydání se podepisují klíčem Sentinel Release (RSA 4096, otisk
  `A221 EB81 4566 FCCE 99B1  9EBF 240E E2E1 1D07 03AC`, soubor `sentinel-release.asc` je přiložen ke každému vydání). Podpis je
  uvnitř `.rpm` (`rpm -K` musí říct `digests signatures OK`; `gpgcheck=1` a klíč v `gpgkey=` zapněte, až budou podepsané
  všechny balíčky ve vašem repozitáři); `.deb` má detašovaný `.asc` a každé vydání podepsaný `SHA256SUMS`.
  Otisk ověřte z druhého zdroje, ne jen ze souboru vedle balíčku.
- **Závislosti s kontrolou hashe.** Balíčky, které instalují knihovny Pythonu (Alert, AI brána, konzole), nesou zámek pro
  každou verzi Pythonu a instalují s `pip --require-hashes`: přesně soubory vyřešené při vydání, nic jiného.
  Selže-li kontrola, instalace skončí; `SENTINEL_ALLOW_UNLOCKED=1` ji vypne záměrně. Samotný Sentinel se kontroluje
  proti databázi zranitelností a má SBOM, ale zámek s hashi nemá (jeho velké vědecké knihovny mají mnoho platformních sestavení).
- **SBOM a audit.** Každé vydání má seznam závislostí ve formátu CycloneDX (`*.sbom.cdx.json`, kryje ho podepsaný soubor
  kontrolních součtů). Známá zranitelnost, pro kterou existuje opravená verze, vydání zastaví.

## Co Sentinel kontroluje sám

Při startu a pak každou hodinu. Každý problém je samostatný nález v seznamu infrastruktury
(`SENTINEL|insecure_install|<id>`) s opravou v textu; po nápravě se zavře.

| Nález | Závažnost | Význam |
|---|---|---|
| `initial_password` | střední | heslo webu není nastavené, používá se vygenerované |
| `plain_http` | střední | web je na síťové adrese přes holé HTTP, bez TLS a bez proxy v `trusted_proxies` |
| `plaintext_password` | nízká | heslo v `config.yaml` je čitelné, ne bcrypt otisk |
| `config_readable` | vysoká | `config.yaml` čitelný pro každého uživatele stroje |
| `secret_files` | vysoká | `client_api_key`, `secret_key` nebo soubor s počátečním heslem čitelný pro ostatní |
| `data_dir_open` | střední | datový adresář otevřený ostatním uživatelům |
| `ldap_plain` | střední | přihlášení přes LDAP bez TLS |
