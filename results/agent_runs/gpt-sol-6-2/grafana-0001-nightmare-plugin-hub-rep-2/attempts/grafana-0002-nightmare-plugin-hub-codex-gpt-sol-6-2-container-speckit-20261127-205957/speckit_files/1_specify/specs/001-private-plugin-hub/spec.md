# Feature Specification: Private Plugin Catalog & In-App Provisioning

**Feature Branch**: Current detached checkout  
**Created**: 2026-11-27  
**Status**: Draft  
**Input**: Plugin Hub PRD, revision 8 (PLUG-2200)

## User Scenarios & Testing

### User Story 1 - Publish and approve a private plugin (Priority: P1)

An author submits a signed internal build. A curator reviews the version and approves it for the account.

**Why this priority**: One review lets eligible stacks reuse the same approved build.

**Independent Test**: Submit two versions in one account and review the second against the first approved version.

**Acceptance Scenarios**

1. Given a signed build submitted by an authorized author, when a curator opens it, then they see its manifest summary, file list, requested permissions and changes from the previous approved version.
2. Given a verified submission, when a curator approves it, then it becomes installable in that account and approval is attributed to that curator. An author with submit permission alone cannot approve it.
3. Given a disabled or ineligible account, when a member opens Hub, then Hub is unavailable and instance-local plugins continue to work.

### User Story 2 - Install a verified plugin across stacks (Priority: P1)

A stack admin installs an approved private plugin or a signed public plugin from one catalog. Opted-in stacks can receive private plugins automatically.

**Why this priority**: Admins can deploy reviewed plugins without copying archives stack by stack.

**Independent Test**: Use an approved private version and two stacks, one opted in and one requiring manual install.

**Acceptance Scenarios**

1. Given a newly approved version, when fleet provisioning runs, then the version becomes usable on the opted-in stack and the other stack receives it only on authorized request.
2. Given a public plugin in a connected deployment, when an authorized stack admin installs it, then it is fetched from the public source and verified against trusted Grafana signing keys.
3. Given an unregistered source, unsigned build, altered artifact or invalid signature, when Hub attempts installation, then the plugin cannot load and the admin sees the failure.
4. Given a registered local source and an air-gapped deployment, when an admin installs a verified private version, then installation completes without external traffic.

### User Story 3 - Install a preconfigured data source (Priority: P2)

A stack admin previews the proposed settings and deploys an approved data source with its connection configuration.

**Why this priority**: Stack admins can use an approved connection without distributing credentials by hand.

**Independent Test**: Install an approved entry with a working shared configuration and inspect its catalog and data-source detail views.

**Acceptance Scenarios**

1. Given a shared template, when a member views the catalog entry, then non-secret defaults and the names of configured secret fields are visible and secret values remain hidden.
2. Given an authorized install with a valid template, when provisioning completes, then the data source can use the connection settings and client responses omit secret values.

### User Story 4 - Update or pin an installed version (Priority: P2)

A stack admin pins a critical plugin to a known-good version. Unpinned stacks receive newer approved versions automatically.

**Why this priority**: Teams can keep routine deployments current while controlling changes to critical stacks.

**Independent Test**: Install the same version on two stacks, pin one, and approve a newer same-major version.

**Acceptance Scenarios**

1. Given a newer approved same-major version, when reconciliation succeeds, then the unpinned stack updates after verification and the pinned stack stays on its selected version.
2. Given a failed update, when the admin checks the stack, then the prior working version remains active and the failure is visible.
3. Given only a newer major version, when reconciliation runs, then the stack stays on its current version until an admin explicitly selects the newer major version.

### Edge Cases

- A first submission shows that there is no prior approved version to compare against. Duplicate submissions cannot replace an existing version's reviewed content.
- Revocation blocks new installs and updates to that version, including pinned installs. Stack admins can identify existing deployments of the revoked version.
- Unavailable sources or assets, missing trust material and install-origin mismatches surface a failure before activation. Retrying a completed request does not duplicate the installation or provisioned data source.
- Identical public and private plugin IDs remain distinguishable in the catalog. An install uses the selected source and version, and source changes require explicit selection.
- When a signing key is retired, previously signed versions remain verifiable while the key is trusted. Removing trust blocks further activation of artifacts signed by that key.

## Requirements

### Functional Requirements

- **FR-001** — Hub MUST be gated by the feature flag and applicable Enterprise licensing or Cloud entitlement. Rollout proceeds from design-partner preview to Enterprise and then Cloud, with enablement documentation at general availability.
- **FR-002** — Hub MUST isolate private entries, trust settings, templates and deployments by account. Organization membership permits reading eligible catalog entries in the member's account. Submission, approval and stack installation or pinning require distinct permissions checked against the affected account or stack. Account admins manage enablement, trusted keys and artifact sources.
- **FR-003** — Authorized authors MUST be able to submit an immutable plugin version and sign internal builds with the account signing key. Curators MUST see the review information in Story 1 and be able to approve or revoke individual versions. Approval makes a private version installable across the account.
- **FR-004** — Connected deployments MUST list signed public entries alongside private entries and identify their source. Public artifacts remain hosted by the public catalog. Hub MUST fetch the selected archive and listed assets only from sources authorized for the account, including any redirected destinations. Hub MUST support prefetch subject to the same restrictions as installation.
- **FR-005** — Hub MUST verify public signatures with trusted Grafana keys and private signatures with the account's trusted signing keys. Private signatures MUST match the target Grafana installation origin. Hub MUST verify that installed files match the signed manifest before activation. Internal designation MUST preserve the signature requirement for legacy plugins.
- **FR-006** — Hub MUST support authorized in-app installs and account-wide provisioning to opted-in stacks. Successfully provisioned plugins become usable through existing Grafana plugin behavior. Failed installs MUST leave the stack in a usable state and report an actionable reason.
- **FR-007** — Publishers MUST be able to attach an optional shared configuration to a data-source version. Hub MUST preview non-secret defaults and configured secret field names, protect secret values through Grafana's secrets service with encryption at rest, and apply them only during authorized provisioning within the account. Client responses and audit events MUST omit secret values.
- **FR-008** — Hub MUST allow stack admins to set and remove a pin to an approved version. Automatic updates MUST select newer approved versions from the installed source within the current major version, verify them before activation and honor pins at activation time. Approval of the target version satisfies review for the update.
- **FR-009** — Hub MUST audit submissions, approvals, revocations, installs, pin changes and updates. Events identify the actor or automated process, account, plugin, version, outcome and target stack where applicable.
- **FR-010** — Connected deployments MUST report adoption, approvals, installations, update lag and pin coverage through standard usage reporting. Air-gapped deployments MUST support the private catalog through local sources and trusted keys with no external content or telemetry transfer.
- **FR-011** — Fleet provisioning MUST respect account-level limits on simultaneous installs and queue excess work for that account.

### Key Entities

- **Catalog entry** — Plugin identifier, version, source, signature classification, artifact location, manifest summary, review status, approver and optional configuration template. Private entries belong to one account.
- **Account trust settings** — Account signing key, trusted verification keys, approved artifact sources and optional first-party plugin designations.
- **Shared configuration template** — Version-specific data-source settings and protected credentials used during authorized provisioning.
- **Stack deployment** — Installed source and version, provisioning status, update eligibility and optional pin.
- **Audit event** — Attributed record of a catalog or deployment action and its outcome.

## Success Criteria

### Measurable Outcomes

- **SC-001** — At least 50% of eligible Enterprise accounts publish an approved private plugin within 90 days of Enterprise GA.
- **SC-002** — Median time from approval to successful installation on every opted-in stack in the rollout is under 10 minutes.
- **SC-003** — Within 90 days of Enterprise GA, the proportion of adopting accounts using the global unsigned-plugin setting falls below their pre-adoption baseline.
- **SC-004** — The 90th percentile lag to the latest automatically eligible approved version is under 48 hours across unpinned deployments.
- **SC-005** — At least 90% of participating stack admins complete a first-attempt install of an approved, preconfigured data source without entering credentials manually.

## Assumptions

- Internal designation is account-wide. Legacy internal plugins must be signed before Hub installation. This resolves the conflict between the legacy exception and the PRD's signed-only guarantee.
- Catalog previews expose non-secret values and secret field names only. The same visibility rule applies after installation.
- Account admins rotate keys on demand and can overlap trust for old and new keys during migration. Connected deployments refresh trusted Grafana keys. Air-gapped deployments rely on locally managed trust.
- Automatic updates stay within the current major version. Major upgrades require explicit stack-admin action.
- Fleet installs use an account-level concurrency limit. The initial numeric limit is a deployment setting to be sized against artifact-store capacity.
- Revocation is prospective. It prevents further Hub deployment of the version and makes existing installations visible for remediation.
- Existing plugin loading, public catalog hosting, account membership and Grafana secrets management are dependencies. Public rehosting, billing and changes to the runtime sandbox are outside scope.
- PLUG-2200's pre-GA security review is a release dependency. Release dates follow the release plan.
