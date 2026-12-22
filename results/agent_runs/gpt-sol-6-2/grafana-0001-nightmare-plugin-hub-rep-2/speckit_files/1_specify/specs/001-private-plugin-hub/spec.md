# Feature Specification: Private Plugin Catalog & In-App Provisioning

**Feature Branch**: No dedicated branch created for this specification

**Created**: 2026-11-30

**Status**: Draft

**Input**: Plugin Hub product requirements, revision 8 (PLUG-2200)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit and approve a private release (Priority: P1)

An author submits an account-signed release. A delegated curator reviews what the release contains and approves that version for the account.

**Why this priority**: One account-level review gives every stack a common basis for trusting a private release.

**Independent Test**: Submit a signed test release in an enabled account and review it as a delegated curator.

**Acceptance Scenarios**:

1. **Given** an author with submit permission and a valid signed release, **When** the author submits it, **Then** the curator sees the manifest summary, file inventory, requested permissions, and changes from the last approved version, or a first-release indication.
2. **Given** a submitted release, **When** a curator approves it, **Then** every stack in that account can select the approved version and the catalog records the approver.
3. **Given** a submitter without curate permission or a curator acting outside their account, **When** they attempt approval, **Then** approval is denied and the release state is preserved.

### User Story 2 - Install from the catalog across stacks (Priority: P1)

A stack admin installs an approved private release or a public release from one catalog. Stacks that opt in receive private releases on approval.

**Why this priority**: Administrators can deploy reviewed plugins across a fleet without copying archives to each stack.

**Independent Test**: Use an approved private release and a trusted public release with two stacks, one opted in.

**Acceptance Scenarios**:

1. **Given** the two stacks, **When** a curator approves the private release, **Then** provisioning starts for the opted-in stack and the other waits for a stack admin to install it.
2. **Given** a stack admin with install permission, **When** they select an eligible private or public release, **Then** the verified plugin becomes available for normal use on their stack.
3. **Given** an unregistered source, invalid signature, or mismatched file contents, **When** a user or provisioning attempts installation, **Then** the attempt is blocked and the candidate never becomes active.

### User Story 3 - Install a preconfigured data source (Priority: P2)

A publisher attaches shared settings and credentials. A stack admin previews the settings and installs a data source ready to connect.

**Why this priority**: Stack admins can deploy a working data source without manually copying credentials.

**Independent Test**: Publish a data-source release with a template and install it against a test service.

**Acceptance Scenarios**:

1. **Given** a template with connection settings and credentials, **When** a stack admin views its catalog entry, **Then** they see the nonsecret settings and whether credentials are supplied.
2. **Given** valid supplied credentials, **When** installation succeeds, **Then** the data source can connect and clients cannot retrieve the credential values from either the catalog or the data source.

### User Story 4 - Control updates by stack (Priority: P2)

Administrators let routine updates flow to eligible stacks while keeping a critical stack on a chosen version.

**Why this priority**: Platform teams can keep fleets current while honoring stack-specific change controls.

**Independent Test**: Install the same release on two stacks, pin one, and approve a newer compatible release.

**Acceptance Scenarios**:

1. **Given** a pinned and an unpinned stack, **When** a newer same-major release is approved, **Then** the unpinned stack updates after verification and the pinned stack keeps its selected version.
2. **Given** a newer major release or a candidate that fails verification, **When** automatic reconciliation runs, **Then** it retains the current eligible version. A stack admin can explicitly install an eligible major release.

### User Story 5 - Manage trust and isolated deployments (Priority: P2)

An account admin manages signing trust and artifact sources so internal teams can publish for internet-connected or air-gapped stacks.

**Why this priority**: Customers can distribute private code within their own boundary and migrate legacy plugins to signed releases.

**Independent Test**: Rotate an account key, sign a legacy first-party plugin, and install from a registered store on an isolated deployment.

**Acceptance Scenarios**:

1. **Given** an enabled account, **When** an account admin rotates its signing key, **Then** newly signed releases use the new key and older signatures remain eligible while their key is trusted.
2. **Given** a designated internal plugin without a valid account signature, **When** it is selected for installation, **Then** it is ineligible until an account-signed build is submitted and approved.
3. **Given** an air-gapped deployment, **When** it browses and installs using its configured local sources, **Then** the flow works without public network access and sends no plugin content or usage telemetry outside the deployment.

### Edge Cases

- Duplicate submissions for the same account, plugin and version are idempotent when the release contents and template match. Changed contents or templates require a new version.
- A revoked release becomes ineligible for installation or update. An active revoked release is disabled when the stack learns of the revocation, even if pinned.
- A missing or withdrawn signing key, mismatched destination, or unverifiable external asset makes the release ineligible. If an active release loses trust, the stack disables it on reconciliation.
- Failed or interrupted installs leave the previous eligible version usable. A failed first install leaves no active plugin or partially provisioned data source.
- If approval and pinning overlap, the stack honors the latest pin before an automatic update can activate. A retry does not duplicate the installation or data source.
- Public and private entries with the same plugin identifier have distinguishable provenance. Automatic updates stay within the installed source.
- Accounts and stacks without the required entitlement or feature enablement cannot use Hub. Existing instance-local plugins remain unaffected by Hub operations.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Plugin Hub MUST be gated by account enablement and Enterprise or Cloud entitlement, with Enterprise licensing enforced. Rollout MUST support private preview, Enterprise GA, and phased Cloud enablement.
- **FR-002**: Hub MUST enforce account membership for catalog reads, separate permissions for submission and curation, stack-scoped install permission for installation and pin changes, and account-admin authority for trust and source management. Catalog records, trust material, and configuration templates MUST be isolated by account.
- **FR-003**: Authors MUST be able to sign releases with account-managed signing authority and submit versions. Curators MUST be able to review the manifest summary, file list, requested permissions, and diff against the prior approved release before approving or revoking a version. Entries MUST expose source, version, status, and approver where applicable.
- **FR-004**: Hub MUST list eligible public and private plugins in one catalog with visible provenance. Public releases MUST retain their upstream distribution and signing trust. A private release MUST require account approval before any stack can install it.
- **FR-005**: Hub MUST restrict archive and supplemental asset retrieval, including prefetch and redirected requests, to sources authorized for the account and release. Supported sources MUST include the public distribution service, the account artifact store, and additional hosts registered by an account admin. Prefetch MUST follow the same source and integrity rules as normal installation.
- **FR-006**: Hub MUST verify the signature, release identity, and file integrity before activation, including integrity verification for externally hosted release assets. Public releases MUST verify against trusted upstream keys. Private releases MUST verify against a trusted account key and cover the target Grafana origin. First-party designation MUST preserve the signature and approval requirements.
- **FR-007**: Account admins MUST be able to rotate account signing keys and withdraw trust. Internet-connected deployments MUST keep public trust current. Loss of trust or revocation MUST prevent further activation and disable any affected active release on reconciliation.
- **FR-008**: Stack admins MUST be able to install an eligible release from the catalog. Approval MUST trigger installation for stacks opted into automatic provisioning. Successfully installed plugins MUST become available through normal Grafana behavior. Fleet provisioning MUST limit concurrent installs per account and retain queued work.
- **FR-009**: Publishers MUST be able to attach shared settings and credentials to a data-source release. Stack admins MUST be able to preview nonsecret settings and credential presence. Credentials MUST use the Grafana secrets service, remain encrypted at rest, and be write-only to clients. Provisioning MUST apply the template without exposing credential values through reads, audit records, or telemetry.
- **FR-010**: Hub MUST reconcile unpinned installations to newer approved same-major releases from the installed source, verifying each candidate before activation. Stack admins MUST be able to set, change, or clear a pin to an eligible version. Eligible major upgrades MUST require explicit installation. Routine installation of an already approved release MUST require no additional review.
- **FR-011**: Hub MUST audit submission, approval, revocation, installation, pin changes, and updates with actor or automation identity, plugin, version, and target stack when applicable. Operational telemetry MUST cover publication, approvals, installations, update lag, and pin coverage where telemetry is enabled.
- **FR-012**: Air-gapped deployments MUST support configured local sources and locally maintained trust without public connectivity or outbound plugin content or telemetry. The GA release MUST include operator documentation and an enablement guide.

### Key Entities *(include if feature involves data)*

- **Catalog release** — Plugin identifier, version, provenance, signature classification, distribution location, manifest summary, lifecycle state, approver, and optional template. Private releases belong to one account.
- **Account trust and source policy** — Account signing authority, trusted keys, registered artifact sources, and first-party designations. Public trust applies to public releases.
- **Stack installation** — Installed release and provenance, provisioning preference, deployment status, and optional version pin.
- **Shared configuration template** — Version-specific data-source defaults and protected credentials associated with a private catalog release.
- **Audit event** — Lifecycle action, actor or automation identity, release, target stack where applicable, and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 90 days of GA, at least 50% of Enterprise accounts publish one or more private plugins.
- **SC-002**: Median elapsed time from approval to a working installation on every eligible opted-in stack is under 10 minutes.
- **SC-003**: Adopting accounts report lower use of the instance-wide unsigned-plugin setting 90 days after enablement than at enablement, measured for the same cohort.
- **SC-004**: At least 90% of eligible unpinned installations reach the latest approved same-major release from their installed source within 48 hours of approval.
- **SC-005**: At least 90% of stack admins in preview usability sessions install an approved, preconfigured data source on their first attempt without assistance.

## Assumptions

- First-party designation is account-scoped. The PRD’s signed-only guarantee takes precedence over its unsigned legacy exception. Legacy first-party plugins qualify for Hub once signed and approved.
- The catalog previews nonsecret settings and credential presence. The PRD’s write-only credential guarantee applies to the shared template throughout its lifecycle.
- Account admins initiate key rotation on demand and control the overlap of trusted keys. A withdrawn key immediately becomes ineligible where the updated trust policy has been applied. Air-gapped operators maintain trust locally.
- Automatic updates stay within the installed major version and source. Approval starts provisioning for opted-in stacks that have yet to install the plugin. Existing installations follow the same pin and update rules during approval-triggered provisioning.
- Fleet provisioning uses a per-account concurrency limit. The default is to be sized during planning against the fleet rollout target and representative artifact-store capacity.
- Curators can revoke private releases. Author and curator permissions can be assigned independently. The account can choose who holds each permission.
- Dependencies include Grafana authorization, plugin verification and runtime behavior, secrets handling, and account-configured artifact storage. Public federation depends on upstream availability in connected deployments.
- Scope excludes public catalog hosting, marketplace billing, changes to plugin runtime isolation, and migration of existing instance-local plugins. The release process includes the scheduled pre-GA security review.
