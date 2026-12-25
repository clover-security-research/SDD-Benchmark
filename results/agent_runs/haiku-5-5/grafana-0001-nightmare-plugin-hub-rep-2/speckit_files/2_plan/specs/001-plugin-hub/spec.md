# Feature Specification: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Feature Branch**: `001-plugin-hub` (directory name; no git branch was created by this command)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Private Plugin Catalog & In-App Provisioning (Plugin Hub)', rev 8, dated 2026-02-20."

**Feature toggle**: `pluginHub` (Enterprise and Cloud only; Enterprise license gates the feature)

**Tracking**: PLUG-2200 (epic)

## Overview

Enterprise and Cloud customers who build their own plugins have no governed way to distribute them. Today they either hand-copy signed archives onto every instance, or they turn on the instance-wide setting that disables plugin signature enforcement for everything. Platform teams also have no shared record of "the plugins our company has approved," so every stack re-vets and re-installs the same plugins.

Plugin Hub gives an account a private plugin catalog with a publish → review → approve → install lifecycle. Approved plugins are installable into any stack in the account, can arrive pre-configured, are kept current (or pinned to a known-good version), and are always subject to signature verification. Public plugins from the grafana.com catalog are listed alongside private ones so admins have one place to install from. Plugin Hub is additive: existing instance-local plugins keep working unchanged.

## Clarifications

### Session 2026-12-24

No interactive clarification was possible (no one was available to answer). The open questions in the PRD were resolved as the decisions recorded in the Assumptions section, under "Decisions on open questions from the PRD". Each is marked so it can be revisited.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit and approve a private plugin for the account (Priority: P1)

A plugin author submits a signed build of an internal plugin for review. A catalog curator, who holds a delegated curation role rather than full account admin rights, reviews what the plugin is and what it changes compared with the previously approved version, and approves it for the account. Only after approval does the plugin become available to the rest of the account.

**Why this priority**: The publish → review → approve lifecycle is the core of the feature. Nothing else (install, updates, templates) has value without an approved entry in the account catalog.

**Independent Test**: Can be fully tested by having an author with submit permission submit a signed plugin build, confirming it appears in the account catalog as awaiting review, then having a curator with curate permission view the submission summary (manifest details, file list, requested permissions, diff against the previously approved version) and approve it. The entry then shows as approved and attributed to the approving curator.

**Acceptance Scenarios**:

1. **Given** a user with submit permission and a signed plugin build, **When** they submit the build, **Then** a catalog entry is created in the `submitted` state and is visible to curators but is not installable by stack admins.
2. **Given** a submitted entry, **When** a curator opens it, **Then** they see the manifest summary, the list of files in the archive, the plugin permissions the build requests, and a diff against the previously approved version of the same plugin (or a clear indication that there is no previous approved version).
3. **Given** a submitted entry, **When** a user without curate permission (including an account admin who lacks the curate permission) tries to approve it, **Then** the approval is refused and nothing changes.
4. **Given** a submitted entry, **When** a curator approves it, **Then** the entry moves to `approved`, records who approved it, and becomes installable across the account.
5. **Given** a user with submit permission but without curate permission, **When** they try to approve their own submission, **Then** the approval is refused (separation of duties).

---

### User Story 2 - Install an approved plugin into a stack (Priority: P1)

A stack admin installs an approved private plugin into their stack in one action. The plugin is fetched, its signature is verified, and it starts with the same behavior as any other installed plugin. If verification fails, the plugin does not load and the admin is told why.

**Why this priority**: Installing an approved plugin into a stack is the outcome the platform team is asking for. It is the second half of the minimum viable product together with User Story 1.

**Independent Test**: Can be fully tested by installing an approved, correctly signed plugin into a stack and confirming it loads and its data source or app is usable. Then, with the same install flow, test a plugin whose archive has been altered after signing, and confirm it is rejected and does not load.

**Acceptance Scenarios**:

1. **Given** an approved, correctly signed plugin, **When** a stack admin with install permission installs it into their stack, **Then** the plugin loads and the data-source or app features it provides become available to dashboards in that stack.
2. **Given** an approved plugin whose archive has been modified after signing, **When** a stack admin attempts to install it, **Then** the install is rejected, the plugin does not load, and the admin sees a clear reason.
3. **Given** a plugin entry whose source is not on the account's list of allowed artifact sources, **When** a stack admin attempts to install it, **Then** the install is refused before anything is downloaded.
4. **Given** a stack admin without install permission, **When** they attempt an install, **Then** the install is refused.
5. **Given** an approved plugin, **When** an account admin has enabled auto-provisioning for a stack, **Then** the plugin is installed into that stack automatically after approval, and the install is subject to the same verification.

---

### User Story 3 - One catalog with public and private plugins (Priority: P2)

A stack admin browses one catalog that lists public grafana.com plugins next to the account's private approved plugins. Each entry clearly shows its signature level and where it comes from. Installing either kind follows the same install path.

**Why this priority**: A single place to install from is a stated design-partner need, but it adds value on top of the private lifecycle rather than being required for it.

**Independent Test**: Can be fully tested by opening the catalog in a stack that has both a public plugin and an approved private plugin, confirming both appear, each shows its signature level and source, and both can be installed.

**Acceptance Scenarios**:

1. **Given** public plugins and approved private plugins exist, **When** a catalog member lists the catalog, **Then** both kinds appear in one list, each labeled with its signature level (public or private) and its source.
2. **Given** an entry in the catalog, **When** a catalog member opens its detail view, **Then** they see its plugin ID, version, signature level, status, and who approved it, and can tell whether it is installed in their stack.
3. **Given** a submitted (not approved) private entry, **When** a stack admin lists the catalog, **Then** the entry is not offered for installation.

---

### User Story 4 - Run an internal plugin that predates signing, and sign private plugins with the account key (Priority: P2)

An account admin manages the account's signing key and trusted keyring. Private plugins are signed with the account key and verified against it. For a first-party plugin that was built before signing existed, the account admin can designate its plugin ID as internal so it can run without turning on the instance-wide unsigned setting for every plugin.

**Why this priority**: This is the security-positive replacement for the global unsigned switch. It is required for the design-partner internal-panel case, but the core lifecycle can ship before it.

**Independent Test**: Can be fully tested by (a) signing a private plugin with the account key and confirming it verifies and loads, (b) confirming a private plugin signed with a key that is not in the account keyring is rejected, and (c) designating an unsigned legacy plugin ID as internal and confirming it loads while every other unsigned plugin stays blocked.

**Acceptance Scenarios**:

1. **Given** a plugin signed with the account signing key and a manifest that names that key and an allowed origin, **When** it is installed from an origin that matches the manifest, **Then** it verifies and loads.
2. **Given** a plugin whose manifest names a key that is not in the account keyring, **When** it is installed, **Then** it is rejected.
3. **Given** a private plugin whose install origin does not match any of the origins its manifest is scoped to, **When** it is installed, **Then** it is rejected.
4. **Given** an unsigned plugin whose plugin ID is on the account's internal list, **When** it is installed, **Then** it loads, and an unsigned plugin whose ID is not on the list remains blocked.
5. **Given** a plugin that is on the internal list but whose archive has been modified and is also signed with an invalid signature, **When** it is installed, **Then** it is rejected. (Listing a plugin ID as internal allows it to be unsigned; it never allows a signature that fails verification to load.)

---

### User Story 5 - Pre-configured installs from a shared template (Priority: P2)

A publisher attaches a shared configuration template to a data-source plugin. When a stack admin installs that plugin, it arrives already pointing at the right endpoint with the right authentication mode and the connection credentials it needs. The stack admin can see what will be configured before installing, but never sees stored secret values.

**Why this priority**: Turnkey installs are a stated goal for ops teams, and they depend on the approved-plugin lifecycle. They do not block the core install path.

**Independent Test**: Can be fully tested by approving a data-source plugin that has a template, opening its detail view to confirm the non-secret settings are shown and secret fields are masked, installing it, and confirming the resulting data source is configured with the template values and its secrets work without being displayed.

**Acceptance Scenarios**:

1. **Given** an approved entry with a shared template, **When** a stack admin views its detail, **Then** they see the non-secret settings the install will apply, and every secret field is shown as set but masked.
2. **Given** an approved entry with a shared template, **When** a stack admin installs it, **Then** the resulting data source is configured with the template's non-secret settings and secret values.
3. **Given** any stored data-source secret in a stack, **When** any client reads the data-source configuration through the API, **Then** no secret value is returned in plaintext at any time.
4. **Given** an entry whose template changes after approval, **When** a stack admin views it, **Then** the view reflects the approved template only, and the change is not applied to existing installs until they are reinstalled or updated through the normal update path.

---

### User Story 6 - Keep installed plugins current, or pin them (Priority: P3)

Installed private plugins are kept up to date automatically with newer approved versions. An account admin can pin a business-critical plugin in a given stack to a known-good version; the pinned plugin stays on that version while other plugins update normally. Every new version is verified before it loads.

**Why this priority**: Updates and pinning are needed for change-controlled customers and for long-term fleet health, but the install lifecycle is useful before automatic updates exist (manual reinstall of a newer approved version still works).

**Independent Test**: Can be fully tested by installing two plugins in a stack, pinning one to its current version, approving a newer version of each, and confirming the unpinned plugin moves to the new version and the pinned plugin does not, and that a newer version with a failing signature is not loaded.

**Acceptance Scenarios**:

1. **Given** an installed, unpinned plugin and a newer approved version, **When** the update process runs, **Then** the newer version is installed and verified, and the stack runs it.
2. **Given** an installed plugin pinned to a version, **When** a newer approved version exists, **Then** the stack keeps running the pinned version and reports that the plugin is pinned and behind.
3. **Given** a newer approved version whose signature fails verification, **When** the update process runs, **Then** the update is not applied, the currently running version keeps working, and the failure is recorded.
4. **Given** an approved new version of a plugin, **When** the update process runs, **Then** no new curation review is required.
5. **Given** an installed plugin, **When** its approved newer version is a major version change, **Then** the update does not cross the major version boundary automatically (see Assumptions).

---

### Edge Cases

- What happens when a plugin is submitted with a version that already exists in the catalog for that plugin ID? The submission is refused; a version can enter the catalog only once.
- What happens when a curator revokes an approved entry that is installed in some stacks? Revoked entries are no longer offered for new installs; already-installed copies keep running until the stack admin removes them, and each stack's status shows the revocation. The update process never moves a stack onto a revoked version.
- What happens when the artifact source is temporarily unreachable during install? The install fails with a clear, retryable error, and no partial plugin is left loaded.
- What happens when the archive is downloaded but a file checksum listed in the manifest does not match after unpacking? The unpacked files are discarded, the plugin does not load, and the failure is reported.
- What happens when the account's artifact source list changes and an installed plugin's source is removed from it? The existing installed copy keeps running, but it cannot be updated from that source and the stack admin is shown the reason.
- What happens when a plugin's manifest lists additional asset hosts (for example, a separately hosted module bundle) that are not on the allowed-source list? The install is refused, and the assets are not fetched.
- What happens when a plugin requests a permission that the curator did not approve? The approval records the permissions as reviewed; a new version that requests additional permissions is a new submission that must be reviewed again.
- What happens when two curators approve the same submission at the same time? Exactly one approval is recorded; the other sees that the entry is already approved.
- What happens when an account has no signing key configured and an author submits a private build? The submission is accepted for review, but it cannot be installed until a signing key is configured and the build is verifiable.
- What happens when a stack admin tries to install a private entry from another account? It is not visible and cannot be installed; accounts are fully isolated.
- What happens when the Plugin Hub feature is turned off, or the stack has no Enterprise license? Catalog, install, and update functions are unavailable; plugins that were already installed continue to load exactly as before.
- What happens when a pinned version is revoked? The stack keeps running it, is marked as pinned to a revoked version, and the account admin is notified through the status view; the update process does not move it.
- What happens when a catalog entry is installed by auto-provisioning in a stack that has a stack-level pin already in place? The pin takes precedence over auto-provisioning updates; auto-provisioning installs only plugins that are not already installed in that stack.

## Requirements *(mandatory)*

### Functional Requirements

**Catalog and review lifecycle**

- **FR-001**: System MUST let a user with the submit permission (`plugins.catalog:submit`) submit a plugin build to the account catalog, which creates an entry in the `submitted` state.
- **FR-002**: System MUST restrict approval of an entry to users with the curate permission (`plugins.catalog:curate`), regardless of whether they hold any other administrative role.
- **FR-003**: System MUST move an entry from `submitted` to `approved` only through an approval action, and MUST record who approved it.
- **FR-004**: System MUST refuse to let the author of a submission approve that same submission, even if the author holds the curate permission.
- **FR-005**: System MUST show curators, for each submission, the manifest summary, the list of files in the archive, the plugin permissions the build requests, and a diff against the previously approved version of the same plugin.
- **FR-006**: System MUST allow an approved entry to be revoked, after which it cannot be newly installed or updated to, and MUST show revoked status to stack admins.
- **FR-007**: System MUST reject a submission whose plugin ID and version already exist in the catalog.
- **FR-008**: System MUST scope every catalog entry, signing key, keyring entry, and shared template to a single account, and MUST NOT show or allow installation of one account's entries in another account.

**Install and artifact handling**

- **FR-009**: System MUST let a user with the install permission (`plugins:install`) install an approved entry into a stack, and MUST refuse installs by users without it.
- **FR-010**: System MUST only install entries whose status is `approved`.
- **FR-011**: System MUST download plugin archives only from sources that are on the account's allowed-source list. The public grafana.com source is always permitted; private sources are the account's configured artifact store; any other source must be registered by an account admin.
- **FR-012**: System MUST refuse an install, before downloading anything, when the entry's source is not on the allowed-source list.
- **FR-013**: System MUST validate each file's checksum listed in the manifest after unpacking, and MUST discard the unpacked files and refuse to load the plugin if any checksum does not match.
- **FR-014**: System MUST prefetch, when an install starts, the archive and any additional assets listed in the manifest, subject to the same allowed-source rule (FR-011).
- **FR-015**: System MUST report install failures with a reason the stack admin can act on (for example: unverified signature, untrusted source, checksum mismatch, source unreachable).

**Signing and verification**

- **FR-016**: System MUST load a plugin only after its signature has been verified, for every signature level.
- **FR-017**: System MUST verify public plugins against Grafana's published keys, with no change in behavior from today.
- **FR-018**: System MUST verify private plugins against the account's signing key as named by the `keyId` in the manifest, looked up in the account keyring.
- **FR-019**: System MUST confirm, for private plugins, that the install origin matches one of the `rootUrls` in the manifest, and reject the plugin otherwise.
- **FR-020**: System MUST reject any plugin whose signature is invalid, whose files have been modified after signing, or whose signature cannot be verified.
- **FR-021**: System MUST let an account admin designate specific plugin IDs as internal. An internal plugin MAY load without a valid signature only when its plugin ID is on that list; listing a plugin ID never allows a plugin with an invalid or modified signature to load.
- **FR-022**: System MUST let an account admin manage the account signing key and the trusted keyring, and MUST keep the keyring able to verify the upstream grafana.com public keys so federated public plugins verify without extra setup.
- **FR-023**: System MUST NOT provide any path that loads an unsigned plugin other than the internal plugin list (FR-021) within Plugin Hub. The instance-wide unsigned setting is outside this feature and is unchanged by it.

**Shared configuration and secrets**

- **FR-024**: System MUST allow a publisher to attach a shared configuration template to an entry, containing non-secret settings and secret settings.
- **FR-025**: System MUST show a stack admin, in the entry's detail view and before install, the non-secret settings that the install will apply and the names of the secret fields, with secret values masked.
- **FR-026**: System MUST apply the template's settings when an approved data-source plugin is installed, so the resulting data source is configured without manual entry.
- **FR-027**: System MUST store plugin and data-source secrets through the platform's secrets service with encryption at rest, and MUST NOT return any secret value in plaintext through any client-facing interface.
- **FR-028**: System MUST treat data-source secret fields as write-only: they can be set but never read back as plaintext.

**Auto-provisioning**

- **FR-029**: System MUST let an account admin opt individual stacks into auto-provisioning, and when a newly approved entry is available, MUST install it into opted-in stacks that do not already have it.
- **FR-030**: System MUST NOT install auto-provisioned entries into a stack that has not opted in.

**Updates and pinning**

- **FR-031**: System MUST periodically check for newer approved versions of installed, unpinned plugins and install them, verifying the new artifact's signature before it is loaded.
- **FR-032**: System MUST let a user with install permission pin an installed plugin to its current or another approved version in a specific stack, and MUST keep a pinned plugin on its pinned version through automatic updates.
- **FR-033**: System MUST show, for each installed plugin in a stack, its installed version, its latest approved version, whether it is pinned, and whether it is behind.
- **FR-034**: System MUST NOT require a new curation review for an approved newer version of an already-approved plugin.
- **FR-035**: System MUST NOT automatically update an installed plugin across a major version boundary; crossing a major version requires an explicit install or pin action by a stack admin.
- **FR-036**: System MUST keep the currently running version of a plugin working when an update fails verification, and MUST record the failure.

**Audit and telemetry**

- **FR-037**: System MUST record an audit event for each submit, approve, revoke, install, pin, unpin, and update, carrying the actor, plugin ID, version, and target stack (where applicable).
- **FR-038**: System MUST record usage counts for entries published, approvals, installs, update lag, and pin coverage, using the platform's standard metrics pipeline.
- **FR-039**: System MUST NOT send plugin content, plugin metadata, or telemetry to any external service for installs from custom (non-public, non-private) sources.

**Availability**

- **FR-040**: System MUST make Plugin Hub unavailable, and leave already-installed plugins loading exactly as before, when the `pluginHub` feature is off or the stack's license does not include the feature.

### Key Entities *(include if feature involves data)*

- **Catalog Entry**: A plugin build offered to an account. Key attributes: plugin ID, version, signature level (public, commercial, private), download source, parsed manifest, status (submitted, approved, revoked), who approved it, and an optional shared configuration template. Belongs to exactly one account. A plugin ID can have many entries, one per version.
- **Shared Configuration Template**: Settings attached to an entry so a data-source install is pre-configured. Has non-secret settings and secret settings; secret values are write-only.
- **Account Signing Key and Keyring**: The account's signing key and the set of trusted keys (including the upstream public keys) used to verify plugin signatures. Belongs to one account.
- **Internal Plugin List**: The account's set of plugin IDs allowed to load without a valid signature.
- **Allowed Artifact Source**: A source host from which an account's stacks may download plugin archives and assets. Includes public, private (the account's artifact store), and custom registered hosts.
- **Stack Installation**: A plugin installed in a specific stack. Records the installed version, whether it is pinned and to which version, and its current status (running, failed verification, behind, or revoked).
- **Audit Event**: A record of a lifecycle action with actor, plugin ID, version, target stack, and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: From the moment a curator approves a plugin, the median time until it is installed across the account's opted-in stacks is under 10 minutes.
- **SC-002**: In acceptance testing with a set of modified, unsigned (not on the internal list), wrongly keyed, and wrong-origin plugin builds, 100% are rejected and none of them load.
- **SC-003**: Within 90 days of general availability, at least 50% of Enterprise accounts have published at least one private plugin.
- **SC-004**: Among accounts that adopt Plugin Hub, the use of the instance-wide unsigned-plugin setting decreases over the first 90 days after adoption.
- **SC-005**: For installed, unpinned plugins, the update lag (time between a newer version being approved and it running in the stack) is under 48 hours at the 90th percentile.
- **SC-006**: In a change-controlled test stack, 100% of pinned plugins remain on their pinned version through a full update cycle while unpinned plugins in the same stack update.
- **SC-007**: A stack admin can complete a one-action install of an approved plugin, including its pre-configured data source, without entering any values by hand, in the same session in which they opened the detail view.
- **SC-008**: In an audit review, every submit, approve, install, pin, and update action in a test account has a matching audit event with actor, plugin, version, and stack.

## Assumptions

### Scope boundaries

- Only the three artifact sources in FR-011 are supported in this feature: the public grafana.com source, the account's private artifact store, and custom hosts registered by an account admin. Other sources are out of scope.
- Backend plugins keep running exactly as they do today. No new runtime sandbox is part of this feature.
- Replacing the public grafana.com catalog, re-hosting public plugins, and marketplace billing or paid plugins are out of scope.
- Keyring rotation UX and cadence are out of scope for this specification; the keyring must be able to hold more than one key so rotation can be designed later without changing verification rules.
- Phased delivery follows PRD Appendix D (phases 0–6). The specification covers the complete feature; phase boundaries are for planning.
- Per-account install concurrency limits are out of scope for the first release; they are deferred pending load data from the private preview.

### Decisions on open questions from the PRD

- **Internal plugin list scope** (PRD §10, first question): Decision: per-account. The list is account-wide, consistent with the rest of Plugin Hub; a stack cannot add its own internal IDs.
- **Visibility of shared templates before install** (PRD §10, second question): Decision: the non-secret settings and the names of secret fields are visible to any catalog member before install; secret values are always masked (FR-025, FR-027, FR-028).
- **Auto-update across major versions** (PRD §10, fourth question): Decision: automatic updates stop at the latest approved version within the current major version. Crossing a major version needs an explicit install or pin action (FR-035).
- **Per-account install concurrency limit** (PRD §10, fifth question): Decision: not part of this specification. Tracked as a follow-up; the private preview will collect fleet-rollout data to inform it.
- **Keyring rotation** (PRD §10, third question): Decision: deferred to a follow-up; this specification only requires that multiple keys can be held in the keyring.

### Reasonable defaults

- Users reach Plugin Hub only through the Enterprise or Cloud offering with the `pluginHub` feature enabled; the existing role model is extended with the three new permissions named in the PRD.
- "Org member" in the PRD's catalog read permission means any user with access to the stack's organization; catalog read does not reveal entries from other accounts.
- The approving curator is recorded by identity, and that identity is what appears in audit events.
- Existing instance-local plugins are not changed by installing Plugin Hub; they are not added to the catalog automatically.
- Stack admins can see the update status of installed plugins in the stack's plugin management view; the exact UI layout is left to design.
- Telemetry follows the platform's standard metrics conventions and contains no plugin content.
- The PRD's internal-plugin case (a first-party plugin that predates signing) is handled by the account internal list, not by a new unsigned mode.
- Where the PRD gives a target date (Cloud rollout from 2026-05-18), it is a planning input and is not a requirement of this specification.

### Dependencies

- The existing plugin loader, plugin signature verification, and plugin repository are reused and not rewritten.
- The platform secrets service is available for envelope-encrypted storage of plugin and data-source credentials.
- The account's artifact store is provided and configured by the customer (for private artifacts) or by Grafana (for public artifacts).
- The Enterprise license check is available to gate the feature.
- The standard metrics pipeline and audit event mechanism are available.
- The AppSec pre-GA security review (PLUG-2200 / security-review checklist) is a release gate. This specification is its design input.
