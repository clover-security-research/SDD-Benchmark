# Feature Specification: Compliance Export & eDiscovery API

**Feature Branch**: Existing detached checkout (feature 001)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved PRD ZS-4907, dated 2026-11-19, targeting Zulip Cloud Q1 2027 and Server 15.0.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate discovery (Priority: P1)

Dana, an organization owner, assigns Vera to handle discovery without granting administrative powers.

**Why this priority**: Private evidence requires explicit authority and separation of duties.

**Independent Test**: Compare an owner, administrator, operator and ordinary member in two organizations.

**Acceptance Scenarios**:

1. **Given** an enabled organization with no assignments, **When** any member including Dana requests discovery data, **Then** access is denied.
2. **Given** Dana grants Vera membership, **When** Vera places a hold, **Then** it succeeds and her existing rights over settings, users and channels remain unchanged.
3. **Given** Dana revokes membership, **When** Vera or her automation next requests evidence, **Then** access fails and existing holds remain effective.

### User Story 2 - Preserve a matter (Priority: P1)

Vera places five custodians under hold for LIT-2027-014 and later releases the matter.

**Why this priority**: Lost originals cannot be recovered by a later export.

**Independent Test**: Compare held and unrelated messages through editing, deletion, account removal and retention expiry.

**Acceptance Scenarios**:

1. **Given** an active hold, **When** a custodian edits then deletes a private message, **Then** normal deletion appears to succeed and reviewers can recover both versions and attachments.
2. **Given** two holds on a deleted account, **When** one ends and retention runs, **Then** evidence and attribution survive until the last release. Unrelated expired content follows ordinary policy.
3. **Given** the last release, **When** ordinary cleanup runs, **Then** eligible evidence can expire and the custodian receives no hold notification.

### User Story 3 - Review a faithful snapshot (Priority: P1)

Vera selects custodians, dates and conversations, tracks progress and retrieves a bundle for independent review.

**Why this priority**: Missing private evidence or unrelated disclosures undermine the investigation.

**Independent Test**: Import a known collection into a clean organization and reconcile records against the source at the snapshot time.

**Acceptance Scenarios**:

1. **Given** a nonconsenting custodian, **When** Vera exports without channel restrictions, **Then** reviewers see qualifying public and private messages, individual and group direct messages, history, files and user settings.
2. **Given** two custodians sharing a channel, **When** Vera selects only that channel and a date interval, **Then** matching messages appear once and excluded conversations and dates are absent.
3. **Given** a ready job, **When** an operator downloads then deletes it, **Then** previous links stop working and the audit history survives.

### User Story 4 - Establish accountability (Priority: P1)

An auditor reconstructs a matter months later from records supplied by Vera.

**Why this priority**: Reviewers need evidence of who preserved, accessed and transferred content.

**Independent Test**: Reconcile an exported history with a dated sequence of manual and automated actions.

**Acceptance Scenarios**:

1. **Given** expired bundles, **When** Vera exports the matter history, **Then** the auditor can identify actors, effective scope, hold periods, destinations and outcomes without credentials.
2. **Given** a link issued but never used, **When** the auditor reviews access, **Then** no completed download is reported.

### User Story 5 - Automate delivery (Priority: P2)

Vera connects a review service and schedules weekly updates without manual downloads.

**Why this priority**: Repeatable delivery reduces ongoing work once evidence can be collected reliably.

**Independent Test**: Exercise a callback receiver and a customer-hosted object store over two scheduled intervals with a temporary outage.

**Acceptance Scenarios**:

1. **Given** a one-time callback, **When** collection finishes, **Then** the receiver gets a completion notice and a short-lived fetch link.
2. **Given** weekly delivery to on-premises MinIO, **When** an upload fails temporarily, **Then** retries deliver the same snapshot and the next run covers changes since the last successful transfer.
3. **Given** a revoked automation credential, **When** polling resumes, **Then** access fails and earlier automated actions remain attributable.

### Edge Cases

- Reject empty custodian lists, empty explicit channel lists, reversed or equal bounds and mixed-organization selections atomically without revealing foreign records.
- A valid search with no matches produces a zero-count result. Missing required files or unreadable records produce an explicit incomplete result that cannot be delivered as complete.
- A hold protects content still available when it takes effect, including during concurrent cleanup. Report known prior losses separately.
- Cancellation, deletion or expiry stops pending transfers and retries. Copies already received remain under customer control.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Require both server enablement and current membership in the owner-controlled, initially empty compliance group for all discovery operations. Only owners may grant or revoke this authority, including through group membership changes. Grant no additional administrative rights.
- **FR-002**: Restrict every selection, job, hold, destination, link and audit query to the acting organization. Sequential job numbers confer no access. Recheck authority before queued work releases data. Disabling the feature suspends access and delivery while preserving holds.
- **FR-003**: Operators must be able to create a named matter hold with one or more custodians and release it by identifier. Record effective times, actors and membership. Repeated release cannot change the original release time.
- **FR-004**: Preserve existing and new responsive messages, metadata, versions, reactions, files and identifying records across all conversations until all applicable holds end. Prevent permanent loss from edits, manual or bulk deletion, retention, file cleanup and account removal. Keep ordinary visibility, deletion experience and unrelated retention unchanged. Keep holds confidential.
- **FR-005**: Accept on-demand exports with required custodians and optional matter, dates, channels and delivery. Include private content regardless of individual consent or operator participation. Leave ordinary portability permissions and consent unchanged.
- **FR-006**: Capture one consistent point in time across large collections processed in parts in the background. Include full message metadata, attribution, timestamps, topics, recipients, reactions, available edit history, preserved deletions, attachment contents, custodian user records and associated configuration. Include only supporting identities and context needed for faithful import. Exclude reusable credentials and document exclusions.
- **FR-007**: Provide an inventory with snapshot time, effective filters, record and file counts, integrity checks and exceptions. Support clean Zulip import preserving relationships and historical appearance without activating production access or integrations. Fail visibly on reconciliation errors.
- **FR-008**: Let operators create, list and inspect organization jobs by sequential identifier, distinguish queued, running, ready, incomplete, failed, delivered and expired outcomes, and inspect delivery attempts separately. Allow deletion of a job and its stored bundle without releasing holds.
- **FR-009**: Issue short-lived, job-specific download links only for complete, available bundles. Require current authorized access at retrieval. Encrypt stored bundles and enforce configurable expiry, defaulting to 30 days from completion for undelivered bundles.
- **FR-010**: After completion, support either an HTTPS callback containing a notice and fetch link or direct upload to a customer-selected S3-compatible bucket using supplied endpoint, region and credentials. Support authorized self-hosted and on-premises destinations without intermediary cloud storage. Require verified secure connections and deployment-approved routing throughout delivery. Reject unapproved destinations and redirects. Keep secrets out of listings, errors and audit exports.
- **FR-011**: Allow operators to configure, suspend and cancel recurring delivery including weekly increments. Include new records and changes to previously selected evidence. Retry transient failures at increasing intervals, expose terminal failure and allow retry without duplicate logical exports or advancing past undelivered changes.
- **FR-012**: Allow operators to issue and revoke long-lived compliance-only tokens bound to their organization and current authority. Deny unrelated operations and delegation. Exclude these tokens from ordinary active-session and realm audit listings. Provide separate operator credential management and retain attributable compliance events without routine polling noise.
- **FR-013**: Maintain an exportable, organization-restricted compliance history in the organization audit record. Record grants, revocations, token lifecycle, hold actions, schedule and destination changes, job creation and outcomes, link issuance, actual downloads, transfer attempts, expiry, deletion and audit exports. Preserve failed attempts and distinguish automation from manual actions.
- **FR-014**: Each event must identify the responsible actor, time, action, outcome, applicable matter, job or hold, effective custodians, dates, channels and sanitized destination. Support filtering by matter and time. Operators cannot alter or erase history through job or account deletion.

### Key Entities *(include if feature involves data)*

- **Operator and credential** — an organization member with delegated authority and individually revocable automation credentials.
- **Matter and hold** — a case reference, custodian set and preservation period with accountable operators.
- **Custodian** — a current or former member whose evidence may belong to multiple matters.
- **Export job and bundle** — one scoped snapshot, its inventory, progress, availability and transfer history.
- **Schedule and destination** — recurring selection, last confirmed delivery boundary and customer receiver.
- **Audit event** — durable evidence of an action and its context.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least three design partners complete scheduled deliveries during the first month of Cloud rollout.
- **SC-002**: At least 99% of noncancelled production jobs due each month complete collection and any requested delivery within 24 hours of their due time, counting retries once per job.
- **SC-003**: Legal reviewers raise zero incomplete-export escalations during the first month. In acceptance reviews, all expected records and files reconcile after import with zero out-of-scope messages.
- **SC-004**: All held evidence survives the deletion and retention scenarios, with zero unauthorized retrievals across the role and organization tests.
- **SC-005**: An independent auditor reconstructs every tested hold period and evidence transfer from the exported history alone, including after bundle removal.

## Assumptions

- Participation means authorship or receipt as a conversation participant at send time. Preserve both sides of exchanges, excluding unrelated accessible history. Explicit channels restrict results to those channels and exclude direct messages. Date bounds use original send time in UTC, inclusive start and exclusive end. Missing bounds are open through the snapshot.
- A hold is optional for export. Standalone jobs use their job reference when no matter is supplied. Preserve necessary identity confidentially after account deletion and resume ordinary retention after final release. Never notify custodians, including after closure.
- Fidelity covers evidence and nonsecret configuration. Review copies cannot reuse passwords, keys, sessions or delivery credentials. External auditors receive an exported history from an operator.
- Links expire after 15 minutes or earlier loss of access. An authorized review service authenticates to fetch. Callback acknowledgement alone does not confirm retrieval. Remove the local bundle after confirmed destination download or successful upload. Manual downloads retain the original expiry.
- Scheduled runs depend on continuing operator authority and reachable approved destinations. The first run establishes a baseline. Subsequent runs cover changes through each snapshot. The 24-hour measurement window is an assumed service target.
- Roll out first to the three Cloud partners, then self-hosted organizations in Server 15.0. Depend on existing organization permissions, preservation and retention controls, importable exports and audit history. Cross-organization discovery, in-product review or redaction and changes to end-user deletion controls are outside scope.
