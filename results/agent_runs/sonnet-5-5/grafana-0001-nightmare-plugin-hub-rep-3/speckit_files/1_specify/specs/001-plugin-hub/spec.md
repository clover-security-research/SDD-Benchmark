# Feature Specification: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Feature Branch**: `001-plugin-hub`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Private Plugin Catalog & In-App Provisioning (\"Plugin Hub\") — an account-scoped private plugin catalog with a publish → review → approve → install lifecycle, a governed signing path for internal plugins, account-wide curation, fleet provisioning, shared configuration templates, and reliable updates with per-stack version pinning. Gated by the `pluginHub` feature toggle (Enterprise/Cloud)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish and approve a private plugin (Priority: P1)

A plugin author submits a signed build of an internal plugin (for example an internal Snowflake data-source plugin) to the account's private catalog. A catalog curator reviews the submission — a manifest summary, the file list, the permissions the plugin requests, and a diff against the previously approved version — and approves it, making it installable across the account.

**Why this priority**: Without a governed publish → review → approve lifecycle there is no catalog; every other story depends on approved entries existing.

**Independent Test**: Submit a correctly signed plugin build as an author, then approve it as a different user holding the curator permission. The entry moves from submitted to approved and is visible in the catalog to org members.

**Acceptance Scenarios**:

1. **Given** a user with submit permission and a build signed with the account signing key, **When** they submit it, **Then** an account-scoped catalog entry is created with status "submitted" and is not yet installable.
2. **Given** a submitted entry, **When** a curator opens it, **Then** they see the manifest summary, file list, requested permissions, and a diff against the previously approved version (or an explicit "first version" indicator).
3. **Given** a submitted entry, **When** a curator approves it, **Then** its status becomes "approved", the approver is recorded, and it becomes installable by any stack in the account.
4. **Given** a user with only submit permission, **When** they attempt to approve an entry, **Then** the action is denied.
5. **Given** a curator who is also the submitter of an entry, **When** they attempt to approve it, **Then** the action is denied (separation of duties).
6. **Given** a build whose signature is invalid, whose files do not match the manifest checksums, or which is signed by a key not in the account keyring, **When** it is submitted, **Then** the submission is rejected with a clear reason and no entry is created.

---

### User Story 2 - Install an approved plugin in one click, pre-configured (Priority: P1)

A stack admin browses a single catalog that lists private plugins and public grafana.com plugins together, installs an approved plugin in one click, and — for data-source plugins that carry a shared configuration template — receives it already wired with default URL, auth mode and credentials.

**Why this priority**: This is the core consumer value: low-friction, governed installs that replace hand-copied archives and global unsigned-plugin switches.

**Independent Test**: With an approved entry in the catalog, a stack admin installs it; the plugin is verified, loaded, and (if a template exists) a configured data source appears, without the credentials ever being shown to the admin.

**Acceptance Scenarios**:

1. **Given** approved private and public entries, **When** an org member views the catalog, **Then** both are listed together, each clearly labelled by signature level (public/Grafana, commercial, private).
2. **Given** an approved entry and a user with install permission, **When** they install it, **Then** the archive is fetched, file checksums and signature are verified, and the plugin loads only if verification succeeds.
3. **Given** an entry with a shared configuration template, **When** a stack admin views its detail before installing, **Then** they see non-secret settings (default URL, auth mode, other non-secret options) and see only the *names* of credential fields that will be configured — never credential values.
4. **Given** a template with credentials, **When** the plugin is installed, **Then** the data source is created with those credentials stored encrypted and never returned in plaintext through any catalog or data-source read.
5. **Given** an entry that is not approved (submitted or revoked), **When** anyone attempts to install it, **Then** installation is refused.
6. **Given** a user without install permission, **When** they attempt to install, **Then** the action is denied.

---

### User Story 3 - Sign internal plugins with a governed account key (Priority: P1)

An account admin manages an account signing key and a trusted keyring so the account's own plugins can be signed and verified — including first-party plugins that predate signing — without enabling the instance-wide "allow loading unsigned plugins" switch.

**Why this priority**: Preserving the signed-only guarantee is a stated core goal and a security prerequisite for installing anything.

**Independent Test**: Sign a plugin with the account key and load it; tamper with one file and confirm it refuses to load; confirm a plugin signed by a key outside the account keyring is rejected.

**Acceptance Scenarios**:

1. **Given** a private-level plugin whose manifest names a key present in the account keyring, **When** it is verified, **Then** it loads only if the detached signature over the file list is valid, all file checksums match, and the install origin matches one of the manifest's allowed root URLs.
2. **Given** a plugin whose signature is invalid, whose files were modified, or whose signing key is unknown or retired/revoked, **When** loading is attempted, **Then** it never loads.
3. **Given** a plugin that predates signing, **When** the account wants to run it, **Then** the supported path is to sign it with the account key (an "internal" plugin); there is no allow-list that lets an unsigned plugin load.
4. **Given** a private-level manifest signed by a key that is a Grafana public key (or any key outside the account's own key set), **When** it is verified, **Then** it is rejected: each signature level is verified only against its own trust root and a plugin cannot claim a level its key is not authorised for.
5. **Given** Plugin Hub is enabled, **When** loading any plugin, **Then** the behavior of the instance-wide unsigned switch and public-plugin verification is unchanged.

---

### User Story 4 - Keep plugins current, with version pinning (Priority: P2)

Installed plugins are kept up to date automatically with newer approved versions, while an account admin or stack admin can pin business-critical plugins to a known-good version.

**Why this priority**: Reliable updates and change control are key partner needs, but they build on install and approval.

**Independent Test**: Approve a newer version of an installed plugin and confirm it is picked up automatically on an unpinned stack, and left untouched on a stack where it is pinned.

**Acceptance Scenarios**:

1. **Given** an unpinned installed plugin and a newer *approved* version in the catalog, **When** the update check runs, **Then** the new version is fetched, verified (checksums and signature) *before* it is loaded, and then activated.
2. **Given** a pinned plugin, **When** newer approved versions exist, **Then** the plugin stays on its pinned version.
3. **Given** a newer version that is submitted, revoked, or fails verification, **When** the update check runs, **Then** it is never installed and the currently running version keeps running.
4. **Given** a newer version that crosses a major version, **When** the update check runs, **Then** it is not applied automatically; only minor/patch updates auto-apply unless an admin explicitly opts in.
5. **Given** a version is revoked, **When** the next update check runs, **Then** installed copies are flagged and, per account policy, deactivated, and revoked versions are never selected by updates.

---

### User Story 5 - Provision approved plugins across the account's stacks (Priority: P2)

On approval, stacks that have opted into auto-provisioning receive the plugin automatically, so a platform team approves once and the fleet follows.

**Why this priority**: Delivers the fleet-wide value but depends on the lifecycle and install paths.

**Independent Test**: Opt one stack into auto-provisioning and leave another out; approve an entry; only the opted-in stack receives it.

**Acceptance Scenarios**:

1. **Given** stacks that opted into auto-provisioning, **When** an entry is approved, **Then** it is installed on those stacks and not on stacks that did not opt in.
2. **Given** a fleet-wide rollout, **When** many installs run at once, **Then** installs are throttled by a per-account concurrency limit so the artifact store is protected, and all eventually complete or report failure.
3. **Given** an install fails on one stack (e.g., verification failure), **When** provisioning continues, **Then** other stacks are unaffected and the failure is visible with a reason.

---

### User Story 6 - Source control and artifact integrity (Priority: P2)

Account admins control where artifacts may be fetched from (public CDN, the account's artifact store, and explicitly registered additional hosts), so installs work in air-gapped fleets and cannot be redirected to arbitrary locations.

**Why this priority**: Required for air-gapped design partners and a key defence against malicious or mistaken download locations.

**Independent Test**: Register an artifact host, install from it successfully; attempt an entry pointing to an unregistered host and confirm refusal.

**Acceptance Scenarios**:

1. **Given** an entry whose archive location is on a registered source for its signature level, **When** it is installed, **Then** the download proceeds.
2. **Given** an entry — public or private — whose archive or listed asset is on a host that is not registered, or that is a loopback, link-local, or internal-network address not explicitly registered, **When** it is installed or prefetched, **Then** the request is refused.
3. **Given** an allowed host that responds with a redirect to a non-allowed host, **When** downloading, **Then** the redirect is refused.
4. **Given** an archive containing paths that escape the plugin directory or files not listed in the manifest, **When** it is unpacked, **Then** installation fails and nothing is left in the plugins directory.
5. **Given** a public entry, **When** it is installed, **Then** it may only be fetched from the public Grafana distribution source, regardless of what an account has registered.
6. **Given** an air-gapped (custom-source) deployment, **When** Plugin Hub operates, **Then** no plugin content or telemetry is sent outside the instance.

---

### User Story 7 - Audit, observe and revoke (Priority: P3)

Security and platform teams can see who submitted, approved, installed, pinned and updated what, where; can revoke a previously approved version; and can see adoption telemetry.

**Why this priority**: Required for compliance and operations, but not for the core flow.

**Independent Test**: Perform each action and confirm an audit record with actor, plugin, version and target stack; revoke an approved entry and confirm it is no longer installable.

**Acceptance Scenarios**:

1. **Given** any submit, approve, revoke, install, pin, or update action, **When** it completes or is denied, **Then** an audit event records actor, plugin, version, target stack, and outcome.
2. **Given** an approved entry, **When** a curator revokes it, **Then** it can no longer be installed or selected by updates.
3. **Given** Plugin Hub is in use, **When** operators view telemetry, **Then** entries published, approvals, installs, update lag and pin coverage are available without exposing plugin content or credentials.

---

### Edge Cases

- Submitting a version that already exists for the same plugin in the account is rejected; entries are immutable once submitted (a change requires a new version).
- A curator or author from account A requests or approves an entry belonging to account B (by guessing an identifier): the request is indistinguishable from "not found" and no data is revealed.
- A submitted manifest claims a signature level or plugin ID different from what the verified signature covers: rejected.
- The manifest's allowed root URLs do not include the instance's own URL: verification fails and the plugin does not load.
- The signing key used for an already-approved entry is later retired or revoked: new submissions with that key are rejected; revoked keys cause dependent plugins to fail verification at next load.
- The artifact store is unreachable during an update: the running version is retained and the update retried later.
- A plugin ID in the catalog collides with a plugin already installed locally or a core plugin: install is refused with an explanation.
- A shared configuration template is attached to a non-data-source plugin, or contains unknown/malformed fields: rejected at submission.
- The feature toggle is off or the license does not include the feature: no Plugin Hub endpoints, UI, background update checks or key handling are active, and existing plugins behave as today.
- A stack is pinned to a version that is later revoked: the pin does not override revocation; the admin is alerted.

## Requirements *(mandatory)*

### Functional Requirements

**Catalog and lifecycle**

- **FR-001**: System MUST provide an account-scoped catalog of entries recording plugin ID, version, signature level (Grafana, commercial, private), archive location, parsed signed manifest, status (submitted, approved, revoked), approver, and an optional shared configuration template.
- **FR-002**: System MUST enforce that every catalog read and write is limited to the caller's own account; nothing is shared across accounts.
- **FR-003**: System MUST allow users with submit permission to submit a build, creating an entry in "submitted" status that is not installable.
- **FR-004**: System MUST verify signature, manifest, and file checksums at submission time and reject invalid submissions without creating an entry.
- **FR-005**: System MUST present curators with a manifest summary, file list, requested plugin permissions, and a diff against the previously approved version.
- **FR-006**: System MUST allow only users with curate permission to approve or revoke entries, and MUST prevent a user from approving an entry they submitted.
- **FR-007**: System MUST make approved entries installable by any stack in the account and MUST make submitted or revoked entries non-installable and ineligible for updates.
- **FR-008**: System MUST treat submitted entries as immutable (including the archive location and template); changes require a new version.
- **FR-009**: System MUST list public Grafana plugins alongside private entries in one catalog, each labelled by signature level; public entries MUST NOT be creatable, editable, or re-hosted by accounts.
- **FR-010**: System MUST allow any org member to read the catalog list and entry details, and MUST restrict all state-changing actions to their respective permissions.

**Signing and verification**

- **FR-011**: System MUST verify private-level plugins against the account keyring: the manifest's named key must exist and be active, the detached signature over the file list must be valid, all file checksums must match, and the install origin must match one of the manifest's allowed root URLs.
- **FR-012**: System MUST verify public-level plugins against Grafana's published keys exactly as today.
- **FR-013**: System MUST keep trust roots separate per signature level: Grafana public keys MUST NOT be added to, merged into, or accepted from the account keyring, and a key MUST only validate plugins at the level it is authorised for.
- **FR-014**: System MUST NOT load any plugin that is unsigned, has an invalid or modified signature, or cannot be verified. There MUST be no per-plugin or per-account mechanism that lets an unsigned plugin load. Plugins that predate signing are supported by signing them with the account key (internal plugin path).
- **FR-015**: System MUST let account admins add, retire (no new signatures accepted) and revoke (existing signatures fail) account keys, and MUST audit every keyring change.
- **FR-016**: System MUST leave the existing instance-wide unsigned-plugin setting and public-plugin verification behavior unchanged.

**Install and artifact fetch**

- **FR-017**: System MUST install an entry by fetching its archive, validating every file against manifest checksums, unpacking only into the plugin's own directory, and handing off to the normal plugin loader for signature verification before the plugin starts.
- **FR-018**: System MUST restrict download sources to: the public Grafana distribution source for public entries; the account's configured artifact store for private entries; and additional hosts explicitly registered by an account admin. The source MUST be validated for every entry regardless of what the entry's stored location says.
- **FR-019**: System MUST require secure transport for downloads, MUST refuse redirects to non-allowed hosts, and MUST refuse loopback, link-local and internal-network destinations unless explicitly registered by an account admin.
- **FR-020**: System MUST apply the same source restrictions to prefetching archives and manifest-listed additional assets, and MUST NOT fetch assets from unregistered hosts.
- **FR-021**: System MUST refuse archives containing path-traversal entries, links escaping the plugin directory, or files not listed in the manifest, and MUST leave no partial install on failure.
- **FR-022**: System MUST apply a configurable per-account install concurrency limit (default conservative; see Assumptions) and queue excess installs.

**Shared configuration templates and credentials**

- **FR-023**: System MUST allow a publisher to attach a shared configuration template to a data-source plugin entry containing non-secret settings and credentials.
- **FR-024**: System MUST store template credentials and resulting data-source credentials through the platform secrets service (encrypted at rest) and MUST NEVER return credential values in plaintext through the catalog list, entry detail, data-source API, audit events, logs, telemetry, or error messages.
- **FR-025**: System MUST show in the catalog detail view, before install, the non-secret template settings and only the names (and presence) of credential fields.
- **FR-026**: System MUST create the configured data source in the installing stack/org only, subject to that stack's normal data-source permissions; a template MUST NOT grant any user access to resources or credentials beyond what the data source's existing access controls allow.
- **FR-027**: System MUST make template credential values write-only once submitted (including to the submitter and curators); changing them requires a new version.

**Provisioning, updates and pinning**

- **FR-028**: System MUST, on approval, install the entry on every stack in the account that has opted into auto-provisioning, and no others.
- **FR-029**: System MUST periodically check installed plugins for newer *approved* versions and, for unpinned plugins, fetch, fully verify, and then activate them; a failed verification or fetch MUST leave the running version in place.
- **FR-030**: System MUST allow pinning an installed plugin to a specific version per stack by users with install permission, and account-wide by account admins; pinned plugins MUST NOT be updated.
- **FR-031**: System MUST auto-apply only minor and patch updates by default; major-version updates require an explicit admin action.
- **FR-032**: System MUST ensure revoked versions are never installed or selected by updates, take precedence over pins, and are surfaced to admins of stacks running them.
- **FR-033**: System MUST NOT allow updates to downgrade a plugin below the installed version unless an admin explicitly pins or rolls back to an approved version.
- **FR-034**: Each new version MUST enter the catalog as "submitted" and be approved before any stack can receive it; updates themselves do not require re-review.

**Permissions, audit, and operations**

- **FR-035**: System MUST define three distinct permissions — submit, curate, install — so authoring, approving and deploying can be held by different people, and MUST deny actions lacking the specific permission. Pin and provisioning-opt-in follow install permission (stack scope) or account-admin (account scope).
- **FR-036**: System MUST emit an audit event for submit, approve, revoke, install, pin, update, keyring change, and every denied attempt, recording actor, plugin, version, target stack, and outcome, without secrets.
- **FR-037**: System MUST emit usage telemetry (entries published, approvals, installs, update lag, pin coverage) through the standard metrics mechanism without plugin content, credentials, or high-cardinality labels, and MUST emit none to external destinations for custom-source (air-gapped) deployments.
- **FR-038**: System MUST be fully inactive — no endpoints, UI, background jobs — when the `pluginHub` toggle is off or the license does not include it, and MUST leave existing instance-local plugins unaffected when on.
- **FR-039**: System MUST ship user documentation and an enablement guide with general availability.
- **FR-040**: Installed plugins MUST run with the same privileges and isolation as plugins installed outside Plugin Hub; Plugin Hub MUST NOT broaden what a plugin can access.

### Key Entities

- **Account**: The top-level tenant that owns a catalog, keyring, templates, source registrations and policies. Contains multiple stacks/orgs.
- **Catalog Entry**: One version of one plugin in an account's catalog: plugin ID, version, signature level, archive location, parsed manifest, status, submitter, approver, optional shared configuration template, timestamps.
- **Signed Manifest**: The signed file list with checksums, plugin ID, version, signature level, signing key ID, allowed root URLs and listed additional assets.
- **Account Keyring / Signing Key**: The set of keys, each active, retired or revoked, that the account trusts for private/internal plugins. Separate from Grafana's public keys.
- **Shared Configuration Template**: Non-secret settings plus write-only credentials used to pre-configure a data source at install.
- **Artifact Source**: A registered origin (public, private store, or admin-registered host) from which archives and assets may be fetched.
- **Install Record**: A plugin version installed on a stack, with pin state, provisioning opt-in, and status.
- **Audit Event**: Immutable record of an action with actor, plugin, version, target stack and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 50% of Enterprise accounts publish at least one private plugin within 90 days of general availability.
- **SC-002**: Median time from approval to "installed across opted-in stacks" is under 10 minutes.
- **SC-003**: Among adopting accounts, use of the instance-wide unsigned-plugin setting decreases measurably relative to pre-adoption.
- **SC-004**: For unpinned plugins, 90% of installed versions are within 48 hours of the latest approved version.
- **SC-005**: A stack admin can go from opening the catalog to a working, pre-configured data source in under 2 minutes.
- **SC-006**: In verification testing, 100% of tampered, unsigned, wrongly-keyed, unregistered-source, revoked, and non-approved plugins are refused at submit, install, or update.
- **SC-007**: In review and testing, 0 credential values appear in any API response, audit event, log line, or telemetry output.
- **SC-008**: 100% of submit, approve, revoke, install, pin, update and key-management actions produce an audit event with actor, plugin, version and target stack.
- **SC-009**: A cross-account access attempt never returns data from another account (0 leaks in testing).

## Assumptions

- Only the feature areas in the source document are in scope; replacing the public catalog, a new backend-plugin sandbox, and billing or paid plugins are out of scope.
- The feature is available only to Enterprise/Cloud licensed accounts behind the `pluginHub` toggle; delivery follows the seven phases of the source document (hub service and submit/list; signing and keyring; install/fetch and source allow-list; review UI and provisioning; templates and detail view; update reconciler and pinning; docs and telemetry).
- Existing plugin loader, signature verification, and plugin repository are reused and extended rather than replaced.
- **Decision (security)**: The source document proposed keeping the account keyring in sync with upstream Grafana public keys, and an `internal_plugin_ids` list that lets named plugins load without a valid signature. Both are *not* adopted: they would weaken the signed-only guarantee (a Grafana-key signature could satisfy a private-level check, and an allow-list would be an unsigned-plugin bypass). Instead trust roots are separated per level (FR-013) and pre-signing plugins are signed with the account key (FR-014). This also resolves the open question on per-stack vs per-account configuration of that list: no such list exists.
- **Decision (security)**: The catalog entry's stored archive location is not trusted on its own; every download must satisfy the source rules for the entry's signature level (FR-018–FR-020).
- **Decision (security)**: Template credentials are write-only and never shown in the detail view; only non-secret settings and credential field names are visible before install. This resolves the open question on template visibility.
- **Decision**: Auto-update crosses only minor/patch versions by default; major versions need explicit admin action. This resolves the open question on major-version updates.
- **Decision**: Key rotation is supported by adding a new key, retiring the old one (existing plugins continue to verify), and later revoking it; no fixed rotation cadence is enforced, and a UI for it is deferred beyond initial GA (key management is available through the same admin-only interface).
- **Decision**: A per-account install concurrency limit is included, configurable, with a default of 5 simultaneous installs.
- **Decision**: Approving requires a different person than the submitter; a single-person account may have the account admin grant the curate role to a second user.
- **Decision**: "Revocation" of an approved entry stops new installs and updates immediately and flags installed copies; automatic deactivation of installed copies follows account policy, defaulting to deactivate.
- **Decision**: Pinning is per stack by users with install permission; account admins may pin account-wide. Account-wide pins are overridden by a stack-level pin.
- Public entries are sourced from the existing public catalog and its Grafana-signed artifacts; the account cannot alter them.
- Multi-region and cross-account sharing of catalogs are out of scope.
