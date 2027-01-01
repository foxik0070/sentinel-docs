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
    **Administration → Roles** (superadmin only): a role picker for every user. A stored role takes precedence over the config lists.

## Two-factor authentication (2FA)

Menu of your account → **Second factor (2FA)** (administrators also **Administration → Settings** → **2FA**): choose Activate, scan the QR code with an app (Google Authenticator, Aegis, FreeOTP…) and confirm with a code. The next login asks for the code after the password. Works for local and LDAP accounts. A code is accepted once (Sentinel 2026.12.185): to sign in again or to switch 2FA off right after signing in, wait for the next code.

Administrators are reminded of it (Sentinel 2026.12.198): whoever has the role admin or superadmin and no second factor sees a notice after signing in, with a button that opens the setup. Closing it puts it off for a week in that browser. The self-check also keeps one low finding `admins_no_2fa` with the number of such accounts, without names. Unless you [require it](#two-factor-authentication-2fa) (below), nobody is locked out or restricted. A second factor asked for by the LDAP server itself is not visible to Sentinel, so such an account counts as well.

**Requiring it.** From Sentinel 2027.01.001 `security.require_admin_2fa_after: YYYY-MM-DD` in the configuration (off by default) makes the second factor compulsory from that day:

- before the day the notice after signing in names the date;
- from the day on, an `admin` or `superadmin` without a second factor can only set it up (and sign out): the rest of the web, the API with a name and password and live updates refuse, and no key of a phone can be paired with the password alone. After switching it on, reload the page;
- API keys and keys of phones paired earlier are not affected; `viewer` and `operator` are not either;
- an account whose second factor only the LDAP server asks for counts as having none and has to set it up in Sentinel too;
- a value that is no date requires nothing, and the self-check reports it.

Nobody is locked out for good: the setup stays open, and removing the key from the configuration ends the requirement.

2FA is set up and enabled only in the browser. It cannot be set up again while it is enabled. Socket.IO with a name and password follows the same rules as the REST API: an account with 2FA needs the web login or an API key, and failed attempts count towards the login ban.

### Passkeys instead of the code

A passkey (fingerprint, face, a phone or a security key) can stand in for the code at sign-in (Sentinel 2026.12.201). The password is always asked, a passkey never replaces it.

- **Needs** 2FA with the authenticator app switched on (it stays as the fallback) and the page opened over HTTPS with a trusted certificate and a host name, not an IP address.
- **Add one:** menu of your account → **Second factor (2FA)** → **Add a passkey**, give it a name and your password. Up to 10 per account; **Remove** asks for the password too.
- **Sign in:** after the password choose **Use a passkey** instead of typing the code. A passkey works only at the address it was added at; under another name of the same server add another one.
- Switching 2FA off removes the passkeys. They are managed only in the web page by the signed-in person, never with an API key.

## API keys

For scripts, monitoring and the mobile app. **Administration → Settings** → **REST API keys** → choose a name and a scope. In **Administration → Roles** a key can also be limited to machines and given access to messages; an expiry is set only through the API (`expires_at`). The key is shown **only once**.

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

### Pairing a wall display {#pairing-a-wall-display}

The wall display is a separate service, [**sentinel-dashboard**](../components/dashboard.md). From Sentinel 2026.12.203 and dashboard 2026.12.002 a new one is connected without editing files or typing anything on it: its first screen shows a QR code and a short code, valid 10 minutes.

- **Web:** open **Administration → Displays**, tab **Add a display**, press the button that opens its page, type the code, choose how long the key is valid (365, 90 or 30 days) and give your password. Sentinel finds the dashboard in the local network (`avahi-utils` and `avahi-daemon` on both), otherwise it asks for its address.
- **App:** **More → Add a display**, scan the QR code, choose the Sentinel and confirm with the fingerprint (app 2026.12.014 or newer).

The dashboard gets a `read:display` key (revoke it in **Administration → Settings → REST API keys**) and the secret for approving further screens. Only an `admin` or `superadmin` without a limit to some permissions or machines can add one, never with an API key. Every addition is recorded. `dashboard: {pairing: false}` in `config.yaml` turns it off.

**Further screens** of a connected dashboard are approved at `/dashboard/approve` (**Administration → Displays**, tab **Approve a screen**, leads there): type the code of the screen, choose name, mode (public: no names, no addresses), language and the rest, give your password, press **Continue to the dashboard** within 3 minutes and confirm which screen is asking. A dashboard set up by hand takes `url` and `secret` (32+ random characters, the same as its `secret_file`; `url` must be `https`) in the section `dashboard` of `config.yaml`.

### Settings of the displays {#displays-window}

**Administration → Displays** (Sentinel Commander 2026.12.204; an `admin` or `superadmin` without limits) from 2026.12.205 only a `superadmin` or the person who added the display changes or removes it. The window lists every wall display with its name, last contact, version and address, and lets you set:

| Setting | Choices |
|---|---|
| Name | your own, otherwise the name of the key |
| Language, text size | as on the display, or your choice |
| Cheap mode, night hours, sound | as on the display, on or off, or chosen hours |
| Animations | turning globe, attack pulses |
| Shown | clock, findings, attacks, duty, machines, details |
| Public mode | no names of machines and people; it can only make a display stricter |

**Save** stores it and the display picks it up with its next question, within half a minute; its key still only reads. **Remove the display** revokes its key (your own, a superadmin any). It needs [sentinel-dashboard](../components/dashboard.md) 2026.12.005; an older one goes on as before and the window says so. With several Sentinels on one display, the settings of the one that added it first count.

## Confirming actions with the key of a phone {#phone-key}

Superadmin actions need a person, while the key a phone holds is an administrator at most. Sending the password with every action does not work with a second factor. From Sentinel Commander 2026.12.204 the [app](../components/app.md#administration) (2026.12.015) signs each such action with a key that never leaves the phone and that Android opens only for a fingerprint.

**Registration, once per phone and Sentinel:** the first such action asks for your name, password and, with 2FA, the code. Nothing else is accepted, no API key and no session; wrong answers count like failed sign-ins. Only `admin` and `superadmin`, at most 5 keys each. The phone needs a strong fingerprint reader; without it the app works as before. The server does not check where the key was made: it trusts whoever passed the full sign-in.

**What a signature can do**, with the rights your account has at that moment:

| What | Actions |
|---|---|
| Machines | approve, remove, "may be switched off" |
| Own web sessions | list, sign out |
| API keys | list, revoke (your own, a superadmin all); never create |
| Own phones with the app | list, test, remove |
| Personal notifications | a test message |
| Backups (superadmin) | list, **Back up now**; no download, restore or delete |
| Wall displays | [settings](#displays-window) and removal |

Every other address refuses it. Each signature is good once, for 60 seconds and for exactly that request.

**Removing a key:** menu of your account → **Second factor (2FA)** lists your phone keys; a superadmin sees all. A key also stops working when the account is disabled or deleted, its password changes, or its second factor is turned on, off or set up again. For an LDAP account a password change in the directory cannot be seen: disable the account in Sentinel or remove its keys. The audit log records `phone_key_add`, `phone_key_delete` and `phone_key_use`.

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
