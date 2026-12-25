# Contract: Appeals HTTP interface

All endpoints return 404 when `dsa_appeals_enabled` is off (register: when `dsa_appeals_register_enabled` is off), CSRF-protected for state changes. Party payloads never contain staff/flagger usernames, ids, avatars or staff-only timestamps; authors appear as `{ label, role }`.

## Members and parties (`Dsa::AppealsController`)
| Method & path | Who | Purpose |
|---|---|---|
| `GET /appeals` | signed-in member / appeal mode | My appeals: decisions in window with reference, status, Appeal button |
| `GET /appeals/:reference` | party (account or access cookie) | Case page JSON: `decision` panel (FR-010/012 filtered), `status`, `thread`, `evidence`, `party_timeline`, `settlement_links` |
| `POST /appeals/:reference/messages` | party | File appeal / reply. Body: `raw` (50–20,000 for first appeal), `evidence: [{kind,url\|upload_id}]` ≤10. 422 on violations, 403 when decided |
| `GET /appeals/:reference/case-file` | party | Downloadable party-safe timeline + thread |
| `DELETE /appeals/:reference/parties/:id` | affected member | Remove a representative |
| `POST /appeals/:reference/uploads` | party | Case-scoped upload (rate limited, site limits) |

## Accountless access (`Dsa::AppealAccessController`)
| Method & path | Purpose |
|---|---|
| `POST /appeals/access/request-code` `{reference,email}` | Always `202`; sends code only if reference valid; no existence signal |
| `POST /appeals/access/verify` `{reference,email,code}` | `200` + access cookie (30 d), role `notice_submitter`/`representative`; `422` generic on wrong/expired; rate limited |

## Reviewers (`ReviewAppealsController`, staff/appeals group/category mods)
| Method & path | Purpose |
|---|---|
| `GET /review/appeals?status=&decision_type=&age=` | List with overdue (>14 d) flag |
| `GET /review/appeals/:reference` | Reviewer case: full timeline (flags, scores, notes, actors) |
| `PUT /review/appeals/:reference/assign` `{user_id}` | Take/reassign; 403 for decision-maker (also admin); logged |
| `POST /review/appeals/:reference/decide` `{outcome,reason,modified_end_date?}` | `422` without reason; `422` if modify date invalid; `403` for decision-maker; response includes `acts_as_overturn` warning when date is past (via `dry_run=true`) |
| `POST /review/appeals/:reference/messages` | Reply/question, shown to parties under team label |

## Transparency
| Method & path | Who |
|---|---|
| `GET /appeals-register(.json)?year=&outcome=` | Anyone; anonymous-cacheable; fields: reference, decision_date, decision_type, community_rule, appealed, outcome, days_to_decision |
| `GET /admin/dsa/appeals/summary` | Admin: filed, % overturned, median days by decision type |
| `GET /admin/dsa/appeals/export.csv?year=` | Admin: same fields as register |

## Appeal mode allow-list
While `appeal_mode` is active only: `/appeals*`, notifications, drafts keyed `appeal_*`, appeal uploads, logout, session/current bootstrap are served; everything else → redirect to `/appeals` (HTML) or `403` (data). `current_user` payload adds `appeal_mode` (boolean).

## Rate limits
Code requests, code attempts, lookups, joins, submissions, accountless uploads: per IP and per email via `RateLimiter`; exceed ⇒ `429`.
