# Access and roles

## Roles

| Role | Allowed to |
|---|---|
| **viewer** | read the overview, findings, charts, documentation |
| **operator** | also work with RT tickets |
| **admin** | also resolve and ignore findings, approve actions, settings, personal notifications, read-only API keys, the **Root** channel (root logins), the AI window, raw log files (log viewer, log analysis, logs in the chat context) |
| **superadmin** | also role management, agent registration, AI gateway settings, all API keys, allowed commands (allowlist), settings that decide who logs in and where data and commands go (LDAP, SSH, log directory, AI address, MQTT/SMTP server), full config backup and restore |

## How Sentinel decides the role

```mermaid
flowchart LR
    L["Login"] --> Q{"Account from config.yaml?"}
    Q -->|web.username| SA["superadmin"]
    Q -->|web.viewer_username| V["viewer"]
    Q -->|no| D{"Role stored in Sentinel<br/>(Role management)?"}
    D -->|yes| R["that role"]
    D -->|no| G{"Name in the<br/>ldap.*_users lists?"}
    G -->|yes| R2["role from the list"]
    G -->|no| V2["viewer"]
```

- The local `web.username` account is always **superadmin** — whoever has access to the config has full access to the server anyway. Use it to assign roles to others.
- A role change takes effect **within 5 minutes** even for a logged-in user; no need to log them out.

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
  bind_dn: uid=sentinel,ou=services,dc=example,dc=com   # account used to look up users
  bind_password: <password>
  superadmin_users: [jsmith]
  admin_users: [pjones, mbrown]
  operator_users: []
  viewer_users: []
```

Anyone logging in via LDAP who is in no list and not in Role management gets **viewer**.

!!! tip "Roles without editing the config"
    User menu → **Role management** (superadmin only): a role picker for every user. A stored role takes precedence over the config lists.

## Two-factor authentication (2FA)

Settings → **2FA**: scan the QR code with an app (Google Authenticator, Aegis, FreeOTP…) and confirm with a code. The next login asks for the code after the password. Works for local and LDAP accounts.

## API keys

For scripts, monitoring and the mobile app. Settings → **REST API keys** → choose a name, scope and optional expiry. The key is shown **only once**.

| Scope | Corresponds to | Who may issue |
|---|---|---|
| `read`, `read:issues` | viewer | admin |
| `read:root` | viewer + Root channel | admin |
| `write`, `write:actions` | admin | superadmin |
| `admin:users` | superadmin | superadmin |

```bash
curl -H "X-API-Key: <key>" https://sentinel.example.com/api/v1/issues
```

Each key shows when it was created, last used and until when it is valid. Delete unused keys.

## Login protection

```yaml
security:
  login_max_attempts: 5      # after 5 failed attempts…
  login_ban_time: 300        # …the address is blocked for 5 minutes
  whitelist: [127.0.0.1]     # addresses that are never blocked
```

Active sessions and login history are in Settings (**Active sessions**) and in the user audit.
