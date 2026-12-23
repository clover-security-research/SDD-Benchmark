# Assistant Access Interface Contracts

This feature is a web application with authenticated tRPC procedures and outbound chat messages. Procedure names below are proposed names; implementation should follow the repository's existing Zod input schemas and viewer-router conventions. Every authenticated procedure derives the actor from the session and validates current instance settings and delegation state on the server.

## Authenticated tRPC surface

| Operation | Caller | Contract |
|---|---|---|
| `assistantAccess.listForAssistant` | Signed-in user | Returns only that user's active delegations and each principal's display identity, access level, and label. |
| `assistantAccess.listForPrincipal` | Signed-in principal | Returns that principal's active assistants and pending invitations, including the pending code and link decrypted for that principal only. Never returns token hashes or encrypted values. |
| `assistantAccess.invite` | Signed-in principal | Input: invited email, access level, optional label. Rejects disabled feature, level above instance maximum, duplicate active relationship, and full active-plus-pending capacity. Returns pending status, expiry, and six-digit code. |
| `assistantAccess.resendInvitation` / `cancelInvitation` | Owning principal | Resend rotates link and code secrets and restarts expiry. Cancel invalidates both secrets immediately. |
| `assistantAccess.acceptInvitation` | Signed-in user | Input: invitation token or join code. Uses the accepting account regardless of email equality. Rejects disabled feature, invalid/used/expired/cancelled secret, cap overflow, and active duplicate. |
| `assistantAccess.updateDelegation` / `removeDelegation` | Owning principal | Updates level/label within current instance maximum or ends the relationship immediately. |
| `assistantAccess.leaveDelegation` | Active assistant | Ends only the caller's selected delegation. |
| `assistantAccess.getInbox` | Active assistant | Input: principal IDs, statuses, date range, cursor/page size. Returns principal identity, permitted booking summary, status, and available actions; default filter selects all active principals and items needing action. |
| `assistantAccess.performBookingAction` | Active assistant | Input: delegation, booking UID, supported action and action-specific fields. Server reloads relationship and booking, checks action permission, and invokes the existing booking flow with assistant/principal attribution. |
| `assistantAccess.getPrincipalAvailability` | Active assistant | Input: delegation and date range. Returns busy/free intervals only; no private event titles, descriptions, or attendees. |
| `assistantAccess.getPreferences` / `updatePreferences` | Active assistant | Reads or updates chat destination, digest switch, and request/cancellation/reschedule subscriptions for one active delegation. Secret destination data is write-only or masked. |
| `assistantAccess.sendSampleNotification` | Active assistant | Sends a sample to the caller's configured destination and returns HTTP status plus a bounded/redacted response excerpt. |
| `assistantAccess.getActivity` | Owning principal | Returns assistant-attributed booking actions for the preceding 90 days, newest first, with pagination. |
| `admin.assistantAccess.getSettings` / `updateSettings` | Instance administrator | Reads or updates instance enablement, maximum access level, and maximum assistants per principal. |

All procedure inputs use Zod validation. Use explicit Prisma `select` projections and page-size bounds. A hidden navigation item does not grant or deny access; procedure authorization is authoritative.

## Invitation and acceptance

- Invitation email contains a high-entropy one-time link token and a six-digit join code. Hashes are used for validation and encrypted copies allow the owning principal to retrieve pending invitation details. Resend invalidates prior values.
- Opening an invitation may route through sign-in/sign-up, then return to the signed-in acceptance flow. Acceptance does not require account email to match the invited email.
- Join-code attempts are rate-limited. A code cannot be used after expiry, cancellation, or acceptance.
- Successful acceptance atomically marks the invitation accepted, creates one active delegation, and emits the principal notification.

## Booking audit and actor attribution

Booking actions continue through existing booking services. Audit records use the assistant as actor and include structured assistant, principal, and delegation context. Attendee emails and history identify the assistant acting on behalf of the principal. Access checks are repeated when an action is submitted, irrespective of UI state.

## Chat message contract

Each subscribed event produces a provider-adapted message containing:

- Principal display name and event type.
- Booking start time formatted in the principal's time zone.
- Attendee details permitted by the existing booking notification policy.
- Only booking question responses explicitly marked safe for notifications.
- For pending confirmation: one-use Accept and Decline URLs that do not require sign-in.
- Existing reschedule/cancellation URLs when applicable.

The generic adapter sends a JSON payload with equivalent fields and action URLs. Provider-specific formatting is an adapter concern; booking state and token validation remain owned by Cal.diy. A failed chat send does not roll back or block the booking operation. Sample-send responses must not return credentials, full destination URLs, or unbounded bodies.

## Unsigned chat action URL

`GET /api/assistant-access/chat-action?token={opaque-token}` displays a confirmation page only and does not mutate booking state. A user confirmation submits the action. The server hashes and consumes the token atomically, validates expiry and current delegation state, and then calls the existing booking confirmation/decline service. This prevents link-preview bots from performing the action merely by fetching a URL.

Tokens are scoped to one booking, one delegation, and one action. They are single-use and expire. The destination message must not expose raw tokens in application logs or analytics. Replayed, expired, already-used, revoked-delegation, or stale-booking actions return a non-mutating expired/unavailable response.

## Outbound destination behavior

Only HTTP(S) destinations are supported. For self-hosted instances, private/internal destinations are allowed by the product requirement; cloud metadata destinations remain blocked. DNS is checked at send time and every redirect target is validated under the same policy, with a bounded redirect count, timeout, and response size. Redirect support is required for self-hosted chat endpoints. The maximum values should be shared constants and covered by provider adapter tests.

The daily digest uses assistant-local 07:00 and contains only updates covered by that assistant's active per-principal subscriptions. Delivery is idempotent by assistant and local calendar date.
