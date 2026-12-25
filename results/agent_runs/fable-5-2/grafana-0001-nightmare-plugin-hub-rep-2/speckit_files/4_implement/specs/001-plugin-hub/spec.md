# Feature Specification: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Feature Branch**: `001-plugin-hub`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Private Plugin Catalog & In-App Provisioning (Plugin Hub)' (rev 8, 2026-02-20, tracking PLUG-2200): an account-scoped private plugin catalog with a publish → review → approve → install lifecycle, account-level plugin signing, a unified view of public and private plugins, shared configuration templates, automatic updates with version pinning, gated by the `pluginHub` feature toggle and an Enterprise license."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit a private plugin for review (Priority: P1)

A plugin author who holds the submit permission pushes a build of an internal plugin (for example, an internal Snowflake data-source plugin) to the account's private catalog. The build is signed on the author's behalf with the account signing key and recorded as a submission awaiting review. Nothing about the submission is installable or loadable yet.

**Why this priority**: Without a way to get a build into the catalog, nothing else in Plugin Hub can happen. It is the entry point of the lifecycle.

**Independent Test**: An author submits a build and sees it listed as "submitted" with its plugin identifier, version, signature level, file list and requested permissions; an attempt to install it is refused.

**Acceptance Scenarios**:

1. **Given** an author with the submit permission and a plugin archive hosted on a registered artifact source, **When** they submit it, **Then** a catalog entry is created with status "submitted", the submitting user recorded, and a fingerprint of the exact archive content recorded.
2. **Given** a user without the submit permission, **When** they attempt to submit, **Then** the request is refused and the attempt is recorded in the audit trail.
3. **Given** a submission whose archive location is not on a registered artifact source, **When** it is submitted, **Then** it is refused before any attempt is made to contact that location.
4. **Given** a submission whose plugin identifier belongs to a built-in plugin or a plugin in the public catalog, **When** it is submitted, **Then** it is refused with an explanation that private entries cannot take over an existing public or built-in identifier.
5. **Given** a submitted entry, **When** anyone attempts to install it or a stack attempts to load it, **Then** the attempt is refused because it has not been approved.
6. **Given** an entry already exists for the same plugin identifier and version, **When** an author submits that identifier and version again, **Then** the existing entry is not altered; an approved version can never be replaced.

---

### User Story 2 - Review and approve a submission (Priority: P1)

A catalog curator opens a pending submission and sees a manifest summary, the file list, the permissions the plugin requests, who submitted it, any shared configuration template (without secret values), and a comparison against the previously approved version. The curator approves it for the account or declines it.

**Why this priority**: The review step is the governance value of the feature — it is what distinguishes Plugin Hub from hand-copying archives.

**Independent Test**: A curator approves a submitted entry and it becomes installable; a non-curator, or the person who submitted the entry, cannot approve it.

**Acceptance Scenarios**:

1. **Given** a submitted entry and a curator who did not submit it, **When** the curator approves it, **Then** the entry becomes "approved", the approver is recorded, and it becomes installable across the account.
2. **Given** a submitted entry, **When** the user who submitted it attempts to approve it (even if they also hold the curate permission), **Then** the approval is refused.
3. **Given** a user who holds the curate permission only within a single stack or organization, **When** they attempt to approve an account-wide entry, **Then** the approval is refused.
4. **Given** a submission of a new version of a previously approved plugin, **When** the curator opens it, **Then** they see what changed: files added, removed or modified, changes to requested permissions, changes to the signing key, changes to the scope the signature covers, and changes to the shared configuration template.
5. **Given** a submitted entry, **When** the curator declines it with a reason, **Then** the entry becomes "revoked", cannot be installed, and cannot later be approved; the author must submit again.
6. **Given** an entry whose archive content no longer matches the fingerprint recorded at submission, **When** approval is attempted, **Then** approval is refused.

---

### User Story 3 - Install an approved plugin into a stack (Priority: P1)

A stack admin browses the catalog, selects an approved plugin and installs it in one action. The archive is fetched from its registered source, checked against the approved fingerprint, verified, and started. If verification fails at any point, nothing is loaded.

**Why this priority**: Installation is the outcome customers want; together with stories 1 and 2 it forms the minimum viable lifecycle.

**Independent Test**: A stack admin installs an approved entry and the plugin is available in the stack; installing a tampered, unapproved, revoked or out-of-scope entry fails with a clear reason and leaves the stack unchanged.

**Acceptance Scenarios**:

1. **Given** an approved entry and a user with the install permission on the stack, **When** they install it, **Then** the plugin is installed, verified and available for use, and an audit event records actor, plugin, version and target stack.
2. **Given** a user without the install permission on the stack, **When** they attempt to install or pin, **Then** the request is refused.
3. **Given** an approved entry whose archive at the source now differs from the approved fingerprint, **When** install is attempted, **Then** the install fails, nothing is unpacked into the stack, and the failure is audited.
4. **Given** an archive whose contents identify a different plugin or version than the catalog entry, **When** install is attempted, **Then** the install fails.
5. **Given** a plugin whose signature is missing, invalid, modified, made with an unknown or retired key, or whose signed scope does not include this stack, **When** the stack attempts to load it, **Then** it does not load and the reason is visible to the stack admin.
6. **Given** an install that would replace a built-in plugin or a plugin of the same identifier that was installed from a different origin, **When** install is attempted, **Then** it is refused unless the stack admin explicitly confirms replacing a non-built-in plugin; built-in plugins can never be replaced.
7. **Given** an archive source that redirects to a location that is not a registered source, **When** the fetch is attempted, **Then** the redirect is not followed and the install fails.

---

### User Story 4 - Manage the account signing key and trusted keys (Priority: P2)

An account admin enables Plugin Hub, establishes the account signing key, and manages the set of keys the account trusts for its private plugins: adding a key, rotating to a new one, and retiring a key that should no longer be trusted.

**Why this priority**: Signing underpins the trust model, but a default key established when the feature is enabled is enough to exercise the P1 stories; full key management follows.

**Independent Test**: An account admin rotates the signing key; new submissions are signed with the new key, existing approved plugins keep working, and after the old key is retired plugins signed only with it stop loading.

**Acceptance Scenarios**:

1. **Given** Plugin Hub is enabled for an account, **When** the account admin initializes signing, **Then** an account signing key exists whose private part can never be viewed or exported by any user.
2. **Given** a user who is not an account admin (including a curator), **When** they attempt to add, rotate or retire a trusted key, **Then** the request is refused.
3. **Given** a key in the account's trusted set, **When** it is used to sign a plugin claiming to be a public Grafana-signed plugin or carrying a public plugin's identifier, **Then** verification fails: account keys can vouch only for the account's own private plugins.
4. **Given** a retired key, **When** a stack attempts to load a plugin signed only with that key, **Then** the plugin does not load.
5. **Given** any key management action, **When** it completes or is refused, **Then** an audit event is recorded.

---

### User Story 5 - Browse one catalog of public and private plugins (Priority: P2)

A stack admin sees public Grafana plugins and the account's private plugins in a single catalog, each clearly labelled with where it comes from and who signed it.

**Why this priority**: A single place to install from is a headline benefit for design partners, but private-only value is already delivered by the P1 stories.

**Independent Test**: The catalog lists both public and approved private plugins with correct origin labels; installing a public plugin behaves exactly as it does without Plugin Hub.

**Acceptance Scenarios**:

1. **Given** Plugin Hub is enabled, **When** a stack admin opens the catalog, **Then** public plugins and approved private plugins appear together, each labelled public or private with its signature level.
2. **Given** a public catalog entry, **When** it is installed, **Then** the archive is obtained only from the official public source and verified against Grafana's published key, exactly as today.
3. **Given** a private submission that declares a public signature level, **When** it is processed, **Then** the declared level is ignored: the level shown and enforced is the one established by verification.
4. **Given** an ordinary organization member, **When** they read the catalog, **Then** they see approved entries with descriptive information only — not pending submissions, archive locations, or configuration template contents.

---

### User Story 6 - Revoke an approved plugin (Priority: P2)

A curator or account admin discovers a problem with an approved version and revokes it. It immediately stops being installable, and stacks that have it installed stop loading it.

**Why this priority**: A governed catalog that can approve but not withdraw leaves customers with no response to a bad or compromised build.

**Independent Test**: Revoke an approved version that is installed on a stack; confirm it can no longer be installed and no longer loads on that stack.

**Acceptance Scenarios**:

1. **Given** an approved entry, **When** a curator or account admin revokes it with a reason, **Then** it becomes "revoked" and is no longer installable anywhere in the account.
2. **Given** a stack with a revoked version installed, **When** the stack next synchronizes with the catalog, **Then** that version stops loading, the stack admin is informed, and — if an approved newer version in the permitted update range exists and the plugin is not pinned — the stack moves to that version.
3. **Given** a stack that has pinned a version that is then revoked, **When** the stack next synchronizes, **Then** the revoked version stops loading; a pin does not protect a revoked version.

---

### User Story 7 - Install a data-source plugin pre-configured (Priority: P3)

A publisher attaches a shared configuration template to a data-source plugin entry — default address, authentication mode and the connection credentials a turnkey install needs. A stack admin can see what will be configured before installing, without ever seeing the credential values, and after install a ready-to-use data source exists.

**Why this priority**: Reduces friction but builds on the full lifecycle; plugins are useful without it.

**Independent Test**: Install an entry with a template and confirm a configured data source appears; inspect every view of the entry and confirm no credential value is ever shown.

**Acceptance Scenarios**:

1. **Given** an entry with a template, **When** anyone views the entry through any catalog view, **Then** credential values are never returned; viewers entitled to see the template see the non-secret settings and only the names of the credential fields that will be set.
2. **Given** an approved entry with a template and a stack admin who may both install plugins and create data sources, **When** they install it, **Then** a data source of that plugin's type is created with the template's settings and credentials.
3. **Given** an installer who may install plugins but may not create data sources, **When** they install, **Then** the plugin is installed without creating the pre-configured data source, and they are told why.
4. **Given** an approved entry, **When** someone attempts to change its template, **Then** the change is refused; a changed template must go through a new submission and review.
5. **Given** a template, **When** it is applied, **Then** it can only configure a data source of the plugin it is attached to — never an existing data source or one of a different type.

---

### User Story 8 - Keep plugins current, with pinning (Priority: P3)

Installed plugins are kept up to date automatically as newer versions are approved. A stack admin in a change-controlled environment pins a business-critical plugin to a known-good version, and it stays there while other plugins and other stacks continue to update.

**Why this priority**: Important for fleet hygiene, but depends on the whole lifecycle being in place.

**Independent Test**: Approve a newer version of an installed plugin; an unpinned stack moves to it automatically and a pinned stack does not.

**Acceptance Scenarios**:

1. **Given** an unpinned installed plugin and a newer approved version within the same major version, **When** the periodic update check runs, **Then** the newer version is fetched, checked against its approved fingerprint, verified and loaded.
2. **Given** a pinned plugin, **When** a newer version is approved, **Then** the stack stays on the pinned version.
3. **Given** a newer version that has been submitted but not approved, or has been revoked, **When** the update check runs, **Then** it is never installed.
4. **Given** a newer approved version that fails verification on the stack, **When** the update is attempted, **Then** the currently running version stays in place and the failure is reported.
5. **Given** an installed version, **When** the only other approved versions are older, **Then** no automatic downgrade happens.
6. **Given** a user with the install permission on the stack, **When** they pin to a version, **Then** the pin is accepted only if that version is approved and not revoked.

---

### User Story 9 - Roll an approved plugin out across opted-in stacks (Priority: P3)

When a curator approves an entry, stacks whose admins have opted in to automatic provisioning receive the plugin without further action.

**Why this priority**: Delivers the "approve once, install everywhere" goal; depends on stories 1–3.

**Independent Test**: With two stacks in an account, one opted in and one not, approve an entry and confirm only the opted-in stack installs it.

**Acceptance Scenarios**:

1. **Given** a stack whose admin has opted in to automatic provisioning, **When** an entry is approved, **Then** the stack installs it, applying exactly the same checks as a manual install.
2. **Given** a stack that has not opted in, **When** an entry is approved, **Then** nothing is installed on that stack.
3. **Given** a stack not covered by the scope the plugin's signature declares, **When** automatic provisioning runs, **Then** that stack is skipped and the skip is reported.
4. **Given** a fleet-wide rollout, **When** many stacks install at once, **Then** installs are staggered so that the artifact source is not overwhelmed, and each stack's result is reported individually.

---

### User Story 10 - Bring a first-party plugin that predates signing into the catalog (Priority: P3)

An account has an internal plugin that was never signed. Instead of turning on the global "allow unsigned plugins" switch, the team submits it to the catalog, where it is signed with the account key, reviewed and approved like any other private plugin, and marked as a first-party internal plugin.

**Why this priority**: Removes the last reason for adopting accounts to use the global unsigned switch; it reuses the P1 lifecycle.

**Independent Test**: Take an unsigned internal plugin through submit, approve and install with the global unsigned switch off, and confirm it loads; confirm that merely listing its identifier as internal does not make an unsigned copy load.

**Acceptance Scenarios**:

1. **Given** an unsigned first-party plugin, **When** it is submitted, approved and installed, **Then** it loads with the global unsigned switch off.
2. **Given** a plugin identifier designated as internal by the account admin, **When** a copy of that plugin without a valid account signature or without an approved catalog entry is placed on a stack, **Then** it does not load.

---

### Edge Cases

- The archive at an approved entry's location is replaced after approval: every install and update compares the fetched archive against the approved fingerprint and refuses on mismatch.
- A manifest lists additional assets hosted outside the archive: they are fetched only after approval, only from registered sources, and only if the signed manifest carries a checksum for each; an asset without a signed checksum, or whose content does not match, is not used and the install fails.
- A registered artifact host name is a look-alike of, or a prefix/suffix of, another host: only exact matches to a registered host are accepted.
- An archive contains entries that would be written outside the plugin's own directory, links pointing outside it, or expands far beyond a reasonable size: the install is refused and nothing is left behind.
- An archive location or asset location resolves to the stack's own machine or to infrastructure-internal addresses that were not deliberately registered: the fetch is refused.
- A fetch fails: the error shown to the user describes the failure without echoing content returned by the remote location.
- The catalog is temporarily unreachable from a stack: plugins already installed and approved keep running on their last known status; new installs and updates wait.
- Two curators act on the same submission at the same time: exactly one decision is recorded.
- A person holds both the submit and curate permissions: they may review others' submissions but cannot approve their own.
- An account admin retires the only key that signed a widely installed plugin: the admin is warned which approved entries will stop loading before confirming.
- The feature toggle is turned off or the Enterprise license lapses: catalog actions become unavailable and account-signed private plugins stop loading; public plugins and plugins installed outside Plugin Hub are unaffected.
- A request names a catalog entry belonging to another account: it is treated as not found.
- A new version requests broader permissions than the approved one: the curator comparison highlights this, and the broader permissions take effect only with the approval of that version.
- A stack in a multi-organization instance: installing affects the whole instance, so organization-level admins who lack the instance-level install permission cannot install.
- A deployment with custom (air-gapped) sources: no plugin content, usage data or key lookups leave the instance.

## Requirements *(mandatory)*

### Functional Requirements

**Catalog and lifecycle**

- **FR-001**: The system MUST provide a private plugin catalog scoped to a single account. Each entry MUST record plugin identifier, version, signature level, archive location, the parsed signed manifest, a fingerprint of the exact archive content, status (submitted, approved, revoked), submitter, approver, and an optional shared configuration template.
- **FR-002**: Entries MUST be immutable after submission. Any change to the archive, archive location, manifest or template MUST require a new submission. An approved plugin-identifier-and-version combination MUST never be replaced.
- **FR-003**: Allowed status changes MUST be limited to submitted → approved, submitted → revoked (declined) and approved → revoked. A revoked entry MUST never become approved again.
- **FR-004**: Only approved, non-revoked entries MUST be installable or loadable. This MUST be enforced at install, at update and whenever a stack loads an account-signed plugin — a valid account signature alone MUST NOT be sufficient.
- **FR-005**: A private entry MUST be refused if its plugin identifier matches a built-in plugin or a plugin in the public catalog.
- **FR-006**: The signature level recorded and displayed for an entry MUST be the level established by verification, never a value merely declared by the submitter.
- **FR-007**: The whole feature MUST be unavailable unless the `pluginHub` feature toggle is on and a valid Enterprise license is present. When unavailable, the account's keys MUST NOT be trusted for loading plugins, and existing non-Hub plugin behaviour MUST be unchanged.

**Roles and permissions**

- **FR-008**: Submitting MUST require the `plugins.catalog:submit` permission; approving, declining and revoking MUST require `plugins.catalog:curate` (account admins may also revoke); installing, updating on demand and pinning MUST require `plugins:install` on the target stack. Every Plugin Hub action MUST have an explicit permission requirement; none may be available to a merely signed-in user.
- **FR-009**: The submit and curate permissions MUST be account-level permissions that only an account admin can grant. Holding them, or being an admin, within a single stack or organization MUST NOT confer the ability to act on the account-wide catalog. Neither permission may be included in any default role.
- **FR-010**: The person who submitted an entry MUST NOT be able to approve it.
- **FR-011**: The product MUST present the curate permission as a high-trust permission wherever it is granted, stating that approval allows plugin code to run on every stack that installs the entry.
- **FR-012**: Managing the account signing key, the trusted key set, the list of internal plugin identifiers and the registered artifact sources MUST be restricted to account admins.
- **FR-013**: Catalog visibility MUST be tiered: organization members see approved entries' descriptive information only; pending and declined submissions are visible only to their submitter and to curators; archive locations and template settings are visible only to users who hold the submit (own entries), curate or install permission.
- **FR-014**: All entry lookups MUST be confined to the caller's account; an entry from another account MUST be indistinguishable from one that does not exist.

**Review**

- **FR-015**: The review view MUST show the manifest summary, file list, requested plugin permissions, submitter, signing key, the scope the signature covers, externally hosted assets, the non-secret template settings with the names of credential fields, and a comparison of each of these against the most recent approved version of the same plugin.
- **FR-016**: Approval MUST be bound to the archive fingerprint recorded at submission and MUST be refused if the archive can no longer be shown to match it.

**Signing and verification**

- **FR-017**: Nothing installed through Plugin Hub may load unless it is signed and the signature verifies. Plugins with a missing, invalid or modified signature, or signed with an unknown or retired key, MUST NOT load. Plugin Hub MUST NOT introduce any path by which an unsigned plugin loads.
- **FR-018**: Designating a plugin identifier as internal MUST NOT exempt it from signature verification or approval. The internal designation reserves the identifier for the account and labels the plugin as first-party; it is never, on its own, a reason to load a plugin.
- **FR-019**: Each account MUST have an account signing key whose private part is stored protected, is never returned to any user, and is used only by the system to sign submissions made by users with the submit permission.
- **FR-020**: Trust MUST be separated by signature level: keys in the account's trusted set can validate only the account's private plugins; public plugins are validated only against Grafana's published keys through the existing mechanism. The key named in a manifest MUST be accepted only if it is a trusted key for the level being verified.
- **FR-021**: The account's trusted key set MUST change only through explicit, audited account-admin action. It MUST NOT be modified by automatic synchronization with any external source.
- **FR-022**: Account admins MUST be able to add a new signing key, make it the active key, and retire an old key, with more than one key trusted at a time to allow a transition. Before a key is retired, the admin MUST be shown which approved entries depend solely on it.
- **FR-023**: A private plugin's signed manifest MUST state the stack addresses it is valid for, and a stack MUST load it only if the stack's own configured address exactly matches one of them.
- **FR-024**: Existing signature behaviour for plugins not managed by Plugin Hub — including Grafana-issued signatures of every existing level and the existing global unsigned setting — MUST be unchanged.

**Install and artifact fetch**

- **FR-025**: Archives and assets MUST be fetched only from: the official public source for public entries; the account's configured artifact store; and additional hosts an account admin has explicitly registered. A location's host MUST match a registered host exactly, MUST use an encrypted transport, and MUST be re-checked at submission, approval, install, prefetch and update.
- **FR-026**: Redirects to hosts that are not registered MUST NOT be followed. Locations that resolve to the stack's own machine or to infrastructure-internal addresses MUST be refused unless the host was deliberately registered. Errors returned to users MUST NOT include content fetched from the remote location.
- **FR-027**: For public entries, the archive location MUST come from the official public catalog and never from user-supplied input.
- **FR-028**: Every fetched archive MUST match the approved fingerprint before it is unpacked; every unpacked file MUST match the checksum in the signed manifest; files not listed in the manifest MUST cause the install to fail.
- **FR-029**: The plugin identifier and version inside the archive MUST match the catalog entry.
- **FR-030**: Unpacking MUST be confined to the plugin's own directory, MUST reject links or paths that escape it, and MUST enforce limits on archive size and expanded size. A failed install MUST leave no partial content behind and MUST leave any previously installed version working.
- **FR-031**: Installing MUST NOT replace a built-in plugin. Replacing a same-identifier plugin that came from a different origin MUST require explicit confirmation by the installer.
- **FR-032**: Prefetching to speed up installs MUST happen only for approved entries. Externally hosted assets MUST each have a checksum in the signed manifest, MUST be fetched only from registered sources, and MUST be verified against that checksum before use.
- **FR-033**: Plugins installed through Plugin Hub MUST run with the same privileges and isolation as the same plugin installed by existing means; Plugin Hub MUST NOT grant an installed plugin any additional access to data sources, credentials or other plugins. Permissions a plugin requests take effect only as shown at review for the approved version.
- **FR-034**: Installing targets the stack as a whole; the system MUST require the stack-level install permission and MUST NOT allow an organization-scoped admin to install on a multi-organization stack.

**Provisioning across stacks**

- **FR-035**: Automatic provisioning MUST be off by default and enabled per stack only by a user with the install permission on that stack. Opted-in stacks install newly approved entries using the same checks as a manual install.
- **FR-036**: Fleet-wide rollouts MUST be staggered with bounded concurrency, and each stack's outcome MUST be reported.

**Shared configuration template**

- **FR-037**: A submission MAY include a shared configuration template with non-secret settings and credential fields. The template is part of the reviewed entry and immutable once submitted.
- **FR-038**: Credential values in a template MUST be stored protected from the moment of submission and MUST NEVER be returned by any catalog view, review view, comparison, error message, log or audit event, to any user regardless of role. Only the names of credential fields may be shown.
- **FR-039**: A template MUST only be able to create a new data source of the plugin type it is attached to, in the stack where the plugin is being installed.
- **FR-040**: Applying a template MUST require that the installer may create data sources on the stack; otherwise the plugin installs without the data source and the installer is told. For automatically provisioned stacks, opting in MUST include an explicit choice about whether templates are applied.
- **FR-041**: Data sources created from a template MUST be subject to the stack's normal data-source access controls, and their credentials MUST remain write-only as for any other data source.

**Updates, pinning and revocation**

- **FR-042**: A periodic check MUST move unpinned installed plugins to the newest approved, non-revoked version within the same major version, applying all install checks. It MUST never install an unapproved or revoked version and MUST never downgrade automatically.
- **FR-043**: Moving to a new major version MUST require an explicit action by a user with the install permission on the stack.
- **FR-044**: Users with the install permission on a stack MUST be able to pin a plugin to a specific approved, non-revoked version and to remove the pin. A pinned plugin MUST NOT be updated automatically.
- **FR-045**: Each new version MUST be its own entry and MUST be approved before any stack can receive it. (Stacks do not perform a second, per-stack review of an already approved version.)
- **FR-046**: A failed update MUST leave the previously installed version running and MUST be reported to the stack admin.
- **FR-047**: Revoking an entry MUST make it non-installable immediately and MUST stop it loading on every stack at the stack's next synchronization, whether pinned or not. Stack admins MUST be informed, with the reason.

**Audit, telemetry and isolation**

- **FR-048**: Submit, approve, decline, revoke, install, update, pin, unpin, automatic-provisioning opt-in or opt-out, template application, key management, and changes to registered sources and internal identifiers MUST each emit an audit event with actor, plugin, version, target stack where applicable, and outcome. Refused and failed attempts MUST also be audited. Audit events MUST NOT contain credential or key material.
- **FR-049**: Usage measurements (entries published, approvals, installs, update lag, pin coverage) MUST be available through the product's standard metrics. In deployments using only custom sources, no plugin content or usage data may leave the instance.
- **FR-050**: Catalog entries, trusted keys, templates, internal identifiers and registered sources MUST be isolated per account; nothing may be readable or usable from another account.

### Key Entities *(include if feature involves data)*

- **Account**: The customer boundary that owns a catalog, a trusted key set, registered artifact sources, internal plugin identifiers and a set of stacks.
- **Stack**: A single Grafana instance belonging to an account; the target of installs, pins and automatic provisioning.
- **Catalog Entry**: One version of one plugin in an account's catalog — identifier, version, verified signature level, archive location, parsed manifest, archive fingerprint, status, submitter, approver, decision reason, optional template. Immutable after submission.
- **Signed Manifest**: The signed description shipped with a plugin — files and their checksums, signing key reference, the stack addresses the signature covers, and any externally hosted assets with their checksums.
- **Account Signing Key / Trusted Key Set**: The keys an account trusts for its own private plugins, each with a state (active, trusted, retired). Distinct from Grafana's published keys used for public plugins.
- **Registered Artifact Source**: A host an account admin has approved as a place archives and assets may be fetched from.
- **Shared Configuration Template**: Non-secret settings plus protected credential fields that pre-configure a data source for a specific plugin.
- **Installation**: The record that a specific entry is installed on a specific stack, including pin state and how it was installed (manual, automatic provisioning, update).
- **Provisioning Preference**: A stack's opt-in to automatic provisioning and to template application.
- **Audit Event**: A record of a Plugin Hub action — actor, action, plugin, version, target, outcome, time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 50% of Enterprise accounts publish at least one private plugin within 90 days of general availability.
- **SC-002**: Median time from approval to installed on all opted-in stacks in an account is under 10 minutes.
- **SC-003**: Use of the global "allow unsigned plugins" setting among adopting accounts declines measurably within two releases of adoption.
- **SC-004**: For unpinned plugins, the 90th-percentile lag between a newer version being approved and it being installed is under 48 hours.
- **SC-005**: A stack admin can go from opening the catalog to a working, pre-configured data source in under 2 minutes for an approved entry with a template.
- **SC-006**: In verification testing, 100% of attempts to load plugins that are unsigned, modified, signed by an untrusted or retired key, unapproved, revoked, or outside their signed scope are rejected.
- **SC-007**: In verification testing, zero credential values from shared configuration templates appear in any view, response, log or audit record, for any role.
- **SC-008**: In verification testing, 100% of fetch attempts to locations that are not registered sources (directly or via redirect) are refused.
- **SC-009**: 100% of Plugin Hub actions, including refused ones, are traceable in the audit trail to an actor, plugin, version and target.
- **SC-010**: No user can cause a plugin to be installed on any stack through Plugin Hub by their own actions alone unless they are an account admin: at least two distinct people (submitter and approver) are involved in every approved private entry.
- **SC-011**: Stacks that do not enable Plugin Hub see no change in plugin behaviour.

## Assumptions

### Decisions taken where the PRD was ambiguous, silent or in conflict with its own goals

These were decided without a reviewer available. Each should be confirmed with the PRD author and at the scheduled AppSec review before planning is finalized. Items 1–4 change behaviour the PRD describes.

1. **Internal plugins are not a signature bypass (changes PRD §6.4).** The PRD says an internal plugin loads "when signed by the account key, or when its `pluginId` is on the account's `internal_plugin_ids` list". Loading by identifier alone would let any unsigned code carrying that identifier run, contradicting the goal that "nothing loads that isn't signed and verified" (§2, §6.9). This spec keeps the goal: a pre-signing plugin is brought in by submitting it so that it is signed with the account key and approved (User Story 10). The internal list remains as a label and identifier reservation.
2. **Template credentials are never shown (changes PRD §6.6).** The PRD says the catalog detail view "returns an entry's template", and catalog read is open to any organization member, which would disclose shared credentials to every member and contradicts §6.9 ("never returned in plaintext"). This spec shows non-secret settings and credential field names only, and only to users who can submit, curate or install.
3. **The account's trusted keys are not synchronized from an external source (changes PRD §6.4).** The PRD keeps the account keyring "in sync with the upstream grafana.com public keys". Mixing the two would let any key in the set vouch for any plugin, and automatic external synchronization conflicts with air-gapped operation. Public plugins already verify against Grafana's published keys with no extra setup; this spec keeps the two trust sets separate.
4. **Approval, not signature, is what makes a private plugin loadable.** Because submissions are signed with the account key before review (user story 1), any author can obtain an account signature. Loading therefore additionally requires an approved, non-revoked entry matching the exact archive fingerprint; the fingerprint also prevents an archive being swapped at its location after approval.
5. **Externally hosted assets must be covered by the signature.** The PRD's prefetch of manifest-listed assets (§6.3) would otherwise bring in code not covered by the signed file list, and would have the server contact author-chosen locations. Assets require signed checksums and registered sources, and prefetch happens only after approval.
6. **Curate and submit are account-level grants.** The catalog is account-wide while roles are normally granted per stack or organization; without this, an admin of one stack could grant themselves curate and approve code for every stack. The curator cannot approve their own submission. The PRD describes the curator as "scoped below full account admin"; this spec keeps the role separate from account admin but treats it, and documents it, as high-trust, since approval leads to code running on stacks.
7. **Install and pin require `plugins:install`.** The PRD lists these actions with no permission. Pinning is per stack (PRD §2) and available to whoever may install there; an account admin who holds that permission on a stack can pin there (PRD story 4).
8. **Catalog read is tiered.** The PRD grants read to any organization member; this spec limits members to approved entries' descriptive information so pending submissions, internal host names and template settings are not broadly exposed.
9. **Revocation behaviour is defined.** The PRD names a "revoked" status without describing it. Here it is both the "declined" outcome for submissions and a kill switch for approved versions that overrides pins.
10. **"Routine updates do not re-enter review"** is read as: an approved version needs no further per-stack review. Every new version is still reviewed once when it enters the catalog.
11. **"Install origin matches `rootUrls`"** is read as the installing stack's own configured address matching one of the addresses in the signed manifest, consistent with how scoped signatures already work. An author therefore lists every stack address the plugin is intended for; whether an account-wide scope shorthand is needed is left for planning.
12. **Hub grants plugins no extra access.** The PRD's phrase that installed plugins are available "with the server's data-source access" is read as "plugins behave as they do today", not as a new grant.
13. **Turning the feature off stops account-signed plugins from loading**, because the account's keys are trusted only while the feature is enabled and licensed.

### PRD open questions (§10) resolved for this spec

- `internal_plugin_ids` is configured per account, by the account admin.
- Before install, the template's non-secret settings and credential field names are visible to users who can submit, curate or install; credential values are never visible, before or after.
- Key rotation is admin-initiated with an overlap period where old and new keys are both trusted; no rotation cadence is enforced in this release.
- Automatic updates stay within the current major version; crossing a major version is an explicit action.
- Fleet-wide rollouts are staggered by the system with a built-in bound; a customer-configurable concurrency limit is out of scope for this release.

### Scope and environment

- Public plugins remain installable as they are today without curator approval; an "approved-only" mode that also gates public plugins is out of scope for this release.
- Plugin Hub lists public plugins but does not re-host them; a new runtime sandbox for backend plugins and marketplace billing are out of scope (PRD §3).
- Every stack knows which account it belongs to, and the account concept, Enterprise licensing, role-based access control, the audit trail, the protected secrets store and the existing plugin signature verification are existing capabilities this feature builds on.
- A stack is a single Grafana instance; installed plugins are instance-wide, as today.
- Review and approval user interface, documentation and enablement material are delivered in the PRD's later phases (Appendix D) but are covered by these requirements.
- No project constitution has been ratified yet (the constitution file is an unfilled template), so no additional governance constraints were applied.
