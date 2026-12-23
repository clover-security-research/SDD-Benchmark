# Data Model: Moderation Appeals

This is a logical model. Existing `Reviewable`, `DsaStatementOfRecord`, `User`, `Group`, `Post`, and `Upload` records remain in place; this feature adds appeal-specific persistence so case access and party-safe history do not depend on live moderation content or private-message membership.

## Moderation Appeal

One record per eligible moderation decision. It exists before anyone files an appeal so the decision can receive a case reference and appear in the public register.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key. |
| `reference` | string | Required, unique; format `DSA-<year>-<6-digit number>`. Immutable after creation. |
| `reference_year` | integer | Required; year used by the reference allocator. |
| `reviewable_id` | bigint | Required link to the originating moderation decision. Unique per eligible decision. |
| `dsa_statement_of_record_id` | uuid, nullable | Link to the recorded statement/reasons when one exists. |
| `decision_type` | string | Required, stable allow-listed type used by reviewer and register filters. |
| `decision_at` | datetime | Required; source decision timestamp. |
| `appeal_deadline` | datetime | Required; no earlier than `decision_at + 180 days`, and follows configured appeal window. |
| `decision_snapshot` | jsonb | Required immutable party-safe snapshot of rule, reasons, affected account label, and content as it appeared at decision time. |
| `affected_user_id` | bigint, nullable | Account when retained; nullable for deleted accounts. |
| `source_category_id` | bigint, nullable | Category at decision time for routing and reporting. |
| `status` | enum | `not_filed`, `open`, `under_review`, `pending_application`, `decided`. |
| `assigned_group_id` | bigint, nullable | Current handling group. |
| `assigned_reviewer_id` | bigint, nullable | Eligible reviewer, excluded from party-facing projections. |
| `filed_at` | datetime, nullable | Set once on first appeal filing. |
| `outcome` | string, nullable | Allow-listed outcome for the decision type; null until a decision is selected. |
| `outcome_reason` | text, nullable | Required before a reviewer decision; exposed to all parties. |
| `decided_at` | datetime, nullable | Set when application completes and case becomes decided. |
| `application_error` | text, nullable | Staff-only retry/support detail; never serialized to parties/register. |

**Relationships**: belongs to one `Reviewable`; optionally belongs to one `DsaStatementOfRecord`, affected `User`, assigned `Group`, and assigned reviewer `User`. Has many parties, submissions, evidence items through submissions, and events.

**Validation and indexes**: Unique indexes on `reference` and `reviewable_id`; indexes on `(status, assigned_group_id, decision_at)`, `(decision_type, decision_at)`, `(reference_year, outcome)`, `affected_user_id`, and `appeal_deadline`. Validate that the source decision is eligible and that the snapshot and reference are present before creation. Validate deadlines against the 180-day floor and configured duration.

## Reference Counter

| Field | Type | Rules |
|---|---|---|
| `year` | integer | Primary key. |
| `last_number` | integer | Required, non-negative; incremented under row lock in the decision transaction. |

The counter allocates ordered references per calendar year. A unique index on `ModerationAppeal.reference` is the final collision guard. Backfill must be idempotent and use the same allocator.

## Appeal Party

One case participant. Multiple records may represent the affected member, one or more notice submitters, and representatives.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key. |
| `moderation_appeal_id` | bigint | Required parent case. |
| `user_id` | bigint, nullable | Signed-in account, including where a deleted account is still represented by a retained record. |
| `email` | string, nullable | Verified contact for notice submitters and representatives; normalize for matching and protect from other parties. |
| `role` | enum | `affected_member`, `notice_submitter`, `representative`. |
| `verified_at` | datetime, nullable | Verification time for email-based access. |
| `last_verified_at` | datetime, nullable | Refreshes accountless browser access window. |
| `source_notice_id` | bigint, nullable | Provenance for a matched notice submitter. |
| `created_at` | datetime | Join time. |

**Relationships**: belongs to an appeal and optionally a user and notice source. A case may have multiple parties and must not duplicate the same account or verified normalized email.

**Access rules**: Affected signed-in members are authorized through their account and case relationship. Accountless browser access requires a valid six-digit email challenge and a case-scoped credential expiring after 30 days. Credentials are not stored as reusable plaintext tokens. A verified unmatched email joins as `representative`; proof of authority is not required.

## Appeal Submission

One message or filing in the shared case conversation.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key. |
| `moderation_appeal_id` | bigint | Required parent case. |
| `appeal_party_id` | bigint, nullable | Party author for member/representative messages. |
| `author_user_id` | bigint, nullable | Account author for reviewers; staff identity is visible only in reviewer views. |
| `kind` | enum | `initial_appeal`, `party_message`, `reviewer_reply`, `internal_note`, `outcome`. |
| `body` | text | Required for appeal/message/reply/outcome; trimmed and validated. Initial explanation is 50–20,000 characters. |
| `visibility` | enum | `parties_and_reviewers` or `reviewers_only`; internal notes are always reviewer-only. |
| `created_at` | datetime | Required, immutable creation timestamp. |

**Validation**: Only one initial appeal per case. Up to 10 evidence items may be attached to the initial appeal/case in total. Follow-up messages use the shared stream and are subject to standard server-side body validation. Reject initial filing after `appeal_deadline`; continue allowing authorized reads and permitted follow-up on existing cases.

## Appeal Evidence Item

Evidence attached to a submission.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key. |
| `appeal_submission_id` | bigint | Required parent submission. |
| `kind` | enum | `upload`, `external_link`, `community_content`. |
| `upload_id` | bigint, nullable | Existing Upload reference for file evidence. |
| `url` | text, nullable | Validated URL for external links or community references. |
| `snapshot` | jsonb, nullable | Immutable community content fields: author, date, category, and text as submitted; optional captured preview metadata for external URLs. |
| `created_at` | datetime | Required. |

Exactly one source (`upload_id`, external URL, or community URL) is required. Community evidence snapshots do not refresh when the source content changes. Downloads are authorized against the parent case.

## Appeal Event

Append-only event for the case timeline and audit trail.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key. |
| `moderation_appeal_id` | bigint | Required parent case. |
| `event_type` | string | Allow-listed filing, party join, assignment, submission, reviewer action, outcome selection/application, or notification event. |
| `actor_user_id` | bigint, nullable | Staff/member identity for reviewer history; not exposed to parties. |
| `appeal_party_id` | bigint, nullable | Non-account party identity when applicable. |
| `details` | jsonb | Event-specific metadata. Do not put secrets or unrestricted user content here. |
| `created_at` | datetime | Required, immutable event time. |
| `party_visible` | boolean | Controls public-to-parties timeline projection; staff-only events are false. |

Events are append-only. Party serializers omit actor identities and private details; reviewer serializers can include staff identities and relevant review notes.

## Case Access Grant

Short-lived access state for an email-verified participant without an account. The verification challenge and session credential may be held in Redis instead of a relational table.

| Field | Type | Rules |
|---|---|---|
| `case reference` | string | Scope credential to a single appeal. |
| `party id` | bigint | Scope credential to the verified party/email. |
| `credential digest` | string | Never store the bearer credential in plaintext. |
| `expires_at` | datetime | Maximum 30 days after verification. |

Codes are six digits, expire, are rate-limited, compared securely, and consumed on successful verification. Expired or invalid codes do not grant access.

## Register projection

No separate table is required initially. Build a dedicated query/serializer over `ModerationAppeal` with only: reference, decision date, decision type, community rule, appealed boolean, outcome, and elapsed days from filing to decision. Include eligible records with no filed appeal. Keep outcome and elapsed days blank unless the case was decided. Filter by year/outcome. Never select or serialize usernames, account identifiers, content snapshots, emails, reviewer identities, or internal notes.

## State transitions

```text
not_filed --file before deadline--> open
open --reviewer begins review--> under_review
under_review --outcome selected; effect pending--> pending_application
under_review --upheld/effect succeeds--> decided
pending_application --effect succeeds--> decided
pending_application --effect fails--> pending_application (retry; no success notice yet)
```

An appealed case remains readable after its deadline and after the original restriction expires. Outcome application is idempotent. A case with no filed appeal remains `not_filed` for register purposes. An overturned account deletion records the outcome without restoring the account.
