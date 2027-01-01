# Package repository and releases

Signed `.deb` and `.rpm` packages of the public components are in <https://repo.foxik-iot.cz/sentinel>. This page says what is there, what is signed, how to verify it and how a version gets there. How to add the repository to a machine is in [Installation](installation.md#1-add-the-package-repository).

Components in the repository: `sentinel-commander`, `sentinel-agent`, `sentinel-alert`, `sentinel-console`, `sentinel-docs`, `sentinel-ai-gateway`, `sentinel-aegis`, `sentinel-overwatch`, `sentinel-dashboard`.

## Layout

| Path | Content |
|---|---|
| `/index.html` | short installation instructions |
| `/sentinel-release.asc`, `/FINGERPRINT.txt` | public release key and its fingerprint |
| `/sentinel.repo` | repository definition for `dnf` |
| `/rpm/*.rpm` | RPM packages (`noarch`), each signed inside |
| `/rpm/repodata/` | RPM metadata; `repomd.xml` with the signature `repomd.xml.asc` |
| `/deb/pool/` | `.deb` packages (`all`), each with a detached signature `.deb.asc` |
| `/deb/dists/stable/` | apt metadata: `InRelease`, `Release` with `Release.gpg`, `main/binary-*/Packages` and `by-hash/` |
| `/sbom/*.sbom.cdx.json` | dependency lists (CycloneDX) |

## What is signed

One key signs everything: RSA 4096, *Sentinel Release Signing*, expires 2028-12-15.

```
A221 EB81 4566 FCCE 99B1  9EBF 240E E2E1 1D07 03AC
```

Compare the fingerprint with this page or the project README, not only with `FINGERPRINT.txt`: that file comes from the same server as the key.

| What | Signature | Who checks it |
|---|---|---|
| `.rpm` | inside the package | `dnf` with `gpgcheck=1` |
| RPM metadata | `repomd.xml.asc` | `dnf` with `repo_gpgcheck=1` |
| apt metadata | `InRelease`, `Release.gpg` | `apt` with `signed-by`; the metadata holds the SHA-256 of every `.deb` |
| a single `.deb` | `.deb.asc` | **you**, when you copy the file by hand |
| `/sbom/`, `index.html`, `sentinel.repo` | none | — (rely on HTTPS only) |

The private key is **not on the repository server**. The server only serves static files; packages and metadata are signed on the release machine before upload. Someone who controls the server cannot create a package that passes these checks.

## Verifying a downloaded file

```bash
gpg --show-keys --fingerprint sentinel-release.asc        # compare the fingerprint first

# RPM
sudo rpm --import sentinel-release.asc
rpm -K sentinel-agent-<version>-1.noarch.rpm              # must say "digests signatures OK"

# DEB
gpg --import sentinel-release.asc
gpg --verify sentinel-agent_<version>-1_all.deb.asc sentinel-agent_<version>-1_all.deb
```

## Versions

A version is a calendar number `YYYY.MM.NNN`: year, month and the sequence within the month, separately for each component. The number after the dash (`-1`) is the package revision: it grows when only the packaging changed, not the program.

A published file is never overwritten. **The repository keeps the last three versions of every component**; with a new version the oldest one is removed. If you may need to go further back, keep the package files you installed: a removed version cannot be downloaded again.

## Going back to an older version

Read the component's change history first and back up the data ([Backups](backups.md)). Going back with a database already changed by the newer version is not tested. The repository offers the last three versions; an older package has to come from your own copy.

```bash
# Debian / Ubuntu
apt list -a sentinel-agent
sudo apt-get install sentinel-agent=<version>-1
sudo apt-mark hold sentinel-agent                  # otherwise the next upgrade brings the new one back

# RHEL and derivatives
dnf list --showduplicates sentinel-agent
sudo dnf downgrade sentinel-agent-<version>-1
sudo dnf versionlock add sentinel-agent            # needs the versionlock plugin
```

Remove the hold (`apt-mark unhold`, `dnf versionlock delete`) once a fixed version is out.

## How a release is made

```mermaid
flowchart TD
    A[component tests] --> B[leak check of the source]
    B --> C[source published as one clean commit<br>GitHub and the public Git repository]
    C --> D[build of .deb and .rpm]
    D --> E[content check, dependency audit, SBOM]
    E --> F[signing on the release machine]
    F --> G[signed metadata built on the release machine]
    G --> H[upload: packages first, indexes last]
    H --> P[packages older than the last three versions leave]
    P --> I[version tag v&lt;version&gt;]
```

A failed step stops the release. Nothing is released with uncommitted changes, with code that changed under an unchanged version number, with a secret or internal name in the source or a package, or with a dependency that has a known vulnerability with a fix available (listed exceptions aside).

The public source repository holds one commit per component, without history; the changes of all versions are in its `HISTORY.md`. The forges get the source, the version tag and a release with the change list of that version (its section of `HISTORY.md`); earlier releases are kept. The packages are only in the package repository; a release carries no files except the Android APK (the app, and the Android TV application of the dashboard). Before anything new is published, what is already public is checked.

This documentation has no website of its own: it is built into Sentinel Commander (package `sentinel-docs`, *Documentation* at the bottom of the left menu).

## Limits

- **No expiry of the metadata** (`Valid-Until` is not set). A stale mirror or a tampered server can keep serving old, correctly signed metadata and your machine will not notice that newer versions exist.
- **The last three versions stay installable**, including ones with holes fixed later. A fix is always a newer version. Watch the change histories and do not keep a hold longer than needed.
- **One key** signs packages and metadata. If it leaks, a new key has to be distributed to every machine.
- **A `.deb` installed from a file is not checked by `apt`.** Verify the signature yourself.
- The SBOM files are not signed.
