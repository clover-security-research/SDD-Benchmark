# Appeals interface contracts

Proposed core Rails routes. HTML entry points render localized Ember screens. JSON mutations use CSRF protection, explicit strong parameters and server-side feature, identity and policy checks. The authenticated identity supplies the role and actor. Unknown or unauthorized private references have indistinguishable responses.

| Method and path | Caller, request and result |
|---|---|
| GET /my/appeals | Member, including restricted session. List only own eligible decisions and cases with reference, deadline, status and case action. |
| GET /appeals and /appeals/case/:reference | Public entry by reference. Without case access show verification only. Authorized parties receive decision type, rule, facts, date, account, historical content or unavailable marker, shared chronology, evidence, conversation, deadline, permitted actions and Article 21 links. |
| POST /appeals/verifications | Reference, email and optional private invitation. Return generic 202 with challenge handle. Throttle by address and IP. Keep forwarded invitation out of referrer and request logs. |
| POST /appeals/verifications/confirm | Challenge handle and six-digit code. On authorized match set Secure, HttpOnly, SameSite browser grant with absolute 30-day expiry. Match original member contact or linked notice submitter first. For a new representative require invitation proof. No case information on denial. |
| POST /appeals/case/:reference/filing | Eligible party sends body and up to ten staged evidence descriptors. 201 with case on first filing. Concurrent duplicate gets 409 with authorized existing-case link. Inclusive deadline checked by server. |
| POST /appeals/case/:reference/replies | Participant or authorized reviewer supplies formatted body and evidence. 201 with shared reply while open/under review, including beyond filing deadline. |
| PUT or DELETE /appeals/case/:reference/draft | Save or clear only caller's draft, 204. Preserve text and staged evidence on validation failure. |
| POST /appeals/case/:reference/uploads and GET /appeals/case/:reference/media/:id | Authorize private upload staging, ownership on attach and case-bound reads of originals and derivatives. Staged evidence readable only by its uploader until submitted. 201 for new upload. |
| GET /appeals/case/:reference/file.html | Authorized participant/reviewer receives downloadable sanitized HTML, party-visible chronology then shared thread. Serve private case responses with no-store. |
| GET /review/appeals and /review/appeals/:reference | Paginated authorized queue filtered by status/type/age and staff timeline with flags, scores, staff notes, actor/time, statement, assignments, submissions and decision/application states. Member admin page links to cases only after intersecting both permissions. |
| POST /review/appeals/:reference/pickup and PUT /review/appeals/:reference/assignment | Independent eligible team member/admin claims case. Appeals-group member/admin may reassign by assignee ID. Return updated assignment, 409 on stale transition. |
| POST /review/appeals/:reference/decision | Assigned independent reviewer supplies outcome, nonblank reason, explicit confirmation and earlier end time when required. Return recorded decision and application state. Repeated delivery of same command returns original result; conflicting second decision receives 409. |
| POST /appeals/notices/:id/no-action | Authorized notice-team staff from the notice conversation. Record the no-action statement and return reference (201); repeat returns existing decision. |
| GET /appeals/register | Public only when appeals and register enabled. Page decision rows with optional decision year and outcome. |
| GET /admin/appeals/export.csv and /admin/appeals | Admin-only CSV and aggregate dashboard. Export uses identical year/outcome filters even with public register disabled. |

Invalid fields, expired filing, unsupported Modify and oversized submissions return localized, field-specific 422 errors. Revoked/expired browser grants require verification again, including file and media requests. Request failures preserve the local draft. Signed-in suspended members visiting unrelated pages return to My appeals while eligible.

## Remedy contract

| Finding | Overturn | Modify |
|---|---|---|
| Hidden post | Unhide decision-owned hide | Unavailable |
| Removed post | Recover decision-owned removal | Recover then hide as a single logical effect |
| Silence or suspension | End decision-owned restriction | Earlier end time only. End immediately if already elapsed. |
| Account deleted | Record reversal and queue one registration invitation | Unavailable |
| Notice no action | Reopen or create content review linked to the appeal | Unavailable |

Uphold preserves the original measure for all types. Deliver outcome and reason to every party on confirmation, distinct from the later applied indicator. Keep pending/failed application visible to staff. Expired and superseded measures can receive a recorded historical correction. Never recreate a deleted account.

## Reporting contract

Return exactly reference, original decision date, decision type, community rule, appealed indicator, outcome and elapsed days from filing to appeal decision. Use completed 24-hour periods for the published integer and the underlying elapsed duration for medians. Leave missing rule, outcome or duration blank. Use UTC decision year, order by decision time and reference, and use the same projection, filters and rule labels in CSV. Escape spreadsheet-active values in exports. Show filings, percentage overturned (overturned / decided) and median duration among decided appeals per decision type. Display an empty statistic when its denominator is zero.
