# Data Model: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Research**: [research.md](./research.md)

Names follow Discourse conventions (snake_case tables, `bigint` ids unless noted). Enum-like
columns are stored as `integer` with a Rails `enum` where the set is closed, or `string` for
values that are read by external reports.

## Changed: `dsa_statement_of_records` (existing)

| Column | Type | Null | Notes |
|---|---|---|---|
| `reference` | string | yes until backfill | `DSA-<year>-<6 digits>`; unique index. Set only for appealable decision types (R3) |
| `decision_type` | string | yes | One of `post_hidden`, `post_removed`, `silenced`, `suspended`, `account_deleted`, `no_action`. Null for statements with no case |
| `performed_by_id` | bigint | yes | Who recorded the decision (R5). No foreign key, so departed staff stay |
| `appeal_window_ends_at` | datetime | yes | Set at decision time from `dsa_appeal_window_days` (R14) |

Indexes: unique on `reference` (partial, where not null); index on `(decision_type, appeal_window_ends_at)`.
Built with `algorithm: :concurrently` in a `disable_ddl_transaction!` migration.

Existing columns used but not changed: `id` (uuid), `reviewable_id`, `payload` (jsonb: `application_date`,
`decision_facts`, `decision_visibility`, `content_date`, `end_date_account_restriction`, and so on), `status`,
`classified_at`, `classified_by_id`.

## New: `dsa_case_sequences`

Per-year counter for references (R2).

| Column | Type | Null | Notes |
|---|---|---|---|
| `year` | integer | no | Primary key |
| `last_value` | integer | no | Default 0. Incremented atomically with `INSERT ... ON CONFLICT` |

## New: `dsa_appeals` (the case)

One row per appealable statement. Created when the decision is recorded. Filed later.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | Primary key |
| `dsa_statement_of_record_id` | uuid | no | Unique (FR-005: one case per decision) |
| `reference` | string | no | Copied from the statement; unique |
| `decision_type` | string | no | Copied from the statement |
| `affected_user_id` | bigint | yes | The member whose account or content was decided. Null when the account is deleted |
| `content_snapshot` | jsonb | yes | Content concerned as it was when decided (Decision panel, FR-013) |
| `decided_at` | datetime | no | Decision date |
| `appeal_window_ends_at` | datetime | no | Copied from the statement |
| `status` | integer | no | Enum: `awaiting_appeal` (0), `open` (1), `under_review` (2), `decided` (3) |
| `filed_at` | datetime | yes | First filing |
| `routed_group_id` | bigint | yes | Team the case is routed to (R15) |
| `outcome` | string | yes | `uphold`, `overturn`, `modify`. Set once (FR-035) |
| `outcome_reason` | text | yes | Required with an outcome (FR-029); sent to all parties |
| `new_end_date` | datetime | yes | Modify only; validated strictly earlier and in the future |
| `decided_by_id` | bigint | yes | Reviewer. Hidden from parties (FR-014) |
| `decided_at_outcome` | datetime | yes | When the outcome was recorded |
| `outcome_applied_at` | datetime | yes | Drives "Outcome applied" (FR-032) |
| `outcome_first_failed_at` | datetime | yes | Start of the 24-hour retry window (R6) |
| `outcome_failed` | boolean | no | Default false; true after the 24-hour window closes |
| `last_party_email_at` | datetime | yes | Email throttle (R11) |
| `created_at`, `updated_at` | datetime | no | |

Indexes: unique `dsa_statement_of_record_id`; unique `reference`; `(status, filed_at)`; `(routed_group_id)`.

Relationships: `belongs_to :statement` (`DsaStatementOfRecord`); `has_one :reviewable` via
`ReviewableDsaAppeal` (target); `has_many :parties`, `has_many :posts`, `has_many :evidence_items`.

## New: `dsa_appeal_parties`

One row per party joined to a case (FR-007, FR-011).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | Primary key |
| `dsa_appeal_id` | bigint | no | |
| `kind` | integer | no | Enum: `affected_member` (0), `notice_submitter` (1), `representative` (2) |
| `user_id` | bigint | yes | Set for signed-in parties |
| `email` | string | yes | Set for accountless parties (verified address, lowercased) |
| `dsa_notice_id` | bigint | yes | Set for `notice_submitter` rows |
| `joined_at` | datetime | no | |

Constraints: unique `(dsa_appeal_id, user_id)` where `user_id` is not null; unique `(dsa_appeal_id, email)` where
`email` is not null; check that exactly one of `user_id` and `email` is set. Notice submitters are matched by
`dsa_notice_id` (FR-011).

## New: `dsa_appeal_posts`

The case thread. Filings are posts with `kind = filing`.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | Primary key |
| `dsa_appeal_id` | bigint | no | |
| `dsa_appeal_party_id` | bigint | yes | Null for reviewer posts (identity kept internally, hidden from parties) |
| `author_role` | integer | no | Enum: `party` (0), `reviewer` (1), `system` (2, status events) |
| `kind` | integer | no | Enum: `filing` (0), `reply` (1), `status_message` (2) |
| `raw` | text | no | Length 50 to 20,000 for `filing` (FR-016) |
| `cooked` | text | no | `PrettyText.cook` output |
| `created_at`, `updated_at` | datetime | no | |

Indexes: `(dsa_appeal_id, created_at, id)`.

## New: `dsa_appeal_evidence`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | Primary key |
| `dsa_appeal_id` | bigint | no | |
| `dsa_appeal_post_id` | bigint | no | The filing or reply it was attached to |
| `position` | integer | no | Order, 1 to 10 (FR-016) |
| `kind` | integer | no | Enum: `upload` (0), `external_link` (1), `forum_post` (2) |
| `upload_id` | bigint | yes | For `upload` (see R10 on access) |
| `url` | text | yes | For `external_link` and unresolved `forum_post` links |
| `forum_post_id` | bigint | yes | For `forum_post` |
| `resolved` | boolean | no | False when the forum link did not resolve at filing (edge case) |
| `snapshot` | jsonb | yes | Captured when posted (FR-018): `post_id`, `topic_id`, `author_username`, `created_at`, `category_name`, `cooked`. Null for uploads and external links |
| `created_at` | datetime | no | |

Constraints: unique `(dsa_appeal_id, position)`. The 10-item limit (FR-016) is enforced in the service that
attaches evidence, counting resolved and unresolved items.

## New: `reviewables` subclass `ReviewableDsaAppeal` (existing table)

Uses the existing `reviewables` table with `type = 'ReviewableDsaAppeal'`, `target_type = 'DsaAppeal'`,
`target_id = dsa_appeals.id`, `reviewable_by_group_id = routed_group_id`, `category_id` = category of the decision.
Status, claim, notes, histories and `version` come from Reviewable. No new columns.

## New: `Dsa::Notice` linkage (existing table `dsa_notices`)

Per R4, notices become reviewables with `ReviewableDsaNotice`, `target_type = 'Dsa::Notice'`. Its `no_action` action
writes the statement. No column change to `dsa_notices`. **OPEN RISK**: see research R4.

## Redis keys (not tables)

| Key | TTL | Purpose |
|---|---|---|
| `dsa-notice-verification:<token>` (existing, purpose added) | 30 min | Code verification (R7) |
| `dsa-appeal-lookup-ip-<ip>` (RateLimiter) | 1 h | Reference lookups (R7) |
| `dsa-appeal-party-email-<case_id>` | 1 h | One deferred party email per case (R11) |

## State transitions

**Case status**

```
awaiting_appeal --(first filing)--> open --(reviewer claims)--> under_review --(decide)--> decided
open --(decide, unclaimed)--> decided
```

Reassignment does not change status. A decided case is final (FR-035).

**Outcome application**

```
decided --(job runs)--> applied (outcome_applied_at set)
decided --(failure)--> retrying (outcome_first_failed_at set) --(success)--> applied
retrying --(24 h elapsed)--> failed (outcome_failed = true)
```

**Reviewable (queue item)**: standard Reviewable states (pending, approved, rejected, ignored). A decided appeal is
resolved through the reviewable's own action pipeline.

## Validation rules (from the spec)

| Rule | Where | Source |
|---|---|---|
| Explanation 50 to 20,000 chars | `DsaAppeals::FileAppeal` | FR-016 |
| At most 10 evidence items per appeal | `DsaAppeals::AttachEvidence` | FR-016 |
| Outcome requires a reason | `ReviewableDsaAppeal` action validation | FR-029 |
| Modify end date strictly earlier than current end and in the future | `DsaAppeals::Decide` | Edge case; Assumption 9 |
| Window open at filing | `DsaAppeals::FileAppeal` | FR-004, edge case |
| Decider not the original decider, not a party, not the affected member | `Guardian#can_decide_dsa_appeal?` | FR-015 |
| `dsa_appeal_window_days >= 180` | site setting validator | FR-043 |
| `dsa_appeals_enabled` requires `dsa_reporting_enabled` | site setting validator | FR-043 |

## Party-facing projections

Party responses never serialize `decided_by_id`, `performed_by_id`, the flagger identities, or reviewer
`dsa_appeal_party_id`. The presenter maps them to the team label (R17). The internal columns stay in the table
for the staff timeline (FR-036).
