# Feature Specification: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Feature Branch**: No feature branch created

**Created**: 2026-11-27

**Status**: Draft

**Input**: Plugin Hub PRD, revision 8 (PLUG-2200)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit and approve an internal plugin (Priority: P1)

A plugin author submits an account-signed build. A curator reviews the manifest, permissions, files, and changes before approving that version for the account.

**Why this priority**: One review lets platform teams govern distribution across their fleet.

**Independent Test**: Submit a signed build, review it with a curator identity, and check eligibility from two stacks in the account.

**Acceptance Scenarios**:

1. **Given** an authorized author and a valid account-signed build, **When** the author submits it, **Then** the curator can see the manifest summary, file list, requested permissions, and changes since the previous approved version. A first submission is identified as such.
2. **Given** a submitted version, **When** an authorized curator approves it, **Then** it becomes eligible on the account's stacks, the approver is recorded, and another account cannot read or install it.
3. **Given** a member with submission permission alone, **When** they attempt approval, **Then** approval is denied and the status remains submitted.

### User Story 2 - Install from one catalog (Priority: P1)

A stack admin installs public and approved private plugins from one catalog. A data-source plugin can arrive with its connection already configured.

**Why this priority**: Stack admins can deploy vetted plugins without moving archives or re-entering shared credentials.

**Independent Test**: Seed an approved data-source version with a template and a public listing. Install each on an enabled stack and inspect the data-source preview and resulting connection.

**Acceptance Scenarios**:

1. **Given** public and approved private entries, **When** an authorized stack admin installs either, **Then** the verified version becomes available through the normal plugin runtime on that stack.
2. **Given** a template with connection settings and credentials, **When** an authorized stack admin previews and installs the plugin, **Then** the preview shows the non-secret settings and which credential fields are configured, and the installed data source can use the supplied credentials.
3. **Given** an altered artifact, an untrusted signing key, a mismatched installation origin, or an unregistered fetch destination, **When** installation is attempted, **Then** the candidate is rejected and the stack admin can see why.
4. **Given** a catalog member without install permission, **When** they try to install, **Then** the request is denied and the stack remains unchanged.

### User Story 3 - Provision, update, and pin across the fleet (Priority: P2)

An account admin sets update policy and pins critical versions while opted-in stacks receive approved releases automatically.

**Why this priority**: Fleet automation reduces repeated work while preserving stack-level change control.

**Independent Test**: Use one pinned stack, one unpinned opted-in stack, and one stack that has not opted into initial provisioning. Approve a compatible release and check each outcome.

**Acceptance Scenarios**:

1. **Given** an approved eligible release, **When** fleet provisioning runs, **Then** opted-in stacks receive it within the configured concurrency limit and stacks that have not opted in do not receive a new installation.
2. **Given** pinned and unpinned installations, **When** a newer approved release in the same major version is available, **Then** the unpinned installation updates after verification and the pinned installation stays on its selected version.
3. **Given** a verified working version, **When** an update fails verification or deployment, **Then** the working version remains active and the failure is visible for the affected stack.

### User Story 4 - Manage trust in connected and air-gapped deployments (Priority: P2)

An account admin enables Hub, manages trusted signing keys and sources, and onboards legacy first-party plugins through account signing.

**Why this priority**: Accounts need to control where plugin content comes from and which publishers their stacks trust.

**Independent Test**: Configure an isolated stack with an approved source and trusted account key, then install a signed first-party build while outbound connectivity is blocked.

**Acceptance Scenarios**:

1. **Given** a legacy first-party plugin designated by the account admin, **When** an unsigned build is offered for installation, **Then** it is rejected. An approved build signed by a trusted account key is eligible after verification.
2. **Given** an air-gapped deployment with local artifacts and keys, **When** the stack installs a plugin, **Then** it uses configured local sources and sends no plugin content or telemetry outside the deployment.
3. **Given** an account admin rotating the signing key, **When** they activate a replacement key and later retire the old key, **Then** new builds use the replacement key and the retired key can no longer authorize deployment.

### Edge Cases

- Resubmitting the same account, plugin ID, and version with different content is rejected. The author must publish a new version.
- When private and public entries share a plugin ID, the catalog distinguishes their origins. Switching origin requires a deliberate stack-admin action.
- A redirect or separately hosted asset is subject to the same source restrictions as the archive. A failed prefetch cannot make an unverified asset eligible for use.
- A revoked version is ineligible for installs, updates, and pins. Affected stacks report the installed revoked version for operator action.
- Provisioning reports partial failures per stack and retries transient failures without creating duplicate plugin installations or data sources.
- A disabled feature or missing entitlement makes Hub unavailable. Existing instance-local plugin management continues independently.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Gate Hub behind the `pluginHub` toggle and Enterprise or Cloud entitlement. Preserve existing instance-local plugins and their management paths.
- **FR-002** — Enforce account isolation for entries, artifacts, keys, credentials, and templates. Account admins manage enablement, trust, and stack provisioning policy. Account org members can read published catalog information. Submission requires catalog submit permission, approval and revocation require catalog curate permission, and installation requires plugin install permission on the target stack. Pinning requires account administration or plugin install permission on the target stack.
- **FR-003** — Provide an account signing workflow and record each submitted plugin version with its signature classification, artifact location, manifest, review status, and optional configuration template.
- **FR-004** — Show curators manifest summaries, files, requested permissions, and differences from the last approved version. Approval records the curator and makes the version eligible account-wide. Revocation removes that eligibility.
- **FR-005** — List public and approved private entries together with origin and trust information. Public artifacts remain hosted by the public catalog.
- **FR-006** — Fetch archives and prefetch declared assets server-side. Enforce the configured source policy for every fetch, including redirects and separately hosted assets. Support the public CDN, the account artifact store, and additional hosts registered by account admins.
- **FR-007** — Before loading a Hub plugin, verify the signature and manifest-covered file and asset integrity. Verify public plugins with trusted Grafana keys. Verify private plugins with the referenced account key and require the installation origin to match the signed scope. Reject unsigned, modified, invalid, or unverifiable candidates.
- **FR-008** — Let account admins designate first-party plugin IDs, manage key rotation, and retire trusted keys. Designated plugins follow the account signing and verification workflow. Keep Grafana public trust keys current in connected deployments and support local trust management in air-gapped deployments.
- **FR-009** — Allow authorized stack admins to install eligible versions in one action. Load verified installs through the existing plugin runtime, with registered data-source and app capabilities available to their authorized users.
- **FR-010** — Let publishers attach a shared data-source configuration template with settings and credentials. Show authorized stack admins non-secret settings and credential field presence before installation. Store credentials encrypted through Grafana's secret storage and apply them during provisioning. Accept credential values on write and omit them from all client-facing responses, logs, audit events, and telemetry.
- **FR-011** — Provision approved versions on opted-in stacks with a per-account concurrency limit. Report deployment outcomes per stack and retry transient failures without duplicating resources.
- **FR-012** — Reconcile unpinned installations to the latest eligible approved version within the current major release, with no repeat review. Honor stack-specific pins to eligible versions. Verify every candidate before activation and preserve the current working installation if deployment fails.
- **FR-013** — Audit submission, approval, revocation, installation, pin changes, and updates. Record the actor or automation identity, account, plugin, version, outcome, and target stack when applicable.
- **FR-014** — Collect publication, approval, installation, update lag, and pin coverage metrics through the standard telemetry pipeline where enabled. In air-gapped mode, keep plugin content and telemetry inside the deployment and avoid upstream catalog and key synchronization.
- **FR-015** — Deliver private preview, Enterprise GA, and phased Cloud enablement behind the feature toggle. Make the enablement guide and operator documentation available at GA and complete the scheduled AppSec review before GA.

### Key Entities

- **Catalog entry** — An account-owned plugin version with manifest, signature classification, artifact source, submitted, approved, or revoked status, approver, and optional shared template. Federated public listings identify their public origin.
- **Account trust policy** — Signing key, trusted keys, registered artifact sources, first-party plugin designations, and air-gapped settings.
- **Shared configuration template** — Data-source defaults and protected credentials attached to an account-owned plugin version.
- **Stack installation** — Stack and organization scope, plugin origin, active version, optional pinned version, and latest deployment outcome.
- **Audit event** — Attributable catalog or deployment action with version, outcome, and applicable stack.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days of Enterprise GA, at least 50% of Enterprise accounts have published at least one private plugin.
- **SC-002** — Median time from approval to successful installation on all eligible opted-in stacks is under 10 minutes. Track incomplete rollouts separately.
- **SC-003** — Within 90 days of GA, the share of adopting accounts using the global unsigned-plugin setting is below their pre-adoption baseline.
- **SC-004** — For unpinned plugins, the 90th percentile time from approval of an eligible update to activation is under 48 hours.
- **SC-005** — At least 90% of stack admins in preview usability testing install a preconfigured data source and confirm its connection on their first attempt without assistance.

## Assumptions

- First-party plugin designation is account-wide. The PRD's signed-only requirement governs legacy onboarding, so designated legacy plugins must be signed before Hub deployment.
- Catalog details expose non-secret template settings and credential field presence to authorized stack admins before install. Credential values are write-only at every stage.
- Rotation is admin-initiated with an overlap period for trusted keys. Retirement prevents future verification with that key. Scheduled rotation cadence is account policy.
- Automatic updates stay within the installed major version. Major upgrades require an explicit stack-admin action. Account admins can set stack-specific pins within their account, and delegated stack admins can pin within their install scope.
- Fleet operations use an account-configurable concurrency limit, defaulting to five simultaneous deployments per account. Stack opt-in governs initial auto-provisioning. Unpinned Hub installations participate in compatible updates.
- Curators may revoke approved versions. Revocation surfaces an operator action for existing installations without automatically uninstalling them.
- Entitlements, identity and role management, plugin loading, secret storage, and audit and telemetry facilities are existing Grafana dependencies. Runtime isolation changes, marketplace billing, and public catalog rehosting are out of scope.
- The PRD names 11.5 preview, 11.6 Enterprise GA, and a Cloud rollout beginning 2026-05-18 as planning targets. Release status is outside this specification.
- The 90-day unsigned-setting comparison and first-attempt usability target are assumed measurement defaults.
