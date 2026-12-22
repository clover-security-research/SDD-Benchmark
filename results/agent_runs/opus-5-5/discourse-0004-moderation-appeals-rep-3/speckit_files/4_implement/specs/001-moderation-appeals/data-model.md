# Phase 1 Data Model: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-12 | **Research**: [research.md](./research.md)

Tables are PostgreSQL and are created with `bin/rails g migration` (pre-deploy) or `bin/rails g post_migration` (backfill), following `.skills/discourse-migration`. Models live under `app/models/dsa/` in the `Dsa::` namespace, except `DsaStatementOfRecord`, which keeps its current name.

## Entity overview

```text
DsaStatementOfRecord (decision) 1 ──── 0..1 Dsa::AppealCase ──── 1 Topic (case thread, PM storage)
        │  n                                 │ 1
        │                                    ├── n Dsa::AppealCaseParty ── n Dsa::AppealCaseAccessGrant
        ├── 0..1 Reviewable                  ├── n Dsa::AppealCaseGroup (deciding | observer)
        ├── 0..1 Dsa::Notice (no action)     ├── n Dsa::AppealCasePost ── 1 Post
        └── n Dsa::Notice (answered by)      │                        └─ n Dsa::AppealEvidence
                                             └── n Dsa::AppealCaseEvent
Dsa::CaseReferenceCounter (year → last_number)
```

## 1. `dsa_statement_of_records` (extended): Decision

Existing columns are unchanged, except that `reviewable_id` becomes **nullable**, so no-action decisions can exist without a reviewable.

| Column | Type | Null | Notes |
|---|---|---|---|
| `reference` | string(32) | yes → NOT NULL after backfill | `DSA-YYYY-NNNNNN`, unique index. |
| `reference_year` | integer | yes → NOT NULL | |
| `reference_number` | integer | yes → NOT NULL | Unique index `(reference_year, reference_number)`. |
| `access_key` | string(20) | yes → NOT NULL | Lowercase hex, never serialized to non-parties. |
| `decision_kind` | integer enum | yes → NOT NULL | `post_hidden 0, post_removed 1, user_silenced 2, user_suspended 3, user_deleted 4, no_action 5, other 6`. |
| `appealable` | boolean | NOT NULL, default `false` | `true` for `Post`/`User` targets and no-action decisions. Chat and other targets → `false` (FR-046). |
| `decided_at` | datetime | yes → NOT NULL | `created_at` for live decisions. The appeal deadline is `decided_at + SiteSetting.dsa_appeal_window_days.days`, never stored. |
| `decided_by_id` | bigint | yes | `performed_by` from `Reviewable#perform`. The no-action handler for notices. **Never serialized to parties.** |
| `target_user_id` | bigint | yes | The affected member (post author or reviewed user). Null for no-action. Index. |
| `target_post_id` | bigint | yes | The content concerned. Index. |
| `category_id` | bigint | yes | The category where the decision was taken (the reviewable's `category_id` or the post's topic category). |
| `dsa_notice_id` | bigint | yes | Set for no-action decisions. Index. |
| `content_snapshot` | jsonb | yes | Captured **before** the action: `{post_number, topic_title, category_name, created_at, cooked, raw_length, username, user_created_at}` for content, `{username, created_at}` for accounts. Null for backfilled rows. |
| `content_public_at_decision` | boolean | NOT NULL, default `false` | Whether an anonymous guardian could see the content before the action. Controls what non-affected parties see. |
| `affected_email_digest` | string(64) | yes | SHA-256 of the normalized email. Set only for `user_deleted`. |
| `restriction_started_at` | datetime | yes | `user.suspended_at`, or the silence `UserHistory.created_at`, captured at the decision. |
| `restriction_ends_at` | datetime | yes | `suspended_till`/`silenced_till`. Null when the restriction is permanent. |

**Indexes**: `UNIQUE(reference)`, `UNIQUE(reference_year, reference_number)`, `(target_user_id, decided_at)`, `(target_post_id)`, `(dsa_notice_id)`, `(decided_at, id)` for the register keyset.

**Validation**: When `appealable` is true, `reference`, `access_key` and `decision_kind` must be present (model validation, NOT NULL later). `reference` must match `/\ADSA-\d{4}-\d{6,}\z/`.

**Derivations** (`DsaStatementOfRecord.decision_kind_for(payload)`, mirrored in the backfill SQL):

| Payload | Kind |
|---|---|
| `decision_account = DECISION_ACCOUNT_TERMINATED` | `user_deleted` |
| `decision_account = DECISION_ACCOUNT_SUSPENDED` | `user_suspended` |
| `decision_provision = DECISION_PROVISION_PARTIAL_SUSPENSION` | `user_silenced` |
| `decision_visibility` includes `DECISION_VISIBILITY_CONTENT_REMOVED` | `post_removed` |
| `decision_visibility` includes `DECISION_VISIBILITY_CONTENT_DISABLED` | `post_hidden` |
| Notice no-action closure | `no_action` |
| Anything else | `other` |

**Scopes**: `appealable`, `within_window` (`decided_at >= now - window`), `for_affected_user(user)`, `register_visible`.

## 2. `dsa_case_reference_counters`: Reference counter

| Column | Type | Notes |
|---|---|---|
| `year` | integer | PK. |
| `last_number` | integer | NOT NULL, default 0. |

Allocated with `INSERT … ON CONFLICT (year) DO UPDATE SET last_number = dsa_case_reference_counters.last_number + 1 RETURNING last_number`, inside the moderation transaction. A release in the same transaction decrements it (research R1/R2).

## 3. `dsa_appeal_cases`: Appeal case

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `dsa_statement_of_record_id` | uuid | NOT NULL | **UNIQUE**: one case per decision (FR-005). |
| `topic_id` | bigint | NOT NULL | The case-thread PM. Unique. |
| `status` | integer enum | NOT NULL, default 0 | `awaiting_appeal 0, open 1, under_review 2, decided 3`. |
| `filed_at` | datetime | yes | First party submission. |
| `assigned_user_id` | bigint | yes | **Never serialized to parties.** |
| `decided_by_id` | bigint | yes | Deciding reviewer. **Never serialized to parties.** |
| `decided_at` | datetime | yes | |
| `outcome` | integer enum | yes | `upheld 0, overturned 1, modified 2`. |
| `outcome_reason` | text | yes | 10–5,000 characters, required when decided (FR-028). Shown to parties. |
| `modified_ends_at` | datetime | yes | Required for `modified` on silence/suspension. |
| `outcome_status` | integer enum | yes | `pending 0, applied 1, already_unrestricted 2, not_applicable 3, needs_manual_resolution 4, failed 5`. |
| `outcome_status_reason` | string | yes | i18n key for the reason (e.g. `post_permanently_deleted`). |
| `outcome_applied_at` | datetime | yes | |
| `created_at`/`updated_at` | datetime | NOT NULL | |

**Indexes**: `(status, filed_at)`, `(assigned_user_id, status)`, `(outcome_status)` where pending.

**State transitions**:

```text
awaiting_appeal ──(first party submission, within window)──▶ open
open ──(assigned reviewer posts or claims)──▶ under_review
open | under_review ──(DecideCase)──▶ decided
decided: terminal. Parties can read and download, but not post (FR-028 note, edge "Decided case").
```

Outcome status: `pending ──apply ok──▶ applied | already_unrestricted | not_applicable | needs_manual_resolution`; `pending ──24h of failures──▶ failed`.

**Rules**:

- Filing needs `now <= statement.decided_at + window`. When the case is open/under review, posting is allowed after the window (edge "Case opened inside the window").
- Modify is offered only for `post_removed`, and for `user_silenced`/`user_suspended` while the restriction is still active.
- `modified_ends_at` must satisfy `now < modified_ends_at < current end` (FR-029, US2.2).

## 4. `dsa_appeal_case_parties`: Case party

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `dsa_appeal_case_id` | bigint | NOT NULL | Index. |
| `role` | integer enum | NOT NULL | `affected_member 0, notice_submitter 1, representative 2`. Affected parties of `user_deleted` cases use `affected_member` with `user_id` null. |
| `user_id` | bigint | yes | Set for members with an account. |
| `email` | string(254) | yes | Verified email for accountless parties. **Never serialized to other parties** (FR-036). |
| `dsa_notice_id` | bigint | yes | For notice submitters. |
| `locale` | string | yes | Picked from Accept-Language at verification (FR-039). |
| `verified_at` | datetime | yes | |
| `removed_at` | datetime | yes | For representatives removed by the affected member. |
| `removed_by_party_id` | bigint | yes | |
| `last_digest_sent_at` | datetime | yes | Hourly digest cursor (FR-038). |
| `last_read_post_number` | integer | yes | Digest and unread state for accountless parties. |

**Uniqueness**: partial unique `(dsa_appeal_case_id, user_id) WHERE user_id IS NOT NULL AND removed_at IS NULL`; partial unique `(dsa_appeal_case_id, lower(email)) WHERE email IS NOT NULL AND removed_at IS NULL`.

**Rules**:

- In no-action cases the content author is never a party (FR-007).
- Only the affected member can remove representatives. Removal sets `removed_at` and deletes the party's grants in the same transaction.
- Role labels shown to other parties: "Affected member", "Notice submitter", "Representative" (FR-036).

## 5. `dsa_appeal_case_access_grants`: Case access grant

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `dsa_appeal_case_party_id` | bigint | NOT NULL | Index. |
| `token_digest` | string(64) | NOT NULL | SHA-256 of a 32-byte random token. Unique. |
| `expires_at` | datetime | NOT NULL | `verified_at + 30.days`. |
| `last_used_at` | datetime | yes | |
| `created_at` | datetime | NOT NULL | |

Expired grants are purged daily by `Jobs::CleanUpDsaAppealAccessGrants`.

## 6. `dsa_appeal_case_groups`: Routing

| Column | Type | Notes |
|---|---|---|
| `dsa_appeal_case_id` | bigint | |
| `group_id` | bigint | |
| `role` | integer enum | `deciding 0, observer 1`. |

Unique `(dsa_appeal_case_id, group_id)`. Written by `Dsa::Appeals::RouteCase` (research R12).

## 7. `dsa_appeal_case_posts`: Case thread post authorship

| Column | Type | Null | Notes |
|---|---|---|---|
| `post_id` | bigint | PK / unique | |
| `dsa_appeal_case_id` | bigint | NOT NULL | Index. |
| `author_party_id` | bigint | yes | Set for party posts. |
| `author_reviewer_id` | bigint | yes | Set for reviewer posts. **Never serialized to parties.** |
| `kind` | integer enum | NOT NULL | `appeal 0, reply 1, outcome 2, system 3`. |

**Check**: exactly one of `author_party_id`/`author_reviewer_id` is set, unless `kind IN (outcome, system)`.

## 8. `dsa_appeal_evidences`: Evidence card

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `dsa_appeal_case_post_id` | bigint | NOT NULL | References `dsa_appeal_case_posts.post_id`. Index. |
| `url` | text | NOT NULL | ≤ 2,048 characters. |
| `status` | integer enum | NOT NULL | `captured 0, unavailable 1`. External links and uploads are not stored as cards; they are counted, not snapshotted. |
| `linked_post_id` | bigint | yes | **Reviewer-only.** |
| `linked_topic_id` | bigint | yes | **Reviewer-only.** |
| `snapshot` | jsonb | yes | Only when `captured`: `{author_username, author_name, created_at, category_name, topic_title, post_number, cooked}`. Cooked is sanitized and has same-site oneboxes stripped. |
| `captured_at` | datetime | NOT NULL | |

**Rules**: Up to 10 evidence items per post (uploads + external links + same-site links) (FR-014). The snapshot is immutable (FR-017). Captured only if the submitter's guardian could `can_see?(post)` at `captured_at` (FR-016).

## 9. `dsa_appeal_case_events`: Case event (timeline)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `dsa_appeal_case_id` | bigint | NOT NULL | Index `(case_id, created_at)`. |
| `event_type` | integer enum | NOT NULL | `filed 0, party_joined 1, party_removed 2, evidence_added 3, assigned 4, reassigned 5, decided 6, outcome_applied 7, outcome_failed 8, outcome_needs_manual_resolution 9`. |
| `acting_user_id` | bigint | yes | **Reviewer-only.** |
| `acting_party_id` | bigint | yes | |
| `data` | jsonb | NOT NULL, default `{}` | E.g. `{outcome:, from_user_id:, to_user_id:, reason_key:}`. |
| `party_visible` | boolean | NOT NULL | `filed`, `party_joined` (role only), `decided`, `outcome_applied`, `outcome_failed` → true. |
| `created_at` | datetime | NOT NULL | |

The reviewer timeline (FR-034) merges, at read time: case events, the reviewable's `reviewable_scores` (flags), `reviewable_histories` (actions, with actor), `reviewable_notes`, and the statement itself.

## 10. `dsa_notices` (extended)

| Column | Type | Null | Notes |
|---|---|---|---|
| `target_post_id` | bigint | yes | The same-site post resolved from `content_url` at submission. Index. |
| `dsa_statement_of_record_id` | uuid | yes | The decision that answered the notice (no action, or a linked reviewable decision). Index. |
| `closed_at` | datetime | yes | |
| `outcome_sent_at` | datetime | yes | Idempotency for `DsaNoticeMailer.outcome`. |

## 11. Enum additions in existing models

- `UserHistory.actions`: `dsa_appeal_decided`, `dsa_appeal_outcome_applied`, `dsa_appeal_reassigned`, using the next free ids (141–143 at the time of writing). Also add them to `staff_actions`.
- `Notification.types`: `dsa_appeal_reply`, `dsa_appeal_decided`, `dsa_appeal_reviewer_alert`, using the next free ids (43–45 at the time of writing; check plugin registrations).
- `ReviewableScore`/`PostActionType`: none new. A no-action overturn reuses the `illegal` flag type.

## 12. Non-persistent: `Dsa::DecisionContext`

A fiber-local object (`ActiveSupport::IsolatedExecutionState`), opened by `Reviewable#perform` for appealable targets when `dsa_reporting_enabled` is on. It holds:

- `reference`, `access_key` (lazily allocated);
- a pre-action `content_snapshot`, `content_public_at_decision` and `affected_email_digest`.

`DsaStatementOfRecord.record!` consumes it. `restriction_started_at`/`restriction_ends_at` are read **after** the action, in `record!`, because they describe the restriction this decision imposed. The context is closed in an `ensure` block.
