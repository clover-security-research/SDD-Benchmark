# Feature Specification: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Feature Branch**: `001-plugin-hub`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD *Private Plugin Catalog & In-App Provisioning ("Plugin Hub")* (rev 8, 2026-02-20, tracking PLUG-2200): an account-scoped private plugin catalog with a publish → review → approve → install lifecycle, account-level plugin signing that preserves the signed-only loading guarantee, a single catalog view that also lists public grafana.com plugins, fleet-wide provisioning for stacks that opt in, shared configuration templates so data-source plugins install pre-configured, and automatic updates with per-stack version pinning. Gated by the `pluginHub` feature toggle and an Enterprise license."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit an internal plugin for review (Priority: P1)

A plugin author on a customer's engineering team has built an internal plugin (for example, a data-source plugin that wraps a proprietary backend). They sign the build with their account's signing key and submit that specific version to their account's private catalog. The submission is recorded as awaiting review, and the author can see its status.

**Why this priority**: Nothing else in Plugin Hub can happen until a private plugin version exists in the catalog. This is the entry point of the whole lifecycle and, together with Story 2 and Story 3, forms the minimum viable product.

**Independent Test**: With Plugin Hub enabled, a user holding only the submit permission submits a correctly signed plugin version and sees it listed as "submitted"; a user without the permission, or a submission with a missing, invalid, or wrong-account signature, is rejected with a clear reason.

**Acceptance Scenarios**:

1. **Given** Plugin Hub is enabled and the user holds the submit permission, **When** they submit a plugin version signed with a key in their account's trusted keyring from a permitted artifact source, **Then** a catalog entry is created with status "submitted", attributed to them, and visible to them and to curators.
2. **Given** a submission whose signature is missing, invalid, made with a key that is not an active account signing key, or whose files do not match the signed file list, **When** it is submitted, **Then** it is rejected, no entry is created, and the author is told why.
3. **Given** a submission whose plugin identifier belongs to a public grafana.com plugin or a plugin built into Grafana, **When** it is submitted, **Then** it is rejected because private entries cannot take over an existing public identity.
4. **Given** a user without the submit permission, **When** they attempt to submit, **Then** the request is denied and nothing is recorded in the catalog.
5. **Given** a version of a plugin that already exists in the account catalog, **When** the same plugin identifier and version is submitted again, **Then** the submission is rejected; changed content requires a new version.

---

### User Story 2 - Review and approve a submission (Priority: P1)

A catalog curator on the platform team opens a pending submission and sees what they need to make a decision: a summary of the signed manifest, the list of files, the permissions the plugin requests, any shared configuration template (without secret values), and what changed compared with the previously approved version. They approve it for the account, or decline it.

**Why this priority**: The review step is the governance value of the feature. Without it, the catalog is just a file share.

**Independent Test**: A curator who did not author the submission approves it and the entry becomes installable account-wide; a non-curator, or the submission's own author, cannot approve it.

**Acceptance Scenarios**:

1. **Given** a submitted entry, **When** a curator opens it, **Then** they see the manifest summary, file list, requested plugin permissions, the non-secret parts of any configuration template plus the names of the secret fields it sets, and a comparison with the previously approved version (or an indication that this is the first version).
2. **Given** a submitted entry authored by someone else, **When** a curator approves it, **Then** the entry's status becomes "approved", the approver is recorded, and the entry becomes installable by stacks in the same account.
3. **Given** a submitted entry, **When** the person who submitted it attempts to approve it (even if they also hold the curator permission), **Then** the approval is refused.
4. **Given** a user without the curator permission, **When** they attempt to approve or revoke an entry, **Then** the request is denied.
5. **Given** an approved entry, **When** a curator revokes it, **Then** it can no longer be installed or selected as an update target, and stacks that have it installed are shown that the version was revoked.
6. **Given** an approved entry, **When** anyone attempts to change its artifact, its source location, or its configuration template, **Then** the change is refused; any such change requires a new version that goes through review.

---

### User Story 3 - Install an approved plugin into a stack (Priority: P1)

A stack admin browses a single catalog that shows the account's approved private plugins next to public grafana.com plugins, picks one, and installs it in one action. The plugin is fetched, verified, and started without the admin copying files or weakening signature enforcement.

**Why this priority**: Installation is the outcome customers are paying for; it completes the minimum lifecycle and replaces hand-copying archives and the global "allow unsigned plugins" switch.

**Independent Test**: A stack admin installs an approved private plugin and it loads and is usable; attempts to install a submitted or revoked entry, an entry from another account, an artifact that differs from what was approved, or an artifact from an unregistered source all fail and leave nothing loaded.

**Acceptance Scenarios**:

1. **Given** an approved private entry and a user holding the install permission on the stack, **When** they install it, **Then** exactly the reviewed artifact is fetched, its signature and file checksums are verified, and the plugin loads and becomes usable in that stack.
2. **Given** an entry that is "submitted" or "revoked", **When** an install is requested, **Then** the install is refused.
3. **Given** an approved entry whose fetched artifact is not identical to the artifact that was reviewed, **When** an install is attempted, **Then** the install fails, nothing from the artifact is loaded or left in place, and the mismatch is recorded.
4. **Given** an entry whose source is not the public catalog source, the account's configured artifact store, or a host the account admin has registered, **When** an install is attempted, **Then** no fetch is made and the install is refused.
5. **Given** a user without the install permission on the stack, **When** they attempt to install or pin, **Then** the request is denied.
6. **Given** the combined catalog view, **When** a stack admin browses it, **Then** each entry clearly shows whether it is public (verified by Grafana) or private (verified by the account), and private and public entries can never share a plugin identifier.
7. **Given** a stack that has opted into auto-provisioning, **When** a curator approves an entry, **Then** the plugin is installed on that stack without further action; stacks that have not opted in are unaffected.

---

### User Story 4 - Turnkey install with a shared configuration template (Priority: P2)

A publisher attaches a shared configuration template to a data-source plugin version so that it arrives pre-wired: default address, authentication mode, and the connection credentials needed. A stack admin can see what the install will configure before installing, and after installing the data source works immediately — without the credentials ever being shown to anyone.

**Why this priority**: It removes the largest remaining source of install friction and is a stated need for design partners, but the catalog is useful without it.

**Independent Test**: Install an approved entry that has a template; a working pre-configured data source appears in the stack. Every catalog view, for every role, shows the template's non-secret settings and only the names of its secret fields, never their values.

**Acceptance Scenarios**:

1. **Given** an approved entry with a template, **When** a stack admin views the entry before installing, **Then** they see the non-secret settings and the names of the secret fields that will be set, and no secret values.
2. **Given** any user who can read the catalog (including curators, authors, and ordinary org members), **When** they retrieve an entry by any means the catalog offers, **Then** template secret values are never included.
3. **Given** an approved entry with a template, **When** a stack admin installs it, **Then** a data source is created in that stack with the template's settings and credentials, and it is ready to use.
4. **Given** a data source created from a template, **When** a user views or edits it in the stack, **Then** its secrets are not readable, and the connection settings the credentials are sent to cannot be redirected by stack users.
5. **Given** a submitted entry with a template, **When** it is stored, **Then** its secret values are protected at rest in the same way as other Grafana data-source credentials and do not appear in logs, audit events, or usage telemetry.

---

### User Story 5 - Stay current, with pinning for change-controlled stacks (Priority: P2)

Installed plugins are kept up to date automatically: when a newer version of an installed plugin is approved, stacks move to it. An admin of a change-controlled stack pins a business-critical plugin to a known-good version, and that stack stays put until the pin is removed.

**Why this priority**: Fleet currency and change control are core goals, but they build on the install flow and can ship after it.

**Independent Test**: With version A installed on two stacks and one of them pinned, approve version B; the unpinned stack moves to B after verification, the pinned stack stays on A.

**Acceptance Scenarios**:

1. **Given** an unpinned installed plugin and a newer approved version within the same major version, **When** the periodic update check runs, **Then** the newer version is fetched, verified exactly as a fresh install would be, and loaded.
2. **Given** a plugin pinned to a version on a stack, **When** newer versions are approved, **Then** that stack stays on the pinned version and shows that newer versions are available.
3. **Given** a newer version that is only "submitted", is "revoked", or fails verification, **When** the update check runs, **Then** it is not installed and the currently installed version keeps running.
4. **Given** a newer approved version that crosses a major version, **When** the update check runs, **Then** it is not installed automatically; a stack admin can choose to install it.
5. **Given** an installed version that has been revoked and a newer approved version exists, **When** the update check runs on an unpinned stack, **Then** the stack moves to the newest approved version.
6. **Given** a user holding the install permission on a stack, **When** they pin or unpin a plugin, **Then** the change applies only to that stack and is recorded.

---

### User Story 6 - Manage account signing and trusted sources (Priority: P3)

An account admin enables Plugin Hub for the account, establishes the account signing key, manages which keys are trusted for the account's private plugins, and registers any additional artifact hosts (for example, an air-gapped internal artifact store).

**Why this priority**: Required for a real deployment, but a first working slice can operate with a single pre-established account key and the default sources.

**Independent Test**: An account admin adds a signing key and an artifact host; submissions signed with that key from that host are accepted. After the key is revoked or the host removed, new submissions and installs relying on them are refused.

**Acceptance Scenarios**:

1. **Given** an account admin, **When** they establish or add an account signing key, **Then** the key becomes trusted for verifying that account's private plugins only.
2. **Given** an account admin, **When** they revoke a signing key, **Then** new submissions signed with it are rejected and plugins signed only with it no longer pass verification on install, update, or load.
3. **Given** an account admin, **When** they register or remove an additional artifact host, **Then** installs and prefetches from that host are permitted or refused accordingly.
4. **Given** any user who is not an account admin (including curators), **When** they attempt to change signing keys, the trusted keyring, or registered hosts, **Then** the request is denied.
5. **Given** an account that uses only custom artifact hosts in an isolated network, **When** Plugin Hub operates, **Then** no plugin content, catalog data, or usage telemetry is sent outside the instance, and no outside service is contacted to refresh keys.

---

### Edge Cases

- **Feature disabled or unlicensed**: When the `pluginHub` toggle is off or the license does not include the feature, every Plugin Hub capability is unavailable and behaves as if it did not exist; existing locally installed plugins are unaffected.
- **Signature level is claimed, not proven**: A submission that declares itself Grafana-signed or commercially signed but is actually signed by an account key (or the reverse) is rejected; the level shown in the catalog always reflects what verification established.
- **Key identifier collision**: A manifest that names a key identifier matching a Grafana key while being signed by an account key (or vice versa), or naming a key from another account, fails verification.
- **Artifact changed after approval**: The content behind an entry's source location is replaced after review; install and update detect the difference and refuse.
- **Source redirects or resolves elsewhere**: A permitted host redirects to, or resolves to, a location that is not permitted (including the instance's own internal network or cloud metadata services); the fetch is refused.
- **Manifest lists extra assets on other hosts**: Additional assets named in a manifest point to hosts that are not permitted sources; they are not fetched, and the submission is flagged to the curator.
- **Unsafe archive contents**: An archive contains entries that would be written outside the plugin's own directory, links pointing outside it, files not covered by the signed file list, or is unreasonably large when unpacked; the install is refused and nothing is left behind.
- **Legacy unsigned first-party plugin**: A team's plugin that predates signing is listed as an internal plugin but has no valid account signature; it does not load until it is signed with the account key.
- **Install origin mismatch**: A privately signed plugin whose signature is scoped to other Grafana addresses than the stack it is being installed on is refused.
- **Update fails midway**: A download, verification, or start-up failure during an update leaves the previously installed version running and reports the failure.
- **Fleet-wide rollout load**: An approval triggers installs across many opted-in stacks; installs are spread out so the artifact store and stacks are not overwhelmed, and each stack's result is reported individually.
- **Pinned version revoked**: A stack is pinned to a version that is later revoked; the pin is not silently overridden, and the stack and account admins are prominently warned.
- **Cross-account access**: A user of one account requests, approves, or installs an entry belonging to another account by guessing its identifier; the entry is treated as non-existent.
- **Concurrent decisions**: Two curators act on the same submission at once, or an entry is revoked while an install of it is in flight; exactly one decision is recorded and a revoked entry is not loaded.
- **Template for a non-data-source plugin**: A template attached to a plugin that does not provide a data source is rejected at submission.
- **Downgrade attempts**: Automatic updates never move a stack to a lower version than the one installed.

## Requirements *(mandatory)*

### Functional Requirements

**Availability & scoping**

- **FR-001**: Plugin Hub MUST be available only when the `pluginHub` feature toggle is enabled and the instance's license includes the feature; otherwise every Plugin Hub action and view MUST be unavailable and MUST have no effect on plugin loading.
- **FR-002**: Existing locally installed plugins and the existing public-plugin install experience MUST continue to work unchanged whether Plugin Hub is on or off.
- **FR-003**: The catalog, signing keys, trusted keyring, registered artifact hosts, internal-plugin designations, and configuration templates MUST be scoped to a single account; no data or trust decision of one account may be read, used, or affected by another account. Requests that reference another account's entries MUST behave as if the entry does not exist.

**Catalog & lifecycle**

- **FR-004**: The catalog MUST record, per entry: plugin identifier, version, verified signature level, artifact source location, a fingerprint of the exact artifact, the parsed signed manifest, lifecycle status, submitter, approver, timestamps of each transition, and an optional shared configuration template.
- **FR-005**: An entry's lifecycle status MUST be one of submitted, approved, or revoked. Permitted transitions are: submitted → approved, submitted → revoked (declined), and approved → revoked. Revoked is final.
- **FR-006**: Users holding the submit permission MUST be able to submit a plugin version for review. A plugin identifier and version pair MUST be unique within an account.
- **FR-007**: At submission, the system MUST retrieve the artifact from its declared source (subject to FR-020 to FR-023), verify its signature (FR-027 to FR-032), record the artifact's fingerprint, and reject the submission if any check fails. The signature level stored on the entry MUST be the level established by verification, never a value supplied by the submitter.
- **FR-008**: Private entries MUST NOT use a plugin identifier that belongs to a public grafana.com plugin or to a plugin built into Grafana. If a private identifier later collides with a newly published public plugin, the two MUST remain visibly distinct and the private entry MUST never be installed in place of the public one or vice versa.
- **FR-009**: Once submitted, an entry's artifact, artifact source location, manifest, and configuration template MUST be immutable. Any change requires a new version that goes through review.
- **FR-010**: Submitted (not yet approved) and revoked entries MUST be visible only to their submitter, curators, and account admins. Approved entries MUST be readable by any signed-in member of an organization in the account.

**Review & approval**

- **FR-011**: Curators MUST be shown, for each submission: a manifest summary, the file list, the permissions the plugin requests, whether it includes a server-side (backend) component, the artifact source and any additional asset locations, the non-secret template settings and the names of secret fields the template sets, and a comparison against the most recently approved version of the same plugin.
- **FR-012**: Only users holding the curator permission MUST be able to approve, decline, or revoke entries.
- **FR-013**: The user who submitted an entry MUST NOT be able to approve that same entry, regardless of the permissions they hold.
- **FR-014**: Approval MUST apply to the exact artifact fingerprint and template that were reviewed, and MUST record who approved and when.
- **FR-015**: Revoking an entry MUST immediately prevent new installs of, and updates to, that version; stacks that have it installed MUST be clearly informed, as MUST the account's admins.
- **FR-016**: The product and its documentation MUST make explicit that approving a plugin authorizes its code to run on every stack that installs it, including server-side code with the access described in FR-026, so that the curator permission is granted with that understanding.

**Install & artifact fetch**

- **FR-017**: Only users holding the install permission for a stack MUST be able to install a catalog entry into that stack, change that stack's auto-provisioning choice, or pin and unpin plugins on that stack. Each such action MUST affect only the stack it is made on.
- **FR-018**: Only entries with status approved MUST be installable through Plugin Hub; this applies equally to manual installs, auto-provisioning, and automatic updates.
- **FR-019**: At install and update time the system MUST confirm the fetched artifact is identical to the one that was reviewed (FR-014), validate every file against the signed manifest's checksums, and verify the signature before any part of the plugin is loaded or started. On any failure, nothing from the artifact may be loaded or left in place, and any previously installed version MUST keep running.
- **FR-020**: Artifacts MUST be fetched only from: the public grafana.com plugin source (public entries), the account's configured artifact store (private entries), or additional artifact hosts that an account admin has registered. A fetch to any other location MUST NOT be attempted.
- **FR-021**: Source checks MUST be made against the exact host of the location actually contacted, over an encrypted connection, and MUST be re-applied to every redirect. A permitted host name MUST NOT be usable to reach the instance's own machine, private or link-local network ranges, or cloud metadata services unless an account admin has explicitly registered that host as an internal artifact store.
- **FR-022**: Prefetching (warming the archive and any additional assets a manifest lists) MUST obey the same source rules as installs (FR-020, FR-021), MUST NOT expose fetched content or fetch error detail to the submitter beyond a pass/fail reason, and MUST NOT cause any fetched content to be loaded, executed, or served to users before the entry is approved and verified.
- **FR-023**: Additional assets listed in a manifest MUST be covered by the same integrity guarantee as the archive (each asset matches a checksum in the signed manifest) before being served or used; assets that are not covered or do not match MUST be discarded.
- **FR-024**: Unpacking MUST refuse archives whose contents would be written outside the plugin's own directory, that contain links pointing outside it, or that exceed reasonable size limits.
- **FR-025**: For stacks whose admin has opted into auto-provisioning, approval of an entry MUST cause it to be installed on those stacks, subject to all the same checks as a manual install. Stacks that have not opted in MUST NOT receive installs they did not request. Fleet-wide installs MUST be rate-limited per account and report a per-stack outcome.
- **FR-026**: Plugins installed through Plugin Hub MUST run exactly as plugins installed by other means do today (no new isolation and no additional privilege).

**Signing & verification**

- **FR-027**: No plugin MUST load unless it carries a valid signature that verifies against a key trusted for its signature level. Plugin Hub MUST NOT introduce any path by which an unsigned, invalidly signed, or modified plugin loads; in particular, being listed as an internal plugin MUST NOT substitute for a valid signature.
- **FR-028**: Public (Grafana and commercial level) plugins MUST be verified only against Grafana's published keys, exactly as today. Private plugins MUST be verified only against active signing keys of the account they belong to. A key trusted for one level or account MUST NOT be accepted for another, whatever key identifier the manifest names.
- **FR-029**: Private-level verification MUST: locate the key named in the manifest among the account's active signing keys, verify the detached signature over the manifest's file list, confirm every file matches its listed checksum and no unlisted files are present, and confirm the Grafana address the plugin is being installed on matches one of the addresses the signature is scoped to.
- **FR-030**: Accounts MUST have a first-class way to sign their own plugins with the account signing key, including existing first-party plugins that predate signing, so that the global "allow unsigned plugins" switch is not needed. Use of the signing capability MUST be restricted to people the account admin authorizes and MUST be audited; the secret part of the signing key MUST NOT be retrievable through the product by anyone.
- **FR-031**: Account admins, and only account admins, MUST be able to establish, add, retire, and revoke account signing keys and view the trusted keyring. Retired keys MUST stop being accepted for new submissions; revoked keys MUST stop being accepted for any verification, including load of already installed plugins.
- **FR-032**: Refreshing Grafana's published keys MUST follow the instance's existing key-refresh behaviour and settings, MUST only ever affect the set of keys trusted for public levels, and MUST NOT occur for deployments configured as isolated from outside networks.
- **FR-033**: An account admin MUST be able to designate plugin identifiers as first-party internal plugins. The designation is descriptive (labelling and filtering in the catalog) and reserves the identifier for the account; it MUST NOT relax signature, review, or approval requirements.

**Shared configuration template**

- **FR-034**: A submitter MUST be able to attach a shared configuration template to a data-source plugin version, containing non-secret settings (such as default address and authentication mode) and secret connection credentials.
- **FR-035**: Template secret values MUST be write-only: they MUST be protected at rest using Grafana's existing credential protection, and MUST never be returned in any catalog listing, entry detail, review view, comparison, error message, log, audit event, or telemetry, to any role. Views MAY show only the names of secret fields and whether they are set.
- **FR-036**: The entry detail view MUST let anyone permitted to read the entry see the template's non-secret settings and secret field names before install.
- **FR-037**: Installing an entry with a template MUST create a ready-to-use data source in the stack with the template's settings and credentials. That data source MUST be managed by Plugin Hub: stack users MUST NOT be able to read its secrets or change the destination its credentials are sent to.
- **FR-038**: A template MUST be part of what is reviewed and approved (FR-011, FR-014) and MUST be immutable afterwards (FR-009).
- **FR-039**: Revoking an entry or removing a Hub-installed plugin from a stack MUST allow the template-created data source and its stored credentials on that stack to be removed.

**Updates & pinning**

- **FR-040**: The system MUST periodically check, for each Hub-installed plugin on each stack, whether a newer approved version exists, and for unpinned plugins install the newest approved version within the same major version, applying every check in FR-018 to FR-024.
- **FR-041**: Each version MUST be individually reviewed and approved before it can be an update target; an update MUST NOT be offered or installed on the strength of an earlier version's approval.
- **FR-042**: Users holding the install permission on a stack MUST be able to pin a plugin to a specific approved version on that stack and to remove the pin. A pinned plugin MUST stay on its pinned version.
- **FR-043**: Automatic updates MUST NOT cross a major version, MUST NOT downgrade, and MUST leave the installed version running if the update fails for any reason.
- **FR-044**: When an installed version is revoked, unpinned stacks MUST move to the newest approved version if one exists; where none exists, or the stack is pinned to the revoked version, the stack MUST keep its state and prominently warn stack and account admins.

**Permissions, audit & telemetry**

- **FR-045**: Submitting, curating (approve, decline, revoke), and installing (install, pin, auto-provisioning opt-in) MUST be three distinct permissions that can be granted independently. Every Plugin Hub action MUST require a permission; none may be available to a merely signed-in user except reading approved entries (FR-010).
- **FR-046**: Managing signing keys, the trusted keyring, registered artifact hosts, and internal-plugin designations MUST be limited to account admins and MUST NOT be implied by the curator permission.
- **FR-047**: Submit, approve, decline, revoke, install, uninstall, pin, unpin, update, auto-provisioning changes, signing operations, key changes, and artifact-host changes MUST each produce an audit record carrying who acted, the plugin, the version, the target stack where applicable, the outcome, and — for refusals on security grounds — the reason. Audit records MUST NOT contain secret values.
- **FR-048**: The system MUST report usage measures — entries published, approvals, installs, update lag, and pin coverage — through Grafana's existing metrics reporting, without plugin content or secret values, and MUST NOT send any of it outside the instance for deployments configured as isolated.

### Key Entities *(include if feature involves data)*

- **Account**: The customer-level boundary that owns a catalog, signing keys, trusted sources, and one or more stacks. All Plugin Hub data and trust is confined to it.
- **Stack**: A single Grafana deployment/organization within an account into which plugins are installed. Holds its own auto-provisioning choice, installed plugins, and pins.
- **Catalog Entry**: One version of one plugin in an account's catalog. Has plugin identifier, version, verified signature level, artifact source location, artifact fingerprint, parsed manifest, status (submitted / approved / revoked), submitter, approver, and optional configuration template.
- **Signed Manifest**: The signed description shipped with a plugin: the files and their checksums, the signing key it names, the Grafana addresses the signature is scoped to, and any additional asset locations.
- **Account Signing Key**: A key belonging to one account, used to sign and verify that account's private plugins. Has a state (active / retired / revoked).
- **Trusted Keyring**: The keys trusted for verification, partitioned by purpose: Grafana's published keys for public levels, and each account's own keys for that account's private plugins.
- **Artifact Source**: A location plugins may be fetched from: the public grafana.com source, the account's configured artifact store, or an admin-registered additional host.
- **Shared Configuration Template**: Optional, per-entry pre-configuration for a data-source plugin: non-secret settings and write-only secret credentials.
- **Installation**: The record that a specific entry is installed on a specific stack, including whether it arrived manually, via auto-provisioning, or via update.
- **Pin**: A per-stack instruction to hold a plugin at a specific approved version.
- **Internal Plugin Designation**: An account admin's labelling of a plugin identifier as first-party; reserves the identifier and has no effect on verification.
- **Audit Record**: An immutable record of a Plugin Hub action: actor, plugin, version, target stack, outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 50% of Enterprise accounts publish at least one private plugin within 90 days of general availability.
- **SC-002**: The median time from approval to the plugin being installed on all opted-in stacks in an account is under 10 minutes.
- **SC-003**: Among adopting accounts, use of the global "allow unsigned plugins" switch declines measurably within two quarters of adoption, and no adopting account needs it for a plugin distributed through Plugin Hub.
- **SC-004**: For unpinned plugins, 90% of installations are on the latest eligible approved version within 48 hours of its approval.
- **SC-005**: A stack admin can go from finding an approved plugin in the catalog to having it installed and, where a template exists, a working data source, in under 2 minutes without leaving the product or handling files.
- **SC-006**: A curator can reach an approve-or-decline decision on a submission using only the information shown in the review view, without having to download or unpack the plugin themselves.
- **SC-007**: In testing, 100% of attempts to load a plugin that is unsigned, invalidly signed, modified after signing, signed with a key from the wrong trust group or account, or different from the artifact that was approved are refused.
- **SC-008**: In testing, 0 template secret values are retrievable by any role through any catalog view, review view, log, audit record, or usage report.
- **SC-009**: In testing, 100% of fetch attempts to locations outside the permitted artifact sources — including via redirects and manifest-listed assets — are refused without a request reaching the unpermitted location.
- **SC-010**: 100% of submit, approve, revoke, install, pin, and update actions can be traced to an actor, plugin, version, and target stack in the audit trail.
- **SC-011**: Pinned plugins have a 0% unintended-version-change rate: no pinned stack changes version without the pin being removed by an authorized person.

## Assumptions

### Scope and context

- "Account" means the customer-level grouping of one or more stacks; "stack" corresponds to a Grafana deployment/organization. For a single self-managed instance, the account is that instance and its organizations are its stacks.
- Plugin Hub is additive. Public grafana.com plugins remain installable under today's rules and permissions; Plugin Hub lists them alongside private entries but does not re-host them, does not put them through the curator review, and does not change how they are verified. Restricting stacks to an "approved-only" set of public plugins is out of scope for this specification.
- Automatic updates and pinning in this specification apply to plugins installed through Plugin Hub's private catalog; update behaviour for public plugins is unchanged.
- Out of scope, per the PRD: replacing the public catalog, a new runtime sandbox for backend plugins, and marketplace billing or paid plugins. Documentation, the enablement guide, and telemetry dashboards are delivered alongside but are not specified here.
- Names fixed by the PRD and carried forward for planning: feature toggle `pluginHub`; permissions `plugins.catalog:submit`, `plugins.catalog:curate`, and the existing `plugins:install`; settings `plugin_hub.allowed_hosts` (additional artifact hosts) and `internal_plugin_ids`; entry statuses `submitted`, `approved`, `revoked`; signature levels `grafana`, `commercial`, `private`; operations for submit, approve, list, detail, install, and pin under a `plugin-hub` area of the product's programmatic interface. The existing plugin loading and signature verification behaviour is reused and extended rather than replaced.
- Delivery follows the PRD's phases (catalog and submit; signing and keyring; install and fetch; review and provisioning; templates; updates and pinning; docs and telemetry). User story priorities above reflect value order, not a change to that phasing.

### Decisions where the PRD was silent or left a question open

- **`internal_plugin_ids` scope** (PRD open question): per-account, consistent with the rest of Hub.
- **Template visibility before install** (PRD open question): non-secret settings and the names of secret fields are visible before install; secret values are never visible, before or after.
- **Keyring rotation** (PRD open question): rotation is a manual account-admin action with no enforced cadence; multiple active keys are allowed so old and new keys can overlap; keys can be retired (no new submissions) or revoked (no verification at all).
- **Auto-update across major versions** (PRD open question): automatic updates stop at the latest approved version within the installed major version; crossing a major version is an explicit stack-admin action.
- **Install concurrency limit** (PRD open question): yes — fleet-wide installs are rate-limited per account; the exact limit is a planning detail.
- **Who may install and pin**: the PRD lists install and pin operations without a permission. Both require the install permission on the target stack. An account admin pins a plugin (PRD user story 4) by holding that permission on the stack concerned.
- **Who may opt a stack into auto-provisioning**: a holder of the install permission on that stack. Default is opted out.
- **Declining a submission**: the PRD defines no "rejected" status; declining moves a submitted entry to `revoked`, keeping the PRD's three statuses.
- **Effect of revocation on installed copies**: revocation blocks new installs and updates and warns admins; it does not forcibly unload a running plugin, to avoid an outage caused by a single curator action. Emergency removal is done by uninstalling, or by revoking the signing key.
- **Visibility of unapproved entries**: limited to the submitter, curators, and account admins, since unapproved content has not been vetted for the wider organization.
- **Where signing happens**: plugins arrive at submission already signed with an account key (typically from the author's release pipeline using the account's signing capability); Plugin Hub verifies rather than signs on the submitter's behalf at submission time.

### Decisions that tighten or depart from the PRD text

Each of these resolves a place where the PRD's design, read literally, would contradict the PRD's own goals and security commitments (§2 "nothing loads that isn't signed and verified"; §4 curator "scoped below full account admin"; §6.9 signed-only loading, credential handling, account isolation, artifact integrity). They should be confirmed in the scheduled AppSec review.

- **Internal plugins still require a signature (PRD §6.4 "Internal").** The PRD says an internal plugin loads when signed by the account key *or* when its identifier is on `internal_plugin_ids`. The second branch would let unsigned code load on the strength of an identifier alone, which anyone able to place or submit a plugin under that identifier could exploit, and it contradicts the signed-only guarantee. This specification keeps the designation but makes it descriptive only (FR-027, FR-033). The design partner need — a first-party plugin that predates signing — is met by signing that plugin with the account key (FR-030), which needs no rebuild of the plugin.
- **Template secrets are never returned by the catalog (PRD §6.6, Appendix C).** The PRD has the catalog detail view return the template, including connection credentials, to any org member. This specification returns only non-secret settings and secret field names (FR-035, FR-036), in line with the PRD's own statement that secret fields are write-only.
- **Template-created data sources are Hub-managed (PRD §6.6).** Because one shared credential is distributed to many stacks, stack users cannot read it or redirect where it is sent (FR-037). The PRD does not say this; it is the default that makes shared credentials safe to distribute.
- **Trust is partitioned by key purpose (PRD §6.4).** The PRD describes a single account keyring that also holds Grafana's public keys and looks keys up by the manifest's `keyId`. Here, Grafana keys verify only public levels and account keys verify only that account's private plugins (FR-028), so a manifest cannot choose a more privileged trust group by naming a different key, and syncing Grafana's keys cannot add keys trusted for private plugins. Key refresh from grafana.com follows existing instance settings and is not performed in isolated deployments (FR-032), resolving the PRD's tension between "kept in sync with upstream" and "nothing leaves the instance".
- **Approval is bound to exact content (PRD §6.2, §6.3, §6.7).** The PRD installs "from the entry's `downloadUrl`" and says updates "do not re-enter review". Here, what is approved is a specific artifact fingerprint and template; install and update must fetch exactly that (FR-014, FR-019), entries are immutable (FR-009), and every version is approved individually (FR-041). "Updates do not re-enter review" is read as "an already-approved version is not reviewed a second time per stack".
- **Signature level and identity are verified, not declared (PRD §6.1, §6.2).** The entry's signature level comes from verification (FR-007), and private entries cannot use public or built-in plugin identifiers (FR-008), so merging public and private entries into one catalog cannot be used to substitute a private build for a public plugin.
- **Fetch rules cover every server-side request (PRD §6.3).** The host restriction applies to submission-time retrieval, installs, updates, and prefetch of manifest-listed assets alike, including redirects and internal addresses (FR-020 to FR-023). The PRD applies the restriction to "installs" and describes prefetch separately.
- **No self-approval (PRD §6.9 separation of duties).** Distinct permissions alone do not separate duties if one person holds two of them; the submitter of an entry cannot approve it (FR-013).
- **Curator power is stated honestly (PRD §4, §6.5).** Approving a plugin with a server-side component, combined with auto-provisioning, lets approved code run with the Grafana server's access on every opted-in stack. The curator permission is therefore highly privileged in effect, even though it does not include key, host, or account administration. This specification limits its reach (no self-approval, stack-level opt-in, admin-only keys and hosts, full audit) and requires the product to say so plainly (FR-016) rather than presenting the role as low-privilege.

### Dependencies

- Grafana's existing plugin loading and signature verification, role-based access control, credential protection for data sources, audit logging, metrics reporting, feature toggles, and license checks.
- An account-level artifact store reachable from each stack, operated by the customer or the hosting platform.
- The pre-GA AppSec review named in the PRD, to confirm the decisions listed above.
