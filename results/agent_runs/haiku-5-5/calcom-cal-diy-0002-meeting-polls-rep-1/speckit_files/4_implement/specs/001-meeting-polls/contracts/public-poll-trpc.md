# Contract: Public and Participant Poll Procedures

**Router**: `packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts` (no login required; `publicProcedure`).
**Page**: `apps/web/app/poll/[pollUid]/page.tsx`, which calls these procedures.
**Scope**: The public poll API for v1 (spec Assumptions). API v2 endpoints are out of scope, so no `apps/api/v2` change.

## Actor resolution

Every procedure takes `pollUid`. The server resolves the actor from, in order:

1. A signed-in session whose account email matches a participant row (role from that row). Signed-in users answer with their account email (FR-019).
2. The remembered-browser cookie (`httpOnly`, path `/poll/<pollUid>`), validated by hash.
3. A `t` token in the request (personal link, first visit only). The server sets the cookie and the page strips `t` from the URL.
4. Otherwise: anonymous visitor.

An unknown or revoked token behaves as anonymous and never reveals that the row exists.

## Procedures

| Procedure | Kind | Input (summary) | Output (summary) | Actor | Notes |
|-----------|------|-----------------|------------------|-------|-------|
| `meetingPolls.public.get` | query | pollUid | viewer DTO for the resolved role | any | Role decides the mapper (research.md section 8). Anonymous visitors get times and totals only when visibility is HIDDEN. Returns `unavailable` when the feature is off (FR-063) or the poll is missing. Polls not listed anywhere (FR-005). |
| `meetingPolls.public.saveAnswers` | mutation | pollUid, name, email, comment?, answers[] (one per time) | `{ participantId, personalLinkSent }` | any; invited-only enforced | FR-013 to FR-018, FR-020. Upserts by lowercased email (FR-015). Refused after deadline or when not OPEN (FR-009, FR-056). Refused with the exact invited-only message (FR-018). Sets the remembered-browser cookie (FR-016). Sends the personal-link email only on a first answer without an invite (spec Assumptions). Refused when the participant limit is reached for a new row (FR-064); existing rows still update. |
| `meetingPolls.public.editOwnAnswers` | mutation | pollUid, answers[], comment? | `{ ok: true }` | participant (own row only) | FR-017, FR-036. Same rules as `saveAnswers`; email is fixed to the row. |
| `meetingPolls.public.calendarCheck` | query-like mutation | pollUid, `calendarUrl` (not stored) | `{ result: "ok", times: [{ timeId, prefill: "YES" \| "NO" }] } \| { result: "unreadable", preview: string (max 300 chars) }` | any when the admin switch is on | FR-024 to FR-031. Refused when `meeting-polls-calendar-check` is off (FR-031). Fetch limits: 10 s, 5 MB, redirects followed (research.md section 7). Pre-fill only, nothing saved (FR-025). The URL is never logged. Signed-in users may pass `useConnectedCalendars: true` instead (FR-030). |
| `meetingPolls.public.claim` | mutation | pollUid, timeId | `{ claimId, bookingUid, startTime, endTime }` | any with a row (claims need a participant row; the row is created with name and email in the same call) | FR-050 to FR-053, FR-055. Reserve-then-confirm (research.md section 5). Refused when full (FR-051) or over the per-person limit (FR-052) with a specific error code. Sends the normal confirmation email (FR-050). |
| `meetingPolls.public.unclaim` | mutation | pollUid, claimId | `{ ok: true }` | participant (own claim only) | FR-054, FR-067. Cancels through the normal cancellation path, which frees the place. |

## Errors (stable codes)

Codes are returned as `TRPCError` `code` plus a `cause` with a stable `reason` string, so the UI can show specific messages without parsing text.

| `reason` | When | TRPC code |
|----------|------|-----------|
| `FEATURE_DISABLED` | Admin turned the feature off | `NOT_FOUND` |
| `POLL_NOT_FOUND` | Unknown uid, or a revoked token | `NOT_FOUND` |
| `POLL_CLOSED` | Deadline passed, finalized, or closed | `FORBIDDEN` |
| `INVITED_ONLY` | Email not on the invite list | `FORBIDDEN` |
| `ANSWERS_INCOMPLETE` | A time has no answer | `BAD_REQUEST` |
| `PARTICIPANT_LIMIT` | New row refused at the instance limit | `FORBIDDEN` |
| `SLOT_FULL` | Claim refused: no places left | `CONFLICT` |
| `CLAIM_LIMIT` | Claim refused: per-person limit reached | `CONFLICT` |
| `CALENDAR_CHECK_DISABLED` | Admin switch off | `FORBIDDEN` |
| `CALENDAR_UNREADABLE` | Returned as data, not an error (see `calendarCheck` output) | n/a |

## Output rules

- Participant-facing DTOs never include other participants' emails or names in HIDDEN polls (FR-038), and never include other participants' emails in ANONYMOUS polls (FR-039). Verified by a test that asserts on the serialized response for every participant-facing procedure (SC-007).
- No owner calendar data in any participant-facing DTO (FR-041, SC-010).
- Times are returned as UTC instants; the client renders them in the browser time zone (spec edge cases).
- `calendarUrl` is never echoed back in any response or error.
