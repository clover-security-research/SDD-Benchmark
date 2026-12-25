# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: `001-external-secret-backends` (directory name; no git branch was created)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: External Secret Backends & Rotation for Actions (Draft v0.5, target release 1.29, tracking #28190 and #22142)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Use a backend secret in a workflow without copying it (Priority: P1)

Ravi, a repository maintainer, needs a database password that lives in the organization's Vault. He references it from his workflow by connection, path, and key. When the job starts, the value is available to the job's steps as a masked secret. No copy of the value is ever stored in Gitea.

**Why this priority**: This is the core value of the feature (G1). Nothing else is useful without it.

**Independent Test**: Configure one Vault connection, reference one path and key from a workflow, and run a job. The step receives the value, the value is masked in logs, and Gitea's own secret stores contain no new entry.

**Acceptance Scenarios**:

1. **Given** an organization connection to Vault and a repository permitted to use it, **When** a job references an existing path and key, **Then** the job's steps receive the value and the value appears masked in all logs.
2. **Given** a job has run successfully with an external reference, **When** the organization and repository secret lists are viewed, **Then** no entry holding that value exists there.
3. **Given** a reference whose path or key does not exist in the backend, **When** the job starts, **Then** the job fails before any step runs and the failure names the connection, path, and key but not any value.
4. **Given** a reusable workflow whose reference path includes `${{ inputs.service }}`, **When** it runs once for service A and once for service B, **Then** each job resolves the path for its own service.

---

### User Story 2 - Org owner connects a backend and monitors its reachability (Priority: P1)

Sofia, an organization owner, creates a connection under organization Actions settings. She chooses a backend type, enters the backend address, and supplies the authentication method Gitea uses to log in to the backend. Saving validates the address. Gitea then keeps a reachability status for the connection up to date.

**Why this priority**: Without a connection, no reference can be resolved. This is the entry point for every organization that adopts the feature.

**Independent Test**: Create a connection with a reachable address and confirm it is saved and shows a reachable status. Attempt to save an invalid address and confirm it is rejected.

**Acceptance Scenarios**:

1. **Given** a valid backend type, address, and authentication method, **When** the owner saves the connection, **Then** it is stored and listed with its reachability status and the time that status was last checked.
2. **Given** an address that is not a valid endpoint, or that the instance network policy forbids, **When** the owner saves, **Then** the save is rejected and the reason is shown.
3. **Given** a saved connection whose backend stops responding, **When** the next periodic health check runs, **Then** the status shows unreachable and references to that connection fail at job start with an error that names the connection.
4. **Given** a saved connection, **When** any user views it, **Then** the stored authentication material is never shown again; only the fact that it is set is visible.
5. **Given** a member who is not an organization owner, **When** they try to create, edit, disable, or delete a connection, **Then** the request is denied.

---

### User Story 3 - Org owner limits which repositories and environments may use a connection (Priority: P1)

Sofia sets a usage policy on each connection: all repositories in the organization, a selected list of repositories, or environment-restricted use (only jobs that declare a permitted environment). Dana, who owns the backend, relies on this so that a backend credential cannot be used by teams that were never granted it. Mina, the security reviewer, verifies that the policy is enforced before any backend call is made.

**Why this priority**: Least-scope reads (G2) are a security requirement. A connection that any repository can use is not acceptable.

**Independent Test**: Create a connection with a selected-repositories policy. Reference it from a permitted repository and from a non-permitted repository. Only the permitted job receives a value, and the denied job makes no backend call.

**Acceptance Scenarios**:

1. **Given** a connection whose policy selects repositories A and B, **When** a job in repository C references it, **Then** the job fails before any step runs, and no request is sent to the backend.
2. **Given** a connection whose policy is environment-restricted to environment `prod`, **When** a job without `environment: prod` references it, **Then** the job fails before any step runs.
3. **Given** a job references a connection that does not exist, or one its repository is not permitted to use, **When** the job starts, **Then** both cases produce the same error message, so the requester cannot discover which connections exist.
4. **Given** the owner changes a policy, **When** a job starts after the change is saved, **Then** the new policy applies to that job.

---

### User Story 4 - Fork pull requests never receive external secrets or backend credentials (Priority: P1)

Eli, an external contributor, opens a pull request from a fork. The pull request changes the workflow to print a production secret. When the fork run starts, external references are not resolved, no backend credential or passthrough token is issued, and the job fails with a clear message.

**Why this priority**: Leaking production secrets to untrusted code is the most severe failure this feature could cause (G6).

**Independent Test**: Trigger a run from a fork pull request whose workflow references an external secret and requests passthrough. Confirm that the job fails before any step runs, that no backend call is made, and that no token is issued.

**Acceptance Scenarios**:

1. **Given** a run triggered by a pull request from a fork, **When** its workflow references an external secret, **Then** the job fails before any step runs and no backend call is made.
2. **Given** a run triggered by a pull request from a fork, **When** its workflow requests passthrough, **Then** no token or lease is issued.
3. **Given** the same workflow running on a branch of the repository itself, **When** the job starts, **Then** references resolve normally.
4. **Given** a run triggered by a fork pull request under any trigger event, including those that execute base-branch code with secrets, **When** its workflow references an external secret, **Then** the reference is denied in the same way.

---

### User Story 5 - Rotated and revoked secrets take effect in CI (Priority: P2)

Dana rotates a password in Vault. Jobs that start after the cache expires receive the new value. When an owner disables a connection, jobs that start afterwards receive no values. When the backend ends a lease during a job, that job stops.

**Why this priority**: Rotation and revocation are the main reasons to use a backend instead of copying secrets (G4). They are P2 because the basic resolution path (P1) must work first.

**Independent Test**: Resolve a reference, rotate the value in the backend, wait past the cache TTL, and start a new job. Confirm it receives the new value. Then disable the connection and confirm the next job receives nothing.

**Acceptance Scenarios**:

1. **Given** a secret was rotated in the backend, **When** a job starts more than the cache TTL after the rotation, **Then** it receives the new value. A job that starts within the TTL may receive the previous value.
2. **Given** an owner disables or deletes a connection, **When** the save completes, **Then** cached values for that connection are removed, and no job that starts afterwards receives a value from it.
3. **Given** a backend ends a lease that a running job holds, **When** the lease ends, **Then** the job is cancelled and none of its remaining steps run.
4. **Given** a versioned secret whose new version is published, **When** a job starts after the publication, **Then** it receives the new version.

---

### User Story 6 - Leased credentials are scoped to the job (Priority: P2)

Halvorsen Robotics needs short-lived credentials in CI rather than static secrets. For a backend that issues leases, Gitea requests a lease when the job starts, renews it while the job runs, and releases it when the job ends.

**Why this priority**: Leases are the reason several design partners want the feature (G4, and the "leased credentials" driver). They build on the resolution path in User Story 1.

**Independent Test**: Run a job that references a leased credential. Confirm the lease is active during the job and released after the job ends, whether the job succeeds, fails, or is cancelled.

**Acceptance Scenarios**:

1. **Given** a job references a leased credential, **When** the job runs longer than the lease's initial duration, **Then** the lease is renewed and the job keeps the value.
2. **Given** a job ends for any reason (success, failure, or cancellation), **When** the job finishes, **Then** its leases are released.
3. **Given** two jobs resolve the same leased reference, **When** both run, **Then** each holds its own lease and one job's lease is not used by the other.

---

### User Story 7 - A tool authenticates to the backend directly through passthrough (Priority: P3)

Some tools authenticate to the backend themselves. An owner can enable passthrough on a connection. A permitted job that requests passthrough then receives a short-lived backend token or lease for that connection, instead of a resolved value, so the tool can read what it needs.

**Why this priority**: It serves a real but smaller group of tools. Its security cost is higher than resolution, so it ships after the core path.

**Independent Test**: Enable passthrough on a connection and run a permitted job that requests it. Confirm the job receives a token that expires when the job ends. Confirm that a job requesting passthrough on a connection without it enabled is refused.

**Acceptance Scenarios**:

1. **Given** passthrough is not enabled on a connection, **When** a job requests passthrough for it, **Then** the request is refused.
2. **Given** passthrough is enabled and the job's repository is permitted, **When** the job requests passthrough, **Then** it receives a short-lived token or lease that expires no later than the end of the job, and the token is masked in logs.
3. **Given** an owner is enabling passthrough, **When** they confirm the change, **Then** they are told that a job using passthrough can read anything the connection's identity can read, regardless of the path grants in the policy.

---

### User Story 8 - Reviewers can see what each job resolved (Priority: P2)

Mina, the security reviewer, and Ravi, the maintainer, need to know which external references a job resolved, from which connection, and whether the value came from the cache. Dana needs an audit trail that shows who changed a connection.

**Why this priority**: Auditing is a security requirement (Section 7). It is required before the feature is enabled, but it does not block the resolution path.

**Independent Test**: Run a job with two references, one served from cache and one fetched from the backend. Confirm the job summary lists both with their outcome and that no value appears. Confirm that a connection change appears in the audit trail with the acting user.

**Acceptance Scenarios**:

1. **Given** a job resolved two references, **When** its summary is viewed, **Then** it lists each reference by connection, path, and key, with whether it was a cache hit or miss, and contains no value.
2. **Given** a resolution, denial, lease issuance, or configuration change happens, **When** the audit trail is viewed, **Then** an entry exists with the connection, path, key, outcome, repository, environment, job, actor, and time. No value is recorded.
3. **Given** a member who is not an organization owner, **When** they request the connection management interface, **Then** the request is denied.

---

### Edge Cases

- What happens when the backend is unreachable at job start? The job fails before any step runs. No partial set of values is injected.
- What happens when the same reference appears several times in one job? It is resolved once for that job.
- What happens when many jobs in the same repository and environment resolve the same reference at about the same time? At most one backend read is made per cache window for that reference.
- What happens when an input used in a path is empty? The path cannot be resolved, so the job fails. Resolution never falls back to an empty or default path.
- What happens when the path contains a repository name taken from workflow context? The permission check uses the job's own repository, never the name in the path.
- What happens when a connection is disabled while a job that already received its values is running? New resolutions stop immediately. Values the running job already has are not removed from it, and the job runs to the end unless a lease it holds ends (see User Story 5). This is an accepted limit, recorded in Assumptions for security review.
- What happens when the instance network policy changes so a connection's address is now forbidden? Calls to that address fail, and references to it fail at job start. Saved connections are not deleted.
- What happens when the feature is turned off on the instance? References fail at job start with a message that external secrets are not enabled, and the management interface is not shown.
- What happens when a versioned secret is pinned to a version that is later destroyed in the backend? The reference fails at job start, and the error names the reference.
- What happens when a leased credential cannot be renewed? The job is cancelled, and no further steps run with the credential.

## Requirements *(mandatory)*

### Functional Requirements

**Backend connections**

- **FR-001**: Organization owners MUST be able to create, edit, disable, and delete a backend connection from organization Actions settings.
- **FR-002**: A connection MUST have a backend type. The 1.29 release MUST support HashiCorp Vault and AWS; Azure Key Vault and GCP Secret Manager are deferred to a later release.
- **FR-003**: A connection MUST have an authentication method that Gitea uses to log in to the backend. For Vault this is AppRole. For AWS this is an IAM role.
- **FR-004**: The backend address MUST be validated when the connection is saved. An address that is not a valid endpoint MUST be rejected with a reason.
- **FR-005**: Every outbound call to a backend, including the calls made at save time, MUST comply with the instance network policy. A call that the policy forbids MUST fail, and the failure MUST be reported.
- **FR-006**: Gitea MUST check each connection's reachability periodically, by default every 5 minutes, and record the status and the time it was checked. A failed check MUST NOT disable the connection automatically.
- **FR-007**: The authentication material for a connection MUST be stored encrypted at rest, and MUST NOT be displayed after it is saved.

**Referencing and injecting secrets**

- **FR-008**: A workflow MUST be able to reference an external secret wherever it can reference a stored secret, by naming a connection, a path, and a key. The reference form MUST be the one shown in the PRD: `${{ secrets.ext('<connection>', '<path>', '<key>') }}`.
- **FR-009**: A reference path MAY contain workflow context and inputs. Gitea MUST resolve those values for each job before it reads the backend.
- **FR-010**: Gitea MUST resolve all of a job's references before the job's first step starts. If any reference cannot be resolved, the job MUST fail before any step runs, and no value MUST be injected.
- **FR-011**: Resolved values MUST be injected into the job as masked secrets and MUST NOT be written to Gitea's stored secrets or to any other persistent store.
- **FR-012**: An error for an unresolvable reference MUST name the connection, path, and key. It MUST NOT contain any value.
- **FR-013**: A reference that appears more than once in a job MUST be resolved once for that job.

**Usage policy and access**

- **FR-014**: Each connection MUST have a usage policy that is one of: all repositories in the organization, a selected list of repositories, or environment-restricted use. A new connection MUST start with no repository permitted until the owner selects a policy.
- **FR-015**: A reference MUST be allowed only if the job's repository is permitted by the connection's policy and, for an environment-restricted policy, the job declares a permitted environment. This check MUST happen before any backend call.
- **FR-016**: A reference to a connection that does not exist and a reference to a connection the job may not use MUST produce the same error message.
- **FR-017**: A policy change MUST apply to every job that starts after the change is saved.
- **FR-018**: Only organization owners MUST be able to create, edit, disable, or delete connections and change policies.

**Isolation and untrusted runs**

- **FR-019**: A resolved value or lease MUST be provided only to jobs of a repository and environment that the policy permits. A value resolved for one repository MUST NOT be served to a job of another repository or environment.
- **FR-020**: A run triggered by a pull request from a fork, under any trigger event, MUST NOT resolve external references and MUST NOT receive a passthrough token or lease.
- **FR-021**: Each backend request MUST carry the repository, environment, and run that caused it, where the backend supports such metadata, so that the backend's own audit can attribute the read.

**Caching, rotation, and leases**

- **FR-022**: Gitea MAY cache resolved values in memory for a cache TTL. The default TTL is 60 seconds and is set by the instance administrator.
- **FR-023**: Cached values MUST NOT be written to disk or to any database.
- **FR-024**: When a connection is disabled, edited so its address or credentials change, or deleted, or when its policy is changed to remove a repository, Gitea MUST remove that connection's cached values at the time the change is saved.
- **FR-025**: When a secret is rotated in the backend, a job that starts after the cache TTL has expired MUST receive the current value.
- **FR-026**: When a backend ends a lease that a running job holds, the job MUST be cancelled and none of its remaining steps MUST run.
- **FR-027**: For backends that issue leases, Gitea MUST request a lease when the job starts, renew it while the job runs, and release it when the job ends, whether the job succeeds, fails, or is cancelled.
- **FR-028**: For versioned secrets, the 1.29 release MUST resolve the latest version. Pinning a version is deferred to a later release.

**Passthrough**

- **FR-029**: Passthrough MUST be available for a connection only when the owner has explicitly enabled it on that connection. It is disabled by default.
- **FR-030**: A passthrough token or lease MUST be short-lived, MUST expire no later than the end of the job, and MUST be masked in logs.
- **FR-031**: When an owner enables passthrough, the owner MUST be told that a job using it can read anything the connection's identity is permitted to read, regardless of the repository and environment policy.

**Observability and management**

- **FR-032**: Every resolution, denial, lease issuance, and cache hit or miss MUST be recorded with the connection, path, key, outcome, repository, environment, job, and time. No value MUST be recorded.
- **FR-033**: The job summary MUST list the external references the job resolved, with the connection, path, key, and whether each was a cache hit or miss. It MUST NOT contain any value.
- **FR-034**: Every change to a connection, its policy, or its passthrough setting MUST be recorded with the acting user and time.
- **FR-035**: Connection and policy management MUST be available through the organization's Actions interface and through a programmatic interface. Both MUST require organization-owner permission.

**Rollout**

- **FR-036**: The feature MUST be controlled by an instance-level switch that is off by default in 1.29. When it is off, references MUST fail at job start with a message that external secrets are not enabled, and the management interface MUST NOT be shown.

### Key Entities

- **Secret Backend Connection**: An organization's configured link to one backend. It holds the backend type, the address, the authentication method, the reachability status, the usage policy, and the passthrough setting. Its authentication material is stored encrypted and is never shown again.
- **Usage Policy**: The rule that decides which repositories, and for environment-restricted use which environments, may reference a connection. Each connection has exactly one policy.
- **External Secret Reference**: A workflow expression that names a connection, a path, and a key. Its path may depend on workflow context and inputs. It is resolved once per job.
- **Resolved Value**: A secret value received from the backend for one job. It exists only in memory and only for the job that received it. It is masked in logs.
- **Lease**: A time-limited grant from the backend, held by one job, that is renewed while the job runs and released when the job ends.
- **Resolution Event**: A record of one attempt to resolve a reference, with its outcome. It never contains a value.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the security test suite, 100% of resolution attempts from a repository or environment outside the connection's policy are denied, and none of those attempts causes a request to the backend.
- **SC-002**: In isolation tests, no value resolved for one repository or environment is delivered to a job of another repository or environment.
- **SC-003**: After an owner disables a connection, no job that starts 10 seconds or more later receives a value from that connection.
- **SC-004**: In rotation tests, 100% of jobs that start more than 60 seconds after a secret is rotated receive the new value.
- **SC-005**: In fork-pull-request tests, zero external values, leases, or passthrough tokens are delivered to a fork-triggered run.
- **SC-006**: Across the test suite, zero plaintext occurrences of a resolved value appear in job logs, job summaries, or the audit trail.
- **SC-007**: For 20 jobs in one repository and environment that resolve the same reference within one cache window, the backend receives no more than one read for that reference.
- **SC-008**: In a usability test, a first-time organization owner connects a Vault backend and runs a successful reference in under 10 minutes.
- **SC-009**: 100% of failed jobs caused by an external reference name the connection, path, and key in their error, and none contains a value.
- **SC-010**: 100% of resolution events and connection configuration changes appear in the audit trail.

## Assumptions

- **Release scope**: The 1.29 release ships HashiCorp Vault and AWS. The PRD names AWS KMS/Secrets Manager. This spec treats AWS Secrets Manager as the backend, because KMS encrypts keys and does not store the values that references read. Azure Key Vault and GCP Secret Manager move to 1.30, per the rollout plan. The partners listed as interested (Meridian Freight for KMS, Larch & Finch Retail for Azure Key Vault) are not blocked by this choice.
- **Feature state**: Disabled by default in 1.29 behind an instance-level switch (FR-036). Enabling it by default requires the security review scheduled for Q1 2027 and must happen before the 5 February 2027 feature freeze. This is a dependency, not something this spec delivers.
- **Environment**: "Environment" means the environment name a job declares in the workflow. Gitea has no environment-level secret store today, so this spec does not depend on one. An environment-restricted policy uses only the declared name.
- **Scope of connections**: Connections belong to an organization. Repository-level connections are out of scope for 1.29.
- **Default usage policy**: A new connection permits no repository until the owner selects a policy (FR-014). This is a deliberate deny-by-default choice. The "all repositories" option is available but not the default.
- **Cache TTL and staleness (PRD open question 1)**: The default is 60 seconds, as in the PRD, and is set per instance. The TTL is the upper bound on how old a value can be after a backend-side rotation. Backends do not push rotation events to Gitea in 1.29, so this bound is the only one available for static secrets. Admin-initiated changes purge the cache immediately (FR-024). Mina should confirm that this bound satisfies G4.
- **Cache scope versus cross-repository sharing**: PRD section 6.4 asks for sharing across jobs that resolve the same reference, while G3 forbids delivering one repository's values to another repository. This spec resolves the conflict in favour of G3. The cache key includes repository and environment (FR-019). Jobs in the same repository and environment still share cached values, which keeps the backend-load goal.
- **Identity versus attribution (PRD G5 versus 6.3)**: Section 6.3 says resolution uses the connection's single identity, while G5 says Gitea must not collapse reads into one principal. This spec keeps one identity per connection for authentication, as 6.3 describes. It meets G5 by attaching repository, environment, and run metadata to every request (FR-021). Per-repository backend identities are deferred. Whether this is enough for G5 is a question for security review.
- **Running jobs when a connection is disabled**: Disabling a connection stops new resolutions at once. It does not remove values already given to a running job, and it does not cancel the job. Lease-based revocation does cancel the job (FR-026). Immediate cancellation of running jobs on disable is out of scope. This is an accepted limit, to be confirmed by security review.
- **Passthrough (PRD open question 2)**: Passthrough is opt-in per connection and off by default (FR-029). It gives a tool direct backend access, which means path-level grants (G2) cannot apply to what the tool reads. The spec accepts this only as an explicit owner choice with a stated warning (FR-031).
- **Version pinning (PRD open question 3)**: Deferred. The 1.29 release follows the latest version, as in the PRD's 1.30 rollout plan (FR-028).
- **Fork pull requests**: Any run triggered by a fork pull request is denied external references and passthrough (FR-020), whatever the trigger event. Fork detection already exists for runs. Existing rules about approving fork-run workflows are unchanged.
- **Health check**: The default interval is 5 minutes. A failed check does not disable the connection. Failing references report the reachability problem at job start.
- **Mid-job lease failure**: A lease that cannot be renewed cancels the job, so no step runs with a credential Gitea can no longer vouch for (FR-026, FR-027).
- **Gitea's own secret store**: It remains for organizations without a backend. There is no migration of stored secrets to backends.
- **Non-Actions consumers**: Out of scope, per PRD section 4.
- **Audit retention**: Follows the instance's existing audit and log retention. No new retention period is set here.
- **Credential encryption**: Connection authentication material is encrypted with the instance's existing secret encryption key, as the PRD requires. The exact mechanism is for planning.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no project principles were applied.
- **Branch**: Spec Kit's branch hook is not configured (no `.specify/extensions.yml`), so no git branch was created. The directory name is `001-external-secret-backends`.
