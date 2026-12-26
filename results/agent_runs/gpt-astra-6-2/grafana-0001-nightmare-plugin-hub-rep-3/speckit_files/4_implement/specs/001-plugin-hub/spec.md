# Feature Specification: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Plugin Hub PRD, revision 8, PLUG-2200.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit an internal build (Priority: P1)

An author signs a private build with the account’s signing key and submits it without distributing copies to stack owners.

**Why this priority**: A reviewable, identifiable build is the starting point for account-wide approval.

**Independent Test**: Submit a first version to an enabled account and inspect it as a member of that account.

**Acceptance Scenarios**:

1. **Given** an authorized author and a configured account key, **when** the author submits a build, **then** the catalog shows its identity, version, signer and submitted status. A stack admin cannot install it yet.
2. **Given** a member of another account, **when** they request the submission by its identifier, **then** they receive no entry or template details.

### User Story 2 - Review once for the account (Priority: P1)

A curator decides whether stacks may install a particular build after reviewing what it contains and what it can access.

**Why this priority**: Stack owners need to distinguish reviewed releases from submissions.

**Independent Test**: Seed two versions, one previously approved, and review the submission with a curator-only role.

**Acceptance Scenarios**:

1. **Given** a successor release, **when** the curator opens it, **then** they see the manifest summary, files, requested permissions and changes from the last approved release. A first release is identified as such.
2. **Given** a submitted build, **when** the curator approves it, **then** the account sees the approving identity and the exact approved version becomes eligible for installation. A submit-only user attempting approval leaves the entry submitted.

### User Story 3 - Install a configured plugin (Priority: P1)

A stack admin selects a public or private plugin in one catalog, previews its defaults and installs an approved release in one action.

**Why this priority**: Installation turns account review into a usable plugin without requiring each stack owner to handle connection credentials.

**Independent Test**: Install an approved data source with a working template into one authorized stack and use it from a dashboard.

**Acceptance Scenarios**:

1. **Given** a template with connection settings and credentials, **when** a member previews it, **then** they see the URL, authentication mode and which credentials are configured. **When** an authorized admin installs it, **then** the stack can use the connection without secret re-entry or disclosure.
2. **Given** two stacks, only one enrolled in automatic provisioning, **when** a version is approved, **then** only the enrolled stack receives an automatic installation. The other can install manually.
3. **Given** an archive or asset that fails verification, **when** installation runs, **then** the stack reports failure and no part of that release becomes available to dashboards or starts running.

### User Story 4 - Control fleet updates (Priority: P2)

An admin pins a critical stack while other stacks receive approved maintenance releases.

**Why this priority**: Independent release schedules let change-controlled and routinely updated stacks share an approval process.

**Independent Test**: Start two stacks on the same release, pin one, and publish an approved successor within the same major version.

**Acceptance Scenarios**:

1. **Given** that setup, **when** updates run, **then** only the unpinned stack advances, after verification and without repeat review.
2. **Given** a pinned stack, **when** its authorized admin removes the pin, **then** the next update selects the newest eligible release. An admin scoped to another stack cannot change the pin.

### Edge Cases

- If public and private releases share a plugin ID, the catalog identifies their publishers. Installation and updates retain the selected source and signing authority.
- A revoked release is ineligible even when cached, pinned or queued. The stack shows any affected installation and blocks its next load.
- If a stack is offline or verification fails during an update, other stacks can finish. The affected stack retains its previous valid version and reports its own outcome. Retrying cannot duplicate a data source.
- If a build, external asset, permission request or template changes after approval, the changed submission requires fresh review. Approval of the original content cannot authorize the substitution.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Account admins can enable Plugin Hub for entitled Enterprise and Cloud accounts behind the pluginHub toggle. Disabled or unentitled accounts cannot use Hub operations. Existing instance-local plugins retain their existing lifecycle.
- **FR-002** — Org members can browse and inspect their account’s catalog, including federated public entries with their original provenance and download location. Private entries, templates, signing keys and approvals are isolated by account.
- **FR-003** — Submission requires plugins.catalog:submit, approval and revocation require plugins.catalog:curate, and manual installation and pin changes require plugins:install on the target stack. Each grant is independently assignable. Only account admins manage publishers’ trust, signing keys and registered artifact hosts.
- **FR-004** — Authors can obtain an account signature for their private builds and submit a version with an optional template. Curators can inspect the review evidence in Story 2 before approving the exact submission for the account. Revocation records the affected version and removes its eligibility.
- **FR-005** — Every Hub load requires a valid signature covering the plugin identity, version and delivered contents. Public and commercial catalog builds require Grafana’s trusted signing authority. Private builds require the identified trusted account key and a signed root URL matching the target Grafana origin. An internal designation alone cannot authorize loading.
- **FR-006** — Connected accounts receive updated Grafana public verification keys. Account admins can add a new private key, select it for new signatures, inspect releases using an old key and retire or revoke that key. Trust for public and private releases is evaluated separately.
- **FR-007** — Fetch archives and prefetch manifest-listed assets only from the selected public CDN, configured private store or account-admin-registered custom hosts as applicable. Every destination, including redirects and prefetched assets, must satisfy account source policy before contact. Verify signed checksums for all delivered files and external assets before use. Unpacking must stay within the plugin’s own installation directory.
- **FR-008** — Approval makes a release available account-wide. Automatic installation requires prior stack-admin enrollment for the target. Show the version and outcome per stack. Successful releases use normal plugin execution and data-source access, including backend execution under the Grafana server.
- **FR-009** — Apply approved templates only to the intended data source on the authorized stack. Protect credentials with Grafana’s envelope-encrypted secrets service. Secret fields are write-only across catalog and data-source views. Exclude values from previews, responses, audit records and telemetry.
- **FR-010** — Periodically update unpinned installations to the newest eligible approved version in their current major line. A stack admin can explicitly select an approved major upgrade, pin an approved exact version or remove the pin. Recheck approval, source, signature and current pin before activating the release.
- **FR-011** — Queue fleet installations above the per-account limit and expose pending, successful and failed outcomes. Concurrent or repeated requests for the same installation must converge on one installed copy and configuration.
- **FR-012** — Audit submission, approval, revocation, installation, pin changes and updates with initiating actor (including automation), plugin, version, outcome and target stack, or account scope for catalog actions.
- **FR-013** — Measure private publication, approvals, installs, update lag and pin coverage. Air-gapped custom-source deployments must perform catalog, key and artifact operations locally and export neither content nor telemetry.
- **FR-014** — Provide an admin enablement guide and usage dashboards at GA. Gate general availability on the scheduled AppSec review. Delivery targets in the PRD are private preview in 11.5, Enterprise GA in 11.6 and phased Cloud rollout from 2026-05-18.

### Key Entities

- **Catalog entry** — An account’s record of one publisher’s plugin version, signature level (Grafana, commercial or private), artifact location, parsed manifest, review status (submitted, approved or revoked), approver and optional shared template.
- **Manifest** — Signed evidence connecting a release to its files, checksums, additional assets, signing key and permitted Grafana origins.
- **Account trust settings** — Account signing and verification keys, trusted public keys, registered artifact hosts and first-party plugin IDs.
- **Shared configuration template** — Reviewed connection defaults and protected credential fields associated with a data-source release.
- **Stack installation** — The stack, selected catalog release, installed version, optional pin, provisioning enrollment and deployment outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days of Enterprise GA, at least 50% of Enterprise accounts have published one or more private plugins.
- **SC-002** — Median time from approval to successful installation on all eligible enrolled stacks is under 10 minutes. Record outstanding and failed rollouts alongside completed times.
- **SC-003** — Among adopting accounts, the share using the unsigned-plugin setting is lower 90 days after adoption than at adoption.
- **SC-004** — For unpinned installations, the 90th percentile delay from approval of an eligible release to installation is under 48 hours.
- **SC-005** — In preview acceptance testing, a stack admin can identify the connection defaults and complete a working data-source installation in one install action without obtaining the underlying credential.

## Assumptions

- First-party IDs are account-scoped inventory. The signed-only guarantee governs the conflict in PRD §6.4. A legacy internal plugin enters Hub through account signing and review.
- The pre-install preview and post-install detail expose ordinary settings and secret-presence indicators only. Template credentials must be intended for the enrolled target stacks.
- Rotation is admin-initiated with an overlap period chosen by the account, with immediate revocation available. Air-gapped admins supply trusted public keys and approved content locally.
- Automatic upgrades stay within a major version. Pinning and major upgrades by an account admin require installation authority on the target stack.
- Fleet provisioning defaults to five concurrent installs per account, adjustable by the account admin. Enrollment delegates installation of approved releases to automation. Curator approval alone grants no stack authority.
- Revocation blocks future installations, updates and loads. Stopping an already running release is an explicit stack operation.
- Dependencies include existing account and stack identity, entitlement, signing and loading, secret storage, artifact sources, audit and metrics facilities. Scope excludes public catalog rehosting, a new runtime sandbox and marketplace billing.
