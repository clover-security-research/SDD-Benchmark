# Support Desk interfaces

## Customer portal

Serve HTML and corresponding `.json` representations from the same authorized queries. All personalized responses and downloads use private, no-store caching. Use an HttpOnly, Secure, SameSite support cookie scoped to /support for 30 days. Require same-origin CSRF protection on session mutations. Never issue a forum cookie or record active-user credit.

| Method and route | Behavior |
| --- | --- |
| GET /support, POST /support/sign-in | Show email form. Rate-limit requests. Always return the same acknowledgement and queue eligible mail asynchronously. |
| GET /support/redeem, POST /support/redeem | Display confirmation then atomically consume the single-use 30-minute link and establish the support session. Keep tokens out of logs and referrers. |
| GET /support/my?page=N | Return tickets, page and next-page metadata. Each row contains reference, subject, status and last update. Include Closed, 30 per page, newest created first. |
| GET /support/my/:reference | Return ticket summary, current participants and chronological public posts with author, timestamp, text and scoped attachment links. |
| POST .../:reference/replies, POST .../:reference/solve | Requester or current participant only. Create one authored reply (201) or transition to Solved (204). |
| POST .../:reference/participants, DELETE .../:reference/participants/:id | Requester may add or remove a colleague. Record the membership event and schedule one invitation per new enrollment. |
| GET .../:reference/files/:id | Resolve file through a public post of this ticket, recheck current membership and stream. |
| GET /support/feedback, POST /support/feedback | Recipient-bound Good/Bad links open a minimal page which submits the chosen rating in one user click, with optional subsequent comment. Keep GET side-effect free for mail scanners. Validate token, membership and episode on submission. |

Require live requester/participant membership on every ticket operation. Return 401 for missing session, 404 for inaccessible ticket/file, 403 for an unavailable action on a visible ticket and 422 for invalid input. Branding on signed-out shared entry uses a site fallback, with desk branding when context is authorized.

## Agent and integration surfaces

Admin-only provisioning selects an incoming group and staff groups. Leads edit service policy, branding, trusted hosts, shared timed rules and run selected conversion. Agents manage ticket fields, participants and shared macros in desk-scoped inbox, sidebar and composer controls. Show last editor, status counts, breaches, first-response durations and permitted feedback aggregates. Site admins work across desks, leads compare staff within their desk and agents see only their own individual satisfaction. Staff-only export authorizes desk access at generation and download.

Integration base `/support-desk/api/desks/:desk_id`. Require authenticated staff user, current desk authority and explicit API key scope on every call. Reject unscoped/global credentials on this surface. UI uses forum session, CSRF and the same service policies through staff routes.

| Method and relative path | Scope | Input and response |
| --- | --- | --- |
| GET tickets, GET tickets/:reference | support_desk:read | Paged summaries or desk-authorized detail, including status, priority, assignee, due time, requester, participants, tags and linked files |
| PATCH tickets/:reference | support_desk:write | Whitelisted status, priority, tags and eligible assignee. Return updated detail. |
| POST tickets/:reference/macros/:id/apply | support_desk:write | Desk macro and Idempotency-Key. Return applied operation and history ID. |
| POST tickets/:reference/notes | support_desk:write | Nonempty body and Idempotency-Key. Return created staff-only post (201). |

Use 409 for conflicting reuse of a key. Emit committed internal ticket events carrying event ID, desk/ticket IDs, actor, trigger, change and timestamp. Workflow consumers use site authority for subsequent operations. No external callbacks.

## Mail, macros and files

1. Normalize verified primary/secondary sender addresses under group mail rules. Stage unknown customers within site limits. Route by addressed desk and match sent/received reply headers first, otherwise case-insensitive bracketed, dashed or space-separated reference. Conflicting subject yields to matching header. Ambiguous, absent or unauthorized matches open a separate request without prior history. A claimed sender never grants disclosure. Recognized notices log against a matched ticket only, with no invitations, commands or replies.
2. Only verified staff, including forwarders, can submit leading command lines. Support #note, #status pending/on-hold/solved, #priority low/normal/high/urgent, #assign me/@username and #macro followed by a desk name of the macro. Strip staff commands, report unknown commands privately and validate named assignees. Preserve customer lines. Do not enroll staff by virtue of sending. Acknowledge new requests and bracket the stable reference in all ticket mail subjects.
3. From accepted customer From/To/CC, resolve eligible identities once under the staged-user cap. Exclude requester, current participants, desk staff, inbox and site reply addresses. Invite with oldest-first public history, guarded attachment links and sign-in. Subsequent public correspondence includes current customers. Suppress overlapping native notifications. Send solve mail with reference-named PDF and recipient-specific feedback links. Staff PDF adds whispers and their attachment references.
4. All four macro paths expand {{requester.name}}, {{ticket.reference}}, {{agent.name}} and {{ticket.subject}} using the applying actor and current ticket. Accept status, priority, tags, self/named assignment, group grant via the standard group picker, and internal note actions. Rules act as desk system author and use explicit grants. Report ineligible self-assignment privately. A macro persists after its author leaves.
5. Only accepted customer mail triggers fetch. Seed drive.google.com, docs.google.com, dropbox.com, www.dropbox.com, dl.dropboxusercontent.com, 1drv.ms, onedrive.live.com, we.tl, wetransfer.com, box.com and app.box.com. Follow only approved provider redirects, validate each URI and connection, retain TLS verification, cap redirects, time, actual streamed bytes and temporary storage. Keep original link. Publish one complete protected upload as sender. Record sanitized URL and failure reason privately and retry at initial failure +5 and +30 minutes. Stop on success. Partner hosts files.northwind.lan and share.it.fernhill.ac.uk require exact desk trust and admin approval for any private destination.
