# Feature Specification: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Feature Branch**: `001-private-plugin-hub`

**Created**: 2026-11-27

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Private Plugin Catalog & In-App Provisioning ('Plugin Hub'), rev 8, 2026-02-20, feature toggle `pluginHub` (Enterprise/Cloud), epic PLUG-2200." (Full PRD supplied with the `/speckit-specify` invocation.)

## Overview

Organizations that build their own Grafana plugins (internal panels, data sources that wrap proprietary backends, app plugins for internal tooling) have no governed way to distribute them. Today they either hand-copy signed archives onto every instance or turn on the global "allow unsigned plugins" switch, which disables signature enforcement for everything. Organizations running fleets of stacks also have no shared notion of "the plugins our company has approved."

Plugin Hub gives each account a private, governed plugin catalog with a **submit → review → approve → install** lifecycle, a first-class way to sign internal plugins with an account-owned key, account-wide curation with per-stack install, version pinning with automatic updates, and optional pre-configured installs for data-source plugins. It preserves Grafana's core guarantee that only signed and verified plugin code ever loads.

### Security posture of this specification

The PRD is the design input to a pre-GA AppSec review. While turning it into testable requirements, several PRD statements were found to conflict with the PRD's own security goals (§6.9 "signed-only loading", "separation of duties", "credentials never returned in plaintext", "account isolation", "artifact integrity", "air-gapped"). Where that happened, this specification resolves the conflict **in favour of the stated security goal** and records the decision in the *Assumptions & Decisions* section (items D-1 to D-12). These are the points the AppSec review should look at first.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit a privately signed plugin to the account catalog (Priority: P1)

A plugin author builds an internal data-source plugin (for example, a Snowflake data source), signs it with the account signing key, and submits it to the account's catalog. The submission appears as "submitted" and is visible to curators for review. It cannot be installed anywhere yet.

**Why this priority**: Without a way to get private plugins into a governed catalog, no other part of Plugin Hub delivers value. This is Delivery Phase 0–1.

**Independent Test**: With Plugin Hub enabled and an account signing key configured, a user who holds the submit permission submits a signed build. The entry appears in the catalog with status "submitted", the system-derived signature level "private", and the recorded artifact fingerprint. A user without the submit permission is refused.

**Acceptance Scenarios**:

1. **Given** Plugin Hub is enabled and the account has a signing key, **When** an author with the submit permission submits a plugin build whose manifest is signed by that key and whose artifact is hosted on an allowed source, **Then** a catalog entry is created with status "submitted", the plugin identifier and version from the manifest, the signature level determined by verification, and a fingerprint of the exact artifact that was submitted.
2. **Given** an author without the submit permission, **When** they try to submit, **Then** the request is refused and no entry is created.
3. **Given** a submission whose signature does not verify, whose manifest checksums do not match the archive contents, or whose archive contains paths that would escape the plugin's own directory, **When** it is submitted, **Then** it is rejected with a clear reason and no entry is created.
4. **Given** an entry already exists for plugin X version 2.3.1 in this account, **When** a different artifact is submitted for plugin X version 2.3.1, **Then** the submission is rejected (versions are immutable once submitted).
5. **Given** a submission whose artifact location is not on the account's allowed sources, **When** it is submitted, **Then** it is rejected before any download is attempted.

---

### User Story 2 - Review and approve a submission (Priority: P1)

A catalog curator opens a submitted entry and reviews the manifest summary, the file list, the plugin permissions requested, whether the plugin includes executable backend code, and a diff against the previously approved version. The curator approves it, which makes it installable on any stack in the account, or rejects it.

**Why this priority**: Review is the governance step that differentiates Plugin Hub from hand-copying archives. Together with Story 1 it forms the MVP.

**Independent Test**: Submit two versions of a plugin as one author. Have a different user with the curate permission view the second submission and confirm the diff, permissions, and backend-code flag are shown, then approve it. Confirm the author cannot approve their own submission and that a user without the curate permission cannot approve anything.

**Acceptance Scenarios**:

1. **Given** a submitted entry, **When** a curator opens it, **Then** they see the manifest summary, the full file list with checksums, the requested plugin permissions, whether it contains backend (server-executed) code, any externally hosted assets it references, and a diff against the most recently approved version of the same plugin (or "first version" if none exists).
2. **Given** a submitted entry, **When** a curator who is not the submitter approves it, **Then** the status becomes "approved", the approver identity and time are recorded, and an audit event is emitted.
3. **Given** a submitted entry, **When** the submitter tries to approve it, even if they also hold the curate permission, **Then** approval is refused (no self-approval).
4. **Given** a user without the curate permission, **When** they try to approve an entry, **Then** the request is refused.
5. **Given** an approved entry, **When** a curator revokes it, **Then** its status becomes "revoked", it can no longer be installed or updated to, and stacks that have it installed are told it was revoked (see FR-046).
6. **Given** a submitted entry, **When** a curator rejects it with a reason, **Then** its status becomes "rejected" and the author can see the reason.

---

### User Story 3 - Install an approved plugin on a stack (Priority: P1)

A stack admin browses one catalog that lists the account's approved private plugins alongside public plugins from the Grafana public catalog, and installs a plugin onto their stack in one action. The installed plugin is byte-for-byte the artifact the curator reviewed, its signature is verified, and it loads like any other plugin.

**Why this priority**: Installing approved plugins is the payoff of the lifecycle and is needed for the MVP.

**Independent Test**: With an approved private entry and a public plugin in the catalog, a stack admin installs each one. Both load and pass signature verification. Change the artifact behind the private entry's download location and try again: the install is refused because the fingerprint no longer matches.

**Acceptance Scenarios**:

1. **Given** an approved entry, **When** a user with the install permission on the target stack installs it, **Then** the artifact is fetched server-side from its allowed source, checked against the fingerprint recorded at submission, checked file by file against the manifest checksums, unpacked into that plugin's directory only, signature-verified, and loaded.
2. **Given** an entry whose status is "submitted", "rejected", or "revoked", **When** anyone tries to install it, **Then** the install is refused.
3. **Given** the artifact at the download location has changed since review, **When** install runs, **Then** it fails with a fingerprint-mismatch error and nothing is loaded.
4. **Given** a public catalog plugin, **When** it is installed through Plugin Hub, **Then** it is fetched only from the Grafana public catalog's official distribution source and verified against Grafana's published key, exactly as a normal public install would be.
5. **Given** a user who holds the install permission on stack A but not on stack B, **When** they try to install onto stack B, **Then** the request is refused.
6. **Given** a download location that redirects to a host that is not allowed, **When** install runs, **Then** the redirect is not followed and the install fails.

---

### User Story 4 - Pre-configured data-source install via a shared configuration template (Priority: P2)

A publisher attaches a shared configuration template to a data-source plugin (default URL, authentication mode, and the connection credentials a turnkey install needs). When a stack admin installs the plugin, a data source is created already wired up. Before installing, the stack admin can see what will be configured. Credentials are shown only as "configured", never as their values.

**Why this priority**: This removes the main remaining step after install, but the catalog is useful without it. Delivery Phase 4.

**Independent Test**: Attach a template with non-secret settings and two secret fields to an approved data-source entry. As an ordinary org member and as a stack admin, open the catalog detail: the non-secret settings are visible, the secret fields are listed by name only with no values. Install the plugin and confirm the data source works and its secret fields are stored encrypted and never returned in API responses.

**Acceptance Scenarios**:

1. **Given** an entry with a template containing secret fields, **When** any user (including the curator and stack admin) views the catalog detail, **Then** they see the non-secret settings and the *names* of the secret fields marked as "configured", and never the secret values.
2. **Given** a template is attached, **When** it is saved, **Then** its secret values are stored encrypted through the platform's secrets facility and are never stored in plaintext alongside the catalog entry.
3. **Given** an approved entry with a template, **When** a stack admin installs it, **Then** a data source is created on the target stack with the template's settings, and its secret fields are write-only like any other data source's.
4. **Given** a template is added to or changed on an approved entry, **When** the change is saved, **Then** it requires curator approval before it takes effect, because the change controls where credentials are sent.
5. **Given** the stack admin chooses not to apply the template, **When** they install, **Then** the plugin installs without creating a pre-configured data source.

---

### User Story 5 - Automatic updates with per-stack version pinning (Priority: P2)

An account admin or stack admin pins a business-critical plugin on a stack to a known-good version. Elsewhere, the system automatically moves installed plugins to newer approved versions.

**Why this priority**: Keeping plugins current at fleet scale is a stated goal, but it builds on install. Delivery Phase 5.

**Independent Test**: Install v1 of a plugin on stacks A and B, pin it on A, then approve v1.1. Within the update window, B is on v1.1 and A stays on v1. Pinning is refused for a user without the install permission on that stack.

**Acceptance Scenarios**:

1. **Given** an unpinned installed plugin and a newer approved version of it within the same major version, **When** the update process runs, **Then** the newer version is installed using the same checks as a manual install (fingerprint, checksums, signature), and an audit event is emitted.
2. **Given** a pinned installed plugin, **When** a newer approved version exists, **Then** the installed version is not changed.
3. **Given** a newer approved version that is a new major version, **When** the update process runs, **Then** it is not installed automatically, and stack admins see that a major update is available.
4. **Given** the newer version fails verification or fails to load, **When** the update runs, **Then** the previously installed version stays in service, and the failure is reported and audited.
5. **Given** a user without the install permission on a stack, **When** they try to pin or unpin a plugin on that stack, **Then** the request is refused.
6. **Given** a version that has been revoked, **When** the update process runs, **Then** it never installs that version.

---

### User Story 6 - Account admin manages signing key, trusted keyring, sources, and auto-provisioning (Priority: P2)

An account admin enables Plugin Hub, sets up or rotates the account signing key, manages which keys are trusted for private plugins, registers additional artifact hosts for air-gapped or self-managed fleets, and designates internal plugin identifiers. Stack admins decide whether their stack opts into auto-provisioning of newly approved plugins.

**Why this priority**: These settings are required to run Stories 1–3 safely, but the defaults (one account key, the account artifact store, the public source) cover the MVP.

**Independent Test**: As an account admin, add a custom artifact host, rotate the signing key, and confirm that a user with curate or submit permission alone cannot perform any of these actions.

**Acceptance Scenarios**:

1. **Given** an account admin, **When** they add an artifact host to the allowed sources, **Then** future submissions and installs from that exact host (scheme + host + port) are allowed, and the change is audited.
2. **Given** a user who is not an account admin, **When** they try to change the keyring, signing key, allowed sources, or internal plugin list, **Then** the request is refused.
3. **Given** the signing key is rotated, **When** previously approved plugins signed by the old key are loaded, **Then** they keep loading until the old key is explicitly retired. After retirement, they are flagged for re-signing and no longer load.
4. **Given** a stack that has not opted into auto-provisioning, **When** an entry is approved, **Then** nothing is installed on that stack automatically.
5. **Given** a stack that has opted in, **When** an entry is approved, **Then** it is installed on that stack using the same checks as a manual install, within the fleet-rollout target (SC-002).

---

### User Story 7 - First-party internal plugins without the global unsigned switch (Priority: P3)

An account has a first-party panel plugin that predates signing. An account admin adds its identifier to the account's internal plugin list. The plugin is then signed once with the account key through Plugin Hub's signing path and loads on the account's stacks without anyone turning on the global unsigned-plugins switch.

**Why this priority**: This serves a specific design partner need. It narrows, but does not replace, the main signed-plugin path.

**Independent Test**: Add a plugin identifier to the internal list and load an unsigned build with that identifier: it is refused. Sign the same build with the account key through Plugin Hub: it loads. Load a build with the same identifier signed by any other key: it is refused.

**Acceptance Scenarios**:

1. **Given** a plugin identifier on the internal list and a build signed by the account key, **When** it is loaded, **Then** it loads with signature level "internal".
2. **Given** a plugin identifier on the internal list and an unsigned or modified build, **When** it is loaded, **Then** it is refused. Being on the list never bypasses signature verification.
3. **Given** an identifier on the internal list that collides with a public catalog plugin identifier, **When** the admin tries to add it, **Then** the addition is refused.

---

### Edge Cases

- **Submitter-declared signature level**: A submission claims signature level "grafana" or "commercial" but is signed by the account key. The level is always derived from which key verified the signature; any declared level is ignored or rejected if it conflicts.
- **Key identifier spoofing**: A private manifest names a key identifier that belongs to a Grafana public key, or to another account's key. Private-level verification only consults the account's own private keys, and Grafana public keys only ever produce level "grafana"/"commercial" for plugins distributed through the public catalog.
- **Origin scoping**: The origins a private signature is scoped to are compared against the stack's configured public URL, which is server-side configuration, and never against a value supplied in the request. A mismatch means the plugin is not loaded.
- **Externally hosted assets in a manifest**: Asset URLs listed in a manifest are only fetched (for prefetch or otherwise) if they are on the allowed sources, are covered by the signed manifest, and have checksums listed in it. Otherwise the submission is rejected at submit time.
- **Prefetch before approval**: Prefetching never happens for entries that are not approved, so unreviewed submissions cannot make the server contact arbitrary hosts.
- **Archive bombs and path traversal**: Archives that exceed size or file-count limits, or that contain absolute paths, `..` segments, or links pointing outside the plugin directory, are rejected.
- **Cross-account access**: A user from account A requests an entry identifier that belongs to account B. The response is "not found", indistinguishable from an entry that does not exist.
- **Revocation of an installed plugin**: A revoked version that is still installed is reported to stack admins. If the revocation is marked security-critical, the version is disabled on all stacks until it is replaced.
- **Concurrent fleet rollout**: When hundreds of stacks auto-provision at once, installs are throttled per account so the artifact store is not overwhelmed. Stacks that are throttled are retried and are not reported as failed.
- **Pin to a revoked version**: Pinning to a revoked version is refused. A pin whose version is later revoked is surfaced to the stack admin.
- **Air-gapped deployments**: When the account uses only custom sources, there is no outbound contact to the Grafana public catalog or key service. Public catalog listing and the upstream key sync are disabled, and Grafana's public key is the one bundled with the product.
- **Feature toggle off**: All Plugin Hub surfaces are unavailable, and plugins previously installed through the Hub stay installed and keep being verified by the normal loader.
- **Plugin already installed outside the Hub**: Installing the same plugin identifier through the Hub requires an explicit replace confirmation, and the replacement is audited.

## Requirements *(mandatory)*

### Functional Requirements

**Enablement & scope**

- **FR-001**: Plugin Hub MUST be available only when the `pluginHub` feature toggle is enabled and the deployment holds an Enterprise license or runs on Cloud.
- **FR-002**: Every catalog entry, key, keyring, template, allowed source, internal plugin list, pin, and audit record MUST belong to exactly one account. No read or write MUST ever cross accounts, and lookups of another account's objects MUST behave as "not found".
- **FR-003**: Plugins installed outside the Hub MUST be unaffected by enabling or disabling Plugin Hub.

**Catalog & lifecycle**

- **FR-010**: Users with the submit permission MUST be able to submit a plugin build to the account catalog.
- **FR-011**: On submission, the system MUST fetch the artifact server-side from an allowed source, record a cryptographic fingerprint of the exact artifact, validate every file against the manifest checksums, verify the manifest signature, and reject the submission if any step fails.
- **FR-012**: The signature level of an entry MUST be derived from verification (which trusted key verified the signature). It MUST NOT be taken from a value supplied by the submitter.
- **FR-013**: A catalog entry's plugin identifier, version, artifact fingerprint, and manifest MUST be immutable once submitted. A changed build MUST be submitted as a new version.
- **FR-014**: Entries MUST move through the statuses `submitted → approved | rejected` and `approved → revoked`. No other transitions are allowed.
- **FR-015**: The review view MUST show the manifest summary, file list with checksums, requested plugin permissions, whether the build contains backend (server-executed) code, any externally hosted assets, and a diff against the most recently approved version of the same plugin.
- **FR-016**: Approval, rejection, and revocation MUST require the curate permission. A user MUST NOT be able to approve an entry they submitted.
- **FR-017**: The catalog list and detail views MUST be readable by any member of an organization in the account, and MUST never include secret template values (see FR-062).
- **FR-018**: The catalog MUST present the account's private entries together with public catalog plugins in one list, clearly labelled by origin and signature level.

**Artifact sources & fetching**

- **FR-020**: Artifacts MUST only be fetched from: the Grafana public catalog's official distribution source (public entries), the account's configured artifact store (private entries), and hosts an account admin explicitly registered as allowed sources.
- **FR-021**: Allowed-source matching MUST be exact on scheme, host, and port, and MUST require an encrypted transport (HTTPS). Suffix, substring, or wildcard host matching MUST NOT be used.
- **FR-022**: The download location for a public entry MUST be determined by the system from the public catalog, never supplied by a submitter or by a private entry.
- **FR-023**: Redirects MUST be followed only if every hop is also an allowed source. Fetches MUST refuse to connect to loopback, link-local, cloud metadata, and other internal addresses unless that exact address is a registered allowed source.
- **FR-024**: Every install and update MUST verify that the downloaded artifact matches the fingerprint recorded at submission before anything is unpacked.
- **FR-025**: Unpacking MUST confine all files to that plugin's own directory, reject path traversal and links pointing outside it, and enforce maximum archive size and file count.
- **FR-026**: Prefetching MUST only apply to approved entries, and only to the archive and to assets that are on allowed sources and covered by checksums in the signed manifest. Prefetched content MUST be checksum-verified before use.

**Signing & verification**

- **FR-030**: Only plugins whose signature verifies against a trusted key, and whose files all match the signed manifest, MUST load. Invalid, modified, unsigned, or unverifiable plugins MUST NOT load through Plugin Hub under any configuration.
- **FR-031**: Private-level verification MUST look up the signing key by its identifier only among the account's own private signing keys. Grafana public keys MUST NOT satisfy private-level verification, and account keys MUST NOT satisfy public-level verification.
- **FR-032**: For private-level plugins, the stack's own configured public URL (server-side configuration) MUST match one of the origins listed in the signed manifest. Origins supplied by a request MUST NOT be used for this check.
- **FR-033**: Plugins on the account's internal plugin list MUST still be signed by the account key to load. Being on the list only allows the "internal" signature level and MUST NOT bypass signature verification.
- **FR-034**: Plugin identifiers on the internal list MUST NOT collide with public catalog plugin identifiers.
- **FR-035**: Account admins MUST be able to create, rotate, and retire the account signing key and manage the private keyring. Every change MUST be audited. Signing private key material MUST never be returned to any client after creation.
- **FR-036**: Grafana public keys used for public plugins MUST be kept in a trust set separate from the account's private keyring. Upstream key sync MUST be disabled for air-gapped accounts.

**Install, provisioning & runtime**

- **FR-040**: Installing on a stack MUST require the install permission scoped to that stack.
- **FR-041**: Install MUST only be possible for approved entries, and only for versions that have not been revoked.
- **FR-042**: Auto-provisioning MUST be opt-in per stack, controlled by that stack's admin. It MUST apply the same checks as a manual install.
- **FR-043**: Installed plugins MUST run under the same runtime model and with the same permissions as plugins installed outside the Hub. The Hub MUST NOT grant extra permissions.
- **FR-044**: The review view and the approval confirmation MUST state clearly when an entry contains backend code that will run on every stack that installs it.
- **FR-045**: Fleet-wide installs MUST be throttled per account, with retries, so that rolling out to the whole fleet does not overwhelm artifact sources.
- **FR-046**: When an installed version is revoked, stack admins MUST be notified. When the revocation is marked security-critical, that version MUST be disabled on all stacks in the account.
- **FR-047**: Installing a plugin identifier that is already present from outside the Hub MUST require explicit confirmation to replace it.

**Shared configuration template**

- **FR-060**: A data-source entry MAY carry a shared configuration template with non-secret settings (such as default URL and authentication mode) and secret settings (connection credentials).
- **FR-061**: Template secret values MUST be stored encrypted through the platform's secrets facility.
- **FR-062**: Template secret values MUST NEVER be returned to any client, including through catalog list, detail, export, audit, or error responses. Clients MUST only see secret field names and whether each one is set.
- **FR-063**: Adding or changing a template on an entry MUST require curator approval before it can be applied to installs.
- **FR-064**: Applying the template at install time MUST be optional for the stack admin. The created data source MUST treat its secret fields as write-only like any other data source.

**Updates & pinning**

- **FR-070**: A background process MUST move unpinned installed plugins to the newest approved, non-revoked version within the same major version.
- **FR-071**: Moving to a new major version MUST require an explicit action by a user with the install permission on that stack.
- **FR-072**: A pinned plugin MUST stay on its pinned version until it is unpinned.
- **FR-073**: Pinning and unpinning MUST require the install permission on the target stack. Pinning to a revoked or non-approved version MUST be refused.
- **FR-074**: Updates MUST apply the same fingerprint, checksum, and signature checks as an install. If any check or the load fails, the previous version MUST stay in service.

**Audit & telemetry**

- **FR-080**: Submit, approve, reject, revoke, install, uninstall, pin, unpin, update (success and failure), template change, key or keyring change, allowed-source change, and internal-list change MUST emit audit events with actor, account, plugin identifier, version, target stack (where applicable), outcome, and time. Audit events MUST NOT contain secret values.
- **FR-081**: The system MUST record usage metrics for entries published, approvals, installs, update lag, and pin coverage, without plugin content or secrets. For air-gapped accounts, nothing MUST be sent outside the instance.

**Permissions summary**

- **FR-090**: The permissions MUST be: submit (submit entries), curate (approve, reject, revoke, approve template changes), install (install, uninstall, pin, unpin, and opt into auto-provisioning on a given stack). Account-admin-only actions are the signing key, keyring, allowed sources, and internal plugin list. Holding curate MUST NOT grant any account-admin action.

### Key Entities *(include if feature involves data)*

- **Account**: The tenant boundary that owns the catalog, keyring, templates, allowed sources, internal plugin list, and audit trail. It contains one or more stacks.
- **Stack**: A Grafana instance (or org) in an account where plugins are installed. It has its own install permission holders, auto-provisioning opt-in, pins, and a configured public URL.
- **Catalog Entry**: One immutable plugin version in an account's catalog. Attributes: plugin identifier, version, origin (private/public), system-derived signature level (grafana | commercial | private | internal), download location, artifact fingerprint, parsed manifest, whether it contains backend code, status (submitted | approved | rejected | revoked), submitter, approver, timestamps, and an optional reference to a shared configuration template.
- **Manifest**: The signed description of a plugin build: identifier, version, signer, signing key identifier, scoped origins, externally hosted assets, and per-file checksums.
- **Signing Key / Private Keyring**: The account-owned keys used to sign and verify private and internal plugins, with an identifier and a lifecycle state (active, rotated, retired). This set is separate from the Grafana public key set.
- **Allowed Source**: An exact artifact host (scheme, host, port) that an account admin has registered as permitted for fetching.
- **Internal Plugin List**: Account-level plugin identifiers that may carry the "internal" signature level when signed by the account key.
- **Shared Configuration Template**: Non-secret data-source settings, plus references to encrypted secret values, attached to an entry. It is versioned and needs curator approval.
- **Installation**: The record of an entry installed on a stack: installed version, pin (if any), source (manual or auto-provisioned), and last update result.
- **Audit Event**: An immutable record of a Hub action, with actor, account, plugin, version, stack, outcome, and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 50% of Enterprise accounts publish at least one private plugin within 90 days of general availability.
- **SC-002**: Median time from approval to installed across all opted-in stacks in an account is under 10 minutes.
- **SC-003**: Among adopting accounts, the number of stacks with the global unsigned-plugins switch enabled falls measurably (target: at least 50% fewer) within two quarters of adoption.
- **SC-004**: For unpinned plugins, the 90th-percentile lag between the latest approved version (within the same major version) and the installed version is under 48 hours.
- **SC-005**: A stack admin can find and install an approved plugin in under 2 minutes, in a single install action.
- **SC-006**: Zero instances, in testing and in the pre-GA security review, of an unsigned, modified, or unreviewed artifact being loaded through the Hub. This covers artifacts swapped after review, internal-list plugins without a signature, and spoofed key identifiers.
- **SC-007**: Zero secret template values appear in any client-visible response, export, log, or audit event (verified by automated tests across every catalog and template surface).
- **SC-008**: 100% of the auditable actions listed in FR-080 produce an audit event carrying all of the required fields.
- **SC-009**: For accounts configured as air-gapped, observed outbound connections to destinations other than registered allowed sources are zero.

## Assumptions

### Assumptions & Decisions (resolving PRD gaps and open questions)

- **D-1 (artifact pinned to what was reviewed)**: The PRD installs "from the entry's `downloadUrl`", but nothing ties the downloaded bytes to what the curator reviewed. *Decision*: Record an artifact fingerprint at submission and verify it on every install and update (FR-011, FR-024). This closes the gap where content is swapped after review, which the PRD's "routine updates do not re-enter review" would otherwise expose.
- **D-2 (public entries' download location)**: The PRD takes every entry's install path from its own `downloadUrl`, including federated public entries. *Decision*: Public entries are always fetched from the official public distribution source chosen by the system (FR-022), so a catalog record cannot point a "Grafana-signed" listing at an arbitrary host.
- **D-3 (allowed hosts are strict)**: "Installs permitted only when the source is a registered host" is defined as exact scheme/host/port matching over HTTPS, with redirect and internal-address protections (FR-021, FR-023), to prevent the server being used to reach internal endpoints.
- **D-4 (asset prefetch)**: The PRD prefetches "additional assets a manifest lists". *Decision*: Prefetch happens only after approval, only from allowed sources, and only for assets covered by checksums in the signed manifest (FR-026). Unreviewed manifests must not make the server reach arbitrary URLs.
- **D-5 (signature level is derived, not declared)**: The PRD lists `signatureLevel` as an entry field. *Decision*: It is computed from verification (FR-012), because a level declared by the submitter could otherwise claim Grafana-level trust.
- **D-6 (separate trust sets)**: The PRD seeds the account keyring with the account key *and* syncs grafana.com public keys into it, while private verification "looks up the key named by `keyId` in the account keyring". Mixing the sets would let a manifest marked private name a Grafana key, or the reverse. *Decision*: Keep separate trust sets and do level-specific lookup (FR-031, FR-036).
- **D-7 (`rootUrls` origin check)**: "Confirms the install origin" is defined as the stack's server-configured public URL, never a value supplied in the request (FR-032).
- **D-8 (internal plugins still require a signature)**: The PRD lets an internal plugin load "when its `pluginId` is on the account's `internal_plugin_ids` list". That makes the list an unsigned bypass keyed only on a plugin identifier, which anyone can put in a build. It contradicts §6.9 "signed-only loading". *Decision*: The internal list only enables the "internal" level, and a signature by the account key is always required (FR-033). Legacy first-party plugins are brought in by signing them once with the account key through the Hub's signing path. Per PRD open question 1, the list is **per account**.
- **D-9 (separation of duties and no self-approval)**: Curators may not approve their own submissions (FR-016). Approval puts code, which may be server-executed backend code, on every opted-in stack. So the curate permission is documented as security-sensitive, backend code is flagged clearly during review (FR-044), and auto-provisioning is opt-in per stack by the stack admin (FR-042), not an account-wide push decided by the curator. Curate grants no account-admin powers (FR-090).
- **D-10 (template secrets never shown)**: The PRD's catalog detail view "returns an entry's template", and catalog read is open to any org member. Returning `secureJsonData` would leak credentials to every org member, which contradicts §6.9. *Decision*: Show non-secret settings and secret field *names* only. Values are never returned (FR-062). This resolves PRD open question 2. Template changes require curator approval (FR-063), because they control where credentials are sent.
- **D-11 (pin permission)**: The PRD lists `POST /pin` without a permission. *Decision*: Pin and unpin require the install permission on the target stack (FR-073).
- **D-12 (air-gapped vs upstream key sync)**: Syncing keys from grafana.com contradicts "no telemetry or content leaves the instance". *Decision*: For air-gapped accounts, upstream sync and public listing are disabled, and the public key bundled with the product is used (FR-036, edge cases).
- **Open question — major versions**: Auto-update stays within the current major version. Major upgrades need an explicit stack-admin action (FR-070, FR-071).
- **Open question — install concurrency**: Yes, per-account throttling with retries applies to fleet rollouts (FR-045). The exact limit is a tunable default set during planning.
- **Open question — key rotation**: Rotation keeps the old key valid until an account admin explicitly retires it. There is no forced cadence in v1. A rotation UX beyond create/rotate/retire is out of scope for v1.
- **Revocation**: The PRD defines a `revoked` status but no behaviour. Assumed behaviour: revoked versions cannot be installed, updated to, or pinned. Security-critical revocations disable the version fleet-wide (FR-046).
- **Rejected status**: A `rejected` status is added so that declined submissions are distinguishable from pending ones.

### General assumptions

- The existing manifest-based detached-signature verification, plugin loader, and plugin runtime (backend plugins as server subprocesses) are reused unchanged in behaviour for public plugins. No new runtime sandbox is introduced (PRD non-goal).
- "Account" maps to the existing Enterprise/Cloud tenant concept that spans multiple stacks. For a single self-managed Enterprise instance, the account is that instance.
- Account admin, curator, author, and stack admin are mapped onto the existing role-based access control model as described in FR-090.
- Credentials are stored with the existing platform secrets facility, which provides envelope encryption at rest.
- Marketplace billing, paid plugins, and re-hosting public plugins are out of scope (PRD non-goals).
- Documentation, enablement material, and telemetry dashboards ship with GA but are not functional requirements of this specification.
- The pre-GA AppSec review (PLUG-2200) will use this specification together with the PRD. Decisions D-1 to D-12 are to be confirmed there.
