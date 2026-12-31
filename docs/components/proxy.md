# Sentinel Proxy

![proxy](../assets/visuals/proxy.webp)

**Sentinel Proxy** is a small service for machines in a separated network. Their [agents](agent.md) send reports to the proxy and the proxy passes them on to Sentinel. The machines need no way to Sentinel, the firewall needs one rule instead of many, and nothing but the reports gets through: no web interface, no login, no other address.

!!! info "In development"
    Sentinel Proxy is in development and has no public package yet. Sentinel 2026.12.196 or newer already supports it; as long as `agent_relays` is empty, nothing changes. This page describes how the parts work together.

```mermaid
flowchart LR
    subgraph Net["Separated network"]
        A1["agent"]
        A2["agent"]
    end
    A1 -->|"HTTPS 8443<br/>signed report"| P["Sentinel Proxy<br/>queue on disk"]
    A2 --> P
    P -->|"HTTPS 443<br/>the same report"| S["Sentinel<br/>verifies every agent"]
```

- **The proxy decides nothing.** Every machine signs its reports itself and Sentinel verifies them itself. The proxy adds only its own signed note: when the report came and from which address.
- **When Sentinel is away**, reports with findings wait on the disk of the proxy and are delivered later.
- **Sentinel shows it.** The list of agents and the detail of a machine say *via proxy* and its name next to the address.

## What a proxy can and cannot do

This matters when somebody takes the proxy over.

| It can | It cannot |
|---|---|
| read the reports that go through it, also those waiting on its disk | make up or change a report of a machine |
| hold a report back or drop it | open or close findings by sending an old report again |
| say a false address of a machine; Sentinel therefore writes *via proxy* next to it | act as another machine with its own key |
| read the token of an agent that sends it; with `sign_requests: only` no token is sent | reach anything in Sentinel but the address for reports |
| give the agent a false answer, for example that the report was accepted | mislead Sentinel about what the machine signed |

One gap remains: a token that Sentinel issues itself (registration with the shared token, [rotation](../admin/agents.md#token-rotation)) passes through the proxy in the answer. Register machines behind a proxy with a token of their own.

## What you need

| Part | Requirement |
|---|---|
| A machine that sees both networks | a container is enough: 1 CPU, 256 MB of memory, 256 MB of disk for the queue, Python 3.9 or newer |
| A certificate for the name of the proxy | the agents must trust it: a public authority, or your own in `ca_bundle` |
| Sentinel Commander | 2026.12.196 or newer. An older one takes only live reports; stored ones wait in the proxy |
| Agents | any that sign their reports (the default). An ordered list of routes needs agent 2026.12.124 or newer |
| Exact time | on the proxy and on the server; a difference over 5 minutes stops the delivery of stored reports |

## First installation

A worked example from an empty container to the last agent. Replace the names and addresses with your own and keep the order: after every step it says what you should see.

### The example

| Machine | Name and address | Who connects where |
|---|---|---|
| Sentinel | `sentinel.example.org`, `198.51.100.20` | takes connections on port 443; never connects to the proxy or the agents |
| Proxy, a container in both networks | `proxy.example.org`, in Sentinel `proxy-1`; `192.0.2.10` towards the agents, `203.0.113.10` towards Sentinel | takes agents on `192.0.2.10:8443`, connects to `198.51.100.20:443` |
| First agent | `web-01`, `192.0.2.21` | connects to `proxy.example.org:8443` |
| Other agents | `web-02` and more, network `192.0.2.0/24` | the same |

Both certificates in the example are from a public authority. For the other cases see [Let's Encrypt](#certificate-from-lets-encrypt) and [Sentinel with a self-signed certificate](#sentinel-with-a-self-signed-certificate).

### Step by step

#### 1. Name and firewall

Give the proxy a name the agents can resolve. Allow agents → proxy on port 8443 and proxy → Sentinel on port 443, nothing more.

*What you should see:* `getent hosts proxy.example.org` on `web-01` prints `192.0.2.10`, and `ip route get 198.51.100.20` on the proxy says `src 203.0.113.10`. With an address translation on the way, Sentinel sees another address; step 3 needs the one it sees.

#### 2. Register the proxy in Sentinel

Sign in as **superadmin** and open **Machines → Manage Agents**, tab **Agents**, button **Register**. Enter the name `proxy-1`, press **Generate token** and copy the token.

*What you should see:* *Token for proxy-1:* and 64 characters. Sentinel shows them only once. `proxy-1` is in the list as offline, until step 7. Other roles, and an API key with the right to actions, get the answer `403`.

#### 3. Allow it to relay

In `/etc/sentinel/config.yaml` on Sentinel, then `systemctl restart sentinel-commander`:

```yaml
trusted_proxies: ["127.0.0.1", "::1", "203.0.113.10"]   # the address Sentinel sees; keep what is there already
agent_relays: ["proxy-1"]                               # the name from step 2
```

*What you should see:* Sentinel opens again and looks the same as before. The setting shows itself in step 8.

#### 4. Install the proxy

Without a package for now: copy the source directory `sentinel-proxy` to the machine of the proxy and run, as root, in the directory above it:

```bash
useradd -r -M -d /var/lib/sentinel-proxy -s /sbin/nologin sentinel-proxy
cp -r sentinel-proxy /opt/sentinel-proxy && chown -R root:root /opt/sentinel-proxy && chmod -R a+rX,go-w /opt/sentinel-proxy
install -d -m 750 -g sentinel-proxy /etc/sentinel-proxy
install -d -m 700 -o sentinel-proxy -g sentinel-proxy /var/lib/sentinel-proxy
install -m 640 -g sentinel-proxy /opt/sentinel-proxy/proxy.example.conf /etc/sentinel-proxy/proxy.conf
install -m 755 /opt/sentinel-proxy/service/sentinel-proxy /usr/bin/sentinel-proxy
install -m 644 /opt/sentinel-proxy/service/sentinel-proxy.service /etc/systemd/system/
systemctl daemon-reload
```

The service gets its own user and does not run as root.

*What you should see:* `systemctl is-active sentinel-proxy` says `inactive`: nothing is started yet.

#### 5. Token and certificate

On the proxy. The certificate must be for `proxy.example.org`:

```bash
cd /etc/sentinel-proxy
install -m 640 -g sentinel-proxy /dev/null key && cat > key     # paste the token, Enter, Ctrl+D
install -m 644 -g sentinel-proxy /path/to/fullchain.pem cert.pem
install -m 640 -g sentinel-proxy /path/to/private.key cert.key
```

*What you should see* after `stat -c '%a %U:%G %n' *`:

```text
640 root:sentinel-proxy cert.key
644 root:sentinel-proxy cert.pem
640 root:sentinel-proxy key
640 root:sentinel-proxy proxy.conf
```

#### 6. Configuration

The file `/etc/sentinel-proxy/proxy.conf`:

```ini
[proxy]
name = proxy-1
key_file = /etc/sentinel-proxy/key
server = https://sentinel.example.org
certificate = /etc/sentinel-proxy/cert.pem
certificate_key = /etc/sentinel-proxy/cert.key
sources = 192.0.2.0/24
```

The check sends Sentinel one signed report of the proxy, so from then on it knows the proxy as a machine that reports: go on to the next step, otherwise it is reported as silent.

*What you should see* after `sentinel-proxy --check`:

```text
The configuration is correct: proxy-1, port 8443.
The certificate of the proxy is valid until 2027-03-27.
The server sentinel.example.org:443 answers and its certificate is right.
Sentinel accepts the proxy proxy-1: its token, approval, agent_relays and clock are right.
```

A mistake is named and nothing starts, for example `configuration error: /etc/sentinel-proxy/key: everybody on this machine can read or change it (chmod o= /etc/sentinel-proxy/key)`. Verification of certificates cannot be switched off.

#### 7. Start

`systemctl enable --now sentinel-proxy`

*What you should see* in `journalctl -u sentinel-proxy` is one line, and within a minute `proxy-1` is online in Sentinel:

```text
INFO sentinel_proxy: Sentinel Proxy 2026.12.001 on 0.0.0.0:8443
```

When the token is wrong, the log says `the server refused the report of the proxy: 401`.

#### 8. One agent first

On `web-01` in `/etc/sentinel/agent_config.yaml`; its `token` stays as it is:

```yaml
sentinel_api:
  url: https://proxy.example.org:8443
  sign_requests: only                    # the token never leaves the machine
```

*What you should see:* `python3 /opt/sentinel-agent/sentinel_agent.py --doctor` ends with these lines. `404` is right here, the proxy has no web page:

```text
[OK  ] connection          the server answers (HTTP 404, 61 ms)

No problem found.
```

Then `systemctl restart sentinel-agent`. Within a few minutes Sentinel shows `web-01` online with `192.0.2.21 · via proxy proxy-1`. If it shows the address of the proxy instead, go back to `trusted_proxies` in step 3.

#### 9. Try an outage

Before you rely on the proxy, block the way from the proxy to Sentinel for a few minutes, then open it.

*What you should see* in the log of the proxy. The reason after `away:` depends on how you blocked the way, the number is that of the stored reports and may be 0:

```text
WARNING sentinel_proxy: the server is away: [Errno 111] Connect call failed ('198.51.100.20', 443)
INFO sentinel_proxy: the server is back, 2 request(s) wait
```

For an hour Sentinel shows the finding `proxy_server` with the times of the outage. `proxy_loss` must not appear.

#### 10. The other agents

The same way as in step 8. Then close their direct way to Sentinel.

*What you should see:* every machine behind the proxy has *via proxy proxy-1* next to its address.

An agent that may use more ways, for example two proxies, gets [`sentinel_api.routes`](agent.md#routes-to-the-server) instead of `url`.

### The complete files

`/etc/sentinel-proxy/proxy.conf` on the proxy:

```ini
[proxy]
name = proxy-1
key_file = /etc/sentinel-proxy/key
server = https://sentinel.example.org
# only when Sentinel has a self-signed certificate or one of your own authority:
# server_ca = /etc/sentinel-proxy/sentinel-ca.pem
certificate = /etc/sentinel-proxy/cert.pem
certificate_key = /etc/sentinel-proxy/cert.key
sources = 192.0.2.0/24
```

The part of `/etc/sentinel/config.yaml` on Sentinel:

```yaml
trusted_proxies: ["127.0.0.1", "::1", "203.0.113.10"]
agent_relays: ["proxy-1"]
```

The part of `/etc/sentinel/agent_config.yaml` on `web-01`:

```yaml
sentinel_api:
  url: https://proxy.example.org:8443
  token: <the token of web-01, not of the proxy>
  hostname: web-01
  sign_requests: only
  # only when the certificate of the proxy is from an authority of your own:
  # ca_bundle: /etc/sentinel/proxy-ca.pem
```

### Certificate from Let's Encrypt

Get a certificate for `proxy.example.org` with `certbot`. The usual check over HTTP needs port 80 of the proxy reachable from the internet; a proxy in a closed network uses the check over DNS.

The service runs as its own user and cannot read `/etc/letsencrypt`. It reads copies and only at its start. So the renewal must copy the files and restart it. Create `/etc/letsencrypt/renewal-hooks/deploy/sentinel-proxy`:

```sh
#!/bin/sh
set -e
NAME=proxy.example.org
[ "${RENEWED_LINEAGE##*/}" = "$NAME" ] || exit 0
cd /etc/sentinel-proxy
install -m 644 -g sentinel-proxy "$RENEWED_LINEAGE/fullchain.pem" cert.pem
install -m 640 -g sentinel-proxy "$RENEWED_LINEAGE/privkey.pem" cert.key
systemctl try-restart sentinel-proxy
```

Make it executable and run it once by hand. In step 5 this replaces the last two commands:

```bash
chmod 755 /etc/letsencrypt/renewal-hooks/deploy/sentinel-proxy
RENEWED_LINEAGE=/etc/letsencrypt/live/proxy.example.org /etc/letsencrypt/renewal-hooks/deploy/sentinel-proxy
```

*What you should see:* no output, new `cert.pem` and `cert.key` in `/etc/sentinel-proxy`, and `sentinel-proxy --check` says the date of the new certificate. Certbot runs the script after every renewal; for other certificates on the machine it does nothing. A service that is stopped stays stopped.

### Sentinel with a self-signed certificate

`sentinel-proxy --check` says `cannot be used: self-signed certificate`. Copy the certificate of Sentinel, never its key, to the proxy. When it was made by `sentinel-tls`, it is `/etc/sentinel/tls/sentinel.crt`:

```bash
install -m 644 sentinel.crt /etc/sentinel-proxy/sentinel-ca.pem
openssl x509 -in /etc/sentinel-proxy/sentinel-ca.pem -noout -ext subjectAltName
```

The second command prints the names and addresses in the certificate. **The address in `server` must be one of them**, otherwise the check says `certificate is not valid for '…'`. Then in `proxy.conf`, with the port when Sentinel does not listen on 443:

```ini
server = https://sentinel.example.org:5050
server_ca = /etc/sentinel-proxy/sentinel-ca.pem
```

*What you should see:* `sentinel-proxy --check` says `answers and its certificate is right`. When Sentinel gets a new certificate, the proxy needs a new copy and a restart; until then reports wait in its queue. For a certificate of your own authority put the certificate of that authority into `server_ca`.

### The way back

To return an agent to the direct connection:

1. Allow machine → Sentinel on port 443 in the firewall.
2. In its configuration put back `url: https://sentinel.example.org`. Remove `ca_bundle` of the proxy, or replace it with the one for Sentinel. The token stays, `sign_requests: only` may stay.
3. Check it with `--doctor` and restart the agent.

*What you should see:* with the first direct report *via proxy* disappears.

To remove the proxy itself, wait until the last agent is back and nothing waits: `ls /var/lib/sentinel-proxy/queue | wc -l` prints `0`. Then `systemctl disable --now sentinel-proxy`, delete `proxy-1` in the list of agents, take it out of `agent_relays` and its address out of `trusted_proxies`, and restart Sentinel.

## Settings in Sentinel

| Setting | Default | Meaning |
|---|---|---|
| `agent_relays` | empty | names of the machines that may relay reports of others, as they are in the list of agents. Empty = nobody |
| `agent_relay_max_age_hours` | `72` | how old a stored report may be when it arrives (1 to 168). Never less than `queue_hours` of the proxy, otherwise its last reports are refused |
| `trusted_proxies` | the machine itself | add the address of the proxy, so that Sentinel sees the addresses of the machines and not of the proxy |

They are read at the start of Sentinel.

## Settings of the proxy

| Setting | Default | Meaning |
|---|---|---|
| `name`, `key_file` | required | the name of the proxy in Sentinel and the file with its token |
| `server`, `server_ca` | required; authorities of the system | address of Sentinel (`https://`), a file with your own certificate authority |
| `certificate`, `certificate_key` | required | what the agents see: the whole chain and its key |
| `sources` | required | addresses and networks that may connect |
| `listen`, `port` | `0.0.0.0`, `8443` | where the proxy listens |
| `paths` | `agent` | what goes through: `agent`, `aegis`, `overwatch`. The last two send a token and need `forward_tokens = yes` |
| `forward_tokens` | `no` | pass tokens on. They are never stored |
| `max_body_mb` | `4` | the biggest report |
| `requests_per_minute`, `connections_per_source` | `120`, `10` | limits for one address |
| `nat_sources`, `nat_requests_per_minute` | — , `600` | parts of `sources` with many machines behind one address (NAT): half of the connections and of the queue, own limit of requests |
| `queue_mb`, `queue_requests`, `queue_hours` | `256`, `20000`, `72` | limits of the queue; one address may use a quarter of the first two |
| `data_dir` | `/var/lib/sentinel-proxy` | the only place the service writes to |

After a change: `sentinel-proxy --check && systemctl restart sentinel-proxy`. The queue stays.

A renewed certificate of the proxy (the same files) is loaded within a minute without a restart. `sentinel-proxy --status` shows what waits, when Sentinel last answered, the last outage and what was lost. `--check` also sends a signed report and says whether Sentinel accepts the proxy. The unit is `Type=notify` with a watchdog.

!!! warning "The queue is readable on the disk"
    Stored reports are not encrypted, only the service can read the files. Think of it when you choose the disk and its backup.

## When Sentinel is away

1. The proxy stores reports with findings. Reports that only say "I am alive" are not stored.
2. The agent gets the answer `503` and also keeps its own events (500 at most), as without a proxy.
3. When Sentinel is back, live reports go first, stored ones behind them, the oldest first.
4. A full queue refuses new reports, it does not delete old ones. What waits longer than `queue_hours` is deleted, counted and reported as lost.

### Delivered late

A stored report says what was true earlier. Sentinel compares when the machine signed it:

- **The machine has said nothing newer:** findings open and close as usual.
- **The machine has said something newer:** the report goes only to the history of the machine, marked *delivered late*, with the time of the machine and the name of the proxy. Nothing opens or closes.

A stored report never makes a machine online and does not change its measured values.

### A critical finding that came late

A machine that was taken over during the outage may never repeat its last alarm. Sentinel therefore waits ten minutes. For critical findings the machine has not repeated by itself it opens **one finding for that machine**, *Critical findings from an outage* (critical), with a list of what came and when.

**Only a person closes it.** Examine the machine itself, not only its present state in Sentinel: logins, processes and the state of the agent at the time of the outage.

### A silent proxy

When the proxy stops reporting, there is **one finding**, *Agent not reporting* for the proxy. It says how many machines are behind it and names some. The machines are shown as offline, but they get no findings of their own. A machine that stays silent after the proxy is back gets its own finding.

With the proxy in maintenance nothing is reported, neither the proxy nor the machines behind it. When you switch its reports off with the bell, each machine behind it is reported separately again.

## Findings

| Finding | When |
|---|---|
| `proxy_queue` | reports wait: a warning over 50 % of a limit of the queue, critical over 90 %; a warning also when Sentinel does not accept stored reports |
| `proxy_loss` | reports were lost, refused or damaged in the last 24 hours, with numbers and reasons |
| `proxy_server` | Sentinel was unreachable for the proxy in the last hour, for how long and when. An outage under 10 minutes that is the only one in a day, or one caused by a restart of Sentinel itself, stays a record without a notification |
| `proxy_certificate` | the certificate of the proxy or of Sentinel ends in 21 days, critical in 7 |
| `proxy_refused` | the proxy refused requests in the last hour: without a signature, too many, too big, no memory or space. The addresses are in its log |
| `proxy_late_critical` | Sentinel's own: [critical findings from an outage](#a-critical-finding-that-came-late); only a person closes it |
| `agent_server_route` | from an agent with more routes: it has not used the first one for more than an hour (low) |

## Troubleshooting

| What you see | What to do |
|---|---|
| `unknown method or path` in the log | the address of an agent is wrong: it takes the address of the proxy without a path |
| Nothing arrives | `sentinel-proxy --check`, `journalctl -u sentinel-proxy` |
| `not in sources` | add the network of the agent to `sources` |
| `no signature` | the agent has `sign_requests: off`; set `only` |
| The agent writes `503` | Sentinel is away, the agent keeps its events |
| `the server is away: … certificate …` | the proxy does not trust the certificate of Sentinel: `server_ca`, or another name in `server` |
| `it does not know them` | this version of Sentinel cannot take stored reports; they wait up to `queue_hours` |
| `refused unknown` | the name of the proxy is not in `agent_relays`, or the proxy is not approved |
| `refused bad` | `key_file` holds an old or a wrong token |
| `refused skew` | the clocks of the proxy and Sentinel differ |
| `too old for the server` | set `agent_relay_max_age_hours` to at least `queue_hours` |
| All machines have the address of the proxy | add the proxy to `trusted_proxies` in Sentinel |
