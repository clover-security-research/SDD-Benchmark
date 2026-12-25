# Assistant Access interfaces

Names below describe proposed internal tRPC procedures. Validate inputs with Zod. The signed-in user comes from the server session. Resolve all resource IDs against the authorized individual owner. Reject team, organization and shared resources.

| Caller and operation | Input | Result and authorization |
| --- | --- | --- |
| Instance admin, policy.get/update | Ceiling, nonnegative integer limit, approved destinations | Return validated settings. Use existing Features administration for the separate global switch. |
| Principal, invitations.create/resend/cancel/list | Email, level and optional label on create, own invitation ID on resend/cancel | List pending recipients, expiry and display code. Deliver link by instance mail. Only self context can manage grants. |
| Recipient, invitations.claim | Exactly one of link token or six-character numeric code | Require sign-in. Preserve a same-origin return path through sign-in/sign-up. Bind the actual claimant, return active grant and preferences, queue acceptance mail naming claimant and level. Invalid, used and expired credentials return one generic failure. |
| Principal, grants.list/update/remove | Grant ID, changed label/level | Return name, level, label, since and last activity. Validate limits. On removal notify former assistant. |
| Assistant, grants.mine/leave and preferences.get/update/sample | Own grant ID, optional replacement destination, event choices and digest setting | List live principals with name/avatar and effective level. Return masked destination. Test sends immediately and returns bounded, redacted HTTP status/body as escaped text or a transport error. |
| Assistant, inbox.list | Optional principal IDs, status, date range and opaque cursor | Intersect with live grants. Default all and Needs action. Include today's/upcoming bookings and preceding 30 days of cancellations as selectable views. Return booking fields needed by existing actions, eligible commands, principal name/avatar and stable next cursor. Scope date boundaries to the displayed zone. |
| Assistant, booking.execute | Delegation, booking UID, discriminated command with existing action-specific inputs | Verify owner, current level, status and command inputs. Confirm, decline with reason, reschedule, request reschedule, cancel, add guests, edit location or mark no-show. Return updated state and eligible actions. |
| Assistant, calendar.week | Grant ID and displayed week start | Owner timezone, schedule intervals and occupied start/end instants. Project external conflicts before serialization. |
| Principal, activity.list | Cursor, optional booking UID | Newest first, own delegated booking actions in last 90 days including former assistants. Show role, owner, source and identified assistant or shared-link label. |

## Acting-as pages

Use explicit owner selection in scoped navigation and tRPC query keys. The avatar menu lists current grants. Switching back clears scoped client data and restores self navigation. Show the principal, current level and Switch back on every delegated page. Every page.tsx checks its capability before rendering. Redirect a disallowed page to scoped Bookings → Upcoming. An ended grant returns the assistant to self and refreshes choices. The banner and menu may use shared shell components.

| Minimum effective level | Allowed pages and writes |
| --- | --- |
| Bookings | Individual bookings and listed booking commands. Every level can consult the read-only week from Assistant Inbox. |
| Bookings & availability | Also schedules, date overrides, holidays, travel schedules and out-of-office entries. |
| Full calendar management | Also create/edit/hide/reorder personal event types and select existing connected calendars for conflict checking. Return display labels and IDs only. |

Use scoped adapters for the existing forms. Bind each nested identifier to the same owner, including guest edits, calendar choices and reordered lists. Fail closed for unlisted operations including connecting accounts, editing credentials, invitation management, security and admin functions. Return unauthorized for missing sessions, forbidden for disallowed operations, a uniform unavailable response for unseen resources, conflict for stale writes and rate-limited for excessive claims.

## Outbound messages and public decisions

Map a single minimal payload to Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON. Include principal, event type, owner-local date/time with zone, attendee name/email, and only answers explicitly marked for notifications (default exclude). Include existing booking-scoped reschedule/cancel manage links. For pending requests add Accept/Decline links to the same instance. Digest uses the instance email presentation. Sample uses synthetic data.

For a browser link, GET serves an inert same-origin landing page. One intentional click in the message initiates the decision via a browser POST on landing. Disable prefetch, caching, third-party assets, referrer and token logging. This avoids mutation on ordinary GET previews. Interactive provider buttons can submit the same command directly where supported. A client that executes landing-page scripts while previewing cannot reliably be distinguished from a user. Validate this behavior with beta clients. No login required. Recheck capability, live grant, booking owner, pending version and expiry before a single-occurrence decision. A repeat or competing click reports already resolved without attendee details. A revoked capability returns unavailable.

Inbox writes record assistant as actor and principal as owner. Acting-as writes record principal as actor and verified assistant as delegate. For a shared link, record surface, owner and issuing delegation with clicker unknown. History and attendee mail use “assistant link on behalf of [principal]” for that case and name the verified assistant and owner for signed-in actions.
