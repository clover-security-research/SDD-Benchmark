# Interfaces — Moderation appeals

Proposed core Rails routes and Ember screens. Standard Discourse session and CSRF handling applies to browser mutations. Case access uses the typed principal and authorization in the [data model](../data-model.md).

| Interface | Contract |
| --- | --- |
| GET /my/appeals | Member list of eligible decisions and filed cases with reference, deadline, status and available next action. Eligible suspended members receive the restricted appeals shell. |
| GET /appeals and GET /appeals/case/:reference | Entry form or case page. Authorized parties receive the decision type, rule, facts, date, affected account, permitted decision-time content, deadline, case status, shared conversation and configured Article 21 links. Unverified visitors receive the verification entry form. Use browser-preferred supported locale with site-default fallback for accountless users. |
| POST /appeals/case/:reference/verification and POST /appeals/case/:reference/verification/confirm | Accept email and private invitation where required, then challenge ID and code. Issue an opaque browser grant after successful verification. Use a generic acknowledgement for challenge requests and generic errors for rejected or expired codes. |
| POST /appeals/case/:reference/appeal | Accept explanation and ordered evidence. Return 201 with case reference on creation, 200 with the existing case for an authorized concurrent duplicate, and 422 for ineligible timing or invalid content. |
| POST /appeals/case/:reference/submissions | Accept reply and evidence while open. Return 201 with the party-safe submission. |
| Case-scoped drafts, uploads, previews and notifications | Use GET/PUT/DELETE for drafts, POST and authorized GET for uploads, GET for safe external previews and the case feed, and POST for read acknowledgement. The restricted shell uses these endpoints and supports ordinary composer formatting and authorized quotes. |
| POST /appeals/case/:reference/invitations | Allow an authorized party to create a private invitation. Decision messages may contain the same kind of invitation. Remove secrets from page URLs after redemption and keep them out of logs, analytics and referrer headers. |
| GET /appeals/case/:reference/download | Return an HTML attachment containing the shared timeline and conversation for authorized parties and reviewers, using sanitized rendering and protected case links. |
| GET /review/appeals and GET /review/appeals/:reference | Authorized routed reviewers and admins can filter by status, decision type and filing age. Case detail contains a staff timeline with original flags, scores, review history and notes, statement, assignments, joins, submissions, evidence, decision and application events. |
| POST /review/appeals/:reference/pick-up, /reassign and /decide | Pick-up requires current routing eligibility or admin role. Reassign requires appeals group membership or admin role and a valid destination. Decide requires current independent assignment, explicit confirmation and a reason. Accept an earlier end timestamp only where the matrix permits Modify. Return 409 for stale assignment or concurrent decision and 422 for invalid outcome inputs. |
| GET /appeals/register | Public, paginated projection with optional UTC decision year and outcome filters. Outcome choices cover uphold, overturn, modify and no decision, including unappealed rows in the last choice. |
| GET /admin/appeals/export.csv and GET /admin/appeals | Admin export streams matching register rows and fields across all pages. Dashboard groups filed counts, overturn percentage and median resolution time by decision type. |

Case-level reads and writes scope by decision and current access. Return 404 for inaccessible private objects and 403 for restricted actions on visible objects. Send private case responses with no-store. In appeal mode, ordinary HTML navigation redirects to My appeals and ordinary API/actions return 403. Restrict bootstrap, uploads, drafts, notifications and live updates to the permitted case surface. Recheck current status and eligibility across requests, including at the filing deadline, case closure and suspension end.

## Outcome application

| Original action | Overturn | Modify |
| --- | --- | --- |
| Post hidden | Unhide the appealed hide | Unavailable |
| Post removed | Recover the appealed removal | Recover and hide atomically |
| Silence | End the appealed silence | Set an earlier end date |
| Suspension | End the appealed suspension | Set an earlier end date |
| Account deleted | Record outcome and send a registration invitation | Unavailable |
| Notice closed with No action | Return content to review with the appeal linked | Unavailable |

Uphold leaves the action in place. Submissions, the decision reason and application status appear under category or site moderation team attribution where authored by staff. Display pending, retrying or could not apply until app state confirms success. Notify member parties through notifications and accountless parties by email. Schedule accountless reply digests at most once per hour per recipient across cases, with authorized case links.

## Admin settings

Use core site settings for built-in appeals (default off, requires DSA reporting), appeals group (moderators), category routing (on), filing window (180 days, minimum 180), public register (on when appeals are enabled) and the Article 21 link list. Use validated safe URLs and translated labels. Give admin access to the GA enablement notice on sites with existing appeal email instructions.
