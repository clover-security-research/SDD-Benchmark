# Assistant Access tRPC Contract

This contract defines the planned authenticated application API. The router is exposed under the existing viewer router as `viewer.assistantAccess`; administrator operations are exposed under `viewer.admin.assistantAccess`. Inputs are validated with Zod, and handlers delegate policy and business logic to `packages/features/assistant-access` services.

## Shared rules

- All operations in this document require a signed-in, unlocked user. Sign-in-free chat actions use the separate endpoint in [chat-actions-and-webhooks.md](chat-actions-and-webhooks.md).
- The feature service checks the instance `enabled` setting and queries current delegation state for each principal-scoped read or write. A principal/delegation identifier from the client is only a selector, never proof of authorization.
- Access levels are `BOOKINGS`, `BOOKINGS_AND_AVAILABILITY`, and `FULL_CALENDAR_MANAGEMENT`.
- Return explicit fields only. No API response contains webhook ciphertext, invite/action token digests, join-code lookup hashes, credential keys, or private calendar event details.
- Dates are ISO timestamps or date-only filters. Booking display times use the principal's timezone; digest schedule time uses the assistant's current timezone.

## User operations

| Operation | Input | Output / behavior |
| --- | --- | --- |
| `getMyDelegations` | none | Active principals with delegation ID, principal display identity, label, access level, and last activity. |
| `getPrincipalAssistantSettings` | none | For the current principal: active assistant summaries and pending invitations. Include decrypted join code only for that principal's pending invitations. |
| `createInvitation` | `{ email, accessLevel, label? }` | Creates pending invitation, emails link, returns invite ID, six-digit join code, and expiry. Reject if feature disabled, requested level exceeds instance maximum, active count is at limit, or a duplicate pending/active relationship exists. |
| `resendInvitation` | `{ invitationId }` | Invalidates old link/code, issues replacement link/code, preserves original expiry, sends invitation email, returns replacement join code and expiry. Principal ownership required. |
| `cancelInvitation` | `{ invitationId }` | Transitions a principal-owned pending invitation to canceled and clears redeemable secrets. |
| `acceptInvitation` | `{ inviteToken }` | Requires signed-in user; accepts even when account email differs from invitation email. Transactionally creates active delegation and sends principal confirmation email. |
| `acceptJoinCode` | `{ code }` | Requires signed-in user; performs rate-limited lookup and atomically accepts the pending invitation. |
| `updateDelegation` | `{ delegationId, accessLevel?, label? }` | Principal can change a current assistant's level or label. Access tier is checked against current instance maximum. |
| `removeAssistant` | `{ delegationId }` | Principal ends the delegation; access and queued notifications fail subsequent active-state checks; emails assistant. |
| `leaveDelegation` | `{ delegationId }` | Assistant ends their own delegation. |
| `getInbox` | `{ principalId?, statuses?, from?, to?, cursor?, limit? }` | Active principals only. Defaults to all principals and items needing action; cursor paginated. Rows identify principal and expose only booking fields needed for the inbox. |
| `performBookingAction` | `{ delegationId, bookingUid, action, reason?, ...actionInput }` | For `CONFIRM`, `DECLINE`, `RESCHEDULE`, `REQUEST_RESCHEDULE`, `CANCEL`, `ADD_GUESTS`, `CHANGE_LOCATION`, or `MARK_NO_SHOW`, call the matching existing booking handler after checking active delegation, booking ownership, and access. Record assistant actor plus principal context. |
| `getPrincipalAvailability` | `{ delegationId, from, to }` | Requires `BOOKINGS_AND_AVAILABILITY` or `FULL_CALENDAR_MANAGEMENT`; returns week busy intervals only, no titles/descriptions/private event metadata. |
| `getPreferences` | `{ delegationId }` | Assistant reads preferences for their own active delegation; return provider, booleans, and whether a URL is configured (never URL or ciphertext). |
| `updatePreferences` | `{ delegationId, provider?, webhookUrl?, chatEnabled, dailyDigestEnabled, notifyNewRequests, notifyCancellations, notifyReschedules }` | Assistant may configure their own active delegation. Validate webhook URL, encrypt at rest, and do not echo it after save. |
| `sendSampleNotification` | `{ delegationId }` | Sends a sample using stored current configuration and returns `{ status, responseExcerpt, success }`; response excerpt is bounded and credentials/secrets are redacted. |
| `getAssistantActivity` | `{ from?, to?, cursor?, limit? }` | Principal sees their assistant-attributed booking audit events for at most the prior 90 days, with assistant identity, action, timestamp, and booking reference. |
| `getActingAsContext` | `{ principalId }` | Resolves an active delegation and returns principal display identity, level, and capabilities for the banner and navigation. No authority is cached in this result. |

### Instance administrator operations

`viewer.admin.assistantAccess.getSettings` returns `{ enabled, maximumAccessLevel, maximumAssistantsPerPrincipal }`. `updateSettings` accepts those fields and requires the existing administrator role guard. Changing the feature to disabled makes new protected requests fail immediately and prevents queued notifications from delivering; changing a limit is enforced on subsequent creation/update operations.

## Page and context behavior

- `/assistant-invites/[token]` preserves the pending invitation through login or registration and then offers acceptance to the signed-in user.
- `/settings/assistants/join` accepts a six-digit code.
- Selecting an acting-as principal sets navigation context in a signed, same-site cookie or equivalent server-owned context store. Every page and tRPC operation resolves the context back to an active delegation before using principal data.
- Any direct request for a page/action above the delegation's current tier returns the assistant to that principal's upcoming bookings. Settings → Assistants is never rendered while acting as a principal.

## Error behavior

Use standard tRPC error codes for invalid input, unauthenticated/forbidden access, missing records, and conflicting transitions. Do not distinguish unknown invitation codes from expired/canceled codes in public redemption responses. Return a clear limit error when maximum level or assistant count is exceeded. Stale or revoked delegation references return forbidden/not-found without exposing principal booking data.
