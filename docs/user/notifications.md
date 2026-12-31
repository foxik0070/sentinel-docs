# Notifications

Notifications are messages Sentinel sends you **outside the app**: to the Sentinel application on your phone, to Home Assistant, by e-mail, to ntfy, to your chat in Microsoft Teams or to any address by a webhook. Every person chooses their own ways. Notifications of findings, duties, digests and reports are for the **admin** and **superadmin** roles. Operators and viewers can switch on notifications of [messages from people](#messages-from-people), nothing else.

![The window My notifications](../assets/screens/notifications.webp)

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

Most categories send only critical messages by default, and an agent keeps *critical* for signs of an attack. A dead disk would then reach nobody. Since Sentinel 2026.12.189 these failures are therefore **announced** as critical. Since 2026.12.196 the finding has the same severity everywhere: in lists, the detail, exports and messages.

- a machine whose agent does not report;
- a network sensor that is silent, whose Suricata does not run or that sees no traffic;
- a degraded RAID array, a disk that failed its health check, failing sectors or a worn-out SSD;
- a disk over its critical limit, a file system that turned read-only, a missing mount;
- a monitored service that does not run;
- a stale or missing backup (restic, borg, rsnapshot, Proxmox Backup Server);
- in Sentinel itself: little disk space, a damaged database, an old or unverified backup, a detector that did not load or keeps failing, the service for the phone application that does not work.

Your own choice wins: a detector you set to **critical only** or **daily digest** is judged by its real severity, so these failures do not come through it at once. A detector, category or machine you turned off sends nothing. A finding with the severity *low* is never raised.

## Setting up step by step

User menu in the header → **My notifications**. Also reachable via Ctrl+K.

### 1. Ways

| Way | What to fill in |
|---|---|
| **Phone application** | nothing to fill in, you add a phone with a QR code (below). Offered only when the administrator has [set the service up](../admin/channels.md#phone-application). |
| **Home Assistant** | your Home Assistant address and a webhook ID. In HA create an automation with a *Webhook* trigger and a *notify* action to your phone. The webhook ID is stored encrypted and never shown again. |
| **E-mail** | an address; sent through the SMTP server configured by the administrator |
| **ntfy** | the server, a topic and, when the server wants it, an access token |
| **Teams** | the address of your own workflow (below) |
| **Webhook** | an https address, optionally a signing key (below) |

The address of a webhook, the topic, the tokens and the signing key are stored encrypted and never shown again; the page only says that they are set. An empty field keeps the stored value.

The **Send test** button next to each way and each phone sends a test message there.

#### Adding a phone

1. Open **My notifications** and choose **Add a phone** in the section *Phone application*. A QR code appears. It works once and for 10 minutes.
2. In the application on the phone sign in to this Sentinel first, if you have not yet. Then open there **More → Notifications and schedule → Pair the phone** and scan the code.
3. Sentinel and the phone both show a **fingerprint**, five groups of four characters. Compare them.
    - They are the same: confirm it in the application first, then press **It matches** on the web. The phone is connected.
    - They differ: press **It does not match**. The phone is deleted. Somebody else may have used the code; if it happens again, tell the administrator.
4. The page switches the application on. Choose in the table **Which way it goes** what it gets, and press **Save**.

Nothing goes to a phone before you confirm the fingerprint. Only one person at a time can add a phone; if you see that somebody else is adding one, try again in a few minutes.

The list shows your phones. **Send test** sends a message to that one phone. **Disconnect** stops all messages to it at once; to connect it again you need a new QR code. You see only your own phones. One person can have at most 10.

- When the application itself disconnects, Sentinel tells you by another way.
- When your account is blocked or deleted, all its phones are disconnected. An administrator who becomes an operator or a viewer keeps them, but only messages from people come then.

#### ntfy

1. Install the ntfy application on your phone and subscribe to a topic with a long random name.
2. Enter the server (`https://ntfy.sh` or your own) and the same topic in **My notifications**.

On a public server **everybody who knows the topic can read the messages**. When the server requires signing in, enter an access token too. If you change the server, the token has to be entered again. The severity sets the priority: critical 5, high 4, medium 3, low 2.

#### Teams

1. In Teams open the **Workflows** application and find the template **Send webhook alerts to a chat**. The template that allows only people from your organization does not work, because Sentinel does not sign in to Microsoft.
2. Choose the chat, save and copy the address the workflow shows.
3. Paste the address in **My notifications**.

The workflow belongs to you: when you delete it or switch it off, messages stop.

#### Webhook

Sentinel sends a `POST` with JSON to your address. Incoming webhooks of Slack and Mattermost show the field `text`.

| Field | Meaning |
|---|---|
| `version` | `1` |
| `event` | the same value for every message about one finding, also for the return of an agent |
| `severity` | `critical`, `high`, `medium`, `low` or `info` |
| `machine` | the machine, empty when the message is about more of them |
| `title` | the title |
| `text` | the title, the text and the link, on separate lines |
| `link` | the address of the finding in Sentinel, may be empty |
| `time` | when the message was sent, UTC |
| `resolved` | `true` when an agent is back or in the summary of closed findings |

With a signing key every request has two headers: `X-Sentinel-Timestamp` (Unix seconds) and `X-Sentinel-Signature`, which is `sha256=` and the HMAC-SHA256 of `<timestamp>.<body>` in hexadecimal. The receiver should compute it from the body as received and refuse a timestamp older than 5 minutes.

#### What applies to ntfy, Teams and the webhook

- The address must be `https://` with a valid certificate and must be public. An address in the internal network has to be [allowed by the administrator](../admin/channels.md#hosts-in-the-internal-network). Sentinel does not follow redirects.
- Sentinel waits 10 seconds for the receiver. A slow or broken receiver delays only its own messages.
- At most 60 messages an hour go one way to one person, tests included. The others wait and come joined into one.
- Links lead to the address at which you had Sentinel open when you last saved the settings.

### 2. Which way it goes

The table has a row for every category and a column for each way you have switched on. A click changes the choice:

| Choice | Meaning |
|---|---|
| **Main** | messages of the category go this way, each only once |
| **Backup** | used only for a **critical** finding, when the main way does not take the message: it refuses it or does not answer. The same for all ways |
| **No** | nothing goes this way |

- **No way at all.** With *No* in all columns nothing is sent from the category, not even critical findings; the table says so.
- **Home Assistant and e-mail without a choice.** If both are on and you have made no choice for a category, every message is sent twice. The table marks such a category; **Send once** makes one way the main one and the other the backup. *Send everything once* does it for all of them.
- **Turning on a second way** makes it the backup of the first, so messages do not start coming twice.
- **The table shows only the ways you have switched on.** A way added next to two you had before gets nothing until you choose it.
- **Whoever had Home Assistant and e-mail on** and never touched the table gets the same as before.
- **Quiet hours do not apply to the phone application.** You set in the application when it may alert you. The other ways keep the quiet hours.
- **When a finding is closed**, the application replaces the message about it, on the phones that got it. Messages that were joined into one stay as they are.
- **Attacks with the Block button** go to Home Assistant, only it has the button. Since 2026.12.199 the same message without the button also comes by the main way you chose for security, when that is not Home Assistant. When sending to Home Assistant fails, or more attacks come than one hour allows (10), the message comes without the button the way you chose for security, or waits for another attempt. The row is shown only where these messages are in use.
- **Daily digest** and **Reports** always go one way and have no backup. Without your choice it is e-mail, and when e-mail is off, the first way that is on.

**Save** stores the whole window. Saving needs a sign-in with the name and the password; an [API key](../admin/access.md#api-keys) cannot change your settings. The message that confirms it has the button **Undo**, which puts back the settings from before this save. It works until you save again.

!!! warning "Sentinel does not know whether a message reached you"
    A message counts as sent once the receiver takes it: the service for the application, Home Assistant, the mail server, ntfy, Teams or your webhook. A phone that is **switched off or without a signal is not noticed**, and the backup is not used then. Teams takes a message even when the workflow then fails. Check the whole path with **Send test**.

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
| **Sentinel itself** | what Sentinel finds about itself: backups, databases, machines waiting for approval, a way of messages that does not work ([Self-check](../admin/self-check.md)) | the same as Infrastructure; a superadmin who chose nothing there gets it from medium severity up |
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

From–to (e.g. 22:00–07:00). During that time ordinary reports are not sent; **critical ones are**. They do not apply to the phone application, which has its [own schedule](../components/app.md#notifications-and-schedule).

### 9. Language and regular reports

- **Language** — Czech or English; finding texts, category and severity arrive in it.
- **Daily report**, **weekly report**, **AI daily overview** — optional summary messages. The row *Reports* in the table decides which way they go.

### 10. When you are on duty

When your administrator has set up the [duty of the day](../admin/duty.md) and you are on duty at level L2, critical findings reach you whatever the settings above say, and the duty starts with one message about those still open. You need at least one way switched on.

## Messages from people

The category **Messages from people** tells you about a private message and about your `@name` in the common channel or at a finding ([Messages](messages.md)). It is on by default, goes **one way** and never rings as a critical one. The **text is only in the phone application**; the other ways say who wrote and where. What you have read meanwhile is not sent any more.

**Operators and viewers** have the same window, but it offers only this category. They choose from the same six ways, a phone included, and each of them switches a way on themselves. They never get anything about findings, digests, duties or reports. Limits on machines do not matter for messages, only a discussion at a finding they may not see is left out.

- **Home Assistant** they can use only at a server the administrator [allowed](../admin/channels.md#hosts-in-the-internal-network). The window lists the allowed ones, or says that there is none yet. The address is then only `http(s)://server:port`, without a path.
- **An administrator who becomes an operator** keeps the ways, and what was waiting to be sent about findings is dropped. Home Assistant works on only when its server is allowed. When they become an administrator again, findings come by the settings from before.

## Grouping

When a burst of reports arrives at once (reboot, network outage), you do not get dozens of messages:

- the first message goes out **immediately**,
- further ones within **2 minutes** are collected and sent as **one message**,
- critical ones go immediately, but at most **3 per window** — even a flood of wrongly critical reports gets grouped.

## Daily digest

One message a day (default **8:00**, the administrator can change it) with everything you sent "to the digest": maintenance, predictions and detectors switched to Daily digest. Critical reports never go into the digest — they are sent immediately. Findings that are resolved by the time the digest is sent are left out; when none remain, no digest is sent.

## What a message looks like

```
⚠️ [Sentinel] Suspicious activity — web-01
1 file changed: deploy
Who was there: jdoe from 192.0.2.10, key Ab1Ab1Ab…
When: 2026-12-27 15:22
Where: /etc/sudoers.d
Security — severity: high
```

The title says which check found it and where. On the phone the title is what happened when it fits into 60 characters, otherwise the name of the check with the whole text below. Times are local, without the date when it is today. Below it is what happened, at most four facts and four items; the rest is in the finding. A finding Sentinel has no structure for keeps its sentence.

## Sent history

The **Sent notifications** button (at the bottom of My notifications) shows what Sentinel sent you and when over the last 30 days, including failed attempts. When a message does not arrive, this tells you whether Sentinel sent it at all. *Sent* means that the receiver accepted the message, not that you saw it.

### Messages that could not be delivered

When a receiver does not answer, a critical finding goes the backup way, if you chose one; the text then says that the main way failed. Otherwise the message waits and Sentinel tries again after 30 seconds, 2, 5 and then every 15 minutes.

- A message waits **at most 24 hours**, also over a restart of Sentinel; a message is stored before it is sent. Then it is given up and the log says how many were.
- **At most 500 messages** wait. When there are more, the oldest ones that are not critical are dropped first. Critical ones are also sent before the others.
- Once it answers, everything that waited arrives as **one message**: critical findings first, 15 lines at most and the number of the rest. Reports come separately. A single message at least 10 minutes late says when it was created.
- When you switch the way off, its waiting messages are dropped.

This applies to all ways and to the Teams channel. The service for the application then keeps an accepted message for up to 7 days, until the phone connects.

!!! tip "I receive nothing"
    1. Is a way filled in and enabled? Did the message from **Send test** arrive?
    2. Do you have the admin or superadmin role? Others get only messages from people.
    3. Is the category not on "Critical only", and are you outside quiet hours?
    4. Does the category have a main way in **Which way it goes**?
    5. On the phone application: what does its schedule say, and does Android let it run? See [App](../components/app.md#troubleshooting).
    6. Check **Sent notifications**.
