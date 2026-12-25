# Contract: Pages, Embed and Emails

## Pages

| Route | Who | Content |
|-------|-----|---------|
| `/bookings/polls` | Signed in | List of polls. New tab in Bookings; a static folder beside `[status]` |
| `/bookings/polls/new?eventTypeId=` | Signed in | Create form with week view |
| `/poll/[uid]` | Anyone with the link | Participant view; management panel for organizers |
| `/poll/[uid]/embed` | Frames | Participant view only |
| `/settings/admin/polls` | Administrators | Limits, calendar check, approved hosts, aggregates, last scheduled run |

- Permission checks are in `page.tsx`. `/poll/[uid]` renders a frame without participant data and loads the view from the API.
- `/poll/*` is never indexed, sends no referrer, and has no analytics scripts. Its page title is the poll title. Headers: R8.
- `/poll/[uid]#k=<token>`: the fragment is removed with `history.replaceState` before any other request, then exchanged.
- Unknown polls, polls of locked owners and the switched-off feature all give the same "not found" page.

## Participant view

- The time zone is always named and can be changed. Each time uses the offset valid on its own date.
- Answers are radio groups per time, labelled with the full date and time. All steps work by keyboard and at 320 px width. Saving, errors and full times are announced to screen readers.
- Signed-in users see their address instead of an email field.
- Sheets show free places, mark full times, and disable the rest at the person's limit. The confirmation shows the booking at once and says that the email follows shortly.
- The code step keeps the entered answers on screen and offers a new code.

## Management panel

- "View as participant" switches without a request, using the shared projection (R7).
- Conflicts load separately. If they are unknown, the panel says so.
- Before promoting, the organizer is told that co-organizers see participants' emails and the owner's conflicting events, and can book on the owner's calendar.
- The share dialog offers the plain link, a printable QR code (existing `qrcode` package) and the embed code.

## Public booking page

`getEventTypesPublic` results gain `pollUid?: string` for R13. The page shows "Vote on a time →" under that event type. Nothing else about the poll is included. Hidden event types show nothing.

## Embed

Works with the existing snippet using `calLink: "poll/<uid>"`; `embed-core` appends `/embed`. If the browser blocks the cookie, answering still works for the open page, and later visits need the personal link or a code.

## Emails

New templates in `packages/emails`, translated into the recipient's language when known and otherwise the owner's. All user text is escaped. Names in headers have line breaks removed. Nothing is sent while the feature is off.

| Email | To | Contains | Sent |
|-------|----|----------|------|
| Invitation | Invited person | Poll title, owner name, optional message, personal link | Tick |
| Personal link | New or resent row | Personal link | At once; tick when the row was created by a claim |
| Code | Typed address | Code, poll title, 15-minute note | At once |
| Co-organizer notice | Promoted person | What they can do, personal link | At once |
| Poll finalized | People on the poll who are not attendees | Booked time, calendar file without location or people | Tick |
| Deadline reminder | Owner | Poll title, deadline, link | Tick, 24 hours before |
| Auto-finalize result | Owner | Booked, with missing answers and people left out; or not booked, and why | Tick |

Claims and finalized bookings use the existing booking confirmation and cancellation emails.
