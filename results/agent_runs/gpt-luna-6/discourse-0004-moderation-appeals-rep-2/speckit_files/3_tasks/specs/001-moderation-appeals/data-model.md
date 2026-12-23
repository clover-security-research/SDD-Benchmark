# Data Model: Moderation Appeals

This is a feature-level design. Exact column types and migration sequencing are implementation details; persisted records live in PostgreSQL and use foreign keys/indexes where the source entity is retained.

## Entities

### ModerationDecision

An appeal-owned, immutable record of an eligible action and the decision as parties must be able to review it.

| Field | Purpose / validation |
|---|---|
| `id` | Primary key. |
| `reference` | Required, unique, `DSA-<year>-<six-digit sequence>`. Allocated transactionally. |
| `decision_year`, `yearly_sequence` | Persist reference components; unique together. |
| `decision_type` | Required enum: hidden post, removed post, silence, suspension, account deletion, notice outcome. |
| `decided_at` | Required original decision timestamp. |
| `source_type`, `source_id` | Required source identity, unique together to make capture idempotent. Source may be a user-history action, reviewable action, or notice resolution. |
| `user_history_id`, `reviewable_id`, `notice_id` | Optional source links; retain snapshots even if source records are deleted. |
| `affected_user_id` | Optional FK; nullable for deleted accounts. Preserve a minimal affected-party snapshot when the account is later removed. |
| `post_id`, `topic_id`, `category_id` | Optional source references. |
| `rule_snapshot`, `facts_snapshot`, `reason_snapshot` | Required JSON/text snapshots of the community rule, recorded facts, and explanation available at decision time. No live setting lookup for historical display. |
| `content_snapshot` | Optional immutable JSON containing cooked content, author label, created time, category label, and canonical URL as applicable. |
| `original_actor_id` | Optional staff user ID for conflict-of-interest checks; never serialized to parties. |
| `restriction_ends_at` | Optional snapshot for silence/suspension duration. |
| timestamps | Capture and audit timestamps. |

Eligibility requires an explanatory decision record, DSA reporting enabled, and an in-scope decision type. New decisions create their case in the same transaction. Legacy enrollment processes eligible records inside the configured period in bounded, resumable batches. A unique source key prevents duplicate enrollment.

### AppealReferenceSequence

One row per calendar year. `year` is unique; `next_number` is advanced under a row lock or atomic update in the same transaction as decision/case creation. References may have gaps after rollback/retry, but never collide or change.

### AppealCase

One-to-one with `ModerationDecision`. It exists from eligible decision capture so all decisions have a case reference and register status.

| Field | Purpose / validation |
|---|---|
| `moderation_decision_id` | Required unique FK. |
| `status` | Required enum: `eligible`, `under_review`, `pending_application`, `decided`, `expired`. `eligible` represents an unfiled appealable case. |
| `filed_at`, `appeal_deadline_at` | Submission time and deadline based on decision date plus configured period. Existing filed cases remain reviewable after the filing window. |
| `review_group_id` | Required when assigned; selected by category routing or fallback team. |
| `assigned_reviewer_id` | Optional current reviewer; must be eligible and differ from `original_actor_id`. |
| `first_response_at`, `decided_at` | Used for case history and operational reporting, including days to decision. |
| `outcome_type`, `outcome_reason` | Optional result and required reason for a final decision. Modify only applies to removed-post, silence, or suspension decisions. |
| `application_status`, `application_error`, `applied_at` | Tracks `not_required`, `pending`, `applied`, or `failed`/retry state. Keep parties and staff informed while pending. |
| timestamps | Standard record timestamps. |

Indexes: unique `moderation_decision_id`; list/filter indexes covering status and decision date/type; assignment indexes on review group and reviewer. Public register reads a dedicated projection over decisions and cases; it is not an independently editable record.

### AppealParty

The access and conversation participant for a case.

| Field | Purpose / validation |
|---|---|
| `appeal_case_id` | Required FK. |
| `user_id` | Optional FK for signed-in affected members. |
| `email` | Normalized email for accountless parties. |
| `role` | `affected_member`, `notice_submitter`, or `representative`. |
| `verified_at`, `joined_at`, `last_notified_at` | Verification, admission, and notification state. |

A party must have a user ID or verified email. Enforce uniqueness by case plus user ID, or case plus normalized email. A verified email matching a linked DSA notice is a notice submitter; otherwise it is a representative. Join and verification events are recorded in the case timeline.

### AppealAccessChallenge and AppealAccessGrant

`AppealAccessChallenge` is short-lived verification state held in Redis (case reference, normalized email, code verification state, attempt limit, and expiry); codes are six digits and challenges expire after a short interval. Rate-limit by IP/email/token and compare securely. Do not treat the case reference as a secret.

`AppealAccessGrant` is a persistent, revocable browser entitlement scoped to one case and party. Store only a digest of the random browser token, with `appeal_party_id`, `expires_at` (30 days), `revoked_at`, and timestamps. Set the raw token only in a secure, HttpOnly, SameSite cookie scoped to appeal routes. Re-verification replaces/renews the grant. Logout and party removal revoke access; every request checks expiry and current case-party state.

### AppealSubmission

A shared conversation entry made by a party or authorized reviewer.

| Field | Purpose / validation |
|---|---|
| `appeal_case_id` | Required FK. |
| `appeal_party_id` or `author_user_id` | Required author identity; reviewer author is stored privately and rendered to parties as the review team. |
| `kind` | `appeal`, `party_reply`, `reviewer_message`, `decision`, `status_update`, or `audit_event`. |
| `body` | Required for appeal/reply/message/decision; escaped/cooked using existing Discourse content conventions. Initial appeal body is 50–20,000 characters. |
| `submitted_at` | Required for published submissions; drafts are stored separately and do not appear in the shared conversation. |
| timestamps | Conversation ordering and audit. |

Conversation reads are chronological and paginated. Reviewer identity and internal notes must not be included in party serializers. Team attribution is resolved from the case assignment/team, not an individual reviewer name.

### AppealDraft

One mutable draft per case and signed-in user or verified accountless party. Contains body and update timestamp. Drafts are private to their author and never serialized to the other parties or case timeline until submitted. Upload references are attached only after appeal access checks.

### AppealEvidence

Evidence belongs to a case and a submitting party/submission. Maximum 10 items per initial appeal; each item is one of:

- `forum_snapshot`: immutable snapshot JSON with canonical forum URL, content, author label, date, and category captured at submission. Missing/deleted targets produce an unavailable item and do not block filing.
- `external_link`: validated URL retained with display metadata; the server does not fetch arbitrary URLs to build previews.
- `upload`: existing upload ID referenced with `UploadReference`, private case authorization on every download.

Evidence additions are timeline events. All authorized parties and reviewers see the same evidence data.

### AppealOutcome (logical record)

The final outcome may be stored on `AppealCase` or as an immutable one-to-one outcome record if implementation needs multiple decision revisions. It includes `type` (`uphold`, `overturn`, `modify`), required reason, reviewer, decided time, application state, and applied time. The decision submission mirrors the party-visible outcome and reason. Preserve the original outcome record if an administrative correction is necessary; do not silently overwrite a resolved decision.

## State transitions

```text
eligible ── file appeal ──> under_review ── decide ──> decided
   │                             │
   └── deadline passes ──> expired
                                 └── outcome needs action ──> pending_application
                                                               │
                                                               └── action applied ──> decided
```

- Filing is allowed only while `now <= appeal_deadline_at`; it is independent of whether the restriction has ended.
- Joining a verified party does not change case status and is allowed while the case remains viewable.
- A case with a submitted appeal remains active after the filing deadline.
- `pending_application` is visible to parties and staff; retryable jobs must apply actions idempotently and alert responsible staff on failure.
- Uphold has no moderation-side action. Overturn/modify follow the mapping in FR-020. Account deletion overturn records the result and queues a re-registration invitation without restoration.

## Data constraints and privacy

- Enforce unique decision references, yearly sequences, source identities, one case per decision, and case-party identities at the database level.
- Store only fields needed for review, audit, and required reporting. Public register output must not include usernames, emails, content, case messages, or reviewer identities.
- Deleted users may have null foreign keys; the immutable decision and case snapshot remains available according to site retention policy.
- Never use the public register projection as a shortcut for party/reviewer case serialization.
