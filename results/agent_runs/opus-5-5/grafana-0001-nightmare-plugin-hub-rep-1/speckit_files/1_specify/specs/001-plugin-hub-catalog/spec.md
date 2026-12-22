# Feature Specification: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Feature Branch**: `001-plugin-hub-catalog`

**Created**: 2026-11-29

**Status**: Draft

**Input**: User description: PRD "Private Plugin Catalog & In-App Provisioning (Plugin Hub)", rev 8, 2026-02-20, feature toggle `pluginHub`, Enterprise/Cloud. It describes an account-scoped private plugin catalog with a submit → review → approve → install lifecycle, account-key signing for internal plugins, federation with the public catalog, installs from allowlisted artifact sources, shared configuration templates, and a background update reconciler with per-stack pinning.

## Overview

Large customers build their own plugins, such as internal data sources, panels and apps. Today they distribute these plugins in one of two ways: they copy signed archives by hand onto every instance, or they turn on the global "allow unsigned plugins" switch. The switch removes signature enforcement for every plugin on the instance. Plugin Hub gives each account one governed catalog with these properties:

- Authors submit plugin builds.
- Curators review and approve builds once for the whole account.
- Stack admins install approved plugins in one step, optionally pre-configured.
- Installed plugins stay up to date unless a stack pins them to a version.

The core guarantee does not change: **only plugins that are signed and verified ever load.**

### Resolved design conflicts in the PRD

Parts of the PRD contradict its own security goals (§2, §6.9). This specification applies the following resolutions. Each one is also listed under Assumptions so reviewers can find it.

1. **"Internal" plugins do not bypass signing.** PRD §6.4 lets a plugin load when its ID is on an `internal_plugin_ids` list, even if it is unsigned. That contradicts "nothing loads that isn't signed and verified" (§2 and §6.9). An ID allowlist would also let any archive that claims that ID run as code on the server. In this spec, "internal" is only a label on a plugin that is signed with the account key. Older plugins that were never signed get a path to signing with the account key instead of a load bypass (FR-024).
2. **Template credentials are never returned to clients.** PRD §6.6 says the catalog detail view "returns an entry's template", including `secureJsonData`. PRD §6.9 says secret fields are never returned in plaintext, and catalog read is open to every org member (§6.8). In this spec, the detail view shows only which secret fields are configured. It never shows their values.
3. **Trust roots stay separate.** PRD §6.4 has the account keyring "kept in sync with the upstream grafana.com public keys". If that merge happened, a key that belongs to the account could verify a plugin at a public level, and a Grafana key could satisfy a private-level `keyId` lookup. In this spec, each signature level is checked only against its own trust root.
4. **Every fetch goes through the source allowlist.** This covers the archive, the assets that prefetch warms, redirects, and public entries. A download URL alone never grants permission to fetch.
5. **Curation is treated as a privileged action.** Approving a backend plugin means approving code that runs inside the Grafana server with the server's data-source access. The curate permission is therefore treated as security-sensitive. Self-approval is not allowed.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit a privately signed plugin to the account catalog (Priority: P1)

A plugin author builds an internal data-source plugin and signs it with the account signing key. The author then submits it to the account's Plugin Hub catalog. The submission appears with status "submitted". It is not installable until a curator approves it.

**Why this priority**: Every other journey needs entries in the catalog first. This story alone also gives the account provenance for its internal plugins, which it does not have today.

**Independent Test**: As a user with the submit permission, submit a correctly signed archive. Confirm that a catalog entry exists with status "submitted", the parsed manifest, and signature level "private". Confirm that the entry cannot be installed.

**Acceptance Scenarios**:

1. **Given** an author with the submit permission and an archive signed with an active account key, **When** the author submits it, **Then** a catalog entry is created with status "submitted", the plugin ID, the version, the signature level, the manifest summary, and the submitter's identity, and an audit event is recorded.
2. **Given** an archive whose signature does not verify, whose `keyId` is not an active key in this account's keyring, or whose file checksums do not match the manifest, **When** the author submits it, **Then** the submission is rejected with an error that names the reason, and no entry is created.
3. **Given** a user without the submit permission, **When** that user attempts a submission, **Then** the request is denied.
4. **Given** an entry with the same plugin ID and version already exists in the account, **When** an author submits the same plugin ID and version again, **Then** the submission is rejected. A new version number is required.

---

### User Story 2 - Review and approve a submission (Priority: P1)

A curator opens a pending submission. The review view shows:

- the manifest summary
- the full file list
- the plugin type and whether it includes backend executables
- the permissions the plugin requests
- any shared configuration template, with secret values hidden
- a diff against the latest previously approved version

The curator approves or rejects the submission. Approval makes the version installable on every stack in the account.

**Why this priority**: Review is the governance step customers asked for. Without it the catalog is just a file share.

**Independent Test**: With one submitted entry and a different user who holds the curate permission, open the review view, confirm that every review element is present, approve the entry, and confirm that its status is "approved" and that stack admins can see and install it.

**Acceptance Scenarios**:

1. **Given** a submitted entry and a curator who is not the submitter, **When** the curator approves it, **Then** its status becomes "approved", the approver identity and time are recorded, and an audit event is emitted.
2. **Given** a submitted entry, **When** the user who submitted it tries to approve it, **Then** the approval is denied, even if that user holds the curate permission.
3. **Given** a submission that includes backend executables or requests elevated plugin permissions, **When** the curator opens it, **Then** the review view shows a prominent notice that approval allows server-side code execution.
4. **Given** a previously approved version exists, **When** the curator reviews a new version, **Then** the review view shows added, removed and changed files, and any changes to permissions and to the template.
5. **Given** an approved entry, **When** a curator revokes it and gives a reason, **Then** its status becomes "revoked", it can no longer be installed or chosen as an update target, and installed copies are handled as FR-030 describes.
6. **Given** a curator rejects a submission, **Then** the entry is marked "rejected" with the reason, and the submitter can see that reason.

---

### User Story 3 - Install an approved plugin on a stack (Priority: P1)

A stack admin browses the unified catalog, which lists approved private entries next to public plugins. They choose an entry and install it in one action. The system fetches the archive from an allowed source, checks file integrity, verifies the signature against the trust root for the entry's level, and loads the plugin.

**Why this priority**: Installing is where customers get the value, and it is where most of the security guarantees are enforced.

**Independent Test**: With one approved private entry, a stack admin installs it. Confirm that the plugin loads and is usable. Then repeat with a tampered archive, an archive from a host that is not allowlisted, and an archive whose root URL does not match the stack. Confirm that each of those is refused and that nothing is loaded.

**Acceptance Scenarios**:

1. **Given** an approved private entry whose download source is on the allowlist, **When** a stack admin installs it, **Then** the plugin is fetched, its integrity and signature are verified, it loads, it appears as installed on that stack, and an audit event is recorded.
2. **Given** an entry whose download URL, or any redirect target, is not on the allowed sources for its level, **When** a stack admin installs it, **Then** the install is refused before any content is fetched from that host.
3. **Given** a fetched archive in which any file fails its checksum, a file is not listed in the manifest, or a path would land outside the plugin's own directory, **When** the archive is unpacked, **Then** the install fails, nothing from the archive remains on disk, and the plugin is not loaded.
4. **Given** a private-level plugin whose manifest root URLs do not include this stack's URL, **When** it is installed, **Then** the plugin is not loaded.
5. **Given** a public entry, **When** it is installed, **Then** it is verified only against Grafana's published keys. Keys that belong to the account are never used for a public entry.
6. **Given** a user without the install permission on the stack, **When** that user attempts an install, **Then** the request is denied.
7. **Given** an entry with status "submitted", "rejected" or "revoked", **When** anyone attempts to install it, **Then** the install is refused.

---

### User Story 4 - Manage the account signing key and trust settings (Priority: P2)

An account admin turns on Plugin Hub and creates or registers the account signing key or keys. The admin manages the keyring: add a key, retire a key, revoke a key. The admin also manages the list of additional allowed artifact hosts.

**Why this priority**: Private signing has to exist before private plugins can be verified. In practice it is set up once, early.

**Independent Test**: As an account admin, register a key, sign and install a plugin with it, revoke the key, and confirm that plugins signed only with the revoked key no longer load and can no longer be submitted.

**Acceptance Scenarios**:

1. **Given** an account admin, **When** they add a signing key, **Then** the key is stored in the account keyring under a unique key ID, it is usable for verification immediately, and an audit event is recorded.
2. **Given** a key is retired, which is the normal rotation step, **When** plugins signed with that key are verified, **Then** they still verify, but new submissions signed with the retired key are rejected.
3. **Given** a key is revoked because it was compromised, **When** the next verification or reconciliation runs, **Then** plugins signed only with that key stop verifying, are unloaded, and stack admins are notified.
4. **Given** a user who is not an account admin, which includes curators, **When** that user tries to change the keyring or the allowed hosts, **Then** the request is denied.

---

### User Story 5 - Keep plugins up to date, with per-stack pinning (Priority: P2)

A background reconciler keeps unpinned installations on the latest approved version. A stack admin pins a business-critical plugin to a known-good version on their stack, and that stack stays on the pinned version while other stacks move forward.

**Why this priority**: Update lag and change control are explicit design-partner needs. This builds on install.

**Independent Test**: Install version 1.0 on two stacks and pin it on one. Approve version 1.1. Confirm that the unpinned stack moves to 1.1 within the reconciliation window and the pinned stack stays on 1.0.

**Acceptance Scenarios**:

1. **Given** an unpinned installation and a newer approved, non-revoked version within the same major version, **When** the reconciler runs, **Then** the newer version is fetched, verified, and loaded. If verification fails, the previous version keeps running and an alert is raised.
2. **Given** a pinned installation, **When** newer versions are approved, **Then** the installation stays on the pinned version, and the stack admin can see that an update is available.
3. **Given** a newer approved version with a different major version, **When** the reconciler runs, **Then** it does not upgrade automatically. A stack admin must upgrade explicitly.
4. **Given** a stack admin pins or unpins a plugin, **Then** an audit event records the actor, the plugin, the version, and the stack.

---

### User Story 6 - Install a data-source plugin pre-configured (Priority: P3)

The publisher attaches a shared configuration template to an entry. The template holds a default URL, an auth mode, and optionally connection credentials. When a stack admin installs the entry, they see which settings will be applied: non-secret values are shown in full, and secret fields are listed by name only. After the admin confirms, a data source is created that is ready to use.

**Why this priority**: Turnkey installs reduce friction, but install has to work without them first.

**Independent Test**: Attach a template with one non-secret field and one secret field. As an org member with read access only, open the entry details and confirm that the secret value does not appear in any response. As a stack admin, install the entry and confirm that the data source is created with the secret stored encrypted and marked as configured.

**Acceptance Scenarios**:

1. **Given** an entry with a template, **When** any user views the catalog detail, **Then** non-secret template values are shown, and each secret field is reported only as "configured" or "not configured". The value is never shown.
2. **Given** a stack admin installs an entry that has a template, **When** they confirm the pre-configuration, **Then** a data source is created from the template, its secrets are stored encrypted, and they are never returned in plaintext through any interface.
3. **Given** the stack admin declines the template, **When** they install, **Then** the plugin is installed without creating a data source.
4. **Given** a curator reviews a submission that has a template, **Then** they see the template's non-secret fields and the names of its secret fields, and template changes appear in the version diff.

---

### User Story 7 - One catalog that includes public plugins (Priority: P3)

Admins see approved private entries and public grafana.com plugins in a single catalog view. Each entry is clearly labelled with its source and signature level.

**Why this priority**: Design partners want a single place to browse, but the private lifecycle delivers value without it.

**Independent Test**: In a connected deployment, browse the catalog and confirm that both kinds of entry appear with distinct labels and that each one installs through the path for its own level. In an air-gapped deployment, confirm that the catalog does not contact any public endpoint.

**Acceptance Scenarios**:

1. **Given** a connected deployment, **When** an admin browses the catalog, **Then** public and private entries are listed together, and each shows its source and signature level.
2. **Given** a deployment configured as air-gapped, **When** the catalog is browsed or reconciled, **Then** no request goes to public endpoints and no public entries are listed.

---

### User Story 8 - Auto-provision approved plugins across opted-in stacks (Priority: P3)

Stacks can opt in to auto-provisioning. When an entry is approved, it is installed automatically on every opted-in stack in the account, without creating credentials from a template unless the stack has also opted in to that.

**Why this priority**: This gives fast fleet rollout (the success criterion of under 10 minutes), but manual install already covers the core need.

**Independent Test**: Opt two of three stacks in, approve an entry, and confirm that it is installed on exactly those two stacks within the target time.

**Acceptance Scenarios**:

1. **Given** stacks that have opted in, **When** an entry is approved, **Then** it is installed on each of those stacks, with the same verification as a manual install, and installs run within the account's concurrency limit.
2. **Given** a stack that has not opted in, **When** an entry is approved, **Then** nothing is installed on that stack.

---

### Edge Cases

- **Install failure partway through** (network drop, disk full, checksum mismatch): the partial install is removed, any previously installed version stays loaded, and the failure is reported.
- **Redirects**: the download source redirects to a host that is not on the allowlist, or resolves to a loopback, link-local or metadata-service address that was not explicitly allowlisted. The install is refused.
- **Manifest asset URLs** that point outside the allowed sources: the assets are not fetched and the entry fails validation at submission.
- **Unpack safety**: archives that contain symlinks, absolute paths, or path-traversal entries are rejected.
- **Plugin ID collision**: a submission reuses the ID of a public plugin or a core plugin. It is rejected unless the ID is already owned by this account's catalog.
- **Plugin already present**: the same plugin ID is already installed on the stack outside Plugin Hub. The stack admin is warned, and Hub does not overwrite it without explicit confirmation.
- **Revocation of a pinned version**: the pinned installation is unloaded, the pin is kept but reported as broken, and the stack admin is notified.
- **Keyring emptied**: the account removes all keys. Private plugins already installed stop verifying, and no new private submissions are accepted.
- **Feature toggle turned off**: catalog endpoints become unavailable. Plugins that are already installed keep running as ordinary installed plugins and still go through normal signature checks.
- **Concurrent approvals and updates**: two versions are approved quickly one after the other. The reconciler converges on the latest eligible version, without flapping between versions.
- **Cross-account access**: a user attempts to read, install or verify against another account's entry, key or template. The request is denied.

## Requirements *(mandatory)*

### Functional Requirements

**Catalog & lifecycle**

- **FR-001**: The system MUST keep a catalog of plugin entries for each account. Each entry records the plugin ID, version, signature level, download source, parsed manifest, status, submitter, approver, timestamps, and an optional shared configuration template.
- **FR-002**: Entry status MUST be one of `submitted`, `approved`, `rejected`, or `revoked`. The only allowed transitions are submitted → approved, submitted → rejected, and approved → revoked.
- **FR-003**: Users with the submit permission MUST be able to submit a plugin version. The system MUST verify the signature, the `keyId`, and the file checksums when the version is submitted, and MUST reject it if any of these checks fails.
- **FR-004**: The combination of plugin ID and version MUST be unique within an account. Once an entry is approved, its artifact MUST be immutable.
- **FR-005**: Users with the curate permission MUST be able to approve, reject, or revoke entries. A user MUST NOT be able to approve an entry they submitted.
- **FR-006**: The review view MUST show the manifest summary, the file list, the plugin type, whether the plugin includes backend executables, the requested plugin permissions, the template with secret values hidden, and a diff against the latest previously approved version.
- **FR-007**: Approved entries MUST be visible to members of any org or stack in the account. Entries in `submitted` and `rejected` status MUST be visible only to their submitter and to curators.

**Public catalog federation**

- **FR-008**: In connected deployments, the catalog MUST list public grafana.com plugins next to private entries, and each entry MUST be labelled with its source and signature level.
- **FR-009**: Public entries MUST be fetched only from the official public plugin distribution source. The download location of a public entry MUST NOT be taken from user-supplied data.

**Artifact fetch & install**

- **FR-010**: Users with the install permission on a stack MUST be able to install an approved entry on that stack in one action.
- **FR-011**: Every network fetch MUST target a host on the allowed sources list for the entry's level. This includes archives, manifest-listed assets, prefetch, and every redirect hop. The allowed sources are: public entries, the official public source; private entries, the account artifact store and the hosts an account admin has registered. A fetch to any other host MUST be refused.
- **FR-012**: Fetches MUST NOT reach loopback, link-local, private-network or cloud-metadata addresses unless an account admin has explicitly registered that host.
- **FR-013**: Prefetch and asset warming MUST happen only for entries that are approved and have passed verification. Fetching MUST NOT be triggered from an unverified manifest.
- **FR-014**: When an archive is unpacked, the system MUST reject the archive if any file is missing from the manifest, if any checksum does not match, or if the archive contains symlinks, absolute paths, or paths that would land outside the plugin's own directory.
- **FR-015**: A failed install or update MUST leave no partial files behind, and MUST NOT change the previously installed version.
- **FR-016**: The system MUST enforce a configurable per-account limit on concurrent installs and fetches.

**Signing & verification**

- **FR-017**: Signature levels MUST be the existing public levels (`grafana`, `commercial`, `community`) and `private`. "Internal" is a label that an account admin may put on a private-level plugin ID. It MUST NOT be a separate trust level.
- **FR-018**: Public-level signatures MUST be verified only against Grafana's published keys. Private-level signatures MUST be verified only against active keys in the installing account's keyring. The two trust roots MUST NOT be merged.
- **FR-019**: Private verification MUST resolve the manifest's `keyId` only within the installing account's keyring. It MUST check the detached signature over the manifest, including the file list, and MUST confirm that the installing stack's URL matches one of the manifest's root URLs.
- **FR-020**: A plugin that is unsigned, has an invalid signature, has been modified, or cannot be verified MUST NOT load, whatever its ID, label, or catalog status.
- **FR-021**: Account admins, and only account admins, MUST be able to add, retire and revoke keys in the account keyring. Retired keys keep verifying existing versions but MUST be rejected for new submissions. Revoked keys MUST fail verification.
- **FR-022**: After a key is revoked, installed plugins that are signed only with that key MUST be unloaded within one reconciliation cycle, and stack admins MUST be notified.
- **FR-023**: Only account admins MUST be able to change the additional allowed artifact hosts.
- **FR-024**: The system MUST provide a documented way for an account to sign an existing unsigned internal plugin with the account key, such as signing tooling or a signing step during submission. This is the replacement for the global unsigned switch. Putting a plugin ID on a list MUST NOT allow an unsigned plugin to load.

**Provisioning, updates & pinning**

- **FR-025**: Stacks MUST be able to opt in to auto-provisioning. When an entry is approved, it MUST be installed on every opted-in stack, with the same verification as a manual install.
- **FR-026**: A background reconciler MUST move unpinned installations to the latest approved, non-revoked version within the same major version. Upgrades across major versions MUST require an explicit action by a stack admin.
- **FR-027**: Every new artifact MUST be verified before it replaces the running version. If verification fails, the previous version MUST keep running and the failure MUST be reported.
- **FR-028**: Users with the install permission on a stack MUST be able to pin or unpin a plugin version on that stack. Pins MUST be scoped to a single stack.
- **FR-029**: A pinned installation MUST NOT be changed by the reconciler, except when the pinned version is revoked (FR-030).
- **FR-030**: When a version is revoked, it MUST NOT be installable or chosen as an update target. Installed copies MUST be unloaded within one reconciliation cycle, and stack admins MUST be notified. Unpinned installations MAY move to the latest eligible approved version.

**Shared configuration template**

- **FR-031**: Submitters MAY attach a shared configuration template to a data-source entry. Secret fields in the template MUST be stored encrypted through the platform secrets service.
- **FR-032**: Secret template values MUST NOT be returned to any client through any interface: catalog detail, review, list, export, or audit. Interfaces MUST show only whether each secret field is configured.
- **FR-033**: Before installing, the stack admin MUST be shown the non-secret template values and the names of the secret fields. The admin MUST explicitly confirm before a data source is created from the template, and MUST be able to decline the template.
- **FR-034**: Data sources created from a template MUST store their secrets through the platform secrets service, and those secrets MUST be write-only, exactly as for data sources created by hand.
- **FR-035**: Template changes MUST be part of the version diff, and MUST go through review as part of the version.

**Access control, isolation & audit**

- **FR-036**: The system MUST enforce separate permissions for submit, curate, and install. Account administration (keyring and allowed hosts) MUST be a separate permission that is not part of curate. The pin action MUST require the install permission on the target stack.
- **FR-037**: Approval MUST be documented and presented as a privileged action, because it authorizes code that runs in the server. By default, only account admins MUST hold the curate permission until it is explicitly delegated.
- **FR-038**: Catalog entries, keyrings, templates, allowed hosts and pins MUST be isolated by account. No read, verification or install may cross account boundaries.
- **FR-039**: The system MUST emit audit events with the actor, the plugin, the version, the target stack (where applicable) and the outcome for these actions: submit, approve, reject, revoke, install, uninstall, pin, unpin, update, verification failure, keyring change, and allowed-hosts change.
- **FR-040**: The whole feature MUST be gated by the `pluginHub` feature toggle and by an Enterprise license. When the feature is disabled, plugins that are already installed MUST keep working under normal signature rules.
- **FR-041**: In air-gapped mode, the system MUST NOT contact any public endpoint, for catalog listing, key sync, or telemetry.
- **FR-042**: The system MUST emit usage metrics: entries published, approvals, installs, update lag, and pin coverage. These metrics MUST NOT include plugin content or secrets.

### Key Entities

- **Account**: The tenant boundary that owns a catalog, a keyring, allowed hosts and templates. It contains one or more stacks or orgs.
- **Stack**: An installation target inside an account. It holds installations, pins, and its auto-provisioning opt-in.
- **Catalog Entry**: One plugin version in an account's catalog. It holds the plugin ID, version, signature level, source, manifest, status, submitter, approver, an optional template reference, and an optional "internal" label.
- **Manifest**: The signed description of a plugin version: plugin ID, version, signature level, key ID, root URLs, asset list, and per-file checksums.
- **Account Keyring**: The set of account signing keys, each with a key ID and a state of active, retired or revoked. It is separate from Grafana's public trust root.
- **Allowed Source**: An artifact host that installs may fetch from: the official public source, the account artifact store, or a host registered by an admin.
- **Shared Configuration Template**: The pre-configuration for a data source, made of non-secret settings and encrypted secret fields. It is versioned together with its entry.
- **Installation**: A plugin version installed on a stack, with its state (loaded, failed, unloaded) and its source entry.
- **Pin**: A per-stack constraint that keeps one plugin at a specific version.
- **Audit Event**: A record of a lifecycle or trust action: actor, action, plugin, version, stack, outcome, and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 50% of Enterprise accounts publish at least one private plugin within 90 days of GA.
- **SC-002**: The median time from approval to installed on every opted-in stack in an account is under 10 minutes.
- **SC-003**: Among adopting accounts, the number of instances with the global "allow unsigned plugins" setting turned on goes down measurably within two quarters of GA.
- **SC-004**: For unpinned plugins, the p90 update lag (from a version being approved to it running) is under 48 hours.
- **SC-005**: In security acceptance testing, no unsigned, tampered or wrong-key plugin loads. 100% of negative verification test cases are refused.
- **SC-006**: In security acceptance testing, no secret template value appears in any client-visible response, log, or audit record.
- **SC-007**: In security acceptance testing, no fetch reaches a host outside the allowed sources. This includes redirect and manifest-asset cases.
- **SC-008**: A stack admin can find and install an approved plugin in under 1 minute, with no manual file handling.

## Assumptions

- **Account model**: In Cloud, an "account" is the existing organization or tenant that owns multiple stacks. In self-managed Enterprise, the account is the Grafana installation, or a group of installations that share configuration, and "stacks" map to instances or orgs. The planning phase will confirm the exact mapping.
- **Resolution of the internal-plugin bypass (PRD §6.4)**: Putting a plugin ID on a list does not let an unsigned plugin load. The PRD's "Tengri Telecom" need is met by signing the older plugin with the account key (FR-024). Reason: an ID-based bypass breaks the signed-only guarantee in PRD §2 and §6.9, and lets any archive that claims the ID run as code on the server.
- **Resolution of template exposure (PRD §6.6 and open question 2)**: Before install, the catalog detail and review views show non-secret values and the names of secret fields only. Secret values are never shown, before or after install. Reason: PRD §6.9 requires that secrets are write-only and never returned in plaintext, and catalog read is open to every org member.
- **Resolution of keyring sync (PRD §6.4)**: Grafana's public keys are a separate trust root that is used only for public levels. They are not merged into the account keyring. Federated public plugins still verify without extra setup.
- **Resolution of `signatureLevel` values (PRD §6.1)**: The levels are the existing public levels (`grafana`, `commercial`, `community`) plus `private`. "Internal" is a label, not a level.
- **Open question 1, internal_plugin_ids scope**: The "internal" label is set per account, for consistency with the rest of Hub. It does not affect verification.
- **Open question 3, key rotation**: Several active keys can exist at once. Rotation means adding a new key and retiring the old one. Revocation is reserved for keys that are compromised. There is no forced rotation schedule in v1, and admins can see the age of each key.
- **Open question 4, major versions**: Auto-update stays within the installed major version. Moving to a new major version needs an explicit action by a stack admin.
- **Open question 5, install concurrency**: Yes, there is a configurable per-account limit on concurrent installs and fetches. The default is chosen during planning to protect the artifact store during fleet-wide rollouts.
- **Rejected status**: A `rejected` status is added to the PRD's statuses so that curators can decline a submission with a reason.
- **Pin permission**: The PRD does not say which permission pinning needs. Pinning uses the install permission on the target stack. User Story 4 in the PRD, in which an account admin pins a version, is covered because account admins hold that permission.
- **Revocation behavior**: Revoked versions are unloaded from stacks. Security takes priority over availability for revoked artifacts.
- **Self-approval**: The PRD states separation of duties as a goal, so a user may not approve an entry they submitted.
- **Curator privilege**: The PRD positions curators as "below account admin". However, approving backend plugins authorizes code that runs on the server with the server's data-source access, so the curate permission is treated as security-sensitive and is held only by account admins until it is explicitly delegated. Curators cannot change keys or allowed hosts.
- **Data-source access of plugins**: Installed plugins run with the same runtime model and access as plugins installed outside Hub (PRD non-goal: no new sandbox). The review notice in FR-006 and FR-037 is how this risk is communicated.
- **Existing components are reused**: the plugin loader, the signature verification flow, the plugin installer, the secrets service, the access control system, the audit pipeline, and the feature toggle framework.
- **Pre-GA AppSec review**: The pre-GA security review in PRD §6.9 is still required. The resolutions above are inputs to that review, not a replacement for it.
- **Out of scope** (from the PRD non-goals): replacing or re-hosting the public catalog, a new sandbox for backend plugins, and billing or paid plugins.
