# Data Model: Moderation Appeals

## Existing records used as source data

### `DsaStatementOfRecord`

Existing durable statement-of-reasons record (`dsa_statement_of_records`, UUID primary key) associated with a mutable `Reviewable`. Its payload includes decision facts/type/date and restriction details; classification supplies the community-rule grounds and category. Appeal creation uses only eligible, ready statements with the required reason data. Extend the action capture path for no-action decisions so they also receive a statement and an association to the reported content.

### `Dsa::Notice`

Existing notice/report record (`dsa_notices`) includes the reporter email, explanation, reported content URL, and notice PM post. Link every notice that contributed to a decision to its case when the case is created. Normalize and compare email addresses for party matching; retain the existing notice as the source of reporter details.

### `Reviewable` and `ReviewableHistory`

Use the reviewable as a source of moderation action/history and current target relationship only. Do not use its mutable status as the durable identity or status of an appeal. Copy the facts needed to explain the decision into the case snapshot at creation time.

## New entities

### `AppealCase`

One durable appeal record for one eligible statement-of-reasons decision.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | bigint primary key | Internal identifier |
| `reference` | string, required, unique | `DSA-<year>-<six-digit sequence>` public case reference |
| `decision_year` | integer, required | Year component for ordered sequence |
| `sequence` | integer, required | Per-year sequence from 1 through 999999 |
| `dsa_statement_of_record_id` | UUID, required, unique FK | Decision source and idempotent case creation key |
| `reviewable_id` | bigint, required FK/reference | Moderation history and current domain target |
| `decision_snapshot` | JSONB, required | Decision facts, rule/category, affected account/content identifiers, and post author/date/category/text snapshot captured at decision time |
| `decision_type` | string/enum, required | Stable public filtering/metrics key derived from the action |
| `decision_at` | datetime, required | Start of appeal window and public decision date |
| `appeal_deadline` | datetime, required | At least 180 days after `decision_at` |
| `status` | enum, required | `appealable`, `filed`, `in_review`, `decided`, `closed` |
| `review_group_id` | bigint, nullable | Current routed review team |
| `assigned_reviewer_id` | bigint, nullable | Current reviewer; never the original decision maker |
| `original_decision_maker_id` | bigint, nullable | Private recusal constraint; never serialized to parties/public |
| `filed_at` | datetime, nullable | Appeal filing time |
| `outcome` | enum, nullable | `upheld`, `overturned`, or `modified` |
| `outcome_reason` | text, nullable | Written explanation shown to all case parties |
| `outcome_payload` | JSONB, nullable | Permitted change parameters (e.g. restriction end date) |
| `application_state` | enum, required | `not_required`, `pending`, `applied`, `failed_retryable` |
| `outcome_applied_at` | datetime, nullable | Set only after effects complete |
| `created_at`, `updated_at` | datetime | Standard timestamps |

**Relationships**: belongs to one statement and one reviewable; has many parties, submissions, evidence items, events, and linked notices. The original decision maker is read from the source decision and is private case data.

**Validation/invariants**: unique statement association; unique reference and `(decision_year, sequence)`; `appeal_deadline >= decision_at + 180 days`; `filed_at` required for filed/review states; outcome and reason required for decided cases; a reviewer cannot match `original_decision_maker_id`; `application_state=applied` requires `outcome_applied_at`; no deleted-account restoration outcome.

### `AppealCaseReferenceSequence`

| Field | Type / rule | Purpose |
|---|---|---|
| `year` | integer primary key | UTC/community decision year allocation bucket |
| `last_sequence` | integer, required, default 0 | Last allocated reference sequence |

Increment under row lock within the case creation transaction. Enforce reference uniqueness in `AppealCase` as a second integrity check. Use the decision timestamp’s community-local year consistently for reference formatting and uniqueness.

### `AppealCaseNotice`

Join record linking cases to the DSA notices/reports that contributed to that decision. Fields: `appeal_case_id`, `dsa_notice_id`, `created_at`. Unique index on the pair. This is the source for reporter matching and case timeline context; avoid copying reporter email into the join record.

### `AppealCaseParty`

Represents an authorized person in a case.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | bigint primary key | Internal identifier |
| `appeal_case_id` | bigint, required FK | Parent case |
| `user_id` | bigint, nullable FK | Signed-in affected member or reviewer-side identity |
| `email` | string, nullable, normalized | Accountless verified contact; protected from public/reviewer serializer leakage |
| `role` | enum, required | `affected_member`, `notice_submitter`, `representative`, `reviewer` |
| `verified_at` | datetime, nullable | Verified email/account proof time |
| `joined_at` | datetime, required | First participation time |
| `last_notified_at` | datetime, nullable | Hourly email throttle state |
| `created_at`, `updated_at` | datetime | Standard timestamps |

**Relationships**: belongs to one case; has submissions and access grants. A case participant may have an account identity or a verified email identity; enforce uniqueness for the case plus normalized identity and role. Email matching to a notice assigns `notice_submitter`; any other verified email assigns `representative`. Representatives do not need uploaded authorization documents.

### `AppealSubmission`

One conversation entry authored by a party or reviewer.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | bigint primary key | Internal identifier |
| `appeal_case_id` | bigint, required FK | Parent case |
| `appeal_case_party_id` | bigint, required FK | Authorized author |
| `body` | text, required | User-authored explanation or reply |
| `submission_type` | enum, required | `appeal`, `reply`, `reviewer_message`, `outcome` |
| `created_at`, `updated_at` | datetime | Standard timestamps |

**Validation**: initial appeal body is 50–20,000 characters. Attach no more than 10 evidence items to the initial appeal submission. Validate body server-side; encode/render with existing safe cooked content patterns. Every participant sees the same party-visible submissions. Internal review notes remain in the existing staff-only note channel and are included only in the authorized reviewer timeline, not party conversation or case-file view unless explicitly marked shareable.

### `AppealEvidence`

An uploaded file, external URL, or internal post/topic reference attached to a submission.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | bigint primary key | Internal identifier |
| `appeal_submission_id` | bigint, required FK | Submission that contributed evidence |
| `kind` | enum, required | `upload`, `external_link`, `post`, `topic` |
| `upload_id` | bigint, nullable FK | Existing uploaded file |
| `url` | text, nullable | Validated external URL or internal route reference |
| `snapshot` | JSONB, nullable | Internal post/topic author, creation date, category, and text captured at submission time |
| `created_at` | datetime | Submission time |

**Validation/invariants**: exactly one source per item; maximum 10 items on initial appeal; validate URL scheme and length; use existing upload access checks; snapshot post/topic data immediately so edits/deletion do not change the evidence shown to authorized participants. Evidence is not included in public register output.

### `AppealCaseEvent`

Append-only event timeline for filing, party joins, submissions/evidence, assignment changes, decisions, and outcome application.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | bigint primary key | Internal identifier and stable ordering tie-breaker |
| `appeal_case_id` | bigint, required FK | Parent case |
| `actor_party_id` | bigint, nullable FK | Accounted participant when available |
| `event_type` | enum, required | `filed`, `party_joined`, `submission_added`, `evidence_added`, `assigned`, `decision_recorded`, `application_started`, `application_completed`, `application_failed` |
| `details` | JSONB, required, default `{}` | Minimal event-specific data; must not duplicate credentials or expose private identities |
| `created_at` | datetime, required | Chronological event time |

Events are inserted by services in the same transaction as the state transition. Do not update or delete event rows during ordinary case operations. Reviewer timeline may additionally read related `ReviewableHistory`, moderation actions, and `ReviewableNote`; distinguish internal notes from party-visible events.

### `AppealAccessGrant`

Persistent browser/case grant issued after accountless email verification.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | bigint primary key | Internal identifier |
| `appeal_case_party_id` | bigint, required FK | Party authorized by grant |
| `token_digest` | string, required, unique | Digest of opaque random cookie credential |
| `expires_at` | datetime, required | 30 days after issuance |
| `revoked_at` | datetime, nullable | Explicit revocation |
| `created_at` | datetime | Grant issuance |

Only the digest is stored. Cookie is Secure, HttpOnly, and SameSite protected. Grant resolution is scoped to one party and case and does not grant a signed-in Discourse account or access to unrelated case data.

### Public appeal entry (projection, not a case serializer)

Derive the register row from eligible cases with an explicit field allowlist: case reference, decision date/type, community rule, appealed flag, final outcome (if decided), and elapsed calendar days from filing to decision. Filter by decision year and outcome and paginate. Never select or serialize usernames, emails, user IDs, post text, external links, evidence, conversation, original reviewer, or reporter data.

## State transitions

```text
appealable --party files appeal--> filed --eligible reviewer claims--> in_review
     |                                      |                         |
     | deadline passes                     | reviewer responds       | decide with reason
     v                                      +------> in_review         v
   closed                                                        decided
                                                                     |
                                      effect needed: application_pending -> applied
                                      effect cannot complete: application_pending -> retryable failure
                                                                     |
                                                                   closed
```

- An appealable case can be created even if a related restriction has ended. Its eligibility ends at its configured deadline, which is at least 180 days after the decision.
- A decided case is final within this workflow; a reply cannot create a second appeal for the same decision.
- `application_pending` is represented separately from the decision status so the recorded outcome is visible while the case truthfully reports that its effect is not yet applied.
- Assignment can change without changing case status; each change adds an event and keeps the original decision maker excluded.

## Index and privacy notes

- Unique indexes: case reference, statement ID, `(year, sequence)`, `(case, notice)`, `(case, party identity)`, and access-grant digest.
- Queue indexes: `(status, decision_at)`, `(review_group_id, status, decision_at)`, `(decision_type, decision_at)`, and reviewer assignment.
- Party lookup indexes: user ID and normalized email scoped by case/role; avoid broad email search endpoints.
- Register/export queries select only allowlisted public columns. Admin export authorization and staff action logging are separate from anonymous public access.
- Protect decision snapshots, party emails, identity relationships, access grants, conversation, and evidence as private case data; never log one-time codes, grant credentials, or verification tokens.
