# Assistant Access interfaces

Proposed web and viewer tRPC contracts. Procedure names are conceptual. Existing operation input schemas govern booking mutations.

## Authenticated web surfaces

| Surface | Input and behavior |
|---|---|
| Settings → Assistants | Principal lists pending invitations with six-digit code and expiry and active grants with label, level, joined date and last activity. Create uses email, level and optional label. Resend and cancel take invitation ID. Edit and remove take grant ID. Remove emails the assistant. |
| Join and People I assist | Join link preserves the acceptance destination through NextAuth sign-in or sign-up. Accept uses the link credential or six-digit string from settings and binds to the authenticated account. Unavailable credentials produce a generic result. Code submissions are rate-limited across repeated attempts. Joining sends the principal the actual assistant identity and effective level. Assistants can leave and update their own per-grant preferences. |
| Acting-as | Avatar menu lists eligible principals. Select a principal in the current session and clear selection on Switch back. Render the principal, effective level and switch-back control on allowed pages. Restricted pages redirect to principal Upcoming when access remains eligible. An ended context clears delegation and returns to the assistant account. |
| Assistant Inbox | List with principal ID set, status, date interval and cursor. Default to all eligible principals and Needs action. Offer Today, Upcoming and recent cancellations (seven calendar days in assistant time zone). Rows provide booking summary, principal identity/avatar, booking state and eligible actions. Each mutation reevaluates scope and state. |
| Calendar tab | Principal ID, week and supported scheduling filters. Reuse Troubleshooter presentation with availability intervals and busy start/end times and generated labels. No external titles, participants, locations or descriptions in the response. |
| Assistant activity | Principal's successful delegated booking actions for the last 90 days, including former assistants. Use booking, action, timestamp and actor/source. |
| Instance administration | Instance admin reads/updates flag, level ceiling, count cap and allowed destinations. Delivery sample uses the configuring assistant's grant and returns status with a bounded, sanitized diagnostic or a safe transport error. |

## Capability matrix

| Effective level | Allowed personal operations |
|---|---|
| Bookings | View, confirm, decline with reason, reschedule, request reschedule, cancel, add guests, change location, mark no-shows and view the read-only Calendar tab |
| Bookings & availability | All above plus schedules, date overrides, holidays, travel schedules and out-of-office edits |
| Full calendar management | All above plus create/edit/hide/reorder event types and choose conflict calendars |

Delegation and account administration are owner-only. Missing scopes or unsupported operations return a forbidden result, with out-of-scope booking identifiers handled without disclosing existence. Live effective level and resource ownership override stale client state and submitted principal IDs.

## Chat and email

- Map a common payload to Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON. Include principal, event type, principal-local date and time, attendee name and email, and answers marked for notifications. Include existing reschedule and cancellation page links. Pending requests also carry eligible Accept and Decline links. Multiple grants may use the same destination.
- A signed-out action GET renders a confirmation page, then POST applies the bound action, using existing decline validation and reason input. A duplicate authorized submission returns the current state. An expired, disabled, revoked or mismatched action produces a generic unavailable response. Keep tokens out of request logs and referrer headers.
- Samples send immediately under the same destination policy as worker deliveries. Limit redirect count, validate each target and prevent credentials from being forwarded across origins. Return sanitized HTTP status/response text to the configuring assistant.
- Send invitations, acceptance notices, removal notices and the matching-event digest via configured instance email. Deliver the digest at 07:00 assistant local time. Attributable attendee messages identify assistant and principal. Signed-out actions identify the shared-channel action and grant without naming a clicker.
