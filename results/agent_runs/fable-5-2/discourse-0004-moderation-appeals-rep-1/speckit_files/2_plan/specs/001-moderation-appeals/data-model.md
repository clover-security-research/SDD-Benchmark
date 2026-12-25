# Data Model: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Storage is PostgreSQL through ActiveRecord. New tables use the existing `dsa_` prefix; new models
live under `app/models/dsa/` in the `Dsa` module, next to `Dsa::Notice`. Column lists give intent and
constraints, not migration code. Load the `discourse-migration` skill before writing any migration.

## Overview

```text
dsa_statement_of_records (existing, extended) ──1:0..1── dsa_appeal_cases
        │ 1                                                   │ 1
        ├──*── dsa_appeal_parties ──*── dsa_appeal_invitations │
        │            │ 1                                       ├──*── dsa_appeal_messages
        │            └──*── dsa_appeal_accesses (case_party)   ├──*── dsa_appeal_evidence ──0..1── dsa_appeal_evidence_files
        └──*── dsa_appeal_events ──────────────────────────────┘
dsa_notices (existing, extended) ──*:0..1── dsa_statement_of_records
users ──*── dsa_appeal_accesses (appeal_mode)
dsa_case_counters (one row per year)
```

## Existing tables, extended

### `dsa_statement_of_records` — the decision

Model: `DsaStatementOfRecord` (existing).

| Column | Type | Notes |
|---|---|---|
| `reviewable_id` | bigint | **becomes nullable** (null for `no_action`) |
| `case_reference` | string | `DSA-<year>-<6+ digits>`; unique; null only until backfilled |
| `case_year`, `case_number` | integer | unique together |
| `decided_at` | datetime | when the decision was taken (register "decision date") |
| `appeal_deadline_at` | datetime | fixed at record time: `decided_at + max(180, dsa_appeal_window_days)` days, end of that day |
| `decision_type` | integer enum | `post_hidden`, `post_removed`, `silenced`, `suspended`, `account_deleted`, `no_action`, `other` |
| `appealable` | boolean | false when the reviewable type supplies no appeal subject |
| `target_user_id` | bigint | affected member; kept after the account is deleted (no FK) |
| `target_post_id`, `target_topic_id`, `category_id` | bigint | content concerned and its category at decision time |
| `decided_by_id` | bigint | decision-maker; null when unknown; system user for automated decisions |
| `notice_id` | bigint | for `no_action` |
| `restriction_snapshot` | jsonb | what D11 compares: `hidden_at`, `deleted_at`, `suspended_at`, `suspended_till`, `silence_history_id`, `silenced_till` |
| `content_snapshot` | jsonb | content as it was: author username, created date, category name, topic title, raw, cooked; `submitter_could_see` for `no_action` |
| `subject_email` | string | address of a deleted account, only for `account_deleted`; cleared by the maintenance job once the deadline has passed and no case is open |

Indexes: unique `case_reference`; unique `(case_year, case_number)`; `(target_user_id,
appeal_deadline_at)`; `(decided_at)`; `lower(subject_email)` where not null; `notice_id`.

Rules:

- The reference is allocated in the transaction that creates the row (see `dsa_case_counters`).
- `appeal_deadline_at` is never recomputed (FR-004).
- `decided_by_id`, flaggers and review notes are never exposed by a party serializer.

### `dsa_notices` — the notice

Model: `Dsa::Notice` (existing).

| Column | Type | Notes |
|---|---|---|
| `status` | integer enum | `open` (default), `no_action`, `actioned` |
| `closed_at`, `closed_by_id` | datetime, bigint | |
| `resolved_post_id` | bigint | post that `content_url` points at, when it is on this forum |
| `statement_id` | uuid | the decision the notice led to |
| `locale` | string | submitter's locale at submission, for the outcome email |

Indexes: `(resolved_post_id) where status = open`; `statement_id`.

### `users`, `user_histories`, `notifications`

No new columns. New enum values:

- `Notification.types[:dsa_appeal_update]` (next free id).
- `UserHistory.actions`: `dsa_appeal_decided`, `dsa_appeal_outcome_applied`,
  `dsa_appeal_reassigned` (next free ids), added to `staff_actions` and
  `moderator_visible_actions`.

## New tables

### `dsa_case_counters`

| Column | Type | Notes |
|---|---|---|
| `year` | integer, PK | UTC year of the decision |
| `last_number` | integer | last number handed out |

Incremented with a single upsert inside the recording transaction (research D10).

### `dsa_appeal_parties` — `Dsa::AppealParty`

| Column | Type | Notes |
|---|---|---|
| `statement_id` | uuid, not null | the decision |
| `role` | integer enum | `affected_member`, `notice_submitter`, `representative` |
| `user_id` | bigint | set for members |
| `email` | string | normalised; set for accountless parties and deleted accounts |
| `represented_party_id` | bigint | required for, and only for, representatives |
| `notice_id` | bigint | for notice submitters |
| `invitation_id` | bigint | invitation a representative joined with |
| `locale` | string | for emails |
| `draft` | text | unsent conversation text (FR-027) |
| `last_read_message_id` | bigint | unread marker |
| `last_reply_emailed_at` | datetime | hourly email limit (FR-047) |
| `reply_emails_stopped_at` | datetime | set by the stop link |
| `email_key` | string | random, for the stop link; unique |
| `removed_at`, `removed_by_party_id` | datetime, bigint | removal ends access at once |

Indexes: `(statement_id)`; unique `(statement_id, user_id, role)` where `user_id` not null and not
removed; unique `(statement_id, lower(email), role, represented_party_id)` where `email` not null and
not removed; `(user_id)`; `lower(email)`.

Rules:

- A representative's **conversation party** is `represented_party_id`; every other party's is
  itself. A representative cannot be represented.
- At most 5 active representatives per party.
- A party is identified by `user_id` or `email`, never neither.
- `email` is shown only to that party, their representatives or represented party, and admins.

### `dsa_appeal_invitations` — `Dsa::AppealInvitation`

| Column | Type | Notes |
|---|---|---|
| `party_id` | bigint, not null | the party who may be represented |
| `token_hash` | string, unique | SHA-256 of a random code of at least 100 bits; the code itself is only ever in the message or page it was issued to |
| `created_via` | integer enum | `decision_message`, `case_page` |
| `expires_at` | datetime | deadline, or when the case is decided if later |
| `revoked_at` | datetime | |

Rules: usable any number of times until revoked or expired, within the representative limit.
Compared in constant time. Revoking an invitation does not remove representatives who already
joined; removing them is a separate action.

### `dsa_appeal_accesses` — `Dsa::AppealAccess`

| Column | Type | Notes |
|---|---|---|
| `kind` | integer enum | `appeal_mode`, `case_party` |
| `token_hash` | string, unique | SHA-256 of the cookie token |
| `user_id` | bigint | for `appeal_mode` |
| `party_id` | bigint | for `case_party` |
| `expires_at` | datetime | `case_party`: 30 days; `appeal_mode`: `maximum_session_age` |
| `revoked_at` | datetime | |
| `last_seen_at`, `ip_address`, `user_agent` | | audit |

Rules:

- Exactly one of `user_id` / `party_id`, matching `kind`.
- A `case_party` grant is valid only while its party is not removed and the feature is on.
- An `appeal_mode` grant is valid only while the eligibility in research D1 holds; checked per
  request, not stored.
- Revoked on sign-out, party removal, `User#log_out!`, password change and deactivation.
- Expired and revoked rows are deleted by the maintenance job.

### `dsa_appeal_cases` — `Dsa::AppealCase`

| Column | Type | Notes |
|---|---|---|
| `statement_id` | uuid, not null, **unique** | one case per decision (FR-005) |
| `status` | integer enum | `open`, `under_review`, `decided` |
| `filed_at`, `filed_by_party_id` | | |
| `routing` | integer enum | `category_team`, `appeals_group` |
| `category_id` | bigint | for `category_team` |
| `assigned_to_id`, `assigned_at` | | current reviewer, if any |
| `decided_by_id`, `decided_at` | | reviewer who decided |
| `outcome` | integer enum | `upheld`, `overturned`, `modified` |
| `reason` | text | sent to all parties; 20 to 5,000 characters |
| `modified_until` | datetime | for `modified` on silence or suspension |
| `application_status` | integer enum | `not_needed`, `pending`, `applied`, `partially_applied`, `nothing_to_apply`, `failed` |
| `application_details` | jsonb | what was and was not changed, as reason codes |
| `applied_at`, `application_attempts`, `last_application_error` | | retry bookkeeping |
| `outcome_notified_at` | datetime | parties told once |
| `unassigned_alerted_at` | datetime | admins alerted that nobody can hear the case |

Indexes: unique `statement_id`; `(status, filed_at)`; `(assigned_to_id) where status != decided`;
`(application_status) where application_status in (pending, failed)`.

State transitions:

```text
(no row) ──file──▶ open ──pick up / assign──▶ under_review ──decide──▶ decided
                    │  ◀──unassign / reassign──┘                          ▲
                    └───────────────────────decide────────────────────────┘

application_status (set at decide):
  upheld                → not_needed
  overturned / modified → pending ──▶ applied | partially_applied | nothing_to_apply
                                  └─(errors for 24 h)─▶ failed ──(admin retry)──▶ pending
```

Rules:

- `decided` is terminal. Deciding takes a row lock and refuses a decided case (FR-038, US2
  scenario 6).
- Allowed outcomes per decision type: Uphold and Overturn always; Modify only for `post_removed`,
  `silenced`, `suspended`.
- `modified_until` must be strictly earlier than the snapshot end date (any date for a permanent
  restriction).
- Filing is allowed only when the statement is appealable, the deadline has not passed, no case
  exists, and the filer is entitled: the affected member or their representative for restrictive
  decisions, the notice submitter or their representative for `no_action`.

### `dsa_appeal_messages` — `Dsa::AppealMessage`

| Column | Type | Notes |
|---|---|---|
| `case_id` | bigint, not null | |
| `conversation_party_id` | bigint, not null | which conversation |
| `kind` | integer enum | `appeal` (the filing), `reply`, `team_reply` |
| `author_party_id` | bigint | for party messages |
| `author_user_id` | bigint | reviewer, for `team_reply`; **reviewer serializers only** |
| `raw`, `cooked` | text | `raw` 1 to 20,000 characters; `appeal` 50 to 20,000 (FR-019) |
| `created_at` | datetime | no `updated_at`: immutable |

Indexes: `(case_id, conversation_party_id, id)`.

Rules: exactly one of `author_party_id` / `author_user_id`. Party messages are accepted only while
the case is `open` or `under_review` (FR-025). Exactly one `appeal` message per case.

### `dsa_appeal_evidence` — `Dsa::AppealEvidence`

| Column | Type | Notes |
|---|---|---|
| `case_id`, `conversation_party_id`, `submitted_by_party_id` | bigint, not null | |
| `message_id` | bigint | message it was attached to, if any |
| `kind` | integer enum | `file`, `external_link`, `forum_link` |
| `url` | text | as submitted, for links (max 2,048) |
| `post_id`, `topic_id`, `category_id` | bigint | resolved target of a forum link |
| `submitter_could_see` | boolean | recorded once at capture (FR-021) |
| `snapshot` | jsonb | forum link: author, date, category, topic title, post number, raw, cooked. External link: stored preview |
| `filename`, `content_type`, `byte_size` | | for files |
| `captured_at` | datetime | |

Indexes: `(case_id, conversation_party_id)`; `(post_id)`.

Rules: at most 10 per `(case_id, conversation_party_id)`, enforced under a lock on the conversation
party row (FR-019, US6 scenario 5). Immutable.

### `dsa_appeal_evidence_files` — `Dsa::AppealEvidenceFile`

| Column | Type | Notes |
|---|---|---|
| `evidence_id` | bigint, not null, unique | |
| `content` | binary | at most 10 MB and the site's own size limit |
| `sha256` | string | integrity |

Kept in its own table so listing evidence never loads file bytes. Never joined into a serializer.

### `dsa_appeal_events` — `Dsa::AppealEvent`

| Column | Type | Notes |
|---|---|---|
| `statement_id` | uuid, not null | |
| `case_id` | bigint | null for events before filing |
| `kind` | integer enum | `decision_recorded`, `filed`, `party_joined`, `party_removed`, `invitation_created`, `invitation_revoked`, `evidence_added`, `assigned`, `unassigned`, `reassigned`, `rerouted`, `decided`, `applied`, `application_failed`, `second_look_requested` |
| `audience` | integer enum | `parties` or `reviewers` |
| `conversation_party_id` | bigint | when set, only that conversation's parties see it |
| `actor_user_id`, `actor_party_id` | bigint | actor; user ids never leave reviewer serializers |
| `data` | jsonb | reason codes and ids, no free text from other parties |
| `created_at` | datetime | |

Indexes: `(statement_id, created_at)`; `(case_id, created_at)`.

Views:

- **Party view / case file** (FR-046): events with `audience = parties` that are unscoped or scoped
  to the viewer's conversation — filed, party joined or removed (own conversation), evidence added
  (own conversation), decided, applied.
- **Reviewer timeline** (FR-037): all events, merged at read time with the review item's history,
  scores and notes, each included only where the reviewer's own permissions allow.

## Derived, not stored

- **Register entry** (FR-048): `case_reference`, `decided_at` (date), `decision_type`, community rule
  (`payload.incompatible_content_ground`), appealed (case exists), `outcome`, days to decision
  (`decided_at − filed_at` of the case, whole days). One query object serves the page and the CSV.
- **Statement status for a party** (My appeals): `can_appeal`, `window_passed`, `not_appealable`,
  `open`, `under_review`, `decided`.
- **Team name**: from site title or the routed category's name.
- **Reviewer eligibility**: computed per request (research D13).
- **Appeal-mode eligibility**: computed per request (research D1).

## Retention

| Data | Kept until |
|---|---|
| `subject_email` on a statement | deadline passed and no open case |
| Access grants | expiry or revocation, then deleted |
| Verification tokens (Redis) | 30 minutes |
| Cases, messages, evidence, events | kept with the decision (transparency record); no automatic deletion in v1 |
