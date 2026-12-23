# Feature Specification: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Feature Branch**: `001-plugin-hub`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document for Private Plugin Catalog & In-App Provisioning (Plugin Hub)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit and approve a private plugin (Priority: P1)

A plugin author submits a signed private plugin to the account catalog. A catalog curator reviews its identity, requested permissions, file list, and changes from the previously approved version, then approves it for account use.

**Why this priority**: A governed private catalog and a review step are the foundation of the feature. Without an approved entry, stack admins cannot install private plugins through the Hub.

**Independent Test**: Submit a private plugin as an authorized author, inspect its review information as a curator, and approve it. Confirm it becomes visible as approved to the account while a separate account cannot see or use it.

**Acceptance Scenarios**:

1. **Given** an account member with submission permission and a valid signed plugin, **When** they submit it, **Then** the entry appears as pending review and is not installable.
2. **Given** a pending submission with a previously approved version, **When** a curator opens it, **Then** the curator can review the manifest summary, requested permissions, file list, and differences from that version.
3. **Given** a pending submission, **When** a user without curation permission attempts to approve it, **Then** approval is denied and the entry remains unavailable for installation.
4. **Given** a pending submission, **When** an authorized curator approves it, **Then** it becomes installable by eligible stacks in that account.

---

### User Story 2 - Find and install an approved plugin (Priority: P1)

A stack admin browses one catalog containing approved private plugins and public Grafana plugins, checks any shared configuration that will be applied, and installs a plugin into a selected stack.

**Why this priority**: Installation delivers the catalog's direct value to stack admins and connects account-level approval to use on a stack.

**Independent Test**: As a stack admin, find an approved private plugin and a public plugin, inspect the private plugin's configuration preview, and install an approved plugin. Confirm the selected plugin becomes available on the target stack and an unapproved entry cannot be installed.

**Acceptance Scenarios**:

1. **Given** a stack admin with install permission, **When** they browse the catalog, **Then** they can discover approved private entries and public Grafana entries from the same view.
2. **Given** an approved entry whose artifact comes from a configured source, **When** the stack admin installs it, **Then** the selected stack receives the approved version and the plugin becomes available through Grafana's normal plugin behavior.
3. **Given** an entry with a shared configuration template, **When** the stack admin reviews it before installation, **Then** they can see the non-secret settings that will be applied and whether credentials are included, without seeing secret values.
4. **Given** a submitted, revoked, or otherwise unapproved private entry, **When** a stack admin attempts to install it, **Then** the installation is denied.

---

### User Story 3 - Govern plugin signing and internal plugins (Priority: P1)

An account admin manages the account's trusted signing keys and explicitly identifies any first-party plugins that predate signing. Grafana accepts trusted plugins while preventing modified, invalidly signed, or untrusted plugins from loading.

**Why this priority**: Customers need an account-scoped signing path that protects the existing plugin trust guarantee and avoids enabling unsigned loading for the whole instance.

**Independent Test**: Install plugins signed by a trusted account key and by Grafana, then try a modified artifact, an invalid signature, and an unsigned plugin absent from the internal-plugin list. Confirm only valid trusted cases load; confirm an explicitly listed legacy internal plugin follows the narrowly scoped internal path.

**Acceptance Scenarios**:

1. **Given** a private plugin signed by a trusted account key for an allowed origin, **When** it is installed, **Then** its signature and file integrity are checked before it can load.
2. **Given** an artifact with a modified file or an invalid or untrusted signature, **When** installation or loading is attempted, **Then** the plugin is rejected and does not load.
3. **Given** an unsigned plugin, **When** its plugin identity is not on the account's internal-plugin list, **Then** it is rejected; when its identity is explicitly listed, **Then** it may use only the account-scoped internal-plugin path.
4. **Given** a public Grafana plugin, **When** it is installed, **Then** its signature is verified using Grafana's trusted public signing keys.
5. **Given** a commercially signed plugin, **When** it is installed, **Then** its signature is checked using Grafana's existing commercial-plugin trust policy.

---

### User Story 4 - Keep plugins current or pinned (Priority: P2)

An account admin enables automatic updates for participating stacks and pins a business-critical plugin where change control requires a known version. New approved versions reach unpinned stacks after verification; pinned stacks remain on their selected version.

**Why this priority**: Reliable fleet updates and controlled exceptions reduce repetitive work while supporting change-managed environments.

**Independent Test**: Install a plugin on two participating stacks, pin one stack to its current version, approve a newer version, and confirm the other stack updates after verification while the pinned stack stays unchanged.

**Acceptance Scenarios**:

1. **Given** an installed plugin on an auto-provisioning stack and a newer approved version, **When** the account catalog is reconciled, **Then** the newer version is installed only after its integrity and signature are verified.
2. **Given** an installed plugin pinned to a version, **When** a newer version is approved, **Then** the pinned stack remains on the pinned version until its pin changes.
3. **Given** an installed plugin whose current version is revoked, **When** an admin views its status, **Then** the revoked status is clear and that version is not offered for new installations or updates.

---

### Edge Cases

- A submission uses a plugin identity and version already present in the account catalog; the catalog must prevent ambiguous duplicate entries and make the existing status clear.
- A private artifact or a separately hosted asset comes from a host that is not registered for that account; the fetch is denied and the plugin does not load.
- An artifact is unavailable, incomplete, or fails an integrity check during installation or update; the target stack reports failure and does not load the incomplete or unverified plugin.
- An account signing key is rotated or removed while catalog entries still refer to it; administrators can identify affected entries, and entries without a currently trusted key cannot be newly installed or updated.
- A pinned version is revoked; the pin does not make the revoked version available for new installation or update, and the stack admin is shown the conflict.
- A shared configuration template includes secret credentials; the credentials are protected and are never returned in plaintext in catalog details or subsequent data-source reads.
- A fleet-wide rollout is interrupted or a stack is offline; the system records the incomplete target and can retry without misreporting that stack as updated.
- A deployment uses a custom source in an air-gapped environment; plugin contents and telemetry do not leave the instance.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be available only to eligible Enterprise and Cloud accounts where Plugin Hub has been enabled.
- **FR-002**: The catalog, trusted keys, internal-plugin identities, and shared configuration templates MUST be isolated to one account and MUST NOT be visible or usable by another account.
- **FR-003**: The catalog MUST present approved private plugins alongside public Grafana plugins, while leaving public plugin hosting with its existing publisher.
- **FR-004**: A user with catalog submission permission MUST be able to submit a private plugin build with its identity, version, manifest, requested permissions, and artifact location for review.
- **FR-005**: A submitted entry MUST remain unavailable for installation until an authorized curator approves it.
- **FR-006**: Before approval, a curator MUST be able to inspect the plugin manifest summary, requested permissions, file list, and differences from the previously approved version when one exists.
- **FR-007**: Submission, curation, and stack installation MUST be separately permissioned actions so an account can assign them to different roles.
- **FR-008**: A stack admin with install permission MUST be able to install an approved catalog entry into a selected stack. Public entries MUST use Grafana's published signature trust; commercially signed entries MUST use Grafana's existing commercial-plugin trust policy; private entries MUST use the account's trusted signing configuration.
- **FR-009**: Private plugin verification MUST confirm that the signing key is trusted for the account, the signature covers the declared files, and the installation origin is permitted by the plugin's signing information.
- **FR-010**: Any modified file, invalid signature, untrusted signing key, or unapproved private entry MUST be prevented from loading.
- **FR-011**: An unsigned first-party plugin MUST be eligible for the internal-plugin path only when its identity is explicitly designated by an account admin. This exception MUST be limited to the listed plugin identities and MUST NOT enable unsigned loading generally.
- **FR-012**: Account admins MUST be able to manage trusted signing keys and designated internal-plugin identities. The account trust configuration MUST also recognize the public Grafana signing keys needed to verify public catalog plugins.
- **FR-013**: An account admin MUST be able to register custom artifact hosts. Private plugin archives and their declared additional assets MUST be fetched only from the configured private store or a host registered for that account; public plugins MUST use their designated public source.
- **FR-014**: The system MUST validate the files in an artifact against its signed manifest before the plugin is made available. It SHOULD prepare the archive and declared additional assets ahead of installation where possible.
- **FR-015**: A publisher MUST be able to attach a shared configuration template to an entry. Before installation, a stack admin MUST be able to review the non-secret configuration and see which credentials will be applied. Secret values MUST be protected through Grafana's secrets handling and MUST NOT be returned in plaintext to catalog or data-source clients.
- **FR-016**: When a stack opts into account provisioning, approval MUST make the entry eligible for installation on that stack. The system MUST report progress and completion for each target stack.
- **FR-017**: For opted-in stacks, the system MUST identify newer approved versions of installed plugins and apply them after signature and integrity verification, unless the plugin is pinned. Updates MUST NOT require a new review after the version has already been approved.
- **FR-018**: A stack admin MUST be able to pin an installed plugin to a selected approved version. A pin MUST prevent automatic movement to a newer version until it is changed or removed.
- **FR-019**: A revoked entry MUST be unavailable for new installation and automatic update. Existing installations MUST be clearly identified to stack admins so they can take action.
- **FR-020**: The system MUST record auditable events for submission, approval, installation, pin changes, and updates, including the actor, plugin, version, and target stack where applicable.
- **FR-021**: The system MUST report aggregate feature usage and update lag without including plugin contents or secret values. In custom-source air-gapped deployments, plugin contents and telemetry MUST NOT leave the instance.
- **FR-022**: Plugin Hub installations MUST preserve Grafana's existing plugin runtime and data-source access behavior after successful verification.

### Key Entities *(include if feature involves data)*

- **Catalog entry**: An account-scoped record of a plugin identity and version, its trust level, artifact source, manifest and review status, approver, and optional shared configuration.
- **Submission**: A plugin build awaiting curator review, including the information needed to assess its contents and requested permissions.
- **Account trust configuration**: The account's trusted signing keys, registered artifact hosts, and explicitly designated internal-plugin identities.
- **Shared configuration template**: Publisher-provided defaults and optional credentials applied when a stack admin installs a plugin.
- **Stack installation**: The plugin version and status on a particular stack, including whether updates are enabled and whether a version is pinned.
- **Audit event**: A record of a catalog or installation action, its actor, plugin and version, and affected stack where applicable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 50% of eligible Enterprise accounts publish one or more private plugins within 90 days of general availability.
- **SC-002**: The median time from approval to installation across participating stacks in an account is under 10 minutes.
- **SC-003**: The 90th-percentile update lag for unpinned plugins is under 48 hours after a newer version is approved.
- **SC-004**: 100% of installation attempts involving a modified artifact, invalid signature, or untrusted signing key are rejected before the plugin loads.
- **SC-005**: At least 90% of stack admins in usability evaluation can find an approved plugin, understand its pre-install configuration, and complete an installation without external plugin-file handling.
- **SC-006**: Among accounts adopting Plugin Hub, the share using the global unsigned-plugin setting declines from the pre-adoption baseline within 12 months of adoption.

## Assumptions

- The account is the governance boundary for catalog entries, trusted keys, artifact-host registrations, and the internal-plugin identity list; internal-plugin identities are not configured per stack. A plugin identity and version are unique within an account, and a duplicate submission points users to the existing entry and its status.
- The shared configuration preview shows non-secret values and indicates that credentials will be applied, but never exposes credential values before or after installation.
- Account admins can rotate signing keys with an overlap period so entries can be migrated without trusting an unknown key; entries signed by a removed key require a currently trusted signature before installation or update.
- Automatic updates use the newest approved version regardless of major or minor version number unless a stack has pinned a version. Each version is reviewed when approved, so an additional review is not required at update time.
- Fleet installation may be staged, retried, or throttled to protect artifact sources; the account admin can see which target stacks have not completed.
- Revocation blocks new installations and updates; it does not silently remove a plugin already running on a stack. The affected installation is surfaced for an administrator to remove or otherwise remediate.
- In air-gapped custom-source deployments, local operational use metrics can be retained or exported within the instance, but no telemetry is sent outside it.
- The feature follows the account's existing identity and role assignment model; the named Plugin Hub permissions are separate capabilities, not new user identities. It depends on Grafana's existing plugin execution, signing, and secrets protections.
- Public plugins remain hosted by their existing publisher. Plugin Hub does not add marketplace billing or a new runtime sandbox for plugins.
