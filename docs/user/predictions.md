# Predictions and trends

Predictions answer **"what will break if we do nothing?"** They do not report what is broken now (findings do that), but what is coming.

## Where the data comes from

```mermaid
flowchart LR
    A["Agents<br/>disk, SMART, ECC, temperature"] -->|every cycle| T["telemetry<br/>(2 days)"]
    T -->|once a day| HW["daily HW summary<br/>(180 days)"]
    S["Infrastructure sensors<br/>(detectors)"] -->|once a day| MD["daily metric summary<br/>(365 days)"]
    HW --> P["prediction"]
    MD --> P
    P --> O["Predictions and trends window"]
    P -->|something is coming| I["finding in the Predictions category<br/>(default: daily digest)"]
```

Short-term telemetry is kept for only 2 days, so Sentinel stores a daily summary (minimum, average, maximum) — the long-term trend is computed from it.

## The Predictions and trends window

Open it from the left menu (**Automation & AI → Predictions & Trends**). At the top pick the **source** (Agent hardware / Infrastructure sensors), the **machine** and the **horizon** (7, 30, 90 or 365 days).

### What will happen

Things the trend says will happen within the horizon:

| Prediction | Example |
|---|---|
| Disk fills up | "/var on db01 fills up in 9 days" |
| SSD end of life | "SSD on web-02 reaches 100 % wear in 40 days" |
| Growing bad sectors | "/dev/sda gained 6 reallocated sectors in 7 days" |
| Growing memory errors (ECC) | "Correctable ECC errors are rising" |
| Sensor leaves its usual range | "The value is approaching the edge of its usual range" |

Disk forecasts use the daily average and the latest reading (not the daily maximum) and need a real trend: right after a clean-up there is none.

Each item has a **severity**, a **confidence** (low / medium / high — depending on how many days of data exist) and a small chart.

### What is changing

Metrics that shifted noticeably compared with last week, even if nothing is at risk yet. Stable metrics are summed up in one line ("42 metrics on 12 hosts are stable").

### Machine detail

Click a machine to open charts for **7, 30 or 180 days**. The dashed line is the estimated further course.

!!! note "Fresh installation"
    Reliable predictions need at least a week of daily summaries. Until then the window shows how many days of data have been collected.

## Prediction notifications

When a prediction finds that something is coming, it creates a **finding in the Predictions category**. By default it arrives in the **daily digest** — you can switch it to immediate notification in the [notification settings](notifications.md).
