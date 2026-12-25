# Data Model: Moderation Appeals

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md) | **Date**: 2026-12-23

All tables are in core. Migrations are generated with `bin/rails g migration` and follow `.skills/discourse-migration`. New tables use `bigint` ids. No existing column is dropped or renamed.

```text
dsa_statement_of_records 1 ──── 0..1 dsa_cases 1 ──── 0..1 dsa_appeals
dsa_notices * ──── 0..1 dsa_cases
dsa_cases 1 ──── * dsa_case_parties 1 ──── * dsa_case_accesses
dsa_case_parties (root) 1 ──── * dsa_case_parties (representatives)
dsa_case_parties (root) 1 ──── * dsa_appeal_messages 1 ──── * dsa_appeal_evidence_items
dsa_cases 1 ──── * dsa_case_events
```

## dsa_case_counters

| Column | Type | Notes |
|---|---|---|
| `year` | integer, PK | |
| `last_number` | integer, not null | Incremented by upsert inside the decision transaction |

## dsa_cases — the decision (spec: *Decision*, *Register entry*)

| Column | Type | Notes |
|---|---|---|
| `reference` | string, not null, unique | `DSA-<year>-<%06d>` |
| `year`, `number` | integer, not null | Unique together |
| `dsa_statement_of_record_id` | uuid, null, unique | Null for `no_action` |
| `reviewable_id` | bigint, null | Original review-queue item |
| `decision_type` | integer, not null | `post_hidden`, `post_removed`, `silenced`, `suspended`, `account_deleted`, `no_action`, `other` |
| `decided_at` | datetime, not null | |
| `appealable_until` | datetime, not null | `decided_at + max(180, dsa_appeal_window_days)` days; never recomputed (FR-002) |
| `decided_by_id` | bigint, null | Person who took the decision. Reviewer-only |
| `target_user_id` | bigint, null | Affected member |
| `target_post_id`, `target_topic_id` | bigint, null | Content concerned |
| `category_id` | bigint, null | Category at decision time; routing only, never in register or export |
| `content_url` | text, null | `no_action`: the link the notice reported |
| `facts` | text, null | `no_action` wording; other types read `decision_facts` from the statement |
| `measures` | jsonb, not null, default `[]` | One entry per effect of the decision, see below |
| `content_snapshot` | jsonb, null | Affected member's content as decided: raw, cooked, post number, topic title, author username, created date |
| `created_at`, `updated_at` | datetime | |

Indexes: `reference` (unique); `(year, number)` (unique); `dsa_statement_of_record_id` (unique, partial not null); `(target_user_id, appealable_until)`; `decided_at`; `reviewable_id`.

`measures` entries (written once, read by outcome application):

- `{ "type": "post_hidden", "post_id", "hidden_at" }`
- `{ "type": "post_removed", "post_id", "deleted_at", "deleted_by_id", "topic_removed": bool }`
- `{ "type": "silenced", "user_id", "silenced_till", "user_history_id" }`
- `{ "type": "suspended", "user_id", "suspended_at", "suspended_till", "user_history_id" }`
- `{ "type": "account_deleted", "screened_email_ids": [], "screened_ip_address_ids": [] }`

Rules:

- Community rule and facts shown in the Decision panel come from the statement payload (`incompatible_content_ground`, `incompatible_content_explanation`, `decision_facts`); when the statement is `pending` the panel says the rule has not been recorded yet.
- Appealable in-product when `decision_type != other`, `appealable_until` is in the future and no decided appeal exists (FR-005, FR-006).
- Kept as long as the statement; a `no_action` case is kept as long as its notice.

## dsa_appeals — the appeal (spec: *Appeal case*)

| Column | Type | Notes |
|---|---|---|
| `dsa_case_id` | bigint, not null, **unique** | One appeal per decision |
| `status` | integer, not null, default `open` | `open`, `under_review`, `decided` |
| `filed_at` | datetime, not null | |
| `filed_by_party_id` | bigint, not null | |
| `routed_category_id` | bigint, null | Null = appeals group |
| `assigned_to_id` | bigint, null | Reviewer-only |
| `decided_by_id` | bigint, null | Reviewer-only |
| `decided_at` | datetime, null | |
| `outcome` | integer, null | `upheld`, `overturned`, `modified` |
| `outcome_reason` | text, null | Sent to parties; 1–5,000 characters |
| `modified_until` | datetime, null | Modify on `silenced` / `suspended` |
| `application_status` | integer, null | `pending`, `applied`, `failed` |
| `outcome_applied_at` | datetime, null | "Outcome applied" is shown only when set |
| `application_attempts` | integer, not null, default 0 | |
| `application_result` | jsonb, null | Per measure: `reversed`, `modified`, `not_changed_superseded`; reviewer-only |
| `application_error` | text, null | Reviewer-only |
| `created_at`, `updated_at` | datetime | |

Indexes: `dsa_case_id` (unique); `(status, routed_category_id, filed_at)`; `assigned_to_id`; `(application_status)` partial where `pending`.

Check constraint: `status = decided` ⇒ `outcome`, `outcome_reason`, `decided_by_id`, `decided_at` all present.

State transitions:

```text
(none) ── File ──▶ open ── Assign / first team reply ──▶ under_review ── Decide ──▶ decided
                    └────────────────────── Decide ─────────────────────────────▶ decided

application_status:  pending ──▶ applied            (Uphold: applied at once)
                     pending ──▶ failed (after 24 h of retries) ──▶ applied (manual retry by an eligible reviewer)
```

- `Decide` and the apply job take a row lock; a second decision finds `decided` and is refused (FR-006, "simultaneous decisions").
- `decided` closes all conversations to new messages (FR-053).

## dsa_case_parties — spec: *Party*, *Case conversation*

| Column | Type | Notes |
|---|---|---|
| `dsa_case_id` | bigint, not null | |
| `role` | integer, not null | `affected_member`, `notice_submitter`, `representative` |
| `user_id` | bigint, null | Member parties |
| `email` | string, null | Normalised; notice submitters, representatives, and a deleted-account member once verified. Reviewer-only |
| `email_digest` | string, null | HMAC-SHA256 of the normalised address; lookup key for email-code access |
| `represented_party_id` | bigint, null | Required for representatives; must be a non-representative party of the same case |
| `dsa_notice_id` | bigint, null | Notice submitters |
| `joined_at` | datetime, null | Representatives: when they verified |
| `removed_at` | datetime, null | Removal ends access at once (FR-015, US5 scenario 4) |
| `locale` | string, null | From the browser at verification (FR-058) |
| `reply_emails_disabled_at` | datetime, null | FR-057 |
| `last_reply_email_at` | datetime, null | Hourly throttle |
| `unsubscribe_key_digest` | string, null | |
| `created_at`, `updated_at` | datetime | |

Indexes: `(dsa_case_id, user_id)` unique where `user_id` not null and `removed_at` null; `(dsa_case_id, email_digest, role, represented_party_id)` unique where `removed_at` null; `email_digest`; `user_id`; `represented_party_id`.

Rules:

- Created only by the system: affected member when the case is recorded; notice submitter when a notice is linked; representative when a root party names an address. Verifying an address never creates a party (FR-011).
- At most 3 active representatives per root party; representatives cannot name representatives.
- A party with `user_id` is reachable only by that signed-in account (or its appeal mode); the email-code flow matches `user_id IS NULL` rows only (FR-009).
- When the affected account is destroyed inside the window: `user_id` cleared, `email_digest` set from the primary email. A scheduled job clears the digest when the window has passed and no appeal is open.
- A **conversation** is identified by its root party: `conversation_party_id = represented_party_id || id`. There is no conversation table.

## dsa_appeal_messages

| Column | Type | Notes |
|---|---|---|
| `dsa_case_id` | bigint, not null | |
| `conversation_party_id` | bigint, not null | Root party whose conversation this is |
| `kind` | integer, not null | `appeal` (the filing), `reply`, `team_reply`, `outcome` |
| `author_party_id` | bigint, null | Party-authored messages |
| `author_user_id` | bigint, null | Team-authored messages. Reviewer-only |
| `raw` | text, not null | `appeal`: 50–20,000 characters; replies: 1–20,000 |
| `cooked` | text, not null | Markdown only; no mentions, quotes expansion or local oneboxes |
| `created_at` | datetime, not null | Immutable; no `updated_at` |

Indexes: `(dsa_case_id, conversation_party_id, created_at)`.

Check constraint: exactly one of `author_party_id`, `author_user_id` is present.

## dsa_appeal_evidence_items — spec: *Evidence item*

| Column | Type | Notes |
|---|---|---|
| `dsa_case_id`, `party_id` | bigint, not null | Submitting party |
| `dsa_appeal_message_id` | bigint, null | Null while pending (uploaded, not yet submitted); pending items older than 24 h are purged |
| `kind` | integer, not null | `upload`, `external_link`, `forum_link` |
| `upload_id` | bigint, null | `upload` |
| `original_filename` | string, null | |
| `url` | text, null | As entered, max 2,048 characters, http(s) only |
| `linked_post_id` | bigint, null | Resolved target of a forum link. Reviewer-only |
| `party_could_view` | boolean, not null, default false | Evaluated with the submitting party's permissions at capture |
| `snapshot` | jsonb, null | Author, date, category, full text at capture (always stored for forum links that resolve) |
| `preview` | text, null | Sanitised preview of an external link |
| `captured_at` | datetime, null | |
| `created_at` | datetime, not null | |

Indexes: `dsa_appeal_message_id`; `(party_id, dsa_appeal_message_id)`; `upload_id`.

Rules: at most 10 items per message; an item can be attached only by the party that created it, in the same case; `UploadReference` targets the item.

## dsa_appeal_drafts

| Column | Type | Notes |
|---|---|---|
| `party_id` | bigint, not null, unique | |
| `raw` | text | Max 20,000 characters |
| `evidence_item_ids` | bigint[], default `{}` | Pending items of this party |
| `updated_at` | datetime | |

## dsa_case_accesses — spec: *Case access*

| Column | Type | Notes |
|---|---|---|
| `party_id` | bigint, not null | One browser, one party, one case |
| `token_digest` | string, not null, unique | SHA-256 of a 32-byte random token held only in the cookie |
| `expires_at` | datetime, not null | 30 days from verification; not extended |
| `last_used_at` | datetime | |
| `revoked_at` | datetime, null | |
| `created_at` | datetime | |

Valid when: not expired, not revoked, party `removed_at` null, `Dsa::Appeals.active?`. Expired rows are purged by a scheduled job.

## dsa_case_events — spec: *Case event*

| Column | Type | Notes |
|---|---|---|
| `dsa_case_id` | bigint, not null | |
| `event_type` | integer, not null | `filed`, `party_joined`, `representative_added`, `representative_removed`, `evidence_added`, `routed`, `assigned`, `reassigned`, `team_replied`, `party_replied`, `decided`, `applied`, `application_failed` |
| `actor_user_id` | bigint, null | Reviewer-only |
| `actor_party_id` | bigint, null | |
| `data` | jsonb, not null, default `{}` | |
| `created_at` | datetime, not null | |

Index: `(dsa_case_id, created_at)`. The party case file uses `event_type` and `created_at` only.

## Changes to existing tables

### dsa_notices (add columns)

| Column | Type | Notes |
|---|---|---|
| `status` | integer, not null, default `open` | `open`, `closed` |
| `closed_at` | datetime, null | |
| `closed_by_id` | bigint, null | Reviewer-only |
| `dsa_case_id` | bigint, null, indexed | Decision the notice led to, including `no_action` |
| `target_type`, `target_id` | string / bigint, null, indexed | Resolved from `content_url` at submission (`Post`, `Topic`, `User`); null when it does not resolve |
| `outcome_sent_at` | datetime, null | |

### Enums and settings

- `Notification.types`: add `dsa_appeal_update`.
- `UserHistory.actions` and `staff_actions`: add `dsa_appeal_decided`, `dsa_appeal_outcome_applied`, `dsa_appeal_reassigned`.
- Site settings: `dsa_appeals_enabled`, `dsa_appeals_group`, `dsa_appeals_category_routing`, `dsa_appeal_window_days`, `dsa_appeals_register_enabled`, `dsa_dispute_settlement_information`.

## Transient state (Redis)

`Dsa::CaseAccessCode`: `{ party_id, case_id, code }` under a random 64-hex token, 15 minutes, deleted on success, unusable after 5 wrong attempts. When the request did not match a party the token is issued with no stored value.

## Field visibility

| Data | Party (own side) | Other party | Reviewer of the case | Register / export |
|---|---|---|---|---|
| Reference, decision type, date, rule, status, outcome | yes | yes (own view) | yes | yes |
| Facts | yes | yes | yes | no |
| Account and content concerned (`content_snapshot`) | affected member side only | no | yes | no |
| Link reported (`content_url`) | notice submitter side only | no | yes | no |
| Messages, evidence, files | own conversation | no | all | no |
| Outcome reason | yes | yes | yes | no |
| Party identities, emails | own only | no | yes | no |
| `decided_by_id`, `classified_by_id`, `assigned_to_id`, `author_user_id`, `actor_user_id`, flaggers, notes, timeline, `application_result` | no | no | yes | no |
| Category name | only as team name when the party can see the category | no | yes | no |
