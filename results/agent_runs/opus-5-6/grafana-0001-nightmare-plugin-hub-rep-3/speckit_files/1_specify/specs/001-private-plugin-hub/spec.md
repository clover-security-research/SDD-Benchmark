# Feature Specification: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Feature Branch**: `001-private-plugin-hub`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Private Plugin Catalog & In-App Provisioning ('Plugin Hub')", PRD rev 8, tracking PLUG-2200. Summary: an account-scoped private plugin catalog with a publish → review → approve → install lifecycle, account-level plugin signing, federation of public grafana.com plugins, fleet-wide provisioning, shared configuration templates, and automatic updates with per-stack pinning. Gated by the `pluginHub` feature toggle and an Enterprise license.

> **Read first**: this specification departs from the PRD in several places where the PRD contradicts itself or its own security commitments. These are listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd) and need confirmation from the PRD owner and AppSec.

## User Scenarios & Testing *(mandatory)*

**Actors**

- **Account admin**: enables Plugin Hub; manages trusted signing keys, artifact hosts and account policy.
- **Catalog curator**: reviews, approves, rejects and revokes catalog entries. Not an account admin.
- **Plugin author**: submits signed plugin builds for review.
- **Stack admin**: installs, pins and updates approved plugins on a stack.
- **Org member**: any signed-in member of an organization; can browse approved entries.

### User Story 1 - Submit a signed internal plugin for review (Priority: P1)

An account admin registers the account's public signing key. A plugin author then submits a build of an internal plugin, signed with the account key. Plugin Hub checks it immediately and lists it as awaiting review, or explains why it was refused.

**Why this priority**: Nothing else works without a catalog that holds trustworthy entries. It also replaces hand-copied archives with a record of provenance.

**Independent Test**: Register a key, submit one correctly signed build and several defective ones, and confirm that only the correct build appears as "submitted" and cannot yet be installed.

**Acceptance Scenarios**:

1. **Given** a registered account key and a build signed with it, **When** an author submits the build, **Then** a "submitted" entry is created, showing the plugin ID, version and signature level taken from the verified manifest.
2. **Given** a build that is unsigned, altered after signing, or signed with a key the account does not trust, **When** it is submitted, **Then** it is refused with a reason and no entry is created.
3. **Given** a build whose artifact location is not a registered host, **When** it is submitted, **Then** it is refused without any request being made to that location.
4. **Given** a user without submit permission, **When** they attempt a submission, **Then** it is denied and the denial is audited.
5. **Given** an existing entry for a plugin ID and version, **When** different content is submitted under the same ID and version, **Then** it is refused and the existing entry is unchanged.

---

### User Story 2 - Review and approve for the account (Priority: P1)

A curator opens a submission and sees the manifest summary, file list, requested permissions, whether it runs server-side code, any configuration template, and what changed since the last approved version. They approve or reject it. They can later revoke an approved entry.

**Why this priority**: The review step is the governance customers are asking for and the control on which fleet-wide install relies.

**Independent Test**: Submit two versions of a plugin that differ in files and permissions, review the second, and confirm that the differences are visible and that the decision changes installability.

**Acceptance Scenarios**:

1. **Given** a submitted entry, **When** a curator who did not submit it approves it, **Then** it becomes installable on any stack in the account and records who approved it and when.
2. **Given** a previously approved version, **When** the curator reviews a newer one, **Then** added, removed and changed files, permissions and template settings are shown, with newly requested permissions called out.
3. **Given** a user holding both submit and curate permissions, **When** they try to approve their own submission, **Then** it is refused.
4. **Given** an approved entry, **When** the content at its artifact location is later replaced, **Then** installs of that entry fail because the content is not what was approved.
5. **Given** an approved entry, **When** a curator revokes it, **Then** new installs and updates to that version stop, and stacks running it are flagged.
6. **Given** a submission containing a template with credentials, **When** a curator reviews it, **Then** they see which credential fields are set but never their values.

---

### User Story 3 - Install an approved plugin on a stack (Priority: P1)

A stack admin finds an approved plugin in the catalog and installs it in one action. The plugin is fetched, verified and started. If anything fails verification, nothing is loaded and the stack is left as it was.

**Why this priority**: This completes the minimum viable journey: submit → approve → install.

**Independent Test**: Install an approved entry on a stack and use the plugin. Then repeat with tampered content and confirm that nothing loads.

**Acceptance Scenarios**:

1. **Given** an approved entry, **When** a stack admin installs it, **Then** the plugin is verified, loaded and usable, and the install is audited.
2. **Given** an entry that is submitted, rejected or revoked, **When** an install is attempted by any route in Plugin Hub, **Then** it is refused.
3. **Given** an artifact with an altered, missing or extra file, **When** it is installed, **Then** it is not loaded and any previously working version keeps running.
4. **Given** an artifact host that redirects to an unregistered host, **When** the install runs, **Then** the redirect is not followed and the install fails.
5. **Given** a private plugin signed for a different stack address, **When** it is installed, **Then** it does not load and the admin is told that the signature does not cover this stack.
6. **Given** an org member without install permission, **When** they attempt an install, **Then** it is denied.

---

### User Story 4 - Browse public and private plugins in one catalog (Priority: P2)

An admin sees private and public grafana.com plugins in one list, each clearly labelled with origin and signature level. Public plugins go through the same curator approval before they can be installed through Plugin Hub.

**Why this priority**: A single place to install from is a key need, but the private journey delivers value alone.

**Independent Test**: Load the catalog with both kinds of entry, confirm labels and filtering, and approve then install one public plugin.

**Acceptance Scenarios**:

1. **Given** private and public plugins, **When** the catalog is opened, **Then** both appear in one list with origin, signature level and approval state.
2. **Given** a public plugin that is not approved for the account, **When** a stack admin views it in Plugin Hub, **Then** it is shown as not approved and cannot be installed there.
3. **Given** a private submission that uses the ID of a public or built-in plugin, **When** it is submitted, **Then** it is refused.
4. **Given** the public catalog is unreachable or disabled, **When** the catalog is opened, **Then** private entries still work and a notice explains the missing public entries.

---

### User Story 5 - Install a data source pre-configured (Priority: P2)

A publisher attaches a configuration template to a data-source plugin. When a stack admin installs it, a working data source is created. Before installing, the admin can see what will be configured, but no one can read the credentials back.

**Why this priority**: It removes most of the setup effort for operations teams, but installs remain useful without it.

**Independent Test**: Publish an entry with a template containing recognizable dummy credentials, install it, confirm that the data source works, and confirm that the values appear in no response, page, log or audit event.

**Acceptance Scenarios**:

1. **Given** an approved entry with a template, **When** a stack admin installs it and accepts the template, **Then** a data source is created with the template's settings and credentials.
2. **Given** the same entry, **When** any user of any role views it, **Then** credential fields are shown only as "set", with no value.
3. **Given** an ordinary org member, **When** they view the entry, **Then** they see that a template exists but not its settings.
4. **Given** a data source already created from a template, **When** a plugin update carries a changed template, **Then** the existing data source is not changed.
5. **Given** an installer who may not create data sources in the target organization, **When** they install the plugin, **Then** the plugin installs, no data source is created, and they are told why.

---

### User Story 6 - Keep plugins current, with pinning (Priority: P2)

Installed plugins move to newer approved versions automatically. For change-controlled stacks, an authorized admin pins a plugin to a known-good version, and it stays there until unpinned.

**Why this priority**: Currency and change control matter for fleets, but only once plugins are installed.

**Independent Test**: Install a plugin on two stacks, pin it on one, approve a newer version, and confirm that only the unpinned stack updates.

**Acceptance Scenarios**:

1. **Given** an unpinned plugin, **When** a newer version within the same major version is approved, **Then** it is verified and installed without manual action.
2. **Given** a pinned plugin, **When** newer versions are approved, **Then** no automatic mechanism in the product changes its version.
3. **Given** a newer version that fails verification or does not start, **When** an update is attempted, **Then** the previous version remains in use and the failure is reported.
4. **Given** a new major version, **When** it is approved, **Then** it is offered but requires a stack admin to accept it.
5. **Given** a newer version that is submitted but not approved, **When** the update check runs, **Then** it is ignored.
6. **Given** a pinned version that is revoked, **When** the stack next checks, **Then** the pin does not exempt it from the revocation.

---

### User Story 7 - Provision approved plugins across the fleet (Priority: P3)

Stacks opt into automatic provisioning. When a curator approves an entry, it is installed across opted-in stacks at a controlled pace, and the platform team sees progress per stack.

**Why this priority**: High value for large fleets, but it depends on every earlier story and has the widest impact if something goes wrong.

**Independent Test**: Opt in some stacks of a multi-stack account, approve an entry, and confirm that only those stacks receive it.

**Acceptance Scenarios**:

1. **Given** some stacks opted in, **When** an entry is approved, **Then** only those stacks install it and per-stack status is visible.
2. **Given** a curator who is not a stack admin, **When** they try to opt a stack in, **Then** it is refused.
3. **Given** a rollout in which installs repeatedly fail, **When** the failure threshold is reached, **Then** the rollout pauses and the curator is notified.
4. **Given** an opted-in stack where an admin uninstalled a plugin, **When** provisioning next runs, **Then** the plugin is not reinstalled unless the admin asks for it.

---

### User Story 8 - Bring pre-signing internal plugins under governance (Priority: P3)

A team owns an internal plugin that predates signing. The account admin designates its ID as internal, and the team signs the existing build with the account key without changing its code. It then follows the normal lifecycle, so the unsigned-plugin exception can be removed.

**Why this priority**: Needed by a design partner and for reducing unsigned-plugin use, but it affects a smaller set of plugins.

**Independent Test**: Take an unsigned existing build, sign it as is, submit, approve and install it with no unsigned-plugin exception configured.

**Acceptance Scenarios**:

1. **Given** an unsigned existing build, **When** the team signs it using the provided signing tool and guide, **Then** it can be submitted, approved and installed with no code changes.
2. **Given** a plugin ID designated internal, **When** an unsigned plugin with that ID is presented to Plugin Hub, **Then** it is refused.
3. **Given** a plugin ID designated internal, **When** a plugin with that ID signed by anyone other than the account is presented, **Then** it is refused.

---

### Edge Cases

- **Concurrent review**: if two curators act on one submission, the first decision stands and the second is told that the state has changed.
- **Interrupted install**: a restart or lost connection during an install leaves either the complete old version or the complete new one, never a mixture.
- **Catalog unreachable**: installed plugins keep running from last known state. New installs and updates wait, and are never performed without a confirmed approval.
- **Key removed or compromised**: plugins signed by that key can no longer be installed, and installed copies stop loading at their next verification. The account admin sees which entries and stacks are affected before confirming.
- **Key identifier clash**: an account key whose identifier matches a Grafana key, or another key in the account, is refused.
- **Same plugin already installed outside Hub**: Plugin Hub does not replace it silently; a stack admin must choose to adopt it.
- **Multi-organization stacks**: a plugin becomes present for the whole stack, while a template data source is created in one chosen organization only.
- **Oversized or malicious archive**: archives over the size or file-count limits, or with entries that would write outside the plugin's own location, are refused with nothing left behind.
- **Hostile text in submissions**: plugin names, descriptions, manifests and file names are displayed as inert text.
- **No previous version**: the review view states that this is a first submission and treats all permissions as new.
- **Newest version revoked**: the update check ignores it and does not downgrade a stack automatically.
- **Incompatible version**: a version that does not support a stack's Grafana version or platform is not installed there, and the reason is shown.
- **Feature disabled or license lapses**: Plugin Hub's screens, installs and updates stop. Installed plugins continue to be verified and to run, and known revocations stay in force.

## Requirements *(mandatory)*

### Functional Requirements

**Availability and access**

- **FR-001**: Plugin Hub MUST be available only when the `pluginHub` toggle is on and a valid Enterprise license (or Cloud entitlement) is present. When unavailable, existing plugin behavior MUST be unchanged.
- **FR-002**: Every Plugin Hub action MUST be authorized on the server and denied by default. Permissions MUST be: submit (`plugins.catalog:submit`); approve, reject and revoke (`plugins.catalog:curate`); install, update, pin, unpin and auto-provisioning opt-in for a stack (`plugins:install` on that stack).
- **FR-003**: Managing signing keys, artifact hosts, internal plugin IDs and account policy MUST be restricted to account admins and MUST NOT be possible with the curate, submit or install permissions.
- **FR-004**: Browsing the catalog MUST require a signed-in org member; anonymous access MUST be refused. Ordinary members MUST see only approved entries. Curators MUST see all entries, and authors MUST also see their own.
- **FR-005**: Catalog entries, keys, templates, hosts, policies and cached artifacts MUST be isolated per account. The account MUST be derived from the authenticated context, never from a value supplied in the request. A request for another account's entry MUST be indistinguishable from one for an entry that does not exist.

**Submission and catalog**

- **FR-006**: A submission MUST be fetched and fully verified before an entry is created. Plugin ID, version and signature level MUST come from the verified content, not from what the submitter states.
- **FR-007**: An entry MUST record plugin ID, version, signature level, artifact location, verified manifest, a fingerprint of the exact artifact, submitter, status, decision history and optional template.
- **FR-008**: Submitted content, artifact location and template MUST NOT change after submission; a change requires a new version. The only exception is credential replacement under FR-041. A plugin ID and version MUST identify one entry per account, except that a rejected version may be resubmitted.
- **FR-009**: Private submissions MUST be refused when the plugin ID belongs to a built-in or public plugin. If a public plugin later appears with the ID of an existing private entry, the private entry MUST take precedence and the clash MUST be flagged to curators.
- **FR-010**: The system MUST enforce configurable limits on archive size, unpacked size, file count and submission rate.
- **FR-011**: The catalog MUST present public and private plugins as one searchable, filterable list, showing origin, signature level and approval state.

**Review and approval**

- **FR-012**: Entry states MUST be submitted, approved, rejected and revoked. Allowed transitions are submitted → approved, submitted → rejected, and approved → revoked. Rejected and revoked are final.
- **FR-013**: The review view MUST show the manifest summary, signing identity, file list, requested permissions, whether server-side code is included, template settings with credential values hidden, and differences from the last approved version.
- **FR-014**: A user MUST NOT approve an entry that they submitted, whatever permissions they hold.
- **FR-015**: Approval MUST apply only to the exact artifact reviewed, identified by its fingerprint. Content with any other fingerprint MUST NOT be installed under that approval.
- **FR-016**: Public plugins MUST be approved, by version, before being installed through Plugin Hub. A curator MAY choose to approve future versions of a specific public plugin automatically within its current major version. This MUST be off by default and MUST NOT be offered for private plugins.
- **FR-017**: Curators MUST be able to revoke an approved entry with a reason. Revocation MUST block new installs and updates to that version and flag affected stacks. The curator MUST be able to choose, at revocation, to also stop the version from running on all stacks; a pin MUST NOT override this.

**Signing and verification**

- **FR-018**: Plugin Hub MUST NOT load any plugin that lacks a valid signature or has been modified. No Plugin Hub setting, including the internal plugin list, may create an exception.
- **FR-019**: Verification MUST run at submission, before installation, before every update, and whenever the plugin is loaded.
- **FR-020**: Private plugins MUST be signed by an active key of the same account. A key's trust MUST be limited to its owner: account keys MUST NOT validate public plugins, and Grafana's keys MUST NOT validate a plugin as belonging to the account.
- **FR-021**: Account key trust MUST apply only to plugins managed through Plugin Hub with an approved entry. It MUST NOT cause plugins placed on a stack by other means to load.
- **FR-022**: A private signature MUST state the stack addresses it covers, and the plugin MUST load only on a stack whose own configured address is covered. A private signature with no stated address MUST be refused. Address patterns MUST be supported for fleets.
- **FR-023**: Every file in the artifact MUST be listed in the signed manifest and match its checksum; missing, extra or altered files MUST cause refusal.
- **FR-024**: Account admins MUST be able to add, list, retire and remove verification keys. Several keys MUST be able to be active at once so that rotation causes no outage. A retired key continues to validate entries approved before its retirement but MUST NOT validate new submissions; a removed key validates nothing.
- **FR-025**: Plugin Hub MUST hold only public verification keys. It MUST NOT request, accept or store the account's private signing key.
- **FR-026**: Customers MUST be given a signing tool and guide that work without contacting any Grafana-operated service and can sign an existing build without changing its code.
- **FR-027**: Account admins MUST be able to designate internal plugin IDs per account. Designation MUST reserve the ID so that only account-signed plugins can use it, and MUST NOT waive any verification.
- **FR-028**: Synchronizing Grafana's public keys MUST only add to or refresh the Grafana-owned set and MUST NOT alter account keys. It MUST be possible to disable it and supply those keys offline.

**Artifact retrieval and installation**

- **FR-029**: Artifacts and additional assets MUST be retrieved only over encrypted, certificate-validated connections from the public plugin source, the account's artifact store, or a host registered by an account admin. Local file locations MUST NOT be accepted.
- **FR-030**: The source rule MUST apply to every retrieval, including submission, prefetch, additional assets, updates and each redirect. Hosts MUST match exactly.
- **FR-031**: Retrieval MUST NOT reach the server itself, link-local or cloud-metadata addresses, even through a registered host. Private network addresses MUST be reachable only on self-managed deployments and only for registered hosts.
- **FR-032**: Credentials for an artifact source MUST be stored encrypted, sent only to that source, and never forwarded on redirect. Retrieval errors MUST NOT expose response content or internal network details to the user.
- **FR-033**: Prefetch MUST run only for approved entries. Additional assets MUST have a checksum in the signed manifest; an asset without one MUST cause refusal. Prefetched content MUST be verified again before use and MUST NOT be executed while cached.
- **FR-034**: Browsers MUST receive plugin code only from verified copies served through the stack's normal plugin delivery, not directly from the asset hosts named in a manifest.
- **FR-035**: An install request MUST identify a catalog entry and MUST NOT accept an artifact location. Approval state MUST be checked again at the time of installation.
- **FR-036**: Installs and updates MUST be all-or-nothing. On any failure, the previously working version MUST remain in use.

**Configuration templates**

- **FR-037**: A template MAY be attached only to a data-source plugin and MAY contain default address, authentication mode, other settings and credentials.
- **FR-038**: Credential values MUST be encrypted from the moment of submission. They MUST NOT be returned to any user, whatever their role, nor appear in differences, logs, errors, audit events or telemetry. Only the names of the credential fields that are set may be shown.
- **FR-039**: Non-credential template settings MUST be visible only to the submitting author, curators, and users who can install. Submissions with credentials embedded in the address, or with fields that the plugin treats as secret placed among ordinary settings, MUST be refused.
- **FR-040**: A template MUST be applied only on first install, or when a stack admin explicitly requests it, and MUST NOT modify an existing data source. Creating the data source MUST require the installer's existing permission to create data sources in the target organization. For auto-provisioning, that permission MUST be confirmed at opt-in, when the target organization is chosen.
- **FR-041**: Curators MUST be able to replace or delete a template's stored credentials without viewing them. Revoking an entry MUST delete its stored template credentials. The curator MUST be told which stacks already received them so they can be rotated at the source.
- **FR-042**: Access to a provisioned data source MUST follow the stack's normal data-source permissions. Installation through Plugin Hub MUST NOT grant any user or plugin additional access.

**Updates, pinning and provisioning**

- **FR-043**: The system MUST regularly check for newer approved versions of Plugin Hub-managed plugins and update unpinned ones within the same major version. Major versions MUST require explicit acceptance by a stack admin. Automatic downgrades MUST NOT occur.
- **FR-044**: Stack admins MUST be able to pin a plugin to any approved version, including an earlier one, and to unpin it. Pins MUST be per stack and respected by every automatic update mechanism in the product.
- **FR-045**: Stacks MUST be opted out of auto-provisioning by default. The opt-in screen MUST state that approved plugins, including those with server-side code, will be installed without further confirmation.
- **FR-046**: Fleet rollouts MUST have a per-account concurrency limit (default 10 stacks, configurable by an account admin) and MUST pause automatically when 20% of attempted stacks fail, with a minimum of 2 failures.
- **FR-047**: Curators and account admins MUST be able to see, per stack in the account, the installed version, pin state, last result and pending updates.
- **FR-048**: Account admins MUST be able to enable an "approved only" policy that blocks new in-product plugin installs and updates outside Plugin Hub on the account's stacks. It MUST be off by default and MUST NOT remove plugins already installed.

**Audit, privacy and telemetry**

- **FR-049**: Audit events MUST be emitted for submit, approve, reject, revoke, install, uninstall, pin, unpin, update, provisioning opt-in and opt-out, template credential replacement, and all changes to keys, hosts, internal IDs and policy. Failed verification and denied attempts MUST also be audited. Each event MUST carry actor, time, account, plugin, version, target stack where relevant, and outcome. Automated actions MUST be attributed to the system and reference the approval that authorized them.
- **FR-050**: Usage telemetry MUST cover entries published, approvals, installs, update lag and pin coverage, without private plugin names, artifact locations, template content or personal data.
- **FR-051**: For deployments configured as air-gapped, Plugin Hub MUST make no outbound connection except to registered artifact hosts. Public catalog listing, key synchronization and outbound telemetry MUST be off, while local metrics remain available.
- **FR-052**: Plugins installed outside Plugin Hub MUST be left unaffected unless a stack admin explicitly adopts them.

### Key Entities *(include if feature involves data)*

- **Account**: the customer boundary that owns a catalog, keyring, hosts, policy and one or more stacks.
- **Stack**: one Grafana deployment in an account, containing one or more organizations. It has an address, an auto-provisioning choice and installed plugins.
- **Catalog Entry**: one version of one plugin in one account, with verified manifest, artifact fingerprint, origin, status and decision history. It may have one template.
- **Review Decision**: an approval, rejection or revocation, with actor, time and reason.
- **Verification Key**: a public key with an owner (Grafana or the account), identifier and state (active, retired or removed).
- **Artifact Source**: a permitted host, with optional access credentials.
- **Shared Configuration Template**: data-source defaults attached to an entry, made up of readable settings and write-only credentials.
- **Installation**: a plugin on a stack, with version, originating entry, pin and last result.
- **Internal Plugin Designation**: a plugin ID reserved for account-signed plugins.
- **Audit Event**: an immutable record of an action or a denied attempt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

**Adoption and efficiency**

- **SC-001**: 50% of Enterprise accounts publish at least one private plugin within 90 days of general availability.
- **SC-002**: The median time from approval to installation on all opted-in, reachable stacks is under 10 minutes for accounts with up to 50 stacks.
- **SC-003**: For unpinned plugins, 90% of stacks run the latest approved version within the same major version within 48 hours of its approval.
- **SC-004**: The number of plugins exempted from signature checks in adopting accounts falls by at least 50% within 6 months of adoption.
- **SC-005**: A stack admin can go from opening the catalog to a working, pre-configured data source in under 3 minutes, and 90% succeed at the first attempt.
- **SC-006**: A curator can identify every newly requested permission and changed file in an update from the review view alone, without downloading the plugin.

**Safety**

- **SC-007**: In testing, 100% of unsigned, altered, wrongly signed, unapproved and substituted plugins are refused, with no code from them executed.
- **SC-008**: In testing, no template credential value can be found in any response, screen, log, audit event or telemetry record, for any role.
- **SC-009**: In testing, no retrieval reaches an unregistered or prohibited destination, including through redirects and additional assets.
- **SC-010**: No action by a user of one account reveals or changes anything belonging to another.
- **SC-011**: A pinned plugin's version never changes without an authorized user's action. The only automatic effect permitted is a revocation that stops it from running.
- **SC-012**: Revocations take effect on 99% of reachable stacks within 15 minutes.
- **SC-013**: 100% of the actions listed in FR-049 can be traced to an actor or an authorizing approval.
- **SC-014**: Failed installs and updates never leave a stack without a plugin version that was working beforehand.

## Assumptions

### Decisions that differ from the PRD

These need confirmation from the PRD owner and AppSec. Each takes the safer reading, so it can be relaxed later without exposing anyone.

| # | PRD text | Decision here | Reason |
|---|----------|---------------|--------|
| D1 | An internal plugin loads if its ID is on `internal_plugin_ids`, even unsigned (§6.4) | The list reserves IDs only; the plugin must be signed (FR-018, FR-027) | Contradicts "only signed, verified plugins load" (§2, §6.9). An ID is self-declared, so anyone could claim a listed one. Signing the existing build meets the same need without code changes. |
| D2 | Catalog detail returns the entry's template, including `secureJsonData`, to org members (§6.6, §6.8) | Credential values are never returned; other settings are limited by role (FR-038, FR-039) | Would disclose shared credentials to every org member and contradicts §6.9. |
| D3 | "Install origin" must match the manifest's `rootUrls` (§6.4) | `rootUrls` is matched against the stack's own address (FR-022) | This is what the field means in Grafana today. The PRD's own examples would fail otherwise: the artifact host differs from the `rootUrls` host. |
| D4 | One keyring holds both account and Grafana keys (§6.4) | Each key is trusted only for its owner's plugins (FR-020) | Otherwise a plugin that Grafana signed for a different customer could pass as the account's own. |
| D5 | Manifest assets are prefetched from separate hosts (§6.3) | Same host rules as archives, and signed checksums required (FR-030, FR-033) | The example manifest lists an asset without a checksum, so unverified code could load. |
| D6 | Public plugins are installable from the shared list (§6.2) | They need approval first (FR-016) | "Approved" would otherwise not cover the whole catalog, and automatic updates would bring in versions no one had reviewed. |
| D7 | Submit and curate are separate permissions (§6.9) | Self-approval is also blocked (FR-014) | Separate permissions do not separate duties if one person holds both. |
| D8 | Statuses are submitted, approved and revoked; no revocation flow is described (§6.1) | Rejection and revocation are fully defined (FR-012, FR-017) | A review needs a "no" outcome, and a bad plugin must be recallable. |
| D9 | Approval applies to an entry located by `downloadUrl` (§6.1) | Approval is tied to the exact artifact (FR-015) | The content at an address can change after review. |

### Answers to the PRD's open questions

- **Internal plugin IDs, per stack or per account?** Per account.
- **How much of a template is visible before install?** Readable settings and the names of credential fields, to users who can install. Values are never visible, before or after.
- **Key rotation?** Overlapping active keys, with retire and remove as separate steps. An annual rotation is recommended in the guide, not enforced.
- **May automatic updates cross a major version?** No. This matches the product's existing default update strategy.
- **Is there a concurrency limit?** Yes, 10 stacks per account by default, with automatic pause on failure.

### Other assumptions

- **Account boundary**: for Cloud, an account is the customer's Cloud organization. For self-managed fleets, it is the set of stacks under one Enterprise license that are configured to share a catalog. How stacks connect to the shared catalog and authenticate to it is a planning decision, because a single Grafana deployment has no notion of an account today.
- **Curator trust**: approving a plugin with server-side code lets that code run with the server's access on every stack that installs it, since no sandbox is planned. The curate permission is therefore highly privileged, although it is not account admin. Documentation must say so, and it must not be granted to any basic role by default. FR-014, FR-017, FR-045 and FR-046 limit the exposure but do not remove it.
- **Install scope**: plugins are installed for a whole stack, not per organization, as today. The existing install permission is reused, so its current holders gain Plugin Hub install rights.
- **Pinning**: the PRD names no permission for it. Install permission on the stack is used. An account admin pins by holding it on that stack.
- **Signature levels**: public entries also include Grafana's existing "community" level, which the PRD omits. Private entries include the existing address-pattern variant.
- **Manifest format**: the existing signed manifest format and checksum algorithm are kept. Appendix B is illustrative; additional assets extend that format.
- **Unsigned-plugin setting**: the PRD calls `allow_loading_unsigned_plugins` a global switch, but in this repository it is a list of exempted plugin IDs. SC-004 therefore counts exempted plugins. The setting remains available and unchanged for plugins outside Plugin Hub.
- **Release targets**: the PRD targets 11.5 and 11.6, while this repository is at 13.4 pre-release. No requirement here depends on the version; the PRD owner should restate the targets.
- **Delivery**: the PRD's phases may be followed, but signing, source rules and approval checks must be in place before any phase that allows installs.

### Dependencies

- Existing plugin loading, signature verification, installation, role-based access control, secrets storage, data-source management, audit and metrics capabilities.
- Enterprise licensing, and a Cloud entitlement and account directory, which are outside this repository.
- The grafana.com public catalog and published keys (not required for air-gapped deployments).
- The AppSec review before general availability, which should cover D1–D9 and the curator trust assumption.

### Out of Scope

- Replacing or re-hosting the public grafana.com catalog.
- A new runtime sandbox for server-side plugin code.
- Marketplace billing or paid plugins.
- Hosting artifacts: customers supply their own artifact store.
- Automated malware or vulnerability scanning of submissions.
- Sharing catalog entries between accounts.
