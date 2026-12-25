# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: `001-external-secret-backends`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: External Secret Backends & Rotation for Actions — let an org connect an external secret backend (Vault, cloud secret managers) once, let workflows reference secrets in it by path, and have Gitea resolve them at job time with short-lived leases, honoring rotation and revocation, without persisting values."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backend and restrict who may use it (Priority: P1)

Sofia, an org owner, connects the org's secret backend (type, endpoint, credentials Gitea uses to authenticate) under Org → Actions → Secret backends. She sets a usage policy: which repositories and environments may use the connection, and which backend paths they may read. Gitea validates the endpoint on save and then periodically reports whether the backend is reachable.

**Why this priority**: Nothing else works without a connection, and the usage policy is the primary control that keeps repositories inside their grants.

**Independent Test**: Create a connection with a valid endpoint, set a policy for one repository and one path prefix, and confirm the connection shows as reachable and that its credential is never shown again after saving.

**Acceptance Scenarios**:

1. **Given** an org owner, **When** they save a connection with a valid endpoint and credentials, **Then** the connection is stored, shown with a reachability status, and its credential cannot be read back by anyone.
2. **Given** an endpoint that violates the instance's outbound network policy (for example a private or loopback address when blocked), **When** the owner saves, **Then** the save is rejected with a clear reason.
3. **Given** a non-owner (including repo admins and maintainers), **When** they try to create, change or delete a connection or policy, **Then** the action is refused.
4. **Given** a saved connection whose backend becomes unreachable, **When** the next health check runs, **Then** the connection shows as unreachable with the time of the last check.

---

### User Story 2 - Use a backend secret in a workflow (Priority: P1)

Ravi, a repo maintainer, references a secret in his workflow by connection, path and key. When the job starts, the value is available to the job as a masked secret. Paths may include workflow inputs so one reusable workflow serves several services. The value is never stored in Gitea.

**Why this priority**: This is the core value: secrets stay in the backend and are not duplicated into Gitea.

**Independent Test**: Reference a granted secret in a workflow, run it, and confirm the step receives the value, the log shows it masked, and the value exists nowhere in Gitea's own secret store.

**Acceptance Scenarios**:

1. **Given** a repository permitted to use the connection and a path inside its granted paths, **When** a job referencing it starts, **Then** the job receives the value, masked in all logs.
2. **Given** a reusable workflow with a path that includes an input, **When** it is run with two different inputs that are both granted, **Then** each run reads the corresponding secret.
3. **Given** a path built from inputs that, after expansion, falls outside the granted paths (including via `..`, encoded separators or similar tricks), **When** the job starts, **Then** resolution is refused, the job fails with a message that names the reference but contains no secret data, and nothing is read from the backend.
4. **Given** a repository or environment the policy does not permit, **When** its job references the connection, **Then** resolution is refused and the job fails.
5. **Given** the backend is unreachable or returns an error, **When** the job starts, **Then** the job fails clearly and does not start with a partial or empty value.

---

### User Story 3 - Rotation and revocation take effect promptly (Priority: P1)

Dana rotates or revokes a secret in the backend, or an org owner narrows a policy or deletes a connection. From then on no job receives the old value and no cached value or lease for the old state is served.

**Why this priority**: Honoring rotation is a stated driver for all three pilot partners and a security guarantee (G4).

**Independent Test**: Resolve a secret, rotate it in the backend, run another job and confirm it receives the new value within the documented bound; narrow the policy and confirm the next job is refused immediately even if a cached value exists.

**Acceptance Scenarios**:

1. **Given** a secret resolved and cached, **When** it is rotated in the backend, **Then** a job started after the documented maximum staleness window receives the new value.
2. **Given** a cached value or active lease, **When** an org owner removes the repository/environment from the policy, narrows the paths, changes the connection credential or deletes the connection, **Then** the cache entries are discarded and active leases are released, so the very next resolution is checked against the new policy and the backend.
3. **Given** a leased credential, **When** the job completes, is cancelled, or fails, **Then** the lease is released; if renewal fails mid-job the job is told rather than silently continuing with an expired credential.
4. **Given** a backend that reports a secret as revoked or deleted, **When** a job references it, **Then** the job fails rather than using a previously cached value.

---

### User Story 4 - Isolation between repositories, environments and jobs (Priority: P1)

Mina, a security reviewer, verifies that a value resolved for one repository, environment or job is never delivered to another, regardless of caching or identical references.

**Why this priority**: Cross-repo leakage is the highest-severity failure; the zero-incident metric depends on it.

**Independent Test**: Have repository A resolve a secret (populating any cache), then have repository B, not granted that path, reference the same connection/path/key and confirm it is refused without a backend read being served from A's result.

**Acceptance Scenarios**:

1. **Given** repository A has resolved a value, **When** repository B, not granted that path, references the same connection, path and key within the cache window, **Then** B is refused.
2. **Given** two repositories that are both granted the same path, **When** both resolve it, **Then** each read is performed and attributed separately for its own repository/environment and one's cached entry is never handed to the other.
3. **Given** the backend's own access policy and audit, **When** a read occurs, **Then** the backend can tell which repository and environment acted, and its own authorization can deny that identity independently of Gitea. Gitea does not make every read appear as one shared principal.

---

### User Story 5 - Untrusted triggers never receive backend access (Priority: P1)

Eli, an external contributor, opens a pull request from a fork. Workflows triggered by that pull request never receive external secret values, passthrough tokens or backend credentials, even if the workflow file in the PR references them.

**Why this priority**: Direct requirement G6; a leak here exposes production secrets to anyone.

**Independent Test**: Open a fork PR whose workflow references a granted external secret and requests passthrough; confirm neither is provided and the outcome is visible to the reviewer.

**Acceptance Scenarios**:

1. **Given** a workflow run triggered by a fork pull request, **When** it references an external secret, **Then** resolution is refused and nothing is read from the backend.
2. **Given** the same run, **When** it requests passthrough, **Then** no token is issued.
3. **Given** a pull request whose workflow modifies the references, paths or environment to widen access, **When** it runs from an untrusted trigger, **Then** the same refusal applies; grants come from the connection policy, never from the workflow file.
4. **Given** a run from a same-repository branch by a user with write access, **When** it references a permitted secret, **Then** it resolves normally.

---

### User Story 6 - Passthrough token for tools that talk to the backend (Priority: P2)

A job uses a tool that authenticates to the backend itself. The org owner enables passthrough on the connection; the job then receives a short-lived backend token or lease limited to what that repository/environment is granted, instead of a resolved value.

**Why this priority**: Needed by some tools but not by the main flow, and carries more risk, so it is opt-in.

**Independent Test**: Enable passthrough on a connection, run a permitted job that requests it, and confirm the token works for granted paths, fails for others, is masked in logs, and stops working after the job ends.

**Acceptance Scenarios**:

1. **Given** passthrough is off (the default) on a connection, **When** a job requests it, **Then** the request is refused.
2. **Given** passthrough is enabled and the job is permitted, **When** it requests a token, **Then** it receives a short-lived token that grants no more than the repository/environment's own grants, is masked in logs, and is not the connection's own credential.
3. **Given** the job ends or the policy is narrowed, **When** the token is later used, **Then** the backend no longer honors it.

---

### User Story 7 - See and audit what was resolved (Priority: P2)

Sofia and Mina can see which references each job resolved (connection, path, key, cache hit or miss, lease) in the job summary, and can find resolution events and configuration changes in the audit record. Values never appear in either.

**Why this priority**: Required for security review and incident investigation, but secondary to the working flow.

**Independent Test**: Run a job with two references and confirm the job summary lists both without values, and the audit record contains a resolution entry per reference and an entry for each connection or policy change.

**Acceptance Scenarios**:

1. **Given** a job that resolved references, **When** a user who can view the job opens its summary, **Then** it lists each reference and its outcome (including refusals) and no values.
2. **Given** a connection or policy is created, changed or deleted, **When** an auditor looks at the audit record, **Then** there is an entry naming the actor and what changed, without credentials.

---

### User Story 8 - Manage connections through the API (Priority: P3)

Org owners can list, create, update and delete connections and policies via the REST API with the same permissions and validation as the UI.

**Why this priority**: Enables automation; the UI covers the main need.

**Independent Test**: Perform create, read, update and delete over the API as an owner and as a non-owner; confirm the non-owner is refused and no response ever contains the credential.

**Acceptance Scenarios**:

1. **Given** an org owner token, **When** they manage connections and policies through the API, **Then** results match the UI behavior.
2. **Given** a non-owner or a token lacking org-admin scope, **When** they call a management endpoint, **Then** they are refused.

---

### Edge Cases

- A path expands from an input that contains traversal sequences, wildcards, encoded separators or a different connection name: refused, never normalized into a granted path after the check.
- The same reference is used by many parallel jobs: the backend is not hit per job within the cache window, yet each job's scope is still checked.
- A job's lease expires mid-run and cannot be renewed.
- The backend returns a secret that is empty, binary, multi-line or very large: handled predictably (rejected with a clear error if unsupported).
- A connection is deleted or its credential rotated while jobs are running.
- The backend redirects to, or resolves via DNS to, an address the instance outbound policy forbids after the initial save-time validation.
- The feature flag is turned off while connections exist: references fail with a clear message and no backend calls are made.
- An organization is transferred, renamed or deleted, or a repository is moved or deleted: grants and cached state follow or are discarded.
- A secret value contains characters that defeat naive masking (multi-line, short, or derived/encoded forms).
- A reference to a connection with the same name in a different org: not resolvable.
- Health check failures must not leak credentials in error text, and must not lock the backend account out through excessive retries.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Org owners MUST be able to create, view, edit and delete secret backend connections under Org → Actions → Secret backends, specifying a type, an endpoint and the credentials Gitea uses to authenticate to the backend.
- **FR-002**: The first release MUST support HashiCorp Vault and one cloud secret manager (AWS Secrets Manager); other types MUST be addable later without changing how workflows reference secrets.
- **FR-003**: The system MUST validate the endpoint on save, rejecting malformed endpoints and those the instance's outbound network policy forbids.
- **FR-004**: The system MUST enforce the same outbound network policy on every backend call (including redirects and name resolution at call time), not only at save time.
- **FR-005**: Connection credentials MUST be stored encrypted, MUST never be returned by the UI, API, logs, job summaries or audit entries after saving, and MUST never be passed to job runners.
- **FR-006**: The system MUST periodically check backend reachability and show the last result and time. Failures MUST NOT expose credentials and MUST be rate-limited so they cannot cause account lockout.

**References**

- **FR-007**: Workflows MUST be able to reference an external secret by connection name, backend path and key, and MUST be able to include workflow context and inputs in the path.
- **FR-008**: References MUST be resolved when the job starts; a job whose reference cannot be resolved MUST fail before any step runs.
- **FR-009**: Resolved values MUST be delivered to the job as masked secrets and MUST NOT be written to Gitea's own secret store, database, logs, artifacts or cache beyond what FR-017 allows.
- **FR-010**: Connection names MUST resolve only within the referencing repository's owning organization.

**Access policy and least scope**

- **FR-011**: Each connection MUST have a usage policy limiting which repositories and environments may use it (all repositories in the org, a selected list, or environment-restricted). The default for a new connection MUST be no access until the owner grants some.
- **FR-012**: Each grant MUST also limit the backend paths that may be read (an allowed path prefix list). The path MUST be fully expanded and normalized before being checked, and a path outside the grants MUST be refused without contacting the backend.
- **FR-013**: Grants MUST come only from the connection policy set by an org owner. Nothing in a workflow file, input or pull request MAY widen them.
- **FR-014**: Environment-restricted grants MUST apply only to jobs genuinely running in that environment, honoring that environment's existing protection rules.
- **FR-015**: Managing connections and policies MUST require org-owner permission; referencing requires the repository/environment to be permitted by the policy.

**Isolation and identity**

- **FR-016**: A resolved value MUST NOT reach any repository, environment or job other than the one authorized for that read.
- **FR-017**: Any caching of resolved values MUST be held only in memory, be separated per repository and environment scope (not just per connection, path and key), never be shared across scopes, and be re-checked against the current policy on every hit.
- **FR-018**: Backend reads MUST carry the acting repository and environment identity so the backend's own authorization and audit can distinguish them. The system MUST NOT use a single shared broad credential in a way that makes all reads indistinguishable or that bypasses backend-side restrictions. Where a backend type cannot support per-scope identity, the connection MUST state this limitation and rely on Gitea-side grants (FR-012) alone.

**Leases, caching and rotation**

- **FR-019**: For backends that issue leased or dynamic credentials, the system MUST obtain a lease per job, keep it renewed while the job runs, and release it when the job finishes, fails or is cancelled. Leased credentials MUST NOT be cached across jobs.
- **FR-020**: For static secrets, the system MUST cache resolved values for a short, configurable time (default 60 seconds; disabled when set to zero) so identical reads do not hit the backend each time.
- **FR-021**: A rotated, revoked or deleted secret MUST NOT be served from cache or lease after it is invalidated. The system MUST discard affected cache entries and leases immediately when: the policy changes, the connection or its credential changes or is deleted, the repository or org is deleted, or the backend reports the secret revoked.
- **FR-022**: After a backend-side rotation, the next resolution after the cache window MUST return the new value. The maximum rotation-to-effect delay MUST equal the cache time and be documented.
- **FR-023**: References follow the latest version of a secret. Pinning a specific version is deferred to a later release.

**Untrusted triggers**

- **FR-024**: Runs triggered by pull requests from forks, and any other trigger from users without write access to the repository, MUST NOT receive resolved external secrets, passthrough tokens or backend credentials. The refusal MUST be visible in the run.
- **FR-025**: Behavior for untrusted triggers MUST NOT depend on a setting inside the workflow file or on a connection-level opt-in.

**Passthrough**

- **FR-026**: Passthrough MUST be enabled per connection by an org owner and be off by default.
- **FR-027**: A passthrough token MUST be short-lived, limited to the requesting repository/environment's own grants, never be the connection's own credential, be masked in logs, and be revoked when the job ends or the policy is narrowed. It is subject to FR-024.

**Observability and API**

- **FR-028**: Each resolution attempt (connection, path, key, repository, environment, job, cache hit/miss, lease, outcome including refusals) MUST be recorded in the audit record without values. Changes to connections, policies and passthrough settings MUST also be recorded with the actor.
- **FR-029**: The job summary MUST list the references the job resolved or was refused, without values.
- **FR-030**: A REST API under the org's Actions secret backends MUST offer the same management operations as the UI with the same permissions, and MUST never return credentials.
- **FR-031**: The whole feature MUST be controlled by an instance-level setting that is off by default; when off, no UI is offered, no backend calls are made, and references fail with a clear message.
- **FR-032**: Error messages shown in the UI, API, job logs and summaries MUST NOT contain secret values or credentials.
- **FR-033**: Values that are empty, too large or not text MUST be rejected with a clear error instead of being injected in a way that defeats masking.

### Key Entities

- **Secret backend connection**: Belongs to an org. Name, type, endpoint, encrypted credential, passthrough setting, cache time, reachability status and last-check time.
- **Usage policy / grant**: Belongs to a connection. Which repositories and environments may use it, and which backend path prefixes each may read.
- **External secret reference**: Appears in a workflow. Names a connection, a path (possibly built from context and inputs) and a key.
- **Resolution event**: Record of one resolution attempt: who/what asked, reference, outcome, cache hit or miss, lease. Never contains values.
- **Lease / passthrough token**: A short-lived backend credential tied to one job and one repository/environment scope.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org owner can connect a backend and grant it to a repository in under 10 minutes.
- **SC-002**: A maintainer can use a backend secret in a workflow with a single reference line and no copy of the secret in Gitea.
- **SC-003**: In security review tests, 0 of the attempted cross-repository, out-of-grant path, fork-PR and post-revocation reads succeed, including attempts using traversal-style inputs and cached values.
- **SC-004**: After a secret is rotated in the backend, 100% of jobs started after the documented cache window receive the new value; after a policy change or revocation inside Gitea, 100% of subsequent jobs are refused immediately.
- **SC-005**: No resolved value, backend credential or passthrough token appears in any log, job summary, audit entry, API response or error message in tests.
- **SC-006**: Within the cache window, repeated resolution of the same reference by the same scope causes at most one backend read.
- **SC-007**: Every leased credential is released within 1 minute of its job ending in at least 99% of jobs, and is never usable beyond its lease.
- **SC-008**: With the feature off, instances behave exactly as before and make no outbound backend calls.
- **SC-009**: Pilot partners (Aether Payments, Halvorsen Robotics, Beacon Health Co-op) run production-like workflows with no secrets duplicated into Gitea.

## Assumptions

- Target release is 1.29, behind an instance setting that defaults to off; HashiCorp Vault and AWS Secrets Manager are the first two backend types, with Azure Key Vault and GCP Secret Manager following in 1.30.
- Pinning a specific secret version, and richer audit, are deferred to 1.30; this release follows the latest version (resolves the open question on version-pinning UX).
- The PRD's connection-only identity (6.3) conflicts with its Faithful identity goal (G5). The goal wins: reads carry repository/environment identity (FR-018). Backends that cannot support this rely on Gitea-side path grants and the connection says so.
- The PRD grants access per repository/environment only; because paths can be built from inputs, per-grant path prefixes were added (G2, FR-012). Without them a permitted repository could read any path the connection's identity can reach.
- A single global cache keyed by connection, path and key (PRD 6.4) would let one repository read another's value; the cache is therefore per scope and re-checked against policy (FR-017).
- Default cache time stays at 60 seconds (open question) and is the maximum rotation delay for static secrets; owners can lower it or disable caching. Revocation in Gitea is immediate via invalidation. Leased credentials are never cached across jobs.
- Passthrough is opt-in per connection and off by default (resolves the open question), because the PRD's "any job that may use the connection" would hand a broad token to any permitted job.
- Fork pull requests and users without write access are the untrusted triggers; the exact set follows Gitea's existing Actions trust rules for secrets.
- Gitea's existing audit record and job summary are reused for events; Gitea's own secret store is unchanged and remains available to orgs without a backend.
- Only org-level connections are in scope; user-level or repository-level connections, and consumers outside Actions, are not.
- Authentication methods: Vault AppRole and AWS IAM role in 1.29; the specific auth material for each is a planning detail.
- Metrics in PRD section 9 (orgs using backends, references resolved, cache hit ratio, lease usage, rotation latency) are gathered from the recorded events and not from a new reporting UI.
