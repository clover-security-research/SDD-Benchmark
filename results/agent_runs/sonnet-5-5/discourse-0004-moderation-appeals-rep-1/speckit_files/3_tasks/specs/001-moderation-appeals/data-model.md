# Data Model: Moderation Appeals

All new tables are created through migrations written with the `discourse-migration` skill. IDs are bigint unless noted; `dsa_statement_of_records.id` is uuid, so appeal FKs to it are uuid.

## Changed: `dsa_statement_of_records` (the Decision)

| Column | Type | Notes |
|---|---|---|
| `case_reference` | string, unique, null until allocated | `DSA-<year>-<6 digits>` (FR-001) |
| `case_year` | integer | UTC year of decision |
| `case_number` | integer | with `case_year` unique |
| `access_code_digest` | string | SHA-256 of the access code; never plaintext |
| `appeal_deadline_at` | datetime | fixed at record time from `dsa_appeal_window_days` (FR-004) |
| `appeal_kind` | integer enum | `post_hidden, post_removed, silenced, suspended, account_deleted, no_action, chat` |
| `appealable` | boolean | true when in-app appealable (status ready, not chat) |
| `decided_by_id` | bigint, null | decision-maker; null when taken by the system |
| `subject_user_id` | bigint, null | affected account |
| `subject_post_id` | bigint, null | content concerned |
| `category_id` | bigint, null | for routing (FR-025) |
| `user_history_id` | bigint, null | the suspension/silence log record supporting the restriction |
| `appeal_overturned_at` | datetime, null | overturned restriction no longer counts against the member |

Indexes: unique `(case_year, case_number)`, unique `case_reference`, `(subject_user_id)`, `(appealable, case_year)`.

Backfill: statements with `status = ready` get references in `created_at` order and a window of 180 days from decision date.

## New: `dsa_case_reference_counters`
`year` (integer, PK), `last_number` (integer). Row-locked increment inside the decision transaction.

## New: `dsa_appeals` (Appeal case)
| Column | Notes |
|---|---|
| `statement_id` uuid, unique FK | one appeal per decision (FR-005) |
| `status` enum | `open (0), under_review (1), decided (2)` |
| `team_group_ids` int[] | routed groups; empty means appeals group |
| `assigned_to_id` | reviewer; never the decision-maker or a party |
| `flagged_unassigned_at` | set when nobody eligible (admins alerted) |
| `outcome` enum, null | `upheld, overturned, modified` |
| `outcome_reason` text | ≥ 20 chars, sent to parties |
| `modified_until` datetime, null | new end date for Modify on silence/suspension |
| `decided_by_id`, `decided_at` | reviewer-only |
| `apply_state` enum | `pending, applied, nothing_to_apply, other_restriction_remains, failed` |
| `applied_at`, `apply_attempts`, `apply_failed_at` | retry and 24 h limit |
| `filed_at`, `locale` | `days_to_decision = decided_at - filed_at` |

A decision with no `dsa_appeals` row has no appeal status. The first reviewer action moves `open → under_review`; deciding moves to `decided` (terminal, thread read-only).

## New: `dsa_appeal_parties`
`appeal_id`, `role` (`affected_member, notice_submitter, representative`), `user_id` (null for accountless), `email_digest` (normalized email SHA-256), `verified_at`, `removed_at`, `removed_by_id`, `notice_id` (when matched). Unique `(appeal_id, user_id)` and `(appeal_id, email_digest)`.

## New: `dsa_appeal_accesses`
`party_id`, `token_digest` (unique), `expires_at` (now + 30 days), `revoked_at`. Deleted/revoked when the party is removed.

Because a case can exist before filing (decision shown on the page, appeal not yet filed), parties may attach to a statement; hence `dsa_appeal_parties` and `dsa_appeal_accesses` reference `statement_id`, and `appeal_id` is nullable until filing. (Resolved: parties key on `statement_id`; `appeal_id` is a nullable convenience FK.)

## New: `dsa_appeal_posts` (Case conversation)
`appeal_id`, `party_id` (null for reviewers), `author_user_id` (reviewers only, never serialized to parties), `author_role` (`affected_member, notice_submitter, representative, team`), `raw`, `cooked`, `created_at`. Max 20,000 chars; filing post minimum 50.

## New: `dsa_appeal_evidence`
`post_id`, `kind` (`upload, link, post_snapshot`), `upload_id`, `url`, `snapshot` jsonb (author username, created_at, category name, raw/cooked text, source post id). Immutable (no update path); ≤ 10 per `dsa_appeal_posts` row.

## New: `dsa_appeal_events` (Timeline)
`statement_id`, `appeal_id` (null), `event_type` (`decision_recorded, flagged, moderator_acted, review_note, score, appeal_filed, party_joined, evidence_added, assigned, reassigned, decided, outcome_applied, outcome_failed, party_removed`), `party_visible` boolean, `party_label` (team-level text computed at write time), `actor_user_id` and `detail` jsonb (reviewer-only), `created_at`. Party timeline = rows where `party_visible`, projecting only `event_type`, `party_label`, `created_at`.

## Relationships
`DsaStatementOfRecord 1—0..1 DsaAppeal`; `DsaStatementOfRecord 1—* DsaAppealParty`; `DsaAppeal 1—* DsaAppealPost 1—* DsaAppealEvidence`; `DsaAppealParty 1—* DsaAppealAccess`; events hang off the statement.

## Validation rules (from spec)
- Explanation 50–20,000 chars; ≤ 10 evidence per submission.
- Filing only while `now <= appeal_deadline_at` and `appealable`; replies allowed until `decided` (including after the window).
- Decide: reason ≥ 20 chars; decider not decision-maker, not party, in the receiving team or admin.
- Modify only on silence, suspension (earlier-than-current end) and post removed (recover + hide); other types reject Modify.
- Reference allocation unique per year; year is UTC.

## Register entry (derived, no table)
Reference, decision date, kind, community rule ground, appealed, outcome, days to decision.
