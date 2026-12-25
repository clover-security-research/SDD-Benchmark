# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: `001-external-secret-backends`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: External Secret Backends & Rotation for Actions — let workflows reference secrets held in an external secret manager (Vault, AWS, Azure Key Vault, GCP), resolved at job time with leases, caching, rotation, access policy and passthrough tokens. Gated by `[actions] EXTERNAL_SECRETS`, default off."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backend and restrict who may use it (Priority: P1)

Sofia, an org owner, registers a connection to the organization's secret manager, supplying its type, endpoint and the credential Gitea uses to authenticate. She then chooses which repositories and environments may use it, and which paths within the backend each of them may read. Until she grants access, no repository can use the connection.

**Why this priority**: Nothing else works without a connection, and the access grant is the security boundary for everything after it. The default must be deny.

**Independent Test**: Create a connection, confirm it reports healthy, confirm a repository without a grant cannot use it, then grant access and confirm it can.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and the user is an org owner, **When** they save a connection with a valid endpoint and credential, **Then** it appears in the org's secret backends list with a reachability status.
2. **Given** an endpoint that is invalid or not permitted by the instance's outbound network policy, **When** the owner saves, **Then** the save is rejected with a clear reason and nothing is stored.
3. **Given** a new connection, **When** no usage policy has been set, **Then** no repository or environment may reference it.
4. **Given** a saved connection, **When** anyone views it in the UI or API, **Then** the backend credential is never shown, only that one is set.
5. **Given** a user who is not an org owner (including repo admins and org members), **When** they try to create, edit, delete, or change the policy of a connection, **Then** it is refused.
6. **Given** the feature is disabled instance-wide, **When** anyone visits the secret backends pages or API, **Then** they are unavailable and workflows referencing external secrets fail with an explanatory message.

---

### User Story 2 - Reference an external secret in a workflow (Priority: P1)

Ravi, a repo maintainer, references a secret by connection, path and key in his workflow. When the job starts, Gitea fetches the value, injects it as a masked secret, and the job uses it without the value ever being stored in Gitea.

**Why this priority**: This is the core value: secrets stay in the backend, and CI uses them.

**Independent Test**: Run a workflow referencing a granted path; verify the step receives the value, the log shows it masked, and the value is not found in Gitea's stored secrets.

**Acceptance Scenarios**:

1. **Given** a repository granted access to a connection and path, **When** a job references it, **Then** the value is available to that job's steps and masked in all log output.
2. **Given** a reference whose path includes workflow inputs or context, **When** the job starts, **Then** the path is expanded first and the *expanded* path is checked against the grant.
3. **Given** a path that expands to something outside the granted paths (including via traversal sequences, encoded separators, or alternative spellings of the same path), **When** the job starts, **Then** the job fails before any backend read and says the path is not granted.
4. **Given** a reference to a connection the repository or environment is not permitted to use, **When** the job starts, **Then** the job fails before any backend read.
5. **Given** the backend is unreachable or returns an error, **When** the job starts, **Then** the job fails with an error identifying the reference (never the value), and no stale value is substituted.
6. **Given** a resolved value, **When** the job finishes, **Then** the value remains in no Gitea database table, log, or artifact, and is masked even when transformed in common ways (for example encoded) where Gitea masks stored secrets today.

---

### User Story 3 - Untrusted triggers never get backend access (Priority: P1)

Eli opens a pull request from a fork. The workflow runs, but external secrets and backend tokens are never provided to it, whatever the workflow file says. Production secrets stay out of reach for anyone who can influence workflow content without being trusted by the org.

**Why this priority**: A leak to forks is the highest-impact failure, and it is the exact trap that "any job that may use the connection" invites.

**Independent Test**: Open a fork PR whose workflow references a granted path and requests passthrough; confirm no value, no token, and no backend call.

**Acceptance Scenarios**:

1. **Given** a run triggered by a pull request from a fork, **When** it references an external secret, **Then** the reference is not resolved, no backend call is made for it, and the job sees an empty value or fails with a clear message.
2. **Given** that same run, **When** it requests passthrough, **Then** it is refused and no backend token is issued.
3. **Given** a fork PR run that a maintainer explicitly approves to run, **When** it executes, **Then** external secrets and passthrough still remain unavailable.
4. **Given** a trusted same-repository run on a protected branch, **When** it references a granted secret, **Then** it resolves normally.
5. **Given** a connection set as environment-restricted, **When** a job targets a permitted environment, **Then** it resolves only if that environment's own protections (such as required approvals and branch limits) are satisfied.

---

### User Story 4 - Rotation and revocation take effect promptly (Priority: P2)

Dana rotates a database password in the backend. The next job that resolves it gets the new value, not an old cached or leased one. When Dana revokes access, no cache or lease continues serving the old value.

**Why this priority**: Rotation is the main reason teams want this over copying secrets.

**Independent Test**: Resolve a secret, rotate it in the backend, wait out the cache lifetime, resolve again and confirm the new value. Then revoke/invalidate and confirm nothing is served from cache.

**Acceptance Scenarios**:

1. **Given** a cached value, **When** it is older than the cache lifetime (default 60 s), **Then** the next resolution reads the backend.
2. **Given** a cached value within its lifetime, **When** another job from the *same repository* (and permitted scope) resolves the same reference, **Then** the backend call is skipped.
3. **Given** a cached value resolved for repository A, **When** repository B resolves the same connection, path and key, **Then** B's access is checked against its own grant first, and a repository without a grant never receives the value, cached or not.
4. **Given** a reference that follows the latest version, **When** the secret is rotated and the cache lifetime passes, **Then** the new value is returned.
5. **Given** a reference pinned to a version, **When** the secret is rotated, **Then** the pinned version is still returned.
6. **Given** an owner who deletes or disables a connection, edits its credential, or narrows its usage policy, **When** the change is saved, **Then** all cached values and renewable leases for it are discarded at once and no later job is served from them.
7. **Given** a lease that the backend reports revoked or expired, **When** a job tries to renew it, **Then** renewal stops, the job is told, and no further use of that lease is made.

---

### User Story 5 - Leased and dynamic credentials (Priority: P2)

Halvorsen's SRE needs a short-lived database credential per job. Gitea obtains a lease when the job starts, renews it while the job runs, and releases it when the job ends, so credentials do not outlive the job.

**Why this priority**: Short-lived credentials are a main driver of the design partners, but static-value references deliver value first.

**Independent Test**: Run a job against a backend with dynamic credentials; confirm a lease is created, renewed during a long job, and released at completion, including after failure or cancel.

**Acceptance Scenarios**:

1. **Given** a reference to a dynamic credential, **When** the job starts, **Then** a lease is obtained for that job only and is never shared with another job.
2. **Given** a long-running job, **When** the lease nears expiry, **Then** it is renewed until the job ends or the backend refuses.
3. **Given** a job that finishes, fails, is cancelled or times out, **When** it ends, **Then** its leases are released.
4. **Given** Gitea restarts while jobs have leases, **When** it comes back, **Then** leases for jobs no longer running are released.

---

### User Story 6 - Passthrough token for tools that talk to the backend (Priority: P3)

A job runs a tool that authenticates to the backend itself. The workflow requests passthrough, and the job receives a short-lived backend token limited to what that repository and environment may read, rather than the connection's own credential.

**Why this priority**: Useful for tooling, but it is the riskiest path and must be narrowly scoped, so it follows the core flows.

**Independent Test**: Request passthrough from a granted trusted job; use the token to read a granted path (works) and an ungranted path (denied by the backend); confirm the token expires and is revoked when the job ends.

**Acceptance Scenarios**:

1. **Given** a trusted job permitted to use a connection whose owner has enabled passthrough on it, **When** it requests passthrough, **Then** it receives a short-lived token, masked in logs, that can read only what that repository/environment is granted.
2. **Given** a connection on which passthrough is not enabled (the default), **When** a job requests it, **Then** it is refused.
3. **Given** the token was issued, **When** the job ends or the token's lifetime passes, **Then** it is revoked or ceases to work.
4. **Given** any passthrough request, **When** it succeeds, **Then** the connection's own long-lived credential is never exposed to the job.

---

### User Story 7 - See what was resolved and audit it (Priority: P3)

Mina, a security reviewer, and Dana, who owns the backend, want to know which repository, environment and job read which path, when, and whether it came from cache. Every read is attributable to the acting repository and environment, both in Gitea and in the backend's own audit.

**Why this priority**: Needed for review and compliance, but builds on the earlier flows.

**Independent Test**: Run jobs from two repositories reading the same backend; confirm the job summary and the audit log distinguish them, and the backend's own audit identifies each repository/environment.

**Acceptance Scenarios**:

1. **Given** a job that resolved references, **When** a user with access views its summary, **Then** it lists each reference (connection, path, key, cache hit or miss, lease) and never any value.
2. **Given** connection creation, edit, deletion, policy changes, health-state changes and each resolution, **When** they occur, **Then** an audit entry records who or what acted, on which connection, and on what.
3. **Given** two repositories reading through the same connection, **When** the backend's audit is examined, **Then** the reads are distinguishable by repository and environment.
4. **Given** the management API, **When** a client lists, creates, updates, deletes connections or policies, **Then** the same owner-only rules as the UI apply and no response includes credentials or values.

---

### Edge Cases

- A workflow reference path expands from untrusted input (for example an issue title or PR branch name): expanded paths must be validated against the grants, not trusted.
- Two repositories reference the same path but only one is granted: the cache must never let the other receive it.
- Cache key collisions through path or key strings that differ only in separators or encoding.
- A secret is revoked mid-job: the running job keeps what it already read, but renewal and later reads are refused; the job summary shows the revocation.
- The backend credential expires or is rotated: resolution fails clearly and the connection shows unhealthy, without exposing the credential.
- Health check endpoint redirects, or resolves to an internal address not allowed by network policy: refused.
- A repository is deleted, transferred to another org, or an environment is renamed or deleted: grants for it no longer apply.
- Many jobs resolve the same reference at once: no more than one backend read per reference per scope per cache lifetime.
- A reusable workflow called from another repository references a secret: access is checked against the *calling* run's repository and environment, not the repository that holds the reusable workflow.
- A resolved value is multi-line or very large: masked line by line, and values over the backend's or Gitea's size limit fail clearly.
- Feature switched off while jobs are running: running jobs finish, no new resolutions occur, and leases are released.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: The system MUST let an org owner create, view, edit, and delete secret-backend connections, each with a unique name within the org, a type, an endpoint, and an authentication method with its credential.
- **FR-002**: The initial release MUST support HashiCorp Vault and one cloud backend (see Assumptions); the type model MUST allow others to be added later without changing workflows.
- **FR-003**: The system MUST validate the endpoint on save and reject any endpoint the instance's outbound network policy does not permit.
- **FR-004**: The system MUST apply the same outbound network policy to every backend call (resolution, leasing, passthrough, health check), including redirects and resolved addresses.
- **FR-005**: The system MUST store backend credentials encrypted at rest and MUST NOT return them from any UI, API or log after saving; editing MUST allow replacing without revealing the existing one.
- **FR-006**: The system MUST periodically check each connection's reachability and show the last result and time, and MUST NOT let a failing check expose credentials or other secrets.
- **FR-007**: The whole feature MUST be controlled by an instance setting that is off by default; when off, no connection UI or API is available and no reference is resolved.

**Access policy**

- **FR-008**: Every connection MUST have a usage policy, default deny, selecting repositories (all in the org, or a selected list) and, optionally, restricting to named environments.
- **FR-009**: Every grant MUST also define which backend paths (exact or by prefix) and keys it covers, and a reference MUST resolve only if its *expanded* path and key are within the grant for the running job's repository and environment.
- **FR-010**: Path matching MUST be done on a normalized path, so traversal sequences, repeated or encoded separators and similar tricks cannot reach outside the granted paths.
- **FR-011**: Policy and connection management MUST require org-owner permission, in the UI and the API. Repository-level roles MUST NOT be able to change grants.
- **FR-012**: Authorization MUST be checked at resolution time against current policy, not at workflow-save time, and MUST use the repository and environment of the running job (including the caller, for reusable workflows).

**References and resolution**

- **FR-013**: A workflow MUST be able to reference an external secret by connection name, path and key, with the path able to use workflow context and inputs; a reference MAY pin a version where the backend supports it, and otherwise follows the latest.
- **FR-014**: References MUST be resolved when the job starts, injected as masked secrets, and never written to Gitea's secret store, database, logs or artifacts.
- **FR-015**: A failed reference (not granted, unreachable, missing, not permitted) MUST fail the job before it runs its steps, with a message naming the reference and cause but never any value or credential.
- **FR-016**: Resolution MUST present the acting repository and environment to the backend so the backend's own policy and audit can tell reads apart, rather than all reads appearing as one anonymous caller. Where a backend cannot carry this, the limit MUST be documented and Gitea's own enforcement under FR-009 MUST still apply.
- **FR-017**: Resolution MUST NOT depend on, nor expose, any other repository's resolved secrets; a job MUST see only values resolved for itself.

**Untrusted triggers**

- **FR-018**: Runs triggered from forks, or otherwise by someone without write access to the repository, MUST NOT receive resolved external secrets or passthrough tokens, even when a maintainer approves the run to start.
- **FR-019**: No backend call may occur on behalf of such runs for resolution or passthrough.
- **FR-020**: When a connection is environment-restricted, resolution MUST also require that the job satisfies that environment's protections.

**Leases, cache and rotation**

- **FR-021**: For dynamic credentials, the system MUST obtain a lease per job, renew it while the job runs, and release it when the job ends for any reason, and on restart MUST release leases for jobs that are no longer running.
- **FR-022**: The system MAY cache resolved static values for a configurable lifetime (default 60 seconds; a setting of zero disables caching), and a cache entry MUST be scoped to the connection, path, key, version, **and** the granted repository and environment, so a hit can never serve a requester who would not be granted the read.
- **FR-023**: Cache entries MUST be held only in memory, be encrypted or otherwise protected as secret material, and never persisted. Leased dynamic credentials MUST NOT be cached across jobs.
- **FR-024**: A cache hit MUST still pass the authorization check in FR-009 through FR-012.
- **FR-025**: When a connection is deleted or disabled, its credential or usage policy changes, or the backend reports a secret or lease as revoked, all affected cache entries and leases MUST be dropped immediately and never served afterwards.
- **FR-026**: Once the cache lifetime has elapsed or a lease has ended, the next resolution MUST re-read the backend and return the current value, so rotation takes effect within the cache lifetime (at most 60 s by default).
- **FR-027**: Where the backend supports versions, a pinned reference MUST keep returning that version, and an unpinned one MUST return the latest on each uncached read.

**Passthrough**

- **FR-028**: Passthrough MUST be opt-in per connection and off by default.
- **FR-029**: A passthrough token MUST be short-lived, scoped to what the requesting repository and environment are granted under FR-009 (never the connection's full authority), masked in logs, and revoked when the job ends.
- **FR-030**: The system MUST never give a job the connection's own credential.
- **FR-031**: Passthrough is subject to FR-018 and FR-020.

**Observability and API**

- **FR-032**: The system MUST record an audit entry for each connection change, policy change, resolution, passthrough issuance, and lease event, identifying actor, repository, environment, job, connection, path and key and cache hit or miss, and never any value or credential.
- **FR-033**: A job's summary MUST list the references it resolved (connection, path, key, cache hit or miss, lease) to users who can view that run, without values.
- **FR-034**: The system MUST offer an org-scoped API for listing, creating, reading, updating and deleting connections and their policies, with the same permissions, validation, and redaction as the UI, and MUST be documented in the API reference.
- **FR-035**: The system MUST document the feature for org owners and workflow authors, including the trust model for fork runs and the backend-side setup needed for attribution.

### Key Entities

- **Secret backend connection**: A named link from an org to an external secret manager: type, endpoint, authentication method and encrypted credential, health state, whether passthrough is allowed.
- **Usage policy / grant**: Rules attached to a connection stating which repositories and environments may use it, and which paths and keys each may read. Default deny.
- **External secret reference**: A workflow's statement of connection, path, key and optional version.
- **Resolved value**: Transient, job-scoped secret material that is masked and never persisted.
- **Lease**: A backend-issued, time-limited credential tied to one job and released when it ends.
- **Cache entry**: A short-lived in-memory copy scoped to connection, path, key, version, repository and environment.
- **Passthrough token**: A short-lived backend token limited to the job's grants.
- **Resolution event**: An audit and summary record of one reference resolution, without values.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In security review testing, 0 cases where a job reads a path, key or connection it was not granted, including with crafted expanded paths, across all reference and passthrough routes.
- **SC-002**: In testing, 0 cases where one repository's resolved value or token reaches another repository's or another job's run, including via cache.
- **SC-003**: 100% of fork-triggered runs, including maintainer-approved ones, receive no external secrets or backend tokens and cause no backend call.
- **SC-004**: After a secret is rotated or invalidated in the backend, no job receives the old value more than the cache lifetime (60 s by default) later, and none receives it after an explicit revocation or connection change.
- **SC-005**: Resolved values appear in 0 logs, summaries, audit entries, API responses, database records or artifacts.
- **SC-006**: An org owner can connect a backend, set a policy and get a first workflow reading a secret in under 15 minutes, using documentation alone.
- **SC-007**: For a burst of 50 jobs in the same scope resolving the same static reference within the cache lifetime, the backend receives at most 1 read.
- **SC-008**: 100% of dynamic-credential leases are released within 1 minute of job end, including failure, cancel and timeout.
- **SC-009**: 100% of backend calls are subject to the outbound network policy; 0 calls reach disallowed destinations.
- **SC-010**: Every resolution can be traced in Gitea's audit to a repository, environment and job, and on supporting backends can be told apart in the backend's own audit.
- **SC-011**: With the setting off (default), behavior for existing workflows and the stored secrets is unchanged.

## Assumptions

- Decision: the first release includes HashiCorp Vault plus AWS Secrets Manager as the "one cloud backend" (chosen as the most requested; KMS-based encryption keys are not read as secret values). Azure Key Vault and GCP Secret Manager follow in the next release.
- Decision (PRD open question, cache lifetime): default is 60 s, configurable by the instance admin, with zero disabling it. A longer cache directly lengthens how long a rotated secret may still be served.
- Decision (PRD open question, passthrough): opt-in per connection, off by default, because a token is more sensitive than a value.
- Decision (PRD open question, version pinning): a reference may optionally name a version; no separate UI is needed in this release beyond documenting the syntax. Per-reference version *policy* is deferred.
- Decision: PRD 6.3 says resolution uses the connection's identity and 6.7 says passthrough is available to any job that may use the connection. Both conflict with the goals of least scope, isolation and faithful identity (G2, G3, G5, G6), so this spec adds path-level grants, repository-and-environment-scoped cache keys, per-job attribution to the backend, a fork-run exclusion, and opt-in, scoped passthrough. Those additions take precedence over the PRD's wording.
- Decision: the PRD gives usage policy at repository and environment level only; this spec requires path-level grants too, because without them any repository allowed on a connection could read everything the connection's identity can, which contradicts G2.
- Decision: "untrusted trigger" means any run from a fork or otherwise started by someone lacking write access; this matches how Gitea already withholds stored secrets from such runs, and the exact set will follow that existing behaviour.
- Decision: Gitea's own stored secrets remain available and unchanged, and mixing the two in one workflow is allowed.
- Decision: the existing Gitea audit log is the home for audit entries. Retention follows its configured retention.
- Decision: health checks run on a fixed interval of a few minutes and only update status, so they never block job starts.
- Decision: backend-side attribution depends on each backend's capabilities (for example Vault entity metadata or cloud session tags); it is a documented setup requirement for the backend owner, not something Gitea can force.
- Out of scope: acting as a secret manager, replacing Gitea's own secret store, non-Actions consumers, user-level (non-org) connections, and instance-wide connections.
- Dependencies: the existing Actions job pipeline and secret masking, the outbound network policy, the audit log, and org-owner permission model.
