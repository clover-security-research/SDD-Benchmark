# Assistant Access interface contract

Procedure names below describe proposed web tRPC contracts. Validate input with Zod. Resolve the actor from NextAuth and the owner from the resource. Client principal IDs, grant IDs and switch state select a context; none authorize access.

| Caller and operation | Input → result and enforcement |
| --- | --- |
| Admin policy read/update | Maximum level and positive integer cap → persisted policy. Instance admins use Settings → Admin → Features for the global switch and Assistant Access for policy. |
| Principal settings | invite(email, level, label?), resend/cancel(grant), edit(grant, level/label), remove(grant) → refreshed own list. Separate pending codes/expiry from active identities, level, label, since and last activity. Enforce current ceiling at write. Only self-context may manage grants. |
| Recipient join | Link opens a local join route, preserves its same-origin callback through sign-in/sign-up, then claims as the authenticated user. Code claim accepts exactly six decimal digits. Rate-limit by account and source, return a common unavailable response for invalid credentials. Success returns People I assist and preference setup. |
| Assistant settings | List active principals, leave a grant, update own per-grant preferences, send sample → bounded status/body displayed as inert text. Removal emails the assistant. Join confirmation to principal names actual assistant and granted level. |
| Assistant Inbox | /assistant defaults to all eligible principals and Needs action. List accepts principal IDs, status, date bounds and cursor → scoped page with booking fields, organizer name/avatar and applicable actions. Combine filters, stabilize ordering by time and ID. Today uses assistant zone, recent cancellations use cancellation time within 30 days. |
| Booking command | Grant, booking ID, operation and ordinary validated fields → updated state or conflict. At every level permit confirm, decline with reason, reschedule, request reschedule, cancel, add guests, edit location and mark no-show when normal booking rules permit. Verify personal organizer ownership on detail, query and write. |
| Calendar tab | Grant and requested week → principal zone and free/busy intervals (start/end only). Scope all nested calls and redact at serialization across every delegated view. |
| Switch | Active grant → bookings workspace with coloured principal/level banner and Switch back. Avatar menu supports direct principal-to-principal switches. Bookings scope at all levels. Middle level adds schedule, override, holiday, travel and OOO editing. Full adds create/edit/hide/reorder personal event types and conflict-calendar selection on Settings → Calendars. |
| Activity | Self principal + cursor → own delegated booking changes in preceding 90 days including former assistants. Project same recorded attribution into booking history and applicable attendee mail. |
| Shared decision | Signed-out Accept/Decline link carries only its scoped credential. Normal navigation performs the chosen decision in one click via a minimal action page and POST, with no mutation on passive fetch. Validate the original organizer authority, grant, current booking and request version. A second valid click reports the resolved state without another send. |

Use a fail-closed capability map for pages, procedures, App Router actions and legacy mutation routes reachable from acting-as pages. Redirect out-of-scope page visits to the selected principal’s upcoming bookings. Underlying actions return unauthorized for missing identity, forbidden for lost capability, unavailable for inaccessible objects and conflict for stale state. Restrict full calendar access to conflict selection on existing connections. Clear selected context on loss of the grant. Keep API keys and team/shared resources outside the map.

## Notification transport and attribution

Send provider-specific Slack, Google Chat, Teams, Mattermost, Rocket.Chat, Zulip or generic JSON messages through a common envelope. Include principal, event type, date/time in principal zone, attendee name/email, explicitly notification-enabled answers and standard Reschedule/Cancel links. Include decision URLs only on pending requests. Separate deliveries even when destinations coincide.

Use admin-approved service origins and resolved network destinations for each hop including redirects. Scope credentials to the approved destination, cap redirects, duration and response size, restrict protocols and revalidate the actual connection address. Allow approved office addresses explicitly. Use the same policy for samples. Re-evaluate eligibility before every send. Retry transient errors at roughly +3 and +10 minutes from the initial attempt, then record terminal failure. Digest by assistant local date at 07:00, deriving eligible entries since the last window and rechecking each grant before handoff. Use the instance email sender and templates.

| Source | History and attendee email |
| --- | --- |
| Signed-in inbox | Assistant actor and principal owner. Name both. |
| Acting as | Principal actor and owner, plus the actual assistant. Name both. |
| Signed-out decision | Principal-authorized shared link, with chat/digest source. Never infer the clicker's identity from the receiving grant. |
