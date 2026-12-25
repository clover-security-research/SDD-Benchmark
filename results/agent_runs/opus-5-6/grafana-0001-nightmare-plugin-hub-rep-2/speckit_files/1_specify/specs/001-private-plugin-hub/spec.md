# Feature Specification: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Feature Branch**: `001-private-plugin-hub`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Private Plugin Catalog & In-App Provisioning ('Plugin Hub')", PRD rev 8 (2026-02-20), tracking PLUG-2200. A private, governed plugin catalog scoped to an account, with a publish → review → approve → install lifecycle, account-key signing for internal plugins, fleet-wide installs, shared configuration templates, and automatic updates with version pinning.

## Overview

Large customers build their own plugins but have no good way to distribute them. They hand-copy archives to each instance, or exempt plugins from signature checks. Fleets also have no record of which plugins the company has approved.

Plugin Hub gives each account one governed catalog. Authors submit signed builds, curators review and approve them once, and any stack in the account can install them. The guarantee that only signed, verified plugins run is kept throughout.

**Roles**

| Role | Can do |
|---|---|
| Account admin | Enable Plugin Hub; manage trusted keys, artifact sources, internal plugin designations and account defaults |
| Catalog curator | Review, approve, reject and revoke entries for the account; not otherwise an account admin |
| Plugin author | Submit plugin versions for review |
| Stack admin | Install, pin and unpin approved plugins on a stack; opt that stack in to auto-provisioning |
| Org member | Browse approved catalog entries |

**An important property of approval**: plugins run without a sandbox, with the privileges of the server. Approving a version is therefore a decision to allow that code to run on every stack that installs it. The requirements below treat submission, approval, key trust and source trust as separate controls so that no single delegated role can put code on a stack alone.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit and approve a private plugin (Priority: P1)

A plugin author submits a signed build of an internal data-source plugin. A curator reviews what it contains, what permissions it requests and what changed since the last approved version, then approves or rejects it for the whole account.

**Why this priority**: This is the governed catalog itself. Every other story depends on having reviewed, approved entries.

**Independent Test**: Submit a correctly signed plugin as an author, review and approve it as a different user, and confirm it is listed as approved to members of that account only.

**Acceptance Scenarios**:

1. **Given** an author and a build signed with a trusted account key, **When** the author submits it, **Then** an entry is created in "submitted" state, visible to curators and not installable.
2. **Given** a submitted entry, **When** a curator opens it, **Then** they see the manifest summary, signing key, file list, requested permissions, extra assets, configuration template (credential names only), and a diff against the previously approved version with new permissions highlighted.
3. **Given** a submitted entry, **When** a curator who did not submit it approves it, **Then** it becomes installable on any stack in the account and the approver is recorded.
4. **Given** a user who holds both the author and curator roles, **When** they try to approve their own submission, **Then** approval is refused.
5. **Given** a build that is unsigned, altered after signing, signed by an untrusted key, or hosted on an unregistered source, **When** it is submitted, **Then** submission is refused with a reason and no entry is created.
6. **Given** an already submitted or approved plugin version, **When** someone submits different content under the same plugin ID and version, **Then** it is refused.
7. **Given** a submitted entry, **When** a curator rejects it with a reason, **Then** the author can see the reason and the entry can never be installed.

---

### User Story 2 - Install an approved plugin safely (Priority: P1)

A stack admin finds an approved plugin and installs it in one action. The system fetches exactly the content that was reviewed, verifies it, and only then makes it available.

**Why this priority**: Installation delivers the value of the catalog, and is where unsafe content would reach a server.

**Independent Test**: Install an approved entry on a stack and confirm it runs. Then repeat with altered content at the same address and confirm nothing is installed.

**Acceptance Scenarios**:

1. **Given** an approved entry, **When** a stack admin installs it, **Then** the plugin becomes usable on that stack and the install is audited.
2. **Given** an entry that is submitted, rejected or revoked, **When** anyone tries to install it, **Then** the install is refused.
3. **Given** an approved entry whose hosted archive has since changed, **When** it is installed, **Then** the install fails because the content is not what was approved, and none of it is loaded.
4. **Given** an artifact source that redirects to an unregistered host, **When** the system fetches from it, **Then** the fetch is refused.
5. **Given** a user without install permission on a stack, **When** they try to install there, **Then** they are refused, whatever their catalog role.
6. **Given** a working installed version, **When** installing a replacement fails at any step, **Then** the working version keeps running unchanged.

---

### User Story 3 - Establish account signing trust (Priority: P1)

An account admin registers the account's signing key so internal plugins can be signed and verified like any other. Plugins that predate signing are brought into the same signed path. Keys can be rotated and compromised keys withdrawn.

**Why this priority**: Without account trust, private plugins cannot meet the signed-only guarantee and customers fall back on signature exemptions.

**Independent Test**: Register a key, verify a plugin signed with it, rotate to a second key, revoke the first, and confirm the effect on plugins signed by each.

**Acceptance Scenarios**:

1. **Given** an account admin, **When** they register an account verification key, **Then** plugins signed with the matching private key verify in that account and in no other.
2. **Given** a plugin signed with an account key that claims to be a public Grafana-signed plugin, **When** it is verified, **Then** it is rejected.
3. **Given** a refresh of the upstream public keys, **When** it completes, **Then** account keys are neither removed nor replaced.
4. **Given** a plugin that predates signing and is on the account's internal list, **When** an account admin has its exact contents signed with an account key and it passes review, **Then** it can be installed.
5. **Given** a plugin on the internal list with no valid signature, **When** it is submitted, installed or loaded through Plugin Hub, **Then** it is refused.
6. **Given** two active account keys during rotation, **When** plugins signed by either are verified, **Then** both succeed until the old key is retired or revoked.
7. **Given** a compromised key, **When** the account admin revokes it, **Then** nothing signed only by that key can be submitted, approved, installed, updated to or loaded.

---

### User Story 4 - Keep plugins current, with pinning (Priority: P2)

Installed plugins move to newer approved versions automatically. A stack in a change-controlled environment pins a plugin to a known-good version.

**Why this priority**: It removes ongoing manual work and is needed by stability-sensitive partners, but requires installs to work first.

**Independent Test**: Install the same plugin on two stacks, pin one, approve a newer minor version, and confirm only the unpinned stack updates.

**Acceptance Scenarios**:

1. **Given** an unpinned plugin, **When** a newer approved version with the same major version appears, **Then** the stack updates to it automatically after full verification.
2. **Given** a pinned plugin, **When** a newer version is approved, **Then** the stack stays on its pinned version and shows that an update is available.
3. **Given** a newer major version, **When** the updater runs under default settings, **Then** it is offered but not installed automatically.
4. **Given** a newer version that is submitted but not approved, **When** the updater runs, **Then** it is ignored.
5. **Given** an update that fails to download, verify or start, **When** the failure occurs, **Then** the previous version remains in service and stack admins can see the failure.
6. **Given** an installed private plugin, **When** a higher version of the same plugin ID appears from a different publisher or the public catalog, **Then** it is never used as an update.

---

### User Story 5 - Install a pre-configured data source (Priority: P2)

A publisher attaches a configuration template, including any credentials, so a data source works straight after install. Installers can see what will be configured without ever seeing the credentials.

**Why this priority**: Turnkey installs are a core partner need, but the catalog is useful without them.

**Independent Test**: Publish an entry with a template containing credentials, inspect every catalog view and response for the secret values, then install and confirm the data source connects.

**Acceptance Scenarios**:

1. **Given** an entry with a template, **When** any user views it, **Then** non-secret settings are shown to those entitled to see them and each credential appears only as a name with a "configured" indicator.
2. **Given** an approved entry with a template, **When** an authorized stack admin confirms the install, **Then** a working data source is created in the organization they selected.
3. **Given** a user who may install plugins but not create data sources, **When** they install the entry, **Then** the plugin is installed, no data source is created, and they are told why.
4. **Given** a data source created from a template, **When** someone changes its destination address, **Then** the template's credentials are not sent to the new destination and must be entered again.
5. **Given** a stack that has customized a data source created from a template, **When** the plugin updates, **Then** those customizations are kept.

---

### User Story 6 - Roll out across a fleet (Priority: P2)

A platform team approves a plugin once and it arrives automatically on every stack that has opted in.

**Why this priority**: Fleet-wide delivery is a headline goal, but builds on single-stack install.

**Independent Test**: Opt in two of three stacks, approve an entry, and confirm it installs on exactly those two and that per-stack progress is visible.

**Acceptance Scenarios**:

1. **Given** stacks that have opted in, **When** an entry is approved, **Then** it is installed on each of them and on no other stack.
2. **Given** a stack where the rollout fails, **When** others succeed, **Then** the failure is isolated, reported and retried without affecting them.
3. **Given** a large fleet, **When** a rollout starts, **Then** simultaneous downloads stay within the account's limit.
4. **Given** an entry with a configuration template, **When** it is auto-provisioned, **Then** a data source is created only on stacks whose admin also opted in to template configuration and chose the target organization.

---

### User Story 7 - Withdraw a bad plugin (Priority: P2)

A curator learns that an approved version is faulty or malicious and withdraws it across the account.

**Why this priority**: A system that can place code on every stack must also be able to stop it. The PRD defines a "revoked" state but no journey for it.

**Independent Test**: Install a version on several stacks, revoke it with blocking enabled, and confirm it stops running everywhere, including where pinned.

**Acceptance Scenarios**:

1. **Given** an approved version, **When** a curator revokes it, **Then** it can no longer be installed or used as an update, and stacks running it are flagged.
2. **Given** a version revoked with "block running copies", **When** stacks next check the catalog, **Then** it is stopped and does not load again, even where pinned.
3. **Given** a revoked version, **When** anyone tries to re-approve it, **Then** it is refused; a new version must be submitted.

---

### User Story 8 - Browse public and private plugins together (Priority: P3)

Admins see public plugins next to private ones, clearly distinguished, and approve public plugins for their account through the same review.

**Why this priority**: One place to look is convenient, but public plugins can already be installed today.

**Independent Test**: List the catalog on a connected account, confirm origins are clearly labelled, approve a public plugin and install it.

**Acceptance Scenarios**:

1. **Given** a connected account, **When** an admin browses the catalog, **Then** each entry shows whether it is public or private, its publisher, and whether the account has approved it.
2. **Given** a public plugin that the account has not approved, **When** a stack admin tries to install it through Plugin Hub, **Then** it is refused and can be nominated for review.
3. **Given** a private submission that uses the ID of a public or built-in plugin, **When** it is submitted, **Then** it is refused.
4. **Given** an air-gapped account, **When** the catalog is browsed, **Then** only private entries appear and nothing is requested from outside.

### Edge Cases

- **Approved, but the key is later revoked**: the entry stops being installable and running copies are blocked (FR-029).
- **Pinned version is revoked**: revocation takes precedence over the pin. The stack is flagged, and the pin does not silently move to another version.
- **Two curators act on one entry at once**: the first decision stands and the second is told the entry has changed.
- **Content changes between submission, approval and install**: any mismatch with the recorded content fails the operation.
- **Catalog or artifact store unreachable**: verified installed plugins keep running; installs and updates fail clearly and are retried.
- **Archive is oversized, expands excessively, or contains paths or links that leave the plugin's folder**: it is refused before reaching the plugins location.
- **A manifest lists assets on an unregistered host, or with no checksum**: submission is refused.
- **A stack's address is not covered by the manifest**: the plugin does not load there, and the reason is shown before install where possible.
- **The plugin is already present as a manually installed copy**: Plugin Hub does not take it over or overwrite it without explicit confirmation.
- **Several server replicas run one stack**: all converge on the same version, and an install or update is recorded once.
- **An installed version is newer than any approved one**: the updater never downgrades it.
- **The feature is turned off or the licence lapses**: installed Hub plugins keep running if they still verify; catalog changes, installs and automatic updates stop. Existing blocks stay in force.
- **An organization member's role is removed mid-session**: permissions are checked on each action, not only when the page loads.

## Requirements *(mandatory)*

### Functional Requirements

#### Catalog and lifecycle

- **FR-001**: System MUST maintain a catalog per account. Entries, keys, sources, templates and settings of one account MUST NOT be readable or usable by another, and the account MUST be derived from the authenticated context rather than from user-supplied input.
- **FR-002**: Each entry MUST record plugin ID, version, signature level, source address, parsed manifest, content fingerprint, status, submitter, approver, decision times and an optional configuration template.
- **FR-003**: Entries MUST follow this lifecycle only: submitted → approved or rejected; approved → revoked. Rejected and revoked are final for that version.
- **FR-004**: Plugin ID and version MUST be unique within an account's catalog, and the content, manifest, source and template of an entry MUST NOT change after submission. The one exception is replacing a template credential (FR-038).
- **FR-005**: On submission, System MUST fetch and fully verify the build (source, signature, checksums, ID and version consistency) and refuse it if any check fails.
- **FR-006**: System MUST refuse private submissions whose plugin ID matches a built-in plugin, a known public plugin, or a plugin already owned by a different publisher in the account.
- **FR-007**: Curators MUST be shown the manifest summary, signing key, file list, assets, requested permissions, template settings, credential names, and a diff against the previously approved version, with added permissions and changed template destinations highlighted.
- **FR-008**: The review view MUST state that plugin code runs with server privileges and that requested permissions describe the plugin but do not confine it.
- **FR-009**: Submitter-provided text and metadata MUST be displayed as untrusted content that cannot run code in a viewer's browser.
- **FR-010**: Curators MUST be able to reject with a reason and to revoke with a reason, choosing whether to block running copies.

#### Permissions

- **FR-011**: Submit, curate and install MUST be separate permissions, enforced on the server for every action. None MUST imply another.
- **FR-012**: A user MUST NOT be able to approve an entry they submitted, whatever roles they hold.
- **FR-013**: Submit and curate permissions MUST be granted at account level. Administering a single organization or stack MUST NOT confer them.
- **FR-014**: Installing, pinning, unpinning and opting in to auto-provisioning MUST require install permission for the target stack. Because installed plugins are shared by every organization on a stack, organization-only administrators MUST NOT receive this permission by default.
- **FR-015**: Only account admins MUST be able to manage keys, artifact sources, internal plugin designations and account defaults. The curator role MUST NOT include any of these.
- **FR-016**: Any organization member MUST be able to list approved entries and view their descriptive details. Unapproved entries, source addresses, full manifests and template settings MUST be visible only to authors (their own submissions), curators, stack admins (approved entries) and account admins.

#### Signing and verification

- **FR-017**: System MUST load a Hub-managed plugin only when it has a valid signature from a trusted, unrevoked key and all its files match the signed checksums, with no unsigned extra files. Existing development or unsigned-plugin exemptions MUST NOT apply to Hub-managed plugins.
- **FR-018**: System MUST bind each trusted key to its origin. Public signature levels MUST be accepted only from Grafana's keys, and the private level in Plugin Hub only from that account's keys. A manifest's own claim of level or publisher MUST NOT be sufficient.
- **FR-019**: A private manifest MUST list at least one permitted stack address, and the plugin MUST load only on a stack whose own configured address matches.
- **FR-020**: Synchronizing upstream public keys MUST NOT add, replace or remove account keys, and an account key MUST NOT be registered under an identifier used by a public key.
- **FR-021**: System MUST store only the public half of account signing keys. It MUST NOT accept or store the private half.
- **FR-022**: Customers MUST be given a supported way to sign a plugin with their account key in their own build process, without contacting Grafana services.
- **FR-023**: An account admin MUST be able to designate plugin IDs as internal at account level. Designation identifies a plugin as eligible for the adoption path and MUST NOT exempt it from signature verification, review or checksums.
- **FR-024**: For a designated plugin that predates signing, System MUST support adoption: produce a manifest covering its exact contents for the account admin to sign with the account key, after which it follows the normal submission and review path.
- **FR-025**: Account admins MUST be able to have several active keys, retire a key (existing approved versions keep working, new submissions are refused) and revoke a key (nothing signed by it is trusted).

#### Fetching, installing and withdrawing

- **FR-026**: System MUST fetch archives and assets only from the public plugin source (Grafana-signed entries only), the account's artifact store, or hosts registered by an account admin. Hosts MUST match exactly, and this MUST be re-checked for every redirect and at every fetch.
- **FR-027**: Fetches MUST use encrypted, certificate-verified connections, MUST NOT read local files, and MUST NOT reach loopback, link-local or cloud-metadata addresses. Private network addresses MUST be reachable only for registered hosts. Source credentials MUST be sent only to the host they belong to.
- **FR-028**: Every asset listed outside the archive MUST have a checksum covered by the signature and MUST be verified before use. Users' browsers MUST receive only the verified content.
- **FR-029**: Before each install, update and load, System MUST confirm that the version is approved, not blocked, signed by a key that is not revoked, and identical to the approved content.
- **FR-030**: Prefetching MUST be limited to approved entries, follow all fetch and verification rules, and never load or run anything.
- **FR-031**: System MUST verify content in isolation before placing it in the plugins location, enforce limits on download size, unpacked size and file count, and refuse content that would write outside the plugin's folder.
- **FR-032**: If an install or update fails, System MUST leave the previous version working and leave no partial content behind.
- **FR-033**: Revoking a version or key MUST stop new installs account-wide immediately. When blocking is chosen, or a key is revoked, running copies on reachable stacks MUST be stopped within 15 minutes. A stack that was unreachable MUST apply the block when it reconnects.

#### Configuration templates

- **FR-034**: Template credentials MUST be separated from other settings on submission, encrypted at rest through the existing secrets facility, and write-only. Their values MUST NOT appear in any response, page, diff, log, audit event, metric or error for any role.
- **FR-035**: Submissions MUST be refused when a value the plugin declares as secret, or a commonly recognized credential field, is placed among the non-secret settings.
- **FR-036**: Before confirming an install, stack admins MUST see the non-secret settings, the credential names, and who will be able to query the resulting data source under that stack's default permissions.
- **FR-037**: Creating a data source from a template MUST require the installer to have permission to create data sources in the chosen organization, and the result MUST be subject to the stack's normal data-source permissions.
- **FR-038**: Publishers and account admins MUST be able to replace a template credential without a new plugin version. Changing any non-secret setting MUST require a new reviewed version.
- **FR-039**: Template credentials MUST be tied to the approved destination. Changing the destination of a resulting data source MUST require credentials to be entered again.
- **FR-040**: Plugin updates MUST NOT overwrite data-source settings changed on a stack.

#### Provisioning, updates and pinning

- **FR-041**: Auto-provisioning MUST be off by default and enabled per stack by that stack's admin, with a separate choice for applying templates.
- **FR-042**: Curators MUST be able to see rollout status per stack (pending, installed, failed with reason).
- **FR-043**: System MUST limit simultaneous fleet downloads per account, with a default of 10 that account admins can change, and MUST retry failures with increasing delay.
- **FR-044**: System MUST periodically update unpinned Hub-managed plugins to the newest approved compatible version of the same plugin from the same publisher and signature origin, and MUST NOT downgrade automatically.
- **FR-045**: Automatic updates MUST stay within the installed major version by default. Account admins MUST be able to allow major upgrades.
- **FR-046**: Every version, public or private, MUST be individually approved before automatic updates can use it. Applying an approved version to a stack MUST NOT need another review.
- **FR-047**: Stack admins MUST be able to pin a plugin to an approved version and unpin it, per stack. Pinning to a version other than the installed one MUST go through a normal verified install.

#### Audit, privacy and rollout

- **FR-048**: System MUST audit submit, approve, reject, revoke, install, uninstall, update, pin and unpin, opt-in changes, template credential changes, and changes to keys, sources, internal designations and settings. Each event MUST carry actor (or the automated process), account, plugin, version, target stack where relevant, time and outcome. Refused and failed attempts MUST be included.
- **FR-049**: System MUST report usage metrics for entries published, approvals, installs, update lag and pin coverage, without credentials, source addresses or manifest contents.
- **FR-050**: In air-gapped mode, System MUST make no request outside the account's registered sources: no public listing, no key synchronization and no telemetry leaving the instance.
- **FR-051**: The catalog MUST present public and private entries together, with origin, publisher and approval status clearly shown.
- **FR-052**: The feature MUST be available only with a qualifying licence and its feature toggle enabled. With it off, plugin behaviour MUST be unchanged from today, except that existing blocks continue to apply.
- **FR-053**: Existing manually installed plugins MUST be unaffected unless an authorized admin explicitly moves them under Plugin Hub.
- **FR-054**: User documentation and an enablement guide MUST cover signing, adoption, key rotation, review responsibilities and revocation by general availability.

### Key Entities

- **Account**: the customer boundary that owns a catalog, keys, sources and settings, and contains one or more stacks.
- **Stack**: one Grafana deployment within an account, possibly with several organizations and replicas. Plugins are installed per stack.
- **Catalog Entry**: one version of one plugin in an account's catalog, with its manifest, content fingerprint, source, signature level, status and decision history.
- **Manifest**: the signed description of a plugin version: ID, version, signing key, permitted stack addresses, and checksums for files and assets.
- **Account Key**: a public verification key trusted by one account, in active, retired or revoked state.
- **Artifact Source**: a location the account trusts for plugin content, with optional access credentials.
- **Internal Plugin Designation**: an account admin's record that a plugin ID is first-party and eligible for adoption.
- **Shared Configuration Template**: data-source defaults attached to an entry; non-secret settings plus write-only credentials tied to a destination.
- **Hub Installation**: the state of a plugin on a stack: installed version, pin, last update result and rollout status.
- **Stack Provisioning Preference**: a stack's opt-in to auto-provisioning and template configuration, with target organization.
- **Audit Event**: a record of a governed action or refused attempt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 50% of Enterprise accounts publish one or more private plugins within 90 days of general availability.
- **SC-002**: The median time from approval to installation on all reachable opted-in stacks is under 10 minutes.
- **SC-003**: For unpinned plugins within the permitted major version, 90% of updates are applied within 48 hours of approval.
- **SC-004**: Accounts that adopt Plugin Hub have fewer plugins exempted from signature checks 90 days after adoption than before.
- **SC-005**: In release testing, 100% of unsigned, altered, wrongly signed, unapproved, revoked or wrong-source plugins are refused, with none of their code run.
- **SC-006**: In release testing, no template credential value can be recovered from any page, response, log, metric or audit record by any role.
- **SC-007**: A withdrawn version chosen for blocking stops running on 100% of reachable stacks within 15 minutes.
- **SC-008**: A stack admin can install an approved, templated data source and run a successful query in under 3 minutes without entering any connection details.
- **SC-009**: 100% of failed updates in release testing leave the previous version working.
- **SC-010**: 100% of governed actions, including refused attempts, can be traced to an actor, plugin, version, target and time.
- **SC-011**: In air-gapped testing, zero connections are attempted to destinations outside the account's registered sources.

## Assumptions

### PRD open questions, resolved

- **Internal plugin list scope**: per account, following the PRD's stated preference.
- **Template visibility before install**: stack admins see all non-secret settings and the names of credentials. Credential values are never visible, before or after install.
- **Key rotation**: overlapping active keys with separate retire and revoke actions. No forced schedule; the documentation recommends yearly rotation and immediate revocation on compromise.
- **Major version updates**: not automatic by default. This matches Grafana's existing default update strategy.
- **Install concurrency**: limited per account, 10 by default.

### Where this specification deliberately differs from the PRD

These choices should be confirmed by the PRD's owner and the scheduled AppSec review.

- **Internal plugins must be signed (§6.4)**. The PRD lets a plugin load because its ID is on a list. That contradicts "nothing loads that isn't signed", and an ID can be claimed by any archive. Adoption (FR-024) serves the same need by signing existing contents without rebuilding.
- **Credentials are never returned (§6.6, Appendix C)**. The PRD has the detail view return the whole template, and that view is open to every organization member. That conflicts with the PRD's own write-only rule in §6.9.
- **Account and public keys are separate trust sets (§6.4)**. The PRD puts them in one keyring. Today's key synchronization deletes keys not present upstream, and the signature level is read from the manifest, so a merged keyring could lose account keys or let one key type vouch for the other.
- **Permitted addresses mean the stack's address (§6.4)**. The PRD compares the manifest's addresses with the install origin. The existing check, and the PRD's own example manifest, use the address of the Grafana stack. Download origin is controlled separately by registered sources.
- **External assets need signed checksums (§6.3, Appendix B)**. The example manifest lists asset addresses without checksums, which would leave that code unverified.
- **Public plugins need account approval to be installed through Plugin Hub (§6.2)**. The PRD is silent. This satisfies the "approved-only" need and keeps updates from bringing in unreviewed versions.
- **Submitters cannot approve their own work (§6.9)**. Separate permissions alone do not guarantee separation when one person holds both.
- **Rejection and revocation journeys are added (§6.1, §6.8)**. The PRD has a revoked status but no way to reach it, and no outcome for a declined submission.

### Fixed product decisions carried into planning

- The PRD names these externally visible contracts, which planning should keep: feature toggle `pluginHub`; permissions `plugins.catalog:submit`, `plugins.catalog:curate` and `plugins:install`; settings `plugin_hub.allowed_hosts` and `internal_plugin_ids`; and the endpoints under `/api/plugin-hub` in PRD §6.8. Reject, revoke, unpin, key, source, preference and template-credential actions need additions to that list.
- Pinning uses the install permission, because the PRD assigns none.
- Existing plugin loading, signature checking and secrets facilities are extended rather than replaced. The existing signed manifest format is kept, and Appendix B is treated as illustrative only.
- The public "community" signature level, which exists today but is missing from the PRD's list, is supported alongside "grafana" and "commercial".

### Dependencies and context

- **Account services**: this repository has no concept of an account spanning several stacks. The feature depends on Enterprise/Cloud supplying a trusted account identity, account-level role assignment, a stack directory and a shared catalog reachable by every stack. Planning must settle this first; without it, only single-stack use can be delivered from this repository.
- **Licensing and audit**: licence enforcement and audit delivery may rely on Enterprise components outside this repository.
- **Release targets**: the PRD targets versions 11.5 and 11.6 and a Cloud date of 2026-05-18. The repository is already at 13.4 pre-release and that date has passed, so release targets need resetting. The phase order in Appendix D still holds.
- **Unsigned plugins today**: the PRD calls the existing unsigned setting global. In this codebase it is a per-plugin list, so SC-004 counts exempted plugins.
- **Artifact stores**: customers operate their own stores and keep approved artifacts available. Plugin Hub does not host the originals.

### Out of scope

- Replacing or re-hosting the public catalog, billing, and paid plugins.
- A sandbox for backend plugins, or runtime enforcement of a plugin's requested permissions.
- Automated malware or vulnerability scanning of submissions.
- Preventing installs made outside Plugin Hub. An account that needs an approved-only plugin set must also restrict the existing install methods.
- Percentage-based or scheduled staged rollouts; stacks control exposure through opt-in and pinning.
