# Data Model: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables live in the core PostgreSQL database. Migrations follow `.skills/discourse-migration` (schema changes in `db/migrate`, data backfill in `db/post_migrate`). Enums are Rails integer enums. "Party-visible" marks data that may appear in anything delivered to a party; everything else is reviewer/admin only.

## Entity overview

```text
dsa_reference_counters (year)                       dsa_notices ──┐ statement_of_record_id
                                                                   ▼
reviewables ◄── reviewable_id (nullable) ── dsa_statement_of_records  (Decision, uuid)
                                              │ 1           │ 1        │ 1
                                              │             │          └── dsa_decision_snapshots (0..1)
                                              │ *           │ 0..1
                                   dsa_appeal_parties   dsa_appeal_cases (Appeal case)
                                      │ *  │ 1              │ 1   │ 1    │ 1
               dsa_appeal_access_grants    │                │     │      └── dsa_appeal_notes (*)
                                           └────── author ──┤     │
                                                 dsa_appeal_messages (*) ── dsa_appeal_evidence (*)
                                                                  │
                                         dsa_appeal_events (*) ◄──┘ (statement + optional case)
users ◄── dsa_appeal_sessions (appeal mode)
```

## 1. Decision — `dsa_statement_of_records` (existing, extended)

Existing columns: `id uuid`, `reviewable_id`, `status`, `payload jsonb`, `classified_by_id`, `classified_at`, timestamps.

| Column | Type | Null | Notes |
|---|---|---|---|
| `reviewable_id` | bigint | **now nullable** | `NULL` for notice "no action" decisions |
| `reference` | string(20) | yes (backfilled, then always set) | `DSA-<year>-<number>`; unique index. Party-visible, public in register |
| `reference_year` | integer | yes | UTC year at record time |
| `reference_number` | integer | yes | sequential per year; unique (`reference_year`, `reference_number`) |
| `decision_type` | integer enum | not null, default `other` | `post_hidden`, `post_removed`, `post_rejected`, `silenced`, `suspended`, `account_deleted`, `no_action`, `chat_message`, `other` |
| `target_user_id` | bigint | yes | affected account (nullable after account deletion keeps the id; no FK) |
| `target_post_id` | bigint | yes | content concerned (post-level types) |
| `target_topic_id` | bigint | yes | |
| `category_id` | integer | yes | category of the content **at decision time** (routing, FR-033) |
| `performed_by_id` | bigint | yes | moderator who took the decision (reviewer-only) |
| `appeal_window_days` | integer | not null, default 180 | snapshot of `dsa_appeal_window_days` |
| `access_code_digest` | string | yes | HMAC-SHA256 of the case access code; `NULL` until generated |
| `access_code_rotated_at` | datetime | yes | |
| `affected_email_hmac` | string | yes | HMAC of the affected user's email at decision time (deleted-account matching, FR-013) |
| `restriction_snapshot` | jsonb | not null, default `{}` | e.g. `{suspended_at, suspended_till, silenced_till, user_history_id, post_hidden_at, post_deleted_at, post_deleted_by_id}` used to scope outcomes (FR-040) |

Indexes: unique `reference`; unique (`reference_year`, `reference_number`); (`target_user_id`, `created_at`); (`reference_year`, `decision_type`); existing `reviewable_id`.

Derived (model methods, not columns):
- `appealable?` – type in appealable set (research R5) and appeals enabled.
- `appeal_deadline` – end of UTC day of `created_at + max(appeal_window_days, SiteSetting.dsa_appeal_window_days)` days (FR-008, never earlier).
- `within_window?(at = now)`.
- `post_level?` / `account_level?`.

Relationships: `belongs_to :reviewable, optional: true`; `has_one :appeal_case`; `has_one :snapshot` (`Dsa::DecisionSnapshot`); `has_many :parties`; `has_many :events`; `has_many :notices` (`Dsa::Notice#statement_of_record_id`).

Validation: `reference` format `/\ADSA-\d{4}-\d{6,}\z/`; `decision_type` present.

## 2. Reference counter — `dsa_reference_counters` (new)

| Column | Type | Notes |
|---|---|---|
| `year` | integer PK | UTC calendar year |
| `last_number` | integer not null default 0 | incremented with `INSERT … ON CONFLICT … DO UPDATE … RETURNING` inside the decision transaction |

## 3. Decision snapshot — `dsa_decision_snapshots` (new)

The content concerned "as it was when decided" (FR-018/FR-019).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | bigint so `UploadReference` can target it |
| `statement_of_record_id` | uuid not null unique | |
| `post_id` | bigint | |
| `topic_title` | string | |
| `category_name` | string | |
| `raw` | text | |
| `cooked` | text | sanitised cooked HTML |
| `post_created_at` | datetime | |
| `content_url` | text | for `no_action` decisions whose URL did not resolve to a post |
| `source` | integer enum | `decision`, `backfill` |
| `created_at` | datetime | capture time |

Visibility: full `raw/cooked` only to the affected member and reviewers; to notice submitters/representatives only if the post is currently publicly visible (FR-019).

## 4. Notice — `dsa_notices` (existing, extended)

| New column | Type | Notes |
|---|---|---|
| `statement_of_record_id` | uuid | decision recorded on close (FR-006, Story 5 #5) |
| `resolved_post_id` | bigint | post resolved from `content_url` |
| `closed_at` | datetime | |
| `closed_by_id` | bigint | reviewer-only; excluded from deciding (FR-035) |
| `outcome` | integer enum | `no_action` (v1); room for future outcomes |
| `outcome_email_sent_at` | datetime | |

Index: `statement_of_record_id`.

## 5. Appeal case — `dsa_appeal_cases` (new)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | | |
| `statement_of_record_id` | uuid | not null, **unique** | one case per decision (FR-007) |
| `status` | integer enum | not null | `open` (0), `under_review` (1), `decided` (2) – party-visible |
| `filed_at` | datetime | not null | party-visible |
| `filed_by_party_id` | bigint | not null | |
| `routed_group_ids` | integer[] | not null default `{}` | ordered: category groups or appeals group or `[admins]` |
| `routed_category_id` | integer | yes | when routed to a category team (for the team label) |
| `assigned_to_id` | bigint | yes | reviewer-only |
| `assigned_at` | datetime | yes | |
| `decided_by_id` | bigint | yes | reviewer-only |
| `decided_at` | datetime | yes | party-visible |
| `outcome` | integer enum | yes | `upheld`, `overturned`, `modified` – party-visible |
| `outcome_reason` | text | yes | 10–5,000 chars, party-visible |
| `modified_end_at` | datetime | yes | Modify on silence/suspension |
| `outcome_state` | integer enum | not null default `none` | `none`, `pending`, `applied`, `partially_applied`, `failed` – party-visible as "Outcome pending/applied" |
| `outcome_applied_at` | datetime | yes | |
| `outcome_attempts` | integer | not null default 0 | |
| `outcome_report` | jsonb | not null default `{}` | `{applied: [...], skipped: [{action, reason_key}]}`; party view shows translated reasons only |
| `outcome_last_error` | text | yes | reviewer-only |
| `manual_action_flagged_at` | datetime | yes | set after 24 h failure (FR-041) |
| timestamps | | | |

Indexes: unique `statement_of_record_id`; (`status`, `filed_at`); GIN `routed_group_ids`; (`assigned_to_id`) where not null; (`outcome_state`) where `outcome_state = pending`.

### State transitions

```text
          file (party, within window)
 (none) ────────────────────────────► open
 open ── pick up / assign (eligible reviewer) ──► under_review
 under_review ── unassign / reassign ──► open | under_review
 open | under_review ── decide (eligible reviewer, reason) ──► decided
 decided: terminal (no second appeal)

 outcome_state:
 none ──decide(uphold)──► applied (nothing to apply; outcome_applied_at = decided_at)
 none ──decide(overturn|modify)──► pending ──job ok──► applied | partially_applied
                                         └─ 24 h without success ──► failed (+ appeals group alerted)
 failed ── reviewer "mark handled manually" ──► applied (logged)
```

Validation rules:
- File only if decision `appealable?`, `within_window?`, no existing case, appeals enabled, actor is a non-removed party.
- Decide requires eligibility (FR-035), authority (FR-038), reason present; `modified` only for types with Modify in FR-039; `modified_end_at` must be `> now` and `<` current end (`suspended_till`/`silenced_till`), and the restriction must still be the snapshotted one.

## 6. Party — `dsa_appeal_parties` (new)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | | |
| `statement_of_record_id` | uuid | not null | parties attach to the decision (they may join before filing) |
| `role` | integer enum | not null | `affected_member`, `notice_submitter`, `representative` – party-visible as label |
| `user_id` | bigint | yes | account, when signed in / matched |
| `email` | string | yes | verified email for accountless parties; **never** party-visible |
| `notice_id` | bigint | yes | for notice submitters |
| `verified_at` | datetime | yes | |
| `removed_at` / `removed_by_id` | datetime / bigint | yes | FR-016; access ends immediately |
| `reply_emails_enabled` | boolean | not null default true | FR-045 |
| `last_reply_email_at` | datetime | yes | hourly throttle |
| `last_notified_message_id` | bigint | yes | digest cursor |
| `locale` | string | yes | FR-046 |
| `unsubscribe_key` | string | not null | random, unique; signed link |
| timestamps | | | |

Indexes: unique (`statement_of_record_id`, `user_id`) where `user_id IS NOT NULL AND removed_at IS NULL`; unique (`statement_of_record_id`, lower(`email`)) where `email IS NOT NULL AND removed_at IS NULL`; `unsubscribe_key` unique; (`user_id`).

Rules: role assignment per research R9; only `representative` can be removed by reviewers (FR-016); affected member is created implicitly for the signed-in target user on first access.

## 7. Case access grant — `dsa_appeal_access_grants` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `party_id` | bigint not null | |
| `token_digest` | string not null unique | SHA-256 of the cookie token |
| `expires_at` | datetime not null | `created_at + 30 days` (FR-014) |
| `revoked_at` | datetime | set on party removal |
| `client_ip` | inet | |
| `last_used_at` | datetime | |
| `created_at` | datetime | |

Valid iff `revoked_at IS NULL AND expires_at > now AND party.removed_at IS NULL`.

## 8. Appeal session — `dsa_appeal_sessions` (new, appeal mode)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `user_id` | bigint not null | suspended member |
| `token_digest` | string not null unique | |
| `expires_at` | datetime not null | min(`suspended_till`, now + `SiteSetting.maximum_session_age` hours) |
| `revoked_at` | datetime | sign-out |
| `client_ip` | inet / `user_agent` text | |
| `last_seen_at` / `created_at` | datetime | |

Valid iff not revoked, not expired, `user.suspended?`, and `Dsa::AppealMode.eligible?(user)` (open case, or in-window appealable decision targeting the user, with appeals enabled). Re-evaluated on every request (FR-032).

## 9. Case message — `dsa_appeal_messages` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `appeal_case_id` | bigint not null | |
| `author_kind` | integer enum | `party`, `team` |
| `party_id` | bigint | when `party` |
| `user_id` | bigint | real author for accounts and reviewers (reviewer-only) |
| `raw` | text not null | appeal (first message): 50–20,000 chars (FR-023); replies: site post length limits |
| `cooked` | text not null | `PrettyText.cook` without mentions/hashtag notifications |
| `is_appeal` | boolean not null default false | the filing message |
| `created_at` | datetime | |

Messages are immutable in v1 (no edit history to leak). Index (`appeal_case_id`, `id`). Uploads via `UploadReference(target: message)`. Ineligible reviewers cannot create `team` messages (FR-036).

## 10. Evidence — `dsa_appeal_evidence` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | bigint so snapshots can hold `UploadReference`s |
| `message_id` | bigint not null | |
| `kind` | integer enum | `forum_post`, `external_link`, `upload` |
| `url` | text | raw link; for unavailable forum posts **reviewer-only** |
| `upload_id` | bigint | |
| `post_id` | bigint | resolved post (reviewer-only when unavailable) |
| `available` | boolean not null | `false` → "post not available" card |
| `snapshot` | jsonb | `{author_username, author_name, post_created_at, category_name, topic_title, cooked}` captured at submission; never updated |
| `created_at` | datetime | |

Validation: ≤ 10 evidence rows per message (FR-023).

## 11. Case event — `dsa_appeal_events` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `statement_of_record_id` | uuid not null | events may precede filing (party joined) |
| `appeal_case_id` | bigint | |
| `event_type` | integer enum | `filed`, `party_joined`, `party_removed`, `evidence_added`, `assigned`, `unassigned`, `reassigned`, `status_changed`, `decided`, `outcome_applied`, `outcome_partially_applied`, `outcome_failed`, `access_code_rotated`, `manual_action_flagged` |
| `party_visible` | boolean not null | `assigned`/`reassigned`/`unassigned`/`access_code_rotated`/`manual_action_flagged` are reviewer-only |
| `acting_user_id` | bigint | reviewer-only |
| `party_id` | bigint | used only to show the role label |
| `data` | jsonb | reviewer-only details (from/to assignee etc.) |
| `created_at` | datetime | |

Party-facing history (FR-048) = `party_visible` events rendered as `{event_type, created_at, role_label?}` only. Reviewer timeline (FR-047) = reviewable histories, scores, notes, statement payload + all events with identities.

## 12. Internal note — `dsa_appeal_notes` (new)

`id`, `appeal_case_id`, `user_id`, `content` (≤ 5,000), `created_at`. Reviewer-only; never in case file (FR-048).

## Changes to existing enums / registries

| Registry | Addition |
|---|---|
| `UserHistory.actions` | `appeal_decided`, `appeal_outcome_applied`, `appeal_reassigned` (next free values after 140) + `staff_actions` list |
| `Notification.types` | `dsa_appeal` (next free value after 42) |
| `ProblemCheck` registry | `ProblemCheck::DsaAppealsDisabled` |
| `Jobs::ExportCsvFile` | entity `dsa_appeals_register` (admin-only) |
| Reports | `dsa_appeals` |
| `UploadReference` targets | `Dsa::AppealMessage`, `Dsa::DecisionSnapshot`, `Dsa::AppealEvidence` |
| User deletion (`UserDestroyer`) | keep decisions/cases; null `user_id` on parties, keep email HMAC; delete appeal sessions |

## Data retention

Decisions, cases, messages, evidence and events are records of the decision (DSA Art. 20/24) and are not deleted with the user. Access grants and appeal sessions are pruned 30 days after expiry by `Jobs::DsaAppealsCleanup` (daily).
