# Rails and Ember interface contract

Paths are site-relative. GET serves HTML routes and JSON data via .json unless a file format is specified. Use existing CSRF protection for browser writes, strong parameters, localized errors and private no-store responses. Return 201 with created resource, 200 for reads and updated representations, 204 for empty successful updates. Use 404 for disabled or inaccessible private resources, 403 for forbidden actions on visible cases, 409 for stale transitions, 422 for invalid fields and 429 for throttling. Never serialize secrets, contact lists or internal errors.

## Parties

| Method and path | Input and behavior |
|---|---|
| GET /my/appeals | Affected account only. In-window supported decisions plus unresolved cases, ordered newest first with reference, deadline, status and actions |
| GET /appeals or /appeals/case/:reference | Reference entry or verification shell until admitted. Authorized case returns party projection |
| POST /appeals/verifications | reference, email, optional invitation. Uniform 202 for syntactically valid requests. Limit by IP, reference and email. Send only for eligible basis |
| POST /appeals/verifications/confirm | challenge handle, code. Generic rejection on mismatch or expiry. Set Secure HttpOnly SameSite browser cookie on success and return case URL |
| POST /appeals/case/:reference/invitations | Admitted party creates private share link. Keep token out of logs and referrers, exchange fragment via POST |
| GET or PUT /appeals/case/:reference/draft | Own text and staged evidence only |
| POST /appeals/case/:reference/uploads | Multipart file, return scoped staging id |
| POST /appeals/case/:reference/submissions | request_id, text, evidence array of upload ids or URLs. First filing or reply. Return frozen cards and state |
| GET /appeals/case/:reference/evidence/:id | Check parent and access before streaming each private asset, no public CDN path |
| GET /appeals/case/:reference/file.html | Authorized HTML attachment even after decision. Chronological safe decision and events then full shared thread, evidence and final reason. Escape text and disable scripts |

Party projection includes reference, type, rule, facts, decision date, affected account, decision-time content or missing label, deadline, status, actions, Article 21 links, safe events, paginated thread, outcome, reason and application state. Staff appear solely as site or routed category team, including quotes, filenames, avatar data, mail, notifications and HTML. Use the same cards in staff view. Notify members of replies with case links and guests by linked digest. Final notices specify pending relief or applied result. Use team-authored templates and show application updates in case.

Eligible decision messages and email include reference, deadline, Appeal this decision URL and private delegation option only in recipient-private delivery. No secret in shared PM. Preserve mailbox fallback for chat and disabled mode.

## Staff

| Method and path | Authorization and contract |
|---|---|
| POST /dsa/notices/:id/no-action | Staff authorized for intake PM. Confirm reported target, reasons and confirmation flag. Return new decision and queue dated reporter message |
| GET /review/appeals | Receiving members and admins, scoped before pagination. Filter status, type, min_age_days and max_age_days since filing |
| GET /review/appeals/:reference | Same scope. Shared projection plus flags, flaggers, scores, actions, actors, notes, statement and complete case timeline. Admin account links use same authorization |
| PUT /review/appeals/:reference/pickup | Independent receiving member or admin. Return assignment and state |
| PUT /review/appeals/:reference/assignment | Independent admin or configured appeals group member. assignee_id must qualify. Fallback reassignment authority alone grants no thread access. Return 204 |
| PUT /review/appeals/:reference/decision | Independent assignee supplies outcome, reason, confirmed=true and optional ends_at per [matrix](../data-model.md). Return ruling and separate application state |

Authorized reviewers use the same submission and evidence routes for questions. Restrict private staff timeline to staff endpoint. Expose actions from server policies and recheck on write.

## Transparency

GET /appeals/register supports decision year and outcome (uphold, overturn, modify, pending or unappealed), stable reference pagination. Public only when enabled and publication on by default. Admin-only GET /admin/appeals/register.csv and GET /admin/appeals/report.json use identical validated filters even when publication is off.

Allowlist ordered fields reference, decision_date (UTC ISO date), type, community_rule (controlled label), appealed (boolean), outcome and elapsed_days. Use null or blank for missing values. Escape spreadsheet formulas in CSV. Group report by decision year and type. Count filings, compute 100 × overturned / decided and continuous median of decided elapsed days. Leave empty denominator metrics blank. Compute on unrounded durations and round only display.
