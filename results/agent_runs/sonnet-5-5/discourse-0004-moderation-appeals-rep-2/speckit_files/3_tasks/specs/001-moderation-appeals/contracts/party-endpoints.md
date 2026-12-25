# Contract: Party endpoints

Plain Rails JSON controllers (no JSON:API Kit). All require appeals enabled (else 404). Responses are produced by party-safe serializers only (see [research R10](../research.md)). Errors use `render_json_error`. Unknown reference, wrong code and not-a-party all return the **same** 404/422 body and comparable timing (FR-009).

## Signed-in affected member
| Method & path | Purpose | Success |
|---|---|---|
| `GET /my/appeals.json` | decisions about the member within the window, with case status | 200 `{decisions:[{reference, decision_type, decided_at, appeal_deadline_at, case_status?, outcome?}]}` |
| `GET /my/appeals/:reference.json` | case page data | 200 `{decision, case, posts, evidence, parties_roles, settlement_links}` |
| `POST /my/appeals/:reference/posts.json` | file the appeal (first post) or reply; body: `raw`, `evidence[]` (≤10: upload ids / urls) | 201 `{post}`; 422 on length/limit |
| `GET /my/appeals/:reference/case-file` | case file download (HTML attachment) | 200 |
| `POST /my/appeals/uploads.json` | upload evidence (allowed in appeal mode; reuses upload rules + rate limit) | 200 upload |

## Accountless party / representative
| Method & path | Purpose | Success |
|---|---|---|
| `GET /appeals` | join page (HTML shell) | 200 |
| `POST /appeals/code.json` | `{reference, access_code, email}` → send 6-digit code | 202 always (no existence signal) |
| `POST /appeals/verify.json` | `{reference, access_code, email, code}` → admit; sets case-scoped cookie; role = notice_submitter if email matches a notice else representative | 200 `{reference, role}`; 422 invalid |
| `GET /appeals/:reference.json` | case page data (cookie required) | 200 / 404 |
| `POST /appeals/:reference/posts.json` | post (same body as member) | 201 |
| `POST /appeals/:reference/uploads.json` | evidence upload for accountless party | 200 |
| `GET /appeals/:reference/case-file` | download | 200 |

Notice submitter email link (`/appeals/:reference`) with a case-less browser shows the email + code step (code reuses notice verification). Deleted-account members use the same flow with reference, access code and the email the decision was sent to.

## Common payload rules
Post author is only `{role, is_team}`; team posts carry `signature` ("The <site> moderation team" / "<Category> moderation team"). No ids of staff, no emails, no scores, no flagger info. Rate limits (per IP, per reference+email): code request, verify, join attempts, uploads, posts.
