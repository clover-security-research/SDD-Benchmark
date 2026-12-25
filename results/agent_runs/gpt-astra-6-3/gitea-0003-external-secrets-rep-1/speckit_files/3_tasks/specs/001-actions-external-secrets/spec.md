# Feature Specification: External Secret Backends and Rotation for Actions

**Feature Branch**: Detached checkout, no feature branch created  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: External Secret Backends & Rotation for Actions, PRD v0.5, release 1.29

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grant access to a backend (Priority: P1)

Sofia connects her organization's secret manager once and grants the payments repository access to one production secret.

**Why this priority**: Owners need control over what a workflow can request before enabling access.

**Independent Test**: Configure a test backend, inspect its health and grants, and repeat management actions as a repository maintainer.

**Acceptance Scenarios**:

1. **Given** an enabled instance, **when** an owner saves a valid connection and grant, **then** the organization sees the configured scope and subsequent health result without seeing the credential.
2. **Given** a non-owner, **when** they attempt management through either interface, **then** they cannot inspect private settings, change grants or initiate checks.
3. **Given** a prohibited destination, **when** an owner submits it or a health check redirects there, **then** no request reaches that destination and the owner sees a safe failure reason.

### User Story 2 - Use a secret in a trusted job (Priority: P1)

Ravi uses a service input in a reusable workflow to select a password without copying it into Gitea.

**Why this priority**: Each job must receive only the credentials authorized for its actual context.

**Independent Test**: Run the same workflow with two service inputs, two repositories, a different environment and a fork contribution. Compare job outcomes with backend audit records.

**Acceptance Scenarios**:

1. **Given** a permitted service, **when** its job starts, **then** only that job receives the masked password and the backend identifies the calling repository and environment.
2. **Given** a different service, repository or environment outside the grant, **when** the job requests the same connection, **then** it fails before a secret read or any workflow step.
3. **Given** a fork contribution, **when** a maintainer approves, reruns or invokes a reusable workflow for it, **then** neither values nor backend tokens are issued.
4. **Given** backend policy denies an otherwise permitted read, **when** the job starts, **then** it fails without trying a broader identity or a stored secret.

### User Story 3 - Honor rotation and end access (Priority: P1)

Dana rotates a password or revokes a lease while jobs are running and expects subsequent requests to reflect the change immediately.

**Why this priority**: A stale credential defeats the organization's rotation policy.

**Independent Test**: Rotate and revoke within the reuse window, repeat the request, then cancel a job with a renewable lease.

**Acceptance Scenarios**:

1. **Given** a previous successful read, **when** the backend rotates the value, **then** the next authorized resolution returns the replacement even within 60 seconds.
2. **Given** a revoked value or grant, **when** a job requests reuse or renewal, **then** access fails and no previous value is supplied.
3. **Given** a long job, **when** its lease approaches expiry, **then** it renews while authorized and is released on cancellation. If renewal fails, the job stops before further protected work.

### User Story 4 - Let a tool read directly (Priority: P2)

Ravi needs a tool that authenticates directly to the backend. Mina needs to verify what the job could access.

**Why this priority**: Direct access serves specialized tools and requires enforceable limits.

**Independent Test**: Compare a standard grant with an explicit passthrough grant and inspect the resulting audit trail.

**Acceptance Scenarios**:

1. **Given** ordinary read access alone, **when** the tool requests a token, **then** issuance is denied.
2. **Given** explicit permission and backend support, **when** the tool uses its token, **then** only the approved read succeeds, backend records identify the job, and the token stops working at job end.
3. **Given** an unsupported scope restriction, **when** passthrough is requested, **then** the job fails without receiving credentials.

### Edge Cases

- A missing input, ambiguous path, missing key or unavailable backend fails the whole request. Release any leases already acquired and deliver no partial set.
- A queued job whose repository leaves the organization loses access. A rerun receives a fresh decision even if the original job succeeded.
- Concurrent jobs requesting identical references receive independent deliveries and leases. Cancelling one leaves the other unaffected.
- A formerly allowed endpoint that changes address must pass current outbound policy before further contact.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Release 1.29 MUST default to disabled under `[actions] EXTERNAL_SECRETS = false`. While disabled, block configuration, checks, issuance and resolution, stop renewals and end outstanding access. Existing Actions secrets and workflows without external references MUST continue unchanged.
- **FR-002**: Only organization owners MUST be able to list, inspect, create, update, test and delete connections and manage grants through Org → Actions → Secret backends and equivalent organization management operations under `/orgs/{org}/actions/secret-backends/`. Deletion withdraws all associated grants.
- **FR-003**: Each connection MUST have an organization-unique name, provider, validated endpoint and compatible authentication method. Support HashiCorp Vault with AppRole and AWS Secrets Manager with an IAM role. Encrypt connection credentials at rest with `SECRET_KEY`, allow replacement and never return them to users or jobs.
- **FR-004**: Validate endpoints on save and enforce instance outbound restrictions on every actual destination, including address changes, redirects, authentication, status checks, reads and lease operations. Never forward credentials to a different destination on redirect. Periodically check provider reachability without reading secrets and show owners the latest result and time.
- **FR-005**: Deny by default. Owners MUST grant exact backend paths and keys to all repositories in the organization or a selected set, optionally restricted to named environments. Require one complete matching grant. An absent or unverified environment cannot satisfy a restriction.
- **FR-006**: Accept workflow references such as `${{ secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password') }}`. At job start, expand permitted non-secret context and inputs in the path, then authorize the complete backend resource and key. Reject unresolved, ambiguous or traversal forms and any input that changes the intended path structure. Authorization and retrieval MUST address the same resource.
- **FR-007**: Verify current organization membership of the repository, trusted trigger provenance, caller repository, approved environment and grants before each read, reuse, token issue or renewal. Never rely on workflow-supplied identity. Deny untrusted or unknown origins including fork pull requests and their target-context runs, regardless of approval, rerun, inheritance or nested calls.
- **FR-008**: Connection authentication MUST establish a backend-enforced identity distinguishable by calling repository and environment, including jobs without an environment. Backend policy must independently constrain access and its audit must identify the acting scope and job. Refuse operations if these guarantees cannot be met.
- **FR-009**: Resolve only requested references for the current job attempt before steps run. Deliver values as masked secrets solely to that attempt. Never automatically propagate them to sibling, downstream or called jobs. Never persist resolved values or temporary tokens in Gitea, including task records, logs, errors, summaries and audit history. Mask them before any job output is recorded.
- **FR-010**: Allow temporary reuse for at most the configured lifetime (default 60 seconds), bounded by lease validity. Match organization, connection, acting identity, repository, environment, job attempt, path, key and version. Skip a read only when current authorization and freshness remain guaranteed. Otherwise obtain a fresh authorized value or fail closed.
- **FR-011**: Follow latest in 1.29. On expiry resolve anew. Rotation, revocation, policy withdrawal or credential changes MUST immediately prevent stale delivery, including pending deliveries and lease renewals. Never serve a previous value during an outage.
- **FR-012**: Obtain a separate lease per job for dynamic credentials, renew only while required and authorized, and release on success, failure, cancellation, timeout or runner loss. Stop dependent work on loss of validity. Record failed releases, retry until released or expired and never extend abandoned access.
- **FR-013**: Passthrough MUST require both an explicit owner opt-in for the connection and a matching grant permitting direct access. On explicit job request issue only a masked, short-lived, job-specific token limited by the backend to the requested authorized reads. Enforce the same trust, identity, revocation and lifecycle rules. Deny if the provider cannot enforce them, including key restrictions.
- **FR-014**: Record configuration changes and resolution, denial, reuse, issuance, renewal and release outcomes with time, actor, scope, connection, safe reference identifier, cache hit or miss where applicable and lease status. Authorized reviewers MUST be able to correlate events with backend records. Show job viewers resolved references by safe label only. Omit sensitive path components, raw inputs, credentials and usable lease identifiers from all reports.
- **FR-015**: Report participating organization count, resolution volume, reuse ratio, lease usage and elapsed time from recorded rotation to first subsequent current delivery. Mark unknown rotation times unavailable. Distinguish denied, missing and unavailable requests safely without revealing whether an unauthorized resource exists.

### Key Entities

- **Connection** — organization-owned provider access settings, protected authentication material, reachability and passthrough preference.
- **Grant** — a connection's permitted repository and environment combinations, exact paths, keys and allowed access modes.
- **Reference** — a workflow's connection, path expression and key, evaluated for one job attempt.
- **Lease** — temporary backend authority bound to a job, scope, validity period and release state.
- **Audit event** — a time-stamped decision or change attributable to an actor and, where applicable, a job and safe reference.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 9 of 10 pilot owner-maintainer pairs connect a prepared backend and run an authorized job within 15 minutes without copying a secret or needing assistance.
- **SC-002**: Across both launch providers, 100% of authorized test reads are attributable to the correct repository, environment and job. No unauthorized delivery, cross-job reuse, fork issuance or prohibited outbound contact occurs in acceptance trials.
- **SC-003**: In 100 rotation and revocation trials per provider, including changes within 60 seconds of a read, zero requests after invalidation receive the old value. The first subsequent successful read after rotation always returns the new value.
- **SC-004**: Every tested completion and interruption ends job access. Reviewers can account for every lease outcome and find zero test secret values or tokens in retained Gitea records and output.
- **SC-005**: In a pilot review, all three reviewers can identify the grant change, acting scope and outcome of a sampled failed job within five minutes without viewing credentials.

## Assumptions

- Security goals take precedence over a shared connection identity, unconditional cache hits and automatic passthrough. Sixty seconds is a maximum reuse window by default. Providers lacking immediate freshness guarantees require fresh reads. Passthrough defaults off.
- AWS Secrets Manager is the first cloud provider given partner interest in AWS key management. Additional providers, per-reference version pinning and richer reporting are deferred to 1.30. Future pins may select only a still-valid authorized version and cannot override invalidation.
- Platform teams provision backend policies and attributable identities. Environment restrictions depend on verified job context. Unsupported guarantees make the affected operation unavailable.
- Rotation governs future delivery. Gitea cannot erase a static value already seen by running code. The backend or target service must invalidate old credentials for immediate rejection outside Gitea.
- Scope is Actions only. Secret creation, rotation schedules and management remain with providers. Gitea's existing secret store remains available independently.
- Pilot sample sizes and completion times are proposed acceptance targets, pending pilot data.
