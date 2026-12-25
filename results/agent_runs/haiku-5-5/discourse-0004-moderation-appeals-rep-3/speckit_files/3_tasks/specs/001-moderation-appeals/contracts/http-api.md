# Contract: HTTP API for Moderation Appeals

**Feature**: `001-moderation-appeals` | **Plan**: [../plan.md](../plan.md) | **Data**: [../data-model.md](../data-model.md)

All endpoints are available only when `dsa_appeals_enabled` is on and `dsa_reporting_enabled` is on,
otherwise they return `404` (as `DsaNoticesController#ensure_enabled` does). Responses follow the
repository's status-code rules: `201` when a resource is created, `200` with a body when the client
needs data, `204` only for actions that return nothing the client uses.

Errors use `render_json_error` (`{ "errors": [...] }`) with `422` for validation failures and `403`/`404`
for authorization. The neutral not-found response (User Story 5) is `404` with the same body for every
failed lookup reason.

## Party-facing (accountless or signed in)

### `POST /dsa/appeals/lookup`
Look up a case by reference. Rate limited (R7). Does not reveal whether a case exists unless the caller
completes verification or is signed in as a party.

- Request: `{ "reference": "DSA-2027-000412" }`
- `200` `{ "status": "verification_required" }` when the reference is valid and the caller must verify
- `200` `{ "status": "signed_in", "reference": "..." }` when a signed-in party can open it directly (FR-008)
- `404` `{ "errors": ["..."] }` for every other case (neutral, identical body)
- `429` when rate limited

### `POST /dsa/appeals/verify-email`
Send a 6-digit code to the address for the case (same flow as `POST /dsa/report-illegal-content/verify-email`).

- Request: `{ "reference": "...", "email": "..." }`
- `202` `{ "token": "<64 hex>" }`
- `422` for invalid email
- `429` for rate limits (R7)

### `POST /dsa/appeals/verify-code`
- Request: `{ "reference": "...", "token": "...", "email": "...", "verification_code": "123456" }`
- `200` `{ "success": "OK" }` and sets the access cookie (R8) and adds the party (FR-011)
- `422` `{ "errors": [...] }` with the same wording for a wrong code, an expired code, or too many attempts (edge case)

### `GET /dsa/appeals/cases/:reference.json`
Case page data for an authorised party (signed in as a party, or with a valid access cookie).

- `200`:
  ```json
  {
    "case": {
      "reference": "DSA-2027-000412",
      "status": "open",
      "decision": {
        "decision_type": "post_hidden",
        "community_rule": { "ground": "...", "explanation": "..." },
        "facts": "...",
        "decided_at": "2027-03-02",
        "account": "...",
        "content_snapshot": { "...": "..." }
      },
      "team_label": "Marketplace moderation team",
      "appeal_window_ends_at": "2027-08-29T00:00:00Z",
      "outcome": null,
      "outcome_applied": false,
      "can_file": true,
      "parties": [{ "kind": "affected_member", "label": "..." }],
      "thread": [{ "id": 1, "kind": "filing", "author_role": "party", "author_label": "...", "cooked": "...", "created_at": "...", "evidence": [] }],
      "settlement_bodies": [{ "name": "...", "url": "..." }]
    }
  }
  ```
- The response never contains moderator, flagger, or reviewer identities (FR-014).
- `403` without a valid grant; `404` for an unknown reference.

### `POST /dsa/appeals/cases/:reference/filing`
File the appeal (FR-016). Requires `can_file` and the window to be open.

- Request: `{ "explanation": "...", "evidence": [ { "kind": "external_link", "url": "..." }, { "kind": "forum_post", "url": "https://forum/.../123" }, { "kind": "upload", "upload_id": 42 } ] }`
- `201` with the case JSON (as above), status `open`
- `422` for explanation length (`min 50`, `max 20000`), more than 10 evidence items, or window closed (FR-004)

### `POST /dsa/appeals/cases/:reference/posts`
Post in the thread (FR-021). Any party may post as often as needed.

- Request: `{ "raw": "...", "evidence": [] }`
- `201` with the new post

### `POST /dsa/appeals/cases/:reference/uploads`
Upload a file for evidence or a post. Access is granted only by the party grant (R10).

- Request: multipart `file`
- `201` `{ "upload_id": 42, "url": "..." }`

### `GET /dsa/appeals/cases/:reference/case-file`
Download the case file (FR-038). Markdown, `Content-Disposition: attachment`. Staff and flagger identities are replaced
by team labels (R13, R17).

### `GET /dsa/appeals/register.json` and `GET /dsa/appeals/register`
Public register (FR-039). Anonymous; cached like other anonymous pages (R12).

- Query: `year` (optional integer), `outcome` (optional: `uphold`, `overturn`, `modify`, `none`)
- `200` `{ "cases": [ { "reference", "decided_at", "decision_type", "community_rule", "appealed", "outcome", "days_to_decision" } ] }`
- `404` when `dsa_appeals_register_enabled` is off (CSV unaffected)
- No usernames, no content.

## Signed-in members

### `GET /my/appeals.json`
Lists every appealable decision about the current user (FR-023), including those whose suspension has ended but whose window is still open.

- `200` `{ "decisions": [ { "reference", "decision_type", "decided_at", "appeal_window_ends_at", "status", "appealable": true } ] }`
- `403` when the user has no appealable decision

## Reviewers (review queue)

Reviewers act through the existing review endpoints; no new routes for actions.

### `PUT /review/:reviewable_id/perform/:action_id` (existing)
Action IDs added to `ReviewableDsaAppeal`:

| `action_id` | Args | Effect |
|---|---|---|
| `uphold` | `outcome_reason` (required) | Records outcome; no content or account change (FR-030) |
| `overturn` | `outcome_reason` (required) | Records outcome; applies overturn (R6) |
| `modify` | `outcome_reason` (required), `new_end_date` (required for suspension and silence) | Records outcome; applies modify (R6) |
| `reassign` | `assignee_id` (member of routed team or appeals group) | Reassigns; `appeal_reassigned` logged (FR-034) |
| `post_status_message` | `raw` | Posts a status message in the thread; does not change the target (Assumption 3) |

Errors: `403` when the reviewer is a party, or is the original decider (FR-015); `422` when the case is already decided
(FR-035, first decision stands); `422` when the modify date is not strictly earlier than the current end or is in the past.

### `GET /review/:reviewable_id/dsa-appeal-timeline.json`
Staff-only case timeline (FR-036): flags raised, original moderator and time, notes, assignments, submissions, outcome.
`403` for non-reviewers.

### Review queue filters
The Appeals tab uses `GET /review.json?type=ReviewableDsaAppeal&status=...` with the existing filters, plus decision type and age (FR-027). The decision type and age filters are added with `Reviewable.add_custom_filter`.

## Admin

### `GET /admin/dsa/appeals/dashboard.json`
Filed count, percent overturned, median days to decision, breakdown by decision type (FR-041). Totals match the export (SC-010).
`403` for non-admins.

### `GET /admin/dsa/appeals/export.csv`
Same rows and totals as the register (FR-040). Admin only. `Content-Disposition: attachment; filename="dsa-appeals-<year>.csv"`.
Optional `year` query.

## Dependency note

No JSON:API Kit change is needed. These are plain Rails controllers with services (`Service::Base`), following
`DsaNoticesController` and `DsaStatementsController`.
