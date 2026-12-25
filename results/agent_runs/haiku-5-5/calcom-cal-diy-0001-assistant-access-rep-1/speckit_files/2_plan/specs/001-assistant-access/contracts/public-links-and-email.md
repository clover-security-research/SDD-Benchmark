# Contract: Public links and email

## Invitation link

- **URL**: `/assistant-invite/<token>` (web app route, `apps/web/app/(use-page-wrapper)/assistant-invite/[token]/page.tsx`)
- **Token**: 32 random bytes, base64url. Only `SHA-256(token)` is stored (R6).
- **Behaviour**:
  - Signed out: page shows "Sign in or sign up to accept" with the principal's name (from `previewLink`), and the return URL is this same page (FR-004).
  - Signed in: page shows principal name, access level and the notification-preference form (FR-012), then `acceptLink`.
  - Expired, cancelled, already accepted or unknown: a clear message; nothing changes (FR-007, spec edge cases).
- **Email**: contains the link and the 6-digit join code, and says the code is for users who cannot open the link.
- **Access**: The page is public, the actions are not. `previewLink` returns only the principal's name and the level.

## Join with a code

- **Location**: Settings → Assistants → "Join with a code" (signed-in only).
- **Input**: six digits. Client-side length check; server validates (`joinWithCode`).
- **Errors**: wrong code (generic message); cooling-off (message with time remaining); expired, cancelled or accepted (same message as the link).

## Chat action links

- **Accept / Decline**: `/api/verify-booking-token?action=accept|reject&token=<t>&bookingUid=<uid>&userId=<principalId>` (existing route, unchanged, R7).
- **Reschedule / Cancel**: existing booking reschedule and cancel pages.
- **Behaviour when not pending**: existing "not pending" or "already handled" response. Copy added to `packages/i18n/locales/en/common.json` if missing.

## Assistant Inbox routes

- `apps/web/app/(use-page-wrapper)/assistant-inbox/page.tsx`: permission check here (`page.tsx`, not `layout.tsx`, per `CLAUDE.md`). Redirects to sign-in when signed out; shows an empty state when the caller has no active delegation.
- Acting-as page access: page-level guard; a disallowed page redirects to `/bookings/upcoming` for the principal (FR-028).

## Settings page

- `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx`: permission check in `page.tsx`.
- Sections: "My assistants" (principal), "Pending invitations" with join codes, "Join with a code", "People I assist" (assistant), "Assistant activity" (principal, 90 days).
- Hidden while acting as a principal (FR-029).

## Email set (FR-051)

All five use `packages/emails/templates/*` and the instance's existing sender via `email-manager.ts`. Subjects and bodies are translated through `packages/i18n/locales/en/common.json`.

| Template | To | Trigger | Content |
|----------|----|---------|---------|
| `assistant-invitation-email` | Invitee address | Invite created or resent | Principal name, access level, invitation link, join code, expiry date |
| `assistant-joined-email` | Principal | Invitation accepted (link or code) | Accepting account's name and email, granted level. Lets the principal spot an unexpected acceptance (spec edge case). |
| `assistant-removed-email` | Assistant | Principal removes, or admin cascade | Principal name, that access ended, that channel and digest stopped |
| `assistant-left-email` | Principal | Assistant leaves | Assistant name, that access ended |
| `assistant-digest-email` | Assistant | 07:00 local digest (only when enabled) | Same content as chat messages, one section per principal |

Each email is sent by a `schemaTask` (`send-assistant-email`) with the sync fallback, following the Tasker pattern. Email-send failures are logged and do not roll back the state change.

## Attendee emails for inbox actions (FR-023)

Confirmation and similar attendee emails triggered by an inbox action name both parties, for example: "Confirmed by Maria Costa on behalf of Dr. Erik Lund". The label is built in the existing booking email path through a new optional `actedBy` field on the event payload. Other emails are unchanged.
