# Feature Specification: Compliance Export & eDiscovery API

**Feature Branch**: Detached checkout

**Created**: 2026-11-27

**Status**: Draft

**Input**: Approved Compliance Export & eDiscovery PRD, epic ZS-4907

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate discovery duties (Priority: P1)

An organization owner grants a designated operator access to compliance workflows while the operator retains their existing organization role.

**Why this priority**: Separation of duties is required before organizations can delegate discovery.

**Independent Test**: Grant and revoke access for an ordinary member and compare their compliance and administrative access before and after each change.

**Acceptance Scenarios**:

1. **Given** an enabled organization and an ordinary member, **when** the owner grants compliance access, **then** the member can manage holds and exports and still lacks organization, user, and channel administration privileges.
2. **Given** an administrator or owner outside the compliance group, **when** they attempt a compliance operation, **then** access is denied.
3. **Given** a deployment with the rollout flag disabled, **when** a group member attempts a compliance operation, **then** access is denied.

### User Story 2 - Preserve custodian messages (Priority: P1)

An operator places a confidential hold on named custodians for a matter and releases it when the matter closes.

**Why this priority**: Responsive evidence must survive ordinary deletion and retention expiry.

**Independent Test**: Apply two holds to one custodian, exercise message deletion and retention, and release each hold in turn.

**Acceptance Scenarios**:

1. **Given** an active hold, **when** a custodian's message is deleted or expires, **then** the preserved content remains exportable and the ordinary deletion experience continues.
2. **Given** two active holds on a custodian, **when** one is released, **then** the other continues protecting their messages. After the last release, ordinary retention governs the preserved content.
3. **Given** an account under hold, **when** it is deleted, **then** preserved messages and the historical identity required to review them remain available.

### User Story 3 - Collect and review a faithful snapshot (Priority: P1)

An operator selects custodians and optional date and channel filters, monitors the export job, and retrieves the bundle for review.

**Why this priority**: Legal reviewers need to establish exactly what the collection included.

**Independent Test**: Export a fixture with public and private channels, direct messages, held deletions, edited messages, reactions, and attachments. Compare the collection and a clean-instance import against the expected snapshot.

**Acceptance Scenarios**:

1. **Given** responsive private messages and custodians who have withheld portability-export consent, **when** the operator runs a collection, **then** the resulting export includes all responsive records, with full supported history and metadata.
2. **Given** a completed export, **when** the operator requests a download, **then** they receive a short-lived link. Another organization cannot access the job through its identifier.
3. **Given** a missing responsive attachment, **when** the collection runs, **then** the job reports failure instead of presenting the bundle as complete.
4. **Given** ready and pending jobs, **when** an operator lists and inspects them, **then** the jobs appear with their collection and delivery states. After deletion or bundle expiry, previously issued links cannot retrieve the bundle.

### User Story 4 - Deliver exports to customer systems (Priority: P2)

An operator sends a one-off export or sets up recurring delivery to a customer-managed review system or object store.

**Why this priority**: Automated delivery removes manual handling of sensitive bundles.

**Independent Test**: Send a completion notice to a customer HTTPS receiver and run recurring incremental delivery to a customer-managed S3-compatible endpoint that temporarily fails.

**Acceptance Scenarios**:

1. **Given** a completed export, **when** webhook delivery succeeds, **then** the customer receives a completion notice and an expiring fetch link.
2. **Given** a scheduled export and a temporary object-store outage, **when** the destination recovers within the retry window, **then** the bundle is delivered and the next run covers the next incremental interval.

### User Story 5 - Automate and audit compliance activity (Priority: P2)

An operator authenticates an external automation client. An auditor receives an exported trail documenting who performed each compliance action and what it affected.

**Why this priority**: Auditors need attributable records even when actions originate from a scheduled run or automation client.

**Independent Test**: Use a scoped credential to create and poll a job, retrieve the bundle, and verify the audit export after deleting the job.

**Acceptance Scenarios**:

1. **Given** an active scoped credential, **when** the client polls job status and downloads a bundle, **then** routine polling produces no compliance event and the download is attributed to the issuing operator.
2. **Given** a matter with holds, deliveries, and deleted bundles, **when** an operator exports the audit trail for an auditor, **then** the record contains the original scope, actors, timestamps, and outcomes even after bundle deletion.
3. **Given** a credential that appears in neither general listing, **when** the operator revokes it or loses compliance access, **then** subsequent automated requests using it are denied.

### Edge Cases

- Empty custodian selection, invalid date ranges, and references outside the organization are rejected. A valid selection with no matching content completes with an explicit empty result.
- Active holds apply to existing and future messages. Content irreversibly removed before a hold cannot be recovered.
- Expired links, deleted jobs, and revoked operator permissions are enforced even when an export identifier is known.
- A change made while a collection runs is governed by the collection's recorded snapshot cutoff. Failed incremental runs do not advance the delivery checkpoint.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — The feature MUST require the server rollout flag and membership in the organization’s owner-managed compliance permission group (`can_manage_compliance_group`), which starts empty. Compliance membership grants only compliance privileges. Access checks MUST apply to each organization, job, and operation.
- **FR-002** — Operators MUST be able to place and release confidential holds identified by matter and one or more custodians. Held messages and associated evidence MUST survive user deletion, account deletion, and retention expiry across all conversations while any applicable hold is active.
- **FR-003** — Operators MUST be able to create a collection with at least one custodian, optional date bounds, optional channels, and an optional delivery destination. By default the collection spans all eligible channels and direct conversations. Consent status MUST have no effect on discovery inclusion.
- **FR-004** — Successful bundles MUST contain a consistent snapshot of responsive messages, full metadata, reactions, edits, attachments, custodian records and review-relevant configuration, plus references necessary to reconstruct conversations in a clean Zulip instance. The collection MUST report its effective scope and cutoff and fail visibly if responsive data available at the cutoff cannot be included.
- **FR-005** — The programmatic job surface MUST support creating, listing, inspecting, downloading, and deleting exports and placing and releasing holds. Jobs MUST use sequential identifiers and report collection and delivery outcomes. Collection MUST run asynchronously and process large scopes in bounded portions.
- **FR-006** — An authorized operator MUST be able to obtain a short-lived bundle download link for a ready job. Deleting the job MUST remove its Zulip-hosted bundle, invalidate outstanding links, and stop further processing or delivery for that job.
- **FR-007** — Operators MUST be able to configure one-off or recurring background delivery through an HTTPS completion notice with a short-lived fetch link or direct upload to a configured S3-compatible store. Store configuration MUST support a customer endpoint, region, bucket, and credentials, including authorized routes to on-premises stores. Delivery MUST use authorized destinations, protect credentials, retry transient failures with increasing delays, and surface final failures.
- **FR-008** — Scheduled delivery MUST support incremental intervals without advancing past a failed delivery. Each run MUST be individually traceable to its schedule and matter.
- **FR-009** — Stored bundles MUST be encrypted at rest. Undelivered bundles MUST expire after a configurable interval, defaulting to 30 days.
- **FR-010** — Operators MUST be able to issue and revoke long-lived automation credentials scoped to compliance exports (`compliance_export`). Credentials MUST be organization-bound and cease authorizing operations when their issuing operator loses access. Compliance credentials MUST be omitted from general active-session and routine audit listings. User-visible compliance events MUST remain attributable.
- **FR-011** — The exportable organization audit trail MUST include hold placement and release, export creation, delivery outcomes, successful bundle downloads, and deletion. Records MUST include actor, timestamp, matter and applicable scope and destination, with credentials and access links excluded. Job deletion and expiry MUST preserve the audit trail.
- **FR-012** — Rollout MUST support initial availability to three regulated Zulip Cloud design partners, targeted for Q1 2027, followed by self-hosted availability targeted for Zulip Server 15.0.

### Key Entities *(include if feature involves data)*

- **Compliance operator** — An organization member granted discovery privileges by an owner.
- **Legal hold** — A matter, its custodians, the placing operator, and its placement and release timestamps.
- **Export job and bundle** — The requester, effective scope, cutoff, status, and portable evidence package.
- **Delivery destination and schedule** — The authorized customer receiver, delivery configuration, cadence, and last successful incremental boundary.
- **Automation credential** — A revocable organization-scoped grant associated with an operator.
- **Compliance audit event** — The durable record of an attributable action and its affected matter, scope, and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least three design partners run scheduled compliance exports during the first month of availability.
- **SC-002** — Legal reviewers raise zero incomplete-export escalations in that month. Acceptance collections recover 100% of expected responsive fixture records and reproduce supported content in a clean review instance.
- **SC-003** — At least 99% of export runs with configured delivery complete both collection and delivery within the configured retry window during the first month, measured per run after retries.
- **SC-004** — An auditor can reconstruct 100% of the required actions in a reference matter, including actions by automation and actions involving deleted bundles.

## Assumptions

- Custodians receive no hold notification at placement, release, or matter closure. Account removal may proceed while the historical identity and evidence necessary for review remain preserved.
- Channel scope uses participation at the time of the message, including messages by other participants in responsive conversations. A supplied channel filter limits channel results, with direct conversations still included. Date bounds apply to original message time in UTC, with an inclusive start and exclusive end. Snapshot cutoff governs the history included with each selected message.
- Incremental runs collect newly responsive or changed evidence since the last successful delivery cutoff. Retries reuse the same interval and job identity so customers can recognize repeat notices.
- Ad hoc exports may omit a matter ID. The audit records the absence explicitly. Scheduled matter exports retain their configured matter ID.
- The credential scope covers export operations. Hold management and audit export require operator authentication outside that scope. Credential issuance, revocation, and substantive actions stay attributable in the compliance audit trail, while routine status polls are omitted. Scheduled actions identify the schedule owner and indicate automated execution.
- Webhook fetch links are limited to the intended receiver and bundle. Successful delivery ends the need for a local copy beyond the same configured expiry window. Customer copies are governed by the customer.
- Customer-managed private endpoints require an authorized network route from the deployment. Portability depends on a compatible clean Zulip instance and excludes live authentication secrets and unrelated customer data.
- Scope covers one organization per workflow. Review and redaction happen in customer tools. Existing end-user deletion interactions and owner portability-export rules continue to apply.
