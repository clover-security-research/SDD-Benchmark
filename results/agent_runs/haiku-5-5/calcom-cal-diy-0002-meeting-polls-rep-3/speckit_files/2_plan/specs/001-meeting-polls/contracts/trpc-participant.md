# Contract: Participant-side procedures

**Router**: `packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts` (`publicProcedure`, rate-limited)
**Identity**: `pollId` (URL) plus either the personal token (`t` query param, hashed on the server) or the remembered-browser cookie `mp_<pollId>`. Signed-in users may also be identified by session; their account email is used for their row (FR-024).

Participant DTOs are built by the **participant** or **visitor** mapper from an allowlist (research R-6). Conflict data is never present.

## Identity resolution

| Caller | Resolved role | Rows returned |
|---|---|---|
| Valid personal token or cookie for a row with `role = CO_ORGANIZER` | `coOrganizer` | Owner-side DTO. This procedure does not return it: the client uses `meetingPolls.get` from the owner router. |
| Valid personal token or cookie for a `PARTICIPANT` row | `participant` | Own row, plus per-time totals (Hidden) or all rows with names (Everyone) or `Participant 1…n` (Anonymous) (FR-056, FR-057) |
| No token, no cookie, or invited-only address not on list | `visitor` | Times and per-time totals; Everyone-mode names; no emails ever (FR-055) |

## Procedures

| Procedure | Kind | Input (summary) | Output (summary) | Requirements |
|---|---|---|---|---|
| `publicViewer.meetingPolls.get` | query | `pollId`, `token?` | Participant or visitor DTO: poll details, times with totals, own row (if any), `canEditSelf`, `status`, `deadline`, booked time when FINALIZED, comments per visibility | FR-023, FR-055..058, FR-061, FR-043 |
| `publicViewer.meetingPolls.saveAnswers` | mutation | `pollId`, `token?`, `name`, `email`, `answers[{timeId, value}]`, `comment?`; sign-up: `claimTimeIds?` | `{ participantId, isNewRow, rememberedBrowser: true }`. Sets cookie. Sends personal link (new rows) or change notice (existing rows). | FR-020..026, FR-021 (case-insensitive), FR-019 (invited-only refusal text), FR-015 (deadline) |
| `publicViewer.meetingPolls.updateSelf` | mutation | `pollId`, `token?`, `name?`, `email?`, `answers?`, `comment?` | Own row DTO | FR-023 |
| `publicViewer.meetingPolls.claim` | mutation | `pollId`, `token?`, `timeId` | `{ bookingUid, rowDto }` on success. Refuses with `Full` or limit reached. | FR-046..049, FR-047 (confirmation shows booking), FR-048 (conditional update) |
| `publicViewer.meetingPolls.unclaim` | mutation | `pollId`, `token?`, `timeId` | `{ ok: true }` | FR-050, edge case line 179 |
| `publicViewer.meetingPolls.calendarCheck` | mutation | `pollId`, `token?`, `url` (or `connected: true` for signed-in users) | `{ prefill: [{timeId, value}] }` or `{ error: "COULD_NOT_READ", preview: string (≤300 chars) }`. **URL is not stored and not echoed back.** | FR-027..035, FR-029, FR-032, FR-034 |
| `publicViewer.meetingPolls.addComment` | mutation | `pollId`, `token?`, `comment` | Updated comments per visibility | FR-025 |

## Rate limits

Use `checkRateLimitAndThrowError` (`packages/lib/rateLimit.ts`) with a per-IP identifier and a per-poll identifier, for `saveAnswers`, `claim`, and `calendarCheck`. `calendarCheck` uses a stricter bucket because it makes outbound requests.

## Errors (participant side)

| Condition | Code | User-facing text |
|---|---|---|
| Poll not found, or feature off | `NOT_FOUND` | "This poll is no longer available" (FR-067) |
| Deadline passed or poll finalized/closed | `BAD_REQUEST` | `meeting_poll_closed` |
| Invited-only and address not invited | `FORBIDDEN` | "This poll is for invited people. Use the link from your invitation, or ask the organizer." (FR-019) |
| Sign-up time Full | `CONFLICT` | `meeting_poll_time_full` |
| Claim limit reached | `CONFLICT` | `meeting_poll_claim_limit_reached` |
| Calendar not readable | `UNPROCESSABLE_CONTENT` (mapped) | "We couldn't read this as a calendar" + preview (FR-032) |
| Calendar check disabled by admin | `NOT_FOUND` | Option not offered (FR-035); if called anyway, refused |
| Calendar fetch timeout or size | `UNPROCESSABLE_CONTENT` (mapped) | "This calendar could not be read" (FR-031) |
| Address scheme not http/https, or blocked address class (research R-5) | `BAD_REQUEST` | "Only web calendar links (http or https) can be used" |

## Sign-up specifics

- `claim` never runs the owner's availability check (FR-051). It goes through the booking path with `skipAvailabilityCheck` and `forceAccepted` (research R-4).
- Claims after the deadline are refused (edge case line 178).

## Compatibility

New procedures only. Not exposed on API v2 (FR-070).
