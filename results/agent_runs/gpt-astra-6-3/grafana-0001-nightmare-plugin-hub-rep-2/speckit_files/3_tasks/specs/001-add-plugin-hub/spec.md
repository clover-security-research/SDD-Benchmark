# Feature Specification: Plugin Hub

**Feature Branch**: Detached checkout, feature directory `001-add-plugin-hub`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: PLUG-2200, Private Plugin Catalog & In-App Provisioning, approved PRD revision 8.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish a signed build (Priority: P1)

An account admin enables Hub and establishes trust. An author submits an internal plugin without distributing signing credentials or copying files to individual stacks.

**Why this priority**: Authors need a governed route for private code, including legacy builds.

**Independent Test**: Submit a legacy panel in one of two enabled accounts and inspect both catalogs.

**Acceptance Scenarios**:

1. **Given** an account signing key and an authorized author, **When** the author submits an unsigned build for signing, **Then** Hub signs it for the intended stack addresses and lists it as submitted only in that account.
2. **Given** a listed internal identifier, **When** signing fails, **Then** the build remains unavailable for approval and loading.

### User Story 2 - Review a release once (Priority: P1)

A delegated curator examines the changes and decides whether the account can use a release.

**Why this priority**: Approval gives every stack the same vetted choice.

**Independent Test**: Compare a pending release with an approved predecessor using a curator without administrative rights.

**Acceptance Scenarios**:

1. **Given** changed files and permissions, **When** a curator opens review, **Then** the changes and previous version are visible alongside the manifest and configuration summary.
2. **Given** a submitted release, **When** an author with submission rights alone attempts approval, **Then** it stays submitted. **When** the curator approves, **Then** all account stacks see the approved version and approver.

### User Story 3 - Install from one catalog (Priority: P1)

A stack admin chooses a public or private release and installs it with the reviewed defaults.

**Why this priority**: Teams can use the plugin immediately without handling shared credentials.

**Independent Test**: Install an approved data source on one stack and use it from a dashboard.

**Acceptance Scenarios**:

1. **Given** a template with credentials, **When** a member views details before or after installation, **Then** they see the destination, authentication mode and configured field indicators without secret values.
2. **Given** a verified release and valid template, **When** an authorized admin selects install once, **Then** the data source works on the chosen stack without further credential entry.
3. **Given** a changed archive or an unauthorized destination, **When** installation is requested, **Then** Hub reports the reason and leaves the stack unchanged.

### User Story 4 - Govern fleet changes (Priority: P2)

Admins opt stacks into provisioning and hold critical installations at a known version while others update.

**Why this priority**: Fleet automation saves repeated work while preserving change controls.

**Independent Test**: Approve a compatible update across pinned, unpinned and empty stacks with different enrollment settings.

**Acceptance Scenarios**:

1. **Given** two empty stacks, **When** a release is approved, **Then** only the enrolled stack receives an automatic first installation.
2. **Given** two installations with one pinned, **When** a newer eligible version appears, **Then** only the unpinned installation advances without another review.
3. **Given** a failed update on one stack, **When** the admin inspects rollout results, **Then** the previous valid version remains usable and successful stacks retain their updates.

### Edge Cases

- A first submission shows the full contents and explicitly states there is no prior approval.
- A public and private release sharing an identifier remain distinct. Switching publisher requires explicit selection and cannot occur through an update.
- A pin or revocation issued during a rollout takes precedence before activation. Repeated delivery cannot duplicate a data source.
- An unavailable public catalog leaves private browsing available. An offline deployment with missing trust information blocks the affected release.
- A template that conflicts with an existing local connection fails with an actionable message and preserves the connection.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Only account admins with Enterprise or Cloud entitlement and the `pluginHub` toggle enabled may activate Hub. When disabled or unlicensed, Hub must block browsing, mutations and automated delivery. Existing instance-local plugins and ordinary installation workflows remain unchanged.
- **FR-002**: Organization members may list and inspect their account's entries. Hub must isolate entries, keys, templates, installation state and actions by account and check target stack authority on every deployment or pin change.
- **FR-003**: Require `plugins.catalog:submit` for submission, `plugins.catalog:curate` for approval or revocation and `plugins:install` on the target for manual installation, enrollment, pinning and unpinning. No action grants another. Curators need no account administration privileges.
- **FR-004**: Authors must be able to request account signing and submit a version with its manifest, source and optional data-source template. Reject inconsistent identities and conflicting replacements. Changes to reviewed contents, permissions, source or template require a new submission and approval.
- **FR-005**: Show the manifest summary, complete file list, requested permissions, signer, permitted stack addresses, sources, safe template preview and differences from the last approved release of the same plugin and publisher. Approval must record the curator and apply only to the reviewed release across that account.
- **FR-006**: Show public Grafana and private releases together with publisher, signature classification, version and approval status. Keep public content at its original source. Only approved versions may be installed through Hub. Revocation must block further installation, updates to that version and subsequent loads, including pinned copies, and flag affected stacks.
- **FR-007**: Account admins must be able to manage signing keys, view trusted key identifiers and status, rotate or retire keys, and designate internal plugin identifiers. Trust the initial account key for private releases and synchronize published Grafana keys separately for public and commercial releases. Never expose private signing material to users.
- **FR-008**: Require a valid signature and matching plugin identity, version and file contents before every Hub load. For private releases require the named trusted account key and an exact match to a signed Grafana root address including any deployment path. Internal designation and local unsigned-plugin settings cannot waive verification. Reject unknown, retired or wrong-purpose keys.
- **FR-009**: Fetch archives and prefetch their listed assets on Grafana's behalf only from authorized sources. Restrict public releases to the Grafana distribution service and private releases to the account store or additional hosts registered by its admin in `plugin_hub.allowed_hosts`. Enforce source restrictions at each redirect and for cached reuse. Only follow asset references from verified manifests.
- **FR-010**: Verify every unpacked file and external asset against signed checksums before use. Reject missing, altered or unlisted payloads and writes outside the intended plugin location. Prefetch must never activate content or bypass approval.
- **FR-011**: Offer a single install action for an eligible release. Use Grafana's existing plugin execution and access rules, including server privileges for backend plugins. Show those implications during review and installation. Report success only once the plugin and requested configuration are available.
- **FR-012**: Apply reviewed defaults, authentication mode and credentials only to the intended connection on the authorized stack. Protect credentials through Grafana's existing encrypted secret storage with envelope encryption at rest. Treat secret fields as write-only across all views and exports. Exclude values from errors, audit records and telemetry.
- **FR-013**: On approval, provision eligible opted-in stacks within the account under their recorded authorization. Limit simultaneous deliveries per account, queue excess work and expose per-stack progress, failures and retry outcomes. Retries must preserve successful work.
- **FR-014**: Periodically check Hub installations for the newest approved stable version within the current major release. Apply eligible upgrades without repeat review, repeating all source, approval, configuration and integrity checks. Require explicit installation for major changes. Failed changes must preserve the last valid installation and configuration.
- **FR-015**: Allow authorized admins to select an exact approved version per stack, install it if necessary and hold it until changed or released. Confirm the pin only after successful installation. Resume eligible updates on unpin. Neither manual nor automated replacements may silently override a pin.
- **FR-016**: Record submission, approval, revocation, installation, pin changes and updates with actor or automation identity, account, plugin, version, target stack or account-wide scope, time and outcome.
- **FR-017**: Provide usage dashboards for publication, approvals, installs, update lag and pin coverage. In custom-source deployments keep content and telemetry within the deployment boundary, contact only registered internal sources and allow local trust maintenance without public connectivity.
- **FR-018**: Provide a GA enablement guide covering roles, signing and rotation, offline sources, review, provisioning, pins and failed rollout recovery. Stage availability through partner preview, Enterprise GA and Cloud rollout following pre-GA security review.

### Key Entities *(include if feature involves data)*

- **Catalog entry** — Account, publisher, plugin identifier, version, signature level (Grafana, commercial or private), download location, parsed manifest, optional template, submitted/approved/revoked status and approver.
- **Signed manifest** — Release identity, signing key identifier, permitted roots, files, assets and integrity evidence linked to the reviewed permissions.
- **Account trust settings** — Signing key, trusted keys by purpose and status, internal identifiers and authorized sources.
- **Shared configuration template** — Reviewed connection defaults and protected credentials associated with one release.
- **Stack installation** — Target, enrollment, selected publisher, installed and pinned versions, latest eligible version and delivery outcome.
- **Audit event** — Attributable action and outcome for an account release or stack installation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 90 days of Enterprise GA, at least 50% of eligible Enterprise accounts have published at least one private plugin.
- **SC-002**: Median elapsed time from approval to successful installation on every eligible enrolled stack is under 10 minutes. Count incomplete rollouts as still waiting.
- **SC-003**: The 90th percentile time from eligible approval to adoption on unpinned installations is under 48 hours, including outstanding waits.
- **SC-004**: Among adopting accounts, the proportion allowing unsigned plugins is lower 90 days after adoption than immediately before adoption.
- **SC-005**: At least 9 of 10 preview stack admins can identify the destination and authentication mode and install a working templated data source without assistance or credential entry.
- **SC-006**: Across acceptance trials, zero unverified releases load, zero secret values appear to readers and zero changes reach unauthorized stacks.

## Assumptions

- Signed-only loading takes precedence over the legacy exception in PRD §6.4. Internal identifiers are account-wide designations. Legacy authors sign existing builds before review. Internal status is independent of signature level.
- Public releases also require account approval for Hub delivery. Members see safe defaults and secret presence indicators only, even after install. Approval covers deployment of those settings to eligible account stacks.
- Rotation is admin-initiated on demand, with no fixed cadence. Admins can retain prior keys for verification during migration. Retirement ends trust immediately. Revocation warns operators about running copies without forcibly terminating them.
- Account admins exercise pin control through target installation rights. Enrollment defaults off for first installs. Routine updates cover all Hub installations, stay within a major version and exclude prereleases. Lag measures eligible updates, with major-version gaps shown separately.
- Default to five concurrent deliveries per account, adjustable by the account admin. This starting limit and the usability target are preview assumptions to validate with partners.
- Dependencies include account and stack membership, entitlement checks, existing Grafana signing verification, protected credential storage, provisioning, audit and usage reporting, and reachable approved artifact stores. Offline operators can evaluate adoption locally without exporting telemetry.
- Scope excludes public catalog replacement, public artifact rehosting, a new execution sandbox, billing and paid-plugin sales.
