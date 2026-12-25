# HTTP and presentation contract

Paths are relative to the site base. GET pages serve Ember shells and corresponding .json reads. Use Rails CSRF protection on writes, strong parameters, Guardian checks and no-store responses for private data. Inactive surfaces return 404. Hide inaccessible cases and files with 404, deny forbidden actions with 403, stale transitions with 409, invalid input with translated 422 field errors and throttling with 429. Never return private bootstrap data to an unverified visitor.

## Entry and conversation

| Method and path | Inputs and result |
| --- | --- |
| GET /my/appeals | Affected member's eligible decisions and existing cases, newest first, with deadline, reference, state and available actions |
| GET /appeals and GET /appeals/case/:reference | Reference entry and verification shell, or authorized case detail |
| POST /appeals/case/:reference/challenges | Email → 201 opaque token with generic acknowledgement |
| POST /appeals/case/:reference/verification | Token, email, six-digit code → 204 with browser grant. Uniform failure for wrong, expired or consumed codes |
| GET or PUT /appeals/case/:reference/draft | Own text and evidence IDs. PUT returns 201 on creation or 200 with saved draft |
| POST /appeals/case/:reference/uploads | Multipart file → 201 private staged ID and safe display name |
| POST /appeals/case/:reference/preview | Text or local quote URL → 200 sanitized preview for this case only. Resolve again on submission |
| POST /appeals/case/:reference/submissions | Client ID, text, ordered evidence array of upload IDs or URLs → 201 submission and appeal status, 200 for identical replay |
| GET /appeals/case/:reference/files/:id | Authorized case-bound bytes with safe disposition and MIME handling |
| GET /appeals/case/:reference/file.html | Downloadable HTML with ordered timeline then thread and evidence, including after closure |
| GET /my/appeals/notifications | Only the member's case notifications with case links |
| POST /dsa/notices/:id/no-action | Authorized notice PM staff supplies facts and rule where applicable. Resolve reported post, record once, send outcome after commit, return 201 with reference or 200 on replay |

Case detail includes type, rule, facts, original date, account, frozen content, deadline, status, settlement links, allowed actions, outcome and application state. Resolve relative and same-host topic links to the opener or specified post, including retained hidden/deleted content. Show unavailable placeholders for missing targets. Count explicit evidence and composer-generated quotes together. Preserve drafts on validation failure.

Use the same audience projection for JSON, HTML, previews, messages and files. Render staff as site or category team. Strip actor IDs, profile links, avatars, signatures, original staff filenames and identifying metadata from party output. Sanitize embedded markup and remove active content in downloads. Provide safe derivatives for staff attachments, withholding unsafe originals. Keep notes, flaggers, internal errors and staff identities in reviewer views only. Default dual-role participants to party view on case links. Staff access requires an independently authorized review context.

## Review

- GET /review/appeals accepts status, type, age in days (minimum since filing) and cursor. Return scoped rows and next cursor. GET /review/appeals/:reference includes full staff timeline, assignee, eligible actions and application details. Admin user pages link to related reviews by affected user ID.
- POST /review/appeals/:reference/claim and PUT /review/appeals/:reference/assignment (assignee_id) return 200 updated review. Only admins or configured appeals group can reassign. Routed members and admins can claim. Original actors cannot be assigned, claim or decide.
- POST /review/appeals/:reference/decision requires confirmed=true, nonblank reason, outcome and revised_end_at only for shortening. Return 200 with recorded decision and actual application status. Disable invalid options in UI and enforce the same matrix server-side.

| Type | Overturn | Modify |
| --- | --- | --- |
| Hidden | Unhide | Forbidden |
| Removed | Recover | Recover then hide |
| Silence or suspension | End | Shorten to now or later, strictly before current active end |
| Deleted account | Record reversal and invite re-registration | Forbidden |
| No action | Create or reopen review with staff-only appeal link | Forbidden |

Uphold preserves every measure. Show “Outcome applied” only after successful processing. Display pending and failed distinctly.

## Transparency

GET /appeals/register accepts optional year and outcome, plus cursor. GET /admin/appeals.csv streams all matching rows. Both use descending decision date and sequence and exactly these columns in order: reference, decision_date (ISO local date), type, community_rule (configured ground only), appealed (boolean), outcome (uphold, overturn, modify), elapsed_days. Leave absent cells blank. Escape CSV formulas. Register toggle affects only public access.

GET /admin/appeals.json returns filed count, 100 × overturned / decided and median elapsed days among decided cases per type for the same selection. Empty denominators yield null. Both admin routes require admin status.
