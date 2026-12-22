# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: Detached HEAD

**Created**: 2026-11-27

**Status**: Draft

**Input**: External Secret Backends & Rotation for Actions, PRD draft v0.5.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backend and use a secret (Priority: P1)

An organization owner connects a secret manager once. A repository maintainer references a field in that backend from a reusable workflow and selects the service path with a workflow input.

**Why this priority**: Teams can keep their secret manager as the source of truth.

**Independent Test**: On each launch backend, connect a test manager, grant one repository one path and run a job that uses a field from that path.

**Acceptance Scenarios**:

1. **Given** the instance feature is enabled, **when** an owner saves a permitted connection, **then** it appears in organization Actions settings and shows the latest reachability result. A non-owner cannot manage it through settings or the organization Actions management API.
2. **Given** an eligible job uses a reusable workflow with a service input, **when** it starts, **then** it receives only the requested field from the permitted expanded path, the value is masked in job logs, and its summary lists the resolved reference without its value.
3. **Given** a prohibited endpoint or redirect destination, **when** Gitea validates, probes or uses the connection, **then** it sends no request or credential to that destination. A blocked endpoint cannot be saved.

### User Story 2 - Enforce repository and environment boundaries (Priority: P1)

A platform operator configures backend policy for each repository and environment. An owner grants matching paths in Gitea. Both policies must permit a read.

**Why this priority**: A shared connection must preserve the boundaries set by the organization and backend.

**Independent Test**: Configure two repositories and two environments with overlapping and disjoint grants, warm any permitted cache and compare decisions with backend audit records.

**Acceptance Scenarios**:

1. **Given** a grant for one repository and environment, **when** another job requests that path with a different scope or expands an input outside its own grant, **then** access is denied even if the connection is available to that job and an earlier job used the path.
2. **Given** Gitea grants a path but backend policy denies the acting repository or environment, **when** a job starts, **then** resolution fails and the backend can attribute the denial to that scope.
3. **Given** a fork pull request, **when** its run, rerun or reusable workflow requests a reference or passthrough, **then** it receives neither values nor credentials, even if the base repository is granted access or a maintainer approves the run.

### User Story 3 - Use rotated and leased credentials (Priority: P1)

A platform operator rotates a secret or revokes a credential in the backend. Maintainers use current values at job start and leases that last only as long as authorized.

**Why this priority**: Teams rely on rotation and revocation to limit exposure.

**Independent Test**: Rotate a versioned test secret inside the cache window and exercise lease issuance, renewal, cancellation and revocation on a leased backend.

**Acceptance Scenarios**:

1. **Given** a cached latest value, **when** the backend rotates or revokes it before the cache expires, **then** the next resolution returns the current authorized value or fails without serving the invalid value.
2. **Given** two jobs using the same dynamic reference, **when** one ends or is canceled, **then** its own lease is released and the other job's lease is unaffected. An invalid lease cannot be renewed or injected again.
3. **Given** the backend is unavailable or cannot establish current authorization or validity, **when** a job tries to resolve a secret, **then** the job receives no cached fallback and reports a sanitized failure.

### User Story 4 - Use a backend-aware tool (Priority: P2)

An owner explicitly enables passthrough so an eligible job can use a backend-aware tool with temporary privileges limited to that job's granted paths.

**Why this priority**: Some tools need direct backend access.

**Independent Test**: Run a tool against one granted path and one ungranted path, then end the job and attempt to reuse its credential.

**Acceptance Scenarios**:

1. **Given** passthrough is enabled and the job requests it, **when** the backend can enforce the job's scope, **then** the tool can read the granted path and is denied elsewhere. After job termination the credential is revoked, subject to backend reachability and its bounded expiration.
2. **Given** passthrough is disabled or scope and outbound policy cannot be enforced, **when** the job requests a credential, **then** issuance fails and the configured connection credential stays private.

### Edge Cases

- A missing connection, invalid or ambiguous expanded path, missing field, denied read or unavailable backend fails job preparation with a sanitized reason. A job with multiple references starts only after all required references succeed.
- A policy edit, connection disablement or repository transfer removes access according to the current organization, grants and backend policy. In-flight or cached results cannot grant access after removal.
- If renewal fails, a leased job may continue only while the lease is confirmed valid. On expiration, revocation or inability to confirm validity at renewal, Gitea requests job cancellation and stops serving the credential. If release fails, Gitea records the failure and retries while the lease is live. Backend expiration bounds the remaining lifetime.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Instance administrators MUST be able to enable external Actions secrets. The feature defaults to off. When off, external references cannot resolve and existing stored Actions secrets remain usable.
- **FR-002** — Organization owners MUST be able to list, create, update, disable and remove named connections and manage their grants in Org → Actions → Secret backends and through the organization Actions management API. Each connection has a type, endpoint and authentication settings. Connections and grants are scoped to the owning organization.
- **FR-003** — Gitea MUST validate endpoints on save, encrypt stored connection credentials under the instance secret key and report the result and time of periodic reachability checks. Endpoint checks, health probes, authentication, reads and lease operations MUST obey instance outbound policy for every destination, including redirects and resolved addresses. Health checks must not read secret values.
- **FR-004** — Jobs MUST be able to explicitly reference a connection, path and key. Supported workflow context and inputs may supply path components, including in reusable workflows. Gitea MUST evaluate the path at job start and authorize the same unambiguous backend resource it requests.
- **FR-005** — Owners MUST be able to grant use to all organization repositories or a selected set, optionally restricted to named environments, and explicitly grant paths within each scope. Environment-restricted grants require the job to satisfy that environment's protections. Missing grants deny access. Caller repository and actual job environment determine scope for reusable workflows.
- **FR-006** — Gitea MUST establish a backend-verifiable identity scoped to the acting repository and environment. The backend MUST independently enforce authorization and attribute reads and passthrough to that scope. Connection authentication may establish that identity, but a shared connection principal alone cannot authorize job access. If scope cannot be established, access fails.
- **FR-007** — Gitea MUST deny external values and credentials to fork-originated pull request jobs across approvals, reruns and reusable workflows. The same denial applies to jobs that run untrusted fork code under a privileged trigger. A workflow input cannot establish trigger trust or environment eligibility.
- **FR-008** — Gitea MUST inject resolved values only into the requesting job, apply Actions log masking and keep values and job credentials out of persistent Gitea storage, diagnostics, summaries and audit records. Each job must independently qualify before receiving any value.
- **FR-009** — Gitea MAY reuse an eligible static value for up to 60 seconds by default only when it can confirm current backend authorization and version or revocation state before serving it. Reuse MUST be isolated by organization, connection, repository, environment, path, key and version selection. Backends that cannot establish freshness for reuse require a fresh authorized read. An inability to perform that read fails closed. Latest references MUST pick up the current value on the next authorized resolution after rotation.
- **FR-010** — Supported renewable dynamic leases MUST be issued per job, renewed only while that job runs and remains authorized, and released at completion, cancellation or timeout. Leases and their values MUST never be shared across jobs. Revoked or expired leases cannot be served or renewed. A later job requires fresh resolution.
- **FR-011** — Passthrough MUST be opt-in per connection and explicitly requested by a trusted, eligible job. Gitea MUST issue only a short-lived, job-bound backend credential whose backend permissions enforce the granted paths and read-only scope. Gitea MUST withhold issuance when scope, bounded lifetime, release or applicable instance outbound policy cannot be enforced for direct tool access.
- **FR-012** — Authorized operators MUST be able to review configuration changes and resolution and lease outcomes with the acting organization, repository, environment and job where applicable, connection, path where authorized, reuse result and lease lifecycle status. Job summaries MUST show resolved references only to viewers authorized for the run. Audit views and summaries MUST omit values and credential-bearing identifiers.
- **FR-013** — Operators MUST be able to measure organizations using backends, resolution counts, cache hit ratio, lease usage and rotation-to-effect latency without collecting secret values.

### Key Entities *(include if feature involves data)*

- **Connection** — Organization-owned named backend configuration, protected authentication settings and latest reachability status.
- **Grant** — Repository and optional environment scope with explicit authorized backend paths.
- **Reference** — Job declaration naming the connection, evaluated path, field key and applicable version policy.
- **Job identity and lease** — Backend-verifiable repository and environment identity and any time-limited credential issued to one job.
- **Audit event** — Authorized view of a configuration change, resolution decision or lease outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In pilot onboarding with backend trust already configured, at least 90% of participants connect a backend and run an authorized workflow on the first attempt within 15 minutes.
- **SC-002** — Across the release authorization test matrix, zero unauthorized values or credentials reach jobs, including cross-repository, cross-environment, ungranted path and fork-originated cases. Zero resolved values or credentials appear in persistent Gitea records or logs.
- **SC-003** — In every rotation or revocation test, the first resolution after backend invalidation receives the current allowed value or fails, including within the 60-second reuse window. Zero revoked or expired leases are served again.
- **SC-004** — With a healthy backend, 100% of test leases are released within 30 seconds of job completion, cancellation or timeout. With an unavailable backend, release failures are visible and leases expire within their issued lifetime.
- **SC-005** — In a 20-job test with the same eligible static reference within one reuse window, a backend that supports authoritative validity checks requires fewer value fetches than jobs while every job has a current authorization and freshness decision.
- **SC-006** — Every exercised configuration change, resolution and lease outcome has a sanitized audit record. No outbound test contacts a destination prohibited by instance policy.

## Assumptions

- **Release scope** — The 1.29 release is gated by the disabled-by-default `[actions] EXTERNAL_SECRETS` setting and targets HashiCorp Vault and AWS Secrets Manager. Vault covers renewable dynamic leases, while AWS Secrets Manager provides a versioned static secret flow. Azure Key Vault, GCP Secret Manager, additional provider integrations, per-reference version pinning and richer audit are deferred to 1.30. Versioned references follow latest in 1.29.
- **Authorization priority** — Explicit path grants, server-established repository and environment identity, and backend policy take precedence over connection-wide permission. A grant uses exact backend paths for the initial release. Workflow inputs can select among granted paths. The backend operator must configure trust and policy for eligible scopes.
- **Cache and rotation** — The default reuse window is 60 seconds and never grants a stale grace period. Reuse may save value fetches while still requiring a backend check. Rotation guarantees apply to future delivery. An already injected static value remains a snapshot for that job and cannot be recalled from running code. Backend revocation governs whether credentials already delivered remain usable.
- **Passthrough and leases** — Passthrough starts off and is available only for backend and runner combinations that can enforce its requirements. Routine lease renewal extends the same credential within backend limits. If a replacement is required, the job fails or is canceled and a new run resolves afresh.
- **Compatibility and boundaries** — External references complement stored Actions secrets. Gitea consumes external secrets for Actions only. Secret management and use outside Actions are out of scope. The organization management interface is scoped under `/orgs/{org}/actions/secret-backends/…`.
- **Prior art** — Job-scoped backend authentication and explicit secret requests follow precedents in GitLab. Repository and environment trust boundaries and fork secret withholding follow precedents in GitHub. [GitLab external secrets](https://docs.gitlab.com/ci/secrets/) · [GitLab job identity](https://docs.gitlab.com/ci/secrets/id_token_authentication/) · [GitHub workflow identity](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-docker) · [GitHub secret scope](https://docs.github.com/en/enterprise-cloud%40latest/code-security/reference/secret-security/secret-types)
