# Messages

Messages between people who use Sentinel (since 2026.12.198). The button with an envelope in the header opens them and shows how many are unread. It is not the [AI chat](chat.md): the AI does not read the channel or private messages.

| Conversation | Who reads it | How long it stays |
|---|---|---|
| **Common channel** | everybody signed in | 30 days |
| **Private conversation** | only its two people, not even a superadmin | 30 days |
| **Discussion at a finding** | everybody who may see the finding; these are its comments, and the AI uses them as a part of the finding | with the finding |

!!! warning "Passwords do not belong here"
    Whoever administers the server can technically reach the database and its backups.

## Writing

- A message has at most 4000 characters. One person can send at most 20 messages and comments a minute and 200 an hour.
- `@name` calls a person; Sentinel offers the names as you type. At a finding only a person who may see it is told.
- Links in a message can be opened. A link to a finding shows only its address, and whoever may not see the finding does not get in.
- **Write** next to the person on duty starts a private conversation with them.
- You can delete your own message. Its text disappears for everybody, only a note that it was deleted stays.
- You can download your own messages from the window.

The window lists discussions at findings where you wrote or were named in the last 30 days.

A deleted text is overwritten in the database at once. It can stay in the write-ahead log of the database until that is reused, and in older backups.

## When you are not at the computer

Everybody signed in, operators and viewers too, can switch on a notification of a private message and of `@name` in [My notifications](notifications.md#messages-from-people).

## People limited to some machines

Private messages and the common channel are open to everybody. A discussion at a finding on a machine you may not see is not in the list, in the number of unread, in notifications or in the download. See [Permissions](../admin/permissions.md).
