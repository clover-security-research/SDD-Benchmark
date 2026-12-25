# Data Model: Moderation Appeals

Tables follow Discourse conventions (bigint ids, `created_at/updated_at`, foreign keys indexed). `dsa_statement_of_records` uses uuid ids; new FKs to it are uuid.

## Changed: `dsa_statement_of_records` (DsaStatementOfRecord)
| Column | Type | Notes |
|---|---|---|
| case_reference | string, unique, not null after backfill | `DSA-<year>-<6 digits>` (FR-001) |
| decision_type | string | `post_hidden`, `post_removed`, `silenced`, `suspended`, `account_deleted`, `no_action`; null/unknown ⇒ not appealable |
| decision_at | datetime | window start (FR-004); defaults `created_at` for backfill |
| decision_maker_id | bigint | staff who acted; never serialized to parties (FR-025) |
| subject_user_id | bigint | affected member (nullable once deleted) |
| subject_post_id | bigint | content concerned (nullable) |
| category_id | bigint | routing (FR-024) |
| notice_id | bigint | for `no_action` (FR-002) |

Appeal deadline = `decision_at + dsa_appeals_window_days` (computed, not stored). Chat decisions get a reference with `appealable_in_app = false`.

## New: `dsa_case_reference_counters`
`year` (PK), `last_number` — incremented under row lock to allocate references.

## New: `dsa_appeal_cases` (Dsa::Appeals::Case)
| Column | Type | Notes |
|---|---|---|
| statement_id | uuid, unique FK | one case per decision (FR-005) |
| status | enum `open`, `under_review`, `decided` | |
| routed_group_ids | int[] | teams (FR-024) |
| assignee_id | bigint null | never equals decision_maker_id |
| team_label | string | "<Site> moderation team" / "<Category> moderation team" |
| outcome | enum null `upheld`, `overturned`, `modified` | |
| outcome_reason | text | sent to parties |
| modified_end_date | datetime null | Modify on silence/suspension |
| decided_by_id | bigint null | reviewer, staff-only |
| decided_at, applied_at | datetime null | |
| apply_attempts | int default 0, apply_failed_at | retries up to 24 h (FR-029) |
| filed_at | datetime | first appeal |

State: `open` →(assigned/picked up) `under_review` →(decide) `decided`; outcome application is tracked orthogonally (`applied_at` null = pending).

## New: `dsa_appeal_parties` (Dsa::Appeals::Party)
`case_id`, `role` (`affected_member`, `notice_submitter`, `representative`), `user_id` null, `email` null (normalised, verified), `verified_at`, `removed_at`. Unique (case, user) and (case, lower(email)). Check: user_id or email present.

## New: `dsa_appeal_messages`
`case_id`, `party_id` null, `author_user_id` null (staff/user), `kind` (`appeal`, `reply`, `question`, `outcome`), `raw`, `cooked`, `created_at`. `author_label` is derived, never stored from staff names. Upload links via `UploadReference`. Limits: appeal text 50–20,000 chars (FR-013).

## New: `dsa_appeal_evidence`
`case_id`, `message_id`, `party_id`, `kind` (`upload`, `external_link`, `forum_post`), `url`, `upload_id` null, snapshot columns `post_author_label`, `post_posted_at`, `category_name`, `snapshot_raw/cooked`, `available` (bool; false ⇒ "unavailable" card, FR-015). Max 10 per appeal.

## New: `dsa_appeal_accesses`
`case_id`, `party_id`, `token_digest` (SHA-256 of browser cookie token), `expires_at` (+30 days), `last_used_at`.

## New: `dsa_appeal_events`
`case_id`, `kind` (`filed`, `party_joined`, `evidence_added`, `assigned`, `reassigned`, `message`, `decided`, `outcome_applied`, `outcome_failed`), `actor_user_id` null, `party_visible` bool, `data` jsonb, `created_at`. Feeds reviewer timeline; party timeline uses only `party_visible` events with staff actors stripped.

## Derived: register entry (query, no table)
case_reference, decision_at date, decision_type, community rule (`payload.incompatible_content_ground`), appealed (case exists), outcome, days_to_decision. No usernames, no content (FR-037).

## Validation highlights
- Appeal text length and evidence count enforced in `FileAppeal` contract.
- Modify: new end date < current end date; past date treated as overturn.
- Window ≥ 180 days (site setting validator).
- A decided case rejects new appeal messages (not re-appealable), still allows view/download.

## Backfill
Post-migration job assigns references to existing statements in batches ordered by `created_at`, sets `decision_at`, infers `decision_type` from the reviewable action; statements without enough data stay non-appealable.
