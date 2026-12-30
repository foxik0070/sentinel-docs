# Access and roles

## Roles

| Role | Allowed to |
|---|---|
| **viewer** | read the overview, findings, charts, documentation |
| **operator** | also work with RT tickets |
| **admin** | also resolve and ignore findings, approve actions, settings, personal notifications, read-only API keys, the **Root** channel (root logins), the AI window, raw log files (log viewer, log analysis, logs in the chat context) |
| **superadmin** | also role management, agent registration, AI gateway settings, all API keys, allowed commands (allowlist), settings that decide who logs in and where data and commands go (LDAP, SSH, log directory, AI address, MQTT/SMTP server), full config backup and restore |

The **Root** channel is hidden from roles below admin everywhere: issue lists, history, exports, analytics, AI context, detail by key, proposed actions and detector counts. An API key needs `read:root` to see it.

A viewer cannot comment on a finding. Setting or removing a role signs the user out, and signing out or revoking a session closes its live connection.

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
    G -->|no| V2["page: request a role<br/>(or viewer: ldap.default_role)"]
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

An LDAP account that is in no list and has no role in Role management gets **no access**: after signing in it sees only a page asking it to request a role from a superadmin, and it appears in Role management. Once a role is assigned, reloading the page lets it in. `role_request_contact` in the `ldap` section (e-mail address or `https://` URL) adds a link to that page. `default_role: viewer` in the `ldap` section lets every account of the directory in to read.

!!! tip "Roles without editing the config"
    User menu → **Role management** (superadmin only): a role picker for every user. A stored role takes precedence over the config lists.

## Two-factor authentication (2FA)

Menu of your account → **Second factor (2FA)** (administrators also Settings → **2FA**): choose Activate, scan the QR code with an app (Google Authenticator, Aegis, FreeOTP…) and confirm with a code. The next login asks for the code after the password. Works for local and LDAP accounts. A code is accepted once (Sentinel 2026.12.185): to sign in again or to switch 2FA off right after signing in, wait for the next code.

Administrators are reminded of it (Sentinel 2026.12.198): whoever has the role admin or superadmin and no second factor sees a notice after signing in, with a button that opens the setup. Closing it puts it off for a week in that browser. The self-check also keeps one low finding `admins_no_2fa` with the number of such accounts, without names. Nobody is locked out or restricted. A second factor asked for by the LDAP server itself is not visible to Sentinel, so such an account counts as well.

2FA is set up and enabled only in the browser. It cannot be set up again while it is enabled. Socket.IO with a name and password follows the same rules as the REST API: an account with 2FA needs the web login or an API key, and failed attempts count towards the login ban.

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

A key never does more than the person who created it: it follows their current role, permissions and machines, stops working when their account is disabled or gone, and is deleted with the account. It cannot be named like a user, cannot manage keys and cannot sign in to Alert. Not even a key with `admin:users` can create or promote a superadmin, or change the password of one.

**In records** a key goes under the name of the person who created it and its own: `jan (phone)`. This applies to the audit, acknowledged and resolved findings, comments and commands. A key without a creator is recorded as `apikey:<name>`.

**Personal notifications cannot be changed with a key**, only after signing in with the name and the password. A stolen key therefore cannot send your messages elsewhere.

Each key shows when it was created, last used and until when it is valid. Delete unused keys.

## Login protection

```yaml
security:
  login_max_attempts: 5      # after 5 failed attempts…
  login_ban_time: 300        # …the address is blocked for 5 minutes
  whitelist: [127.0.0.1]     # addresses that are never blocked
```

Active sessions and login history are in Settings (**Active sessions**) and in the user audit.

## Root logins over SSH

From agent 2026.12.126 the root audit also holds logins without a terminal (a command over SSH, a copy of files, a deployment): one row a day for a machine, address and key, with the number of logins. Only a pair of address and key Sentinel does not know is a finding, one for all machines. Known is:

- what stands in [`deployment_logins`](channels.md#changes-by-a-known-deployment) or `root_known_external`,
- what a machine reported in its first 7 days (`root_login_learn_days`),
- what you ignored as a finding.

**Look at the learned pairs once.** A key stolen earlier and used in those first days is learned like any other. Open **Root audit → Learned logins** and choose **Reject** at what you do not know: its next login is a finding. Rejecting does not revoke the key, remove it from `authorized_keys` on the machines.
