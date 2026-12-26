# Feature Specification: External secret backends and rotation for Actions

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: External Secret Backends & Rotation for Actions, PRD v0.5. Target release 1.29, feature freeze 5 February 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backend and grant access (Priority: P1)

Sofia, an organization owner, wants the payments repository to use its deployment password in production. Dana, who operates the backend, wants its own policy to control that read.

**Why this priority**: Both owners must be able to limit what a workflow receives before a maintainer can safely use the connection.

**Independent Test**: Configure a connection for two repositories with different grants and compare their permissions in Gitea and at the backend.

**Acceptance Scenarios**:

1. **Given** an enabled instance, **when** Sofia saves an allowed endpoint and authentication method, **then** she can grant access and later see the time and result of its periodic reachability check.
2. **Given** a repository maintainer, **when** they try to change a grant through organization settings or the management API, **then** access is denied and the original grant still applies.
3. **Given** a permitted connection, **when** the backend independently denies the production read for one repository, **then** that job receives nothing and Dana can identify its repository and environment in backend audit records.

### User Story 2 - Use a secret in a reusable workflow (Priority: P1)

Ravi names a service in a workflow input. His trusted deployment job receives only the password for that service, without anyone copying its value into Gitea.

**Why this priority**: Job-time delivery with a bounded grant is the primary workflow.

**Independent Test**: Run the same workflow for a granted service, an ungranted sibling service and a fork pull request.

**Acceptance Scenarios**:

1. **Given** a trusted job with an approved environment and matching grant, **when** its service input selects a granted path, **then** the job receives the requested field and its value is masked in job logs.
2. **Given** the same workflow, **when** an input selects an ungranted path or key, **then** the job fails before steps run and the ungranted secret is never read.
3. **Given** Eli's fork pull request, **when** its workflow requests a value or a backend token, even on a rerun, **then** neither is issued and the request causes no secret read.

### User Story 3 - Honor rotation and end access (Priority: P1)

Dana rotates a secret or withdraws access while jobs are queued or running. Mina checks which job used each reference and when access ended.

**Why this priority**: A short cache lifetime alone would still allow delivery of a revoked credential.

**Independent Test**: Rotate and revoke between two resolutions inside the reuse window, then cancel a job with an active lease.

**Acceptance Scenarios**:

1. **Given** a previously resolved reference, **when** the backend changes the current version, **then** the first subsequent resolution returns the current version or fails if freshness cannot be established.
2. **Given** a valid lease, **when** the job outlasts its initial term, **then** renewal may continue only while the job and grant remain valid. Revocation prevents further delivery or renewal.
3. **Given** two concurrent jobs using the same reference, **when** one is canceled, **then** its lease is released, the other job retains only its independently authorized access, and Mina can distinguish both jobs in the records.

### User Story 4 - Let a tool authenticate directly (Priority: P2)

Ravi runs a deployment tool that must contact the backend itself.

**Why this priority**: Direct access serves tools that cannot accept an injected value.

**Independent Test**: Request a token before and after Sofia enables passthrough and exercise its grant at the backend.

**Acceptance Scenarios**:

1. **Given** a trusted job allowed to resolve a secret, **when** passthrough is disabled, **then** the job cannot obtain a backend token.
2. **Given** explicit passthrough permission, **when** the tool requests a token, **then** it can read its granted secret, the backend denies other paths and fields, and the token loses access when the job ends.

### Edge Cases

- A missing input, ambiguous path, missing key or unreachable backend fails the requesting job before any steps receive partial results. Errors identify the failed reference without revealing values.
- A job without an environment cannot satisfy an environment-specific grant. A reusable workflow uses the calling job's authority. A retry is a new job attempt.
- If a permitted endpoint redirects or its address changes, each actual destination must still pass instance network policy before contact, including during health checks.
- A lost runner cannot keep a lease alive indefinitely. When the backend is unreachable during cleanup, renewal stops and the outstanding lease expires at its bounded term.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Ship 1.29 disabled by default under `[actions] EXTERNAL_SECRETS = false`. When disabled, reject external access and suspend backend calls. Existing Actions stored secrets continue to work.
- **FR-002**: Only organization owners may create, inspect configuration, update or remove named connections and usage policies through **Org → Actions → Secret backends** and the organization management surface under `/orgs/{org}/actions/secret-backends/…`. Connections belong to one organization.
- **FR-003**: Support HashiCorp Vault with AppRole and AWS Secrets Manager with IAM role authentication in 1.29. Accept a provider, endpoint and authentication settings. Encrypt any stored authentication material with the instance’s `SECRET_KEY`. Never return it in configuration, health results, runner payloads or audit records.
- **FR-004**: Reject invalid or policy-forbidden endpoints on save. Apply the instance outbound policy at connection time to every Gitea backend operation, including authentication, health probes, reads, token issuance, renewal and release. Periodically record and display reachability and check time independently of authorization to read secrets.
- **FR-005**: Owners grant exact backend paths and keys to all organization repositories or selected repositories, optionally restricted to specified environments. Default to no grants. Authorize the final, unambiguous backend resource after input expansion and before reading. Require a match for every restricted dimension and enforce applicable environment approvals.
- **FR-006**: Accept connection, path and key references in job environment declarations, including path components derived from workflow context or inputs. For example, `DB_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password') }}` selects the password field for the named service. Inputs cannot change the endpoint, acting identity or grant.
- **FR-007**: Determine trust, job attempt, organization, repository and environment from Gitea's run context. Deny external access to fork PRs and other jobs executing untrusted contributor code, including through reusable workflows or privileged base-repository triggers, before secret reads or job credential issuance.
- **FR-008**: Use connection authentication to establish backend access scoped to the acting workload. The backend must independently authorize and attribute reads to the actual repository and environment. A shared principal with only a Gitea-side audit label is insufficient. Reject configurations or access modes that cannot preserve these boundaries.
- **FR-009**: Resolve explicitly requested references at job start, before steps execute. Mask values and job tokens before any job logging, deliver them only to the requesting attempt, and never persist them in Gitea, including queued job data, logs and diagnostics.
- **FR-010**: Permit transient reuse only within the same job attempt, effective authority, connection, path, key and version. The configurable reuse window defaults to 60 seconds. Each delivery requires current authorization and evidence of current backend validity. Where that evidence is unavailable, read afresh or fail closed. Expiry of the window or lease requires fresh resolution.
- **FR-011**: Follow the latest valid version in 1.29. Once a rotation or revocation is effective at the backend, no subsequent resolution, cache hit or renewal may serve the invalidated value. Withdrawal of a Gitea grant also prevents subsequent access, including direct access with outstanding job tokens.
- **FR-012**: Request job-specific leases for dynamic credentials. Renew only during an authorized, active job. Release on success, failure, timeout or cancellation. If renewal cannot maintain validity, stop the dependent job by lease expiry. Discard transient values at job end.
- **FR-013**: Require explicit owner opt-in per connection and an explicit trusted-job request for passthrough. Issue only short-lived job credentials with backend-enforced read scope bounded by the requested and granted paths and keys. Deny issuance if scope, identity, revocation or job-lifetime limits cannot be enforced. Never pass the connection credential to a tool.
- **FR-014**: Record configuration and policy changes with actor, time and outcome. For resolutions and passthrough, record job attempt, repository, environment, connection, reference, outcome, cache disposition and lease lifecycle where applicable. Show authorized job viewers which references were resolved. Restrict sensitive path metadata to authorized viewers and omit credential values and usable lease handles everywhere.
- **FR-015**: Report adopting organizations, resolution volume, cache hit ratio, leased credential usage and elapsed time from effective rotation to the first subsequent current resolution. Operators must be able to distinguish an idle period with no requests from delivery of a stale value.

### Key Entities

- **Connection** — Organization-owned name, provider, endpoint, protected authentication settings, health and passthrough setting.
- **Grant** — An owner's permission linking a repository selection and optional environment restriction to named paths and keys.
- **Reference** — The workflow's connection, path expression and field, interpreted for one job attempt.
- **Job lease** — A time-limited backend authorization or dynamic credential belonging to one attempt, with renewal, release and expiry.
- **Audit event** — A configuration change or access decision with attribution, timing and outcome that a reviewer can correlate with the backend record.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the pilot, an owner and maintainer complete a trusted deployment on each launch provider without manually copying any secret value into Gitea. They can repeat it after rotation without editing the workflow.
- **SC-002**: Across the acceptance cases for wrong path, field, repository, environment, fork and job attempt, zero unauthorized values or usable backend tokens are delivered. No test secret appears in retained Gitea data or visible logs.
- **SC-003**: Of resolutions requested after a confirmed rotation or revocation, zero deliver the invalidated value, including requests within 60 seconds and during an existing lease.
- **SC-004**: For every sampled backend read, the reviewer can identify the acting repository and environment from backend records and correlate the activity with a Gitea job. Every tested connection or policy change identifies its actor.
- **SC-005**: For completed, canceled and timed-out jobs with a reachable backend, zero job leases remain usable after cleanup. During a backend outage, zero such leases are renewed.

## Assumptions

- AWS Secrets Manager is the launch cloud provider given the design partner interest in AWS KMS integration. Standalone KMS operations, Azure Key Vault and GCP Secret Manager are outside 1.29. Vault is the internal pilot. Gitea remains an Actions consumer alongside its existing store. Secret management and non-Actions clients are outside scope.
- The release follows latest only. Explicit per-reference version selection, including pins, and richer auditing are deferred to 1.30. A pin would identify a specific backend version and would still respect invalidation.
- Least-scope access, backend attribution and revocation take precedence over the PRD's shared connection identity, cross-job cache and automatic passthrough proposals. Exact path/key grants and opt-in passthrough make those decisions reviewable. Providers must support the guarantees of each enabled mode. A provider lacking field-level passthrough enforcement may still support mediated field delivery.
- Sixty seconds is an upper bound for reuse, never a grace period for invalidation. Job-start injection cannot recall bytes already delivered to a process. The rotation guarantee covers subsequent delivery and renewal. Invalidating a previously issued credential at its destination depends on that destination and the backend.
- Authenticated workload identity and explicit job requests have precedents in [GitHub Actions workload identity](https://docs.github.com/en/actions/concepts/security/openid-connect) and [GitLab external secrets](https://docs.gitlab.com/ci/secrets/).
