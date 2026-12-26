# Web and event contracts

## Customer area

Serve localized standalone HTML and matching .json from one membership-scoped projection. Set private, no-store and no-referrer headers. Never use forum cookies, current user, activity tracking or shared response caches. Use Secure, HttpOnly, SameSite=Lax cookies scoped to /support, independent CSRF tokens and rate limits. Clear prior rendered history on navigation back or account switch and revalidate.

| Route | Input and result |
| --- | --- |
| GET /support | Email form |
| POST /support | Email, uniform 202 text and asynchronous lookup independent of existence. Send only to an associated address with active membership |
| GET /support/sign-in | Token landing page with automatic CSRF-protected POST to same route for exchange. Strip secrets from logs and redirect to /support/my or fresh sign-in on failure |
| DELETE /support/session | Revoke and clear, 204 |
| GET /support/my | Positive page default 1, 30 per page including Closed ordered by received_at and id descending. Return page, total_pages and tickets with reference, subject, status and last_public_at |
| GET /support/my/:reference | Same summary plus chronological public posts with author, timestamp, sanitized body and authorized attachment links. Requester sees participant controls |
| GET /support/my/:reference/files/:id | Stream only a file associated with a public post in this ticket |
| POST /support/my/:reference/replies | Nonblank raw within site limits, 201 with resulting reference and post as session identity |
| POST /support/my/:reference/solve | 200 with updated status, reject Closed |
| POST /support/my/:reference/participants | Requester supplies email, 201 membership or 200 existing |
| DELETE /support/my/:reference/participants/:id | Requester removes participant, 204 |
| GET /support/feedback | Recipient token and Good or Bad choice open a page that automatically posts the choice once, then offers a comment form |
| POST /support/feedback | Consume recipient capability for rating, issue restricted comment session. Subsequent comment submission updates only that rating. No history access |

Recheck membership on every action including feedback. Missing session redirects to sign-in or JSON 401. Return indistinguishable 404 for absent and inaccessible objects, 403 for forbidden role, 422 for invalid input. Filter public content before pagination, serialization or rendering.

## Staff and integrations

Mount under /support-desk. Require current Guardian desk authority on every request. Staff browser mutations require CSRF. User API keys require explicit desk grant by the acting agent or lead and matching discourse-support-desk:read or :write scope registered via add_user_api_key_scope and allowed at consent. Restrict route matchers to the following API subset. No implicit read from write.

| Method and path under /desks/:desk_id | Scope and payload |
| --- | --- |
| GET /tickets | read, numbered page of 30 summaries with priority, assignee, requester, tags, deadline and breach |
| GET /tickets/:reference | read, summary plus staff history, participants, files and version |
| PATCH /tickets/:reference | write, version and subset of status, priority, tag names and assignee id or null |
| POST /tickets/:reference/macros/:id | write, macro version and idempotency key, apply saved answer and actions once |
| POST /tickets/:reference/notes | write, nonblank raw, create private note |

Return 200 for updates with changed fields only, 201 with created id for notes, 204 for completed actions without content. Scope lookups by desk. Return 401 invalid key, 403 insufficient authority, 404 inaccessible target, 409 stale version or conflicting replay and 422 invalid action. No arbitrary actor, audience or group override.

Browser-only surfaces use the same operations. Admin config creates desks and changes staff groups. Leads and admins configure policy, branding, rules, host trust and historical selection. Agents use the PM panel for fields, participants, private notes, linked files, deadline and staff PDF export. Provide named macro CRUD with last editor and composer toolbar preview. Confirm edited answer and saved actions together once, reject stale versions. Show status counts, missed deadlines, first-response durations and Good/Bad totals. Filter agent breakdowns to self unless lead/admin, including unassigned bucket for leads/admins.

Register optional Workflows ticket triggers after commit for creation, public reply, status, priority, assignment, participation, macro and resolution changes. Emit event id, desk id, reference, type, actor kind/id and UTC time without bodies or file URLs. Deduplicate by event id and reauthorize downstream actions.
