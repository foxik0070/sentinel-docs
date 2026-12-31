# Zabezpečení instalace

Co čerstvá instalace udělá sama, co musíte udělat vy a co pak Sentinel kontroluje.

Mohlo něco uniknout nebo měl někdo přístup? Viz [Po kompromitaci](compromise.md).

## Co se stane u čerstvé instalace

| Situace | Chování |
|---|---|
| Vůbec žádný `config.yaml` | Webové rozhraní naslouchá jen na `127.0.0.1`. |
| Heslo webu chybí, nebo je to známý zástupný text (`admin`, `CHANGE_ME`, `password` …) | Vygeneruje se náhodné heslo a jednou se zapíše do `/var/lib/sentinel-commander/initial_admin_password` (oprávnění 0600, jen root). Do logu jde název souboru, nikdy heslo. Nastavení skutečného hesla soubor smaže. |
| `viewer_password` prázdné nebo zástupné (`viewer`) | Účet viewer neexistuje. |
| Stávající instalace s vlastní konfigurací | Nic se nemění, kromě předchozích dvou řádků, pokud ještě používá zástupné heslo. |

Účet z `config.yaml` je vlastník instance (superadmin), proto držte jeho heslo v `web.password_hash` (bcrypt),
ne ve `web.password`:

```
python3 -c "import bcrypt,getpass;print(bcrypt.hashpw(getpass.getpass().encode(),bcrypt.gensalt()).decode())"
```

## Které části běží jako root a s jakými právy

Služby běží pod vlastními účty. Root se používá jen tam, kde to říká tabulka.

| Část | Běží jako | Zvýšená práva | Proč |
|---|---|---|---|
| Sentinel (server) | `sentinel-commander` | skupina `systemd-journal`; jedno sudo pravidlo `systemctl restart sentinel-commander` (přidá se, jen když pro `sentinel-commander` žádné není) | čtení žurnálu; restart sebe sama po změně konfigurace |
| Agent, hlavní proces | `sentinel-agent` | žádná capability; skupiny `adm`, `systemd-journal`, `video` | čtení logů a teplot hardwaru |
| Agent, root helper | **root**, krátký proces na každý dotaz | plný root v sandboxu bez sítě | soubory čitelné jen rootem (klíče, crontaby, `sudoers.d`), sken SUID, SMART, `sshd -T`, účty, seznam procesů, audit log |
| Agent, akční helper | **root**, krátký proces na každý dotaz | plný root, bez sítě | reakce, které jste zapnuli (ban adresy, omezení účtu, ukončení AI sezení), a návnadový soubor v `/root` |
| Agent, návnadový helper | **root**, krátký proces na každý dotaz | zápis do `/root`, bez sítě | návnadový soubor pro hlásič bez roota (Overwatch) |
| Aegis (sonda) | `sentinel-aegis` | `CAP_NET_ADMIN`; čtení přes ACL: logy Suricaty, vlastní config, config a token agenta; polkit pravidlo pro spuštění `suricata-rules.service` | údržba blokovacích pravidel na mostě; hlášení poplachů; aktualizace pravidel. Suricata je samostatná služba s vlastními právy |
| Alert | `sentinel-alert` | `CAP_NET_BIND_SERVICE`, `CAP_NET_RAW`; skupina `adm` | porty honeypotu pod 1024 (21, 23, 445); `arp-scan`; logy místního webserveru |
| AI brána | dočasný uživatel (`DynamicUser`) | žádná; config zůstává `root:root 0600` a předá se jako credential (systemd 247 a novější) | jen komunikuje s modely |
| Konzole, mobilní aplikace | uživatel, který je spustí | žádná | klienti API |
| Detektory, dokumentace | nemají vlastní proces | práva serveru Sentinel | načítá je server |
| HW robot | běžný uživatel (`pi` ve vzorové jednotce) | přístup k GPIO | světla a zvuk |

**Root helpery agenta** přijímají jen pevný seznam operací. Čtecí socket (`/run/sentinel-agent-root.sock`) odpovídá
agentovi a členům skupiny `sentinel-helper-clients`; akční socket (`/run/sentinel-agent-act.sock`) jen agentovi. Kdo se
ptá, říká jádro. Žádná operace nebere příkaz ani libovolný soubor; plán reakce se sestaví z konfigurace, kterou smí
zapsat jen root, a akcí je nejvýš 30 za hodinu.

Každý dotaz spouští nový proces, proto od agenta 2026.12.109 jdou čtecí dotazy jednoho cyklu v jednom požadavku
(`batch`: jen čtecí socket, pevný seznam operací a příkazů). Proces po odpovědi dál končí.

Třetí socket (`/run/sentinel-agent-decoy.sock`, skupina `sentinel-helper-clients`) umí jedinou věc: položit
a zkontrolovat návnadový soubor. Nebere žádné argumenty a Overwatch přes něj žádné další právo nezíská.

**Práva na jiných strojích.** Služba bez roota na svém stroji může mít silná práva jinde. Server se připojuje přes SSH
jako `ssh_execution.user` (výchozí `root`; u jiného uživatele dostanou příkazy vyžadující root `sudo -n`, takže o
možnostech rozhoduje sudo pravidlo na stroji). Alert sbírá přes SSH jako `[collector] ssh_user` (výchozí `root`) a router
spravuje vlastním účtem. Každému dejte jen to, co potřebuje.

**Konfigurace agenta.** Před každým startem root vrátí skupině `sentinel-agent` právo číst
`/etc/sentinel/agent_config.yaml` (nikdy zapisovat; jen běžný soubor vlastněný rootem), takže nástroj pro správu,
který ho nastaví na `root:root`, po restartu agenta nezastaví. V takovém nástroji i tak nastavte `root:sentinel-agent 0640`.

**Záchranná síť na roota.** Když balíček nevytvoří uživatele nebo uživatel nepřečte něco, co služba potřebuje, zapíše
`/etc/systemd/system/<jednotka>.d/10-package-run-as-root.conf` a vypíše varování. Služba pak běží jako root; odstraňte
příčinu a balíček přeinstalujte. U agentů a sond Aegis ukazuje Sentinel vedle verze červený odznak **ROOT** a
[samokontrola](self-check.md#soucast-bezi-jako-root) založí nález (i pro server). Kteroukoli
službu ověříte `systemctl show -p User <jednotka>`. Agent na stroji se sondou Aegis starší než 2026.12.006 zůstává
rootem záměrně.

## Když někdo ovládne některou součást

Co získá ten, kdo ovládne jednu součást. Její tajemství je třeba odvolat, viz [Po kompromitaci](compromise.md).

| Ovládnutá část | Může | Nemůže |
|---|---|---|
| Agent (jeho stroj) | posílat s jeho tokenem falešná nebo žádná hlášení toho stroje; se společným registračním tokenem v konfiguraci i registrovat nová jména, ta čekají na schválení | být řízen ze Sentinelu: neotevírá port a nepřijímá příkazy, cesta ze serveru na stroje tudy nevede |
| Sonda Aegis | vidět, měnit a zahazovat provoz, který prochází jejím mostem; posílat s tokenem agenta svého hostitele falešná nebo žádná hlášení | dostat novou sondu mezi započítané, než ji potvrdí superadmin |
| Sentinel Alert | použít svůj klíč SSH na každém stroji, který ho přijímá (`ssh_user`, ve výchozím stavu `root`), a svůj účet na routeru; posílat falešná hlášení se svým tokenem | (dejte mu jen účty a stroje, které potřebuje) |
| AI brána | číst každý dotaz i odpověď, v nichž jsou texty nálezů a jména strojů; vracet falešné odpovědi; používat klíče backendů | (backendy mimo vaši síť označte `external: true` a omezte, kdo je smí používat) |
| Služba upozornění | vidět, komu se posílá, kdy a jak často; zprávy zahodit nebo zdržet | zprávu přečíst, změnit ani podvrhnout ([Služba upozornění](../components/notify.md)) |
| Proxy | viz [Co proxy může a nemůže](../components/proxy.md#co-proxy-muze-a-nemuze) | |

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
# honeypot smí naslouchat na více (oddělené čárkou)
host = eth0, eth2
```

- Webové rozhraní přijme **jednu** adresu; pro více použijte `0.0.0.0` a firewall.
- Jméno, které nejde přeložit (rozhraní neexistuje nebo nemá adresu), způsobí naslouchání na `127.0.0.1`
  a zapíše se do logu: služba, která neposlouchá nikde, je bezpečnější než ta, která omylem poslouchá všude.
- Bez konfiguračního souboru je výchozí `127.0.0.1`; stávající konfigurace bez `host` si ponechá `0.0.0.0`.

## TLS

Přihlašovací údaje a cookie relace nesmějí po síti cestovat čitelně. Příkazy jen zapíšou klíč a certifikát a vypíšou
řádky, které máte doplnit; konfiguraci nemění a nic nerestartují:

```
sentinel-tls            # Sentinel   (balíček sentinel-commander)
sentinel-alert-tls      # Alert      (balíček sentinel-alert)
  --name sentinel.example.org --ip 192.0.2.10 --days 825 --owner sentinel-commander:sentinel-commander
```

Certifikát obsahuje všechna jména a adresy rozhraní stroje. Porovnejte vypsaný otisk s tím, který ukáže varování
prohlížeče. Agenti ověřují server kopií certifikátu (`sentinel_api.ca_bundle`).
Za reverzní proxy, která ukončuje TLS, nastavte raději `web.host: 127.0.0.1`.

U HTTPS přímo v Sentinelu (2026.12.185) nabízí TLS 1.2 jen šifry s forward secrecy a ověřeným šifrováním (ECDHE s AES-GCM nebo ChaCha20) a TLS 1.3 se nemění; klient, který žádnou z nich neumí, se nepřipojí. Hlavička `Server` neuvádí verze Werkzeugu a Pythonu.

## Vzorový firewall

`/usr/share/sentinel-commander/firewall/` a `/usr/share/sentinel-alert/firewall/` obsahují **vzorová** pravidla, která nic
neaktivuje: `nftables-sentinel.nft` a služby pro firewalld (příkazy jsou v `firewalld-README.txt`).
Otevírají webové porty správcovské síti a agentům, porty honeypotu všem (s omezením rychlosti) a nic dalšího.
Zkontrolujte je `nft -c -f <soubor>` a při načítání mějte otevřenou druhou SSH relaci.

## Odkud balíčky pocházejí

- **Podepsané balíčky.** Pocházejí z <https://repo.foxik-iot.cz/sentinel> ([Instalace](installation.md#1-pridejte-repozitar-balicku))
  a jsou podepsané klíčem Sentinel Release (RSA 4096, otisk `A221 EB81 4566 FCCE 99B1  9EBF 240E E2E1 1D07 03AC`). `dnf` kontroluje podpis uvnitř každého
  `.rpm` (`gpgcheck=1`) i metadat (`repo_gpgcheck=1`); `apt` kontroluje podepsaná metadata, která nesou kontrolní součet
  každého `.deb`. Ručně kopírovaný `.deb` má vedle sebe detašovaný `.asc`. Otisk ověřte proti této dokumentaci nebo
  README projektu, ne jen proti souboru klíče z repozitáře.
- **Závislosti s kontrolou hashe.** Balíčky, které instalují knihovny Pythonu (Alert, AI brána, konzole), nesou zámek pro
  každou verzi Pythonu a instalují s `pip --require-hashes`: přesně soubory vyřešené při vydání, nic jiného.
  Selže-li kontrola, instalace skončí; `SENTINEL_ALLOW_UNLOCKED=1` ji vypne záměrně. Samotný Sentinel se kontroluje
  proti databázi zranitelností a má SBOM, ale zámek s hashi nemá (jeho velké vědecké knihovny mají mnoho platformních sestavení).
- **SBOM a audit.** Seznamy závislostí ve formátu CycloneDX (`*.sbom.cdx.json`) jsou v repozitáři pod `/sbom/`. Známá
  zranitelnost, pro kterou existuje opravená verze, vydání zastaví.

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
