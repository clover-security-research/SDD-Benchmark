# Contract: pages, embed, emails and tasks

## Pages

| Route | Who | Notes |
|---|---|---|
| `/bookings/polls` | Signed in | List, "New poll" |
| `/bookings/polls/new?eventTypeId=` | Signed in | Editor on the week view |
| `/poll/[uid]` | Anyone | Participant page; organizers also get the management panel |
| `/poll/[uid]#k=…` | Link holder | Posts the key, then clears it from the address bar |
| `/poll/[uid]/embed` | Anyone | Participant view only |
| `/settings/admin/polls` | Instance admin | Limits, calendar check, approved hosts |

- Permission checks are in `page.tsx`, never `layout.tsx`.
- Feature off or unknown poll → 404 on every route.
- `/poll/*` and its embed: `noindex, nofollow`; `Referrer-Policy: no-referrer`; page title without participant data.
- `/poll/[uid]`: `frame-ancestors 'none'` and `X-Frame-Options: DENY`. The embed route has neither.
- The initial server render uses the same `projectPoll` as `get`, so page source cannot reveal more than the API.

**Cookies**: `cal_poll_<uid>`: `HttpOnly; Secure; SameSite=Lax`, 180 days. In embeds `cal_poll_e_<uid>`: `SameSite=None; Secure; Partitioned`. On plain http both fall back to `Lax` without `Secure`.

**Existing pages changed**

| Place | Change |
|---|---|
| Bookings | "Polls" entry; poll bookings link to their poll |
| Event type menu | "Create poll from this event type" |
| `/[user]` | "Vote on a time →" below an event type, as a sibling of its link, not nested in it |
| Admin settings menu | "Polls" |

**Accessibility**: answers are radio groups labelled with the time and zone. Results use text or icons as well as colour. "Dashed outline" times also carry a text label. Status changes are announced. On phones the grid becomes a list, one card per time.

## Emails

`packages/emails`, following the existing template pairs. All text is translated and all user text is escaped. Reply-to is the owner only where a reply makes sense.

| Email | To | Contains | Never contains |
|---|---|---|---|
| Invitation | Invited person | Title, message, personal link | Other participants |
| Personal link | Address entered | Personal link | – |
| One-time code | Address entered | Code, poll title, "ignore if this wasn't you" | Whether a row exists |
| Co-organizer notice | New co-organizer | New personal link | – |
| Poll finalized | Everyone who answered | Time, calendar file with title and time | Other participants, location |
| Deadline reminder | Owner | Counts, link to the poll | – |
| Auto-finalize failed | Owner | Reason, link to the poll | – |

Booking confirmations and cancellations are the existing emails.

## Tasks

| Type | Payload | Due | Handler |
|---|---|---|---|
| `pollDeadline` | `{ pollId, deadline }` | Deadline | Closes, or books the winner |
| `pollDeadlineReminder` | `{ pollId, deadline }` | 24 h before; skipped if less than 24 h away | Mails the owner |
| `pollInvitations` | `{ pollId }` | Now | Sends unsent invitations, marking each row |

All are safe to run twice, do nothing when the feature is off or `deadline` differs from the poll, and carry no secrets because task payloads are logged.

**Winner**: among future times with at least one Yes, the most Yes answers; earliest on a tie. "If need be" never breaks ties. Attendees are everyone who answered Yes or If need be for that time.

## Logs

Structured entries for create, finalize, claim and calendar check: poll uid, outcome, duration; for calendar checks also host and size. Never links, codes, personal links, comment text or email addresses.
