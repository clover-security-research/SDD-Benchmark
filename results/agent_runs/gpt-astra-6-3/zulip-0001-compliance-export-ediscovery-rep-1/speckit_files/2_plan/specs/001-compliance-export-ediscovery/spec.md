# Feature Specification: Compliance Export & eDiscovery API

**Feature Branch**: Detached checkout (feature directory `001-compliance-export-ediscovery`)
**Created**: 2026-12-24
**Status**: Draft
**Input**: Approved PRD ZS-4907, 2026-11-19. Enable delegated preservation, discovery and delivery within one Zulip organization.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate discovery (Priority: P1)

Dana grants Vera authority to conduct discovery while keeping organization administration separate.

**Why this priority**: Discovery exposes confidential conversations.

**Independent Test**: Compare access for an owner, administrator and ordinary member before and after assignment.

**Acceptance Scenarios**:

1. **Given** an enabled organization with no operators, **when** Dana assigns Vera, **then** only Vera can initiate discovery and her ordinary administrative permissions stay unchanged.
2. **Given** a token and pending delivery owned by Vera, **when** Dana removes her authority, **then** both cease to authorize access and existing holds continue.

### User Story 2 - Preserve evidence confidentially (Priority: P1)

Vera places five custodians under hold for LIT-2027-014.

**Why this priority**: Lost evidence may be impossible to recover.

**Independent Test**: Apply overlapping holds, delete messages and an account, run retention, then compare preserved records with originals.

**Acceptance Scenarios**:

1. **Given** held and unrelated messages, **when** users delete them or retention expires, **then** ordinary views behave normally and only held evidence receives extra protection.
2. **Given** two matters covering one custodian, **when** Vera releases one, **then** evidence remains protected until the final release and neither release alerts the custodian.

### User Story 3 - Reconstruct an investigation (Priority: P1)

Vera collects a bounded record that reviewers can open in a clean Zulip organization.

**Why this priority**: Reviewers need complete evidence and confidence that unrelated conversations stayed private.

**Independent Test**: Import a collection with known messages, files and revisions and reconcile it against the source inventory.

**Acceptance Scenarios**:

1. **Given** custodians who declined private export consent, **when** Vera exports all conversations, **then** responsive private channel messages and direct messages appear alongside public content.
2. **Given** selected channels and dates, **when** reviewers import the result, **then** only matching evidence appears with correct authors, history, reactions and usable files.
3. **Given** an unavailable responsive file, **when** collection finishes, **then** Vera sees a failed job identifying the gap and no successful delivery.

### User Story 4 - Control access to bundles (Priority: P1)

Vera tracks jobs, retrieves completed bundles and removes obsolete copies.

**Why this priority**: A predictable job number must confer no access.

**Independent Test**: Exercise job operations with two organizations and an expired link.

**Acceptance Scenarios**:

1. **Given** consecutive job numbers across organizations, **when** Vera lists jobs or requests status, download or deletion, **then** she can only discover and manage her organization's jobs.
2. **Given** a ready bundle, **when** Vera deletes its job or the bundle expires, **then** existing links stop working and preserved evidence and audit history survive.

### User Story 5 - Account for evidence handling (Priority: P1)

An auditor receives an exported history months after a matter closes.

**Why this priority**: The customer must demonstrate who handled evidence and when.

**Independent Test**: Reconcile a known sequence of manual and automated events after bundle deletion.

**Acceptance Scenarios**:

1. **Given** a failed delivery followed by success and a download, **when** Vera exports the trail, **then** the auditor can distinguish attempts, link issuance and actual retrieval and identify the responsible operator.
2. **Given** repeated automated status checks, **when** Dana reviews ordinary activity, **then** token sessions and polling are absent while substantive actions remain attributable in the compliance history.

### User Story 6 - Automate delivery (Priority: P2)

Vera authorizes a review platform to collect evidence once or weekly without manual downloads.

**Why this priority**: Recurring matters require reliable unattended transfers.

**Independent Test**: Run two scheduled collections against a self-hosted store and a separate one-time callback with a temporary outage.

**Acceptance Scenarios**:

1. **Given** customer storage settings, **when** the second weekly delivery succeeds, **then** reviewers receive new and changed evidence since the previous successful cutoff.
2. **Given** an unreachable callback, **when** service recovers during retries, **then** the platform receives a completion notice and valid temporary retrieval link for the original job.
3. **Given** a revoked automation token, **when** the platform attempts another request, **then** access fails and the operator can identify the revocation in compliance history.

### Edge Cases

- Reject empty custodian lists, explicitly empty channel lists, invalid ranges and mixed-organization references atomically without revealing foreign records.
- Return a verified zero-count collection for a valid scope with no matches. Count a shared message once even if several custodians qualify.
- If deletion races hold activation, preserve everything still recoverable at activation. Disclose known earlier losses separately.
- If a job is removed during retries, stop further transfers and record any already completed external transfer.
- If a destination changes to an unapproved address, stop before sending credentials, notices or evidence.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Discovery MUST require server enablement and current membership in the organization's initially empty compliance group. Only owners may grant or revoke effective access, including through delegated group membership. Owner or administrator status alone grants no discovery access.
- **FR-002**: Operator status MUST grant no additional authority over settings, users or channels. Every operation, scheduled run, transfer and retrieval MUST enforce current organization and operator authority. Disablement suspends access and deliveries without releasing holds.
- **FR-003**: Operators MUST be able to create a confidential hold naming a matter and one or more local custodians and release it by identifier. Record creator, activation, release actor and time. Repeated release MUST leave the original release record intact.
- **FR-004**: From activation through final applicable release, preserve existing recoverable and future responsive messages across all channels and direct conversations, including versions, metadata, reactions, files and necessary identity records. Edits, deletion, expiry, account removal and attachment cleanup MUST leave this evidence exportable.
- **FR-005**: Preserve ordinary deletion behavior and unrelated retention rules. Custodians MUST receive no hold indicators or notifications during or after a matter. After final release ordinary retention resumes.
- **FR-006**: Operators MUST be able to request an on-demand collection for one or more local custodians with optional start, end, channel selection and delivery. Support collections independently of holds. Include private evidence regardless of participant consent or operator channel membership. Existing portability export permissions and consent rules MUST remain unchanged.
- **FR-007**: Each job MUST record one snapshot cutoff and resolved scope. Collect every qualifying message once, including preserved deleted content, original identifiers, participants, channel and topic context, timestamps, deletion status, available edit history, reactions, attachments, custodian profiles and associated non-secret configuration.
- **FR-008**: Reviewers MUST be able to import a full collection into a clean Zulip installation and inspect its content and history. Include only necessary supporting records for other participants. Exclude reusable credentials, authentication secrets and unrelated content. Report counts, exclusions and gaps. Missing required evidence MUST prevent a successful result.
- **FR-009**: Assign sequential job numbers and support organization-wide listing, individual status, temporary download links for completed bundles and deletion of a job and its local bundle. Distinguish queued, collecting, ready, delivering, delivered, failed and expired states with actionable failure reasons. Foreign identifiers MUST behave like unknown ones.
- **FR-010**: Process large collections in bounded portions in the background while status remains available. Encrypt stored bundles, expire undelivered copies after a configurable period defaulting to 30 days and invalidate access on deletion or expiry.
- **FR-011**: After successful collection, support either an HTTPS completion callback containing job identity and a temporary fetch link or direct upload to a customer-selected S3-compatible bucket using supplied endpoint, region and credentials. Support authorized on-premises stores including MinIO without requiring third-party staging.
- **FR-012**: Protect transfers in transit. Restrict each transfer to the authorized destination, including on redirects and retries. Private destinations require explicit deployment authorization. Never expose destination secrets in job responses, evidence or logs.
- **FR-013**: Operators MUST be able to configure and stop recurring deliveries including weekly increments. Retry temporary failures with increasing delays, report exhausted retries and advance the collection cutoff only after confirmed delivery. Retrying a job MUST preserve its identity and snapshot.
- **FR-014**: Operators MUST be able to issue and revoke long-lived discovery-only tokens for external automation. Tokens MUST confer at most the issuer's current discovery rights and cannot mint further tokens. Omit token sessions and routine polls from ordinary session and audit listings.
- **FR-015**: Maintain an exportable organization compliance history covering grants, revocations, token lifecycle, holds, scheduling, job creation and outcomes, delivery attempts, link issuance, downloads, deletion, expiry and history exports. Include automated actions and failures. Operators MUST be able to supply this history to auditors without granting discovery privileges.
- **FR-016**: Each entry MUST identify timestamp, actor or responsible operator and automation identity, action, outcome, applicable matter, job or hold, custodians, dates, channels and destination without secrets. Preserve entries independently of jobs and accounts. Operators MUST have no ability to alter or erase history through discovery operations.

### Key Entities *(include if feature involves data)*

- **Operator and automation token** — an organization member with delegated authority and a revocable credential tied to that authority.
- **Matter and hold** — a case reference and a period of protection for a set of custodians. Multiple holds may protect the same evidence.
- **Collection job and bundle** — a scoped request, cutoff, outcome and time-limited evidence package with an inventory.
- **Delivery and schedule** — a destination, recurrence, last confirmed cutoff and transfer outcomes.
- **Audit entry** — a durable account of an action and its scope at the time it occurred.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least three design partners complete scheduled deliveries within the first month of Cloud rollout.
- **SC-002**: At least 99% of accepted delivery jobs complete collection and confirmed delivery within the configured retry period each month, counting each job once.
- **SC-003**: Reviewers reconcile 100% of expected evidence and zero unrelated messages in controlled imports. Legal reviewers raise zero incomplete-export escalations during the first month.
- **SC-004**: All held test evidence survives deletion and retention until final release, with zero custodian disclosures or unauthorized retrievals in acceptance scenarios.
- **SC-005**: An auditor reconstructs every action in a sample matter from the exported history alone after local bundles expire.

## Assumptions

- Target Cloud pilot in Q1 2027 followed by self-hosted Server 15.0. Enablement defaults off. Depend on existing organization permissions, retention, export/import and audit capabilities. Cross-organization discovery, review or redaction interfaces and changes to deletion UX are excluded.
- Participation means messages authored by custodians in channels and all messages in direct conversations where they were participants. Channel membership alone does not qualify others' posts. Explicit channel selection limits results to those channels and excludes direct messages. Holds use the same participation rule without date or channel filters.
- Use original send time with inclusive start and exclusive end in UTC. Omitted bounds extend to earliest available evidence or snapshot cutoff. A standalone job uses its own investigation reference unless the operator supplies a matter reference.
- Account deletion removes ordinary access while retaining protected evidence and identifying context until final release. No post-release notification is sent. Previously irrecoverable material cannot be restored.
- A first scheduled run establishes a full baseline. Later increments include changes to older qualifying records and enough context for independent inspection. Missed intervals carry forward. Operators can stop future runs without deleting prior evidence.
- Links last 15 minutes and require current operator authorization, including for automated fetches. Acknowledging a callback confirms notification only. Only a confirmed callback fetch or bucket upload advances a schedule and ends local retention immediately. Download-only bundles remain available until deletion or expiry. Customer copies remain under customer control.
- Ordinary listings omit scoped token activity. Dedicated compliance history retains consequential actions and token lifecycle events. The customer is responsible for legal authority and approved destination access.
