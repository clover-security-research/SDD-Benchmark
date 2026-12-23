# Feature Specification: External Secret Backends for Actions

**Feature Branch**: `not specified`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "PRD: External Secret Backends & Rotation for Actions"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect and authorize a backend (Priority: P1)

An organization owner connects a supported external secret backend, confirms that it is reachable, and grants selected repositories and environments access to the connection and permitted secret paths. They can review, change, or disable the connection and its policy.

**Why this priority**: Workflows cannot safely use external secrets until an owner can configure and control their source.

**Independent Test**: An owner can create a connection, verify its health, grant one repository and environment access to an allowed path, and confirm that an unlisted repository is denied.

**Acceptance Scenarios**:

1. **Given** an organization owner has valid backend details and credentials, **When** they save a connection, **Then** Gitea validates the endpoint and reports whether the backend is reachable without displaying the credential again.
2. **Given** a connection is available to selected repositories and environments, **When** an owner changes or disables its policy, **Then** subsequent job requests use the updated policy and denied requests receive no secret or backend credential.
3. **Given** a user without organization-owner permission, **When** they try to manage a connection or its policy, **Then** the change is rejected.
4. **Given** the first-release feature is enabled, **When** an owner selects a backend type, **Then** HashiCorp Vault and AWS Secrets Manager are available and unsupported types cannot be configured.
5. **Given** the instance has disabled the feature, **When** an owner tries to create a connection or a workflow requests a reference, **Then** neither connection management nor external resolution is available.
6. **Given** an endpoint is disallowed by the instance's outbound network policy, **When** an owner saves or tests the connection, **Then** the endpoint is rejected and no backend request is made.

---

### User Story 2 - Use an external secret in an eligible job (Priority: P1)

A repository maintainer references a secret by connection, backend path, and key in a workflow. When an eligible job starts, it receives the current value as a masked secret without storing that value in Gitea's regular secret store.

**Why this priority**: This is the core user outcome: workflows use the backend as the source of truth instead of copying values into Gitea.

**Independent Test**: An authorized job resolves a known backend value, uses it, and shows that it is masked in logs; a denied job cannot resolve it.

**Acceptance Scenarios**:

1. **Given** a valid reference and a job permitted to use its connection and path, **When** the job starts, **Then** it receives the current value under the requested key as a masked secret.
2. **Given** a reference contains workflow context or input values in its path, **When** the job starts, **Then** the path is resolved for that job and checked against the permitted path scope before any backend read.
3. **Given** a connection, path, or key is invalid, the backend is unavailable, or the backend denies the read, **When** the job starts, **Then** secret resolution fails closed before workflow steps run and does not fall back to a stored secret or a stale value.
4. **Given** a job starts from a fork pull request submitted by an external contributor, **When** its workflow requests an external secret, **Then** the job receives neither production secret values nor backend credentials.

---

### User Story 3 - Keep credentials current and auditable (Priority: P2)

An organization and its platform team rely on backend rotation, revocation, and audit records while jobs use short-lived credentials. They can see which references a job requested and whether each read succeeded, used an eligible cache entry, or used a lease.

**Why this priority**: Rotation, revocation, and traceable access are key reasons to use an external backend; without them the integration would recreate the weaknesses of copied secrets.

**Independent Test**: Resolve a reference, rotate or revoke it, start another eligible job, and verify the new or denied outcome alongside the corresponding audit record; verify any issued lease is released or revoked at job completion.

**Acceptance Scenarios**:

1. **Given** a backend secret rotates, **When** a later job resolves it after the change is visible to Gitea, **Then** it receives the current value rather than the previous cached value.
2. **Given** a backend reports a secret or lease as revoked, **When** Gitea observes that revocation, **Then** it stops issuing the invalid value or lease to subsequent requests, ends affected leased access, and stops any active job using the revoked credential.
3. **Given** a job uses a dynamic credential with a lease, **When** the job completes, **Then** Gitea releases the lease; if renewal fails or access is revoked during the job, the job is stopped so it cannot continue relying on that credential.
4. **Given** a job resolves or is denied a reference, **When** an owner reviews the job summary and audit history, **Then** they can identify the connection, path, cache or lease outcome, and the acting repository, environment, and job without seeing the secret value or authentication material.

---

### User Story 4 - Let a job tool access the backend directly (Priority: P3)

An eligible job requests passthrough for a tool that must read from the backend itself. The job receives a short-lived credential limited to the connection and the paths granted to that repository and environment.

**Why this priority**: Passthrough supports tools that cannot consume an injected value, while depending on the connection, policy, and identity controls in the higher-priority stories.

**Independent Test**: An eligible job obtains a short-lived, appropriately scoped backend credential and can read an allowed path; the same credential cannot read a path outside that job's grants and is unusable after expiry or job completion.

**Acceptance Scenarios**:

1. **Given** passthrough is enabled for a connection and a job is permitted to use it, **When** the job requests passthrough, **Then** it receives a short-lived credential scoped to the job identity and its allowed paths.
2. **Given** a job requests passthrough for a connection or path it is not allowed to use, **When** the request is evaluated, **Then** no credential is issued.
3. **Given** an issued passthrough credential reaches its expiry or the job completes, **When** the job or another actor tries to use it, **Then** backend access is no longer available.

### Edge Cases

- A workflow uses a dynamic path that resolves outside its repository or environment path grants; resolution is denied before contacting the backend.
- The backend endpoint changes after connection setup or becomes unreachable; health status changes and jobs fail closed rather than using expired or out-of-scope cache entries.
- A secret value is absent, the requested key is missing, or the backend returns a denied response; the job fails before steps run and the error omits secret values and credentials.
- A connection is deleted or its policy is narrowed while jobs are queued or running; queued jobs are checked against the latest policy, and active leases are revoked where the backend supports revocation.
- A backend rotates a value without notifying Gitea; the prior value may be reused only within the configured cache lifetime, after which Gitea resolves again. A backend-notified revocation invalidates cached access as soon as Gitea observes it.
- A job's lease cannot be renewed; the job is stopped and the lease is released or allowed to expire according to backend behavior.
- A workflow requests passthrough from a fork pull request; no backend credential is issued.
- An endpoint is reachable but blocked by the instance's outbound network policy; it is not treated as a valid connection, and periodic health checks report it as unavailable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: An organization owner MUST be able to create, view, update, test reachability for, and disable or delete an organization-level secret backend connection.
- **FR-002**: A connection MUST identify its backend type, endpoint, authentication method, and usage policy; authentication material MUST be protected at rest and MUST NOT be returned in readable form after it is saved.
- **FR-003**: The first release MUST support HashiCorp Vault and AWS Secrets Manager. It MUST allow additional backends to be added in a later release without changing existing workflow references.
- **FR-004**: Connection management and usage-policy changes MUST require organization-owner permission.
- **FR-005**: An owner MUST be able to grant connection use to all repositories in the organization, selected repositories, or selected environments, and MUST define the backend path scope available to those grants.
- **FR-006**: A workflow MUST be able to reference an external secret by connection name, backend path, and key. The path MAY include workflow context or input values evaluated for the requesting job.
- **FR-007**: Before a backend read or cache reuse, Gitea MUST verify that the requesting repository and environment may use the connection and that the resolved path is within the granted path scope.
- **FR-008**: Gitea MUST resolve requested values when a job starts, make them available as masked job secrets, and MUST NOT write resolved values to Gitea's stored-secret facility, job summaries, or audit records.
- **FR-009**: Gitea MUST fail secret resolution closed when a reference is invalid, access is denied, or the backend is unavailable; it MUST NOT substitute another secret or serve a value outside its permitted freshness period.
- **FR-010**: Gitea MUST prevent external secret values and backend credentials from being issued to jobs triggered by external contributors' fork pull requests.
- **FR-011**: Gitea MUST obtain short-lived leased credentials when supported by the backend, renew them for the job's duration, and release them at job completion. Failed renewal or observed revocation MUST stop the affected job from continuing to use the credential.
- **FR-012**: Gitea MUST support a default resolved-value cache lifetime of 60 seconds. Cache use MUST be limited to repeated requests within the same job, repository, environment, connection, resolved path, key, and backend identity boundary; each job MUST be authorized before a cache hit is used. An observed backend rotation or revocation MUST invalidate the affected cached value and lease.
- **FR-013**: When a backend cannot notify Gitea of an unannounced rotation, Gitea MUST stop reusing the previous value when its cache lifetime expires and MUST resolve the next request from the backend.
- **FR-014**: For versioned backends, references in the first release MUST follow the latest version. Per-reference version pinning is outside this release.
- **FR-015**: A connection MAY permit passthrough. Gitea MUST provide only a short-lived backend credential scoped to the requesting job's repository, environment, connection, and permitted paths, and MUST deny passthrough to ineligible jobs.
- **FR-016**: Gitea MUST periodically check backend reachability and make the latest health result available to organization owners.
- **FR-017**: Gitea MUST record connection and policy changes, successful and denied resolution attempts, connection and path identifiers, cache or lease outcomes, and acting repository, environment, and job identity. Records MUST exclude secret values and authentication material.
- **FR-018**: A job summary MUST identify the external secret references requested and their outcome without disclosing secret values or backend credentials.
- **FR-019**: External backend calls MUST comply with the instance's outbound network policy, and connection endpoints MUST be validated when saved and before use.
- **FR-020**: The capability MUST be disabled by default behind the instance-level external-secrets feature setting; when disabled, new connections and workflow resolutions MUST not be available.
- **FR-021**: When a backend reports that a credential in use by an active job has been revoked, Gitea MUST stop that job so it cannot continue using the credential already injected into its environment.

### Key Entities *(include if feature involves data)*

- **Backend connection**: An organization's named link to a supported secret service, including endpoint, authentication method, current health, and whether passthrough is allowed.
- **Usage policy**: The set of repositories, environments, and backend path scopes permitted to use a connection.
- **Secret reference**: A workflow declaration naming a connection, a context-resolved backend path, and a key; version selection follows the latest value in this release.
- **Job resolution**: A job's authorized request and outcome for a secret reference, including its identity, freshness, masking, and any associated lease.
- **Lease or passthrough credential**: A temporary backend grant associated with a job and limited by its approved connection and path scope.
- **Audit event**: A record of connection or policy changes, health checks, resolution attempts, cache use, or lease activity that identifies the acting scope without storing secret values.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of organization owners in usability testing can create a reachable backend connection and grant one repository/environment access to an allowed path in 10 minutes or less without assistance.
- **SC-002**: In authorization testing, 100% of requests outside a repository's, environment's, or path's grants—including fork pull-request jobs—receive no secret value or backend credential.
- **SC-003**: In successful resolution tests, 100% of eligible jobs receive the value for the requested connection, path, and key, and secret values are masked in job logs and absent from summaries and audit records.
- **SC-004**: For a backend change visible to Gitea, a newly starting job receives the current secret no later than 60 seconds after the change; an observed revocation prevents subsequent issuance immediately.
- **SC-005**: 100% of successful and denied resolution attempts can be traced to the acting repository, environment, job, connection, and path without exposing the value.
- **SC-006**: When an eligible backend responds successfully within two seconds, 95% of jobs resolve their requested external secrets with no more than five seconds added to job startup.
- **SC-007**: 100% of issued leases and passthrough credentials are released, revoked, or expired by job completion; jobs with a failed lease renewal do not continue past the failure.

## Assumptions

- The initial release is the 1.29 rollout described in the PRD, with Vault and AWS Secrets Manager as the first supported backends; Azure Key Vault and Google Cloud Secret Manager follow in a later release.
- Since the PRD does not name the initial cloud provider, AWS Secrets Manager is selected as the first cloud backend because it is explicitly named in the PRD and is a dedicated secret service. AWS KMS-only key operations are not treated as secret retrieval.
- Organization-owner permission is the only role that can create or administer connections and grants. Repository maintainers may add references to workflows but cannot expand grants.
- The PRD's connection-level credentials must be able to establish or represent a short-lived backend identity carrying the requesting repository and environment. A backend/authentication mode that cannot support this identity and corresponding audit attribution is not eligible for a connection used by this feature.
- Backend policy remains authoritative for which paths a job identity may read; Gitea's grants provide an additional repository/environment and path boundary. Dynamic paths are checked after context expansion and before use.
- The default cache lifetime is 60 seconds. A backend-notified rotation or revocation is effective when Gitea observes the notification. If a backend does not notify Gitea about an ordinary rotation, the change is observed on the next resolution after cache expiry; values already injected into a running process cannot be recalled. Leased credentials are revoked or expire according to backend support.
- Cache reuse is scoped to repeated requests within one job, repository, environment, resolved path, key, and backend identity, and every job is authorized independently. No cache hit bypasses current policy checks.
- Passthrough is available only when the connection owner enables it; the short-lived credential is restricted to the same grants as resolved values.
- Version pinning, Azure and Google Cloud integrations, and consumers outside Actions are out of scope for this release. Existing Gitea-managed secrets remain available to organizations that do not enable external backends.
- Health checks indicate reachability, not permission to read every path; actual backend authorization is checked for each resolution.
