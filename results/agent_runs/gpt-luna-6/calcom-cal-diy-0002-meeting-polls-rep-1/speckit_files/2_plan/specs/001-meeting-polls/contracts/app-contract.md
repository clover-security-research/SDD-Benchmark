# Meeting Polls App Contract

This document describes behavior required between the Cal.diy web/embed clients and the internal application services. It is not a public REST API specification. The feature adds no separate developer-facing integration surface (FR-043).

## Access classes

| Caller | Credential | Allowed operations |
|---|---|---|
| Owner | Existing Cal.diy authenticated session | Create/list/read/edit/close/delete/duplicate/export polls; invite participants; manage responses and co-organizers; preview visibility; finalize; view/manage all poll data. Ownership is checked server-side for each operation. |
| Co-organizer | Personal poll access token and current co-organizer grant | Manage poll details, invite people, manage responses, preview participant views, and finalize. Cannot delete the poll. Revocation invalidates management access on the next request. |
| Participant | Personal poll token, or poll link plus permitted identity flow | Read the visibility-filtered poll, create/update own response, comment, and claim/cancel own sign-up bookings. Cannot read participant emails or manage other rows. |
| Public visitor | Unlisted poll slug | Read the participant view permitted by the poll's access/visibility rules and start a response. This does not grant organizer rights. |
| Instance administrator | Existing admin session | Enable/disable Meeting Polls and set owner/poll limits and calendar source policy. |

Opaque access tokens are high entropy, stored as hashes, scoped to one poll/participant and role, and revocable. The UI may transmit a token only over the existing secure application transport; token values must not appear in logs or analytics.

## Internal tRPC operation groups

The app uses Zod-validated procedures. Suggested names below communicate capabilities; implementation can follow neighboring router naming conventions.

### Authenticated organizer operations

| Operation | Input behavior | Result behavior |
|---|---|---|
| `create`, `createFromEventType` | Poll details, type, proposed times, access/visibility, deadline/options; event-type path snapshots duration/location/questions. Enforce instance policy and owner open-poll limit. | New draft/open poll with fresh slug and owner management route. Show a warning before sharing when the source event type is paid; no payment is collected. |
| `list`, `getManage` | Owner poll identifier. | Owner-only results including private emails, invitations, activity, and current calendar conflicts. Use explicit database select projections. |
| `update`, `close`, `delete`, `duplicate` | Poll identifier and validated changes. | Updates only while compatible with lifecycle state. Duplicate gets fresh identifiers/tokens, copies settings/times/invitees, and has no answers/claims/bookings. Only owner may delete. |
| `invite`, `updateParticipant`, `removeParticipant`, `setCoOrganizer` | Poll/participant identifiers and validated email/name/answers/role data. | Reuse the normalized-email row, issue or rotate personal access, record activity, and send the corresponding email through the email system. |
| `finalize`, `exportCsv`, `preview` | Finalization time and attendee selection, export request, or selected preview visibility. | Finalization returns resulting booking or no-Yes closure. Export includes poll times and participant names/emails/answers/comments. Preview uses participant serialization rules without mutating poll state. |

### Token-scoped participant operations

| Operation | Input behavior | Result behavior |
|---|---|---|
| `getPoll` | Slug and optional valid personal token. | Returns only public poll details, permitted answer rows, per-time totals, current participant row, and the caller's own claim controls. Never returns other participant email addresses. Hidden mode exposes only the caller's own row plus totals; anonymous mode emits stable per-poll labels. |
| `upsertResponse` | Slug and either an authorized personal token/remembered-browser credential or new participant details, one answer per proposed time, optional comment. | Normalize email, enforce invited-only eligibility, upsert the single participant row and answers, and reject writes after close/deadline. A returning participant on a new device who supplies an existing email without a valid token receives a generic message and personal access link by email; do not reveal whether a row already existed or update it until the link is used. Return the caller's personal route/token only through the approved link-issuance flow. |
| `checkCalendar` | Proposed-time IDs and an ephemeral calendar URL, or connected-calendar identity. | Returns Yes/No prefill suggestions for review, never saves answers automatically, never persists or logs the URL, caps sanitized failure preview to 300 characters, and obeys instance destination policy. |
| `claim`, `cancelClaim` | Proposed time, idempotency key, or caller-owned claim identifier. | Claim succeeds only within both capacity and participant limit, returns normal booking confirmation after booking creation, and is retry-safe. Cancellation uses normal booking cancellation and permits replacement only if the sheet remains open and before deadline. |
| `addComment` | Poll/participant context and bounded comment text. | Adds an attributed comment and activity entry; edit permissions remain limited to the author and organizers according to product behavior. |

All write operations return a structured validation or conflict result for closed polls, expired deadlines, invalid invitation eligibility, exhausted capacity/claim limit, revoked token, or failed booking creation. Errors must not reveal whether an unrelated email has an existing participant row.

## Booking behavior

- Group finalization invokes the existing regular booking service once with owner as organizer and selected participants as attendees. The poll stores the resulting booking reference and stops accepting responses.
- Sign-up claim confirmation invokes the same standard booking creation flow for the claiming participant. Failed booking creation leaves no confirmed claim and releases its reserved capacity/participant allowance.
- Claim cancellation invokes the existing normal cancellation service. The associated poll is identifiable in booking history and the usual booking-created/cancelled notifications to connected systems.
- Poll-created bookings from paid event types do not collect payment.

## Participant serialization contract

- All modes omit participant email addresses other than the caller's own address when needed for that caller's response flow.
- `EVERYONE` exposes participant names and answers; `HIDDEN` exposes only caller row and totals; `ANONYMOUS` exposes answers under stable labels. The owner/co-organizer preview must use the exact participant serializer.
- Times include an explicit zone label and default to the viewer's local time zone; callers may change the displayed zone without changing stored instants.
- The result list is not indexed, listed on instance-wide search, or discoverable from a public directory. An event-type public page may link only its owner's most recently created open poll as specified.
