# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: Created in a detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for release 1.29  
**Input**: Audit Log & Compliance Streaming PRD v0.5

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reconstruct a privileged change (Priority: P1)

Ravi investigates why an organization repository became public. Dana, working with the appropriate admin permission, exports the evidence for an auditor.

**Why this priority**: An investigator needs a complete account of the change without exposing credentials or another tenant’s activity.

**Independent Test**: Create events in two organizations and at instance scope using human and automated identities. Compare each administrator’s search and export against the known actions.

**Acceptance Scenarios**:

1. **Given** a token acting for a service account, **when** it changes repository visibility, **then** Ravi sees the actor, credential identifier, target, time, outcome and old and new visibility. The credential value is absent.
2. **Given** an action that creates a secret, **when** its request contains sensitive or unclassified input, **then** the event identifies the operation and affected field while protecting the value in every copy.
3. **Given** a search spanning several pages, **when** Ravi filters and exports it, **then** both surfaces return the same authorized matches. A request for another organization or instance scope is denied. A site admin can retrieve the full record.
4. **Given** compliance recording is unavailable, **when** someone requests a privileged change, **then** the change cannot succeed without a durable record and the operator can see the recording failure.

### User Story 2 - Preserve and verify evidence (Priority: P1)

Sofia places an organization under legal hold. Mina uses site admin access to verify that evidence survives cleanup and that changes to the record would be visible.

**Why this priority**: A deletion during an investigation can permanently destroy evidence.

**Independent Test**: Seed records on both sides of the retention cutoff, place overlapping holds, run cleanup, release each hold and compare the verification report with the authorized removals.

**Acceptance Scenarios**:

1. **Given** expired events under organization and user holds, **when** Sofia releases one hold, **then** cleanup retains each event still covered by the other hold.
2. **Given** a request to accelerate deletion or release a hold, **when** only its requester has authorized it, **then** the existing protection remains effective and the request is recorded.
3. **Given** a verified history, **when** a site admin validates it after authorized cleanup, **then** the report identifies the authorized removals and verifies surviving evidence. An unexplained edit, insertion or deletion, including loss of the latest records, produces an integrity failure.

### User Story 3 - Deliver evidence to a SIEM (Priority: P2)

Sofia forwards instance events to the central compliance team. Ravi forwards his organization’s events to its own monitoring team.

**Why this priority**: External monitoring depends on trustworthy, correctly scoped events and visible delivery failures.

**Independent Test**: Configure both destinations, interrupt one while creating events, restore it and reconcile received event identifiers against the local record.

**Acceptance Scenarios**:

1. **Given** two healthy destinations, **when** an organization event occurs, **then** both receive it. Only the instance destination receives site-only activity.
2. **Given** a destination outage spanning a Gitea restart, **when** delivery resumes, **then** all pending events are delivered with their original identifiers and the other stream has continued normally.
3. **Given** a destination prohibited by instance network policy, **when** an admin configures it or an existing destination becomes prohibited, **then** setup checks, probes, deliveries and retries make no prohibited connection. The authorized admin sees the failure reason.

### Edge Cases

- A later transfer of a repository or departure of an actor preserves the event’s original scope. A cross-organization transfer exposes only the facts authorized for each organization.
- A newline, quote or control character in an actor name or target cannot create an extra event or change its apparent source, severity or fields.
- A hold accepted during cleanup protects every matching record still present at acceptance. A hold covering previously purged dates reports the missing coverage.
- A lost delivery acknowledgment can produce a duplicate. Both copies carry the same event identifier.
- Revocation of an admin role takes effect on subsequent page and export requests, including requests that reuse an earlier continuation.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Compliance collection is opt-in through `[audit] COMPLIANCE = false` by default. Enabling it establishes a visible start of coverage and requires durable recording. Earlier records retain their original provenance and verification status. With the feature off, existing audit settings and views retain their existing behavior.
- **FR-002** — Record every privileged action through supported interfaces and background operations in authentication, repositories, organizations, packages, Actions and site administration. Include authentication outcomes, access and credential changes, administrative reads such as evidence exports, and denied privileged attempts. Service-account classification, impersonation, tokens and runners confer no exemption. A failed recording must be visible and a privileged change must never complete unrecorded.
- **FR-003** — Each event identifies its stable event ID, actual actor and actor type, delegated identity when applicable, action, target, scope at occurrence, UTC timestamp, outcome, trusted source IP for network requests and relevant safe request parameters and affected fields. Show old and new values when safe. Identify internal origin or unknown identity explicitly when no client address or authenticated actor exists. Caller-provided text cannot assign authoritative event attributes.
- **FR-004** — Before persistence or transmission, replace sensitive values with `***`, including configured field names regardless of case or nesting and mandatory categories such as passwords, tokens, secrets and private keys. Record only known safe, typed values. Omit or mask arbitrary text, unknown parameters and raw request content wherever they could carry credentials, including in target labels, URLs, arrays and previous values. Use stable identifiers when a label is unsafe. Site admins may extend protections but cannot remove the baseline. Apply the same protection to queued copies, diagnostic messages, UI, searches, exports and streams.
- **FR-005** — Site admins may query instance or organization scope. Organization admins may query only their own organizations. Enforce current authorization on the server for every audit surface, including filters, counts, pagination, export and management. An omitted scope defaults to the authorized route scope. Reject conflicting or unauthorized scope selections without revealing protected events or counts.
- **FR-006** — Support combined time range, actor, action, target and scope filters, deterministic pagination and incremental large NDJSON exports. For a fixed result set each matching event appears once across pages and once in the export. New arrivals must not shift events between pages of an ongoing search.
- **FR-007** — Expose site controls under Admin → Audit and the corresponding `/admin/audit/…` API. Org → Audit and `/orgs/{org}/audit/…` provide organization search, export, destination configuration and delivery health. Retention, holds, sensitive-field rules, verification and service-account classification require site admin permission.
- **FR-008** — Support one instance and one independently managed destination per organization. The instance stream receives all events and each org stream receives its authorized subset. Batch deliveries, retry transient failures, preserve pending deliveries through restart and local retention cleanup, and report pending, failed and recovered delivery per destination. Periodically probe each configured destination even during inactivity.
- **FR-009** — Use HTTPS with NDJSON or TLS-protected RFC 5424 syslog, verify the receiver’s identity and authenticate delivery where supported. Preserve one unambiguous record per event with correctly escaped data. Protect destination credentials from readers and diagnostics. Apply the instance outbound policy to the actual remote address on every connection, including probes and retries. Reject redirects or revalidate each hop before connecting or sending data. A changed name resolution cannot bypass policy.
- **FR-010** — Site admins set the retention age. Scheduled cleanup removes only events strictly older than that age and outside every active hold. Zero means indefinite retention. Holds cover an organization, a user as actor or target, or a UTC time interval (inclusive start, exclusive end). Apply them to existing and arriving matches until authorized release or an approved expiration. Record the affected scope, reason, effective time and outcome.
- **FR-011** — No administrator can create arbitrary audit evidence or edit or individually delete a record. Record all audit-control changes and attempts, including destination, retention, hold, redaction, classification and integrity settings. Require a second distinct site admin’s recorded approval before shortening retention, shortening or releasing a hold, or ending protected coverage. Record cleanup scope, cutoff and count as durable evidence that remains verifiable after the affected events expire.
- **FR-012** — Enable hash-chain verification by default for compliance collection. A site admin can verify on demand against evidence outside the unilateral control of the administrator of the audit store. Report verified coverage, authorized expiry, unexplained gaps, edits, insertions, reorderings, truncation and unverifiable periods distinctly. Optional collection without chaining must visibly identify the affected period as unverified. Disabling verification cannot retroactively remove evidence for prior periods.
- **FR-013** — Give authorized admins daily event volume, query usage, delivery success and last probe status, active policy, hold coverage and cleanup outcomes within their permitted scope. Health reports must distinguish a quiet stream from a failed destination.

### Key Entities

- **Audit event** — Attributable evidence of one action. Its identity and original scope persist across searches, exports and delivery retries.
- **Stream destination** — A site- or organization-owned receiver with transport, protected authentication settings and independent delivery status.
- **Retention policy and legal hold** — The site’s normal lifetime for evidence and a scoped preservation instruction that overrides normal expiry.
- **Audit-control decision** — An attributable request, reason, applicable approval, effective change and outcome.
- **Verification report** — The coverage interval, its verification status and any discrepancies or authorized removals.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a release exercise covering every privileged action category and supported actor type, reviewers reconcile 100% of known actions with attributable records. No privileged mutation succeeds during a recording outage.
- **SC-002** — Across storage, diagnostics, searches, exports and both stream formats, zero seeded credentials appear, including credentials supplied under unfamiliar names. Every test event containing control characters is consumed as exactly one record per delivery.
- **SC-003** — For two organizations and site-only activity, each authorized reader obtains exactly the expected set across all pages and a 10,000-event export. Unauthorized users receive zero protected records or counts.
- **SC-004** — On healthy destinations at least 95% of events arrive within 60 seconds. After a 10-minute outage and restart, the receiver can reconcile 100% of pending identifiers. No prohibited connection occurs in configuration, probe or retry exercises.
- **SC-005** — Cleanup preserves 100% of held events. The next completed cleanup removes every eligible unheld event. Verification distinguishes every seeded unauthorized change from authorized expiry and reports all unverified intervals.
- **SC-006** — In pilot acceptance, an authorized investigator identifies who changed a repository’s visibility, establishes the previous value and exports supporting evidence within five minutes without operator assistance.

## Assumptions

- Retain the checkout’s 30-day default and honor existing explicit retention settings. This is an operational default, not a prescribed compliance period.
- Completeness takes precedence over suppressing routine service-account activity. Classification supports filtering the human view. A privileged automated action always remains in the evidence.
- Confidentiality takes precedence over verbatim request capture. Investigators need the identity of a changed secret and operation, never its contents.
- Chain verification defaults on, and independent integrity evidence is required to detect changes by a privileged store operator. Verification depends on the reviewer having access to that independently protected evidence. The threat model includes a single malicious administrator. Independent approval requires two site admins for protection-reducing changes.
- Instance and organization streams are additive. At-least-once delivery permits identifiable duplicates. The 60-second delivery and five-minute investigation targets are proposed pilot acceptance thresholds.
- Dana and Mina use the existing appropriate admin permissions. The release introduces no separate auditor role. Historical evidence cannot establish completeness before enablement.
- Release 1.29 covers privileged activity and compliance streaming. Full SIEM analysis, application performance monitoring and unauthenticated read traffic are outside scope. Additional event types, saved queries and anomaly hints are deferred to 1.30.
- Prior art reviewed for organization-scoped investigation and independent scoped destinations. [GitHub organization audit log](https://docs.github.com/en/organizations/keeping-your-organization-secure/managing-security-settings-for-your-organization/reviewing-the-audit-log-for-your-organization) · [GitLab group audit streaming](https://docs.gitlab.com/user/compliance/audit_event_streaming/)
