# Feature Specification: Compliance Export & eDiscovery API

**Feature Branch**: Unassigned (detached checkout)  
**Created**: 2026-11-27  
**Status**: Draft  
**Input**: Approved Compliance Export & eDiscovery API PRD, epic ZS-4907.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate compliance access (Priority: P1)

An organization owner delegates discovery to a compliance operator without granting administrative powers.

**Why this priority** — Regulated customers require separation of duties.

**Independent Test** — Enable the feature, assign the permission to an ordinary member, and exercise compliance and administrative actions as that member.

**Acceptance Scenarios**

1. **Given** a new organization with compliance enabled, **when** an owner assigns the compliance permission to a member, **then** that member can perform compliance actions and their existing administration permissions are unchanged.
2. **Given** an owner without the permission, a removed operator, or a disabled feature, **when** any of them requests a compliance action, **then** access is denied. A valid job identifier from another organization also grants no access.

### User Story 2 - Preserve evidence for a matter (Priority: P1)

A compliance operator places named custodians under confidential hold and releases the hold when the matter closes.

**Why this priority** — Evidence must survive ordinary deletion and expiry.

**Independent Test** — Hold a custodian, exercise deletion and retention, then release the hold and check eligibility for normal cleanup.

**Acceptance Scenarios**

1. **Given** held and unheld messages, **when** deletion or retention applies, **then** held evidence remains available for compliance export and ordinary user-facing deletion behavior continues.
2. **Given** overlapping holds and a deleted custodian account, **when** the first hold is released, **then** remaining held evidence and historical identity remain available. Normal cleanup becomes eligible after the final release. Custodians receive no hold notices.

### User Story 3 - Export and review responsive evidence (Priority: P1)

A compliance operator requests a scoped export and reviewers import the completed bundle into a clean Zulip instance.

**Why this priority** — Reviewers depend on complete and faithful evidence.

**Independent Test** — Compare an imported bundle with a fixture containing public, private, and direct conversations, edit history, reactions, and attachments.

**Acceptance Scenarios**

1. **Given** custodians without portability-export consent, **when** an operator exports an applicable date range, **then** every responsive message is included across public and private channels and direct conversations, together with its required records and files.
2. **Given** a matching message with an unavailable required attachment, **when** the job runs, **then** it reports failure and offers no supposedly complete bundle.
3. **Given** several jobs, **when** an operator lists them, checks status, downloads a ready bundle, or deletes a job, **then** each action applies to the intended job in their organization. Expired or deleted bundles cannot be retrieved.

### User Story 4 - Deliver exports automatically (Priority: P2)

A compliance operator configures one-time or recurring delivery to the organization's review system.

**Why this priority** — Customers need unattended delivery, including to their own object stores.

**Independent Test** — Run scheduled and one-off jobs against an approved HTTPS receiver and a customer-managed S3-compatible store, including a temporary delivery failure.

**Acceptance Scenarios**

1. **Given** a configured webhook or bucket, **when** a job completes, **then** the webhook receives a completion notice with a time-limited fetch link or the bucket receives the complete bundle.
2. **Given** a temporary destination failure, **when** delivery retries after increasing delays, **then** the operator can see the outcome and scheduled incremental scope advances only after successful delivery.
3. **Given** an active scoped token, **when** automation polls job status, **then** it receives authorized results without creating a compliance action event for each poll. Revoked tokens and tokens whose issuer loses compliance access are denied.

### User Story 5 - Review the compliance record (Priority: P2)

An auditor receives an exportable history showing who preserved, exported, delivered, accessed, and removed evidence.

**Why this priority** — Reviewers need a durable account of what happened across the lifetime of a matter.

**Independent Test** — Run a matter workflow through deletion of the bundle, then reconcile the audit extract with actions by operators and automation.

**Acceptance Scenarios**

1. **Given** a completed workflow, **when** an authorized operator exports the audit trail for the auditor, **then** the auditor can identify the actor, matter, scope, destination, timestamp, and outcome where applicable.
2. **Given** a bundle retrieved through either an operator download or a webhook fetch link, **when** retrieval succeeds, **then** the audit trail records the access and its attributable identity even after the bundle is removed.

### Edge Cases

- An empty custodian set, reversed date bounds, or foreign organization identifiers are rejected. A valid scope with no matches completes as an empty result with its scope recorded.
- Content removed before protection began is outside the preservation guarantee. Recoverable held history remains in scope once protected.
- A racing deletion or edit produces a consistent export as of the snapshot cutoff. Missing required evidence makes the job fail visibly.
- Expired delivery links, invalid destination credentials, exhausted retries, and disabled schedules produce observable outcomes. Delivery links cease working after the bundle expires or is deleted.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Enable compliance only when the server rollout setting permits it. Owners manage membership in the empty-by-default `can_manage_compliance_group`. Require current compliance permission for compliance surfaces and organization-local resource access. Membership grants no additional administrative permissions.
- **FR-002** Operators can place and release holds identified by matter and associated with one or more custodians. Protect their authored messages, associated history, and files against manual deletion, account removal, and retention expiry while any hold applies. Preserve the ordinary deletion experience and keep holds confidential.
- **FR-003** Operators can submit exports for a nonempty custodian set with optional date bounds and channel selection. With no channel selection, cover all channels and direct conversations in which the custodians participated. An explicit channel selection restricts channel messages, with direct conversations still included.
- **FR-004** Include private conversations without a per-member consent prerequisite. Include full message metadata, edits, reactions, attachment contents, custodian records, and relevant configuration, plus the records needed to resolve references and import the scoped snapshot into a clean Zulip instance. Exclude authentication secrets and unrelated content. Surface incomplete exports as failures.
- **FR-005** Provide programmatic job creation, organization-local listing and status, short-lived download links, and deletion of jobs and their bundles. Issue sequential job identifiers and verify access independently of identifier predictability. Bind download issuance to an authorized job and limit retrieval to the authorized recipient or configured delivery.
- **FR-006** Process exports in the background in manageable batches. Expose queued, running, ready, failed, and delivery outcomes. Encrypt bundles at rest. Default undelivered bundle expiry to 30 days with an operator-configurable window.
- **FR-007** Support one-off and recurring delivery through HTTPS completion callbacks with fetch links and direct uploads to S3-compatible buckets. Accept endpoint, region, bucket, and credential configuration for compatible stores, including approved on-premises destinations. Isolate destinations by organization, validate them before use, and keep delivery credentials out of bundles and audit extracts.
- **FR-008** Retry transient delivery failures with backoff and expose terminal failure. Operators can view, change, and disable schedules. Incremental runs use consecutive windows without omission across failed runs or retries.
- **FR-009** Operators can issue and revoke long-lived `compliance_export` tokens for export automation. Authorize every use against the token scope, issuer's current permission, and organization. Active-session views may omit scoped tokens and routine status polling adds no compliance action event. Authorized operators can review token inventory and issuance and revocation records.
- **FR-010** Record hold placement and release, export creation, delivery, successful bundle access, and bundle deletion in the exportable organization audit trail. Include actor, matter, applicable custodian/date/channel scope, destination, timestamp, and outcome. Preserve attribution for automated actions and keep audit events available after the associated job or bundle is removed.
- **FR-011** Preserve the existing owner portability export behavior. Exclude cross-organization discovery and an in-product review or redaction interface. Roll out to three regulated Zulip Cloud design partners first, followed by self-hosted availability in Zulip Server 15.0.

### Key Entities *(include if feature involves data)*

- **Compliance permission** — Organization-specific delegation managed by owners.
- **Matter and legal hold** — Matter identifier, custodians, actor, placement and release times.
- **Export job and bundle** — Requester, matter, scope, snapshot cutoff, status, expiry, and reviewable evidence.
- **Delivery destination and schedule** — Organization-owned target, configuration, cadence, and run history.
- **Automation token** — Issuer, organization, scope, and revocation state.
- **Compliance audit event** — Attributable action, matter, evidence scope, destination, outcome, and timestamp.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least three design partners run scheduled compliance exports in the first month of the pilot.
- **SC-002** Zero incomplete-export escalations from legal reviewers during the first month. Imported acceptance fixtures contain 100% of expected responsive evidence and zero unrelated messages.
- **SC-003** At least 99% of production pilot jobs with delivery configured complete both export and delivery within their configured retry window, excluding operator cancellations.
- **SC-004** Auditors can reconcile 100% of required actions in acceptance workflows, including automated delivery and download, with matching audit events.

## Assumptions

- A hold covers existing recoverable and newly authored evidence until the last applicable hold is released. Deleting a custodian preserves the historical identity and evidence required for discovery. Custodians receive no notification, including after release.
- Participation means channel membership or posting and direct conversation membership. Export includes responsive messages within those conversations, including other participants' messages where the custodians participated during the requested period. Date filters use original message time with inclusive lower and exclusive upper UTC bounds. Each export uses one cutoff and may reference a matter without an active hold.
- Review imports use a compatible clean Zulip instance. Existing portability serialization and deferred background processing are reuse candidates for planning.
- Incremental delivery starts at the configured lower bound and uses the prior successful run's exclusive cutoff as the next lower bound. Delivered copies follow customer retention. Zulip's local staging copy expires under the configured window even after delivery.
- Customer-managed endpoints require deployment-approved reachability, including explicitly approved private endpoints on deployments that can reach them. A webhook fetch link carries time-limited access only to its delivered bundle.
- Export tokens cover export job operations and exclude hold and permission administration. The PRD's audit exclusion is interpreted as suppression of routine read-only polling noise. Token lifecycle events and audited actions retain attribution for regulatory review.
- External auditors receive audit extracts through authorized operators. They do not require a separate Zulip role in this release.
