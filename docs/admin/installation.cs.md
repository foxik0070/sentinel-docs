# Instalace

Tahle kapitola vás provede instalací centrálního Sentinelu od čistého stroje po první přihlášení. Agenty na sledované stroje přidáte potom podle kapitoly [Agenti](agents.md).

## Co budete instalovat

```mermaid
flowchart LR
    subgraph Server["Server Sentinelu"]
        S["sentinel<br/>webové UI + API, port 5050"]
        P["sentinel-plugins<br/>volitelné detektory"]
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
| `sentinel` | server | jádro: příjem hlášení, nálezy, UI, notifikace, AI |
| `sentinel-plugins` | server | detektory, které čtou logy (volitelné) |
| `sentinel-docs` | server | vestavěná dokumentace (ikona knihy v UI) |
| `sentinel-agent` | každý sledovaný stroj | kontroly a hlášení |
| `sentinel-alert` | libovolný stroj | bezpečnostní dashboard sítě (volitelné) |

## Požadavky

| | Minimum | Doporučeno |
|---|---|---|
| Systém | Debian 12 / Ubuntu 22.04 / RHEL 9 a odvozené | aktuální LTS |
| Python | 3.10 | 3.12+ |
| RAM | 2 GB (bez lokálního modelu) | 8 GB+ s lokálním modelem |
| Disk | 5 GB | 20 GB (databáze roste s počtem strojů) |
| Síť | agenti musí dosáhnout na port 5050 serveru | HTTPS přes reverse proxy |

Instalace potřebuje přístup k internetu: balíček si při instalaci postaví vlastní virtuální prostředí Pythonu se závislostmi.

## 1. Přidejte repozitář balíčků

### Debian / Ubuntu

```bash
sudo install -d /etc/apt/keyrings
curl -s https://<registry>/api/packages/<vlastnik>/debian/repository.key \
  | sudo gpg --dearmor -o /etc/apt/keyrings/sentinel.gpg
echo "deb [signed-by=/etc/apt/keyrings/sentinel.gpg] https://<registry>/api/packages/<vlastnik>/debian stable main" \
  | sudo tee /etc/apt/sources.list.d/sentinel.list
sudo apt-get update
```

### RHEL / Rocky / Alma

Používají se dva klíče: klíč registru podepisuje **metadata repozitáře**, release klíč Sentinelu podepisuje **balíčky**.
Soubor `sentinel-release.asc` vezměte z releasu (nebo z `packaging/keys/` v repozitáři) a před důvěrou zkontrolujte otisk
(`A221 EB81 4566 FCCE 99B1 9EBF 240E E2E1 1D07 03AC`).

```bash
curl -s https://<registry>/api/packages/<vlastnik>/rpm/repository.key \
  | sudo tee /etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel >/dev/null
sudo install -m 644 sentinel-release.asc /etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel-release
gpg --show-keys --with-colons /etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel-release | awk -F: '/^fpr/{print $10; exit}'
sudo rpm --import /etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel /etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel-release
sudo tee /etc/yum.repos.d/sentinel.repo <<'REPO'
[sentinel]
name=Sentinel
baseurl=https://<registry>/api/packages/<vlastnik>/rpm
enabled=1
repo_gpgcheck=1
gpgcheck=1
gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel file:///etc/pki/rpm-gpg/RPM-GPG-KEY-sentinel-release
REPO
```

!!! info "Proč oba klíče"
    S `gpgcheck=1` a jen klíčem registru `dnf` skončí chybou `GPG check FAILED`: registr podepisuje metadata, ale soubory rpm nesou podpis release klíče Sentinelu. S oběma klíči se ověří obojí. Nastavení `gpgcheck=0` (jen metadata) také funguje, ale ověřuje méně.

Bez přístupu k repozitáři stačí stáhnout `.deb` / `.rpm` z releasu a nainstalovat soubor (`apt install ./soubor.deb`, `dnf install ./soubor.rpm`).

## 2. Nainstalujte balíčky

```bash
sudo apt-get install sentinel sentinel-plugins sentinel-docs     # Debian / Ubuntu
sudo dnf install sentinel sentinel-plugins sentinel-docs         # RHEL
```

Co se kam nainstaluje:

| Cesta | Obsah |
|---|---|
| `/opt/Sentinel/` | kód a virtuální prostředí (`venv/`) |
| `/usr/lib/systemd/system/sentinel.service` | služba (Type=notify, watchdog, restart při pádu) |
| `/etc/sentinel/config.yaml` | konfigurace — **vytvoříte ji vy** (krok 3) |
| `/var/lib/sentinel/` | databáze (`sentinel_state.db`) a další data |
| `/opt/sentinel-plugins/` | detektory z balíčku sentinel-plugins |
| `/opt/sentinel-docs/` | dokumentace |

## 3. Vytvořte konfiguraci

```bash
sudo install -d -m 750 /etc/sentinel
sudo cp /opt/Sentinel/config.yaml.example /etc/sentinel/config.yaml
sudo chmod 600 /etc/sentinel/config.yaml
sudo nano /etc/sentinel/config.yaml
```

Na začátek stačí vyplnit tohle:

```yaml
instance_name: PROVOZ            # název v horní liště
web:
  host: 0.0.0.0
  port: 5050
  username: admin                # lokální účet — dostane roli superadmin
  password: <silné-heslo>
  secret_key: <náhodný řetězec>  # python3 -c "import secrets; print(secrets.token_hex(32))"
plugin_dir:                      # kde hledat detektory (v tomto pořadí)
  - /opt/Sentinel/sentinel/plugins
  - /opt/sentinel-plugins
https:                           # volitelně: HTTPS přímo v Sentinelu
  enabled: true                  # (bez reverse proxy); výchozí je HTTP
  cert_file: /etc/sentinel/tls.crt
  key_file: /etc/sentinel/tls.key
```

Dokumentaci z balíčku `sentinel-docs` Sentinel najde sám.

Ověřte, že je konfigurace v pořádku:

```bash
sudo /opt/Sentinel/venv/bin/python -m sentinel --check-config
```

Příkaz vypíše nalezené chyby a vrátí nenulový kód, když něco nesedí. Podrobně v kapitole [Konfigurace](configuration.md).

## 4. Spusťte službu

```bash
sudo systemctl enable --now sentinel
sudo systemctl status sentinel
journalctl -u sentinel -f          # sledování logu
```

## 5. Ověřte a přihlaste se

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:5050/login   # s https.enabled: curl -sk https://…
# → 200 = běží. Stav (/status.json) jen po přihlášení nebo s API klíčem (X-API-Key).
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
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 300s;      # dlouhé odpovědi AI
        proxy_buffering off;          # průběžně vypisovaný chat
    }
}
```

## Porty

| Služba | Port | Směr |
|---|---|---|
| Sentinel (UI, API, příjem od agentů) | 5050/TCP | příchozí na server Sentinelu |
| Agent | 5050/TCP | odchozí ze sledovaných strojů |
| Alert (volitelně) | 5056/TCP | příchozí na stroj s Alertem |
| HW robot (volitelně) | 5055/TCP | příchozí na Raspberry Pi |
| Overhealth (volitelně) | 22/TCP | odchozí ze sběrače na stroje |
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
- [ ] Externí hlídání dostupnosti na `/login` (200), stav na `/status.json` s API klíčem.
- [ ] Bezpečnostní kontrola instance: `GET /api/admin/security_check`.
