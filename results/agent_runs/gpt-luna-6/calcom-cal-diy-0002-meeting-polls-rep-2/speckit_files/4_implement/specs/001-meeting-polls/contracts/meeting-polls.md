# Meeting Polls Interface Contracts

This contract describes application-facing interfaces for the Next.js and tRPC web application. Exact procedure and schema names are implementation details, but the operation groups, authorization rules, and privacy guarantees below are required.

## Page Routes

| Route | Purpose | Access |
|---|---|---|
| `/bookings/meeting-polls` | Owner poll list and creation entry point | Signed-in owner |
| `/bookings/meeting-polls/[pollUid]` | Poll management, results, booking/finalization | Owner or active co-organizer personal link |
| `/polls/[pollUid]` | Public poll view and participant response | Public; invite-only write checks still apply |
| `/polls/[pollUid]/personal/[token]` | Return to own response or co-organizer management | Personal capability token |
| `/polls/[pollUid]/embed` | Embedded version of the public poll | Public poll access and visibility rules apply |

`pollUid` is an unguessable identifier but grants no edit rights. Personal tokens are high entropy, stored only as digests, and must not be sent to analytics or third-party origins. The page must set a restrictive referrer policy when rendering a tokenized route.

## tRPC Operation Groups

Unauthenticated poll operations are registered under `publicViewer`; owner and personal-link operations are registered under `viewer/meetingPolls`; administrator settings are registered under `viewer/admin`. Inputs and outputs are validated with Zod schemas.

### Public viewer

| Operation | Input | Output / behavior |
|---|---|---|
| `get` | `pollUid`, optional personal token, viewer timezone | Poll title, details, times, status, permitted answers/aggregates, and viewer's own response. Never return participant email. Apply visibility projection server-side. |
| `respond` | `pollUid`, optional token, name/email, answers keyed by proposed time, optional comment | Creates or updates the matching participant row and all submitted responses atomically; case-insensitive email matching; rejects closed/deadline-passed/invite-only unauthorized submissions. Returns own response and permitted totals. |
| `claim` | `pollUid`, optional personal token, participant identity, proposed time | Creates a booking and active claim in one transaction if limits permit. Returns booking confirmation details and a clear capacity/limit/closed error otherwise. |
| `unclaim` | `pollUid`, personal token, claim id | Cancels the associated booking through the normal cancellation flow, releases capacity only after cancellation succeeds, and returns the updated claim state. |
| `checkSubscription` | poll UID, subscription URL, proposed-time IDs | One-shot bounded calendar read; returns suggested Yes/No values for user review, never saves answers or URL. On failure returns a safe error and no more than 300 response characters. |

Signed-in participants may use the same response operation with their account email; the server associates that response to the matching participant row. A participant token cannot edit another participant's response.

### Owner and co-organizer management

| Operation | Input | Output / behavior |
|---|---|---|
| `list` | paging and status filters | Only polls owned by the authenticated user. |
| `create` | poll settings, 3–10 proposed times, invite list | Creates poll and optional invitation rows; enforces instance feature and open-poll limits. |
| `createFromEventType` | event type ID and poll settings | Copies duration, location, and booking questions; does not copy price; informs owner that poll bookings do not collect payment. |
| `update` | poll ID, editable settings/times | Owner/co-organizer only; rejects invalid lifecycle transitions and changes after closure. |
| `close` / `delete` | poll ID | Owner can close or delete. Co-organizer can close where granted by management policy but cannot delete. |
| `duplicate` | poll ID | Copies settings, times, and invitations; starts with no responses, comments, claims, activities, or bookings. |
| `getResults` | poll ID or personal token | Full participant identities, answers, comments, and management data for owner/co-organizer only. |
| `editResponse` / `deleteResponse` | participant ID, response values | Owner/co-organizer may manage any answer; records activity. |
| `manageInvites` | invitee emails and poll ID | Adds/removes invitations and sends invitation/personal-link notices through email service. |
| `setCoOrganizer` / `removeCoOrganizer` | participant ID | Grants or revokes poll management role; revoke invalidates management access on next request. |
| `addComment` / `manageComment` | poll ID, comment data | Creates or moderates comments and records activity. |
| `finalize` | poll ID, proposed time or alternate start, attendee IDs | Reviews/adjusts attendees, creates exactly one accepted owner booking, closes poll writes, and returns normal booking details. Initial attendee set includes Yes and If-needed participants. |
| `export` | poll ID and format | Owner-only response export; participant data is not exposed to public routes. |
| `getOwnerAvailability` | selected proposed times | Returns owner-only conflict indicators with no event titles/details in participant-facing data. |
| `getRecentOpenForEventType` | event type route identifier | Returns the most recent open poll UID only; no poll results or invite list. |

Management rights are verified in the service from authenticated owner identity or a valid, unrevoked personal co-organizer token. A co-organizer cannot delete a poll. Admin-only controls are not exposed through owner procedures.

### Instance administrator

| Operation | Input | Output / behavior |
|---|---|---|
| `getMeetingPollSettings` | none | Feature enabled state, open-poll maximum, participant maximum, and calendar-check state. Requires platform-admin authorization. |
| `updateMeetingPollSettings` | validated setting fields | Persists administrator changes; limits must be positive and enforced on server-side mutations. |

Defaults are enabled, 50 open polls per owner, 500 participants per poll, and calendar checking enabled.

## Booking and webhook contract

- A finalized group poll creates one accepted booking on the poll owner's calendar, with selected time, poll title/description/location, and reviewed attendees.
- A sign-up claim creates a normal accepted booking for that participant. The time is not rejected by a separate availability check; capacity and claim limits are the authoritative constraints.
- Booking creation/cancellation follows existing confirmation, calendar, notification, and cancellation behavior. Poll bookings do not request or collect payment.
- Booking metadata and booking-created/booking-cancelled webhook payloads identify poll origin and include a stable poll reference. Polls without an event type still trigger the owner's applicable booking webhooks.

## Privacy and failure behavior

- Public participant responses never include email addresses.
- `EVERYONE` exposes names and answers; `HIDDEN` exposes only the current participant's answers plus per-time totals; `ANONYMOUS` exposes responses with stable anonymous labels. Owner/co-organizer results expose full management data.
- Invite-only writes require the normalized email to match an invited participant.
- All answer, claim, and finalize operations reject closed polls and passed deadlines even if a client began editing earlier.
- Sign-up limit races resolve to one successful booking at most for the last available capacity; losing requests receive a clear unavailable response and no booking.
- Calendar subscription checks do not persist URLs, response bodies, or answers. Failure previews are truncated server-side to 300 characters.
