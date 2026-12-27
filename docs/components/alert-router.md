# Alert: blocking on the MikroTik router

How the addresses Alert wants blocked reach a RouterOS router. The settings are also listed on the [Alert page](alert.md#configuration).

## How it works today

By default Alert **pushes** to the router: it logs in over SSH and adds or removes entries of the address list `blocked_ips`, and the router does not fetch anything by itself (for the other way round see [the router fetches](#the-router-fetches-all-blocks-itself-experimental)). The list only collects addresses; a **firewall rule on the router** has to drop them.

```mermaid
flowchart LR
    S["honeypot, fail2ban, threat intel,<br/>manual block, Sentinel"] --> A["Sentinel Alert"]
    A -->|SSH, its own key| R["router: address list blocked_ips"]
    R --> F["firewall rule: drop"]
    A -.->|router unreachable| Q["block_queue.json"]
    Q -.->|sent later| R
```

Every 30 seconds Alert also reads the address lists and the filter and NAT rules, and shows them in the **Local Network** tab.

## Setting it up

### 1. A key for the router only

Give Alert a separate key for the router. Never use the key that logs in to your servers or an administrator's key.

```bash
sudo install -d -o sentinel-alert -g sentinel-alert -m 750 /etc/sentinel/sentinel-alert
sudo ssh-keygen -t ed25519 -N '' -C sentinel-alert-router -f /etc/sentinel/sentinel-alert/id_router
sudo chown sentinel-alert:sentinel-alert /etc/sentinel/sentinel-alert/id_router*
```

### 2. A user on the router

Copy `id_router.pub` to the router (Files) and run there, with your own administrator account. `192.0.2.10` stands for the address of the Alert machine:

```routeros
/user group add name=sentinel-alert policy=ssh,read,write
/user add name=sentinel-user group=sentinel-alert address=192.0.2.10 password="<long random password>"
/user ssh-keys import public-key-file=id_router.pub user=sentinel-user
```

| Policy | Why Alert needs it |
|---|---|
| `ssh` | to log in |
| `read` | to print the address lists and the filter and NAT rules |
| `write` | to add and remove list entries and to switch a rule on or off from the web UI |

No other policy is used. `address=` lets the account log in only from the Alert machine; once it has an SSH key, SSH refuses its password ([RouterOS manual: User](https://manual.mikrotik.com/docs/authentication-authorization-accounting/user/)). Ed25519 keys need a current RouterOS 7.

!!! warning "`write` is a lot of power"
    RouterOS cannot limit an account to one address list: with `write`, whoever holds the key can change the router's configuration. Protect the Alert machine accordingly.

### 3. Alert configuration

```ini
# /etc/sentinel/sentinel-alert.conf
[mikrotik]
host = 192.0.2.1
ssh_user = sentinel-user
ssh_key = /etc/sentinel/sentinel-alert/id_router
# block automatically (only with [mode] type = home)
auto_block = true
# never block these: your own networks and addresses
auto_block_ignore = 192.0.2.0/24, 198.51.100.7
```

Restart with `sudo systemctl restart sentinel-alert`. Without `ssh_key` here, Alert uses the shared `[scanner] ssh_key`. The host key of the router is stored on the first connection (`/var/lib/sentinel-alert/known_hosts`) and checked from then on. The name of the list, `blocked_ips`, cannot be changed.

### 4. The rule on the router

Without it nothing is blocked. An example for a router whose internet side is in the interface list `WAN`:

```routeros
/ip firewall filter add chain=input in-interface-list=WAN src-address-list=blocked_ips action=drop comment="sentinel blocked"
/ip firewall filter add chain=forward in-interface-list=WAN src-address-list=blocked_ips action=drop comment="sentinel blocked"
```

`add` puts a rule at the **end**: move both above every rule that accepts traffic from the internet (including forwarded ports). Connections already handled by FastTrack do not pass the filter rules. Keep your own addresses in `auto_block_ignore`, so that you cannot lock yourself out.

Only IPv4 is supported: Alert writes to `/ip firewall address-list`.

## What gets onto the list and for how long

| Comment on the router | Source | Lasts |
|---|---|---|
| `sentinel-honeypot` | honeypot hits, after `auto_block_threshold` of them within 24 hours | permanent entry, deleted by the daily maintenance (04:30) after `honeypot_block_days` (365) |
| `sentinel-auto` | fail2ban ban (at once), proxy attacks (after the threshold) | 1 week, or the `escalation` steps |
| `sentinel-geo` | country / ASN rules | 4 weeks |
| `sentinel-threatintel` | known attackers (`intel_autoblock`) | 4 weeks |
| `geo:…` | country block applied by hand | 4 weeks |
| set by the playbook | playbook action `block` | 4 weeks |
| `sentinel`, `sentinel-bulk`, or the caller's own | manual and bulk block, Sentinel through `service_token` | 1 week unless another time is chosen |
| `short-…` (the usual comment after the prefix) | the address has sent only sessions a web page can make a visitor's browser send (see below) | `short_block_seconds`, 1 hour by default |

- An address that is already on the list keeps its entry and remaining time; only a permanent block replaces a timed one.
- **Short blocks** (2026.12.081). A web page can make its visitor's browser connect to the honeypot, so that the visitor would be blocked. Sessions a browser can be made to send (HTTP with a browser `User-Agent` or with cut off headers, TLS, WebRTC/TURN, connections without any data), on every port, are marked `browser-like`. They count towards automatic, threat-intel and playbook blocks as before, but when an address sent nothing else, the block lasts only `[mikrotik] short_block_seconds` (default 3600, 60 to 86400) and its comment starts with `short-`. One other session from the address, also later, means the normal time. A short block never replaces or shortens another block, and every other block replaces it.
- Entries with a timeout are **not saved by the router: a reboot clears them** ([RouterOS manual: Address lists](https://manual.mikrotik.com/docs/firewall-and-quality-of-service/firewall/address-lists/)). Alert keeps its own record of its blocks and notices the reboot by the router's uptime (checked every 30 s): the blocks still valid are sent again with the remaining time, 100 per command, within about a minute after the router answers. Whitelisted and unblocked addresses are not sent. An entry you remove by hand on the router **without** a reboot stays removed; one removed right before a reboot (within the last 30 s) may return.

**Whitelist.** An address within `auto_block_ignore` is never added, whether automatically, manually or in bulk. Adding a network there does not remove entries already on the router: unblock them.

**Router unreachable.** A block that could not be sent waits in `/var/lib/sentinel-alert/block_queue.json` (at most 500 addresses, one day, survives a restart) and is sent when the router answers again. A command the router refused is not queued. **Unblocking is not queued**: if it fails, repeat it.

**Unblocking.** Use the router section of the **Local Network** tab (administrator), or `POST /api/mikrotik/unblock` with `{"ip": "203.0.113.5"}`. Such an address is not blocked again automatically until Alert restarts. Only `blocked_ips` is touched. By hand on the router:

```routeros
/ip firewall address-list remove [find list=blocked_ips address="203.0.113.5"]
```

## The Blacklist window in Sentinel

Sentinel 2026.12.189 shows everything that is blocked in one list: **Devices** → **Alert Nodes** tab → **Blacklist**. It has the entries of the router (through Alert), the blocks made for [Aegis](aegis.md#blocking) and the addresses machines ban themselves after failed logins.

**Who may use it:** `admin` and `superadmin`. With [permissions](../admin/permissions.md) set, the account also needs `infra`; an account with a machine scope has no access. An address is unblocked from here too, and the unblocking is written to the audit.

| Column | What it shows |
|---|---|
| **Address** | the address and its country; a link to its detail in Alert when `alert_url` is set |
| **Reason** | who or what blocked it, and the recorded attacks |
| **Blocked** | the start |
| **For how long** | the length and the end, or *permanent* |

| Reason | Meaning |
|---|---|
| Attack on the honeypot | hits on Alert's trap |
| Repeated attacks | a fail2ban ban or attacks on the proxy reported to Alert |
| Blocked country | a country or ASN rule |
| Known malicious address | threat intelligence in Alert |
| manual | a person blocked it from Sentinel; the name is shown |
| Manual, in bulk | a bulk block in Alert |
| On a public list of attackers, automatic (severe alert), from Home Assistant | blocks for Aegis |
| Repeated failed logins | a machine banned the address itself: the machine, the number of attempts and the accounts tried |
| other source | anything else, such as a single block made by hand in Alert; the comment from the router is shown |

- **Search** goes through the address, country, reason, machine and account names. The list next to it filters by reason. The newest blocks come first, 200 rows at a time.
- **Login bans** come from the open finding of the [agent's ban](auto-response.md#playbook-banning-brute-force-sources). When the finding is closed, the row disappears, but the ban on the machine stays until it runs out. Such a ban cannot be lifted from the window: do it on the machine (`fail2ban-client unban <IP>`).
- When the router does not answer, the window says so and shows only Sentinel's own records.

**Export.** **CSV** and **JSON** in the header download every address that matches the search and the filter, not only the rows on the screen. The arrow in a row downloads that one address as CSV. The columns are the address, country, provider, source, reason, who blocked it, start, end, number of attacks, first and last attack. Start and end are in UTC. CSV cells that a spreadsheet would run as a formula are escaped.

### Address audit

The magnifier in a row opens everything known about the address. It works in two steps.

1. **On opening**, Sentinel uses what you already have: the block, the country and provider from the local databases, the attacks and the risk score (0–100) from Alert, whether the address is on Alert's list of malicious addresses, login bans, the traffic seen by the Aegis sensor in the last 30 days, and the findings that mention the address. Nothing is sent to a registry or a reputation service. Only with `ip_info.ptr_public: true` is the DNS name looked up too; that query can reach a DNS server of the address owner (see [Configuration](../admin/configuration.md#live-connection-and-agent-map)).
2. **After you press "Look up in registries"**, the address (nothing else about it) goes to these services:

| Service | What it returns | When it is asked |
|---|---|---|
| RDAP (`rdap.org`, which redirects to the registry of the region) | owner, network name, range, contact for reports, dates of registration and change | always |
| RIPEstat (`stat.ripe.net`) | provider (AS), prefix, contact for reports, location | always |
| AbuseIPDB, VirusTotal, Shodan, GreyNoise | reputation | only those Alert has a key for (`[integrations]`); Alert asks them |

- Only public addresses can be looked up. Private ones never leave.
- The owner of the address is not contacted. The services themselves do see the query.
- Every lookup is written to the [audit](../admin/audit.md) with the account that asked. A complete answer is kept for an hour, so the same address is not sent again.
- A registry that does not answer does not hold up the others. The window then says that one failed.
- **More tools** at the bottom are links to foreign websites. A click opens the site and passes the address to it from your browser.
- **Export** saves everything the window shows, including the registry answers if you asked for them, as JSON.

Attacks and reputation need the connection to Alert (`aegis_blocking.service_token`) and Alert 2026.12.085 or newer.

## Checking that it works

1. In the web UI block the test address `203.0.113.5`.
2. On the router: `/ip firewall address-list print where list=blocked_ips`.
3. Rule counters grow with real traffic: `/ip firewall filter print stats`.
4. Unblock the test address.

```bash
journalctl -u sentinel-alert | grep -E 'mikrotik|router watch'
curl -s -H "X-API-Token: <api_token>" http://127.0.0.1:5056/api/mikrotik/data   # connected, last_error, pending_blocks
```

With `auto_block` on, a failure lasting 10 minutes (key, connection, refused block) sends a notification and creates a finding in Sentinel; recovery is reported too.

| Symptom | What to check |
|---|---|
| `Permission denied` | user name, imported public key, `address=` of the account, key file readable by `sentinel-alert` |
| Timeout or connection refused | `host`, the SSH service of the router and its allowed addresses, the router's `input` rules |
| Host key changed (router reinstalled) | make sure it really is your router, then `sudo -u sentinel-alert ssh-keygen -R 192.0.2.1 -f /var/lib/sentinel-alert/known_hosts` |
| Login works, blocking fails | the group lacks `write` |
| Address on the list, still attacking | the drop rule is missing, disabled or below an accept rule |
| Address missing from the list | whitelisted, `auto_block` off, `work` mode, threshold not reached, or the router has just been restarted (see the journal for `the router was restarted`) |

## Blocklist feed: fetching instead of pushing

Alert also has a [blocklist feed](alert.md#blocklist-feed) (off by default) that anyone with a token can download. **It is not a copy of `blocked_ips`** and does not replace the push (for all blocks see [the next but one section](#the-router-fetches-all-blocks-itself-experimental)).

| In the feed | Not in the feed |
|---|---|
| public addresses from the honeypot and the proxy monitor within `ttl_days` (30), with at least `min_hits` (3) hits or `min_services` (2) services | manual and bulk blocks, fail2ban bans, threat-intel, country and playbook blocks, incoming webhook events |
| | private addresses, `auto_block_ignore`, captured logins and commands, demo attacks generated by an administrator |
| | addresses that sent only `browser-like` sessions (see [short blocks](#what-gets-onto-the-list-and-for-how-long)) |

Unblocking on the router does not remove an address from the feed.

```bash
curl -H "Authorization: Bearer <token>" https://alert.example.org/feed/blocklist.txt
```

### RouterOS example

!!! warning "Not tested on a router"
    This script is put together from the RouterOS manual ([Fetch](https://manual.mikrotik.com/docs/system-information-and-utilities/fetch/), [Scripting](https://manual.mikrotik.com/docs/developer-guides/scripting/)) and has **not been run on a router**. Try it on a test device first.

```routeros
:local url "https://alert.example.org/feed/blocklist.txt"
:local auth "Authorization: Bearer <token>"
:local body ([/tool fetch url=$url http-header-field=$auth check-certificate=yes output=user as-value]->"data")
:if ([:len $body] >= 64512) do={ :error "feed truncated" }
:foreach row in=[:deserialize value=$body from=dsv delimiter=" " options=dsv.plain] do={
    :local ip [:toip ($row->0)]
    :if ([:typeof $ip] = "ip") do={
        :onerror e in={ /ip firewall address-list add list=sentinel_feed address=$ip timeout=1d } do={}
    }
}
```

- The script reads the download as data only. **Never `/import` a downloaded file**: it would run whatever the server sent.
- Keep `check-certificate=yes` (by default fetch does not check). The name in the certificate must match; for your own certificate authority import its certificate with `/certificate/import`.
- It fills a separate list, `sentinel_feed`; it needs its own drop rules, as above with `src-address-list=sentinel_feed`.
- An entry lasts a day; run the script from `/system scheduler`, e.g. hourly. An expired address that is still in the feed returns at the next run.
- `output=user` holds at most 63 KiB and cuts the rest silently, hence the length check. `/tool fetch` is not available in device mode `home`.
- The token can be read from the router's configuration. Give each router its own, so you can revoke it.

## The router fetches all blocks itself (experimental)

Instead of Alert writing to the router, the router can ask Alert for its blocks. Off by default; the push over SSH above keeps working beside it. Run both side by side first and compare the two lists, then [switch the push off](#switching-the-ssh-push-off).

!!! note "Tried on one router"
    The script ran on a small RouterOS 7 router with a few thousand entries, by hand and from the scheduler, with the policies `read,write,test`. Still unverified: behaviour after a router reboot, `:toip` on bad input and older RouterOS versions.

```ini
# /etc/sentinel/sentinel-alert.conf
[feed]
# independent of `enabled`, which publishes the attackers' list
router = true
```

Create a key of the kind *router* (settings window, checkbox *router*, or `POST /api/feed/tokens` with `{"name": "gw", "scope": "router"}`). It reads only the router's list, and a key of a recipient cannot read it. It is sent in the header only.

The list is Alert's record of its blocks: automatic, manual, bulk, country, threat-intel and playbook blocks, without unblocked, expired, whitelisted, private and IPv6 addresses. On the first start Alert adopts the entries already in `blocked_ips`.

| Request | Answer |
|---|---|
| `GET /feed/router/version` | `<revision>-<hour>`; changes with every block or unblock and at least hourly |
| `GET /feed/router?page=1&v=<version>` | `SAB1 <version> <pages>`, lines `<IPv4> <seconds>` (at most 7 days, renewed by each fetch), `END <lines>`; at most 5 pages of 1000 lines, a longer list has up to 2500 lines per page (12 500 addresses, Alert 2026.12.085; the script stays the same). What does not fit is left out and reported |
| `GET /feed/router/ack?v=<version>&n=<count>` | the router reports what it applied; shown next to the key and in `GET /api/feed/tokens` |

The script, saved on the router as `/system script` named `sentinel`:

The key is in a file, not in the script: RouterOS writes the whole source of an added script into its log, and `/export` contains scripts. Save the key, without a newline, as the file `sentinel-token.txt` (upload it, do not type it into the terminal).

```routeros
:if ([/system script job print count-only as-value where script=[:jobname]] > 1) do={ :error "busy" }
# the version already applied: kept in a timed address-list entry (globals of a scheduled run do not persist)
:local s [/ip firewall address-list find where list="sentinel_feed_state"]
:local sGen ""
:local sHour ""
:if ([:len $s] > 0) do={
    :set sGen [/ip firewall address-list get [:pick $s 0] comment]
    :set sHour [:pick $sGen ([:find $sGen "-"] + 1) [:len $sGen]]
}
:local u "https://alert.example.org/feed/router"
:local h ("Authorization: Bearer " . [/file get sentinel-token.txt contents])
:local get do={ :return ([/tool fetch url=$1 http-header-field=$2 check-certificate=yes-without-crl output=user as-value]->"data") }
:onerror e in={
    :local v [$get ("$u/version") $h]
    :if ($v != $sGen) do={
        :local hr [:pick $v ([:find $v "-"] + 1) [:len $v]]
        :local want [:toarray ""]
        :local p 1
        :local pages 1
        :while ($p <= $pages) do={
            :local r [:deserialize value=[$get ("$u\?page=$p&v=$v") $h] from=dsv delimiter=" " options=dsv.plain]
            :local last ([:len $r] - 1)
            :if (($r->0->0) != "SAB1" || ($r->0->1) != $v || ($r->$last->0) != "END" || [:tonum ($r->$last->1)] != ($last - 1)) do={ :error "bad feed" }
            :set pages [:tonum ($r->0->2)]
            :if ($pages > 5) do={ :error "too big" }
            :foreach x in=[:pick $r 1 $last] do={
                :local a [:toip ($x->0)]
                :local t [:tonum ($x->1)]
                :if ([:typeof $a] = "ip" && $t > 0 && $t <= 604800) do={ :set ($want->[:tostr $a]) $t }
            }
            :set p ($p + 1)
        }
        :local have [:toarray ""]
        :foreach e in=[/ip firewall address-list print as-value where list=sentinel_feed] do={ :set ($have->($e->"address")) ($e->".id") }
        :foreach ip,t in=$want do={
            :onerror x in={
                :local i ($have->$ip)
                :if ([:typeof $i] = "nothing") do={
                    /ip firewall address-list add list=sentinel_feed address=[:toip $ip] timeout=[:totime $t]
                } else={
                    :if ($hr != $sHour) do={ /ip firewall address-list set $i timeout=[:totime $t] }
                }
            } do={ :log warning "sentinel $ip: $x" }
        }
        :if ([:len $have] < 100 || [:len $want] * 2 >= [:len $have]) do={
            :foreach ip,i in=$have do={
                :if ([:typeof ($want->$ip)] = "nothing") do={ :onerror x in={ /ip firewall address-list remove $i } do={} }
            }
        }
        :if ([:len $s] > 0) do={ /ip firewall address-list set [:pick $s 0] comment=$v timeout=1d } else={ /ip firewall address-list add list=sentinel_feed_state address=192.0.2.1 comment=$v timeout=1d }
        $get ("$u/ack\?v=$v&n=" . [:len $want]) $h
    }
} do={ :log warning "sentinel sync: $e" }
```

```routeros
/system scheduler add name=sentinel start-time=startup interval=5m on-event=sentinel
```

The rules: first an accept for your management addresses (a list `sentinel_never` that only the router's administrator maintains), **then** the drop:

```routeros
/ip firewall filter add chain=input src-address-list=sentinel_never action=accept
/ip firewall filter add chain=input in-interface-list=WAN src-address-list=sentinel_feed action=drop
/ip firewall filter add chain=forward in-interface-list=WAN src-address-list=sentinel_feed action=drop
```

If the router already drops in `/ip firewall raw` (before NAT), add the same accept and drop pair there instead: `chain=prerouting in-interface=<WAN>`. It then covers forwarded ports too and no filter rules are needed.

`filter add` puts the rules at the **end**: move all three, in this order, above every rule that accepts traffic from the internet (including forwarded ports), otherwise the drop may block nothing.

- The script reads the download as data only; into the firewall goes only a value of the type IP address. **Never `/import` a downloaded file.**
- Keep the certificate check (`check-certificate`): by default fetch does not check. The name in the certificate must match, a private authority has to be imported, and the router needs the right time (NTP). `yes-without-crl` does not check revocation.
- A broken or cut off answer changes nothing; the entries run out by their timeouts. If Alert is unreachable for more than 7 days, permanent blocks end too.
- Safety stop: with 100 or more entries, a list that dropped below half removes nothing. After a mass unblock, clear `sentinel_feed` by hand.
- A block or unblock reaches the router within the scheduler interval. Measured on a small RouterOS 7 router with a few thousand entries: a run with nothing new takes a moment, a run after a change about 25 seconds at a quarter of the CPU; hence 5 minutes. After a reboot the first run fills the list again.
- `/tool fetch` is not available in device mode `home`.
- Publish only `/feed/` on the internet.

### When the router stops asking

A router key that has been used and then stays unused for 10 minutes is reported: push notification, live log and a finding in Sentinel. It is reported again when the router has been asking for 10 minutes without a longer break, so an occasional request does not end the alarm. Revoking the key or switching `router` off ends the watch of that key. After a restart Alert gives the router another 10 minutes. The finding is *high* with the push off, *medium* while it is on.

Only the requests are watched: a router that keeps asking but fails to apply the list is not reported (compare the time and count shown next to the key).

### Switching the SSH push off

```ini
[mikrotik]
# default true
push = false
[feed]
router = true
```

With `push = false` Alert never logs in to the router; `host`, `ssh_user` and `ssh_key` are not needed. A block is Alert's record: it expires, respects `auto_block_ignore` and unblocking, shows in the **Local Network** tab and at `/api/mikrotik/blocked`, and the daily maintenance still removes old honeypot blocks. `auto_block` works as before.

- Do this only after the router's script and its `sentinel_feed` rules are verified: from then on nothing else blocks.
- Only **public IPv4** addresses can be blocked; others are refused.
- The filter and NAT rules of the router are no longer shown and cannot be switched from the web UI.
- `push = false` without `router = true` blocks nothing (said in the journal at start).
- What is already in `blocked_ips` on the router stays there until its timeout; permanent entries until you remove them, and unblocking in Alert no longer touches them. Export what you need and clear the list and its rule, then remove the account and the key:

```routeros
/ip firewall address-list remove [find list=blocked_ips]
/user remove sentinel-user
```

- Back to the push: set `push = true` again. Blocks made meanwhile are sent to `blocked_ips` only after the next restart of the router.
