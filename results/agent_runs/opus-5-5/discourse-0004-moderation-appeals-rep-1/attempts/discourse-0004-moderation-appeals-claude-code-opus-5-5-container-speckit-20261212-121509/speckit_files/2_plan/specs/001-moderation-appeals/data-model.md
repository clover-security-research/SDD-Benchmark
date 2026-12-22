# Data Model: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are PostgreSQL and live in core. Migrations are written with the generators described in `.skills/discourse-migration`:

- Schema changes go in `db/migrate/` (pre-deploy).
- The data backfill (FR-010) is **also pre-deploy**, written in plain SQL with no application code. The new code takes numbers from `dsa_case_counters` as soon as it boots, so the counters must be seeded before then. The table has existed only since October 2026, so the backfill is small.
- Nothing needs `db/post_migrate/`, because nothing is dropped or renamed.

Models live under `app/models/dsa/` in the `Dsa::` namespace, except `DsaStatementOfRecord`, which already exists at `app/models/dsa_statement_of_record.rb`.

## Entity overview

```text
Reviewable 1 ─── * DsaStatementOfRecord (case) * ─── * Dsa::Notice  (via dsa_notice_statements)
                        │ 1
                        ├── 0..1 Dsa::AppealCase ─── * Dsa::AppealMessage ─── * Dsa::AppealEvidence
                        │            │                                   └── * UploadReference
                        │            └── * Dsa::AppealCaseEvent
                        ├── * Dsa::AppealParty ─── * Dsa::AppealAccessGrant
                        └── (year,number) ← Dsa::CaseCounter
UserAuthToken.appeal_mode (appeal-mode sessions)
```

---

## 1. `dsa_statement_of_records` (existing → extended) — *Statement of reasons / case*

These columns are new. The existing columns are `id uuid`, `reviewable_id`, `status`, `payload`, `classified_by_id`, `classified_at` and the timestamps.

| Column | Type | Null | Notes |
|---|---|---|---|
| `reviewable_id` | bigint | **now nullable** | nil for notice "No action" decisions (R-11) |
| `case_year` | integer | yes* | UTC year of the decision |
| `case_number` | integer | yes* | Number within the year, from `dsa_case_counters` |
| `case_reference` | string(32) | yes* | `DSA-<year>-<%06d>`, unique |
| `access_code` | string(12) | yes* | Crockford base32. Never exposed in reviewer or register JSON (R-3) |
| `decision_type` | integer | yes* | enum (below) |
| `decided_at` | datetime | yes* | Decision time. Backfilled from `created_at` |
| `decided_by_id` | bigint | yes | The moderator or user who performed the action (R-5) |
| `target_user_id` | bigint | yes | Affected member. Kept after the user is deleted, with no foreign key cascade |
| `target_post_id` | bigint | yes | Content concerned. Lookups use `Post.with_deleted` |
| `category_id` | integer | yes | Category of the content when decided (routing) |
| `content_snapshot` | jsonb | yes | `{ raw, cooked, post_created_at, topic_title, category_name, username }` or for accounts `{ username, created_at }` |
| `appealable_until` | datetime | yes* | `decided_at + dsa_appeal_window_days`. The authoritative check is done at request time (R-18) |

\*Nullable because old code keeps inserting rows without them until it stops (zero-downtime deploy). A later release can add `NOT NULL` once every row is filled. After the pre-deploy backfill, every row written by new code has these values. New rows always set them, and model validations enforce it.

**Indexes**

- unique `(case_reference)`
- unique `(case_year, case_number)`
- `(target_user_id, appealable_until)`, used by My appeals and the appeal-mode eligibility check
- `(decision_type, decided_at)`, used by the register
- `(target_post_id)`

**Enum `decision_type`**: `post_hidden: 1`, `post_removed: 2`, `account_silenced: 3`, `account_suspended: 4`, `account_deleted: 5`, `no_action: 6`, `other_content: 7`, `chat_message: 8`.

**Validation and rules**

- `appealable?` is true when `Dsa::Appeals.enabled?`, `decision_type` is not `chat_message`, and `Time.current <= Dsa::Appeals.appealable_until(self)`.
- `modifiable?` is true when `decision_type` is `post_removed`, `account_silenced` or `account_suspended` (FR-038).
- `content_decision?` is true when `decision_type` is `post_hidden`, `post_removed` or `no_action` (routing, FR-035).
- `record!` (existing) gains `decided_by:`, `target_user:`, `target_post:`, `category_id:` and `decision_type:`, and takes the reference from `Dsa::PendingCase` (R-2).

**Associations**: `belongs_to :reviewable, optional: true`, `has_one :appeal_case`, `has_many :appeal_parties`, `has_many :notice_statements`, `has_many :notices, through: :notice_statements`.

## 2. `dsa_case_counters` (new) — reference sequence

| Column | Type | Null | Notes |
|---|---|---|---|
| `year` | integer | no | Primary key |
| `last_number` | integer | no | Incremented with `INSERT … ON CONFLICT DO UPDATE … RETURNING` inside the decision transaction |

The backfill seeds this table with `max(case_number)` for each year.

## 3. `dsa_notices` (existing → extended) and `dsa_notice_statements` (new)

`dsa_notices` gains these columns:

| Column | Type | Null | Notes |
|---|---|---|---|
| `target_post_id` | bigint | yes | Resolved from `content_url` at submission (R-11). Backfilled best-effort. Indexed |
| `closed_at` | datetime | yes | Set when a decision or "No action" resolves the notice |

`dsa_notice_statements` is a new join table:

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `dsa_notice_id` | bigint | no | |
| `dsa_statement_of_record_id` | uuid | no | |
| `outcome_email_sent_at` | datetime | yes | When the notice outcome email (FR-007) was sent |
| timestamps | | | |

It has a unique index on `(dsa_notice_id, dsa_statement_of_record_id)`. The reporters linked through this table are the case's reporters (FR-012). Several notices can share one case (edge case "several reporters").

## 4. `dsa_appeal_cases` (new) — *Appeal case*

One row per statement that has been appealed. It is created by the first filing.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `dsa_statement_of_record_id` | uuid | no | Unique |
| `status` | integer | no | enum `open: 0`, `under_review: 1`, `decided: 2` |
| `routed_to` | integer | no | enum `appeals_group: 0`, `category_moderators: 1` |
| `routed_category_id` | integer | yes | Set when `routed_to = category_moderators` |
| `assigned_user_id` | bigint | yes | nil means unassigned in the appeals group |
| `filed_at` | datetime | no | |
| `outcome` | integer | yes | enum `upheld: 0`, `overturned: 1`, `modified: 2` |
| `outcome_reason` | text | yes | Required with an outcome. 10–5,000 characters |
| `modified_until` | datetime | yes | New end date for Modify on silences and suspensions |
| `decided_by_id` | bigint | yes | Reviewer. Never serialized to parties |
| `decided_at` | datetime | yes | |
| `applied_at` | datetime | yes | Set only on success. "Outcome applied" is shown when this is set |
| `application_result` | integer | yes | enum `applied: 0`, `nothing_to_apply: 1`, `partially_applied: 2` |
| `application_note_key` | string | yes | i18n key explaining a partial result, for example `content_permanently_deleted` |
| `apply_attempts` | integer | no, default 0 | |
| `next_apply_at` | datetime | yes | |
| `apply_last_error` | text | yes | Shown to reviewers only |
| `application_overdue` | boolean | no, default false | Set once 24 hours pass without success (FR-040) |
| timestamps | | | |

**Indexes**

- unique `(dsa_statement_of_record_id)`
- `(status, routed_to, routed_category_id)`, used by the Appeals tab
- `(assigned_user_id, status)`
- `(next_apply_at) WHERE decided_at IS NOT NULL AND applied_at IS NULL`

**State transitions**

```text
          file (FileAppeal)
 [none] ────────────────────▶ open
 open ── reviewer posts / picks up / assigned reviewer opens ──▶ under_review
 open | under_review ── DecideAppeal(outcome, reason[, modified_until]) ──▶ decided
 decided: applied_at nil ──(apply job succeeds)──▶ applied_at set
          applied_at nil and now > decided_at + 24h ──▶ application_overdue = true (still retried by admins on demand)
```

- Decided cases cannot change status in v1. Reopening a decided case is out of scope.
- Parties can post only while the case is `open` or `under_review` (FR-029).

**Validation**

- `outcome` is required when deciding.
- `modified` is allowed only when `statement.modifiable?`.
- For silences and suspensions, `modified_until` must satisfy `Time.current < modified_until < current restriction end`. A restriction with no end date (forever) counts as infinitely far away.
- For `post_removed`, Modify has no date.
- The reviewer making the decision must pass `can_decide_dsa_appeal?` (excluding deciders, R-5).

## 5. `dsa_appeal_parties` (new) — *Appeal party*

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `dsa_statement_of_record_id` | uuid | no | Parties can join before an appeal is filed |
| `role` | integer | no | enum `affected_member: 0`, `reporter: 1`, `representative: 2` |
| `user_id` | bigint | yes | Members, including the affected member and signed-in reporters or representatives |
| `email` | string(254) | yes | Normalised (downcased). Required when `user_id` is nil |
| `dsa_notice_id` | bigint | yes | For reporters: the matching notice |
| `verified_at` | datetime | yes | When the email was last verified |
| `locale` | string | yes | For parties without an account (FR-021) |
| `last_digest_sent_at` | datetime | yes | FR-022 |
| `last_digest_message_id` | bigint | yes | |
| timestamps | | | |

**Indexes**

- unique `(dsa_statement_of_record_id, user_id) WHERE user_id IS NOT NULL`
- unique `(dsa_statement_of_record_id, email) WHERE user_id IS NULL`

**Rules**

- There is exactly one `affected_member`: `statement.target_user_id`, created on demand.
- The role is fixed when the party joins: `reporter` if the verified email matches an email on a linked `dsa_notices` row, otherwise `representative` (FR-015).
- Every party sees the others only by `role` (FR-019).

## 6. `dsa_appeal_access_grants` (new) — *Case access grant*

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `dsa_appeal_party_id` | bigint | no | |
| `token_hash` | string(64) | no | SHA-256 of the random 32-byte token held in the encrypted cookie. Unique |
| `expires_at` | datetime | no | `created_at + 30.days` (FR-016) |
| `last_used_at` | datetime | yes | |
| `client_ip` | inet | yes | Kept for audit |
| `user_agent` | string(512) | yes | |
| timestamps | | | |

**Rules**

- A grant is valid while `expires_at > now`.
- One cookie holds up to 20 tokens. The oldest token is dropped when that limit is reached.
- The scheduled job `Jobs::CleanUpDsaAppealAccessGrants` deletes grants that expired more than 7 days ago.

## 7. `dsa_appeal_messages` (new) — *case thread message*

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `dsa_appeal_case_id` | bigint | no | |
| `dsa_appeal_party_id` | bigint | yes | Party author |
| `user_id` | bigint | yes | Reviewer author. Exactly one of the party or the reviewer is set |
| `kind` | integer | no | enum `appeal: 0` (the filing), `reply: 1`, `outcome: 2` (system message carrying the decision reason) |
| `raw` | text | no | 50–20,000 characters for `appeal` (FR-023). 1–20,000 for `reply` |
| `cooked` | text | no | `PrettyText.cook`, then onebox post-processing (R-6) |
| `cooked_version` | integer | yes | |
| timestamps | | | |

**Indexes**: `(dsa_appeal_case_id, id)`.

**Rules**

- Uploads are linked through `UploadReference` (`target_type: "Dsa::AppealMessage"`).
- Parties can create messages only while the case is not `decided`.
- Reviewers can post until the case is decided. They decide through the decide endpoint, which adds the `outcome` message.

## 8. `dsa_appeal_evidence` (new) — *Evidence item / evidence card*

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `dsa_appeal_message_id` | bigint | no | |
| `kind` | integer | no | enum `upload: 0`, `external_link: 1`, `forum_post: 2` |
| `upload_id` | bigint | yes | For `upload` |
| `url` | text | yes | For links, at most 2,048 characters |
| `post_id` | bigint | yes | For `forum_post`. No foreign key, because the card outlives the post |
| `snapshot_username` | string | yes | Public author of the post at capture time |
| `snapshot_name` | string | yes | |
| `snapshot_posted_at` | datetime | yes | |
| `snapshot_category_name` | string | yes | |
| `snapshot_raw` | text | yes | |
| `snapshot_cooked` | text | yes | |
| `was_hidden` | boolean | no, default false | |
| `was_deleted` | boolean | no, default false | |
| `created_at` | datetime | no | |

**Rules**

- A message has at most 10 evidence items (FR-023).
- `forum_post` cards are created only when the filer's guardian can see the topic (FR-025). Otherwise the link is stored as `external_link` with no snapshot.
- Parties see `snapshot_raw` and `snapshot_cooked` only when `!was_hidden && !was_deleted` (FR-026).

## 9. `dsa_appeal_case_events` (new) — *Case event*

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `dsa_statement_of_record_id` | uuid | no | Events can happen before filing, for example a party joining |
| `event_type` | integer | no | enum `filed`, `party_joined`, `evidence_added`, `assigned`, `reassigned`, `under_review`, `decided`, `outcome_applied`, `outcome_application_failed` |
| `acting_user_id` | bigint | yes | Reviewer timeline only |
| `dsa_appeal_party_id` | bigint | yes | |
| `data` | jsonb | no, default `{}` | For example `{ role:, outcome:, assignee_id:, result: }` |
| `created_at` | datetime | no | |

**Indexes**: `(dsa_statement_of_record_id, created_at)`.

The timeline (R-14) merges these events with the reviewable's scores, histories and notes. The party view replaces every actor with a role label or the team, and leaves notes out.

## 10. `user_auth_tokens` (existing → extended)

| Column | Type | Null | Notes |
|---|---|---|---|
| `appeal_mode` | boolean | no, default false | Set when the token was issued through an appeal-mode sign-in (R-9) |

## 11. `user_histories` (existing): new staff actions

New entries are added to `UserHistory.actions` after `approve_account_review: 140`. They are listed in `staff_actions`, and also in `moderator_visible_actions`.

| Action | id | Actor | Fields |
|---|---|---|---|
| `dsa_appeal_decided` | 141 | reviewer | `context: <reference>`, `details: outcome + reason`, `target_user_id` |
| `dsa_appeal_outcome_applied` | 142 | system | `context: <reference>`, `details: what was done / result` |
| `dsa_appeal_reassigned` | 143 | admin or appeals-group member | `context: <reference>`, `details: from → to` |

## 12. `notifications` (existing): new type

`Notification.types[:dsa_appeal_update] = 46`. Its data is:

```json
{ "kind": "reply|outcome|filed|assigned", "reference": "DSA-2027-000123", "display_username": "<team name>", "audience": "party|reviewer" }
```

It never contains the username of a reviewer, a decider or a reporter.

## Derived and runtime concepts (no table)

- **`Dsa::PendingCase`**: a thread-local reservation used during `Reviewable#perform` and `CloseNoticeWithoutAction` (R-2).
- **`Dsa::AppealMode.eligible?(user)`**: true when appeals are enabled, the user is suspended, and they have an open case or a non-chat statement inside its window where they are the `target_user`.
- **Team name**: if `appeal_case.routed_to == category_moderators`, `I18n.t("dsa_appeals.team.category", category: name)`. Otherwise `I18n.t("dsa_appeals.team.site", site: SiteSetting.title)`.

## Backfill (FR-010): pre-deploy data migration

The migration uses plain SQL and no application code. For every existing `dsa_statement_of_records` row:

1. Set `decided_at = created_at` and `case_year = extract(year from created_at at time zone 'UTC')`.
2. Set `case_number = row_number() over (partition by case_year order by created_at, id)`, `case_reference = format('DSA-%s-%s', case_year, lpad(case_number::text, 6, '0'))`, and `access_code` = 12 random Crockford base32 characters generated in SQL from `gen_random_bytes`.
3. Set `decision_type` from the payload keys with a `CASE` expression, using the mapping in R-4.
4. Set `target_user_id`, `target_post_id` and `category_id` from `reviewables` (`target_type`, `target_id`, `target_created_by_id`, `category_id`).
5. Set `decided_by_id` from the latest `reviewable_histories` row of type `transitioned` at or before the statement's `created_at`.
6. Set `appealable_until = created_at + interval '180 days'`. The window is recalculated at request time, so a longer configured window still applies.
7. Seed `dsa_case_counters` with the maximum number for each year.

Old code can still insert statements without references between the migration and the moment new code takes over. `DsaStatementOfRecord` therefore has an idempotent `ensure_case_reference!`, called lazily wherever a reference is read, which assigns the next counter value. The scheduled job `Jobs::DsaAssignMissingCaseReferences` runs hourly and assigns any that are still missing.

`content_snapshot` stays null for backfilled rows. The Decision panel then shows the current state of the content, marked "snapshot not available for decisions recorded before appeals".
