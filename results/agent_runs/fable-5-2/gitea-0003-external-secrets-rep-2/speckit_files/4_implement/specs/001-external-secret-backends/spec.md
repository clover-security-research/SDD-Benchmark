# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: `001-external-secret-backends`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: External Secret Backends & Rotation for Actions (Draft v0.5). An org connects a secret backend once, workflows reference secrets by path, and Gitea resolves them at job time with short-lived leases and honors rotation, so the source of truth stays in the backend and secrets are not duplicated into Gitea."

## Overview

Organizations keep their secrets in a dedicated secret manager with its own policy, rotation and audit. Today they must copy those secrets into Gitea's secret store to use them in Actions, which duplicates them, breaks rotation and widens the blast radius.

This feature lets an organization owner connect an external secret backend once and decide which repositories and environments may read which paths in it. Workflows then reference secrets by connection, path and key. Gitea reads the value from the backend when the job starts, hands it to that job only as a masked secret, and never stores it.

The PRD states seven goals (G1 to G7). Several of its functional sections, read literally, would not meet them. Where they conflict, this specification follows the goals and records the difference under [Assumptions](#assumptions).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backend and grant access to it (Priority: P1)

Sofia, an organization owner, opens **Organization → Actions → Secret backends** and creates a connection: she picks the backend type, enters its address and the credential Gitea should use, and gives the connection a name. She then sets the connection's usage policy: which repositories (all, or a selected list) and optionally which environments may use it, and which backend paths each of them may read. The page shows whether the backend is reachable.

**Why this priority**: Nothing else works without a connection, and the usage policy is the control that keeps one repository from reading another's secrets.

**Independent Test**: Create a connection against a test backend, set a policy, and confirm it is saved, shows as reachable, never displays its credential again, and cannot be seen or changed by a non-owner.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and Sofia owns the organization, **When** she saves a connection with a valid address and credential, **Then** the connection is listed with its name, type, address and reachability, and its credential is never shown again.
2. **Given** an address the instance's outbound network policy does not allow, **When** Sofia saves the connection, **Then** it is rejected with a message that names the policy and reveals nothing about what is at that address.
3. **Given** an organization member who is not an owner, **When** they try to view, create, change or delete a connection or its policy in the web interface or the API, **Then** they are refused.
4. **Given** an existing connection, **When** Sofia grants repository `payments-api` the path prefix `secret/data/payments/`, **Then** only that repository may read under that prefix through this connection.
5. **Given** the feature is turned off for the instance, **When** anyone opens the Secret backends page or calls its API, **Then** it is unavailable.

---

### User Story 2 - Use an external secret in a workflow (Priority: P1)

Ravi, a repository maintainer, replaces a stored secret in his workflow with a reference to the connection Sofia set up, naming a path and a key. When the job starts it receives the current value from the backend as a masked secret. One reusable workflow can serve several services by building the path from a workflow input.

**Why this priority**: This is the feature's core value: secrets used in CI without being copied into Gitea.

**Independent Test**: With a connection and grant in place, run a workflow that references a secret and confirm the job receives the backend's current value, the value is masked in the log, and it is not stored anywhere in Gitea.

**Acceptance Scenarios**:

1. **Given** `payments-api` is granted `secret/data/payments/`, **When** a job references connection `vault-prod`, path `secret/data/payments/db`, key `password`, **Then** the job receives the backend's current value and the log shows it masked.
2. **Given** a reusable workflow whose reference builds its path from an input, **When** it runs with input `billing` in a repository granted `secret/data/billing/`, **Then** it resolves the secret under `secret/data/billing/`.
3. **Given** a job that has finished, **When** an administrator inspects Gitea's stored secrets, logs, job records and audit records, **Then** the resolved value appears in none of them.
4. **Given** a reference whose connection, path or key does not exist, **When** the job starts, **Then** the job fails before any step runs with a message naming the reference and no secret content.
5. **Given** a job in a workflow with several jobs, **When** it starts, **Then** it receives only the secrets its own references name.

---

### User Story 3 - Ungranted and untrusted jobs get nothing (Priority: P1)

Mina, a security reviewer, verifies the boundaries. A repository that was not granted a path cannot read it, however the path is written. A reference cannot be steered to another path through inputs. Eli, an external contributor, opens a pull request from a fork that adds a reference to a production secret; his job receives neither the secret nor any backend credential.

**Why this priority**: The feature moves production secrets within reach of CI. Without these boundaries it is less safe than the stored secrets it replaces, so it cannot ship without them.

**Independent Test**: Attempt each crossing (ungranted repository, ungranted path, manipulated input, fork pull request, another organization's connection) and confirm every one is refused and recorded, with no call to the backend that returns secret material.

**Acceptance Scenarios**:

1. **Given** `web-frontend` is not in the policy of `vault-prod`, **When** its job references that connection, **Then** the job fails before any step runs and the refusal is recorded.
2. **Given** `payments-api` is granted only `secret/data/payments/`, **When** its job references `secret/data/billing/db`, **Then** the reference is refused, and the message is the same whether or not that path exists.
3. **Given** a reference whose path is built from an input, **When** the input is `payments/../billing`, or contains an encoded separator or a wildcard, **Then** the reference is refused.
4. **Given** Eli's fork pull request changes a workflow to reference `vault-prod`, **When** the job runs, including after a maintainer approves the run, **Then** the reference yields an empty value, no backend call is made for the job, no passthrough credential is issued, and the job summary says external secrets were withheld.
5. **Given** two organizations each with a connection named `vault-prod`, **When** a job in one organization references that name, **Then** only its own organization's connection is considered.
6. **Given** two jobs from different repositories that reference the same connection, path and key, **When** only one repository is granted it, **Then** the other is refused even if it runs seconds after the first.

---

### User Story 4 - Rotation, revocation and leases are honored (Priority: P2)

Dana, who owns the backend, rotates a secret and revokes another. The next job that resolves the rotated secret gets the new value, and no job is served the revoked one. For backends that issue leased credentials, each job gets its own lease, kept alive only while the job runs and released when it ends.

**Why this priority**: Honoring rotation is the reason to use a backend at all, but it builds on the resolution flow of Stories 1 to 3.

**Independent Test**: Resolve a secret, rotate it in the backend, resolve again and confirm the new value. Revoke a secret and confirm the next job is refused. Run a job with a leased credential and confirm the lease is gone from the backend after the job ends.

**Acceptance Scenarios**:

1. **Given** a job resolved a secret, **When** Dana rotates it and another job resolves the same reference immediately afterwards, **Then** the second job receives the new value.
2. **Given** Dana revoked a secret or the access to it, **When** a job resolves the reference, **Then** the job fails and no earlier value is served.
3. **Given** a backend that issues leased credentials, **When** a job resolves one, **Then** the job gets a lease of its own that stays valid while the job runs.
4. **Given** a job holding a lease, **When** the job succeeds, fails, is cancelled or times out, **Then** Gitea releases the lease promptly.
5. **Given** a reference pinned to a version, **When** the secret is rotated, **Then** the job still receives the pinned version; an unpinned reference receives the latest.
6. **Given** Sofia removes a repository from a policy or deletes a connection, **When** that repository's next job starts, **Then** its references are refused, and leases Gitea still holds for affected running jobs are released.

---

### User Story 5 - Passthrough for tools that talk to the backend (Priority: P3)

Some tools authenticate to the backend themselves. Where Sofia has enabled passthrough on a connection, Ravi's job can ask for a short-lived backend credential instead of a resolved value. The credential can read only what the job's repository and environment are granted and stops working when the job ends.

**Why this priority**: Useful for a minority of tools, and the riskiest capability, so it comes last and stays off unless an owner turns it on.

**Independent Test**: Enable passthrough on a connection, request it from a granted job, and confirm the credential reads a granted path, is refused on an ungranted path, and is refused after the job ends.

**Acceptance Scenarios**:

1. **Given** passthrough is off for a connection (the default), **When** a job requests it, **Then** the job fails before any step runs.
2. **Given** passthrough is on and the job's repository is granted `secret/data/payments/`, **When** the job requests passthrough, **Then** it receives a masked credential that reads under that prefix and nothing else.
3. **Given** a job that received a passthrough credential, **When** the job ends, **Then** the credential no longer works.
4. **Given** a job triggered by a fork pull request, **When** it requests passthrough, **Then** nothing is issued.

---

### User Story 6 - See what was resolved (Priority: P3)

Sofia and Mina can review which jobs resolved or were refused which references, and every change to connections and policies. Ravi sees in a job's summary which references that job resolved.

**Why this priority**: Needed for the security review and for troubleshooting, but the feature works without it.

**Independent Test**: Run granted and refused jobs, change a policy, and confirm each event appears in the record with the expected details and no secret material.

**Acceptance Scenarios**:

1. **Given** a job resolved two references, **When** Ravi opens its summary, **Then** he sees both references by connection, path and key, with their outcome and no values.
2. **Given** a refused reference, **When** Sofia reviews the organization's records, **Then** she finds the repository, job, connection, path and reason.
3. **Given** Sofia changes a connection or its policy, **When** she reviews the records, **Then** the change, its author and its time are listed, without the credential.

---

### Edge Cases

- **Backend unreachable or slow at job start**: the job waits a bounded time, then fails with a clear message. No earlier value is substituted.
- **Connection reported unhealthy**: resolution is still attempted; the health status is informational.
- **Backend address later resolves to a disallowed network location, or the backend redirects to one**: the call is refused, as it would be at save time.
- **Lease cannot be renewed or is revoked while the job runs**: Gitea stops renewing, records it and shows it on the job. Gitea cannot take a value back from a running job; the backend's revocation is what makes it useless.
- **Gitea restarts or a job is abandoned while it holds a lease**: the lease is released when the job is cleaned up, and its limited lifetime bounds the exposure in any case.
- **Job is re-run**: every reference is resolved again, under the policy in force at that moment.
- **Repository is renamed, transferred or deleted**: grants follow the repository itself, not its name. A repository that leaves the organization loses access; a new repository that takes over an old name gains none.
- **Reusable workflow from another repository contains a reference**: it is authorized as the repository whose run it is, and only where that caller's stored secrets would also be passed to it.
- **Secret value spans several lines**: every line is masked.
- **A stored secret and an external reference are used in the same job**: both work; stored secrets behave exactly as today.
- **Feature turned off while workflows reference external secrets**: those jobs fail before any step runs, with a message saying the feature is disabled.

## Requirements *(mandatory)*

### Functional Requirements

**Availability**

- **FR-001**: The feature MUST be off by default and turned on per instance by an administrator. While off, the management pages and API are unavailable and no reference is resolved.
- **FR-002**: Gitea's own secret store MUST keep working unchanged, with or without the feature.

**Connections**

- **FR-003**: Organization owners MUST be able to create, view, edit and delete connections for their organization, in the web interface and through the API. A connection has a name unique within the organization, a backend type, an address and a credential.
- **FR-004**: Release 1.29 MUST support HashiCorp Vault and one cloud backend. Other listed backend types follow in 1.30.
- **FR-005**: A connection's credential MUST be stored encrypted and MUST never be shown or returned after it is saved. Changing a connection's address MUST require entering the credential again.
- **FR-006**: A connection MUST authenticate only with a credential supplied for that connection. Gitea MUST NOT lend the instance's own cloud or host identity to any organization's connection.
- **FR-007**: Only owners of the organization MUST be able to see or manage its connections and policies. This applies equally to the web interface and the API.
- **FR-008**: Gitea MUST periodically check each connection's reachability and show owners the latest status and when it was checked. The status MUST NOT include content returned by the backend.

**Outbound safety (G7)**

- **FR-009**: Every call to a backend (saving, health checks, resolution, lease handling, passthrough) MUST respect the instance's outbound network policy, evaluated on the location actually contacted at the time of each call, including after redirects.
- **FR-010**: Backend connections MUST use an encrypted transport with certificate verification. Addresses that do not are rejected.
- **FR-011**: Error messages shown to users or written to job logs MUST NOT include raw backend responses.

**Usage policy (G2, G3)**

- **FR-012**: Each connection MUST have a usage policy made of grants. A grant names who may use the connection (all repositories of the organization, selected repositories, or selected repositories limited to named environments) and which backend path prefixes they may read.
- **FR-013**: A grant without a path prefix MUST give no access. There is no implicit grant to a whole backend.
- **FR-014**: A new connection MUST start with an empty policy, so nothing can use it until an owner grants access.
- **FR-015**: A connection MUST be usable only by repositories owned by the organization that owns it.
- **FR-016**: Grants MUST be bound to the repository itself, so they do not survive a transfer out of the organization and are not inherited by another repository reusing a name.
- **FR-017**: Policy changes MUST apply to every resolution that starts after the change.

**References**

- **FR-018**: A workflow MUST be able to reference an external secret by connection name, path and key, wherever a stored secret can be used today.
- **FR-019**: The connection name and key MUST be written literally. The path MAY include workflow inputs and context values.
- **FR-020**: Authorization MUST be decided on the final path, after all inputs and context values are filled in. Filled-in values are treated as plain text; a final path that contains parent or current-directory segments, empty segments, encoded separators or wildcards MUST be refused.
- **FR-021**: A reference MAY pin a version on backends that keep versions. Without a pin it follows the latest version.

**Resolution and injection (G1, G2, G3, G5)**

- **FR-022**: Gitea MUST resolve a job's references when the job starts, and only the references that job uses.
- **FR-023**: Before contacting the backend for a reference, Gitea MUST confirm that a grant covers the job's repository, its environment where the grant names one, and the final path. Otherwise the reference is refused without a backend read.
- **FR-024**: The refusal message for an ungranted path MUST be the same whether or not the path exists in the backend.
- **FR-025**: Each backend read MUST be made in a way that lets the backend tell which repository, and which environment where one applies, is acting, so that the backend's own policy can allow or refuse the read and its audit log can name the repository. Reads from different repositories MUST NOT be indistinguishable to the backend.
- **FR-026**: Gitea's grants and the backend's own policy MUST both allow a read. Neither replaces the other.
- **FR-027**: Resolved values MUST be delivered only to the job that referenced them and masked in its logs, including multi-line values.
- **FR-028**: Resolved values MUST NOT be written to Gitea's secret store, database, logs, job records or audit records.
- **FR-029**: A reference that cannot be resolved (unknown connection, refused, missing path or key, backend unreachable, feature off) MUST fail the job before any step runs, with a message that names the reference and the reason category. Untrusted triggers are the exception described in FR-031.
- **FR-030**: Resolution MUST wait only a bounded time for the backend before failing the job.

**Untrusted triggers (G6)**

- **FR-031**: Jobs triggered by a pull request from a fork MUST NOT resolve external references or receive passthrough credentials, for every pull request event type and whether or not the run was approved. Their references yield an empty value, as stored secrets do today, and the job summary says external secrets were withheld.
- **FR-032**: A connection's own credential MUST never be delivered to any job.
- **FR-033**: A reference inside a called reusable workflow MUST be authorized as the repository whose run it is, and MUST be honored only where that caller's stored secrets would also reach the called workflow.

**Freshness, rotation and revocation (G4)**

- **FR-034**: Gitea MUST NOT serve a value that the backend has rotated away from or revoked. A previously read value MAY be reused only after the backend confirms, for the acting repository, that it is still current and still permitted.
- **FR-035**: Reusing a previously read value MUST never skip the grant check of FR-023, and MUST never give one repository or environment a value read on behalf of another.
- **FR-036**: Leased or dynamic credentials MUST never be reused across jobs. Each job gets its own.
- **FR-037**: To limit backend load, Gitea MAY reuse its authenticated session with a backend across resolutions, provided FR-025 still holds.
- **FR-038**: For leased credentials, Gitea MUST keep the lease valid while the job runs and release it when the job ends for any reason, including cancellation, timeout and cleanup of abandoned jobs.
- **FR-039**: If a lease cannot be renewed or was revoked, Gitea MUST stop renewing it, record that and show it on the job. It MUST NOT obtain a replacement behind the job's back.
- **FR-040**: When a connection is deleted or a repository loses its grant, Gitea MUST release leases it still holds under that connection or grant.

**Passthrough**

- **FR-041**: Passthrough MUST be off for a new connection and enabled per connection by an owner.
- **FR-042**: A passthrough credential MUST be able to read no more than the paths granted to the job's repository and environment, MUST be short-lived, and MUST be revoked when the job ends.
- **FR-043**: Where a backend cannot issue a credential limited in that way, passthrough MUST be unavailable for that connection.
- **FR-044**: Passthrough credentials MUST be masked in logs and MUST NOT be stored by Gitea.

**Observability and audit**

- **FR-045**: Gitea MUST record every resolution attempt with organization, repository, job, connection, path, key, version where pinned, outcome (resolved, refused with reason, failed), whether a value was reused, and lease use. Records MUST contain no secret values, credentials or lease tokens.
- **FR-046**: Gitea MUST record every creation, change and deletion of connections and policies, with the author and time and without the credential.
- **FR-047**: Organization owners MUST be able to review these records for their organization.
- **FR-048**: A job's summary MUST list the references the job resolved or was refused, by connection, path and key, visible to whoever may view the job's logs, and never with values.
- **FR-049**: Instance administrators MUST be able to see counts of organizations using backends, references resolved, values reused and leases issued.

### Key Entities

- **Connection**: An organization's link to one secret backend. Has a name unique in the organization, a type, an address, a protected credential, a passthrough setting, and a recorded health status. Owned by exactly one organization.
- **Usage policy / Grant**: Belongs to a connection. Each grant says who (all repositories, selected repositories, or selected repositories limited to named environments) may read which path prefixes.
- **Reference**: Written in a workflow. Names a connection, a path that may include inputs and context, a key, and optionally a version. Not stored as data by Gitea beyond the workflow itself.
- **Resolution**: One attempt to turn a reference into a value for one job. Produces a value held only for delivery to that job, and a record of the attempt.
- **Lease**: A time-limited credential issued by a backend for one job. Tied to that job's lifetime.
- **Passthrough credential**: A short-lived, narrowed backend credential handed to one job on a connection where passthrough is enabled.
- **Resolution record**: The durable trace of a resolution attempt or configuration change. Never contains secret material.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can connect a backend and grant a repository access in under 5 minutes without consulting an administrator.
- **SC-002**: A maintainer can switch a workflow from a stored secret to an external one by changing one line, and the job passes on the first run when the grant exists.
- **SC-003**: In security review, 100% of attempts to read an ungranted path, use an ungranted connection, use another organization's connection, or obtain secrets from a fork pull request are refused and recorded.
- **SC-004**: After a secret is rotated or revoked in the backend, zero later resolutions return the old value.
- **SC-005**: For every resolved reference, the backend's own audit log identifies the acting repository.
- **SC-006**: Every lease issued for a job is released within 1 minute of the job ending.
- **SC-007**: After any job, a search of Gitea's stored data and logs finds no resolved value and no backend credential.
- **SC-008**: Resolving references adds less than 5 seconds to job start for a job with up to 10 references against a healthy backend.
- **SC-009**: At least the three pilot organizations run production workflows on external secrets during the 1.29 cycle with zero cross-repository, scope or rotation incidents.
- **SC-010**: No backend call is made to a location the instance's outbound network policy disallows.

## Assumptions

### Decisions where the PRD's functional sections conflict with its goals

Nobody was available to answer questions, so these were decided here in favor of the stated goals. Each should be confirmed by Product and by the scheduled security review.

- **Reads carry the acting repository's identity (PRD 6.3 vs G5, G2)**: PRD 6.3 says resolution uses the connection's identity and returns whatever that identity may read. That makes every repository look the same to the backend, which G5 rules out, and makes the connection's full reach available to any permitted repository, which G2 rules out. This specification requires per-repository attribution (FR-025) and path-scoped grants (FR-012, FR-013, FR-023). The connection's credential remains what Gitea holds, as PRD 6.1 describes; how it is used to produce attributable reads on each backend is left to planning. Gitea already issues per-job workload identity tokens for Actions, and GitHub and GitLab both integrate with Vault this way, so that is the expected basis. A backend or auth method that cannot meet FR-025 is not offered in 1.29.
- **Grants name paths (PRD 6.6 vs G2)**: PRD 6.6 describes the policy only as which repositories and environments may use a connection. G2 requires access "identified by path", so grants include path prefixes and a grant without one gives nothing.
- **No time-based value cache (PRD 6.4 vs G3, G4)**: PRD 6.4 proposes caching values for 60 seconds keyed by connection, path and key, with a hit skipping the backend call. That would serve a rotated or revoked secret for up to a minute, contrary to G4 and to the pilot requirement that revocation take effect immediately, and would let a value read for one repository be served to another without the backend seeing the second read. Values may be reused only after the backend confirms they are current for the acting repository (FR-034, FR-035); backend load is reduced by reusing the authenticated session instead (FR-037). This also resolves the PRD's open question on the cache TTL default. The PRD metric "cache hit ratio" becomes the count of reused values in FR-049.
- **Passthrough is opt-in and narrowed (PRD 6.7 vs G2, G5, G6)**: PRD 6.7 gives any permitted job a token "for the connection". A token with the connection's reach would bypass every path grant. Passthrough is therefore off by default per connection, which answers the PRD's open question, and its credential is limited to the job's grants (FR-041 to FR-043).
- **Fork pull requests get no external secrets under any event type (G6)**: Stored secrets are withheld from fork pull requests today but are available to the event type that runs in the base repository's context. Because external references can reach production backends and may build paths from pull request data, 1.29 withholds them for every fork pull request event, approved or not (FR-031). Relaxing this can be considered later.
- **Dynamic paths are authorized after substitution (PRD 6.2 vs G2)**: Paths built from inputs can be steered by whoever supplies the input. The final path is what is checked, and traversal-style content is refused (FR-020).

### Other assumptions

- **Environments**: Gitea Actions does not have managed deployment environments with protection rules today; a job only declares an environment name in its workflow. An environment-limited grant therefore matches on the repository plus the environment name the job declares. This narrows access but is not a barrier against someone who can change workflows in that repository. The repository remains the trust boundary.
- **Reference syntax**: The PRD's example nests one expression inside another, which the workflow language does not allow. The capability (connection, path with inputs and context, key, optional version) is required; the exact notation is settled in planning.
- **Cloud backend for 1.29**: AWS Secrets Manager is assumed as the "one cloud backend", based on pilot interest. Product may substitute another without changing this specification.
- **Version pinning**: 1.29 supports following the latest version or pinning one explicit version per reference. Richer version policies are deferred to 1.30, as the PRD's rollout plan states.
- **Failure behavior**: Unresolvable references fail the job rather than yielding an empty value, so a misconfiguration cannot silently run a job without its secrets. Fork pull requests keep the empty-value behavior of stored secrets so that contributor CI keeps running.
- **Scope of connections**: Connections exist only at organization level, as in the PRD. Repositories owned by individual users keep using stored secrets.
- **Running jobs**: Gitea cannot withdraw a value from a job that already received it. Revocation during a job is effective through the backend and through leases, not through Gitea.
- **Runners**: A resolved value is sent to the runner executing the job, under the same trust in runners that stored secrets rely on today.
- **Health checks**: Run at an administrator-defined interval with a sensible default, and do not block resolution.
- **Record retention**: Resolution and configuration records follow the instance's existing audit retention.
- **Non-goals**: As in the PRD, Gitea does not become a secret manager, its own secret store is not replaced, and nothing outside Actions consumes external secrets.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no project principles were applied from it. The repository's `AGENTS.md` guidance applies to later steps.
