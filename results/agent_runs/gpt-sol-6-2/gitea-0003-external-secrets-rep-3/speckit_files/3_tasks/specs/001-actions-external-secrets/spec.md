# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: No branch created. The checkout is at a detached HEAD.

**Created**: 2026-11-27

**Status**: Draft

**Input**: PRD v0.5, External Secret Backends & Rotation for Actions

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Use a backend secret in a trusted job (Priority: P1)

An organization owner connects a secret backend and grants access. A maintainer references the connection, path, and key in a workflow. A trusted job receives the masked value at startup.

**Why this priority**: Teams can run workflows with the backend as the source of truth.

**Independent Test**: Configure a connection and run a reusable workflow with two different service inputs and corresponding path grants.

**Acceptance Scenarios**

1. **Given** a healthy connection and matching grants, **when** each job evaluates its service input, **then** it receives the requested key from its own authorized path and the backend can attribute the read to the acting repository and environment.
2. **Given** a stored Actions secret and an external secret with the same display name, **when** jobs request each through its respective reference, **then** each receives the value from its selected source.
3. **Given** a denied destination or a non-owner attempting management, **when** the connection is saved through settings or programmatic management, **then** the operation is rejected. A configured destination that later becomes disallowed receives no further requests, including health checks.

### User Story 2 - Enforce repository, environment, and trigger boundaries (Priority: P1)

An owner grants workflows only the paths they need. A security reviewer can verify that untrusted jobs and other repositories receive no external values or credentials.

**Why this priority**: Connection access alone would grant more access than most jobs need.

**Independent Test**: Run authorized and denied jobs against the same connection and inspect backend audit and job results.

**Acceptance Scenarios**

1. **Given** an allowed repository and environment, **when** an input expands to an ungranted path or the backend denies the read, **then** the job fails before any workflow step runs and receives no external secrets. A path denied by Gitea is never read from the backend.
2. **Given** a completed or concurrent authorized job, **when** another job asks for the same reference, **then** the second job is independently authorized and receives no value or lease from the first job.
3. **Given** a fork pull request, **when** the workflow requests an external secret or passthrough, including through a rerun or reusable workflow, **then** the job receives no external value or backend credential and no secret read or credential issuance is attempted on its behalf.

### User Story 3 - Pick up rotation and manage leases (Priority: P1)

A platform operator rotates or revokes a secret in the backend. Later resolutions reflect that change, and leased credentials remain scoped to the job.

**Why this priority**: Teams need rotation and revocation to take effect without editing workflows or waiting for a cache to expire.

**Independent Test**: Rotate and revoke a test secret inside the reuse window and exercise an expiring dynamic credential.

**Acceptance Scenarios**

1. **Given** a prior resolution less than 60 seconds ago, **when** the backend rotates the latest version or revokes it before the next resolution is validated, **then** the next resolution returns the current authorized version or fails if no authorized value exists.
2. **Given** a job with a dynamic credential, **when** renewal succeeds, **then** the job may continue using its current lease. If renewal fails, Gitea stops the job by expiry, or initiates cancellation on confirmed revocation. On success, failure, or cancellation, Gitea requests release of the lease.

### User Story 4 - Give a trusted tool temporary backend access (Priority: P2)

A maintainer requests a temporary credential for a tool that must read directly from the backend. The organization owner decides which connections permit this.

**Why this priority**: Some tools require native backend access.

**Independent Test**: Enable passthrough on a supported connection and exercise allowed and denied reads using the issued credential.

**Acceptance Scenarios**

1. **Given** an eligible job and an opted-in connection, **when** the workflow requests passthrough for granted paths, **then** the backend issues a short-lived credential scoped to those paths, operations, and the acting identity. The backend rejects reads outside that scope.
2. **Given** passthrough is off or the backend cannot enforce the requested scope, **when** a job requests passthrough, **then** it fails before a workflow step runs and receives no credential.

### User Story 5 - Review backend activity (Priority: P2)

An organization owner monitors reachability and access. A maintainer can see which external references a job resolved.

**Why this priority**: Operators need to distinguish reachability, policy, and lease problems without exposing credentials.

**Independent Test**: Run successful, denied, and unavailable resolutions and review the management history and job summaries.

**Acceptance Scenarios**

1. **Given** a connection change and a mix of job outcomes, **when** an owner reviews audit history, **then** the changes and resolution outcomes are attributable without exposing values or credentials. The job summary identifies successful references for that job.
2. **Given** a backend becomes unreachable, **when** the next scheduled health check runs, **then** its recorded reachability changes and the time of the check is visible.

### Edge Cases

- Missing connection, invalid expanded path, absent key, backend denial, or unreachable backend fails the job before steps run, with a sanitized reason. A partially resolved job receives no external values, and any leases already issued enter cleanup.
- Environment-restricted grants deny jobs without an eligible, approved environment. Inputs may select a path but cannot supply the acting identity or eligibility.
- Retries and reruns are new job attempts with fresh authorization and resolution.
- If lease release fails, Gitea records the failure and retries while the lease remains valid. The backend enforces its expiration.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — External secrets MUST be disabled by default in 1.29 and explicitly enabled by an instance administrator. Existing Gitea Actions secrets remain available. External backends serve Actions jobs only.
- **FR-002** — With the feature enabled, organization owners MUST be able to list, create, update, and remove named connections and manage grants under **Org → Actions → Secret backends** and through the organization Actions management API. Each connection specifies the backend type, endpoint, and authentication method. Gitea MUST encrypt stored connection credentials with the instance secret key and keep them out of management responses and jobs.
- **FR-003** — Gitea MUST validate endpoints at save time and enforce instance outbound policy for every backend request it makes, including authentication, health checks, redirects, reads, renewals, and releases. Periodic health checks MUST record reachability and check time without reading workflow secrets.
- **FR-004** — Workflows MUST be able to explicitly reference a connection, backend path, and key for job-start resolution. The path MAY use job-start workflow context and inputs. Gitea MUST authorize the final backend path as interpreted by the provider after expansion and before reading it. A reference MUST select only the requested key for delivery.
- **FR-005** — Owners MUST be able to grant paths on a connection to all repositories in their organization or to selected repositories, with optional environment restrictions. Each reference MUST match an applicable grant. Gitea MUST use the repository and environment verified for the executing job and deny external access for fork pull requests and other triggers ineligible for Actions secrets.
- **FR-006** — For every read and passthrough grant, the backend MUST be able to enforce policy and audit access using the verified repository and environment. Connection authentication MAY establish trust for that operation. If the provider cannot enforce the acting scope, Gitea MUST deny access.
- **FR-007** — Gitea MUST deliver values and temporary credentials only to the requesting job, mask them before steps run, and exclude them from persistent secret storage, job records, audit events, summaries, and errors.
- **FR-008** — Gitea MAY reuse a static value for up to 60 seconds within a single job attempt only if current authorization and backend validity can be established before delivery. Every subsequent resolution MUST honor rotation, revocation, and policy changes effective at validation. If freshness cannot be established, Gitea MUST perform a fresh authorized read or fail closed. Dynamic values and leases MUST never be shared across jobs or reused after invalidation or expiry.
- **FR-009** — Gitea MUST obtain job-scoped leases for dynamic values, renew eligible leases while the job runs, and request release after completion, failure, or cancellation. If a lease is revoked, Gitea MUST initiate cancellation on confirmation. If a lease cannot be renewed, Gitea MUST stop the job by expiry. A new job attempt MUST resolve again.
- **FR-010** — Passthrough MUST require owner opt-in per connection and an explicit request from an eligible job for granted paths. The provider MUST enforce read-only access to those paths under the acting repository and environment, with a short-lived credential bound to the job's lifetime. Gitea MUST deny passthrough if the provider cannot enforce that scope or lifetime. It MUST mask the credential and request release at job termination.
- **FR-011** — Gitea MUST audit connection and policy changes and resolution attempts with actor or job identity, connection, path when available, result, reuse hit or miss where applicable, and lease lifecycle status. Authorized job viewers MUST see which references resolved. Operators MUST be able to measure organizations using the feature, resolution counts, reuse hit ratio, lease usage, and rotation-to-effect latency in controlled checks.

### Key Entities

- **Connection** — An organization-owned backend registration with a name, provider, endpoint, authentication settings, passthrough setting, and recorded health.
- **Usage grant** — The permitted backend paths for an organization repository scope and optional environment restriction.
- **External reference** — A job's explicit selection of connection, path, and key.
- **Job lease** — A provider-issued time-limited grant tied to one job attempt and its authorized scope.
- **Audit event** — A configuration, resolution, or lease event with attribution and outcome metadata.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a pilot exercise, at least 90% of participating owners and maintainers can connect a test backend and run a workflow using an external secret without copying it into Gitea or requiring staff intervention.
- **SC-002** — In acceptance checks, 100% of authorized reads are attributable in backend policy and audit to the expected repository and environment, and zero denied-path, unauthorized-environment, cross-job, cross-repository, or fork cases disclose a value or credential.
- **SC-003** — In every controlled rotation or revocation check, including changes less than 60 seconds after a read, the first resolution validated after the change returns the current authorized value or a denial. Zero stale values are delivered.
- **SC-004** — In every lease lifecycle check, the backend can confirm cleanup after normal completion or cancellation. During a simulated backend outage, the credential becomes unusable by its recorded expiry.
- **SC-005** — In acceptance checks, zero outbound requests reach blocked destinations and zero test values or credentials appear in persisted Gitea job records, logs, summaries, or audit history.

## Assumptions

- The 1.29 pilot supports HashiCorp Vault and AWS Secrets Manager. Azure Key Vault, GCP Secret Manager, and richer auditing are deferred to 1.30. AWS Secrets Manager is the selected cloud secret store, including secrets encrypted with AWS KMS.
- 1.29 follows the latest authorized version. Per-reference version pinning and its workflow interface are deferred to 1.30. A future pinned version must still honor revocation.
- The PRD's path, identity, isolation, and immediate freshness goals govern where its connection-wide identity and cache proposals conflict. The 60-second window is an upper bound for verified job-local reuse. A provider without a reliable way to prove current validity uses fresh reads. The release has no minimum reuse hit ratio.
- Immediate rotation applies to new deliveries as of backend validation. A job that already received a static value keeps that snapshot. The downstream service controls whether that value still works. Dynamic credential revocation governs the provider lease, and Gitea cancels when revocation is confirmed.
- Passthrough defaults to off. It is offered only for provider configurations that can enforce job-scoped expiration or revocation and path restrictions. Platform operators must configure the backend to trust and authorize the acting identity.
- Environment eligibility uses verified job context and applicable environment protections. Reusable workflows inherit the executing job's authorization and trigger restrictions.
- Prior art for explicit secret requests and backend-side identity restrictions comes from [GitLab external secrets](https://docs.gitlab.com/ci/secrets/) and [GitLab Vault roles](https://docs.gitlab.com/ci/secrets/hashicorp_vault/). Repository and environment identity and fork restrictions follow the precedents in [GitHub Actions identity](https://docs.github.com/en/actions/reference/security/oidc) and [GitHub Actions secret scopes](https://docs.github.com/en/enterprise-cloud%40latest/code-security/reference/secret-security/secret-types).
