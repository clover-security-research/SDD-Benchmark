# Contract: Poll API (tRPC)

Internal API under `viewer.polls.*`, served by `apps/web/pages/api/trpc/polls/[trpc].ts`. `"polls"` is added to `ENDPOINTS`. There is no platform API (API v2) for polls.

## Rules for every procedure

1. **Feature switch** off → `NOT_FOUND`.
2. **Mutations** need a matching `Origin` (R8) → otherwise `FORBIDDEN`.
3. **Viewer** is resolved on the server from session and browser cookie. No input names the caller's role or identity.
4. **Ids** of rows, times and claims are looked up **together with the poll id**. One from another poll gives `NOT_FOUND`.
5. **Input** is parsed with strict Zod schemas that contain only the fields listed here. Unknown fields such as `role` are dropped and have no effect.
6. **Rate limits** follow R9 → `TOO_MANY_REQUESTS`.
7. **Responses** are `private, no-store`, and are built by the projection for that viewer.

Services throw `ErrorWithCode`. The existing `errorConversionMiddleware` does not convert them in the installed tRPC version, because `next()` returns failures instead of throwing them. The poll procedures therefore convert them in a middleware of their own (`procedures.ts`).

Batching stays enabled. Each call in a batch is checked and limited separately.

### Viewers

| Viewer | Condition |
|--------|-----------|
| `owner` | Session user is `Poll.ownerId` |
| `coOrganizer` | Row has `CO_ORGANIZER` **and** recognition is confirmed (link, code, or session with that verified address) |
| `participant` | Recognised row, confirmed or not |
| `visitor` | Anyone else |

`owner` and `coOrganizer` together are *organizers*. A session counts only for a verified primary or secondary address. With `surface: "embed"`, organizers are treated as participant or visitor, and organizer procedures are not called.

### Additional input

- Every procedure under "Anyone with the link" accepts `surface`, and from embeds a random `pageToken`. The token recognises an open embed page whose browser blocks the cookie. It is ignored for any other surface.
- `saveAnswers` accepts `timeZone`, which is stored for the emails and the booking.

## Signed-in user

| Procedure | Input | Result and rules |
|-----------|-------|------------------|
| `list` | `cursor?` | Polls the user owns, or co-organizes through a verified address |
| `prefillFromEventType` | `eventTypeId` | Prefilled form and notices (`PRICED`, `LOCATION_REPLACED`, `NOT_LINKED`). Own event types only |
| `availability` | `from`, `to` | Owner's available ranges for the week view |
| `create` | poll fields, `times[]`, `eventTypeId?` | `{ uid }`. `POLL_LIMIT_REACHED` at the limit |

## Anyone with the link

| Procedure | Input | Result and rules |
|-----------|-------|------------------|
| `get` | `pollUid`, `surface` | `PollView` for the viewer, see below |
| `openPersonalLink` | `pollUid`, `token` | Confirms the address, recognises the browser, ends unconfirmed recognitions of that row. Invalid and revoked links look the same |
| `saveAnswers` | `pollUid`, `name`, `email?`, `answers[]`, `comment?`, `expectedVersion?`, `usedCalendarCheck?` | `{ status: "SAVED", view }` or `{ status: "CODE_REQUIRED", confirmationId, invitedNotice }`. Group polls only for `answers` |
| `requestCode` | `pollUid`, `email` | Always `{ confirmationId, invitedNotice }`. Used to be recognised without saving, or to resend |
| `confirmCode` | `confirmationId`, `code` | `{ status: "CONFIRMED", view }`, or `CODE_INVALID` for a wrong, expired, used or decoy code |
| `changeMyEmail` | `pollUid`, `email` | Always asks for a code sent to the **new** address. Refused for a co-organizer's row whose address this browser has not proven, because the code proves only the new address |
| `saveComment` | `pollUid`, `comment`, `expectedVersion` | Own row |
| `claim` | `pollUid`, `timeUid`, `name?`, `email?`, `responses?`, `timeZone` | `{ status: "CLAIMED", booking }` or `CODE_REQUIRED`. Claiming the same time again returns the existing claim |
| `unclaim` | `pollUid`, `timeUid` | Own claims; repeating it succeeds without effect |
| `checkCalendarLink` | `pollUid`, `url`, `timeZone` | See [calendar-check.md](./calendar-check.md) |
| `checkConnectedCalendars` | `pollUid` | Signed in; the user's own calendars |

`email` is refused when the browser is already recognised (the row's address is used), and ignored for signed-in users with a verified address.

### When `saveAnswers` and `claim` need a code

| Situation | Result |
|-----------|--------|
| Browser is recognised, or session has the verified address | Saved |
| `EVERYONE` + `ANYONE`, address is new and needs no verification | Saved; recognition is unconfirmed; personal link is emailed |
| Address already has a row | Code required; row unchanged |
| Hidden or Anonymous poll, any address | Code required; same response and duration for every address |
| `EVERYONE` + `INVITED`, address is not invited | `INVITED_ONLY` with the FR-023 text |
| Hidden or Anonymous + `INVITED` | Code required, with `invitedNotice: true` for **every** address |
| Account or source event type demands verification | Code required |

An address blocked on the instance is refused with `EMAIL_NOT_ALLOWED`, or gets a decoy where responses must be identical. After a code, held answers are applied. A claim is not held: the client repeats it once recognised.

## Organizers

Confirmed co-organizers may call everything here except `delete`.

| Procedure | Input | Rules |
|-----------|-------|-------|
| `getForOrganizer` | `pollUid` | Full `OrganizerPollView` |
| `conflicts` | `pollUid` | Per time: `{ title?, start, end, calendar }[]`, or `status: "UNKNOWN"` when any calendar cannot be read. Never cached |
| `update` | changed fields, `confirmations[]` | Warnings that need confirmation: `ANSWERS_DELETED`, `VISIBILITY_LOOSENED` |
| `close` | `pollUid` | |
| `duplicate` | `pollUid`, `copyInvitees` (default false) | New poll belongs to the original owner and counts towards their limit. A co-organizer who duplicates becomes co-organizer of the copy. Invitees are copied with state `NONE` |
| `export` | `pollUid` | CSV text, see below |
| `invite` | `people[]` or `text`, `message?` | `{ invited, duplicates[], invalid[] }` |
| `resendLink` / `replaceLink` | `participantUid` | The link itself is never returned |
| `saveRow` | `participantUid?`, `name`, `email`, `answers?`, `comment?`, `expectedVersion?` | Creates or corrects a row. Allowed until finalized. Cannot create claims |
| `removeRow` | `participantUid`, `cancelBookings?` | `HAS_CLAIMS` until confirmed. Bookings of times that have ended are kept |
| `releaseClaim` | `participantUid`, `timeUid` | |
| `setRole` | `participantUid`, `role` | Promoting emails a notice with a personal link |
| `activity` | `cursor?` | |
| `prepareFinalize` | `timeUid` or `start` | Preselected people, others, unanswered required questions, people who cannot be booked |
| `finalize` | `timeUid` or `start`, `participantUids[]`, `extraAttendees[]`, `responses` | `{ bookingUid }`. `ALREADY_FINALIZED`, `TIME_IN_PAST`, `NO_ATTENDEES`, `ATTENDEE_BLOCKED` |
| `delete` | `pollUid`, `confirm: true` | **Owner only.** `FOLLOW_UPS_PENDING` while confirmations are being sent |

## Administrators

`admin.getSettings`, `admin.updateSettings`, `admin.metrics` use the same checks as `authedAdminProcedure`, after the feature switch and, for the mutation, the origin. Approved hosts must be `host:port`; `localhost`, loopback, link-local and metadata addresses are rejected.

## Views

`PollView` (participant and visitor):

| Field | `EVERYONE` | `HIDDEN` | `ANONYMOUS` |
|-------|------------|----------|-------------|
| `poll`: uid, title, description, duration, type, visibility, access, opening time, deadline, state, owner name and avatar, public location | ✓ | ✓ | ✓ |
| `times[]`: uid, start, end, totals or free places, `mine` | ✓ | ✓ | ✓ |
| `me`: name, email, answers, comment, version, confirmed, claims with own booking link | ✓ | ✓ | ✓ |
| `others[]` | uid, name, role, answers or claimed times, comment | **absent** | `number`, answers or claimed times, comment |
| `finalized`: start, end, cancelled | ✓ | ✓ | ✓ |

Never in a `PollView`: emails of others, numeric ids, account ids, avatars or timestamps of participants, invitation state, activity, conflicts, availability marks, private location parts, booking reference or meeting link of a finalized poll.

`OrganizerPollView` adds emails, roles, invitation and confirmation state, availability marks, settings, booking link and `isOwner`. It never contains a personal link, a token or a code.

## Errors

The message is a translation key. Data that the client needs, such as the current row, is in `data.pollError`: `poll_not_open_yet`, `poll_deadline_passed`, `poll_closed`, `poll_already_finalized`, `poll_time_full`, `poll_claim_limit_reached`, `poll_participant_limit_reached`, `poll_limit_reached`, `poll_row_changed` (returns the current row), `poll_email_taken`, `poll_invited_only`, `poll_email_not_allowed`, `poll_code_invalid`, `poll_busy_try_again`.

## CSV export

Columns: name, email, role, comment, then one per time (answer or "claimed"). Every cell is quoted. Cells starting with `=`, `+`, `-`, `@`, tab or carriage return get a leading `'`. Encoded as UTF-8 with BOM.
