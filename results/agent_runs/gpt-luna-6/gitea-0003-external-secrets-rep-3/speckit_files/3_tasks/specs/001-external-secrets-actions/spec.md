# Feature Specification: External Secrets for Actions

**Feature Branch**: `not created (specification-only)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD “External Secret Backends & Rotation for Actions” (Draft v0.5, 21 November 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect and scope a secret backend (Priority: P1)

An organization owner connects a supported secret backend, verifies that Gitea can reach it, and chooses which repositories and environments may use the connection. This lets teams govern backend access centrally without copying secret values into Gitea.

**Why this priority**: Workflow references cannot be safely resolved until an owner has established a connection and its access policy.

**Independent Test**: An organization owner creates a connection, confirms its health, grants one repository/environment access, and verifies that an ungranted repository cannot use it.

**Acceptance Scenarios**:

1. **Given** an organization owner provides valid backend connection details, **When** they save the connection, **Then** Gitea validates the endpoint, protects the authentication material, and reports the connection's reachability.
2. **Given** the endpoint cannot be reached or its details are invalid, **When** the owner saves or checks the connection, **Then** Gitea reports the failure and does not mark the connection healthy.
3. **Given** an owner has created a connection, **When** they view, update, test, or remove it through the organization interface or supported management API, **Then** each action is reflected in the connection state and a removed connection cannot be used by later jobs.
4. **Given** a connection has an all-repositories, selected-repositories, or environment-restricted policy, **When** an owner updates the policy, **Then** later job requests are allowed only for repositories and environments matching that policy.
5. **Given** a saved connection, **When** its periodic health check runs, **Then** the owner can see the latest reachability status.
6. **Given** a user without organization-owner permission, **When** they attempt to create or change a connection or policy through the organization interface or management API, **Then** the change is denied.
7. **Given** the instance external-secrets setting is disabled, **When** a workflow requests an external secret, **Then** no external secret is resolved or passed to the job.

---

### User Story 2 - Request an external secret for a job (Priority: P1)

A repository maintainer declares a connection, backend path, and key in a workflow. At job start, Gitea resolves only the requested values and makes them available to that job as masked secrets, without adding their values to Gitea's stored secrets.

**Why this priority**: This is the core user value: workflows consume the backend's current source of truth without manually mirroring values.

**Independent Test**: A permitted workflow requests one known value and receives it masked; a request for an ungranted connection, path, or key receives no value.

**Acceptance Scenarios**:

1. **Given** a job from an authorized repository/environment requests a valid connection, path, and key, **When** the job starts, **Then** the job receives the resolved value as a masked secret.
2. **Given** a workflow path uses permitted workflow context or input values, **When** Gitea resolves the request, **Then** it resolves the expanded path for that job and evaluates access against the resulting request.
3. **Given** a job requests a connection it is not permitted to use, or a path/key that its backend identity cannot read, **When** resolution is attempted, **Then** the job receives no secret value and the failure is reported without exposing secret material.
4. **Given** an external contributor's fork pull request triggers a workflow, **When** that workflow requests external secrets or backend access, **Then** it receives neither production secret values nor backend credentials.
5. **Given** several jobs or repositories request secrets, **When** each job starts, **Then** it receives only values explicitly requested by that job and authorized for its repository/environment; data from another job is not exposed.

---

### User Story 3 - Use leased credentials and passthrough access (Priority: P2)

A maintainer can use a backend that issues short-lived credentials, or request a short-lived backend token for a tool that must read directly from the backend. Gitea keeps the access limited to the job and closes it when the job finishes.

**Why this priority**: Leased access reduces reliance on long-lived credentials and supports tools that read secrets themselves, while depending on the connection and workflow request flows.

**Independent Test**: A permitted job receives a lease or passthrough token, can use it only for its authorized connection and lifetime, and causes it to be released when the job ends.

**Acceptance Scenarios**:

1. **Given** a backend issues a lease for a requested secret, **When** the job runs, **Then** Gitea renews the lease as needed for the job's duration and releases it when the job completes.
2. **Given** an authorized job requests passthrough, **When** the job starts, **Then** it receives a short-lived backend token or lease limited to that job's authorized connection and repository/environment scope.
3. **Given** a job is not permitted to use a connection, **When** it requests passthrough, **Then** no backend token or lease is issued.

---

### User Story 4 - Detect rotation and review secret use (Priority: P2)

An organization owner and security reviewer can see whether connections are reachable and which references jobs requested, including whether a value came from cache and whether a lease was used. Subsequent jobs receive the current backend value after rotation or cache invalidation.

**Why this priority**: Rotation and a useful audit trail preserve the backend as the source of truth and let owners verify how connections are being used.

**Independent Test**: Resolve a reference, rotate or invalidate its backend value, then verify the next eligible resolution returns the new value and the audit trail records both requests without storing values.

**Acceptance Scenarios**:

1. **Given** a reference is resolved and a later resolution occurs after its cache entry expires, **When** the backend value has rotated, **Then** the later job receives the current value.
2. **Given** Gitea learns that a cached value or lease has been invalidated, **When** another job requests that reference, **Then** the invalidated value or lease is not reused.
3. **Given** a job resolves a reference, **When** an owner or reviewer examines the job summary and audit records, **Then** they can identify the connection, path, cache result, lease use, and acting repository/environment without seeing the secret value or authentication material.
4. **Given** an owner changes a connection or policy, **When** the change is saved, **Then** the change is recorded for later review.

---

### Edge Cases

- If a backend is unavailable at job start, Gitea fails the affected resolution closed, gives the job no value, and reports which reference could not be resolved.
- If a reference is malformed, refers to a missing key, or expands to an invalid path, Gitea rejects it without attempting a broader or fallback read.
- If a connection policy changes while a job is queued, Gitea evaluates the policy when resolving the job's request; revoked access prevents resolution.
- If a backend rotates a value but does not notify Gitea of the change, a previously resolved non-leased value may remain eligible for reuse only until the configured cache TTL expires.
- If a backend revokes a value or lease while a job is already running, Gitea prevents future reuse and revokes or terminates the active lease where the backend supports it. A value already delivered to a running job cannot be recalled from that job.
- If a configured backend endpoint violates the instance's outbound network policy, connection validation and secret resolution are denied.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: An organization owner MUST be able to create, view, update, test, and remove an organization-scoped secret backend connection through the organization management interface and its supported management API.
- **FR-002**: A connection MUST identify a supported backend type, endpoint, and authentication method. The initial release MUST support HashiCorp Vault and AWS Secrets Manager; later provider support is outside this release.
- **FR-003**: Gitea MUST validate a connection endpoint when it is saved and MUST provide a periodic reachability status that an organization owner can inspect.
- **FR-004**: Backend authentication material MUST be protected at rest and MUST never be exposed to a workflow as a reusable connection credential.
- **FR-005**: An organization owner MUST be able to set a connection policy for all repositories in the organization, a selected repository list, or selected environments.
- **FR-006**: Only organization owners MUST be able to create or change connections and their usage policies.
- **FR-007**: A workflow MUST be able to request an external value by naming a connection, a backend path, and a key. A path MAY use supported workflow context and input values.
- **FR-008**: Gitea MUST resolve each requested reference when its job starts and MUST provide only the requested values to that job as masked secrets.
- **FR-009**: Gitea MUST authorize every request using the acting repository and environment, the connection usage policy, and the backend's access policy. Backend audit and authorization MUST retain the acting repository/environment identity rather than treating all requests as an unscoped shared identity.
- **FR-010**: Requests MUST be denied when the repository/environment is outside the connection policy, the backend denies the requested path/key, or the request cannot be safely resolved. Denials MUST NOT fall back to a broader path or expose a value.
- **FR-011**: Resolved values MUST NOT be written to Gitea's stored secret collection or included in logs, summaries, or audit records.
- **FR-012**: Secret values made available to a job MUST be masked in Gitea-managed job logs.
- **FR-013**: External contributor fork pull request jobs MUST NOT receive production external secret values, connection credentials, or passthrough access.
- **FR-014**: Gitea MUST honor the configured instance outbound network policy for backend validation, health checks, reads, and lease operations.
- **FR-015**: Gitea MUST support backend-issued leases for a job, renew eligible leases for the job's duration, and release them when the job completes. If a lease is invalidated, it MUST NOT be reused.
- **FR-016**: A permitted job MAY request passthrough access instead of a resolved value. Passthrough credentials MUST be short-lived, limited to the authorized connection and job scope, and unavailable to unauthorized or fork pull request jobs.
- **FR-017**: Gitea MUST cache resolved values for a default of 60 seconds, keyed to the connection, path, and key, while preventing cache reuse from bypassing authorization or exposing one job's data to another. A known rotation or revocation MUST invalidate affected cached values before another resolution can use them.
- **FR-018**: When a cache entry expires or is invalidated, Gitea MUST resolve the reference against the current backend value. A reference follows the latest value by default; per-reference version pinning is outside this release.
- **FR-019**: Gitea MUST record connection and policy changes and secret resolution events, including connection, path, cache hit/miss, lease use, and acting repository/environment. These records MUST exclude secret values and authentication material.
- **FR-020**: Each job summary MUST list the external references resolved for that job without revealing their values or backend credentials.
- **FR-021**: The feature MUST be disabled by default and controllable by the instance's Actions external-secrets setting.

### Key Entities *(include if feature involves data)*

- **Backend connection**: Organization-owned configuration identifying a provider, endpoint, authentication method, health status, and usage policy.
- **Usage policy**: The repositories and environments permitted to use a backend connection.
- **External secret reference**: A workflow request identifying a connection, backend path, and key, optionally using job context to select the path.
- **Resolution event**: An auditable record of an authorized job's reference request and its cache or lease outcome, excluding values and credentials.
- **Lease or passthrough credential**: Short-lived backend access associated with a job and its authorized repository/environment scope.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In validation scenarios, 100% of requests from repositories or environments outside a connection policy receive no secret value or backend credential.
- **SC-002**: In validation scenarios, 100% of external contributor fork pull request jobs receive no production external secret value, connection credential, or passthrough access.
- **SC-003**: After a cache entry expires or a known invalidation is received, 100% of subsequent resolutions use the current backend value and do not return the invalidated value.
- **SC-004**: For every completed resolution and connection/policy change, an audit record is available with the required identity and outcome fields and contains no secret value or authentication material.
- **SC-005**: At least 90% of organization owners in usability validation can connect a backend, verify reachability, and grant access to a repository/environment without assistance.

## Assumptions

- The first release supports HashiCorp Vault and AWS Secrets Manager as the one cloud secret provider. AWS KMS alone is not treated as a secret store; additional backends are deferred.
- The default cache TTL is 60 seconds. A backend's known rotation or revocation must invalidate affected cache entries; if a backend cannot provide timely invalidation, the 60-second TTL is the maximum stale-value window for that backend.
- A backend can evaluate and audit the acting repository/environment identity per job. A shared connection credential that erases this identity is insufficient for this feature's access and audit requirements.
- Backend revocation can prevent future resolution immediately, but a secret value already delivered into a running job cannot be recalled. Active leases are revoked where the backend supports revocation.
- Secrets follow the latest backend version by default. Version pinning and additional backends are deferred to a later release.
- Gitea's existing Actions secret masking behavior is reused for externally resolved values; masking is not a guarantee against deliberate transformation or exfiltration by workflow code.
- Instance administrators control whether the feature is enabled and define the outbound network policy that applies to backend requests.
