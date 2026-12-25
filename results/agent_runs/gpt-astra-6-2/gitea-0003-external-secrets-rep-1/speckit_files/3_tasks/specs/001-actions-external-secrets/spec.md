# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft for release 1.29  
**Input**: External Secret Backends & Rotation for Actions, PRD v0.5

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run a workflow with a granted secret (Priority: P1)

Sofia connects her organization's backend once. Ravi uses the same deployment workflow for two services by supplying the service name as an input.

**Why this priority**: Maintainers can deploy without copying passwords into Gitea.

**Independent Test**: Connect a test backend, grant one service path, and run the workflow with each service name.

**Acceptance Scenarios**

1. **Given** a trusted job with a grant for its service, **when** it starts, **then** its deployment step receives the requested field and the log masks its value.
2. **Given** the same workflow and a different service input, **when** the final path falls outside the grant, **then** Gitea refuses the read before contacting the backend for that secret and starts no steps.
3. **Given** two repositories with access to a connection, **when** Dana grants backend access to only one, **then** only that repository can read, and Dana can distinguish both callers in the backend audit.

### User Story 2 - Rotate or withdraw access between reads (Priority: P1)

Dana rotates a password or revokes a lease while deployment jobs are queued or running.

**Why this priority**: Backend changes must take effect even during the reuse window.

**Independent Test**: Resolve a reference, change its value or revoke access, then request it again before the reuse window expires.

**Acceptance Scenarios**

1. **Given** a successful read, **when** the backend rotates the current version, **then** the first subsequent resolution delivers the replacement or fails closed if freshness cannot be established.
2. **Given** a leased credential, **when** the backend revokes it, **then** subsequent resolutions and renewals cannot return or extend it.
3. **Given** concurrent jobs requesting the same dynamic credential, **when** one is cancelled, **then** its lease is released and the other job retains its own independent lease.

### User Story 3 - Use backend-aware tools in a trusted job (Priority: P2)

Ravi's deployment tool needs to read a secret directly. Sofia permits this explicitly for the connection.

**Why this priority**: Direct access supports tools that require a backend credential.

**Independent Test**: Request the same tool credential in an authorized deployment and a fork pull request.

**Acceptance Scenarios**

1. **Given** an eligible job and enabled passthrough, **when** the tool requests a credential, **then** it can read only the requested and granted secrets, and access ends with the job.
2. **Given** a fork pull request targeting the permitted environment, **when** it requests either form of access, **then** no secret read or token issuance occurs, including on rerun.
3. **Given** a trusted job with read permission only, **when** it requests passthrough on a connection with passthrough disabled, **then** the request fails before any token is issued.

### User Story 4 - Diagnose a failed deployment (Priority: P2)

Mina checks the job summary, Dana checks backend access records, and Sofia checks connection health.

**Why this priority**: Operators need to distinguish connectivity problems from a denied grant without seeing credentials.

**Independent Test**: Compare a denied job with one whose permitted backend is unreachable.

**Acceptance Scenarios**

1. **Given** a denied reference, **when** an authorized reviewer opens the job summary, **then** they see the reference and denial outcome without secret material.
2. **Given** an unreachable endpoint, **when** its periodic status check completes, **then** the owner sees the failed reachability result and check time.

### Edge Cases

- A missing field, unknown connection, ambiguous path, unavailable backend or failure partway through resolving several references stops the job before its first step. Release any leases already obtained.
- A job without an environment cannot satisfy an environment-specific grant. A reusable workflow inherits the calling job's restrictions.
- A changed destination, including a redirect or a newly resolved address, must pass the instance's current outbound policy before any contact or credential transfer.
- A previously delivered static password cannot be recalled from a running process. Its continued acceptance is controlled by the consuming service. Gitea must never deliver it again after invalidation.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Release 1.29 MUST require instance opt-in through `[actions] EXTERNAL_SECRETS` (default false). While disabled, external references and passthrough are unavailable and no backend calls occur. Existing Actions secrets continue to work.
- **FR-002** — Only org owners may create, inspect, update or remove connections and grants through Org → Actions → Secret backends or the corresponding management interface under `/orgs/{org}/actions/secret-backends/…`. A connection has an org-unique name, provider type, endpoint and provider-appropriate authentication method. Gitea MUST protect stored authentication material with `SECRET_KEY` and never return it on inspection.
- **FR-003** — Gitea MUST validate the endpoint at save time and enforce the instance network policy on every outbound backend operation, including health, authentication, reads, renewal and release. Owners can see periodic status-check reachability and timestamp independently of read authorization.
- **FR-004** — Owners MUST be able to grant exact secret paths and keys to all repositories in their org or a selected set, optionally restricted to named environments. No matching grant means denial. Removing a grant or connection must prevent further use, including reuse, renewal and direct access.
- **FR-005** — A workflow can name a connection, path and key using a reference such as `${{ secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password') }}`. Gitea MUST evaluate workflow context and inputs at job start, then authorize the unambiguous backend path and key under the actual job's org, repository and environment. Inputs cannot select the acting identity or expand a grant.
- **FR-006** — The connection credential establishes trust. Every read MUST use an identity the backend can independently authorize and audit for the acting repository and environment. If the provider cannot enforce that distinction, deny the read. Backend denial always prevails.
- **FR-007** — Before resolving values, checking cached values or issuing credentials, Gitea MUST verify the job's trusted origin. Jobs originating from fork pull requests or executing untrusted fork content receive neither values nor backend credentials, including through a trusted caller, approval or rerun.
- **FR-008** — Only the requesting job attempt may receive its resolved values. Gitea MUST mask values and issued credentials in logs and keep them out of durable job records, summaries, audit data and its own secret store. Connection authentication material never reaches the runner.
- **FR-009** — Within one job attempt, identical references may reuse a value for up to the configured TTL (default 60 seconds), bounded by lease expiry. Reuse MUST require current authorization and authoritative evidence that the value is still valid. Otherwise resolve afresh or fail. No value, token or lease may be reused across job attempts.
- **FR-010** — For leased secrets, request a job-specific lease, renew only while the job remains active and authorized, and release on success, failure or cancellation. On loss of renewal stop dependent execution before expiry. On failed release retry while the lease remains live and report the outstanding cleanup.
- **FR-011** — Latest references MUST follow backend rotation on the next resolution, even inside the TTL. Revoked, expired or deleted versions are ineligible immediately. After TTL or lease expiry a new read is required.
- **FR-012** — Passthrough MUST require explicit owner opt-in and a trusted, authorized job. Its short-lived credential must be job-specific, read-only, restricted by the backend to the requested and granted paths and keys, and invalid at job end or withdrawal of access. Deny issuance if the backend cannot enforce these limits.
- **FR-013** — Record configuration changes with actor, time and affected connection or grant. Record resolution attempts with job, repository, environment, connection, path, key, outcome, cache hit/miss and lease lifecycle where applicable. Job summaries identify the job's references and outcomes. Audit records must omit credential-bearing lease identifiers.
- **FR-014** — Operators MUST be able to measure participating organizations, reference resolutions, cache hit ratio, lease usage and elapsed time from a known rotation to its first subsequent effective resolution.

### Key Entities

- **Connection** — An organization's named trust relationship with one external provider, including its health and passthrough setting.
- **Grant** — The repositories, environments and secret fields the owner permits on a connection.
- **Reference** — The workflow's request for one field at a backend path. A job can use several references.
- **Job lease** — Time-limited authority for one job attempt, with an expiry and a release outcome.
- **Resolution event** — A value-free record linking the requesting job and reference to a decision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In pilot acceptance, a maintainer deploys two permitted services with one reusable workflow and zero manually copied secret values.
- **SC-002** — Across acceptance runs on both launch providers, zero unauthorized fields or credentials reach an ungranted repository, environment, job attempt or fork. Every backend read is attributable to the correct repository and environment.
- **SC-003** — Across rotation and revocation trials inside and outside the reuse window, zero resolutions deliver an invalidated value. With a reachable provider and a valid replacement, the first post-rotation request returns the replacement.
- **SC-004** — For each supported leased or direct-access mode, all tested job termination paths end job access. No credential material appears in inspected logs, summaries, audit or durable job records.
- **SC-005** — Using health, summary and audit records alone, a pilot reviewer correctly distinguishes a denied grant, an unreachable backend and a successful resolution in all three trial jobs.

## Assumptions

- Release 1.29 targets Vault (including the internal pilot) and AWS Secrets Manager with AWS KMS-backed secrets. Assume Vault AppRole and an AWS IAM role as the respective connection trust methods. Azure Key Vault, GCP Secret Manager and richer audit are later-release work. Gitea consumes secrets for Actions only. Backend administrators retain responsibility for secret creation and rotation.
- Release 1.29 follows latest. Per-reference selection of an explicit version is deferred to 1.30. A future pin identifies an exact version, fails if invalidated and never silently advances.
- Isolation, immediate invalidation and backend-side authorization take precedence over the PRD's proposed shared cache and connection-wide identity. Sixty seconds limits reuse time only. Providers without authoritative freshness evidence require a fresh read.
- Passthrough defaults off. Support for a mode depends on the configured provider's ability to enforce its complete scope and lifetime. Regular masked reads remain available where direct access cannot meet those conditions.
- Prior art informing the identity and grant decisions includes repository/environment claims in GitHub Actions and project-bound roles with path policies in GitLab CI. [GitHub Actions workload identity](https://docs.github.com/en/actions/concepts/security/openid-connect) · [GitLab Vault integration](https://docs.gitlab.com/ci/secrets/hashicorp_vault/)
