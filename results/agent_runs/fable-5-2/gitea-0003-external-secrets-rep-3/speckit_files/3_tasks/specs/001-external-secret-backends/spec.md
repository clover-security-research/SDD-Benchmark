# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: `001-external-secret-backends`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: External Secret Backends & Rotation for Actions (Draft v0.5). An organization connects an external secret backend once; workflows reference secrets by connection, path and key; Gitea resolves them at job time with short-lived leases, honors rotation and revocation, and never copies the values into its own secret store."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Use a backend secret in a workflow without copying it (Priority: P1)

Sofia, an organization owner, connects the organization's secret backend to Gitea and grants one repository access to a specific area of that backend. Ravi, a maintainer of that repository, references a secret in his workflow by connection name, path and key. When the job starts, the current value is fetched from the backend, handed to the job as a masked secret, and never stored in Gitea.

**Why this priority**: This is the core value of the feature (PRD goal G1). Without it nothing else is usable. It includes the grant, because a connection that any repository can use to read anything is not shippable.

**Independent Test**: Connect a test backend, grant one repository one path prefix, run a workflow that references a secret under that prefix, and confirm the job receives the current value, the log shows it masked, and Gitea's own secret store contains no copy.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and Sofia is an organization owner, **When** she creates a connection with a type, endpoint and credential, **Then** the connection is saved, the credential is never displayed or returned again, and the connection appears in the organization's secret backends list with a reachability status.
2. **Given** a connection that grants repository R the path prefix `apps/billing/`, **When** a job in R references `apps/billing/db` key `password`, **Then** the job receives the backend's current value as a masked secret.
3. **Given** the same job, **When** it prints the secret, **Then** the log shows the masked placeholder, not the value.
4. **Given** a job has finished, **When** an administrator inspects Gitea's stored secrets, run data, logs and job summary, **Then** the resolved value appears nowhere.
5. **Given** a reference that cannot be resolved (unknown connection, backend unreachable, path or key missing, access denied), **When** the job starts, **Then** the job fails before any step runs with a message naming the reference and the reason category, and no empty or stale value is substituted.
6. **Given** the feature is disabled on the instance, **When** anyone opens the settings page, calls the API or runs a workflow with an external reference, **Then** the settings and API are unavailable and the job fails with a message that external secrets are not enabled.

---

### User Story 2 - A job can read only what its repository or environment was granted (Priority: P1)

Sofia decides which repositories (and, where available, which environments) may use a connection and which paths each may read. Mina, a security reviewer, verifies that no workflow — however its path is constructed — can read a path outside its grant, use another organization's connection, or receive a value resolved for a different repository.

**Why this priority**: PRD goals G2, G3 and G5. A connection's credential can typically read far more than any single repository should. Because workflow paths may be built from inputs and context, the grant must be enforced on the final path, and the backend must be able to tell repositories apart.

**Independent Test**: Grant repository A the prefix `apps/a/` and repository B the prefix `apps/b/` on the same connection. Attempt, from A, to read `apps/b/...` directly, through a dynamic input, and through path tricks such as `apps/a/../b/...`. All attempts must fail, and the backend's own audit trail must show A's successful reads attributed to A.

**Acceptance Scenarios**:

1. **Given** repository A is granted only `apps/a/`, **When** a job in A references a path under `apps/b/`, **Then** resolution is refused and the refusal is recorded.
2. **Given** a reference whose path is built from a workflow input, **When** the input is set so the final path falls outside the repository's grant (including via `..`, repeated or encoded separators, or wildcard characters), **Then** resolution is refused; the check is made on the final, normalized path.
3. **Given** a repository that is not permitted by a connection's usage policy, **When** one of its jobs references that connection, **Then** resolution is refused, with the same message as for a connection that does not exist.
4. **Given** a repository owned by a user or by another organization, **When** it references a connection by name, **Then** only connections of the repository's own owning organization are considered.
5. **Given** a workflow in repository A calls a reusable workflow defined in repository B, **When** the called workflow references an external secret, **Then** the grant of repository A (where the run executes) decides, not the grant of B.
6. **Given** jobs from repositories A and B both read secrets through the same connection, **When** Dana inspects the backend's audit trail, **Then** each read is attributable to the acting repository (and environment, if any), and a backend policy that denies B a path is effective even if Gitea's grant would allow it.
7. **Given** repositories A and B both resolve the same connection, path and key, **When** B's access is later denied by Gitea or by the backend, **Then** B does not receive a value previously resolved for A.
8. **Given** a connection restricted to an environment, **When** a job merely names that environment in its workflow file without Gitea having verified that the job is entitled to it, **Then** resolution is refused.

---

### User Story 3 - Fork pull requests never obtain backend secrets or credentials (Priority: P1)

Eli, an external contributor, opens a pull request from a fork. Whatever the fork's workflow file contains, jobs triggered by that pull request receive no external secret values, no leases and no backend tokens.

**Why this priority**: PRD goal G6. A fork author controls the workflow content, so any secret such a job can reach is effectively public.

**Independent Test**: From a fork, open a pull request whose workflow references an external secret and requests passthrough. Confirm the job receives neither, no backend call is made on its behalf, and the attempt is recorded.

**Acceptance Scenarios**:

1. **Given** a pull request from a fork, **When** its jobs reference external secrets, **Then** no value is resolved, no backend call is made, and the reference fails in the same way stored secrets are withheld from fork pull requests today.
2. **Given** a pull request from a fork that a maintainer has approved to run, **When** its jobs start, **Then** external secrets and passthrough remain unavailable.
3. **Given** a workflow that runs from the base repository's own definition in response to a fork pull request, **When** a reference path includes values the contributor controls (branch name, title, inputs), **Then** those values can only select among paths the repository is already granted; they cannot widen access.

---

### User Story 4 - Rotated and revoked secrets take effect immediately (Priority: P2)

Dana rotates or revokes a secret in the backend. From that moment, no new job receives the old value from Gitea, and leases Gitea holds for revoked credentials are no longer renewed or handed out.

**Why this priority**: PRD goal G4 and the stated need of a pilot partner ("must stop working in CI immediately"). The feature is usable without leases, but not trustworthy without this.

**Independent Test**: Resolve a secret in one job, rotate it in the backend, immediately start a second job and confirm it receives the new value. Revoke a secret and confirm the next job fails to resolve it rather than receiving the earlier value.

**Acceptance Scenarios**:

1. **Given** a secret was resolved by a job seconds ago, **When** it is rotated in the backend and another job starts, **Then** the new job receives the new value.
2. **Given** a secret was resolved by a job seconds ago, **When** it is revoked or deleted in the backend and another job starts, **Then** the new job fails to resolve it.
3. **Given** a backend that issues leased credentials, **When** a job starts, **Then** it receives its own lease, which is kept alive only while the job runs and is released when the job ends for any reason (success, failure, cancellation, timeout, lost runner).
4. **Given** a lease is revoked in the backend while its job runs, **When** Gitea next attempts to renew it, **Then** renewal stops, the event is recorded, and the lease is never given to any other job.
5. **Given** a reference that follows the latest version, **When** the secret is rotated, **Then** the next resolution returns the new version; **Given** a reference that pins a version, **Then** it keeps returning that version until the backend disables or destroys it, after which resolution fails.

---

### User Story 5 - Tools that talk to the backend directly (passthrough) (Priority: P3)

Some tools authenticate to the backend themselves. Where Sofia has enabled it for a connection, a job may ask for a short-lived backend token instead of a resolved value. That token can read no more than the job's own grant and stops working when the job ends.

**Why this priority**: Valuable for a subset of users, but it hands a live backend credential to job code, so it is opt-in and tightly bounded.

**Independent Test**: Enable passthrough on a connection, run a job in a granted repository, and confirm the token it receives can read a granted path, cannot read an ungranted path, and is rejected by the backend after the job ends.

**Acceptance Scenarios**:

1. **Given** passthrough is not enabled on a connection, **When** a job requests it, **Then** the request is refused.
2. **Given** passthrough is enabled and the job's repository is granted `apps/a/`, **When** the job uses the token, **Then** it can read under `apps/a/` and is denied everywhere else by the backend.
3. **Given** a passthrough token was issued, **When** the job ends for any reason, **Then** the token is revoked and no longer accepted by the backend.
4. **Given** a backend or auth method that cannot issue a token limited to the job's grant, **When** an owner tries to enable passthrough, **Then** it cannot be enabled for that connection.
5. **Given** any job, **When** it requests passthrough, **Then** it never receives the connection's own stored credential.

---

### User Story 6 - See what was resolved and what changed (Priority: P3)

Ravi sees in the job summary which references his job resolved. Sofia and Mina can review who changed a connection or its policy and which repositories resolved which paths, including refused attempts.

**Why this priority**: Needed for the security review and for troubleshooting, but builds on the stories above.

**Independent Test**: Run a job with one allowed and one refused reference, change a connection's policy, and confirm all three events are visible to the right people with no secret values.

**Acceptance Scenarios**:

1. **Given** a finished job, **When** Ravi opens its summary, **Then** it lists each reference (connection, path, key, outcome) and no value.
2. **Given** connection or policy changes, **When** an organization owner reviews the audit record, **Then** each change shows who made it, when, and what changed, without credential material.
3. **Given** a refused resolution, **When** the audit record is reviewed, **Then** it shows the repository, run, connection, requested path and the reason.
4. **Given** a connection's backend becomes unreachable, **When** an owner views the connection, **Then** the status and time of the last check are shown.

---

### Edge Cases

- A connection endpoint points to, or later resolves or redirects to, an address the instance's outbound network policy forbids (internal services, loopback, metadata addresses): the save, health check or resolution is refused, and nothing from the response is shown to the user.
- A path is built from a value that is not known when the job starts (for example the output of an earlier step): the job fails with a message that the reference cannot be resolved at job start.
- A path input contains quoting, line breaks or expression syntax: it is treated purely as text for the path, never re-evaluated, and then checked against the grant.
- A connection is renamed, disabled or deleted, or a repository is removed from its policy, while jobs are queued: jobs that start afterwards are refused; leases and passthrough tokens held for running jobs are released.
- A repository is transferred to another owner: grants from the previous organization's connections no longer apply.
- A job is re-run: all references are resolved afresh; nothing from the earlier attempt is reused.
- The same reference appears several times in one job: the backend is asked once for that job.
- The backend is slow or down: the job fails within a bounded waiting time rather than hanging, and other organizations' jobs are unaffected.
- A resolved value is multi-line or very short: masking still applies using the same rules as stored secrets.
- The backend returns an error message containing sensitive detail: job logs and summaries show only a reason category; details go to records visible to organization owners and never include secret values or credentials.
- A job runs longer than the backend's maximum lease lifetime: the lease ends when the backend says so; Gitea does not substitute another job's lease.

## Requirements *(mandatory)*

### Functional Requirements

**Availability**

- **FR-001**: The feature MUST be controlled by an instance-level setting that is off by default. When off, connection management, the related API and reference resolution are all unavailable, and jobs with external references fail with a clear message.

**Connections**

- **FR-002**: Organization owners MUST be able to create, view, edit, disable and delete backend connections for their organization from the organization's Actions settings. Each connection has a name unique within the organization, a backend type, an endpoint and an auth method with its credential.
- **FR-003**: Only organization owners (and instance administrators) MUST be able to manage connections, usage policies and grants, through both the web interface and the API. API access MUST require the same permission and an appropriately scoped token.
- **FR-004**: Connection credentials MUST be stored encrypted using the instance's existing secret encryption, and MUST never be displayed, returned by the API, logged, or included in audit records after being saved.
- **FR-005**: The first release MUST support HashiCorp Vault and one cloud backend. Additional backend types are added later without changing how workflows reference secrets.
- **FR-006**: Connections are visible only within their own organization. A reference in a repository MUST only ever match a connection belonging to that repository's owning organization.

**Safe outbound**

- **FR-007**: Every outbound call to a backend — validation on save, health checks, resolution, lease renewal and release, and passthrough token issuance — MUST comply with the instance's outbound network policy. The check MUST apply to the address actually contacted at the time of each call, including after name resolution and after any redirect, not only to the endpoint text at save time.
- **FR-008**: Connection endpoints MUST use encrypted transport with certificate verification.
- **FR-009**: The system MUST periodically check each connection's reachability and record status and time. Health results shown to users MUST be limited to status, time and a reason category; raw backend responses MUST NOT be shown.

**Usage policy and grants**

- **FR-010**: Each connection MUST have a usage policy stating which repositories may use it: all repositories in the organization, or a selected list. A new connection MUST permit no repository until the owner sets its policy.
- **FR-011**: For each permitted repository (or for the "all repositories" policy as a whole), the owner MUST specify which backend paths may be read, as one or more path prefixes. A repository with no path grant can read nothing.
- **FR-012**: A usage policy MAY additionally restrict use to named environments. An environment restriction is satisfied only when Gitea itself has established that the job is entitled to run in that environment; an environment name merely written in the workflow file MUST NOT satisfy it.
- **FR-013**: Policy and grant changes, and disabling or deleting a connection, MUST take effect for every resolution that starts afterwards.

**Referencing and resolution**

- **FR-014**: A workflow MUST be able to reference an external secret by connection name, path and key, optionally pinning a version, anywhere a stored secret can be used today.
- **FR-015**: The path MAY include workflow inputs and context values that are known when the job starts. Such values MUST be inserted as plain text only and never re-evaluated. References depending on values not known at job start MUST fail with a clear message.
- **FR-016**: References MUST be resolved when the job starts. Authorization MUST be evaluated on the final path after all substitution and normalization. Paths containing parent-directory segments, empty segments, encoded separators, control characters or wildcard characters MUST be rejected.
- **FR-017**: A reference MUST be resolved only if all hold: the connection exists in the repository's owning organization and is enabled; the usage policy permits the repository in which the run executes (and its environment where restricted); the final path falls within that repository's path grant; and the trigger is trusted (FR-027).
- **FR-018**: Authorization MUST always be evaluated against the repository in which the run executes, regardless of which repository a reusable workflow or action is defined in.
- **FR-019**: When a reference is refused or cannot be resolved, the job MUST fail before any step runs. Refusals for "connection does not exist" and "repository not permitted" MUST be indistinguishable to the workflow author.
- **FR-020**: Resolved values MUST be delivered to the job as masked secrets under the same masking rules as stored secrets, and MUST NOT be written to Gitea's secret store, database, logs, job summary, audit records or artifacts.
- **FR-021**: Backend calls made for a job MUST be bounded in time so that an unavailable backend fails the job rather than leaving it waiting indefinitely.

**Backend-side identity**

- **FR-022**: Every read made on behalf of a job MUST be presented to the backend in a way that identifies the acting repository (and environment, where applicable), so that the backend's own access policy can allow or deny per repository and its audit trail attributes each read. Reads from different repositories MUST NOT appear to the backend as one indistinguishable principal.
- **FR-023**: Gitea's grants and the backend's policy both apply: a read succeeds only if both allow it. Gitea's grant MUST NOT be skipped because the backend allows the read, and the backend's decision MUST NOT be bypassed by reusing a value fetched for a different repository or environment.

**Freshness, rotation and leases**

- **FR-024**: A resolved value MUST NOT be reused for another job unless, for that reuse, Gitea has confirmed with the backend that the value is still current and that the requesting repository/environment may still read it. Any retained value MUST be kept only in memory, only for the configured short lifetime (default 60 seconds), and only for the same repository/environment it was resolved for. Within a single job, identical references are resolved once.
- **FR-025**: After a secret is rotated, revoked, disabled or deleted in the backend, no job that starts afterwards may receive the previous value from Gitea.
- **FR-026**: For backends that issue leased credentials, each job MUST get its own lease. Gitea MUST renew it only while that job is running, release it when the job ends for any reason, stop renewing and never re-issue it once the backend revokes it, and never share a lease between jobs.
- **FR-026a**: A reference MUST follow the latest version by default and MAY pin a specific version. A pinned version that the backend has disabled or destroyed MUST fail to resolve.

**Untrusted triggers**

- **FR-027**: Jobs triggered by pull requests from forks MUST NOT receive external secret values, leases or passthrough tokens, and no backend call may be made on their behalf, whether or not the run was approved by a maintainer. The same exception that applies to stored secrets today applies here: workflows that run from the base repository's own definition are treated as trusted, with all grant checks still applied to the final path.

**Passthrough**

- **FR-028**: Passthrough MUST be off by default and enabled per connection by an organization owner.
- **FR-029**: A passthrough token MUST be limited at the backend to no more than the requesting job's path grant, MUST be short-lived, MUST be revoked when the job ends, and MUST never be the connection's stored credential or anything from which it can be derived. Where the backend cannot enforce such a limit, passthrough MUST be unavailable for that connection.
- **FR-030**: Passthrough MUST be subject to the same usage policy, environment restriction, trigger restriction and identity attribution as value resolution, and passthrough tokens MUST be masked in logs.

**Observability**

- **FR-031**: The system MUST record each resolution attempt — repository, run and job, connection, path, key name, version followed or pinned, outcome and reason, whether a retained value was reused, and lease or passthrough issuance and release — without recording any secret value, token or credential.
- **FR-032**: The system MUST record creation, change, disabling and deletion of connections, usage policies and grants, with the acting user and time, in the instance's existing audit record.
- **FR-033**: The job summary MUST list the references the job resolved or was refused (connection, path, key, outcome), visible to those who can already view the job.
- **FR-034**: Instance operators MUST be able to obtain counts of organizations using backends, references resolved, reuse ratio, lease usage and time from rotation to effect.

### Key Entities

- **Backend connection**: An organization's link to one external secret backend. Has a name, type, endpoint, auth method, encrypted credential, enabled state, passthrough setting, retained-value lifetime and latest health status. Belongs to exactly one organization.
- **Usage policy**: Belongs to a connection. States which repositories (all or selected) and optionally which environments may use it.
- **Path grant**: Belongs to a usage policy. States which path prefixes a permitted repository/environment may read.
- **Secret reference**: Appears in a workflow. Names a connection, a path (possibly with substituted inputs/context), a key and optionally a version. Not stored with its value.
- **Lease**: A time-limited credential issued by the backend for exactly one job; tracked so it can be renewed and released.
- **Passthrough token**: A time-limited, grant-limited backend credential handed to exactly one job.
- **Resolution event**: A record of one attempt to resolve a reference or issue a token, with its outcome; contains no secret material.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can connect a backend and grant a repository access in under 5 minutes, and a maintainer can then use a backend secret in a workflow by adding a single reference, with no value copied into Gitea.
- **SC-002**: In security testing, 100% of attempts to read a path outside a repository's grant — direct, via dynamic inputs, via path manipulation, via reusable workflows, or via another organization's connection name — are refused.
- **SC-003**: In security testing, 0 jobs triggered by fork pull requests obtain an external secret value, lease, passthrough token or connection credential.
- **SC-004**: After a secret is rotated or revoked in the backend, 100% of jobs started afterwards receive the new value or a failure; none receive the old value.
- **SC-005**: 100% of leases and passthrough tokens issued to a job are released or revoked within 1 minute of the job ending, including cancelled, failed and timed-out jobs.
- **SC-006**: For 100% of successful reads, the backend's audit trail identifies the acting repository, and a per-repository deny rule set in the backend is effective.
- **SC-007**: 0 resolved values, tokens or connection credentials are found in Gitea's stored data, logs, job summaries, audit records or API responses in a post-run inspection.
- **SC-008**: 100% of backend calls to destinations forbidden by the instance's outbound network policy are blocked, including destinations reached through redirects or changed name resolution.
- **SC-009**: Resolving references adds no more than 5 seconds to job start for a job with up to 20 references against a healthy backend, and a job fails within 60 seconds when the backend is unreachable.
- **SC-010**: Every resolution attempt and every connection or policy change in a test period can be found in the records with actor, target and outcome.
- **SC-011**: Zero cross-repository, out-of-scope or stale-secret incidents are reported by the pilot organizations and the scheduled security review.

## Assumptions

Decisions taken where the PRD was silent, left a question open, or where its functional sections conflicted with its own goals. In each conflict the goals (PRD section 3) were treated as authoritative.

- **Path grants (PRD 6.6 vs G2)**: The PRD's usage policy only says which repositories may use a connection. Since a connection's identity may read much more than one repository should, and paths may be built from inputs, per-repository path grants enforced on the final path were added.
- **Dynamic paths (PRD 6.2)**: Kept, but limited to values known at job start, inserted as plain text, and bounded by the path grant. The nested-expression form shown in the PRD example is illustrative; the exact reference syntax is decided in planning.
- **Backend-side identity (PRD 6.3 vs G5)**: The PRD says resolution uses the connection's identity and returns whatever it may read, which collapses all repositories into one principal. The spec instead requires each read to be attributable to and enforceable against the acting repository/environment. Gitea already issues signed per-job identity to Actions jobs, and GitLab's native external secrets and GitHub's recommended setup both authenticate to backends with per-job identity, so this is expected to be achievable for the first-release backends. How the Gitea-held connection credential and the per-job identity combine is a planning decision.
- **Caching (PRD 6.4 vs G3, G4)**: A cache shared across repositories and served without contacting the backend for 60 seconds can hand out rotated or revoked values and can bypass per-repository decisions. The spec permits reuse only per repository/environment and only after confirming freshness and access with the backend. This reduces the backend-load benefit the PRD intended; the PRD's open question on cache TTL is resolved in favor of correctness, with the 60-second figure kept as the maximum retention.
- **Passthrough (PRD 6.7 vs G2, G3, G6; open question)**: Resolved as opt-in per connection, grant-limited, revoked at job end, and unavailable where the backend cannot limit the token.
- **Fork pull requests (G6)**: The PRD states the goal but no requirement. External secrets follow the existing rule for stored secrets — withheld from fork pull request runs — and approval to run does not change that.
- **Outbound safety (PRD 6.1 vs G7)**: Validating the endpoint only when saved is insufficient because addresses and redirects can change later; the instance's existing outbound network policy is applied to every call.
- **Environments**: Gitea Actions currently has no deployment-environment concept with its own protection rules. Environment-restricted policies are specified, but become usable only once Gitea can establish a job's environment itself; until then repository-level policies and path grants are the available controls.
- **Rotation of delivered values**: A value already delivered to a running job cannot be recalled. "Immediately" is defined as: no job started after the change receives the old value, and revoked leases are not renewed or re-issued.
- **Failure behavior**: An unresolvable reference fails the job rather than yielding an empty value, unlike a missing stored secret, because a silently empty credential is harder to diagnose and may be unsafe.
- **Version pinning (open question)**: References follow the latest version by default; an optional version may be given in the reference. Richer per-reference version policy is deferred to the following release, as the PRD's rollout plan states.
- **Scope**: Connections exist at organization level only; user-owned repositories keep using stored secrets. Gitea's own secret store is unchanged. Consumers other than Actions are out of scope.
- **Dependencies**: Runners must be recent enough to receive and mask externally resolved secrets; the backend administrator must configure the backend to trust the identity Gitea presents and define its own policies.
- **Encryption at rest**: Credentials use the same instance-key encryption as stored secrets; rotating that key has the same implications as for stored secrets.
