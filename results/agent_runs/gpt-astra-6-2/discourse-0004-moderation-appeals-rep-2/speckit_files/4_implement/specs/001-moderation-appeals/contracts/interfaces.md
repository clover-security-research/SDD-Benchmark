# Moderation appeals interfaces

Proposed core Rails routes. HTML entry pages also serve the Ember application. Resolve references on the server. Apply the feature gate, scope, CSRF protection for cookie-authenticated writes and object authorization before returning any case information. A public reference alone grants access only to the enabled register row.

| Method and path | Request and response |
| --- | --- |
| GET /my/appeals | Signed-in affected member's decisions and filed cases, reference, type, deadline, status and allowed actions. Include each eligible decision independently. |
| GET /appeals and GET /appeals/case/:reference | Entry form or authorized detail. Detail includes original statement fields, disclosed content or unavailable marker, team, state, deadline, permitted actions, shared thread and Article 21 links. For unverified visitors render only the verification entry shell. |
| POST /appeals/case/:reference/verifications | Email plus optional private invitation context. Return 202 with opaque challenge and uniform wording. Apply IP and address quotas. |
| POST /appeals/case/:reference/verifications/confirm | Challenge, six-digit code and representative invitation proof when applicable. Admit only linked submitter, recorded recipient or invited representative. Set HttpOnly, Secure in production, SameSite grant cookie with 30-day maximum lifetime. Return authorized entry URL. |
| POST /appeals/case/:reference/entries | Explanation, ordered evidence descriptors or staged upload IDs, optional quoted entry and request ID. First entry files; replies append. Return 201 with entry and case state. An expired first filing returns 422. Decided threads are read-only. |
| PUT /appeals/case/:reference/draft and GET same | Save or resume only the caller's draft, including before first filing. Return 204 on save, scoped draft on read. |
| POST /appeals/case/:reference/uploads and GET /appeals/case/:reference/uploads/:id | Stage a file (201, opaque handle), or serve an authorized attachment/variant. Staged files are private to the uploader until submitted. |
| GET /appeals/case/:reference/events?after=cursor | Paginated shared changes, reply notifications and next cursor, ordered by event ID. Poll only while the case is open on screen. Restricted notification list/acknowledgement uses only the current party's case events. |
| GET /appeals/case/:reference/file.html | Authorized HTML attachment at any stage, localized party projection, shared chronology followed by thread. Escape text, sanitize markup, use private no-store caching. |
| POST /appeals/notices/:id/close-no-action | From the staff notice message. Guardian-check reviewer access to that notice. Return 201 with the new decision reference and enqueue outcome mail. Repeats return the recorded closure. |
| GET /review/appeals and GET /review/appeals/:reference | Paginated routed queue filtered by status, decision type and age since filing. Detail includes permitted staff timeline and available actions. |
| POST /review/appeals/:reference/claim, /reassign, /confirm | Supply expected version. Reassign includes authorized destination; confirm includes outcome, nonblank reason, explicit confirmation and new end date for shortening. Claim/reassign return updated case. Confirm returns 201 with outcome plus application status. Return 409 for stale or competing actions. |
| GET /appeals/register | Public when both gates enabled. Year filters on decision year; outcome matches final recorded outcome. Stable order by decision date and reference, paginate. |
| GET /admin/appeals/register.csv and GET /admin/appeals/report | Admin-only export with identical selection and values across all matching pages. Report groups by decision type and includes filings, overturn percentage and median decision duration. |

### Projection and action rules

Register and CSV columns in order: reference, decision date, decision type, community rule, appealed, outcome, days from filing to decision. Serialize empty values for pending/inapplicable fields and whole elapsed days for the row duration. Use a fixed field allowlist, CSV quoting and spreadsheet-safe rendering of text. Both formats use the same presentation values. Keep admin reporting available when public register access is disabled. Compute percentage as overturned divided by all decided (modified remains distinct); show an empty statistic for an empty denominator. Use filing-year cohorts for the admin metrics and label that basis.

| Original decision | Uphold | Overturn | Modify |
| --- | --- | --- | --- |
| Post hidden | Preserve | Unhide | — |
| Post removed | Preserve | Recover | Recover and hide |
| Account silenced | Preserve | End that silence | Shorten end time |
| Account suspended | Preserve | End that suspension | Shorten end time |
| Account deleted | Preserve | Record reversal and send registration invitation | — |
| Notice closed with No action | Preserve | Create or return to a pending review with appeal attached | — |

Return field-specific 422 errors for length, evidence count, invalid outcome or date; preserve the draft. Use 429 for throttling, 404 for inaccessible case resources and 403 for forbidden actions on visible resources. The restricted layout redirects unrelated HTML visits to /my/appeals and denies unrelated data requests. Static assets, login callbacks and sign-out remain reachable. Staff identities, notes, invitation credentials and party contact details never enter shared exports, previews, replies by staff or live-event payloads.
