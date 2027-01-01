# Sentinel App (Android)

![app](../assets/visuals/app.webp)

**Sentinel App** is an Android client for Sentinel; on the phone it has this name and the robot from the picture as its icon. It is made for dealing with findings away from the computer: a notification says what happened, the finding says why it matters and what to do, and a few taps handle it. The words and the colours are the same as on the web, in Czech and English.

This page describes version **2026.12.015**, and for the [watch](#watch) **2026.12.018**. It works with Sentinel **2026.12.196** or newer; [administration](#administration) signed by the phone needs **2026.12.204**.

## How it works

```mermaid
flowchart LR
    subgraph Phone
        UI["App"]
    end
    UI -->|"in the network or over a VPN:<br/>everything"| S["Sentinel"]
    S -->|"encrypted notifications"| N["sentinel-notify"]
    N -->|"anywhere,<br/>no VPN"| UI
```

- **In the network of Sentinel, or over a VPN**, the app does everything it can: findings, blocks, approvals, maintenance, questions to the AI.
- **Elsewhere** only notifications come, through your own [notification service](notify.md), once you [pair the phone](#pair-the-phone). Then you can read, but not change anything.
- **Nothing about you goes back to Sentinel**: neither whether a notification came nor whether you opened it.

## What you need

- Android 8 or newer.
- An account in Sentinel. A viewer can read; changes need the role admin or superadmin. These two roles get [notifications](../user/notifications.md) of findings; since Sentinel 2026.12.198 operators and viewers can pair a phone too, for messages from people only.
- For notifications outside the network the service [sentinel-notify](notify.md), set up by an administrator.

## Installation

The app is not in Google Play. From version 2026.12.008 a signed APK is attached to every [release on GitHub](https://github.com/foxik0070/sentinel-app/releases); the same file is in the package repository `repo.foxik-iot.cz`.

1. Download `sentinel-app-<version>.apk`.
2. Check who signed it (below).
3. Open the file on the phone and allow the **installation of unknown apps** for the application you opened it with.
4. Allow notifications when Android asks.

**Check the signature** on a computer before the first installation. `apksigner` is a part of the Android SDK build tools:

```bash
apksigner verify --print-certs sentinel-app-<version>.apk
```

The line *certificate SHA-256 digest* must be exactly:

```text
e69926a26fa1cba76fee7965d65afa226cb1551898020c6d50cf5591233a7f9b
```

If it differs, do not install the file. An update is installed over the old version, and Android itself refuses one signed with another key.

From version 2026.12.011 the app offers a newer version by itself: after its start it reads the package repository, checks the SHA-256 of the download and hands it to Android, which asks before it installs. Nothing about the phone is sent; it can be turned off in **More → Look and language**.

!!! warning "You had a version older than 2026.12.008"
    The new app has another package name (`cz.foxikiot.sentinel`), so Android installs it **next to** the old one. Sign in and [pair the phone](#pair-the-phone) in the new one, then remove the old one. Nothing is carried over.

### Wear OS watch { #watch }

On the watch (from 2026.12.018) there is a **tile**, a **complication** and a small **application** that a tap on either opens. The application shows numbers per Sentinel, the last critical findings, the duty of the day and your next one, attacks and blocks of Alert with a globe of the source countries, and offline machines. Nothing can be changed from the watch.

The watch gets everything from the phone over the Wearable Data Layer: no address, user name, password or key. **More → Watch** on the phone chooses the Sentinels, the sections and their order, the vibration on a new critical finding with quiet hours, and whether names and texts are sent; with the app lock on they are not until you allow it. Anybody next to you can read what the watch shows. A sign-out removes it from the watch.

Numbers older than 45 minutes are shown as a dash. A Sentinel without current numbers is named, and nothing is then green.

Two files are needed, from [`apk-watch/`](https://repo.foxik-iot.cz/sentinel/apk-watch/latest.json) of the package repository (`https://repo.foxik-iot.cz/sentinel/apk-watch/<file>`):

| File | Where |
|---|---|
| `sentinel-app-watch-<version>.apk` | the phone, **instead of** the usual build (same application and key, its data stay) |
| `sentinel-watch-<version>.apk` | the watch (Wear OS 3 or newer) |

Only the build with a watch contains a library of Google (Play services, Wearable Data Layer) and it needs Google Play services in the phone. The data go over Bluetooth, without it over servers of Google, encrypted end to end.

The watch application is installed with `adb` over Wi-Fi, the computer and the watch in one network:

1. On the watch: Settings → System → About, tap **Build number** seven times; then Settings → Developer options → **ADB debugging** and **Wireless debugging** → **Pair new device**.
2. `adb pair <address>:<pairing port>` and type the code the watch shows.
3. `adb connect <address>:<port>` (the port on the page Wireless debugging, not the pairing one), then `adb -s <address>:<port> install -r sentinel-watch-<version>.apk`.
4. Allow the watch application to install its own updates, once: `adb -s <address>:<port> shell appops set cz.foxikiot.sentinel REQUEST_INSTALL_PACKAGES allow`.
5. Turn wireless debugging off. Open Sentinel on the phone, then add the tile (swipe on the watch face → **+**) and the complication (edit the watch face).

**Updates.** The phone with the build for a watch is offered only that build; installing the usual APK over it by hand ends the sending. The watch application is updated by the phone: at the start of the app when the check for updates is on, and with **Update now** in **More → Watch**. The watch installs only a package of the same name, signed by the same key and of a higher version. Without a question this needs Android 12 or newer and step 4; without step 4 the update waits and the watch application says so.

The numbers are renewed about every half an hour by the background service of the application (notifications on) and when you open it.

### Build it yourself

You need Flutter 3.38 or newer and a signing key of your own: a folder with the file `sentinel-app.p12` (the key under the alias `sentinel-app`) and the file `passphrase`. Without the key a release is not built.

```bash
git clone https://github.com/foxik0070/sentinel-app
cd sentinel-app
flutter pub get
SENTINEL_SIGNING=/path/to/key flutter build apk --release --target-platform android-arm,android-arm64
# result: build/app/outputs/flutter-apk/app-release.apk
```

An app signed with your key cannot be updated with the published one, nor the other way round: remove the first one before you change. `flutter run` puts a debug build on a connected phone; it installs next to the published app.

### Sign in

1. Enter a **name** (for example *Home*), the **address** (`https://sentinel.example.org`), your **username** and **password**.
2. When Sentinel uses a certificate of its own, the app shows its fingerprint. Compare it with the server and confirm it. From then on the app accepts only this certificate; when it changes, the app says so and asks again.
3. Tap **Sign in**.

- **An account with two-factor authentication** has to use **Sign in with a key**. Create an [API key](../admin/access.md#api-keys) on the web; for changes it needs the scope `write`.
- **Signed in only with a key**, you cannot change your own ways of notifications in the app: Sentinel wants the name and the password for that. The schedule in the phone works.
- For a **superadmin** the app creates a key with the scope `write` for this phone by itself. Other accounts sign in with the name and the password.
- With plain `http://` the password travels readable. The app warns you; use it only in a network you trust.
- **Another Sentinel** is added in **More → Add a Sentinel**. Sign-in, keys, certificates and stored data of each are separate.
- **Another address or another name** is another Sentinel for the app: the stored findings, notifications and the pairing of the present one are deleted from the phone. The app says so first.

### Pair the phone

1. In Sentinel on the web open **My notifications → Phone application → Add a phone**. A QR code appears.
2. In the app open **More → Notifications and schedule** and, under *Notifications without a VPN*, tap **Pair the phone**. Scan the code.
3. The app says which Sentinel wants to send notifications and through which service. Agree.
4. Compare the **fingerprint** on the phone and on the web. When it is the same, confirm it **in the app first, then on the web**. When it differs, cancel the pairing. Without the confirmation it ends in 30 minutes.
5. On the web choose in [Which way it goes](../user/notifications.md#2-which-way-it-goes) what goes to the application.

Without a camera, or when the web is open on the same phone, take a screenshot of the code and choose **Read from a picture**. The app does not keep the picture; delete it once the phone is paired. An older pairing stays in use until you confirm the new one in the app. Each Sentinel is paired separately. **Unpair** is in the same place; a phone you no longer have is disconnected on the web in *My notifications*.

!!! tip "Battery"
    Android may put the connection to sleep and notifications then come late. The app shows a hint that leads to the right place: switch off battery optimisation for it. Its permanent notification is needed, it keeps the connection open. See [What runs in the background](#what-runs-in-the-background).

### Add a display

**More → Add a display** scans the QR code of a new [Sentinel Dashboard](dashboard.md); choose the Sentinel and confirm with the fingerprint. The display gets a key that can only read the wall. App 2026.12.014 and Sentinel Commander 2026.12.203 or newer, an administrator without limits.

## Everyday use

### Connected, or notifications only { #modes }

A dot with a word in the header of every main screen says how the app is connected. With more Sentinels it shows the most serious state, a line below says which one it is, and the switch of Sentinels shows the state of each. A tap explains it and offers the way out.

| Mode | When | What works |
|---|---|---|
| **Connected** | Sentinel answers | everything |
| **Notifications only** | Sentinel cannot be reached, the notification service can | reading what is stored in the phone; new notifications come |
| **No connection** | neither answers | reading the last stored state |
| **Locked** | the sign-in is stored and good, only nobody has unlocked this Sentinel yet | unlock it with the fingerprint or the password |
| **Sign-in refused** | Sentinel refused the stored sign-in | sign in again |
| **Certificate does not match** | the certificate is not the one you confirmed | compare its fingerprint before you confirm it |

What works where:

| | In the network of Sentinel or over a VPN | Elsewhere, paired | Elsewhere, not paired |
|---|---|---|---|
| New notifications, also critical ones | yes | yes | no |
| Reading findings | all | those that came and the last stored state | the last stored state |
| Resolve, ignore, snooze, block, approve, maintenance | yes | no | no |
| Alert, Security Center, records, questions to the AI | yes | no | no |
| Schedule, your own reminders | yes | yes | yes |

### Tabs

| Tab | What you find there |
|---|---|
| **Findings** | all active findings, the most severe first, with filters by severity and a search. The same problem on more machines is one row; critical findings are never joined. A row on top says how many proposals wait for approval. |
| **Security** | what waits for a decision, addresses blocked by themselves in 24 hours, [Security Center](../admin/security-center.md), exploited vulnerabilities, waiting updates; tools: check an address, Blacklist, Aegis |
| **Alert** | the globe and the numbers of [Sentinel Alert](alert.md), see [below](#the-alert-tab) |
| **Machines** | machines and their findings; the page of a machine shows its state, the fullest disk, updates, vulnerabilities and history |
| **More** | search for a screen or a machine, questions to the AI, notifications and schedule, reminders, who is on [duty](../admin/duty.md), lock, look and language, the Sentinels, overviews and all other screens |

### More Sentinels

The switch in the header chooses one Sentinel or *All*. With *All* every row carries the name of its Sentinel on its own colour, and a list ends with a line about those that do not answer. A screen keeps the Sentinel it was opened for, and every question before a change names it.

**Duties.** When Sentinel has the duty of the day set up, **More** shows a line with who is on duty now. A tap opens **Duties**: the month day by day, with today and your own days marked. When the table cannot be read, the app says from when the data are.

**All screens** in **More** also has the events and devices of the network, vulnerabilities by CVE, a search in records, the security log, actions the agents took by themselves, root logins by person and the state of the AI. The libraries the app uses and their licences are in **Look and language → Licences**.

### The Alert tab

The globe with attacks is on top with three numbers: attacks today, in the last hour and yesterday. Below it is a panel; pull it up to make the list larger, down for a larger globe. The globe can also fill the whole screen. A tap on an address opens what is known about it. The panel has up to four parts; *Trap* and *Devices* are there only when Alert has them:

| Part | What it shows |
|---|---|
| **Live** | attackers of the last 24 hours as they come, and which are blocked |
| **Statistics** | today against yesterday at the same time, the last hour, attacks in 30 days, countries and networks in 7 days |
| **Trap** | whether the [honeypot](alert.md) works, has been silent for unusually long, holds undelivered events or is off; what attackers tried in 24 hours and typed in 7 days |
| **Devices** | devices in the network of Alert, how many are online and which are new |

Everything goes through Sentinel. The phone has no password of Alert and cannot change anything there. Alert 2026.12.090 or newer is needed, and an administrator has to [connect it](alert.md#the-globe-and-numbers-for-the-phone). The phone has to reach the address of Alert and trust its certificate, otherwise the globe is not shown; the numbers work without it. Accounts that see only some machines cannot open Alert.

### The widget

The widget for the home screen shows two numbers for all your Sentinels together: **critical findings** and **machines offline**, with their time. It shows no names. A machine that may be off is not counted.

The numbers are read while the app or its background service runs: after every notification, otherwise at most every 30 minutes. Outside the network of Sentinel the last numbers stay; old ones turn grey.

### Dealing with a finding

- **Resolve** and **Ignore** are in every row; for a few seconds **Undo** takes them back, and also a snooze. Hold a row to choose several. Only findings you can see are settled at once.
- Tap a row for the **detail**: why it matters, what to do, facts and items as [on the web](../user/findings.md#the-text-of-a-finding), folded original text and timeline.
- In the detail you can also snooze, take over (*acknowledge* on the web), comment, tag, assign it to yourself, change the severity, mark a false alarm, check an address or ask the AI.
- Characters that cannot be seen or that turn the order of the text are written as their number, for example in a command that waits for approval.

Every change of blocks, approvals and maintenance asks for the fingerprint or the PIN of the phone, even when the app is unlocked. A phone without a screen lock cannot make these changes. When the connection drops during a change, the app says whether it was done, was not done, or that you have to check.

The chat only answers questions. Commands work only on the web.

### Notifications and schedule

Under **More → Notifications and schedule** you decide, for every Sentinel separately, when the phone may ring. This stays in the phone; quiet hours of *My notifications* do not apply to the app.

| Setting | Meaning |
|---|---|
| **Week** | hours for every day, also over midnight. Shortcuts: *Mon–Fri 8–16*, *Always*, *Never* |
| **Calendar and exceptions** | a day or more days as *Off*, *On call* (rings all day) or *Own hours*, with a note. An exception wins over the week. Czech public holidays can count as days off |
| **Outside the hours** | *Critical ring, the rest is quiet*, or *Everything quiet*. Quiet messages are stored and a summary comes at the start of the next hours |
| **Remind an unopened critical finding** | after 15 minutes (or 5, 30, 60, or not at all), at most three times |
| **Use the same for the others** | copies the settings to your other Sentinels |

- When you are on [duty](../admin/duty.md) at level L2, critical findings always ring, also with *Everything quiet*. The days of your duty are in the calendar.
- **Which way it goes** is the same table as on the web and is valid for you everywhere. A new way is switched on only on the web.
- **What a locked phone shows is decided by Android.** When it hides sensitive content, only the severity and the name of the Sentinel are there. When you let it show all content, **anybody can read the text** on the locked screen; no app can prevent that.
- The **sound** of each severity is set in the system settings of Android; the app leads you there.
- **A red line** says *critical notifications do not ring* when Android would keep the phone silent: notifications of the app, of the Sentinel or the critical ones are switched off, have no sound, or the phone is in Do not disturb without an exception for them. **Settings of Android** in it leads to the right place.
- **A critical message that Android kept without a sound is not lost.** Once the sound is back, it rings once, unless you have opened it meanwhile. In quiet hours of the schedule it waits until they are over.
- **One finding has one notification.** Its reminder takes its place. After the phone was off, one line says how many critical findings wait.
- **Reminders** of your own (once, daily, on chosen days, monthly) always ring, also without a network. *Remind later* does the same with a finding.

Without pairing there are two other choices, both only in the network of Sentinel or over a VPN: **Announce critical findings** while the app runs, and **Direct connection in the background**, which keeps a connection with the app closed.

Each Sentinel can be **muted** (its notifications → Mute notifications) for a time or until you switch it on; *Let critical ones through* is off by default.

### What runs in the background

- **One service** with one connection for each Sentinel that has notifications on. Its permanent notification is always there.
- **It does not keep the phone awake.** Only around a message or an attempt to connect it holds the phone awake for 30 seconds at most.
- **It checks itself every 15 minutes** and after every change of the network, and starts again when Android ends it.
- **When you force-stop the app** in the settings of Android, nothing runs until you open it again. No notification comes, not even a critical one. The app then says *Notifications did not run* and from when to when; what came meanwhile is in **Findings**.

The app asks for four permissions: notifications, running without battery optimisation, exact alarms (reminders on time) and the camera (only for the pairing code).

### Lock

With **More → Lock and fingerprint** the app asks for the fingerprint or the PIN of the phone at the start and after **5 minutes** away from it. From Android 13 it also hides its content in the overview of running apps. Turning the lock off needs the fingerprint too. While the app is locked, the address of a Sentinel cannot be changed and a changed certificate cannot be confirmed.

Even without the lock every change of blocks, approvals and maintenance asks for the fingerprint or the PIN. Passwords and keys are kept in the keystore of Android.

!!! warning "A lost phone"
    On the web disconnect the phone in *My notifications*, delete its key in **Administration → Settings → REST API keys** (it ends by itself after 90 days without a renewal, server 2026.12.198), and when you signed in with a password, change it.

### Administration from the phone { #administration }

Version 2026.12.015. These are confirmed by the [key of the phone](../admin/access.md#phone-key), opened by your fingerprint; the first one registers the phone with your name, password and code.

| Where | What |
|---|---|
| **Machines** | machines waiting for approval are first, with **Approve** and **Reject** (superadmin) |
| Page of a machine | **May be switched off**, **Remove the machine** |
| **More → My account and devices** | your web sessions and API keys (revoke, never create), your paired phones (test, remove), backups and **Back up now**, wall displays (settings and removal) |
| **My notifications** | a test notification |

Also new, with the usual sign-in: AI analysis of a finding (to read only, saved as its comment), incidents, planned maintenance windows, runbooks, suppressing an IDS rule (only the web takes it back), group, note and reachability of a machine, accepting a risk in the Security Center, switching quiet hours off and on, RT tickets, the documentation and a restart of the service with a warning.

### Only on the web { #supports }

Settings of the server, users, SSH keys, creating API keys, allowed commands, prompts, plugins, detection patterns, and restoring or downloading backups. On a phone the web interface works too.

### New in 2026.12.010

The list of findings keeps its filters, search and order (severity, newest or machine) and can hide what is taken over or snoozed. *Select* and *Select all* allow resolving, ignoring, snoozing or taking over several findings at once. Maintenance of a machine or group lasts 30 minutes, 1 hour, 4 hours or until the morning. Old pages of Security and Machines read again and say from when they are.

## Troubleshooting

| What you see | Cause | What to do |
|---|---|---|
| *Sign-in failed* | wrong name, password or key, or two-factor authentication is on | with two-factor authentication use **Sign in with a key** |
| The code is refused when pairing | it is valid for 10 minutes and only once | have a new one shown on the web |
| *Waits for the confirmation on the web* | the fingerprint was not confirmed in Sentinel | confirm it in *My notifications* |
| Notifications come late | Android put the app to sleep | switch off battery optimisation for the app |
| No notifications, the phone is paired | the category does not go to the application, or the schedule is quiet now | *Which way it goes*, *When to notify*; **Send test** on the web |
| *Sentinel is silent* | that Sentinel stopped telling the service that it is alive, or its administrator switched the way off | check the server and its way to the internet |
| *The pairing has ended* | the phone was disconnected, or the account was blocked or has no role (before Sentinel 2026.12.198: lost the admin role) | pair it again |
| *Critical notifications do not ring* | Android has them switched off or silent, or the phone is in Do not disturb | **Settings of Android** in the red line |
| *Notifications did not run* | the app was force-stopped, or Android did not let the service run | open **Findings**; do not force-stop the app and switch off battery optimisation for it |
| *Notifications do not come* | the phone cannot use the stored sign-in or pairing; it tries again every 15 minutes | if it lasts, sign in and pair the phone again |
| *The phone is set to silent* | the ringing is switched off in Android | switch it on; until then not even critical ones ring |
| *The camera is not allowed or missing* | the permission was refused, or the phone has no camera | allow the camera in the settings of Android, or use **Read from a picture** |
| *Locked* | nobody has unlocked this Sentinel since the start of the app | unlock it; it does not mean that the sign-in is wrong |
| *Your own settings need your name and password* | you are signed in only with a key | sign in with the name and the password, or change the ways on the web |
| *Android cannot read the stored sign-in* | the keystore of Android lost the key, for example after the phone was restored | sign in and pair the phone again |
| *No Alert is connected to this Sentinel* | Alert is not set up in Sentinel | tell the [administrator](alert.md#the-globe-and-numbers-for-the-phone) |
| *Refused messages* | messages that failed the check of the signature, the device or the validity | check the time on the phone and the server; when it repeats, tell the administrator |
| *Not done: Sentinel cannot be reached* | you are outside its network | connect to the VPN |
