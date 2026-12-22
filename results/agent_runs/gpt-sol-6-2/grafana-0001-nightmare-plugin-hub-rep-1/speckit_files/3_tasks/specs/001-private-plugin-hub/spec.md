# Feature Specification: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Created**: 2026-11-29  
**Status**: Draft  
**Input**: Plugin Hub PRD, revision 8 (PLUG-2200)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit and approve a private plugin (Priority: P1)

An author submits a build signed with the account key. A curator reviews the version once so eligible stacks can install it.

**Why this priority** — Account-wide review establishes a shared approved set.

**Independent test** — Submit a signed build and approve it using separate author and curator roles.

1. **Given** a previously approved version, **when** an author submits another signed build, **then** a curator can inspect the manifest summary, file list, requested permissions and changes from the previous approved version.
2. **Given** a submitted version, **when** a curator approves it, **then** it becomes available to install throughout the account. An author with submission permission alone cannot approve it.
3. **Given** an older first-party plugin, **when** the author signs and submits it, **then** it can follow the same review path as other private builds.

### User Story 2 - Install from the unified catalog (Priority: P1)

A stack admin installs an approved private plugin or an eligible public plugin from one catalog. An account can opt individual stacks into automatic provisioning.

**Why this priority** — Stack teams can deploy a vetted version without copying archives to each instance.

**Independent test** — Seed an approved private entry and a public listing, then install each on a test stack.

1. **Given** a valid, approved private artifact and a valid public artifact, **when** an authorized admin selects either, **then** the selected plugin becomes available through the normal Grafana runtime after verification.
2. **Given** one opted-in and one opted-out stack, **when** a curator approves a new plugin, **then** automatic provisioning targets only the opted-in stack.
3. **Given** an unregistered source, tampered archive, unauthorized asset destination or invalid signature, **when** provisioning attempts an install, **then** the operation fails closed and the candidate never runs.

### User Story 3 - Preview and provision a data source (Priority: P2)

A stack admin previews the default connection settings and installs an approved data-source plugin with its shared configuration.

**Why this priority** — Shared defaults remove repeated setup across stacks.

**Independent test** — Install an approved data-source plugin with an account secret reference and check the resulting connection.

1. **Given** a template with connection defaults and credentials, **when** a member opens the entry or an admin previews installation, **then** the view shows permitted non-secret settings and indicates which secret fields will be supplied.
2. **Given** a valid template and accessible account credentials, **when** a stack admin installs the entry, **then** the configured data source becomes available without manual credential entry. Catalog reads and installation responses expose no plaintext credentials.

### User Story 4 - Keep installations current with stack pins (Priority: P2)

An authorized admin pins critical deployments while other stacks receive routine approved updates.

**Why this priority** — Fleet updates and change-controlled deployments can coexist.

**Independent test** — Install the same release on two stacks, pin one, and approve a newer compatible version.

1. **Given** both stacks are on the same version, **when** a newer approved version in the same major release becomes available, **then** the unpinned stack updates after verification and the pinned stack stays on its selected version.
2. **Given** an available major upgrade, revoked version or unverifiable update, **when** reconciliation runs, **then** it skips the ineligible candidate and reports why. An admin can explicitly select an approved major upgrade after resolving any pin.

### User Story 5 - Manage account trust and inspect deployment activity (Priority: P2)

An account admin manages signing trust and artifact sources and checks which stacks received approved releases.

**Why this priority** — Fleet operators need to rotate keys and diagnose deployment outcomes within their account.

**Independent test** — Configure a custom source, rotate an account key and inspect an automatic deployment across several stacks.

1. **Given** an eligible account, **when** its admin registers a custom source and introduces a replacement key, **then** releases signed with either trusted account key can verify from permitted sources until the older key is retired or revoked.
2. **Given** a fleet rollout exceeds the account limit, **when** installs are dispatched, **then** active installs stay within the limit and queued targets remain visible until processed. Audit history identifies the actor and version and identifies the target for stack actions.
3. **Given** an air-gapped deployment, **when** the admin imports verified public signing keys offline and installs from a registered internal store, **then** the deployment makes no outbound requests for plugin content or telemetry.
4. **Given** the feature is disabled or the deployment is ineligible, **when** a user attempts to use Hub, **then** Hub is unavailable and existing local plugins remain usable.

### Edge Cases

- A first submission has no comparison baseline. Review still displays the manifest, files and permissions.
- Duplicate submissions for an account, plugin and version are rejected. A changed artifact or template requires a new reviewed version.
- An account membership or stack permission mismatch denies the action and reveals no private entry or credential from another account.
- Missing credentials or an interrupted fetch leaves the install incomplete. Retrying cannot create duplicate data sources or replace a working installation with an unverified one.
- A revoked version is unavailable for new installs, updates and new pins. An existing deployment is flagged for remediation. If its signing key loses trust, it cannot pass verification on subsequent loads.
- Failed fleet installs identify the affected stacks. Successful stacks retain their installations.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Plugin Hub MUST be gated by the `pluginHub` feature toggle and product eligibility in Enterprise and Cloud. Enterprise requires a qualifying license. Existing instance-local plugin behavior is preserved.
- **FR-002** — The Hub MUST show account-private and public catalog entries together, identify their provenance and versions, and restrict private reads to members of the owning account. Public entries remain sourced from the existing public catalog.
- **FR-003** — Authorized authors MUST be able to submit an account-signed build with an optional data-source template. Each entry records its plugin ID, version, provenance, artifact source, parsed manifest, lifecycle status and approval actor where applicable.
- **FR-004** — Authorized curators MUST be able to inspect submissions, approve submitted versions and revoke previously approved versions. Approval applies across the account to the reviewed artifact and template. Review MUST show changed files and permissions relative to the most recent approved version when one exists.
- **FR-005** — Submission, curation and installation MUST require distinct permissions. Installation and pinning require install permission on the target stack. Account admins manage enablement, source policy, signing trust and stack provisioning policy.
- **FR-006** — The Hub MUST support on-demand installation of approved private and eligible public releases and install newly approved private plugins on opted-in stacks. Installed plugins use the existing runtime and access model.
- **FR-007** — Server-side fetches MUST restrict archives and prefetched manifest assets to the trusted public distribution source, the owning account’s configured store or an explicitly registered custom source permitted by the deployment policy. Destination restrictions MUST hold for redirects and subsequent requests. Air-gapped custom-source deployments MUST keep plugin content and telemetry inside their boundary.
- **FR-008** — The Hub MUST verify signatures and all declared file integrity checks before loading. Public releases require a trusted Grafana signing key. Private releases require a trusted key belonging to the account, the matching signing key identity and an installation origin covered by the signed manifest. External assets used by the plugin require verified integrity. Invalid, unsigned, modified and unverifiable builds MUST be rejected, including designated internal plugins.
- **FR-009** — Account admins MUST be able to review trusted account keys, introduce a replacement, retire an old key and revoke a compromised key. Public signing trust MUST stay current from a verified Grafana source, with an offline import path for air-gapped deployments. Public signing trust grants no authority over account-private releases.
- **FR-010** — Shared templates MUST support non-secret settings and account-scoped credentials. Credentials MUST be protected by the existing secrets service with envelope encryption at rest and applied through write-only configuration. Client-visible details, logs and telemetry MUST omit plaintext secrets. Provisioning must validate access before applying credentials.
- **FR-011** — The Hub MUST reconcile unpinned installations to the latest eligible newer approved release within their current major version and verify each candidate before activation. Pins are stack-scoped. Clearing a pin restores automatic updates. Routine updates use the existing version approval.
- **FR-012** — The Hub MUST limit fleet install concurrency per account, retain queued installs and report success or failure per target stack. Failed updates retain the last working deployment when it still meets the trust policy.
- **FR-013** — Submission, approval, revocation, install, pin changes and update MUST produce audit records with actor, plugin, version and target stack where applicable. Account-level actions identify the account. Automated actions identify the service actor.
- **FR-014** — Eligible deployments MUST measure publications, approvals, successful installs, update lag and pin coverage through standard product telemetry. Delivery includes a partner preview, Enterprise GA, subsequent Cloud rollout, and GA documentation and enablement. A pre-GA security review is required.

### Key Entities

- **Catalog entry** — Account-scoped private submission or federated public listing describing a plugin version, its artifact, provenance and review information.
- **Trust and source policy** — Account signing keys, trusted public keys, permitted installation origins and approved distribution sources.
- **Shared configuration template** — Version-specific data-source defaults and protected, account-scoped credential references.
- **Stack deployment** — Plugin version, automatic provisioning preference, optional pin and latest operation result for a target stack.
- **Audit record** — Actor, action, plugin version and account or stack scope.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 50% of Enterprise accounts publish one or more private plugins within 90 days of GA.
- **SC-002** — Median time from approval to successful installation on every opted-in target stack is under 10 minutes for completed fleet rollouts. Report incomplete rollout rate alongside the latency.
- **SC-003** — Among adopting accounts, the share using global unsigned loading is lower 90 days after adoption than at adoption, measured on the same observable cohort.
- **SC-004** — The 90th percentile of time spent behind the latest eligible approved version is under 48 hours for unpinned installations on reachable stacks.
- **SC-005** — At least 90% of representative stack admins in preview can install an approved data source with valid shared credentials on their first attempt without entering credentials manually.
- **SC-006** — Every acceptance test for rejected artifacts, cross-account isolation and secret redaction passes before GA.

## Assumptions

- Internal designation is account-scoped and indicates first-party ownership. The PRD’s signed-only guarantee takes precedence over the conflicting legacy exception. Existing unsigned first-party builds need an account signature before installation through Hub.
- Template previews show safe settings and credential presence before and after install. The template uses protected references or write-only submission and never reveals credential values in catalog details.
- Key rotation is admin-initiated, with a planned overlap for old and new keys until retained releases are re-signed and approved or superseded. Compromised keys are revoked immediately. This release has no fixed rotation cadence.
- Routine updates stay within the installed major version. Pins override reconciliation for the target stack. Existing revocations surface for remediation without an automatic uninstall.
- Fleet provisioning uses a configurable, finite per-account concurrency limit. The operational default will be sized against preview fleet and artifact-store capacity.
- The preview uses the PRD’s design partners. The PRD targets Enterprise 11.6 and Cloud rollout beginning 2026-05-18. These are product targets rather than confirmed release status.
- The feature depends on existing account membership, stack permissions, signing, runtime, secrets, and product telemetry capabilities. Public catalog replacement, billing and a new runtime sandbox are out of scope.
