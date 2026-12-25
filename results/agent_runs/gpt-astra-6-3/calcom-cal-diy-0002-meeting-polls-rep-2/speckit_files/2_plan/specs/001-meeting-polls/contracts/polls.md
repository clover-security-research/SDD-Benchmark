# Poll web and tRPC contract

Proposed procedure names below are relative to polls. Use strict Zod inputs, ISO UTC timestamps, opaque UIDs and typed DTOs. Resolve identity from request context. Never accept owner, permission, booking policy or calendar credentials from the client. Require same-origin mutation protection and rate-limit public submissions and email sends. Apply the instance gate before every page, procedure and scheduled action.

## Pages and identity (FR-001–012)

- Bookings → Polls at `/bookings/polls` lists owned polls. Event-type action starts the same editor after control checks. Week grid shows private dashed conflicts without preventing save. Warn priced sources that bookings are free. Share the saved canonical link and printable QR.
- `/poll/<pollUid>` and its `/embed` child use identical projections, no indexing, no shared caching and no referrer leakage. Exclude from directories. Public event cards request only the newest explicitly owner-published, unrestricted, effectively open poll for that visible source, descending publishedAt then uid. Render “Vote on a time →” or omit. Recompute on closure and settings changes.
- `recover(uid,email)` always acknowledges generically. Send proof only to the stored address. Put proof in URL fragment, strip before analytics, exchange by explicit POST through `redeem(uid,proof)` and set Secure HttpOnly poll-scoped cookie with 180-day expiry. Validate digest, scope, version and expiry atomically. Bind verified matching accounts on response. Recheck current role from primary storage on every manager request. Send first-save guest link and remember that browser. Existing email without proof permits recovery only.
- `view(uid,zone)` returns revision, owner display name/avatar, meeting details, state, deadline, proposals, per-choice totals, sheet remaining/total and finalized interval. Render columns in browser zone with switcher and offsets. Restricted unverified viewers see only the access prompt. Supply question definitions privately to eligible respondents and only their own saved responses. Never return other emails, private fields, access tokens, audit or calendar details.

| Visibility | Additional row fields |
|---|---|
| Everyone | Display name, helper badge, choices or claims and comment |
| Hidden | Own row only |
| Anonymous | Stable Participant N labels on rows and comments, badge, choices or claims, no identity keys |

Use viewer-local row keys. Mark own row for Edit my answers. On revision or authority change clear old data before refetch, also on focus and history restoration. Project results identically. Never render a manager DTO in preview.

## Commands

| Procedure | Authority and input | Success |
|---|---|---|
| list, create | Signed-in owner, optional controlled source, meeting fields, times and settings per [model](../data-model.md) | Summaries or uid and share URL |
| manage, preview | Owner or current helper, uid and preview persona | Manager panel with rows, history, failures and live conflict title, interval and calendar, or instant participant projection |
| update, invite, editRow, removeRow, delegate, close, duplicate, export | Manager, uid, revision and action fields | Updated revision, review draft or CSV. Only owner may publish or delete via publish/delete |
| respond | Verified row or new unrestricted guest, uid, name, email on creation, comment, private answers and time-to-choice map | Own projected row. Null clears a vote. Existing participants may edit only name, comment and answers |
| finalize | Manager, uid, revision, operation key, timeUid or custom interval, selected participant UIDs and added attendees | Accepted booking reference and interval |
| claim, unclaim | Own verified row or manager acting for row, uid, timeUid, operation key, participant details and required answers for new claimant | Individual booking reference or cancellation receipt and refreshed counts |
| compare | Eligible viewer, uid and either subscription URL by POST or own connected calendars | Editable timeUid → Yes/No suggestions only |
| settings, updateSettings, report | Instance admin, limits and comparison switch or UTC week | Effective settings or weekly aggregates |

Parse newline emails or quoted name,email CSV, normalize and deduplicate before checking limits. Reinvite without overwriting answers. Send individual links with optional message. Promotion mail includes delegator name, title and personal link. Export escaped, spreadsheet-safe CSV with name, email, role, comment and one column per interval. Removal of helper rights preserves own participation.

## Booking and operation (FR-013–022)

Book this time preselects Yes and If need be. Book another time starts empty. Allow additions and exclusions, deduplicate attendees and carry applicable answers. Automatic booking uses proposal defaults. Return pending operation reference on uncertain outcomes and allow authorized status polling. Only accepted results replace voting controls and link from owner Bookings. Show Full and disable choices at personal limit. Send normal confirmations with calendar attachment and subscribed booking creation/cancellation events carrying pollUid. Audit creation as owner web user and unclaim as guest with actual manager action separately recorded.

Authenticated cron scans indexed due records, scheduling one owner reminder per deadline 24 hours ahead or immediately for shorter windows. Recheck revision, state, feature and time on execution. Close sheets without summary. Disabling suspends access and automation while existing bookings remain usable.

Comparison accepts HTTPS and webcal upgraded to HTTPS. Validate and pin every hop including relative redirects with TLS hostname checks. Reject userinfo and nonpublic addresses except exact approved internal destinations. Never forward cookies. Limit to five redirects, 10 seconds total and 5 MB cumulative streamed and decoded data. Exclude cancelled and transparent events. Busy iff start < proposal end and end > proposal start. Preserve answers until explicit save.

Use BAD_REQUEST for invalid fields, NOT_FOUND for missing/disabled polls, FORBIDDEN for insufficient rights, CONFLICT for stale revisions, closure, capacity or limits with safe reason and applicable limit. Restricted saves return “This poll is for invited people. Use the link from your invitation, or ask the organizer.” Feed errors return “We couldn't read this as a calendar” plus a safe category such as sign-in page. Never echo upstream data.
