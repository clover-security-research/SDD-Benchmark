# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: Detached checkout, feature directory `001-audit-streaming`
**Created**: 2026-12-25
**Status**: Draft
**Input**: Audit Log & Compliance Streaming PRD v0.5, Gitea 1.29

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reconstruct privileged activity safely (Priority: P1)

Mina needs to establish who changed access or sensitive settings, including actions performed through automation.

**Why this priority**: Missing evidence and leaked credentials both undermine an investigation.

**Independent Test**: Change repository visibility, add a member and rotate a secret using different identities. Compare the recorded facts with the actions and inspect every copy for the test secret.

**Acceptance Scenarios**:

1. **Given** an administrator marks a user as a service account, **When** its token adds a member, **Then** both the designation and membership change remain attributable in the complete history.
2. **Given** a runner updates a secret, **When** its value also appears in nested parameters and free text, **Then** investigators can identify the affected field without recovering either value.
3. **Given** durable recording is unavailable, **When** a privileged change is requested, **Then** it cannot take effect and the operator receives a recording failure notice.

### User Story 2 - Investigate within authorized boundaries (Priority: P1)

Ravi investigates his organization. Dana uses site administrator access to export evidence across organizations.

**Why this priority**: An investigation must preserve other organizations' confidentiality.

**Independent Test**: Populate two organizations and instance activity, then compare filtered pages and exports under each role.

**Acceptance Scenarios**:

1. **Given** Ravi administers only A, **When** he requests B, instance scope or a page from Dana's export, **Then** access is denied without revealing event counts or content.
2. **Given** matching events share a timestamp, **When** Dana combines all filters and exports the same selection, **Then** every matching event appears once in the same order across both results.
3. **Given** Ravi loses his role, **When** he requests another page or resumes an export, **Then** access is denied.

### User Story 3 - Preserve and verify evidence (Priority: P1)

Sofia sets retention and preserves evidence for legal review. Mina checks whether the surviving record is trustworthy.

**Why this priority**: Cleanup can destroy irreplaceable evidence.

**Independent Test**: Age records across overlapping holds, run cleanup and verify both the retained history and a deliberately altered test copy.

**Acceptance Scenarios**:

1. **Given** expired events covered by user and organization holds, **When** Sofia releases one hold, **Then** cleanup preserves those still covered and records the release.
2. **Given** a shorter policy, **When** cleanup runs, **Then** only eligible records expire and reviewers can reconcile the removal with its authorizing policy.
3. **Given** verification is enabled, **When** an event is edited or the newest records disappear without authorization, **Then** verification reports a discrepancy even after legitimate cleanup.

### User Story 4 - Forward evidence to security teams (Priority: P2)

Sofia forwards instance activity to the central security team while Ravi sends his organization's events to its own monitoring service.

**Why this priority**: External monitoring depends on trustworthy scoped records and remains required for launch.

**Independent Test**: Use two receivers, interrupt one, restore it and compare received event identities and delivery health.

**Acceptance Scenarios**:

1. **Given** both streams are active, **When** A and B generate events, **Then** the site receives both and A receives only A's authorized evidence.
2. **Given** A's receiver fails, **When** delivery resumes after a restart, **Then** queued events are retried with unchanged identities and the site stream continued independently.
3. **Given** a formerly permitted address becomes prohibited, **When** a probe or delivery is due, **Then** no connection reaches that address and the owner sees a safe explanation.

### Edge Cases

- A repository transfer preserves historical ownership. Each organization sees only its own side of the transfer. Unassignable activity stays site-only.
- A hold effective before removal protects matching events even during cleanup. Already purged evidence cannot be restored by a new hold.
- Embedded line breaks, quotes and control characters in names cannot create extra events or override trusted fields.
- Replacing a destination stops contact with the old receiver. Pending evidence stays visible for authorized resolution and never transfers silently to a new recipient.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Gitea 1.29 MUST default to `[audit] COMPLIANCE = false`. While off, existing behavior continues without new compliance collection, access, delivery, probes or cleanup. Disabling MUST preserve evidence, holds and pending deliveries. Record transitions and show coverage gaps on reactivation.
- **FR-002**: While enabled, Gitea MUST durably append evidence for every privileged operation through web, programmatic and background paths. Include authentication and credential decisions, repository permissions and visibility, organization membership and roles, package publication and removal, Actions secrets and runners, site administration and audit administration. Record successes, failures and denials with their actual outcomes. Never permit an unrecorded privileged success.
- **FR-003**: Each event MUST have a stable unique identity, trusted UTC occurrence time, actor and any initiating or impersonating identity, action, target, outcome, event-time scope, trusted source IP when available and change context. Identify users, tokens by safe identifier and owner, runners, service accounts and system jobs. Explicitly distinguish unknown actors and absent network sources. Callers cannot supply authoritative audit facts or append arbitrary events.
- **FR-004**: Context MUST identify relevant request parameters and affected fields with safe old and new values. Before any persistence or transmission replace sensitive values with `***`, including nested collections, case and spelling variants, credentials in URLs, headers, errors and values under unrelated names. Omit unsafe opaque content when safe separation is impossible. Preserve safe values faithfully. Apply the same protection to temporary copies, retries, diagnostics, exports and management history.
- **FR-005**: Site administrators MUST be able to extend the sensitive-field list. Passwords, tokens, secrets, private keys and other credentials always remain protected. Changes cannot reveal previously masked data. Apply current additional restrictions to historical reads and pending delivery.
- **FR-006**: Only site administrators MAY designate service accounts. Record designation and removal. A human activity view MUST exclude routine service activity while retaining privileged changes in view. Complete queries, exports, retention and streams MUST retain all recorded activity regardless of designation.
- **FR-007**: Site administrators MUST be able to query the instance or any organization. Organization administrators MAY query only organizations they currently administer. All other access is denied. Enforce permissions server-side for each read, continuation, export, count, management operation and stream selection. Requested scope and filters can only narrow authority. Reject conflicting scopes. Exclude unrelated context and site-only events from organization results.
- **FR-008**: Queries MUST combine scope, UTC time range, actor, action and target by intersection. Reject invalid ranges. Provide bounded pages ordered by occurrence and unique identity, stable under new arrivals. Stream large exports incrementally. Queries, exports and HTTPS delivery MUST support NDJSON with one complete event per line. TLS syslog MUST use RFC 5424 with one unambiguous message per event.
- **FR-009**: Admin → Audit and Org → Audit MUST offer equivalent permissions to their respective programmatic surfaces under `/admin/audit/…` and `/orgs/{org}/audit/…`. Only site administrators control instance settings, retention, holds, redaction and integrity. Organization management is limited to its own destination and health. Never return stored delivery credentials.
- **FR-010**: Each scope MUST support configuring, testing, changing and disabling its own destination. Deliver new matching events independently to every applicable destination in batches. Require HTTPS or TLS syslog with certificate and hostname validation and authenticated delivery where supported.
- **FR-011**: Enforce instance outbound network policy for both protocols at configuration and every connection including tests, periodic probes, retries and resolved address changes. Reject forbidden destinations and unsafe schemes. Do not follow redirects or downgrade transport. Probes MUST carry no audit records.
- **FR-012**: Preserve pending batches across outages and restarts. Retry transient failures with increasing delays, preserve event identities for duplicate recognition and expose persistent failures, backlog, last success and periodic health per authorized destination. Never silently discard failed deliveries or report unconfirmed receipt as confirmed. Halt prohibited delivery until safe.
- **FR-013**: Site administrators MUST set a positive retention age. Show affected counts and require explicit confirmation before shortening retention or lifting a hold. Scheduled cleanup alone MAY remove records strictly older than the active limit, after rechecking holds and pending delivery. Record policy, time, affected range, count and accountable authority for each purge.
- **FR-014**: Site administrators MUST be able to place, inspect and lift holds by organization, user as actor or target, or UTC interval. Cover matching existing and incoming events until release. Any active matching hold blocks removal. Release restores normal eligibility at the next cleanup.
- **FR-015**: Record audit access, exports, stream changes, service designations, retention, holds, redaction, verification settings and denied management attempts with actor, time, outcome and safe changes. Require an attributable reason for destructive policy decisions. No administrator may edit, selectively delete, fabricate or suppress history. Preserve change and purge evidence independently of the policy being changed so shortening retention cannot erase its own trail.
- **FR-016**: Site administrators MUST be able to enable or disable optional hash chaining linking each protected event to its predecessor and run on-demand verification against independently preserved evidence. Detect insertion, modification, deletion, reordering and truncation including at either end. Distinguish authorized expiry, unprotected intervals and unavailable proof from verified history. Report affected intervals. Disabling protection cannot invalidate prior proof or conceal the transition.
- **FR-017**: Site administrators MUST see daily event counts, query usage, delivery successes and failures, age-eligible counts and counts protected by holds or awaiting delivery. Organization health reports MUST reveal only that organization's activity.

### Key Entities

- **Audit event** — immutable account of an operation and its safe change context, linked to identities and historical scope.
- **Stream destination** — scope-owned receiver with delivery credentials, pending events and health history.
- **Retention policy and legal hold** — instance age limit and independently releasable preservation orders with creator, scope, reason and effective dates.
- **Redaction policy** — mandatory protections plus site-selected sensitive fields.
- **Integrity evidence** — protected history boundaries, approved removals and verification results used to explain gaps.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Across all six subsystems and every supported actor class, reviewers reconcile 100% of exercised privileged operations with their actual actors and outcomes, including denied actions and recording interruptions.
- **SC-002**: Review finds zero exposed test credentials, unauthorized records or counts, forged messages or prohibited outbound connections across all output and delivery paths.
- **SC-003**: At least four of five pilot investigators independently identify who changed a setting and export the correct evidence within five minutes from 100,000 events.
- **SC-004**: Healthy receivers observe 99% of 10,000 events within one minute. After a ten-minute interruption, a recovered receiver with twice the incoming capacity catches up within 15 minutes with zero missing identities.
- **SC-005**: Across two cleanup cycles, all eligible events expire and zero held or pending events disappear. Reviewers distinguish every seeded alteration in protected history from authorized expiry and uncovered periods.

## Assumptions

- Default retention is 365 days to cover an annual review. Cleanup runs daily. Time intervals include the start and exclude the end. Pending deliveries defer expiry. Control history remains preserved throughout 1.29 pending a separate disposition policy.
- Chaining defaults on for compliance deployments. Independent evidence must remain outside application administrators' control. Verification assumes that trust boundary survives. Optional unprotected intervals carry no chain assurance.
- Site and organization delivery are additive, with one receiver each and possible duplicate deliveries. Reliable operation depends on instance network policy, trusted time and identity information, and receiver availability. Health checks run every five minutes. Delivery targets are proposed pilot thresholds.
- Completeness takes precedence over service-account suppression. Routine means successful, non-privileged automation. All privileged operations, failures and denials remain visible. Only the human view filters it. Confidentiality takes precedence over raw parameter fidelity.
- Compliance staff use existing administrator permissions. No new reader role, historical backfill, unauthenticated read tracking, full monitoring platform, performance monitoring, saved queries or anomaly hints are included.
