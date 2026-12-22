# Feature Specification: External Secret Backends for Actions

**Feature Branch**: `001-external-secret-backends`

**Created**: 2026-11-26

**Status**: Draft

**Input**: User description: "PRD: External Secret Backends & Rotation for Actions (Draft v0.5, 21 November 2026): let workflows reference secrets held in an external backend (HashiCorp Vault, cloud secret managers) that an organization connects once, resolve them at job time with short-lived leases, honor rotation and revocation, and never copy the values into Gitea. Target 1.29 behind `[actions] EXTERNAL_SECRETS = false`."

## Overview

Organizations keep their secrets in a dedicated secret manager. Today they must copy those secrets into Gitea's own store before Actions can use them. That duplicates them, breaks rotation, and widens exposure. With this feature, an organization connects its secret manager to Gitea once. Workflows then reference secrets by location, and Gitea fetches them when each job starts. The secret manager stays the source of truth, both for the values and for who may read them.

The PRD's goals (G1–G7) are binding. Some PRD mechanisms conflict with those goals. In those cases this spec follows the goals and records the change under **Decisions that deviate from the PRD**. The main changes are:

- Each job authenticates as its own repository and environment, not under one shared connection credential.
- Resolved values are not cached across jobs.
- Passthrough is opt-in and never offered to untrusted triggers.
- Allowed paths are checked after template expansion.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org owner connects a secret backend and grants usage (Priority: P1)

Sofia, an org owner, opens the organization's Actions settings and adds a **secret backend connection**. She enters:

- a name (`vault-prod`)
- a backend type
- the backend endpoint
- how the backend should recognize jobs from her organization

She then sets the connection's **usage policy**. The policy lists which repositories may use the connection, optionally which environments and refs, and which secret paths each grant covers. Gitea shows whether the backend is reachable.

**Why this priority**: Nothing else works without a connection and a policy. The policy is also where least-scope access (G2) is defined.

**Independent Test**: As an org owner, create a connection to a test backend and add one grant. Confirm that the connection appears with its reachability status and that a non-owner cannot see or change it.

**Acceptance Scenarios**:

1. **Given** the instance has external secrets enabled and Sofia owns org `acme`, **When** she creates connection `vault-prod` with a reachable HTTPS endpoint allowed by the instance's outbound policy, **Then** the connection is saved and shows as reachable.
2. **Given** an endpoint that resolves to a host the instance's outbound policy blocks (for example a private or loopback address in strict mode), **When** Sofia saves the connection, **Then** the save is rejected with a message saying the host is not permitted.
3. **Given** a user who is an org member but not an owner, **When** they try to view the connection's configuration or create, edit, or delete a connection or policy through the UI or API, **Then** the request is denied.
4. **Given** connection `vault-prod`, **When** Sofia adds a grant allowing repository `acme/payments` to read paths under `secret/data/payments/*` on protected branches only, **Then** the grant is saved and an audit record of the change is written.

---

### User Story 2 - Maintainer uses an external secret in a workflow (Priority: P1)

Ravi maintains `acme/payments`. In a workflow, he references a secret by connection name, path, and key instead of a stored secret. When the job runs, the value is available to the steps as a masked secret. No copy of it is stored in Gitea.

**Why this priority**: This is the core value (G1).

**Independent Test**: Push a workflow that references a granted path and prints the variable. Confirm that the job succeeds, the log shows the value masked, and no new entry appears in Gitea's secret store.

**Acceptance Scenarios**:

1. **Given** `acme/payments` is granted `secret/data/payments/*` on `vault-prod`, **When** a job on a protected branch references `vault-prod`, `secret/data/payments/db`, key `password`, **Then** the job receives the current value, the value is masked in all logs, and the job summary lists the reference (connection, path, key, and version used, never the value).
2. **Given** the same grant, **When** a job references `secret/data/billing/db` (outside the grant), **Then** the job fails before any step runs. The error says the reference is not permitted for this repository, and no backend read is attempted.
3. **Given** a reusable workflow that builds the path from an input (for example `secret/data/${service}/db`), **When** it is called with `service = payments`, **Then** the expanded path is checked against the caller's grants and resolves. **When** it is called with `service = ../billing` or `service = billing`, **Then** the expanded path is rejected (traversal) or not permitted (outside the grant), and the job fails before any step runs.
4. **Given** the instance setting `EXTERNAL_SECRETS` is off, **When** a workflow contains an external reference, **Then** the job fails with a message saying external secrets are disabled on this instance.

---

### User Story 3 - Backend can tell which repository is reading (Priority: P1)

Dana runs the organization's Vault. She wants Vault's own policy to decide what `acme/payments` can read, and Vault's audit log to show that `acme/payments` (environment `production`, protected ref `main`) made the read. She does not want every read to appear under a single "Gitea" identity.

**Why this priority**: G5 is the goal that keeps the backend's authorization and audit meaningful. Without it, Gitea becomes a single over-privileged principal that every repository can borrow from.

**Independent Test**: Configure the test backend to trust jobs only when they come from `acme/payments` on a protected ref. Confirm that a job from `acme/payments` reads successfully and the backend's audit shows the repository identity. Confirm that a job from another repository in the same org, even with a misconfigured Gitea grant, is refused by the backend.

**Acceptance Scenarios**:

1. **Given** a connection that uses job identity, **When** a job resolves a reference, **Then** it presents the backend with a short-lived identity that is specific to that job and states its organization, repository, ref, whether the ref is protected, environment (if any), triggering event, and run. The backend authorizes the read against that identity.
2. **Given** the backend's policy refuses the job's identity, **When** the job resolves, **Then** the job fails with "access denied by backend". Gitea does not retry with a different identity.

---

### User Story 4 - Rotation and revocation take effect immediately (Priority: P2)

Dana rotates a database password, or revokes a repository's access in the backend. Every job that starts afterwards gets the new value or is refused. Gitea never serves an old value from a cache.

**Why this priority**: G4. Design partners named this as a deciding requirement ("must stop working in CI immediately").

**Independent Test**: Run a job, rotate the secret in the backend, and run the job again immediately. Confirm that the second job receives the new value. Revoke access in the backend and run again. Confirm that the job fails.

**Acceptance Scenarios**:

1. **Given** a reference that follows the latest version, **When** the secret is rotated in the backend and a new job starts at any time afterwards, **Then** that job receives the new value.
2. **Given** a reference pinned to version 3, **When** the secret is rotated to version 4, **Then** jobs keep receiving version 3 until the backend destroys or disables it. After that, the jobs fail.
3. **Given** a backend revokes access for `acme/payments`, **When** a new job from `acme/payments` starts, **Then** the job is refused, regardless of earlier successful reads by any job.
4. **Given** a job holds a leased dynamic credential (for example a database login), **When** the job finishes, is cancelled, times out, or loses its runner, **Then** Gitea revokes the lease right away and does not wait for it to expire.

---

### User Story 5 - Fork pull requests get nothing (Priority: P2)

Eli opens a pull request from a fork that changes a workflow to read `vault-prod` and send the result to his own server. The run gets no external secret and no backend token.

**Why this priority**: G6. Fork PRs are the most common way untrusted code reaches CI.

**Independent Test**: Open a fork PR whose workflow references a granted path and requests passthrough. Confirm that the job fails to resolve and that the backend shows no request.

**Acceptance Scenarios**:

1. **Given** a run triggered by a pull request from a fork, **When** any job in it references an external secret or requests passthrough, **Then** resolution is refused before any backend call, and the job fails with a message that explains why.
2. **Given** a `pull_request_target` run, **When** the connection's policy does not explicitly allow `pull_request_target`, **Then** resolution is refused. When the policy does allow it, the run is treated as the base repository on its base ref.

---

### User Story 6 - Tool needs direct backend access (passthrough) (Priority: P3)

Some tools, such as Terraform's Vault provider, sign in to the backend themselves. Ravi's job requests **passthrough**. If the connection allows passthrough, the job receives a short-lived backend token. The token has the same identity as the job and covers no more than the backend allows that identity. It is revoked when the job ends.

**Why this priority**: Useful, but not needed for the core flow, and it is the riskiest capability. It ships after references work.

**Independent Test**: Enable passthrough on a test connection. Run a job that uses the token to read a granted path, then try a path the backend does not grant. Confirm that the first read succeeds, the second is refused, and the token stops working after the job ends.

**Acceptance Scenarios**:

1. **Given** a connection with passthrough disabled (the default), **When** a job requests passthrough, **Then** the request is refused.
2. **Given** passthrough is enabled and the repository is granted, **When** a job on an allowed ref requests it, **Then** the job receives a masked token tied to its own job identity. The token expires no later than the job's time limit and is revoked when the job ends.

---

### User Story 7 - Security review and observability (Priority: P3)

Mina, a security reviewer, and Sofia want to see:

- who changed connections and policies
- which jobs resolved which references
- which reads were refused, and why

**Why this priority**: Supports operating and reviewing the feature. The core flow works without it.

**Independent Test**: Make a config change and run allowed and refused jobs. Confirm that each produces an audit or event record with the expected fields and no secret values.

**Acceptance Scenarios**:

1. **Given** audit recording is enabled, **When** a connection or policy is created, changed, or deleted, **Then** an audit record names the actor, the org, the connection, and what changed. Credentials are not included.
2. **Given** a job resolves references, **When** an org owner views resolution events, **Then** each event shows connection, repository, run/job, path, key, version, outcome (allowed, refused by Gitea, refused by backend, error), and lease ID if any. No values or tokens are shown.

### Edge Cases

- **Path manipulation**: Paths built from inputs or context are rejected if they contain `..`, empty segments, encoded separators, wildcards, query strings, or backend control prefixes. Only the final, normalized path is checked against grants.
- **Untrusted values in paths**: Branch names, PR titles, and similar attacker-chosen values can appear in a path. They are checked like any other value. An expansion that leaves the grant is refused, not silently clipped.
- **Reusable workflow from another repository or org**: Grants and job identity always belong to the **calling** run's repository. The reusable workflow's own repository never lends its grants. Connection names are looked up only in the calling repository's org.
- **User-owned repositories**: Connections are organization-level only. A reference from a repository owned by a user fails with a clear message.
- **Environment name chosen by the workflow**: Anyone with write access can declare any environment name in a workflow on any branch, and Gitea has no protected environments. So an environment-restricted grant also needs a ref condition (protected refs, or specific branch or tag patterns) before the environment name counts.
- **Policy changes during a run**: Grants are checked when each job starts, not when the run is created. A queued job affected by a revoked grant is refused.
- **Re-runs**: A re-run resolves everything again under current policy and backend state. It never reuses values or leases from the earlier attempt.
- **Connection deleted or disabled while jobs run**: Running jobs keep only the values already injected. Gitea revokes outstanding leases and passthrough tokens. New resolutions fail.
- **Backend unreachable or slow**: Resolution has a bounded timeout. On failure, the job fails before any step runs, and the error does not include backend response bodies. A job never runs with a missing or empty value in place of a secret.
- **DNS rebinding / redirects**: The outbound policy is enforced on every connection to the backend, not only when the connection is saved. Redirects to hosts the policy blocks are not followed.
- **Health check as a network probe**: The health check reports only reachable or unreachable, plus a generic reason category. It never returns backend response content, so a connection cannot be used to probe internal services.
- **Short or structured values**: Every resolved value is masked using the same rules as Gitea's stored secrets, including multi-line values. Backends that return a structured object require a key, and only that key's value is injected.
- **Many jobs at once**: When many jobs resolve at the same moment, the number of requests in flight per connection is limited, so the backend is not overloaded. Jobs wait their turn up to the resolution timeout and are never served a cached value instead.

## Requirements *(mandatory)*

### Functional Requirements

**Enablement**

- **FR-001**: The feature MUST be off by default and controlled by an instance setting (`[actions] EXTERNAL_SECRETS`). When it is off, the settings pages and API endpoints are not available, and external references fail with a clear message. Gitea's own secret store keeps working unchanged in both states.

**Connections**

- **FR-002**: Org owners MUST be able to create, view, edit, disable, and delete secret backend connections for their organization. Each connection has:
  - a name, unique within the org
  - a backend type
  - an endpoint
  - an authentication configuration
  - a passthrough setting (default off)
- **FR-003**: In 1.29 the system MUST support HashiCorp Vault and AWS Secrets Manager as backend types. Other types (Azure Key Vault, GCP Secret Manager) are out of scope until 1.30.
- **FR-004**: Connections MUST authenticate each job to the backend with a short-lived identity that is unique to the job. The identity states the org, repository, ref, whether the ref is protected, environment, triggering event, whether the run is a fork PR, and run/job. This lets backend policy and backend audit attribute and authorize each read (G5). The system MUST NOT offer a mode in which all repositories read through one shared, long-lived Gitea-held credential.
- **FR-005**: Any secret material in a connection's configuration (for example a client secret needed to exchange the job identity) MUST be stored encrypted with the instance secret key. It MUST never be shown again after it is saved, MUST never be included in API responses, and MUST never be written to logs or audit records.
- **FR-006**: Endpoints MUST use HTTPS. They MUST pass the instance's outbound network policy (allowed host list and egress mode) both when saved and on every backend connection, including connections made after DNS changes or redirects.
- **FR-007**: The system MUST check each connection's reachability periodically and on demand. It shows the last result and time to org owners, limited to reachable or unreachable plus a generic reason. Backend response content is never shown.

**Usage policy (grants)**

- **FR-008**: Each connection MUST have a usage policy made of grants. Each grant states:
  - **who**: all repositories in the org, or a selected list
  - **where**: any ref, protected refs only, or specific branch or tag patterns, optionally narrowed to environment names
  - **what**: one or more path patterns, with optional key restrictions
  - **untrusted triggers**: whether `pull_request_target` runs are allowed (default no)

  A connection with no grants cannot be used by anyone.
- **FR-009**: An environment restriction MUST only be accepted together with a ref condition other than "any ref", because the environment name alone is chosen by the workflow author.
- **FR-010**: Only org owners MUST be able to manage connections and grants. Repository admins MUST be able to see the names of connections their repository may use and the paths those grants cover, so they can write workflows. They see no other configuration.

**References and resolution**

- **FR-011**: A workflow MUST be able to reference an external secret by naming a connection, a path, a key, and optionally a version. Without a version, the reference follows the latest version.
- **FR-012**: Paths MAY be built from workflow context and inputs. The system MUST expand the path first, reject any path that fails normalization (see Edge Cases), and then check the final path and key against the job's grants. A path that is not permitted MUST be refused without contacting the backend.
- **FR-013**: References MUST be resolved when each job starts, before any step runs. They are resolved under the identity of the job's own run repository, and connection names are looked up only within that repository's owning org.
- **FR-014**: If any reference in a job cannot be resolved, for any reason, the job MUST fail before any step runs. The error message distinguishes: not permitted by Gitea policy, refused by backend, backend unavailable, feature disabled, and invalid reference. It never includes backend response bodies.
- **FR-015**: Resolved values MUST be given only to the job that resolved them. They MUST be masked in logs by the same rules as stored secrets, and MUST NOT be written to Gitea's secret store, database, cache, or logs.
- **FR-016**: Runs triggered by a pull request from a fork MUST never resolve external references or receive passthrough tokens, and no backend call may be made for them. `pull_request_target` runs MUST be refused unless the matching grant explicitly allows them.

**Caching, leases, rotation**

- **FR-017**: The system MUST NOT reuse a resolved secret value across jobs. Every job start fetches values from the backend afresh, so rotation and revocation in the backend apply to every job that starts afterwards (G3, G4).
- **FR-018**: When a backend issues leased or dynamic credentials, the system MUST:
  - get a separate lease for each job
  - renew it while the job runs, up to the job's time limit
  - revoke it as soon as the job ends for any reason: success, failure, cancellation, timeout, or runner loss

  If revocation fails, the system retries until the lease would have expired anyway.
- **FR-019**: A reference pinned to a version MUST return that version until the backend no longer serves it. A reference that follows the latest version MUST return whatever the backend reports as current when the job starts.
- **FR-020**: The system MUST limit concurrent backend requests per connection, with an instance-level limit and a sensible default. This protects backends from a burst of jobs and replaces the cross-job value cache described in the PRD.

**Passthrough**

- **FR-021**: A job MAY request a passthrough token only when all of the following hold:
  - the connection has passthrough enabled
  - a grant matches the job's repository, ref, and environment
  - the run is not untrusted (FR-016)

  The token MUST come from the job's own identity (FR-004), so the backend's policy still decides what it can read. It MUST be masked, MUST expire no later than the job's time limit, and MUST be revoked when the job ends.
- **FR-022**: The passthrough settings page MUST warn that, inside the job, the backend's policy is the only thing limiting which paths the token can read. Gitea's path grants do not apply to it.

**Observability and API**

- **FR-023**: The system MUST record:
  - a resolution event for every reference and passthrough request: connection, repository, run/job, path, key, version, outcome, and lease ID
  - audit records for every change to a connection or grant

  Neither may contain values or tokens.
- **FR-024**: The job summary MUST list the references the job resolved (connection, path, key, version) and nothing more.
- **FR-025**: All connection and grant management available in the UI MUST also be available through the organization API under the organization's Actions settings. The API applies the same org-owner permission and returns the same redacted views.

### Key Entities

- **Secret Backend Connection**: An organization-level link to one external secret manager. It has a name, type, endpoint, authentication configuration (which may include encrypted material), a passthrough flag, an enabled flag, and its latest health result.
- **Usage Grant**: A rule attached to a connection that states which repositories, refs, and environments may read which path patterns and keys, and whether `pull_request_target` runs are allowed.
- **External Secret Reference**: A workflow's request for one value: connection name, path (possibly built from context), key, and optional version. It exists only in the workflow definition.
- **Job Identity**: A short-lived credential made for one job. It states that job's org, repository, ref, protected status, environment, event, fork status, and run. The backend uses it to authorize and audit reads.
- **Lease**: A time-limited credential or secret issued by the backend for one job. Gitea renews it during the job and revokes it when the job ends.
- **Resolution Event**: A record of one resolution or passthrough attempt and its outcome. It contains no values.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org owner can connect a backend, add a grant, and see a successful first job using an external secret within 15 minutes, using only the product documentation.
- **SC-002**: In a security test suite that covers out-of-grant paths, path traversal through inputs, cross-repository reusable workflows, fork PRs, and passthrough requests on disabled connections, 100% of disallowed attempts are refused and 0 reach the backend.
- **SC-003**: After a secret is rotated or access is revoked in the backend, 100% of jobs that start afterwards get the new value or are refused. In other words, the delay before rotation takes effect is bounded only by when the next job starts.
- **SC-004**: Every successful read appears in the backend's own audit log attributed to the specific repository (and ref/environment), never to a shared organization-wide principal.
- **SC-005**: 100% of leased credentials issued to jobs are revoked within 1 minute of the job ending, including cancelled and timed-out jobs.
- **SC-006**: Resolving up to 10 references adds no more than 5 seconds to job start when the backend responds normally.
- **SC-007**: In design-partner pilots (Aether Payments, Halvorsen Robotics, Beacon Health Co-op), no secret values are copied into Gitea's secret store for workflows migrated to external references. There are zero cross-repository, scope, or rotation incidents during the 1.29 cycle.
- **SC-008**: No resolved value or token appears unmasked in job logs, resolution events, audit records, or API responses in any test scenario.

## Assumptions

- **Instance prerequisites**: Gitea's existing Actions job-identity (OIDC) token issuer is reachable by the backends, so they can verify job identities. Instances where backends cannot reach Gitea are out of scope for 1.29.
- **Environments**: Gitea has no protected deployment environments today. "Environment" means the environment name a job declares, and it counts only together with a ref condition (FR-009).
- **AWS choice**: AWS **Secrets Manager** is the cloud backend for 1.29. AWS KMS is a key service, not a secret store, so it does not meet the referencing use case.
- **Scope of fork rules**: The fork rules match how Gitea handles its own stored secrets today: fork PRs get no secrets. External secrets are stricter for `pull_request_target`: it is off unless a grant allows it.
- **Job time limits**: Lease renewal stops at the job's existing maximum run time. No new setting is introduced for it.
- **Masking**: The existing log-masking behavior is good enough for resolved values. Values that a step transforms (for example re-encodes) are not masked, as with stored secrets today.
- **Reference syntax**: The exact workflow syntax is decided during planning. It must be a single expression that the parser can read; the nested `${{ }}` in the PRD example is not valid. It must not collide with existing `secrets.*` names.
- **Data retention**: Resolution events follow the same retention as existing Actions run data. Audit records follow the audit log's existing retention.
- **Prior art**: GitHub Actions and GitLab CI both grant external-secret access through a per-job OIDC identity whose claims (repository/project, ref, protected status, environment) the secret manager checks. Neither caches secret values across jobs. This spec follows the same model.

### Decisions that deviate from the PRD

Nobody was available to resolve these, so each was decided in favor of the PRD's own goals:

1. **Shared connection identity replaced by job identity** (PRD 6.1, 6.3 vs G2, G5). Reading with the connection's identity ("the backend returns whatever that identity is authorized to read") would let any permitted repository read anything the connection can. It would also make every read look the same in the backend's audit. Static, Gitea-held credentials such as AppRole secrets and service-account keys are therefore not offered in 1.29.
2. **No cross-job value cache** (PRD 6.4, 6.5 vs G3, G4). A cache keyed only by connection, path, and key would serve one repository's value to another and would serve rotated or revoked values for up to the TTL. Backend load is handled by concurrency limits (FR-020) instead. This resolves the PRD's open question "Cache TTL default vs backend load".
3. **Passthrough is opt-in per connection, uses the job identity, and is never offered to untrusted runs** (PRD 6.7 vs G2, G6). This resolves the PRD's open question "Whether passthrough should be opt-in per connection".
4. **Path grants checked after template expansion** (PRD 6.2 vs G2). Paths built from inputs are only safe when the final path is checked.
5. **Version pinning**: A reference can include an optional version and otherwise follows the latest. Any further version-policy UX stays in 1.30 as planned. This resolves the PRD's open question "Version-pinning UX".
6. **Scope for 1.29**: Vault and AWS Secrets Manager only. Azure Key Vault and GCP Secret Manager are deferred to 1.30, consistent with PRD section 8.
