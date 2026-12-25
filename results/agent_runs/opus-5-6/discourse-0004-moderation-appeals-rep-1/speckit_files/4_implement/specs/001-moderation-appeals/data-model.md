# Data Model: Moderation Appeals

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Primary keys are `bigint` unless stated. User ids are indexed but have no foreign keys, as elsewhere in Discourse. All tables have `created_at`; mutable ones have `updated_at`.

```text
dsa_statement_of_records 1──0..1 dsa_appeal_cases 1──* dsa_appeal_events
        │ 1
        ├──* dsa_decision_notices *──1 dsa_notices
        └──* dsa_appeal_sides 1──* dsa_appeal_parties 1──* dsa_appeal_accesses
                    │ 1
                    └──* dsa_appeal_messages 1──* dsa_appeal_evidence 1──0..1 dsa_appeal_file_contents
```

## Changed tables

### `dsa_statement_of_records` (Decision)

| Column | Type | Notes |
|---|---|---|
| `reviewable_id` | bigint | becomes nullable |
| `case_year`, `case_number` | integer | unique together; null until assigned after commit |
| `decision_kind` | integer enum | `post_hidden 0, post_removed 1, silenced 2, suspended 3, account_deleted 4, no_action 5, other 6, chat 7` |
| `decision_maker_ids` | bigint[] | more than one only when unknown (FR-039); empty when automatic |
| `automatic` | boolean, default false | |
| `affected_user_id` | bigint | null after the account is deleted; **null for `no_action`**, whose content author is not a party |
| `affected_email` | string | only for `account_deleted`; cleared when the case can no longer be appealed or is closed |
| `category_id` | integer | category at decision time |
| `content_snapshot` | jsonb | post id, topic id, title, raw, cooked, author, url, dates, `approximate` |
| `effect` | jsonb | fingerprint (R3), ids of screened emails/IPs created, ids of other posts affected |
| `restriction_ends_at` | datetime | null when indefinite or not applicable |
| `appeal_deadline_at` | datetime | fixed when recorded; null for `chat` |
| `details_captured_at` | datetime | null means backfill needed |
| `notified_at` | datetime | a decision message was sent |

Indexes: unique `(case_year, case_number)`; partial `(created_at, id) WHERE case_number IS NULL`; `(affected_user_id, appeal_deadline_at)`.

**Rules**

- `case_reference` = `DSA-<case_year>-<case_number padded to 6>`.
- Appealable when `kind != chat`, details are captured, the deadline is in the future and no case is decided.
- After creation only classification, reference, notification and privacy columns change (FR-004).
- `chat` applies when the *content* is a chat message. An account penalty from a chat message is `silenced` or `suspended`.
- `no_action` rows are created with status `ready`, because no community rule applies.

### `dsa_notices` (Notice)

| Column | Type | Notes |
|---|---|---|
| `user_id` | bigint | submitter, when signed in |
| `reported_post_id`, `reported_user_id` | bigint | resolved from `content_url` |
| `submitter_could_read` | boolean | null for existing notices, treated as false |
| `result` | integer enum | `action_taken 0, no_action 1`; null while open |
| `locale` | string | for outcome emails |

## New tables

### `dsa_case_counters`

`year` (primary key), `last_number`. Locked while numbering.

### `dsa_decision_notices`

| Column | Notes |
|---|---|
| `statement_id` uuid, `notice_id` | unique together |
| `side_id` | the submitter's side |
| `linked_by_id` | null when linked automatically |
| `email_due_at`, `email_sent_at` | link can be changed only while `email_sent_at` is null |

### `dsa_appeal_sides` (Side and its conversation)

| Column | Notes |
|---|---|
| `statement_id` uuid | |
| `kind` | `affected_member 0, notice_submitter 1` |
| `submitter_email` | for submitter sides; unique with `statement_id` |
| `access_code` | 16 characters, unique; replaced when a representative is removed |
| `filed_at` | null until this side appeals |

Partial unique index: one `affected_member` side per statement. Sides are created when first needed.

### `dsa_appeal_parties` (Party)

| Column | Notes |
|---|---|
| `side_id`, `role` | `affected_member 0, notice_submitter 1, representative 2` |
| `user_id` | only for an affected member with an account |
| `email`, `name` | verified email; name required for representatives |
| `locale`, `last_reply_email_at` | language and hourly limit |
| `joined_at`, `removed_at`, `removed_by_party_id` | active when `removed_at` is null |

Unique among active rows: `(side_id, user_id)` and `(side_id, email)`.

### `dsa_appeal_accesses` (Case access)

`party_id`, `token_hash` (unique), `expires_at` (30 days), `revoked_at`.

### `dsa_appeal_cases` (Appeal case)

| Column | Notes |
|---|---|
| `statement_id` uuid | unique |
| `status` | `open 0, under_review 1, decided 2` |
| `routed_to` | `category_team 0, appeals_group 1, admins 2, nobody_eligible 3` |
| `routed_category_id`, `assignee_id` | |
| `first_filed_at` | |
| `outcome` | `upheld 0, overturned 1, modified 2` |
| `outcome_reason`, `outcome_reason_cooked` | required when decided |
| `modified_ends_at` | only for a modified silence or suspension |
| `decided_by_id`, `decided_at` | |
| `application` | `pending 0, applied 1, not_needed 2, needs_follow_up 3, followed_up 4, failed 5` |
| `application_note` | reason key, for example `replaced_by_newer_decision` |
| `application_attempts`, `applied_at` | |

Indexes: `(status, first_filed_at)`, `(assignee_id)`, partial `(decided_at) WHERE application = 0`.

### `dsa_appeal_messages`

`side_id`, `kind` (`submission 0, party_reply 1, team_reply 2, outcome 3`), `party_id` or `staff_user_id`, `raw`, `cooked`, `signature_category_id` (null means the site name), `broadcast_id` (uuid shared by one reply sent to several sides).

A check constraint requires exactly one of `party_id` and `staff_user_id`.

### `dsa_appeal_evidence`

| Column | Notes |
|---|---|
| `side_id`, `message_id` | `message_id` is null for an uploaded file not yet submitted; removed after 24 hours |
| `added_by_party_id`, `position` | |
| `kind` | `file 0, link 1, post_card 2` |
| `url` | exactly as entered, for links and cards |
| `card` | jsonb: post id, author, date, category, raw, cooked; null when no such post exists |
| `readable_by_party_ids` | parties on this side who could read the post when filed |
| `readable_by_public` | whether an anonymous visitor could |
| `filename`, `content_type`, `filesize`, `sha256` | files |
| `preview` | sanitised external preview |
| `removed_at`, `removed_by_id` | content is deleted, the row stays as a note |

`dsa_appeal_file_contents`: `evidence_id` (primary key), `data` bytea. Never joined in lists.

**Card visibility**

- *Party*: visible if their id is in `readable_by_party_ids`, or `readable_by_public` is true. Otherwise only `url` and one fixed note. The response must not differ between deleted, private and missing posts.
- *Reviewer*: visible if the attaching party is in `readable_by_party_ids`, or the reviewer can see the post now.

### `dsa_appeal_events` (Case event)

`case_id`, `kind`, `actor_user_id`, `party_id`, `side_id`, `data` jsonb. `case_id` is null for events before the first appeal.

Kinds: `filed, party_joined, party_removed, evidence_added, evidence_removed, replied, routed, assigned, unassigned, decided, applied, application_failed, followed_up`.

Party-safe kinds, shown without the actor: own-side `filed, party_joined, party_removed, evidence_*`, plus `decided` and `applied`. New kinds are internal unless listed here.

## State transitions

```text
(no case) ──file──▶ open ──pick up / assign──▶ under_review ──decide──▶ decided
                     ▲          release / reviewer loses role │
                     └────────────────────────────────────────┘
                     └───────────────decide───────────────────────────▶ decided   (final)
```

- Filing locks the statement, checks the deadline and that no case is decided, then creates or reuses the case.
- Deciding locks the case and requires `status != decided`. The loser of a race gets a conflict.

```text
decide: upheld                      ─▶ not_needed
        kind account_deleted        ─▶ pending ─▶ applied
        kind other                  ─▶ needs_follow_up ─▶ followed_up
        everything else             ─▶ pending ─▶ applied | not_needed | failed (after 24 h)
        failed                      ─▶ pending (staff retry) | followed_up
```

`Modify` is allowed only for `post_removed`, `silenced` and `suspended`. A new end date must be in the future and before the current one, checked when deciding **and** when applying.

## Validation

| Field | Rule |
|---|---|
| Appeal text | 50–20,000 characters after trimming |
| Reply | 1–20,000 characters |
| Evidence | at most 10 items per submission; 50 files and 100 MB per side |
| Outcome reason | 1–20,000 characters |
| Representative name | 1–200 characters |
| Email | `Email.is_valid?`, at most 254, no line breaks (as in notices) |
| Link | http or https, at most 2,048 characters, no credentials |

## Account lifecycle

| Event | Effect |
|---|---|
| Account deleted by a recorded decision | `affected_email` kept; `affected_user_id` cleared |
| Account deleted otherwise | party name, email and user id cleared; case continues |
| Anonymised | snapshot author and party details replaced with the anonymous username |
| Merged | user ids moved to the target account, including `decision_maker_ids` |

## Migrations

Created with the Rails generators, all in `db/migrate`: add columns to both existing tables, relax `reviewable_id`, create the new tables, add indexes. Everything is additive and nullable, so old code keeps working during a deploy. Data is filled by the one-off job (R19), not by migrations.
