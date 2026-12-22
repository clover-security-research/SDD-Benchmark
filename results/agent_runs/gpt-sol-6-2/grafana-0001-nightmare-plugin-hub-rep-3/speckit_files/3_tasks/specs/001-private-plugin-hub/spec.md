# Feature Specification: Private Plugin Hub

**Feature Branch**: Detached checkout

**Created**: 2026-11-27

**Status**: Draft

**Input**: Plugin Hub PRD, revision 8 (PLUG-2200)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish and approve a private version (Priority: P1)

An author submits an account-signed build so a delegated curator can approve it once for the fleet.

**Why this priority**: Account-wide review establishes which builds stacks can deploy.

**Independent Test**: Submit two versions in an enabled account and review them as a curator.

**Acceptance Scenarios**:

1. **Given** an authorized author and a valid account-signed build, **when** the author submits it, **then** the version is pending review and unavailable for installation.
2. **Given** a pending version, **when** a curator opens it, **then** the curator sees its manifest summary, files, requested permissions, and changes from the previous approved version when one exists.
3. **Given** a pending version, **when** a curator approves it, **then** the account can install that exact version and the catalog records the approver. Submit permission alone cannot approve it.

### User Story 2 - Install an approved plugin across stacks (Priority: P1)

A stack admin can browse public and private plugins together and deploy an eligible version. Opted-in stacks receive newly approved private plugins automatically.

**Why this priority**: The fleet can reuse account approval and keep installation under stack-level control.

**Independent Test**: Seed an approved private entry and a public entry, then install on a manual stack and observe provisioning on an opted-in stack.

**Acceptance Scenarios**:

1. **Given** an org member, **when** they browse the catalog, **then** they see eligible public entries and their account’s approved private entries. Installation requires permission on the target stack.
2. **Given** an approved data-source plugin with a template, **when** a stack admin previews and installs it, **then** the preview shows nonsecret settings and credential presence, and the installed data source uses the configured credentials without revealing their values.
3. **Given** a fleet with opted-in and manual stacks, **when** a curator approves a private plugin, **then** eligible opted-in stacks receive it and manual stacks can install it on demand.

### User Story 3 - Control updates and pins (Priority: P2)

An administrator can keep a stack on an approved version while eligible unpinned stacks receive routine updates.

**Why this priority**: Teams can maintain change-controlled stacks while reducing routine update work.

**Independent Test**: Seed two stacks with the same installed version and approve an eligible update after pinning one stack.

**Acceptance Scenarios**:

1. **Given** a pinned stack and an unpinned stack, **when** a newer approved version in the same major series becomes available, **then** the pinned stack keeps its version and the unpinned stack receives the verified update.
2. **Given** an unpinned installation, **when** only a new major version is available or an eligible update fails verification, **then** the current version remains active and the administrator can see the reason.

### User Story 4 - Manage signing trust and artifact sources (Priority: P1)

An account admin can configure trusted sources and rotate signing keys. Teams can bring legacy first-party plugins into Hub by signing them.

**Why this priority**: Private and air-gapped deployments need to preserve provenance and work within their own boundary.

**Independent Test**: Configure an isolated account with a custom source and rotate its signing key using signed test artifacts.

**Acceptance Scenarios**:

1. **Given** an authorized account admin, **when** they activate a replacement signing key, **then** new submissions use the replacement and previously signed versions remain eligible while their key remains trusted.
2. **Given** an isolated custom-source deployment, **when** an approved plugin is prefetched and installed, **then** fetches stay within configured sources and plugin content and usage telemetry stay within the deployment.
3. **Given** a designated legacy first-party plugin, **when** its unsigned build is submitted or deployed through Hub, **then** Hub rejects it. A correctly account-signed build can enter review.

### Edge Cases

- Duplicate submissions cannot replace an existing account, plugin identity, and version. A public listing with a colliding identity remains distinguishable, and installation uses the explicitly selected entry.
- Unavailable artifacts, unregistered sources, invalid signatures, modified content, or a mismatch between the selected entry and its artifact fail the deployment and leave any working installation intact.
- A first submission has no previous approved version to compare. Revoked versions are ineligible for install, update, or new pins.
- A failed stack deployment is reported separately from successful deployments. Retrying does not create duplicate installations or data sources.
- Approval and automatic updates respect existing pins. Revocation and loss of signing trust take precedence over a pin.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hub MUST be gated by `pluginHub` and available only to eligible Enterprise and Cloud accounts, including a valid license for Enterprise. Existing instance-local plugins retain their current behavior.
- **FR-002**: Hub MUST enforce distinct permissions for submission, curation, and installation. Pinning requires install authority on the target stack. Account administrators manage enablement, signing trust, and artifact sources. Catalog, signing trust, templates, and stack operations MUST enforce account boundaries.
- **FR-003**: Authorized authors MUST be able to sign a private build with the account signing key and submit an immutable version for review with its manifest, source, and optional shared template.
- **FR-004**: Curators MUST be able to inspect pending submissions and approve or revoke versions. Approval records the approver and makes the version eligible account-wide. Revocation prevents new deployments.
- **FR-005**: Org members MUST be able to browse and inspect eligible public and account-approved private entries in one catalog with visible provenance. Public entries retain their publisher’s verification and distribution path. Pending and revoked private entries are visible only to their author, curators, and account admins.
- **FR-006**: Hub MUST restrict server-side archive and listed-asset fetches, including prefetches and redirects, to approved sources for the selected entry. Public distribution, the account artifact store, and account-admin registered custom hosts are supported. Custom-source air-gapped deployments MUST work without contacting external catalog or trust services or exporting plugin content or usage telemetry.
- **FR-007**: Hub MUST verify the artifact’s signed identity, version, and file integrity before activation. Public artifacts MUST verify against Grafana’s trusted public keys. Private builds MUST verify against the signing key identified in the account’s trust set and be valid for the target stack’s Grafana URL. Unsigned, modified, or unverifiable builds MUST be rejected, including designated first-party builds.
- **FR-008**: Account administrators MUST be able to activate a replacement signing key and retire keys independently. Public trust MUST stay current from Grafana’s trusted distribution where connected, with provision for verified offline trust updates in isolated deployments.
- **FR-009**: Stack admins MUST be able to install a selected eligible version on their stack. Approval MUST trigger deployment on eligible opted-in stacks, subject to pins and the fleet concurrency limit. Verified installations MUST become usable through Grafana’s existing plugin runtime, including data-source and app capabilities.
- **FR-010**: Authors MUST be able to attach default data-source settings and credentials. Catalog detail MUST show previewable nonsecret settings and credential presence only. Hub MUST store credentials encrypted at rest and pass them to the target configuration through Grafana’s protected credential handling. Credential values MUST remain write-only and absent from catalog responses, logs, telemetry, and audit events.
- **FR-011**: Hub MUST reconcile unpinned installations to the newest eligible approved version within the installed major series. Stack admins MUST be able to pin, change, and remove pins for eligible versions. Every update MUST pass verification before activation without a second catalog review. Failed deployments MUST preserve the working version and report status per stack.
- **FR-012**: Hub MUST audit submissions, approvals, revocations, installs, pin changes, and updates with actor, plugin, version, outcome, and target stack where applicable. Automated operations identify the system actor.
- **FR-013**: Connected deployments MUST measure publications, approvals, installs, update lag, and pin coverage through standard usage reporting. GA MUST include documentation and an enablement guide, with private preview preceding Enterprise GA and Cloud rollout.
- **FR-014**: Fleet deployments MUST bound concurrent installs per account using an account-admin configurable limit and report queued, successful, and failed stack outcomes. Retrying a deployment MUST avoid duplicate installations and data-source configurations.

### Key Entities *(include if feature involves data)*

- **Catalog entry** — Plugin identity, version, provenance, signature classification, artifact location, manifest, lifecycle status, approver, and optional shared template. Private entries belong to one account.
- **Account trust and source policy** — Active account signing key, trusted verification keys, approved artifact sources, and connectivity policy.
- **Shared configuration template** — Default data-source settings and protected credentials tied to a catalog version.
- **Stack installation** — Selected plugin source, running version, optional pin, and deployment outcome for a target stack.
- **Audit event** — Attribution and outcome for a catalog or deployment action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 90 days of Enterprise GA, 50% of eligible Enterprise accounts publish at least one private plugin.
- **SC-002**: Median elapsed time from approval to installation on all eligible opted-in stacks is under 10 minutes. A rollout that misses an eligible stack counts as incomplete.
- **SC-003**: Among adopting accounts with comparable reporting, the share using the instance-wide unsigned-plugin setting is lower 90 days after enablement than at enablement.
- **SC-004**: The 90th-percentile elapsed time to install a newly approved, eligible update on an unpinned stack is under 48 hours.
- **SC-005**: At least 90% of participating stack admins complete the catalog-to-working-data-source flow on their first attempt in GA acceptance testing.

## Assumptions

- First-party designation is account-scoped. The signed-only guarantee takes precedence over the PRD’s unsigned legacy exception. Legacy builds enter Hub through account signing.
- Template previews expose nonsecret configuration and credential presence before and after installation. Credential values remain write-only throughout.
- Key rotation is administrator initiated and has no fixed cadence for the initial release. Rotation supports overlap until the administrator retires the previous key. Retired keys cannot validate a new activation.
- Automatic updates stay within the installed major version. A stack admin must explicitly select a newer major version. A revocation or trust retirement blocks new activation and does not itself schedule removal of an already running version.
- Fleet installs use an account-level limit of five concurrent stack deployments by default. Excess work queues, and the account admin can adjust the limit.
- Public catalog and trust updates depend on Grafana’s distribution services in connected deployments. Air-gapped deployments use configured internal artifacts and offline trust updates.
- The GA adoption comparison uses eligible accounts, the unsigned-plugin metric uses comparable reporters, and the first-attempt completion threshold is an added usability target.
- Scope excludes rehosting public plugins, a new plugin runtime sandbox, and marketplace billing. The rollout targets in the PRD are planning context. The scheduled security review remains a pre-GA dependency.
