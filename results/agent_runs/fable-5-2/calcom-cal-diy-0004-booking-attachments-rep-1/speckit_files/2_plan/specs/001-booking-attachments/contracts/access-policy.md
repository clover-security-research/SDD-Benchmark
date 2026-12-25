# Contract: Access Policy

Implemented once, in `BookingAttachmentAccessService`. Every route handler, tRPC procedure, email/webhook builder and task goes through it. This document is the specification its tests are written against (SC-007).

## Credentials and viewers

A request presents exactly one of these. The service turns it into a viewer; nothing else in the request influences who the viewer is.

| Credential | Resolves to | Viewer |
|------------|-------------|--------|
| Signed-in session, not impersonating | The user, if they are a host of the booking that the *requested file is on* | `HOST` |
| Signed-in session with `impersonatedBy` set | — | `NONE` for content. Metadata listing in the host UI is unaffected |
| `seat` = a `BookingSeat.referenceUid` | That seat, its booking, its attendee | `SEAT_ATTENDEE(seatId)` |
| `uid` = a `Booking.uid`, booking's event type has **no** seats | That booking; attendee = the booking's first attendee (the booker) | `LINK_HOLDER` |
| `uid` = a `Booking.uid`, booking's event type **has** seats | — | `NONE` |
| Anything else, or nothing | — | `NONE` |

**Host of a booking** (FR-019): `Booking.userId = user.id`, **or** the user is in the event type's hosts/users **and** an `Attendee` of this booking has the user's email **and** that attendee has no `BookingSeat`. Team role, organization role and instance role `ADMIN` are not inputs.

**"On the booking"**: `attachment.bookingId = booking.id`, or both have the same non-null `recurringEventId`.

Lookup order is fixed: credential → booking → attachment where "on the booking" holds. If a session and a `uid`/`seat` are both present, the link credential is evaluated first and the session second; the result is the union of what each allows, each evaluated independently.

## Read matrix (list metadata, open, download)

| File | `HOST` | `LINK_HOLDER` (non-seated) | `SEAT_ATTENDEE(s)` | `NONE` |
|------|--------|----------------------------|--------------------|--------|
| Attendee file (`UPLOAD`/`LINK`/`REUSE`), `READY`, not seated | yes | yes | n/a | no |
| Attendee file, `READY`, `bookingSeatId = s` | yes | n/a | yes | no |
| Attendee file, `READY`, `bookingSeatId ≠ s` or `NULL` on a seated booking | yes | n/a | **no** | no |
| Attendee entry `FETCHING`/`FAILED` (metadata only; there is no content) | yes | yes | own seat only | no |
| Resource, `releasedAt` set **and** booking `ACCEPTED` (seated: row's seat = s) | yes | yes | yes | no |
| Resource, not released, or booking not `ACCEPTED` | yes (shown as "not yet shared") | **no** | **no** | no |
| Any file on another booking | no | no | no | no |

Additional conditions:
- Feature flag off: `HOST` reads still work; `LINK_HOLDER` and `SEAT_ATTENDEE` get `NONE` (FR-046).
- Metadata returned to `SEAT_ATTENDEE` never includes another seat's name, email, file name or count (FR-033).
- The pasted link is never returned to any viewer; `sourceHost` is returned to the viewers who may see the entry.

## Change matrix

Common preconditions for `LINK_HOLDER` / `SEAT_ATTENDEE` changes, all checked server-side: flag on; `booking.startTime > now`; booking status not `CANCELLED` or `REJECTED`; for a seat, the seat still exists.

| Action | `HOST` | `LINK_HOLDER` / `SEAT_ATTENDEE` | Instance admin (admin API) |
|--------|--------|----------------------------------|----------------------------|
| Add upload / link / reuse | no (hosts add resources on the event type) | yes, if the event type currently has an Attachments question, within `maxFiles` (per seat on seated), links only if `allowLinks` | no |
| Replace attendee file (same number) | no | yes, own-scope attendee files only; allowed even if the question was removed | no |
| Retry a failed link with a new link | no | yes, own-scope, `fetchAttempts < 5` | no |
| Remove attendee file | yes, any time | yes, own-scope | yes (metadata-only route) |
| Remove resource row from a booking | yes, any time | **no** | yes |
| Replace resource | no | **no** | no |
| Open / download | per read matrix | per read matrix | **no** — the admin role grants nothing |

Attribution of every `LINK_HOLDER` / `SEAT_ATTENDEE` change is the attendee row tied to the credential (FR-024). Audit actor: that attendee, `via: "booking_link"` (FR-042).

## Refusals

- File route: every refusal, whatever the cause, is `404` with the same body and headers. No redirect to sign-in is issued from the file route when a link credential was presented; without any credential and without a session the route redirects to sign-in **before** looking up the number, so the redirect carries no information either.
- tRPC changes through a booking link: unknown or foreign number → `NOT_FOUND` with one message; state/time/limit refusals may be specific (`attachments_window_closed`, `attachments_limit_reached`) because they describe the caller's own booking.
- Reuse: one message for every failure (contracts/trpc-api.md).

## Required test cases (minimum)

Each is a row of a table-driven unit test against the service with a fake repository, and the starred ones are repeated end-to-end.

1. Unrelated visitor, valid number, no credential → refused ★
2. Signed-in user who is not a host, valid number → refused, indistinguishable from an unknown number ★
3. Host of booking A, file on booking B → refused
4. Booking A's `uid` with a number on booking B → refused for open, replace, remove ★
5. Seat A's link with seat B's number on the same booking → refused for open, replace, remove ★
6. Seated booking's shared `uid` alone → refused for every file, including resources ★
7. Event-type host not on this booking (round-robin colleague) → refused
8. Event-type host who booked a seat with their own email → treated as that seat's attendee only
9. Team admin / org admin / instance admin, not a host → refused ★
10. Admin impersonating the organizer → content refused ★
11. Resource on an unpaid booking, a pending booking, a rejected booking, a cancelled booking → refused to link holder; allowed after payment / acceptance ★
12. Change after start time, on cancelled booking, on rejected booking → refused though the request is well-formed ★
13. Attendee tries to replace or remove a resource → refused
14. File whose seat was cancelled (`bookingSeatId = NULL`) → host only
15. Recurring series: file bound to occurrence 1 is readable with occurrence 3's `uid`; not with another series' `uid`
16. Round-robin reassignment: previous host refused, new host allowed, with no attachment write in between
17. Flag off: host read allowed; link-holder read and every change refused
