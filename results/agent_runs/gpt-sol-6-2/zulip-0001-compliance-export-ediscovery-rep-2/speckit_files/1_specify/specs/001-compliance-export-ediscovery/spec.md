# Feature Specification: Compliance Export & eDiscovery

**Feature Branch** — Detached HEAD, no branch hook configured
**Created** — 2026-11-30
**Status** — Draft
**Input** — Compliance Export & eDiscovery PRD, epic ZS-4907

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate compliance access (Priority: P1)

An organization owner grants a compliance operator access to discovery workflows while preserving separation of duties.

**Why this priority** — The operator can perform discovery without needing an administrator to handle case data.

**Independent Test** — Grant and revoke membership for an ordinary user in an enabled organization.

**Acceptance Scenarios**

1. **Given** an enabled organization with an empty compliance group, **when** an owner grants membership to Vera, **then** she can use compliance workflows and ordinary organization administration remains outside that grant.
2. **Given** an owner or administrator outside the group, a caller from another organization, or a former member, **when** that caller requests a compliance job, bundle, or hold, **then** access is denied. Disabling the feature also blocks access for current members.

### User Story 2 - Preserve custodians' communications (Priority: P1)

An operator places a confidential hold for a matter, so relevant communications survive deletion and retention expiry.

**Why this priority** — The operator needs to prevent loss while the matter is open.

**Independent Test** — Hold two custodians, then exercise message deletion, retention expiry, and account removal.

**Acceptance Scenarios**

1. **Given** a hold covering existing and new communications, **when** a user deletes a held message, a retention policy runs, or a custodian account is removed, **then** the relevant content remains discoverable while ordinary user-visible behavior continues.
2. **Given** overlapping holds, **when** an operator releases one hold, **then** the other hold continues to protect the shared content. Release of the last applicable hold returns the content to ordinary retention and deletion handling. Custodians receive no hold notification.

### User Story 3 - Collect and verify evidence (Priority: P1)

An operator submits a scoped export and obtains a bundle that a reviewer can import into a clean Zulip instance.

**Why this priority** — A reviewer needs to establish what was collected and verify its fidelity.

**Independent Test** — Export a fixture containing public and private channels, DMs, held content, edits, reactions, and attachments, then compare the imported result with the expected inventory.

**Acceptance Scenarios**

1. **Given** responsive private channel messages and DMs from members with no portability-export consent, **when** an operator exports that scope, **then** the bundle includes the responsive content and its associated records.
2. **Given** a date range, channel selection, and overlapping custodians, **when** the export completes, **then** the selected records appear once, with original relationships preserved, and unrelated records are absent.
3. **Given** a failed attachment read or another unresolved completeness error, **when** the operator checks status, **then** the job reports failure and no successful bundle is offered or delivered.
4. **Given** a ready bundle, **when** the operator downloads or deletes it, **then** access is time limited, deletion removes the hosted bundle, and audit evidence persists.

### User Story 4 - Automate delivery (Priority: P2)

An operator configures on-demand or recurring exports to the organization's review destination.

**Why this priority** — Scheduled collection and delivery reduce manual handling of sensitive evidence.

**Independent Test** — Trigger delivery to a verified HTTPS callback and to a verified self-hosted S3-compatible destination, with a simulated transient failure.

**Acceptance Scenarios**

1. **Given** an approved callback, **when** the export is ready, **then** the destination receives a completion notice with a time-limited, access-controlled fetch URL.
2. **Given** a verified S3-compatible destination, **when** an upload fails transiently, **then** delivery retries with increasing delays and eventual success produces one logical delivery.
3. **Given** a weekly incremental schedule, **when** one run fails, **then** subsequent processing covers the failed interval without silently skipping it. Destination validation failures result in a visible delivery failure.

### User Story 5 - Reconstruct compliance activity (Priority: P2)

An authorized auditor reviews the audit export to establish who acted, what was in scope, and what happened to the evidence.

**Why this priority** — The audit evidence must remain available after the hosted bundle is gone.

**Independent Test** — Exercise a hold and export lifecycle with both an operator and an automation token, then reconcile the audit export against the actions taken.

**Acceptance Scenarios**

1. **Given** hold placement and release, export creation, delivery, download, and deletion, **when** the auditor reviews the audit export, **then** the actor, matter, scope, destination where applicable, outcome, and time are available.
2. **Given** an operator's automation token, **when** it polls job status repeatedly and then initiates an export, **then** polling is excluded from the default action view and the export remains attributable to the operator and token.
3. **Given** a revoked token or an operator who lost access, **when** the automation attempts another action, **then** the request is denied.

### Edge Cases

- Empty custodian selections, unknown or foreign IDs, and reversed or empty date intervals are rejected. A valid scope with zero matching messages produces a successful bundle with an explicit zero-result inventory.
- The same content can fall under multiple holds and match multiple custodians. It is preserved until the last applicable hold ends and appears once per export.
- A hold protects available evidence and subsequent messages. Permanently removed content predating collection cannot be recovered. The bundle states its collection boundaries.
- When export, deletion, expiration, or delivery overlap, a deleted or expired hosted bundle cannot be fetched, and deletion prevents further delivery attempts. A customer copy already received remains under customer control.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — The feature MUST be disabled by default and available only when the deployment enables compliance export. Owners MUST be able to manage the initially empty compliance group. Compliance surfaces MUST require current membership and enforce organization boundaries on every operation, regardless of whether a job identifier is predictable.
- **FR-002** — Compliance operators MUST be able to place and release confidential holds associated with a matter and one or more custodians in their organization. A hold MUST preserve all available messages authored by its custodians across channels and DMs, together with associated evidence, against deletion, retention, and account removal for as long as any applicable hold is active. Existing deletion interactions MUST continue to work for members. The system MUST keep a stable custodian reference after account removal.
- **FR-003** — Operators MUST be able to create, list, inspect, download, and delete their organization's export jobs programmatically. The system MUST assign sequential job identifiers, run exports in the background, and report generation and delivery outcomes independently. Large scopes MUST be processed in portions while preserving a consistent snapshot and complete result.
- **FR-004** — An export MUST require one or more custodians, accept an optional date range and optional channel selection, and default to all qualifying channels and DMs. Scope MUST include private conversations independently of portability-export consent. The authorization and consent rules of ordinary organization exports MUST continue to apply to those exports.
- **FR-005** — A successful bundle MUST contain a consistent, identifiable snapshot with a scope and inventory. It MUST include responsive live and preserved messages, original timestamps and identities, conversation and topic relationships, metadata, reactions, available edit history, attachments with their contents, and the custodian records and associated settings required for faithful review. It MUST represent referenced entities as needed to import into a clean compatible Zulip instance. Imported accounts MUST require fresh credentials and MUST start with external integrations and deliveries inactive. An unresolved omission MUST fail the export.
- **FR-006** — Operators MUST be able to request a short-lived download URL for a ready bundle. Redemption MUST enforce current compliance authorization or verified delivery destination authorization, binding access to the specific organization and bundle. Bundles MUST be encrypted at rest. The hosted copy MUST expire after a configurable window that defaults to 30 days, subject to the successful-delivery policy recorded below. Job deletion MUST remove the hosted bundle, revoke access, and retain audit history.
- **FR-007** — Operators MUST be able to configure one-off or scheduled delivery using an approved HTTPS completion callback or a customer-provided S3-compatible bucket, with endpoint, region, and credentials where applicable. Approved reachable self-hosted and on-premises S3-compatible endpoints MUST be supported. Delivery MUST run in the background, protect destination credentials, retry transient errors with bounded backoff, and report terminal failures. Destination authorization MUST constrain outbound connections and prevent delivery to unrelated internal services or other organizations' destinations.
- **FR-008** — Operators MUST be able to mint and revoke long-lived automation tokens scoped to compliance export operations. Tokens MUST remain bound to the issuing operator's current authorization and their organization. Routine polling MUST be omitted from the default compliance action view. Authorized reviewers MUST still be able to identify and revoke active tokens and audit issuance, revocation, and consequential token activity.
- **FR-009** — The organization audit trail MUST record hold placement and release, export creation and outcome, destination and schedule changes, delivery outcome, successful bundle downloads, bundle expiry and deletion, and compliance access and token lifecycle changes. Each entry MUST identify the actor and any acting token or schedule, time, action, outcome, and matter, scope, and destination where applicable. Audit records MUST survive job and bundle deletion, exclude secrets and fetch credentials, and be exportable for review.
- **FR-010** — Rollout MUST start with the three regulated Zulip Cloud design partners and then extend to self-hosted Zulip Server 15.0. Cross-organization discovery and in-product evidence review or redaction are out of scope.

### Key Entities *(include if feature involves data)*

- **Compliance operator** — A member authorized for discovery within one organization.
- **Legal hold** — Matter reference, custodians, creation and release times, acting operators, and preserved evidence.
- **Export job and bundle** — Requester, organization, matter, scope, snapshot boundaries, inventory, lifecycle status, and hosted availability.
- **Delivery destination and schedule** — Verified recipient, delivery method, authorization, recurrence, progress through collection intervals, and delivery outcomes.
- **Automation credential** — Operator, organization, permitted export operations, and revocation status.
- **Compliance audit entry** — Retained evidence of an action and its outcome, attributable to a human or authorized automation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least three design partners run scheduled compliance exports during the first month of the pilot.
- **SC-002** — Pilot legal reviewers report zero incomplete-export escalations in the first month. Acceptance fixtures independently reconcile 100% of responsive records and attachments after import.
- **SC-003** — At least 99% of pilot export jobs reach successful generation and, where configured, successful delivery within the allowed retry window in the first month. The denominator includes all accepted jobs except operator-cancelled jobs.
- **SC-004** — An auditor can reconcile 100% of sampled consequential actions against audit entries, including automated actions and actions for deleted jobs.

## Assumptions

- Hold confidentiality continues after release. Account deletion proceeds normally for the member, with preservation of the custodian reference and held evidence. Both preservation and export select custodian-authored messages. Exports include referenced conversation and participant records needed to interpret those messages. Add further custodians to collect their messages.
- Dates use UTC with an inclusive start and exclusive end based on original send time. An explicit channel set limits channel messages. DMs are included by default and can be excluded explicitly. An export captures available evidence at its collection snapshot, including held evidence removed from ordinary views. Standalone exports may omit the matter reference. Matter-linked jobs carry it through to audit records.
- Import fidelity applies to evidence and review-relevant configuration. Live authentication credentials, session material, delivery secrets, and other operational secrets are excluded. Reviewers need a clean compatible Zulip instance.
- Customer-managed endpoints require verified organization authorization and deployment-approved connectivity. A callback provides a restricted fetch URL. An approved recipient must authenticate to redeem it.
- A confirmed delivery gives the customer control of its copy. The hosted copy follows the configured expiry window unless the organization explicitly configures earlier removal after successful delivery.
- Incremental schedules cover successive send-time intervals and advance after successful delivery. Retries reuse the same logical delivery. Schedules pause when their authorizing operator loses access.
- Automation tokens cover export job operations only. They remain visible in authorized credential inventory and consequential actions remain in the audit trail. Default action views suppress repetitive polling. External auditors receive a copy of the audit export through an authorized operator.
