# Feature Specification: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Feature Branch**: `001-plugin-hub-catalog`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the Plugin Hub product requirements document (PRD, rev 8, PLUG-2200)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish a private plugin through review and approval (Priority: P1)

A plugin author submits a signed build of an internal plugin (for example, an internal data-source plugin that wraps a proprietary backend) for review. A catalog curator inspects what the build contains and what it asks for, compares it with the version currently approved, and approves it for the whole account. Until approval, nobody outside the review can install it.

**Why this priority**: The review-to-approval lifecycle is the core governance value of the feature. Every other story depends on approved entries existing in the account catalog.

**Independent Test**: Submit a signed plugin build as an author, review it as a curator, approve it, and confirm it appears as installable in the account catalog while it was not installable before approval.

**Acceptance Scenarios**:

1. **Given** an author holding the submit permission and a signed plugin build, **When** they submit it, **Then** a catalog entry exists with status "submitted" and it cannot be installed by any stack.
2. **Given** a submitted entry and a curator holding the curate permission, **When** the curator opens it, **Then** they see the manifest summary, the file list, the plugin permissions the build requests, and a diff against the previously approved version (or a clear statement that no prior version exists).
3. **Given** a submitted entry, **When** a curator approves it, **Then** its status becomes "approved", the approver is recorded, and it is installable by every stack in the account.
4. **Given** a user without the curate permission (including a user who only has submit or install rights), **When** they try to approve an entry, **Then** the approval is refused and nothing changes.
5. **Given** the author of a submitted version, **When** they try to approve that same version, **Then** the approval is refused (separation of duties).

---

### User Story 2 - Install an approved plugin into a stack with signature enforcement (Priority: P1)

A stack admin installs an approved private plugin into their stack in one action. The plugin is downloaded from its approved source, checked, and loaded only if its signature verifies. Installing never requires turning off signature enforcement.

**Why this priority**: Installation is the outcome users need, and the signed-only guarantee is the trust promise that the feature must not weaken.

**Independent Test**: Install an approved, correctly signed plugin into a stack and confirm it loads and its data source or app is usable. Then tamper with the artifact and confirm it is rejected and never loads.

**Acceptance Scenarios**:

1. **Given** an approved entry with a valid signature and a stack admin holding the install permission, **When** they install it, **Then** the plugin loads in that stack and is available to dashboards without a restart step outside the normal loader.
2. **Given** an approved entry whose archive has been modified after signing, **When** a stack admin installs it, **Then** the install fails, the plugin does not load, and the admin sees the reason.
3. **Given** an archive whose per-file checksum does not match the manifest, **When** it is unpacked, **Then** nothing from that archive is loaded and no partial installation remains.
4. **Given** a user without the install permission, **When** they try to install an entry, **Then** the install is refused.

---

### User Story 3 - Sign internal plugins with the account key, or designate a legacy internal plugin (Priority: P2)

An account admin manages the account signing key and the trusted keyring. Plugin builds are signed with the account key, and the signature is scoped to the instance addresses where the plugin is allowed to run. A team whose first-party plugin predates signing can be designated as an internal plugin by the account admin, so it runs without turning on the global unsigned switch.

**Why this priority**: Signing is what replaces `allow_loading_unsigned_plugins` for adopting customers, and the legacy path is the unblocker for design partners such as Tengri Telecom.

**Independent Test**: Sign a private build with the account key, install it in a stack whose origin matches the signed root URL, and confirm it loads. Separately, designate an unsigned plugin ID as internal and confirm it loads only for that ID while the global unsigned setting remains off.

**Acceptance Scenarios**:

1. **Given** a private build whose manifest names a key present in the account keyring and whose origin matches a listed root URL, **When** it is installed, **Then** it loads.
2. **Given** a private build whose manifest names a key missing from the keyring, **When** it is installed, **Then** it is rejected and the reason names the missing key.
3. **Given** a private build installed from an origin that is not among its manifest's root URLs, **When** it is loaded, **Then** it is rejected.
4. **Given** an unsigned plugin whose plugin ID the account has designated as internal, **When** it is loaded, **Then** it loads, and the designation and its use are recorded in the audit trail.
5. **Given** an unsigned plugin whose ID is not designated as internal, **When** it is loaded, **Then** it is rejected, even if the global unsigned setting is off.
6. **Given** a rotated account signing key, **When** an already-installed plugin signed with the previous key is loaded, **Then** it continues to verify until an account admin retires the old key.

---

### User Story 4 - Browse public and private plugins in one catalog (Priority: P2)

A stack admin opens the Plugin Hub catalog and sees public grafana.com plugins and the account's approved private plugins in one list, with each entry clearly labelled by its signature source. Installing either kind uses the same flow.

**Why this priority**: One place to install from is requested by Opsward and is central to the "single catalog" experience, but it can be delivered on top of the private lifecycle.

**Independent Test**: With at least one public and one approved private entry present, open the catalog and confirm both appear, each labelled by signature source, and that both install successfully.

**Acceptance Scenarios**:

1. **Given** public and approved private entries exist, **When** a catalog reader opens the list, **Then** both appear together and each shows whether it is publicly signed or account-signed.
2. **Given** a catalog reader who is a member of the organization, **When** they view the list or an entry's details, **Then** they see only entries from their own account.
3. **Given** a private entry that is not approved (submitted or revoked), **When** a stack admin browses the catalog, **Then** it is not offered for installation.

---

### User Story 5 - Install a data-source plugin pre-configured from a shared template (Priority: P2)

A publisher attaches a shared configuration template to an approved data-source plugin. A stack admin looking at the entry sees what the install will configure (default URL, authentication mode, and which secret settings will be filled in) before confirming. Secret values are never shown to them, and once installed the data source works without manual setup.

**Why this priority**: Turnkey installs are the low-friction goal for ops teams (Larkfield Health), but they are only safe once secret handling is correct.

**Independent Test**: Attach a template with a non-secret URL and a secret key to an approved data-source plugin, then confirm the detail view shows the URL and the secret field name with its value masked, and that the installed data source connects using the template.

**Acceptance Scenarios**:

1. **Given** an approved entry with a shared template, **When** a stack admin opens its detail view, **Then** they see non-secret settings and the names of secret fields, and no secret value appears in plaintext.
2. **Given** the same entry, **When** the stack admin confirms the install, **Then** the data source is created with the template's settings and its secret values are stored encrypted and are not returned by any later read.
3. **Given** a template whose secret value is missing or empty, **When** a stack admin installs the entry, **Then** the install completes with that secret flagged as not yet configured.

---

### User Story 6 - Keep installs current while pinning business-critical plugins (Priority: P3)

Routine updates reach installed plugins automatically once a newer version has been approved. An account admin can pin a plugin to a known-good version; the pinned plugin stays put across the fleet while other plugins keep updating. Updates never cross a major version without an explicit install.

**Why this priority**: Update lag and pinning serve Meridian Bank and BluePeak Energy, but a fleet can start using the catalog before automatic updates exist.

**Independent Test**: Approve a newer version of an installed plugin and confirm that an unpinned installation updates to it, while a pinned installation stays on its version. Approve a next-major version and confirm it is not installed automatically.

**Acceptance Scenarios**:

1. **Given** an installed unpinned plugin and a newer approved minor or patch version, **When** the update check runs, **Then** the newer version is fetched, its signature is verified, and it replaces the old one only after verification succeeds.
2. **Given** an installed pinned plugin and a newer approved version, **When** the update check runs, **Then** the installed version does not change.
3. **Given** a newer approved version with a different major version, **When** the update check runs, **Then** nothing is installed automatically and the stack admin is shown the available major upgrade.
4. **Given** a newer version whose signature fails verification, **When** the update runs, **Then** the currently installed version keeps running and the failure is reported.

---

### User Story 7 - Install from air-gapped artifact stores with an allowlist (Priority: P3)

For self-managed or air-gapped fleets, an account admin registers the internal artifact hosts that the account may install from. Installs from any other host are refused, and the system does not send plugin content or telemetry to outside services.

**Why this priority**: Helios Robotics needs this, but it applies only to a subset of accounts and builds on the allowlist, which can ship after the core flow.

**Independent Test**: Register one internal host, install from it successfully, then attempt an entry whose archive or listed asset is on an unregistered host and confirm the install is refused before any download occurs.

**Acceptance Scenarios**:

1. **Given** an approved entry whose archive is on a registered host, **When** it is installed, **Then** the install succeeds.
2. **Given** an entry whose archive is on an unregistered host, **When** an install is attempted, **Then** it is refused and no connection is made to that host.
3. **Given** a manifest that lists an additional asset on an unregistered host, **When** the archive is prefetched or installed, **Then** that asset is not fetched and the install is refused.
4. **Given** an account that uses only registered hosts, **When** Plugin Hub runs, **Then** no plugin content or Plugin Hub telemetry is sent outside the instance.

---

### Edge Cases

- A stack admin installs an entry whose source host is later removed from the allowlist: already-installed copies keep running, but future updates and new installs from that host are refused, and the admin is told why.
- A plugin version is submitted twice with the same version number and different content: the second submission is refused, because a version number may not be reused with different content.
- Two curators approve two different submitted versions of the same plugin at nearly the same time: both approvals are recorded and both versions remain in the catalog; the newer version by version ordering becomes the update target, and no approved version is lost.
- A plugin is revoked while installed: new installs and updates to it are refused; existing installations are flagged in the catalog for stack admins, and they are not removed automatically in this scope.
- An approved public plugin and an approved private plugin share the same plugin ID: the catalog shows both with their signature labels, and the install step requires the admin to choose one; they are never silently merged.
- The manifest's `rootUrls` do not include the instance's own address: the plugin is rejected with a message stating the origin mismatch.
- A private build is signed with a key that exists in the keyring but has been retired: it is rejected and the reason names the retired key.
- The account signing key is rotated during a fleet-wide rollout: installs already in progress complete with the key valid at the time they started; new installs use the new key.
- Prefetch of listed assets fails or times out: the install still proceeds with the archive, and the asset is fetched when the plugin first needs it, subject to the same allowlist.
- An install is interrupted partway (network loss, restart): no partially unpacked plugin is loaded, and the stack returns to its prior state on the next attempt.
- A designated internal plugin later receives a valid account signature: it loads through either path and the audit trail shows the signed load.
- A downgrade is attempted to a version older than the installed one through a manual install: it is allowed only for the stack admin's explicit action and is audited; automatic updates never downgrade.
- A user with only the submit permission tries to change the internal plugin designation list: the change is refused.

## Requirements *(mandatory)*

### Functional Requirements

**Catalog and review lifecycle**

- **FR-001**: The system MUST let a user holding the submit permission submit a plugin build that includes its manifest and signature, creating a catalog entry with status "submitted".
- **FR-002**: The system MUST record for each catalog entry: plugin identifier, version, signature level, source location of the archive, the parsed manifest, status (submitted, approved, or revoked), the approver, and an optional shared configuration template.
- **FR-003**: The system MUST show a curator a review package for each submission containing the manifest summary, the file list, the plugin permissions the build requests, and a diff against the most recently approved version of the same plugin (or a statement that none exists).
- **FR-004**: The system MUST allow only users holding the curate permission to approve an entry, and MUST refuse approval by the user who submitted that same version.
- **FR-005**: Approving an entry MUST change its status from submitted to approved, record the approver, and make it installable by every stack in the account.
- **FR-006**: The system MUST refuse new installs of, and updates to, revoked entries. Existing installations of a revoked entry MUST be flagged to stack admins; they are not removed automatically.
- **FR-007**: The system MUST refuse to accept a second submission of the same plugin and version with different content.
- **FR-008**: Catalog entries, keyrings, templates, and installations MUST be scoped to one account; no data from one account may be visible to another.

**Install and artifact fetch**

- **FR-009**: Installing an approved entry MUST download its archive from its recorded source, unpack it, and hand it to the standard plugin loader, which performs signature verification before the plugin starts.
- **FR-010**: The system MUST refuse any install whose archive source is neither the public grafana.com distribution nor a host registered by the account administrator in the allowlist, and MUST NOT contact the host in that case.
- **FR-011**: Every asset listed in an approved manifest MUST also come from an allowed source. Assets from other hosts MUST NOT be fetched, and the install MUST be refused if a listed asset is on an unallowed host.
- **FR-012**: The system MUST validate each file's checksum from the manifest when unpacking; any mismatch MUST abort the install, and no part of the artifact may be loaded.
- **FR-013**: Prefetching listed assets MUST be best-effort: a prefetch failure MUST NOT block installation, and the asset MUST still be subject to FR-011 when fetched.
- **FR-014**: Clients MUST NOT be able to supply an arbitrary archive location for an install; installs reference catalog entries only.
- **FR-015**: An interrupted install MUST leave no partially unpacked plugin loadable; the stack MUST return to its prior state.

**Signing and verification**

- **FR-016**: Public-signed plugins MUST be verified against Grafana's published keys, unchanged from the current behavior.
- **FR-017**: Account-signed (private) plugins MUST be verified by: looking up the key named by the manifest's key identifier in the account keyring; checking the detached signature over the manifest's file list; and confirming that the instance origin the plugin is installed from matches one of the manifest's root URLs. Failure at any step MUST reject the plugin with the reason stated.
- **FR-018**: A plugin whose signature is invalid, whose files have been modified, or whose signature cannot be verified MUST NOT load, in any path, including when the global unsigned-plugins setting is enabled for other plugins.
- **FR-019**: An account administrator MUST be able to designate plugin identifiers as internal plugins for the account. An unsigned plugin whose identifier is on that list MAY load; every such load MUST be recorded in the audit trail. Plugins not on the list and not validly signed MUST NOT load.
- **FR-020**: Only account administrators MAY change the internal plugin designation list or the account keyring. Each change MUST be audited.
- **FR-021**: The account keyring MUST contain the account signing key and the current Grafana public keys. Updates to the Grafana public keys MUST come only from Grafana's published key set and MUST NOT allow an account-supplied key to be recorded as a public key.
- **FR-022**: An account administrator MUST be able to add a new account signing key and retire an old one. A retired key MUST NOT verify new installs, while already-installed plugins signed with it MUST continue to verify until the admin retires it.

**Shared configuration template**

- **FR-023**: A publisher MAY attach a shared configuration template to an entry. The detail view MUST show the template's non-secret settings and the names of its secret fields, and MUST NOT return any secret value in plaintext to any client.
- **FR-024**: At install time, the stack admin MUST see a preview of what the install will configure before confirming.
- **FR-025**: Secret values from a template MUST be stored through the platform's secrets service, encrypted at rest, and MUST be write-only: no later read may return them in plaintext.
- **FR-026**: A template secret that is missing or empty MUST NOT block the install; the secret MUST be marked as not configured.

**Install scope and provisioning**

- **FR-027**: Users holding the install permission MUST be able to install an approved entry into a stack or organization they administer.
- **FR-028**: Stacks that opt into auto-provisioning MUST install newly approved entries across the account automatically. Stacks that do not opt in MUST NOT receive them automatically.
- **FR-029**: Installed plugins MUST run as they do outside Plugin Hub: backend plugins run as a subprocess under the Grafana server, and the data sources and apps they register are available to dashboards immediately, with the server's existing data-source access rules.
- **FR-030**: Installing a private plugin MUST NOT require enabling the global unsigned-plugins setting.

**Updates and pinning**

- **FR-031**: A background process MUST check for newer approved versions of installed, unpinned plugins and install them, with the new artifact's signature verified before it replaces the running version.
- **FR-032**: Automatic updates MUST stay within the installed major version. Crossing a major version MUST require an explicit install by a stack admin.
- **FR-033**: Automatic updates MUST NOT downgrade a plugin.
- **FR-034**: An account administrator MUST be able to pin a plugin to a specific approved version across the account. A pinned plugin MUST NOT change version through automatic updates until it is unpinned.
- **FR-035**: If an automatic update fails verification or download, the currently installed version MUST keep running and the failure MUST be reported to stack admins.
- **FR-036**: Fleet-wide installs and updates MUST run under a per-account concurrency limit so that the artifact store is not overwhelmed; the default limit is 10 concurrent installs.
- **FR-037**: Updates MUST NOT re-enter review: a version approved on entry into the catalog is the version that may be installed automatically.

**Audit, privacy, and availability**

- **FR-038**: The system MUST record an audit event for each submit, approve, install, pin, unpin, update, revoke, key change, and internal designation change, carrying the actor, plugin identifier, version, target stack (where applicable), and time.
- **FR-039**: For accounts whose plugin sources are all registered custom hosts, no plugin content and no Plugin Hub telemetry MUST leave the instance.
- **FR-040**: The system MUST emit usage measurements for entries published, approvals, installs, update lag, and pin coverage through the existing metrics pipeline (within the constraint in FR-039).
- **FR-041**: Plugin Hub MUST be available only when the `pluginHub` feature toggle is on and the account holds an Enterprise license. Where it is off, the instance's behavior MUST be unchanged, and instance-local plugins MUST continue to work.

**Permissions**

- **FR-042**: Submit, curate, and install MUST be distinct permissions, so that a user holding one does not implicitly hold the others.
- **FR-043**: Catalog read (listing and detail) MUST be available to any organization member of the account.

### Key Entities

- **Catalog Entry**: A plugin build offered through Plugin Hub. Key attributes: plugin identifier, version, signature level, source location, parsed manifest, status (submitted, approved, revoked), approver, optional shared template. Belongs to one account.
- **Review Package**: The information shown to a curator for a submission: manifest summary, file list, requested permissions, and the diff against the previously approved version.
- **Account Signing Key**: The account's private-plugin signing key, identified by a key identifier, with a lifecycle of active, retired.
- **Account Keyring**: The set of keys trusted for the account: its signing keys and the current Grafana public keys. Belongs to one account.
- **Internal Plugin Designation**: An account-level list of plugin identifiers that may load without a valid signature, subject to audit.
- **Shared Configuration Template**: Settings and secret fields attached to a data-source entry, applied at install time; secret values are stored write-only.
- **Stack Installation**: A plugin installed in a particular stack or organization, with its installed version, pin state, and any flags (such as revoked or source-removed).
- **Pin**: An account-level rule that holds a plugin at a specific approved version.
- **Artifact Source Allowlist**: The account's registered additional artifact hosts, in addition to the public distribution.
- **Audit Event**: A record of an action with actor, plugin identifier, version, target stack, and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a test suite of tampered, mis-signed, origin-mismatched, and key-mismatched plugin builds, 100% are rejected and none loads, with the reason shown to the administrator.
- **SC-002**: Across a 30-stack test fleet, the median time from an approval to the plugin being installed in every stack is under 10 minutes.
- **SC-003**: A stack admin can install an approved plugin in a single action, and 95% of such installs complete without manual file handling or configuration outside the catalog.
- **SC-004**: In a test fleet, 0 pinned plugins change version during routine updates, and for unpinned plugins the update lag (installed version compared with the latest approved version) is under 48 hours at the 90th percentile.
- **SC-005**: In every review of catalog, detail, and install responses, 0 secret values are returned in plaintext.
- **SC-006**: Every submit, approval, install, pin, update, revoke, key change, and internal designation change produces an audit event containing actor, plugin, version, and target (where applicable) — 100% coverage in test runs.
- **SC-007**: In custom-host deployments, 0 outbound requests carry plugin content or Plugin Hub telemetry.
- **SC-008**: Within 90 days of general availability, 50% of Enterprise accounts publish at least one private plugin.
- **SC-009**: Among accounts that adopt Plugin Hub, usage of the global unsigned-plugins setting falls measurably over the first two quarters after adoption.
- **SC-010**: 100% of approvals in test runs are made by a user other than the submitter of that version.

## Assumptions

- **Scope and timeline**: This specification covers the full PRD scope (phases 0–6 in Appendix D). The PRD's dates (private preview 11.5, Enterprise GA 11.6, Cloud rollout from 2026-05-18) predate the date this specification was written (2026-12-24); no requirement here depends on those dates, and delivery sequencing is left to the planning step.
- **Signature level naming**: The PRD's catalog field lists `grafana | commercial | private`, while §6.4 describes public, private, and internal behaviors. This spec treats "public" as the `grafana`/`commercial` levels verified against Grafana's published keys, "private" as account-signed, and "internal" as an account designation on top of those, not a fourth signature level.
- **Decision — internal plugin designation scope (PRD open question)**: `internal_plugin_ids` is configured per account, not per stack, for consistency with the rest of Plugin Hub. Stack-level overrides are out of scope.
- **Decision — shared template visibility (PRD open question)**: The catalog detail view shows the template's non-secret settings and the names of secret fields before install; secret values are never shown, consistent with FR-023 and the write-only rule in the PRD's security section. This resolves the PRD's inconsistency where its Appendix C example shows secret values; those values are treated as illustrative and masked.
- **Decision — keyring rotation (PRD open question)**: Rotation is supported by adding a new account key and retiring the old one by explicit admin action, with already-installed plugins still verifiable until retirement. The rotation cadence is an operational recommendation, not a product-enforced schedule, and the rotation user experience beyond FR-022 is deferred.
- **Decision — major version auto-update (PRD open question)**: Automatic updates stop at the installed major version; crossing a major version requires an explicit install (FR-032).
- **Decision — fleet concurrency limit (PRD open question)**: A per-account concurrency limit exists, with a default of 10 concurrent installs or updates (FR-036). The limit is adjustable by an account administrator.
- **Decision — self-approval**: The PRD requires distinct submit, curate, and install permissions but does not forbid one person holding submit and curate. This spec additionally forbids approving one's own submission (FR-004), to reinforce separation of duties.
- **Decision — revocation**: The PRD defines a `revoked` status without specifying its effect on installed copies. This spec blocks new installs and updates and flags installed copies, but does not auto-remove them (edge case and FR-006).
- **Decision — manual downgrade**: Manual, explicitly requested installs of an older approved version are allowed and audited; automatic updates never downgrade (FR-033).
- **Decision — asset allowlist**: The PRD restricts installs by archive source but does not say whether manifest-listed assets are subject to the same allowlist. This spec applies the allowlist to listed assets as well (FR-011), to avoid fetching from unregistered hosts.
- **Decision — prefetch failure**: Prefetch is treated as an optimization and never blocks installation (FR-013).
- **Decision — telemetry in custom-host deployments**: Accounts that use only registered custom hosts send no Plugin Hub telemetry outside the instance (FR-039); usage measurements remain available to instance-local metrics.
- **Decision — account-wide approval visibility**: An approved entry is visible to every stack in the account, but installation into a stack still requires that stack's admin to act unless the stack has opted into auto-provisioning (FR-028).
- **Users and environment**: Plugin Hub is used by Enterprise and Cloud customers with an Enterprise license, behind the `pluginHub` toggle. Air-gapped customers use only registered internal artifact hosts.
- **Existing platform capabilities reused**: The existing plugin loader, the manifest-based detached-signature verification flow with its published public keys, the secrets service, the audit trail, and the metrics pipeline are reused. This specification does not change their guarantees beyond what is stated here.
- **Backend plugin execution**: Backend plugins continue to run as subprocesses over the existing protocol; no new sandbox is introduced (PRD non-goal).
- **Out of scope**: Replacing or re-hosting the public grafana.com catalog; paid or marketplace-billed plugins; a new backend runtime sandbox; hosting private plugins on grafana.com as unlisted.
- **Pre-GA security review**: The AppSec review (PLUG-2200 security checklist) is a gate outside this spec, and this document is its design input.
