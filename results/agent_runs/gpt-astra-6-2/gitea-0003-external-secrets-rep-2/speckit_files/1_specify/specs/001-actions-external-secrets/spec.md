# Feature Specification: External secret backends and rotation for Actions

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: External Secret Backends & Rotation for Actions, PRD v0.5. Target release 1.29.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deploy with a secret kept in Vault (Priority: P1)

Ravi runs a reusable deployment workflow for several services. Each job names its service and receives only the password its repository and deployment environment may use.

**Why this priority**: Maintainers can stop copying passwords into Actions while the platform team retains control over each read.

**Independent Test**: Give a deployment repository access to one service path. Run the same workflow with that service and with a different service.

**Acceptance Scenarios**

1. **Given** a trusted job granted the payments path in production, **when** its service input selects payments, **then** the job receives the password field at startup, its log masks the value, and the backend audit identifies the repository and production environment.
2. **Given** the same workflow and connection, **when** an input selects a different path or the run lacks its required environment approval, **then** no secret is fetched or delivered and no job step starts.
3. **Given** a fork pull request, **when** its workflow requests a value or direct backend access, including through a reusable workflow or rerun, **then** neither is issued and no secret read occurs.

### User Story 2 - Connect a backend and grant access (Priority: P1)

Sofia connects her organization's backend once. Dana limits access at the backend and can distinguish deployments by repository and environment.

**Why this priority**: Both administrators must be able to enforce their respective access decisions.

**Independent Test**: Configure a connection as an owner, inspect its health, and repeat a policy change as a repository maintainer.

**Acceptance Scenarios**

1. **Given** an enabled instance, **when** Sofia saves a permitted endpoint and credentials, **then** she can grant specific paths, see the last health check time and result, and replace the credential without reading it back.
2. **Given** a repository maintainer, **when** they try to change grants through settings or the management API, **then** both deny the change.
3. **Given** Gitea grants two repositories the same path, **when** Dana denies one at the backend, **then** only the other can resolve it, including when a copy was recently fetched.

### User Story 3 - Rotate or revoke a credential during a run (Priority: P1)

Dana rotates a password or revokes a deployment lease without waiting for a Gitea cache to expire.

**Why this priority**: A backend decision must take effect on the next resolution.

**Independent Test**: Rotate a value between resolutions within 60 seconds, then revoke access and resolve again.

**Acceptance Scenarios**

1. **Given** a recently resolved reference, **when** the backend changes its current version, **then** the next resolution returns the new value. After revocation the same request fails.
2. **Given** two concurrent jobs requesting dynamic credentials for the same path, **when** one is cancelled, **then** its lease is released and the other job can continue under its own lease.
3. **Given** a running job, **when** its required lease cannot be renewed before expiry, **then** the job stops using that lease and reports a credential failure without exposing the credential.

### User Story 4 - Authorize a tool and review its access (Priority: P2)

Ravi uses a deployment tool that reads the backend directly. Mina can verify its authority and review the run without seeing credentials.

**Why this priority**: Direct access supports tools that cannot consume an injected value and requires a separately enforceable grant.

**Independent Test**: Run the tool with direct access disabled and enabled for one path, then compare its backend permissions and the job summaries.

**Acceptance Scenarios**

1. **Given** ordinary read permission, **when** the job requests passthrough, **then** it is denied until Sofia explicitly grants it for that scope.
2. **Given** passthrough permission, **when** the tool uses the issued credential, **then** the backend permits only its granted reads, attributes them to the job's repository and environment, and rejects further use after the job ends.
3. **Given** successful and denied requests, **when** Mina reviews the authorized audit trail, **then** she can identify the job, reference, decision and lease outcome without access to secret material.

### Edge Cases

- An absent input, ambiguous path, missing key, unknown connection or unavailable backend fails the required reference. Partial resolution releases acquired leases before any step receives values.
- A queued job or retry uses the current grants and the originating run's trust context. A trusted user approving a fork run does not make its code trusted.
- If an endpoint changes address or redirects between checks, every actual destination must still satisfy instance policy before any connection or credential transmission.
- If the backend is unreachable during cleanup, stop renewal, record the outstanding release and retry until released or expired. Direct access requires a backend capable of enforcing the job-end boundary.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: External backends must default to disabled under `[actions] EXTERNAL_SECRETS = false`. With the feature disabled, external requests cannot issue credentials or initiate backend calls. Workflows using stored Actions secrets continue to work.
- **FR-002**: Only organization owners may create, inspect configuration, update or remove connections and grants through Org → Actions → Secret backends and the corresponding management endpoints under `/orgs/{org}/actions/secret-backends/`. Removal withdraws all grants.
- **FR-003**: A connection must name its organization-local identifier, provider, endpoint and provider authentication method. Protect saved authentication material with Gitea's `SECRET_KEY`. Neither workflows nor management responses may retrieve that material.
- **FR-004**: Validate endpoints on save. Enforce instance outbound policy on every call, including periodic status checks, authentication, reads, renewals and releases. Record reachability and check time independently of permission to read secrets.
- **FR-005**: Owners must grant exact backend paths and permitted keys to all organization repositories or selected repositories, optionally restricted to named deployment environments. With no matching grant, deny access. Evaluate the final unambiguous backend resource after substitution, before any read. Workflow inputs cannot select the acting identity or confer an environment approval.
- **FR-006**: At job start resolve explicitly requested references of the form `${{ secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password') }}`. Use the job's workflow context and inputs for the path. Deliver each selected field only to the requesting job as a masked secret. Never persist resolved values or issued tokens in Gitea, including job records, diagnostics and summaries.
- **FR-007**: Every backend read must use authority attributable to the verified acting repository and environment, including an explicit absence of environment. The connection credential establishes trust. The backend must independently enforce that workload's rights. Deny if the provider cannot enforce or distinguish the required identity.
- **FR-008**: Reject external resolution and passthrough before contacting the backend for untrusted runs, including fork-origin code executed in a base-repository context. Apply the same decision to retries and called workflows.
- **FR-009**: A job may reuse its own resolved reference for at most the configured cache lifetime (default 60 seconds), within its lease lifetime and only while current authorization and validity are established. A valid hit can skip fetching the value again. Never share values, tokens or leases between job attempts, even within a repository.
- **FR-010**: Follow the backend's current version on each resolution. Invalidation overrides remaining cache and lease time. If freshness cannot be established, obtain an authoritative current result or deny delivery. Lease or cache expiry requires fresh resolution before further delivery.
- **FR-011**: Request a job-specific lease where supported, renew only for the active authorized job, and release on success, failure or cancellation. Denied renewal or revocation must prevent further delivery and renewal. End a job that loses a required dynamic credential.
- **FR-012**: Passthrough requires explicit owner opt-in and a trusted job's request. Issue only a short-lived, job-bound backend credential limited to the intersection of requested resources, current grants and backend rights. Deny if field limits, revocation, job termination or any other grant boundary cannot be enforced by the backend.
- **FR-013**: Audit connection and policy changes with actor, time and affected scope. Record resolutions and denials with job, connection, authorized reference metadata, result, cache hit or miss where applicable, and lease events. Job summaries list the job's resolved references. Restrict visibility to authorized viewers and exclude sensitive inputs, values, tokens and usable lease handles.
- **FR-014**: Operators must be able to measure participating organizations, references resolved, cache hit ratio, lease usage and elapsed time from backend rotation to the first subsequent resolution serving the new version.

### Key Entities

- **Connection** — An organization-owned backend endpoint, authentication material, reachability record and passthrough setting.
- **Grant** — A connection's permitted repository, environment, paths, keys and mode of access.
- **Reference** — A workflow request naming a connection, service-dependent path and key.
- **Job attempt and lease** — One execution with verified origin, repository and environment, and any time-limited authority it receives.
- **Audit event** — A configuration decision, resolution or lease transition attributable to an actor or job.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the pilot, a maintainer deploys two authorized services with one reusable workflow, entering zero secret values into Gitea. Both receive the correct field and neither value appears in retained run records.
- **SC-002**: Across both launch providers, every tested out-of-scope path, repository, environment and fork request yields zero values and zero tokens. Backend reviewers can distinguish every authorized repository/environment pair.
- **SC-003**: In rotation trials both inside and outside the 60-second default, zero resolutions after invalidation serve the previous value. The first request after revocation is denied.
- **SC-004**: Two simultaneous jobs and a retry have zero shared leases or cached values. A reviewer can trace issuance and closure for each leased job, including cancellations.
- **SC-005**: An owner can identify a failed health check and a reviewer can account for each reference in a pilot run using only status and audit records. Across endpoint-policy trials, blocked destinations receive zero calls.

## Assumptions

- Release 1.29 targets HashiCorp Vault (AppRole) and AWS Secrets Manager (IAM role, including KMS-protected secrets). Vault is the internal pilot. Azure Key Vault, GCP Secret Manager and their authentication options, richer audit and explicit version pinning are deferred to 1.30. Release 1.29 always follows latest. Secret administration at the provider and non-Actions consumers are outside scope.
- The PRD's isolation and attribution goals govern reuse and identity. A connection establishes trust for a workload-scoped read. A 60-second lifetime is an upper bound for same-job reuse, never proof of freshness. Providers without reliable invalidation must validate with the backend before reuse or bypass the cache.
- Rotation governs subsequent deliveries. A static value already delivered to a process cannot be recalled by Gitea. The issuing service controls whether that value still works. Dynamic credentials depend on backend revocation and expiry.
- Passthrough defaults off. Each provider and deployment must demonstrate enforceable scope and lifetime before enabling it. The instance operator supplies outbound policy and the backend administrator supplies workload trust, grants and authoritative current-version information.
- The workload identity and explicit job request assumptions draw on [GitHub Actions workload identity](https://docs.github.com/en/actions/concepts/security/openid-connect) and [GitLab CI/CD external secrets](https://docs.gitlab.com/ci/secrets/).
