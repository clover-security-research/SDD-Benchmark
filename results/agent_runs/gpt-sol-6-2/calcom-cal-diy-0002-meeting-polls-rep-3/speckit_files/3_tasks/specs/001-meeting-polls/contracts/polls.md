# Poll web and tRPC contracts

## Pages

| Surface | Contract |
|---|---|
| `/bookings/polls`, `/bookings/polls/new` | Signed-in owner list and editor. New accepts an optional authorized source event type. Show group by default, weekly availability with dashed selectable out-of-hours times, copied questions and a free-booking notice for priced sources. Show linked booking after group finalization. |
| `/poll/[slug]` and `/poll/[slug]/embed` | Same feature/access policy and participant projection. Show proposed times and browser-zone switch, opening/deadline, and booked time after finalization. Guest cannot inspect organizer availability. Embed uses existing embed shell and a first-party verification fallback. |
| `/poll/[slug]/manage` | Resolve owner or verified co-organizer at the page and service boundary. Provide edit, sharing, conflict review, preview, participants, activity, finalization, duplication and export. Delete and public discovery controls are owner-only. |
| Personal verification | Exchange scoped secret in a first-party flow and redirect to a clean URL. Avoid consuming one-time actions on passive link previews. Personal links never appear in embed code, telemetry or participant projections. |
| Owner public booking card | Add localized “Vote on a time →” for the most recently created eligible published accepting poll per event type, with stable ID tie-break. Remove when ineligible or disabled. |
| Instance admin settings | Persist switches, limits and approved destinations through an admin-authorized operation. |

## Operations

Procedures use Zod validation and thin tRPC handlers under the existing protected, public and admin routers as appropriate. Actor identity and booking policy are server-derived. Reauthorize mutations at commit and refresh viewer-scoped reads after successful saves. Use private/no-store responses and do not share query cache entries across identities. Preview always calls the participant projection, including when opened by an organizer.

| Operation | Request and result |
|---|---|
| Owner list and editor | Filter owner-scoped polls by state. Load owner-only availability, seed details and source questions. Create or edit validated details, policy and distinct slots; return current revision. |
| Share and invite | Return plain share URL and printable QR in management. Parse pasted addresses or CSV name/email columns, validate and deduplicate normalized addresses, reject over-limit batches before enqueueing. Reuse existing rows without changing responses, send individualized links and optional message. |
| Read participant view | Resolve slug, phase and verified viewer. Everyone shows names, answers and comments. Hidden shows totals and own row/comment. Anonymous shows stable labels for others, answers and no other comments. Sign-up views expose places remaining and own claim status. All participant projections omit other emails, internal identifiers, credentials and calendar data. |
| Verify and vote | Accept name, email, per-time vote and comment within the voting window. Return saved row to authenticated viewer or a pending verification result. For an unrecognized browser typing an existing address, send proof-of-control link without returning row details. For ineligible invited-only addresses show “This poll is for invited people. Use the link from your invitation, or ask the organizer.” |
| Claim or unclaim | Verified identity and time reference. Return accepted booking confirmation, current places or full/limit/closed result. Exact active claim repeats return the existing booking. Unclaim invokes standard cancellation and restores eligibility after successful cancellation, including after closure. |
| Management | Return full rows, activity and owner conflict title/time/calendar name. Manage invitations, participant details and answers, verify email transfers, promote/demote, close and duplicate. Alert promoted participants individually. Use revision checks for stale option edits. |
| Finalize | Proposed slot or custom instant and editable validated attendee list. Return one accepted owner booking. Proposed time suggests verified Yes and If need be voters. Custom starts empty. Show the committed booking on replay. |
| Calendar check | Accept HTTPS/webcal subscription or authenticated user-owned calendar selections. Return only Yes/No suggestions for review. On failure show “We couldn't read this as a calendar” and safe guidance. Manual editing stays enabled. |
| Export | Organizer-only CSV with name, email, role, comment and one zoned date/time column per option. Escape CSV values and neutralize spreadsheet formula cells. |

Use localized stable errors for unavailable/disabled links, expired proof, stale state, invalid inputs and admission limits. Failed writes return the current authorized state or prompt a fresh read. Revoked managers lose access on refresh and cannot submit stale writes.

## Integration delivery

Existing booking-created and booking-cancelled integration notifications gain optional poll ID with unchanged payload behavior for ordinary bookings. Audit creation as owner WEBAPP and unclaim as verified guest, with poll ID. Invitations, booking messages and deadline/finalization notices use recipient-appropriate content. Hidden and Anonymous group events use private guest lists and separate recipient delivery, including calendar attachments, conferencing invitations, updates and cancellations. Keep provider effects and job retry status internal.
