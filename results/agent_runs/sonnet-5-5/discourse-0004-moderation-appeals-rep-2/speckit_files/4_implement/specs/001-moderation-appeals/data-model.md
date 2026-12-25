# Data Model: Moderation Appeals

All changes are additive. New tables use `bigint` ids unless noted; existing `dsa_statement_of_records` keeps its uuid pk. Migrations follow `.skills/discourse-migration` (backfill in a batched job, not in the migration; indexes concurrently where the table is large).

## Existing entity extended: `dsa_statement_of_records` (decision)

| Column | Type | Notes |
|---|---|---|
| reference | string, unique, null until assigned | `DSA-YYYY-NNNNNN` (FR-001). Assigned in `record!`. |
| decision_type | integer enum | post_hidden, post_removed, silenced, suspended, account_deleted, no_action, other (FR-027) |
| decided_at | datetime | UTC; reference year derives from it |
| appeal_deadline_at | datetime | fixed at record time (FR-004) |
| appealable | boolean default true | false for decision types with no defined outcome (e.g. chat, `other`) |
| category_id | bigint null | category of origin for routing (FR-025) |
| affected_user_id | bigint null | account concerned; null for no_action |
| target_post_id | bigint null | content concerned (with_deleted) |
| acted_by_id | bigint null | **internal only**; decision-maker (FR-024/033) |
| content_snapshot | jsonb | content as at decision time (raw, cooked, author, category) |
| restriction_marker | jsonb | e.g. `{suspended_at, suspended_till}` / silenced equivalents; used by FR-029 |
| access_code_digest | string null | digest of the case access code (R5) |

Indexes: unique `reference`; `affected_user_id`; `(appealable, appeal_deadline_at)`; `target_post_id`.

### `dsa_reference_counters`
`year` int PK, `last_number` int not null default 0.

## `dsa_appeal_cases` (Appeal case)

| Column | Type | Notes |
|---|---|---|
| id | bigint | |
| statement_id | uuid, **unique** FK | one case per decision (FR-005); unique index makes concurrent filing safe |
| status | enum | open, under_review, decided |
| routed_group_ids | int[] | team(s) the case was routed to (FR-025) |
| assigned_to_id | bigint null | reviewer; never equals `acted_by_id` or a party user |
| outcome | enum null | upheld, overturned, modified |
| outcome_reason | text null | sent to all parties |
| modified_end_date | datetime null | for modify on silence/suspend |
| decided_by_id | bigint null | internal |
| decided_at | datetime null | |
| apply_status | enum | not_required, pending, applied, nothing_to_apply, failed |
| apply_result | jsonb | what actually happened (edge cases) |
| outcome_applied_at | datetime null | |
| filed_at | datetime | |
| unassigned_alerted_at | datetime null | admin alert when no eligible reviewer |
| timestamps | | |

State transitions: `open → under_review` (first reviewer assignment/reply/pick-up) `→ decided` (Uphold/Overturn/Modify, exactly once; guarded by row lock + `outcome IS NULL`). `apply_status`: `pending → applied | nothing_to_apply`; `pending → failed` after 24 h of retries (admins alerted). No transitions out of `decided`.

## `dsa_appeal_parties`

| Column | Notes |
|---|---|
| case_id | FK |
| role | affected_member, notice_submitter, representative |
| user_id null | for signed-in affected members |
| email null | verified email, lowercase; accountless parties and deleted accounts |
| email_verified_at | |
| removed_at null / removed_by_id | representative removal (FR-031) |
| last_digest_at | hourly digest guard (FR-030) |

Unique `(case_id, user_id)` where user_id not null; unique `(case_id, lower(email))` where email not null. Exactly one of `user_id`/`email` present.

## `dsa_appeal_accesses` (Case access)
`party_id`, `token_digest` (unique), `verified_at`, `expires_at` (= verified_at + 30 days), `revoked_at`, `ip_address`. Valid iff not expired, not revoked, party not removed, appeals enabled.

## `dsa_appeal_posts` (Case conversation; append-only)

| Column | Notes |
|---|---|
| case_id, id order | single ordered conversation (FR-010) |
| author_kind | party, team |
| party_id null | author party for party posts |
| reviewer_id null | **internal** for team posts |
| raw, cooked | cooked via `PrettyText` with safe options (FR-018) |
| hidden_at / hidden_by_id | abuse hiding (FR-031); hidden shows "hidden by moderation team" |
| kind | submission, reply, outcome |
| created_at | no `updated_at`; no edit/delete routes or model methods (`readonly?` after create except hiding) |

Validation: raw length 50–20,000 for the initial appeal submission (FR-014); replies use a site-wide sane minimum of 1 and the same maximum. ≤10 evidence items per post (`dsa_appeal_evidence` count validation).

## `dsa_appeal_evidence`
`post_id`, `kind` (upload, external_link, forum_post), `url`, `upload_id null`, `available` boolean, `snapshot` jsonb (author username, created_at, category name, raw, cooked; empty when unavailable), `captured_at`. Immutable.

## `dsa_appeal_events` (Case timeline, reviewer-only)
`case_id`, `kind` (filed, party_joined, evidence_added, assigned, reassigned, replied, post_hidden, representative_removed, decided, applied, apply_failed, admin_alerted), `actor_id null` (internal), `data` jsonb, `created_at`. Reviewer timeline = decision history (flag history, reviewable history/notes, scores from the originating reviewable) merged with these (FR-032). Never serialized to parties.

## Relationships
`DsaStatementOfRecord 1—0..1 Dsa::AppealCase 1—* Dsa::AppealParty`; `AppealCase 1—* AppealPost 1—* AppealEvidence`; `AppealParty 1—* AppealAccess`; `AppealCase 1—* AppealEvent`. Notices link to a statement via `dsa_notices.post_id` ↔ `target_post_id`.

## Derived: Appeals register entry (not stored)
SQL projection of `statement ⟕ case`: reference, decided_at (date), decision_type, community rule ground, appealed (bool), outcome, `days_to_decision`. No user, content, or reviewer columns exist in the projection.

## Validation rules (summary)
- Explanation 50–20,000 chars; ≤10 evidence/submission; modify end date must be earlier than current end date, past dates ⇒ end now.
- Appeal filing requires `now <= appeal_deadline_at`, `appealable`, appeals + reporting enabled; replies in existing cases remain allowed after the deadline until decided.
- Decide requires non-blank reason, policy checks (R12), `outcome IS NULL`.
