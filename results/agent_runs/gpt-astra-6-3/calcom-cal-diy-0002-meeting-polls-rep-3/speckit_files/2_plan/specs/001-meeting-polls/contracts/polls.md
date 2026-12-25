# Web and tRPC contract

Proposed viewer.polls procedures use strict Zod inputs and explicit output allowlists. Scope child IDs by pollUid. Resolve identity from server context. Require requestId on side effects and expected revision for manager edits. Refresh results after conflict. Do not require a matching global revision for unrelated families' claims. Map ErrorWithCode at the router boundary to BAD_REQUEST, UNAUTHORIZED, FORBIDDEN, NOT_FOUND, CONFLICT or TOO_MANY_REQUESTS with localized reason codes. Disable shared caching, indexing, request body tracing and referrer forwarding on personal surfaces. Check origin on mutations and rate-limit mail and calendar operations.

| Operation | Input → result and authority |
|---|---|
| list, create, fromEvent | Authenticated owner → own summaries or editor snapshot. Check personal event ownership. Accept validated details, proposals and rules → uid, /poll/<pollUid>, printable QR. |
| view | uid, optional participant preview → owner name/avatar, public details, question definitions, rules, effective state, intervals, totals or remaining places, winning time and allowed rows. Return own editable data separately. |
| redeem, recover | POST uid and personal proof → poll-bound Secure HttpOnly SameSite cookie or scoped ephemeral embed proof. Recovery takes uid and email → uniform acknowledgement, mail only an existing row. Validate account email verification before association. Never send proof through embed messages. |
| respond | uid, name, email, choices by proposal, comment, question answers → own row and refreshed totals. Create only on Link polls for new addresses. Email first-save link once. Existing rows require matching proof, invited polls also require invitation. Never change identity, role or invitation through this input. |
| claim, unclaim | uid and one proposal plus respondent fields and required answers → own confirmed booking summary or FULL/LIMIT/CLOSED. Unclaim takes own active claim ID → cancellation and refreshed counts. Return no other booking identifiers. |
| manage, update, close, duplicate | Owner/current helper → private roster, conflicts with event titles, calendar names and times, activity or updated poll. Duplicate into same owner's quota for accountless helpers. Copy details, source, questions, rules and proposals for review. Clear schedule dates, automation, publication, people, proofs, history and bookings. |
| invite, correct, remove, setRole | Managers submit newline emails or name,email CSV and optional message → invalid line numbers and accepted count. Deduplicate, mark invited, queue personal mail. Managers may enter phone responses and correct rows. Promotion emails title, inviter and link. Recheck role on each request, including export. Owner is independent of participant roles. |
| export, delete | Manager-only CSV with name, email, role, comment and time columns for votes or claims. Quote fields and neutralize spreadsheet formulas. Only owner may delete. |
| finalize | Manager submits proposal ID or explicit interval plus reviewed attendees and answers → accepted booking reference and winning time. Preselect Yes/Maybe or none for alternative, allow additions/removals. No client override flags. |
| compare | Group respondent posts subscription or authenticated own-calendar selection → suggested choices by proposal only. No automatic save. |
| settings, updateSettings, report | Instance admin only → validated singleton settings or aggregate metrics. Global toggle remains in Admin → Features. |

## Presentation and isolation

Use the same matrix on /poll/[pollUid] and its embed, with sticky names and scrollable time columns on phones. Offer zone switch, “Edit my answers”, visibility explanation and calendar invitation disclosure before Save. Sheets show Full, remaining places, limit-disabled options and own bookings. Managers can toggle preview using a new guest projection. Clear privileged client data on demotion, logout or identity change. Never hydrate a guest with manager data.

Everyone returns names, responses and comments. Hidden returns own row and totals only. Anonymous returns stable numbered labels and choices without names or comments. Keep others' emails, question answers, links, activity, calendar details and account IDs out of all guest responses. Badge helpers in management. Uninvited saves show “This poll is for invited people. Use the link from your invitation, or ask the organizer.”

On source event cards select newest by createdAt then id among published, effectively open, Link polls for that source. Show “Vote on a time →” only then. Re-evaluate on change and time boundaries. Do not list polls in directories or sitemaps.

## Calendar and downstream contracts

Normalize webcal to HTTPS. Reject userinfo, unsafe ports and non-HTTPS redirects. Resolve and validate all addresses on each hop, pin the connection while preserving TLS host verification. Only exact admin-approved internal hosts with matching approved address ranges may bypass public routing checks. Always deny local machine, metadata and link-local destinations. Limit to three redirects, 10 seconds total and 5 MB streamed and decoded. Disable caching and URL/body logging including exception traces. Busy when start < proposal.end and end > proposal.start, ignoring cancelled and transparent entries. Handle all-day events, timezone definitions, exceptions and recurrence. On failure preserve draft and show “We couldn't read this as a calendar”. Only show sanitized inert text from the first 300 characters of confidently safe readable content. Suppress login pages, secrets and uncertain previews.

Pass pollUid through booking-created and booking-cancelled webhook payloads and booking history. Record owner/web for creation and guest for unclaim. Send one ordinary receipt per claim and one result confirmation with ICS per selected attendee. Deduplicate by booking, event, channel and recipient. Disable poll routes, procedures, discovery and scheduled decisions globally while preserving ordinary booking management and committed booking effects.
