# Feature Specification: Actions External Secret Backends

**Feature Branch**: `001-actions-external-secrets` (no branch created; no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "External Secret Backends & Rotation for Actions" (Draft v0.5, 21 November 2026). Tracking: #28190, #22142. Target release 1.29.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Use an external secret in a workflow job (Priority: P1)

A repository maintainer references a secret that lives in an organization's external secret backend directly from a workflow. When the job starts, the value is resolved from the backend, injected into the job as a masked secret, and never copied into Gitea's own secret store. The same workflow keeps working when the secret is rotated in the backend.

**Why this priority**: This is the core value of the feature (G1). Without it, nothing else delivers value.

**Independent Test**: With one connection configured and a repository permitted to use it, run a job that references one secret by connection, path and key. Verify the job receives the value, the value is masked in logs, and no stored Actions secret with that value exists afterward.

**Acceptance Scenarios**:

1. **Given** a connection that the repository is permitted to use and a secret present at the referenced path and key, **When** the job starts, **Then** the job's environment contains the resolved value and the value is masked in all job logs.
2. **Given** a workflow that references the same secret in several places, **When** the job starts, **Then** the secret is resolved once for that job and every reference receives the same value.
3. **Given** a reusable workflow whose secret path is built from a workflow input (for example one path per service), **When** it is called with different inputs, **Then** each run resolves the secret for its own input and no run receives another run's value.
4. **Given** a resolved external secret, **When** the job finishes, **Then** no Actions secret with that name or value is created or modified in Gitea's secret store.

---

### User Story 2 - Connect a secret backend and control who may use it (Priority: P1)

An organization owner connects a secret backend once under the organization's Actions settings, chooses which repositories and environments may use it, and can see whether the backend is reachable.

**Why this priority**: Nothing can be referenced until a connection exists, and access must be scoped before any value is read (G2).

**Independent Test**: As an organization owner, create a connection with a valid endpoint and auth method, set a usage policy to a selected list of repositories, and confirm that the health status reflects reachability.

**Acceptance Scenarios**:

1. **Given** an organization owner, **When** they create a connection with a type, endpoint and auth method, **Then** the connection is saved and shows its health status.
2. **Given** an endpoint that is malformed, uses an unsupported scheme, or resolves to a destination blocked by the instance's outbound network policy, **When** the owner saves it, **Then** saving fails with a message that states why.
3. **Given** a saved connection, **When** the backend becomes unreachable, **Then** the health status shows unreachable within one health check interval and the owner can see when it was last reachable.
4. **Given** a user who is not an organization owner, **When** they try to create, edit, delete or change the usage policy of a connection, **Then** the request is refused and no change is made.
5. **Given** a connection's usage policy set to "all repositories in organization", "selected repositories", or "environment-restricted", **When** a job from a repository or environment outside that policy references the connection, **Then** the reference is refused (see User Story 3).

---

### User Story 3 - Reads are limited to what each repository is granted (Priority: P1)

Security reviewers need assurance that a job can read only the secrets its repository and environment are granted, that one repository's values never reach another repository or job, and that external contributors' fork pull requests never obtain external secrets or backend credentials.

**Why this priority**: Cross-repository reads and fork leakage are the highest-impact failures for this feature (G2, G3, G6).

**Independent Test**: Configure a connection permitted for repository A only. From repository B, and from a fork pull request of repository A, run jobs that reference the same path. Verify every attempt is refused before any value is read.

**Acceptance Scenarios**:

1. **Given** a repository not permitted by the connection's usage policy, **When** its job references the connection, **Then** the job fails at start with a message that the connection is not available to this repository, and no value is read from the backend.
2. **Given** a path that is outside the path rules configured for the connection, **When** a job references it, **Then** the job fails at start and no value is read.
3. **Given** two permitted repositories that resolve the same connection, path and key, **When** each job starts, **Then** each job receives a value resolved for it, and neither job can observe the other's resolved value.
4. **Given** a job triggered by a pull request from a fork, **When** the workflow references an external secret, **Then** the job fails at start with a message that external secrets are not available to fork pull requests, and no backend call is made.
5. **Given** a job triggered by a fork pull request, **When** it requests passthrough (User Story 6), **Then** no backend credential or token is issued.
6. **Given** an environment-restricted policy, **When** a job outside the named environment references the connection, **Then** the reference is refused.

---

### User Story 4 - Rotated and revoked secrets take effect in CI (Priority: P2)

A platform or security owner rotates or revokes a secret in the backend. Jobs that start after the cache window has passed receive the new value. A revoked secret stops being served by Gitea within the cache window, and no cache entry or lease keeps serving it afterwards.

**Why this priority**: Rotation and revocation are the main reasons teams leave static copies behind (G4), but they build on User Stories 1 to 3.

**Independent Test**: Resolve a secret, change its value in the backend, and start a new job after the cache TTL. Then revoke it and start another job; verify the revoked value is not used once the revocation has been observed.

**Acceptance Scenarios**:

1. **Given** a cached value for a reference, **When** a new job starts within the cache TTL, **Then** the cached value is used and the backend is not called.
2. **Given** a cached value whose TTL has expired, **When** a new job starts, **Then** the backend is called and the current value is used.
3. **Given** a secret rotated in the backend, **When** a job starts after the cache TTL has expired, **Then** it receives the new value.
4. **Given** a revoked secret, **When** Gitea next resolves it, **Then** the job fails at start, the cached entry is removed, and no later job receives the old value.
5. **Given** a connection that is deleted or whose policy removes a repository, **When** a new job references it, **Then** the reference is refused immediately and cached values for that connection are removed without waiting for the TTL.

---

### User Story 5 - Leased credentials for the length of a job (Priority: P2)

A platform engineer connects a backend that issues short-lived leased credentials. Each job receives a lease when its references are resolved, the lease is kept valid while the job runs, and it is released when the job completes.

**Why this priority**: Leases are the main reason teams want external secrets over static copies, but the backend types that issue them are a subset of 1.29 scope.

**Independent Test**: Run a job that resolves a leased credential running longer than the lease's initial duration. Verify the credential remains valid for the job's full duration and that the lease is released when the job ends.

**Acceptance Scenarios**:

1. **Given** a reference that resolves to a leased credential, **When** the job starts, **Then** a lease is obtained and the job receives the credential.
2. **Given** a running job holding a lease, **When** the lease approaches expiry, **Then** the lease is renewed so the credential stays valid until the job completes.
3. **Given** a job holding a lease, **When** the job completes or is cancelled, **Then** the lease is released in the backend.
4. **Given** a lease that cannot be renewed, **When** renewal fails, **Then** the job is failed with a message that the credential expired and no further use of it occurs.

---

### User Story 6 - Tools authenticate to the backend themselves (Priority: P2)

A workflow author whose tool talks to the backend directly requests passthrough for a reference. Instead of receiving a resolved value, the job receives a short-lived token or lease for the connection that the tool can use to read what it needs.

**Why this priority**: Some tools cannot accept a resolved value, but passthrough widens what a job can do, so it is opt-in and limited (G2, G6).

**Independent Test**: Enable passthrough on a connection, request it from a permitted job, and verify the job receives a token that expires when the job ends and that a job not permitted by the policy receives nothing.

**Acceptance Scenarios**:

1. **Given** passthrough enabled on a connection by its owner, **When** a permitted job requests passthrough, **Then** the job receives a short-lived token or lease for that connection only.
2. **Given** passthrough not enabled on a connection, **When** a job requests passthrough, **Then** the job fails at start and no token is issued.
3. **Given** a job that is not permitted to use the connection, **When** it requests passthrough, **Then** the request is refused.
4. **Given** a passthrough token, **When** the job completes, **Then** the token is revoked or expires, whichever comes first.

---

### User Story 7 - See and audit what each job resolved (Priority: P2)

A security reviewer or organization owner can see which references a job resolved, whether each was served from cache or the backend, and every change to connections and policies.

**Why this priority**: Audit is required by Mina's review and by the security considerations in the PRD, but it does not change how secrets are read.

**Independent Test**: Run a job with two references, then change a usage policy. Verify the job summary lists both references with their resolution source, and the audit log holds the resolution and policy-change events.

**Acceptance Scenarios**:

1. **Given** a completed job that resolved references, **When** a user opens the job summary, **Then** it lists each reference (connection, path, key) and whether it came from cache, the backend, or passthrough. It never displays a value.
2. **Given** any resolution, **When** it is recorded, **Then** the event contains the connection, path, key, outcome (served, cached, refused, failed) and the acting repository and environment.
3. **Given** a change to a connection or its usage policy, **When** the change is saved, **Then** an audit event records who made it, what changed, and when. Credential material is never included.

---

### Edge Cases

- What happens when the backend is unreachable at job start? The job fails at start with a message naming the connection. Gitea does not fall back to a stored Actions secret with the same name.
- What happens when the key is missing at the path, or the value is empty? The job fails at start, naming the reference but not the value.
- What happens when a path built from workflow context or inputs resolves to an empty or malformed path? The job fails at start before any backend call.
- What happens when a running job's policy is changed to exclude its repository? Values already injected stay in that job until it ends, because the job resolved them while permitted. Any new resolution or passthrough request for that job is refused.
- What happens when a secret is rotated while a job is running? The job keeps the value it resolved at start. The new value is used by jobs that start after the cache window.
- What happens when the cache TTL is set to 0? Every resolution calls the backend. Correctness is unchanged; load is higher.
- What happens when many jobs resolve the same reference at the same moment? Concurrent resolutions for the same cache partition share one backend call, so the backend receives at most one call per partition per cache window.
- What happens when a job references the same connection with a path that differs only by case or a trailing slash? Path matching uses the backend's canonical path, so both refer to one secret and are subject to the same rules.
- What happens when the connection's health check fails? References to that connection fail at job start with a message that the backend is unreachable. Health status alone does not disable the connection.
- What happens when a leased credential is revoked by the backend while a job runs? The job's next use of it fails, and the job is failed with a clear message.

## Requirements *(mandatory)*

### Functional Requirements

**Connections (backend configuration)**

- **FR-001**: Organization owners MUST be able to create, edit, and delete secret backend connections under the organization's Actions settings.
- **FR-002**: Each connection MUST have a type. For the 1.29 release the supported types are HashiCorp Vault and AWS Secrets Manager.
- **FR-003**: Each connection MUST have an endpoint and an auth method. For 1.29 the supported auth methods are AppRole for Vault and an IAM role for AWS.
- **FR-004**: The endpoint MUST be validated when the connection is saved. It MUST use HTTPS, MUST be well-formed, and MUST be permitted by the instance's outbound network policy. Invalid endpoints MUST be refused with a stated reason.
- **FR-005**: Credential material used to authenticate to the backend MUST be stored encrypted at rest and MUST never be displayed again after it is saved.
- **FR-006**: Each connection MUST have a health check that runs periodically (default every 5 minutes) and records reachability and the time of last success. Owners MUST see this status.
- **FR-007**: Each connection MUST have owner-defined path rules listing the paths that references may read. A reference whose resolved path matches no rule MUST be refused.

**Access policy**

- **FR-008**: Each connection MUST have a usage policy that is one of: all repositories in the organization, a selected list of repositories, or environment-restricted (a repository and a named environment).
- **FR-009**: Only organization owners MUST be able to change a connection's usage policy, and repository maintainers MUST NOT be able to grant themselves access.
- **FR-010**: A reference MUST be allowed only if the job's repository (and, for environment-restricted policies, its environment) is permitted by the connection's usage policy at the time of resolution.
- **FR-011**: Policy and connection checks MUST happen before any backend call, including calls that would be served from cache.

**Referencing and resolution**

- **FR-012**: Workflows MUST be able to reference an external secret by connection, path and key, using the expression form `secrets.ext(<connection>, <path>, <key>)`.
- **FR-013**: The path MAY include workflow context and inputs. The path is evaluated before resolution and MUST satisfy FR-007.
- **FR-014**: All references in a job MUST be resolved when the job starts, before its first step runs. Each distinct reference is resolved at most once per job.
- **FR-015**: Resolved values MUST be injected into the job as masked secrets, so they do not appear in logs, summaries, or step output.
- **FR-016**: Resolved values MUST NOT be written to Gitea's own secret store, to logs, to the job summary, to caches shared across repositories, or to any other persistent storage.
- **FR-017**: Resolution MUST use the connection's configured identity. The backend's own access policy decides what that identity may read; Gitea MUST NOT broaden it.
- **FR-018**: Each backend call made for a resolution MUST carry the acting repository, environment and run as attribution where the backend supports it.
- **FR-019**: A reference that cannot be resolved (connection unavailable, path refused, key missing, empty value, backend error) MUST fail the job at start with a message identifying the reference by connection, path and key, and MUST NOT fall back to any other value.

**Caching**

- **FR-020**: Resolved values MUST be cached for a cache TTL keyed by connection, path, key and requesting repository (and environment, where the policy is environment-restricted). A cache hit within the TTL MUST skip the backend call.
- **FR-021**: The cache TTL MUST default to 60 seconds, be configurable by the instance administrator, accept 0 (no caching), and have a maximum of 300 seconds.
- **FR-022**: Cached values MUST NOT be shared between repositories. A value resolved for one repository MUST NEVER be served to another.

**Leases**

- **FR-023**: When a backend issues a leased credential, Gitea MUST obtain a lease when the job starts and keep it valid for the job's full duration by renewing it.
- **FR-024**: When the job completes or is cancelled, Gitea MUST release every lease it holds for the job.
- **FR-025**: If a lease cannot be renewed or is revoked, the job MUST fail with a message that the credential is no longer valid, and no further use of the credential is allowed.

**Rotation and revocation**

- **FR-026**: A new job that resolves a reference after the cache TTL has expired MUST receive the backend's current value.
- **FR-027**: When Gitea observes that a secret has been revoked (a backend refusal on resolution or a lease revocation), it MUST remove every cache entry holding that value immediately, and MUST NOT serve it to any later job.
- **FR-028**: Deleting a connection, removing a repository from its policy, or changing its path rules MUST remove affected cache entries immediately and refuse new resolutions and passthrough requests from that moment.
- **FR-029**: Versioned secrets MUST follow the latest version in 1.29. Per-reference version pinning is out of scope until 1.30.

**Passthrough**

- **FR-030**: A connection MUST have a passthrough setting, off by default, that only the organization owner can enable.
- **FR-031**: When passthrough is enabled and a job permitted by the usage policy requests it for a reference, the job MUST receive a short-lived token or lease for that connection instead of a resolved value. Its lifetime MUST NOT exceed the job's duration.
- **FR-032**: When passthrough is disabled, or the job is not permitted, passthrough requests MUST be refused and no token MUST be issued.
- **FR-033**: Passthrough MUST NOT be available to jobs triggered by fork pull requests.

**Untrusted triggers**

- **FR-034**: Jobs triggered by fork pull requests MUST NOT receive resolved external secret values, passthrough tokens, or any backend credential. A job that references an external secret MUST fail at start with a message that external secrets are unavailable for this trigger.

**Health, outbound and availability**

- **FR-035**: All backend calls, including health checks, MUST respect the instance's outbound network policy and MUST NOT reach destinations the policy blocks.
- **FR-036**: The feature MUST be available only when the instance administrator enables it. It MUST be disabled by default in 1.29.

**Observability and API**

- **FR-037**: Each resolution MUST record an event containing the connection, path, key, outcome (served from backend, served from cache, refused, failed), lease information where applicable, and the acting repository, environment and run. Events MUST NOT contain values.
- **FR-038**: The job summary MUST list every external reference the job resolved, with its outcome, and MUST NOT display any value.
- **FR-039**: Every change to a connection, its path rules, its usage policy, or its passthrough setting MUST be recorded with the actor, the change, and the time. Credential material MUST NOT be recorded.
- **FR-040**: Connections, path rules, usage policies and passthrough settings MUST be manageable through an API under the organization's Actions secret-backend resources. Only organization owners may call management operations.

### Key Entities

- **Secret backend connection**: An organization-level link to an external backend. Attributes: name, type, endpoint, auth method, encrypted credential material, path rules, usage policy, passthrough setting, health status, last-reachable time. Belongs to one organization.
- **Usage policy**: Describes which repositories and environments may reference a connection. Values: all repositories in the organization, a selected list of repositories, or environment-restricted.
- **Path rule**: An owner-defined pattern of backend paths a connection's references may read.
- **External secret reference**: Written in a workflow. Names a connection, a path (which may include context or inputs) and a key. Exists only inside a job run.
- **Resolution**: The act of obtaining a reference's value for one job. Records outcome, source (backend, cache, or passthrough), lease if any, and the acting repository, environment and run. Holds the value only for the life of the job.
- **Cache entry**: A short-lived resolved value, partitioned by connection, path, key and requesting repository (and environment). Expires at the cache TTL or when invalidated.
- **Lease**: A time-limited credential issued by the backend for a job. Renewed while the job runs and released when the job ends.
- **Passthrough token**: A short-lived token or lease for a connection, issued to a job that requested passthrough. Valid only for that job.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the security test suite, 100% of attempts by a repository, environment or fork pull request outside a connection's usage policy are refused, with no backend read occurring.
- **SC-002**: In the cross-repository test suite, 0 resolved values are observable by a repository other than the one that resolved them.
- **SC-003**: In the rotation test suite, 100% of jobs that start after the cache TTL has passed receive the backend's current value.
- **SC-004**: In the revocation test suite, 0 jobs that start after a revocation has been observed receive the revoked value, and the window in which a revoked value can still be served does not exceed the configured cache TTL.
- **SC-005**: In the fork-pull-request test suite, 0 external secret values, passthrough tokens or backend credentials are delivered to a fork pull request job.
- **SC-006**: 95% of reference resolutions add no more than 2 seconds to job start time when the backend is reachable.
- **SC-007**: An organization owner can create a working connection, grant it to one repository, and run a job that uses it in under 5 minutes, without reading documentation beyond the connection form.
- **SC-008**: 100% of resolved references appear in the job summary, and 0 job summaries, logs or audit events contain a resolved value.
- **SC-009**: 100% of connection and policy changes produce an audit event that names the actor and the change.
- **SC-010**: Within one health check interval of a backend becoming unreachable, its connection shows as unreachable to owners.

## Assumptions

- **Release scope (1.29)**: HashiCorp Vault and AWS Secrets Manager are the 1.29 backends (the PRD's "Vault + one cloud backend"). AWS KMS is not a secret store and is excluded. Azure Key Vault, GCP Secret Manager and further backends are 1.30 scope, consistent with the design-partner interest in Azure and KMS.
- **Auth methods (1.29)**: AppRole for Vault and an IAM role for AWS. Service-account keys are excluded from 1.29 because no 1.29 backend needs them.
- **Identity (G5 tension)**: The PRD requires resolution with the connection's identity (6.3), while G5 asks that the backend can attribute reads to the acting repository and environment. The spec resolves this by using the connection identity (FR-017) and carrying attribution metadata on each call where the backend supports it (FR-018). A per-job backend identity is out of scope for 1.29 and is flagged for the Q1 security review.
- **Path restrictions (G2)**: The PRD's usage policy grants access per connection, not per path, so this spec adds owner-defined path rules (FR-007) so a permitted repository cannot read arbitrary paths the connection identity can reach. Flagged for security review.
- **Cache TTL default and bound**: 60 seconds by default (from the PRD) and at most 300 seconds, which limits how long a rotated or revoked value can still be served. Instance-level configuration, not per connection.
- **Cache partitioning**: Cache entries are partitioned per requesting repository (and environment), so cached values never cross repositories (G3). This lowers the cache hit ratio compared with a shared cache; the trade-off is accepted because the PRD requires isolation.
- **Revocation detection**: 1.29 detects revocation when Gitea next resolves a reference or when a lease is revoked. Backends are not expected to push revocation events, so the exposure window is bounded by the cache TTL (FR-027, SC-004).
- **Fork pull requests**: Jobs triggered by fork pull requests that reference an external secret fail at start rather than receiving empty values, so the failure is visible and no partial credential is used (FR-034).
- **Passthrough is opt-in per connection**, off by default, enabled only by the organization owner. This resolves the PRD's open question in favor of the more restrictive option.
- **Version pinning**: 1.29 follows the latest version only. Per-reference version pinning is 1.30 (PRD rollout).
- **Health check interval**: 5 minutes. An unreachable connection causes references to fail at job start but is not disabled automatically.
- **Endpoints**: HTTPS only. A non-HTTPS endpoint is allowed only where the instance's outbound network policy explicitly permits it.
- **Rollout gate**: The feature is disabled by default and enabled by the instance administrator for 1.29 (PRD: `[actions] EXTERNAL_SECRETS = false`). This is a rollout control, not a user-facing behavior.
- **Environment-restricted policies** refer to the existing Actions environments of the repository.
- **Existing behaviour retained**: Gitea's own Actions secret store remains available for organizations without a backend, and existing masking rules apply to resolved values.
- **Out of scope**: Gitea becoming a secret manager; replacing the Actions secret store; consumers of external secrets other than Actions.
- **Lease lifetime** is set by the backend. Gitea renews leases for the job's duration and does not impose a separate lease maximum in 1.29.
- **Dependencies**: Organization owner roles, repository and environment permissions, the existing Actions secret masking, the instance outbound network policy, and the existing audit trail.
- **Metrics** named in the PRD (orgs using backends, references resolved, cache hit ratio, lease usage, rotation-to-effect latency) are to be collected as product telemetry and are not restated as acceptance criteria here, except where listed in Success Criteria.
