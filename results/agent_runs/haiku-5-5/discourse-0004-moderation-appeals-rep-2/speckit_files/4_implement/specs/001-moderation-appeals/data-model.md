# Data Model: Moderation Appeals

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md) | **Date**: 2026-12-23

Tables use the Rails/Discourse conventions in this repository (`bigint` ids unless noted, `created_at`/`updated_at`, foreign keys by convention). Column names are a proposal for the implementer to confirm against the migration skill (`.skills/discourse-migration`).

## Changes to existing tables

### `dsa_statement_of_records` (existing)

| Column | Type | Null | Notes |
|---|---|---|---|
| `case_reference` | string | yes until backfilled | Unique index. Format `DSA-<year>-<6 digits>`. Assigned on creation (D1, FR-001). |
| `affected_user_id` | bigint | yes | Account the decision concerns. Index. Drives "every decision about them" and appeal mode (D7). |
| `performed_by_id` | bigint | yes | Moderator who took the action. `nil` for automated or system decisions. Used for FR-028. |
| `dsa_notice_id` | bigint | yes | Notice that led to a "no action" decision, when known (open item O1). Index. |

Existing columns (`reviewable_id`, `payload`, `status`, `classified_at`, `classified_by_id`) are unchanged. An appealable decision is `status = ready`.

## New tables

### `dsa_case_reference_counters`

| Column | Type | Null | Notes |
|---|---|---|---|
| `year` | integer | no | Primary key. |
| `last_number` | integer | no | Default 0. Incremented with `INSERT ... ON CONFLICT ... RETURNING`. |

### `dsa_appeal_cases`

One case per appealed decision (FR-005). Each case has one `reviewables` row of type `ReviewableAppeal` (D2).

| Column | Type | Null | Notes |
|---|---|---|---|
| `statement_of_record_id` | uuid | no | Unique. The decision under appeal. |
| `status` | integer enum | no | `open`, `under_review`, `decided`. |
| `routed_to` | integer enum | no | `category_team`, `appeals_team` (D3). |
| `routed_category_id` | integer | yes | Category used for routing, when `category_team`. |
| `assigned_to_id` | bigint | yes | Reviewer assigned (D4). |
| `decided_by_id` | bigint | yes | Reviewer who decided. Never shown to parties (FR-035). |
| `outcome` | integer enum | yes | `uphold`, `overturn`, `modify`. |
| `outcome_reason` | text | yes | Sent to all parties (FR-029). |
| `modified_end_at` | datetime | yes | New, earlier end for Modify (FR-030). |
| `filed_at` | datetime | no | |
| `decided_at` | datetime | yes | |
| `outcome_applied_at` | datetime | yes | Set once applied ("Outcome applied"). |
| `apply_first_attempt_at` | datetime | yes | Start of the 24-hour retry window (D9). |
| `apply_failed_at` | datetime | yes | Set after 24 hours without success (FR-032). |
| `created_at`, `updated_at` | datetime | no | |

Indexes: unique `statement_of_record_id`; `(status, filed_at)`; `(decided_at)`; `(routed_to, assigned_to_id)`.

Validation (service and model): `outcome` is `nil` until decided; `decided_at` is required once `outcome` is set; a decided case cannot be decided again; `modified_end_at` is required for `modify` and must be between now and the current restriction end.

### `dsa_appeal_parties`

| Column | Type | Null | Notes |
|---|---|---|---|
| `case_id` | bigint | no | FK to `dsa_appeal_cases`. |
| `role` | integer enum | no | `affected_member`, `notice_submitter`, `representative`. |
| `user_id` | bigint | yes | Set for account parties. |
| `email` | string | yes | Lowercase. Set for email-verified, non-account parties. |
| `role_label_key` | string | no | i18n key for the public label (FR-034/035). |
| `joined_at` | datetime | no | |

Constraints: check that exactly one of `user_id` or `email` is set. Unique `(case_id, user_id)` where `user_id` is not null; unique `(case_id, email)` where `email` is not null.

### `dsa_appeal_messages`

| Column | Type | Null | Notes |
|---|---|---|---|
| `case_id` | bigint | no | |
| `party_id` | bigint | yes | Set for party messages. |
| `reviewer_id` | bigint | yes | Set for reviewer messages. Never shown to parties; the team name is shown (FR-034). |
| `team_name` | string | yes | Reviewer message display name (team or category team). |
| `raw` | text | no | Length 1 to 20,000 characters (FR-015 applies to the explanation; thread messages use the same cap). |
| `cooked` | text | no | Sanitized by `PrettyText`. |
| `created_at` | datetime | no | |

Index: `(case_id, created_at)`.

### `dsa_appeal_evidence_items`

| Column | Type | Null | Notes |
|---|---|---|---|
| `case_id` | bigint | no | |
| `party_id` | bigint | no | Filing or replying party. |
| `position` | integer | no | Order within the case. Max 10 per case (FR-016). |
| `kind` | integer enum | no | `upload`, `external_link`, `forum_link`. |
| `upload_id` | bigint | yes | `kind = upload`. |
| `url` | text | yes | `external_link` and `forum_link`. |
| `preview` | jsonb | yes | `external_link`: sanitized Oneboxer snapshot (FR-018). |
| `card` | jsonb | yes | `forum_link` with visible post: author, created_at, category, text, post id, topic id. Write-once (FR-020). |
| `message_id` | bigint | yes | Thread message this evidence was attached to, when added with a reply. |
| `created_at` | datetime | no | |

Index: `(case_id, position)`.

### `dsa_appeal_events`

| Column | Type | Null | Notes |
|---|---|---|---|
| `case_id` | bigint | no | |
| `event_type` | integer enum | no | `filed`, `party_joined`, `evidence_added`, `assigned`, `reassigned`, `decided`, `applied`, `apply_failed`. |
| `actor_user_id` | bigint | yes | Staff-only in the timeline (FR-035). |
| `party_id` | bigint | yes | |
| `metadata` | jsonb | no | Default `{}`. Never stores content from the decided post. |
| `created_at` | datetime | no | |

Index: `(case_id, created_at)`.

### `dsa_appeal_access_grants`

| Column | Type | Null | Notes |
|---|---|---|---|
| `token_digest` | string | no | SHA-256 of the cookie token. Unique. |
| `case_id` | bigint | no | |
| `email` | string | no | Lowercase. |
| `verified_at` | datetime | no | |
| `expires_at` | datetime | no | `verified_at + 30 days` (FR-010). Index. |

## Entities and relationships

```text
DsaStatementOfRecord (1) ── (0..1) DsaAppealCase ── (1) Reviewable[ReviewableAppeal]
        │                              │
        │                              ├── (0..n) DsaAppealParty ── (0..1) User
        │                              ├── (0..n) DsaAppealMessage
        │                              ├── (0..10) DsaAppealEvidenceItem ── (0..1) Upload
        │                              └── (0..n) DsaAppealEvent
        │
        └── (0..1) Dsa::Notice (via dsa_notice_id, open item O1)

DsaAppealAccessGrant (n) ── DsaAppealCase   (per browser, 30 days)
```

## State transitions

**Case status**

```text
open ──(reviewer opens or is assigned)──► under_review ──(decide)──► decided
```

- `open`: filed, routed, not yet assigned or not yet opened by a reviewer.
- `under_review`: assigned to a reviewer, or a reviewer has posted.
- `decided`: terminal for appeals. The case stays readable and the thread closes for parties (FR-038).

**Outcome application**

```text
pending ──(apply ok)──► applied
pending ──(apply fails, within 24h)──► pending   (retry every 5 min)
pending ──(24h elapsed)──► apply_failed         (admins notified; "not yet applied")
```

**Appeal mode (derived, not stored)**

```text
signed out ──(sign in, suspended, eligible)──► appeal mode
appeal mode ──(suspension ends | last appealable decision passes window | sign-out)──► ended
```

## Validation rules

- Explanation: 50 to 20,000 characters (FR-015). Evidence: at most 10 items per case (FR-016).
- Case reference input: normalized by trimming and upper-casing before lookup (FR-006).
- Email for parties: lowercase, passes `Email.is_valid?`, length at most 254.
- Modify: `modified_end_at` strictly after now and strictly before the current restriction end (FR-030).
- Decision: a reviewer who is `performed_by_id` of the statement cannot decide that case (FR-028).
- A case accepts one appeal; a decided case cannot receive another (FR-005, FR-038).

## Privacy-relevant fields

- `performed_by_id`, `decided_by_id`, `dsa_notices.name`/`email`, `dsa_appeal_events.actor_user_id` and `dsa_appeal_parties.email` never appear in party-facing responses, the case file, notifications or emails (FR-035, FR-042, SC-004). Serializers for party views must use an explicit allowlist of fields.
- The public register contains no `affected_user_id`, party data, message text or evidence (FR-039, SC-009).

## Migration notes

- Follow `.skills/discourse-migration`. Add columns to `dsa_statement_of_records` as nullable first, then add indexes concurrently, then backfill references in a `post_migrate` job for statements that already exist (FR-044: decisions with a statement of reasons get a reference and become appealable within the window; decisions without one stay non-appealable).
- New tables are created with the unique and check constraints listed above.
