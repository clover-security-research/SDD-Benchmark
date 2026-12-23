# Assistant Access API Contract

This feature is exposed through authenticated tRPC procedures following the existing `*.schema.ts`, `*.handler.ts`, and `_router.tsx` patterns. Exact procedure names may follow local router naming, but the inputs and behavior below are required. All queries use the signed-in user's identity; clients cannot choose an arbitrary actor identity.

## Common behavior

- If instance Assistant Access is disabled, invitation, joining, acting-as, inbox, calendar, and notification procedures deny access and no new grant or delivery is created. Instance-admin settings procedures remain available so an administrator can re-enable the feature or update its limits.
- Every principal-owned operation checks the signed-in identity is the principal.
- Every assistant operation resolves the active delegation server-side and checks its current access level. A principal ID supplied by the caller is only a selector, never proof of authorization.
- Return only fields needed by the caller. Never return encrypted destination values, invitation token hashes, action token hashes, or credential material.
- Invalid, expired, canceled, and rotated invitation values return a generic invalid/unavailable result and do not reveal another user's details.

## Authenticated procedures

| Operation | Input | Result and effects |
|---|---|---|
| `settings.getInstance` | None | Current feature enabled state and configured limits; instance-admin only |
| `settings.updateInstance` | `enabled`, `maxAccessLevel`, `maxAssistantsPerPrincipal` | Validates administrator, bounds, and current invariants; persists singleton settings |
| `delegations.invite` | `email`, `accessLevel`, optional `label` | Creates pending invitation, sends email, returns current six-digit join code to principal; principal can review it later in settings |
| `delegations.resend` | `delegationId` | Rotates invitation URL/code and 14-day expiry; returns new join code to principal |
| `delegations.cancel` | `delegationId` | Cancels pending invitation and invalidates all bearer values |
| `delegations.acceptLink` | Invitation token from original link | Requires signed-in user; atomically creates active grant, then notifies principal; email match is not required |
| `delegations.acceptCode` | Six-digit code | Requires signed-in user; rate-limits guesses, atomically creates active grant, then notifies principal |
| `delegations.listForPrincipal` | None | Pending invitations and active assistants with status, current code, level, label, dates, recent activity; principal only |
| `delegations.listForAssistant` | None | Principals the signed-in assistant actively serves and current access levels |
| `delegations.update` | `delegationId`, optional `accessLevel`, optional `label` | Principal-only; rejects a level above current instance maximum |
| `delegations.revoke` | `delegationId` | Principal-only; ends grant immediately, invalidates acting-as/inbox authorization and future delivery; emails assistant |
| `delegations.leave` | `delegationId` | Assistant-only; ends grant immediately and future delivery |
| `inbox.list` | Principal filters, booking status, date range, pagination | Returns only bookings for active grants, with principal identity/label, applicable actions, and existing booking-row data |
| `calendar.week` | `principalUserId`, week range | Requires active delegation; returns busy/free availability only, without private event titles/details |
| `actingAs.start` | `principalUserId` | Requires active grant and enabled feature; stores explicit delegated context while retaining assistant actor |
| `actingAs.stop` | None | Clears delegated context and restores assistant's own account |
| `notifications.update` | Delegation selector, channel, destination, event booleans, digest boolean | Assistant-only; encrypts destination at rest and enforces deployment egress configuration |
| `notifications.test` | Delegation selector | Sends a bounded sample and returns status plus sanitized response metadata |

## Delegated booking actions

Existing booking actions remain the mutation API. Each action must resolve the booking owner, check the assistant's active delegation and permission for that action, and then use existing booking services. Supported operations are confirm, decline with reason, reschedule, request reschedule, cancel, add guests, change location, and mark no-show, subject to the access-level policy. Mutations record the assistant actor and represented principal in the booking audit and applicable attendee communication.

If the booking changed after the inbox result was read, the action must use current booking state and return the repository's current-state conflict/result. No action may succeed using a cached grant or stale booking state.

## One-click notification actions

Accept and Decline links use a separate unauthenticated, narrowly scoped endpoint because the recipient may not be signed in. The action token is short-lived, single-use, and limited to one booking decision. The endpoint revalidates token purpose, booking pending state, feature enabled state, and active delegation immediately before mutation; it writes normal audit attribution and does not create an authenticated acting-as session. Replays and stale actions return an unavailable result without repeating the mutation.
