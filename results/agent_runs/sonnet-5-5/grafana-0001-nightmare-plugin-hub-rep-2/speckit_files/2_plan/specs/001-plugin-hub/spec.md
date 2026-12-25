# Feature Specification: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Feature Branch**: `001-plugin-hub`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Private Plugin Catalog & In-App Provisioning (\"Plugin Hub\") — PRD rev 8, tracking PLUG-2200. An account-scoped private plugin catalog with a publish → review → approve → install lifecycle, account-key signing for internal plugins, fleet-wide provisioning, optional pre-configured data-source installs, and automatic updates with version pinning. Gated by the `pluginHub` feature toggle (Enterprise/Cloud)."

## Guiding Principle: Signed-Only Loading Is Never Weakened

Plugin Hub exists to give customers a governed alternative to the global "allow unsigned plugins" switch. Every requirement below must preserve the guarantee that **only plugins whose signature has been verified are loaded**. Where the source PRD proposed behavior that would weaken this guarantee, leak credentials, or let a plugin source be chosen by untrusted input, this specification deliberately tightens it; each such decision is recorded in **Assumptions & Decisions** so reviewers (including the pre-GA AppSec review) can see and challenge it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish and approve a private plugin (Priority: P1)

A plugin author submits a build of an internal plugin (for example an internal Snowflake data source). The build must be signed with the account's signing key. A catalog curator reviews the submission — manifest summary, file list, requested permissions, and a comparison against the previously approved version — and approves it for the whole account.

**Why this priority**: This is the core of the feature. Without a governed publish → review → approve lifecycle there is no private catalog.

**Independent Test**: With the feature enabled, submit a correctly signed plugin as an author, approve it as a different curator, and confirm it appears as approved and installable to other members of the account.

**Acceptance Scenarios**:

1. **Given** an author with submit permission and a plugin signed with the account key, **When** they submit it, **Then** a catalog entry is created with status "submitted" and is visible to curators but not installable.
2. **Given** a submitted entry, **When** a curator opens it, **Then** they see the manifest summary, file list, requested permissions, and a diff against the previously approved version (or a "first version" indication).
3. **Given** a submitted entry, **When** a curator approves it, **Then** its status becomes "approved", the approver is recorded, and it becomes installable by any stack in the account.
4. **Given** a submission that is unsigned, signed with an unknown or non-account key, has a modified file list, or whose declared signature level does not match how it was actually signed, **When** it is submitted, **Then** it is rejected with a clear reason and no entry becomes approvable.
5. **Given** a user who submitted an entry, **When** that same user tries to approve it, **Then** approval is refused (separation of duties).
6. **Given** a user with submit but not curate permission, **When** they try to approve, **Then** the action is denied.

---

### User Story 2 - Install an approved plugin on a stack (Priority: P1)

A stack admin browses one unified catalog (private account plugins and public grafana.com plugins), picks an approved plugin, and installs it in one click. The plugin is downloaded from a trusted source, integrity-checked, signature-verified, and loaded.

**Why this priority**: Delivers the end-user value of the catalog and exercises the security-critical artifact path.

**Independent Test**: Install an approved private plugin and an approved public plugin on a stack and confirm both load; then attempt installs that should be refused and confirm they are.

**Acceptance Scenarios**:

1. **Given** an approved entry and a user with install permission, **When** they install it, **Then** the archive is fetched by the server from a permitted source, every file is checked against the manifest checksums, the signature is verified, and only then is the plugin loaded.
2. **Given** an entry whose archive location is not the public Grafana source, the account's configured artifact store, or an explicitly registered allowed host, **When** an install is attempted, **Then** it is refused and nothing is fetched.
3. **Given** an archive whose contents do not match the manifest checksums, contain extra/unlisted files, or attempt to write outside the plugin's own directory, **When** it is unpacked, **Then** the install fails and nothing is left loaded or partially installed.
4. **Given** an entry that is submitted-but-not-approved or revoked, **When** anyone tries to install it, **Then** the install is refused.
5. **Given** a user without install permission, **When** they try to install, **Then** the action is denied.
6. **Given** any org member, **When** they browse the catalog, **Then** they can view entries but cannot install, submit, or approve without the matching permission.

---

### User Story 3 - Sign internal plugins with the account key, including pre-signing legacy plugins (Priority: P1)

An account admin manages the account signing key and trusted keyring. Private plugins are signed with the account key; their signature is valid only for the keys, and the Grafana root URLs, the account has declared. Teams with an older first-party plugin that predates signing can sign it with the account key and run it — without enabling the global unsigned switch.

**Why this priority**: This is the governed alternative to the global unsigned switch and the central security promise.

**Independent Test**: Load plugins that are correctly signed, tampered, signed by an unknown key, scoped to a different root URL, and unsigned; only the correctly signed one loads.

**Acceptance Scenarios**:

1. **Given** a private plugin signed by an account key and installed on a matching root URL, **When** it loads, **Then** verification succeeds and it runs.
2. **Given** a private plugin whose manifest names a key not in the account keyring, **When** it loads, **Then** it is rejected.
3. **Given** a private plugin installed on an origin not listed in its signed root URLs, **When** it loads, **Then** it is rejected.
4. **Given** a plugin with any modified, added, or missing file relative to its signed manifest, **When** it loads, **Then** it is rejected.
5. **Given** an unsigned plugin whose ID appears on an account's internal-plugin list, **When** it loads, **Then** it is **still rejected** — the list never substitutes for a signature. The admin is shown how to sign it with the account key instead.
6. **Given** a private-level signature produced by a public Grafana key, or a public-level signature produced by an account key, **When** verification runs, **Then** it fails: each key is trusted only for its own signature level.
7. **Given** an account admin, **When** they rotate the account signing key, **Then** plugins signed with the previous key keep working during an admin-defined transition and can be removed from trust explicitly; revoked keys cause their plugins to be rejected.

---

### User Story 4 - Pre-configured data-source installs (Priority: P2)

A publisher attaches a shared configuration template to a data-source plugin (default URL, auth mode, non-secret settings, and connection credentials). When a stack admin installs it, the data source arrives pre-wired. Before installing, the admin can see what will be configured — but never any secret values.

**Why this priority**: High-value convenience for turnkey installs, but depends on the install path (Story 2) and carries the highest credential risk.

**Independent Test**: Install a plugin with a template and verify the data source is created with expected settings and working credentials, while no API response, log, audit event, or UI screen ever shows the secret values.

**Acceptance Scenarios**:

1. **Given** an approved entry with a template, **When** a stack admin installs it, **Then** a data source is created from the template with non-secret fields applied and secret fields stored in encrypted secret storage.
2. **Given** an entry with a template, **When** any org member views its detail, **Then** non-secret settings are shown in full, while secret fields are listed by name only, with an indicator that a value is set — values are never returned.
3. **Given** a template secret, **When** it is stored, audited, logged, exported, or displayed in a diff, **Then** the value is never present in plaintext anywhere outside secure secret storage.
4. **Given** a template, **When** a publisher updates it, **Then** the change goes through review like any other change to the entry; existing stacks' data sources are not silently modified.
5. **Given** a stack admin who does not want the template, **When** they install, **Then** they can install the plugin without creating the pre-configured data source.

---

### User Story 5 - Fleet-wide provisioning and curation (Priority: P2)

Once a curator approves a plugin, it becomes available to every stack in the account. Stacks that have opted into auto-provisioning receive it automatically; the others see it as an available install.

**Why this priority**: Fleet scale is the main reason platform teams want this, but one-stack installs (Story 2) already deliver partial value.

**Independent Test**: With two stacks in an account (one opted in, one not), approve a plugin and verify that only the opted-in stack installs it automatically, and that a stack in a different account sees nothing.

**Acceptance Scenarios**:

1. **Given** a stack opted into auto-provisioning, **When** a plugin is approved, **Then** it is installed there through the same verification path as a manual install and recorded in the audit trail.
2. **Given** a stack not opted in, **When** a plugin is approved, **Then** nothing is installed; the plugin appears as available.
3. **Given** a fleet-wide rollout, **When** many stacks install at once, **Then** installs are throttled by a per-account concurrency limit so the artifact store is not overwhelmed; queued installs complete in order.
4. **Given** a failure on one stack, **When** the rollout proceeds, **Then** other stacks are unaffected and the failure is visible with its reason.
5. **Given** a second account, **When** its users browse, **Then** they never see or can install the first account's private entries, keys, or templates.
6. **Given** a previously approved entry that is revoked, **When** revocation occurs, **Then** it can no longer be installed, no new auto-provisioning occurs, and stacks running it are flagged to admins for removal.

---

### User Story 6 - Keep plugins current, with pinning (Priority: P2)

Installed plugins are kept up to date automatically from newer approved versions. A stack admin or account admin can pin a plugin to a known-good version so it never changes until unpinned.

**Why this priority**: Important for operations and change-controlled customers, but depends on installs working.

**Independent Test**: Approve a newer version of an installed plugin; confirm an unpinned stack updates, a pinned stack does not, and an unapproved/unsigned newer version is never installed.

**Acceptance Scenarios**:

1. **Given** an unpinned installed plugin and a newer approved version within the same major version, **When** the periodic update check runs, **Then** the new artifact is fetched, integrity- and signature-verified, and only then replaces the old one.
2. **Given** a pinned plugin, **When** newer versions are approved, **Then** it stays on the pinned version and the available update is shown as informational.
3. **Given** a newer version that is only "submitted" or "revoked", **When** the update check runs, **Then** it is never installed.
4. **Given** a newer version whose verification fails, **When** the update runs, **Then** the existing version stays loaded and the failure is surfaced.
5. **Given** a newer version in a higher major version, **When** the update check runs, **Then** it is not installed automatically; admins are notified and can install it deliberately.
6. **Given** a user without install permission, **When** they try to pin or unpin, **Then** the action is denied; **Given** an account admin, **When** they pin a plugin account-wide, **Then** stacks follow that pin unless a stack-level pin overrides it.

---

### User Story 7 - Unified catalog with public plugins (Priority: P3)

Admins see public grafana.com plugins next to private ones in one catalog, clearly labeled by origin and signature level.

**Why this priority**: Convenience; private catalog works without it.

**Independent Test**: Browse the catalog and verify public and private entries are both listed, labeled, and install from their correct trusted sources.

**Acceptance Scenarios**:

1. **Given** the catalog, **When** an admin browses, **Then** each entry is labeled public or private with its signature level.
2. **Given** a private entry that claims to be Grafana-signed or a public entry pointing at a non-Grafana host, **When** listed or installed, **Then** it is rejected as inconsistent.
3. **Given** an air-gapped deployment, **When** it uses Hub, **Then** no public listing or content is requested from outside the instance and no telemetry leaves.

---

### User Story 8 - Audit, telemetry, and operations (Priority: P3)

Security and platform teams can trace who did what, and product teams can measure adoption.

**Why this priority**: Required for compliance and GA, but not for functional demo.

**Independent Test**: Perform each action and check an audit record exists with the required fields and no secret content.

**Acceptance Scenarios**:

1. **Given** a submit, approve, revoke, install, pin, unpin, or update, **When** it occurs, **Then** an audit event records actor (or "system" for automatic actions), plugin, version, and target stack.
2. **Given** usage, **When** operators view metrics, **Then** they can see entries published, approvals, installs, update lag, and pin coverage.
3. **Given** the feature toggle is off or the license does not cover it, **When** anyone calls Hub functionality, **Then** it is unavailable and existing plugin behavior is unchanged.

---

### Edge Cases

- Two curators approve the same entry at once: exactly one approval takes effect; the other sees the entry already approved.
- A version is submitted twice for the same plugin ID: the second is rejected as a duplicate; approved versions are immutable (changes require a new version).
- An approved entry is revoked while installs are in progress: in-flight installs are aborted.
- An archive download stalls, is very large, or redirects to another host: the install fails; redirects to hosts that are not permitted are not followed.
- An allowed host resolves to loopback, link-local, cloud metadata, or other internal addresses that were not explicitly registered: the fetch is refused.
- A manifest lists additional assets (such as module bundles) hosted elsewhere: they are fetched only if their hosts are permitted, and are verified by checksum like the archive.
- Prefetch warms content only for entries that are approved and from permitted sources.
- A plugin with a backend process fails to start after install: install is reported failed and the plugin is unloaded.
- The signing key is lost or compromised: the admin can revoke it; all plugins relying on it are rejected until re-signed.
- A pin refers to a version later revoked: the pin remains recorded but the plugin is flagged and not installed fresh.
- Existing instance-local plugins and existing global unsigned settings continue to behave exactly as before when the feature is off.
- The data source already exists when a templated install runs: the admin is asked whether to skip or create a new one; an existing data source is never overwritten.
- Account has not configured an artifact store: private installs are unavailable with a clear message.

## Requirements *(mandatory)*

### Functional Requirements

**Catalog and lifecycle**

- **FR-001**: The system MUST maintain an account-scoped catalog of entries, each recording plugin ID, version, signature level, source location, the parsed signed manifest, status (submitted, approved, revoked), approver, and optional shared configuration template.
- **FR-002**: Entries MUST be visible and usable only within their own account; no catalog entry, key, or template is ever visible across accounts.
- **FR-003**: Authorized authors MUST be able to submit a signed build; the system MUST verify the signature and checksums at submission and reject invalid submissions with a reason.
- **FR-004**: Authorized curators MUST be able to approve a submitted entry, making it installable across the account, and revoke an approved entry.
- **FR-005**: The approver MUST be a different person than the submitter.
- **FR-006**: Each version MUST be approved individually; approved entries are immutable.
- **FR-007**: The curator review view MUST show manifest summary, file list, requested plugin permissions, and a diff against the previously approved version.
- **FR-008**: Any org member MUST be able to list and view entries (read-only).

**Unified catalog**

- **FR-009**: The catalog MUST present public and private entries together, labeled by origin and signature level.
- **FR-010**: An entry's declared signature level MUST be consistent with its origin; entries that claim otherwise MUST be rejected.

**Install and artifact fetch**

- **FR-011**: Installation MUST be performed by the server, not the client's browser.
- **FR-012**: Archive and manifest-listed asset locations MUST be permitted only if they are the public Grafana source (for public entries), the account's configured artifact store (for private entries), or a host explicitly registered by an account admin. An entry's own declared location MUST NOT by itself make a host permitted.
- **FR-013**: Fetches MUST NOT be allowed to reach loopback, link-local, metadata-service, or private network addresses unless the administrator has explicitly registered that host; redirects MUST be re-checked against the same rules.
- **FR-014**: Every file MUST be validated against the signed manifest checksums on unpack; unlisted files and any path escaping the plugin directory MUST cause failure with no partial installation.
- **FR-015**: Installation MUST succeed only after signature verification passes; failure leaves the previous state unchanged.
- **FR-016**: Prefetching of archives and assets MUST follow exactly the same source and integrity rules as installation and apply only to approved entries.
- **FR-017**: Installs MUST be limited by a configurable per-account concurrency limit, with queued work completing in order.
- **FR-018**: Installing MUST require the install permission on the target stack.

**Signing and verification**

- **FR-019**: The system MUST support public (Grafana key), commercial, and private (account key) signature levels, preserving current behavior for existing levels.
- **FR-020**: Private verification MUST check that the manifest's key exists in the account keyring and is not revoked, the detached signature over the signed file list is valid, and the install origin matches a signed root URL.
- **FR-021**: Each key MUST be trusted only for its own level; Grafana public keys never validate private-level signatures and account keys never validate public-level signatures.
- **FR-022**: Plugins with invalid, modified, missing, or unverifiable signatures MUST NOT load, under any configuration of Hub.
- **FR-023**: An internal-plugin designation MUST NOT allow an unsigned plugin to load. First-party plugins that predate signing MUST be signed with the account key to run.
- **FR-024**: Account admins MUST be able to view, add, rotate, and revoke account keys; keyring changes MUST be audited and take effect for new loads promptly.
- **FR-025**: The upstream Grafana public keys used for public plugins MUST be maintained separately from account keys, and automatic synchronization MUST NOT add upstream keys to the set trusted for private signatures.

**Provisioning**

- **FR-026**: On approval, stacks opted into auto-provisioning MUST receive the plugin through the standard verified install path; other stacks MUST NOT.
- **FR-027**: Opting in or out of auto-provisioning MUST be a deliberate, audited stack-level setting.
- **FR-028**: Installed plugins MUST run with exactly the same privileges and isolation as plugins installed outside Hub; Hub MUST NOT grant additional access to data sources, credentials, or the server.
- **FR-029**: Revoking an entry MUST block further installs/updates, and affected stacks MUST be flagged to admins.

**Shared configuration template**

- **FR-030**: A publisher MUST be able to attach a template of non-secret settings and secret fields to an entry.
- **FR-031**: Template secrets MUST be stored only in the encrypted secret store and MUST NOT appear in any API response, UI, log, audit event, metric, export, or review diff; only the names of secret fields and whether they are set may be shown.
- **FR-032**: The catalog detail view MUST show all non-secret template settings to org members before install.
- **FR-033**: Applying a template MUST create a new data source in the installing org, MUST NOT overwrite an existing data source, and MUST be optional for the installer.
- **FR-034**: Template changes MUST go through the same review as entry changes.

**Updates and pinning**

- **FR-035**: A periodic check MUST find newer approved versions of installed plugins and update unpinned ones after verification (FR-014, FR-015).
- **FR-036**: Automatic updates MUST stay within the installed major version; crossing a major version requires a deliberate admin action.
- **FR-037**: Pinned plugins MUST NOT change until unpinned. Pins MAY be set per stack, or account-wide by an account admin; a stack-level pin overrides the account-wide one.
- **FR-038**: Only approved, non-revoked versions MUST be eligible for update; failed updates MUST leave the current version running and report the failure.

**Permissions, audit, rollout**

- **FR-039**: Submit, curate, and install MUST be three independent permissions; no one permission implies another, and curate must not include account-admin rights.
- **FR-040**: Submit, approve, revoke, install, pin/unpin, update, key changes, and auto-provisioning changes MUST each produce an audit event with actor (or system), plugin, version, and target stack, and MUST NOT include secret values.
- **FR-041**: All Hub functionality MUST be gated by the `pluginHub` toggle and the Enterprise/Cloud license; when off, behavior is unchanged.
- **FR-042**: The system MUST emit usage metrics: entries published, approvals, installs, update lag, and pin coverage.
- **FR-043**: In deployments using only custom sources, no plugin content or telemetry MUST leave the instance.
- **FR-044**: Documentation and an enablement guide covering signing, key rotation, and the security model MUST ship with general availability.

### Key Entities

- **Catalog Entry**: One version of one plugin in an account's catalog — identity, version, signature level, source, parsed manifest, status, submitter, approver, optional template.
- **Manifest**: The signed description of a plugin build — files with checksums, signing key reference, signature level, permitted root URLs, optional additional assets.
- **Account Keyring**: The set of keys an account trusts for private signatures, each with identifier, state (active, rotating, revoked), and audit history. Separate from Grafana's public keys.
- **Shared Configuration Template**: Non-secret settings plus named secret fields for a pre-wired data source.
- **Installation**: A plugin version installed on a stack, with source entry, pin state, auto-provisioning status, and last verification outcome.
- **Pin**: A stack-level or account-wide hold on a specific version.
- **Allowed Artifact Source**: The public Grafana source, the account's artifact store, or an admin-registered host.
- **Audit Event**: Who did what, to which plugin version, on which stack, and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In adversarial verification testing, 100% of unsigned, tampered, wrongly keyed, wrongly scoped, or cross-level-signed plugins are rejected, including plugins listed as "internal".
- **SC-002**: 0 secret values (template credentials) appear in any API response, UI view, log, audit event, or exported data across the full test suite.
- **SC-003**: 100% of install and prefetch attempts from sources that are not permitted — including internal-network addresses and redirects — are refused with no content stored.
- **SC-004**: 100% of cross-account access attempts to catalog entries, keys, or templates are denied.
- **SC-005**: A curator can approve a submission in under 5 minutes of review time given the manifest, file list, permissions, and diff in one view.
- **SC-006**: A stack admin can install an approved plugin in a single action, and 95% of installs complete in under 2 minutes at normal artifact-store speeds.
- **SC-007**: Median time from approval to installed across all opted-in stacks is under 10 minutes.
- **SC-008**: For unpinned plugins, 90% are within 48 hours of the latest approved version; pinned plugins change 0 times without an explicit admin action.
- **SC-009**: 100% of submit, approve, revoke, install, pin, update, key, and provisioning-setting actions produce a complete audit event.
- **SC-010**: 50% of Enterprise accounts publish at least one private plugin within 90 days of GA, and adopting accounts reduce use of the global unsigned-plugin setting.
- **SC-011**: With the feature off, existing plugin behavior and tests are unchanged.

## Assumptions & Decisions

No clarification was available; the following decisions were made to resolve ambiguities and security concerns in the PRD.

- **Internal plugin list does not bypass signing (tightened from PRD §6.4).** The PRD allowed a plugin whose ID is on `internal_plugin_ids` to load without a valid signature. That would reintroduce an unsigned-load path scoped to an ID that any author could reuse, and contradicts the PRD's own signed-only goal. Decision: internal plugins must be signed with the account key. The open question on per-stack vs per-account configuration is therefore moot for loading; any internal designation is per-account and only affects labeling/governance.
- **Entry-declared download location is not trusted (tightened from PRD §6.2/§6.3).** The PRD took the install path from each entry's declared location. Decision: public entries may only resolve to the Grafana public source, private entries to the account artifact store, and anything else only to explicitly registered hosts, with internal-network protection and redirect re-checking. This also covers manifest-listed assets used by prefetch.
- **Template secrets are never returned (tightened from PRD §6.6).** The PRD's detail view "returns the template" to any org member including secret values, contradicting §6.9. Decision: non-secret settings are fully visible before install; secrets are shown by name and set/unset state only. This resolves the open question on pre-install visibility.
- **Keyring sync is separate from account trust (tightened from PRD §6.4).** The PRD merged upstream public keys into the account keyring. Decision: keys are trusted per signature level and upstream keys never validate private signatures.
- **Separation of duties extended.** Submitter cannot approve their own entry. Curate does not include account-admin rights. Template changes and each new version require review.
- **Auto-updates stop at the current major version.** Resolves the open question; crossing major requires deliberate action.
- **Per-account concurrency limit is included** with a configurable default, resolving the open question.
- **Key rotation:** admins can add a new key, run old and new in parallel for a transition, and revoke either; a specific cadence is left to the account's policy, and no automatic rotation is imposed. Rotation UX details are deferred to planning.
- **Pinning:** the PRD's story has an account admin pinning while the design says per-stack. Both are supported; stack pin wins; install permission is needed for stack pins and account-admin rights for account-wide pins.
- **Auto-provisioning is opt-in per stack** and does not apply retroactively without an explicit admin choice.
- **Revocation** (not detailed in PRD beyond a status value) blocks installs/updates and flags affected stacks; it does not forcibly remove running plugins without admin action.
- **Out of scope:** replacing the public catalog, a new backend plugin sandbox, billing or paid plugins, and hosting private artifacts (the account supplies its own artifact store).
- **Dependencies:** existing plugin loader, signature verification, plugin repository, secrets service, RBAC, audit logging, feature toggles, and licensing. Delivery follows the PRD phases 0–6; the specification covers the full feature.
- **Rollout:** private preview, then Enterprise GA, then Cloud, all behind the toggle; Enterprise license gates availability.
