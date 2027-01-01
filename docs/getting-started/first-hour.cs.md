# První hodina

Jedna cesta od prázdného serveru k prvnímu nálezu s upozorněním v telefonu. V každém kroku jde nejkratší cestou; možnosti vysvětlují odkazované stránky.

```mermaid
flowchart LR
    S["1. Server"] --> L["2. Přihlášení"] --> A["3. Jeden stroj"] --> F["4. První nález"] --> N["5. Telefon"]
```

Potřebujete linuxový stroj pro server (Debian 12, Ubuntu 24.04, RHEL 9 nebo novější), jeden hlídaný stroj a telefon. V příkladech je server `sentinel.example.org` a hlídaný stroj `web-01`.

## 1. Instalace serveru

Přidejte [repozitář balíčků](../admin/installation.md#1-pridejte-repozitar-balicku) a zkontrolujte otisk klíče. Potom:

```bash
sudo apt-get install sentinel-commander sentinel-docs     # Debian / Ubuntu
sudo dnf install sentinel-commander sentinel-docs         # RHEL
```

Agent neposílá svůj token na jiný stroj po nešifrovaném HTTP, proto zapněte HTTPS hned. Dokud nemáte vlastní certifikát, vytvořte podepsaný sám sebou:

```bash
sudo install -d -m 750 -o root -g sentinel-commander /etc/sentinel
sudo openssl req -x509 -newkey rsa:2048 -nodes -days 825 -subj "/CN=sentinel.example.org" \
  -addext "subjectAltName=DNS:sentinel.example.org" \
  -keyout /etc/sentinel/tls.key -out /etc/sentinel/tls.crt
sudo chgrp sentinel-commander /etc/sentinel/tls.key && sudo chmod 640 /etc/sentinel/tls.key
sudo install -m 640 -o root -g sentinel-commander /opt/sentinel-commander/config.yaml.example /etc/sentinel/config.yaml
sudoedit /etc/sentinel/config.yaml
```

Ve zkopírovaném vzoru nastavte aspoň tohle; klíče, které tam už jsou, upravte a nepřidávejte je podruhé:

```yaml
web:
  port: 5050
  username: admin
  password: <silne-heslo>
  secret_key: <nahodny retezec>  # python3 -c "import secrets; print(secrets.token_hex(32))"
https:
  enabled: true
  cert_file: /etc/sentinel/tls.crt
  key_file: /etc/sentinel/tls.key
```

```bash
sudo /opt/sentinel-commander/venv/bin/python -m sentinel --check-config
sudo systemctl enable --now sentinel-commander
```

## 2. Přihlášení

Otevřete `https://sentinel.example.org:5050`. Prohlížeč upozorní na certifikát podepsaný sám sebou. Přihlaste se účtem z `web.username`; má roli superadmin.

## 3. Přidání jednoho stroje

1. V Sentinelu otevřete **Stroje → Zařízení**, záložka **Agenti**, stiskněte **Registrovat** a zadejte `web-01`. Zkopírujte token.
2. Zkopírujte `/etc/sentinel/tls.crt` ze serveru na stroj jako `/etc/sentinel/sentinel-ca.crt` (jen certifikát, klíč nikdy).
3. Přidejte repozitář balíčků i na stroji a nainstalujte `sentinel-agent`.
4. Napište `/etc/sentinel/agent_config.yaml`:

```yaml
sentinel_api:
  url: https://sentinel.example.org:5050/
  token: <token z kroku 1>
  hostname: web-01
  ca_bundle: /etc/sentinel/sentinel-ca.crt
checks:
  services:
    - {name: sshd, severity: CRITICAL}     # na Debianu a Ubuntu se jednotka jmenuje ssh
```

```bash
sudo python3 /opt/sentinel-agent/sentinel_agent.py --doctor    # konfigurace, spojení, hodiny
sudo systemctl enable --now sentinel-agent
```

Do minuty je `web-01` v seznamu agentů **online**. Víc na stránce [Nasazení agentů](../admin/agents.md).

## 4. První nález

Nový stroj mívá nálezy hned: čekající aktualizace, potřebný restart, plný disk. Chcete-li celou cestu vidět záměrně, pošlete zkušební nález:

```bash
sudo python3 /opt/sentinel-agent/sentinel_agent.py --test
```

Otevřete **Nálezy → Všechny incidenty**, rozklikněte kartu a přečtěte ji. Potom na stroji stiskněte Enter: agent ohlásí, že problém zmizel, a nález se sám uzavře.

## 5. Upozornění v telefonu

Nejrychlejší cesta nepotřebuje žádný vlastní server:

1. Nainstalujte do telefonu aplikaci **ntfy** a přihlaste se k tématu s dlouhým náhodným jménem.
2. V Sentinelu otevřete uživatelské menu → **Moje notifikace**. Zadejte server `https://ntfy.sh` a stejné téma.
3. Stiskněte **Poslat test**. Telefon zprávu ukáže.
4. V části **Co dostávám** vyberte kategorie a nejnižší závažnost a dejte **Uložit**.

Na veřejném serveru ntfy může zprávy číst každý, kdo zná téma, a zprávy nesou jména strojů. Pro skutečný provoz použijte vlastní server ntfy nebo [aplikaci Sentinel](../components/app.md) se [službou upozornění](../components/notify.md), která každou zprávu zašifruje pro váš telefon.

Většina kategorií ve výchozím stavu posílá jen kritické nálezy a zkušební nález výše je varování: tlačítko **Poslat test** ověří cestu, co přijde dál, určuje nejnižší závažnost. Viz [Upozornění](../user/notifications.md).

## Co dál

- [Bezpečné výchozí nastavení a co je vypnuté](../admin/safe-defaults.md)
- [Přístup a role](../admin/access.md): účty pro další lidi
- [Zálohy a retence](../admin/backups.md): zapněte plánované zálohy
- [První kroky](first-steps.md): prohlídka webového rozhraní
