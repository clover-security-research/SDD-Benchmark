# Contract: Owner-side tRPC procedures

**Router**: `packages/trpc/server/routers/viewer/meetingPolls/_router.ts` (authenticated, `authedProcedure`)
**Service**: `packages/features/meeting-polls/services/*` (no Prisma here; handlers are thin)
**Errors**: Routers throw `TRPCError`. Services throw `ErrorWithCode`, converted by `errorConversionMiddleware`.

Caller must be the owner, or a co-organizer for procedures marked **(owner or co-org)**. Procedures marked **(owner)** are refused to co-organizers (FR-037).

All inputs are Zod-validated. Outputs are typed DTOs from the **owner** mapper. Outputs never include `tokenHash`, `cookieTokenHash`, or any raw token. Personal links are returned only in the outgoing emails and in the create response's shareable `/poll/<id>` URL, which contains no secret.

## Procedures

| Procedure | Kind | Caller | Input (summary) | Output (summary) | Requirements |
|---|---|---|---|---|---|
| `meetingPolls.create` | mutation | signed-in user | `title`, `description?`, `durationMinutes`, `location?`, `type`, `times[1..100]` (`start`,`end`), `visibility?`, `access?`, `maxPeoplePerTime?`, `maxClaimsPerParticipant?`, `deadline?`, `autoFinalize?`, `sourceEventTypeId?` | `{ id, url: "/poll/<id>", priceNotice: boolean }` | FR-001..004, FR-010, FR-013, FR-014, FR-068, FR-069 |
| `meetingPolls.list` | query | signed-in user | `status?`, `cursor?` | Owner's polls only | FR-009 |
| `meetingPolls.get` | query | owner or co-org | `pollId` | Full owner DTO (rows with full names, emails, answers, comments, conflicts, activity) | FR-058, FR-060, FR-072 |
| `meetingPolls.update` | mutation | owner or co-org | `pollId`, partial settings, `times?` | Updated owner DTO | FR-005; OPEN only |
| `meetingPolls.delete` | mutation | **(owner)** | `pollId` | `{ ok: true }`. Booking kept. | FR-006, FR-037 |
| `meetingPolls.duplicate` | mutation | owner | `pollId` | `{ id, url }`. Copies settings, times, invite list only. | FR-007 |
| `meetingPolls.exportCsv` | query | owner or co-org | `pollId` | CSV text: one column per time, one row per participant | FR-008 |
| `meetingPolls.invite` | mutation | owner or co-org | `pollId`, `text` (one email per line, or `name,email` CSV) | `{ added, alreadyInvited, rejected[] }` | FR-016..018, FR-069 |
| `meetingPolls.setRole` | mutation | owner or co-org | `pollId`, `participantId`, `role` (`CO_ORGANIZER` or `PARTICIPANT`) | Updated row DTO | FR-036, FR-037 |
| `meetingPolls.editParticipant` | mutation | owner or co-org | `pollId`, `participantId`, `name?`, `email?`, `answers?`, `comment?` | Updated row DTO. Answer changes notify the row's email. | FR-038, FR-026 |
| `meetingPolls.finalize` | mutation | owner or co-org | `pollId`, `timeId` or `startTime` (time not proposed), `attendeeParticipantIds[]` | `{ bookingId, bookingUid }` | FR-039..045, FR-065, FR-071 |
| `meetingPolls.previewAsParticipant` | query | owner or co-org | `pollId` | Participant DTO (same as `publicViewer.meetingPolls.get` for a visitor). Used for the in-panel toggle without reload. | FR-059 |
| `meetingPolls.unclaimAsOwner` | mutation | owner or co-org | `pollId`, `timeId`, `participantId` | `{ ok: true }`. Cancels the booking; frees the place. Succeeds if the booking was already cancelled externally. | Spec edge case line 179, FR-050 |

## Errors (owner side)

| Condition | Code | Message (i18n key in `common.json`) |
|---|---|---|
| Not owner or co-organizer | `FORBIDDEN` | `meeting_polls_not_allowed` |
| Poll not OPEN for write | `BAD_REQUEST` | `meeting_poll_not_open` |
| Second finalize | `CONFLICT` | `meeting_poll_already_finalized` |
| Time in the past | `BAD_REQUEST` | `meeting_poll_time_in_past` |
| Open-poll cap reached (FR-069) | `BAD_REQUEST` | `meeting_poll_open_limit_reached` |
| Participant cap reached (FR-069) | `BAD_REQUEST` | `meeting_poll_participant_limit_reached` |
| Feature off (FR-067) | `NOT_FOUND` | `meeting_poll_unavailable` ("This poll is no longer available") |
| Invite text unparseable | `BAD_REQUEST` | `meeting_poll_invite_unparseable` |

## Compatibility

Additive only. No existing tRPC procedure changes. No public API v2 endpoints (FR-070, `api-no-breaking-changes`).
