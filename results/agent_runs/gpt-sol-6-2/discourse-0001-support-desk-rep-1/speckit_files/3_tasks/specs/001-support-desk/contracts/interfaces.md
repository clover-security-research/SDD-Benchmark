# Support Desk Interface Contracts

## Email and inbox

Ticket mail subjects start with `[SD-1042]` using the actual reference. Preserve normal group/site mail transport and reply addressing. Resolve target desk via inbound address or validated reply routing. Within that desk prefer valid headers, then exactly one distinct case-insensitive subject token with a hyphen or space and optional brackets. Require current ticket access to follow a match. Ambiguous and unauthorized matches fall through to isolated normal intake. Preserve normal mail loop prevention. Matched auto-generated messages and bounces produce staff-only records and suppress commands, invitations, customer acknowledgements and lifecycle updates.

Only an exact account email match with affirmative authentication from the configured trusted mail path and current desk authority enables staff commands. Generic inbound acceptance alone is insufficient. Consume leading lines for `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username`, `#assign me` and `#macro <name>`. Strip those lines, add private feedback for invalid or unknown commands, and keep supplied and macro-generated reply bodies private under `#note`. External text remains intact. Add eligible identities from From/To/CC after accepting the message, subject to staged cap and exclusions. Invitations use oldest-first public history and recipient-specific sign-in.

Existing staff inbox lists show reference, status, priority, assignee and SLA. Topic view supplies public reply, desk-scoped note, editing controls, participants, macros and staff PDF. Agents and leads require current desk access. Admin settings manage desk creation, groups and delegations. Lead settings manage desk policies and bulk conversion. Desk reporting displays status, SLA and first-response metrics with lead/admin-only agent CSAT.

## Portal

| Interface | Behavior |
| --- | --- |
| GET /support, POST /support/sign-in | Render email entry and always return the same submission acknowledgement. Queue one 30-minute link for an eligible address. Rate-limit email and client requests without exposing eligibility |
| GET /support/redeem, POST /support/redeem | Render a confirmation form from the link, then exchange it once for a secure HttpOnly SameSite portal cookie scoped to /support. Protect with CSRF and redirect to a clean URL after redemption |
| GET /support/my | Return at most 30 currently accessible tickets, sorted by public update descending, then ticket ID descending. Use an opaque continuation cursor and include reference, subject, status and last public update |
| GET /support/my/:reference | Public history, attachments and permitted actions. Return 404 for missing or inaccessible references. Apply the same fields and policy to JSON representation |
| POST /support/my/:reference/replies and /solve | Authenticate session, validate CSRF, lock and recheck membership, then commit via shared services. Replies identify the sender and can return the successor reference |
| POST /support/my/:reference/participants and DELETE /support/my/:reference/participants/:id | Requester-managed membership with an invitation on add. Return 201 with participant data on add and 204 on removal |
| GET /support/my/:reference/attachments/:id | Verify current membership and public source post before streaming from private storage. Direct links to revoked or private resources return 404 |
| GET /support/rate, POST /support/rate | Good/Bad links carry a signed recipient/cycle/choice token. Show selected choice and optional comment, then commit on form submission to avoid mail scanners recording votes |

Unauthenticated HTML flows go to sign-in and structured responses return 401. Set private no-store on identity-bearing responses, downloads and token pages. Set a no-referrer policy on token pages. Shared messages and public assets contain no private history or recipient-specific data.

## Programmatic access and workflow events

Use existing `add_api_key_scope` registration as in `plugins/discourse-data-explorer/plugin.rb`. Desk-bound read and write scopes each also require the authenticated principal's current desk permission. Filter every lookup by desk and validate action-specific permissions. Staff responses include ticket reference, lifecycle fields, requester and participants, tags, SLA and file metadata.

| Method and route | Result |
| --- | --- |
| GET /support-desk/desks/:desk_id/tickets.json | Paginated staff ticket summaries |
| GET /support-desk/desks/:desk_id/tickets/:reference.json | Authorized ticket detail |
| PUT /support-desk/desks/:desk_id/tickets/:reference.json | Validated field update and current ticket representation |
| POST /support-desk/desks/:desk_id/tickets/:reference/macros/:macro_id/apply.json | Ticket representation and operation outcome |
| POST /support-desk/desks/:desk_id/tickets/:reference/notes.json | 201 with authorized note metadata |

Return standard Discourse authentication and permission errors, 404 for inaccessible resources, and 422 for invalid actions. Accept an idempotency key for repeatable write clients, scoped by actor and operation, and reject key reuse with conflicting content.

Publish committed ticket events with event ID, desk ID, ticket ID, reference, event kind, effective actor, timestamp and relevant structured changes. Register a versioned Workflows trigger through existing plugin extension points when available. Event payloads exclude customer message bodies, token values and private file URLs. Deduplicate dispatch by event ID and use current permissions for downstream actions.

## Linked downloads

Seed exact host entries for drive.google.com, docs.google.com, dropbox.com, www.dropbox.com, dl.dropboxusercontent.com, 1drv.ms, onedrive.live.com, we.tl, wetransfer.com, box.com and app.box.com. Allow explicitly configured organization hosts and provider destinations only when site policy also allows them. Validate every hop and final connection, enforce the streamed 250 MB limit, and retain the original URL. Staff notes contain failed URL and reason. Attempts are scheduled at initial failure +5 and +30 minutes for transient errors.
