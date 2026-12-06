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
