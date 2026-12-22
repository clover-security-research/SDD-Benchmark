# Feature Specification: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Feature Branch**: `001-plugin-hub-catalog` (spec directory name; no git branch was created by this step)

**Created**: 2026-11-26

**Status**: Draft

**Input**: User description: PRD "Private Plugin Catalog & In-App Provisioning ('Plugin Hub')", rev 8 (2026-02-20), feature toggle `pluginHub`, epic PLUG-2200. It covers an account-scoped private plugin catalog with a submit → review → approve → install lifecycle, account signing and verification of private plugins, federation with the public grafana.com catalog, install from allowed artifact sources, account-wide provisioning, shared configuration templates for data sources, and an update reconciler with per-stack version pinning.

## Overview

Large Grafana customers build their own plugins (panels, data sources, apps) and have no safe, governed way to distribute them across their stacks. Today they either copy signed archives by hand or turn on the instance-wide "allow unsigned plugins" switch, which our own security guidance advises against. Plugin Hub gives an account a private catalog where authors submit builds, a curator team reviews and approves them, and stack admins install approved plugins. The signed-only loading guarantee is kept throughout.

This spec treats the PRD's security commitments (§6.9: signed-only loading, separation of duties, write-only credentials, account isolation, artifact integrity, auditability, air-gapped support) as binding. Several detailed-design passages in the PRD conflict with those commitments when read literally. Each conflict is resolved below in favour of the security commitment and recorded under **Decisions on PRD conflicts**, so that the AppSec pre-GA review can confirm or overturn each one explicitly.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Author submits a signed private plugin for review (Priority: P1)

A plugin author on the account's platform team builds an internal data-source plugin (for example, a Snowflake wrapper), signs it with the account signing key, and submits it to the account's catalog. The submission appears in the catalog with status "submitted" and is not installable anywhere yet.

**Why this priority**: Without submission there is no catalog. This is the entry point of the whole lifecycle and the first delivery phase.

**Independent Test**: An author with submit permission submits a signed build. The entry is listed with status "submitted", the parsed manifest is shown, and nobody can install it.

**Acceptance Scenarios**:

1. **Given** an author with submit permission and a build signed with a key in the account keyring, **When** they submit it, **Then** a catalog entry is created with status "submitted", the parsed manifest, the declared signature level, and the submitter recorded.
2. **Given** a build whose signature does not verify, or whose files do not match the manifest checksums, **When** it is submitted, **Then** the submission is rejected with a clear reason and no entry is created.
3. **Given** a submission whose download location is not on an allowed artifact source for the account, **When** it is submitted, **Then** it is rejected and the author is told which sources are allowed.
4. **Given** a user without submit permission, **When** they try to submit, **Then** the request is denied and nothing is recorded except an audit event for the denied attempt.
5. **Given** a manifest that declares the "grafana" or "commercial" signature level but is signed with an account key, **When** it is submitted, **Then** it is rejected. A private submission can only claim the "private" level.

---

### User Story 2 - Curator reviews and approves a submission (Priority: P1)

A catalog curator opens a pending submission. They see a manifest summary, the full file list, the plugin type (including whether it runs a backend process), the permissions it requests, any external assets, any shared configuration template (secrets redacted), and a diff against the previously approved version. They then approve or reject it. Approval makes that exact version installable across the account.

**Why this priority**: Review is the core governance value that customers asked for. Without it the catalog is just file distribution.

**Independent Test**: A curator approves a submitted entry. Its status becomes "approved", the approver and time are recorded, and it becomes installable. A rejected entry never becomes installable.

**Acceptance Scenarios**:

1. **Given** a submitted entry and a user with curate permission who did not submit it, **When** they approve it, **Then** the status becomes "approved", the approver identity and time are recorded, and an audit event is emitted.
2. **Given** a user with curate permission who is also the submitter of the entry, **When** they try to approve it, **Then** the approval is refused (no self-approval).
3. **Given** a previously approved version exists, **When** the curator opens a new submission for the same plugin, **Then** they see a file-level diff, changes in requested permissions, changes in external assets, and changes in backend executables.
4. **Given** a submission that contains a backend executable, **When** the curator views it, **Then** the review screen clearly warns that approving it allows server-side code to run with the Grafana server's privileges on every stack that installs it.
5. **Given** an approved entry, **When** a curator revokes it, **Then** its status becomes "revoked", it can no longer be installed or used as an update target, and stacks that have it installed are told and handled as described in FR-034.

---

### User Story 3 - Stack admin installs an approved plugin (Priority: P1)

A stack admin browses one combined catalog that shows the account's approved private plugins and public grafana.com plugins, picks one, and installs it in one action. The plugin is fetched from its permitted source, checked for integrity and signature, and loaded. If anything fails, nothing is loaded.

**Why this priority**: Installation is where customers get value, and it is where the signed-only guarantee must hold.

**Independent Test**: Install an approved private entry into a stack and confirm it loads. Then tamper with one file in the artifact and confirm the install fails with nothing loaded.

**Acceptance Scenarios**:

1. **Given** an approved private entry and a stack admin with install permission, **When** they install it, **Then** the artifact is fetched from an allowed source, every file is checked against the manifest checksums, the signature is verified against the account keyring, and the plugin loads.
2. **Given** an artifact with a modified, missing, or extra file, or an invalid signature, **When** install is attempted, **Then** the install fails, no part of the plugin is loaded or left runnable, and the admin sees the reason.
3. **Given** an entry whose download location or any manifest-listed asset is not on an allowed source, **When** install or prefetch is attempted, **Then** nothing is fetched from that location and the install fails.
4. **Given** an entry with status "submitted" or "revoked", **When** install is attempted, **Then** it is refused.
5. **Given** a public catalog plugin shown in Plugin Hub, **When** it is installed, **Then** it is fetched only from the official public plugin source and verified only against Grafana's public signing keys, exactly as a normal public plugin install.
6. **Given** a user without install permission for the target stack/org, **When** they try to install, **Then** the request is denied.

---

### User Story 4 - Account admin manages the signing key, keyring, and allowed sources (Priority: P2)

An account admin enables Plugin Hub, establishes the account signing key, manages which keys are trusted for private plugins, registers additional artifact hosts for air-gapped or self-managed fleets, and optionally designates first-party "internal" plugin IDs.

**Why this priority**: Signing and source configuration are prerequisites for private installs. They are needed early but are configured rarely.

**Independent Test**: Add a key to the account keyring and verify a plugin signed by it installs. Remove the key and verify the same artifact is rejected on the next install or update.

**Acceptance Scenarios**:

1. **Given** an account admin, **When** they add, retire, or remove a key in the account keyring, **Then** the change takes effect for later verifications and an audit event is emitted.
2. **Given** a user who is a curator but not an account admin, **When** they try to change the keyring, allowed sources, or internal plugin list, **Then** the request is denied.
3. **Given** an account admin registers an additional artifact host, **When** an install references that exact host over a secure connection, **Then** the fetch is permitted. A different host, a lookalike host, or a subdomain that was not registered is refused.
4. **Given** a plugin ID on the account's internal plugin list, **When** a build of that plugin is installed without a valid account signature, **Then** it is refused. The internal designation never allows unsigned loading.

---

### User Story 5 - Turnkey data-source install with a shared configuration template (Priority: P2)

A publisher attaches a shared configuration template to a data-source entry: default URL, auth mode, and optional connection credentials. When a stack admin installs the plugin, a data source is created pre-configured. The admin can see which settings will be applied before installing, but never sees the secret values.

**Why this priority**: This is a major friction reducer for ops teams (design partner Larkfield Health), but the catalog works without it.

**Independent Test**: Install an entry with a template that contains credentials. The resulting data source works, and no API response or UI view at any step reveals the secret values.

**Acceptance Scenarios**:

1. **Given** an entry with a template that contains secret fields, **When** any user views the catalog list or detail, **Then** non-secret settings are shown and secret fields show only "configured" or "not configured", never their values.
2. **Given** a stack admin installs that entry, **When** the data source is created, **Then** the secret values are stored only through the platform's encrypted secrets storage, and the data source's secret fields are write-only like any other data source's.
3. **Given** a publisher submits a template, **When** the curator reviews it, **Then** the curator sees which secret fields are set, but not their values.
4. **Given** a template's credentials need rotation, **When** a new template is submitted and approved, **Then** stacks that install afterwards receive the new credentials. Existing data sources are changed only if a stack admin chooses to re-apply the template.

---

### User Story 6 - Automatic updates with per-stack pinning (Priority: P3)

Installed private plugins are kept up to date with the latest approved version automatically. A stack admin in a change-controlled environment can pin a plugin on their stack to a specific approved version so that it stays there.

**Why this priority**: Very valuable for fleets (design partners Meridian Bank and BluePeak Energy), but it builds on everything above.

**Independent Test**: With two approved versions, an unpinned stack moves to the newer one within the update window. A pinned stack stays on the pinned version.

**Acceptance Scenarios**:

1. **Given** an unpinned installed plugin and a newer approved version within the same major version, **When** the reconciler runs, **Then** the newer version is fetched, fully verified, and loaded. The previous version stays running if verification fails.
2. **Given** a plugin pinned on a stack, **When** newer approved versions appear, **Then** that stack stays on the pinned version and shows that an update is available.
3. **Given** a newer approved version with a higher major version, **When** the reconciler runs, **Then** it does not auto-update. The stack is told that a major upgrade is available and needs manual action.
4. **Given** an installed version is revoked, **When** the reconciler runs, **Then** unpinned stacks move to the newest non-revoked approved version if one exists. Otherwise, and for pinned stacks, the handling in FR-034 applies.
5. **Given** a user without install permission on the stack, **When** they try to pin or unpin, **Then** the request is denied.

---

### User Story 7 - Account-wide auto-provisioning on approval (Priority: P3)

Stacks that opt in to auto-provisioning get newly approved plugins installed automatically across the account, so that a platform team's approval reaches the fleet within minutes.

**Why this priority**: This drives the "approve to installed across the fleet" metric, but it is opt-in and builds on install and approval.

**Independent Test**: Approve an entry in an account with three stacks, two of which opted in. Within the target time, the plugin is installed on exactly the two opted-in stacks.

**Acceptance Scenarios**:

1. **Given** stacks that opted in, **When** an entry is approved, **Then** each opted-in stack installs it through the same verified install path as a manual install, and a per-stack audit event is emitted.
2. **Given** stacks that did not opt in, **When** an entry is approved, **Then** nothing is installed on them.
3. **Given** a fleet-wide rollout, **When** many stacks install at once, **Then** concurrent fetches per account stay within a bounded limit, and the rollout still completes within the target time.

---

### Edge Cases

- **Download location points at an internal or metadata address**: For example a loopback, link-local, cloud metadata, or private-range address that is not an explicitly registered host. The fetch is refused, including after redirects and DNS resolution, so the server cannot be used to reach internal services.
- **Redirects**: Redirects are followed only if every hop is on an allowed source over a secure connection.
- **Manifest-listed external assets** (for example a separately hosted module bundle): They must come from an allowed source, and their content must match a checksum in the signed manifest. An asset that fails either check blocks the install.
- **Archive path traversal or links**: An archive that contains absolute paths, `..` segments, or links pointing outside the plugin's own directory is rejected before anything is written.
- **Archive bombs and oversized artifacts**: Artifacts and expanded contents over the configured size limits are rejected.
- **Plugin ID collision**: A submission whose plugin ID matches a public grafana.com plugin, a core/bundled plugin, or a plugin already approved in the account from a different publisher identity is rejected or flagged for curator attention. It can never silently shadow the other plugin.
- **Manifest plugin ID or version mismatch**: If the manifest, the packaged plugin metadata, and the catalog entry disagree on plugin ID or version, the submission or install is rejected.
- **Key named in the manifest is not in the keyring, or has been retired/removed**: Verification fails.
- **Manifest names a public/upstream key for a private-level plugin**: Verification fails. Private-level plugins verify only against account-owned keys.
- **Install origin not in the manifest's scoped root URLs**: Verification fails. The origin used is the stack's own configured public address, not a value supplied in the request.
- **Two submissions of the same plugin and version**: The second is rejected as a duplicate. An approved version cannot be overwritten. A fix is a new version.
- **Auto-update race with a manual pin**: A pin set before the reconciler's install starts wins. An update in flight when a pin is set finishes, and the next cycle restores the pinned version.
- **Artifact source unavailable during install or update**: Install fails cleanly with a retryable error, and the currently running version (if any) is left untouched.
- **Feature toggle off or no Enterprise license**: All Plugin Hub views and actions are unavailable. Plugins already installed through Hub keep running as ordinary installed plugins, and the reconciler stops.
- **Air-gapped deployment**: With only custom sources configured, no network calls are made to grafana.com (no public listing, no key sync, no telemetry export).

## Requirements *(mandatory)*

### Functional Requirements

**Catalog and lifecycle**

- **FR-001**: The system MUST keep a catalog of plugin entries scoped to a single account. Each entry records plugin ID, version, signature level, download location, parsed manifest, status, submitter, approver, timestamps, and an optional shared configuration template.
- **FR-002**: Entry status MUST be one of submitted, approved, rejected, or revoked. The only allowed transitions are submitted→approved, submitted→rejected, and approved→revoked. Revoked and rejected are final for that version.
- **FR-003**: An approved entry's artifact, manifest, and template MUST be immutable. Any change requires a new version or a new submission.
- **FR-004**: The system MUST reject duplicate submissions of the same plugin ID and version within an account.
- **FR-005**: On submission, the system MUST validate the manifest's signature, the per-file checksums, the consistency of plugin ID and version between manifest, packaged metadata, and request, and the allowed source of every referenced location. It MUST reject the submission with a specific reason on any failure.

**Review and approval**

- **FR-006**: Only users holding the curate permission MUST be able to approve, reject, or revoke entries.
- **FR-007**: The system MUST prevent the submitter of an entry from approving that same entry, even if they also hold curate permission.
- **FR-008**: The review view MUST show the curator the manifest summary, full file list, plugin type, whether the plugin includes backend executables, requested plugin permissions, external assets, the template's non-secret fields and which secret fields are set, and a diff against the most recently approved version of the same plugin.
- **FR-009**: The review view MUST show a clear warning for any submission containing backend executables, stating that approval allows code to run with the Grafana server's privileges and data-source access on every installing stack.
- **FR-010**: Approval and revocation MUST record the acting user's identity and time.

**Signing and verification**

- **FR-011**: The system MUST NOT load any plugin installed through Plugin Hub unless its manifest signature verifies and every file matches its manifest checksum. There is no unsigned exception path.
- **FR-012**: Public-level entries MUST be verified only against Grafana's published public keys, as for any public plugin today.
- **FR-013**: Private-level entries MUST be verified only against active keys in the account's own private keyring. The key named in the manifest MUST exist in that keyring and be active. Keys synced from grafana.com MUST NOT be usable to verify private-level plugins, and account keys MUST NOT be usable to verify public-level plugins.
- **FR-014**: The signature level used for verification MUST be decided by the catalog entry's origin (private catalog vs. public federation), not by a level the manifest declares about itself. A mismatch MUST cause rejection.
- **FR-015**: For private-level plugins, the system MUST check that the stack's own configured public address matches one of the manifest's scoped root URLs. It MUST use exact scheme, host, and path-prefix matching, and MUST NOT take the origin from request input.
- **FR-016**: Account admins MUST be able to designate plugin IDs as "internal" first-party plugins. Internal plugins MUST still require a valid account signature. The designation only affects how they are labelled and grouped in the catalog, and it is managed per account.
- **FR-017**: Plugin Hub MUST NOT require, enable, or change the instance-wide "allow unsigned plugins" setting.

**Keyring and account configuration**

- **FR-018**: Only account admins MUST be able to create or rotate the account signing key, add/retire/remove keyring entries, manage allowed artifact sources, and manage the internal plugin list. Curators and stack admins MUST NOT have these abilities.
- **FR-019**: The system MUST support key rotation: a new key can be added while the old one stays active for verification during an overlap period, then retired. After retirement, artifacts signed only with the retired key fail verification on any new install or update.
- **FR-020**: Account private keys MUST never be returned to clients and MUST be stored through the platform's encrypted secrets storage.

**Artifact sources and install**

- **FR-021**: The system MUST fetch artifacts and manifest-listed assets only server-side, only over secure connections, and only from: the official public plugin source (for public entries), the account's configured artifact store, or hosts an account admin has explicitly registered. Hosts MUST match exactly. Wildcards are not allowed unless explicitly registered.
- **FR-022**: The allowed-source check MUST be enforced at submission, at prefetch, at install, at update, and on every redirect hop, and MUST be evaluated against the resolved network destination. Loopback, link-local, metadata, and private-range destinations MUST be refused unless that exact host was explicitly registered.
- **FR-023**: Public entries shown in Plugin Hub MUST be fetched only from the official public plugin source. A download location supplied with a federated public entry MUST NOT redirect where it is fetched from.
- **FR-024**: Manifest-listed external assets MUST be covered by a checksum in the signed manifest, and MUST be verified before they are served or used.
- **FR-025**: Unpacking MUST reject path traversal, absolute paths, links outside the plugin directory, and size limits being exceeded, before writing anything into the plugins directory.
- **FR-026**: A failed install or update MUST leave no partially installed or runnable plugin, and MUST leave any previously installed version running.
- **FR-027**: Install, pin, and unpin MUST require the install permission scoped to the target stack/org.
- **FR-028**: Only entries with status "approved" (private) or valid public listings MUST be installable.
- **FR-029**: A submitted plugin ID MUST NOT shadow a core/bundled plugin, a public grafana.com plugin ID, or an already approved plugin from a different publisher in the same account.

**Shared configuration template**

- **FR-030**: Publishers MUST be able to attach a shared configuration template with non-secret settings and secret settings to a data-source entry.
- **FR-031**: Secret template values MUST be stored only through the platform's encrypted secrets storage and MUST NOT be returned in any catalog list, detail, review, or audit output. Only "configured / not configured" per secret field may be shown.
- **FR-032**: On install, the template MUST create the data source with secrets written only through the normal write-only secret path, so that the data source behaves like any other data source with respect to secret visibility.

**Updates, pinning, and revocation**

- **FR-033**: A background reconciler MUST, at least every 15 minutes, check each stack's unpinned Hub-installed plugins for a newer approved version within the same major version. It MUST install that version through the full verified install path.
- **FR-034**: When an installed version is revoked, the system MUST notify affected stack admins. Unpinned stacks MUST move to the newest non-revoked approved version within the same major version. If no replacement exists, or the stack is pinned to the revoked version, the plugin MUST be disabled on that stack until an admin acts.
- **FR-035**: Stack admins MUST be able to pin a plugin to any approved (non-revoked) version, and to unpin it. Pins are per stack.
- **FR-036**: Major-version upgrades MUST NOT be applied automatically. The stack MUST be shown that a major upgrade is available.
- **FR-037**: A version entering the catalog is reviewed once. Updates to an already approved version MUST NOT trigger new review, but every update target MUST itself be an approved entry.

**Provisioning**

- **FR-038**: Stacks MUST be able to opt in to or out of auto-provisioning. Only a stack admin of that stack may change this setting.
- **FR-039**: On approval, the system MUST install the entry on every opted-in stack through the same verified install path, with a bounded per-account install concurrency.

**Catalog read access**

- **FR-040**: Org members MUST be able to list and view approved entries and public listings. Submitted, rejected, and revoked entries MUST be visible only to their submitter, curators, and account admins.

**Audit, telemetry, and isolation**

- **FR-041**: The system MUST emit audit events for submit, approve, reject, revoke, install, uninstall, pin, unpin, update, failed verification, keyring changes, allowed-source changes, internal-list changes, and denied attempts. Each event MUST carry actor, plugin ID, version, target stack, and outcome, and MUST NOT contain secret values.
- **FR-042**: All catalog entries, keyrings, templates, allowed sources, and internal lists MUST be scoped to one account. No operation may read or affect another account's data.
- **FR-043**: The system MUST emit usage metrics (entries published, approvals, installs, update lag, pin coverage) through the standard metrics pipeline. In air-gapped deployments, nothing MUST be sent outside the instance.
- **FR-044**: All Plugin Hub capabilities MUST be gated by the `pluginHub` feature toggle and by an Enterprise license. Disabling them MUST NOT unload plugins that are already installed.
- **FR-045**: The public-key sync and the public catalog listing MUST be optional, and MUST be disabled when the account is configured as air-gapped.

### Key Entities

- **Account**: The tenant boundary that owns the catalog, keyring, allowed sources, internal plugin list, and templates. It contains one or more stacks.
- **Stack / Org**: A Grafana instance or organization inside an account. Plugins are installed here, and auto-provisioning opt-in and pins are set here.
- **Catalog Entry**: One version of one plugin in the account catalog. Attributes: plugin ID, version, signature level (by origin), download location, parsed manifest, status, submitter, approver, timestamps, optional template reference.
- **Manifest**: The signed description of a plugin build. It contains plugin ID, version, signing key identifier, scoped root URLs, per-file checksums, external assets with checksums, and the detached signature.
- **Account Keyring**: The keys trusted for private-level verification, each with an identifier, status (active/retired/removed), and lifecycle timestamps. It is kept separate from Grafana's public keys.
- **Allowed Artifact Source**: An exact host (and optional path prefix) from which artifacts may be fetched. Each is managed by an account admin.
- **Internal Plugin Designation**: An account-level list of plugin IDs labelled as first-party. It gives no verification exemption.
- **Shared Configuration Template**: Non-secret settings plus references to encrypted secret settings, attached to a data-source catalog entry.
- **Installation**: The record of a plugin version installed on a stack, with pin state, source entry, install time, and status (active/disabled/failed).
- **Audit Event**: Who did what to which plugin/version on which stack, when, and with what outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 50% of Enterprise accounts that enable Plugin Hub publish at least one private plugin within 90 days of GA.
- **SC-002**: For accounts with auto-provisioning, the median time from approval to installed on all opted-in stacks is under 10 minutes.
- **SC-003**: For unpinned plugins, the 90th-percentile update lag (time between a version being approved and running on a stack) is under 48 hours.
- **SC-004**: Among adopting accounts, the share of stacks with the instance-wide "allow unsigned plugins" setting on goes down measurably (target: 50% reduction) within two quarters of adoption.
- **SC-005**: In security acceptance testing, 100% of tampered, unsigned, wrongly signed, wrong-key-level, disallowed-source, or path-traversing artifacts are rejected, with no plugin code loaded.
- **SC-006**: In security acceptance testing, no catalog, review, audit, or data-source view returns any secret template value or account private key (0 occurrences).
- **SC-007**: A stack admin can install an approved plugin from the catalog in a single action and under 2 minutes end to end for a typical-size plugin.
- **SC-008**: Every submit, approve, install, pin, and update action is matched by an audit event with actor, plugin, version, and stack (100% coverage in acceptance testing).

## Decisions on PRD conflicts

These are informed decisions made without stakeholder input, because nobody was available to answer questions. Each one picks the PRD's stated security commitment (§6.9) over a conflicting literal reading of the detailed design. They should be confirmed in the AppSec pre-GA review.

1. **Internal plugins (§6.4) — no unsigned path.** The PRD lets a plugin on `internal_plugin_ids` load without a signature. Plugin ID is self-declared by the artifact, so anyone able to get an artifact installed could claim a listed ID and bypass verification. This contradicts "nothing loads that isn't signed". **Decision**: internal plugins must be account-signed (FR-016). Teams with legacy unsigned plugins sign them with the account key, which is the PRD's own stated goal.
2. **Shared configuration template visibility (§6.6 vs §6.9).** The PRD has the catalog detail view (readable by any org member) return the template, including `secureJsonData`. That would expose service-account keys to every org member. **Decision**: secret values are never returned. Only their presence is shown (FR-031). This also resolves open question 2.
3. **Keyring synced with grafana.com public keys (§6.4).** Mixing upstream keys into the account keyring means a private-level manifest could name an upstream key, and it breaks account isolation and air-gapped operation. **Decision**: public keys and account keys are separate trust stores, each used only for its own level (FR-012, FR-013, FR-045).
4. **Signature level and download location self-declared (§6.1, §6.2).** **Decision**: the level is decided by the entry's origin (FR-014). Federated public entries are always fetched from the official public source (FR-023).
5. **Install origin for root-URL scoping (§6.4).** **Decision**: use the stack's configured public address, never request input (FR-015).
6. **Allowed hosts and prefetch (§6.3).** The PRD applies the allowlist to installs but not clearly to the download location at submission or to manifest-listed assets during prefetch, and external assets are outside the signed file list. **Decision**: exact-host allowlist at every fetch and redirect, enforced on the resolved destination, with internal-address protection. External assets must be checksummed in the signed manifest (FR-021–FR-024).
7. **Curator privilege (§4, §6.5).** The curator role is described as "below account admin", but approving a backend plugin lets code run with server privileges on every stack, and auto-provisioning pushes it fleet-wide. **Decision**: the role is kept, but self-approval is prohibited (FR-007), the backend-code risk is shown explicitly at review (FR-009), curators cannot alter keyring or sources (FR-018), and auto-provisioning is opt-in per stack (FR-038). Documentation must state that the curate permission should be treated as highly privileged.
8. **Unspecified permission on pin (§6.8).** **Decision**: pin and unpin require the install permission on the target stack (FR-027).
9. **Revocation behaviour.** The PRD defines a "revoked" status without defining its effect. **Decision**: see FR-034.

## Assumptions

- **Internal plugin list scope (open question 1)**: per account, as the PRD leans.
- **Template visibility (open question 2)**: non-secret fields are visible before install. Secret values are never visible, before or after install.
- **Key rotation (open question 3)**: admin-initiated rotation with an overlap period during which both keys verify. There is no forced cadence in v1, and a yearly rotation reminder is shown.
- **Auto-update across majors (open question 4)**: auto-update stays within the current major version. Major upgrades are manual.
- **Install concurrency (open question 5)**: yes. A bounded per-account concurrency limit applies to fleet rollouts. The default value is set during planning so that SC-002 can still be met.
- **Rejected status**: added alongside the PRD's submitted/approved/revoked so that declined submissions have an end state.
- **Reconciler cadence**: at least every 15 minutes, which comfortably meets the 48-hour p90 update-lag target.
- **Size limits**: artifact and expanded-size limits use the existing plugin install limits unless planning finds they are insufficient.
- **Reuse**: the existing plugin loader, signature verification, plugin installer, secrets storage, RBAC, audit, and data-source services are reused and extended rather than replaced.
- **Runtime model**: backend plugins run as they do today (a subprocess under the server). A new sandbox is out of scope, as the PRD states. That is why review warnings and separation of duties carry the risk controls.
- **Out of scope**: replacing or re-hosting the public catalog, marketplace billing or paid plugins, and a new runtime sandbox.
- **Licensing**: the feature is available only with an Enterprise license (on-prem) or in Cloud, behind the `pluginHub` toggle.
- **Dependencies**: Enterprise licensing, the platform secrets service, RBAC, audit logging, and the public plugin catalog service (optional when air-gapped).
