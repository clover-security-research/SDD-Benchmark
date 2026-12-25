# Phase 1 Data Model: Moderation Appeals

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables use `bigint` keys and `timestamps` unless stated. Models live in `app/models/dsa/`. As usual in this codebase, references are indexed without database foreign keys. `db/structure.sql` and model annotations are regenerated with the migrations.

## Relationships

```text
DsaStatementOfRecord 1──0..1 ┐
                             ├─ Dsa::Case 1──0..1 Dsa::Appeal
Dsa::Notice (no_action) 1──0..1 ┘     │
                                      ├──* Dsa::CaseParty ──* Dsa::CaseAccess
Dsa::Notice (action_taken) *──* Dsa::Case (dsa_notice_cases)
                                      ├──* Dsa::CaseMessage ──* Dsa::EvidenceItem
                                      └──* Dsa::CaseEvent
```

## New tables

### `dsa_cases` (`Dsa::Case`)

One row per recorded decision. Written in the decision's transaction; never deleted while its statement exists.

| Column | Type | Rules |
|---|---|---|
| `reference_year`, `reference_number` | integer, not null | Unique together. Year from `decided_at` in UTC |
| `statement_id` | uuid, null | Unique |
| `notice_id` | bigint, null | Unique |
| `decision_type` | integer enum, not null | `post_hidden`, `post_removed`, `post_rejected`, `post_edited`, `silenced`, `suspended`, `account_deleted`, `no_action`, `other_decision` |
| `decided_at` | datetime, not null | |
| `appeal_deadline` | datetime, null | End of the last day, UTC. Set once and never shortened. Null = not appealable |
| `affected_user_id` | bigint, null | Null for `no_action` and after account deletion |
| `account_username` | string, null | Account concerned, as it was at the decision |
| `target_type`, `target_id` | string, bigint, null | Content concerned |
| `category_id` | bigint, null | Category at the decision |
| `reviewable_id` | bigint, null | |
| `decision_maker_ids` | bigint[], not null, default `{}` | |
| `reporter_ids` | bigint[], not null, default `{}` | |
| `content_snapshot` | jsonb, not null, default `{}` | `title`, `raw`, `url`, `created_at`, `hidden_at`, `deleted_at` |
| `snapshot_exact` | boolean, default true | False for backfilled cases |
| `publicly_readable` | boolean, null | Whether a signed-out visitor could read the content just before the decision |
| `restriction` | jsonb, null | `kind`, `starts_at`, `ends_at`, `user_history_id` |
| `overturned_at` | datetime, null | |
| `content_erased_at` | datetime, null | |

**Constraints**: exactly one of `statement_id` and `notice_id`; `no_action` if and only if `notice_id` is set.
**Indexes**: (`affected_user_id`, `appeal_deadline`), (`target_type`, `target_id`), `decided_at`, `reviewable_id`.
**Derived**: `reference`; `community_rule` (from the statement, nil → "Not yet classified"); `window_open?`; `appealable?` = deadline present, window open and no appeal.

### `dsa_case_counters`

`year` integer primary key, `last_number` integer not null. No timestamps.

### `dsa_appeals` (`Dsa::Appeal`)

| Column | Type | Rules |
|---|---|---|
| `case_id` | bigint, not null | **Unique** |
| `filed_by_party_id` | bigint, not null | |
| `status` | integer enum | `open`, `under_review`, `decided` |
| `routed_to` | integer enum | `category_team`, `appeals_group`, `admins` |
| `routed_category_id` | bigint, null | Required for `category_team` |
| `assigned_to_id` | bigint, null | |
| `outcome` | integer enum, null | `upheld`, `overturned`, `modified` |
| `outcome_reason` | text, null | 1–20,000 characters when decided |
| `new_end_at` | datetime, null | Only for `modified` silences and suspensions |
| `decided_by_id`, `decided_at` | bigint, datetime, null | Set together with `outcome` |
| `application_state` | integer enum, null | `pending`, `applied`, `nothing_to_apply`, `failed` |
| `applied_at` | datetime, null | |
| `needs_follow_up` | boolean, default false | Staff task remains |
| `follow_up_reason` | string, null | i18n key |
| `last_activity_at` | datetime, not null | |

**Indexes**: (`status`, `routed_to`, `routed_category_id`), `assigned_to_id`, partial on `application_state = pending`.

### `dsa_case_parties` (`Dsa::CaseParty`)

| Column | Type | Rules |
|---|---|---|
| `case_id` | bigint, not null | |
| `role` | integer enum | `affected_member`, `notice_submitter`, `representative` |
| `represents_party_id` | bigint, null | Required for representatives; must be a non-representative party of the same case |
| `role_number` | integer, not null | Gives "Notice submitter 1" |
| `user_id` | bigint, null | Affected member's account |
| `email` | string, null | Accountless parties and deleted accounts. Erased by retention |
| `notice_id` | bigint, null | For submitters |
| `can_read_content` | boolean, not null | Decides whether content and account are shown |
| `access_code_digest` | string, null | Partial unique index |
| `access_code_issued_at` | datetime, null | |
| `locale` | string, null | From the browser at verification |
| `draft` | jsonb, null | Unsent appeal or reply. Up to 20,000 characters of text |
| `last_reply_email_at` | datetime, null | For the hourly limit |
| `removed_at` | datetime, null | |

**Indexes**: unique (`case_id`, `user_id`) where role is affected member; unique (`case_id`, `notice_id`) for submitters; (`user_id`); (`email`).

### `dsa_case_accesses` (`Dsa::CaseAccess`)

`party_id`, `token_digest` (unique), `expires_at` (30 days), `revoked_at`, `created_at`. Valid only when unexpired, unrevoked and the party has not been removed.

### `dsa_case_messages` (`Dsa::CaseMessage`)

| Column | Type | Rules |
|---|---|---|
| `case_id` | bigint, not null | |
| `kind` | integer enum | `appeal`, `reply`, `outcome` |
| `party_id` | bigint, null | Exactly one of `party_id` and `reviewer_id` |
| `reviewer_id` | bigint, null | Never serialized to parties |
| `raw`, `cooked` | text, not null | `appeal`: 50–20,000 characters. `reply`: 1–20,000 |

Messages are immutable: no edit or delete.

### `dsa_evidence_items` (`Dsa::EvidenceItem`)

| Column | Type | Rules |
|---|---|---|
| `case_id` | bigint, not null | |
| `party_id` | bigint, null | Uploader; null for a reviewer |
| `message_id` | bigint, null | Null until its message is sent. Orphans removed after 48 hours |
| `kind` | integer enum | `file`, `external_link`, `forum_link` |
| `url` | string(2048), null | As entered. Links only |
| `upload_id` | bigint, null | Files only |
| `post_id` | bigint, null | Forum links. Never serialized to parties |
| `snapshot` | jsonb, null | Post: `author`, `created_at`, `category_id`, `category_name`, `raw`, `cooked`. External: `title`, `description` |
| `attacher_could_read` | boolean, null | At the time of attaching |
| `was_public_state` | boolean, null | Post was neither hidden, deleted nor in a private message when attached |
| `erased_at` | datetime, null | |

At most 10 items per message.

### `dsa_case_events` (`Dsa::CaseEvent`)

Append-only history: `case_id`, `event_type`, `visibility` (`parties`, `reviewers`), `party_id`, `actor_id` (never serialized to parties), `data` jsonb, `created_at`.

| Visible to parties | Reviewers only |
|---|---|
| `decision_recorded`, `appeal_filed`, `party_joined`, `party_removed`, `message_posted`, `decided`, `outcome_applied` | `routed`, `rerouted`, `picked_up`, `assigned`, `reassigned`, `application_failed`, `follow_up_created`, `follow_up_done`, `code_reissued` |

`data` on party-visible events must not hold names or ids. A model validation permits only an allowlist of keys for each event type.

### `dsa_notice_cases`

`notice_id`, `case_id`, unique together. Links written when staff close a notice as "Action taken".

## Changed tables

| Table | Change |
|---|---|
| `dsa_notices` | Add `outcome` (enum `no_action`, `action_taken`, null = open), `closed_by_id`, `closed_at`, `outcome_sent_at` |
| `user_histories` | Add nullable `overturned_at` |

`DsaStatementOfRecord` gains `has_one :dsa_case`; its table is unchanged.

## State transitions

### Case, as shown to users

```text
Open to appeal ──file──▶ Appealed ──▶ Under review ──▶ Decided ──▶ Outcome applied
      │
      └──deadline passes──▶ Closed to appeal (still readable)
```

### Appeal

| From | To | Trigger | Guard |
|---|---|---|---|
| none | `open` | File | Case appealable; right side of the case (FR-031); one per case |
| `open` | `under_review` | Pick up or assign | Eligible, no conflict |
| `under_review` | `under_review` | Reassign | Actor is admin or appeals group; actor and new reviewer both without conflict |
| `under_review` | `open` | Release, or assignee becomes ineligible | |
| `open`, `under_review` | `decided` | Decide | Row lock; eligible now; reason present; outcome allowed for the type |

`decided` is final. The deadline passing never changes an existing appeal.

### Applying an outcome

`pending → applied | nothing_to_apply`, or `pending → failed` after 24 hours of retries. From `failed`, an admin can retry, returning it to `pending`. Upheld appeals are set to `applied` immediately.

### Allowed outcomes

| Decision type | Overturn | Modify |
|---|---|---|
| `post_hidden` | Show post | – |
| `post_removed` | Restore post | Restore as hidden |
| `silenced`, `suspended` | End restriction | Earlier `new_end_at`, in the future and before the current end |
| `account_deleted` | Remove `ScreenedEmail` block on own address, send invitation to register | – |
| `no_action` | Return to review queue | – |
| `post_edited`, `post_rejected`, `other_decision` | Record, tell member they may resubmit, create follow-up | – |

If a restriction has already ended, Modify is not offered.

## Existing model hooks

| Model or class | Hook |
|---|---|
| `Post` | On real destroy, blank matching `content_snapshot` and evidence `snapshot` text |
| `UserDestroyer` | Before destroy, copy the address to the party row; afterwards null `user_id` |
| `UserMerger` | Move `affected_user_id`, party `user_id`, reviewer ids and array members |
| `UserAnonymizer` | Replace `account_username` and evidence author names |
| `PostDestroyer.destroy_old_hidden_posts` | Skip posts whose hidden state is an applied "modified" outcome |

## Retention

| Data | Kept |
|---|---|
| Case, appeal, messages, evidence, events | As long as the statement of reasons |
| Party emails, code digests, access rows, drafts | 180 days after decision, or after the deadline if never appealed |
| Email verification codes | 30 minutes, in Redis |
