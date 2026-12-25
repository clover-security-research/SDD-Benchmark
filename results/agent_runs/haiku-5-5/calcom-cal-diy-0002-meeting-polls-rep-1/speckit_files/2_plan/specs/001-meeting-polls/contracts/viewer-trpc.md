# Contract: Owner and Co-organizer tRPC Procedures

**Router**: `packages/trpc/server/routers/viewer/meetingPolls/_router.ts` (logged-in, `authedProcedure`).
**Client hooks**: `apps/web/modules/meeting-polls/hooks/` (tRPC lives in `apps/web`, per architecture-features-modules).

These procedures are for signed-in users. A signed-in owner acts as owner. A signed-in user who is a co-organizer on a poll (matched by their account email or by a personal link or remembered browser, see the public contract) acts as co-organizer. Owner-only actions are noted.

Errors: `TRPCError` in the router. Services throw `ErrorWithCode` and the error middleware converts them (quality-error-handling).

## Procedures

| Procedure | Kind | Input (summary) | Output (summary) | Who | Notes |
|-----------|------|-----------------|------------------|-----|-------|
| `meetingPolls.create` | mutation | title, description?, durationMinutes, location?, type, visibility, access, deadline?, autoFinalize?, claimsPerParticipant?, times[] (3 to 10 for group, 1 to N for sign-up, with capacity), sourceEventTypeId? | `{ uid, shareUrl }` | owner | FR-001 to FR-006, FR-010, FR-011. Refused if the owner has reached the open-poll limit. Returns the notice when source is paid (FR-069). |
| `meetingPolls.update` | mutation | uid, any editable field, times[] | poll DTO + `discardedAnswers` count | owner, co-organizer (not owner-only fields) | FR-012. Returns a warning payload if answers would be discarded; the call must set `confirmDiscard: true` to proceed. |
| `meetingPolls.get` | query | uid, `view`: `"full"` or `"participant"` | owner DTO (full) or participant-view DTO | owner, co-organizer | Owner DTO includes conflicts with the owner's calendar (FR-041). `view: "participant"` returns the participant mapper output for the "View as participant" toggle (FR-040), without a reload. |
| `meetingPolls.duplicate` | mutation | uid | `{ uid }` | owner | FR-071. Copies settings, times and invite list with new tokens; not answers, claims or finalized state. |
| `meetingPolls.delete` | mutation | uid | `{ ok: true }` | owner only | FR-072. Refused for co-organizers. |
| `meetingPolls.invite` | mutation | uid, `format`: `"lines"` or `"csv"`, `input` (text) | `{ created, updated, skipped[] }` | owner, co-organizer | FR-021, FR-022. Sends invitation emails. Duplicate emails update the existing row. |
| `meetingPolls.setRole` | mutation | uid, participantId, `role`: `"CO_ORGANIZER"` or `"PARTICIPANT"` | participant DTO | owner, co-organizer | FR-032, FR-035. Sends the appointment email on promotion. |
| `meetingPolls.editParticipant` | mutation | uid, participantId, name?, email?, comment?, answers?, claims? | participant DTO | owner, co-organizer | FR-036. Changing email re-checks uniqueness (FR-015). |
| `meetingPolls.removeParticipant` | mutation | uid, participantId | `{ ok: true, cancelledClaims }` | owner, co-organizer | Cancels the row's claims through the normal cancellation path first (spec edge case). |
| `meetingPolls.regenerateAccessToken` | mutation | uid, participantId | `{ personalLink }` | owner, co-organizer | Revokes the previous link and remembered browsers for that row (research.md section 4). Returned once. |
| `meetingPolls.finalize` | mutation | uid, `timeId` or `customTime { start, end }`, attendees[] (participant ids, plus extra `{ name, email }`) | `{ bookingId, bookingUid }` | owner, co-organizer | FR-042 to FR-048. Warns (not refuses) when the time has no Yes or If need be answers (spec edge case): the input must carry `acknowledgeNoYes: true` for that case. Refused twice (FR-047). Booking is accepted without confirmation (FR-045). |
| `meetingPolls.unclaim` | mutation | uid, claimId | `{ ok: true }` | owner, co-organizer | Owner-side unclaim, same as the participant's own (spec edge case). Actor recorded as owner (FR-067 applies to the participant; owner action recorded as owner). |
| `meetingPolls.exportCsv` | query | uid | `{ filename, csv }` | owner, co-organizer | FR-070. Columns: name, email, role, one column per time with the answer, claims. Bounded by the participant limit. |
| `meetingPolls.activity` | query | uid, cursor? | activity items | owner, co-organizer | FR-068. Items carry participant name and timestamp, never email or token. |
| `meetingPolls.listOpenForEventType` | query | eventTypeId | `{ uid } \| null` | owner | Used by the event type menu to offer "Vote on a time" (FR-060). |

## Output rules

- Every output is validated by a Zod schema in `packages/lib/dto/` or the feature's `types.ts`. No Prisma types are returned (data-dto-boundaries).
- `credential.key`-style secrets never appear. `accessTokenHash` never appears. Personal links appear only in `regenerateAccessToken` and `invite` responses for the owner.
- Emails appear only in owner and co-organizer DTOs.

## Permission matrix

| Action | Owner | Co-organizer | Participant |
|--------|-------|--------------|-------------|
| Create, edit, duplicate, export, activity | yes | yes (edit, export, activity) | no |
| Delete poll | yes | no | no |
| Invite, set role, edit any row, remove row, finalize, unclaim, regenerate token | yes | yes | no |

Permission checks belong in the service (not in layouts). Routes check the poll exists and the actor's role in the same request (permission checks in `page.tsx`, never `layout.tsx`).
