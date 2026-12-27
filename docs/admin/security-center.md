# Security Center

What is weak on every machine with an agent, in one table. Administrators only: it is a map of weak spots.

## Where the data come from

The agent reads (and changes nothing): the operating system and the end of its support, the kernel, whether a restart
is waiting, whether a firewall is in force (firewalld, ufw, nftables, iptables), whether fail2ban runs and how many
addresses it holds, the **effective** SSH settings (`sshd -T`: `PermitRootLogin`, `PasswordAuthentication`,
`PermitEmptyPasswords`) and the names of accounts with an empty password or with UID 0 besides root. No password and no
hash is read out or sent. The picture goes out when it changed and at least once a day; otherwise only a hash.
Sentinel joins it with the [Vulnerabilities](vulnerabilities.md) results.

## Reading the window

* Tiles: how many machines are **high**, **medium**, **low** or **fine**.
* Under them, one button per weak spot that exists somewhere (with the count): click it to show only those machines,
  click again to show all.
* One row per machine, the most at risk first: risk number, system and its support (`supported`, `ending soon` = within
  180 days, `end of life`, `unknown`), firewall, fail2ban (running, addresses held), the SSH settings, vulnerabilities
  (KEV = exploited in the wild, and critical ones) and the list of weak spots.

How the risk is counted (points add up; 6 and more is high, 3 to 5 medium, 1 to 2 low):

| Weak spot | Points |
|---|---|
| Another account with UID 0, an exploited (KEV) vulnerability | 4 |
| Account without a password, SSH allows empty passwords, root by password over SSH, system out of support | 3 |
| Critical vulnerability, no firewall | 2 |
| Support ends within 180 days, SSH by password, restart waiting, no fail2ban | 1 |

The end-of-support dates are a table inside the agent (Debian, Ubuntu, RHEL, Rocky, AlmaLinux, CentOS, Fedora). A system
it does not know is `unknown` and never counts as supported.

## The list: search, sort, filter, group, export

* **Search** over machine, system, cluster and weak spot (several words must all match), **sort** by clicking a column
  header, **filters** for risk level (also the tiles), system and cluster, and one button per weak spot.
* **Group by cluster** shows a header per cluster with how many machines are high, medium, low or fine.
* **CSV** exports what the list shows (with the filters); **Report** opens a printable page (print it to PDF for a
  supplier).
* **Selection and bulk actions.** Tick machines, then **Accept risk** (a weak spot is accepted on all of them for a
  number of days or until revoked, with a **note that is required** and is written to the audit; the finding closes and
  the weak spot no longer counts towards the risk, the list shows it as accepted), **Ignore finding** (the same as
  ignoring the finding by hand) or **Copy list**.

## One machine in detail

Click a machine name (or the button **Open in Security Center** on a Security Center finding) to open its window:

| Tab | What it shows |
|---|---|
| **Overview** | system and end of support, kernel, uptime, restart, firewall, fail2ban, the SSH settings, accounts; below it each **weak spot** with why it matters, the **commands that fix it** (text to read and copy, never run by Sentinel; they follow the system family) and a button to accept the risk; accepted risks with their note, who and until when, and **Revoke** |
| **Vulnerabilities** | every vulnerability of the machine with search, filter by severity, "fixable" and "exploited (KEV)", sorting by any column and CSV |
| **Packages** | the whole installed list with search, sorting and CSV |
| **Findings and history** | the machine's active and recently resolved findings, and a **timeline of the posture** (when a weak spot appeared or went away; the first sighting is the baseline) |
| **AI analysis** | a button that gives the AI the posture and the worst vulnerabilities with a fix and shows a prioritized plan. What the machine reported goes to the model as untrusted data; the answer is a suggestion |

Only administrators see any of this. Everything that comes from a machine is shown as text.

## API (machine window)

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/security_center/host/<host>` | admin | Everything about one machine: posture, weak spots, fix commands, vulnerabilities, packages, findings, timeline |
| POST | `/api/security_center/accept` | admin | `{hosts, flag, note, days}`: accept a weak spot (note required by the window; 0 days = until revoked) |
| POST | `/api/security_center/revoke` | admin | `{host, flag}` |
| POST | `/api/security_center/host/<host>/analyze` | admin | AI analysis of the machine |

## Machines without an agent (network view)

A machine that has no agent (a NAS, a router, a machine that is switched off most of the time) is not in the table, but
it may still have a weakness: an open port. If the **network view** is switched on, Sentinel tries a plain **TCP
connection** to about 35 common ports of those machines (no login, no SSH, no credentials, no data read except the first
line a few servers print) and lists them under the table: online or offline (and when it was last seen), the open ports
and the **risky** ones (telnet, ftp, smb, rdp, vnc, NFS, rpcbind, databases, MQTT) marked.

It is **off unless configured**, and it never touches an address outside `allowed_ranges` or a machine that has an
agent (by name or address). No findings are created from it.

```yaml
agentless_scan:
  enabled: true
  allowed_ranges: ["192.0.2.0/24"]   # required: nothing outside is ever touched
  hosts_file: /etc/hosts               # the machines to look at (name and address per line), and/or:
  hosts: ["printer=192.0.2.50"]
  ignore: ["router*"]                  # names or addresses to leave out
  interval_hours: 6
  ports: [22, 80, 443]                 # optional; the default list is about 35 common ports
```

## Findings and notifications

Once an hour Sentinel turns the weak spots into findings, **one finding per machine and weak spot** (key
`SECCENTER|<machine>|<spot>`), shown in the Security list:

| Weak spot | Severity | Where it goes |
|---|---|---|
| Another account with UID 0, account with an empty password | critical | Security category, immediately |
| SSH allows empty passwords, root by password over SSH, system out of support, exploited (KEV) vulnerability **with a fix** | high | category *Security Center* |
| Support ends within 180 days, critical vulnerability **with a fix** | medium | category *Security Center* |
| SSH by password, no firewall, no fail2ban | low | category *Security Center* |

The category *Security Center* arrives in the **daily summary** by default (My notifications can switch it to
immediate). A finding **closes by itself** when the weak spot is gone (the next evaluation after the fix is installed or
the setting is changed); you can also ignore it. A vulnerability without a fix is not a finding. A restart waiting is not
included: the agent reports it itself. A posture that has not arrived for 3 days is not judged. Exploited (KEV) and critical vulnerabilities need only the package list, so they are reported also for a machine without a current posture (Sentinel 2026.12.186); they close when a newer package list no longer contains them, or when the machine stops sending its list ([Vulnerabilities](vulnerabilities.md)).

## Settings (Sentinel, `security_center`)

| Key | Default | Meaning |
|---|---|---|
| `enabled` | `true` | open findings (the window works either way) |
| `exclude_hosts` | `[]` | machine name patterns (`mgmt*`) that get no findings; the window still lists them and findings already open for them are closed |
| `exclude_keep` | `[]` | weak spots reported for the machines in `exclude_hosts` too: `kev` (exploited vulnerabilities with a fix) and `critical_cve`; from Sentinel 2026.12.190 |

## Settings (agent)

| Key | Default | Meaning |
|---|---|---|
| `checks.posture.enabled` | `true` | read and send the posture |
| `checks.posture.interval_hours` | `6` | how often it is read (at least 1) |

## API

| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/api/security_center` | admin | Machines with their posture, weak spots and risk; the counts for the tiles |
