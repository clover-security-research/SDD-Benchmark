# Data Model: Moderation Appeals

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables use `bigint` keys and timestamps unless stated. User references are plain `bigint` columns without foreign keys, following core practice, because accounts can be deleted while cases remain. `db/structure.sql` is regenerated with the migrations.

```text
dsa_statement_of_records ─0..1─┐
dsa_notices ──────────────0..1─┴─ appeal_cases ─0..1─ appeals ─< appeal_messages ─< appeal_evidence_items
                                     │  │  │                                              │
                                     │  │  └─< appeal_events                 appeal_files ┘─ appeal_file_contents
                                     │  └─< appeal_exclusions
                                     └─< appeal_parties ─< appeal_accesses
```

## appeal_cases: the preserved decision

| Column | Type | Notes |
|---|---|---|
| `reference` | string, unique, null | `DSA-2027-000412`; null only until assigned after commit (R3) |
| `reference_year`, `reference_number` | integer, null | Unique together |
| `statement_id` | uuid, unique, null | Null for "no action" |
| `notice_id` | bigint, unique, null | Set only for "no action" |
| `reviewable_id` | bigint, null | May refer to a deleted row |
| `decision_type` | integer enum | See below |
| `appealable` | boolean | False for chat decisions |
| `decided_at` | datetime | |
| `appeal_deadline` | datetime, null | Fixed at creation; null if not appealable |
| `decided_by_id` | bigint, null | Internal. Null if it cannot be established |
| `subject_user_id`, `subject_username` | bigint, string, null | Account concerned (the anonymous account, if one was used). Null for "no action": the author is not a party (FR-021) |
| `subject_email` | string, null | Only for account deletion; purged (FR-060) |
| `content_type`, `content_id` | string, bigint, null | Post, topic, user, or null |
| `content_author_id` | bigint, null | Internal |
| `topic_id`, `category_id` | bigint, null | Category where the decision arose |
| `content_snapshot` | jsonb | `title`, `raw`, `cooked`, `url`, `created_at`, `upload_ids` |
| `content_audience` | jsonb | `public`, `group_ids`, `user_ids` (R15) |
| `effect` | jsonb | Fingerprint for reversal, below |
| `snapshot_complete` | boolean | False if backfill could not establish everything |

**Indexes**: `reference`; `(reference_year, reference_number)`; `statement_id`; `notice_id`; `(subject_user_id, appeal_deadline)`; `(content_type, content_id)`; `(decided_at, id) WHERE reference IS NULL`; `decided_at`.

**decision_type**: `post_hidden`, `post_removed`, `silenced`, `suspended`, `account_deleted`, `no_action`, `post_edited`, `post_rejected`, `profile_removed`, `other`. When one statement has several effects, account restriction wins over service restriction, which wins over visibility.

**effect** by type:

| Type | Keys |
|---|---|
| `silenced`, `suspended` | `user_history_id`, `ends_at`, `also_removed_profile` |
| `post_hidden` | `hidden_at` |
| `post_removed` | `deleted_at`, `deleted_by_id`, `hidden_at`, `removed_topic` |
| `account_deleted` | `screened_email_ids`, `screened_ip_ids` (only rows created by this deletion) |

Community rule and classification are read from the statement, which already stores the rule text. Uploads in the snapshot get an `UploadReference` to the case so they are not cleaned up.

Everything except the reference, and email or name erasure, is immutable after creation or backfill.

## appeals: review and outcome

| Column | Type | Notes |
|---|---|---|
| `case_id` | bigint, unique | One appeal per decision (FR-008) |
| `status` | enum | `open`, `under_review`, `decided` |
| `filed_by_party_id`, `filed_at` | bigint, datetime | |
| `team` | enum | `category`, `appeals_group`, `admins`, `waiting` |
| `team_category_id` | bigint, null | Only for `category` |
| `assignee_id`, `assigned_at` | bigint, datetime, null | |
| `recommendation`, `recommendation_reason`, `recommended_until`, `recommended_by_id`, `recommended_at` | null | Internal (FR-040) |
| `outcome` | enum, null | `upheld`, `overturned`, `modified` |
| `outcome_reason` | text, null | 1–10,000 characters, sent to parties |
| `modified_until` | datetime, null | Only for modified silences and suspensions |
| `decided_by_id`, `decided_at` | bigint, datetime, null | |
| `signed_category_id` | bigint, null | For signing the outcome |
| `application_status` | enum, null | Below |
| `application_attempts`, `next_attempt_at`, `application_error` | | Error is internal |
| `retry_until` | datetime, null | Set when an admin retries a failed outcome, giving it another 24 hours; otherwise `decided_at` + 24 hours applies |
| `application_details` | jsonb | What was changed and what was left |
| `applied_at`, `outcome_notified_at` | datetime, null | |
| `follow_up_completed_by_id`, `follow_up_completed_at` | null | Manual follow-up |

**Indexes**: `case_id`; `(status, filed_at)`; `(team, team_category_id) WHERE status <> 2`; `next_attempt_at WHERE application_status = 0`.

**Status**

```text
open ──pick up──> under_review ──decide──> decided
  ^                   │
  └── release / assignee no longer eligible
open ──decide──> decided
```

`decided` is final. Deciding happens under a row lock after checking `outcome IS NULL`.

**application_status**

```text
pending ──success──────────────> applied
   │ ├──effect already gone────> nothing_to_apply
   │ ├──no automated reversal──> manual ──reviewer confirms──> manual_done
   │ └──24 hours of failures───> failed ──admin retry──> pending
```

Upheld appeals go straight to `applied` with no changes. Only `applied` is shown as "Outcome applied".

## appeal_parties

| Column | Type | Notes |
|---|---|---|
| `case_id` | bigint | |
| `role` | enum | `affected_member`, `notice_submitter`, `representative` |
| `represents_party_id` | bigint, null | Required for representatives; must be a non-representative in the same case |
| `user_id` | bigint, null | Main account |
| `email` | string, null | Verified email if there is no account; purged |
| `notice_id` | bigint, null | For notice submitters |
| `name`, `organisation` | string, null | Up to 200 characters; reviewing team and represented party only |
| `key_version` | integer, default 1 | R11; not used by representatives |
| `locale` | string, null | For email |
| `draft` | jsonb | Unsent text and file IDs |
| `last_read_message_id` | bigint, null | |
| `decision_notified_at`, `last_reply_notice_at` | datetime, null | |
| `joined_at`, `removed_at` | datetime, null | `joined_at` null until first opened |

**Unique**: `(case_id, user_id, role) WHERE user_id IS NOT NULL AND removed_at IS NULL`; same for `lower(email)`.

**Rules**: At most one `affected_member`. If one person matches both, they are the affected member. A representative's rights are never wider than those of the represented party.

**Side** is derived: `affected` or `notice`; a representative has the side of the represented party.

| Right | Affected side | Notice side |
|---|---|---|
| File against "no action" | – | Yes |
| File against other decisions | Yes | – |
| Post after filing, before decision | Yes | Yes |
| See content concerned | Yes | Only if it was public, or the submitter's own account may see it (FR-023) |

## appeal_accesses

`party_id`, `token_digest` (unique), `expires_at` (30 days), `revoked_at`, `last_used_at`. No IP address or browser details are stored.

## appeal_messages

| Column | Type | Notes |
|---|---|---|
| `appeal_id` | bigint | |
| `number` | integer, null | Per-appeal ID exposed to parties; null for internal notes. Unique with `appeal_id` |
| `kind` | enum | `filing`, `party_reply`, `team_reply`, `internal_note` |
| `party_id` | bigint, null | For party kinds |
| `author_id` | bigint, null | Staff author, internal |
| `signed_category_id` | bigint, null | Resolved to a signature per recipient (FR-037) |
| `raw` | text | Filing 50–20,000 characters; replies 1–20,000 |
| `body` | text | Text with links replaced by evidence tokens; rendered per viewer |

Messages cannot be edited or deleted. `internal_note` is excluded by the party query itself, not by a serializer condition.

## appeal_evidence_items

| Column | Type | Notes |
|---|---|---|
| `message_id`, `position` | bigint, integer | Up to 10 per submission, counting files and distinct links |
| `kind` | enum | `file`, `external_link`, `forum_link` |
| `file_id` | bigint, null | |
| `url` | text, null | For forum links: internal and submitter only |
| `post_id` | bigint, null | Internal |
| `visible_to_submitter` | boolean | At filing |
| `card` | jsonb, null | `author_username`, `created_at`, `category_id`, `category_name`, `raw`, `cooked`, `upload_ids`; null if no post |
| `audience` | jsonb, null | `public`, `group_ids`, `user_ids` |
| `removed_at`, `removed_by_id` | null | Removal clears `card`, `url` and the file; a marker stays |

## appeal_files and appeal_file_contents

`appeal_files`: `case_id`, `party_id` or `author_id`, `message_id` (null until sent), `filename`, `extension`, `content_type`, `filesize`, `width`, `height`. `appeal_file_contents`: `file_id` (primary key), `data bytea`. Unsent files are deleted after 24 hours unless a draft refers to them.

## appeal_exclusions

`case_id`, `user_id`, `reason` (`decision_maker`, `classifier`, `flagger`, `author`, `original_handler`). Unique on all three. Current parties and current flaggers are checked live.

## appeal_events: internal timeline

`case_id`, `kind`, `user_id` (null), `party_id` (null), `data` jsonb, `created_at`.

| Kind | Party-safe form |
|---|---|
| `decision_recorded`, `filed`, `message_added`, `decided`, `outcome_applied` | Yes, with staff shown as the team |
| `routed`, `assigned`, `released`, `reassigned`, `recommended`, `application_failed`, `follow_up_completed` | No |
| `party_joined`, `access_ended`, `key_replaced`, `evidence_removed` | No; the represented party gets its own notification |

The party-safe set is an allowlist. The reviewer timeline also merges the review item's own history, flags and notes.

## Changes to existing tables

**dsa_notices**: `content_type`, `content_id` (resolved target), `outcome` (`no_action`, `action_taken`, null while open), `closed_at`, `closed_by_id`, `outcome_sent_at`. Index on `(content_type, content_id)`.

**Enums**: `Notification` gains `appeal_update: 46` and `appeal_review: 47`. `UserHistory` gains `appeal_decided: 141`, `appeal_outcome_applied: 142` and `appeal_reassigned: 143`, all staff actions. Check these numbers are still free when implementing.

## Site settings

| Setting | Type | Default | Notes |
|---|---|---|---|
| `moderation_appeals_enabled` | bool, client | false | Validator requires `dsa_reporting_enabled` |
| `moderation_appeals_group` | group | moderators | Description warns that the group can reverse account restrictions |
| `moderation_appeals_category_routing` | bool | true | Applies only with category moderation enabled |
| `moderation_appeals_window_days` | integer, min 180 | 180 | Affects new decisions only |
| `moderation_appeals_register_enabled` | bool, client | true | Description says it is public even on login-required sites |
| `moderation_appeals_dispute_settlement_links` | objects (`name`, `url`) | [] | |

`Appeals.enabled?` is true only if both `moderation_appeals_enabled` and `dsa_reporting_enabled` are on. Cases are recorded whenever DSA reporting is on, so that references are complete.
