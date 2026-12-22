# Interface Contract — Assistant Access

## Web surfaces

| Surface | Input and behavior |
|---|---|
| Instance admin | Read and update enablement, ceiling, count and approved destination rules. Existing instance-admin authorization applies. |
| Settings → Assistants | Create invitation with email, level and optional label. List pending codes, expiry and grants with assistant-since and last activity. Resend or cancel pending invitations. Update grant label or level, revoke as principal, leave as assistant. Join with six numeric characters including leading zeros. |
| Invitation landing | Carry the opaque credential through same-origin sign-in or sign-up continuation. Accept only on explicit authenticated submit. Successful join returns principal and effective level and offers preferences. All failed claims show the same invitation-unavailable result, with a separate generic throttle result. |
| Assistant Inbox | Paginated union of authorized personal bookings. Optional principal IDs, status, local start/end dates and cursor. Default all principals and Needs action. Upcoming defaults to 30 days and recent cancellations to seven days. Rows include principal ID, name and avatar, booking summary and allowed actions. Calendar tab takes principal and week and returns busy intervals and display timezone. |
| Act as | Select an authorized principal, show name and level plus Switch back, and scope navigation and data. Out-of-scope page redirects to scoped Upcoming. Ended acting-as access clears a stale selection and returns to the assistant's own account. |
| Assistant activity | Principal-only 90-day cursor-paginated view with time, action, source, booking reference and actor display where available. |
| Per-grant preferences | Assistant can update provider, endpoint, selected events and digest opt-in. Return configured state with credentials omitted. Sample send returns attempted/delivered status, safe failure category, optional HTTP status and latency. |

Authenticated calls use existing viewer tRPC and Zod conventions. Delegate mutations take a principal context and resource identifier and validate both on the server. Disabled or out-of-level operations return forbidden. Unavailable or mismatched resources share an unavailable result. Stale booking decisions return current state within an authorized scope. Use normal typed validation results for invalid booking fields.

## Capability matrix

| Capability | Minimum level |
|---|---|
| View bookings and busy-week; confirm, decline with reason, reschedule, request reschedule, cancel, add guests, change location and mark no-shows | Bookings |
| Edit schedules, date overrides, holidays, travel and out-of-office | Bookings & availability |
| Create, edit, hide and reorder personal event types, and select calendars checked for conflicts | Full calendar management |

Calendar credentials, account administration, integration connection changes, further delegation, bulk confirmation and new booking creation are outside the delegated surface.

## Outbound and decision interfaces

Chat adapters support Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON. The generic JSON contract carries event kind, booking reference, principal name and timezone, event type, start time, attendee name and email, notification-marked answers and available action URLs. Other adapters render that projection into provider payloads. Digest uses the same booking fields. Reschedule and cancel URLs use existing pages.

Pending-request decision URLs carry opaque booking/action-scoped authorization. GET renders a minimal confirmation form and POST applies the decision without requiring sign-in. Decline collects the standard reason. Expired, revoked, consumed or resolved submissions cause no change. Responses avoid revealing unrelated booking data. Suppress referrer propagation and exclude tokens from logs. Shared-channel decisions are recorded with principal and chat source.
