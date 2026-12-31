# Duty of the day

Sentinel can read who is on duty from a Google table where people plan it, and show it in the header to everybody who is signed in. A critical finding then also reaches the person on duty (level L2), whatever that person's own hours say. Sentinel only reads the table; planning stays in it. Without the section `duty` in `config.yaml` there is nothing: no item in the menu, no requests to Google.

## What the table looks like

One sheet for each month, named by the year and the month (`202612`). In rows 4 to 34, column A holds the date, column C the abbreviation of the person on level L1 and column D the one on level L2. Everything of this can be changed below.

- A date may be written with spaces around the separators or without the year (`16. 12.`). When the sheet has the month first (`12/31/2026`), Sentinel recognises it from the whole sheet.
- A merged cell counts for all its rows. When a date is there twice, whoever is named in any of the rows is on duty.
- One cell may name more people, separated by `/`, `,`, `;`, `+` or a new line. All of them are on duty.

## The key

1. In the [Google Cloud console](https://console.cloud.google.com/) create a project, or take an existing one, and enable **Google Sheets API** in it.
2. Under **IAM & Admin → Service Accounts** create a service account. It needs no role in the project.
3. In its **Keys** tab choose **Add key → Create new key → JSON**. The file is downloaded once.
4. Open the table, **Share**, enter the address of the service account (`…@….iam.gserviceaccount.com`) as **Viewer**. Do not make the table public.
5. Put the file on the server and let only the service read it:

```bash
install -m 0640 -o root -g sentinel-commander key.json /etc/sentinel/duty-google.json
```

The key belongs only in this file, never in `config.yaml`. Sentinel does not write it to the log, the database or a backup, so keep a copy where you keep the other keys. When it leaks, delete it in the **Keys** tab and create a new one.

The server has to reach `oauth2.googleapis.com` and `sheets.googleapis.com` on port 443 directly. A proxy from the environment is not used.

## Settings

```yaml
duty:
  url: "https://docs.google.com/spreadsheets/d/<id>/edit"
  key_file: /etc/sentinel/duty-google.json
  people:
    ABC: login1
    DEF: login2
```

| Option | Default | Meaning |
|---|---|---|
| `url` | required | Address of the table as copied from the browser |
| `key_file` | required | Full path of the key |
| `people` | empty | Abbreviation in the table: login. An abbreviation such as `NO` or `ON` needs quotes |
| `sheet` | `"%Y%m"` | Name of the sheet of a month |
| `range` | `"A4:D34"` | Cells to read, at most 1000 rows |
| `columns` | `{date: A, l1: C, l2: D}` | Columns of the date and of the levels; one level may be left out |
| `date_formats` | `["%d.%m.%Y", "%d/%m/%Y", "%d. %m. %Y", "%Y-%m-%d"]` | How dates are written |
| `hours` | `"08:00-16:00"` | Hours of the duty in the time of the server; an end before the start means the next day |
| `days` | `[mon, tue, wed, thu, fri]` | Days when somebody is expected. Another day counts only when the table names somebody |
| `notify` | `{l2: critical}` | Which level is told about findings on duty, and from which severity. `{}` = nobody, the duty is only shown |

A mistake in the section does not stop the server: the duty is switched off, and the log and a finding say what is wrong.

## People

The login is the one the person signs in with, from LDAP or a local account of Sentinel. Case does not matter. An abbreviation that itself holds a separator, such as `A/B`, must be in `people` as a whole. The name is taken from LDAP; when LDAP does not answer, the last known name stays, or the login is shown. A cell may also hold the login itself. The table never creates an account or gives a role.

A superadmin sees all abbreviations and what is wrong with them in the window **Duty**, under **Abbreviations and accounts**. The same problems are in one finding, which viewers can read as well, so it names abbreviations and numbers instead of logins:

| Problem | What to do |
|---|---|
| Abbreviation without a login | Add it to `people`, or correct the table |
| Login without an account | Correct `people`; the login is neither in LDAP nor among the accounts of Sentinel |
| Disabled account | Enable it, or plan somebody else |
| On duty, but without notifications set up | The person chooses a way in **My notifications** |
| On duty, but with a role that gets no notifications | Notifications go only to admins and superadmins |
| Rows with a name and without a date of the month | Correct the date in the row of the given number |
| Working days without a name | Enter somebody. On a public holiday ignore it: about these days alone there is no message, and the finding closes after the last of them |

## Who is told

A person on duty gets a finding of the given severity whatever their own settings say: hours, categories, minimum severity and the filter **Only hosts / clusters** do not limit the duty. It goes the main way of that category, and the backup when sending fails; when the category goes nowhere, the main way of another one is used. The role and the assigned machines still apply. Who is told already gets no second copy, neither at once nor in the daily digest. For everybody else nothing changes.

A person with the application on the phone gets the days of their duty there as well, encrypted like the other messages.

### At the start of a duty

When the duty starts, the person gets one message about the critical findings that are open: how many, and the first five with their machines. Findings that are snoozed, ignored or acknowledged, and those the person may not see, are left out. When nothing is open, no message comes. It is sent once per person and day, also when Sentinel starts later in the duty or the person is entered during the day. Findings announced as critical count, even when their own severity is lower (for example a machine that does not answer).

## When reading fails

Sentinel reads this and the next month once an hour, and after `config.yaml` changes. When reading fails, the last copy is used and the window says since when. After 24 hours without a successful reading there is a finding. When the sheet of this month disappears or no date in it can be read, the finding comes at once and the last copy of the same month is used. Without a copy the header says it plainly: Sentinel never uses another month instead. A missing sheet of the next month is not an error.

| Message | Usual cause |
|---|---|
| Google does not answer | The server cannot reach Google directly |
| Google refuses the key | The key was deleted, or the clock of the server is wrong |
| The service account may not read the table | The table is not shared with it, or Google Sheets API is not enabled |
| The table does not exist | Wrong `url` |

`GET /api/duty?month=2026-12` returns the same as the window, see the [API reference](../dev/api.md). Logins are only in the answer for a superadmin.
