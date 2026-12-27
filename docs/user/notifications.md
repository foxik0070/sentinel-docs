# Notifications

Notifications are messages Sentinel sends you **outside the app** — to your phone via Home Assistant or by e-mail. Every user sets them up individually. Notifications are available to **admin** and **superadmin** roles.

## How Sentinel decides whether to send you a message

```mermaid
flowchart LR
    N(["New finding"]) --> F{"conditions<br/>1–3?"}
    F -->|no| X(["nothing"])
    F -->|yes| C{"critical?"}
    C -->|yes| G["send<br/>(grouped)"]
    C -->|no| D{"daily<br/>digest?"}
    D -->|yes| DIG(["daily digest"])
    D -->|no| K{"conditions<br/>4–6?"}
    K -->|yes| G
    K -->|no| X
```

1. You have the **admin** or **superadmin** role.
2. The machine matches your **host filter** (empty filter = all machines).
3. Neither the category nor the detector is **turned off completely**, and the category has a way to go.
4. The category is **on**.
5. The severity is at least your **minimum severity**.
6. You are not in **quiet hours**.

**A critical finding that meets conditions 1–3 always gets through**, also during quiet hours.

### Failures announced as critical

Most categories send only critical messages by default, and an agent keeps *critical* for signs of an attack. A dead disk would then reach nobody. Since Sentinel 2026.12.189 these failures are therefore **announced** as critical. The finding itself keeps its severity.

- a machine whose agent does not report;
- a network sensor that is silent, whose Suricata does not run or that sees no traffic;
- a degraded RAID array, a disk that failed its health check, failing sectors or a worn-out SSD;
- a disk over its critical limit, a file system that turned read-only, a missing mount;
- a monitored service that does not run;
- a stale or missing backup (restic, borg, rsnapshot, Proxmox Backup Server);
- in Sentinel itself: little disk space, a damaged database, an old or unverified backup, a detector that did not load or keeps failing.

Your own choice wins: a detector you set to **critical only** or **daily digest** is judged by its real severity, so these failures do not come through it at once. A detector, category or machine you turned off sends nothing. A finding with the severity *low* is never raised.

## Setting up step by step

User menu in the header → **My notifications**. Also reachable via Ctrl+K.

### 1. Target

| Target | What to fill in |
|---|---|
| **Home Assistant** | your Home Assistant address and a webhook ID. In HA create an automation with a *Webhook* trigger and a *notify* action to your phone. The webhook ID is stored encrypted and never shown again. |
| **E-mail** | an address; sent through the SMTP server configured by the administrator |

The **Send test** button sends a test message.

### 2. Which way it goes

The table has a row for every category and a column for each way, Home Assistant and e-mail. A click changes the choice:

| Choice | Meaning |
|---|---|
| **Main** | messages of the category go this way, each only once |
| **Backup** | used only for a **critical** finding, when sending it the main way fails |
| **No** | nothing goes this way |

- **No way at all.** With *No* in both columns nothing is sent from the category, not even critical findings; the table says so.
- **Both ways.** If both ways are on and you have made no choice for a category, every message is sent twice. The table marks such a category; **Send once** makes one way the main one and the other the backup. *Send everything once* does it for all of them.
- **Turning on a second way** makes it the backup of the first, so messages do not start coming twice.
- **Attacks with the Block button** go to Home Assistant, only it has the button. When sending there fails, or more attacks come than one hour allows (10), the message comes without the button the way you chose for security, or waits for another attempt. The row is shown only where these messages are in use.
- **Daily digest** and **Reports** always go one way and have no backup. Without your choice it is e-mail, and Home Assistant when e-mail is off.

**Save** stores the whole window. The message that confirms it has the button **Undo**, which puts back the settings from before this save. It works until you save again.

!!! info "What a failed message means"
    Sending fails when Home Assistant or the mail server refuses the message or does not answer. Then the backup is used. Sentinel **cannot tell whether a message reached the phone**: when Home Assistant accepts it and the phone is off or its automation is broken, the message counts as sent and the backup is not used. Check the whole path with **Send test**.

### 3. Categories

The button **What I receive — categories and detectors** opens their settings. Each category has three states:

| State | What you receive |
|---|---|
| **On** | all reports from the chosen minimum severity |
| **Critical only** | only critical ones (default for categories you did not choose) |
| **Off** | nothing, not even critical |

| Category | What belongs there | Default |
|---|---|---|
| **Security** | attacks, suspicious processes, changes to sensitive files | on |
| **Root** | root logins (admin and superadmin) | critical only |
| **Agents** | agent reports from machines | critical only |
| **Infrastructure** | services, disks, availability, monitoring | critical only |
| **Autonomy** | automatic actions and their results | on |
| **Maintenance** | updates, reboot after a new kernel | daily digest |
| **Predictions** | trend estimates (disk filling up, SSD wearing out) | daily digest |
| **Security Center** | weak spots of machines (system out of support, root over SSH, exploited vulnerability with a fix, no firewall …) | daily digest; the critical ones (another UID 0, empty password) immediately in Security |

### 4. Individual detectors

Under each category you can adjust specific detectors: **on / daily digest / critical only / off**. Useful for a detector that already alerts elsewhere.

### 5. Minimum severity

Low / Medium / High / Critical — weaker reports are not sent.

### 6. Hosts

A list of patterns (e.g. `web-*`, `db01`). Empty = all machines. Useful when you are responsible for part of the infrastructure only.

### 7. My servers

Servers you look after, each with its own rule: a name or pattern (`web-*`), the categories you want from it (nothing checked = as in the default settings) and the minimum severity. **My servers take precedence over the default settings** above.

**Other servers** — what you receive from all the remaining machines: *per the default settings*, *only High and Critical*, or *only Critical*. Useful when you want everything from your own servers and only serious problems from the rest. Critical reports always arrive unless the category is turned off completely or has no way.

### 8. Quiet hours

From–to (e.g. 22:00–07:00). During that time ordinary reports are not sent; **critical ones are**.

### 9. Language and regular reports

- **Language** — Czech or English; finding texts, category and severity arrive in it.
- **Daily report**, **weekly report**, **AI daily overview** — optional summary messages. The row *Reports* in the table decides which way they go.

## Grouping

When a burst of reports arrives at once (reboot, network outage), you do not get dozens of messages:

- the first message goes out **immediately**,
- further ones within **2 minutes** are collected and sent as **one message**,
- critical ones go immediately, but at most **3 per window** — even a flood of wrongly critical reports gets grouped.

## Daily digest

One message a day (default **8:00**, the administrator can change it) with everything you sent "to the digest": maintenance, predictions and detectors switched to Daily digest. Critical reports never go into the digest — they are sent immediately. Findings that are resolved by the time the digest is sent are left out; when none remain, no digest is sent.

## What a message looks like

```
⚠️ [Sentinel] Failed services — web-01
Service nginx.service is not running on web-01 (failed 4 min ago).
Category: Infrastructure · Severity: medium
```

## Sent history

The **Sent notifications** button (at the bottom of My notifications) shows what Sentinel sent you and when over the last 30 days, including failed attempts. When a message does not arrive, this tells you whether Sentinel sent it at all. *Sent* means that Home Assistant or the mail server accepted it, not that it reached the phone.

### Messages that could not be delivered

When a target does not answer, a critical finding goes the backup way, if you chose one; the text then says that the main way failed. Otherwise the message waits and Sentinel tries again after 30 seconds, 2, 5 and then every 15 minutes.

- A message waits **at most 24 hours**, also over a restart of Sentinel. Then it is given up and the log says how many were.
- **At most 500 messages** wait. When there are more, the oldest ones that are not critical go first.
- Once the target answers, everything that waited arrives as **one message**: critical findings first, 15 lines at most and the number of the rest. Reports come separately. A single message at least 10 minutes late says when it was created.
- When you switch the target off, its waiting messages are dropped.

This applies to Home Assistant, e-mail and the Teams channel.

!!! tip "I receive nothing"
    1. Is a target filled in and enabled? Did the message from **Send test** arrive?
    2. Do you have the admin or superadmin role?
    3. Is the category not on "Critical only", and are you outside quiet hours?
    4. Does the category have a main way in **Which way it goes**?
    5. Check **Sent notifications**.
