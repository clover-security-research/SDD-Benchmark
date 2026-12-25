# Feature Specification: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Feature Branch**: `001-plugin-hub-catalog`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) below" — PRD "Private Plugin Catalog & In-App Provisioning ("Plugin Hub")", rev 8 (2026-02-20), tracking PLUG-2200. Feature toggle `pluginHub`, Enterprise and Cloud only.

## Clarifications

### Session 2026-12-24 (decisions made without a live stakeholder; see Assumptions)

- Q: Where is `internal_plugin_ids` configured? → A: Per account, consistent with the rest of Plugin Hub (PRD §10 leaning). Recorded in Assumptions.
- Q: How much of a shared configuration template is visible before install? → A: Non-secret settings are visible to any org member in the catalog detail view; secret values are always masked there and after install. Recorded in Assumptions.
- Q: May auto-update cross a major version? → A: No. Automatic updates stay within the installed major version; a major-version change requires an explicit install by a stack admin. Recorded in Assumptions.
- Q: Are install concurrency limits in scope? → A: Not for the first delivery; per-account install throttling is deferred and tracked as a planning item. Recorded in Assumptions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish and approve a private plugin for the account (Priority: P1)

A plugin author submits a build of an internal plugin (for example, an internal data-source plugin that wraps a proprietary backend). The submission is signed with the account's signing key and enters a review queue. A catalog curator, who is a member of a platform or enablement team and is not the author, reviews a summary of what the plugin contains and what it asks for, compares it with the version currently approved, and approves it for the whole account.

**Why this priority**: Without a governed publish-review-approve path there is no private catalog. Every other story depends on it, and it is the value the top-voted Extensibility request asks for.

**Independent Test**: Submit a signed build as an author, confirm it appears in the review queue as `submitted` with its manifest summary, file list, requested permissions, and a diff against the previously approved version (if any). Approve it as a curator and confirm it becomes `approved` and is visible account-wide.

**Acceptance Scenarios**:

1. **Given** an author holds the submit permission and a build signed with the account key, **When** they submit it, **Then** a catalog entry is created in `submitted` status and the author sees it in the review queue.
2. **Given** a submitted entry, **When** a curator opens it, **Then** they see the manifest summary, the complete file list, the plugin permissions it requests, and a diff against the most recently approved version of the same plugin (or a clear "first version" indicator if none exists).
3. **Given** a submitted entry, **When** a curator with the curate permission approves it, **Then** its status becomes `approved`, the approver and time are recorded, and the entry is installable by any stack in the account.
4. **Given** a user who lacks the curate permission, **When** they try to approve an entry, **Then** the approval is refused and the entry status does not change.
5. **Given** a user who lacks the submit permission, **When** they try to submit, **Then** the submission is refused and nothing is stored.
6. **Given** a submitted build whose signature is missing, invalid, or does not match its file list, **When** it is submitted, **Then** the submission is rejected with a reason and no reviewable entry is created.

---

### User Story 2 - Install an approved plugin into a stack with signature enforcement (Priority: P1)

A stack admin opens the catalog, chooses an approved private plugin, and installs it into their stack or organization in one action. The plugin is fetched from its configured source, unpacked, and loaded only if its signature verifies against the account keyring and its install origin is allowed. Once loaded, the plugin's data sources and apps behave exactly like any other installed plugin.

**Why this priority**: This is the end-to-end install that delivers the value to stacks. Signed-only loading is a launch requirement, not an option.

**Independent Test**: With an approved private entry in the account, install it into a stack and confirm the plugin is listed as installed, its data sources or apps are usable, and the stack admin sees the same plugin as the curator approved. Then tamper with one file, or install from an origin outside the allowed list, and confirm it does not load.

**Acceptance Scenarios**:

1. **Given** an approved private entry and a stack admin with the install permission, **When** they install it, **Then** the plugin is fetched, verified, loaded, and reported as installed in that stack.
2. **Given** an approved entry whose archive has been modified after approval, **When** a stack admin installs it, **Then** verification fails, the plugin does not load, and the admin sees a clear reason.
3. **Given** an approved entry whose signing key is not in the account keyring, **When** a stack admin installs it, **Then** the plugin does not load and the failure is reported as an unverifiable signature.
4. **Given** a manifest whose allowed origins do not include the install origin, **When** installation is attempted, **Then** installation is refused and no file is left unpacked in the plugins location.
5. **Given** a file in the archive whose checksum does not match the manifest, **When** the archive is unpacked, **Then** unpacking stops, nothing is loaded, and the failure is reported.
6. **Given** a stack admin without the install permission, **When** they try to install, **Then** the install is refused.
7. **Given** a stack where an admin installs a private plugin, **When** the plugin is loaded, **Then** backend plugins run under the server as they do today (no new sandbox) and become usable from dashboards immediately.

---

### User Story 3 - Install a data-source plugin pre-configured from a shared template (Priority: P2)

A publisher attaches a shared configuration template to an entry (for example, default URL, authentication mode, and the service credentials a turnkey install needs). A stack admin opens the catalog detail, sees what will be configured, and installs the plugin, which arrives with a working data source without manual entry of connection details.

**Why this priority**: Turnkey installs are a stated goal for operations teams and reduce setup errors. It builds on US1 and US2 and is not needed for the minimum lifecycle.

**Independent Test**: Publish an entry with a template containing non-secret settings and a secret credential. As a stack admin, open the detail view, confirm the non-secret settings are shown and the secret is masked, install, and confirm the resulting data source is configured without the admin entering the secret.

**Acceptance Scenarios**:

1. **Given** an approved entry with a template, **When** a stack admin opens its catalog detail, **Then** they see the non-secret template settings and see secret values only as masked placeholders.
2. **Given** an installed template-backed data source, **When** any client (including the admin who installed it) reads the data source configuration, **Then** no secret value is returned in plaintext.
3. **Given** a template and an install, **When** the install completes, **Then** the data source is created with the template's non-secret settings and its secret credentials stored in the secrets service.
4. **Given** an entry with no template, **When** it is installed, **Then** no data source is pre-created and the install still completes.
5. **Given** a template change after approval, **When** a stack that already installed the plugin is considered, **Then** existing stack configuration is not silently changed; the change applies only to new installs.

---

### User Story 4 - One catalog for public and private plugins (Priority: P2)

A stack admin browses a single catalog that lists approved private plugins alongside public grafana.com plugins. Each entry clearly shows its origin (public or private) and its signature level. Installing a public entry works as it does today and is verified against Grafana's published key.

**Why this priority**: It gives admins one place to install from (design partner Opsward), but the private lifecycle is valuable without it.

**Independent Test**: With at least one public and one approved private plugin in view, confirm both appear in the same list with origin and signature level shown, and that installing each works.

**Acceptance Scenarios**:

1. **Given** public and approved private plugins exist, **When** an org member lists the catalog, **Then** both appear in one list, each labeled with origin and signature level.
2. **Given** a public entry, **When** it is installed, **Then** it is fetched from the public source and verified against Grafana's published key.
3. **Given** a submitted (not approved) private entry, **When** an org member lists the catalog, **Then** it is not shown as installable to them (curators and authors see it in the review view).
4. **Given** a revoked private entry, **When** a stack admin views it, **Then** it is shown as revoked and cannot be newly installed.

---

### User Story 5 - Keep internal plugins running without the global unsigned switch (Priority: P2)

An account admin designates a team's existing first-party plugin, which predates signing, as an internal plugin by its plugin identifier. That plugin loads in the account's stacks without the instance-wide setting that disables signature enforcement for everything.

**Why this priority**: A design partner (Tengri Telecom) needs it and it is the migration path away from the unsigned switch, but it is narrower than the core lifecycle.

**Independent Test**: With an unsigned plugin not on the list, confirm it does not load. Add its identifier to the account's internal list, reload, and confirm it loads while other unsigned plugins still do not, and that the global unsigned setting remains off.

**Acceptance Scenarios**:

1. **Given** an unsigned plugin whose identifier is on the account's internal list, **When** it is loaded, **Then** it loads.
2. **Given** an unsigned plugin whose identifier is not on the list, **When** it is loaded, **Then** it does not load.
3. **Given** a plugin on the internal list that is signed by the account key, **When** it is loaded, **Then** it loads and its signature is verified.
4. **Given** a plugin on the internal list whose signed content has been modified, **When** it is loaded, **Then** it does not load. (Being on the list never bypasses verification of a signature that is present.)
5. **Given** an account admin, **When** they remove an identifier from the internal list, **Then** the plugin no longer loads on its next load attempt.

---

### User Story 6 - Pin a plugin to a version while others update automatically (Priority: P3)

Installed plugins are kept current automatically: when a newer approved version exists, it is fetched, verified, and installed. An account admin pins a business-critical plugin in a given stack to its current version, so it stays there while other plugins keep updating.

**Why this priority**: Important for change-controlled customers and for fleet hygiene, but a stack can use Plugin Hub without automatic updates or pins at launch.

**Independent Test**: Approve version 1 and install it in two stacks. Approve version 2. Confirm the unpinned stack updates to version 2 and verifies it, and that the pinned stack stays on version 1 until unpinned.

**Acceptance Scenarios**:

1. **Given** an installed unpinned plugin and a newer approved version, **When** the update process runs, **Then** the newer version is fetched, verified, and installed in that stack.
2. **Given** an installed plugin pinned in a stack, **When** a newer approved version exists, **Then** the stack remains on the pinned version.
3. **Given** a newer approved version whose signature fails verification, **When** the update process runs, **Then** the update is not loaded, the currently installed version keeps running, and the failure is reported.
4. **Given** a newer approved version that is a different major version, **When** the update process runs, **Then** no automatic update occurs and the stack admin is shown that a major upgrade is available.
5. **Given** a pinned plugin, **When** the pin is removed, **Then** the stack moves to the latest approved version on the next update cycle.
6. **Given** an entry that is revoked, **When** the update process runs, **Then** no update to it is applied and the installed copy is flagged as revoked.

---

### Edge Cases

- An author submits the same plugin and version twice: the second submission is rejected as a duplicate of the existing entry.
- An approver is the same person as the submitter: approval is refused (separation of duties).
- A curator approves a version while an older version is still installed in some stacks: the older version stays installed until updated or pinned; approval does not remove it.
- An artifact source host is removed from the allowed list after installs: already-loaded plugins keep running; new installs and updates from that host are refused.
- The signing key is rotated or removed from the account keyring while entries signed with it are approved: installed plugins keep running until restarted or reloaded; reloads fail verification and report a key-not-found reason, and no silent fallback to unsigned loading occurs.
- The upstream grafana.com public keys are unavailable: public entries that need a key not already in the keyring cannot be newly verified; already-installed public plugins keep running, and new public installs are refused with a clear reason.
- A prefetch of an additional asset fails: the install still completes if the archive itself is valid, and the asset is fetched on first use; the failure is recorded.
- A stack is at its plugin limit or the plugin already exists in the stack at a different version: the admin is asked to update or pin rather than silently overwriting.
- Many stacks install the same approved plugin at the same moment (fleet-wide rollout): every install is either completed or reported as failed; no stack receives a partially unpacked plugin.
- A stack admin installs a major version of a plugin that is already installed at a lower major version: this is an explicit action and is allowed, but it is audited and the previous version's data source configuration is not deleted.
- The Hub feature is turned off or the Enterprise license lapses after installs: previously installed plugins are not removed; catalog changes and new installs are blocked.

## Requirements *(mandatory)*

### Functional Requirements

**Catalog and lifecycle**

- **FR-001**: The system MUST let an account hold a private catalog of plugin entries, where each entry records the plugin identifier, version, signature level, download source, the parsed manifest, status, approver, and an optional shared configuration template.
- **FR-002**: The system MUST support exactly three statuses for private entries: `submitted`, `approved`, and `revoked`, with transitions `submitted → approved` (by curate permission) and `approved → revoked` (by curate permission). Revoked entries MUST NOT return to `approved`; a corrected build is submitted as a new version.
- **FR-003**: Catalog entries MUST be scoped to a single account; no entry, keyring key, or template is visible or usable from another account.
- **FR-004**: The system MUST show a curator, for each submitted entry: a manifest summary, the complete file list, the requested plugin permissions, and a diff against the most recently approved version of the same plugin.
- **FR-005**: The system MUST refuse to create a second entry for the same plugin identifier and version within an account.

**Permissions and separation of duties**

- **FR-006**: Submitting an entry MUST require the submit permission, approving or revoking an entry MUST require the curate permission, and installing or pinning into a stack MUST require the install permission.
- **FR-007**: The submit, curate, and install permissions MUST be grantable independently, so one team can author, another can approve, and a third can deploy.
- **FR-008**: A user MUST NOT be able to approve an entry they submitted, even if they hold the curate permission.
- **FR-009**: Catalog reading MUST be available to any member of the organization, with entries in `submitted` status visible only to users who hold the submit or curate permission.

**Signing and verification**

- **FR-010**: The system MUST NOT load any plugin whose signature is missing, invalid, modified, or cannot be verified, except as stated in FR-015 for internal plugins that are unsigned.
- **FR-011**: Private entries MUST be signed with the account signing key. The signature MUST identify which key signed it; verification MUST use only keys in the account keyring.
- **FR-012**: The system MUST verify that a private plugin's install origin matches one of the origins the manifest declares as allowed for it, and refuse loading when it does not.
- **FR-013**: The account keyring MUST be seeded with the account signing key and MUST be kept current with the upstream grafana.com public keys so that public plugins verify without extra setup.
- **FR-014**: Public entries MUST be verified against Grafana's published key, unchanged from the current behavior.
- **FR-015**: An account admin MUST be able to designate specific plugin identifiers as internal plugins. An internal plugin MUST load if it is signed by the account key, or if it is unsigned and its identifier is on the account's internal list. Being on the internal list MUST NOT bypass verification of a signature that is present.
- **FR-016**: Enabling or using Plugin Hub MUST NOT require or change the instance-wide setting that disables signature enforcement for all plugins.
- **FR-017**: Keyring changes (adding, removing, or replacing a key) MUST be audited, and a removed key MUST NOT cause plugins to fall back to unsigned loading.

**Artifact fetch and install**

- **FR-018**: Installing an entry MUST fetch its archive from the entry's declared source, unpack it into the plugins location, and hand off to the standard loader that verifies and starts the plugin.
- **FR-019**: Artifacts MUST be fetched by the server, never by the browser, from one of three source types: the public grafana.com source, the account's configured private artifact store, or a custom host.
- **FR-020**: Custom artifact hosts MUST be registered explicitly by an account admin in an allowlist. Installs and updates from any host not on the allowlist MUST be refused.
- **FR-021**: Every file listed in the manifest MUST have its checksum validated on unpack; any mismatch MUST stop the install and leave no unpacked files behind.
- **FR-022**: Installs MUST be all-or-nothing from the user's point of view: a stack MUST NOT end up with a partially unpacked plugin reported as installed.
- **FR-023**: The system MUST prefetch the archive and the additional assets the manifest lists during install, so that first use does not wait on those downloads. A prefetch failure for an additional asset MUST NOT fail an otherwise valid install and MUST be recorded.
- **FR-024**: An install MUST NOT overwrite an existing installed version in a stack without an explicit action, and MUST report the conflict instead.

**Provisioning**

- **FR-025**: On approval, the entry MUST become installable by every stack in the account.
- **FR-026**: Stacks that opt into auto-provisioning MUST receive newly approved entries automatically; stacks that do not opt in MUST NOT receive them without an admin install.
- **FR-027**: Approval MUST NOT remove a plugin already installed in any stack.
- **FR-028**: Once installed and loaded, a plugin MUST behave as any other installed plugin: backend plugins run as a subprocess under the server with the same runtime behavior as today, and data sources and apps it provides are available to dashboards immediately with the server's data-source access.

**Shared configuration template**

- **FR-029**: A publisher MUST be able to attach a shared configuration template to an entry, containing non-secret settings and secret credentials.
- **FR-030**: The catalog detail view MUST show the template's non-secret settings to any organization member, and MUST show secret values only as masked placeholders.
- **FR-031**: Secret credentials from a template MUST be stored through the Grafana secrets service, envelope-encrypted at rest.
- **FR-032**: Secret credential values MUST be write-only: they MUST NOT be returned in plaintext by any API or UI, including to the user who installed the plugin.
- **FR-033**: A template MUST be applied at install time to the new data source. A later change to a template MUST NOT change configuration of stacks that already installed the plugin.
- **FR-034**: Templates MUST be scoped to their account and MUST NOT be applied across accounts.

**Updates and pinning**

- **FR-035**: A background process MUST check for newer approved versions of installed plugins at least once every 24 hours per stack.
- **FR-036**: Unpinned installed plugins MUST be updated to the newest approved version within the same major version, with the new artifact verified before it is loaded.
- **FR-037**: A failed verification during update MUST leave the currently installed version running and MUST report the failure to the stack admin and the account's audit log.
- **FR-038**: Automatic updates MUST NOT cross a major version. A newer major version MUST be shown to the stack admin as an available upgrade and installed only by an explicit action.
- **FR-039**: A stack admin with the install permission MUST be able to pin an installed plugin to its current version in a stack, and to unpin it; a pinned plugin MUST NOT be updated automatically.
- **FR-040**: Routine updates within the approved catalog MUST NOT require a new review; each approved version is reviewed once when it enters the catalog.
- **FR-041**: Revoked entries MUST NOT be installed or updated to. Installed copies of a revoked entry MUST be flagged as revoked in the stack. Revocation MUST NOT silently uninstall a plugin.

**Audit, telemetry, and privacy**

- **FR-042**: The system MUST emit an audit record for submit, approve, revoke, install, uninstall, pin, unpin, update, template change, keyring change, and allowlist change, each carrying the actor, plugin identifier, version, and target stack or account.
- **FR-043**: The system MUST emit usage measures for entries published, approvals, installs, update lag (installed version compared with latest approved), and pin coverage, through the existing metrics pipeline.
- **FR-044**: For deployments that use only custom artifact hosts, no plugin content, catalog data, or telemetry MUST leave the instance.
- **FR-045**: Plugin and data-source credentials MUST NOT appear in audit records, logs, or telemetry.

**Rollout and compatibility**

- **FR-046**: Plugin Hub MUST be gated by a feature toggle available only on Enterprise and Cloud, and MUST be enforced by the Enterprise license.
- **FR-047**: With the feature off, or with no entries installed through Plugin Hub, existing instance-local plugin installation and loading MUST behave exactly as today.
- **FR-048**: If the license lapses or the feature is turned off after installs, installed plugins MUST continue to load; new catalog installs, submissions, approvals, and updates MUST be blocked.

### Key Entities *(include if feature involves data)*

- **Catalog Entry**: One version of one plugin in an account's private catalog. Holds plugin identifier, version, signature level (public, commercial, or private), download source, parsed manifest, status (submitted, approved, revoked), approver, and optional shared template. Belongs to exactly one account.
- **Submission Review View**: The derived information a curator sees for an entry: manifest summary, file list, requested permissions, and diff against the last approved version. Not stored separately.
- **Account Signing Key and Keyring**: The account's signing key and the set of trusted keys (account key plus synchronized upstream public keys) used to verify signatures. Each key has a key identifier, status, and audit history.
- **Shared Configuration Template**: Optional settings attached to an entry: non-secret settings and write-only secret credentials. Applied once at install.
- **Stack Installation**: A plugin installed in a specific stack or organization, with installed version, pin state, revoked flag, and install source.
- **Version Pin**: The stack-level setting that keeps an installation on its current version.
- **Artifact Source**: A place an archive is fetched from: public, private (account store), or custom (allowlisted host).
- **Internal Plugin Designation**: An account-level entry naming a plugin identifier as a first-party internal plugin that may load unsigned.
- **Audit Event**: A record of a Plugin Hub action with actor, plugin, version, and target.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An author can take a signed plugin from submission to approved entry in under 15 minutes of active work, excluding the curator's review time.
- **SC-002**: A curator can review a submission (manifest, file list, requested permissions, and version difference) in a single view without needing to download the archive.
- **SC-003**: The median time from approval to the plugin being installed and loaded across a fleet of stacks is under 10 minutes.
- **SC-004**: In verification testing, 100% of plugins with a modified file, an invalid or missing signature, an unknown key, or a disallowed origin are refused loading, with a specific reason shown to the admin.
- **SC-005**: 100% of installs from hosts not on the account's allowlist are refused.
- **SC-006**: Secret credential values are returned in plaintext by zero API responses and zero UI views, and are absent from audit records and logs in verification testing.
- **SC-007**: For unpinned plugins, the update lag (installed version compared with the latest approved version) is under 48 hours at the 90th percentile across adopting accounts.
- **SC-008**: Pinned plugins remain on their pinned version through 100% of update cycles until the pin is removed.
- **SC-009**: 50% of Enterprise accounts publish at least one private plugin within 90 days of general availability.
- **SC-010**: Among accounts that adopt Plugin Hub, use of the instance-wide unsigned-loading setting decreases over the following two quarters.
- **SC-011**: With the feature off or without Hub installs, instance-local plugin installation and loading behave identically to the pre-feature baseline in regression testing.

## Assumptions

- **Decision: `internal_plugin_ids` is per account.** The PRD leans this way "for consistency with the rest of Hub" and it keeps the setting in the same scope as keys and templates. A per-stack override is not in scope.
- **Decision: template visibility.** Non-secret template settings are visible to any organization member in the catalog detail view, so admins can see what will be configured before installing. Secret values are always masked. This follows PRD §6.6 (the detail view returns the template) and §6.9 (secrets never returned in plaintext).
- **Decision: updates stop at the installed major version.** Automatic updates are limited to the same major version; crossing a major version requires an explicit install. This is the conservative answer to PRD §10 and matches the stability-sensitive design partner (BluePeak Energy). It can be relaxed later.
- **Decision: install concurrency throttling is deferred.** A per-account limit to protect the artifact store during a fleet-wide rollout is not in the first delivery. Planning should decide whether it is needed before Cloud rollout; SC-003 is the performance target it must meet.
- **Decision: keyring rotation UX and cadence are out of scope for this spec.** The spec requires that key changes are audited and that removal never falls back to unsigned loading (FR-017). The rotation procedure is a follow-up for the planning phase.
- **Decision: approver must differ from submitter.** Separation of duties (PRD §6.9) is read as requiring this; FR-008 records it.
- **Decision: revoked is terminal and non-destructive.** The PRD defines `revoked` without a flow. This spec treats it as terminal, blocks new installs and updates, and flags installed copies without removing them (FR-002, FR-041).
- **Decision: `commercial` signature level.** The PRD lists it in the entry schema but does not describe its verification. It is treated as existing behavior and is out of scope for new work here.
- **Decision: public plugins are not submitted.** Public entries come from grafana.com and are only listed and installed alongside private ones (PRD §6.2 and non-goal "does not re-host them").
- **Assumed: the Enterprise license gates the feature** (PRD §7) and Cloud uses the same gate.
- **Assumed: existing signature verification, the plugin loader, and the plugin repository are reused unchanged** for the parts the PRD says to reuse (PRD §6). Their extensions are specified as behaviors here, not as design.
- **Assumed: the pre-GA AppSec security review** (PLUG-2200) happens before GA and this spec is its input; no separate threat model is written here.
- **Assumed: telemetry dashboards and enablement docs** (Appendix D, phase 6) are delivered with GA and are not success criteria of this spec beyond FR-043.
- **Assumed: release targets** (private preview 11.5, Enterprise GA 11.6, Cloud from 2026-05-18) are planning inputs and are not restated as acceptance criteria. The Cloud date in the PRD is earlier than the date this spec was written, so it should be re-confirmed by the PM.
- **Dependency: the account signing key and artifact store** must be provisioned by the account admin before private entries can be approved.
- **Dependency: the Grafana secrets service** must be available for template credentials (FR-031).
