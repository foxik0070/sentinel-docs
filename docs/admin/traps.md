# Traps

A trap is something nobody has a reason to touch. Whoever touches it is lost, a scanner, or an attacker, so there are few false alarms. Sentinel has three kinds:

| Trap | Where | Catches | On by default |
|---|---|---|---|
| [Honeypot](#honeypot): fake services | [Alert](../components/alert.md) | attackers from the internet | yes, SSH on 2222 and HTTP on 8080 |
| [Maze](#maze): an endless "key recovery" | inside the honeypot | attackers who go further, mainly automated ones | yes, for half of the addresses in the SSH trap |
| [Decoy file](#decoy-file): made up access data | every machine with an agent | somebody who already is on the machine as root | yes |

```mermaid
flowchart LR
    I["Attacker<br/>on the internet"] --> H["Honeypot<br/>SSH, HTTP…"]
    H --> M["Maze<br/>never ends"]
    R["Attacker<br/>on a machine"] --> F["Decoy file<br/>/root/.recovery-api.conf"]
    F -->|uses the key| M
    H -->|low / medium| S["Sentinel"]
    H -.->|optional| B["block on the router"]
    F -->|critical| S
    M -->|finding| S
```

## Honeypot

Alert opens services that look real and only write down who came.

| Service | What the visitor sees |
|---|---|
| SSH (2222) | a greeting; with `ssh_capture` a whole login and a shell, see below |
| HTTP (8080) | a request for a name and password |
| `ftp`, `telnet`, `smtp`, `vnc`, `mysql`, `redis` | the greeting of that service |
| `rdp`, `smb` | an open port without any answer; only the connection is recorded |
| `minecraft` | a server that answers the server list and refuses the login |

The last three rows are off until you list them in `[honeypot] extra_services`. They use the usual ports (21, 23, 25, 5900, 3306, 6379, 3389, 445, 25565), so a real service must not be running there.

```ini
# /etc/sentinel/sentinel-alert.conf
[honeypot]
enabled = true
ssh_port = 2222
http_port = 8080
ssh_capture = true               # needs asyncssh; without it only a greeting
extra_services = telnet,redis    # empty = none
```

**SSH with `ssh_capture`.** Every name and password is accepted. The visitor gets a shell that remembers commands and answers the most common ones with prepared texts. **Nothing is executed**: there is no way from the input to a program. A session ends after a minute of silence, a connection after three minutes at the latest.

**What follows a hit:**

1. The address gets a country and a provider and is stored with what it sent.
2. Sentinel gets a finding `fail2ban_honeypot`, low; medium when what was sent contains typical commands of an attacker or is long. Commands typed in the SSH trap are in Alert; they do not raise the severity.
3. With `[mikrotik] auto_block = true` (home mode) the address is blocked on the router after 3 hits within 24 hours, for a year. When everything it sent could have been caused by a web page in the browser of an innocent visitor, the block lasts an hour.

**Private addresses are not caught.** The honeypot closes a connection from your own network without an answer and records nothing. The SSH trap talks to it, but does not record it either. The one exception is the maze over HTTP, because the decoy file is read by somebody inside.

### Safety

- With the package the honeypot is a service of its own, `sentinel-alert-honeypot`, under an account without rights, and it is not given the passwords and keys from the configuration of Alert.
- At most 200 connections at once, 10 from one address, so a flood does not take Alert down.
- Forward only the ports of the trap to it, never the web interface of Alert.

## Maze

Whoever finds the program `recover` in the SSH trap, or the address `/recover` on the HTTP honeypot, is offered the "recovery of an emergency key" hidden in three vaults. The first two can be solved. **The third never ends.** The attacker, often an automated one, spends time on it instead of on your machines. Fragments of the key are made up and open nothing.

Sentinel gets a finding when somebody from the internet starts to play, at most once in 6 hours.

```ini
[honeypot]
maze = true          # false = off
maze_share = 50      # how many percent of the addresses find it in the SSH trap
lure = false         # true = the game shows itself and is longer
```

### Showing the game where attackers look

Attackers often run a few commands and never list files, so they do not see the game. With `lure = true` (since Alert 2026.12.098, off by default, needs `maze`) the addresses of `maze_share` get a different machine; the other addresses and the [notice experiment](../components/alert.md#trap-evaluation) stay as they were.

- After the first command of a connection that looks around the machine, one line points at the game. A client that sends a single command gets it on the error output, so the output of its command stays as it was. An interactive shell shows it after the login, and in `cat /etc/motd`.
- A few common commands answer plausibly instead of `command not found`. Still nothing is executed.
- The game is richer: four vaults with an exit and an endless fifth one, a story, notes and clues (`recover story`, `read`, `status`, `hint`), over SSH and on `/recover`. The mail pages of the web maze carry the same notes.

## Fake graphics cards

```ini
[honeypot]
fake_gpu = true      # default false
```

Since Alert 2026.12.098. The SSH trap answers like a machine with two idle graphics cards and a matching processor and memory, with a directory that looks like the training of a model. It is text only: nothing runs, computes or can be downloaded. It works without `lure` and applies to every session; it needs `ssh_capture`.

`lure` and `fake_gpu` change what attackers see. Switch them on only between measurements of the notice, otherwise you compare different traps.

## Web maze

An invented company on the HTTP honeypot (since Alert 2026.12.098, off by default): a website with staff tools, a partner API with a guest token, source hosting, a build server, object storage, a vault, a staff directory and a mail archive. It is meant for AI attack agents and scripts: every page leaks access data and the way to two other services, without end. There is no prize and no shell; nothing is executed or fetched, and nothing of a request appears in an answer. Access data used from another address link the two addresses.

```ini
[honeypot]
web_maze = true      # default false
web_maze_hold = 0    # minutes a source is left alone before its automatic block (at most 1440)
```

- With it on, `/`, `/robots.txt`, `/staff`, `/api` and the pages of the company answer with its content; every other address answers as before, `/recover` too.
- Alert keeps one record for a source and visit instead of one for every request: how deep it got, how many requests, which services and linked addresses. The address detail and the live log show it, and the exported blocklist counts it as one hit.
- Load is limited: at most 2000 sources in memory, forgotten after 6 hours of silence, 60 pages a minute for one (then `429`), 4 kB an answer.
- Automatic blocking counts every request, as without the maze. With `web_maze_hold` above 0 the block of a source that entered the maze is sent only after that many minutes; a waiting block survives a restart. Bans from fail2ban and playbook rules do not wait. The attacker stays unblocked longer, so use it only when the trap reaches nothing else.
- Private addresses get no answer, as elsewhere in the honeypot, so test it from outside and read the warning about [testing](#testing-the-traps-safely) first.

## Decoy file

The agent places `/root/.recovery-api.conf`, readable only by root. It looks like access data for the recovery of the system: an address and a key. The key opens nothing, but it carries the name of the machine.

- **When somebody reads the file**, a critical finding comes within about five minutes. With auditd running it also says which account and program read it. Only a person closes the finding.
- **When somebody uses the key** on the honeypot, Alert reports from which machine the key is and from which address it was used. For that the file has to point to your Alert:

```yaml
# /etc/sentinel/agent_config.yaml
checks:
  decoy:
    enabled: true                                  # false removes the file
    url: http://alert.example.org:8080/recover     # the HTTP honeypot of your Alert
    secret: "<long random string>"                 # optional, the same as decoy_secret in Alert
```

**The secret.** Without it anybody who knows the format can make up a key with the name of any machine. With it the key is signed. In Alert it is `[honeypot] decoy_secret`; until all agents have it, set `decoy_accept_unsigned = true` there.

**Leave the file out of backups and antivirus scans** of `/root`, otherwise they raise the alarm. A program that has to read it goes to `checks.decoy.ignore_exe`; the conditions are in [the agent](../components/agent.md#decoy-file).

**The file is written once.** After changing `url` or `secret` delete it; the agent writes a new one within a few minutes.

**It does not work** on a volume mounted with `noatime`: the agent notices a read by the time of the last access.

## Testing the traps safely

Tell your colleagues first and do it when nobody else is dealing with an incident.

!!! warning "Do not block yourself"
    A test from the internet is a real hit. Before you start, put the address you will come from into `[mikrotik] auto_block_ignore` and restart Alert. Use made up names and passwords only: everything you type is stored.

| Trap | How | What you should see |
|---|---|---|
| HTTP honeypot | from outside, such as a phone without Wi-Fi: `curl -i http://<public address>:8080/` | `401`, with `web_maze` on the page of the invented company; a new record in Alert, a finding in Sentinel |
| SSH trap | from outside: `ssh -p 2222 test@<public address>`, any password, then `id` and `exit` | the prompt of a server; in Alert the record with the commands |
| Maze | also from inside: `curl http://<alert>:8080/recover`, then `curl http://<alert>:8080/recover/look` | the text of the game; from a private address **no** finding |
| Decoy file | on one test machine: `sudo cat /root/.recovery-api.conf` | within about five minutes a critical finding *Decoy file read* |
| Key of the decoy | with the address and key from that file: `curl "<address>?token=<key>"` | a finding *Decoy key used* with the name of the machine; the same machine and address at most once an hour |

After the test close the findings with a note that it was a test. The decoy finding stays open until you do.

When a test from inside shows nothing at the honeypot, that is right: see above. To check it from inside, look at `systemctl status sentinel-alert-honeypot`.

## When the trap itself fails

A dead trap looks like a night without attacks. Alert therefore watches it and sends a finding `sentinel_alert_honeypot_watch`:

| Finding | When |
|---|---|
| high | hits do not reach the database for 5 minutes |
| medium | unusual silence: at least 2 hours and three times longer than its longer pauses in the past; it needs a week of history and at least 20 hits a day |

With `[honeypot] enabled = false` nothing is watched.
