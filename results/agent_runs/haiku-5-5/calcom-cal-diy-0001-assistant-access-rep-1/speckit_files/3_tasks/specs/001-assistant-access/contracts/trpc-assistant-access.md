# Contract: Assistant Access tRPC procedures

**Scope**: Logged-in web app only. Routers live in `packages/trpc/server/routers/loggedInViewer/`, one folder per group, each with `_router.ts`, `<name>.handler.ts`, `<name>.schema.ts`. Errors: `ErrorWithCode` in the domain service; the tRPC `errorConversionMiddleware` maps them. Handlers return DTOs, never Prisma rows. No procedure returns a chat webhook URL in full.

All procedures are no-ops or refuse with `FORBIDDEN` when the `assistant-access` flag is off (FR-055), except `delegations.listMine`, which returns an empty list so the UI can hide itself.

## Shared types (DTO, string unions)

```ts
type AssistantAccessLevel = "BOOKINGS" | "BOOKINGS_AND_AVAILABILITY" | "FULL";
type DelegationStatus = "PENDING" | "ACTIVE" | "REVOKED" | "LEFT" | "EXPIRED";
type ChatChannelType = "SLACK" | "GOOGLE_CHAT" | "MICROSOFT_TEAMS" | "MATTERMOST" | "ROCKET_CHAT" | "ZULIP" | "GENERIC_JSON";
```

## Principal side: `viewer.assistants.*`

| Procedure | Input | Output | Rules |
|-----------|-------|--------|-------|
| `list` | none | `{ active: AssistantRowDto[]; pending: InvitationRowDto[] }` | Active row: name, avatar, label, level, `assistantSince`, `lastActivityAt`. Pending row: invite email, level, `joinCode`, `expiresAt`. (FR-034) |
| `invite` | `{ email: string; accessLevel: AssistantAccessLevel; label?: string }` | `{ delegationId; joinCode; expiresAt }` | FR-001, FR-010, FR-011, FR-018. Sends invitation email (FR-051). Refuses self-invite, active duplicate, second pending for same address, limit reached. |
| `resend` | `{ delegationId }` | `{ joinCode; expiresAt }` | New code, new token hash, 14-day window restarts (FR-008). |
| `cancel` | `{ delegationId }` | `{ ok: true }` | Pending → `REVOKED` (FR-008). |
| `updateLevel` | `{ delegationId; accessLevel }` | `{ ok: true }` | Active only. ≤ instance max (FR-017). Takes effect on next action. |
| `updateLabel` | `{ delegationId; label: string \| null }` | `{ ok: true }` | FR-035. |
| `remove` | `{ delegationId }` | `{ ok: true }` | Active → `REVOKED`, `endedBy = principal`. Emails the assistant (FR-036). Ends any acting-as session on next request. |
| `activity` | `{ cursor?: string }` | `{ items: ActivityItemDto[]; nextCursor }` | Last 90 days; each item has action, time, assistant name (FR-053). Refuses when `actingAsUserId` is set (FR-029). |

## Assistant side: `viewer.assistantJoin.*`

| Procedure | Input | Output | Rules |
|-----------|-------|--------|-------|
| `previewLink` | `{ token: string }` | `{ principalName; accessLevel; expiresAt } \| { state: "EXPIRED" \| "CANCELLED" \| "ALREADY_ACCEPTED" \| "NOT_FOUND" }` | Token hash lookup (R6). Works signed out so the page can explain before sign-in. |
| `acceptLink` | `{ token: string; notify?: { chatChannelType?; chatWebhookUrl?; digestEnabled; notifyNewRequest; notifyCancellation; notifyReschedule } }` | `{ delegationId; principalName }` | Signed-in only (FR-003). Accepts regardless of address match (spec edge case). Sets `ACTIVE`, clears token hash, emails principal (FR-009). Notification prefs are set here (FR-012). |
| `joinWithCode` | `{ code: string /* 6 digits */ }` | `{ delegationId; principalName }` | Signed-in only (FR-005). Rate-limited: 5 failures per user per 15 minutes, then 15-minute cooling-off (FR-006, SC-009). Rejects expired, cancelled, accepted with the same message the link gets (US2 scenario 3). |
| `leave` | `{ delegationId }` | `{ ok: true }` | Active → `LEFT`, `endedBy = assistant`. Emails principal (FR-037). |
| `listMine` | none | `{ principals: PrincipalRowDto[] }` | Active delegations for the caller where caller is assistant: principal name, avatar, level, `actingAs` available, digest and notification prefs. Feeds "People I assist" (FR-037) and the Act as menu (FR-026). |
| `updatePrefs` | `{ delegationId; digestEnabled?; notifyNewRequest?; notifyCancellation?; notifyReschedule? }` | `{ ok: true }` | FR-012, FR-039. |

## Chat channel: `viewer.assistantChannel.*`

| Procedure | Input | Output | Rules |
|-----------|-------|--------|-------|
| `set` | `{ delegationId; chatChannelType; webhookUrl }` | `{ chatWebhookUrlMasked }` | Caller must be the assistant of an `ACTIVE` delegation. URL must be `http(s)`. Encrypted at rest (FR-041). Returns masked value only. |
| `clear` | `{ delegationId }` | `{ ok: true }` | Removes channel; `chatLastStatus*` cleared. |
| `sendSample` | `{ delegationId }` | `{ statusCode: number \| null; responseBody: string; ok: boolean; error?: string }` | Synchronous (FR-044). Shows HTTP status and response body. A 2xx with an error-looking body is `ok: false` with the body shown (spec edge case). Does not retry. |

## Inbox: `viewer.assistantInbox.*`

| Procedure | Input | Output | Rules |
|-----------|-------|--------|-------|
| `list` | `{ principalIds?: number[]; status?: "NEEDS_ACTION" \| "ALL" \| "UPCOMING" \| "CANCELLED"; dateFrom?; dateTo?; cursor? }` | `{ rows: InboxRowDto[]; nextCursor }` | Default: all principals, `NEEDS_ACTION` (FR-021). Only principals with `ACTIVE` delegation (FR-024). Each row: principal name and avatar, booking summary, `allowedActions` for that row's level (FR-022). Bulk-batched: one query per data type across all principals (SC-003). |
| `action` | `{ bookingUid: string; principalId: number; action: "CONFIRM" \| "DECLINE" \| "RESCHEDULE" \| "CANCEL" \| "MARK_NO_SHOW" \| "ADD_GUESTS" \| "CHANGE_LOCATION" \| "REQUEST_RESCHEDULE"; payload? }` | `{ status: "DONE" \| "ALREADY_HANDLED" }` | Level re-checked server-side on every call, so a lowered level refuses (spec edge case). `ALREADY_HANDLED` when the booking is no longer pending (spec US4 scenario 4). Audit row names the assistant (FR-052). Attendee email names both (FR-023). |
| `calendar` | `{ principalId: number; weekStart: string /* ISO date */ }` | `{ busy: { start: string; end: string }[]; timezone: string }` | Busy/free only (FR-025, SC-006). Level: `BOOKINGS` and above. |

Level-to-action mapping (single source, `packages/features/assistant-access/constants.ts`):

| Action | BOOKINGS | BOOKINGS_AND_AVAILABILITY | FULL |
|--------|:-:|:-:|:-:|
| View bookings, confirm, decline, reschedule, cancel, request reschedule, add guests, change location, mark no-show (FR-014) | ✓ | ✓ | ✓ |
| Edit schedules, date overrides, holidays, travel schedules, out-of-office (FR-015) | | ✓ | ✓ |
| Create, edit, hide, reorder event types; choose conflict calendars (FR-016) | | | ✓ |

## Acting-as: `viewer.actAs.*`

| Procedure | Input | Output | Rules |
|-----------|-------|--------|-------|
| `start` | `{ principalId: number }` | `{ principalName; accessLevel }` | Caller must have an `ACTIVE` delegation to the principal (FR-033). Sets `actingAsUserId` in the session (R3). |
| `stop` | none | `{ ok: true }` | Clears the claim; returns to own account without sign-out (FR-031). |

Server behaviour while the claim is set:

- Every request resolves `AssistantAccessGuard(caller, principal)`. If it fails, the claim is dropped and the response indicates `actingAs: null` so the client returns to the caller's own account (FR-036, SC-004).
- Page access outside the level redirects to the principal's `/bookings/upcoming` (FR-028). Navigation hides those pages (FR-028).
- Settings → Assistants is hidden and its procedures refuse (FR-029).
- Writes are audited as the assistant, on behalf of the principal (FR-032, FR-052).
