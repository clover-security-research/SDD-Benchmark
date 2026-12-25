# Contract: tRPC Procedures

**Feature**: `001-assistant-access`

New routers in `packages/trpc/server/routers/viewer/assistantAccess/` (mounted as
`viewer.assistantAccess`) and `packages/trpc/server/routers/viewer/admin/assistantAccess/` (mounted as
`viewer.admin.assistantAccess`). Each procedure has a `.schema.ts` (Zod input) and a `.handler.ts`
that calls a service obtained from the feature's DI container. Handlers hold no business logic.

Conventions for every procedure below:

- The caller's identity comes only from the session. No procedure accepts a principal id or assistant id that widens what the caller can reach: ids in inputs are always checked against the caller's own delegations.
- Every procedure first checks the `assistant-access` flag (uncached). When off: `NOT_FOUND`.
- Errors from services are `ErrorWithCode` and are converted by the existing middleware.
- "Not found" is returned both when something does not exist and when the caller may not see it.
- Return types are the DTOs in [data-model.md](../data-model.md).

## Principal: Settings → Assistants

| Procedure | Type | Input | Returns | Rules |
|-----------|------|-------|---------|-------|
| `principal.list` | query | none | `{ assistants: AssistantDelegationForPrincipalDto[], invitations: AssistantInvitationForPrincipalDto[], limits: { max, used, maxLevel } }` | Own rows only. FR-022. |
| `principal.invite` | mutation | `{ email, level, label? }` | invitation DTO, or `{ duplicateInvitationId }` | Level ≤ instance maximum. Count below limit. Duplicate pending address offers a resend. Sends the invitation email. FR-010, FR-021. |
| `principal.resendInvitation` | mutation | `{ invitationId }` | invitation DTO | New link and code, 14 days restart. At most 3 per day per invitation and 20 invitation emails per day per principal. FR-019. |
| `principal.cancelInvitation` | mutation | `{ invitationId }` | `{ ok }` | FR-019. |
| `principal.update` | mutation | `{ delegationId, level?, label? }` | assistant DTO | Level ≤ instance maximum. FR-023. |
| `principal.remove` | mutation | `{ delegationId }` | `{ ok }` | Ends the delegation, emails the assistant. FR-023, FR-025, FR-026. |
| `principal.activity` | query | `{ cursor?, limit ≤ 50, assistantDelegationId? }` | `{ items: AssistantActivityEntryDto[], nextCursor }` | Last 90 days. FR-061. |

## Joining

| Procedure | Type | Input | Returns | Rules |
|-----------|------|-------|---------|-------|
| `join.previewByToken` | query | `{ token }` | `AssistantInvitationPreviewDto` | Changes nothing. Any invalid state gives the same `NOT_FOUND`. FR-015. |
| `join.acceptByToken` | mutation | `{ token }` | `{ delegationId }` | Caller must not be the principal or already an active assistant of the principal (distinct message for these two, the invitation stays pending). Single use. Emails the principal. FR-012, FR-016, FR-020. |
| `join.previewByCode` | mutation | `{ principal: emailOrUsername, code }` | `AssistantInvitationPreviewDto` | A mutation because a wrong attempt is recorded. Limits: 5 per invitation, 10 failures per account per hour. One generic failure message. FR-014, FR-017. |
| `join.acceptByCode` | mutation | `{ principal, code }` | `{ delegationId }` | Same checks and limits as the preview, then the same acceptance as by token. |

## Assistant: People I assist, preferences

| Procedure | Type | Input | Returns | Rules |
|-----------|------|-------|---------|-------|
| `context` | query | none | `{ hasInbox, principals: { delegationId, name, avatar, effectiveLevel }[], acting: ActingContextDto \| null }` | Drives the navigation entry, the Act as menu and the banner. FR-028, FR-035. |
| `assistant.list` | query | none | `AssistantDelegationForAssistantDto[]` | FR-024. |
| `assistant.leave` | mutation | `{ delegationId }` | `{ ok }` | Emails the principal. FR-024, FR-026. |
| `assistant.updateNotificationPreferences` | mutation | `{ delegationId, chatProduct?, chatUrl?: string \| null, digestEnabled?, notifyOnRequest?, notifyOnCancel?, notifyOnReschedule? }` | assistant DTO | The address is checked against [chat-delivery.md](./chat-delivery.md) before saving. A refusal names the reason, never the resolved address. FR-043, FR-045. |
| `assistant.sendSampleMessage` | mutation | `{ delegationId }` | `{ delivered, statusCode?, responseText?, blockedReason? }` | Uses the saved address. No booking data. `responseText` is at most 2,000 characters and is rendered as text. At most 5 per user per 10 minutes, counted in the database. FR-047. |

## Acting as

| Procedure | Type | Input | Returns | Rules |
|-----------|------|-------|---------|-------|
| `acting.start` | mutation | `{ delegationId }` | `ActingContextDto` | Runs the full resolution of [acting-as-policy.md](./acting-as-policy.md) §1, refuses impersonated sessions, sets the cookie, records `ACTING_STARTED`. FR-035, FR-039. |
| `acting.stop` | mutation | none | `{ ok }` | Clears the cookie, records `ACTING_STOPPED`. |
| `acting.updateTravelSchedules` | mutation | `{ travelSchedules }` | `{ ok }` | Only callable in acting-as mode at `AVAILABILITY` or above. Subject is the principal. FR-003. |

## Assistant Inbox

All inbox procedures run as the assistant. Each one that names a booking calls
`AssistantBookingAccessService.resolve` first, checks the action against the effective level for that
principal, then runs the existing booking operation with the principal as subject and a
`BookingActor` with route `INBOX`.

| Procedure | Type | Input | Returns | Rules |
|-----------|------|-------|---------|-------|
| `inbox.list` | query | `{ principalDelegationIds?: string[], status: "needs_action" \| "today" \| "upcoming" \| "cancelled", dateRange?, cursor?, limit ≤ 50 }` | `{ items: AssistantInboxItemDto[], nextCursor }` | One query over `Booking.userId IN (caller's current principals)`. Requested ids outside the caller's delegations are ignored. Default filter "needs action". Cancellations cover 7 days. FR-029, FR-030. |
| `inbox.get` | query | `{ bookingUid }` | booking detail DTO | FR-032. |
| `inbox.history` | query | `{ bookingUid }` | audit entries | |
| `inbox.confirm` | mutation | `{ bookingUid }` | `{ status }` | When the request was already decided: `{ alreadyHandled: { status, byName } }`. |
| `inbox.decline` | mutation | `{ bookingUid, reason }` | `{ status }` | |
| `inbox.requestReschedule` | mutation | `{ bookingUid, reason? }` | `{ ok }` | |
| `inbox.cancel` | mutation | `{ bookingUid, reason }` | `{ ok }` | |
| `inbox.addGuests` | mutation | `{ bookingUid, guests: email[] }` | `{ ok }` | |
| `inbox.editLocation` | mutation | `{ bookingUid, newLocation }` | `{ ok }` | |
| `inbox.markNoShow` | mutation | `{ bookingUid, attendees?, noShowHost? }` | `{ ok }` | |
| `inbox.principalCalendar` | query | `{ delegationId, weekStart }` | `AssistantBusySlotDto[]` | Available at every level. External busy time has no details. FR-034, FR-041. |

Reschedule from the inbox opens the existing `/reschedule/{uid}` flow. The booking request it submits
is attributed to the assistant when the signed-in user has an active delegation from the booking's
organizer.

## Instance admin

`authedAdminProcedure` only (role `ADMIN`). Refused in acting-as mode.

| Procedure | Type | Input | Returns | Rules |
|-----------|------|-------|---------|-------|
| `admin.assistantAccess.get` | query | none | `AssistantAccessSettingsDto & { enabled }` | |
| `admin.assistantAccess.update` | mutation | `{ maxLevel?, maxAssistantsPerPrincipal?, approvedChatHosts? }` | settings DTO | Host entries validated as in the data model. FR-065. |
| `admin.assistantAccess.metrics` | query | `{ from, to }` | weekly delegations created, link versus code share, inbox actions per assistant per day, share confirmed from chat, median request-to-confirmation time | FR-068. |

The on/off switch uses the existing `viewer.admin.toggleFeatureFlag` with slug `assistant-access`.

## Changes to existing procedures

No input or output of an existing procedure changes shape. Internally, these handlers gain an
optional `actor` argument used for attribution: `bookings.confirm`, `bookings.requestReschedule`,
`bookings.editLocation`, `bookings.addGuests`, `loggedInViewer.markNoShow`. API v2 and the existing
link routes call them without it and behave as before.
