# Permissions and machine scope

Who may see what, and on which machines. Since Sentinel 2026.12.198 it is always on, but by itself it limits nobody: every user,
a new one too, sees everything their role allows until a superadmin limits them.

## The model

Two things are set per user (user menu → **Role management**, the user's row, **Edit**; superadmin only):

- **Permissions**: which windows and functions the user may use.
- **Machine scope**: which machines and clusters the user may see.

| Permission | Opens |
|---|---|
| `overview` | the overview, counts in the header and the menu, status. The overview also shows **the list of findings** on the machines the user may see, even without `incidents.read` |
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
| `admin` | settings, logs and audit (the role still decides what may be changed) |

Users, roles and API keys of others stay with the role (`superadmin`). Personal things (your notifications,
[messages](../user/messages.md), 2FA, theme, language, sessions) every user always has.

Commands of the [AI chat](../user/chat.md) need the same permission as the window that shows the same thing, besides `ai`.

A permission opens a window, it never gives more than the role: a `viewer` with `incidents.act` still changes no settings. A
`superadmin` cannot be limited. Alert opens only to an `admin` or `superadmin`; with limits they also need `infra`.

## The window of users

One short row per user: the role, what they see and the last sign-in; the rest appears after opening the row. There is a search, a
filter by role and a count. Changing or removing a role asks first and signs the person out.

**Edit** opens the limits:

1. **Machines**: *Sees all machines*, those added later too, or *Sees chosen ones only*. The window offers the clusters and
   machines the server knows, with a search; patterns of names are under *Name patterns (advanced)*.
2. Sentinel says at once **which machines the user will see**, and which name matches nothing. The same rule guards the data.
3. **Windows and functions**: *Everything the role allows*, or only the chosen ones. Named sets help to start: *Minimum*,
   *Cluster administrator* (overview, incidents with acknowledging, agents, vulnerabilities, reports), *Everything*.
4. **Save** applies at once, also to open pages. **Return to everything** removes the limits.

A limited person reads in the user menu what they see. Closed windows are not in the menu, and a shortcut to one says why.

## Machine scope

One pattern per line: a machine name (`login*`, `web1.example.org`; `*` and `?` work, case does not matter) or a cluster
(`cluster:alpha`). A finding, a machine, a vulnerability, a root session or a reporter outside the scope **does not exist**
for the user: it is missing from lists, counts, search, the live events and notifications; a direct address answers
*not found*. Findings that belong to no machine (Sentinel's own, RT tickets, the probe) are hidden from a user with a machine
scope.

A finding or a message about several machines is shown only to a person who may see all of them.

What shows all machines at once stays closed to a user with a machine scope, whatever their permissions are: the AI chat, reports,
charts and predictions, exports, reactions, forensic search, the blacklist, Alert, audit, backups and settings.

The permission `agents` alone shows machines without their findings. Everything that asks the AI needs `ai`; a postmortem without
it is made from a template. Root findings and their counts need `root`, also for an administrator.

Live events (Socket.IO) and notifications follow the same rule: a person with a machine scope gets only events and
notifications of their machines, and none of the periodic reports that cover every machine. A message that waited is checked again
before it is sent.

When Sentinel cannot read the limits from its database, a limited person sees nothing and is sent nothing, instead of everything.

## API keys

A key can carry a machine scope as well (user menu → **Role management**, section **My API keys**, field *Machines/clusters*, or `hosts` in
`POST /api/apikeys`). The key then sees only those machines, whatever the permissions of its owner are; the same rules as
for a person. A key without a scope sees what its owner sees. A user with a machine scope cannot create keys.

!!! warning "Keys with machines written on them"
    Before 2026.12.198 the machines on a key were ignored where this function was off. Now they apply everywhere; check your keys
    after the upgrade.

## Configuration

Nothing needs to be set. In `config.yaml` you can change:

```yaml
user_scope:
  enabled: true            # default true; false switches the limits off, everybody sees what their role allows
  new_users: minimal       # new users start with the overview and findings, and no machine; without it they see everything
```

**Upgrading from an older version:** limits stored while the function was off do not apply until a superadmin opens and saves them.
The window of users names them.

Everything is recorded in the [audit](audit.md) (`user_perms_set`, `user_perms_reset`).

## How it is checked

Every route of the application has a place in a table (which permission, and whether it is machine data). A route nobody
classified is **closed** to a restricted user, and a test fails when one is missing. A second test calls every `GET` route as a
person and as a key with a machine scope, with data of another machine planted everywhere, and fails if any answer contains a
trace of it.

## API

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/users/perms` | superadmin | users with their permissions and scope, the list of permissions, the named sets, whether the feature is on |
| POST | `/api/users/perms` | superadmin | `{username, perms, scope}` or `set` instead of `perms`; `null` means everything |
| POST | `/api/users/perms/preview` | superadmin | `{scope}`: which machines it opens, nothing is saved |
| DELETE | `/api/users/perms/<user>` | superadmin | back to everything the role allows |
