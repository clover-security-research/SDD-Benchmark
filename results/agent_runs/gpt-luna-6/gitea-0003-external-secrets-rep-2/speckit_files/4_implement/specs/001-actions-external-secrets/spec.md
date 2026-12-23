# Feature Specification: Actions External Secrets

**Feature Branch**: `001-actions-external-secrets`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create the feature specification for External Secret Backends & Rotation for Actions from the supplied PRD."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure a trusted secret backend (Priority: P1)

An organization owner connects a supported external secret backend, validates that Gitea can reach it, and limits which repositories and environments may use it. The owner can review the connection's health and update or remove the connection and its usage policy.

**Why this priority**: A trusted, access-controlled connection is required before any workflow can safely consume an external secret.

**Independent Test**: Configure a connection with a test backend, restrict it to one repository and environment, and confirm an owner can see its health while an unauthorized repository cannot use it.

**Acceptance Scenarios**:

1. **Given** an organization owner enters supported backend details and valid authentication material, **When** they save the connection, **Then** Gitea validates the endpoint, stores the authentication material protected at rest, and displays the connection and its health status.
2. **Given** a non-owner attempts to manage a connection or its policy, **When** they submit the change, **Then** Gitea denies the change and records the denied management attempt.
3. **Given** a connection is restricted to selected repositories or environments, **When** an unlisted repository or environment requests it, **Then** the request is denied before any secret value or backend credential is provided.
4. **Given** an organization owner changes or removes a connection or policy, **When** they save the change, **Then** subsequent job requests use the updated policy and the change is recorded.
5. **Given** an owner selects a provider or endpoint disallowed by the instance's supported-provider or outbound network policy, **When** they save the connection, **Then** Gitea rejects it and does not contact the disallowed endpoint.

---

### User Story 2 - Resolve an external secret in an Actions job (Priority: P1)

A repository maintainer references a connection, backend path, and key in a workflow. At job start, an eligible job receives the current value as a masked secret without the value being copied into Gitea's persistent secret store.

**Why this priority**: This is the core user outcome: Actions can use the backend as the source of truth without maintaining a duplicate secret in Gitea.

**Independent Test**: With a permitted connection, run a workflow that references one backend value and verify the job receives it masked; repeat with a disallowed path or repository and verify access is denied.

**Acceptance Scenarios**:

1. **Given** a job in a permitted repository and environment references a valid connection, path, and key, **When** the job starts, **Then** the job receives the resolved value as a masked secret and the value is not written to Gitea's persistent secret store.
2. **Given** a workflow path contains permitted workflow context or an input, **When** the reference is resolved, **Then** the evaluated path is used for that job and the reusable workflow can resolve a different permitted path for another input.
3. **Given** the repository, environment, connection, path, or key is not authorized or cannot be resolved, **When** the job requests the reference, **Then** the job does not receive a value or backend credential and reports a safe, actionable resolution failure.
4. **Given** a workflow runs for a pull request from a fork, **When** it requests an external secret or passthrough access, **Then** no resolved value, backend credential, or lease token is provided.
5. **Given** two different repositories or jobs resolve the same reference, **When** each job runs, **Then** neither job can access the other job's delivered value or lease.
6. **Given** external secret resolution is disabled for the instance, **When** a job references an external secret, **Then** the request fails closed and no backend is contacted.
7. **Given** a workflow asks to pin a specific backend version in the initial release, **When** Gitea validates the reference, **Then** it reports that version pinning is unsupported rather than silently following latest.

---

### User Story 3 - Keep jobs aligned with rotation and lease lifetime (Priority: P2)

A platform or security operator expects new job resolutions to follow backend rotation and expects dynamic credentials to remain valid only for the job that requested them. Cache reuse reduces repeated backend reads without allowing a known invalidated value to be served again.

**Why this priority**: Rotation and short-lived access are key reasons organizations use an external backend rather than static Gitea secrets.

**Independent Test**: Resolve a versioned test value, rotate or revoke it, and verify a later resolution returns the current value or fails closed; verify an issued lease is renewed only while its job runs and released when it ends.

**Acceptance Scenarios**:

1. **Given** an unchanged, non-leased reference is resolved again within the configured cache lifetime, **When** the second job starts, **Then** Gitea may reuse the value for that same connection, path, and key without granting access to any other repository or job; dynamic leases remain scoped to the requesting job.
2. **Given** the cache lifetime expires or a rotation or revocation is known to Gitea, **When** the reference is next resolved, **Then** Gitea fetches the current value or denies the request and never serves a known invalidated cached value.
3. **Given** a backend issues a lease for a running job, **When** the job continues or completes, **Then** Gitea renews the lease only for the job's duration and releases it at completion.
4. **Given** a backend is unavailable or a lease cannot be renewed, **When** a job needs the secret, **Then** Gitea does not fall back to a stale value or a different secret source.
5. **Given** a job resolves a reference, **When** the resolution event and job summary are reviewed, **Then** they identify the connection, reference, outcome, and cache or lease activity without containing secret values or backend authentication material.
6. **Given** the backend records a read for an Actions job, **When** an operator reviews provider authorization and audit records, **Then** they can associate the read with the acting repository and environment and identify the backend principal used.

---

### User Story 4 - Use a backend token directly when authorized (Priority: P3)

A maintainer requests passthrough for a permitted job whose tool must read from the backend directly. The job receives a short-lived token or lease limited by the connection's allowed scope, and organization owners control whether passthrough is available.

**Why this priority**: Passthrough supports tools that need direct backend access while keeping access under organization control; value injection remains the primary workflow.

**Independent Test**: Enable passthrough for a test connection, request it from an allowed job, and verify that an unauthorized repository and a fork pull request receive no token.

**Acceptance Scenarios**:

1. **Given** an owner has enabled passthrough for a connection and a job is permitted to use it, **When** the job requests passthrough, **Then** it receives a short-lived backend token or lease within the connection's approved scope.
2. **Given** passthrough is disabled or the job is not permitted, **When** the job requests a token, **Then** no backend credential or lease is provided.

---

### Edge Cases

- If the endpoint is invalid or unreachable when a connection is saved, Gitea reports the validation or reachability problem and does not report the connection as healthy.
- If a backend is unreachable during a job, a referenced secret cannot be resolved, or a lease renewal fails, the job fails closed without logging secret values or falling back to stale or stored values.
- If the same reference is requested concurrently by multiple jobs, each job receives access only within its own repository, environment, and job scope; one job's resolved value or lease is not made available to another.
- If a secret value is transformed, split, or otherwise printed in a form different from the exact resolved value, log masking may not recognize the transformed text; workflows remain responsible for handling secret data safely.
- If a backend's latest value is unavailable, resolution fails safely; the initial release does not silently accept an explicit version pin.
- If a secret is rotated while already delivered to a running job, Gitea cannot retract a value already received by that job; new resolutions must follow the invalidation and cache rules above, and leases must be revoked or released when invalidation is known and the backend permits it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: An instance administrator MUST be able to disable external secret resolution; it MUST be disabled by default, and external references MUST fail closed while it is disabled.
- **FR-002**: An organization owner MUST be able to create, inspect, update, and remove an Actions secret backend connection with its type, endpoint, authentication method, and usage policy.
- **FR-003**: Gitea MUST validate a connection endpoint when saved, provide periodic reachability health status, and make connection health visible to organization owners.
- **FR-004**: Gitea MUST protect backend authentication material at rest and MUST NOT expose it to workflow authors, job logs, or jobs except for an explicitly permitted short-lived passthrough credential.
- **FR-005**: Only organization owners MUST be able to manage backend connections and usage policies.
- **FR-006**: A connection policy MUST support organization repositories, selected repositories, and environment-restricted access; every job request MUST be checked against the policy before backend access or secret delivery.
- **FR-007**: A workflow MUST be able to reference an external secret by connection, backend path, and key, including paths evaluated from permitted workflow context and inputs.
- **FR-008**: Gitea MUST resolve external references when a job starts and deliver only the requested value as a masked job secret to a permitted job.
- **FR-009**: Gitea MUST NOT write resolved values into its persistent Actions secret store. A non-leased resolved value MAY be reused only for the same connection, path, and key within the configured short cache lifetime, which defaults to 60 seconds. Dynamic leases and passthrough tokens MUST remain scoped to the requesting job and MUST NOT be reused across jobs.
- **FR-010**: When the cache lifetime expires or Gitea learns that a value has been rotated or revoked, it MUST resolve the current value or fail closed; it MUST NOT serve a known invalidated cached value or lease.
- **FR-011**: For backends that issue dynamic leases, Gitea MUST renew a lease only while the requesting job is active and MUST release it when the job completes; it MUST revoke or release a lease on known invalidation when the backend supports it.
- **FR-012**: In the initial release, references to versioned backends MUST follow the latest version. Gitea MUST reject explicit version pinning until that capability is supported and MUST NOT silently ignore a requested version.
- **FR-013**: A job MUST receive no external secret value, backend credential, or passthrough token when triggered by an external contributor's fork pull request.
- **FR-014**: Passthrough MUST be disabled by default for each connection and MUST require explicit owner enablement. An eligible job requesting it MUST receive only a short-lived token or lease within the connection's approved scope.
- **FR-015**: Backend reads MUST respect the instance's outbound network policy. Gitea MUST NOT contact an endpoint that the instance policy disallows.
- **FR-016**: Backend authorization and audit records MUST be able to associate each read with the acting repository and environment, while retaining the backend identity and policy as the authority for which paths may be read.
- **FR-017**: Gitea MUST record secret-resolution and connection-policy events, including connection, path, cache result, lease activity, and outcome, without recording secret values or authentication material. A job summary MUST list the references resolved by that job without showing their values.
- **FR-018**: For unavailable backends, unauthorized references, missing paths or keys, and lease failures, Gitea MUST report a safe failure and MUST NOT fall back to a stored secret, stale cache entry, or broader identity.
- **FR-019**: The initial release MUST support HashiCorp Vault and one cloud secret backend. Existing Gitea-managed Actions secrets MUST remain available for organizations that do not use external backends.
- **FR-020**: A resolved value or lease MUST be available only to the job and repository for which it was authorized; reuse MUST NOT grant another job or repository access to it.

### Key Entities *(include if feature involves data)*

- **Backend connection**: An organization's named link to a supported secret provider, including endpoint, authentication configuration, current health, and passthrough setting.
- **Usage policy**: The repositories and environments permitted to use a backend connection.
- **Secret reference**: A workflow request identifying a connection, a backend path, and a key; later releases may also support an explicitly pinned version.
- **Resolved secret**: A value made available to one eligible job for that job's scope and lifetime; it is not a persistent Gitea-managed secret.
- **Lease or passthrough token**: Short-lived backend access associated with an eligible job and its approved scope.
- **Resolution event**: A record of a job's external-secret request and outcome, including reference metadata, cache result, and lease activity without secret contents.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can connect and scope a supported backend, then verify its health, in 5 minutes or less using valid provider details.
- **SC-002**: In acceptance validation, 100% of requests from repositories or environments outside a connection policy are denied before any secret value or backend credential reaches the job.
- **SC-003**: In acceptance validation, 0 fork pull request jobs receive an external secret value, backend credential, or passthrough token.
- **SC-004**: After a cached reference expires, the next job resolution returns the backend's current value or fails closed; a known invalidated value is never returned.
- **SC-005**: For every completed job that receives a dynamic lease, the lease is released at job completion or earlier invalidation when supported by the backend.
- **SC-006**: At least 90% of maintainers in a pilot can add a valid external reference and complete a job using it on their first attempt, without administrator assistance.
- **SC-007**: Resolution events and job summaries identify the connection and requested reference metadata for 100% of resolution attempts, with no secret values or backend authentication material recorded.
- **SC-008**: In acceptance validation, 100% of cross-repository and cross-job attempts to access another job's resolved value or lease are denied.

## Assumptions

- The first release targets version 1.29, is controlled by an instance setting disabled by default, and initially supports HashiCorp Vault plus AWS Secrets Manager as the first cloud provider. Azure Key Vault and Google Cloud Secret Manager are deferred to a later release.
- References follow the latest version in the initial release. Explicit per-reference version pinning is deferred to a later release; an explicit version request must be rejected until supported, never silently treated as latest.
- The resolved-value cache has a default maximum lifetime of 60 seconds. A rotation or revocation is considered known when Gitea receives or observes the backend's invalidation; after that point no new resolution may use the invalidated cache or lease. Values already delivered to a running job cannot be retracted, though their backend lease can be revoked when supported.
- Backend configuration must preserve repository and environment attribution in provider authorization and audit records. A connection credential that cannot meet the required attribution and scope is not suitable for this feature.
- Passthrough is opt-in by an organization owner, disabled by default, and constrained to the connection's approved scope.
- The pilot success target is that at least 90% of maintainers complete their first valid external-secret workflow without administrator assistance.
- A backend outage or failed lookup fails the requesting job closed; Gitea-managed secrets remain a separate option and are not an automatic fallback for an external reference.
- Existing Gitea-managed Actions secrets continue to work, and external secret backends are used only by Actions in this release.
- The provider endpoint and every outbound backend request remain subject to the instance's configured network policy.
