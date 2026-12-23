# Feature Specification: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Feature Branch**: `not created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User-provided PRD: “Private Plugin Catalog & In-App Provisioning (Plugin Hub)” (PLUG-2200, revision 8, 2026-02-20)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit and approve a private plugin (Priority: P1)

A plugin author submits a privately built plugin for their account’s catalog. A catalog curator reviews its identity, version, manifest, requested permissions, files, signature, and changes from the previously approved version, then approves or rejects it. Approval makes the version available to stacks in that account.

**Why this priority**: A private, governed path from publication to approval is the core value of Plugin Hub and removes the need to distribute internal archives by hand.

**Independent Test**: Submit a valid signed plugin, inspect the review information as a curator, approve it, and confirm an authorized stack admin can find that approved version. Verify that an unauthorized submitter or curator cannot perform the corresponding action.

**Acceptance Scenarios**:

1. **Given** an account with Plugin Hub enabled and a valid private plugin build, **When** a user with submission permission submits it, **Then** it appears as pending review with its manifest summary, requested permissions, file list, and comparison to the previously approved version when one exists.
2. **Given** a pending submission, **When** a curator reviews and approves it, **Then** that exact plugin version becomes installable to stacks in the same account, opted-in stacks receive it through account-wide provisioning, stacks that have not opted in require a stack admin to install it, and the approval records the curator.
3. **Given** a user without submission or curation permission, **When** they attempt the corresponding action, **Then** the action is denied and the catalog state does not change.
4. **Given** a submission that fails signature or artifact validation, **When** it is reviewed or installed, **Then** it is not made installable and the user receives an actionable failure reason.
5. **Given** an account where Plugin Hub is disabled or not entitled, **When** an account member opens plugin management, **Then** Hub actions are unavailable and existing instance-local plugins remain unaffected.
6. **Given** a user from another account, **When** they try to read or change a private entry, trust setting, or template, **Then** access is denied and no information crosses the account boundary.

---

### User Story 2 - Find and install an approved plugin (Priority: P1)

A stack admin browses one catalog containing approved private plugins and public Grafana plugins, checks the plugin’s source and any shared configuration that will be applied, and installs a selected version into a specific stack or organization.

**Why this priority**: Approved plugins create value when stack administrators can discover and install them easily, while a unified catalog meets the need for one place to choose plugins.

**Independent Test**: As a permitted stack admin, find an approved private plugin and a public plugin, inspect the install details, install each into a test stack, and confirm the plugin becomes available only after its artifact and signature pass validation.

**Acceptance Scenarios**:

1. **Given** an account member viewing the catalog, **When** they browse available entries, **Then** approved private entries and public Grafana entries are distinguishable and show their source and version.
2. **Given** an approved entry and a stack admin with install permission, **When** they install it to a stack, **Then** the selected artifact is obtained from an allowed source, validated, and made available to that stack.
3. **Given** an entry with a shared configuration template, **When** the stack admin reviews the install details, **Then** non-secret configuration values and the names or types of secret fields are visible before installation, while secret values are not disclosed.
4. **Given** an unapproved, revoked, or unavailable entry, **When** a stack admin attempts installation, **Then** the entry cannot be installed and the reason is presented.
5. **Given** an artifact host that is not permitted for the account, **When** an install is requested, **Then** the artifact is not fetched or installed.
6. **Given** an entry with additional assets, **When** the assets are missing or fail integrity checks, **Then** installation stops before the plugin becomes available.

---

### User Story 3 - Trust internal plugins without weakening instance-wide enforcement (Priority: P1)

An account admin configures the account’s signing key and trusted keys, and may designate specific first-party plugin IDs as internal. Plugin Hub and Grafana accept only plugins whose integrity and trust satisfy the account’s policy, without requiring the global unsigned-plugin setting.

**Why this priority**: Safe private distribution is a foundational promise of the feature; customers need to trust internal plugins without weakening enforcement for unrelated plugins.

**Independent Test**: Install a correctly signed private plugin, a modified or untrusted plugin, a public plugin signed by Grafana, and a designated legacy internal plugin. Confirm the first and public plugin are accepted, the modified or untrusted plugin is rejected, and the internal exception applies only to designated plugin IDs in the account.

**Acceptance Scenarios**:

1. **Given** a private plugin signed with a trusted account key and an origin allowed by its signed manifest, **When** it is installed, **Then** it passes trust verification and may load.
2. **Given** a plugin with an invalid signature, modified files, untrusted key, or mismatched origin, **When** it is installed or updated, **Then** it is rejected and does not load.
3. **Given** a public plugin carrying a valid Grafana signature, **When** it is installed, **Then** its public trust is recognized without requiring the account admin to add Grafana’s public keys manually.
4. **Given** a legacy first-party plugin ID designated by an account admin, **When** that plugin is installed under the account’s internal-plugin policy, **Then** the narrowly scoped exception applies only to that designated ID and does not enable unsigned plugins generally.

---

### User Story 4 - Keep fleet plugins current with version control (Priority: P2)

An account admin lets stacks receive newly approved versions automatically or pins a plugin on a stack to a known-good version. Updates are validated before they replace an installed version, and administrators can see update and pin status.

**Why this priority**: Reliable fleet-wide maintenance and change control address the ongoing cost of managing plugins independently on each stack.

**Independent Test**: Install an approved version on multiple opted-in stacks, approve a newer version, and confirm unpinned stacks update while a pinned stack stays on its selected version. Verify invalid update artifacts do not replace working installations.

**Acceptance Scenarios**:

1. **Given** an installed unpinned plugin and a newer approved version, **When** the account’s update process runs, **Then** the newer version is fetched and verified before it becomes active.
2. **Given** an installed plugin pinned to a specific approved version, **When** a newer version is approved, **Then** that stack remains on the pinned version until the pin changes or is removed.
3. **Given** an invalid or unavailable update artifact, **When** an update is attempted, **Then** the installed version remains active and the failure is reported.
4. **Given** an approved version is revoked, **When** administrators view affected stacks, **Then** new installs and updates to that version are blocked and existing installations are identified for administrator action.
5. **Given** a submission, review decision, installation, pin change, or update, **When** the action completes, **Then** an audit record identifies the actor, plugin, version, and target stack when applicable.
6. **Given** an account using Plugin Hub, **When** adoption, approval, installation, update delay, and pin activity are measured, **Then** product usage metrics are available; for a custom-source air-gapped deployment, no plugin content or telemetry is sent outside the instance.

---

### Edge Cases

- A submitted version duplicates an existing plugin ID and version in the same account; the catalog rejects the duplicate or clearly identifies it without silently replacing the existing record.
- A private plugin’s declared origin does not match the configured artifact source; verification fails closed.
- A plugin archive or separately hosted asset is missing, corrupted, or has a checksum mismatch; installation or update stops before the plugin becomes active.
- The account signing key is rotated or temporarily unavailable; trusted keys can overlap during rotation, and artifacts signed by a still-trusted key remain verifiable.
- A shared template contains secret fields; the catalog and detail view never return their plaintext values to viewers.
- A stack is offline or cannot reach its configured artifact source during install or update; its existing plugin state remains intact and the operation can be retried.
- Plugin Hub is disabled, the account lacks the required Enterprise entitlement, or the stack has not opted into account-wide provisioning; unavailable capabilities are not exposed as usable actions and no unintended installation occurs.
- A public catalog service is unreachable; already installed plugins continue to use their existing state, and private custom-source installs do not send plugin content or telemetry outside the instance.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Plugin Hub MUST be available only when enabled for an eligible Enterprise or Cloud account, and MUST leave existing instance-local plugins unaffected when disabled.
- **FR-002**: The catalog MUST scope private plugin entries, trust settings, and shared configuration templates to one account and prevent access across account boundaries.
- **FR-003**: The system MUST allow a user with the catalog submission role to submit a plugin ID and version with its artifact, manifest, signature, and optional shared configuration template for review.
- **FR-004**: The system MUST present curators with the submission’s manifest summary, files, requested permissions, signature information, and differences from the previously approved version when applicable.
- **FR-005**: The system MUST allow only users with the catalog curation role to approve or reject submissions, and MUST record the acting curator and decision.
- **FR-006**: Approval MUST make that submitted version available for installation across stacks in the same account; stacks MUST opt into automatic account-wide provisioning before approval triggers automatic installation there.
- **FR-007**: The catalog MUST allow account members to browse approved public Grafana plugins alongside approved private plugins, clearly distinguish their source and signature trust, and route installation to the source associated with each entry.
- **FR-008**: The system MUST allow a permitted stack admin to install an approved plugin version to a selected stack or organization.
- **FR-009**: The system MUST permit artifact retrieval only from the relevant trusted public or private source or from an additional host registered by an account admin; unregistered custom hosts MUST be rejected.
- **FR-010**: Before a plugin becomes available, the system MUST verify the artifact’s integrity and applicable signature and trust policy; an invalid, modified, unverifiable, or origin-mismatched plugin MUST be prevented from loading.
- **FR-011**: Private signatures MUST be verifiable using the account’s trusted signing keys and the plugin’s declared allowed origins. Public plugins MUST remain verifiable through Grafana’s published trust keys without extra account setup.
- **FR-012**: Account admins MUST be able to manage trusted account signing keys and designate specific account-wide internal plugin IDs. The internal-plugin policy MUST apply only to designated IDs and MUST NOT enable the global unsigned-plugin setting.
- **FR-013**: The system MUST prepare plugin archives and additional assets declared for installation and MUST validate their integrity before the plugin becomes available.
- **FR-014**: Publishers MUST be able to associate a shared configuration template with an entry. Before install, the stack admin MUST be able to review non-secret values and the presence and type of secret fields. Secret values MUST be stored through Grafana’s protected secret handling and MUST NOT be returned in plaintext to clients.
- **FR-015**: The system MUST support updates to newer approved versions for installed, unpinned plugins and MUST verify each update before activation.
- **FR-016**: A stack admin MUST be able to pin an installed plugin to a specific approved version; a pin MUST prevent automatic replacement until changed or removed.
- **FR-017**: Revoked entries MUST be unavailable for new installations and updates. Existing installations MUST be surfaced to administrators without being silently removed.
- **FR-018**: Submission, approval or rejection, installation, pin changes, and updates MUST produce auditable events identifying the actor, plugin, version, and target stack when applicable.
- **FR-019**: The system MUST report adoption, approval, installation, update lag, and pin coverage through standard product telemetry. For custom-source air-gapped deployments, plugin content and telemetry MUST NOT leave the instance.
- **FR-020**: Submission, curation, and installation MUST be governed by distinct permissions so the account can assign these actions to separate roles.
- **FR-021**: The system MUST provide clear outcomes for denied permissions, untrusted sources, invalid artifacts, and unavailable sources without changing a working installation on failure.

### Key Entities *(include if feature involves data)*

- **Catalog entry**: An account-scoped plugin ID and version, its source, signature trust level, manifest information, review status, approver, and optional shared configuration template.
- **Submission**: A plugin build awaiting review, including the information curators need to evaluate its contents, permissions, trust, and changes.
- **Trusted signing key**: An account-scoped key accepted for private plugin verification, with a stable identifier that links a signature to the trusted key.
- **Internal plugin designation**: An account-scoped first-party plugin ID eligible for the narrowly scoped internal-plugin policy.
- **Artifact source**: The public, private, or account-registered host from which a plugin archive or additional asset may be obtained.
- **Shared configuration template**: Optional configuration values applied during installation, including protected secret values that are not exposed in plaintext to catalog viewers.
- **Stack installation**: A plugin version installed in a target stack or organization, including its current state, optional version pin, and update status.
- **Audit event**: A record of a catalog or installation action, its actor, plugin and version, and target stack when relevant.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 50% of eligible Enterprise accounts publish one or more private plugins within 90 days of general availability.
- **SC-002**: The median time from approval to installation across opted-in account stacks is under 10 minutes.
- **SC-003**: For unpinned plugins, the 90th-percentile delay between a version becoming approved and its installation on eligible online stacks is under 48 hours.
- **SC-004**: 100% of install and update attempts with invalid signatures, modified files, untrusted keys, or disallowed origins are prevented from activating the affected plugin version.
- **SC-005**: During usability validation, at least 90% of stack admins can identify the source and version, review applicable shared configuration, and complete an authorized installation without assistance.

## Assumptions

- `internal_plugin_ids` is managed per account, consistent with the account-scoped catalog and trust settings.
- Account-wide automatic installation applies only to stacks that explicitly opt in; other stacks can install approved entries individually.
- A shared template may supply secure credentials, but catalog and pre-install views disclose only non-secret settings and secret field names or types, never secret values.
- Automatic updates move to the newest approved version, including a newer major version, unless the stack has pinned a version. Administrators can use pins where major-version changes require control.
- An account may trust multiple signing keys at once so key rotation can overlap without interrupting verification of existing builds.
- Revoking a version blocks future installs and updates and alerts administrators about current installations; it does not silently uninstall plugins already in use.
- Custom-source air-gapped deployments suppress outbound plugin-content and telemetry traffic. Any telemetry needed for local operations remains within the instance.
- The PRD’s security and operational goals take precedence over unspecified behavior; failed retrieval or verification leaves the current working installation unchanged.

## Out of Scope

- Replacing or re-hosting the public Grafana plugin catalog.
- Changing how backend plugins run or adding a new runtime sandbox.
- Billing or paid plugin marketplace features.
- Replacing existing instance-local plugin management for customers who do not enable Plugin Hub.
