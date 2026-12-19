# Securing the installation

What a fresh installation does by itself, what you have to do, and what Sentinel then checks.

## What happens on a fresh installation

| Situation | Behaviour |
|---|---|
| No `config.yaml` at all | The web interface listens on `127.0.0.1` only. |
| No web password, or a well-known placeholder (`admin`, `CHANGE_ME`, `password` …) | A random password is generated and written once to `/var/lib/sentinel/initial_admin_password` (mode 0600, root only). The log names the file, never the password. Setting a real password removes the file. |
| `viewer_password` empty or a placeholder (`viewer`) | The viewer account does not exist. |
| Existing installation with its own configuration | Nothing changes, except the two rows above when it still uses a placeholder. |

The account from `config.yaml` is the owner of the instance (superadmin), so keep its password in `web.password_hash`
(bcrypt), not in `web.password`:

```
python3 -c "import bcrypt,getpass;print(bcrypt.hashpw(getpass.getpass().encode(),bcrypt.gensalt()).decode())"
```

## Which user the services run as

- **Sentinel** runs as the user `sentinel` (created by the package on install and upgrade). The data it writes (`/var/lib/sentinel`, `/var/log/sentinel`, `data`) is handed over to it, the config stays owned as it was and is readable by the group `sentinel`, and a sudo rule that only allows restarting itself is added when none for `sentinel` exists. The files of the agent in `/var/lib/sentinel` (`state.json`, `agent_*`, `auth_bans.json`, `reactions.log`, `oom_journal.cursor`) stay with root. If the user cannot be created, a drop-in `10-package-run-as-root.conf` keeps the service on root, and the install prints a warning.
- **AI gateway** runs as a throwaway user (`DynamicUser`); its config stays `root:root 0600` and reaches the service as a credential (systemd 247 or newer).
- The agent stays root on purpose: it reads protected files and carries out the reactions.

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
host = eth0, eth2      # the honeypot may listen on several (comma-separated)
```

- The web interface takes **one** address; for several use `0.0.0.0` and a firewall.
- A name that cannot be resolved (an interface that does not exist or has no address) makes the service listen on
  `127.0.0.1` and says so in the log: a service that listens nowhere is safer than one that listens everywhere by mistake.
- Without any configuration file the default is `127.0.0.1`; an existing configuration without `host` keeps `0.0.0.0`.

## TLS

Credentials and the session cookie must not cross the network in clear text. The commands only write a key and a
certificate and print the lines to add; they change no configuration and restart nothing:

```
sentinel-tls            # Sentinel   (package sentinel)
sentinel-alert-tls      # Alert      (package sentinel-alert)
  --name sentinel.example.org --ip 192.0.2.10 --days 825 --owner sentinel:sentinel
```

The certificate lists every name and interface address of the machine. Compare the fingerprint it prints with the one the
browser warning shows. Agents verify the server with a copy of the certificate (`sentinel_api.ca_bundle`).
Behind a reverse proxy that terminates TLS, set `web.host: 127.0.0.1` instead.

## Firewall samples

`/usr/share/sentinel/firewall/` and `/usr/share/sentinel-alert/firewall/` contain **sample** rules that nothing
activates: `nftables-sentinel.nft` and firewalld service files (`firewalld-README.txt` has the commands).
They open the web ports to the management network and the agents, the honeypot ports to everyone (with a rate limit),
and nothing else. Check them with `nft -c -f <file>` and keep a second SSH session open when you load them.

## Where the packages come from

- **Signed packages.** Releases are signed with the Sentinel release key (RSA 4096, fingerprint
  `A221 EB81 4566 FCCE 99B1  9EBF 240E E2E1 1D07 03AC`, file `sentinel-release.asc` attached to every release). The signature
  is inside the `.rpm` (`rpm -K` must say `digests signatures OK`; set `gpgcheck=1` and list the key in `gpgkey=` once all
  packages in your repository are signed); a `.deb` has a detached `.asc`, and each release has a signed `SHA256SUMS`.
  Verify against a second source of the fingerprint, not only the file next to the package.
- **Dependencies with a hash check.** Packages that install Python libraries (Alert, AI gateway, console) carry a lock
  file per Python version and install with `pip --require-hashes`: exactly the files resolved at release time, nothing else.
  If the check fails the installation stops; `SENTINEL_ALLOW_UNLOCKED=1` turns it off on purpose. Sentinel itself is
  checked against the advisory database and described by an SBOM, but not hash-locked (its large scientific libraries have
  many platform builds).
- **SBOM and audit.** Every release has a CycloneDX list of its dependencies (`*.sbom.cdx.json`, covered by the signed
  checksums). A known vulnerability for which a fixed version exists stops the release.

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
