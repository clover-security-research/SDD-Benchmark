# Phase 1 Data Model: Moderation Appeals

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new tables are core tables. Models live under `app/models/dsa/`. Columns
marked *internal* must never appear in a party serializer, email, notification
or case file (FR-024, FR-026).

## Overview

```text
DsaStatementOfRecord 0..1 ──── 1 Dsa::Decision 1 ──── 0..1 Dsa::AppealCase
Dsa::Notice *  ──(dsa_decision_notices)──  * Dsa::Decision
Dsa::Decision 1 ──── * Dsa::AppealParty  (principal 1 ──── * representatives)
Dsa::AppealParty 1 ──── * Dsa::AppealAccess
Dsa::AppealParty 1 ──── 0..1 Dsa::AppealDraft
Dsa::AppealCase 1 ──── * Dsa::AppealSubmission 1 ──── * Dsa::AppealEvidenceItem
Dsa::Decision 1 ──── * Dsa::AppealEvent
```

Parties and events hang off the decision, not the case, because a party, its
representative code and "representative joined" events exist before an appeal
is filed.

## Existing tables changed

### `dsa_notices` (`Dsa::Notice`)

| Column | Type | Notes |
|---|---|---|
| `status` | integer, not null, default 0 | `open`, `closed` |
| `closed_at` | datetime | |
| `closed_by_id` | bigint | *internal* |
| `outcome` | integer | `no_action`, `action_taken` |
| `resolved_post_id` | bigint | post the reported link resolves to, set at closing |
| `outcome_sent_at` | datetime | outcome email sent once |

### `users`, `posts`, `dsa_statement_of_records`

Unchanged.

## New tables

### `dsa_decision_sequences`

| Column | Type | Notes |
|---|---|---|
| `year` | integer, primary key | UTC calendar year |
| `last_number` | integer, not null | incremented atomically |

### `dsa_decisions` (`Dsa::Decision`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | |
| `reference` | string, not null, unique | `DSA-<year>-<number>` (FR-001) |
| `reference_year`, `reference_number` | integer, not null | unique together |
| `kind` | integer, not null | `post_hidden`, `post_removed`, `silenced`, `suspended`, `account_deleted`, `no_action`, `other` |
| `appealable_in_product` | boolean, not null | false for `other` and chat content (research R4) |
| `statement_of_record_id` | uuid, unique, null | null for `no_action` |
| `reviewable_id` | bigint, null | |
| `action_id` | string | review action performed |
| `decided_at` | datetime, not null | |
| `appeal_deadline_at` | datetime, not null | `decided_at` + window at recording; only ever moved later (FR-002) |
| `decided_by_id` | bigint | *internal* |
| `excluded_user_ids` | bigint[], not null, default `{}` | *internal*: decision-maker and flaggers/reporters at decision time |
| `target_user_id` | bigint, null | the member concerned; null once the account is deleted |
| `target_email_digest` | string, null | `account_deleted` only: keyed digest of the deleted account's address; purged when the window and any case have ended |
| `target_was_staff` | boolean, not null, default false | |
| `post_id`, `topic_id` | bigint, null | content concerned |
| `category_id` | bigint, null | category when decided; routing uses this, not the current one |
| `content_url` | text, null | the reported link (`no_action`) |
| `community_rule` | text, null | rule text for the Decision panel and register |
| `facts` | text, null | |
| `restriction_ends_at` | datetime, null | end date imposed by the decision |
| `snapshot` | jsonb, not null, default `{}` | content as decided: `raw`, `cooked`, `topic_title`, `author_username`, `post_created_at`, `source` (`decision` or `backfill`) |
| `anonymous_viewable` | boolean, not null, default false | content viewable signed out, measured before the action (FR-021) |
| `effect_markers` | jsonb, not null, default `{}` | *internal*: see research R14 |
| `content_withheld_at` | datetime, null | FR-022 |
| `content_withheld_by_id` | bigint, null | *internal* |
| `content_withheld_description` | text, null | shown to the party instead of the content |
| `created_at`, `updated_at` | datetime | |

Indexes: unique `reference`; unique `(reference_year, reference_number)`;
unique `statement_of_record_id` where not null; `(target_user_id,
appeal_deadline_at)` (My appeals and the per-request appeal-access check);
`post_id`; `(decided_at)` (register).

Rules:

- Created inside the `Reviewable#perform` transaction (prepare/finalize,
  research R3) or by the notice-closing service.
- `appeal_deadline_at` is never decreased.
- `kind`, `decided_at`, `snapshot` and `anonymous_viewable` are immutable after
  finalize.

### `dsa_decision_notices`

| Column | Type | Notes |
|---|---|---|
| `decision_id` | bigint, not null | |
| `notice_id` | bigint, not null | |
| `created_at` | datetime | |

Unique `(decision_id, notice_id)`. For a `no_action` decision there is exactly
one row.

### `dsa_appeal_cases` (`Dsa::AppealCase`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | |
| `decision_id` | bigint, not null, **unique** | at most one case per decision (FR-006) |
| `status` | integer, not null | `open`, `under_review`, `decided` |
| `filed_at` | datetime, not null | |
| `filed_by_party_id` | bigint, not null | |
| `routed_team` | integer, not null | `category`, `appeals_group`, `admins`, `unassignable` |
| `routed_category_id` | bigint, null | |
| `assigned_to_id` | bigint, null | *internal* |
| `outcome` | integer, null | `upheld`, `overturned`, `modified` |
| `outcome_reason` | text, null | goes to all parties |
| `outcome_reason_cooked` | text, null | |
| `outcome_team_label` | jsonb, null | `{ "kind": "site" }` or `{ "kind": "category", "name": … }`, fixed when decided |
| `modified_ends_at` | datetime, null | Modify on an account measure |
| `decided_at` | datetime, null | |
| `decided_by_id` | bigint, null | *internal* |
| `application_status` | integer, not null, default `none` | `none`, `pending`, `applied`, `not_applied` |
| `application_result` | jsonb, not null, default `{}` | what was and was not changed, and why |
| `applied_at` | datetime, null | |
| `application_attempts` | integer, not null, default 0 | |
| `returned_reviewable_id` | bigint, null | review item created by overturning `no_action` |
| `lock_version` | integer, not null, default 0 | |
| `created_at`, `updated_at` | datetime | |

Indexes: unique `decision_id`; `(status, routed_team, routed_category_id)`;
`assigned_to_id`; `(application_status)` where pending.

State transitions:

```text
(no case) ──file──▶ open ──pick up / assign──▶ under_review ──decide──▶ decided
                     └────────────────decide────────────────────────────▶ decided
under_review ──unassign──▶ open

application_status (after decide):
  upheld                       → none
  overturned / modified        → pending ──success──▶ applied
                                         ──24h of failure──▶ not_applied
```

Rules:

- `decided` is terminal. Deciding takes a row lock and fails if the case is
  already decided (FR-006, User Story 3 scenario 9).
- `outcome`, `outcome_reason`, `decided_by_id`, `decided_at` are set together.
- `modified` is allowed only for `post_removed`, `silenced`, `suspended`
  (FR-053). `modified_ends_at` must be earlier than the end date currently in
  force (FR-054).
- A reason is required for every outcome.

### `dsa_appeal_parties` (`Dsa::AppealParty`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | |
| `public_id` | uuid, not null, unique | the only party identifier sent to clients |
| `decision_id` | bigint, not null | |
| `role` | integer, not null | `affected`, `notice_submitter`, `representative` |
| `principal_party_id` | bigint, null | set for representatives; the side is the principal |
| `user_id` | bigint, null | |
| `email` | string, null | normalised; accountless parties and reporters. Visible to admins and appeals-group members only (FR-023) |
| `display_name` | string, null | |
| `notice_id` | bigint, null | for notice submitters |
| `locale` | string, null | language for mail to accountless parties |
| `representative_code_version` | integer, not null, default 1 | principals only; the code is derived (research R10) |
| `joined_at` | datetime, null | null until the person first reaches the case |
| `removed_at` | datetime, null | representatives; ends access at once |
| `removed_by_party_id` / `removed_by_user_id` | bigint, null | the latter *internal* |
| `reply_emails_stopped_at` | datetime, null | FR-062 |
| `last_reply_email_at` | datetime, null | once-an-hour limit (FR-061) |
| `created_at`, `updated_at` | datetime | |

Indexes: unique `(decision_id, user_id)` where `user_id` not null and not
removed; unique `(decision_id, lower(email), role)` where `email` not null and
not removed; `principal_party_id`; `user_id`.

Rules:

- A principal's side is itself; a representative's side is its principal.
- The affected party is created when the decision is recorded. For
  `account_deleted` it is created without a user or email and is claimed by a
  verified address that matches `target_email_digest`.
- A notice-submitter party is created when its notice is closed with a link to
  the decision.
- A representative is created only after email verification with the current
  representative code of a principal on that decision (FR-011, FR-012).
- A party with `removed_at` set has no access (FR-013).

### `dsa_appeal_accesses` (`Dsa::AppealAccess`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | |
| `party_id` | bigint, not null | one case, one role (FR-014) |
| `token_digest` | string, not null, unique | SHA-256 of the cookie token |
| `expires_at` | datetime, not null | created + 30 days |
| `revoked_at` | datetime, null | "end access on this browser" |
| `last_used_at` | datetime, null | |
| `created_at` | datetime | |

Valid when not expired, not revoked, and the party is not removed.

### `dsa_appeal_submissions` (`Dsa::AppealSubmission`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | |
| `public_id` | uuid, not null, unique | |
| `case_id` | bigint, not null | |
| `author_kind` | integer, not null | `party`, `team` |
| `author_party_id` | bigint, null | when `party` |
| `author_user_id` | bigint, null | *internal*; the reviewer, when `team` |
| `side_party_id` | bigint, null | author's side, when `party` |
| `to_all_sides` | boolean, not null, default false | team replies |
| `audience_side_ids` | bigint[], not null, default `{}` | team replies addressed to chosen sides |
| `team_label` | jsonb, null | signature fixed when written (FR-025) |
| `kind` | integer, not null | `appeal`, `reply` |
| `raw` | text, not null | |
| `cooked` | text, not null | |
| `created_at` | datetime | |

Rules:

- `appeal` text is 50 to 20,000 characters (FR-028), enforced in the service
  contract. Replies: 1 to 20,000.
- At most 10 evidence items per submission (FR-028).
- Parties may post only while the decision can be appealed (to file) or the
  case is open or under review (to reply). No party posts after `decided`
  (FR-029).
- Not editable, not deletable by parties.
- A party sees a submission when its `side_party_id` is their side, or it is a
  team submission with `to_all_sides` or with their side in
  `audience_side_ids`. Reviewers see all (FR-018, FR-019).

### `dsa_appeal_evidence_items` (`Dsa::AppealEvidenceItem`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | |
| `public_id` | uuid, not null, unique | |
| `submission_id` | bigint, not null | |
| `position` | integer, not null | |
| `kind` | integer, not null | `upload`, `external_link`, `forum_link` |
| `upload_id` | bigint, null | storage address never serialized |
| `original_filename` | string, null | |
| `url` | text, null | links |
| `preview_html` | text, null | external link preview, filled by a job |
| `linked_post_id` | bigint, null | *internal* for parties; resolved forum post |
| `submitter_could_view` | boolean, not null, default false | FR-031 |
| `card` | jsonb, null | captured only when `submitter_could_view`: author, date, category, topic title, raw, cooked |
| `created_at` | datetime | |

Card content is shown to a viewer only when that viewer may currently view the
post themselves; a party also needs `submitter_could_view` (FR-031, FR-032).

### `dsa_appeal_events` (`Dsa::AppealEvent`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | |
| `public_id` | uuid, not null, unique | |
| `decision_id` | bigint, not null | |
| `kind` | integer, not null | `filed`, `party_joined`, `representative_removed`, `representative_code_reset`, `evidence_added`, `assigned`, `reassigned`, `rerouted`, `content_withheld`, `decided`, `applied`, `not_applied`, `access_ended` |
| `visibility` | integer, not null | `internal`, `side`, `all_sides` |
| `side_party_id` | bigint, null | when `side` |
| `actor_user_id` | bigint, null | *internal* |
| `actor_party_id` | bigint, null | |
| `data` | jsonb, not null, default `{}` | party-visible events hold no staff identifier |
| `created_at` | datetime | |

`assigned`, `reassigned`, `rerouted` and `content_withheld` are always
`internal`. `party_joined` and `representative_removed` are `side`.
`decided`, `applied`, `not_applied` are `all_sides`.

### `dsa_appeal_drafts` (`Dsa::AppealDraft`)

| Column | Type | Notes |
|---|---|---|
| `party_id` | bigint, not null, unique | |
| `raw` | text, not null | at most 20,000 characters |
| `evidence` | jsonb, not null, default `[]` | pending link list and uploaded item ids |
| `updated_at` | datetime | |

## Existing models extended without schema change

- `Notification.types`: add `dsa_appeal`. Data: `{ reference, event }` only.
- `UserHistory.actions`: add `dsa_appeal_decided`, `dsa_appeal_outcome_applied`,
  `dsa_appeal_reassigned` (admin-only visibility, research R22).
- `UploadReference`: new target type `Dsa::AppealEvidenceItem`.
- Site settings: see [contracts/settings-and-messages.md](./contracts/settings-and-messages.md).

## Derived values (not stored)

- **Appealable now**: `appealable_in_product` and `now < appeal_deadline_at`
  and no case, and appeals are enabled.
- **Appeal access for a suspended member** (FR-038): any decision with
  `target_user_id = member` and `now < appeal_deadline_at`, or any undecided
  case on such a decision. With appeals disabled: undecided cases only.
- **Representative code**: derived from the party id and
  `representative_code_version`.
- **Eligible reviewer** and **excluded**: research R12.
- **Register entry**: reference, decision date, kind, community rule, appealed
  yes/no, outcome, days from filing to decision.

## Account lifecycle

| Event | Handling |
|---|---|
| Accounts merged | `UserMerger` moves `target_user_id`, party `user_id`, and the internal user columns |
| Account anonymised | party display falls back to the role; snapshot author name replaced |
| Account deleted | party `user_id` and decision `target_user_id` set to null; case and its records remain with the decision |
| Decision record removed | its case, parties, accesses, submissions, evidence (and files), events and drafts are removed with it |

## Migrations

Written with the generators and the rules in `.skills/discourse-migration`.

1. Pre-deploy: create the tables above; add the `dsa_notices` columns.
2. Pre-deploy, SQL only: insert a `dsa_decisions` row for every existing
   statement, numbered per year in `created_at` order, with
   `appeal_deadline_at = created_at + greatest(180, configured window) days`,
   and seed `dsa_decision_sequences`. Inserts nothing on a fresh install.
3. No post-deploy migration. Snapshots, members and markers for backfilled
   rows are filled by a job (research R20).

After migrating: regenerate `db/structure.sql` and model annotations.
