# Data Model: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables live in PostgreSQL. Migrations are pre-deploy (`db/migrate/`), generated with `bin/rails g migration` per the `discourse-migration` skill, with `db/structure.sql` updated. Models live under `app/models/dsa/` (namespace `Dsa::`), except the existing `DsaStatementOfRecord`. Annotate models afterwards (`bin/rake annotate:ensure_all_indexes` / schema comments as in existing models).

## Entity overview

```text
Dsa::Notice ──< dsa_statement_notices >── DsaStatementOfRecord (Decision) ──1:0..1── Dsa::AppealCase
      (existing, +closed_at/outcome)          (existing, +appeal columns)              │
                                                     │                                  ├──< Dsa::AppealParty ──< Dsa::AppealAccessGrant
Reviewable (existing, optional) ─────────────────────┘                                  ├──< Dsa::AppealCaseRoutedGroup >── Group
                                                                                        ├──< Dsa::AppealCasePost >── Post (case thread)
Dsa::CaseReferenceCounter (per year)                                                    ├──< Dsa::AppealEvidenceItem
                                                                                        ├──< Dsa::AppealCaseEvent
                                                                                        └── Topic (case thread, subtype dsa_appeal_case)
```

---

## 1. Decision — `dsa_statement_of_records` (existing, extended)

New columns:

| Column | Type | Null | Notes |
|---|---|---|---|
| `case_reference` | string(32) | yes (until backfilled) | `DSA-<yyyy>-<n≥6 digits>`, upper-case. **Unique index**. |
| `appealable_until` | datetime | yes | `created_at + dsa_appeal_window_days` at record time. It does not change when the setting changes. |
| `decision_type` | integer enum | no, default `other` | `post_hidden: 0, post_removed: 1, silenced: 2, suspended: 3, account_deleted: 4, no_action: 5, other: 6` |
| `affected_user_id` | bigint | yes | Post author or account concerned. Null for deleted accounts after destruction (the email is kept instead). |
| `affected_email` | string | yes | Only for `account_deleted`, captured before deletion, lower-case. |
| `decided_by_id` | bigint | yes | The moderator who performed the action (`performed_by`). The system user for automated decisions. |
| `category_id` | bigint | yes | `reviewable.category_id`, or the topic category of the target post for `no_action`. |
| `target_post_id` | bigint | yes | The content concerned. |
| `restriction_ends_at` | datetime | yes | Exact `suspended_till`/`silenced_till` at decision time. Null when forever or not a restriction. |
| `snapshot` | jsonb | no, default `{}` | `{account: {username, created_at}, content: {cooked, raw, created_at, topic_title, category_name, post_number}}` |

Changed: `reviewable_id` becomes **nullable** (no-action notice decisions have no reviewable).

Indexes:
- `UNIQUE (case_reference)`
- `(affected_user_id, appealable_until)` for My appeals and appeal-mode eligibility
- `(created_at)` for register year filtering (via `date_part('year', created_at)`, using a range filter on `created_at`)

Derived values (not stored):
- `appealable?`: `Dsa::Appeals.enabled? && appealable_until > now && case_reference.present?`
- `status_for_register`: from the case (or `not_appealed`)
- `access_code`: `Dsa::CaseAccessCode.for(case_reference)` (R5)

Decision type mapping (in `Dsa::DecisionType.from_payload`, used by `record!` and the backfill):

| Payload | `decision_type` |
|---|---|
| `decision_visibility` includes `DECISION_VISIBILITY_CONTENT_DISABLED` | `post_hidden` |
| `decision_visibility` includes `DECISION_VISIBILITY_CONTENT_REMOVED` | `post_removed` |
| `decision_account == DECISION_ACCOUNT_SUSPENDED` | `suspended` |
| `decision_account == DECISION_ACCOUNT_TERMINATED` | `account_deleted` |
| `decision_provision == DECISION_PROVISION_PARTIAL_SUSPENSION` | `silenced` |
| recorded by `Dsa::RecordNoActionDecision` | `no_action` |
| anything else | `other` |

Validation:
- `case_reference` format `/\ADSA-\d{4}-\d{6,}\z/`
- `affected_email` is present only for `account_deleted`

## 2. Case reference counter — `dsa_case_reference_counters` (new)

| Column | Type | Notes |
|---|---|---|
| `year` | integer | **Primary key** |
| `last_number` | integer | not null, default 0 |

Allocation is a single upsert with `RETURNING`, inside the decision transaction (R3). There is no model logic beyond `Dsa::CaseReference.allocate!(year)`.

## 3. Statement ↔ notice link — `dsa_statement_notices` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `dsa_statement_of_record_id` | uuid | not null |
| `dsa_notice_id` | bigint | not null |
| `created_at` | datetime | |

`UNIQUE (dsa_statement_of_record_id, dsa_notice_id)`, plus an index on `dsa_notice_id`. This defines "notices on the case" for FR-012, FR-016 and FR-017.

## 4. Notice — `dsa_notices` (existing, extended)

| Column | Type | Notes |
|---|---|---|
| `closed_at` | datetime | Set by the No action action (and in the future by other outcomes). |
| `outcome` | integer enum | `no_action: 0` (extensible). Null while open. |

Rule: a notice with `closed_at` set cannot receive another No action decision.

## 5. Appeal case — `dsa_appeal_cases` (new)

It is created lazily the first time any party joins a decision or the affected member files. There is at most one per decision.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | | |
| `dsa_statement_of_record_id` | uuid | no | **Unique** |
| `topic_id` | bigint | yes | Case thread. Created at filing. Unique. |
| `status` | integer enum | no | `not_appealed: 0, open: 1, under_review: 2, decided: 3` |
| `outcome` | integer enum | yes | `upheld: 0, overturned: 1, modified: 2` (set when decided) |
| `reason` | text | yes | Required when deciding, 1 to 5,000 characters. Sent to parties. |
| `modified_until` | datetime | yes | Modify on silence or suspension only. |
| `filed_at` | datetime | yes | |
| `filed_by_party_id` | bigint | yes | |
| `assigned_to_id` | bigint | yes | Reviewer who picked up or was assigned. |
| `decided_by_id` | bigint | yes | Reviewer who decided (never shown to parties). |
| `decided_at` | datetime | yes | |
| `needs_assignment` | boolean | no, default false | No eligible reviewer anywhere (R13). |
| `signature_category_id` | bigint | yes | Category whose team signs ("<Category> moderation team"). Null means the site team. |
| `application_status` | integer enum | yes | `pending: 0, applied: 1, already_satisfied: 2, superseded: 3, not_applicable: 4, failed: 5` |
| `applied_at` | datetime | yes | |
| `application_error` | text | yes | Last error. Admin and reviewer only. |
| `created_at`/`updated_at` | datetime | | |

Indexes:
- `UNIQUE (dsa_statement_of_record_id)`
- `UNIQUE (topic_id)`
- `(status, filed_at)`
- `(assigned_to_id)`
- partial `(application_status) WHERE application_status = 5`
- partial `(needs_assignment) WHERE needs_assignment`

### State transitions

```text
              party joins (no filing yet)
  (none) ───────────────────────────────► not_appealed
     │                                          │
     │ affected member / party files appeal     │ a party files the appeal (within window)
     └──────────────────────┬───────────────────┘
                            ▼
                          open ──── reviewer picks up / is assigned ───► under_review
                            │                                               │
                            └──────── reviewer decides (independence) ──────┴──► decided
                                                                                    │
           application_status: (Uphold / other / not applicable → not_applicable)   │
                               pending ──► applied | already_satisfied | superseded | failed
```

Rules:
- Filing (`not_appealed`/none → `open`) is allowed only while `statement.appealable_until > now` and appeals are enabled (FR-011). After that, submissions are replies, which are allowed while the case is not decided. Replies after the decision are allowed for reviewers only (a closing note), and parties can read.
- `open → under_review`: pick up by an eligible reviewer, or assignment by an admin or appeals-group member.
- `under_review → under_review`: reassignment (logs `appeal_reassigned`).
- `open|under_review → decided`: only by a reviewer passing `can_decide_dsa_appeal_case?` (not `statement.decided_by_id`, not a party, a member of a routed group or an admin).
- `decided` is terminal. The outcome is immutable.
- `application_status` moves only through the apply job. `pending → failed` happens after retries are exhausted. An admin "retry" action resets `failed → pending` and re-enqueues.

Allowed outcomes (`Dsa::AppealOutcomes.allowed_for`):

| `decision_type` | Uphold | Overturn | Modify |
|---|---|---|---|
| post_hidden | ✓ | ✓ | – |
| post_removed | ✓ | ✓ | ✓ |
| silenced | ✓ | ✓ | ✓ only if `silenced_till` is in the future |
| suspended | ✓ | ✓ | ✓ only if `suspended_till` is in the future |
| account_deleted | ✓ | ✓ | – |
| no_action | ✓ | ✓ | – |
| other | ✓ | ✓ (records only) | – |

Modify validation: `now < modified_until < current restriction end` (a forever restriction counts as infinitely far in the future).

## 6. Routed groups — `dsa_appeal_case_routed_groups` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `dsa_appeal_case_id` | bigint | not null |
| `group_id` | bigint | not null |

`UNIQUE (dsa_appeal_case_id, group_id)` and `(group_id)`. This drives the Appeals tab visibility (`Dsa::AppealCase.viewable_by(user)`).

## 7. Party — `dsa_appeal_parties` (new)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | | |
| `dsa_appeal_case_id` | bigint | no | |
| `party_type` | integer enum | no | `affected_member: 0, notice_submitter: 1, representative: 2` |
| `user_id` | bigint | yes | Set when the party acts through an account. |
| `email` | string(254) | yes | Lower-case verified email (accountless or notice-matching). **Never serialized to other parties.** |
| `dsa_notice_id` | bigint | yes | For notice submitters. |
| `verified_at` | datetime | yes | |
| `locale` | string | yes | For emails (R17). |
| `removed_at` | datetime | yes | Revokes grants. |
| `created_at`/`updated_at` | datetime | | |

Indexes: `UNIQUE (dsa_appeal_case_id, user_id) WHERE user_id IS NOT NULL`, `UNIQUE (dsa_appeal_case_id, email) WHERE email IS NOT NULL`, and `(user_id)`.

Validation: `user_id` or `email` must be present. `affected_member` is unique per case. For `no_action` decisions, `affected_member` parties are not created (R12).

Display labels (FR-021): `Affected member`, `Notice submitter`, `Representative` (i18n `js.dsa_appeals.party_roles.*`).

## 8. Case access grant — `dsa_appeal_access_grants` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `dsa_appeal_party_id` | bigint | not null |
| `token_digest` | string(64) | SHA-256 hex. **Unique.** |
| `expires_at` | datetime | `created_at + 30.days` |
| `last_used_at` | datetime | |
| `created_at` | datetime | |

Valid only if `expires_at > now`, `party.removed_at IS NULL` and `Dsa::Appeals.enabled?` (FR-015). A daily cleanup in the existing `Jobs::CleanUp*` style removes rows that expired more than 7 days ago.

## 9. Case thread posts — `dsa_appeal_case_posts` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `dsa_appeal_case_id` | bigint | not null |
| `post_id` | bigint | not null, **unique** |
| `dsa_appeal_party_id` | bigint | null for reviewer posts |
| `author_role` | integer enum | `affected_member: 0, notice_submitter: 1, representative: 2, moderation_team: 3` |
| `kind` | integer enum | `appeal: 0, reply: 1, system: 2` |
| `created_at` | datetime | |

The case thread itself is a `Topic` with `archetype: private_message`, `subtype: "dsa_appeal_case"` (new `TopicSubtype`), user `system`, and no other allowed users or groups (R9).

Validation (at service level):
- appeal: raw 50 to 20,000 characters
- reply: `SiteSetting.min_post_length` to 20,000 characters
- at most 10 evidence items per submission

## 10. Evidence item — `dsa_appeal_evidence_items` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `dsa_appeal_case_id` | bigint | not null |
| `post_id` | bigint | Thread post (submission) that carried it. Not null. |
| `dsa_appeal_party_id` | bigint | Submitting party. |
| `kind` | integer enum | `upload: 0, external_link: 1, forum_post: 2` |
| `url` | text | As submitted (max 2,048). |
| `upload_id` | bigint | For `upload`. |
| `target_post_id` | bigint | For `forum_post`, resolved post (may be deleted later). |
| `available` | boolean | `false` means the card shows "Not available as evidence". |
| `snapshot` | jsonb | `{author_username, created_at, category_name, raw, cooked, topic_title?, post_number}`. Empty when not available. **Immutable after insert.** |
| `created_at` | datetime | |

Index: `(dsa_appeal_case_id)`, `(post_id)`.

Rules (FR-024 to FR-026): a snapshot is taken only if the submitting party's guardian `can_see_topic?(topic)` at submission time. Hidden or deleted posts inside such topics are captured. A topic link resolves to post #1. Cards are identical for parties and reviewers.

## 11. Case event — `dsa_appeal_case_events` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `dsa_appeal_case_id` | bigint | not null |
| `event_type` | integer enum | `filed: 0, party_joined: 1, evidence_added: 2, assigned: 3, reassigned: 4, decided: 5, applied: 6, application_failed: 7, picked_up: 8` |
| `party_visible` | boolean | `filed`, `party_joined`, `evidence_added`, `decided` and `applied` are true. The rest are false. |
| `acting_user_id` | bigint | Internal only. Never serialized to parties. |
| `dsa_appeal_party_id` | bigint | |
| `data` | jsonb | e.g. `{party_type}`, `{outcome}`, `{application_status, note_key}`, `{from_user_id, to_user_id}` |
| `created_at` | datetime | |

Index: `(dsa_appeal_case_id, created_at)`.

The reviewer timeline (FR-029) merges these events with reviewable scores and flaggers, `reviewable_histories`, `reviewable_notes` and the statement payload, all read live from the reviewable when it still exists.

## 12. Staff action log (existing `user_histories`)

New `UserHistory.actions`, named exactly as FR-046 requires: `appeal_decided: 141`, `appeal_outcome_applied: 142`, `appeal_reassigned: 143`. Each is added to `staff_actions` and `moderator_visible_actions`, with client labels under `admin.logs.staff_actions.actions.*`. Ids are the next free values after `approve_account_review: 140` and must be re-checked when implementing. The `details` field holds the case reference and the outcome or action. `acting_user_id` is the reviewer, or system for applied.

## 13. Notifications (existing `notifications`)

New `Notification.types[:dsa_appeal_update]` (next free core id). Data: `{case_reference, event, signature}`. There are no usernames.

## 14. Settings (existing `site_settings`)

See [contracts/settings.md](./contracts/settings.md).

## Retention

Case data is kept indefinitely, like statements. Party emails stay until account anonymisation hooks run. `UserAnonymizer` and `UserDestroyer` must leave statement `snapshot`s intact, as the spec requires, but null `dsa_appeal_parties.user_id` (keeping the role) so cases stay consistent.
