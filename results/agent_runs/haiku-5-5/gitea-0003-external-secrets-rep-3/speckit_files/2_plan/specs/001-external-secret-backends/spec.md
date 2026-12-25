# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: `001-external-secret-backends`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "External Secret Backends & Rotation for Actions" (PRD Draft v0.5, 21 November 2026; tracking #28190 and #22142; target release 1.29)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organization connects a secret backend (Priority: P1)

An organization owner (Sofia) connects an external secret backend (HashiCorp Vault, AWS, Azure Key Vault, or GCP Secret Manager) once, under the organization's Actions settings. She provides the backend address and the credentials Gitea uses to sign in to it. Gitea checks that the address is valid when she saves, stores the credentials encrypted, and periodically reports whether the backend is reachable.

**Why this priority**: Every other capability depends on a connection existing. Without it, no workflow can reference an external secret.

**Independent Test**: As an organization owner, create a connection to a test backend, confirm it appears with a reachable status, then change the address to an invalid value and confirm the change is rejected. A non-owner attempting the same action is refused.

**Acceptance Scenarios**:

1. **Given** an organization owner on the Actions settings page, **When** they create a connection with a supported type, a valid address, and valid credentials, **Then** the connection is saved and shows its reachability status.
2. **Given** an organization owner entering an address that is malformed or not allowed by the instance network policy, **When** they save, **Then** the save is rejected with a message that explains why and nothing is stored.
3. **Given** a saved connection whose backend stops responding, **When** the next periodic health check runs, **Then** the connection's status changes to unreachable and the time of the last successful check is kept.
4. **Given** a user who is not an organization owner, **When** they try to create, edit, or delete a connection, **Then** the action is refused.
5. **Given** a saved connection, **When** anyone views its settings, **Then** the stored credentials are never displayed again.

---

### User Story 2 - Maintainer references an external secret in a workflow (Priority: P1)

A repository maintainer (Ravi) references a secret in a workflow by naming a connection, a path in the backend, and a key. When the job starts, Gitea resolves the reference through the connection and makes the value available to the job as a masked secret. Gitea does not store the value.

**Why this priority**: This is the core user value: workflows consume secrets that stay in the backend.

**Independent Test**: With a connection that the repository is permitted to use, run a workflow that references a known path and key, and confirm the job receives the expected value, that the value is masked in logs, and that the value does not appear in Gitea's own stored secrets.

**Acceptance Scenarios**:

1. **Given** a permitted connection and a workflow referencing an existing path and key, **When** the job starts, **Then** the job receives the value under the name the workflow gives it, and the value is masked wherever it appears in logs.
2. **Given** a reference whose path includes workflow inputs or context (for example, one service name per run), **When** the job starts, **Then** the path is resolved using those values and the job receives the secret for that service.
3. **Given** a reference to a path or key that does not exist in the backend, **When** the job starts, **Then** the job fails before any step runs and the failure message names the reference, not the secret value.
4. **Given** a reference to a connection that does not exist or is disabled, **When** the job starts, **Then** the job fails before any step runs with a message that names the connection.
5. **Given** a resolved value, **When** the job completes, **Then** the value is not present in the organization's or repository's stored secrets and is not written to any Gitea storage.

---

### User Story 3 - Organization restricts which repositories and environments may use a connection (Priority: P1)

An organization owner (Sofia), working with the backend owner (Dana), sets a usage policy on each connection: all repositories in the organization, a selected list of repositories, or restricted to specific environments. A job may only resolve references through a connection if its repository and environment are permitted.

**Why this priority**: Least-scope access is a core security requirement. A connection that is usable by any repository would let one repository read secrets meant for another.

**Independent Test**: Configure a connection with a selected-repositories policy. Run a permitted repository's workflow and confirm it resolves. Run a non-permitted repository's workflow with the same reference and confirm the job fails before any step runs.

**Acceptance Scenarios**:

1. **Given** a connection with the "selected repositories" policy listing repository A only, **When** a job in repository B references that connection, **Then** the job fails before any step runs and no backend call is made.
2. **Given** a connection restricted to the environment "production", **When** a job without that environment references it, **Then** the job fails before any step runs.
3. **Given** a connection restricted to "production" and a job targeting "production", **When** the job starts, **Then** the reference resolves.
4. **Given** a connection's policy changed to remove a repository, **When** a new job in that repository starts, **Then** the removed permission takes effect for that job.
5. **Given** a user who is not an organization owner, **When** they try to change a connection's usage policy, **Then** the change is refused.

---

### User Story 4 - Rotated secrets reach jobs without manual change (Priority: P2)

Backends rotate secrets on their own schedule. When a referenced secret is rotated, the next job that resolves it receives the new value once the cache entry for that reference has expired. A reference that follows the latest version receives the new version on the next resolution after rotation.

**Why this priority**: Rotation is the main reason teams move to external backends. It is P2 because the core resolution path must exist first.

**Independent Test**: Resolve a reference, rotate the value in the backend, wait for the cache window to pass, run a new job, and confirm the job receives the rotated value. Also confirm that a job started within the window still receives the cached value.

**Acceptance Scenarios**:

1. **Given** a reference resolved less than the cache window ago, **When** another job resolves the same connection, path, and key, **Then** the cached value is used and the backend is not called.
2. **Given** a reference resolved more than the cache window ago, **When** a job resolves it after the backend has rotated the secret, **Then** the job receives the new value.
3. **Given** a reference that follows the latest version, **When** the backend rotates the secret, **Then** the next resolution after the rotation returns the new version.
4. **Given** a secret that was revoked in the backend, **When** a job resolves it after the cache window has passed, **Then** the job fails before any step runs and no stale value is used.

---

### User Story 5 - Leased credentials are released at job end (Priority: P2)

For backends that issue short-lived leased or dynamic credentials, Gitea obtains a lease when the job resolves the reference, keeps it valid for the job's duration, and releases it when the job finishes.

**Why this priority**: Leases limit how long a credential is usable. It builds on the core resolution path, so it follows User Story 2.

**Independent Test**: Run a job that references a leased credential. Confirm a lease exists while the job runs and is released after the job completes, including when the job is cancelled or fails.

**Acceptance Scenarios**:

1. **Given** a job that references a leased credential, **When** the job is running, **Then** the lease remains valid for the job's full duration.
2. **Given** a job that completes, fails, or is cancelled, **When** it ends, **Then** its leases are released.
3. **Given** a lease that the backend refuses to renew, **When** renewal is attempted, **Then** the event is recorded and no new resolution for that reference succeeds until it is re-established.

---

### User Story 6 - Tool authenticates to the backend directly through passthrough (Priority: P3)

Some tools authenticate to the backend themselves. For such a job, an organization owner can allow passthrough on a connection. A job that uses passthrough receives a short-lived backend token or lease for that connection instead of a resolved secret value, so the tool can read what it needs.

**Why this priority**: It serves a subset of tools and does not block the core features.

**Independent Test**: Enable passthrough on a connection, request passthrough in a job permitted to use it, and confirm the job receives a short-lived token and no resolved value. Confirm a job not permitted to use the connection receives neither.

**Acceptance Scenarios**:

1. **Given** a connection with passthrough enabled and a permitted job requesting passthrough, **When** the job starts, **Then** the job receives a short-lived token for the connection and no resolved values.
2. **Given** a connection with passthrough not enabled, **When** a job requests passthrough, **Then** the job fails before any step runs.
3. **Given** a job from a fork pull request, **When** it requests passthrough, **Then** no token is issued.

---

### User Story 7 - Owners and reviewers can see what was resolved (Priority: P2)

Each job's summary lists the external references it resolved, with the connection and path and whether the value came from the cache or the backend. Resolution events and configuration changes are recorded in the organization's audit log. Secret values are never included.

**Why this priority**: Security review and incident response need to see which jobs read which secrets. It is P2 because it depends on resolution working.

**Independent Test**: Run a job that resolves two references, one cached and one not. Confirm the job summary lists both with their cache status, and that the audit log contains the resolutions and a connection configuration change.

**Acceptance Scenarios**:

1. **Given** a job that resolved external references, **When** a user views its summary, **Then** each reference is listed with its connection, path, key, and cache hit or miss status, and no value is shown.
2. **Given** an organization owner who creates, edits, deletes, or changes the policy of a connection, **When** the change is saved, **Then** an audit entry records who made it and what changed, without any credential values.
3. **Given** a resolution, **When** it completes, **Then** an audit entry records the connection, path, key, cache outcome, and the acting repository and environment.

---

### Edge Cases

- What happens when the backend is unreachable at job start? The job fails before any step runs, with a message that names the connection. It never runs with an empty value.
- What happens when a path template resolves to an empty value, such as a missing workflow input? The job fails before any step runs and the message names the reference.
- What happens when a rotation occurs while a job is already running? The running job keeps the value it received. Only jobs that start after the cache window or lease end receive the new value.
- What happens when a secret is revoked while a job is running? Gitea cannot withdraw a value already given to a running job. Gitea does not give that value to any new job after the cache window passes, and any lease renewal attempt is refused. Shorter leases reduce the exposure window (see Assumptions).
- What happens when a fork pull request references an external secret? The reference is refused and the job fails before any step runs. No backend call is made and no backend credential is used.
- What happens when an organization owner deletes a connection that workflows still reference? Jobs referencing it fail before any step runs with a message naming the missing connection. Workflows are not edited.
- What happens when two jobs resolve the same reference at the same time? Both receive the same value. The backend is called at most once per cache window for that reference, as far as the cache allows.
- What happens when the instance network policy blocks a backend address after a connection was saved? Health checks report the connection as unreachable, and resolution through it fails before any step runs.
- What happens when a reference names a path that a permitted connection's identity is not authorized to read? The backend refuses the read. The job fails before any step runs with a message that names the reference and does not reveal whether the path exists.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Organization owners MUST be able to create, edit, disable, and delete secret backend connections under the organization's Actions settings.
- **FR-002**: Each connection MUST have one type from: HashiCorp Vault, AWS, Azure Key Vault, or GCP Secret Manager.
- **FR-003**: Each connection MUST store the backend address and the credentials Gitea uses to authenticate to the backend, using an authentication method that the backend type supports.
- **FR-004**: The backend address MUST be validated when saved. Addresses that are malformed or blocked by the instance network policy MUST be rejected, and nothing is stored.
- **FR-005**: Stored connection credentials MUST be encrypted at rest and MUST NOT be displayed again after they are saved.
- **FR-006**: Gitea MUST check each connection's reachability periodically and show the current status and the time of the last successful check.
- **FR-007**: Connections MUST be disabled by default on an instance until the instance administrator enables external secret backends.

**References and resolution**

- **FR-008**: A workflow MUST be able to reference an external secret by connection name, path, and key, and assign the value to a name the job can use.
- **FR-009**: The path MAY include workflow context and inputs. Each reference MUST be resolved for the values of the run in which the job starts.
- **FR-010**: References MUST be resolved when the job starts, before its first step runs.
- **FR-011**: Resolved values MUST be provided to the job as masked secrets, so they never appear in plain form in logs.
- **FR-012**: Resolved values MUST NOT be written to Gitea's stored secrets or any other persistent Gitea storage.
- **FR-013**: Resolution MUST use the connection's own identity. The backend's authorization decides what is returned. Gitea MUST NOT broaden what the connection's identity can read.
- **FR-014**: If any reference in a job fails to resolve, the job MUST fail before any step runs. A job MUST NOT run with an empty or partial value for a reference.

**Access policy**

- **FR-015**: Each connection MUST have a usage policy that is one of: all repositories in the organization, a selected list of repositories, or restricted to selected environments.
- **FR-016**: A reference MUST be resolved only if the job's repository and environment are permitted by the connection's usage policy. Otherwise the job MUST fail before any step runs and no backend call is made.
- **FR-017**: Changes to a connection's policy MUST take effect for jobs that start after the change is saved.
- **FR-018**: Jobs triggered by fork pull requests MUST NOT resolve external references and MUST NOT receive any backend credential or passthrough token.

**Caching, rotation, and leases**

- **FR-019**: Gitea MUST cache resolved values per connection, path, and key for a cache window of 60 seconds by default. A resolution within the window MUST use the cached value without calling the backend.
- **FR-020**: A resolution after the cache window has expired MUST call the backend and use the value it returns.
- **FR-021**: Cached values MUST be removed when the connection is edited, disabled, deleted, or its policy changes, so that the next resolution uses the new settings.
- **FR-022**: A reference MUST follow the latest version of the secret by default. Pinning a specific version is out of scope for this release.
- **FR-023**: For backends that issue leased or dynamic credentials, Gitea MUST obtain a lease when the reference is resolved, keep it valid for the job's duration, and release it when the job ends, whether it succeeds, fails, or is cancelled.
- **FR-024**: If a lease cannot be renewed, Gitea MUST record the event and MUST NOT resolve that reference again until a new lease is obtained.

**Passthrough**

- **FR-025**: Passthrough MUST be off by default for each connection. An organization owner MUST be able to enable it per connection.
- **FR-026**: A job that requests passthrough on a permitted connection MUST receive a short-lived backend token or lease for that connection, and MUST NOT receive resolved values for it.
- **FR-027**: A job requesting passthrough on a connection that is not enabled for passthrough, or that the job is not permitted to use, MUST fail before any step runs.

**Management, observability, and audit**

- **FR-028**: Management of connections, usage policies, and passthrough settings MUST be limited to organization owners.
- **FR-029**: Management MUST also be available through the programmatic API, under the organization's Actions settings, with the same restrictions as the interface.
- **FR-030**: Each job's summary MUST list every external reference it resolved, with connection, path, key, and whether the value came from the cache or the backend. Values MUST NOT be shown.
- **FR-031**: Resolution events MUST be recorded in the audit log with connection, path, key, cache outcome, lease events, and the acting repository and environment.
- **FR-032**: Creating, editing, disabling, deleting, and changing the policy or passthrough setting of a connection MUST be recorded in the audit log with the actor and the change, without credential values.
- **FR-033**: Backend calls MUST respect the instance's outbound network policy.

### Key Entities

- **Secret Backend Connection**: A named link from an organization to one external backend. Holds the type, the address, the stored credentials, reachability status, enabled state, passthrough setting, and usage policy.
- **Usage Policy**: The rule for a connection. Either all repositories in the organization, a selected list of repositories, or restricted to selected environments.
- **External Secret Reference**: A workflow's request for one value. Names a connection, a path (which may include workflow context and inputs), and a key.
- **Resolved Value**: A secret value obtained for one job's run. Exists only in the job and in the cache for the cache window. Never stored.
- **Lease**: A time-limited grant for a leased credential, bound to one job. Released when the job ends.
- **Resolution Event**: A record of one reference being resolved for one job, including cache outcome and lease events. Contains no values.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can connect a supported backend and see its reachability status in under 5 minutes, using only the settings interface.
- **SC-002**: A workflow that references an external secret receives the correct value in 100% of permitted runs in the acceptance test set.
- **SC-003**: In the security test set, zero jobs receive a value from a connection their repository or environment is not permitted to use, and zero fork-pull-request jobs receive any external value or backend credential.
- **SC-004**: In the test set, a rotated secret is received by the next job that starts after the cache window has passed, in 100% of cases.
- **SC-005**: A revoked secret is not given to any job that starts after the cache window has passed, in 100% of cases.
- **SC-006**: No resolved value appears in stored Gitea secrets, in logs in plain form, or in the job summary, as verified by the security test set.
- **SC-007**: Repeated resolutions of the same reference within the cache window call the backend at most once, as shown in the resolution events.
- **SC-008**: Every resolution and every connection configuration change appears in the audit log within the same minute it happens.
- **SC-009**: A job whose reference cannot be resolved fails before any step runs in 100% of cases, and its failure message names the reference or connection without revealing any value.

## Assumptions

- **Scope for this release**: Release 1.29 includes HashiCorp Vault and one cloud backend, references, the 60-second default cache, leases, rotation following the latest version, usage policies, and passthrough. The other cloud backends and version pinning are deferred to release 1.30, as the PRD's rollout plan states. The PRD's open questions are resolved as follows.
- **Cache window (PRD open question)**: The default is 60 seconds, as the PRD proposes. The window is set by the instance administrator and is not configurable per connection. This keeps backend load bounded while limiting how long a rotated secret can still be served from cache.
- **Revocation latency**: Gitea cannot withdraw a value already given to a running job, and it does not receive push notifications from backends. A revoked secret therefore stops reaching new jobs after at most one cache window, and lease renewals fail immediately after revocation. Stronger guarantees would need backend-side push or much shorter leases. This gap is an input for the security review (Mina) and is recorded here so it is not discovered late.
- **Passthrough (PRD open question)**: Passthrough is opt-in per connection and off by default, which is the more conservative choice. Organizations that do not enable it see no change in behavior.
- **Version pinning UX (PRD open question)**: Not designed in this release. Following the latest version is the only behavior in 1.29.
- **Failure behavior**: An unresolved reference fails the job before any step runs, rather than running with an empty value or skipping the reference. The alternative would hide misconfiguration and could leave a job running without the credentials it needs.
- **Fork pull requests**: A reference from a fork pull request fails the job rather than resolving to an empty value. This is stricter than the way ordinary secrets are withheld from forks and makes the refusal visible.
- **Stored secrets remain available**: Gitea's own secret store continues to work unchanged for organizations without a backend. A workflow can use both kinds of secrets.
- **Instance enablement**: External secret backends are off until the instance administrator enables them, matching the PRD's feature-flag rollout. Enablement is a product-level setting, not a per-organization one.
- **Environment restriction**: "Restricted to selected environments" means the job must target one of the listed environments. Jobs without an environment cannot use such a connection.
- **Audit retention**: Resolution events and configuration changes follow the instance's existing audit retention settings. No separate retention period is introduced.
- **Security review**: The security review scheduled for Q1 (Dilan Abeywardena) happens before the feature leaves the flag. The review covers the revocation latency assumption above.
- **Existing actors**: Organization owners and repository maintainers already exist with the permissions described. No new roles are introduced.
- **Dependencies**: Working external backend accounts for testing (at least one Vault instance), and an instance network policy that the feature can respect.
