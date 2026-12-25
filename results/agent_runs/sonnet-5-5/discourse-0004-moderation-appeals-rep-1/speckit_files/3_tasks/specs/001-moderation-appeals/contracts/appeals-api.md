# Contract: Appeals endpoints

Standard Discourse controllers (not JSON:API Kit). All routes 404 when `dsa_appeals_enabled` is off or `dsa_reporting_enabled` is off. Party-facing JSON is built from allow-list serializers: no field may carry a moderator, reviewer, flagger or reporter identity, internal note or score (FR-013). Role labels only: `affected_member | reporter | representative | moderation_team`.

Auth modes: **member** (signed in), **party cookie** (accountless, per case, 30 days), **reviewer** (Guardian `can_review_appeal?`), **admin**.

## Member
| Method, path | Purpose | Success |
|---|---|---|
| `GET /my/appeals.json` | decisions about me within window, with reference, type, deadline, appeal status | 200 |
| `GET /dsa/appeals/:reference.json` | case page data (decision panel, thread, evidence, status, party timeline) | 200 |
| `POST /dsa/appeals/:reference` | file appeal `{explanation, evidence[]}` | 201 `{appeal}` |
| `POST /dsa/appeals/:reference/posts` | reply `{raw, evidence[]}` | 201 |
| `POST /dsa/appeals/:reference/evidence/preview` | resolve a link to a card or "could not be attached" | 200 |
| `POST /dsa/appeals/:reference/access-code` | rotate and re-deliver code (backfilled/old decisions) | 204 |

## Accountless party and representative
| Method, path | Purpose | Success |
|---|---|---|
| `POST /dsa/appeals/join/verify-email` | `{reference, access_code, email}` sends 6-digit code (reuses notice verification) | 202 `{token}` always, identical for unknown case or wrong code |
| `POST /dsa/appeals/join` | `{token, code}` verifies, creates party and cookie; role = reporter if email matches a notice, else representative | 200 `{reference}`; 404 generic on any failure |
| Case, post, preview endpoints above | as in Member, authorised by cookie | |

Errors never distinguish "no such case" from "wrong code"; rate limits mirror `Dsa::NoticeRateLimiter` (per email, per IP).

## Case file
`GET /dsa/appeals/:reference/case-file` returns a self-contained HTML download (party-safe for parties, full detail for reviewers); 403 otherwise.

## Uploads
`GET /dsa/appeals/:reference/uploads/:sha1` streams evidence upload if the requester is a party or reviewer of that case; never public.

## Reviewer
| Method, path | Purpose |
|---|---|
| `GET /review/appeals.json?status=&kind=&age=&page=` | list for my teams (admins/appeals group: all); `overdue` flag when open > 14 days |
| `GET /review/appeals/:reference.json` | full case incl. internal timeline, real authors |
| `POST /review/appeals/:reference/posts` | reply (shown as team label) |
| `PUT /review/appeals/:reference/assign` | `{user_id}`; admin or appeals group; rejects decision-maker |
| `PUT /review/appeals/:reference/decision` | `{outcome: upheld|overturned|modified, reason (≥20), modified_until?}` → 200 `{apply_state}`; 422 on invalid |
| `DELETE /review/appeals/:reference/parties/:id` | remove party, revoke access | 204 |

## Realtime / notifications
Member notification `dsa_appeal_update` with data `{reference, event}`; MessageBus channel `/dsa-appeals/:reference` restricted to parties/reviewers of the case. Appeal-mode sessions may only reach the endpoints above, notifications, drafts for their cases, uploads for their cases and sign-out; all other requests 403 (JSON) or redirect to `/my/appeals` (HTML).
