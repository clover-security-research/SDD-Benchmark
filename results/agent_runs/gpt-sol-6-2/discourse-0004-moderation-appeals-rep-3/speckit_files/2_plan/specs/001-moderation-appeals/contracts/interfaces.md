# Browser and HTTP contracts

Routes below are proposed Rails and Ember interfaces. JSON uses core Rails serialization. State-changing browser requests use the normal CSRF protection. Each private operation resolves the case from the URL and authorizes the actor and operation together. Private responses, including files and errors, use no-store caching.

| Method and path | Actor and behavior |
| --- | --- |
| GET /my/appeals | Signed-in affected member, including appeal mode. Lists their eligible and historical decisions with status, deadline and available actions |
| GET /appeals/cases/:reference | Private case view for an authorized party or eligible reviewer. A neutral verification entry is available before accountless access |
| POST /appeals/verification | Accepts reference and email plus invitation secret when applicable. Returns neutral 202 for a well-formed request. Only eligible identities or valid invitation flows receive codes |
| POST /appeals/verification/confirm | Accepts challenge token and six-digit code. On success issues the scoped 30-day browser cookie and returns 204. Redeems applicable invitations atomically |
| POST /appeals/cases/:reference/invitations | Authorized party requests a single-use private invitation link, returned with 201 |
| POST /appeals/cases/:reference/submissions | Authorized party files with text and evidence entries or replies to a filed case. Authorized reviewers can reply using the team identity. Returns 201 and the shared submission projection |
| GET, PUT, DELETE /appeals/cases/:reference/draft | Case and principal scoped draft read, save and clear. Read returns 200, writes return 204 |
| POST /appeals/cases/:reference/uploads | Stages a private upload for this case and principal, returns 201 and a staging identifier |
| GET /appeals/cases/:reference/uploads/:id | Only authorized staged owner or shared evidence reader as applicable |
| GET /appeals/cases/:reference/download | Authorized party downloads the HTML case record with the same shared projection as the browser |
| GET /review/appeals | Authorized reviewer list with state, decision type and filing age filters, stable pagination and scoped counts |
| POST /review/appeals/:reference/assignment | Pickup by eligible reviewer, reassignment by authorized admin or appeals group member. Returns 200 with current assignment |
| POST /review/appeals/:reference/decision | Eligible reviewer confirms outcome, shared reason and optional earlier end date. Returns 200 with final decision and pending application state |
| POST /dsa/notices/:id/no-action | Authorized notice moderator closes the notice and records the no-action decision. Returns 201 with decision reference |
| GET /appeals/register | Anonymous when register and appeals are enabled. Optional year and outcome filters, including unappealed and pending categories |
| GET /admin/appeals/register.csv | Admin-only yearly export with required year and the register's fixed column order |
| GET /admin/appeals/metrics | Admin-only dashboard data by type with filed counts, overturned percentage among decided appeals and median time to decision |

Use 422 for invalid fields, 409 for incompatible concurrent transitions and 429 for verification limits. Use a uniform private-resource response for unknown or inaccessible references. Disabled surfaces return 404. Appeal-only sessions redirect unrelated document navigation to My appeals and deny unrelated API operations and subscriptions.

The shared case representation includes decision facts, rule, date, permitted account and content, deadline, status, team-signed conversation, evidence, outcome and application marker. It includes configured Article 21 links. Reviewer history extends this with original actors, flag details, scores, staff notes, assignments and application failures. Derived staff-only metadata stays outside shared delivery. Route precedence reserves the static Appeals tab before the existing dynamic reviewable child.

The public projection contains reference, decision date, decision type, public rule label, appealed indicator, outcome and completed filing-to-decision days. Use blank values where a field is inapplicable and escape cells for spreadsheet safety. Private case records do not use public cache keys.

## Application contract

| Original decision | Overturn | Modify |
| --- | --- | --- |
| Post hidden | Unhide the original hide | Unavailable |
| Post removed | Recover the original removal | Recover and hide |
| Silence or suspension | End the original restriction | Shorten the original restriction, ending immediately if the new end passed |
| Account deleted | Record reversal and invite the former member to register | Unavailable |
| No action on notice | Return the content to review with the appeal attached | Unavailable |

Uphold records the result and preserves the moderation action. Expired and superseded actions record the correction without changing independent moderation. Repeated execution preserves the same results and suppresses duplicate queue entries, invitations and notifications.
