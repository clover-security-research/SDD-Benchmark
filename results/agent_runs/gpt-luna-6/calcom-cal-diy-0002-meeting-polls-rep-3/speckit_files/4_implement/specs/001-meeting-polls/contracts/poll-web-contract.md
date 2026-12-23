# Meeting Polls Web Contract

This is the browser-facing contract for the web release. The procedures are served by the internal tRPC application router and are not a separate supported developer API. Route names and payloads are design-level; each implementation schema is validated with Zod.

## Routes

| Route | Audience | Contract |
|---|---|---|
| `/meeting-polls` | Signed-in owner | Lists only the current owner's polls and provides create/manage entry points. |
| `/meeting-polls/[uid]` | Signed-in owner or authorized participant | Management view for owner/co-organizer; participant access is limited to their own row and participant-visible results. |
| `/polls/[uid]` | Public link visitor | Displays poll metadata and responses filtered by access and visibility. `uid` is unlisted and is not authorization for invite-only access or row management. |
| `/polls/[uid]#participantToken=…` | Personal-link recipient | Browser reads the fragment after load, redeems it through a mutation, receives a secure HttpOnly SameSite session cookie, and removes the fragment with `history.replaceState`. URL fragments are not sent in HTTP requests or referrer headers. |
| `/polls/[uid]/embed` | Embedded visitor | Same public contract and filtering as `/polls/[uid]`, with embed layout, noindex, and no additional data exposure. |
| `/polls/[uid]/export.csv` | Signed-in owner | Streams CSV after owner authorization; never available to public participants or co-organizers unless later product scope changes. |

Poll pages and embeds set noindex/nofollow and a restrictive referrer policy. Personal tokens are only read client-side from the fragment and must be removed from the address bar after redemption. Do not include personal token values in analytics, server logs, client error reporting, or referrer headers.

## tRPC procedure groups

All mutations validate the poll's current status, authorization, instance feature state, and relevant limits in the service layer. A successful mutation returns the canonical updated state needed to refresh the view; a rejected mutation returns a typed user-facing error without partially applying answers, claims, or booking state.

### Owner procedures (`meetingPolls.*`, authenticated)

| Operation | Purpose and authorization |
|---|---|
| `listMine` | List the authenticated owner's polls, status, deadline, and booking link summary. |
| `create` | Create a group poll/sign-up sheet with 3–10 proposed instants; optionally snapshot an owned event type. Enforce open-poll limit. |
| `getManageView` | Return named participant rows, answers/claims, activity, availability conflicts, and settings to the owner. |
| `getShareOptions` | Return the plain poll link and QR code value for it. The link is unlisted; invite-only authorization still applies. |
| `update` | Update poll details and valid proposed times; preserve active claims and finalized poll invariants. |
| `duplicate` | Copy details/times only; never copy invitations, participants, answers, claims, comments, activity, or bookings. |
| `close` | Close an open poll. A co-organizer may invoke this through token authorization; owner may also close. |
| `delete` | Delete poll participant PII and poll records as permitted by retention policy. Owner-only. Existing bookings survive with nullable poll relation. |
| `invite` | Upsert invite rows by normalized email and send personal links; optional message is bounded and escaped. |
| `setCoOrganizer` | Assign/remove role for an existing participant. Owner/co-organizer may assign; only owner/co-organizer can manage rows; owner alone can delete. |
| `editParticipant` | Change participant name, email, answers, comment, or role after poll/participant ownership checks. |
| `finalizeGroupPoll` | Submit a proposed or custom time and confirmed attendee IDs; atomically claim finalization and create exactly one owner booking. |
| `exportCsv` | Owner-authorized export of participant names/emails, comments, responses/claims, and proposed times. |

### Participant procedures (`meetingPolls.*`, public/link-authorized)

| Operation | Purpose and authorization |
|---|---|
| `getPublicView` | Return poll details and visibility-filtered results. Invite-only polls require an invited email or personal-link session. |
| `submitAnswers` | Submit name/email and one group answer per time. A matching normalized email updates its existing answer rows rather than creating a duplicate; it cannot change row identity, comment, or role without the participant session. |
| `updateOwnRow` | Update answers/name/comment for the participant session's own row only. Closed/finalized polls reject changes. |
| `claimTime` | For sign-up sheets only, atomically reserve one offered time within time capacity and participant claim limit, then create one booking. Does not check organizer availability. |
| `unclaim` | Cancel the participant's own booking through the normal cancellation lifecycle, then release capacity exactly once. |
| `compareCalendar` | If enabled, fetch one submitted calendar URL transiently and return suggested answers or a safe failure plus no more than 300 body characters. Does not save answers or retain URL/body. |
| `redeemParticipantLink` | Validates the submitted fragment token digest and issues the secure participant session; the client then removes the fragment from browser history. |

`getPublicView` applies visibility filtering before serialization:

- **Everyone**: participant-visible names and answers for all rows.
- **Hidden**: requesting participant's own row and per-time totals only.
- **Anonymous**: anonymized participant labels and answers.
- **Owner/co-organizer management**: named rows and full management data.

No public procedure accepts `ownerId`, `participantId`, role, or booking status as an authorization claim from the browser. The server derives identity and permissions from session/token state.

### Admin procedures

Admin-only operations read/update the singleton Meeting Polls settings. The update validates maximum open polls per user and maximum participants per poll as positive bounded values, and separately controls calendar comparison. Feature disable blocks creation and response/claim/finalization writes consistently; normal cancellation of an existing sign-up booking remains available through the regular booking cancellation route.

## Booking and notification behavior

- A group finalization creates one accepted, unpaid booking on the poll owner's calendar with the reviewed attendees, copied meeting details, and poll provenance. Participant/owner/co-organizer notices and calendar invitations follow normal booking notification behavior.
- Each successful sign-up claim creates one accepted, unpaid booking with the participant as attendee and poll provenance. It uses the offered time without checking owner availability.
- An unclaim invokes the normal booking cancellation experience. The poll claim/capacity release is idempotent and is not applied before cancellation succeeds.
- Booking history and owner webhooks expose a stable poll-origin marker and poll reference without exposing private participant rows.
- First-time answerers receive an email with their personal link; newly appointed co-organizers receive a management invitation; owners receive one approaching-deadline reminder.
- Public event-type pages may link to the owner's most recent open poll for that event type. The owner's bookings list links a poll-origin booking back to its poll while the poll exists.

## Error behavior

- Validation errors identify the permitted range for proposal count, capacity, claim limit, and participant count.
- Closed/deadline-reached/finalized polls reject new writes with an actionable closed-state response.
- Invite-only mismatch returns a generic invitation guidance message and does not reveal the invite list.
- Capacity and participant-limit conflicts report that the claim was unavailable while preserving existing claims.
- Duplicate group finalization returns the existing booking result when safe, rather than creating a second booking.
- Calendar fetch failures preserve saved answers and return the spec-required capped excerpt only when a response body is available.
