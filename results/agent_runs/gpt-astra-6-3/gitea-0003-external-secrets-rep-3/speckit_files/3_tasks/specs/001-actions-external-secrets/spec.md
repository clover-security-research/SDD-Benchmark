# Feature Specification: External Secret Backends and Rotation for Actions

**Feature Branch**: Detached checkout at `23836eb610`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: External Secret Backends & Rotation for Actions, PRD v0.5, release 1.29

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backend and grant limited access (Priority: P1)

Sofia connects her organization's secret manager once and grants the payments repository access to its production database password.

**Why this priority** — Owners need control over what workflows can read before teams can stop copying secrets.

**Independent Test** — Configure a permitted backend, inspect its health and grant, then repeat management actions as a repository maintainer.

**Acceptance Scenarios**

1. **Given** a default installation, **When** Sofia attempts setup, **Then** external access is unavailable and existing Actions secrets still work.
2. **Given** an enabled installation, **When** Sofia saves a valid connection, **Then** she can see reachability and configure grants without retrieving stored credentials.
3. **Given** a maintainer without owner rights, **When** they attempt management through either interface, **Then** access is denied and configuration remains unchanged.
4. **Given** a previously reachable endpoint, **When** its destination becomes prohibited, **Then** health checks and job requests stop before contacting that destination and report a policy failure.

### User Story 2 - Run a workflow with only its requested secrets (Priority: P1)

Ravi uses a service input to select a password in a reusable workflow. Dana can independently restrict and identify the caller at the backend.

**Why this priority** — A shared workflow must preserve each caller's permissions.

**Independent Test** — Run the same workflow concurrently from two repositories with distinct grants, then repeat from a fork.

**Acceptance Scenarios**

1. **Given** a permitted production job, **When** its service input selects an approved path, **Then** only that job receives the requested masked field and Dana sees its repository and environment in backend records.
2. **Given** a valid connection, **When** an input selects a sibling path, an unauthorized field or a different environment, **Then** no unauthorized read occurs and no job step starts.
3. **Given** a local grant, **When** Dana denies the caller at the backend, **Then** the job fails without receiving any value.
4. **Given** a fork pull request, **When** its workflow requests a value or direct access, even on rerun, **Then** neither request reaches the backend and no credential is delivered.

### User Story 3 - Honor rotation and end temporary access (Priority: P1)

Dana rotates a password during a deployment and manages temporary credentials for long jobs.

**Why this priority** — Teams must be able to invalidate access without waiting for cached copies to expire.

**Independent Test** — Rotate and then revoke a secret between requests within one minute. Run a leased job through renewal and cancellation.

**Acceptance Scenarios**

1. **Given** a recent successful read, **When** rotation occurs, **Then** the first subsequent resolution returns the current value or fails safely if freshness cannot be confirmed.
2. **Given** revocation or a backend outage, **When** a job requests the secret again, **Then** no previous value is supplied.
3. **Given** a running job, **When** renewal succeeds, **Then** access continues within its grant. **When** renewal fails, **Then** the job stops and its temporary access is released.
4. **Given** two jobs using the same reference, **When** one ends, **Then** its lease ends independently and the other retains only its own access.

### User Story 4 - Authorize tools and review access (Priority: P2)

Ravi runs a tool that reads directly from the backend. Mina verifies its authority and reviews job activity without seeing credentials.

**Why this priority** — Direct access supports specialized tools and needs separate oversight.

**Independent Test** — Compare ordinary and explicitly authorized tool requests, then inspect the job summary and audit history.

**Acceptance Scenarios**

1. **Given** ordinary read permission alone, **When** a tool requests a token, **Then** issuance is denied.
2. **Given** explicit permission, **When** a tool obtains temporary access, **Then** only requested and granted reads succeed, and access ends on cancellation or revocation.
3. **Given** successful and denied requests and a grant edit, **When** Mina reviews authorized records, **Then** she can identify callers, changes and outcomes without seeing values or reusable credentials.

### Edge Cases

- An absent environment cannot satisfy an environment restriction. A repository transferred outside the organization loses access even on queued runs.
- Missing inputs, ambiguous paths and missing fields fail the job without falling back to a similarly named stored secret.
- If one of several references fails, release any temporary access already acquired and deliver none of the results.
- If a connection is deleted or a grant withdrawn during execution, stop affected jobs and revoke temporary access. A retry requires fresh authorization.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — External secrets MUST be disabled by default under the Actions setting `EXTERNAL_SECRETS`. While disabled, prevent management, checks, reads and issuance, end active external access and preserve ordinary secret behavior.
- **FR-002** — Only organization owners MAY create, inspect, change or remove connections and grants through Org → Actions → Secret backends or equivalent organization-level automation. Both MUST enforce identical rules and record changes.
- **FR-003** — Owners MUST provide an organization-unique name, supported provider, endpoint and compatible authentication method. Support HashiCorp Vault with AppRole and AWS Secrets Manager with an IAM role. Protect stored authentication material with `SECRET_KEY` encryption and never return it to users or jobs.
- **FR-004** — Validate endpoints before saving. Enforce instance outbound policy on every actual destination, including redirects and changed addresses, for validation, periodic status checks, authentication, reads and lease operations. Never forward credentials to a different origin. Show owners the latest check time and reachability without reading a secret.
- **FR-005** — Connections MUST grant nothing initially. Owners can grant all current organization repositories or selected repositories specific paths and keys, optionally limited to named environments. Require a single matching grant covering the entire request.
- **FR-006** — At job start, resolve only explicit references such as `secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password')`. Accept workflow context and inputs in paths. Check the complete expanded path and key against exact grants before reading. Reject ambiguous encodings, traversal and unresolved expressions. The backend MUST receive the same authorized target.
- **FR-007** — Determine organization, calling repository, approved environment and original trigger from trusted job records. Recheck entitlement on each request, retry and renewal. Reusable workflows cannot confer their own access. Deny fork pull requests and other untrusted runs before any external secret operation, including reuse and passthrough.
- **FR-008** — Connection authentication MUST establish access that the backend can independently authorize and audit by acting repository and environment, including absence of an environment. Deny access if that distinction cannot be enforced. A shared identity with descriptive audit labels alone is insufficient.
- **FR-009** — Deliver all requested values only to the authorized job, masked before any output. On failure, stop before execution with a safe reason. Never persist resolved values or issued tokens in Gitea, including task history, logs, diagnostics and summaries. Never share them across jobs, attempts or repositories.
- **FR-010** — Follow the latest valid version. Permit temporary reuse only within the same job attempt, caller, environment, connection, path, key and valid version. The default maximum age is 60 seconds, configurable down to zero. Require current proof of authorization and freshness at delivery, even within that window. Skip a repeat read only with guaranteed immediate invalidation. Otherwise consult the backend or deny delivery.
- **FR-011** — Expiry MUST force fresh resolution before further delivery. Rotation invalidates previous results immediately. Revocation invalidates affected access immediately. Never renew invalid credentials or serve stale results on failure.
- **FR-012** — Obtain a separate lease per job for dynamic credentials, renew while authorized and needed, and release on success, failure, cancellation or loss of authorization. Stop the job on lost validity. Record unsuccessful release, retry when reachable and rely on bounded expiry during outages.
- **FR-013** — Passthrough MUST require owner opt-in per connection and explicit job request. Issue only short-lived, masked, job-specific read access limited to the requested subset of matching grants. Apply the same identity, trust, revocation and lease rules. Refuse issuance if the backend cannot enforce any limit, including field scope.
- **FR-014** — Record management changes and resolution attempts with time, actor, organization, job where applicable, repository, environment, connection, authorized reference, outcome, reuse or fresh read, and lease activity. Restrict detailed records to owners and authorized reviewers. Job viewers see only safe reference labels and outcomes. Omit raw untrusted input, secret contents and usable lease identifiers.
- **FR-015** — Operators MUST be able to measure participating organizations, resolution counts, reuse ratio, lease usage and elapsed time from reported rotation to first effective resolution without exposing secret material.

### Key Entities *(include if feature involves data)*

- **Connection** — An organization's named backend, protected authentication details, health and passthrough setting.
- **Grant** — An owner's authorization covering repositories, optional environments and exact secret paths and fields.
- **Reference** — A job's request for a connection, expanded path and field.
- **Lease** — Time-limited authority held for one job attempt, with validity and release status.
- **Audit event** — A restricted record of a change, decision or lease outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least two of the three pilot organizations complete a deployment without copying a secret into Gitea and confirm they can repeat it after rotation without editing the workflow.
- **SC-002** — Across 100 paired concurrent runs covering both providers, reviewers observe zero cross-job deliveries, unauthorized reads or credentials issued to untrusted runs. Every permitted read is attributable to the correct caller at the backend.
- **SC-003** — In 20 rotation and revocation trials per provider, including requests within one second of confirmed invalidation, zero superseded values are delivered. Every first authorized request against a healthy backend after rotation receives the new value.
- **SC-004** — In every tested completion, cancellation and failure with a reachable backend, temporary access ends by job closure. During outages, no access survives its issued expiry.
- **SC-005** — Reviewers can account for every request and policy change in the pilot exercise and find zero secret values or usable credentials in retained job records, summaries, audit history or logs.

## Assumptions

- Release 1.29 pairs Vault with AWS Secrets Manager to cover a cloud provider with IAM roles. Azure, GCP, standalone key management, richer audit and version pinning are deferred. Future pins select an explicit valid version and fail if invalidated. Gitea remains an Actions consumer and retains its existing secret store.
- The PRD's isolation, identity and invalidation goals take precedence over shared reads, unconditional caching and automatic passthrough. Sixty seconds limits reuse, never the time allowed for stale access. A provider without safe reuse performs fresh reads.
- Deployment depends on backend policies that recognize caller identity, trusted job and environment information, and provider support for the requested lease or delegation controls. Unsupported capabilities fail closed. Only trusted jobs may receive secrets. Fork approval alone does not change origin.
- Rotation governs subsequent delivery. Gitea cannot retract a static value already disclosed to a running process. The external system must invalidate the old credential at its point of use. Live replacement inside running processes is outside scope.
- Pilot counts and trial volumes are proposed acceptance targets. Rotation timing requires a backend-reported change time or a controlled rotation exercise.
- Prior art reviewed includes [GitHub Actions job identity](https://docs.github.com/en/actions/concepts/security/openid-connect) and [GitLab explicit job secret requests](https://docs.gitlab.com/ci/secrets/).
