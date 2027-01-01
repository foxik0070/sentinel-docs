# How it works

This page follows one problem from the moment it appears to the moment it is closed. For the overview of the parts read [What is Sentinel](what-is-sentinel.md) first.

## The way of a finding

```mermaid
flowchart LR
    A["Something happens<br/>on a machine or network"] --> B["A part sees it<br/>agent, detector,<br/>Alert, Aegis"]
    B --> C["Sentinel<br/>new, or known?"]
    C -->|known| D["the finding<br/>is confirmed"]
    C -->|new| E["finding<br/>with a severity"]
    E --> F{"Who wants<br/>to know?"}
    F -->|now| G["phone, e-mail,<br/>Teams, ntfy…"]
    F -->|later| H["daily digest"]
    E --> I["optional<br/>automatic response"]
    G --> J["a person decides"]
    J --> K["closed"]
    D -->|"source stops<br/>reporting it"| K
```

1. **Something is seen.** The [agent](../components/agent.md) runs its checks about once a minute. [Detectors](../components/plugins.md) on the server read logs. [Alert](../components/alert.md) and [Aegis](../components/aegis.md) watch the network.
2. **It is reported.** The parts connect to Sentinel, not the other way round. When Sentinel does not answer, the agent keeps up to 500 events and sends them later.
3. **Sentinel compares it** with what it knows. The same problem on the same machine is one finding, however many times it is reported.
4. **The finding gets a severity.** Critical means signs of an attack. A broken service is at most high, maintenance is low. See [Severity](../user/findings.md#severity).
5. **You are told**, if you want to be: by category, severity, machine and time. The person [on duty](../admin/duty.md) gets critical findings whatever their own settings are. See [Notifications](../user/notifications.md).
6. **Something may happen by itself**, only where you switched it on. See [What it catches](../user/what-it-catches.md).
7. **It is closed.** An ordinary fault closes when its source stops reporting it. A critical security finding waits for a person: "the attack stopped" is not "there was no attack".

## How long it takes

| Step | Usual time |
|---|---|
| the agent notices a change | up to a minute; heavy checks (package checksums, SUID files) run less often |
| a machine that fell silent becomes a finding | 3 minutes (`agent_heartbeat_timeout`, 180 s) |
| a fault that is gone closes | after 3 reports without it (`auto_resolve_missing_count`) |
| the daily digest | once a day, 8:00 unless you change it |

## Who connects to whom

| From | To | Why |
|---|---|---|
| agent, Alert, Aegis, console, application | Sentinel | reports and reading; Sentinel does not open these connections |
| agent in a separated network | [Sentinel Proxy](../components/proxy.md), and the proxy to Sentinel | the machines need not see Sentinel |
| Sentinel | the ways of notifications you set up | messages |
| Sentinel | [notification service](../components/notify.md) | encrypted messages for the phone; the service cannot read them |
| Sentinel | the language model, directly or through the [AI gateway](../components/ai-gateway.md) | explanations and chat, when AI is on |
| Sentinel | a machine, over SSH | only with [server autonomy](../components/auto-response.md#server-autonomy) or approved commands; off by default |

## What works when something is down

| Down | What goes on |
|---|---|
| Sentinel | agents keep checking and keep events for later; reactions switched on in the agent still work; nobody is told until Sentinel is back |
| the language model | everything except explanations, proposals and chat |
| the notification service | the other ways; Sentinel opens a finding about it |
| one agent | the rest; a finding says the machine is silent |

!!! warning "Somebody has to watch Sentinel"
    Sentinel cannot tell you that it is down itself. Watch its address from another place, see [What to do when it does not work](../admin/outage.md).

## Next

- [What it catches and what happens then](../user/what-it-catches.md)
- [Traps](../admin/traps.md)
- For developers: [Architecture](../dev/architecture.md)
