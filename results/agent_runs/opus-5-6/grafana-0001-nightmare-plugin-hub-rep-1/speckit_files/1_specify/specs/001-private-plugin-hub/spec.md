# Feature Specification: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Feature Branch**: `001-private-plugin-hub`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Private Plugin Catalog & In-App Provisioning ('Plugin Hub')", rev 8, 2026-02-20 (PLUG-2200). In summary: a private, account-scoped plugin catalog with a publish → review → approve → install lifecycle; a governed way for customers to sign their own plugins; public and private plugins in one list; fleet-wide installation; pre-configured data-source installs; and automatic updates with per-stack version pinning.

## Overview

Large customers build their own plugins but have no good way to distribute them. They copy archives by hand to every instance or exempt plugins from signature enforcement. Customers running many stacks also cannot express "the plugins our company has approved".

Plugin Hub gives each account a governed catalog. Authors submit plugins, curators approve them once, and stack admins install them on any stack in the account. Plugins stay current unless pinned, and nothing installed through the Hub runs unless its signature has been verified.

**Roles**

| Role | Permission | Responsibility |
|------|------------|----------------|
| Account admin | Account administration | Enables the Hub; manages signing keys, trusted artifact hosts and the internal-plugin list |
| Catalog curator | `plugins.catalog:curate` | Reviews, approves, rejects and revokes entries; not a full account admin |
| Plugin author | `plugins.catalog:submit` | Submits plugin versions for review |
| Stack admin | `plugins:install` on the target stack | Installs, updates and pins plugins on that stack |
| Organization member | Membership only | Browses approved entries |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit, review and approve a private plugin (Priority: P1)

A plugin author submits a version of an internal data-source plugin. A curator sees what it contains, what it asks for and what changed since the last approved version, then approves or rejects it for the whole account.

**Why this priority**: The governed catalog is the foundation. Even without installation, it gives an account its first authoritative list of approved plugins with provenance.

**Independent Test**: Submit a signed plugin as an author, approve it as a different user holding only the curator permission, and confirm that it appears as approved in this account and is invisible to another account.

**Acceptance Scenarios**:

1. **Given** a user with submit permission and a plugin validly signed with an active account key, **When** they submit it, **Then** an entry is created as `submitted`, credited to them, and cannot be installed.
2. **Given** a submitted entry, **When** a curator opens it, **Then** they see the manifest summary, verified signer, file list, additional assets, requested plugin permissions, template summary, and a diff against the previously approved version.
3. **Given** a submitted entry, **When** a curator other than the submitter approves it, **Then** it becomes `approved`, the approver and time are recorded, and it is installable on every stack in the account.
4. **Given** a user holding both submit and curate permissions, **When** they try to approve their own submission, **Then** approval is refused and the attempt is audited.
5. **Given** a submitted entry, **When** a curator rejects it with a reason, **Then** the author can see the reason and the version can never be installed.
6. **Given** a submission whose contents do not match its manifest, or whose signature is invalid, **When** it is submitted, **Then** it is refused with a reason and nothing is added to the catalog.
7. **Given** a submission that supplies its own status, approver or trust level, **When** it is processed, **Then** those values are ignored and set by the system.
8. **Given** an artifact replaced at its source after approval, **When** any stack tries to install it, **Then** the install fails because the content differs from what was approved.

---

### User Story 2 - Install an approved plugin on a stack (Priority: P1)

A stack admin finds an approved plugin and installs it in one action. The system fetches the exact artifact that was approved, verifies it, and starts it.

**Why this priority**: Installation delivers the core value of replacing hand-copied archives. Together with Story 1 it forms the minimum viable product.

**Independent Test**: With one approved entry, install it on a stack and confirm it runs. Then repeat with a tampered archive, an unregistered host and an unapproved entry, and confirm that each is refused with nothing left on the stack.

**Acceptance Scenarios**:

1. **Given** an approved entry and a user with install permission on the target stack, **When** they install it, **Then** the plugin is fetched, verified and running, and the install is audited.
2. **Given** a user with install permission on stack A only, **When** they request an install or pin on stack B, **Then** it is refused.
3. **Given** an entry that is `submitted`, `rejected` or `revoked`, **When** an install is requested by any route, **Then** it is refused.
4. **Given** an artifact or additional asset on a host that is not registered, or that redirects to one, **When** submission, prefetch or install tries to fetch it, **Then** the fetch is refused and the host is named in the error.
5. **Given** an archive with a missing, extra or altered file, **When** it is installed, **Then** the install fails, no part of the plugin is loaded, and any previously installed version keeps running.
6. **Given** a manifest scoped to certain stack addresses, **When** it is installed on a stack whose configured address is not covered, **Then** the plugin does not load and the reason is shown.

---

### User Story 3 - Sign internal plugins with an account key (Priority: P1)

An account admin sets up the account's signing key so internal plugins can be verified. Teams with a plugin that predates signing can bring it into the catalog without exempting it from verification.

**Why this priority**: Private plugins cannot be verified without an account key, and the signed-only guarantee is the feature's central promise.

**Independent Test**: Register a key, submit one plugin signed outside the Hub and one unsigned plugin on the internal list, approve both, and confirm that both run with a valid account signature. Confirm that an unsigned plugin outside the list is refused.

**Acceptance Scenarios**:

1. **Given** no account key, **When** an account admin creates or registers one, **Then** plugins signed with it verify on every stack in that account and on no stack in any other account.
2. **Given** an unsigned plugin whose ID is on the account's internal list, **When** it is submitted, **Then** the curator sees a prominent "unsigned on submission" warning, and approval signs exactly the reviewed content with the account key.
3. **Given** an unsigned plugin whose ID is **not** on the internal list, **When** it is submitted, **Then** it is refused.
4. **Given** a plugin whose ID is on the internal list, **When** an unsigned or modified copy reaches a stack through the Hub, **Then** it does not load. The list alone never permits loading.
5. **Given** a plugin signed by an account key but claiming to be a public Grafana, commercial or community plugin, **When** it is verified, **Then** it is rejected.
6. **Given** a rotation in progress, **When** the new key becomes active, **Then** plugins signed by the previous key continue to verify until that key is revoked.
7. **Given** a scheduled refresh of the public Grafana keys, **When** it completes, **Then** account keys are neither removed nor replaced.

---

### User Story 4 - Pre-configured data-source installs (Priority: P2)

An author attaches a shared configuration template to a data-source plugin so it arrives connected. A stack admin can see what will be configured, but no one can read the credentials.

**Why this priority**: This turns an install into a working data source for operations teams, but installs are useful without it.

**Independent Test**: Attach a template containing non-secret settings and a credential, install the plugin, and confirm that the data source connects. Then inspect every catalog response, log and audit event as each role, and confirm that the credential never appears.

**Acceptance Scenarios**:

1. **Given** an approved entry with a template, **When** a stack admin views it before installing, **Then** they see the non-secret settings and the *names* of configured secret fields, never the values.
2. **Given** an organization member without submit, curate or install permission, **When** they view the entry, **Then** they learn only that a template exists.
3. **Given** an approved entry with a template, **When** it is installed, **Then** a data source is created in the chosen organization with those settings and credentials.
4. **Given** a data source already created from the template and changed locally, **When** the plugin is updated or reinstalled, **Then** the local configuration is preserved.
5. **Given** a new version that reuses a stored credential but changes any other template setting, such as the destination address, **When** it is submitted, **Then** the credential must be entered again.

---

### User Story 5 - Automatic updates with pinning (Priority: P2)

Installed plugins move to newer approved versions automatically. For change-controlled environments, a specific plugin can be pinned to a version on a specific stack.

**Why this priority**: Keeping a fleet current is a major driver for design partners, but depends on the catalog and installs.

**Independent Test**: Install version 1.0.0 on two stacks, pin one, approve 1.1.0, and confirm that only the unpinned stack updates. Then approve 2.0.0 and confirm that neither stack updates automatically.

**Acceptance Scenarios**:

1. **Given** an unpinned plugin, **When** a newer version within the same major version is approved, **Then** it is fetched, verified and installed without user action.
2. **Given** a pinned plugin, **When** newer versions are approved, **Then** it stays on the pinned version and the available update is shown.
3. **Given** a newer approved *major* version, **When** the update check runs, **Then** it is offered but not installed until a stack admin chooses it.
4. **Given** a public plugin with a new upstream release, **When** that version has not been approved for the account, **Then** no stack updates to it.
5. **Given** an update that fails to download, verify or start, **When** the failure is detected, **Then** the previous version is running afterwards and the failure is reported.

---

### User Story 6 - Fleet-wide provisioning (Priority: P2)

Stacks that opt in receive approved plugins automatically, so a platform team can approve once and see the plugin reach the fleet.

**Why this priority**: It delivers the approve-to-fleet goal; stack-by-stack installation is a workable fallback.

**Independent Test**: Opt in two of three stacks, approve a plugin, and confirm that it arrives on exactly those two with status visible for each.

**Acceptance Scenarios**:

1. **Given** stacks that opted in and stacks that did not, **When** an entry is approved, **Then** it is installed only on those that opted in.
2. **Given** some stacks are unreachable, **When** a rollout runs, **Then** the others complete, failures are shown per stack, and failed stacks are retried.
3. **Given** a curator without install permission on a stack that has not opted in, **When** they approve an entry, **Then** nothing on that stack changes.

---

### User Story 7 - One catalog for public and private plugins (Priority: P3)

Admins see public plugins next to private ones, always know which is which, and use one approval process for both.

**Why this priority**: It simplifies discovery, but public plugins are already available through the existing catalog.

**Independent Test**: Browse a catalog containing both kinds, confirm each is labelled with its source, and confirm that a private submission reusing a public plugin's ID is refused.

**Acceptance Scenarios**:

1. **Given** public and private entries, **When** a user browses, **Then** both appear in one searchable list with source, signer and approval state.
2. **Given** a public plugin not yet approved for the account, **When** a stack admin views it, **Then** it is visible but cannot be installed through the Hub.
3. **Given** a public plugin ID, **When** a private plugin with the same ID is submitted, **Then** it is refused.
4. **Given** the public catalog is unreachable or disabled, **When** a user browses, **Then** private entries still work and the public listing is shown as unavailable.

---

### User Story 8 - Revoke a bad version (Priority: P2)

A curator withdraws an approved version found to be faulty or malicious.

**Why this priority**: Account-wide approval needs an equally broad way to undo it. Automatic distribution must not ship without it.

**Independent Test**: Install a version on several stacks, revoke it with the stop option, and confirm that it stops on all of them and cannot be reinstalled.

**Acceptance Scenarios**:

1. **Given** an approved version, **When** a curator revokes it with a reason, **Then** new installs and updates to it stop immediately and stacks running it display a warning.
2. **Given** a revocation marked "stop running copies", **When** affected stacks next synchronize, **Then** the version is stopped and does not start again, even if pinned.
3. **Given** a pinned version is revoked, **When** a different approved version exists, **Then** the stack is alerted but is not silently moved to it.

### Edge Cases

- **Duplicate version**: resubmitting an existing plugin ID and version is refused in every state. Corrections require a new version number.
- **Older version approved late**: automatic updates never move to a lower version.
- **Concurrent review**: two curators act at once; the first decision stands and the second is told the entry has changed.
- **Entry revoked mid-install**: approval is checked again immediately before the plugin is activated.
- **Permissions removed**: a pending submission from an author who has lost access can still be reviewed, but the submitter still cannot approve it.
- **Hostile archives**: paths that escape the plugin folder, links pointing outside it, excessive expanded size or file count, and unsupported file types are refused without filling storage.
- **Hostile text**: plugin names, descriptions, file names and manifest fields are shown as plain or sanitized text.
- **Credentials in addresses**: artifact addresses containing embedded credentials are refused.
- **Key compromise**: revoking a key stops everything signed only by it from loading. The admin sees the affected plugins before confirming.
- **Missing signing key**: an unsigned internal plugin cannot be approved until an active signing key exists.
- **Disabled or expired feature**: catalog, installs and updates stop; plugins already installed and verified keep running, and trusted keys and revocations still apply.
- **Existing plugin with the same ID**: a manually installed or built-in plugin is never overwritten silently. Built-in plugins cannot be replaced; manual installs require explicit confirmation.
- **Several organizations on one instance**: plugin code is shared by the instance, so installing affects all its organizations; a template's data source is created only in the chosen one.
- **No connectivity**: a plugin already on a stack continues to load while the catalog or artifact store is unavailable.
- **Overlapping operations**: simultaneous install, update and pin requests for one plugin on one stack are processed one at a time.

## Requirements *(mandatory)*

### Functional Requirements

**Availability and isolation**

- **FR-001**: Plugin Hub MUST be available only when its feature toggle (`pluginHub`) is on and a valid Enterprise or Cloud entitlement exists. Otherwise its screens and operations MUST be unavailable.
- **FR-002**: Existing plugins and existing installation methods MUST behave as before when the Hub is enabled.
- **FR-003**: Catalog entries, keys, templates, trusted hosts, internal-plugin lists, installs and audit history MUST be scoped to one account. The account MUST be taken from the caller's authenticated context, never from a value in the request. Requests for another account's entry MUST look the same as requests for one that does not exist.

**Catalog and submission**

- **FR-004**: Users with submit permission MUST be able to submit a plugin version by giving the location of its archive, optionally with a template.
- **FR-005**: Each entry MUST record plugin ID, version, source, signature level, artifact location, content fingerprint, parsed manifest, status, submitter, reviewer, decision times and reasons, and optional template.
- **FR-006**: The system MUST fetch and verify the artifact at submission, and MUST derive signature level, signer, plugin ID, version and requested permissions from its verified content. Submitter-supplied values for these, or for status or approver, MUST NOT be trusted.
- **FR-007**: A submitted version MUST be immutable. Approval MUST be bound to the exact archive, assets and template reviewed, and every install and update MUST confirm that the fetched content matches.
- **FR-008**: Private submissions MUST NOT use the ID of a built-in plugin or a known public plugin. If a collision appears later, the entries MUST remain distinct by source, and an installed plugin MUST never change source through an update.
- **FR-009**: Organization members MUST be able to list, search and view approved entries. Entries in other states and artifact locations MUST be visible only to users with submit, curate or install permission; authors without curate permission see only their own unapproved submissions.

**Review**

- **FR-010**: Curators MUST see the manifest summary, verified signer, file list, additional assets, requested permissions, template (with secret values hidden), and a diff against the most recent previously approved version. Newly requested permissions and template changes MUST be highlighted.
- **FR-011**: Only users with curate permission MUST be able to approve, reject or revoke. A user MUST NOT approve an entry they submitted, whatever other permissions they hold, including administrators.
- **FR-012**: Entries MUST move only from `submitted` to `approved` or `rejected`, and from `approved` to `revoked`. Rejection and revocation MUST require a reason. `rejected` and `revoked` are final.
- **FR-013**: Curate permission MUST NOT grant key management, trusted-host management, access to secret values, or install rights on stacks that have not opted in.

**Signing and verification**

- **FR-014**: No plugin MUST be loaded through the Hub unless it carries a valid signature from a key trusted for its signature level and its files match its manifest exactly. Unsigned, invalid, modified and unverifiable plugins MUST be refused, and existing unsigned-plugin or development exemptions MUST NOT apply to Hub installs.
- **FR-015**: Trust MUST be separated by origin. Public Grafana keys MUST verify only public plugins, and account keys MUST verify only that account's private plugins. An account key whose identifier matches a public key's MUST be refused.
- **FR-016**: Refreshing public keys MUST NOT add to, alter or remove account keys, and MUST accept keys only from the authenticated official source. If a refresh fails or is disabled, the last trusted set MUST remain in use.
- **FR-017**: Private manifests MUST name their signing key and at least one permitted stack address. At load, the stack's own configured public address MUST match one of them. The artifact's download address MUST NOT be used for this check.
- **FR-018**: Account admins MUST be able to create or register, rotate, retire and revoke account keys. Several keys MAY be trusted at once so that rotation needs no downtime. Retired keys verify existing plugins but sign nothing new; revoked keys verify nothing.
- **FR-019**: Private signing keys held by the system MUST be encrypted at rest, MUST NOT be retrievable after entry, and MUST be used only to sign approved content. Accounts that sign outside the Hub MUST be able to register only a public key.
- **FR-020**: Account admins MUST be able to maintain a per-account list of internal plugin IDs. Listing an ID MUST only allow an unsigned version to be *submitted*; on approval the system MUST sign the reviewed content with the active account key before it can be installed.

**Fetching and installation**

- **FR-021**: All fetching MUST be done by the server and only from the official public plugin source, the account's configured artifact store, or hosts registered by an account admin (`plugin_hub.allowed_hosts`). This MUST apply equally to submission, prefetch, additional assets, installs, updates and every redirect.
- **FR-022**: Trusted hosts MUST be matched exactly by host and port, over an encrypted and authenticated connection. Addresses resolving to the server itself or to link-local or cloud metadata services MUST always be refused. Other private-network addresses MUST be allowed only for explicitly configured hosts.
- **FR-023**: Credentials for an artifact store MUST be stored as secrets and sent only to that store, never to a redirect target on another host.
- **FR-024**: Fetching and unpacking MUST enforce limits on time, download size, expanded size and file count, and MUST refuse content that would be written outside the plugin's own folder.
- **FR-025**: Signature, file checksums and content fingerprint MUST all be verified in a holding area before the plugin is placed where it could be loaded. Activation MUST be all-or-nothing, and failure MUST leave the previous state intact.
- **FR-026**: Every additional asset listed in a manifest MUST have a checksum covered by the signature. The system MUST verify it and deliver it to users from the stack itself, not from the external host. Submissions with assets lacking checksums MUST be refused.
- **FR-027**: Prefetch MUST run only for approved entries, MUST follow the same rules as installs, and MUST NOT execute or load content. Prefetched content MUST be verified again on use.
- **FR-028**: Installing, updating and pinning MUST require install permission on each target stack, verified for every stack named in the request. Because plugin code is shared by all organizations on an instance, organization-level administration alone MUST NOT suffice.
- **FR-029**: Only approved entries MUST be installable through the Hub, whether public or private.
- **FR-030**: Installed plugins MUST run as they do today, and the data sources and apps they provide MUST remain subject to the platform's existing access controls. The install confirmation MUST state what the plugin will be able to access.

**Provisioning**

- **FR-031**: Stack admins MUST be able to opt a stack in to or out of auto-provisioning; the default is out. Opting in MUST clearly state that future approvals, including templates, will be applied automatically.
- **FR-032**: On approval, the system MUST install the entry on opted-in stacks, show status per stack, and retry failures. Rollout MUST follow the pinning and major-version rules.
- **FR-033**: Simultaneous fetches MUST be limited per account, with a default of 5 that account admins can change.

**Shared configuration template**

- **FR-034**: Authors MUST be able to attach a template of non-secret settings and secret credentials to a data-source entry. Secrets MUST be separated on receipt and stored through the platform's encrypted secret storage, never in the entry itself.
- **FR-035**: Secret values MUST NOT be returned to any user, including the submitter, curators and administrators, nor appear in listings, diffs, errors, logs, telemetry or audit events. Only the names of configured secret fields may be shown.
- **FR-036**: Template settings and secret field names MUST be visible only to users with submit (own entries), curate or install permission. Others see only that a template exists. Values that look like credentials in non-secret settings MUST be flagged at submission.
- **FR-037**: Templates MUST be part of what is reviewed, and changing one MUST require a new submission. Reusing a stored secret in a new version MUST require re-entry if any other template setting has changed.
- **FR-038**: Applying a template MUST create the data source only in the chosen organization, MUST store its secrets as that data source's own write-only credentials, and MUST NOT overwrite an existing data source. Stored template secrets MUST be deleted once an entry is rejected or revoked.

**Updates, pinning and revocation**

- **FR-039**: The system MUST regularly check for newer approved versions of Hub-installed plugins and install the highest eligible one: approved, same source, same major version, compatible with the stack, higher than the installed version, and not pinned.
- **FR-040**: Stack admins MUST be able to pin and unpin a plugin to an approved version on a stack. Pins MUST be per stack and MUST prevent both automatic and fleet-wide changes.
- **FR-041**: Updates across a major version MUST require explicit action by a stack admin.
- **FR-042**: Every update MUST pass the same approval, origin, signature and content checks as a new install. New public releases MUST NOT be treated as approved because an earlier version was.
- **FR-043**: Revocation MUST immediately prevent installs and updates and warn affected stacks. Curators MUST be able to choose to stop running copies, which overrides pins and persists across restarts.

**Audit, telemetry and air-gapped operation**

- **FR-044**: Submit, approve, reject, revoke, install, update, pin and unpin, opt-in changes, and changes to keys, trusted hosts and the internal list MUST each emit an audit event with actor, plugin, version, target stack and outcome where applicable. Refused attempts MUST be recorded. Automated actions MUST identify the system as actor and the approval or setting that caused them.
- **FR-045**: The system MUST measure entries published, approvals, installs, update lag and pin coverage, without including secrets, artifact locations or private plugin names in telemetry that leaves the instance.
- **FR-046**: In air-gapped mode, the Hub MUST NOT contact any host beyond those configured. No plugin content, identifiers or telemetry may leave, and public listing and public-key refresh MUST be off. All private-plugin functions MUST still work.

### Key Entities

- **Account**: The customer boundary. Owns one catalog, keyring, artifact configuration and internal-plugin list; has many stacks.
- **Catalog Entry**: One version of one plugin from one source in one account, with its verified manifest, content fingerprint, status and review record. Unique by account, source, plugin ID and version.
- **Manifest**: The signed description of a plugin: ID, version, signature type, signing key, permitted stack addresses, files and additional assets with checksums.
- **Account Key**: A key trusted for one account's private plugins; active, retired or revoked. May include a protected private part.
- **Public Key**: A key from the official source, trusted only for public plugins.
- **Artifact Source**: A permitted place to fetch from: official public source, account store or registered host, with optional protected credentials.
- **Shared Configuration Template**: Non-secret settings plus references to protected secrets, attached to one data-source entry.
- **Internal Plugin Designation**: A plugin ID the account allows to be submitted unsigned for signing on approval.
- **Installation**: A plugin on a stack: source, installed version, pin, state and last result.
- **Stack**: One Grafana instance in an account, with a configured public address and auto-provisioning choice. May contain several organizations.
- **Audit Event**: A record of who or what did what, to which plugin and stack, when, and with what outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 50% of Enterprise accounts publish one or more private plugins within 90 days of general availability.
- **SC-002**: The median time from approval to installation on all reachable opted-in stacks is under 10 minutes.
- **SC-003**: For unpinned plugins, the gap between the latest eligible approved version and the installed version is under 48 hours in 90% of cases.
- **SC-004**: The number of plugins exempted from signature enforcement falls by at least 50% among adopting accounts within 6 months of adoption.
- **SC-005**: In release testing, 100% of unsigned, tampered, wrongly signed, unapproved, revoked and unregistered-host artifacts are refused, and none leaves a partly installed plugin.
- **SC-006**: In release testing covering every role and output, no template credential or signing key is ever disclosed.
- **SC-007**: In release testing, no user can see or affect another account's catalog, keys, templates or stacks, or change a stack where they lack install permission.
- **SC-008**: At least 90% of stack admins in usability testing install an approved plugin on their first attempt, in under 2 minutes, without documentation.
- **SC-009**: Pinned plugins have zero version changes not made by an authorized person.
- **SC-010**: 100% of catalog, install and trust changes can be traced to an actor and an outcome in the audit history.
- **SC-011**: When a version is revoked with "stop running copies", it has stopped on 95% of reachable stacks within 10 minutes.
- **SC-012**: Air-gapped deployments complete the full submit-to-update lifecycle with zero connections to hosts that were not configured.

## Assumptions

### Departures from the PRD

These resolve contradictions or gaps in the PRD and should be confirmed by its owners.

- **The internal list does not bypass signing.** PRD §6.4 lets a listed plugin load by ID alone, but §2 and §6.9 say nothing unsigned loads. An ID is not proof of origin: any code claiming it would run. The list instead admits an unsigned plugin to review, and approval signs it (FR-020). Tengri Telecom's plugin therefore runs without its team having to re-sign it.
- **Template secrets are never displayed.** PRD §6.6 returns the template in the detail view, which every organization member can read, and Appendix C includes credentials. This conflicts with §6.9. Names are shown; values are not (FR-035, FR-036).
- **Public and account keys are trusted separately.** PRD §6.4 describes one combined keyring, which would let either kind of key vouch for the other's plugins (FR-015).
- **Address scoping is checked against the stack, not the download location.** PRD §6.4 says "install origin", but Appendix B lists a stack address while Appendix C downloads from a different host. The existing check also uses the stack's address (FR-017).
- **Additional assets need signed checksums.** The Appendix B manifest lists assets without any, so their content would be unverified (FR-026).
- **Host restrictions cover every fetch**, including the assets and prefetch that PRD §6.3 does not mention (FR-021).
- **Public plugins need account approval before Hub installation.** This follows from "approved plugins" throughout the PRD and from change-controlled customers' needs. Existing ways to install public plugins are unchanged, so an account wanting an approved-only policy must also restrict those (FR-029).
- **`rejected` is added to the statuses**, and rejection, revocation and unpinning are added as operations. The PRD defines `revoked` but no way to reach it.
- **Authors cannot approve their own submissions**, making the separation of duties in PRD §6.9 enforceable for users with both permissions.
- **Community-signed plugins are included** among public entries; the PRD's list of levels omits this existing one.

### PRD open questions, resolved

- **Internal list scope**: per account.
- **Template visibility before install**: non-secret settings and secret field names, for authorized roles only.
- **Key rotation**: overlapping keys, started by an admin; the system reminds admins when a key is 12 months old but does not force rotation.
- **Major-version updates**: never automatic, consistent with the product's existing default of minor-only updates.
- **Concurrency limit**: yes, 5 simultaneous fetches per account by default.

### Other assumptions

- Per PRD §2, pinning is per stack and uses install permission on that stack. Account admins are assumed to hold it on all their stacks.
- "Account" means the Cloud organization or Enterprise license holder that owns a set of stacks. A self-managed installation without fleet management is treated as an account with one stack.
- Authors publish archives to a permitted artifact source and submit the location. The Hub is not a general-purpose file store.
- Artifact-source, key and internal-list settings are managed by account admins only.
- Limits for size, file count and time are set in planning and are configurable by operators.
- The names given in the PRD for the toggle, permissions, setting and API routes are treated as agreed external contracts.

### Dependencies

- The existing plugin loader, signature verification, encrypted secret storage, access control, audit and metrics capabilities are reused.
- The existing public-key refresh deletes keys the official source does not list. Account keys must therefore be kept apart from it (FR-016).
- The existing manifest format has no additional-assets field and uses SHA-256 file checksums. The PRD's Appendix B format is illustrative; compatibility with existing signed plugins takes precedence.
- The existing `allow_loading_unsigned_plugins` setting is a per-plugin list in this codebase, not the instance-wide switch the PRD describes. SC-004 is worded accordingly.
- An authoritative mapping of accounts to stacks, with a trusted channel to each, is required for fleet features. Which component supplies it must be settled in planning.
- The repository is at 13.4 pre-release and the PRD's targets (11.5, 11.6, Cloud from 2026-05-18) have passed. Release targets need to be reset; scope is unaffected.
- The pre-GA application security review must be completed before general availability.

### Out of scope

- Replacing or re-hosting the public catalog.
- A new sandbox for backend plugins. Approved plugins run with the same access as today, so curator review and signing are the controls.
- Billing or paid plugins.
- Automated malware or vulnerability scanning of submissions.
- Sharing entries, keys or templates between accounts.
- Automatic migration of manually installed plugins into the Hub.
