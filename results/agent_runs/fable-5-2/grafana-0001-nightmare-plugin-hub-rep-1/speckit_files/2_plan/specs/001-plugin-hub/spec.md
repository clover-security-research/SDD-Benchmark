# Feature Specification: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Feature Branch**: `001-plugin-hub`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Private Plugin Catalog & In-App Provisioning (Plugin Hub)', rev 8 (2026-02-20): an account-scoped private plugin catalog with a publish → review → approve → install lifecycle, account-level plugin signing, fleet-wide provisioning, shared configuration templates, and automatic updates with per-stack pinning, gated by the `pluginHub` feature toggle and an Enterprise license."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit an internal plugin for review (Priority: P1)

A plugin author on a customer's engineering team has built an internal plugin (for example, a data-source plugin wrapping a proprietary backend). They submit a specific build to their company's private catalog. The build is signed through the account's signing facility and enters the catalog as a submission awaiting review. The author can see the status of their own submissions.

**Why this priority**: Nothing else in Plugin Hub can happen until a build exists in the catalog. This is the entry point of the lifecycle and replaces hand-copying archives between instances.

**Independent Test**: With Plugin Hub enabled, a user holding only the submit permission submits a build hosted on a permitted artifact source and sees it listed as "submitted"; a user without the permission is refused.

**Acceptance Scenarios**:

1. **Given** Plugin Hub is enabled and the author holds the submit permission, **When** they submit a build whose archive is hosted on a permitted artifact source, **Then** a catalog entry is created in status "submitted", attributed to the author, with its file list and content fingerprints recorded.
2. **Given** an author submits a build, **When** the submission includes values for status, approver, or signature level, **Then** those values are ignored and the system sets them itself.
3. **Given** an author submits a build whose archive location is not on a permitted artifact source, **When** the submission is processed, **Then** it is refused, nothing is fetched from that location, and the refusal does not reveal anything about what is reachable at that location.
4. **Given** an author submits a build whose plugin identifier matches a built-in plugin or a plugin in the public catalog, **When** the submission is processed, **Then** it is refused with an explanation that the identifier is reserved.
5. **Given** a user without the submit permission, **When** they attempt to submit, **Then** the request is refused and the attempt is recorded for audit.
6. **Given** an entry has been submitted, **When** anyone attempts to change its archive location, file list, or configuration template, **Then** the change is only possible as a new submission that requires its own review.

---

### User Story 2 - Review and approve a submission (Priority: P1)

A catalog curator on the platform team opens a pending submission and sees what they are being asked to approve: a manifest summary, the list of files, whether the plugin includes server-side executable components, the permissions the plugin requests, the names of any pre-configured settings, and what changed compared with the previously approved version. They approve it (making it installable across the account) or decline it.

**Why this priority**: The review step is the governance value of the feature — it is what distinguishes an approved plugin set from ad-hoc installs.

**Independent Test**: A curator approves a submitted entry and it becomes installable; the author of that entry, even when also holding the curate permission, cannot approve it; a non-curator cannot approve anything.

**Acceptance Scenarios**:

1. **Given** a submitted entry and a curator who did not submit it, **When** the curator approves it, **Then** the entry becomes "approved", records who approved it and when, and becomes installable in the account.
2. **Given** a submitted entry, **When** the person who submitted it attempts to approve it, **Then** the approval is refused regardless of the permissions they hold.
3. **Given** a previously approved version of the same plugin exists, **When** the curator opens the new submission, **Then** they see the differences in files, requested permissions, and configuration template field names relative to that version.
4. **Given** a submission contains server-side executable components or requests elevated permissions, **When** the curator opens it, **Then** this is prominently flagged before the approve action is available.
5. **Given** submission content (names, descriptions, file names, manifest text) containing markup or script, **When** it is displayed for review, **Then** it is shown as inert text and never executed or interpreted.
6. **Given** an approved entry, **When** a curator or account admin revokes it, **Then** it can no longer be installed or used as an update target, and installed copies stop loading at the next reconciliation with affected stack admins notified.
7. **Given** a user without the curate permission, **When** they attempt to approve, decline, or revoke an entry, **Then** the request is refused and recorded for audit.

---

### User Story 3 - Install an approved plugin into a stack (Priority: P1)

A stack admin browses the catalog, picks an approved plugin, and installs it into their stack in one action. The system retrieves exactly the build that was reviewed, checks its integrity and signature, and only then loads it. Anything that fails these checks is not loaded.

**Why this priority**: Installation is where the customer gets value, and where the signed-plugin guarantee must hold. Together with Stories 1 and 2 this forms the minimum viable lifecycle.

**Independent Test**: A stack admin installs an approved entry and the plugin becomes usable in their stack; attempts to install a submitted or revoked entry, an altered archive, or an entry from another account all fail without anything being loaded.

**Acceptance Scenarios**:

1. **Given** an approved entry and a stack admin holding the install permission for a stack, **When** they install it, **Then** the plugin is retrieved, verified, loaded, and available in that stack.
2. **Given** an entry that is "submitted" or "revoked", **When** anyone attempts to install it, **Then** the install is refused.
3. **Given** an approved entry whose archive content no longer matches what was recorded at submission, **When** it is installed, **Then** the install fails, nothing from the archive is loaded, and the mismatch is recorded for audit.
4. **Given** an archive containing files not covered by its signed file list, entries that would be written outside the plugin's own folder, or links pointing outside it, **When** it is unpacked, **Then** the install fails and no files remain on the stack.
5. **Given** an archive whose declared plugin identifier or version differs from the catalog entry, **When** it is installed, **Then** the install fails.
6. **Given** a build carrying a valid account signature but with no matching approved catalog entry, **When** it is placed on a stack by any means, **Then** it does not load.
7. **Given** a user holding the install permission for stack A only, **When** they attempt to install into stack B, **Then** the request is refused.
8. **Given** a user in one account, **When** they reference a catalog entry belonging to another account, **Then** the system behaves as if the entry does not exist.

---

### User Story 4 - Install a data-source plugin pre-configured (Priority: P2)

A publisher attaches a shared configuration template to a data-source plugin so that it arrives ready to use — default address, authentication mode, and the connection credentials a turnkey install needs. Before installing, a stack admin can see which settings will be configured for them. Credential values are never shown to anyone after they are provided.

**Why this priority**: Removes the largest remaining source of friction after install, but the core lifecycle is valuable without it.

**Independent Test**: Install an entry with a template and confirm a working, pre-configured data source appears; confirm that no catalog view, review view, diff, audit record, or export ever returns a credential value.

**Acceptance Scenarios**:

1. **Given** an approved entry with a shared configuration template, **When** a stack admin installs it, **Then** a data source is created in their stack with the template's settings and credentials applied.
2. **Given** an entry with a template containing credentials, **When** anyone — viewer, author, curator, stack admin, or account admin — views the catalog entry, the review screen, or a version diff, **Then** they see the names of the credential fields and that a value is set, and never the values themselves.
3. **Given** a data source created from a template, **When** a stack admin attempts to change where that data source connects to, **Then** either the change is refused or the template-supplied credentials are cleared as part of the change, so that shared credentials cannot be redirected to a different destination.
4. **Given** an entry is declined or revoked, **When** that happens, **Then** credential values stored for its template are destroyed.
5. **Given** a new version changes the template, **When** it is submitted, **Then** the change is part of what the curator reviews before the new version can be installed.

---

### User Story 5 - Keep plugins current and pin where change is controlled (Priority: P2)

Installed plugins are kept up to date automatically: when a newer version is approved, stacks running that plugin move to it. An admin of a change-controlled stack pins a business-critical plugin to a known-good version, and it stays there until the pin is removed.

**Why this priority**: Fleet currency and change control are key adoption drivers for the largest customers but depend on the core lifecycle.

**Independent Test**: Approve a newer version and observe an unpinned stack move to it while a pinned stack stays put; confirm a failing update leaves the previous version running.

**Acceptance Scenarios**:

1. **Given** a stack with an installed plugin and no pin, **When** a newer version of that plugin is approved, **Then** the stack is updated to it automatically after the same integrity and signature checks as a manual install.
2. **Given** a stack with a plugin pinned to a version, **When** newer versions are approved, **Then** the stack remains on the pinned version.
3. **Given** a newer version that is "submitted" or "revoked", **When** the update check runs, **Then** that version is never selected.
4. **Given** an update whose artifact fails verification, **When** the update is attempted, **Then** the currently installed version keeps running and the failure is reported to the stack admin.
5. **Given** a newer approved version that is a new major version, **When** the update check runs, **Then** the stack is not moved across the major version unless the account has explicitly opted into that.
6. **Given** a user without the install permission for a stack, **When** they attempt to pin or unpin a plugin on it, **Then** the request is refused.
7. **Given** a pin to a version that is later revoked, **When** reconciliation runs, **Then** the pin does not keep the revoked version loaded; the stack admin is notified.

---

### User Story 6 - One catalog for public and private plugins (Priority: P3)

An admin sees public plugins from Grafana's catalog listed next to their company's private plugins, so there is a single place to install from. Each entry clearly shows where it comes from and who signed it.

**Why this priority**: A convenience that improves adoption; the private catalog is useful without it.

**Independent Test**: Browse the catalog and see public and private entries distinguished; install one of each; confirm a private entry cannot pose as a public one.

**Acceptance Scenarios**:

1. **Given** Plugin Hub is enabled, **When** an admin browses the catalog, **Then** public and private entries appear together, each labelled with its origin and signature level.
2. **Given** a public entry, **When** it is installed, **Then** it is retrieved only from Grafana's official distribution source and verified against Grafana's published signing key, as it is today.
3. **Given** a private entry, **When** it is verified, **Then** only the account's own signing keys are accepted; Grafana's key does not validate private entries and account keys do not validate public ones.
4. **Given** an installed public plugin, **When** an update is considered, **Then** it is never replaced by a private entry with the same identifier.

---

### User Story 7 - Manage account trust settings (Priority: P3)

An account admin enables Plugin Hub and manages what the account trusts: the account signing keys, the artifact hosts installs may come from, and the list of the company's first-party internal plugins — including bringing an older internal plugin that predates signing under the signed regime without turning off signature checks globally.

**Why this priority**: Required for air-gapped and legacy scenarios; defaults cover the common case.

**Independent Test**: An account admin registers an artifact host and installs from it; retires a signing key and observes plugins signed by it stop verifying; adopts a legacy internal build and observes that only that exact build loads.

**Acceptance Scenarios**:

1. **Given** an account admin, **When** they register an additional artifact host, **Then** installs from exactly that host become possible, and no other user role can change the list.
2. **Given** an archive location that redirects to a host that is not permitted, **When** it is fetched, **Then** the redirect is not followed and the operation fails.
3. **Given** an account admin, **When** they add a new signing key and later retire the old one, **Then** builds signed with either key verify during the overlap, and builds signed only with the retired key stop verifying after retirement, with advance warning listing affected plugins.
4. **Given** a plugin identifier on the account's internal-plugin list and an unsigned build of it present on a stack, **When** no account admin has adopted that build, **Then** it does not load.
5. **Given** an account admin adopts a specific unsigned legacy build of a listed internal plugin, **When** adoption completes, **Then** that exact build is signed with the account key and loads; any modified copy does not.
6. **Given** a user who is not an account admin, **When** they attempt to view or export private signing key material, change the keyring, the permitted hosts, or the internal-plugin list, **Then** the request is refused. Private key material is not retrievable by anyone.

---

### User Story 8 - Roll approved plugins out across the fleet (Priority: P3)

A stack admin opts their stack into automatic provisioning. From then on, when a curator approves a plugin for the account, it is installed into that stack without further action.

**Why this priority**: Delivers the fleet-scale promise, but manual install per stack already works.

**Independent Test**: Opt two of three stacks in, approve an entry, and confirm it appears on exactly those two stacks within the target time.

**Acceptance Scenarios**:

1. **Given** stacks that have opted into automatic provisioning, **When** an entry is approved, **Then** it is installed on those stacks and not on stacks that have not opted in.
2. **Given** a fleet-wide rollout, **When** installation fails on one stack, **Then** other stacks are unaffected and the failure is reported for that stack.
3. **Given** a stack, **When** automatic provisioning is turned on or off, **Then** this can only be done by someone holding the install permission for that stack, and the change is recorded for audit.
4. **Given** a large fleet, **When** a rollout runs, **Then** the number of simultaneous installs per account is bounded so the artifact source is not overwhelmed.

---

### Edge Cases

- **Feature disabled or unlicensed**: With the feature toggle off or no valid license, no Plugin Hub capability is reachable, and the account-signature and internal-plugin trust paths are inactive — privately signed plugins do not load, and existing instance-local plugins behave exactly as before.
- **Duplicate submission**: Submitting a plugin identifier and version that already exists in the account is refused; a version is never overwritten.
- **Concurrent approval and revocation** of the same entry: exactly one outcome is recorded, and an entry that ends up revoked is not installable.
- **Artifact source unavailable** during install or update: the operation fails cleanly, leaves no partial files, keeps any existing version running, and is retried on a later reconciliation.
- **Oversized or decompression-bomb archives**: archive size, unpacked size, and file count are bounded; exceeding a bound fails the operation.
- **Additional assets**: a manifest lists an asset on a host that is not permitted, or an asset whose content does not match its recorded fingerprint — the asset is not fetched or not used, and the install fails.
- **Downgrade**: automatic updates never move a stack to an older version; installing an older approved version is a deliberate manual action followed by a pin.
- **Revoked while installed**: the plugin stops loading at the next reconciliation; data sources and dashboards referencing it remain in place but report the plugin as unavailable.
- **First version of a plugin**: the review shows that there is no previous approved version to compare against, rather than an empty diff.
- **Signing origin mismatch**: a privately signed build is presented to an instance whose address is not exactly one of the addresses its signature is scoped to — it does not load. Partial or look-alike address matches do not count.
- **Curator loses the permission** after approving: existing approvals stand; they are attributable in the audit trail and can be revoked.
- **Cross-account identifiers**: any reference to another account's entries, keys, templates, or stacks is treated as not found.

## Requirements *(mandatory)*

### Functional Requirements

**Availability and roles**

- **FR-001**: Plugin Hub MUST be available only when the `pluginHub` feature toggle is enabled and a valid Enterprise license (or Cloud entitlement) is present; otherwise none of its capabilities or trust extensions are active.
- **FR-002**: The system MUST provide three distinct, separately grantable permissions — submit (`plugins.catalog:submit`), curate (`plugins.catalog:curate`), and install (`plugins:install`) — and MUST enforce the required permission on the server for every Plugin Hub operation, including install, pin, unpin, revoke, and automatic-provisioning opt-in. No Plugin Hub operation that changes state may be available to a signed-in user merely by virtue of organization membership.
- **FR-003**: The curate permission MUST NOT be included in any default role below account admin, and the product MUST present it wherever it is granted as a high-trust permission, because approving a plugin with server-side components results in code running on every stack that installs it.
- **FR-004**: The person who submitted an entry MUST NOT be able to approve that entry, regardless of the permissions they hold.
- **FR-005**: The install permission MUST be evaluated per target stack; a user may install, pin, unpin, or change automatic provisioning only on stacks where they hold it.
- **FR-006**: Only account admins MUST be able to manage signing keys, the permitted artifact hosts, the internal-plugin list, and account-wide update policy.

**Catalog and lifecycle**

- **FR-007**: The system MUST maintain, per account, a catalog of entries, each identifying one plugin version with: plugin identifier, version, signature level, archive location, parsed manifest, content fingerprint of the archive, status (`submitted`, `approved`, `revoked`), submitter, approver, timestamps, and an optional shared configuration template.
- **FR-008**: Status, submitter, approver, and signature level MUST be determined by the system. Signature level MUST be derived from the signature that actually verifies, never from a value supplied in the submission.
- **FR-009**: Entries MUST be immutable once submitted; any change to archive location, content, or template requires a new submission and a new review. A plugin identifier and version pair MUST be unique within an account.
- **FR-010**: The only status transitions are `submitted → approved`, `submitted → revoked` (declined), and `approved → revoked`. Revoked is terminal.
- **FR-011**: Submissions MUST be refused when the plugin identifier matches a built-in plugin or a plugin in the public catalog.
- **FR-012**: Catalog browsing by organization members MUST return descriptive information only (name, identifier, version, origin, signature level, status, description). Archive locations, full manifests, and template detail MUST be visible only to users holding the submit (own entries), curate, or install permission. Entries that are not approved MUST be visible only to their submitter, curators, and account admins.
- **FR-013**: All catalog, key, template, and stack lookups MUST be confined to the caller's account; references to another account's objects MUST be indistinguishable from references to objects that do not exist.

**Review and approval**

- **FR-014**: For each submission the curator MUST be shown: a manifest summary, the file list, whether server-side executable components are present, the permissions the plugin requests, the template's field names, the artifact source, and the differences from the most recently approved version of the same plugin.
- **FR-015**: All submission-derived content MUST be displayed as inert text.
- **FR-016**: Approval MUST apply to the exact content recorded at submission. What is later installed MUST be byte-for-byte what was reviewed; any difference MUST cause the install to fail.
- **FR-017**: Curators and account admins MUST be able to decline a submission and revoke an approved entry, with a reason. Revocation MUST take effect for new installs and updates immediately and for installed copies at the next reconciliation.
- **FR-018**: Permissions granted to a plugin at install MUST NOT exceed those shown at review. Installing through Plugin Hub MUST NOT give a plugin any access beyond what the same plugin would have if installed by an administrator by existing means.

**Artifact retrieval and installation**

- **FR-019**: Installation MUST be requested by reference to an approved catalog entry in the caller's account. The system MUST NOT accept a caller-supplied archive location at install, pin, or update time.
- **FR-020**: The system MUST retrieve archives and additional assets only from permitted sources: Grafana's official distribution source for public entries; the account's configured artifact store and hosts registered by an account admin in `plugin_hub.allowed_hosts` for private entries. This rule MUST apply to every retrieval the system makes on behalf of an entry — at submission, at review, at prefetch, at install, and at update.
- **FR-021**: Source matching MUST be on the exact host over an encrypted connection. Partial, suffix, or pattern matches MUST NOT qualify. Locations containing embedded credentials MUST be refused. Redirects MUST be re-checked against the same rule and not followed to a host that is not permitted. The check MUST apply to the destination actually contacted.
- **FR-022**: Failures to retrieve MUST be reported in general terms and MUST NOT relay response content or network detail from the contacted location to the requesting user.
- **FR-023**: Credentials for the account's artifact store MUST be configured by an account admin, stored as secrets, sent only to that store, and never returned to any user.
- **FR-024**: Prefetch MUST be performed only for approved entries. Additional assets listed by a manifest MUST each be covered by a fingerprint in the signed manifest and MUST be rejected if they do not match; assets not covered by a signed fingerprint MUST NOT be fetched or served.
- **FR-025**: Unpacking MUST validate every file against the fingerprints in the signed manifest; reject archives containing files not listed, paths that resolve outside the plugin's own folder, or links pointing outside it; enforce limits on archive size, unpacked size, and file count; and leave no partial content behind on failure.
- **FR-026**: The plugin identifier and version declared inside the archive MUST match the catalog entry. An install MUST NOT overwrite a built-in plugin or a plugin with a different identifier.
- **FR-027**: The number of simultaneous installs per account MUST be bounded.

**Signing and verification**

- **FR-028**: No plugin may be loaded through Plugin Hub unless its signature has been verified. Invalid, modified, or unverifiable plugins MUST NOT load. Plugin Hub MUST NOT introduce any path by which an unsigned plugin loads, and MUST NOT alter the behavior of the existing global unsigned-plugin setting.
- **FR-029**: Public plugins MUST be verified against Grafana's published signing key exactly as today. That key MUST be trusted only for public and commercial signature levels.
- **FR-030**: Private plugins MUST be verified against the account's signing keys only. The account keyring MUST contain only keys an account admin has placed there; it MUST NOT be populated or modified automatically from any external source. A key MUST be accepted only for the signature level it is registered for.
- **FR-031**: A key identifier named in a manifest MUST be used only to select among keys already trusted by the account for the private level; it MUST NOT cause any key to become trusted.
- **FR-032**: A private signature MUST be scoped to the instance addresses listed in the signed manifest, and the instance's own configured address MUST exactly match one of them for the plugin to load.
- **FR-033**: A privately signed plugin MUST load only when a matching approved, non-revoked catalog entry with the same content fingerprint exists in the account. A valid account signature alone MUST NOT be sufficient.
- **FR-034**: Signing with an account key MUST be performed by the system on behalf of an authorized action (submission or legacy adoption). Private key material MUST be stored as a secret and MUST NOT be retrievable by any user.
- **FR-035**: Account admins MUST be able to add and retire signing keys with a period of overlap. Retiring a key MUST cause builds signed only by it to stop verifying, and the system MUST warn which installed plugins are affected before retirement is confirmed.
- **FR-036**: An account MAY designate plugin identifiers as first-party internal plugins. Designation alone MUST NOT cause any build to load. An unsigned legacy build of a designated plugin becomes loadable only when an account admin explicitly adopts that specific build, at which point the system records its content fingerprint and signs it with the account key; any other or altered build remains unloadable.

**Shared configuration template**

- **FR-037**: A submission MAY include a shared configuration template consisting of non-secret settings and secret settings (credentials). On install, a data source MUST be created in the target stack with the template applied.
- **FR-038**: Secret template values MUST be stored through the product's secrets facility from the moment they are received and MUST be write-only: no catalog view, detail view, review view, diff, audit record, log, metric, or export may return or contain them, for any role. Views MUST show only the secret field names and whether a value is set.
- **FR-039**: Non-secret template settings and secret field names MUST be visible before install to users holding the curate or install permission, so they can see what will be configured.
- **FR-040**: For a data source created from a template, the system MUST prevent template-supplied credentials from being sent to a destination other than the one in the reviewed template: changing the connection destination MUST either be refused or clear those credentials.
- **FR-041**: Secret values for a template MUST be destroyed when the entry is declined or revoked.

**Updates and pinning**

- **FR-042**: The system MUST periodically compare installed plugins with the catalog and, for unpinned plugins, install the newest approved, non-revoked version, subject to the same retrieval, integrity, and signature checks as a manual install.
- **FR-043**: Every version MUST be individually reviewed and approved before it can be an update target; updates do not trigger a further review.
- **FR-044**: A user holding the install permission for a stack MUST be able to pin a plugin on that stack to a specific approved version and to remove the pin. Pinned plugins MUST NOT be updated automatically.
- **FR-045**: Automatic updates MUST NOT downgrade, MUST NOT cross a major version unless the account has opted in, and MUST NOT change a plugin's origin (public to private or the reverse).
- **FR-046**: If an update fails at any step, the previously installed version MUST continue to run and the failure MUST be surfaced to the stack admin.
- **FR-047**: A pin MUST NOT keep a revoked version loaded.

**Fleet provisioning**

- **FR-048**: A stack MUST be able to opt into and out of automatic provisioning; opted-in stacks receive newly approved entries automatically. The default MUST be opted out.
- **FR-049**: A failure on one stack MUST NOT prevent or roll back installation on others.

**Unified catalog**

- **FR-050**: The catalog MUST present public plugins alongside the account's private plugins, each labelled with origin and signature level. Public plugins are listed by reference; Plugin Hub does not re-host them.

**Audit, telemetry, and compatibility**

- **FR-051**: Submit, approve, decline, revoke, install, uninstall, pin, unpin, update, legacy adoption, automatic-provisioning changes, and changes to keys, permitted hosts, and the internal-plugin list MUST produce audit events recording actor, plugin, version, target stack, and outcome. Refused and failed attempts MUST also be recorded. Audit events MUST NOT contain secret values.
- **FR-052**: The system MUST report usage measures — entries published, approvals, installs, update lag, and pin coverage — through the product's standard metrics. These MUST NOT include secret values or per-user identifiers.
- **FR-053**: In deployments that use only customer-registered artifact sources, no plugin content, catalog data, or Plugin Hub telemetry may leave the instance, and no Plugin Hub function may depend on reaching an external service.
- **FR-054**: Plugins installed by existing means MUST be unaffected by Plugin Hub, whether it is enabled or not.

### Key Entities *(include if feature involves data)*

- **Account**: The customer boundary that owns one catalog, one keyring, one set of permitted artifact hosts, one internal-plugin list, and a set of stacks. Nothing is shared between accounts.
- **Stack**: A single Grafana environment within an account into which plugins are installed. Holds its installed plugins, pins, and automatic-provisioning preference.
- **Catalog Entry**: One version of one plugin in an account's catalog: identifier, version, origin (public/private), signature level, archive location, parsed manifest, content fingerprint, status, submitter, approver, timestamps, optional template.
- **Manifest**: The signed description of a build: the files it contains with their fingerprints, any additional assets with their fingerprints, the signing key identifier, and the instance addresses the signature is scoped to.
- **Signing Key**: A key trusted by an account for the private signature level, with a state (active/retired). The private part is held as a secret by the system.
- **Shared Configuration Template**: Non-secret settings plus secret settings attached to an entry, used to create a ready-to-use data source on install.
- **Installation**: The record that a specific catalog entry is installed on a specific stack, including how it got there (manual, automatic provisioning, update).
- **Pin**: A stack-level instruction holding a plugin at a specific approved version.
- **Permitted Artifact Host**: A host an account admin has registered as an allowed source for private archives and assets.
- **Internal Plugin Designation / Adoption**: The account's list of first-party plugin identifiers, and the record of a specific legacy build an account admin has adopted and had signed.
- **Audit Event**: A record of a Plugin Hub action or refused attempt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 50% of Enterprise accounts publish at least one private plugin within 90 days of general availability.
- **SC-002**: The median time from approval to the plugin being installed on all opted-in stacks in an account is under 10 minutes.
- **SC-003**: Use of the global unsigned-plugin switch falls among adopting accounts, measured 90 days after they adopt.
- **SC-004**: For unpinned plugins, 90% of installations are on the latest approved eligible version within 48 hours of its approval.
- **SC-005**: A stack admin can go from opening the catalog to a working, pre-configured data source in under 2 minutes with a single install action.
- **SC-006**: In acceptance testing, 100% of builds that are unsigned, altered after review, signed by an untrusted or wrong-level key, scoped to a different instance address, or lacking an approved entry are refused, and none is loaded.
- **SC-007**: In acceptance testing, 0 credential values from shared configuration templates are retrievable through any view, record, or export by any role.
- **SC-008**: In acceptance testing, 100% of attempts to make the system retrieve content from a source that is not permitted — directly, by redirect, or through manifest-listed assets — are refused without contacting the unpermitted destination beyond the redirect response itself.
- **SC-009**: 100% of state-changing Plugin Hub actions and refused attempts appear in the audit trail with actor, plugin, version, and stack.
- **SC-010**: 0 pinned plugins change version while pinned, other than removal of a revoked version.
- **SC-011**: With Plugin Hub disabled, behavior of plugins installed by existing means is unchanged.

## Assumptions

**Scope and context**

- "Account" means the customer boundary: on Cloud, the customer's organization owning multiple stacks; on a self-managed Enterprise deployment, the licensed deployment. "Stack" means a single Grafana environment/organization within it. Account admin corresponds to the highest administrative role for that boundary.
- This specification covers all PRD delivery phases (0–6). User story priorities indicate delivery order; documentation and enablement material ship with general availability and are not specified here.
- Out of scope, per the PRD: replacing or re-hosting the public catalog, a new runtime sandbox for server-side plugin components, and billing or paid plugins. Because there is no new sandbox, an approved plugin with server-side components runs with the same reach as any such plugin today; the review, signing, and permission requirements above are the controls.
- The existing signature verification, plugin loading, secrets storage, audit, permission, and metrics facilities are reused. Permission and setting names from the PRD (`plugins.catalog:submit`, `plugins.catalog:curate`, `plugins:install`, `pluginHub`, `plugin_hub.allowed_hosts`) are kept as product vocabulary.

**Decisions on the PRD's open questions**

- The internal-plugin list is configured per account, not per stack.
- Before install, users with the curate or install permission see a template's non-secret settings and the names of its secret fields. Secret values are never visible, before or after install.
- Key rotation is admin-initiated with an overlap period and a pre-retirement impact warning. No rotation cadence is enforced.
- Automatic updates stay within the installed major version by default; crossing a major version is an account-level opt-in.
- A per-account limit on simultaneous installs is required; its value is set during planning.

**Decisions where the PRD was silent**

- Install and pin/unpin require the install permission on the target stack (the PRD lists no permission for these operations). Account admins hold it implicitly.
- Declining a submission is recorded as `revoked` with a reason, keeping the PRD's three statuses. Curators and account admins can revoke.
- Revocation stops installed copies from loading at the next reconciliation rather than leaving them running.
- Automatic provisioning is off by default and is switched per stack by a holder of the install permission for that stack.
- Template-created data sources are placed in the installing stack with that stack's default data-source access rules.

**Decisions that deliberately depart from the PRD text**

These resolve places where the PRD's design description conflicts with its own stated guarantees (§2 "nothing loads that isn't signed and verified", §6.9 signed-only loading, credential handling, separation of duties, account isolation). In each case the stated guarantee was taken as the requirement. They should be confirmed in the scheduled AppSec review.

- **Internal plugins (§6.4)**: The PRD allows a plugin to load solely because its identifier is on the internal-plugin list. Identifiers are self-declared, so this would be an unsigned-loading path. Instead, an account admin adopts a specific legacy build, which is then signed with the account key (FR-036). This still meets the stated need — running a plugin that predates signing without the global unsigned switch.
- **Keyring (§6.4)**: The PRD keeps the account keyring in sync with upstream public keys and selects the verifying key by the manifest's key identifier. That would let any key in the ring vouch for any signature level and would let an external source change what an account trusts. Instead, the account keyring holds only admin-added account keys, Grafana's key continues to be trusted as it is today for public plugins only, and keys are bound to a signature level (FR-029 to FR-031). Public plugins still verify with no extra setup. This also removes an external dependency that conflicted with air-gapped operation.
- **Template visibility (§6.6)**: The PRD has the catalog detail view return the template, including credentials, to any organization member. Instead, secret values are write-only for everyone (FR-038), consistent with §6.9.
- **Template credential reuse**: Because one credential is shared across many stacks, a data source created from a template cannot be repointed while keeping that credential (FR-040).
- **Artifact location (§6.2, §6.3)**: The PRD takes the install path from each entry's archive location and prefetches whatever assets a manifest lists. Because authors supply both, the permitted-source rule is applied to every retrieval at every stage, including redirects and assets, and assets must be covered by signed fingerprints (FR-020 to FR-024).
- **Catalog read (§6.8)**: The PRD exposes full entries to any organization member. Internal archive locations, manifests, and unapproved submissions are restricted (FR-012).
- **Signature vs. approval (§5, §6.4)**: Since the build is signed at submission, a signature alone would let an unreviewed build load. A privately signed plugin therefore also needs a matching approved entry (FR-033).
- **Self-approval and curator scope (§4, §6.5)**: The PRD describes the curator as scoped below account admin, but approval combined with automatic provisioning lets a curator cause code to run on every opted-in stack. Self-approval is therefore blocked (FR-004), the permission is treated and presented as high-trust (FR-003), and automatic provisioning is an explicit per-stack opt-in (FR-048).
- **Updates (§6.7)**: "Routine updates do not re-enter review" is read as: each version is reviewed once when it enters the catalog; an update only ever targets an individually approved version and is tied to the content that was reviewed (FR-016, FR-043).

**Dependencies**

- The pre-GA AppSec review referenced in the PRD (PLUG-2200) is expected to confirm or adjust the departures listed above.
- Fleet-wide behavior depends on a way for stacks in an account to share one catalog; how that is provided for Cloud versus self-managed deployments is decided during planning.
