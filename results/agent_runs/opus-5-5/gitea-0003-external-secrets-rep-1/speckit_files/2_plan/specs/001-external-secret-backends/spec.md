# Feature Specification: External Secret Backends for Actions

**Feature Branch**: `001-external-secret-backends`

**Created**: 2026-11-29

**Status**: Draft

**Input**: User description: "PRD: External Secret Backends & Rotation for Actions (Draft v0.5). Let a workflow reference a secret in an external backend (HashiCorp Vault, cloud secret managers): an org connects a backend once, workflows reference secrets by path, and Gitea resolves them at job time with short-lived leases and honors rotation, so the source of truth stays in the backend and secrets aren't duplicated into Gitea. Tracking: #28190, #22142."

## Overview

Organizations keep their secrets in a dedicated secret manager that already handles policy, rotation and audit. Today they must copy those secrets into Gitea's own store before Actions workflows can use them. That creates duplicate copies, breaks rotation and widens the damage if a secret leaks. This feature lets an organization connect an external secret backend once. Workflows can then reference secrets in it by path. Gitea fetches each value when a job starts and never stores it.

Some parts of the PRD conflict with its own goals. This spec resolves those conflicts in favor of the goals (G1–G7), and the **Decisions on PRD conflicts** section records each one. In brief:

- Jobs read from the backend under their own repository identity, not under one shared connection identity.
- Resolved values are never shared between jobs through a cache.
- Passthrough is opt-in.
- Fork pull requests never get external secrets.
- Every outbound call is checked against the instance network policy.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org owner connects a backend and grants repositories access (Priority: P1)

Sofia, an org owner, opens **Org → Actions → Secret backends** and creates a connection named `vault-prod`. She sets its type (HashiCorp Vault), its endpoint and how jobs authenticate to it. She then adds a usage policy: the `payments-api` repository may read paths under `secret/data/payments/*`, and only for jobs that run on protected branches. Dana, who runs the backend, sets up a matching backend-side role for that repository's identity.

**Why this priority**: Nothing else works without a connection and a usage policy, and the policy is the main security boundary.

**Independent Test**: An org owner creates, edits, health-checks and deletes a connection and its grants through the UI and the API. Non-owners are refused. Endpoints outside the instance network policy are rejected.

**Acceptance Scenarios**:

1. **Given** an org owner and the feature enabled, **When** they create a connection with a valid type, an allowed endpoint and auth settings, **Then** the connection is saved, any sensitive auth material is stored encrypted, and that material is never shown again in the UI or API.
2. **Given** an org member who is not an owner, **When** they try to view connection settings or create, edit or delete a connection or its usage policy through the UI or API, **Then** the request is refused.
3. **Given** an endpoint whose host the instance network policy blocks (for example a loopback, link-local or private address in the default mode, or a host missing from the allow list in strict mode), **When** the owner saves it, **Then** the save is rejected with a clear message.
4. **Given** a saved connection, **When** the periodic health check runs, **Then** the connection shows whether it is reachable and when it was last checked. The status does not include raw response content from the endpoint.
5. **Given** the instance setting that enables external secrets is off, **When** anyone opens the org Actions settings, **Then** the Secret backends section and its API are not available.

---

### User Story 2 - Maintainer references an external secret in a workflow (Priority: P1)

Ravi maintains `payments-api`. In his workflow he replaces a copied secret with a reference to `vault-prod`, the path `secret/data/payments/db` and the key `password`. When the job starts, it receives the current value as a masked secret. Gitea's own secret store never holds it.

**Why this priority**: This is the core value of the feature (G1).

**Independent Test**: Run a workflow that references an allowed path in a test backend. The job receives the value, the value is masked in logs, and it does not appear in Gitea's database or secret store.

**Acceptance Scenarios**:

1. **Given** a repository that the connection's usage policy allows to read a path, **When** a job that references that path and key starts, **Then** the job receives the value as a secret and any printed copy of it in the logs is masked.
2. **Given** a reference whose path uses workflow context or inputs (for example a service name), **When** the job starts, **Then** Gitea evaluates the path, normalizes it, checks it against the policy and reads it only if allowed.
3. **Given** a job references several external secrets and one of them cannot be read (denied, not found or backend unreachable), **When** the job starts, **Then** the job fails before any step runs. The error names the reference that failed and contains no secret values or raw backend responses.
4. **Given** a finished job, **When** a user with read access to the repository views the job summary, **Then** it lists each external reference the job resolved (connection, path and key) and never the values.
5. **Given** the feature is disabled or the connection no longer exists, **When** a job that uses a reference starts, **Then** the job fails with a clear error. Gitea does not silently substitute an empty value.

---

### User Story 3 - A job can only read what its repository was granted (Priority: P1)

Mina, the security reviewer, checks three things. A workflow cannot read a path its repository was not granted, even by building the path from inputs. One repository's values never reach another repository or job. The backend can attribute every read to the repository that made it.

**Why this priority**: Least-scope reads, isolation and faithful identity (G2, G3, G5) are the conditions for this feature to be safe to ship.

**Independent Test**: With two repositories that have different grants on the same connection, show that neither can read the other's paths. This must hold whether the path is written directly, built from inputs, or contains traversal sequences. Also show that backend audit records name each repository separately.

**Acceptance Scenarios**:

1. **Given** repository A is granted `secret/data/a/*` and repository B is granted `secret/data/b/*`, **When** a job in A references `secret/data/b/db`, **Then** Gitea refuses the reference before contacting the backend, and records the denial in the audit log.
2. **Given** a reference whose path is built from a `workflow_dispatch` input, **When** the input contains `..`, encoded separators or other traversal sequences meant to escape the granted prefix, **Then** the reference is rejected.
3. **Given** repository A and repository B both have access to the same path, **When** jobs in both repositories start at about the same time, **Then** each job's read is made with its own repository's identity, and the backend's audit log shows two reads attributed to two different repositories.
4. **Given** the backend's own policy denies repository A's identity a path that Gitea's policy allows, **When** A's job references it, **Then** the read fails. Gitea does not retry with any broader identity.
5. **Given** a job resolved a secret, **When** any other job (in the same run, another run or another repository) starts, **Then** that job does not receive the resolved value unless it resolves it itself under its own identity and grants.

---

### User Story 4 - Rotation and revocation take effect for the next job (Priority: P2)

Dana rotates the database password in Vault, and later revokes an old credential. Every job that starts after that must get the new value, and no job may receive the revoked one.

**Why this priority**: Honoring rotation and revocation (G4) is a main reason customers want this feature instead of copying secrets into Gitea.

**Independent Test**: Resolve a secret in one job, rotate it in the backend, and immediately start a second job. The second job receives the new value. Repeat with revocation: the next job fails with a clear error.

**Acceptance Scenarios**:

1. **Given** a secret was resolved by a job that just finished, **When** the secret is rotated in the backend and a new job starts right after, **Then** the new job receives the rotated value.
2. **Given** a secret or a lease is revoked in the backend, **When** a later job references it, **Then** that job fails to resolve it. Gitea serves no earlier copy.
3. **Given** a job already running when a secret is rotated, **When** the job continues, **Then** it keeps the value it received at start. Gitea does not push updated values into running jobs, and this is documented.
4. **Given** a re-run of an earlier job, **When** it starts, **Then** every reference is resolved again from the backend.

---

### User Story 5 - Leased, short-lived credentials last only as long as the job (Priority: P2)

Halvorsen Robotics' SRE uses Vault to issue dynamic database credentials. Each job should get a fresh lease that is renewed while the job runs and revoked when the job ends, whatever the outcome.

**Why this priority**: Short-lived credentials are a design-partner requirement. Leaving leases behind after jobs end would weaken the security posture.

**Independent Test**: Run jobs that succeed, fail, are cancelled and time out. In each case the backend shows the lease created at job start and revoked or expired soon after the job ends.

**Acceptance Scenarios**:

1. **Given** a reference to a backend that issues leased credentials, **When** the job starts, **Then** Gitea obtains a lease for that job and renews it for as long as the job is still running.
2. **Given** a job with an active lease, **When** the job finishes, fails, is cancelled, times out or is abandoned by its runner, **Then** Gitea revokes the lease.
3. **Given** Gitea restarts while jobs hold leases, **When** it comes back, **Then** it revokes leases for jobs that have ended and resumes renewing leases for jobs still running.
4. **Given** a lease, **When** it is issued, **Then** its lifetime is no longer than the job's maximum allowed run time, so even a lease Gitea never revokes expires on its own.

---

### User Story 6 - Fork pull requests never receive external secrets (Priority: P1)

Eli, an external contributor, opens a pull request from a fork. The workflows it triggers must not resolve external secrets or receive any backend credential or token, even if the fork changes the workflow file.

**Why this priority**: G6. Leaking production credentials to untrusted code would be a critical failure.

**Independent Test**: Open a fork pull request whose workflow references an external secret and asks for passthrough. The job gets no value and no token, the backend sees no read, and the audit log records the skipped reference.

**Acceptance Scenarios**:

1. **Given** a `pull_request` run triggered from a fork, **When** a job references an external secret or asks for passthrough, **Then** Gitea contacts no backend and the job receives no value and no token. External references behave the same way stored secrets already do for fork pull requests.
2. **Given** a `pull_request_target` run, **When** a job references an external secret, **Then** it is resolved only if the connection's usage policy explicitly allows `pull_request_target` for that repository. The default is to refuse.
3. **Given** a usage policy limited to protected branches or tags, **When** a job runs from an unprotected branch, **Then** its references are refused.

---

### User Story 7 - Passthrough for tools that talk to the backend themselves (Priority: P3)

Some tools, such as the Vault CLI or Terraform, authenticate to the backend directly. Ravi asks for passthrough, and the job receives a short-lived backend token for its own repository identity instead of resolved values.

**Why this priority**: Useful for some tools, but it widens what a job can read, so it is opt-in and comes after the core flows.

**Independent Test**: With passthrough enabled for a repository on a connection, the job receives a masked token that expires when the job ends. With passthrough not enabled, the request fails.

**Acceptance Scenarios**:

1. **Given** a connection where passthrough has not been explicitly enabled for the repository, **When** a job asks for passthrough, **Then** the request is refused and the job fails with a clear error.
2. **Given** passthrough is enabled for the repository, **When** the job asks for it, **Then** the job receives a token issued for its own repository identity, not for a shared connection identity. The token is masked in logs, lasts no longer than the job's maximum run time and is revoked when the job ends.
3. **Given** passthrough is used, **When** the job reads secrets with the token, **Then** the backend's own policy for that repository's identity decides what can be read. The audit log records that a passthrough token was issued.

---

### User Story 8 - Audit and observability (Priority: P3)

Org owners and security reviewers can see which jobs resolved which references, whether each resolution succeeded and when leases were issued and revoked. They can also see every change to connections and policies.

**Why this priority**: Required for security review and incident response, but it builds on the flows above.

**Independent Test**: Create a connection, change its policy, run allowed and denied jobs, and check that each event appears in the audit log with the acting user or job and never with secret values.

**Acceptance Scenarios**:

1. **Given** a connection is created, edited or deleted, or its policy changes, **When** the change is saved, **Then** an audit event records who changed what. Sensitive values are left out.
2. **Given** a job resolves, is denied, or fails to resolve a reference, **When** that happens, **Then** an audit event records the repository, run, job, connection, evaluated path, key, outcome and any lease identifier, and never the value.

---

### Edge Cases

- **Connection deleted or policy narrowed while jobs are queued**: Jobs that have not started are checked against the policy as it stands when they start, so they are refused. Leases held by running jobs on a deleted connection are revoked.
- **Connection renamed**: References use the connection name, so references to the old name stop resolving and fail with a clear error.
- **Backend unreachable or slow at job start**: Resolution gives up after a bounded timeout and the job fails. No earlier copy is served.
- **Large number of jobs starting at once**: Every job does its own backend reads. Load is kept down by reusing each repository identity's backend login session, never by sharing resolved values (see Decisions on PRD conflicts).
- **Reusable workflow called from another repository**: The policy check and the backend identity apply to the repository whose run is executing, which is the caller. The identity also includes which workflow file is running, so the backend can tell workflows apart.
- **Repository moved to another owner or org**: The previous org's grants no longer apply. Grants refer to repositories by stable identity, not by name, so a newly created repository that takes an old repository's name does not inherit its grants.
- **User-owned (non-org) repositories**: Connections are org-only in this release, so references from user-owned repositories fail with a clear error.
- **Resolved value is empty or very short**: It is still delivered and registered for masking. The same masking limits that apply to stored secrets apply here, and the documentation states them.
- **Value printed in a modified form** (for example base64-encoded): The same limits as stored secrets apply. Documentation warns against transforming secrets.
- **Job outputs containing a resolved value**: Outputs that contain a resolved value are masked like logs and are never given unmasked to downstream jobs.
- **Endpoint whose DNS later points to a blocked address**: Every outbound call is checked against the network policy at connection time, so later DNS changes and redirects cannot reach blocked addresses.
- **Name collision with a stored secret**: An environment variable or secret name set from an external reference takes priority within the job that declares it. A job cannot read another job's stored secrets through it.

## Requirements *(mandatory)*

### Functional Requirements

**Enablement**

- **FR-001**: The feature MUST be controlled by an instance-level setting that is off by default. While it is off, the settings UI, the management API and resolution are all unavailable, and jobs that reference external secrets fail with a clear error.

**Connections (G1, G7)**

- **FR-002**: Org owners MUST be able to create, view, edit and delete secret backend connections for their organization, through both the web UI and the API.
- **FR-003**: Each connection MUST have a name that is unique within the org, a backend type, an endpoint, and auth settings that define how jobs authenticate to the backend with their own identity (see FR-012).
- **FR-004**: This release MUST support HashiCorp Vault (key/value secrets and dynamic leased secrets) and AWS Secrets Manager. Other backend types MUST NOT be selectable until they are supported.
- **FR-005**: Any sensitive material stored for a connection MUST be encrypted at rest with the instance secret key. It MUST be write-only: after saving, the UI and API never show it again.
- **FR-006**: The endpoint MUST be checked against the instance outbound network policy when it is saved. Every later outbound call MUST also be checked at connection time: health checks, authentication, reads, renewals and revocations. Redirects that lead to blocked destinations MUST be refused.
- **FR-007**: Gitea MUST check each connection's reachability periodically and on demand, and show the result and the time of the last check. It MUST NOT show raw response bodies from the endpoint.
- **FR-008**: Viewing connection settings and managing connections and policies MUST require org-owner permission. Repository admins MAY see the names and types of connections their repository is allowed to use, but MUST NOT see their configuration.

**Usage policy (G2, G6)**

- **FR-009**: Each connection MUST have a usage policy made of grants. Each grant names one of the following:
  - the repositories it covers: all repositories in the org, or a list of selected repositories identified by stable identity;
  - one or more allowed path patterns;
  - optionally, the job environment names allowed;
  - optionally, a limit to protected branches or tags;
  - whether `pull_request_target` runs are allowed (default: no);
  - whether passthrough is allowed (default: no).
- **FR-010**: Before contacting the backend, Gitea MUST check that a grant allows the job's repository, environment, ref and trigger, and that the reference's evaluated, normalized path matches one of that grant's path patterns. If no grant matches, Gitea MUST refuse the reference.
- **FR-011**: Paths built from workflow context or inputs MUST be evaluated first and then normalized. Paths containing traversal segments, encoded separators or control characters MUST be rejected before the policy check.

**Identity and resolution (G2, G3, G5)**

- **FR-012**: Each backend read MUST be made under an identity specific to the job. That identity MUST at least carry the repository, the run, the job, the ref, whether the ref is protected, the trigger event, the workflow file being run and, if declared, the job's environment. The backend's own policy and audit can then authorize and attribute each read to that repository and environment. Gitea MUST NOT read secrets for jobs under one shared identity for the whole connection.
- **FR-013**: All of a job's external references MUST be resolved when the job starts, before any step runs. If any reference fails, the job MUST fail with an error that names the failing reference and contains no secret values or raw backend responses.
- **FR-014**: Resolved values MUST be delivered only to the job that resolved them. They MUST be masked in logs and job outputs like stored secrets. They MUST NOT be written to Gitea's secret store, database, logs, artifacts or caches.
- **FR-015**: Gitea MUST NOT reuse a resolved value for any other job, including other jobs in the same run and re-runs. Every job start MUST read from the backend. Gitea MAY reuse its backend login session for the same job-specific identity to reduce load, but it MUST NOT reuse resolved values.
- **FR-016**: References MUST follow the latest version of a secret. Pinning a specific version is out of scope for this release.

**Leases and rotation (G4)**

- **FR-017**: For leased or dynamic secrets, Gitea MUST obtain one lease per job, renew it while the job runs, and revoke it when the job ends in any state: success, failure, cancellation, timeout or abandonment.
- **FR-018**: No lease or passthrough token may outlive the job's maximum allowed run time. Gitea MUST keep track of outstanding leases (identifiers only, never values) so it can revoke them after a restart.
- **FR-019**: After a secret or lease is rotated or revoked in the backend, every job that starts afterwards MUST get the backend's current state: the new value, or a failure if it was revoked. Jobs that are already running keep the value they received at start.

**Untrusted triggers (G6)**

- **FR-020**: Runs triggered by pull requests from forks MUST NOT resolve external secrets, contact any backend, or receive passthrough tokens. This matches how stored secrets are already handled. `pull_request_target` runs MUST be refused unless the matching grant explicitly allows them.

**Passthrough**

- **FR-021**: A job MUST be able to ask for passthrough only if the matching grant enables it. The passthrough token MUST be issued for the job's own identity (FR-012), masked, limited to the job's lifetime, and revoked when the job ends.

**Observability and API**

- **FR-022**: Gitea MUST record audit events for:
  - connection and policy changes;
  - successful, denied and failed resolutions;
  - lease issue and revocation;
  - passthrough token issue.

  The events MUST NOT include secret values or credentials.
- **FR-023**: The job summary MUST list the external references the job resolved (connection, evaluated path and key) without values.
- **FR-024**: Management MUST be available through the API under the organization's Actions settings and MUST require org-owner permission. The API MUST match the UI's validation and write-only handling of sensitive fields.
- **FR-025**: User-facing documentation MUST explain how to set up a connection and backend-side roles, the reference syntax, the policy model, passthrough, the fork pull request behavior, and what happens to running jobs when a secret is rotated.

### Key Entities

- **Secret backend connection**: Belongs to an org. Holds the name, backend type, endpoint, auth settings (sensitive parts encrypted and write-only), latest health status and its time, and creation and update details.
- **Usage grant**: Belongs to a connection. Holds the repositories covered (all, or a selected list), allowed path patterns, optional environment names, an optional protected-ref limit, whether `pull_request_target` is allowed and whether passthrough is allowed.
- **External secret reference**: Appears in a workflow. Names the connection, a path (which may use workflow context or inputs) and a key. It exists only in the workflow definition and in what the job resolves at start.
- **Job lease record**: Holds the job, connection, lease identifier, expiry and state (active, revoked or expired). Never holds the value.
- **Resolution audit event**: Holds the repository, run, job, connection, evaluated path, key, outcome (resolved, denied, failed or skipped for a fork), lease identifier if any, and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org owner can connect a supported backend and grant a repository access in under 10 minutes using only the documentation.
- **SC-002**: In security testing, 0 out of all attempted reads outside a repository's grants succeed. This includes direct paths, input-built paths, traversal attempts and fork pull requests.
- **SC-003**: In isolation testing, 0 jobs receive a value that was resolved for another job or another repository.
- **SC-004**: After a rotation or revocation in the backend, 100% of jobs that start afterwards get the backend's current state. The delay before rotation takes effect is limited only by when the next job starts.
- **SC-005**: 100% of backend reads made for jobs appear in the backend's own audit log attributed to the specific repository, not to one shared identity.
- **SC-006**: 100% of leases and passthrough tokens are revoked within 1 minute of their job ending, or else expire no later than the job's maximum allowed run time. This holds for jobs that succeed, fail, are cancelled, time out or are abandoned.
- **SC-007**: Resolving a job's external references adds no more than 2 seconds to job start when the backend is reachable and responds normally.
- **SC-008**: No secret value or credential appears in Gitea's database, logs, audit records or job summaries in any test.
- **SC-009**: All three pilot design partners (Aether Payments, Halvorsen Robotics, Beacon Health Co-op) run production workflows without copying those secrets into Gitea's own store.

## Decisions on PRD conflicts

The PRD has open questions, and some of its requirements conflict with its own goals or security considerations. Nobody was available to decide, so these decisions were made and are recorded here for review.

1. **Identity used for reads (PRD 6.3 vs G2, G5)**: PRD 6.3 resolves every reference with the connection's single identity and accepts "whatever that identity is authorized to read". That lumps all repositories into one principal: the backend's policy and audit can no longer tell them apart, and any repository allowed to use the connection could read anything that identity can. **Decision**: each read uses an identity specific to the job (FR-012), which the backend can verify. Gitea's existing Actions OIDC token already carries repository, ref and workflow claims and is the natural basis for this. Gitea also enforces its own path grants before any backend call (FR-010) as a second layer. Backend auth methods that only allow one shared identity, such as a single AppRole or a single static key, are not used for job reads in this release.
2. **Shared value cache (PRD 6.4 vs G3, G4)**: PRD 6.4 caches values for 60 seconds keyed only by connection, path and key. Repository B could then get a value that was read under repository A's authorization. Revoked or rotated values could also be served for up to 60 seconds. **Decision**: Gitea does not cache resolved values between jobs (FR-015). Backend load is reduced by reusing each identity's backend login session and by resolving each reference once per job. Because nothing is cached, the PRD's cache TTL and cache hit ratio metric no longer apply.
3. **Path interpolation (PRD 6.2)**: Paths built from inputs let whoever triggers a run steer which path is read. **Decision**: interpolation is still allowed, but the final path is normalized and must match a grant's path pattern (FR-010, FR-011). The PRD example nests `${{ }}` inside an expression. The exact reference syntax will be chosen during planning and will follow existing expression rules (for example building the path with `format()`).
4. **Passthrough (PRD 6.7, open question)**: "Available to any job that may use the connection" would give out a token that can read more than the paths a job references. **Decision**: passthrough is off by default and enabled per grant. The token is issued for the job's own identity and limited to the job's lifetime (FR-021).
5. **Untrusted triggers (G6)**: The PRD does not describe fork behavior. **Decision**: fork pull requests get no external secrets, as with stored secrets today. Unlike stored secrets, `pull_request_target` is refused by default, because those runs often check out untrusted code (FR-020).
6. **Network policy (PRD 6.1 vs G7)**: The PRD validates the URL only when it is saved. That allows DNS-rebinding attacks and lets health checks probe internal hosts on the instance's behalf (SSRF). **Decision**: every outbound call is checked against the network policy, and health checks report only whether the backend is reachable (FR-006, FR-007).
7. **Backend types in this release (PRD 6.1 vs 8)**: AWS KMS manages encryption keys, not secrets. **Decision**: this release ships HashiCorp Vault and AWS Secrets Manager. Azure Key Vault, GCP Secret Manager and others come in 1.30.
8. **Version pinning (PRD 6.5 vs 8)**: The rollout plan defers the per-reference version policy to 1.30. **Decision**: references always follow the latest version in this release (FR-016).
9. **Environments**: Gitea Actions has no deployment-environment protection rules, so any workflow author can declare any environment name. **Decision**: environment names narrow a grant but are not a security boundary on their own. Grants can also be limited to protected refs (FR-009). Documentation will say this.

## Assumptions

- Connections can be created only for organizations in this release. Instance-wide and user-level connections are out of scope.
- The existing Actions OIDC token mechanism can be extended to carry the claims listed in FR-012 (for example the environment name). Customers configure their backend to trust Gitea's token issuer.
- Masking works the same way as for stored secrets. This feature does not make masking stronger or weaker.
- The existing audit log is where the events in FR-022 are recorded.
- "Immediately" in the PRD's rotation goal means "for every job that starts after the change". Values that a running job already received cannot be taken back.
- The job's maximum allowed run time comes from the existing Actions timeout settings.
- Resolution gives up after a timeout short enough to keep jobs from hanging. The exact value will be chosen during planning.
- Org owners and backend operators are responsible for configuring backend-side roles. Gitea documents a recommended setup but does not provision anything in the backend.
