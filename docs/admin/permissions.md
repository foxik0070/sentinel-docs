# Permissions and machine scope

Who may see what, and on which machines. Off by default: until you switch it on, every user sees what their role allows,
exactly as before.

## The model

Two things are set per user (**Settings → Users and roles**, the lock icon next to the user, superadmin only):

- **Permissions**: which windows and functions the user may use.
- **Machine scope**: which machines and clusters the user may see.

| Permission | Opens |
|---|---|
| `overview` | the overview, counts in the header and the menu, status |
| `incidents.read` | lists and detail of findings, history |
| `incidents.act` | acknowledge, comment, tag findings (ignoring and deleting stay with the role) |
| `agents` | agents and machines, telemetry, topology, map |
| `vulns` | Vulnerabilities and Security Center |
| `root` | root audit and root findings |
| `infra` | infrastructure (Overwatch, devices, Aegis) |
| `reports` | charts and reports |
| `ai` | chat and AI analyses |
| `export` | exports and CSV |
| `reactions` | approving and running reactions and actions |
| `forensics` | forensic search |

Administration (users, configuration, audit, backups, API keys, integrations) is not in the table: it stays with the role
(`admin`, `superadmin`). Personal things (your notifications, 2FA, theme, language, sessions) every user always has.

**Defaults by role**

| Role | Without a setting | With a setting |
|---|---|---|
| `superadmin` | everything, cannot be restricted | the same |
| `admin` | everything | what was set; no scope = every machine |
| `viewer`, new users | as before the feature | what was set; **no scope = no machine** |

A **new user** (LDAP or local, not an administrator) gets the minimum at the first login: `overview` and `incidents.read`
and no machine until a superadmin adds some. **Existing users keep their behaviour** until a superadmin sets something
for them; the lock icon shows "no permissions set yet" for them, and **Back to the previous behaviour** removes a setting.
Named sets help to start: *Minimum*, *Cluster administrator* (overview, incidents with acknowledging, agents,
vulnerabilities, reports), *Everything*.

A cluster administrator is best an `admin` with a machine scope and the permissions they need. `viewer` is read-only
by role; it gets the permission `incidents.act` for acknowledging and commenting but nothing that changes settings.

## Machine scope

One pattern per line: a machine name (`login*`, `web1.example.org`; `*` and `?` work, case does not matter) or a cluster
(`cluster:alpha`). A finding, a machine, a vulnerability, a root session or a reporter outside the scope **does not exist**
for the user: it is missing from lists, counts, search, the live events and notifications; a direct address answers
*not found*. Findings that belong to no machine (Sentinel's own, RT tickets, the probe) are hidden from a user with a machine
scope.

What cannot be split by machine is closed to a user with a machine scope (an administrator without a machine scope but with
fewer permissions is held by the permissions only): the analytics, predictions and reports computed over all machines, exports,
the AI chat over all data, audit, backups, settings, API keys and reactions. The menu shows only what the user may use.

Live events (Socket.IO) and notifications follow the same rule: a person with a machine scope gets only events and
notifications of their machines, and none of the periodic reports that cover every machine.

## API keys

A key can carry a machine scope as well (**Settings → Users and roles → API keys**, field *Machines/clusters*, or `hosts` in
`POST /api/apikeys`). The key then sees only those machines, whatever the permissions of its owner are; the same rules as
for a person. A key without a scope behaves as before. A user with a machine scope cannot create keys.

## Switching on

```yaml
user_scope:
  enabled: true            # default false
  new_users: minimal       # minimal (default) or legacy: new users get the minimum, or behave as before
```

Switch it on, then set the permissions of the users you want to restrict. Everything is recorded in the
[audit](audit.md) (`user_perms_set`, `user_perms_reset`).

## How it is checked

Every route of the application has a place in a table (which permission, and whether it is machine data). A route nobody
classified is **closed** to a restricted user, and a test fails when one is missing. A second test calls every `GET` route as a
person and as a key with a machine scope, with data of another machine planted everywhere, and fails if any answer contains a
trace of it.

## API

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/users/perms` | superadmin | users with their permissions and scope, the list of permissions, the named sets, whether the feature is on |
| POST | `/api/users/perms` | superadmin | `{username, perms|set, scope}` |
| DELETE | `/api/users/perms/<user>` | superadmin | back to the previous behaviour |
