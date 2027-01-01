# Glossary

| Term | Meaning |
|---|---|
| **Agent** | A small program on a monitored machine. Every minute it checks the state (disks, services, security…) and sends it to Sentinel. It connects to Sentinel by itself. |
| **Detector** | A rule in Sentinel that reads one kind of log (monitoring, tickets, service logs) and looks for problems. Detectors install as packages. |
| **Finding (incident, issue)** | One concrete thing that is not right — "disk full", "service down". It lasts while its source reports it, then resolves by itself. |
| **Severity** | How serious a finding is: **critical** (sign of an attack), **high**, **medium**, **low** (maintenance). It decides whether a notification goes out immediately. |
| **Category** | The kind of finding: **Security**, **Root** (root logins), **Agents**, **Infrastructure**, **Maintenance** (updates, reboots), **Predictions**, **Autonomy** (automatic actions). |
| **Confirmation** | An agent re-sends an active finding every minute so Sentinel knows it still lasts. That is why a finding resolves by itself when it stops coming. |
| **Recurring (#recurring)** | A finding that came back within 24 hours after being resolved at least twice. |
| **Ignore** | The finding is no longer created or reported. Once a month a reminder arrives if it keeps appearing. |
| **False alarm** | Marking a report as wrong. Helps tune detectors and the AI. |
| **Daily digest** | One message a day (default 8:00) with everything that did not need to arrive immediately. |
| **Prediction** | An estimate from long-term data — when a disk fills up, when an SSD wears out, what is changing. |
| **Usual range** | For sensors, the range a metric normally stays in; computed from history. |
| **Automatic response** | Optional agent actions (blocking an attacker, ending a process). The default is dry run — nothing is done, only logged. |
| **Alert** | A separate network security dashboard (attacks, bans, honeypot) that reports to Sentinel. |
| **RT** | A ticket system; Sentinel can show tickets past their deadline. |
| **Home Assistant** | Home/office automation that can deliver notifications to your phone. |
| **Way** | Where your notifications go: the application on the phone, Home Assistant, e-mail, ntfy, Teams or a webhook. Every category has a main way and may have a backup. |
| **Pairing** | Connecting a phone for encrypted notifications: a QR code and a comparison of a fingerprint. |
| **sentinel-notify** | The service that carries encrypted notifications to phones. It cannot read them. |
| **Sentinel Proxy** | A service that passes on reports of agents from a separated network. It has no rights over the machines. |
| **Delivered late** | A report that waited in the proxy during an outage. When the machine has said something newer, it goes only to its history. |
| **Duty** | Who is responsible today, read from a Google table. A person on duty gets critical findings whatever their own settings say. |
| **Waiting for approval** | A machine that registered itself. Sentinel accepts nothing from it until a superadmin approves it. |
| **Honeypot** | Fake services of Alert that nobody has a reason to use. Whoever connects is a scanner or an attacker. See [Traps](../admin/traps.md). |
| **Maze** | A made up "key recovery" in the honeypot that never ends and keeps an attacker busy. |
| **Decoy file** | A file with made up access data that the agent places on a machine. A read of it is a critical finding. |
