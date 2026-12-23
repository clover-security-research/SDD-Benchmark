# Feature Specification: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Feature Branch**: `not created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Approved PRD for Private Plugin Catalog & In-App Provisioning (Plugin Hub)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit and approve a private plugin (Priority: P1)

A plugin author submits an account-owned plugin build for review. A catalog curator reviews its identity, requested permissions, contents, and changes from the previously approved version, then approves or rejects it. Approval makes the version available to eligible stacks across that account.

**Why this priority**: A governed catalog and approval lifecycle are the foundation for safely distributing private plugins.

**Independent Test**: Submit a valid private plugin as an authorized author, review it as a curator, and verify that approval makes it available to stack admins in the same account while it remains unavailable to other accounts.

**Acceptance Scenarios**:

1. **Given** an enabled account and an authorized author, **When** the author submits a plugin build with its required identifying and verification information, **Then** the catalog records it as submitted and makes it visible to curators.
2. **Given** an account-owned signing key, **When** an authorized author prepares a private plugin build, **Then** the author can sign it with that key before submitting it for review.
3. **Given** a submitted build and a curator, **When** the curator opens its review, **Then** the curator can inspect a manifest summary, file list, requested permissions, and differences from the previously approved version, if one exists.
4. **Given** a submitted build, **When** a user without curation permission attempts to approve it, **Then** approval is denied and the entry remains submitted.
5. **Given** a submitted build and an authorized curator, **When** the curator approves it, **Then** it becomes installable by eligible stacks in the same account; a rejected or revoked entry is not available for new installs.
6. **Given** a submission, approval, or rejection, **When** the action is completed, **Then** an audit record identifies the actor, plugin, and version.
7. **Given** an account that has not enabled Plugin Hub or does not meet its license requirements, **When** a user attempts to access Hub, **Then** Hub is unavailable and existing instance-local plugins continue to work as before.
8. **Given** two different accounts, **When** a member of one account views its catalog and trust settings, **Then** entries, keys, templates, and internal plugin designations belonging to the other account are not visible or usable.

---

### User Story 2 - Find and install an approved plugin (Priority: P1)

A stack admin browses one catalog containing public plugins and account-approved private plugins, inspects an entry and any proposed shared configuration, then installs it into an authorized stack. An approved data-source plugin can be set up with its publisher-provided configuration.

**Why this priority**: The catalog delivers direct value to stack admins by replacing manual artifact handling with a governed install path.

**Independent Test**: Install an approved plugin into a target stack and verify it is available there only after its source and integrity checks pass; repeat with an untrusted or modified artifact and verify it is not loaded.

**Acceptance Scenarios**:

1. **Given** a catalog reader, **When** they browse the catalog, **Then** public and private entries are shown with their source and signature type distinguishable, and public plugin content is obtained from its public source.
2. **Given** an approved entry and an authorized stack admin, **When** the admin chooses a target stack and installs it, **Then** the plugin is fetched only from a permitted source, its contents and signature are verified, and it becomes available in that stack after verification succeeds.
3. **Given** an artifact with an invalid signature, changed contents, mismatched checksums, untrusted signing key, or an origin outside its declared trusted origins, **When** an install is attempted, **Then** the plugin is rejected and is not loaded.
4. **Given** a shared configuration template, **When** the stack admin reviews the entry before installation, **Then** the admin can inspect non-secret settings and understand which credential fields will be configured without seeing secret values.
5. **Given** a template containing credentials, **When** it is applied during installation, **Then** credential values are stored through Grafana's secret handling and are not returned in plaintext to clients.
6. **Given** a user without install permission, **When** they attempt to install an entry, **Then** the install is denied.
7. **Given** an account with telemetry enabled, **When** Plugin Hub reports usage, **Then** the report covers submissions, approvals, installs, update lag, and pin coverage.
8. **Given** a custom-source air-gapped deployment, **When** Plugin Hub collects usage information or fetches plugin content, **Then** neither telemetry nor plugin content leaves the instance.

---

### User Story 3 - Trust first-party plugins without weakening general verification (Priority: P2)

An account admin manages the account's trusted signing keys and identifies legacy first-party plugin IDs that are permitted to run without an account signature. This lets a team adopt Plugin Hub without enabling unsigned plugins globally.

**Why this priority**: Account-scoped trust enables private plugin distribution and migration of existing first-party plugins while preserving protection against arbitrary unsigned or tampered plugins.

**Independent Test**: Verify a private plugin signed by a trusted account key; then verify that a designated legacy internal plugin can load, while an undesignated unsigned plugin and a plugin with an invalid signature are rejected.

**Acceptance Scenarios**:

1. **Given** a private plugin signed by a key in the account keyring, **When** it is installed from an origin allowed by its signed manifest, **Then** it passes verification and can load.
2. **Given** a legacy plugin ID designated as internal for an account, **When** that plugin is installed in a stack in the same account, **Then** it may load without requiring a signature from the account key.
3. **Given** an unsigned plugin not designated as internal, or any plugin whose signature or file contents fail verification, **When** it is installed, **Then** it is rejected and is not loaded.
4. **Given** an account keyring, **When** public plugins are verified, **Then** the trusted public signing keys are available without requiring each account admin to add them manually.

---

### User Story 4 - Keep fleet plugins current with controlled pins (Priority: P2)

An account admin allows approved updates to flow to opted-in stacks, while pinning a business-critical plugin to a known-good version where change control requires it. Update installation is subject to the same trust checks as the initial install.

**Why this priority**: Fleet updates reduce manual maintenance, while pinning gives customers a predictable way to hold back changes.

**Independent Test**: Install a plugin on two stacks, pin it on one, approve a newer version, and verify that the unpinned stack updates while the pinned stack remains on its chosen version.

**Acceptance Scenarios**:

1. **Given** an installed, unpinned plugin and a newer approved version, **When** the account's update process runs, **Then** the newer version is installed after verification.
2. **Given** an installed plugin pinned to a version, **When** a newer version is approved, **Then** the pinned stack remains on its pinned version until the pin is changed or removed.
3. **Given** a newer artifact with failed verification, **When** an update is attempted, **Then** the new version is not loaded and the currently installed version remains active.
4. **Given** an approved plugin and stacks configured for automatic provisioning, **When** it is approved, **Then** it is made available for installation across the account and is installed on opted-in stacks according to their configuration.
5. **Given** an installation, pin change, or update, **When** the action is completed, **Then** an audit record identifies the actor, plugin, version, and target stack.

### Edge Cases

- A submission references a plugin ID or version already present in the account catalog; the catalog must prevent ambiguous duplicates and preserve the existing entry's review state.
- A submission has incomplete or malformed manifest information, requests permissions that cannot be interpreted, or cannot be compared with its prior approved version; it must remain unavailable until review requirements are met.
- An artifact host is not registered for the account, redirects to an unregistered host, or becomes unreachable; the fetch must be denied or fail without loading an unverified plugin.
- A public plugin's signing key is unavailable or no longer trusted; verification fails closed and the plugin is not loaded.
- An account signing key is rotated or removed; only signatures verifiable by the currently trusted account keyring are accepted, with key management changes auditable.
- A plugin version is revoked after installation; it cannot be newly installed or selected for an update. Existing installations remain in place until an administrator takes an explicit action.
- A shared template includes secret values or credential fields are missing; secret values stay hidden from catalog reads and installation reports a clear failure without exposing them.
- A fleet update is interrupted or its target stack is unavailable; other stacks can proceed, and the incomplete target remains on its last successfully verified version.
- A custom-source deployment is air-gapped; plugin content and telemetry must not be sent outside the instance.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Plugin Hub MUST be available only to eligible Enterprise or Cloud accounts where the feature is enabled and the account meets the applicable license requirements.
- **FR-002**: The system MUST enforce separate permissions for plugin submission, catalog curation, and stack installation. Catalog reads MUST be available to account members, subject to account isolation.
- **FR-003**: An authorized author MUST be able to sign and submit a private plugin build with its plugin identity, version, artifact location, manifest, signature information, and optional shared configuration template.
- **FR-004**: The catalog MUST maintain account-scoped entries with plugin identity, version, signature type, artifact location, manifest information, lifecycle state, approver where applicable, and optional shared configuration.
- **FR-005**: A curator MUST be able to approve or reject a submitted entry. Only approved entries may be installed; revoked entries MUST be unavailable for new installations.
- **FR-006**: Before approval, the system MUST present the curator with the submitted manifest summary, file inventory, requested permissions, and differences from the previously approved version when one exists.
- **FR-007**: The catalog MUST present public plugins alongside private account plugins and identify the source and signature type of each entry. Public plugins MUST continue to be obtained from their public source rather than re-hosted as private content.
- **FR-008**: An authorized stack admin MUST be able to install an approved entry into a selected stack. Artifacts MUST be obtained only from the entry's trusted source or an account-registered artifact host.
- **FR-009**: For signed plugins, the system MUST verify the signature, signing key trust, declared origin, and per-file integrity before loading an installed or updated plugin. Invalid, modified, or unverifiable signed artifacts MUST be rejected. An unsigned plugin MAY be accepted only under the account-scoped exception in FR-011.
- **FR-010**: An account admin MUST be able to manage the account signing key and trusted keyring. Private plugin verification MUST use the account keyring and require the installation origin to match an origin covered by the signed manifest. The account keyring MUST also include the trusted public signing keys needed to verify public catalog plugins.
- **FR-011**: An account admin MUST be able to designate internal plugin IDs at account scope. This designation MAY permit a legacy unsigned plugin with a matching ID to load, but MUST NOT permit a plugin with an invalid signature or modified contents, or enable unrelated unsigned plugins.
- **FR-012**: A plugin publisher MUST be able to attach a shared configuration template. Before installation, the stack admin MUST be able to review the non-secret configuration and the credential fields it will set. Credential values MUST be encrypted at rest and MUST NOT be returned in plaintext to clients.
- **FR-013**: Once verified and installed, a plugin MUST be available to users of the target stack.
- **FR-014**: On approval, an entry MUST become available to opted-in stacks across the account. Where automatic provisioning is enabled, the system MUST install the approved entry across those configured stacks.
- **FR-015**: The system MUST identify newer approved versions of installed plugins and update unpinned installations without requiring a second catalog approval. Every update MUST pass the same artifact verification requirements as a first install.
- **FR-016**: A stack admin MUST be able to pin an installed plugin to a specific approved version. A pin MUST prevent automatic updates from changing that stack's plugin version until the pin is changed or removed.
- **FR-017**: The system MUST record auditable events for submission, approval, installation, pin changes, and updates, including the actor, plugin, version, and target stack when applicable.
- **FR-018**: Catalog entries, signing keys, internal plugin designations, templates, and install eligibility MUST be isolated by account.
- **FR-019**: The system MUST report submissions, approvals, installs, update lag, and pin coverage through the account's configured telemetry. For custom-source air-gapped deployments, plugin content and telemetry MUST remain within the instance.
- **FR-020**: Plugin Hub MUST be additive: existing instance-local plugins MUST remain unaffected when Plugin Hub is disabled or unused.

### Key Entities *(include if feature involves data)*

- **Catalog entry**: An account-scoped record for a plugin version, its manifest and artifact source, signature type, review state, approval details, and optional shared configuration.
- **Account trust configuration**: The signing keys and internal plugin IDs an account trusts for plugin verification and first-party legacy compatibility.
- **Plugin submission and review**: A submitted build and the curator's review, decision, and approval identity.
- **Stack installation**: A plugin version installed in a specific stack, including its verification outcome and update status.
- **Version pin**: A stack-specific instruction to keep an installed plugin at a chosen approved version.
- **Shared configuration template**: Publisher-provided non-secret settings and credential values used to configure a plugin during installation.
- **Audit event**: A record of a catalog or installation action, its actor, plugin and version, and target stack where applicable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 90 days of Enterprise GA, at least 50% of eligible Enterprise accounts have published one or more private plugins.
- **SC-002**: The median time from catalog approval to installation across opted-in stacks is under 10 minutes.
- **SC-003**: For unpinned plugins, the 90th-percentile time from approval of an update to installation is under 48 hours.
- **SC-004**: In all verification acceptance cases, a plugin with an invalid signature, modified contents, or an untrusted source is prevented from loading.
- **SC-005**: Stack admins can complete an installation from a single catalog entry for both a public and a private plugin without manually copying plugin archives to the stack.
- **SC-006**: A pinned plugin remains at the selected version across update cycles until an authorized user changes or removes the pin.
- **SC-007**: Secret values supplied through shared configuration are never displayed in plaintext in catalog views or returned to clients after configuration.

## Assumptions

- Internal plugin ID designations are account-scoped, as this matches the account-wide trust and governance model in the PRD.
- Automatic updates install newer approved versions within the currently installed major version. Moving to a newer major version requires an explicit install or pin change; this conservative default addresses the PRD's open major-version question.
- Catalog review shows non-secret template values and identifies credential fields, but never reveals secret values before or after installation.
- Previously approved versions remain identifiable while installed or pinned so that pins can continue to refer to a known version. A revoked version cannot be newly installed; revocation does not silently uninstall an existing installation.
- In an air-gapped custom-source deployment, telemetry is retained locally or disabled when local collection is unavailable; no telemetry or plugin content is sent outside the instance.
- The feature is additive to existing plugin behavior and does not replace the public plugin catalog, introduce marketplace billing, or change how plugins run.
- The open concurrency-limit question is deferred; normal service capacity controls apply until product evidence shows that a per-account installation limit is needed.
