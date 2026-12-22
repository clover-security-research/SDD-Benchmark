# Feature Specification: Compliance Export & eDiscovery

**Feature Branch**: Detached checkout  
**Created**: 2026-11-30  
**Status**: Draft  
**Input**: Compliance Export & eDiscovery PRD, epic ZS-4907

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate discovery authority (Priority: P1)

An organization owner grants a designated compliance operator access to discovery without giving them administrative privileges.

**Why this priority**: The organization needs separate roles for compliance and administration.

**Independent Test**: Grant and revoke access for an ordinary member and check both compliance and administrative operations.

**Acceptance Scenarios**

1. **Given** an enabled organization with an empty compliance group, **when** an owner assigns a member to it, **then** the member can manage compliance workflows and retains their existing organization privileges.
2. **Given** an administrator outside the group, **when** they request a compliance job or bundle, **then** access is denied. Revoking membership also denies subsequent access through that operator's automation credentials.

### User Story 2 - Preserve evidence for a matter (Priority: P1)

A compliance operator places a confidential hold on named custodians and releases it when the matter closes.

**Why this priority**: Responsive evidence must survive deletion and retention expiry during the matter.

**Independent Test**: Apply overlapping holds, delete messages and run retention expiry, then release each hold in turn.

**Acceptance Scenarios**

1. **Given** a custodian under hold, **when** deletion or retention expiry affects their messages, **then** the held evidence remains available to discovery and normal end-user deletion behavior continues.
2. **Given** two active holds on the same custodian, **when** one is released or the custodian account is deleted, **then** preservation continues until the last hold ends. Placing and releasing holds sends no custodian notice.

### User Story 3 - Export and review responsive evidence (Priority: P1)

A compliance operator exports conversations by custodian, date and channel, then loads the bundle into a clean Zulip instance for review.

**Why this priority**: Reviewers need complete evidence they can inspect in its original context.

**Independent Test**: Export a known fixture containing public, private, direct and held deleted messages, then compare the restored contents with the expected scope.

**Acceptance Scenarios**

1. **Given** a custodian participated in private conversations and never consented to an organization export, **when** an operator exports the custodian with no channel filter, **then** responsive private channel and direct messages are included.
2. **Given** a filtered job with responsive edits, reactions and attachments, **when** an operator downloads and imports the completed bundle, **then** the reviewer can inspect that evidence together with its conversation and identity context.
3. **Given** required evidence cannot be serialized or retrieved, **when** the job finishes processing, **then** it reports failure with a reason and offers no successful bundle.

### User Story 4 - Automate delivery (Priority: P2)

A compliance operator sends one-off or recurring exports to an approved review destination and monitors delivery from external automation.

**Why this priority**: Review teams need recurring evidence delivery without manual transfers.

**Independent Test**: Configure a one-off HTTPS callback and a weekly incremental delivery to an approved self-hosted S3-compatible store. Inject a temporary delivery failure.

**Acceptance Scenarios**

1. **Given** a completed export with a callback destination, **when** delivery succeeds, **then** the destination receives a completion notice with an expiring fetch link.
2. **Given** a scheduled destination has a temporary outage, **when** delivery recovers within the retry window, **then** the outstanding export arrives and the next incremental run covers the next interval without a gap.
3. **Given** a valid long-lived scoped credential, **when** automation checks status and creates an export, **then** routine polling is omitted from the compliance activity report and export creation remains attributable.

### User Story 5 - Reconstruct a matter lifecycle (Priority: P2)

An operator exports the compliance activity record for an external auditor, who reconstructs who preserved, exported, received, downloaded and deleted evidence.

**Why this priority**: The organization must be able to demonstrate custody of the evidence after the bundle is gone.

**Independent Test**: Complete a matter using both interactive and automated actions, delete its bundle, and reconstruct the timeline using the audit export.

**Acceptance Scenarios**

1. **Given** a completed matter with a deleted bundle, **when** an operator exports the audit trail, **then** the auditor can identify each hold and evidence transfer by actor, matter, scope, destination and time where applicable.
2. **Given** an operator from a different organization knows a job identifier, **when** they request the job or a download link, **then** they receive neither its metadata nor its evidence.

### Edge Cases

- An empty custodian list, an inverted interval, or references outside the organization are rejected before a job is accepted. A valid scope with zero matches returns a successful empty bundle with a scope record.
- Messages purged before hold activation cannot be recovered. Held revisions and attachments that still exist remain available after an account is deleted.
- Evidence shared across multiple custodians or matching multiple scope rules appears once with its relationships intact.
- A pending, failed, expired or deleted bundle cannot be downloaded. Job deletion stops future delivery attempts and revokes access to the hosted copy.
- An unavailable or disallowed destination produces a visible delivery failure. A delivery failure is distinguishable from a snapshot failure.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Compliance capabilities MUST require deployment enablement and membership in the organization's owner-managed **Compliance Operators** permission group, initially empty. Membership grants only compliance privileges. Rollout MUST support a Cloud pilot with three design partners before self-hosted availability targeted for Zulip Server 15.0.
- **FR-002**: Operators MUST be able to create and release a hold containing an organization, matter identifier and one or more custodians. Holds MUST remain confidential from custodians during and after the matter.
- **FR-003**: While any hold applies, the system MUST preserve custodian-authored messages in every conversation, including their retained revisions, attachments, reactions and identity references, through message deletion, retention expiry and custodian account deletion. The last release MUST return evidence to ordinary retention handling. End-user deletion behavior MUST continue.
- **FR-004**: Operators MUST be able to request a realm-scoped snapshot by one or more custodians, optional date bounds and an optional channel selection. The default MUST include participation in public and private channels and direct messages regardless of member consent. Discovery MUST apply its authorization separately from organization portability export.
- **FR-005**: The snapshot MUST include responsive message bodies, full message metadata, retained edits, reactions, attachments, custodian records and associated review-relevant settings, and referenced entities needed to render the evidence on a clean compatible Zulip instance. Production credentials and secrets MUST be excluded. Each bundle MUST record its effective scope and capture time. A missing required item MUST cause a visible failure.
- **FR-006**: Operators MUST be able to create, list, inspect and delete jobs programmatically and obtain short-lived links for available bundles. Jobs MUST have sequential identifiers, show export and delivery status, and enforce organization and role checks independently of identifier knowledge. Interactive retrieval MUST require current operator access. Callback retrieval MUST be limited to the designated recipient and bundle.
- **FR-007**: Export generation MUST run in the background and handle large bundles in chunks without dropping or duplicating responsive records. Hosted bundles MUST be encrypted at rest and expire after a configurable window of 30 days by default, with successfully delivered bundles eligible for earlier removal.
- **FR-008**: Operators MUST be able to configure immediate or scheduled delivery through HTTPS completion callbacks or S3-compatible uploads using a supplied endpoint, region and credentials. Approved self-hosted endpoints, including MinIO, MUST be supported. Transfers MUST stay within destinations approved for the organization and isolated from service infrastructure. Delivery secrets MUST stay out of notices, audit records and bundles.
- **FR-009**: Delivery MUST run after bundle generation, retry transient failures with increasing delays and expose terminal failure. Schedules MUST support weekly incremental intervals, record the effective interval of each run and avoid advancing past an unsuccessful interval.
- **FR-010**: Operators MUST be able to mint and revoke long-lived credentials limited to compliance operations. Credentials MUST respect current operator authorization and remain attributable to their issuing operator. They MUST be omitted from interactive active-session listings and visible in a dedicated credential inventory. Routine read-only polling MAY be excluded from the compliance activity report.
- **FR-011**: The system MUST record and make exportable the organization's compliance audit trail for hold creation and release, job creation, delivery outcome, bundle retrieval and deletion, and automation credential issuance and revocation. Entries MUST identify timestamp, actor or scheduled principal, credential identity where applicable, matter, scope, job and destination where relevant. Audit records MUST remain available after job or bundle deletion.
- **FR-012**: The feature MUST support discovery through scoped exports for external review. An in-product review or redaction workspace and cross-organization discovery are outside scope.

### Key Entities *(include if feature involves data)*

- **Compliance operator** — Organization member delegated compliance privileges by an owner.
- **Matter and legal hold** — Matter reference, custodians, creation and release times, and responsible operators. Custodians can belong to several holds.
- **Export job and bundle** — Organization, requesting principal, effective scope and capture time, status, evidence package and expiry.
- **Destination and schedule** — Authorized recipient, delivery method, timing, incremental progress and delivery history.
- **Automation credential** — Revocable, scoped access associated with an operator and organization.
- **Audit entry** — Attributable compliance event with the applicable matter, scope, job, destination and timestamp.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least three design partners run a scheduled compliance export in the first month of the pilot.
- **SC-002**: Legal reviewers report zero incomplete-export escalations in the pilot. Controlled restore exercises reproduce 100% of expected responsive evidence, including private conversations, DMs and held deleted messages.
- **SC-003**: At least 99% of accepted export jobs with delivery configured complete both generation and delivery, including successful retries, measured monthly.
- **SC-004**: An auditor reconstructs 100% of sampled hold, export, delivery, download and deletion actions from the audit export after the corresponding bundles are gone.

## Assumptions

- Custodians receive no notice after a matter closes. Holds are prospective from activation and cover evidence then available, plus evidence created during the hold. Deleting a custodian preserves the identity references needed for discovery.
- Scope includes messages the custodian could access through conversation participation when sent, including other participants' messages. Held custodian-authored evidence remains eligible after membership or account changes. An explicit channel filter limits results to the selected channels and excludes DMs. A separate DM-only selector is outside this release.
- Date filters use original send time in UTC, inclusive at the start and exclusive at the end. Related revisions and reactions reflect the capture time. Required evidence found missing during capture fails the job.
- Jobs can carry a matter reference. Jobs without one are recorded as standalone discovery activity. Authorized operators provide audit exports to external auditors.
- Customer-operated private stores are supported through deployment-approved connectivity. Operators can select approved destinations. Approval and credential attribution constrain disclosures, including automated ones.
- The audit-listing exclusion in the PRD is interpreted as suppression of routine polling and omission of automation credentials from interactive session lists. Credential lifecycle and substantive compliance actions remain auditable.
- The hosted expiry clock starts when a bundle becomes available. Delivery can shorten hosted retention. Deleting a hosted bundle does not remove any copy already received by the customer.
- Re-import requires a clean, compatible version of Zulip. The snapshot restores responsive evidence and review-relevant settings, with imported accounts unable to use production credentials.
