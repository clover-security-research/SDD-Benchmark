# Contract: Owner and Co-organizer API (tRPC)

**Router**: `viewer.meetingPolls.*` in `packages/trpc/server/routers/viewer/meetingPolls/`

**Auth**: Owner procedures use `authedProcedure` (session). Co-organizer procedures accept either a session of the owner or a co-organizer's personal token or remembered-browser cookie for that poll. Each procedure checks the caller's role in the service, not in the router (R13, FR-023, FR-038).

**Errors**: Routers throw `TRPCError`. Services throw `ErrorWithCode` and the error conversion middleware maps it (quality-error-handling). Error messages are translatable keys.

**Non-breaking**: All procedures are new. No existing procedure changes.

**Feature gate**: Every procedure first checks the `meeting-polls` feature (R10) and fails with a "not available" error when it is off.

## Permission matrix

| Procedure | Owner | Co-organizer | Participant |
|---|---|---|---|
| `list`, `create`, `duplicate` | yes | no (`list` is the owner's own polls only) | no |
| `get`, `update`, `close`, `exportCsv`, `activity.list` | yes | yes | no |
| `delete` | yes | **no** (FR-035) | no |
| `participant.invite`, `participant.importCsv` | yes | yes (FR-038) | no |
| `participant.edit` (answers, name, email, comment, on behalf) | yes | yes (FR-023, FR-024) | own row only, see participant API |
| `participant.setCoOrganizer`, `participant.removeCoOrganizer` | yes | yes (FR-037) | no |
| `participant.reissueToken` | yes | yes | no |
| `participant.remove` | yes | yes | no |
| `finalize`, `conflicts.forTimes` | yes | yes (FR-040) | no |
| `fromEventType` | yes (own event types only) | no | no |

**Refusals** (edge cases): The owner row cannot be removed or made co-organizer. The owner cannot be deleted by a co-organizer. Co-organizers cannot change the owner.

## Procedures

### `create`

**Input**
- `title` string, 1 to 200
- `description` string, optional
- `location` string, optional
- `durationMinutes` int, > 0
- `type` `GROUP` | `SIGN_UP` (default `GROUP`)
- `visibility` `EVERYONE` | `HIDDEN` | `ANONYMOUS` (default `EVERYONE`)
- `access` `LINK` | `INVITED_ONLY` (default `LINK`)
- `deadline` ISO datetime, optional, must be in the future
- `autoFinalize` boolean (group only; refused for sign-up, FR-052)
- `peoplePerTime` int 1 to 50 (default 1, sign-up only)
- `timesPerParticipant` int 1 to 10 (default 1, sign-up only)
- `times` array of `{ start, end }`, length 2 to 10 (D11)
- `sourceEventTypeId` int, optional, owner's own event type (FR-010)

**Output**: `{ pollId, shareUrl, personalLinkForOwner? }` (owner has no row; shareUrl is `<webapp>/poll/<pollId>`, FR-009)

**Checks**: open-poll limit (R11, FR-069), times valid and unique by start, times outside availability flagged `outsideAvailability` and accepted (FR-008), internal hidden event type created (R3).

**Errors**: `polls.limitOpenReached`, `polls.timesCount`, `polls.deadlineInPast`, `polls.autoFinalizeOnlyGroup`

**Activity**: none on create (creation is visible through the list).

### `update`

**Input**: `pollId` plus any editable settings. Times can be added, removed, or edited while the poll is `OPEN`. Times with answers or claims cannot be removed (returns `polls.timeHasAnswers`).

**Checks**: status is `OPEN` (FR-022). Time count stays 2 to 10. Changing visibility or access is allowed at any time.

### `duplicate`

**Input**: `pollId`

**Output**: `{ pollId }` of the new poll.

**Behaviour**: Copies settings, times, and the invite list (name, email, `invitedAt`, new `tokenHash` for each row). Does not copy answers, comments, claims, bookings, or co-organizer roles (FR-033, D4).

### `close`

**Input**: `pollId`

**Behaviour**: Sets `CLOSED`, which stops answers without a booking (FR-034). It is refused when the status is `FINALIZING` or `FINALIZED`.

### `delete`

**Input**: `pollId`, `confirm: true`

**Behaviour**: Owner only (FR-035). Deletes the poll, participants, answers, times, and activity. Does not change bookings (FR-034, D12). The internal event type is removed only when it has no bookings. Otherwise it is kept hidden.

### `get`

**Input**: `pollId`, optional `asParticipant: boolean` for "View as participant" (FR-067 area, Acceptance 3.5)

**Output**: Owner DTO (full data, participant emails, roles, totals, conflicts) or, when `asParticipant` is true, the participant DTO built by the same function the public page uses (D6). The output type is chosen by the service from the caller's role.

**Conflicts**: For each time, `conflicts` lists connected-calendar events overlapping it (title and calendar name), for owner and co-organizer only (FR-029, User Story 9). Times outside availability are marked with `outsideAvailability`.

### `list`

**Input**: `cursor`, `limit` (default 20, max 100)

**Output**: Owner's polls with status, type, counts (`participantCount`, `answeredCount`), deadline, final booking link if any (FR-032, FR-045).

### `exportCsv`

**Input**: `pollId`

**Output**: CSV text with columns `name, email, role, <time 1 start>, ..., <time n start>, comment` (FR-036). Never includes `tokenHash`, a personal link, or any token.

**Access**: owner and co-organizer.

### `activity.list`

**Input**: `pollId`, `cursor`, `limit`

**Output**: Activity rows with actor name, type, and time (FR-039). Owner and co-organizer only.

## `participant.*` (owner side)

### `participant.invite`

**Input**: `pollId`, `entries` as a list of `{ name?, email }` or raw text (one address per line, or CSV `name,email`).

**Output**: `{ created: number, skippedExisting: number, invalid: { line: number, text: string, reason }[] }`

**Behaviour**:
- Invalid lines are reported and skipped. Valid lines still process (FR-014, edge case).
- Duplicates within the list and against existing rows create no second row and no second email (FR-013, FR-014).
- Each new distinct address gets one row with `invitedAt` and one invitation email with its personal link (FR-013, FR-063).
- Participant limit is checked (FR-069). Refused beyond the limit with `polls.participantLimit`.
- Sent through the tasker. Each email is one job so one failure does not block the rest.

### `participant.importCsv`

Same as `invite` with the CSV input format. Kept separate for the UI's file picker. Reuses `parseInviteList`.

### `participant.edit`

**Input**: `pollId`, `participantId`, `name`, `email`, `role`, `answers` (`{ timeId, value }[]`), `comment`

**Behaviour**: The owner or a co-organizer may edit any row, including on behalf of a participant (FR-024, FR-023). Changing an email to one used by another row is refused (`polls.emailTaken`). Records `ANSWERS_CHANGED` with the actor.

### `participant.setCoOrganizer` and `participant.removeCoOrganizer`

**Input**: `pollId`, `participantId`

**Behaviour**: Set or clear `role`. Setting sends the "you're now a co-organizer" email (FR-037). Removal takes effect immediately, so the next request from that person is refused (User Story 5, scenario 4). Records `CO_ORGANIZER_ADDED` or `CO_ORGANIZER_REMOVED`.

**Refused**: making the owner a co-organizer, or removing the owner (edge case).

### `participant.reissueToken`

**Input**: `pollId`, `participantId`

**Output**: `{ personalLink }` shown once to the caller, plus an email to the participant. The old token stops working at once (D9, R8). Records `TOKEN_REISSUED`.

### `participant.remove`

**Input**: `pollId`, `participantId`. Refused for the owner row. Also removes the person's answers. Any claim with a booking must be unclaimed first (`polls.claimHasBooking`). Records no activity type beyond the existing ones (uses `ANSWERS_CHANGED` with `removed: true`).

## `finalize`

**Input**
- `pollId`
- `timeId`: a proposed time, or a time that was not proposed (`{ start, end }`), as in edge case "Book another time"
- `attendeeParticipantIds`: list. Starts with everyone who answered `YES` or `IF_NEED_BE` for the chosen time (FR-040)
- `extraAttendees`: `{ name, email }[]`, optional
- `confirmedNoAttendees: boolean`. Required true when the attendee list is empty (edge case, owner sees a warning first)

**Output**: `{ bookingId, bookingUid, startTime }`

**Behaviour**
1. Transition `OPEN → FINALIZING` (R5). If the transition fails, return `polls.alreadyFinalized` or `polls.closed`.
2. Create the booking through the normal path with the hidden internal event type. Booker is the owner. Attendees are the chosen list. `requiresConfirmation` is bypassed (FR-042). The booking is not blocked by availability or conflicts (FR-044). `metadata.meetingPollId` is set (R12). Owner is recorded as actor (FR-071).
3. Set `FINALIZED`, `finalBookingId`, `finalizedAt`. Record `FINALIZED`.
4. Send the attendees the finalized email with the time and an `.ics` attachment (FR-046). The owner's booking emails are sent by the normal path.
5. On booking failure, revert to `OPEN` and return the booking error (no partial state).

**Idempotency**: A second call returns `polls.alreadyFinalized` and creates no booking (FR-043, I4).

**Errors**: `polls.alreadyFinalized`, `polls.closed`, `polls.noAttendeesNotConfirmed`, `polls.timeNotInPoll` (only when the poll is a sign-up sheet, where arbitrary times are refused)

## `fromEventType`

**Input**: `eventTypeId`

**Output**: A prefilled `create` input: duration, location, and booking questions copied (FR-010). Includes a notice flag when the event type has a price (FR-011). The price is not carried over.

**Access**: the owner's own event types only.

## `conflicts.forTimes`

**Input**: `pollId`, optional `times`

**Output**: For each time, `{ timeId, outsideAvailability, conflicts: { title, calendarName }[] }`. Owner and co-organizer only. Based on connected calendars at the time of the call (Assumptions).

## Common DTO rules

- Owner DTOs can include participant emails and conflict titles. Participant DTOs cannot (see participant-api.md, R13).
- No DTO includes `tokenHash`, personal links, calendar URLs, or the internal event type's internals.
- Dates are ISO 8601 UTC strings.
