# Feature Specification: Plugin Hub — Private Catalog and In-App Provisioning

**Feature Branch**: Detached checkout (feature directory `001-plugin-hub`)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Plugin Hub PRD, revision 8, PLUG-2200

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish and review a private build (Priority: P1)

An author submits an internal plugin for account signing. A delegated curator evaluates what will run and approves one version for all stacks in the account.

**Why this priority**: One trusted review replaces repeated vetting and manual distribution.

**Independent Test**: Submit a second build to an account with an approved first version. Compare the author, curator and unrelated account views without installing anything.

**Acceptance Scenarios**:

1. **Given** an enabled account with a signing key, **when** an author submits a build, **then** the signed version appears as submitted and cannot be installed.
2. **Given** a submission, **when** a curator opens it, **then** they see the manifest summary, files, requested permissions and changes since the last approval, or an explicit first-release indication.
3. **Given** an author with submission rights alone, **when** they attempt approval, **then** the status remains submitted. **When** a curator approves, **then** every authorized stack in that account can select that exact version and other accounts cannot discover it.

### User Story 2 - Install a verified plugin (Priority: P1)

A stack admin chooses a public or private release from one catalog and installs it on a chosen stack.

**Why this priority**: Installation delivers the approved functionality while preserving trust in what runs.

**Independent Test**: Use approved public and private fixtures and two stacks with different origins. Check availability in a dashboard after each installation attempt.

**Acceptance Scenarios**:

1. **Given** valid approved releases from both sources, **when** an authorized admin selects either release and confirms once, **then** the chosen stack makes its functionality available without manual file copying.
2. **Given** a private build scoped to the first stack, **when** installation targets the second origin, **then** verification fails before any plugin code runs.
3. **Given** a designated legacy plugin, **when** an unsigned copy is offered, **then** loading is refused. **When** its account-signed build passes review and verification, **then** installation succeeds without changing instance-wide signature settings.

### User Story 3 - Provision a fleet with shared settings (Priority: P2)

A publisher supplies connection defaults and credentials so participating stacks receive a usable data source on approval.

**Why this priority**: Fleet provisioning removes repetitive setup and credential distribution.

**Independent Test**: Approve a prepared data source for two participating stacks and one excluded stack. Inspect previews and run a test query.

**Acceptance Scenarios**:

1. **Given** a shared template, **when** a member opens its details before or after installation, **then** they see connection defaults, authentication mode and configured secret indicators without secret values.
2. **Given** one participating stack is temporarily unavailable, **when** approval triggers provisioning, **then** the reachable participant can query immediately, the excluded stack remains unchanged and the failed target is identifiable for retry.
3. **Given** the failed stack recovers, **when** provisioning retries, **then** it receives one working configuration without duplicating successful installations.

### User Story 4 - Keep stacks current under change control (Priority: P2)

An account admin protects a critical stack with a version pin while other stacks receive reviewed updates automatically.

**Why this priority**: Teams can adopt routine fixes without overriding change windows.

**Independent Test**: Start two stacks on the same release, pin one and introduce newer approved and submitted versions.

**Acceptance Scenarios**:

1. **Given** a newer approved minor release and a later submission, **when** updates run, **then** only the unpinned stack advances to the approved release without another review.
2. **Given** a pin is removed, **when** the next eligible update passes verification, **then** the stack catches up. A new major release waits for explicit selection.
3. **Given** an altered update, **when** verification fails, **then** the previous trusted version remains available and the failure is recorded.

### Edge Cases

- If public listings are unavailable, private browsing and eligible private installs continue. Identical public and private identifiers never silently switch publishers.
- If a redirect or additional asset leaves the permitted sources, stop the fetch before contacting that destination. A cached copy cannot bypass current policy.
- If approval or key trust is withdrawn during rollout, recheck before activation and report blocked targets, including pinned ones.
- If two requests target the same release and stack, report one resulting installation. If a pin changes while an update waits, honor the latest pin.
- If a template cannot supply required credentials, report incomplete provisioning without exposing values or advertising a working connection.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Eligible Enterprise and Cloud accounts must have the Enterprise entitlement and `pluginHub` enabled. Account admins control enablement. Otherwise Hub views, actions and background changes must be unavailable. Existing local plugins remain unmanaged and unaffected.
- **FR-002**: Organization members may list and inspect their account's catalog. Enforce submission (`plugins.catalog:submit`), curation (`plugins.catalog:curate`) and target-stack installation (`plugins:install`) independently on every action. No grant implies another or gives account administration rights.
- **FR-003**: Isolate private entries, approvals, keys, templates, cached content, installation records and policies by account, including direct requests by identifier. Deny unauthorized actions without disclosing protected records or changing state.
- **FR-004**: Authors must be able to submit private builds for signing by the account without receiving the signing key. Record a submitted version only after successful signing and manifest validation. Reject conflicting content for an existing release identity.
- **FR-005**: Present public Grafana listings alongside private entries with publisher, source, signature classification, version and approval state clearly distinguished. Keep public content at its original distributor. Listing alone grants no install rights.
- **FR-006**: Show curators the evidence in Story 1, including added, changed and removed files, permission changes and non-secret template changes. Only curators may approve submitted versions or revoke approved ones. Record the decision maker and time. Bind approval to the reviewed release, source, assets and template. Changes require a new submission and review.
- **FR-007**: Account admins must be able to inspect trusted key identities, rotate the active account signing key and retire trust. Seed private trust with the account key and synchronize Grafana public keys for public verification in connected deployments. Neither trust source may authorize the other's releases.
- **FR-008**: Verify public releases against Grafana's published keys under existing public signature rules. For private releases require a valid signed manifest from the named trusted account key, matching plugin identity and version, and a target Grafana root URL matching a signed origin including scheme, host, effective port and base path.
- **FR-009**: Require signed, verified content before every Hub load, including internal plugins, restarts and updates. Reject missing, invalid, modified or unverifiable signatures even if local unsigned loading is enabled. Account admins may designate internal IDs and route legacy builds through account signing and review.
- **FR-010**: Retrieve each release server-side from its recorded download location. Restrict public downloads to the Grafana distribution network and private downloads to the account store or admin-registered custom hosts. Enforce permitted destinations for every fetch, redirect and prefetched manifest asset.
- **FR-011**: Prefetch archives and signed manifest assets for installation. Validate the signed file list and every checksum before use, including separate assets. Reject missing, unexpected or altered content and prevent unpacking outside the target plugin location. Failed checks must leave no partially active release.
- **FR-012**: Allow one-confirmation installation only for an approved, trusted release on an authorized stack. Use normal Grafana runtime behavior, including backend execution and existing data access rules. Make successful registrations immediately available and show outcome and failure reason per target.
- **FR-013**: Stack admins control opt-in to automatic provisioning. Approval must initiate installation for participating stacks within the account under that standing authorization. Respect pins and update restrictions on existing installations. Limit simultaneous installations per account, queue excess work and allow independent retries without duplicate effects.
- **FR-014**: Publishers may attach optional data-source defaults, authentication mode and credentials. Apply them to the intended connection during installation. Show members only non-secret settings and whether each secret is configured. Protect credentials with Grafana's envelope-encrypted secret storage and keep them write-only across all client views, exports, logs, audits and telemetry.
- **FR-015**: Account admins may set, change or remove a per-stack pin to an approved trusted version within their account. Require installation authority for any resulting deployment. Block conflicting manual and automatic changes until the pin changes. Display current, pinned and available versions.
- **FR-016**: Periodically advance unpinned managed installations to the newest higher approved version in the same major series from the same publisher. Require explicit authorized installation across major versions. Recheck eligibility, approval, pin, source and integrity before activation without repeating review.
- **FR-017**: Revocation must prevent further installs, updates to that release and subsequent loads. Flag affected installations for administrators. Pins cannot override revoked approval or lost trust. Preserve a previous still-trusted installation on failed replacement.
- **FR-018**: Audit submission, approval, revocation, installation, pin changes, updates and trust changes with actor or automation identity, account, time, outcome, plugin, version and target stack where applicable. Identify account-wide actions explicitly and record each rollout target separately.
- **FR-019**: In air-gapped custom-source deployments, use only local approved sources and locally supplied trust material. Send no plugin content or telemetry outside the instance boundary and make no external catalog or key refresh requests.
- **FR-020**: Provide usage reporting for published entries, approvals, installs, update lag and pin coverage through standard Grafana metrics, locally only in isolated deployments. Provide dashboards and an enablement guide covering signing, review, source setup, provisioning, rotation and pinning by general availability.

### Key Entities *(include if feature involves data)*

- **Catalog entry** — Account, publisher, plugin ID, version, signature level (Grafana, commercial or private), download location, parsed manifest, optional template, status (submitted, approved or revoked) and decision history.
- **Signed manifest** — Release identity, signer key ID, authorized private origins, file inventory, checksums and additional assets. Reviewers also see requested plugin permissions.
- **Account policy** — Entitlement, enablement, trusted keys and their purposes, active signer, internal IDs, permitted sources and rollout limit.
- **Shared configuration template** — Reviewed connection defaults and protected credential references belonging to one account and release.
- **Stack installation** — Target stack, managed release, provisioning preference, optional pin, current outcome and update history.
- **Audit event** — Attributed action and outcome tied to the account and applicable release and target.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 90 days of Enterprise general availability, at least 50% of Enterprise accounts publish at least one private plugin.
- **SC-002**: Median time from approval to successful installation on every eligible opted-in stack is under 10 minutes. Track unfinished rollouts as outstanding from approval so failures cannot disappear from reporting.
- **SC-003**: The 90th percentile time from eligible approval to adoption on unpinned installations is under 48 hours, counting pending installations at their elapsed age.
- **SC-004**: Among adopting accounts, the proportion using the global unsigned-plugin allowance is lower 90 days after adoption than immediately before adoption.
- **SC-005**: In preview testing, at least 9 of 10 stack admins install a templated data source and complete a successful query without help or credential re-entry.
- **SC-006**: Across acceptance trials, zero unverified releases execute, zero unauthorized deployments succeed and zero plaintext template credentials appear in client responses or operational records.

## Assumptions

- The signed-only guarantee in PRD §§2 and 6.9 takes precedence over the unsigned exception in §6.4. Internal designation is account-wide and supports signing legacy builds. It provides no proof of authorship by itself.
- The same account approval rule covers public and private Hub installs. Curators may bring a public listing into review without republishing its contents. Commercial public releases follow Grafana trust rules.
- Catalog detail exposes safe defaults and secret presence before and after install. Credentials remain protected even for admins. Updates preserve stack-specific connection settings unless an admin explicitly reapplies a reviewed template.
- Rotation is admin-initiated on demand under the customer's schedule. Show affected releases before retiring a key. Old verification keys remain trusted until explicitly retired. Revocation flags running copies for intervention without forcibly terminating active sessions.
- Account admins manage pins. Automatic changes stay within a major version to avoid unplanned breaking changes. A configurable initial limit of five concurrent installations per account protects artifact stores pending preview feedback.
- Fleet timing covers participating stacks eligible at approval, excluding conflicting pins and major upgrades. The usability threshold is a proposed preview target. Isolated customers assess outcomes locally without automatic reporting.
- Delivery depends on existing Grafana account and stack permissions, signing and loading, protected secret storage, provisioning, audit and metrics capabilities, plus customer-provided artifact access. Preview precedes Enterprise general availability and phased Cloud rollout, with security review before general availability.
- Public catalog replacement, public rehosting, billing, a new runtime sandbox and automatic migration of existing local plugins are outside scope.
