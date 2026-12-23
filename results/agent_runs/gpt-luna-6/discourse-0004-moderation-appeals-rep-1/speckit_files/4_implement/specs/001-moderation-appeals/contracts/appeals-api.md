# Appeals HTTP API Contract

This contract describes the Rails JSON endpoints and browser routes for the first-party Discourse application. Final route names may follow nearby route conventions during implementation, but authorization and response semantics below are required. All state-changing endpoints use the standard Discourse CSRF protection and server-side validation.

## Authentication and authorization

| Caller | Authentication | Allowed data/actions |
|---|---|---|
| Signed-in affected member | Normal Discourse session | Own appealable decisions, cases, conversation, evidence, filing, replies, outcome, and case-file download |
| Suspended affected member | Normal account login plus narrow appeal-mode session | My appeals and eligible/open case routes only; redirect all other community routes to My appeals; clear mode on sign-out, restriction expiry, or no eligible/open cases |
| Accountless notice submitter or representative | Six-digit email verification followed by an HttpOnly case-scoped grant cookie | Only that case and the party-visible shared conversation/evidence; grant expires after 30 days |
| Reviewer | Signed-in staff/reviewer session and configured group/category eligibility | Routed case queue, reviewer timeline, assignment, reviewer messages, and outcome decision; original decision maker is barred from deciding |
| Administrator | Admin authorization | Settings, metrics, and logged CSV export |
| Public visitor | No authentication | Anonymous register projection only when enabled |

An unauthorized or unknown case reference returns the same not-found response for callers without case access, to avoid disclosing case existence. The public register never reuses the case or party serializer.

## Member and party endpoints

| Method and path | Caller | Request | Success |
|---|---|---|---|
| `GET /appeals` | Signed-in member, including appeal mode | Optional `status`, `page`, `per_page` | `200` `{ cases: [...], meta: {...} }`; includes only cases for the current member |
| `GET /appeals/:reference` | Authorized party or reviewer | None | `200` case detail, party-visible timeline/submissions, evidence, deadline, status, outcome, and application state |
| `POST /appeals/:reference/appeal` | Authorized party | `{ explanation: string, evidence: [...] }` | `201` created submission and updated case summary; explanation length 50–20,000 characters and at most 10 evidence items |
| `POST /appeals/:reference/submissions` | Authorized party or reviewer | `{ body: string, evidence?: [...] }` | `201` new shared conversation entry; reviewer identity is rendered as the configured moderation team name |
| `GET /appeals/:reference/file` | Authorized case party or reviewer | None | `200` downloadable case file containing decision history/reasons, evidence references, party-visible conversation, and outcome; reviewers may receive internal timeline material only when authorized |

## Accountless access endpoints

| Method and path | Caller | Request | Success |
|---|---|---|---|
| `POST /appeals/access/request-code` | Anonymous | `{ reference: string, email: string }` | `202` generic acknowledgement whether or not the email matches a case; sends a six-digit code only for a valid case/email and applies rate limits |
| `POST /appeals/access/verify-code` | Anonymous | `{ reference: string, email: string, token: string, code: string }` | `200` party role and case URL; sets a case-scoped 30-day Secure/HttpOnly/SameSite cookie; matching notice email joins as submitter, otherwise representative |
| `DELETE /appeals/access` | Accountless party | None | `204` revokes the current browser grant and clears its cookie |

Verification errors must not disclose whether an email or reference is associated with another person. The verification challenge follows the existing DSA six-digit, normalized-email, expiry, and attempt-limiting behavior. The resulting browser grant is a separate credential and is never returned in JSON.

## Reviewer endpoints

| Method and path | Caller | Request | Success |
|---|---|---|---|
| `GET /review/appeals` | Eligible reviewer | Optional `status`, `decision_type`, `age`, `page`, `per_page` | `200` filtered queue with cases visible to the reviewer’s routed team |
| `PUT /review/appeals/:reference/assignment` | Eligible reviewer | `{ reviewer_id?: integer, group_id: integer }` | `200` current assignment; records an assignment event |
| `POST /review/appeals/:reference/decision` | Eligible reviewer other than original decision maker | `{ outcome: "upheld"|"overturned"|"modified", reason: string, changes?: object }` | `200` recorded outcome, reason, and `application_state`; a required effect remains `pending` until applied |

The server must verify team/category eligibility, self-review prohibition, valid case state, and outcome requirements regardless of queue visibility. The original decision maker identity is never included in party-facing payloads or notification content.

## Public register endpoint

| Method and path | Caller | Request | Success |
|---|---|---|---|
| `GET /appeals/register` | Public visitor | Optional `year`, `outcome`, `page`, `per_page` | `200` `{ entries: [...], meta: {...} }` when public register access is enabled; otherwise `404` |

Each entry contains only `reference`, `decision_date`, `decision_type`, `community_rule`, `appealed`, `outcome`, and `days_to_decision`. `days_to_decision` is null until a filed appeal is decided. Responses contain no username, email, user ID, content, URL, evidence, conversation, staff identity, or internal note. Year and outcome filters are applied server-side.

## Administrator endpoints

| Method and path | Caller | Request | Success |
|---|---|---|---|
| `GET /admin/appeals/metrics` | Administrator | Optional date range | `200` appeals filed, share overturned, median days to decision, and totals by decision type |
| `POST /admin/appeals/export` | Administrator | Optional year/outcome/date filters | `202` export job acknowledgement; the normal Discourse export job notification makes the CSV available |

The CSV contains the public case-level fields plus aggregate metric rows, using an explicit schema and no case-private fields. Export requests are staff-authorized and logged. Appeals settings are configured through standard admin site settings and are not exposed as writable settings through these endpoints.

## Common validation and status behavior

- `400` for malformed request parameters, `401` for missing login where login is required, `403` for an authenticated caller without the required role, and `404` for hidden/unavailable cases or disabled public register.
- `409` for stale case version/invalid state transition or conflicting assignment/decision.
- `422` for invalid explanation, evidence item, outcome reason, deadline, or decision payload.
- `201` for created appeal submissions; `202` for asynchronous verification/export requests; `204` for successful access-grant revocation without a response body.
- Validation errors use Discourse JSON error conventions; no server error response echoes verification codes, access credentials, private email, or private reviewer identity.
