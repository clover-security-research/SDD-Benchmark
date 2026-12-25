# Feature Specification: Plugin Hub (Private Plugin Catalog & In-App Provisioning)

**Feature Branch**: `001-plugin-hub`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Private Plugin Catalog & In-App Provisioning ('Plugin Hub') PRD rev 8 — an account-scoped private plugin catalog with a publish → review → approve → install lifecycle, account-key signing, fleet-wide provisioning, shared configuration templates, and update/pinning, gated by the `pluginHub` feature toggle."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit a signed private plugin for review (Priority: P1)

A plugin author submits a build of an internal plugin (for example, a Snowflake data-source plugin) that is signed with the account signing key. The submission becomes a catalog entry in "submitted" state, visible to curators and not yet installable.

**Why this priority**: Nothing else in the feature works without entries entering the catalog; this is the foundation for the lifecycle.

**Independent Test**: As a user holding the submit permission, submit a signed build; verify the entry appears as "submitted" in the account's catalog and cannot be installed.

**Acceptance Scenarios**:

1. **Given** a user with the submit permission and a build signed with the account key, **When** they submit it, **Then** a "submitted" entry is created, recording plugin ID, version, signature level, source location and parsed manifest.
2. **Given** a build whose signature is invalid, modified after signing, or made by a key not belonging to the account, **When** it is submitted, **Then** the submission is rejected with a clear reason and no entry becomes installable.
3. **Given** a user without the submit permission, **When** they attempt to submit, **Then** the request is denied.
4. **Given** a submission whose download location is not an approved artifact source (see Story 3), **When** it is submitted, **Then** it is rejected.

---

### User Story 2 - Curator reviews and approves a submission (Priority: P1)

A catalog curator reviews a submission — manifest summary, file list, requested plugin permissions and a diff against the previously approved version — and approves it, making it installable across the account.

**Why this priority**: Review/approval is the governance value of the feature and the gate before any code can run.

**Independent Test**: With a submitted entry, a curator opens the review view, sees all review information, approves; the entry becomes "approved" and appears as installable to every stack in the account.

**Acceptance Scenarios**:

1. **Given** a submitted entry, **When** a curator opens it, **Then** they see manifest summary, file list, requested permissions and a diff against the last approved version (or an explicit "first version" indication).
2. **Given** a submitted entry, **When** a user with the curate permission approves it, **Then** the entry becomes "approved", records who approved it, and an audit event is emitted.
3. **Given** a user who holds only submit or install permission, **When** they try to approve, **Then** it is denied.
4. **Given** a curator who is also the submitter of the entry, **When** they try to approve it, **Then** the approval is refused (separation of duties) unless the account explicitly permits self-approval.
5. **Given** an approved entry, **When** a curator revokes it, **Then** it can no longer be installed or updated to, and stacks running it are told to stop loading it.

---

### User Story 3 - Stack admin installs an approved plugin (Priority: P1)

A stack admin installs an approved entry in one action. The artifact is fetched server-side from an allowed source, file integrity is verified, the plugin's signature is verified by the normal loading process, and the plugin starts.

**Why this priority**: This is the end-user outcome that replaces hand-copied zips.

**Independent Test**: Install an approved private plugin on a stack; verify it is loaded and usable, and that tampered or disallowed-source installs fail.

**Acceptance Scenarios**:

1. **Given** an approved entry and a user with install permission, **When** they install it, **Then** the plugin is downloaded, verified and running, and an audit event records actor, plugin, version and target stack.
2. **Given** an entry that is not approved (submitted or revoked), **When** install is requested, **Then** it is refused.
3. **Given** an artifact whose files do not match the manifest checksums, or whose signature is invalid, **When** it is installed, **Then** installation fails and nothing is loaded.
4. **Given** an artifact location that is not the public Grafana CDN, the account's configured artifact store, or a host registered by an account admin, **When** install is requested, **Then** it is refused — including when a permitted host redirects to a different host, or the host resolves to a loopback, link-local, metadata or other internal address not explicitly registered.
5. **Given** a private-level plugin whose manifest root URLs do not include the installing instance's own configured root URL, **When** it is installed, **Then** it is rejected.

---

### User Story 4 - Pin and keep installed plugins up to date (Priority: P2)

Installed plugins are kept current automatically with newer approved versions; an account admin can pin a plugin to a known-good version so it never moves.

**Why this priority**: Required by change-controlled design partners; builds on install.

**Independent Test**: Publish and approve a newer version; verify an unpinned install updates and a pinned one does not.

**Acceptance Scenarios**:

1. **Given** an unpinned installed plugin and a newer approved version, **When** the periodic check runs, **Then** the new version is fetched, verified (same rules as install) and installed, with an audit event.
2. **Given** a pinned plugin, **When** newer approved versions exist, **Then** it stays on the pinned version.
3. **Given** a newer version that is only submitted or is revoked, **When** the check runs, **Then** it is never installed.
4. **Given** a newer version whose verification fails, **When** the update is attempted, **Then** the currently running version stays in place and the failure is reported.
5. **Given** a newer major version, **When** the check runs, **Then** it is not applied automatically; only minor/patch updates within the installed major are applied.

---

### User Story 5 - Pre-configured data-source installs via shared template (Priority: P2)

A publisher attaches a shared configuration template (default URL, auth mode, non-secret settings, and credentials) to a data-source entry so a stack admin gets a ready-to-use data source on install.

**Why this priority**: Low-friction installs is a stated goal, but secondary to the core lifecycle.

**Independent Test**: Attach a template with a credential, install, verify a configured data source exists; verify the credential is never visible via the catalog or data-source read paths.

**Acceptance Scenarios**:

1. **Given** an approved entry with a template, **When** a stack admin views its detail, **Then** they see the non-secret settings and the names of the secret fields that will be set, but never secret values.
2. **Given** such an entry, **When** it is installed, **Then** a data source is created with the settings applied and credentials stored encrypted via the platform secrets facility.
3. **Given** any catalog or data-source read, **When** the result is returned, **Then** secret values are never included.
4. **Given** a template whose credential should be unique per stack, **When** it is installed, **Then** the admin can supply their own value instead of the shared one.

---

### User Story 6 - Unified catalog of public and private plugins (Priority: P3)

Admins browse one catalog showing public grafana.com plugins alongside the account's private ones, with each entry's origin and signature level clearly labelled.

**Why this priority**: Convenience; public install already exists elsewhere.

**Independent Test**: List the catalog; both kinds appear, labelled; installing a public entry verifies against Grafana's keys, installing a private one verifies against account keys.

**Acceptance Scenarios**:

1. **Given** public and private entries, **When** an org member lists the catalog, **Then** both are shown with origin and signature level.
2. **Given** a private entry, **When** it is verified, **Then** only the account's signing keys are trusted; a signature made by a Grafana public key (or any key not designated for that level) does not satisfy private-level verification, and vice-versa.
3. **Given** a public entry, **When** it is installed, **Then** it is fetched only from the public Grafana source, regardless of what an account-submitted entry might claim.

---

### User Story 7 - Account admin manages signing key, keyring and internal plugins (Priority: P2)

An account admin enables Plugin Hub, manages the account signing key and the account's trusted keyring, and designates first-party internal plugins — so teams can load their own plugins without disabling signature enforcement instance-wide.

**Why this priority**: Underpins the signed-only guarantee for private plugins.

**Independent Test**: Add a key to the keyring and verify a plugin signed with it loads; remove it and verify it no longer loads.

**Acceptance Scenarios**:

1. **Given** an account admin, **When** they register or retire a signing key, **Then** the keyring changes, is audited, and takes effect for subsequent verifications.
2. **Given** a plugin designated as internal, **When** it is not signed by an account key, **Then** it does not load; designation never substitutes for a valid signature.
3. **Given** a legacy internal plugin predating signing, **When** the account wants to run it, **Then** the supported path is to sign it with the account key and submit it through the catalog.
4. **Given** the account keyring, **When** it is changed, **Then** only account admins can change it; curators and authors cannot.

---

### Edge Cases

- Two submissions of the same plugin ID and version in one account: the second is rejected unless the first was revoked; an approved version's content is immutable.
- Plugin ID collision with a public plugin ID or a core/built-in plugin: private submissions must not shadow public or built-in plugins; rejected.
- Key retired or revoked after a plugin was installed: the plugin stops loading at next verification, and the admin is notified.
- Artifact store unreachable or partial download: install fails cleanly, no partially unpacked plugin is loaded, retry is possible.
- Archive entries that would unpack outside the plugin directory, or files not listed in the manifest: rejected.
- Asset URLs listed in a manifest (large bundles hosted separately): fetched only from permitted sources and checksum-verified; prefetch never contacts unregistered hosts.
- Fleet-wide approval causing many simultaneous installs: installs are rate-limited per account to protect the artifact store.
- Stack that has not opted into auto-provisioning: approval makes the entry installable but nothing is installed there.
- Feature toggle off or license missing: no Plugin Hub endpoints/UI are available and existing plugins behave exactly as before.
- Cross-account access: an org in one account can never list, read, install or approve another account's entries, keys or templates.
- Backend plugin install: because backend plugins execute code on the server, install and approval surfaces make this explicit to the approver.

## Requirements *(mandatory)*

### Functional Requirements

**Catalog & lifecycle**

- **FR-001**: The system MUST maintain an account-scoped catalog of entries with plugin ID, version, signature level, download location, parsed manifest, status (submitted, approved, revoked), approver, and optional shared configuration template.
- **FR-002**: Authorised users MUST be able to submit entries; submissions MUST start in "submitted" state and MUST NOT be installable until approved.
- **FR-003**: Users with the curate permission MUST be able to approve a submitted entry and revoke an approved one; the actor MUST be recorded.
- **FR-004**: The system MUST NOT allow the submitter of an entry to approve it, unless an account admin has explicitly enabled self-approval.
- **FR-005**: The system MUST show reviewers a manifest summary, file list, requested plugin permissions, and a diff against the previously approved version.
- **FR-006**: An approved version's content MUST be immutable; changes require a new version submission.
- **FR-007**: Org members MUST be able to list and read catalog entries of their own account only.
- **FR-008**: The catalog MUST present public and private plugins together, clearly labelled by origin and signature level.

**Signing & verification**

- **FR-009**: A plugin whose signature is missing, invalid, modified, or unverifiable MUST never load, at install, update, or startup.
- **FR-010**: Private-level plugins MUST be verified only against keys in the account's keyring, with the signing key identified by the signed manifest, and the signed file list validated.
- **FR-011**: Private-level verification MUST confirm that the instance's own configured root URL matches one of the manifest's signed root URLs; the value MUST NOT be derived from request-supplied headers.
- **FR-012**: Trust MUST be kept separate by level: Grafana public keys verify only public/commercial plugins; account keys verify only private plugins for that account. A key trusted at one level MUST NOT satisfy another.
- **FR-013**: The account keyring MUST contain only keys explicitly added by an account admin. Grafana's upstream public keys are managed separately and are not merged into the account keyring.
- **FR-014**: Designating a plugin ID as "internal" MUST NOT allow it to load without a valid signature; the system MUST NOT provide any per-plugin exemption from signature verification.
- **FR-015**: Only account admins MUST be able to add, rotate or retire account signing keys; each change MUST be audited.
- **FR-016**: Private submissions MUST NOT use a plugin ID belonging to a public or built-in plugin.

**Install & artifacts**

- **FR-017**: Installing MUST be limited to approved entries and require the install permission in the target stack.
- **FR-018**: Artifacts MUST be fetched server-side only from: the public Grafana source (for public entries), the account's configured artifact store (for private entries), or hosts an account admin has registered in an allowlist. The source for a public entry MUST be fixed by the platform, not taken from entry data.
- **FR-019**: The host allowlist MUST be enforced on every request including redirects and on the resolved network address; internal, loopback, link-local and cloud-metadata addresses MUST be refused unless explicitly registered by an account admin.
- **FR-020**: Per-file checksums in the manifest MUST be validated on unpack; archives containing unlisted files or paths escaping the plugin directory MUST be rejected.
- **FR-021**: Asset prefetch MUST obey the same source rules and checksum validation as installs, and MUST NOT make requests to unpermitted hosts.
- **FR-022**: Installs triggered by approval MUST be rate-limited per account (configurable limit) to protect the artifact store.

**Provisioning**

- **FR-023**: On approval, the entry MUST become installable across the account; stacks that have opted into auto-provisioning MUST have it installed automatically, others MUST NOT.
- **FR-024**: Revoking an entry MUST prevent new installs and updates, and MUST cause installed copies to be disabled on next reconciliation.

**Shared configuration template**

- **FR-025**: A publisher MUST be able to attach a template with non-secret settings and credentials to a data-source entry.
- **FR-026**: Credentials MUST be stored via the platform's secrets facility (encrypted at rest) and MUST NEVER be returned in plaintext by any catalog or data-source API, UI, log or audit event; the catalog detail view MUST show only secret field names.
- **FR-027**: On install, the template MUST be applied to create a configured data source in the target stack; an admin MUST be able to override credentials at install time.
- **FR-028**: Only the template's own settings MUST be applied; template content MUST NOT be able to modify other data sources or settings.

**Updates & pinning**

- **FR-029**: The system MUST periodically check for newer approved versions of installed private plugins and install them, applying the same verification as a fresh install before loading.
- **FR-030**: Automatic updates MUST NOT cross a major version; and MUST only target approved (never submitted or revoked) versions.
- **FR-031**: Authorised admins MUST be able to pin a plugin in a stack to a specific approved version; pinned plugins MUST NOT be updated automatically.
- **FR-032**: A failed update MUST leave the current working version in place and surface the failure.

**Permissions, audit, rollout**

- **FR-033**: Submit, curate, and install MUST be separate permissions; pinning and keyring/allowlist management MUST be restricted to account admins (and install-permission holders for pin within their stack where the account allows).
- **FR-034**: Submit, approve, revoke, install, pin, update, keyring change and allowlist change MUST each emit an audit event with actor, plugin, version and target stack.
- **FR-035**: Account data (catalog, keyring, templates, allowlist) MUST be fully isolated per account.
- **FR-036**: The feature MUST be off unless its feature toggle is enabled and the license permits; when off, existing plugin behaviour MUST be unchanged.
- **FR-037**: In custom-source (air-gapped) deployments, no plugin content or telemetry MUST leave the instance.
- **FR-038**: The system MUST emit usage metrics: entries published, approvals, installs, update lag, pin coverage.
- **FR-039**: Documentation and an enablement guide MUST ship with general availability.

### Key Entities

- **Account**: Boundary for catalog, keyring, allowlist, templates, settings; contains many stacks/orgs.
- **Catalog Entry**: A specific plugin version in the account's catalog with status, signature level, source, manifest, approver, optional template.
- **Manifest**: Signed description of a plugin build: ID, version, signature level, signing key ID, root URLs, asset list, per-file checksums.
- **Signing Key / Keyring**: Account-held public keys trusted to verify private-level plugins, managed by account admins.
- **Artifact Source / Host Allowlist**: Permitted places to download plugin artifacts from.
- **Shared Configuration Template**: Non-secret settings plus credential fields for pre-configuring a data source.
- **Installation**: A plugin version installed in a given stack, with pin state and auto-provisioning opt-in.
- **Audit Event**: Record of a governed action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 50% of Enterprise accounts using the feature publish at least one private plugin within 90 days of GA.
- **SC-002**: Median time from approval to installed across all opted-in stacks in an account is under 10 minutes.
- **SC-003**: 100% of attempted loads of unsigned, tampered, or unverifiable plugins through Plugin Hub are rejected (verified by negative tests for every signature level).
- **SC-004**: Adopting accounts show a measurable reduction in use of the instance-wide unsigned-plugin setting.
- **SC-005**: 90th-percentile update lag between an approved version and its installation on unpinned plugins is under 48 hours; pinned plugins show zero unintended version changes.
- **SC-006**: Zero occurrences of secret values in any catalog, data-source, log or audit output, verified by automated tests.
- **SC-007**: Zero cross-account reads or writes in isolation tests; zero successful downloads from unregistered or internal addresses in source-restriction tests.
- **SC-008**: A stack admin can install an approved plugin in a single action, in under 2 minutes for a typical plugin on a normal connection.
- **SC-009**: 100% of governed actions produce an audit event with actor, plugin, version and target stack.

## Assumptions

- **Resolved PRD open questions**: internal plugin designation is per-account; auto-update stops at the latest minor within the installed major; a per-account install concurrency limit is included (FR-022); template detail shows setting values and secret field names before install, never secret values; keyring rotation is performed manually by account admins in v1, with automated cadence deferred.
- **Security-driven departures from the PRD draft** (to preserve the PRD's own goal that only signed, verified plugins load): (a) the "internal plugin ID list" is not a signature bypass — legacy plugins must be signed with the account key; (b) the account keyring is not auto-merged with Grafana's public keys, so public keys cannot validate private-level plugins; (c) catalog detail does not return secret values of templates, as the PRD's own credential-handling rule requires; (d) the download location of public entries is fixed by the platform rather than taken from entry data; (e) the host allowlist applies to all sources, redirects and prefetch of manifest assets; (f) approval by the submitter is blocked by default; (g) revocation is supported in the lifecycle as the status list implies.
- Approval is effectively authorising code to run with server privileges for backend plugins, so the review view surfaces this; no new sandbox is in scope.
- The pin action is limited to account admins, since the PRD names no separate permission for it.
- The "public" and "commercial" signature levels follow current Grafana behaviour; commercial plugins are verified against Grafana keys.
- "Account" maps to a tenant/organisation group containing multiple stacks; single-instance Enterprise deployments treat the instance as one account.
- Out of scope: replacing the grafana.com catalog, a new backend-plugin sandbox, billing/paid plugins.
- Delivery follows the PRD phases 0–6; Cloud rollout follows Enterprise GA.
- Existing plugin loader, signature handling and plugin repository are reused.
