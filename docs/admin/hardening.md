# Securing the installation

What a fresh installation does by itself, what you have to do, and what Sentinel then checks.

Something may have leaked or somebody may have had access? See [After a compromise](compromise.md).

## What happens on a fresh installation

| Situation | Behaviour |
|---|---|
| No `config.yaml` at all | The web interface listens on `127.0.0.1` only. |
| No web password, or a well-known placeholder (`admin`, `CHANGE_ME`, `password` …) | A random password is generated and written once to `/var/lib/sentinel-commander/initial_admin_password` (mode 0600, root only). The log names the file, never the password. Setting a real password removes the file. |
| `viewer_password` empty or a placeholder (`viewer`) | The viewer account does not exist. |
| Existing installation with its own configuration | Nothing changes, except the two rows above when it still uses a placeholder. |

The account from `config.yaml` is the owner of the instance (superadmin), so keep its password in `web.password_hash`
(bcrypt), not in `web.password`:

```
python3 -c "import bcrypt,getpass;print(bcrypt.hashpw(getpass.getpass().encode(),bcrypt.gensalt()).decode())"
```

## Which parts run as root, and with what rights

The services run under their own accounts. Root is used only where the table says so.

| Part | Runs as | Elevated rights | Why |
|---|---|---|---|
| Sentinel (server) | `sentinel-commander` | group `systemd-journal`; one sudo rule, `systemctl restart sentinel-commander` (added only if there is no rule for `sentinel-commander` yet) | read the journal; restart itself after a configuration change |
| Agent, main process | `sentinel-agent` | no capability; groups `adm`, `systemd-journal`, `video` | read logs and hardware temperatures |
| Agent, root helper | **root**, one short process per request | full root, inside a sandbox without network | files only root can read (keys, crontabs, `sudoers.d`), SUID scan, SMART, `sshd -T`, accounts, process list, audit log |
| Agent, action helper | **root**, one short process per request | full root, without network | the reactions you enabled (ban an address, contain an account, end AI sessions) and the decoy file in `/root` |
| Agent, decoy helper | **root**, one short process per request | writes in `/root`, without network | the decoy file for a reporter without root (Overwatch) |
| Aegis (sensor) | `sentinel-aegis` | `CAP_NET_ADMIN`; read access by ACL to Suricata's logs, its own and the agent's configuration and the agent's token; polkit rule to start `suricata-rules.service` | maintain the blocking rules on the bridge; report alerts; update rules. Suricata is a separate service with its own rights |
| Alert | `sentinel-alert` | `CAP_NET_BIND_SERVICE`, `CAP_NET_RAW`; group `adm` | honeypot ports below 1024 (21, 23, 445); `arp-scan`; local web server logs |
| AI gateway | throwaway user (`DynamicUser`) | none; the configuration stays `root:root 0600` and arrives as a credential (systemd 247 or newer) | it only talks to the model backends |
| Console, mobile app | the user who starts them | none | clients of the API |
| Detectors, documentation | no process of their own | those of the Sentinel server | loaded by the server |
| HW robot | an ordinary user (`pi` in the sample unit) | access to GPIO | lights and sound |

**The root helpers of the agent** accept only a fixed list of operations. The read socket
(`/run/sentinel-agent-root.sock`) answers the agent and members of the group `sentinel-helper-clients`; the action
socket (`/run/sentinel-agent-act.sock`) only the agent. The kernel says who is asking. No operation takes a command or
an arbitrary file; the plan of a reaction is built from the configuration only root can write, and actions are limited
to 30 per hour.

Every question starts a new process, so since agent 2026.12.109 the reads of one cycle go in one request (`batch`: read
socket only, a fixed list of operations and commands). The process still ends after its answer.

A third socket (`/run/sentinel-agent-decoy.sock`, group `sentinel-helper-clients`) can do one thing only: place and
check the decoy file. It takes no arguments, and Overwatch gets no other right through it.

**Rights on other machines.** A service without root on its own host can still hold strong rights elsewhere. The server
connects over SSH as `ssh_execution.user` (default `root`; with another user, commands that need root get `sudo -n`, so
the sudo rule on the host decides what is possible). Alert collects over SSH as `[collector] ssh_user` (default `root`)
and manages the router with its own account. Give each only what it needs.

**Configuration of the agent.** Before every start, root gives the group `sentinel-agent` read access to
`/etc/sentinel/agent_config.yaml` again (never write access; only a plain root-owned file), so a management tool that
set it to `root:root` does not stop the agent after a restart. Set `root:sentinel-agent 0640` in such a tool anyway.

**Fallback to root.** When the package cannot create the user, or the user cannot read something the service needs, it
writes `/etc/systemd/system/<unit>.d/10-package-run-as-root.conf` and prints a warning. The service then runs as root;
remove the cause and reinstall the package. For agents and Aegis sensors Sentinel shows a red **ROOT** badge next to the
version, and the [self-check](self-check.md#a-component-runs-as-root) opens a finding (for the server too). Check any service with `systemctl show -p User <unit>`. An agent on the same host as an Aegis sensor older than
2026.12.006 stays root on purpose.

## If a part is taken over

What somebody who controls one part gets. Its secrets are the ones to revoke, see [After a compromise](compromise.md).

| Taken over | It can | It cannot |
|---|---|---|
| Agent (its machine) | send false or no reports of that machine with its token; with a shared registration token in the configuration also register new names, which wait for approval | be steered from Sentinel: it opens no port and accepts no commands, so the way from the server to the machines does not exist there |
| Aegis sensor | see, change and drop the traffic that passes its bridge; send false or no reports with the token of its host's agent | have a new sensor counted before a superadmin confirms it |
| Sentinel Alert | use its SSH key on every machine that accepts it (`ssh_user`, by default `root`) and its account on the router; send false reports with its token | (give it only the accounts and machines it needs) |
| AI gateway | read every question and answer, which carry texts of findings and names of machines; return false answers; use the keys of the backends | (mark backends outside your network `external: true` and limit who may use them) |
| Notification service | see who is sent to, when and how often; drop or delay messages | read, change or forge a message ([Notification service](../components/notify.md)) |
| Proxy | see [What a proxy can and cannot do](../components/proxy.md#what-a-proxy-can-and-cannot-do) | |

## Which interface listens

`web.host` in Sentinel, `[server] host` in Alert and `[honeypot] host` in Alert take an address, a host name or the
**name of a network interface**:

```yaml
web:
  host: eth1        # the first IPv4 address of eth1; eth0, which faces the internet, gets nothing
```

```ini
[server]
host = eth1
[honeypot]
# the honeypot may listen on several (comma-separated)
host = eth0, eth2
```

- The web interface takes **one** address; for several use `0.0.0.0` and a firewall.
- A name that cannot be resolved (an interface that does not exist or has no address) makes the service listen on
  `127.0.0.1` and says so in the log: a service that listens nowhere is safer than one that listens everywhere by mistake.
- Without any configuration file the default is `127.0.0.1`; an existing configuration without `host` keeps `0.0.0.0`.

## TLS

Credentials and the session cookie must not cross the network in clear text. The commands only write a key and a
certificate and print the lines to add; they change no configuration and restart nothing:

```
sentinel-tls            # Sentinel   (package sentinel-commander)
sentinel-alert-tls      # Alert      (package sentinel-alert)
  --name sentinel.example.org --ip 192.0.2.10 --days 825 --owner sentinel-commander:sentinel-commander
```

The certificate lists every name and interface address of the machine. Compare the fingerprint it prints with the one the
browser warning shows. Agents verify the server with a copy of the certificate (`sentinel_api.ca_bundle`).
Behind a reverse proxy that terminates TLS, set `web.host: 127.0.0.1` instead.

With HTTPS directly in Sentinel (2026.12.185), TLS 1.2 offers only ciphers with forward secrecy and authenticated encryption (ECDHE with AES-GCM or ChaCha20) and TLS 1.3 is unchanged; a client that knows none of them cannot connect. The `Server` header does not name the Werkzeug and Python versions.

## Firewall samples

`/usr/share/sentinel-commander/firewall/` and `/usr/share/sentinel-alert/firewall/` contain **sample** rules that nothing
activates: `nftables-sentinel.nft` and firewalld service files (`firewalld-README.txt` has the commands).
They open the web ports to the management network and the agents, the honeypot ports to everyone (with a rate limit),
and nothing else. Check them with `nft -c -f <file>` and keep a second SSH session open when you load them.

## Where the packages come from

- **Signed packages.** They come from <https://repo.foxik-iot.cz/sentinel> ([Installation](installation.md#1-add-the-package-repository)),
  signed with the Sentinel release key (RSA 4096, fingerprint `A221 EB81 4566 FCCE 99B1  9EBF 240E E2E1 1D07 03AC`). `dnf` checks the signature inside each
  `.rpm` (`gpgcheck=1`) and of the metadata (`repo_gpgcheck=1`); `apt` checks the signed metadata, which holds the
  checksum of every `.deb`. A `.deb` copied by hand has a detached `.asc` next to it. Verify the fingerprint against this
  documentation or the project README, not only against the key file served by the repository.
- **Dependencies with a hash check.** Packages that install Python libraries (Alert, AI gateway, console) carry a lock
  file per Python version and install with `pip --require-hashes`: exactly the files resolved at release time, nothing else.
  If the check fails the installation stops; `SENTINEL_ALLOW_UNLOCKED=1` turns it off on purpose. Sentinel itself is
  checked against the advisory database and described by an SBOM, but not hash-locked (its large scientific libraries have
  many platform builds).
- **SBOM and audit.** The CycloneDX lists of dependencies (`*.sbom.cdx.json`) are in the repository under `/sbom/`. A
  known vulnerability for which a fixed version exists stops the release.

## What Sentinel checks by itself

At start and then every hour. Each problem is its own finding in the infrastructure list (`SENTINEL|insecure_install|<id>`)
with the fix in the text; it closes when the problem is gone.

| Finding | Severity | Meaning |
|---|---|---|
| `initial_password` | medium | no web password configured; the generated one is in use |
| `plain_http` | medium | the web interface is on a network address over plain HTTP, with no TLS and no proxy in `trusted_proxies` |
| `plaintext_password` | low | the password in `config.yaml` is readable, not a bcrypt hash |
| `config_readable` | high | `config.yaml` readable by every user of the machine |
| `secret_files` | high | `client_api_key`, `secret_key` or the initial password file readable by others |
| `data_dir_open` | medium | the data directory open to other users |
| `ldap_plain` | medium | LDAP login without TLS |
