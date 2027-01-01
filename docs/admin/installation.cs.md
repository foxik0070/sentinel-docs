# Instalace

Tahle kapitola vás provede instalací centrálního Sentinelu od čistého stroje po první přihlášení. Agenty na sledované stroje přidáte potom podle kapitoly [Agenti](agents.md).

!!! note "Aktualizace serveru nainstalovaného jako `sentinel`"
    Od 2026.12.183 se balíček jmenuje `sentinel-commander`: viz [Aktualizace z balíčku sentinel](rename.md).

## Co budete instalovat

```mermaid
flowchart LR
    subgraph Server["Server Sentinelu"]
        S["sentinel<br/>webové UI + API, port 5050"]
        D["sentinel-docs<br/>tato dokumentace"]
        AI["AI brána → modely<br/>(Ollama / NPU / proxy)"]
    end
    A1["sentinel-agent"] -->|HTTPS| S
    A2["sentinel-agent"] -->|HTTPS| S
    AL["sentinel-alert<br/>(volitelně)"] -->|HTTPS| S
    S -.->|volitelně| AI
    U["prohlížeč / telefon"] --> S
```

| Balíček | Kam | K čemu |
|---|---|---|
| `sentinel-commander` | server | jádro: příjem hlášení, nálezy, UI, notifikace, AI |
| `sentinel-docs` | server | vestavěná dokumentace (*Dokumentace* dole v levé nabídce) |
| `sentinel-agent` | každý sledovaný stroj | kontroly a hlášení |
| `sentinel-alert` | libovolný stroj | bezpečnostní dashboard sítě (volitelné) |

## Požadavky

| | Minimum | Doporučeno |
|---|---|---|
| Systém | Debian 12 / Ubuntu 24.04 / RHEL 9 a odvozené | aktuální LTS |
| Python | 3.11 | 3.12+ |
| RAM | 2 GB (bez lokálního modelu) | 8 GB+ s lokálním modelem |
| Disk | 5 GB | 20 GB (databáze roste s počtem strojů) |
| Síť | agenti musí dosáhnout na port 5050 serveru | HTTPS přes reverse proxy |

Instalace potřebuje přístup k internetu: balíček si při instalaci postaví vlastní virtuální prostředí Pythonu se závislostmi.

Server, `sentinel-alert`, `sentinel-console`, `sentinel-ai-gateway`, `sentinel-notify` a `sentinel-dashboard` potřebují **Python 3.11 nebo novější** (na RHEL 8/9 balíček `python3.11` nebo `python3.12`); Ubuntu 22.04 se pro ně nepodporuje.

### Kompatibilita

`sentinel-agent` běží na Pythonu 3.6 až 3.13, Sentinel Proxy a HW robot potřebují 3.9, ostatní části 3.11. Části různých
verzí spolu fungují; tyto funkce potřebují aspoň:

| Funkce | Potřebuje |
|---|---|
| Uložená hlášení doručená přes [Sentinel Proxy](../components/proxy.md) | Sentinel 2026.12.196 |
| Více [cest](../components/agent.md) ze stroje k Sentinelu | agent 2026.12.124 |
| Upozornění do telefonu bez VPN | Sentinel 2026.12.196, notify 2026.12.001, aplikace 008 |
| [Zprávy](../user/messages.md), omezení uživatelů, spárování telefonu operátorem a viewerem | Sentinel 2026.12.198 |
| Schválené zámky účtů ověřené na stroji | Sentinel 2026.12.181, agent 2026.12.114 |
| CVE podle podverzí RHEL | Sentinel 2026.12.181 |
| Klíče zdrojů notify vázané na adresy | notify 2026.12.002 |
| Vlastní token webhooku Alertu (`webhook_token`) | Alert 2026.12.094 |

## 1. Přidejte repozitář balíčků

Podepsané balíčky všech komponent jsou na <https://repo.foxik-iot.cz/sentinel> (apt i dnf). Na stroji se nastaví jednou,
aktualizace pak chodí s běžnou aktualizací systému. Balíčky i metadata repozitáře jsou podepsané release klíčem
Sentinelu. Než staženému klíči začnete věřit, musí mít přesně tento otisk:

```
A221 EB81 4566 FCCE 99B1  9EBF 240E E2E1 1D07 03AC
```

### Debian / Ubuntu

```bash
curl -fsSLO https://repo.foxik-iot.cz/sentinel-release.asc
gpg --show-keys --fingerprint sentinel-release.asc       # porovnejte otisk
sudo install -D -m 644 sentinel-release.asc /etc/apt/keyrings/sentinel-release.asc
echo "deb [signed-by=/etc/apt/keyrings/sentinel-release.asc] https://repo.foxik-iot.cz/sentinel/deb stable main" \
  | sudo tee /etc/apt/sources.list.d/sentinel.list
sudo apt-get update
```

### RHEL / Rocky / Alma

```bash
curl -fsSLO https://repo.foxik-iot.cz/sentinel-release.asc
gpg --show-keys --fingerprint sentinel-release.asc       # porovnejte otisk
sudo install -m 644 sentinel-release.asc /etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel-release
sudo curl -fsSo /etc/yum.repos.d/sentinel.repo https://repo.foxik-iot.cz/sentinel.repo
```

Stažený `sentinel.repo` zapíná obě kontroly (`gpgcheck=1` pro balíčky, `repo_gpgcheck=1` pro metadata). Při prvním
použití se `dnf` zeptá na import klíče: musí ukázat stejný otisk.

Je-li na stroji starší definice repozitáře s balíčky Sentinelu (registr balíčků Gitea), odstraňte ji i s jejím
klíčem.

K dispozici zůstávají poslední tři verze každého balíčku (`apt list -a sentinel-commander`,
`dnf list --showduplicates sentinel-commander`).

Na stroj, který se k repozitáři nedostane, soubory zkopírujte:
`https://repo.foxik-iot.cz/sentinel/rpm/<název>-<verze>-1.noarch.rpm` nebo
`https://repo.foxik-iot.cz/sentinel/deb/pool/<název>_<verze>-1_all.deb` (podpis: stejná adresa s `.asc`). Ověřte podpis
(`rpm -K` po `sudo rpm --import sentinel-release.asc`; `gpg --verify` po `gpg --import`) a pak
`dnf install ./soubor.rpm` nebo `apt install ./soubor.deb`.

## 2. Nainstalujte balíčky

```bash
sudo apt-get install sentinel-commander sentinel-docs     # Debian / Ubuntu
sudo dnf install sentinel-commander sentinel-docs         # RHEL
```

Co se kam nainstaluje:

| Cesta | Obsah |
|---|---|
| `/opt/sentinel-commander/` | kód a virtuální prostředí (`venv/`) |
| `/usr/lib/systemd/system/sentinel-commander.service` | služba (Type=notify, watchdog, restart při pádu) |
| `/etc/sentinel/config.yaml` | konfigurace — **vytvoříte ji vy** (krok 3) |
| `/var/lib/sentinel-commander/` | databáze (`sentinel_state.db`) a další data |
| `/opt/sentinel-docs/` | dokumentace |

## 3. Vytvořte konfiguraci

```bash
sudo install -d -m 750 -o root -g sentinel-commander /etc/sentinel
sudo install -m 640 -o root -g sentinel-commander /opt/sentinel-commander/config.yaml.example /etc/sentinel/config.yaml
sudoedit /etc/sentinel/config.yaml
```

Služba běží jako `sentinel-commander`: v souboru jsou hesla, proto patří rootovi a číst ho smí jen tato skupina. Když službě soubor nejde přečíst, nenastartuje.

Na začátek stačí vyplnit tohle:

```yaml
instance_name: PROVOZ            # název v záhlaví
web:
  host: 0.0.0.0
  port: 5050
  username: admin                # lokální účet — dostane roli superadmin
  password: <silné-heslo>
  secret_key: <náhodný řetězec>  # python3 -c "import secrets; print(secrets.token_hex(32))"
plugin_dir:                      # kde hledat detektory (v tomto pořadí)
  - /opt/sentinel-commander/sentinel/plugins
https:                           # volitelně: HTTPS přímo v Sentinelu
  enabled: true                  # (bez reverse proxy); výchozí je HTTP
  cert_file: /etc/sentinel/tls.crt
  key_file: /etc/sentinel/tls.key
```

Zkopírovaný vzor uvádí jen dva detektory dodávané se Sentinelem (`system_detector`, `services_detector`): nechte je, jen pokud něco zapisuje jejich logy, a přidejte své vlastní.

Dokumentaci z balíčku `sentinel-docs` Sentinel najde sám.

Ověřte, že je konfigurace v pořádku:

```bash
sudo /opt/sentinel-commander/venv/bin/python -m sentinel --check-config
```

Příkaz vypíše nalezené chyby a vrátí nenulový kód, když něco nesedí. Podrobně v kapitole [Konfigurace](configuration.md).

## 4. Spusťte službu

```bash
sudo systemctl enable --now sentinel-commander
sudo systemctl status sentinel-commander
journalctl -u sentinel-commander -f          # sledování logu
```

## 5. Ověřte a přihlaste se

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:5050/login   # s https.enabled: curl -sk https://…
# → 200 = běží. Počty nálezů a strojů (/api/v1/status) po přihlášení nebo s API klíčem (X-API-Key).
```

Otevřete `http://<server>:5050` (nebo `https://`, pokud jste HTTPS zapnuli), přihlaste se účtem z `web.username` a pokračujte:

1. **Uživatelé** — přidejte kolegy nebo zapněte LDAP ([Přístup a role](access.md)).
2. **Agenti** — nainstalujte agenty na stroje ([Agenti](agents.md)).
3. **Kanály** — Teams, Slack, e-mail ([Kanály upozornění](channels.md)).

!!! warning "Firewall"
    Port 5050 musí být dostupný pro agenty a uživatele. Sentinel sám se na sledované stroje nepřipojuje — žádné příchozí porty na nich nejsou potřeba.

## Reverse proxy (doporučeno)

Pro provoz s vlastním certifikátem dejte před Sentinel nginx. Důležité je předávat WebSocket (aktualizace UI v reálném čase) a nepřidávat interní port do přesměrování:

```nginx
server {
    listen 443 ssl http2;
    server_name sentinel.example.com;
    ssl_certificate     /etc/ssl/sentinel.crt;
    ssl_certificate_key /etc/ssl/sentinel.key;
    client_max_body_size 20m;
    port_in_redirect off;
    absolute_redirect off;

    location / {
        proxy_pass http://127.0.0.1:5050;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 300s;      # dlouhé odpovědi AI
        proxy_buffering off;          # průběžně vypisovaný chat
    }
}
```

### Loopback, obnova certifikátu a jeho hlídání

**1. Sentinel na loopbacku.** V `/etc/sentinel/config.yaml` nastavte `web.host: 127.0.0.1`, `https` nechte vypnuté a službu restartujte. Proxy z příkladu výše běží na stejném stroji, který `trusted_proxies` obsahuje už ve výchozím stavu (`127.0.0.1`, `::1`). Hlavičky `Host`, `X-Forwarded-For`, `X-Forwarded-Proto`, `Upgrade` a `Connection` nechte, jak jsou uvedeny: závisí na nich WebSocket, adresa klienta a cookie s příznakem `Secure`. V bloku `server` použijte své jméno a soubory certbotu:

```nginx
server_name sentinel.example.org;
ssl_certificate     /etc/letsencrypt/live/sentinel.example.org/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/sentinel.example.org/privkey.pem;
```

**2. Denní obnova.** Balíček certbot obvykle přináší časovač (`systemctl list-timers 'certbot*'`; je-li vypnutý, zapněte ho). Pokud žádný není, přidejte vlastní a spusťte `systemctl enable --now certbot-daily.timer`:

```ini
# /etc/systemd/system/certbot-daily.service
[Service]
Type=oneshot
ExecStart=/usr/bin/certbot renew --quiet

# /etc/systemd/system/certbot-daily.timer
[Timer]
OnCalendar=daily
RandomizedDelaySec=1h
Persistent=true

[Install]
WantedBy=timers.target
```

**3. Deploy hook.** Spustí se jen po skutečné obnově certifikátu:

```bash
#!/bin/sh
# /etc/letsencrypt/renewal-hooks/deploy/50-web.sh   (mode 0755)
set -e
nginx -t                       # vadná konfigurace skončí tady
systemctl reload nginx
# veřejná kopie pro agenta, vznikne jen po úspěšném reloadu
install -d -m 755 /etc/ssl/sentinel-watch
install -m 644 "$RENEWED_LINEAGE/fullchain.pem" "/etc/ssl/sentinel-watch/$(basename "$RENEWED_LINEAGE").pem"
```

Vyzkoušejte ho ručně (`certbot renew --dry-run` zkouší obnovu, ale deploy hooky obvykle nespouští). Tím zároveň vznikne první kopie:

```bash
sudo RENEWED_LINEAGE=/etc/letsencrypt/live/sentinel.example.org /etc/letsencrypt/renewal-hooks/deploy/50-web.sh
```

**4. Hlídání agentem.** Agent běží jako `sentinel-agent` a do `/etc/letsencrypt/live` obvykle nevidí, proto hlídá kopii. Adresáře certbotu neotevírejte, je v nich soukromý klíč.

```yaml
# /etc/sentinel/agent_config.yaml
checks:
  security:
    ssl_certs:
      - /etc/ssl/sentinel-watch/sentinel.example.org.pem
    ssl_warn_days: 21      # certbot obnovuje 30 dní před koncem, takže 21 znamená, že selhává obnova nebo hook
```

Konfiguraci agenta načtete znovu přes `sudo systemctl kill -s HUP --kill-who=main sentinel-agent`. Od agenta 2026.12.107 se uvedený soubor, který chybí nebo nejde přečíst, hlásí jako varování.

!!! tip "Malý kořenový oddíl"
    Kontejner k tomu potřeba není: adresář balíčku (`/opt/sentinel-commander`, `/opt/sentinel-agent`, `/opt/sentinel-alert` …) může být bind mount adresáře na větším souborovém systému. Vytvořte ho a zapište do `/etc/fstab` **před** instalací balíčku:

    ```
    /data/opt/sentinel-commander  /opt/sentinel-commander  none  bind  0  0
    ```

Stejný certifikát může hlídat i vlastní kontrola serveru: do `selfcheck.cert_file` zadejte kopii ve formátu PEM, kterou přečte uživatel `sentinel-commander` (platí jen při vypnutém `https.enabled`; `selfcheck.cert_days`, výchozí 14, je práh upozornění). Nastavený soubor, který nejde přečíst, se hlásí.

## Porty

| Služba | Port | Směr |
|---|---|---|
| Sentinel (UI, API, příjem od agentů) | 5050/TCP | příchozí na server Sentinelu |
| Agent | 5050/TCP | odchozí ze sledovaných strojů |
| Alert (volitelně) | 5056/TCP | příchozí na stroj s Alertem |
| HW robot (volitelně) | 5055/TCP | příchozí na Raspberry Pi |
| AI brána / Ollama / hailo-ollama | 5057 / 11434 / 8000 | jen lokálně (loopback) |

## Kontrolní seznam před ostrým provozem

- [ ] Heslo lokálního účtu jako bcrypt hash: `web.password_hash` místo `web.password`.
- [ ] Tajemství v configu z proměnných prostředí: hodnota `{SECRET:JMENO_PROMENNE}`.
- [ ] Dvoufázové ověření pro všechny správce ([Přístup a role](access.md)).
- [ ] LDAP a role, pokud ho používáte.
- [ ] HTTPS — reverse proxy nebo `https` v configu; za proxy nastavte `trusted_proxies`.
- [ ] Kanály pro tým (Teams / Slack / webhook) a SMTP pro osobní e-maily ([Kanály upozornění](channels.md)); každý správce si nastaví Moje notifikace.
- [ ] Balíček `sentinel-docs` nainstalovaný (vestavěná dokumentace).
- [ ] Pravidelná záloha databáze ([Údržba](maintenance.md)).
- [ ] Externí hlídání dostupnosti na `/healthz` (od 2027.01.001; starší: `/login`), stav na `/api/v1/status` s API klíčem. `/healthz` nepotřebuje přihlášení a odpovídá `200 {"ok": true}`, nebo `503`, když se zastavila některá sběrná smyčka nebo neodpovídá databáze.
- [ ] Bezpečnostní kontrola instance: `GET /api/admin/security_check`.
