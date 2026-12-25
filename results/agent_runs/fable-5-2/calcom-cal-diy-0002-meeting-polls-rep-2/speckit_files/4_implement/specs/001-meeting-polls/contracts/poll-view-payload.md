# Contract: what `polls.get` delivers to each viewer

One pure function, `buildPollView(poll, viewer)`, produces the payload. Each variant
below is a strict Zod schema (unknown keys rejected) declared as the procedure's
output. The response is a discriminated union on `view`.

Nothing in any variant ever contains: a personal link or its signature, a cookie
value, `linkVersion`, `sessionVersion`, throttle counters, the owner's email, or the
owner's calendar events.

## Common block (all variants)

| Field | Notes |
|---|---|
| `publicId`, `title`, `description`, `durationMinutes`, `location` | Location is the display form only. |
| `organizerName` | Owner's display name. |
| `type`, `status`, `deadline`, `answersClosed` | |
| `times[]` | `id`, `start`, `end`. |
| `calendarCheckAvailable` | Admin setting and poll state combined. |
| `finalized` | Booked start and end when Finalized, and whether the booking was later cancelled. |

## `view: "limited"` — invited-only poll, viewer not recognised

The common block only, without `calendarCheckAvailable`. No rows, no totals, no
remaining places, no comments, no participant count (FR-028).

## `view: "participant"` — recognised participant, or any visitor to a `LINK` poll

| Field | Visibility `ALL` | `ANONYMOUS` | `HIDDEN` |
|---|---|---|---|
| `me` (own row: `id`, `name`, `email`, `comment`, `answers`, `claims`, `isCoOrganizer: false`) | yes, if the viewer has a row | yes | yes |
| `rows[]` (other participants) | `ordinal`, `name`, `comment`, `answers` | `ordinal`, `comment`, `answers` | not present |
| `totals[]` per time (`yes`, `ifNeedBe`, `no`) | yes | yes | yes |
| `remaining[]` per time (sign-up) | yes | yes | yes |
| Sign-up: who holds each place | names | ordinals | not present |

- Other rows never carry `id`, `email`, `role`, `invited`, `emailVerified` or account
  links, in any visibility (FR-027).
- `ordinal` is the row's position by creation time. In Anonymous polls the client
  renders "Participant {ordinal}".
- A visitor without a row gets the same variant with `me: null`.
- `me.claims[]` holds the booking uid and times of the viewer's own active claims.

## `view: "organizer"` — owner or co-organizer, outside an embed

Everything a participant gets under visibility `ALL`, plus:

| Field | Notes |
|---|---|
| `role` | `OWNER` or `CO_ORGANIZER`. |
| `capabilities` | `canDelete`, `canDuplicate`, `canSetShowOnBookingPage`: true for the owner only. |
| `rows[]` | Full rows: `id`, `name`, `email`, `role`, `comment`, `answers`, `claims`, `invited`, `emailVerified`, `responded`. |
| `settings` | Visibility, access, auto-finalize, sign-up limits, `showOnBookingPage`, source event type id and whether it has a price. |
| `limits` | Participants limit and current count. |
| `me` | The organizer's own row if they have one. |

"View as participant" is computed in the browser by calling the same
`buildPollView` on this data with a participant viewer, so no request is made and the
result is identical to what a participant receives.

A co-organizer or owner viewing inside an embed receives the `participant` variant.

## Separate, never part of `get`

- `manage.ownerConflicts`: owner variant with event title, start, end and calendar
  name per time; co-organizer variant with one boolean per time.
- `manage.activity`.

## Tests that define this contract

For each of {`ALL`, `HIDDEN`, `ANONYMOUS`} × {anonymous, participant, co-organizer,
owner} × {page, embed} × {`LINK`, `INVITED`}: build a poll with three participants
whose names, emails and comments are unique marker strings, serialise the payload and
assert that every marker the viewer may not see is absent from the whole serialised
text, and that the payload parses under the strict schema for that variant.
