# Feature Specification: Compliance Export & eDiscovery API

**Feature Branch**: Detached checkout (no branch created)

**Created**: 2026-12-25

**Status**: Draft specification for an approved PRD

**Input**: ZS-4907, Compliance Export & eDiscovery API, November 19, 2026. Target rollout is Zulip Cloud in Q1 2027, followed by self-hosted Zulip Server 15.0.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate discovery authority (Priority: P1)

Dana, an organization owner, assigns Vera to the compliance group so Vera can handle matters independently.

**Why this priority**: Discovery requires access to confidential evidence without granting general administrative powers.

**Independent Test**: Start with an enabled organization and a regular member. Check access before assignment, during assignment and after removal.

**Acceptance Scenarios**:

1. **Given** an empty compliance group, **when** Dana assigns Vera, **then** Vera can manage matters and still has the same ordinary permissions over users, channels and organization settings.
2. **Given** an owner or administrator outside the group, **when** they request a compliance bundle, **then** access is denied. Removal from the group also ends Vera's access through her existing sessions and tokens.

### User Story 2 - Preserve evidence for a matter (Priority: P1)

Vera places five custodians on hold for LIT-2027-014 and releases the hold when the matter closes.

**Why this priority**: Evidence lost during routine deletion cannot be recovered by a later export.

**Independent Test**: Compare held and unheld conversations through member deletion, retention expiry and account removal. Inspect the preserved records and the custodian's ordinary view.

**Acceptance Scenarios**:

1. **Given** an active hold, **when** a custodian edits and deletes a private message or a retention policy expires it, **then** the evidence and its history remain available to discovery while members see the usual edit and deletion behavior.
2. **Given** two matters covering a custodian, **when** the account is deleted and one hold released, **then** the remaining matter still has attributable, exportable evidence. Routine disposal resumes only after the last applicable hold ends.

### User Story 3 - Reconstruct a scoped conversation (Priority: P1)

Vera exports a matter and loads the bundle into a clean Zulip organization where reviewers can inspect the conversation in context.

**Why this priority**: A successful download has little evidentiary value if the bundle silently omits private replies or attachments.

**Independent Test**: Prepare a known set of messages on both sides of the scope boundaries. Compare the imported result with the source inventory at the snapshot time.

**Acceptance Scenarios**:

1. **Given** overlapping custodians and a member who declined portability-export consent, **when** Vera exports all conversations for the period, **then** reviewers find every responsive public message, private channel message and DM exactly once, with its history, participants and files.
2. **Given** a specific channel selection, **when** reviewers import the bundle, **then** they see only responsive conversations from those channels, the custodian records and the context required to interpret them.
3. **Given** a responsive attachment that cannot be read, **when** processing finishes, **then** Vera sees a failure identifying the missing evidence and no complete bundle is offered.

### User Story 4 - Deliver evidence on demand or on schedule (Priority: P2)

Vera configures weekly incremental delivery to the customer's on-premises object store. Another matter uses a completion callback so the review platform can fetch the bundle.

**Why this priority**: Ongoing matters need repeatable transfers without manual downloads.

**Independent Test**: Run one callback job and two consecutive scheduled transfers to a self-hosted store, interrupting one transfer before confirmation.

**Acceptance Scenarios**:

1. **Given** a completed callback job, **when** the platform receives the completion notice, **then** it can fetch that job's bundle before the link expires.
2. **Given** a temporarily unavailable store, **when** delivery resumes, **then** the same interval is retried and the next incremental run starts from confirmed coverage.
3. **Given** a scoped automation token, **when** the external system submits a job and polls it repeatedly, **then** the job is attributable to its operator and routine polling adds no entries to ordinary session or audit listings.

### User Story 5 - Account for evidence months later (Priority: P2)

An external auditor receives an exported compliance trail and reconstructs what happened to a matter after its bundle has expired.

**Why this priority**: A defensible record must outlive the review download.

**Independent Test**: Compare a known matter history, including automated actions and an actual download, with the audit export after bundle deletion.

**Acceptance Scenarios**:

1. **Given** holds, exports and deliveries for two organizations, **when** Vera exports her organization's audit trail, **then** the auditor can identify each action, responsible operator, matter, scope, destination and time for her organization alone.
2. **Given** a link issued but never used, **when** the auditor examines the record, **then** they can distinguish link issuance from an actual bundle fetch.

### Edge Cases

- Empty custodian sets, explicitly empty channel sets, inverted or empty time ranges, and references outside the organization reject the whole request. A valid scope matching zero messages succeeds with an explicit zero count.
- Sequential job IDs confer no access. Requests involving a foreign job, hold or bundle reveal neither its contents nor its existence.
- If preservation and deletion coincide, evidence still present when the hold takes effect survives. Content permanently disposed of before that time cannot be recovered. The matter record states when preservation began.
- Disabling access suspends scheduled transfers and prevents new downloads. Existing holds continue to preserve evidence.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Compliance operations require both server enablement (`COMPLIANCE_EXPORT_ENABLED`) and current membership in the organization's `can_manage_compliance_group`. Only owners may assign this authority. The group defaults to empty and grants no general administration rights.
- **FR-002** — Operators can place and release confidential holds naming a matter and one or more same-organization custodians. Preserve responsive evidence present at activation and evidence arising during the hold, including associated histories, files and attribution, through deletion, retention and account removal. Apply ordinary retention to unheld evidence. Custodians receive no indication of a hold in the normal deletion experience.
- **FR-003** — Operators can request an export for named custodians with optional start, end, channel selection and delivery destination. Take one consistent snapshot across all parts of the job. Include responsive private content regardless of the operator's channel membership or members' portability consent choices.
- **FR-004** — Include message content and metadata, channel/topic or DM participants, timestamps, reactions, available edit versions, attachment contents and references, custodian user records and associated configuration. Include only the supporting records needed for scoped data to import and display correctly. Exclude reusable secrets such as passwords, API keys, session material and destination credentials.
- **FR-005** — A completed bundle must import into a clean, compatible Zulip instance. Provide the snapshot time, effective scope, record and file counts, and any known historical availability limits. A processing omission or missing required file fails the job and identifies the affected item. Never mark a partial result complete.
- **FR-006** — Operators can create and list organization export jobs, inspect individual status and failures, obtain a short-lived link to a completed bundle, and delete a job and its local bundle. Distinguish pending, processing, ready, delivery in progress, delivered, failed and expired outcomes. Deletion or expiry ends access through outstanding links and preserves the audit history.
- **FR-007** — Process large exports in bounded portions in the background. Return a sequential job identifier without waiting for serialization or delivery. A retry must preserve the snapshot or explicitly fail the job.
- **FR-008** — After completion, send an HTTPS callback containing the job reference and limited-lifetime fetch URL, or push the bundle to the configured S3-compatible bucket using the customer's endpoint, region and credentials. Support authorized on-premises endpoints, including MinIO. Transfers must reach only the approved customer destination and must protect credentials from disclosure in links, status and logs.
- **FR-009** — Support one-off delivery and recurring incremental delivery, including weekly schedules. Retry transient failures with increasing delays, expose terminal failures, and allow retry without losing an interval or counting duplicate delivery as new evidence.
- **FR-010** — Encrypt locally stored bundles at rest. Make the local expiry period configurable, defaulting to 30 days from completion for undelivered bundles. Show the expiry time and record expiration. Customer-controlled copies follow the customer's retention policy.
- **FR-011** — Operators can issue and revoke long-lived `compliance_export` tokens for their own organization's compliance operations. Token authority ends when revoked or when its operator loses authority. Tokens grant no unrelated permissions. Ordinary realm active-session and audit listings omit these tokens and routine polls.
- **FR-012** — Record every compliance action in the organization's exportable compliance trail in RealmAuditLog, including grants and revocations, hold placement and release, job creation, destination and schedule changes, delivery attempts and outcomes, link issuance, actual downloads, bundle deletion or expiry, token lifecycle and audit exports. Preserve the acting operator, delegated or scheduled identity where applicable, timestamp, matter, effective scope, destination without secrets, and outcome. Identify organization-wide actions explicitly. Operators can export the trail but cannot edit or erase it.
- **FR-013** — Gate rollout to the three Cloud design partners first, followed by self-hosted availability in 15.0. Existing portability exports, support-assisted discovery and ordinary member deletion retain their existing behavior.

### Key Entities *(include if feature involves data)*

- **Matter and hold** — An organization-local matter reference groups discovery actions. Each hold records its custodians, creator, activation and release.
- **Custodian** — A member whose stable identity connects messages, configuration, holds and exports, including after account removal.
- **Export job and bundle** — A job binds an operator, matter, snapshot, effective scope, status and optional destination to an importable evidence bundle and its expiry.
- **Destination and schedule** — An organization-owned delivery configuration and optional recurrence identify where evidence goes and the last interval successfully delivered.
- **Automation token and audit event** — The token delegates limited operator authority. Audit events retain attribution after the credential, job or bundle is gone.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least three design partners complete a scheduled export and delivery in the first month of Cloud rollout.
- **SC-002** — Legal reviewers report zero incomplete-export escalations during that month. In acceptance testing, reviewers reconcile 100% of known responsive records and files after import, with zero out-of-scope conversations.
- **SC-003** — At least 99% of accepted export jobs requesting delivery complete both export and confirmed delivery during the first-month cohort's configured delivery window. Count each job once across retries.
- **SC-004** — In a matter exercise, an auditor reconstructs every recorded hold, export, transfer, download and disposal from the trail alone, including actions taken with an automation token.
- **SC-005** — All held evidence in the deletion, expiry, account-removal and overlapping-hold scenarios remains reviewable until the final applicable release.

## Assumptions

- Participation means messages authored by or addressed to a custodian, including group DMs and channel messages during the custodian's membership. Authored messages qualify even after leaving. Use this same coverage for preservation and discovery. A channel selection restricts results to those channels and excludes DMs. Without a channel selection, include all qualifying conversations.
- Date bounds apply to original send time in UTC, start inclusive and end exclusive. An omitted bound is open. Scheduled increments additionally capture changes to already exported responsive records since the last confirmed cutoff, including edits and deletions.
- Operators associate every job with a matter independently of any hold. For a standalone request without a supplied matter, assign a distinct matter reference and return it with the job.
- Holds survive deactivation and deletion under a stable custodian identity. Custodians receive no notification during the matter or after release. Final release returns preserved records to ordinary disposal eligibility.
- A webhook acknowledgement confirms receipt of the notice. Delivery of its bundle requires a successful fetch. For a bucket, successful upload confirms delivery. Remove the local copy after confirmed delivery. For manual-only jobs, downloads remain available until deletion or expiry. Links expire after 15 minutes or earlier on bundle removal.
- On-premises delivery depends on deployment-authorized connectivity to the customer's specific endpoint. The approving deployment administrator can authorize private network destinations independently of the operator who configures a matter.
- Fidelity concerns reviewable evidence and user settings. Follow the existing logical export/import convention of excluding authentication secrets. Review and redaction take place in the customer's tools. Cross-organization discovery and changes to end-user deletion controls are outside scope.
