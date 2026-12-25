# Web and integration contracts

Proposed plugin routes. Use scoped queries before lookup, strong parameters, bounded strings and lists, CSRF for cookie writes and escaped localized output. Return 401 for missing authentication, 403 for denied capabilities, 404 for inaccessible objects, 422 for invalid fields and 409 for conflicting state. Creates return 201 with resource, reads and updated representations 200, successful empty mutations 204.

## Staff

Under /support-desk use forum authentication or scoped API keys. Require support_desk:read for GET and support_desk:write for mutations plus current Guardian permission. Leads inherit agent access and admins span desks. Scope nested IDs to the parent. Require an Idempotency-Key for integration creates and actions, replay the original result for identical actor and payload and reject changed payloads under the same key.

| Method and path | Inputs and result |
|---|---|
| POST /desks, PATCH /desks/:id | Admin selects incoming, agent and lead group IDs, activation and automation grant targets. Lead or admin may change only policy, prefix, title, logo and host fields. Return desk and capabilities. |
| POST /desks/:id/conversions | Lead or admin starts conversion, return run ID. GET same path with /:run_id returns counts and review items. |
| GET /desks/:id/tickets | Filter status, assignee, reference and page. Return summaries with topic ID, reference, subject, status, priority, assignee and due time. |
| GET or PATCH /tickets/:id | Detail adds requester, participants, tags, linked files, timeline and scoped posts. Accept status, priority, tag names and nullable assignee ID. |
| POST /tickets/:id/replies or /tickets/:id/notes | Required raw text, optional authorized upload IDs. Return attributed post. |
| POST /tickets/:id/participants, DELETE /tickets/:id/participants/:user_id | Add by email or remove current participant. |
| POST /desks/:id/reviews/:receipt_id | Approve or reject held mail as desk staff. |
| GET or POST /desks/:id/macros, PATCH or DELETE /desks/:id/macros/:macro_id | Name, text, ordered actions per [mail contract](mail.md). Show last editor and site group picker. |
| POST /tickets/:id/applications | Macro ID and optional reply. Return post ID, changes and actor-only errors. |
| GET or POST /desks/:id/rules, PATCH or DELETE /desks/:id/rules/:rule_id | Lead/admin only. Status, positive duration, macro ID and enabled flag. |
| GET /tickets/:id/transcript.pdf | Staff export with all notes and public posts. |
| GET /desks/:id/report | Status counts, breaches and response durations. Restrict satisfaction rows to self for agents, all including unassigned for leads/admins. |

## Portal

Use a standalone layout without forum navigation, authentication callbacks or activity tracking. Set private, no-store responses, no referrer and a separate Secure HttpOnly SameSite=Lax cookie scoped to /support. Rotate on identity change and clear client state. Ignore forum cookies. Apply current requester/participant scope to HTML and .json, including nested resources.

- GET /support renders sign-in. POST /support with email always returns identical 202 body and queues rate-limited lookup. Send only for current access. GET /support/sign-in with token renders a confirmation form. POST consumes the 30-minute grant once and redirects to /support/my with a 30-day session. DELETE /support/session revokes it.
- GET /support/my?page=1 returns 30 newest-first records ordered by creation then ID with reference, subject, status and latest public update. GET /support/my/:reference adds chronological public messages, author, time, files and allowed actions. Show per-desk branding on detail.
- Under that detail path POST /replies with raw text or POST /solve for active cases. Return resulting reference and status, including successor reference after closure. Only requester may POST /participants with email or DELETE /participants/:user_id. GET /files/:id streams only currently authorized public post files without permanent storage URLs.
- Each resolution sends current customers a reference-bearing email with SD-1042-transcript.pdf or equivalent, chronological authors, timestamps and attachment references. Good and Bad links open a minimal page that automatically POSTs the selected choice with a recipient-bound invitation token and CSRF protection. GET has no write effect. Provide manual submit without JavaScript. Recheck membership, deduplicate votes and allow an optional comment via PATCH /support/ratings/:token. Tokens authorize only that invitation.
