# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: `001-actions-external-secrets`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: External Secret Backends & Rotation for Actions (Draft v0.5). An organization connects an external secret backend once; workflows reference secrets by connection, path and key; Gitea resolves them at job start with short-lived leases, honors rotation, and never copies the values into its own secret store."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a secret backend and grant it to repositories (Priority: P1)

Sofia, an organization owner, opens **Org → Actions → Secret backends** and creates a connection: she picks the backend type, enters its address and the credential Gitea will use, and gives the connection a name. She then decides which repositories may use it and, for each, which backend paths they may read. She can see whether the backend is reachable.

**Why this priority**: Nothing else works without a connection and a usage policy, and the policy is the control that keeps a repository from reading secrets it was not granted.

**Independent Test**: Create a connection against a test backend, grant one repository one path prefix, and confirm the connection is listed with its reachability status, the credential cannot be read back, and a non-owner cannot see or change any of it.

**Acceptance Scenarios**:

1. **Given** an organization owner and a reachable backend the instance network policy permits, **When** she saves a connection with a valid address and credential, **Then** the connection is created, listed by name and type, and its reachability is shown.
2. **Given** a backend address the instance network policy forbids (for example an internal or loopback address on an instance that blocks them), **When** the owner saves the connection, **Then** the save is rejected with a message that names the policy and reveals nothing about what is at that address.
3. **Given** a saved connection, **When** anyone views it in the interface or through the API, **Then** the credential is never shown, only that one is set.
4. **Given** a saved connection, **When** the owner changes its backend address, **Then** she must enter the credential again before the change is saved.
5. **Given** a connection with no grants, **When** any repository references it, **Then** the reference is denied.
6. **Given** an organization member who is not an owner, **When** they try to list, create, change or delete connections or grants through the interface or the API, **Then** the request is refused.
7. **Given** the feature is switched off for the instance, **When** anyone opens the settings page or calls the API, **Then** the feature is not available.

---

### User Story 2 - Use an external secret in a workflow (Priority: P1)

Ravi, a repository maintainer, replaces a stored secret in his workflow with a reference that names a connection, a path and a key. When the job starts, Gitea reads the current value from the backend and hands it to the job as a masked secret. The value is never saved in Gitea.

**Why this priority**: This is the core value of the feature: the backend stays the source of truth and secrets are not duplicated.

**Independent Test**: With a connection granted to a repository for a path, run a workflow that references a secret under that path and confirm the job receives the value, the value is masked in the log, and it does not appear anywhere in Gitea's stored secrets or run records.

**Acceptance Scenarios**:

1. **Given** a repository granted a connection for a path prefix, **When** a job references a key under that prefix, **Then** the job starts with the current backend value available and masked in its log.
2. **Given** a reference whose path is built from workflow inputs, **When** the job starts, **Then** the path is authorized after the inputs are filled in, against the grant of the repository the run belongs to.
3. **Given** a reference whose filled-in path falls outside the repository's granted paths, including through `..` segments, empty segments or encoded separators, **When** the job starts, **Then** the job fails before any step runs and no backend read is made for that reference.
4. **Given** a reference to a connection the repository is not granted, to a connection of another organization, or to a connection that does not exist, **When** the job starts, **Then** the job fails with the same "not available to this repository" message in each case.
5. **Given** the backend is unreachable or the path or key does not exist, **When** the job starts, **Then** the job fails with a message that names the reference and contains no secret value and no backend response body.
6. **Given** a completed job that used references, **When** a user who can view the run opens its summary, **Then** the summary lists the references the job resolved and never their values.
7. **Given** a workflow with several jobs, **When** one job starts, **Then** only that job's references are resolved and only that job receives them.

---

### User Story 3 - Untrusted runs get nothing (Priority: P1)

Eli, an external contributor, opens a pull request from a fork that adds or edits a workflow to reference the organization's external secrets or to request a backend token. The run receives neither.

**Why this priority**: Without this, the feature hands production secrets and backend credentials to anyone who can open a pull request.

**Independent Test**: Open a fork pull request whose workflow references a granted path and requests passthrough; confirm the run receives no value and no token, and that no backend call was made on its behalf.

**Acceptance Scenarios**:

1. **Given** a run triggered by a pull request from a fork, **When** a job references an external secret or requests passthrough, **Then** nothing is resolved, no backend call is made, and the denial is recorded.
2. **Given** a run that executes the base repository's own workflow in response to a fork pull request, **When** a reference path is built from values the contributor controls (branch name, title, and similar), **Then** the filled-in path is still held to the repository's granted paths.
3. **Given** a repository forked from a granted repository, **When** the fork runs a workflow referencing the connection, **Then** the reference is denied because grants are not inherited by forks.
4. **Given** a reusable workflow in another repository called by a granted repository, **When** the called workflow references an external secret, **Then** it is resolved only if the caller has passed its secrets to the called workflow, and only within the caller's grant.

---

### User Story 4 - Rotated and revoked secrets take effect immediately (Priority: P2)

Dana, who owns the backend, rotates or revokes a secret. The next job that references it gets the new value or fails; no job started after the change receives the old value. Leased credentials issued for a job stop being valid when the job ends.

**Why this priority**: Design partners named this as the reason to adopt the feature; a stale value after revocation is a security incident.

**Independent Test**: Resolve a reference, rotate the secret in the backend, immediately start a second job in the same and in a different granted repository, and confirm both receive the new value. Repeat with revocation and confirm both fail.

**Acceptance Scenarios**:

1. **Given** a secret resolved moments ago, **When** it is rotated in the backend and another job references it, **Then** that job receives the new value.
2. **Given** a secret resolved moments ago, **When** it is revoked or deleted in the backend and another job references it, **Then** that job fails and receives no value.
3. **Given** a backend that issues leased credentials, **When** a job references one, **Then** the job receives its own credential, kept valid while the job runs.
4. **Given** a job holding a leased credential, **When** the job succeeds, fails, is cancelled or is abandoned, **Then** the lease is revoked, and if Gitea cannot reach the backend the lease still expires by itself within its short lifetime.
5. **Given** an owner removes a repository's grant or deletes a connection, **When** the next job in that repository references it, **Then** the reference is denied, and leases already issued under it are revoked.

---

### User Story 5 - The backend can tell which repository is reading (Priority: P2)

Dana writes backend policies and reads backend audit logs in terms of repositories. Each read Gitea performs for a job reaches the backend under an identity specific to that job's repository, so her policies can allow or deny it and her audit trail shows who read what.

**Why this priority**: Without it the backend sees one all-powerful Gitea principal, its own authorization is erased, and Gitea's policy becomes the only barrier.

**Independent Test**: Grant two repositories the same connection, restrict a path in the backend to one of them, and confirm the other is denied by the backend even when Gitea's grant would allow it, and that the backend audit log distinguishes the two.

**Acceptance Scenarios**:

1. **Given** two repositories granted the same connection, **When** each resolves a reference, **Then** the backend's audit record attributes each read to the respective repository.
2. **Given** a backend policy that denies a path to one repository, **When** that repository references the path, **Then** the job fails even if Gitea's grant covers the path.
3. **Given** a connection whose configuration cannot give the backend a per-repository identity, **When** the owner saves it, **Then** the save is rejected with an explanation.

---

### User Story 6 - Let a tool talk to the backend directly (Priority: P3)

Ravi runs a tool that authenticates to the backend itself. Sofia has switched passthrough on for the connection. His job requests passthrough and receives a short-lived backend token limited to what his repository is granted.

**Why this priority**: Valuable for a subset of tooling, but it hands a backend credential to job code, so it ships opt-in and narrowly scoped.

**Independent Test**: Enable passthrough on a connection, request it from a granted job, and confirm the token reads a granted path, is refused on any other path, and stops working once the job ends.

**Acceptance Scenarios**:

1. **Given** a connection with passthrough off (the default), **When** a job requests passthrough, **Then** the job fails before any step runs.
2. **Given** passthrough is on and the repository is granted, **When** a job requests it, **Then** the job receives a masked token that can read only the repository's granted paths and carries the repository's identity.
3. **Given** a passthrough token, **When** the job ends, **Then** the token is revoked, and it expires by itself shortly after if revocation cannot be delivered.
4. **Given** a backend that cannot issue a token narrower than the connection's own access, **When** the owner tries to enable passthrough, **Then** it is refused.

---

### User Story 7 - Review what was resolved (Priority: P3)

Mina, a security reviewer, and Sofia review which jobs resolved which references, which were denied and why, and who changed connections and grants.

**Why this priority**: Needed for the security review and for operating the feature, but not for the feature to function.

**Independent Test**: Perform a successful resolution, a denied one, and a grant change; confirm each appears in the record with who, what and when, and with no secret value or credential.

**Acceptance Scenarios**:

1. **Given** resolutions and denials have happened, **When** an organization owner reviews the organization's resolution events, **Then** each shows the repository, run, connection, path, key, outcome and lease use.
2. **Given** a connection or grant is created, changed or deleted, **When** the audit log is reviewed, **Then** the change, its author and time are recorded, without the credential.

---

### Edge Cases

- A repository is transferred out of the organization or deleted: its grants end at that moment.
- A connection is renamed: references using the old name fail as "not available"; they are not silently redirected.
- The backend is slow: resolution for a job gives up after a bounded time and the job fails rather than starting without its secrets.
- A job is re-run: every reference is resolved again; nothing from the earlier attempt is reused.
- A job is already running when a secret is rotated or a grant is removed: values already delivered to it cannot be recalled; leased credentials and passthrough tokens are revoked.
- A backend address passes validation when saved but later points somewhere the network policy forbids, or redirects there: the call is refused at the time it is made.
- A resolved value is multi-line or very short: it is masked the same way a stored secret with that value would be.
- A stored secret and an external reference are used in the same job: both work; neither changes the other.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Organization owners MUST be able to create, view, change and delete secret backend connections for their organization, each with a name unique within the organization, a backend type, a backend address and a credential.
- **FR-002**: The first release MUST support HashiCorp Vault and AWS Secrets Manager as backend types.
- **FR-003**: The connection credential MUST be stored encrypted, MUST never be returned by the interface or the API after it is saved, and MUST never appear in logs, events or error messages.
- **FR-004**: Changing a connection's backend address or type MUST require the credential to be entered again.
- **FR-005**: The system MUST periodically check each connection's reachability and show the last result and time to organization owners only. The check MUST NOT read any secret.

**Outbound safety**

- **FR-006**: Every call to a backend (validation on save, health check, resolution, lease renewal and revocation) MUST be subject to the instance's outbound network policy at the time the call is made, including after any redirect and for the address the name actually resolves to.
- **FR-007**: Errors shown for a failed backend call MUST NOT include the backend's response content.

**Usage policy**

- **FR-008**: Each connection MUST have a usage policy made of grants. A grant names either all repositories of the organization or selected repositories, and the backend paths those repositories may read. A connection with no grants is usable by no one.
- **FR-009**: A grant's paths MUST be matched on whole path segments against the reference's final path. Paths containing `..`, empty segments, encoded separators or wildcard characters MUST be rejected.
- **FR-010**: A connection MUST only be usable by repositories owned by the connection's organization. Forks MUST NOT inherit grants.
- **FR-011**: Only organization owners MUST be able to manage connections and grants, in the interface and the API. A grant change or connection deletion MUST apply to every resolution that starts after it.

**References and resolution**

- **FR-012**: A workflow MUST be able to reference an external secret by connection name, path and key, wherever a stored secret can be used. The connection name and key MUST be literal; the path MAY be built from workflow context and inputs.
- **FR-013**: When a job starts, the system MUST resolve only that job's references and deliver the values only to that job, masked in logs exactly as stored secrets are.
- **FR-014**: Before any backend read, and on every resolution without exception, the system MUST check that the run's repository is granted the connection and that the final path, after all context and inputs are filled in, is within the granted paths.
- **FR-015**: Each backend read MUST be made under an identity specific to the acting repository that the backend can use in its own access policy and records in its own audit trail. The connection's credential MUST NOT be used to read secrets as a single shared identity. Gitea's grant check applies in addition to the backend's decision, never instead of it.
- **FR-016**: If any reference of a job cannot be resolved (not granted, outside granted paths, backend denial, unreachable, missing path or key, timeout), the job MUST fail before any step runs. The messages for "not granted", "other organization" and "does not exist" MUST be indistinguishable.
- **FR-017**: Resolved values MUST NOT be written to Gitea's secret store, database, run records, job summary, events or logs.
- **FR-018**: References in a called reusable workflow MUST be resolved under the calling repository's grants and only when the caller has passed its secrets to the called workflow, as stored secrets require.

**Untrusted triggers**

- **FR-019**: Runs that Gitea already withholds stored secrets from (pull requests from forks) MUST NOT have external references resolved or passthrough granted, and no backend call may be made on their behalf.

**Rotation, reuse and leases**

- **FR-020**: A job that starts after a secret was rotated MUST receive the new value; a job that starts after a secret was revoked or deleted MUST receive no value.
- **FR-021**: The system MAY reuse a previously read value to reduce backend load only when all of the following hold: the reuse is for the same repository identity, connection, path and key; the grant check of FR-014 has passed for this resolution; the system has confirmed with the backend that the value is still the current one; and the value was read no longer ago than the reuse window (default 60 seconds, configurable by the instance administrator, 0 disables reuse). Reused values MUST be held in memory only.
- **FR-022**: Leased or dynamically issued credentials MUST never be reused across jobs; each job gets its own.
- **FR-023**: A lease MUST be kept valid while its job runs and revoked when the job ends for any reason. Lease lifetimes MUST be short enough that a lease expires by itself soon after a job ends if revocation fails.
- **FR-024**: Removing a grant or deleting a connection MUST discard any values held for reuse under it and revoke leases and passthrough tokens issued under it.

**Passthrough**

- **FR-025**: Passthrough MUST be off by default and enabled per connection by an organization owner.
- **FR-026**: A passthrough token MUST be limited to the paths granted to the job's repository, carry that repository's identity, be delivered masked, be revoked when the job ends, and have a short lifetime. The connection's own credential, or any token with the connection's full access, MUST never be given to a job.
- **FR-027**: Passthrough MUST be unavailable on a connection whose backend cannot issue a token limited as FR-026 requires.

**Observability and API**

- **FR-028**: The system MUST record every resolution attempt, successful or denied, with repository, run and job, connection, path, key, outcome, whether a value was reused, and lease use. Organization owners MUST be able to review these records.
- **FR-029**: A job's summary MUST list the references it resolved, visible to anyone who can view the run, without values.
- **FR-030**: Creation, change and deletion of connections and grants, and enabling or disabling passthrough, MUST be recorded in the audit log with the acting user.
- **FR-031**: Everything an organization owner can do with connections and grants in the interface MUST also be available through the API under the organization's Actions secret backends, with the same permission rules.

**Rollout**

- **FR-032**: The feature MUST be controlled by an instance setting that is off by default. While off, the settings page and API are unavailable and a job that references an external secret fails with a message saying the feature is disabled.
- **FR-033**: Gitea's own stored secrets MUST continue to work unchanged, with or without the feature enabled.

### Key Entities

- **Connection**: An organization's link to one external secret backend. Has a name, type, address, an encrypted credential, a passthrough switch and a last reachability result.
- **Grant**: Part of a connection's usage policy. Says which repositories (all in the organization, or selected ones) may read which backend paths through the connection.
- **Reference**: A workflow's request for one secret: connection name, path and key. Exists only in the workflow; has no stored value.
- **Lease**: A time-limited credential or token a backend issued for one job, including passthrough tokens. Tied to that job and revoked when it ends.
- **Resolution event**: A record of one attempt to resolve a reference or issue a passthrough token: who, what, outcome, never the value.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can connect a backend and grant it to a repository in under 5 minutes.
- **SC-002**: A maintainer can switch a workflow from a stored secret to an external reference by changing one line, with no value ever entered into Gitea.
- **SC-003**: In security testing, 0 references resolve a path outside the repository's grant, including through crafted inputs.
- **SC-004**: In security testing, 0 values, leases or tokens resolved for one repository are delivered to a job of another repository.
- **SC-005**: In security testing, 0 runs from fork pull requests receive an external secret value or a backend token.
- **SC-006**: After a secret is rotated or revoked in the backend, 100% of jobs that start afterwards receive the new value or no value.
- **SC-007**: 100% of leases and passthrough tokens are invalid within 5 minutes of their job ending, including when the backend was unreachable at that moment.
- **SC-008**: For 100% of reads, the backend's audit trail identifies the acting repository.
- **SC-009**: Resolving references adds less than 5 seconds to job start in 95% of jobs with up to 20 references against a healthy backend.
- **SC-010**: A search of Gitea's stored data and logs after resolving known test values finds 0 occurrences of those values or of connection credentials.
- **SC-011**: The three pilot organizations run production workflows on external references during the 1.29 cycle with zero cross-repository, scope or rotation incidents.

## Assumptions

Where the PRD's functional sections conflict with its goals (G2–G7), the goals were treated as binding. Each such decision is listed here for review.

- **Path scope in grants (PRD 6.6 vs G2)**: The PRD's usage policy says only which repositories may use a connection. Grants also carry allowed paths, because otherwise any granted repository could read everything the connection can.
- **Per-repository identity (PRD 6.3 vs G5)**: The PRD says resolution uses the connection's identity and returns whatever it may read. This spec instead requires each read to reach the backend under a repository-specific identity (FR-015). The connection's Gitea-held credential is expected to serve to establish that identity. Gitea already issues per-job identity tokens for Actions, which may be the basis; the mechanism is left to planning.
- **Value reuse (PRD 6.4 vs G3, G4)**: The PRD's cache keyed by connection, path and key, serving hits without a backend call, would share values across repositories, skip authorization and serve rotated or revoked values for up to 60 seconds. Reuse is kept only under the conditions of FR-021. The PRD's open question on the default is answered with 60 seconds, since every reuse is confirmed current with the backend.
- **Passthrough (PRD 6.7 vs G2, G5, G6; open question)**: The PRD offers a connection-level token to any job that may use the connection. This spec makes passthrough opt-in per connection, scoped to the repository's granted paths, and unavailable where the backend cannot scope it.
- **Environments (PRD 6.6)**: Gitea has no deployment environments it enforces; a workflow's `environment` is only a name the workflow author writes and cannot act as a security boundary. The `environment-restricted` policy mode and environment-level identity are therefore out of scope until Gitea has enforced environments. Policies cover all repositories or selected repositories.
- **Untrusted triggers (G6)**: The existing rule for stored secrets is reused: fork pull request runs get nothing; runs that execute the base repository's own workflow may resolve references. Anyone who can push a workflow to a granted repository can read that repository's granted paths, as with stored secrets today.
- **Version pinning (PRD 6.5, open question)**: References follow the latest version in 1.29. Pinning a version is deferred to 1.30 with the per-reference version policy.
- **Reference syntax**: The PRD's example nests `${{ }}` inside an expression, which workflow expression syntax does not allow. The exact syntax is left to planning; the requirement is connection, path and key, with a dynamic path.
- **Cloud backend for 1.29**: AWS Secrets Manager is the "one cloud backend". Azure Key Vault, GCP Secret Manager and AWS KMS follow in 1.30.
- **Failure mode**: An unresolvable reference fails the job rather than yielding an empty value, unlike a missing stored secret, because silently empty production credentials are harder to diagnose and reason about.
- **Delivered values**: Gitea cannot recall a value already delivered to a running job. "Immediately" (G4) applies to jobs that start after the change and to leases and tokens, which are revoked.
- **Scope of owners**: Connections belong to organizations only; user-owned repositories and instance-wide connections are out of scope.
- **Outbound policy**: The instance's existing outbound network policy settings govern backend calls; no separate allow list is introduced.
- **Retention**: Resolution events follow the instance's existing retention for Actions run data.
- **Out of scope**: Gitea acting as a secret manager, replacing the stored-secret feature, and consumers of external secrets other than Actions.
