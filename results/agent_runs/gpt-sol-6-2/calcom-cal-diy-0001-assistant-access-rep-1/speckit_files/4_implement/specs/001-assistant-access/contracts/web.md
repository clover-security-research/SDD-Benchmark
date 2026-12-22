# Web and delivery contracts

Proposed web routes and tRPC procedure names below define the V1 interface.

| Surface | Operations and behavior |
| --- | --- |
| Instance admin | Read and update enabled, level ceiling and per-principal count. Manage approved chat destinations. Instance admin authorization applies to every write. |
| Settings → Assistants | List invitations and active grants. Create with email, level and optional label, returning the invitation ID, expiry and six-digit code on generation. Resend rotates credentials and returns the new code. Cancel, approve the displayed claimant, edit level or label, and remove. Show assistant-since and last activity for active grants. |
| Invitation join | Preserve same-instance return URL across sign-in or sign-up. Accept link, claim code using invitation reference, or request approval as a different account. Return active or awaiting approval. Invalid, expired, consumed and superseded credentials fail safely. Throttle redemption by account, invitation and request source. |
| People I assist | List active principals and effective levels. Edit per-principal preferences, send a sample and leave. Sample response contains status and sanitized diagnostic. |
| Assistant Inbox | Paginate across currently authorized personal principals. Accept multiselect principal IDs, booking status and date range. Defaults to all and Needs action. Today, Upcoming and Recent cancellations are available. Include principal name and avatar and eligible inline actions. Calendar uses a per-principal week query returning free/busy intervals only for private conflicts. |
| Acting-as | Select a managed principal or clear selection from the avatar menu. Show principal, level and Switch back across acting-as pages. Sidebar and authorized operations follow the tier table. Redirect disallowed direct page visits to the principal's Bookings → Upcoming. Deny stale mutation submissions on the server. |
| Assistant activity | Return the signed-in principal's preceding 90 days of delegated booking operations, with assistant attribution and origin after grant termination. |

| Tier | Operations |
| --- | --- |
| Bookings | View personal bookings and free/busy, confirm, decline with reason, reschedule, request reschedule, cancel, add guests, change location and mark no-show, subject to existing booking eligibility rules. |
| Bookings & availability | Adds schedules, date overrides, holidays, travel and out-of-office editing. |
| Full calendar management | Adds event type create, edit, hide and reorder plus conflict-calendar selection. |

Delegation authorization receives the actual authenticated actor, selected principal, requested operation and resource identity. It derives owner and resource eligibility server-side. Own-account operations retain normal authentication. Acting-as RPC procedures are explicitly allowlisted. API keys, API v2, team or shared resources, round-robin and new bookings are outside the delegated operation set. Every protected request verifies current authority. Mutations send stable authorization or conflict errors through the web boundary. For an authorized but stale booking transition, refresh the affected row from current state.

## Delivery and decision links

Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON adapters format a common payload. Chat and digest include principal, event type, principal-local time, attendee name and email and only answers marked for notifications. Pending entries link to Accept and Decline, with Reschedule and Cancel routed through compatible booking management flows. GET opens an authenticated decision screen. Submission uses an explicit mutation and revalidates approval, booking state and ownership. Record origin as inbox, acting-as, chat or digest with a server-issued link reference for notification origins. A link carries routing context only.

Admin approval binds the destination and authorized network scope, including explicitly approved private services. Sample and live sends share validation for the destination, resolved addresses and each redirect. Use bounded HTTPS requests and sanitized status, latency and error categories. Disabled or out-of-policy destinations fail closed. Transient failures get at most three total attempts with increasing delays within ten minutes. Digest delivery uses the instance mail sender at 07:00 assistant local time.
