# Contract: what each viewer receives

Implements FR-024, FR-025, FR-027 and SC-006. These are **delivery** rules: a field marked "—" is absent
from the HTTP response, the server-rendered HTML, and any hydration payload — not merely hidden on screen.
The Zod output schemas for both DTOs are strict; contract tests serialize the response for each viewer ×
visibility × access combination and assert that no other participant's name/email (seeded with unique
marker strings) appears anywhere in it.

## `PollParticipantViewDto` — returned by `polls.get` to every viewer

Always present: `publicId`, `title`, `description`, `durationMinutes`, `location` (display form), `type`,
`visibility`, `access`, `status` (`OPEN | FINALIZED | CLOSED`; internal `FINALIZING` is reported as `OPEN`
with `acceptingAnswers: false`), `deadline`, `acceptingAnswers`, `organizerName`, `times[{ id, start, end }]`,
`finalized { start, end }?`, `viewerKind` (`participant | visitor`; organizers previewing also get
`participant`), `canManage` (boolean, tells the page to load the management panel), `calendarCheckAvailable`,
`bookingFields` (sign-up only).

| Field | Everyone | Anonymous | Hidden | Invited-only + visitor |
|-------|----------|-----------|--------|------------------------|
| `totals[{ pollTimeId, yes, ifNeedBe, no }]` (group) | ✔ | ✔ | ✔ | — |
| `places[{ pollTimeId, taken, total }]` (sheet) | ✔ | ✔ | ✔ | ✔ (needed to claim after joining) |
| `me` — own row: name, email, role, answers, comment, claims `{ claimId, pollTimeId, status, bookingUid }` | recognised only | recognised only | recognised only | — |
| `rows[]` — other participants | name, role, answers, comment | `label` ("Participant n"), answers, comment | — | — |
| other participants' claims on a sheet | name per taken place | label per taken place | — (counts only) | — |

Never present in this DTO, for any viewer or mode: any other participant's email, participant ids, invite
status, link or session data, timestamps of other rows, poll activity, the numeric poll id, the backing or
source event-type ids, owner calendar data of any kind (availability, busy flags, conflict titles),
`anonymizationKey`, instance settings.

Anonymous mode: `rows` are ordered by the keyed order in research R6; `label` is derived from that position;
array position is the only handle.

## `PollOrganizerViewDto` — returned by `polls.getManagement` to owner and co-organizers only

Everything in the participant DTO's poll section, plus: all settings, `rows[{ participantId, name, email,
role, invited, answered, answers, comment, claims, linkedAccount: boolean }]`, `activity[{ type, actorKind,
actorName, targetName, at, summary }]`, `shareUrl`, `booking { uid, status, start, end }?`,
`isOwner` (controls the delete action).

Never present: link/session token hashes, pending-answer contents, `anonymizationKey`, owner calendar
details. Calendar information comes from two separate procedures:

| Procedure | Owner (signed in) | Co-organizer | Participant / visitor |
|-----------|-------------------|--------------|-----------------------|
| `polls.ownerConflicts` — event title, time, calendar name per proposed time | ✔ | `FORBIDDEN` | `FORBIDDEN` |
| `polls.ownerBusy` — one boolean per proposed time | ✔ | ✔ | `FORBIDDEN` |
| `polls.ownerAvailability` — editor week view | ✔ | `FORBIDDEN` | `FORBIDDEN` |

## Freshness and reuse

- No response in this contract is cached by a shared cache; pages are rendered dynamically per request.
- Clients refetch `get` (and `getManagement` when shown) every 5 seconds while visible and after their own
  mutations, satisfying "others within 10 seconds".
- If a cache is introduced later, its key must include the audience class and, for `me`, the participant;
  an organizer payload must never be stored under a key a participant request can read.

## Other surfaces

| Surface | Rule |
|---------|------|
| Emails | Contain only the recipient's own link; invitation shows organizer name, poll title, optional message as plain text |
| Booking-page link (US9) | Only `publicId` of the newest qualifying poll per event type; nothing when not opted in |
| CSV export | Organizer DTO content only; organizers only |
| Webhooks / booking metadata | `pollId` (public id) on poll bookings; no participant list beyond the booking's own attendees |
| Logs | ids, outcome, counts; never link or confirmation secrets, cookie values, or calendar URLs |
