# Audit and sessions

Who did what in Sentinel, in a log that shows when somebody has altered it. **Superadmin only.** Menu **Administration → Action journal**.

## What is recorded

| Kind | Examples |
|---|---|
| settings | configuration changes and restores, integrations, notification rules, SSH keys, prompts, knowledge base, maintenance |
| users | local accounts, role changes, 2FA on and off, agent token regeneration and rotation |
| findings | resolving, snoozing, ignoring, deleting, accepted risks in the Security Center, reviewing and executing actions, reactions of agents |
| logins | successful and failed logins (with the address), second-factor failures, logouts, blocked addresses |
| sessions | a session or all sessions of a person revoked |
| data read | who opened the detail of a machine (posture, vulnerabilities, package list), the root audit history, exports, backups, and the audit itself (verification, export) |

A record says **who** (and their role), **from which address**, **when**, **what** and **on what**. It never contains a
password, a token or the data that was read, only the fact that it was read. What was done with an API key has the name of the person and of the key, for example `jan (phone)`.

## The chain

Each record carries the hash of the previous one. Editing, inserting or deleting a record breaks the chain from that
point, and **Verify integrity** says where ("the record was changed", "a record was removed or inserted"). The log
lives in its own database file (`<state db>_audit.db`). A record cut off the very **end** leaves no break, so once an
hour the head of the chain is remembered and written to the application log (`audit checkpoint: n=… head=…`);
verification checks that the record that was the head at the last checkpoint is still there. Keep the application log
somewhere an attacker with access to the database cannot reach (a central log server) and the proof survives even a
rewritten database file.

What the window offers: search (text, not a pattern), filter by kind, paging, **CSV** (cells that start with `=`, `+`,
`-` or `@` are escaped so that a spreadsheet does not run them) and **Verify integrity**.

## Sessions

**Settings → Active sessions** lists who is logged in (address, last activity). **Revoke** ends one session, the button next to
it ends **all sessions of that person**, and **Log everybody else out** ends every session except yours (after a
suspected leak). Each of these is recorded in the audit.

## API

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/audit` | superadmin | `kind`, `actor`, `q`, `since`, `limit`, `offset`; the rows and the total |
| GET | `/api/audit/verify` | superadmin | walks the chain: `ok`, `n`, `bad_id`, `reason` |
| GET | `/api/audit/export.csv` | superadmin | the filtered rows as CSV |
| POST | `/api/sessions/revoke_user` | superadmin | `{username}`: all sessions of the account except the caller's |
| POST | `/api/sessions/revoke_others` | superadmin | every session except the caller's |
