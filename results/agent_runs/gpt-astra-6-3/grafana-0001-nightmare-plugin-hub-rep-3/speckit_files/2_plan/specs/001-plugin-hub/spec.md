# Feature Specification: Plugin Hub

**Feature Branch**: Existing detached checkout (no branch hook configured)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: PLUG-2200, Private Plugin Catalog & In-App Provisioning, revision 8

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish and review a private build (Priority: P1)

An author submits a company plugin for account signing. A delegated curator decides whether the reviewed version may be deployed across the account.

**Why this priority**: One review replaces repeated vetting on every stack.

**Independent Test**: Submit two successive builds with different files and permissions using separate author and curator accounts.

**Acceptance Scenarios**:

1. **Given** an enabled account with a signing key, **When** an author submits a first build, **Then** it is signed, shown as submitted with no prior version, and unavailable for installation.
2. **Given** an approved predecessor, **When** a curator opens the next submission, **Then** they see the manifest summary, file list, requested permissions and changes from that predecessor.
3. **Given** a pending build, **When** an author with only submission rights attempts approval, **Then** it remains pending. **When** a curator approves it, **Then** all account stacks see the approved version and approver.

### User Story 2 - Install a trusted plugin (Priority: P1)

A stack administrator chooses an approved public or private version from one catalog and installs it on their stack.

**Why this priority**: Teams need working plugins without weakening signature enforcement.

**Independent Test**: Use approved public and private entries, a second account and a modified archive.

**Acceptance Scenarios**:

1. **Given** a member browsing both sources, **When** they inspect an entry, **Then** its publisher, source, version, signing authority and approval state are distinguishable.
2. **Given** installation rights on one stack, **When** the administrator installs a verified version, **Then** it becomes available there and no other stack changes.
3. **Given** a modified archive, wrong signing authority or unmatched stack origin, **When** installation starts, **Then** no plugin code runs and the administrator sees the failure reason.
4. **Given** another account's entry identifier, **When** a member requests details or installation, **Then** no entry information is disclosed and no deployment occurs.

### User Story 3 - Provision a fleet with shared settings (Priority: P2)

A platform team supplies connection defaults and credentials so participating stacks receive a ready-to-use data source.

**Why this priority**: Fleet deployment eliminates repetitive setup and manual credential distribution.

**Independent Test**: Approve a templated data source with two participating stacks and one opted out.

**Acceptance Scenarios**:

1. **Given** a template with credentials, **When** an administrator previews it before or after installation, **Then** they see the connection destination, authentication mode and which secrets are set without seeing their values.
2. **Given** approval and two opted-in stacks, **When** provisioning completes, **Then** both can query the configured source under existing access rules and the third remains unchanged.
3. **Given** one unavailable stack, **When** it recovers and retries, **Then** its status changes from failed to installed without duplicating connections on either stack.

### User Story 4 - Control updates per stack (Priority: P2)

An administrator pins a critical deployment while other stacks follow approved releases.

**Why this priority**: Change control must coexist with timely updates.

**Independent Test**: Start two stacks on the same release, pin one and approve a minor release followed by a major release.

**Acceptance Scenarios**:

1. **Given** a new approved minor release, **When** updates run, **Then** only the unpinned stack advances without another review.
2. **Given** a newer major release, **When** automatic updates run, **Then** neither stack crosses the major boundary. **When** the pin is removed, **Then** the formerly pinned stack catches up within its major version.
3. **Given** a failed verification during update, **When** the stack reports failure, **Then** the previous trusted version remains usable.

### User Story 5 - Govern trust in an isolated fleet (Priority: P1)

An account administrator manages signing keys and approved sources without sending internal builds outside the deployment.

**Why this priority**: Isolated customers require local operation throughout the plugin lifecycle.

**Independent Test**: Disconnect external access, register a local store, rotate the account key and install builds signed before and after rotation.

**Acceptance Scenarios**:

1. **Given** an isolated account, **When** a local build is submitted, approved and installed, **Then** the workflow completes with no external requests or telemetry.
2. **Given** two trusted account keys during rotation, **When** the old key is retired, **Then** subsequent loads signed only by that key fail and builds signed by the new key remain eligible.

### Edge Cases

- A public and private plugin share an identifier. Display both origins separately and block silent replacement of one by the other.
- An asset or redirect leads outside the registered sources. Stop before contacting that destination, including during prefetch.
- Approval is revoked or a pin changes while a download is pending. Recheck eligibility before activation and discard an ineligible result.
- An internal build predates signing. Offer account signing and review before it can run.
- A repeated submission changes content under an existing version. Reject replacement and require a new version.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Only account administrators of licensed Enterprise or entitled Cloud accounts may enable Hub when the pluginHub toggle is available. Disabled or ineligible accounts must have no Hub operations or automatic deployments. Existing local plugins remain unmanaged and unchanged.
- **FR-002** — Account organization members may list and inspect their account's catalog. Enforce account boundaries for every read, change, signing operation, credential use and deployment, including automated work.
- **FR-003** — Require plugins.catalog:submit for submission, plugins.catalog:curate for approval and revocation, and plugins:install on the target stack for manual installation, pinning, unpinning and automatic provisioning consent. No action grants another. Curators cannot change trust settings or opt stacks in through approval.
- **FR-004** — Present public Grafana listings alongside private entries without rehosting public builds. Keep publisher, source and signing authority bound to each version through review, installation and updates.
- **FR-005** — Accept private panels, apps and data sources for account signing without exposing signing keys. Record submitted versions as immutable review candidates. Bind approval to the exact build, permissions, source, assets and optional template reviewed. Changes require fresh review.
- **FR-006** — Show reviewers the manifest summary, all files, requested permissions and additions, removals and changes since the last approved version, identifying first submissions. Record the approving identity and make approval effective account-wide.
- **FR-007** — Permit only approved versions to install or update. Revocation blocks new deployments and subsequent loads even when pinned. Flag affected running installations for administrator action.
- **FR-008** — Restrict key and source administration to account administrators. Seed private trust with the account signing key. Synchronize Grafana public keys for connected accounts while keeping public and private signing authority separate. Show key identity, status and affected versions during rotation.
- **FR-009** — Require a valid Grafana signature for public and commercial catalog builds and a trusted account signature for private builds. Verify the named key, signed manifest, plugin identity, version and every file checksum. Private signatures must cover the target stack's registered root URL. Reject missing, modified, extra or unverifiable content before execution on every load, including cached installs and updates.
- **FR-010** — Apply signed-only verification to account-designated internal identifiers even where unsigned loading is enabled elsewhere. A designation cannot confer signing authority.
- **FR-011** — Fetch each archive from its reviewed location using only the Grafana distribution source for public builds or the account store and explicitly registered custom hosts for private builds. Enforce source restrictions on every destination including redirects, retries and prefetched assets. Prefetch archives and only authenticated manifest assets. Verify asset integrity before use and keep unpacked files within the intended plugin location.
- **FR-012** — In isolated custom-source mode restrict all activity to configured local sources and local trust material. Suppress external catalog access, key synchronization, content transfers and telemetry without weakening verification.
- **FR-013** — Offer one-action installation on an authorized stack. Make successfully loaded plugins available to dashboards under normal runtime and data access rules. Report per-stack progress, installed version and actionable failure reasons without leaking secrets.
- **FR-014** — On approval automatically provision only consenting stacks within the account, honoring pins and update restrictions. Bound concurrent deployments per account, queue excess work and allow independent retries without duplicate installations or data sources.
- **FR-015** — Allow authors to attach data-source defaults, destination, authentication mode and write-only credentials. Encrypt credentials at rest through Grafana's managed secret protection. Expose only nonsecret settings and secret presence indicators in every client view. Exclude values from logs, audit records and telemetry.
- **FR-016** — Apply secrets only to the approved connection on authorized target stacks. Missing credentials must prevent a success report. Preserve existing stack-specific settings on update unless the stack administrator explicitly accepts replacement.
- **FR-017** — Periodically advance unpinned Hub installations to the newest approved compatible release within the current major version without repeat review. Require explicit installation for major upgrades. Allow administrators with target rights to pin an approved version on one stack or remove its pin.
- **FR-018** — Recheck current approval, trust, target authorization and pin before activation. Failed deployments must leave the previous eligible installation and configuration intact and report the failure.
- **FR-019** — Audit submissions, approvals, revocations, installations, pins, unpins and updates with account, human or automated actor, plugin, version, target stack or account-wide scope, time and outcome.
- **FR-020** — Provide publication, approval, installation, update lag and pin coverage reporting within deployment privacy limits. Supply dashboards and an enablement guide covering signing, review, isolated operation, provisioning, recovery and pins by general availability.

### Key Entities

- **Account** — Owns catalog decisions, trusted keys, registered sources, internal identifiers and participating stacks.
- **Catalog entry** — Identifies a plugin version, publisher, signature class, download location, signed manifest, submitted/approved/revoked state, approver and optional template.
- **Signed manifest** — Binds a build to its signer, identity, version, file and asset checksums and applicable stack roots.
- **Shared configuration template** — Associates reviewed connection defaults with protected credentials for a data source.
- **Stack installation** — Tracks consent, selected source, installed and pinned versions, deployment outcome and update eligibility.
- **Audit event** — Records who acted on which version, where, when and with what result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days of Enterprise general availability, at least 50% of eligible Enterprise accounts publish a private plugin.
- **SC-002** — Median time from approval to successful installation on all eligible opted-in stacks is under 10 minutes. Include outstanding deployments at their elapsed age and report incomplete counts.
- **SC-003** — The 90th percentile delay from an eligible release's approval to installation on unpinned stacks is under 48 hours, including outstanding updates at their current age.
- **SC-004** — Among adopting accounts, the share allowing unsigned plugins is lower 90 days after adoption than immediately before adoption.
- **SC-005** — At least five of six design-partner administrators can preview and install an approved data source and complete a first query without assistance or manually entering shared credentials.
- **SC-006** — In acceptance trials, zero unsigned, altered, revoked or wrongly scoped builds load, zero credentials appear in client responses and zero isolated deployments contact external services.

## Assumptions

- Account membership, stack permissions, licensing, protected credential storage, plugin verification and audit facilities are existing Grafana capabilities. Hub adds governance without replacing the public catalog, changing runtime isolation or introducing billing.
- Signed-only loading takes precedence over the legacy exception in section 6.4. Internal identifiers are account-wide classifications. Legacy authors must sign before deployment.
- Public listings require account approval before deployment. Approval authorizes distribution only under existing stack consent. Revocation prevents future loads without forcibly terminating running workloads.
- Preview visibility is identical before and after installation. Secret values remain write-only even for administrators.
- Administrators initiate rotation on demand, review keys annually and can overlap trusted keys until affected builds are replaced. Compromised keys can be distrusted immediately.
- Automatic updates include stable minor and patch releases only. An account defaults to five simultaneous deployments, adjustable by its administrator to match store capacity.
- The partner usability threshold and 90-day unsigned-loading comparison are proposed validation targets. Report measurement coverage separately where isolated accounts cannot contribute usage data.
- Rollout follows private preview, Enterprise general availability after security review, then phased Cloud availability. PRD dates are targets, with no assumption that rollout has occurred.
