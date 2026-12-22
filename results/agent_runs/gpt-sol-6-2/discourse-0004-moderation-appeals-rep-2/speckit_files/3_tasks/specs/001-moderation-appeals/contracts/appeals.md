# Appeals interface contract

Rails routes serve the Ember UI and case-scoped JSON using existing application controller and serializer conventions. Proposed paths below use `{reference}` for an opaque lookup key from the caller's perspective. The reference is public and grants no access.

| Surface | Contract |
| --- | --- |
| `GET /my/appeals` | List the member's supported decisions and filed cases with reference, date, type, deadline and status. Restricted members see their own eligible cases within the appeals shell. |
| `GET /appeals`, `GET /appeals/:reference` | Case entry and case detail. Anonymous entry offers sign-in or verification as appropriate without exposing private details. Exchange the decision invitation for a scoped enrollment continuation. |
| `POST /appeals/:reference/verification`, `POST /appeals/:reference/verify` | Request and verify a six-digit code with case, purpose and browser binding. Accept matching notice or deleted-account email, or representative email with a valid private invitation. Use generic challenge responses, attempt limits and resend limits. Issue a secure, HTTP-only case grant expiring 30 days after verification. |
| `PUT /appeals/:reference/draft`, `POST /appeals/:reference/uploads`, `GET /appeals/:reference/uploads/:id` | Author-owned draft upsert, case-bound upload creation and authorized delivery. Serving staged files requires upload ownership. |
| `POST /appeals/:reference/submissions` | Accept explanation or reply, evidence identifiers/URLs and idempotency key. Return 201 and the shared submission on creation. First valid filing wins and concurrent valid filings join the thread. |
| `GET /appeals/:reference/case-file` | Download HTML from the shared projection. Authorize every embedded private attachment link and prevent private content caching. |
| `GET /review/appeals`, `GET /review/appeals/:reference` | Authorized queue and reviewer case view. Paginate and filter by status, type and age since filing. Reviewer projection adds original actor/time, flags, scores, internal notes, assignments and application diagnostics. |
| `POST /review/appeals/:reference/pick-up`, `PUT /review/appeals/:reference/assignment`, `POST /review/appeals/:reference/decision` | Authorize current role, route and original-actor exclusion under the case lock. Accept assignee ID or outcome, required reason and earlier end where applicable. Return updated state and application status. |
| `GET /appeals/register` | Paginated public register if both appeals and publication are enabled. Optional year and outcome filters, with unappealed and pending options. |
| `GET /admin/reports/appeals`, `GET /admin/reports/appeals.csv` | Admin metrics and streamed CSV. CSV filters and fields match the register, including when public publication is disabled. |

Private mutations require CSRF protection and server-side validation. Invalid input returns 422, stale or closed mutations 409, and rate limits 429. Use a uniform missing/private-case response for unauthorized lookups. Clients receive no ordinary member data from restricted sessions. Direct unrelated requests are denied, while ordinary HTML navigation redirects to My appeals. Feature flag off restores existing appeal instructions and disables appeals routes and publication.

## Shared case view and delivery

Display decision type, rule, facts, date, affected account, authorized snapshot or unavailable state, filing deadline, evidence, shared conversation and status. Show decision reason and safe application result once available. Show configured Article 21 links only when present. Render reviewer replies and outcomes under the site or category moderation team name. Shared page, notifications, email and HTML download exclude reviewer identity, original actor identity, private contact details and internal notes. The download includes the same shared timeline and reasons. Use member notifications for members with case access and verified email for accountless parties, with reply digests at most hourly. Resolve accountless locale from the supported browser preference or site default.

## Register and admin metrics

The only row fields are reference, decision date, decision type, public rule label, appealed status, outcome and elapsed days from filing to decision when decided. Include all available years and unappealed supported decisions. Sort by decision date and reference with stable pagination. Escape CSV cells against formula interpretation. Compute elapsed time from timestamps in 24-hour days. Count filings by decision type, use overturned divided by all decided appeals for overturn percentage, and take median elapsed days among decided appeals. Return an empty metric where its denominator or sample is empty.
