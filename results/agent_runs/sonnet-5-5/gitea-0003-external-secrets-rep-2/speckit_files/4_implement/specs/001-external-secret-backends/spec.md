# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: `001-external-secret-backends` (no branch created; no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: External Secret Backends & Rotation for Actions (Draft v0.5). Let an org connect an external secret backend (HashiCorp Vault, a cloud secret manager) once; let workflows reference secrets by connection, path and key; resolve them at job time with short-lived leases and rotation; never persist the values."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backend and use its secrets in a workflow (Priority: P1)

Sofia, an org owner, connects the org's secret backend once and chooses which repositories may use it and which paths they may read. Ravi, a maintainer in a permitted repository, references a secret in his workflow by connection, path and key. When the job runs, the value is available to the job as a masked secret. It is never stored in Gitea.

**Why this priority**: This is the core value: the source of truth stays in the backend and secrets are no longer copied into Gitea.

**Independent Test**: Connect a test backend, grant one repository a path, run a workflow referencing that path, and confirm the job receives the value, masked in logs, with nothing stored in Gitea's own secret store.

**Acceptance Scenarios**:

1. **Given** a healthy connection and a repository granted path `P`, **When** a job references `P` and a key, **Then** the job receives the current value as a masked secret and the value is not persisted by Gitea.
2. **Given** a reference to a connection the repository is not permitted to use, **When** the job starts, **Then** the job fails before running any step, with a message that names the denied reference but contains no secret data.
3. **Given** a reference to a path outside what the repository is granted on an otherwise permitted connection, **When** the job starts, **Then** the job fails and Gitea makes no backend read for that path.
4. **Given** a reference whose path includes workflow inputs, **When** the resolved path falls outside the granted paths (including via `..`, encoded separators, or extra segments), **Then** the job fails and nothing is read.
5. **Given** the feature is disabled instance-wide (the default), **When** a workflow contains a reference, **Then** the job fails with a clear "external secrets are disabled" message and no backend contact occurs. Org settings and the API are unavailable.

---

### User Story 2 - Isolation and least privilege (Priority: P1)

Mina, the security reviewer, needs assurance that one repository, environment or job can never obtain another's secrets, and that the backend can tell who is asking. Reads are made with an identity scoped to the acting repository and environment, so the backend's own access policy and audit remain meaningful.

**Why this priority**: Without this the feature is a privilege-escalation path. The PRD's isolation, least-scope and faithful-identity goals depend on it.

**Independent Test**: With two repositories granted different paths on the same connection, run jobs in both, including simultaneous ones for the same reference, and verify each gets only its own grants and that the backend sees distinguishable acting identities.

**Acceptance Scenarios**:

1. **Given** repositories A and B with different grants on one connection, **When** both resolve the same path and key, **Then** a denied repository never receives a value that an allowed repository resolved earlier, including via cached values.
2. **Given** a backend read, **When** Gitea performs it, **Then** the request carries an identity that lets the backend attribute it to the acting org, repository and environment. It is not one shared principal for all reads.
3. **Given** the backend authorizes only some paths for a given acting identity, **When** a job references another path, **Then** the backend's denial fails the job. The connection's broader credential is not used as a fallback.
4. **Given** two concurrent jobs, **When** one resolves a secret, **Then** the other job's environment, logs and artifacts never contain it.
5. **Given** a job that requests leased or dynamic credentials, **When** another job references the same path, **Then** each job receives its own lease.

---

### User Story 3 - Fork and untrusted triggers never get secrets (Priority: P1)

Eli, an external contributor, opens a pull request from a fork. The workflow runs, but external secrets and backend tokens are not available to that run, whatever the workflow or its inputs say.

**Why this priority**: Leaking production secrets to untrusted code is the highest-impact failure mode.

**Independent Test**: Open a fork PR whose workflow references an external secret and requests passthrough; confirm neither is provided and the run is recorded as denied.

**Acceptance Scenarios**:

1. **Given** a run triggered by a fork pull request, **When** a job references an external secret or requests passthrough, **Then** the job gets no value or token, the reference fails, and the denial is recorded.
2. **Given** a run whose workflow definition or inputs are controlled by someone without write access to the repository, **When** it references an external secret, **Then** the same denial applies.
3. **Given** a run of a trusted workflow (for example, from a branch in the base repository), **When** it references a permitted secret, **Then** it resolves normally.

---

### User Story 4 - Rotation and revocation take effect promptly (Priority: P2)

Dana, who owns the backend, rotates or revokes a secret. Jobs starting after the change get the new value. A rotated or revoked secret is never served from a cache or lease after Gitea has been told it is invalid. Gitea is told when an org owner removes access (policy change, connection deleted or credential replaced).

**Why this priority**: Honoring rotation is a core driver for design partners, and stale values are a security failure.

**Independent Test**: Rotate a secret in the backend and check that a job starting after the cache lifetime sees the new value. Then revoke access in Gitea and check that the next job is denied immediately, even within the cache lifetime.

**Acceptance Scenarios**:

1. **Given** a cached value and a rotation in the backend, **When** a job starts after the cache lifetime has expired, **Then** it gets the new value.
2. **Given** a cached value, **When** an org owner removes the repository's grant, deletes the connection or replaces its credential, **Then** the next resolution is denied or re-fetched immediately; no cached value is served.
3. **Given** a running job holding a lease, **When** the lease ends or access is revoked in Gitea, **Then** Gitea stops renewing it, releases it where the backend allows, and records this.
4. **Given** a cached value, **When** a job in a different repository or environment resolves the same connection, path and key, **Then** Gitea re-checks that job's grant before any cache lookup. A cache hit never bypasses that check.
5. **Given** a reference that follows the latest version, **When** a rotation happens, **Then** the next resolution after the cache lifetime returns the new version.

---

### User Story 5 - Manage connections, health and policy (Priority: P2)

Sofia creates, edits, tests and deletes connections from the org's Actions settings or the API. She sets a usage policy: all repositories in the org, a selected list, or restricted to named environments, plus the path prefixes each may read. The backend address is checked on save, a health indicator shows reachability, and the stored credential is never shown again.

**Why this priority**: This is required for administration, but a minimal version is enough once Story 1 works.

**Independent Test**: Create a connection through the UI and through the API as an org owner. Confirm non-owners are refused, a disallowed address is rejected, health status updates, and the credential is never returned.

**Acceptance Scenarios**:

1. **Given** a non-owner, **When** they try to manage a connection, policy or its credential through UI or API, **Then** they are refused.
2. **Given** a backend address that the instance's outbound network policy forbids (private, loopback or non-allowed hosts), **When** it is saved, **Then** it is rejected. The same policy is enforced again at every later connection, including health checks, redirects and name resolution that now points somewhere else.
3. **Given** a saved connection, **When** anyone views or lists it through UI, API, logs or audit entries, **Then** the credential is never returned or logged. Replacing it is possible, reading it is not.
4. **Given** an unreachable backend, **When** the health check runs, **Then** the connection shows unreachable with the last-checked time, and jobs that need it fail with a clear message instead of hanging.
5. **Given** any create, edit, policy change, credential replacement or delete, **When** it completes, **Then** an audit entry names the actor and what changed (never the credential).

---

### User Story 6 - Passthrough token for tools that talk to the backend (Priority: P3)

Some tools authenticate to the backend directly. For a connection where an org owner has opted in, a permitted job may request a short-lived backend token instead of a value. The token is limited to what the repository and environment are granted, expires with the job, and is masked.

**Why this priority**: It serves a real need but widens exposure, so it ships after the core resolve flow and stays off by default.

**Independent Test**: Enable passthrough on a connection, request a token in a permitted job, and verify it can read only granted paths, expires at job end, and is refused for fork runs and for connections without the opt-in.

**Acceptance Scenarios**:

1. **Given** a connection without passthrough enabled, **When** a job requests a token, **Then** the request is refused.
2. **Given** passthrough enabled and a permitted trusted job, **When** it requests a token, **Then** the token is limited to the granted paths, expires no later than the job, and is masked in logs.
3. **Given** a job that has finished or been cancelled, **When** its token is used afterward, **Then** the backend rejects it, because Gitea revoked it at job end where the backend supports it.
4. **Given** a fork or untrusted run, **When** it requests a token, **Then** it is refused (see User Story 3).

---

### User Story 7 - See what was resolved (Priority: P3)

Ravi and Dana can see which references a job resolved: connection, path and key, whether the value came from cache, and any lease. Values are never shown. Org owners can see resolution and denial events in the audit log.

**Why this priority**: It supports debugging and compliance, and isn't needed for the first working flow.

**Independent Test**: Run a job with several references and check the job summary and audit log list each one without values.

**Acceptance Scenarios**:

1. **Given** a completed job, **When** a viewer opens its summary, **Then** each reference lists connection, path, key, cache hit or miss, and lease status, and no values.
2. **Given** a denied or failed resolution, **When** it occurs, **Then** an audit entry records the acting repository, run, reference and reason.

---

### Edge Cases

- A path contains `..`, encoded or doubled separators, or an unexpected segment because an input was crafted. The path is checked after substitution and fails closed.
- An input or context value used in a path comes from untrusted input (workflow dispatch inputs, PR title, branch name). Only allow-listed context values may be substituted, and the result must stay within the granted prefix.
- Concurrent jobs ask for the same reference while the cache is empty. Gitea may fetch once, but each job is still authorized separately.
- The backend is unreachable, slow or returns an error mid-job. The job fails with a clear message. An expired cached value is never reused as a fallback.
- A value is multi-line, very large, or contains characters that break masking (for example, newlines or base64 variants). Every line is masked, and values beyond a stated size limit are rejected.
- A secret is rotated while a job is running. That job keeps what it resolved at start. Leases are renewed or end cleanly.
- The connection is deleted, renamed or disabled while jobs are queued. Queued jobs fail at resolution, and running jobs' leases are released.
- Two connections with the same name in different orgs. Names are scoped to the org, and a reference can only name a connection of the repository's own org (or an owner of the repository).
- Reusable workflows, nested expressions and reruns resolve afresh in each run, using the rerun's own trigger and permissions.
- The instance `SECRET_KEY` is rotated or missing. Stored credentials can't be decrypted, the connection shows an error, and nothing falls back to plaintext.
- A user-supplied backend address redirects to, or resolves to, an internal address after the first check.
- A resolved value or token appears in a step's output, job outputs, artifacts or cache. Outputs are masked, and secrets from external backends can't be passed as job outputs to other jobs.

## Requirements *(mandatory)*

### Functional Requirements

**Availability**

- **FR-001**: The feature MUST be off by default and enabled only by an instance administrator setting. While off, the UI, API and workflow references are unavailable and no backend call is ever made.

**Connections (org owners only)**

- **FR-002**: An org owner MUST be able to create, edit, list, test and delete connections under the org's Actions settings and through the API. Each has a name unique in the org, a type, a backend address and an authentication method with its credential.
- **FR-003**: The first release MUST support HashiCorp Vault and AWS Secrets Manager. The model MUST allow adding Azure Key Vault and GCP Secret Manager later without breaking existing connections.
- **FR-004**: The backend address MUST be validated on save and on every later outbound connection (resolution, health check, token issuance), under the instance's outbound network policy, including redirects and name resolution.
- **FR-005**: Connection credentials MUST be stored encrypted, MUST never be returned by the UI or API after saving, and MUST never appear in logs, audit entries, job summaries or error messages.
- **FR-006**: The system MUST check each connection's reachability periodically and show status and last-checked time. Unreachable status MUST NOT cause stale values to be served.
- **FR-007**: Connection create, change, credential replacement and delete MUST each be audited.

**Usage policy**

- **FR-008**: Each connection MUST have a usage policy limiting use to all repositories in the org, a selected list, or named environments, and MUST also list the path prefixes that those repositories and environments may read. A policy without path grants MUST grant no reads.
- **FR-009**: Policy decisions MUST be made for each job at resolution time from the policy in force at that moment, for the job's own repository, environment and trigger. A decision MUST NOT rely on anything the workflow author can set other than the reference itself.
- **FR-010**: Only org owners MAY manage connections and policies. Repository maintainers MAY reference permitted connections and MUST NOT be able to see credentials or grants beyond their own repository.

**References**

- **FR-011**: A workflow MUST be able to reference an external secret by connection, path and key, in the same places where stored secrets are used. A stored secret and an external one with the same name MUST NOT shadow each other silently.
- **FR-012**: A path MAY include allow-listed workflow context and inputs. The system MUST evaluate the final path, normalize it, and reject any path that is outside the granted prefixes, contains traversal, or contains unexpected separators or characters, before any backend call.
- **FR-013**: References MUST be resolved at job start. Any failure (denied, unreachable, missing, oversized) MUST fail the job before any step runs.
- **FR-014**: Resolved values MUST be provided to the job as masked secrets, including every line of multi-line values. They MUST NOT be written to Gitea's own secret store, database, logs, job summary, audit entries or artifacts, and MUST NOT be passed to other jobs as outputs.

**Identity and isolation**

- **FR-015**: Backend reads MUST be made with credentials that identify the acting org, repository and environment to the backend, so its own policy and audit can tell them apart. The connection's broad credential MUST NOT be used as a single shared identity for all job reads when the backend supports scoped identities. For backends that cannot, Gitea MUST still apply FR-008 and record the acting identity itself, and the connection settings MUST warn the owner of this limit.
- **FR-016**: A job MUST NOT be able to obtain a value for a reference it is not granted, and MUST NOT be able to obtain another job's resolved values or leases.
- **FR-017**: Fork pull requests, and any run whose triggering actor or workflow content is not trusted by the repository, MUST NOT receive external secret values, backend tokens or credentials. This holds regardless of workflow content, inputs or approvals to run the workflow, and each denial MUST be recorded.

**Leases and caching**

- **FR-018**: For backends that issue leased or dynamic credentials, each job MUST get its own lease, renewed for the job's duration and released at job end, on cancellation or after failure. Dynamic credentials MUST NOT be cached or shared between jobs.
- **FR-019**: Static values MAY be cached in memory for a short, configurable lifetime (default 60 seconds, with an option to disable). The cache MUST be keyed so that entries never cross org, repository or environment boundaries, MUST be checked only after the job's grant is verified, MUST never be persisted, and MUST be dropped when the connection, its credential or its policy changes.
- **FR-020**: Once Gitea has been told a value is invalid (policy removed, connection changed or deleted, credential replaced), it MUST NOT serve it from a cache or lease. Rotation in the backend takes effect at the next resolution after the cache lifetime and the system MUST state this bound to org owners.
- **FR-021**: In the first release a reference MUST follow the latest version of a secret. Pinning a version is deferred to a later release.

**Passthrough**

- **FR-022**: Passthrough MUST be disabled by default per connection and enabled only by an org owner. When enabled, a permitted trusted job MAY request a short-lived backend token limited to the paths granted to that repository and environment, expiring no later than the job, masked in logs, and revoked at job end where the backend supports it.

**Observability and API**

- **FR-023**: Each resolution, denial, lease and token event MUST be recorded with connection, path, key, acting repository, run, cache hit or miss and outcome, but never the value. The job summary MUST list the references the job resolved.
- **FR-024**: The API MUST offer connection and policy management under the org's Actions scope for org owners only, using the same authentication and token scopes as other org Actions management, and MUST be documented.

### Key Entities

- **Secret backend connection**: An org-level link to an external backend. It has a name, type, address, authentication method, an encrypted credential, health status, the passthrough opt-in and a usage policy.
- **Usage policy**: The rules that say which repositories and environments may use a connection, and which path prefixes each may read.
- **External secret reference**: A workflow's request for one value, naming connection, path and key.
- **Resolved secret / lease**: A value or short-lived credential handed to one job. It exists only for that job and is never persisted.
- **Passthrough token**: A scoped short-lived backend token for one job.
- **Resolution event**: A record of one resolution, denial, lease or token (connection, path, key, acting repository, run, outcome), without values.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org owner can connect a backend, set a policy and have a first workflow resolve a secret in under 15 minutes without reading developer documentation beyond the feature guide.
- **SC-002**: In security testing, 0 of the attempts to read an ungranted path succeed. The attempts include traversal, crafted inputs, other repositories' cache entries, other jobs' leases and fork pull requests.
- **SC-003**: 100% of resolved values and passthrough tokens in test jobs are masked in logs and are absent from the database, audit log, job summary and artifacts.
- **SC-004**: After an org owner removes a grant or deletes a connection, 0 jobs started afterwards receive a value for it. After a rotation in the backend, jobs started after the cache lifetime receive the new value 100% of the time.
- **SC-005**: With the default cache lifetime, jobs referencing the same static secret at the same time cause at most one backend read per cache lifetime per acting scope, and a refused job causes none.
- **SC-006**: 100% of backend reads in a test backend are attributable to the acting org, repository and environment where the backend supports it.
- **SC-007**: Every job reference outcome (resolved, denied, failed) is visible in the job summary and every configuration change in the audit log, with 100% coverage in tests.
- **SC-008**: With the feature off, there is no change in behavior or outbound traffic for existing workflows and secrets.
- **SC-009**: In the pilot, all three pilot organizations complete one production-like workflow using their own backend without copying secrets into Gitea.

## Assumptions

- **Scope for the first release (1.29)**: HashiCorp Vault and one cloud backend, AWS Secrets Manager. The PRD's "AWS KMS/Secrets Manager" is read as the secrets service, since a key management service doesn't store secrets. Azure Key Vault and GCP Secret Manager follow in 1.30.
- **Identity model (resolves the PRD's conflict between 6.3 and G5)**: The PRD says reads use "the connection's identity", but also that backend policy and audit must attribute reads to the acting repository and environment. This spec follows the stronger goals: reads carry a scoped acting identity where the backend supports it (FR-015), and Gitea's own path grants (FR-008) apply on top of any backend-side policy.
- **Path-level grants (resolves PRD gap for G2)**: The PRD's policy only restricts which repositories may use a connection, which would let any permitted repository read anything the connection can. This spec adds per-policy path prefixes and requires deny-by-default.
- **Fork and untrusted triggers**: Treated as "no external secrets and no passthrough", including `pull_request_target` runs that use workflow definitions or inputs a fork author can influence. Whether trusted `pull_request_target` runs from base branch content may resolve is left to planning, with the default being allowed only when workflow content is from the base repository.
- **Environments**: Gitea Actions has no deployment-environment feature with its own protections today (not found in `models/actions`). "Environment" is taken as the environment name a job declares, used as a policy label. It is not treated as a protected deployment gate. The plan should verify what is available.
- **Cache lifetime**: Default 60 seconds as in the PRD, instance-configurable, and 0 disables it. This accepts up to one lifetime of delay for rotation inside the backend only. Revocation inside Gitea is immediate (FR-020). This resolves the open question on lifetime versus backend load.
- **Passthrough opt-in**: Resolved as an opt-in per connection, off by default (FR-022), in answer to the PRD's open question.
- **Version pinning**: Deferred to 1.30, matching the PRD's rollout plan. The 1.29 behavior is "follow latest" (FR-021). This resolves the PRD's open question on pinning UX for now.
- **Org scope**: Connections belong to an org and are usable by that org's repositories. Instance-wide connections and user-owned (non-org) connections are out of scope.
- **Out of scope**: Acting as a secret manager, replacing Gitea's own secret store, and use of external secrets outside Actions.
- **Reuse**: Existing Gitea audit logging, outbound network policy, secret masking and org permission checks are reused. The spec doesn't redefine them.
- **Size limit**: Resolved values larger than a reasonable limit (for example 64 KiB, as set during planning) are rejected.
- **PRD authorship**: Names and design partner details in the PRD are context only and aren't requirements.
