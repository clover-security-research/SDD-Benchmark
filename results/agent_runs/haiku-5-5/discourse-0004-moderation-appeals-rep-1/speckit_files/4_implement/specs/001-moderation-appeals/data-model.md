# Data Model: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Table names follow the existing `dsa_*` tables. Column types are Rails/Postgres. Each entity maps to a spec Key Entity, shown in the heading.

## Entity map

| Spec entity | Table or class | New or changed |
|---|---|---|
| Decision record | `dsa_statement_of_records` (`DsaStatementOfRecord`) | Changed: `case_reference` |
| Case reference counter | `dsa_case_reference_counters` | New |
| Appeal case | `dsa_appeals` (`DsaAppeal`) | New |
| Reviewable case | `reviewables` row, `type = 'ReviewableDsaAppeal'` | New STI type |
| Notice triage | `reviewables` row, `type = 'ReviewableDsaNotice'` | New STI type (R5) |
| Party | `dsa_appeal_parties` (`DsaAppealParty`) | New |
| Evidence card | `dsa_appeal_evidence` (`DsaAppealEvidence`) | New |
| Case timeline event | `dsa_appeal_timeline_events` (`DsaAppealTimelineEvent`) | New |
| Verified access | Signed cookie plus `dsa_appeal_parties` row | New, no table of its own |

## Changed: `dsa_statement_of_records`

Existing columns: `id` (uuid), `reviewable_id`, `payload` (jsonb), `status` (pending/ready), `classified_at`, `classified_by_id`, `created_at`, `updated_at`.

| Column | Type | Notes |
|---|---|---|
| `case_reference` | string | `DSA-<year>-<six digits>`. Unique. Not null after backfill (FR-001, FR-046). |
| `decision_type` | string, nullable | One of `post_hidden`, `post_removed`, `silenced`, `suspended`, `account_deleted`, `no_action`. Derived from the reviewable action. Nullable for historical rows until backfilled. |
| `notice_id` | bigint, nullable | Set when the decision came from a notice (`Dsa::Notice`). Used to match notice submitters (FR-010). |
| `decided_at` | datetime, nullable | Decision time. Falls back to `created_at` for backfilled rows. |
| `appealable_until` | datetime, nullable | `decided_at + dsa_appeals_window_days`. Stored so the window can be queried; never shorter than 180 days (FR-004). |
| `decided_by_id` | bigint, nullable | The user who performed the decision, recorded at decision time. It is the decision maker for FR-030 (added during implementation; the statement otherwise does not record the performer). |
| `content_snapshot` | jsonb, nullable | For decisions on a post: the cooked content as it stood when the decision was taken, `{cooked, captured_at}` (US1-2; added during implementation). |

Indexes: unique on `case_reference`; index on `(decision_type, decided_at)`; index on `notice_id`.

Validations: `case_reference` format matches `\ADSA-\d{4}-\d{6}\z`. `appealable_until >= decided_at + 180.days` (in the model, not the DB).

## New: `dsa_case_reference_counters`

| Column | Type | Notes |
|---|---|---|
| `year` | integer, primary key | Calendar year of the decision. |
| `last_value` | integer, not null, default 0 | Last number issued in that year. |

Used by `Dsa::Appeal::CaseReference.next!(year:)`, which runs `INSERT ... ON CONFLICT (year) DO UPDATE SET last_value = last_value + 1 RETURNING last_value` inside the statement insert transaction (R4).

## New: `dsa_appeals` (Appeal case)

One row per decision that has been appealed. Unique on `statement_id`, so each decision is its own case (FR-005).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, primary key | |
| `statement_id` | uuid, not null, unique | FK to `dsa_statement_of_records`. |
| `reviewable_id` | bigint, unique, nullable | FK to the `ReviewableDsaAppeal` row, set on filing. |
| `status` | integer enum, not null | `open` (0), `under_review` (1), `decided` (2). |
| `routed_group_id` | bigint, nullable | Appeals group or admins group. Used by the visibility branch (R6). Null when routed to category groups. |
| `routed_category_id` | integer, nullable | Decision category when routed to category groups. |
| `decision_maker_id` | bigint, not null | Staff user who took the original decision. Never serialized to parties (FR-030, FR-036). |
| `outcome` | integer enum, nullable | `uphold` (0), `overturn` (1), `modify` (2). Null until decided. |
| `outcome_reason` | text, nullable | Sent to all parties (FR-023). |
| `modified_until` | datetime, nullable | Set for Modify on suspension or silence. Must be earlier than the current end and in the future (FR-025). |
| `outcome_status` | integer enum, not null, default 0 | `pending` (0), `applied` (1), `not_applied` (2). |
| `decided_by_id` | bigint, nullable | Reviewer. Serialized to reviewers only. |
| `decided_at` | datetime, nullable | |
| `outcome_applied_at` | datetime, nullable | Set on success (FR-027). |
| `filed_at` | datetime, not null | |
| `topic_id` | bigint, nullable | Private-message topic for the thread (R10). |
| `created_at`, `updated_at` | datetime | |

Indexes: unique on `statement_id`; unique on `reviewable_id`; index on `(routed_group_id, status)` for the visibility branch (R6); index on `(status, decided_at)` for the register and dashboard.

State transitions:

```
open --(reviewer claims)--> under_review --(reviewer decides)--> decided
open --(reviewer decides, direct)--> decided
decided: outcome_status pending --(job succeeds)--> applied
decided: outcome_status pending --(24h elapsed, job fails)--> not_applied
```

Authorisation rules:
- A reviewer with `id == decision_maker_id` may view the case but may not claim or decide it (FR-030).
- Decision requires `outcome` to be valid for the decision type (FR-024). Modify on `no_action` or `account_deleted` is refused.

## New: `dsa_appeal_parties` (Party)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, primary key | |
| `appeal_id` | bigint, not null | FK to `dsa_appeals`. |
| `kind` | integer enum, not null | `affected_member` (0), `notice_submitter` (1), `representative` (2). |
| `user_id` | bigint, nullable | Set when the party has an account. |
| `email` | string, nullable | Verified address. Stored lowercased. Null when the party uses an account only. |
| `verified_at` | datetime, nullable | |
| `joined_at` | datetime, not null | |

Indexes: unique on `(appeal_id, email)` where email is present; index on `appeal_id`; index on `user_id`.

Join rules (FR-010): a verified email that matches a notice on the decision joins as `notice_submitter`. One that matches the affected account's recorded address joins as `affected_member`. Otherwise `representative`.

## New: `dsa_appeal_evidence` (Evidence card)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, primary key | |
| `appeal_id` | bigint, not null | |
| `party_id` | bigint, not null | Filer or replier. |
| `kind` | integer enum, not null | `upload` (0), `external_link` (1), `forum_link` (2). |
| `position` | integer, not null | Ordinal within the appeal. Used for the 10-item cap (FR-014). |
| `url` | text, nullable | For `external_link` and `forum_link`. |
| `post_id` | bigint, nullable | For `forum_link`, only when visible at save time. |
| `upload_id` | bigint, nullable | For `upload`. |
| `snapshot` | jsonb, nullable | For `forum_link`: `author_username`, `created_at`, `category_id`, `category_name`, `text`, `cooked`. Captured at save time and never updated (FR-015, spec Assumption). |
| `visible_at_capture` | boolean, not null, default false | When false on a `forum_link`, the link is shown as an ordinary link and the party is told (spec Edge Cases). |
| `created_at` | datetime | |

Indexes: unique on `(appeal_id, position)`; index on `post_id`.

Validations: at most 10 evidence rows per appeal, enforced in a model validation inside a lock on the appeal row (FR-014). The 11th is refused. Forum links are checked with `Guardian#can_see_post?` for the party's guardian at save time.

## New: `dsa_appeal_timeline_events` (Case timeline event)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, primary key | |
| `appeal_id` | bigint, not null | |
| `kind` | string, not null | `filed`, `party_joined`, `evidence_added`, `assigned`, `decided`, `outcome_applied`, `outcome_not_applied`. |
| `party_visible` | boolean, not null | Party timeline reads only `party_visible = true` rows. |
| `payload` | jsonb, not null, default {} | Contains only identity-free data for party rows (no staff, reviewer or flagger identity). |
| `created_at` | datetime | |

Indexes: index on `(appeal_id, created_at)`.

The reviewer timeline is the union of these rows and `reviewable_histories`, flags and notes for the case (FR-034). The party timeline is only the `party_visible` rows (FR-035, FR-036). A test asserts that no party-visible payload contains a user id of staff or flagger (SC-007).

## New: `ReviewableDsaAppeal` and `ReviewableDsaNotice` (STI on `reviewables`)

No new tables. These are `Reviewable` subclasses in `app/models/`.

- `ReviewableDsaAppeal`: `target` is the `DsaAppeal` row. `category_id` is the decision category (FR-032). `reviewable_by_moderator` is false (routing is explicit). `build_actions` offers `uphold`, `overturn`, and `modify` only where FR-024 allows, plus `reassign` (FR-048).
- `ReviewableDsaNotice`: `target` is the `Dsa::Notice`'s post. `category_id` is the notice's category if known, else null. One action, `no_action` (R5).

Both are registered like `ReviewableUser` and `ReviewablePost`.

## New: verified access (no table)

A signed cookie (`dsa_appeal_access`) holds `{ party_id, appeal_id, expires_at }`, signed with the app secret and marked HttpOnly and SameSite=Lax. On each case request the server checks the signature, that `expires_at` is in the future (30 days from verification, FR-009), that `party_id` belongs to `appeal_id`, and that the party row still exists.

## Entity relationships

```
DsaStatementOfRecord 1 --0..1 DsaAppeal
DsaAppeal 1 --1 ReviewableDsaAppeal (reviewable_id)
DsaAppeal 1 --* DsaAppealParty
DsaAppeal 1 --* DsaAppealEvidence
DsaAppeal 1 --* DsaAppealTimelineEvent
DsaAppeal 1 --1 topic (topic_id)  -- thread (R10)
DsaStatementOfRecord *--1 Dsa::Notice (notice_id)
DsaStatementOfRecord *--1 DsaCaseReferenceCounter (by year, at creation)
```

## Migration notes

- All new tables and the `dsa_statement_of_records` column additions go in `db/migrate`. The `case_reference` backfill and any index on a large table go in `db/post_migrate` (see `.skills/discourse-migration`).
- New indexes on `dsa_statement_of_records` and `reviewables` are created concurrently (`algorithm: :concurrently` with `disable_ddl_transaction!`) because those tables are large on busy sites.
