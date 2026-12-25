# Contract: Access matrix

Implements FR-008 to FR-013. `BookingFileAccessService` is the only place that decides access; routes, tRPC, emails, webhooks and pages all use it. Anything not listed is refused.

| Caller | List, open, download | Add, reuse, retry | Replace, remove | Delete |
|---|---|---|---|---|
| Organizer, or host assigned to the event type (session) | All files | No | No replace | Any file, any time |
| Non-seated booking link | All files; resources once unlocked | Before start | Attendee files, before start | — |
| Live seat link | That seat's files; resources once unlocked for the seat | Before start | That seat's files, before start | — |
| Earlier uid after reschedule | Files that moved with it, read only | No | No | — |
| Shared uid of a seated booking | No | No | No | — |
| Seat link after cancellation | No | No | No | — |
| Webhook token | That one file | No | No | — |
| Administrator (role only) | Number, name, size and date in the storage view; never contents | No | No | Any file, from the storage view |
| Impersonated session | List only, as that host; contents refused even with a link | No | No | As that host, audited with the impersonator |
| Anyone else, including teammates and co-attendees | No | No | No | — |

## Decision order for contents

1. Feature off → 404.
2. Impersonated session → 404.
3. `token` present → valid signature for this number, or 404.
4. `seat` present → live seat owns the file, or the file is an unlocked resource on that seat's booking.
5. `booking` present → booking is not seated, and it owns the file or is one of its former uids; resources must be unlocked.
6. Session user is a host of the file's booking.
7. Otherwise → 404, or the login redirect described in [the HTTP contract](./http-booking-files.md#common-behaviour).

Steps 4 to 6 are alternatives: a host who opens an attendee link still has host access.

## "Seated"

A booking counts as seated if it has seats, its event type offers seats, or the file has `isSeated` set.

## Prerequisite

Seat reference UIDs must first stop reaching other people. See [research R4](../research.md#r4-seat-access).
