# Contract: tRPC `viewer.polls` (signed-in owner)

Router at `packages/trpc/server/routers/viewer/polls/`, registered in `viewer/_router.tsx`. All procedures use `authedProcedure`, check the `meeting-polls` flag first and throw `TRPCError` (tRPC files only). Errors raised in `packages/features/polls` use `ErrorWithCode`, converted by the existing `errorConversionMiddleware`. Handlers contain no Prisma and no business logic; they call `PollService` from the DI container.

| Procedure | Type | Input (Zod) | Output | Spec |
|---|---|---|---|---|
| `list` | query | `{ status?: "OPEN" \| "FINALIZED" \| "CLOSED" }` | `PollSummaryDto[]` | FR-006 |
| `get` | query | `{ publicId }` (owner only) | `PollOrganizerViewDto` | FR-023 |
| `create` | mutation | `{ title, description?, durationMinutes, location?, times: {start,end}[3..10], type, visibility, access, maxPerTime?, maxPerParticipant?, deadline?, autoFinalize?, eventTypeId? }` | `{ publicId, shareUrl, paidEventTypeNotice: boolean }` | FR-001, FR-003, FR-004, FR-005 |
| `update` | mutation | same fields as create, plus `confirmRemovedTimes?: boolean` | `PollOrganizerViewDto` or `{ code: "CONFIRM_TIME_REMOVAL", affected }` | FR-006, US9.6 |
| `duplicate` | mutation | `{ publicId }` | `{ publicId }` (settings and times only) | FR-006, US9.5 |
| `delete` | mutation | `{ publicId }` | `{ ok: true }` | FR-006 |
| `prefillFromEventType` | query | `{ eventTypeId }` | `{ durationMinutes, location, bookingFields, paidEventTypeNotice }` | FR-005, US10 |
| `availabilityForWeek` | query | `{ weekStart, timeZone }` | owner availability ranges for the time picker (outside-availability times are allowed and drawn dashed) | FR-002 |
| `admin.getSettings` | query | none (instance admin only) | `PollInstanceSettings` | FR-049 |
| `admin.updateSettings` | mutation | `{ maxOpenPollsPerUser, maxParticipantsPerPoll, calendarCheckEnabled, allowedInternalHosts }` | updated settings | FR-049 |

`admin.*` use `authedAdminProcedure`. `allowedInternalHosts` entries are validated as hostnames or CIDR strings, and entries that match cloud-metadata addresses are rejected.

## Errors

| Code | When |
|---|---|
| `FORBIDDEN` | not the owner; flag off |
| `BAD_REQUEST` | validation, including limit reached: "You can have up to {{count}} open polls." |
| `NOT_FOUND` | unknown `publicId` or not owned by the caller |
| `CONFLICT` | `CONFIRM_TIME_REMOVAL` pending |

## Public booking-page addition (FR-033)

An addition to the existing public user/event-type page loader: for each listed event type, a repository query `PollRepository.findLatestOpenLinkAccessibleByEventTypeIds(ids)` returns `PollPublicLinkDto | undefined`, selecting only polls where `access = ANYONE_WITH_LINK`, `status = OPEN` and the deadline is unset or in the future. The page shows "Vote on a time →" only when a result exists. No other poll data crosses into the booking page.
