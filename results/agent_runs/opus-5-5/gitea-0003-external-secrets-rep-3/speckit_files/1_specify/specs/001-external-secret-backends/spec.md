# Feature Specification: External Secret Backends for Actions

**Feature Branch**: `001-external-secret-backends` (spec directory; no branch was created by this step)

**Created**: 2026-11-26

**Status**: Draft

**Input**: User description: PRD "External Secret Backends & Rotation for Actions" (Draft v0.5, 21 November 2026). Workflows reference secrets held in an external backend (HashiCorp Vault, cloud secret managers); Gitea resolves them at job time with leases and honors rotation, without copying values into Gitea. Target release 1.29 behind a disabled-by-default setting.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backend and use one of its secrets in a workflow (Priority: P1)

Sofia, an organization owner, connects the organization's Vault under the organization's Actions settings and grants repository `payments-api` read access to the path prefix `secret/data/payments/`. Ravi, a maintainer of `payments-api`, references `secret/data/payments/db` key `password` in a workflow. When the job starts, the value is fetched from Vault, injected into the job as a masked secret, and never stored in Gitea.

**Why this priority**: This is the core value (G1). Without it nothing else in the feature matters, and it alone replaces copy-pasting secrets into Gitea's own store.

**Independent Test**: Configure one connection with one grant, run a workflow that echoes the referenced secret, and confirm the step receives the value, the log shows it masked, and no copy exists in Gitea's secret store.

**Acceptance Scenarios**:

1. **Given** the instance setting for external secrets is enabled and Sofia is an org owner, **When** she creates a Vault connection with a reachable, allow-listed endpoint, **Then** the connection is saved and its status shows reachable.
2. **Given** a connection granting `payments-api` the prefix `secret/data/payments/`, **When** a `payments-api` job references `secret/data/payments/db` key `password`, **Then** the job receives the current value, masked in all logs.
3. **Given** a job that resolved an external secret, **When** the job finishes, **Then** the value is not present in Gitea's secret store, database, job summary, API responses, or audit records.
4. **Given** the instance setting for external secrets is disabled, **When** a workflow contains an external reference, **Then** the job fails before any step runs with a message saying external secrets are not enabled on this instance.

---

### User Story 2 - A job can only read what its repository was granted (Priority: P1)

Mina, a security reviewer, verifies that a repository cannot read backend paths it was not granted, even if the connection's backend would allow it, and even if the path is built from workflow inputs or event data.

**Why this priority**: Least-scope reads (G2) and faithful identity (G5) are the reason enterprises accept the feature. A single shared backend identity with free-form paths would let any repository with a granted connection read every secret that connection can reach.

**Independent Test**: Grant repository A prefix `secret/data/a/` and repository B prefix `secret/data/b/` on the same connection; from A, reference `secret/data/b/x`, `secret/data/a/../b/x`, and a path built from a workflow input set to `../b/x`; confirm all are refused before the backend is contacted and the backend sees reads from A attributed to A.

**Acceptance Scenarios**:

1. **Given** repository A is granted only `secret/data/a/`, **When** a job in A references `secret/data/b/x`, **Then** the job fails before any step runs with "reference not permitted", and no request for that path is sent to the backend.
2. **Given** a reference whose path contains an expression (for example a workflow input), **When** the expression evaluates to a value containing `..`, an empty segment, an encoded separator, or a wildcard, **Then** the reference is refused.
3. **Given** a permitted reference, **When** Gitea reads from the backend, **Then** it authenticates as an identity specific to that job, carrying the repository, ref, triggering event, workflow, and environment, so the backend's own policy can allow or deny and its audit log attributes the read to that repository.
4. **Given** a repository not listed in a connection's usage policy, **When** its job references that connection, **Then** the job fails with "connection not available to this repository", without revealing whether the path exists.

---

### User Story 3 - Fork pull requests never obtain backend secrets or credentials (Priority: P1)

Eli, an external contributor, opens a pull request from a fork that modifies the workflow to reference a production secret or request a backend token. The job runs without any external secret and without any backend credential.

**Why this priority**: G6. Fork pull requests are the most common way untrusted code reaches CI; any leak here compromises production.

**Independent Test**: Open a fork pull request whose workflow references a granted path and requests passthrough; confirm the job fails with a clear message and no backend request is made with an identity for that job.

**Acceptance Scenarios**:

1. **Given** a run triggered by a pull request from a fork, **When** its workflow contains an external reference or a passthrough request, **Then** the job fails before any step runs with "external secrets are not available to pull requests from forks", and no backend call is made.
2. **Given** a run triggered by `pull_request_target` for a fork pull request, **When** the connection's policy does not explicitly allow that event, **Then** the reference is refused the same way.
3. **Given** a maintainer has approved a fork pull request's run, **When** the job starts, **Then** approval does not grant external secrets.

---

### User Story 4 - Rotation and revocation take effect for the next job (Priority: P2)

Dana, who owns the backend, rotates a database password or revokes a dynamic credential. Every job that starts after the rotation gets the new value; a revoked lease stops working.

**Why this priority**: G4. "A rotated or revoked secret must stop working in CI immediately" was a design-partner requirement; serving stale values defeats the point of a backend.

**Independent Test**: Resolve a secret in one job, rotate it in the backend, start a second job immediately after, and confirm the second job receives the new value.

**Acceptance Scenarios**:

1. **Given** a reference that follows the latest version, **When** the secret is rotated in the backend and a new job starts afterwards, **Then** the new job receives the new value with no waiting period.
2. **Given** a reference pinned to a specific version, **When** the secret is rotated, **Then** the job still receives the pinned version; **When** the pinned version is destroyed or disabled in the backend, **Then** the job fails with a "version not available" message.
3. **Given** a dynamic (leased) credential, **When** the job reaches any terminal state (success, failure, cancellation, timeout, or runner lost), **Then** Gitea revokes the lease within 60 seconds of the job ending.
4. **Given** a re-run of an earlier job, **When** it starts, **Then** it resolves all references afresh and never reuses values from the earlier attempt.

---

### User Story 5 - Manage connections, policies and visibility (Priority: P2)

Sofia manages connections in the web UI and through the API: creates, edits, disables, deletes, sees health status and which repositories/environments may use each connection. Ravi sees in the job summary which references a job resolved. Mina reviews resolution and configuration events in the audit log.

**Why this priority**: Required for day-to-day operation and for security review, but the core flow (stories 1-3) is usable with a minimal management surface.

**Independent Test**: Create, edit, disable and delete a connection via UI and API as an org owner; repeat as a non-owner org member and confirm every management action is refused; confirm audit entries and job summary contents.

**Acceptance Scenarios**:

1. **Given** a user who is not an owner of the organization, **When** they view or change connections or policies through UI or API, **Then** the action is refused.
2. **Given** an existing connection, **When** an owner views or fetches it, **Then** secret configuration material is never shown or returned, only whether it is set.
3. **Given** a job resolved three references, **When** a user who can view the run opens its summary, **Then** they see connection, path, key, version (if pinned), and outcome for each, and never the value.
4. **Given** a connection is created, changed, disabled, deleted, or its policy changed, or a reference is resolved or refused, **Then** an audit event is recorded with actor/repository, connection, path, and outcome, and without any secret value.
5. **Given** a connection is disabled or deleted, **When** a job references it afterwards, **Then** the job fails with "connection not available"; jobs already running keep values they already received.

---

### User Story 6 - Passthrough for tools that talk to the backend directly (Priority: P3)

Ravi's deployment tool reads many secrets itself from Vault. On a connection where Sofia has enabled passthrough, the job requests a short-lived backend token bound to the job's own identity instead of individual values.

**Why this priority**: Useful for advanced tooling but bypasses Gitea's path checks, so it is opt-in and narrower than the PRD proposed.

**Independent Test**: With passthrough enabled on a connection, request a token in a job, use it to read a path permitted by the backend policy for that repository, confirm a path permitted only for another repository is denied by the backend, and confirm the token stops working after the job ends.

**Acceptance Scenarios**:

1. **Given** a connection with passthrough disabled (the default), **When** a job requests passthrough, **Then** the job fails with "passthrough not enabled for this connection".
2. **Given** passthrough is enabled and the repository is permitted, **When** the job requests passthrough, **Then** it receives a masked token derived from the job's own identity, never from any credential stored on the connection, valid for no longer than the job's remaining time limit.
3. **Given** a passthrough token was issued, **When** the job ends in any terminal state, **Then** the token is revoked where the backend supports revocation, and otherwise expires at the latest at the job's time limit.

---

### Edge Cases

- **Backend unreachable, slow, or throttling**: The job fails before any step runs with a message naming the connection and the failure class (unreachable, timeout, denied, not found). No earlier value is used as a fallback.
- **Backend denies the read** (backend policy stricter than Gitea's grant): The job fails with "denied by backend"; Gitea reports this distinctly from Gitea-side refusals so maintainers know whom to ask.
- **Path not found vs not permitted**: Gitea-side refusals do not reveal whether a path exists in the backend.
- **Secret rotated while a job is running**: The running job keeps the value it received at start; the next job gets the new value. Revocation of a leased credential is enforced by the backend itself.
- **Endpoint whose name resolves to a disallowed address**, now or later (DNS change), or which redirects to one: The call is refused at connection time, every time, including health checks. Health check and error messages never include the backend's response body.
- **Connection endpoint changed by an owner**: Takes effect for jobs starting after the change; the change is audited. Identity tokens are bound to the connection so they cannot be replayed against a different backend.
- **Reusable workflow from another repository references an external secret**: It is resolved under the calling repository's identity and grants, and the identity includes the reusable workflow's location so backend policy can restrict by it.
- **Job outputs or artifacts containing a resolved value**: Values are masked in logs; a job output whose value contains a resolved external secret is not passed to dependent jobs.
- **Same secret referenced by many jobs at once**: Each job resolves with its own identity; the instance limits concurrent backend calls per connection so a burst queues rather than overwhelms the backend.
- **Workflow references a connection name that does not exist**: The job fails with "connection not found or not available" (same message as not permitted).
- **Repository transferred out of the organization**: Grants for it no longer apply; its jobs cannot use the old organization's connections.
- **Personal (user-owned) repositories**: Connections are organization-level only; references from user-owned repositories fail with "connection not available".
- **Resolved value is multi-line or structured**: Masking applies to the whole value and each of its lines, the same as stored secrets.

## Requirements *(mandatory)*

### Functional Requirements

**Availability**

- **FR-001**: The feature MUST be controlled by an instance setting, disabled by default. When disabled, the management UI and API are hidden or refused, and jobs with external references fail before any step with an explanatory message.
- **FR-002**: The 1.29 release MUST support HashiCorp Vault (static key/value secrets and dynamic leased credentials) and AWS Secrets Manager. Other backend types are out of scope for this release.

**Connections**

- **FR-003**: Organization owners MUST be able to create, view, edit, disable, re-enable and delete connections for their organization through the web UI (Organization → Actions → Secret backends) and the API. A connection has a unique name within the organization, a backend type, an endpoint, authentication settings, a usage policy, and a passthrough setting.
- **FR-004**: Connections MUST authenticate to the backend at job time with a per-job identity issued by Gitea (workload identity federation), identifying the organization, repository, ref and whether it is protected, triggering event, workflow, reusable workflow (if any), environment (if any), and whether the run comes from a fork. Gitea MUST NOT use a single long-lived connection-wide credential to read secrets on behalf of jobs.
- **FR-005**: Each per-job identity MUST be bound to one connection (audience), MUST expire no later than the job's time limit, and MUST NOT be exposed to job steps except through passthrough (FR-024).
- **FR-006**: Any connection setting that is secret MUST be stored encrypted with the instance secret key and MUST be write-only: never shown in the UI or returned by the API after saving.
- **FR-007**: Every outbound call to a backend (validation on save, health checks, resolution, lease renewal and revocation, passthrough exchange) MUST be checked against an instance-administrator-controlled allow list of backend hosts at connection time, including after DNS resolution and on every redirect. With an empty allow list, no backend is reachable.
- **FR-008**: The system MUST periodically check each enabled connection's reachability and show the last result and time to org owners. Health status MUST NOT include the backend's response content.

**References**

- **FR-009**: A workflow MUST be able to reference an external secret by connection name, path, and key, optionally pinning a version. Without a pin, the latest version is used.
- **FR-010**: The path MAY be built from workflow expressions (for example inputs or matrix values). Validation (FR-012, FR-013) MUST apply to the final evaluated path.
- **FR-011**: References MUST be resolved when the job starts, before any step runs. If any reference fails, the job MUST fail before any step runs, listing each failed reference and its reason.

**Access control**

- **FR-012**: A connection's usage policy MUST consist of grants. Each grant names who may use the connection (all repositories in the organization, or a selected list of repositories), optionally restricts to named environments and to protected refs, and lists one or more permitted path prefixes. A reference MUST be refused unless at least one grant matches the job's repository, environment, ref, and the evaluated path falls under a permitted prefix of that same grant.
- **FR-013**: Evaluated paths containing `..`, `.`, empty segments, encoded or alternative path separators, wildcards, or control characters MUST be refused. Prefix matching MUST be on whole path segments.
- **FR-014**: Grants restricted to environments MUST default to also requiring a protected ref, because a workflow author can name any environment.
- **FR-015**: Gitea-side refusals MUST happen before any backend call for that reference and MUST NOT reveal whether the connection's backend contains the path.
- **FR-016**: Runs triggered by pull requests from forks MUST NOT resolve external references or receive passthrough tokens. Runs triggered by `pull_request_target` for a fork MUST be refused unless the matching grant explicitly allows that event (off by default). Approving a fork run MUST NOT change this.
- **FR-017**: Only organization owners MUST be able to manage connections and policies. Repository-level permissions MUST NOT grant any connection management.

**Resolution, isolation and rotation**

- **FR-018**: Resolved values MUST be injected into the requesting job only, masked in all job logs, and never written to Gitea's secret store, database, job summary, API responses, audit records, or server logs.
- **FR-019**: Gitea MUST NOT reuse a resolved secret value across jobs. Every job, including re-runs, MUST resolve its references afresh, so a job starting after a rotation receives the new value.
- **FR-020**: For dynamic credentials, Gitea MUST request a lease no longer than the job's time limit, renew it while the job runs if needed, and revoke it within 60 seconds of the job reaching any terminal state, including cancellation, timeout, and runner loss.
- **FR-021**: A job output containing a resolved external value MUST NOT be passed to dependent jobs.
- **FR-022**: The system MUST limit concurrent backend calls per connection (instance-configurable) and MUST apply a timeout per backend call, failing the job rather than waiting indefinitely.
- **FR-023**: When a connection is disabled, deleted, or its policy changed, the change MUST apply to every job that starts afterwards.

**Passthrough**

- **FR-024**: Passthrough MUST be disabled by default per connection and enabled only by an org owner. When enabled, a permitted job MAY request a backend token derived from its own per-job identity. The token MUST be masked, last no longer than the job's time limit, and be revoked on job end where the backend supports it. The UI MUST state that passthrough tokens are limited only by the backend's own policy, not by Gitea's path prefixes.

**Observability**

- **FR-025**: The job summary MUST list each external reference the job attempted (connection, path, key, pinned version if any, outcome, and whether a lease was issued), visible to anyone who can view the run, without values.
- **FR-026**: The audit log MUST record connection and policy changes (actor, connection, changed fields without secret material) and each reference resolution, refusal, lease issue and revocation, and passthrough issue (repository, run, job, connection, path, key, outcome).
- **FR-027**: The API MUST provide endpoints under the organization's Actions settings to list, create, read, update, delete connections and their policies and to read health status, restricted to organization owners.

### Key Entities

- **Connection**: An organization's link to one external backend. Name (unique in the org), backend type, endpoint, authentication settings (secret parts encrypted and write-only), enabled flag, passthrough flag, last health result and time. Belongs to one organization.
- **Grant**: A rule within a connection's usage policy. Repository scope (all org repositories or a list), optional environment names, protected-ref requirement, allowed events beyond the default (only `pull_request_target`), permitted path prefixes.
- **External reference**: A workflow's request for a secret: connection name, path (possibly built from expressions), key, optional version. Exists only in workflow files and in per-job resolution records.
- **Per-job identity**: A short-lived identity issued by Gitea for one job and one connection, carrying repository, ref, event, workflow, environment, and fork attributes. Never persisted after the job ends.
- **Lease**: A backend-issued time-limited credential tied to one job; tracked until revoked or expired.
- **Resolution record**: The per-job outcome of each reference (connection, path, key, version, outcome, lease flag) used for the job summary and audit. Never contains values.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org owner can connect a backend and a maintainer can use one of its secrets in a workflow in under 15 minutes, given a backend already configured to trust the Gitea instance.
- **SC-002**: In security testing, 100% of attempts to read an ungranted path (direct, traversal, input-injected, or via another repository's grant) are refused, and 0 secret values cross from one repository's job to another.
- **SC-003**: 100% of jobs that start after a rotation receive the new value; rotation-to-effect latency is zero beyond the time for the next job to start.
- **SC-004**: 100% of dynamic leases and passthrough tokens are revoked or expired within 60 seconds of their job ending, across success, failure, cancellation, timeout, and runner loss.
- **SC-005**: 0 fork pull request runs obtain an external value, a per-job identity, or a passthrough token.
- **SC-006**: 0 outbound backend calls reach a host outside the instance allow list, including via DNS changes or redirects.
- **SC-007**: Resolving up to 20 references adds no more than 5 seconds to job start when the backend responds normally.
- **SC-008**: All three 1.29 pilot partners run production workflows with external secrets and report no secrets duplicated into Gitea's own store for those workflows.

## Assumptions

- **Identity model (resolves PRD 6.1/6.3 vs G2/G5)**: The PRD says resolution uses the connection's own identity (AppRole, IAM role, service-account key) and returns whatever that identity can read. That makes every repository with access to a connection equal to the connection's full reach and erases backend-side attribution, contradicting G2 and G5. Decision: job-time reads use a per-job federated identity, which Gitea already issues for Actions and which Vault (JWT auth) and AWS (web identity) accept. This matches prior art: GitHub Actions with Vault/AWS uses OIDC, and GitLab's native Vault integration uses per-job ID tokens. Long-lived static credentials for resolution (AppRole secret IDs, service-account keys) are out of scope for 1.29.
- **Defense in depth**: Gitea-side path-prefix grants (FR-012) are required in addition to backend policy, so a misconfigured backend role does not widen access, and so path expressions built from inputs cannot reach other prefixes.
- **Caching (resolves PRD 6.4/6.5 vs G3/G4, open question "cache TTL default")**: The PRD's 60-second cache keyed by connection+path+key would share values across repositories with different identities (violating G3) and serve values after rotation or revocation (violating G4). Decision: no cross-job value cache. Backend load is controlled by per-connection concurrency limits (FR-022) instead. A cache can be reconsidered later only if it is partitioned per identity and invalidated by the backend.
- **Passthrough (resolves PRD 6.7 and open question "opt-in per connection")**: Opt-in per connection, off by default, and the token is derived from the job's own identity, never from a stored connection credential, and never available to fork runs.
- **Fork and `pull_request_target` runs**: Follows existing Gitea behavior that fork pull request runs receive no stored secrets. `pull_request_target` gets stored secrets today, but because it is a common vector for exfiltrating secrets with fork-controlled input, external secrets require an explicit per-grant opt-in for it.
- **Environments**: Gitea has no environment protection rules today, so any workflow author can name any environment. Environment-restricted grants therefore also require a protected ref by default (FR-014).
- **Outbound policy (G7)**: Org owners, not instance administrators, create connections, and backends are commonly on private networks. An administrator-controlled allow list, empty by default, follows the existing pattern used for migrations. Validating only at save time does not protect against DNS changes or redirects, so checks apply on every call.
- **Backends in 1.29**: Vault plus AWS Secrets Manager as the "one cloud backend" from the PRD rollout. AWS is chosen because AWS KMS/Secrets Manager integration was a stated partner interest. "AWS KMS" in the PRD is treated as AWS Secrets Manager, since KMS manages keys, not secret values. Azure Key Vault and GCP Secret Manager are planned for 1.30.
- **Version pinning (open question)**: A reference may pin an explicit version; the default is latest. Richer version policy is deferred to 1.30 as the PRD states.
- **Mid-job rotation**: A running job keeps the values it received at start; re-resolving mid-job is out of scope. This is the same behavior as stored secrets.
- **Reference syntax**: The PRD's example nests `${{ }}` inside an expression, which is not valid workflow syntax. Paths built from context use normal expression functions (for example string formatting). The exact syntax is a planning decision.
- **Job summary visibility**: Paths and key names are not treated as secret; they are shown to anyone who can view the run. Values are never shown.
- **Scope boundaries**: Connections are organization-level only. User-owned repositories, instance-wide connections, and non-Actions consumers are out of scope. Gitea remains a consumer only and does not write to backends.
- **Dependencies**: Existing Actions per-job identity token issuance, the existing secret masking in job logs, the existing audit log, and the instance secret key.
