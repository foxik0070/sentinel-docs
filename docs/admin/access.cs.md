# Přístup a role

## Role

| Role | Co smí |
|---|---|
| **viewer** | číst přehled, nálezy, grafy, dokumentaci |
| **operator** | navíc pracovat s tikety RT |
| **admin** | navíc řešit a ignorovat nálezy, schvalovat akce, nastavení, osobní upozornění, čtecí API klíče, kanál **Root** (přihlášení roota), okno AI, surové soubory logů (prohlížeč logů, analýza logů, logy v kontextu chatu) |
| **superadmin** | navíc správa rolí, registrace agentů, nastavení AI brány, všechny API klíče, povolené příkazy (allowlist), nastavení, která určují, kdo se přihlásí a kam jdou data a příkazy (LDAP, SSH, adresář logů, adresa AI, server MQTT/SMTP), záloha a obnova celého configu |

## Jak Sentinel určí roli

```mermaid
flowchart LR
    L["Přihlášení"] --> Q{"Účet z config.yaml?"}
    Q -->|web.username| SA["superadmin"]
    Q -->|web.viewer_username| V["viewer"]
    Q -->|ne| D{"Role uložená v Sentinelu<br/>(Správa rolí)?"}
    D -->|ano| R["ta role"]
    D -->|ne| G{"Jméno v seznamech<br/>ldap.*_users?"}
    G -->|ano| R2["role podle seznamu"]
    G -->|ne| V2["viewer"]
```

- Lokální účet z `web.username` je vždy **superadmin** — kdo má přístup ke configu, má k serveru stejně plný přístup. Tímto účtem nastavíte role ostatním.
- Změna role se projeví **do 5 minut** i přihlášenému uživateli; odhlašovat ho není potřeba.

## LDAP

```yaml
ldap:
  enabled: true
  host: ldap.example.com
  port: 636
  use_ssl: true
  base_dn: dc=example,dc=com
  search_user_dn: ou=people
  user_login_attr: uid
  bind_dn: uid=sentinel,ou=services,dc=example,dc=com   # účet pro vyhledání uživatele
  bind_password: <heslo>
  superadmin_users: [jnovak]
  admin_users: [pdvorak, mmala]
  operator_users: []
  viewer_users: []
```

Kdo se přihlásí LDAPem a není v žádném seznamu ani ve Správě rolí, dostane **viewer**.

!!! tip "Role bez úpravy configu"
    Uživatelská nabídka → **Správa rolí** (jen superadmin): u každého uživatele výběr role. Uložená role má přednost před seznamy v configu.

## Dvoufázové ověření (2FA)

Nastavení → **2FA**: naskenujte QR kód aplikací (Google Authenticator, Aegis, FreeOTP…) a potvrďte kódem. Při dalším přihlášení se po hesle zeptá na kód. Funguje pro lokální i LDAP účty.

## API klíče

Pro skripty, monitoring a mobilní aplikaci. Nastavení → **REST API klíče** → zvolte jméno, rozsah a volitelně platnost. Klíč se zobrazí **jen jednou**.

| Rozsah (scope) | Odpovídá roli | Kdo smí vydat |
|---|---|---|
| `read`, `read:issues` | viewer | admin |
| `read:root` | viewer + kanál Root | admin |
| `write`, `write:actions` | admin | superadmin |
| `admin:users` | superadmin | superadmin |

```bash
curl -H "X-API-Key: <klíč>" https://sentinel.example.com/api/v1/issues
```

U každého klíče vidíte, kdy byl vytvořen, kdy naposledy použit a do kdy platí. Nepoužívaný klíč smažte.

## Ochrana přihlášení

```yaml
security:
  login_max_attempts: 5      # po 5 neúspěšných pokusech…
  login_ban_time: 300        # …blokace adresy na 5 minut
  whitelist: [127.0.0.1]     # adresy, které se neblokují
```

Aktivní relace a historii přihlášení najdete v Nastavení (**Aktivní sessions**) a v auditu uživatelů.
