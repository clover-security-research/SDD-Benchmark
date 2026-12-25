# Contract: Appeals HTTP API

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md) | **Date**: 2026-12-23

`SiteSetting.dsa_appeals_enabled` (which requires `dsa_reporting_enabled`, FR-043) gates new activity only. When it is off, new filing (`POST /appeals/cases`), joining (`POST /appeals/cases/:reference/join`), access requests (`/appeals/access/*`), the public register and the admin dashboard and CSV return `404`. Open cases stay readable, messageable and decidable (FR-047): the case page, case file, My appeals, thread messages and reviewer decisions keep working. Only new decision messages revert to the mailbox instruction. State-changing requests use `POST`, `PUT` or `DELETE` and require the CSRF token (repository rule). Status codes follow the repository HTTP rules: `201` when a resource is created, `200` when data is returned, `204` when an action succeeds with nothing to return.

Party-facing responses use an explicit field allowlist. They never include `decided_by_id`, `performed_by_id`, `dsa_notices.name`, `dsa_notices.email`, party emails, or any reviewer or reporter identity (FR-035, SC-004).

Non-party and unknown-reference responses are identical: `404` with the standard not-found body (FR-014).

## Visitor and member endpoints

Base path: `/appeals`. Controllers live in `app/controllers/dsa_appeals/`.

### Case lookup and access

| Method | Path | Auth | Purpose | Success |
|---|---|---|---|---|
| `GET` | `/appeals/cases/:reference.json` | Signed-in party, or valid access grant cookie | Case page data: Decision panel, thread, evidence cards, status, outcome text, dispute-settlement links (FR-013, FR-048) | `200` |
| `GET` | `/appeals/cases/:reference/file` | Party (signed in or grant) | Case file, HTML attachment (FR-042) | `200` |
| `POST` | `/appeals/access/request-code` | Anonymous | Body: `reference`, `email`. Sends a 6-digit code only when `email` is a party to the case (FR-009). Always returns the same body. | `202` `{ "token": "..." }` only when a code was sent; otherwise `202` `{}` with the same status (no enumeration) |
| `POST` | `/appeals/access/verify-code` | Anonymous | Body: `token`, `email`, `code`. On success sets the access cookie, 30 days from now (FR-010). | `200` |
| `GET` | `/appeals/mine.json` | Signed in | My appeals: decisions about the member from the appeal window, with reference, deadline, status and an Appeal action (FR-008, User Story 1) | `200` |

Notes:

- `reference` is trimmed and upper-cased before lookup (FR-006).
- The verify endpoint is rate-limited through the existing verification limits (no new limits, per the spec's assumptions).

### Filing and evidence

| Method | Path | Auth | Purpose | Success |
|---|---|---|---|---|
| `POST` | `/appeals/cases` | Signed-in affected member, or a visitor with a grant and party role | Body: `decision_reference`, `explanation`, `evidence[]`. Creates the case, routes it, assigns it (D3, D4). Refused if a case already exists for the decision (FR-005). | `201` with case summary |
| `POST` | `/appeals/cases/:reference/messages` | Party with a grant or account | Body: `raw`, optional `evidence[]`. Refused once the case is decided (FR-038). Evidence limit 10 total (FR-016). | `201` with message |
| `POST` | `/appeals/cases/:reference/evidence` | Party | Body: `kind`, `upload_id` or `url`. Adds evidence without a message. | `201` with evidence item |
| `POST` | `/appeals/cases/:reference/join` | Visitor with verified email | Body: `email`, `token`, `code` (verification from `request-code` with purpose `join`). Joins as `notice_submitter` when the email matches a notice on the case, otherwise `representative` (FR-011). Refused until verified (User Story 5). | `201` with party summary |

Validation:

- `explanation`: 50 to 20,000 characters (FR-015). Shorter input is refused with the minimum length in the message and nothing is filed (User Story 1).
- `evidence`: at most 10 items (FR-016). A forum link becomes a card only when the party can see the post (FR-017).

### Public register

| Method | Path | Auth | Purpose | Success |
|---|---|---|---|---|
| `GET` | `/appeals/register.json` | Anonymous | Register rows. Query: `year`, `outcome`, `page`. Fields: `reference`, `decision_date`, `decision_type`, `community_rule`, `appealed`, `outcome`, `days_to_decide`. No usernames, no content (FR-039, SC-009). | `200` |

### Route

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/appeals`, `/appeals/*` | Ember app routes for My appeals, case page, join, register, and case file link. Appeal mode redirects here (FR-023). |

## Reviewer and admin endpoints

These extend existing review routes and add an admin section.

| Method | Path | Auth | Purpose | Success |
|---|---|---|---|---|
| `GET` | `/review?type=ReviewableAppeal` | Reviewer | Appeals tab in the review queue. Filters: `status`, `decision_type`, `age` (FR-026). Uses the existing `ReviewablesController#index`. | `200` |
| `PUT` | `/review/:reviewable_id/perform/:action_id` | Reviewer routed to the case, not the decision-maker | Actions `uphold`, `overturn`, `modify`. Body: `reason`, `modified_end_at` for modify (FR-029). Uses the existing perform route. | `200` with reviewable |
| `POST` | `/review/:reviewable_id/appeal-assignment` | Admin or appeals-team member | Body: `assignee_id`. Reassigns (FR-037). Writes `appeal_reassigned`. | `204` |
| `GET` | `/admin/dsa/appeals/dashboard.json` | Admin | Filed, percentage overturned, median days to decision, grouped by decision type (FR-041). | `200` |
| `GET` | `/admin/dsa/appeals/register.csv` | Admin | CSV with the same fields as `/appeals/register.json` (FR-040). | `200` `text/csv` |

## Errors

| Case | Status | Body |
|---|---|---|
| Filing, joining or access request while appeals are off | `404` | Standard not-found |
| Not a party, no grant, unknown reference | `404` | Standard not-found (identical) |
| Validation (length, evidence limit, invalid email) | `422` | `{ "errors": ["..."] }` |
| Appeal on a decided or already-appealed decision | `409` | `{ "errors": ["..."] }` |
| Decision-maker tries to decide | `403` | Standard invalid-access |
| Unverified email tries to join | `422` | `{ "errors": ["..."] }` |
| Appeal mode, non-allowlisted page | HTML redirect to `/appeals`; JSON `403` | — |

## Serialization

- Party views: the Decision panel shows decision type, community rule, facts, decision date, the account concerned and the content as it was when decided (FR-013). Content of the decided post is captured at decision time, so it does not change later.
- Reviewer views: add the timeline (`dsa_appeal_events`), decision-maker, decided-by and reviewer identities (FR-036).
- Model type updates: when `CurrentUserSerializer` adds `appeal_mode`, update its Fields interface and type test in the same change (CLAUDE.md, "Model types follow the server").
