# Support Desk interface contracts

Routes below are proposed engine interfaces. Browser writes require Rails CSRF validation. Worker routes use forum Guardian permissions. Integration routes additionally require the corresponding API scope and effective user's current desk membership, with cross-desk access for admins. Return 403 for a forbidden operation on a visible resource, 404 for inaccessible ticket references, 422 for invalid attributes and 409 for conflicting versions. All checks apply to direct requests.

## Portal

| Route | Request and response |
| --- | --- |
| GET /support | Standalone branded sign-in form. Use site-default branding until the desk is known. |
| POST /support | Submit email. Always return the same 202 acknowledgement and enqueue eligibility lookup. Throttle by IP and normalized address. Mail a 30-minute, single-use link only for a current requester/participant. |
| GET /support/sign-in and POST /support/session | Link opens a confirmation page. POST atomically consumes its token, sets a Secure, HttpOnly, SameSite=Lax signed cookie with Path=/support and redirects to /support/my. Expired or consumed proofs return a fresh sign-in prompt. Scrub token parameters from logs and use no-referrer. |
| GET /support/my?page=N | Numbered pages starting at 1. Return tickets (reference, subject, status, updated_at) and pagination metadata, including Closed tickets. |
| GET /support/my/:reference | Return authorized case header, capabilities, public posts with author/time/body and bound attachments, and current participants as appropriate for the viewer. |
| POST /support/my/:reference/replies | Current requester/participant supplies body and submission key. Create a public post as the portal identity. Return 201 with the post for JSON, redirect after browser success. |
| POST /support/my/:reference/solve | Current requester or participant. Return 204 for JSON after the transition or idempotent repeat. |
| POST /support/my/:reference/participants and DELETE .../participants/:id | Requester adds by email or removes current participant. Return 201 for a new membership, 204 for removal. |
| GET /support/my/:reference/files/:id | Check current membership and public post/file binding, then stream protected bytes. Apply to inline previews as well as downloads. |
| GET /support/ratings and POST /support/ratings | Good/Bad choices in mail carry recipient/solve-cycle proof and selected value. The landing page submits the selection via same-origin protected POST for a one-click browser flow. Provide an explicit submit fallback and an optional comment form. GET alone has no effect on preview/prefetch. Recheck eligibility at submission. |

Every portal page also exposes its equivalent .json URL with the same identity, fields and capabilities. Unauthenticated page visits prompt sign-in, unauthenticated protected JSON returns 401. Send private, no-store on personalized pages, files, JSON, errors and redirects. Render sanitized content with authorized file routes and remove embedded note references and unsafe or unauthorized media URLs.

## Staff and integrations

| Interface | Authority and effect |
| --- | --- |
| Admin desk creation, group changes and conversion | Admin creates one desk per incoming group and controls group bindings and private-destination ceilings. Lead can explicitly convert that desk's existing conversations. Show counts, unresolved identities and resumable progress. |
| Desk configuration | Lead/admin edit SLA, prefix before issuance, hosts, title, logo and close interval with recorded old/new values. Use FormKit and existing group picker. |
| Topic sidebar/composer | Desk workers/admins see case metadata and manage participants. Offer Reply, Internal note and macro selection. Use eligible worker picker for assignment and existing topic tag UI. Named macro library is desk-owned, editable by workers and shows last editor. |
| GET /support-desk/api/desks/:desk_id/tickets and .../tickets/:reference | Scope read. Paginate desk list. Include ticket metadata, staff-visible timeline and allowed actions for the effective worker. |
| PATCH .../tickets/:reference | Scope write. Permit status, priority, eligible assignee and tags. Return updated ticket. |
| POST .../tickets/:reference/notes and .../tickets/:reference/macro-applications | Scope write. Supply body or desk macro ID and operation key. Return 201 with note or application and ordered results. Scope write does not authorize arbitrary group grants. |
| GET /support-desk/tickets/:reference/transcript.pdf | Current agent, lead or admin only. Staff edition includes whispers and their authorized file references. |
| Dashboard | Desk-scoped counts by status, overdue SLA and first-public-response durations. Filter individual CSAT in the query: agent sees self, lead sees desk, admin sees authorized cross-desk aggregate and drilldown. |
| Committed ticket event | Internal versioned workflow trigger with event ID, ticket/desk IDs, change type, actor and timestamp. Consumers deduplicate on event ID and authorize any subsequent read/action. |

## Mail and macro behavior

Resolve the receiving desk before matching In-Reply-To/References against its messages. A valid header wins over a subject hint. Match bracketed, hyphenated and space-separated prefix/number forms case-insensitively. Only verified workers and current correspondents can join the referenced case. An unrelated sender starts a new case subject to normal inbox admission, with no referenced history. Do not apply unknown-sender rejection to an authorized subject fallback.

Verified workers' leading command block accepts one command per line: `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign me|@username`, and `#macro <name>`. Preserve order, strip the block, report unknown commands privately and stop parsing at the body. Attribute forwarded content to the worker. Customer text is literal. Observe Auto-Submitted, X-Autoreply and bounces before processing commands, participants or status.

Expand only `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`. Macro actions set status/priority, add tags, assign, grant requester group membership or post a note. Execute optional public reply and ordered saved actions under a single operation key. For a scheduled run use the desk system author, require a named eligible assignee for assignment, and validate the rule's delegated grant authority at run time. Use GroupMemberAdder and its group history entry; an existing membership is an idempotent success.

Every ticket email subject includes the bracketed reference. New public correspondents receive the chronological public history, protected attachment links and their own portal sign-in link. Skip requester, existing participants, workers, desk and reply addresses during discovery from From/To/CC. A solved recipient receives the public PDF named for the reference and their rating choices. Send separate recipient messages. Never put a staff PDF, whisper excerpt or note-file URL in customer mail.
