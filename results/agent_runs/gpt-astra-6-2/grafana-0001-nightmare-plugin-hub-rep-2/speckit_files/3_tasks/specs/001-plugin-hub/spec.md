# Feature Specification: Private Plugin Catalog & In-App Provisioning

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Plugin Hub PRD, revision 8 (PLUG-2200)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish a private build for review (Priority: P1)

An author submits an internal plugin through the account signing path. A curator decides whether that exact release belongs in the company catalog.

**Why this priority**: One review establishes provenance for every stack that later installs the release.

**Independent Test**: Submit two versions of a private panel using separate author and curator identities. Compare the review evidence and the install eligibility of each version.

**Acceptance Scenarios**:

1. **Given** an enabled account with a signing key, **when** an author submits a first release, **then** the curator sees the signed manifest summary, files and requested permissions, a first-release indicator and the submitted status.
2. **Given** an approved release, **when** a curator reviews a successor, **then** the curator can inspect changes against the previous approved release and approve the successor for the account. Both releases retain their own approval records.
3. **Given** an author with submission permission alone, **when** the author requests approval, **then** the release stays submitted and unavailable for installation.

### User Story 2 - Install an approved release across stacks (Priority: P1)

A stack admin chooses an approved public or private plugin from one catalog. Stacks can also authorize installation in advance through fleet provisioning.

**Why this priority**: Approval delivers value when teams can run the reviewed build in their own stacks.

**Independent Test**: Start with an approved private panel and a public panel. Install from each source and compare results across opted-in, opted-out and unrelated stacks.

**Acceptance Scenarios**:

1. **Given** an approved release and an authorized stack admin, **when** the admin selects install, **then** the verified version becomes available for its usual Grafana workflows and the admin can identify the installed version.
2. **Given** two stacks with different provisioning preferences, **when** a curator approves a first release, **then** the opted-in stack installs it automatically and the other stack can install it manually.
3. **Given** an org member in another account, **when** they request the private entry or attempt installation by identifier, **then** they receive neither its metadata nor its content and neither stack changes.

### User Story 3 - Install a preconfigured data source (Priority: P2)

A stack admin previews the connection settings and installs a data source with a publisher-supplied credential.

**Why this priority**: A usable connection saves each stack admin from obtaining and entering a second copy of the credential.

**Independent Test**: Use a template with a known test credential and an accessible test data source. Inspect the preview, install once and run a dashboard query.

**Acceptance Scenarios**:

1. **Given** a template with a URL, auth mode and credential, **when** a member views the entry, **then** the view shows the public settings and which secret fields are configured. The credential value stays private.
2. **Given** that template and a stack with install permission, **when** the admin installs, **then** a dashboard can query the configured source with the stack's normal access controls and the admin never needs to retrieve the credential.

### User Story 4 - Keep routine updates flowing around a pin (Priority: P2)

An admin holds a critical stack at a known-good version while other stacks receive reviewed updates.

**Why this priority**: Per-stack control lets change-controlled teams adopt fleet updates.

**Independent Test**: Pin one of two installations to the current version. Approve a compatible successor, observe both versions, then remove the pin.

**Acceptance Scenarios**:

1. **Given** one pinned and one unpinned installation, **when** a newer approved minor release becomes available, **then** only the unpinned installation advances, without another review.
2. **Given** a valid installed version, **when** an update fails verification, **then** the stack reports failure and continues serving the previous valid version.
3. **Given** a pinned installation, **when** an authorized admin removes the pin, **then** the next update check selects the latest eligible release.

### Edge Cases

- A listed internal plugin with an unsigned legacy build requires account signing and review before Hub can install it.
- If an archive, separately hosted asset or redirect points outside authorized sources, the fetch stops before contacting that destination. A cached copy receives the same integrity checks as a cold install.
- If an approved artifact changes at its original address, the replacement cannot inherit approval. A changed template or permission request also requires fresh review.
- If approval is revoked during rollout, pending stacks cannot activate the release. A pin cannot make a revoked release eligible.
- A failed target remains identifiable during a partial fleet rollout. Retrying installs exactly one copy of the release and its configured data source per target.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Account admins can enable Hub on entitled Enterprise and Cloud accounts using `pluginHub`. Disabling Hub or lacking entitlement prevents Hub operations. Existing instance-local plugins retain their existing behavior.
- **FR-002** — Organization members can list and inspect entries in their account. Submission requires `plugins.catalog:submit`, approval and revocation require `plugins.catalog:curate`, and manual deployment and pin changes require `plugins:install` on the target stack. Each action is authorized independently, including when invoked directly.
- **FR-003** — Account admins manage signing keys, trusted sources and internal plugin identifiers. Authors can obtain account signatures for their submissions without receiving signing key material. A curator can review and approve without acquiring account administration or stack installation rights.
- **FR-004** — Reviewers see the evidence in Story 1 for each proposed version, including the source and optional template preview. Approval records the reviewer and binds the decision to the reviewed release. Submitted and revoked entries are ineligible for manual and automatic installation.
- **FR-005** — The catalog shows private and upstream public entries together and identifies their provenance. Public downloads remain on Grafana's distribution service. Private archives come from the account artifact store or additional hosts registered by its admin in `plugin_hub.allowed_hosts`. Account-private entries, templates and trust settings are accessible only within their account.
- **FR-006** — Hub fetches archives on the stack's behalf and can prefetch archives and manifest-listed assets. Source restrictions apply at every fetch, including prefetch and redirects. Only content covered by the reviewed manifest and matching its file checksums may become available to the plugin. Unpacking must keep files within the target plugin directory.
- **FR-007** — Before a plugin loads, Grafana must verify the signed file list, release identity and contents. Public releases require a trusted Grafana signature. Private releases require a trusted key of the owning account identified by the manifest and an installation origin matching a signed root URL. Unknown, unsigned, modified, invalid or out-of-scope releases fail closed, including internal plugins.
- **FR-008** — Each account starts with its own signing key trusted for private releases. Grafana's published keys stay current for public releases, with signing authority kept distinct by provenance. Account admins can rotate keys and withdraw trust. A withdrawn key cannot authorize a subsequent load.
- **FR-009** — Approval makes a release available account-wide and initiates provisioning only for stacks that opted in. Automatic deployments respect pins and version policy. Successful installations use Grafana's usual plugin runtime, backend execution and dashboard/data-source access controls.
- **FR-010** — Publishers can supply default connection settings and write-only credentials. Grafana's secrets service protects credentials with envelope encryption at rest. Catalog lists, details, previews, downstream data-source reads, logs, audit events and telemetry must never disclose plaintext secret values. Only provisioning for an authorized target can apply the stored credential.
- **FR-011** — Admins with installation rights can select and pin an approved version per stack and remove the pin. Routine reconciliation selects the newest eligible approved version, verifies it before activation, and reports the per-stack result. Failed installs or updates leave no partially active release.
- **FR-012** — Submit, approve, revoke, install, pin changes and update attempts produce audit records identifying the actor (including automation), account, plugin, version, outcome and target stack for stack-specific actions.
- **FR-013** — Operators can measure publications, approvals, installs, update lag and pin coverage. In air-gapped custom-source deployments, catalog operation, trust maintenance and installation use locally available inputs. Plugin content and telemetry stay within the deployment boundary.
- **FR-014** — GA includes operator documentation, an enablement guide and adoption dashboards. The guide covers signing a legacy build, delegation, source configuration, fleet opt-in, template preview, rotation and pinning.

### Key Entities

- **Catalog entry** — Account, plugin ID and version identify a release. Each entry records signature level (Grafana, commercial or private), download location, parsed manifest, submitted/approved/revoked status, approving identity and optional shared template.
- **Signed manifest** — Identifies the plugin, version, signer, covered files and checksums, including separately fetched assets. Private signatures also identify the account key and authorized installation origins.
- **Account trust settings** — Account-owned signing keys and their trust status, upstream public trust, configured artifact hosts and the account's designated internal plugin IDs.
- **Shared configuration template** — Reviewed connection defaults and protected secret fields associated with a release.
- **Stack installation** — Target stack, release, provisioning preference, optional pinned version and installation outcome. These records distinguish eligibility in the catalog from deployment in a stack.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days of Enterprise GA, at least 50% of Enterprise accounts have published one or more private plugins.
- **SC-002** — Median elapsed time from approval to successful installation across all eligible opted-in stacks is under 10 minutes, measured per approval with at least one target. Incomplete rollouts remain visible as outstanding.
- **SC-003** — Among adopting accounts, the share using the global unsigned-plugin allowance is lower 90 days after adoption than immediately before adoption, measured on the same cohort.
- **SC-004** — For unpinned installations, the 90th percentile time behind the newest approved release eligible for automatic update is under 48 hours, including still-outstanding updates.
- **SC-005** — In acceptance testing, a stack admin can preview an approved data source, install in one action and complete a dashboard query with zero manual credential entries and zero exposed secret values.

## Assumptions

- The signed-only guarantee governs the conflicting legacy exception in PRD §6.4. The account-wide `internal_plugin_ids` list identifies first-party builds eligible for onboarding. A legacy build enters the same signing and review flow before deployment.
- Members can preview nonsecret defaults and secret-field presence before and after installation. Changes to credential values require a reviewed template revision. Provisioning must preserve the approved destination and credential pairing.
- Admins rotate keys on demand, with an annual planned rotation and immediate withdrawal on suspected compromise. Old and new keys may overlap during planned migration. Air-gapped admins import trusted public-key updates locally.
- Automatic updates stay within the installed major version. An authorized manual install can move a stack to an approved new major. A pin applies until explicitly changed or removed.
- Fleet installs default to five concurrent targets per account, configurable by the account admin. Excess targets queue and do not count as successful until installed.
- Stack admins authorize automatic provisioning for their own stacks. Account admins managing pins use installation rights on the targeted stacks. Revocation blocks subsequent installs, updates and loads; automatic removal of a running installation is outside this release.
- Delivery depends on existing Grafana signing, plugin distribution/loading, secrets, provisioning, entitlement and audit capabilities. Public catalog replacement, public rehosting, marketplace billing and a new runtime sandbox are outside scope.
- PRD rollout targets are design-partner preview in 11.5, Enterprise GA in 11.6 and phased Cloud availability from 2026-05-18, with AppSec review before GA. These are planning milestones rather than statements of shipment.
