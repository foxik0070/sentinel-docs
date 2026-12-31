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

### Passkeys instead of the code

A passkey (fingerprint, face, a phone or a security key) can stand in for the code at sign-in (Sentinel 2026.12.201). The password is always asked, a passkey never replaces it.

- **Needs** 2FA with the authenticator app switched on (it stays as the fallback) and the page opened over HTTPS with a trusted certificate and a host name, not an IP address.
- **Add one:** menu of your account → **Second factor (2FA)** → **Add a passkey**, give it a name and your password. Up to 10 per account; **Remove** asks for the password too.
- **Sign in:** after the password choose **Use a passkey** instead of typing the code. A passkey works only at the address it was added at; under another name of the same server add another one.
- Switching 2FA off removes the passkeys. They are managed only in the web page by the signed-in person, never with an API key.

## API keys

For scripts, monitoring and the mobile app. Settings → **REST API keys** → choose a name, scope and optional expiry. The key is shown **only once**.

| Scope | Corresponds to | Who may issue |
|---|---|---|
| `read`, `read:issues` | viewer | admin |
| `read:root` | viewer + Root channel | admin |
| `read:display` | only `GET /api/display`, for a [wall display](#key-of-a-wall-display) | admin |
| `write`, `write:actions` | admin | superadmin |
| `admin:users` | superadmin | superadmin |

```bash
curl -H "X-API-Key: <key>" https://sentinel.example.com/api/v1/issues
```

A key never does more than the person who created it: it follows their current role, permissions and machines, stops working when their account is disabled or gone, and is deleted with the account. It cannot be named like a user, cannot manage keys and cannot sign in to Alert. Not even a key with `admin:users` can create or promote a superadmin, or change the password of one.

**In records** a key goes under the name of the person who created it and its own: `jan (phone)`. This applies to the audit, acknowledged and resolved findings, comments and commands. A key without a creator is recorded as `apikey:<name>`.

**Personal notifications cannot be changed with a key**, only after signing in with the name and the password. A stolen key therefore cannot send your messages elsewhere.

Each key shows when it was created, last used and until when it is valid. Delete unused keys.

### Key of a wall display

A screen on a wall holds its key all the time, so from Sentinel 2026.12.202 it can have a key that does almost nothing: scope **`read:display`**. The key may call only [`GET /api/display`](../dev/api.md#what-a-wall-display-gets); every other address and the live events refuse it. The permissions and machine limits of its creator apply, and it cannot have the right to messages.

The answer holds counts, the newest five critical and high findings, machines with the fullest disk and CPU temperature, the duty and numbers of Alert. It holds no ROOT channel, and IP, MAC and e-mail addresses are taken out of the texts. Machine names, finding titles and names of the duty are on the screen: put it where you want them read.

### Pairing a wall display with a QR code {#pairing-a-wall-display}

The wall display is a separate service, [**sentinel-dashboard**](../components/dashboard.md), installed from the package repository. Sentinel's side of the pairing is switched off until you set it up.

A new display shows a code, valid for 10 minutes. An administrator of the dashboard server can always approve it there. With the setting below, an administrator of Sentinel can approve it in the browser, without access to that server.

**Set it up.** Choose a random secret of at least 32 characters. Put it in `config.yaml` of Sentinel and restart the service:

```yaml
dashboard:
  url: "https://dashboard.example.org"   # as the browser reaches the dashboard
  secret: "<random string of 32+ characters>"
```

The dashboard gets the same secret as `secret_file` in the section of this Sentinel; use another secret for each Sentinel. `url` must be `https` (`http` only for `localhost`), without a user name, `?` or `#`. When `url` or `secret` is wrong, the service says so at the start and the approval stays off. The clocks of the two servers must agree within a few minutes; the servers do not call each other.

**Approve a display.**

1. Sign in to the web and open `/dashboard/approve`. No menu leads there.
2. Type the code of the display and choose its name, **who sees the screen** (public: no names, no addresses; full: machine names and findings), language, orientation, hours when it is dimmed, the tone for a new critical finding and weak hardware.
3. Give your password again and press **Approve**.
4. Press **Continue to the dashboard** within 3 minutes. The dashboard shows which screen is asking (address, browser, how long ago). Confirm only when that code is on a screen in front of you.

Only a role `admin` or `superadmin` without a limit to some permissions or machines can do this, only signed in to the web, never with an API key. A wrong password counts as a failed sign-in (see below). Every approval is recorded. The display gets the data of this Sentinel only, and the approval never signs anybody in to Sentinel.

**The QR code** on the display holds only the pairing code. It is prepared for the phone application, but **no released application reads it yet**: type the code.

## Login protection

```yaml
security:
  login_max_attempts: 5      # after 5 failed attempts…
  login_ban_time: 300        # …the address is blocked for 5 minutes
  whitelist: [127.0.0.1]     # addresses that are never blocked
```

From Sentinel 2026.12.201 a ban is kept in the database, so restarting the service does not lift it; it ends after `login_ban_time`. A link or page of another site can no longer sign you out.

Active sessions and login history are in Settings (**Active sessions**) and in the user audit.

## Root logins over SSH

From agent 2026.12.126 the root audit also holds logins without a terminal (a command over SSH, a copy of files, a deployment): one row a day for a machine, address and key, with the number of logins. Only a pair of address and key Sentinel does not know is a finding, one for all machines. Known is:

- what stands in [`deployment_logins`](channels.md#changes-by-a-known-deployment) or `root_known_external`,
- what a machine reported in its first 7 days (`root_login_learn_days`),
- what you ignored as a finding.

**Look at the learned pairs once.** A key stolen earlier and used in those first days is learned like any other. Open **Root audit → Learned logins** and choose **Reject** at what you do not know: its next login is a finding. Rejecting does not revoke the key, remove it from `authorized_keys` on the machines.
