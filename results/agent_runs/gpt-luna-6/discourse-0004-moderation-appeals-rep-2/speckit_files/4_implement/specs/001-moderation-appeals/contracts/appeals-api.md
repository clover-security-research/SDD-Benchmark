# Appeals API Contract

This contract describes the feature's application-facing HTTP/JSON interface. Route names are proposed REST paths for planning and can follow the nearest existing Discourse route convention during implementation. All state-changing browser requests require standard Discourse CSRF protection. JSON errors use the standard Discourse error envelope.

## Shared rules

- All appeal endpoints require `dsa_reporting_enabled` and appeals enabled, except the existing DSA reporting endpoints, which remain available according to current behavior.
- Every case read/write checks party access or current reviewer eligibility on the server. An unknown reference and a reference the caller cannot access return the same not-found response to avoid case enumeration.
- Reviewer assignment and individual reviewer identity are private. Party-facing messages and outcomes expose the assigned moderation team as author.
- Request validation failures return `422`; unauthenticated signed-in-only operations return `401`; failed verification returns a generic `422`; expired appeal filing returns `409` with `appeal_window_closed` and still permits case reads.
- List endpoints paginate and return a `meta` object with pagination counts/cursors. Case-private serializers never serve the public register.

## Party and case endpoints

| Method and path | Access | Request / response |
|---|---|---|
| `GET /my/appeals` | Signed-in affected member; suspended member only while in the appeals-only grant | Returns the member's eligible and filed cases, references, decision summaries, statuses, deadlines, and filing availability. |
| `GET /appeals/:reference` | Affected member, verified case party, or authorized reviewer | Returns case reference/status, decision snapshot, deadline, shared conversation page, shared evidence, and party-visible outcome. Individual reviewer and internal-note data are omitted. |
| `POST /appeals/:reference/access-codes` | Anonymous or accountless | `{ email }`; normalizes and rate-limits email/IP; sends six-digit verification code. Returns `202` and an opaque challenge token. Response does not reveal whether the email matches the notice. |
| `POST /appeals/:reference/access-codes/verify` | Anonymous or accountless | `{ challenge_token, email, code }`; returns `200` with a case-scoped access grant cookie and a party view. Invalid/expired codes return generic `422`; bounded attempts and challenge expiry apply. |
| `POST /appeals/:reference/parties` | Caller with valid case-scoped grant | `{ email }` if not already verified, or no body for an already verified account; admits matching notice submitter or representative and returns party role. The verified email challenge flow may precede this call. |
| `POST /appeals/:reference/submissions` | Case party | `{ body, evidence: [...] }`; creates an appeal/reply. Initial appeal body is 50–20,000 characters and accepts at most 10 evidence items. Returns `201` with the new party-safe submission and evidence. |
| `GET /appeals/:reference/draft` | Draft author party | Returns the caller's private draft or an empty draft. |
| `PUT /appeals/:reference/draft` | Draft author party | `{ body, evidence: [...] }`; upserts the private draft and returns it. Does not publish a timeline message. |
| `GET /appeals/:reference/evidence/:id/download` | Case party or authorized reviewer | Streams the referenced upload only after a fresh case authorization check. |
| `GET /appeals/:reference/download` | Case party or authorized reviewer | Downloads a case file containing the decision history and conversation available to that role. Content type and filename identify the export format. |

Evidence input supports `{ type: "forum_post"|"forum_topic", url }`, `{ type: "external_link", url }`, or `{ type: "upload", upload_id }`. Forum snapshot failures return an `unavailable` evidence item and do not reject a valid appeal. External links are validated and retained but not fetched server-side.

## Reviewer endpoints

| Method and path | Access | Request / response |
|---|---|---|
| `GET /review/appeals` | Eligible moderator/reviewer | Filters by `status`, `decision_type`, `age`, category/team and pagination. Returns case references and reviewer queue summaries. |
| `GET /review/appeals/:reference` | Assigned or otherwise authorized reviewer in the receiving team | Returns the full reviewer timeline, assignment, decision source history, party submissions, evidence, and internal review notes. |
| `PUT /review/appeals/:reference/assignment` | Eligible reviewer/admin | `{ reviewer_id }`; validates team membership and excludes the original decision-maker. If no independent reviewer is eligible in a category team, routes to appeals group. |
| `POST /review/appeals/:reference/submissions` | Authorized reviewer | `{ body }`; creates a team-attributed party-visible reply and schedules member/email notifications. |
| `POST /review/appeals/:reference/decision` | Assigned eligible reviewer | `{ outcome: "uphold"|"overturn"|"modify", reason, modified_restriction_end? }`; validates allowed outcome for decision type and requires a reason. Returns `201` with party-safe result and application state. |
| `POST /review/appeals/:reference/status-update` | Authorized reviewer | `{ body }`; records that review is taking longer than the 14-day target and sends a party update. |

The outcome response includes `application_status` (`not_required`, `pending`, `applied`, or `failed`) but no internal error details. Pending application enqueues retry and staff alert work. Reviewer endpoints never allow the original decision-maker to decide their own case.

## Public register and admin export

| Method and path | Access | Request / response |
|---|---|---|
| `GET /appeals/register` | Public when the register setting is enabled | Optional `year`, `outcome`, `page`; returns reference, decision date/type, community rule label, appeal status, outcome, and days to decision. Never returns account names, emails, content, message text, or case identifiers beyond the public reference. |
| `GET /admin/appeals/register.csv` | Administrator | Optional `year`, `outcome`; exports the exact register projection and field set as CSV. |

When appeals or reporting are disabled, party/reviewer/register routes are not found. The existing email appeal instructions remain the fallback when appeals are disabled.

## Suspended member behavior

After normal password, SSO, or other configured authentication succeeds, a suspended member with an open case or at least one decision inside its appeal period receives a restricted appeal-only session. Requests outside the allowlisted My appeals, case, draft, evidence, upload, and sign-out endpoints redirect to My appeals. The server ends this allowance on sign-out, unsuspension, or expiry of the final appeal window. Attempts to use another site function remain denied even if a frontend route is manually invoked.
