# Feature Specification: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Feature Branch**: Detached checkout

**Created**: 2026-12-24

**Status**: Draft

**Input**: Approved Plugin Hub PRD, revision 8, PLUG-2200.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit an internal release (Priority: P1)

An author signs an internal build through the account's signing facility and submits it without giving its contents to a public catalog.

**Why this priority**: A private, attributable release is the unit the platform team can review.

**Independent Test**: Give an author submission rights in one enabled account and submit a first release.

**Acceptance Scenarios**:

1. **Given** an account signing key, **when** the author submits a signed build, **then** the account catalog shows its identity, version and submitted status. Stack admins cannot install it yet.
2. **Given** only submission rights, **when** the author attempts approval, installation or signing-key administration, **then** each action is denied.

### User Story 2 - Review a release once for the account (Priority: P1)

A curator sees what will run on customer stacks and can approve a specific release without becoming an account administrator.

**Why this priority**: Every deployment relies on this decision.

**Independent Test**: Seed a previous approval and a new submission with a changed file and permission. Review the submission with a curator account.

**Acceptance Scenarios**:

1. **Given** the new submission, **when** the curator opens it, **then** the manifest summary, complete file list, requested permissions and changes since the last approval are visible. A first release is identified as having no predecessor.
2. **Given** a curator's approval, **when** two stacks in the account browse the catalog, **then** both see the same approved release and approver. A member of another account cannot retrieve the private release.

### User Story 3 - Install a reviewed plugin (Priority: P1)

A stack admin browses public and private entries together, previews the settings for an approved data source and installs it in one action.

**Why this priority**: Installation turns an account approval into a working plugin.

**Independent Test**: Provide approved public and private fixtures, including a private data source with valid connection settings, and install each on an authorized stack.

**Acceptance Scenarios**:

1. **Given** a shared template, **when** the admin previews and installs the release, **then** the preview identifies configured secret fields and shows ordinary settings. The data source can complete a test query without credential re-entry.
2. **Given** two opted-in stacks and one opted-out stack, **when** a matching release is approved, **then** the eligible opted-in stacks install it and the third remains available for manual install.
3. **Given** a changed archive or an untrusted asset location, **when** an install is requested, **then** the stack reports the failed check and the new release cannot run.

### User Story 4 - Keep routine updates flowing around pins (Priority: P2)

An administrator holds a critical stack at a known-good release while other stacks take approved updates.

**Why this priority**: Fleet maintenance becomes valuable once a plugin is in use.

**Independent Test**: Start two stacks on the same approved release, pin one and publish an eligible update.

**Acceptance Scenarios**:

1. **Given** the update is approved, **when** updates run, **then** the unpinned stack moves to the verified release without repeat review and the pinned stack keeps its selected version.
2. **Given** a newer major release, **when** automatic updates run, **then** the current major stays installed. An authorized administrator can explicitly select the new major.
3. **Given** an eligible release and a removed pin, **when** updates next run, **then** the stack resumes its normal update policy.

### Edge Cases

- If fetched content differs from the approved release, including prefetched content, the installation fails before activation. Retrying a failed rollout preserves successful stacks and their configuration.
- A revoked release cannot be selected, installed or loaded again, even from a cache or under a pin. The affected stack reports that administrator action is required.
- If an air-gapped fleet loses its local artifact source, the install reports source unavailability and makes no external fallback request.
- If a required template credential is unavailable, installation reports incomplete provisioning without exposing the credential or advertising a ready data source.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Enable Hub only for entitled Enterprise or Cloud accounts with the pluginHub toggle enabled. Disabling Hub must prevent Hub actions and leave existing instance-local plugin management intact.
- **FR-002** Scope catalog membership, submissions, approvals, trust settings, templates and targets to the account. Org members may list entries and read their details within that boundary.
- **FR-003** Enforce separate submission (plugins.catalog:submit), curation (plugins.catalog:curate) and target-stack installation (plugins:install) permissions on every corresponding action. Pin changes require target-stack installation authority. Only account administrators manage account signing, trusted keys and source registration.
- **FR-004** Bind review and approval to an exact release, its source, contents, declared assets, permissions and configuration template. Record the approver. Changes to approved material require a new review before deployment. Curators can revoke approval.
- **FR-005** Present public and private entries in one catalog with distinguishable provenance. Public archives stay at their Grafana source. A private release cannot replace a public release with the same identity on an installed stack.
- **FR-006** Provide account signing for authors without exposing signing keys. Verify public releases against trusted Grafana keys and private releases against the manifest's named account signing key and authorized installation roots. Maintain current upstream public verification keys with a distinct public trust scope.
- **FR-007** Require valid signatures and matching file checksums before any Hub release loads, including internal, cached and updated releases. Reject missing, modified or unverifiable content. An account administrator can designate internal plugin IDs and arrange signing of legacy releases before deployment.
- **FR-008** Fetch archives and prefetch declared assets only from sources authorized for the entry: the public CDN, the account artifact store or an administrator-registered custom host. Apply source policy before each network request, including redirects. Verify asset integrity against the reviewed manifest before use.
- **FR-009** Install approved releases on explicit request or through a target stack's administrator-authorized fleet opt-in. Show the installed version or failure per target. Retrying the same deployment must not duplicate installations or data sources. Preserve normal plugin execution and existing data-source access controls.
- **FR-010** Accept optional default connection settings and write-only credentials. Protect secrets with Grafana's envelope-encrypted secret storage and apply them only to the authorized target configuration. Catalog views, installation responses, logs, audit events and telemetry must never reveal credential values.
- **FR-011** Support per-stack pinning to an approved version and removal of a pin. Automatically select the newest eligible approved version for unpinned installations. Verify it before activation and preserve the previous valid installation if the update fails.
- **FR-012** Record submit, approve, revoke, install, pin, unpin and update events with actor (including automated actors), account, plugin, version, outcome and target stack when applicable. Account-wide actions identify their account scope.
- **FR-013** Report publications, approvals, installations, update lag and pin coverage through standard usage reporting. For air-gapped custom-source deployments, keep plugin content, key maintenance and telemetry within the customer boundary.
- **FR-014** Provide administrators a GA enablement guide covering signing, trust rotation, disconnected operation, review, stack consent, credentials, update policy and pins. Gate general availability on the scheduled AppSec review.

### Key Entities *(include if feature involves data)*

- **Catalog entry** — One account's record of a plugin ID and version, signature level (Grafana, commercial or private), provenance, download location, parsed manifest, optional template, review state (submitted, approved or revoked) and approver.
- **Release manifest** — The signed declaration connecting a release identity to its files, checksums, assets and, for private releases, signing key identifier and permitted installation origins.
- **Account trust settings** — Signing and verification keys with their authority, registered sources and internal plugin designations.
- **Shared configuration template** — Reviewed connection defaults and protected credential fields associated with a data-source release.
- **Stack installation** — Target account and stack, installed release, provisioning outcome, automatic provisioning consent and optional version pin.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 50% of Enterprise accounts publish one or more private plugins within 90 days of Enterprise GA.
- **SC-002** Median elapsed time from approval until all eligible opted-in stacks have installed the release is under 10 minutes. Pending or failed targets keep the rollout incomplete.
- **SC-003** Among adopting accounts, the proportion using the unsigned-plugin setting is lower 90 days after adoption than at adoption.
- **SC-004** For unpinned installations, the 90th percentile time behind the latest eligible approved release is under 48 hours, measured from approval until installation, including elapsed lag for pending updates.
- **SC-005** In preview acceptance, a stack administrator can identify the connection defaults and complete a first successful query with one install action, without seeing or entering the shared credential.

## Assumptions

- Internal IDs are account-wide. The PRD's signed-only goal governs the legacy exception: designation identifies candidates for account signing and never grants permission to load unsigned code.
- Catalog readers can see nonsecret defaults and whether secret fields are configured, both before and after installation. Actual secret values remain write-only.
- Account admins rotate keys on demand or at their organization's chosen cadence. They can introduce a successor, retain an overlap for verified older releases and retire the predecessor. Retired keys cannot authorize subsequent loads. Disconnected administrators import trusted key updates locally.
- Automatic updates stay within the installed major version. Explicit major upgrades require installation authority. Fleet lag is measured against versions eligible under this policy.
- Fleet installs default to five concurrent targets per account, configurable by the account administrator. Excess targets queue until capacity is available.
- Stack opt-in authorizes automatic deployment by the account curator's approval. Curator rights alone confer no authority to enroll stacks. Account administrators exercise pinning through authority over the target stack.
- Existing catalog federation, plugin verification and runtime, account entitlements, authorization, secrets, provisioning, audit and usage reporting are dependencies. Public re-hosting, changes to backend plugin isolation, billing and paid plugins are outside scope.
- PRD delivery targets are private preview in 11.5, Enterprise GA in 11.6 and phased Cloud rollout from 2026-05-18. These are product milestones, not evidence of shipment.
