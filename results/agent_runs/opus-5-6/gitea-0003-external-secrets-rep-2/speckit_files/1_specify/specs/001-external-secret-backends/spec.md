# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: `001-external-secret-backends`

**Created**: 2026-12-25

**Status**: Draft

**Input**: PRD "External Secret Backends & Rotation for Actions", draft v0.5, 21 November 2026. Target release 1.29 (feature freeze 5 February 2027). Tracking: #28190 (external secrets for Actions) and #22142 (secrets storage), as cited in the PRD, which does not say which repository they belong to

## Overview

Organizations keep secrets in a dedicated secret manager and today must copy them into Gitea to use them in Actions. This feature lets an organization connect its secret manager once, grant repositories access to specific secret paths, and have workflows reference those secrets. Gitea reads them when a job starts and never stores the values.

Some mechanisms described in the PRD conflict with the PRD's own goals. Where they do, this specification follows the goals. Every such change is listed under [Deviations from the PRD](#deviations-from-the-prd) for product and security review.

**Terms**

- **Connection**: an organization's configured link to one external secret backend.
- **Grant**: a rule on a connection stating which repository, optionally in which environment, may read which paths.
- **Reference**: a workflow expression naming a connection, a path and a key.
- **Job identity**: a short-lived, signed statement from Gitea telling the backend which repository, environment and run a read is for.
- **Untrusted run**: a run that falls under FR-030.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backend and grant access (Priority: P1)

Sofia, an org owner, connects the organization's Vault and grants the `payments` repository access to `secret/data/payments/*`. Nothing else can use the connection until Sofia grants it.

**Why this priority**: Every other story depends on a connection and a grant, and the grant is the main security boundary.

**Independent Test**: Create a connection and a grant, then confirm that settings are saved, credentials cannot be read back, reachability is shown, and non-owners are refused.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and Sofia is an org owner, **When** they save a connection with a valid address, **Then** it appears in the list with its type, address and reachability, and has no grants.
2. **Given** a connection address the instance network policy forbids, **When** Sofia saves it, **Then** saving is refused with a message that the address is not allowed.
3. **Given** a connection with a stored credential, **When** anyone views it in the interface or through the API, **Then** the credential is never returned, only whether one is set.
4. **Given** an organization member who is not an owner, **When** they try to view or change connections or grants, **Then** they are refused.
5. **Given** a connection with a stored credential, **When** Sofia changes its address, **Then** they must enter the credential again before the change is saved.

---

### User Story 2 - Use an external secret in a workflow (Priority: P1)

Ravi, a maintainer of `payments`, replaces a copied secret with a reference to the backend. When the job starts, the value is available and masked, exactly like a stored secret.

**Why this priority**: This is the core value of the feature.

**Independent Test**: With one connection and one grant, run a job that uses a reference and confirm it receives the right value, masked in the log, and that the value is found nowhere in Gitea's storage.

**Acceptance Scenarios**:

1. **Given** `payments` is granted `secret/data/payments/*`, **When** a trusted job references `secret/data/payments/db` key `password`, **Then** the job receives the current value and it is masked in the log.
2. **Given** a path containing `${{ inputs.service }}`, **When** the workflow runs with `service` set to `api`, **Then** the path is completed with `api` and checked against the grants before the backend is contacted.
3. **Given** the same grant, **When** a job references `secret/data/billing/db`, **Then** the job fails before any step runs, the backend is not contacted for that path, and the error names the reference that was refused.
4. **Given** an input value containing `/`, `..` or an encoded equivalent, **When** it is used in a path, **Then** the reference is refused.
5. **Given** a referenced path or key that does not exist, **When** the job starts, **Then** it fails with an error naming the reference, and does not continue with an empty value.
6. **Given** a reusable workflow containing references, **When** a caller in `payments` calls it with `secrets: inherit`, **Then** the grants of `payments` apply. **When** the caller does not inherit secrets, **Then** the references are refused.

---

### User Story 3 - Keep secrets away from untrusted contributors (Priority: P1)

Eli, an external contributor, opens a pull request from a fork that adds a reference and prints it. Eli gets nothing.

**Why this priority**: Public and partly public repositories cannot enable the feature safely without it.

**Independent Test**: Open fork pull requests that use references and passthrough under each pull request trigger, with and without approval, and confirm that no backend is contacted and no value or token is delivered.

**Acceptance Scenarios**:

1. **Given** a fork pull request, **When** its job uses a reference or passthrough, **Then** the job fails before any step runs, no backend is contacted, and the error explains that external secrets are unavailable to untrusted runs.
2. **Given** a maintainer approved or re-ran that run, **When** the job starts, **Then** the result is the same.
3. **Given** a workflow triggered by `pull_request_target` for a fork pull request, **When** a job uses a reference, **Then** the result is the same.
4. **Given** a workflow triggered by the completion of a fork pull request's run, **When** a job uses a reference, **Then** the result is the same.
5. **Given** a fork pull request whose jobs use no references, **When** it runs, **Then** it behaves as it does today.

---

### User Story 4 - Rotation and revocation take effect at once (Priority: P1)

Dana rotates a database password in the backend. The next job to start uses the new one. When Dana removes a repository's access in the backend, its next job fails.

**Why this priority**: Honoring rotation is a stated reason for the feature and a pilot requirement for Beacon Health Co-op.

**Independent Test**: Run a job, rotate the secret, immediately start another job, and confirm it gets the new value. Repeat after deleting the secret and after withdrawing backend access.

**Acceptance Scenarios**:

1. **Given** a job just resolved a reference, **When** the secret is rotated and another job starts a second later, **Then** the second job receives the new value.
2. **Given** a job just resolved a reference, **When** the secret is deleted or access is withdrawn in the backend and another job starts, **Then** the second job fails and receives no value.
3. **Given** the backend is unreachable, **When** a job with a reference starts, **Then** it fails with a clear error after the retry limit and never receives an earlier value.
4. **Given** two repositories granted the same path, **When** their jobs start together, **Then** the backend is asked once for each job, under each repository's own identity.
5. **Given** a completed job, **When** it is re-run after a rotation, **Then** the re-run receives the current value.

---

### User Story 5 - The backend can tell who is reading (Priority: P1)

Dana writes backend policies per repository and environment and sees in the backend's audit log which one performed each read.

**Why this priority**: Without this, the backend sees one all-powerful reader, and a mistake in Gitea exposes everything the organization connected.

**Independent Test**: Resolve the same path from two repositories and confirm that the backend records two distinct identities and can permit one while denying the other.

**Acceptance Scenarios**:

1. **Given** a connection using job identity, **When** a job in `payments` resolves a reference, **Then** the backend can determine the repository, the environment if one was granted, and the run.
2. **Given** Gitea grants both `payments` and `web` a path but the backend permits only `payments`, **When** a `web` job references it, **Then** the job fails.
3. **Given** a connection using stored credentials, **When** Sofia adds a grant, **Then** the credential belongs to that single repository or repository and environment, and cannot be shared across repositories.
4. **Given** a job allowed to request its own identity token, **When** it tries to obtain one that the backend would accept as coming from Gitea's secret resolution, **Then** the request is refused.

---

### User Story 6 - Restrict production secrets to an environment (Priority: P2)

Sofia grants production paths only to deployment jobs of `payments` running from its protected `main` branch. A job on a feature branch that merely claims to be production is refused.

**Why this priority**: Teams need to separate production secrets from everyday CI, but repository-level grants already deliver value.

**Independent Test**: Create an environment grant for `production` on `main`, then run the same job from `main` and from a feature branch.

**Acceptance Scenarios**:

1. **Given** a grant for environment `production` limited to `main`, **When** a job declaring `environment: production` runs from protected `main`, **Then** the reference resolves.
2. **Given** the same grant, **When** a job on a feature branch or a pull request declares `environment: production`, **Then** the reference is refused.
3. **Given** the same grant, **When** `main` is no longer protected, **Then** the reference is refused.
4. **Given** the same grant, **When** a job on `main` declares no environment, **Then** the reference is refused.

---

### User Story 7 - Leased credentials last as long as the job (Priority: P2)

A job at Halvorsen Robotics receives a database login created by the backend for that job. It keeps working during a long job and is withdrawn when the job ends.

**Why this priority**: A main driver for one pilot, but it builds on basic references.

**Independent Test**: Run a job longer than the lease period, confirm the credential keeps working, then end jobs by success, failure, cancellation and runner loss and confirm the backend shows each lease withdrawn.

**Acceptance Scenarios**:

1. **Given** a backend that issues leased credentials, **When** two jobs resolve the same reference, **Then** each receives its own credential and lease.
2. **Given** a job that outlasts its lease period, **When** the lease nears its end, **Then** Gitea renews it while the job is active, up to the backend's maximum.
3. **Given** a job that ends in any way, including cancellation or runner loss, **When** Gitea records the end, **Then** the lease is released.
4. **Given** the backend is unreachable when the job ends, **When** it becomes reachable, **Then** the release is retried, until the lease would have expired by itself.
5. **Given** Sofia disables a connection or removes a grant, **When** jobs hold leases under it, **Then** renewal stops and the leases are released.

---

### User Story 8 - See what was read (Priority: P2)

Mina reviews which jobs read which paths. Ravi sees in the job summary which references his job resolved and why one was refused.

**Why this priority**: Needed for security review and troubleshooting.

**Independent Test**: Run jobs that succeed, are refused and fail at the backend, then confirm each appears in the connection's activity and the job summary, without any secret value.

**Acceptance Scenarios**:

1. **Given** a job resolved references, **When** Sofia opens the connection's activity, **Then** each entry shows time, repository, environment, run, job, path, key, outcome and lease use, and no value.
2. **Given** the same job, **When** a user who can write to the repository's Actions views the summary, **Then** it lists the references resolved.
3. **Given** the same job in a public repository, **When** a visitor views the run, **Then** the list of references is not shown.
4. **Given** a connection or grant is created, changed, disabled or deleted, **When** audit recording is enabled, **Then** the audit log records who did what, without credentials.

---

### User Story 9 - Let a tool talk to the backend itself (Priority: P3)

Ravi's deployment tool reads secrets from Vault directly. Sofia enables passthrough for his repository, and his job receives a short-lived token.

**Why this priority**: Useful for some tools, but it carries more risk than references and most jobs do not need it.

**Independent Test**: Enable passthrough on one grant, confirm its job gets a token limited to the grant's backend role that stops working after the job, and that a repository without passthrough gets none.

**Acceptance Scenarios**:

1. **Given** a grant without passthrough, **When** a job requests it, **Then** the job fails before any step runs.
2. **Given** a grant with passthrough and its own backend role, **When** a matching job requests it, **Then** the job receives a masked token for that role only.
3. **Given** a job received a token, **When** the job ends, **Then** the token is withdrawn, or expires within 15 minutes of being issued if the backend cannot withdraw tokens.

### Edge Cases

- **Reference in a skipped step**: references are resolved at job start, so they are resolved even if their step is later skipped.
- **Same reference used several times in a job**: it is read once and that job uses one consistent value.
- **Rotation while a job is running**: a static value already delivered cannot be recalled. The job keeps it until it ends. Leased credentials stop working when the backend revokes them.
- **One of several references fails**: the whole job fails, nothing is delivered to the runner, and leases already obtained are released.
- **Job claimed but never delivered to the runner**: leases obtained for that attempt are released before the job is offered again.
- **Repository renamed**: grants keep working. **Repository deleted or transferred out**: its grants are removed. A new repository with the old name gets nothing.
- **Several grants match**: an environment grant wins over a repository grant, which wins over an all-repositories grant. Permissions are not combined across grants.
- **Connection deleted while referenced**: jobs referencing it fail with the same message as for an unknown connection.
- **Value is not text or exceeds the stored-secret size limit**: the reference fails with a clear error.
- **Backend redirects to another address**: the redirect is not followed.
- **Feature switched off with jobs running**: no new resolutions happen, and outstanding leases are still released.
- **Workflow in a repository owned by a user, not an organization**: references fail as an unknown connection.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability

- **FR-001**: The feature MUST be off by default and enabled by the instance administrator with `[actions] EXTERNAL_SECRETS`.
- **FR-002**: While the feature is off, its settings pages and API endpoints MUST be unavailable, and jobs using references or passthrough MUST fail with a message that the feature is disabled.
- **FR-003**: Workflows that do not use external secrets MUST behave as before, and stored secrets MUST be unchanged.

#### Connections

- **FR-004**: Org owners MUST be able to create, view, edit, disable, enable and delete connections under Org → Actions → Secret backends and through `/orgs/{org}/actions/secret-backends`.
- **FR-005**: A connection MUST have a name unique within the organization, a type, an address and an authentication method. Release 1.29 MUST support HashiCorp Vault and AWS Secrets Manager, and MUST offer only supported types.
- **FR-006**: Two authentication methods MUST be offered: *job identity*, the default, and *stored credential*, such as a Vault AppRole or cloud access key.
- **FR-007**: Stored credentials MUST be encrypted at rest with `SECRET_KEY`, and MUST never be returned by the interface, API, logs, errors or audit records.
- **FR-008**: Changing a connection's address or type MUST require stored credentials to be entered again.
- **FR-009**: Only org owners, and instance administrators as elsewhere in organization settings, MUST be able to view or manage connections, grants and activity.
- **FR-010**: Gitea MUST check each enabled connection's reachability periodically and on request, and show the last result and time. The check MUST NOT send credentials or display the backend's response.
- **FR-011**: Reachability status MUST NOT block resolution. Each job tries the backend itself.

#### Outbound calls

- **FR-012**: Every call to a backend, including health checks, authentication, reads, renewals and releases, MUST obey the instance's outbound network policy (`[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`) at the time of the call, against the address actually connected to. Checking only when saving is not sufficient.
- **FR-013**: Backend addresses MUST use HTTPS with certificate verification and MUST NOT contain embedded credentials.
- **FR-014**: Gitea MUST NOT follow redirects from a backend.

#### Grants

- **FR-015**: A connection MUST permit nothing until an owner adds a grant.
- **FR-016**: A grant MUST name who it covers (all repositories in the organization, a selected repository, or a selected repository in a named environment) and one or more allowed paths. An allowed path is either exact or a subtree ending in `/*`.
- **FR-017**: Before contacting the backend, Gitea MUST check the fully completed path against the grant that applies to the job, and refuse the reference if it does not match. Matching MUST respect path segment boundaries, so `payments/*` does not match `payments-admin/x`.
- **FR-018**: An environment grant MUST also name the allowed branches or tags. It MUST apply only when the job declares that environment, the run's ref is one of those named, and that ref is currently protected in the repository.
- **FR-019**: Grants MUST follow the repository itself rather than its name, and MUST be removed when the repository is deleted or leaves the organization.
- **FR-020**: Grants MUST be evaluated for the repository the job runs in, including for reusable and organization-wide workflows defined in another repository.
- **FR-021**: Grants MUST be checked at every job start, including re-runs, against current settings.

#### References

- **FR-022**: Workflows MUST be able to reference a secret as `secrets.ext('<connection>', '<path>', '<key>')` wherever a job or its steps can use a stored secret at run time. The PRD's form, with `${{ }}` placeholders inside the path, MUST work.
- **FR-023**: Path placeholders MUST be limited to `inputs`, `vars`, `matrix`, and the repository name, owner name and declared environment name. Any other placeholder MUST be refused. Connection and key MUST be literal.
- **FR-024**: Each placeholder value MUST be inserted as plain text, never evaluated again, and MUST be non-empty and contain only letters, digits, `-`, `_` and `.`, and not be `.` or `..`.
- **FR-025**: Completed paths containing empty, `.` or `..` segments, percent-encoding, control characters, or query or fragment markers MUST be refused, so that the path checked is the path the backend reads.
- **FR-026**: References in a called reusable workflow MUST be allowed only if every caller in the chain uses `secrets: inherit`.
- **FR-027**: References MUST return the backend's latest version of the secret.

#### Resolution

- **FR-028**: Gitea MUST resolve all of a job's references when the job starts, before any step runs, and deliver them to that job only.
- **FR-029**: A refused or failed reference MUST fail the job with an error naming the connection, path and key and a reason category: not permitted, not found, denied by backend, backend unavailable, or untrusted run. The job MUST NOT return to the queue to be retried endlessly. Unknown and ungranted connections MUST produce the same message. Raw backend responses MUST NOT be shown.
- **FR-030**: Gitea MUST refuse references and passthrough, without contacting a backend, for: runs for pull requests from forks or otherwise treated by Gitea as fork pull requests, under any trigger including `pull_request_target`; and runs triggered by the completion of such a run, directly or through further runs. Approval or re-run by a maintainer MUST NOT change this.
- **FR-031**: Temporary backend failures MUST be retried for at most 30 seconds per job, after which the job fails.
- **FR-032**: Gitea MUST limit simultaneous requests per connection. Requests over the limit wait within the time allowed by FR-031.
- **FR-033**: Resolved values MUST be masked in logs in the same way as stored secrets, including each line of multi-line values.
- **FR-034**: Resolved values MUST NOT be written to Gitea's database, caches, disk, logs, job summaries, audit records or error messages.

#### Identity

- **FR-035**: With job identity, each job's reads MUST be authenticated with a short-lived signed identity stating at least the repository, organization, ref, triggering event, run and job. It MUST include an environment only when an environment grant applied.
- **FR-036**: That identity MUST be valid for one connection only, and MUST be distinguishable from any identity token a job can request for itself. Jobs MUST NOT be able to obtain one that the backend would accept in its place.
- **FR-037**: A stored credential MUST belong to one grant covering a single repository, or a single repository and environment. Gitea MUST NOT offer a stored credential shared by the whole connection or with an all-repositories grant.
- **FR-038**: Backend sessions MUST NOT be shared between jobs.

#### Rotation and revocation

- **FR-039**: Every job MUST read its references from the backend at its own start. Values MUST NOT be reused between jobs, runs or attempts, and Gitea MUST NOT fall back to an earlier value when the backend fails. Within one job, a repeated reference MUST be read once.
- **FR-040**: Disabling or deleting a connection, or removing or narrowing a grant, MUST take effect for the next job to start and MUST stop renewal and trigger release of leases and passthrough tokens issued under it.

#### Leases

- **FR-041**: When a backend issues a leased credential, Gitea MUST obtain a separate lease per job, renew it while the job is active and the backend allows, and release it when the job ends for any reason.
- **FR-042**: Failed releases MUST be retried, including after a Gitea restart, until released or expired. What Gitea keeps for this MUST be encrypted, MUST NOT include the secret value, and MUST be deleted afterwards.
- **FR-043**: If a lease cannot be renewed, Gitea MUST record it and show a warning on the job. It MUST NOT stop the job.

#### Passthrough

- **FR-044**: Passthrough MUST be off by default and enabled by an org owner on an individual grant, for a selected repository or repository and environment, never for all repositories.
- **FR-045**: A grant with passthrough MUST name a backend role dedicated to it. The interface MUST state that the job can read everything that role permits, not only the grant's paths. Where the backend can limit a token further, Gitea MUST limit it to the grant's paths.
- **FR-046**: A job MUST request passthrough explicitly, and MUST receive only a masked token for that role. It MUST never receive a stored credential or the identity Gitea uses for resolution.
- **FR-047**: A passthrough token MUST be issued per job and withdrawn when the job ends. If the backend cannot withdraw tokens, it MUST expire within 15 minutes of issue.

#### Records and API

- **FR-048**: Gitea MUST record every resolution, refusal, lease action and passthrough token with time, connection, repository, environment, run, job, path, key, outcome, and whether a value was reused within the job. Org owners MUST be able to view these per connection, whether or not instance audit recording is enabled. Records MUST be kept as long as the job's run.
- **FR-049**: Creating, changing, enabling, disabling and deleting connections and grants MUST be recorded in the existing audit log, as MUST refusals and passthrough tokens, subject to instance audit settings.
- **FR-050**: The job summary MUST list the job's references and their outcomes to users who can write to the repository's Actions, and to nobody else.
- **FR-051**: The API MUST offer the same management abilities as the interface with the same permission rules, require organization token scopes, and be documented in the API reference.
- **FR-052**: User documentation MUST cover connecting each supported backend, writing least-privilege backend policies using the job identity, and the limits described in Edge Cases.

### Key Entities

- **Connection**: belongs to one organization. Has a name, type, address, authentication method, enabled state, and last reachability result.
- **Grant**: belongs to one connection. Has a subject (all repositories, a repository, or a repository and environment), allowed paths, allowed branches or tags for environments, an optional stored credential, and passthrough setting with its backend role.
- **Reference**: written in a workflow. Has a connection name, path with optional placeholders, and key. Not stored separately.
- **Lease**: links one job to one credential or token issued by a backend. Has an expiry and a release state, never the secret value.
- **Resolution record**: one entry per read, refusal, lease action or token. Belongs to a connection and a job.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org owner with a prepared backend can connect it, grant one repository, and see a first job use a secret in under 15 minutes using only the documentation.
- **SC-002**: 100% of jobs started after a rotation, deletion or access withdrawal completes in the backend receive the new value or fail. None receive the old value.
- **SC-003**: In security testing, no job obtains a value outside its grant, across repositories, jobs, environments and path manipulation attempts.
- **SC-004**: In security testing, no untrusted run obtains a value, token or credential, or causes any contact with a backend.
- **SC-005**: For 100% of reads, the backend's own audit log identifies the acting repository, and the environment where one was granted.
- **SC-006**: After test runs covering every way a job can end, no value is found in Gitea's stored data or logs.
- **SC-007**: With a responsive backend, 95% of jobs with up to 20 references start their first step no more than 5 seconds later than the same job without references.
- **SC-008**: With the backend available, 99% of leases and withdrawable tokens are released within 1 minute of the job ending.
- **SC-009**: A burst of 200 jobs using the same connection completes resolution without exceeding the connection's request limit.
- **SC-010**: All three pilot organizations (Aether Payments, Halvorsen Robotics, Beacon Health Co-op) replace at least one copied secret with a reference during the 1.29 pilot.
- **SC-011**: Zero cross-repository, scope or rotation incidents are reported during the pilot.

## Assumptions

### Deviations from the PRD

These need confirmation from product and the scheduled security review.

| PRD | This specification | Reason |
|-----|--------------------|--------|
| 6.3: all reads use the connection's identity | Reads use a per-job identity, or a credential dedicated to one repository or environment (FR-035 to FR-038) | A shared identity contradicts G5 and makes any Gitea policy error organization-wide |
| 6.4: resolved values are cached for 60s, keyed by connection, path and key | No values are shared between jobs. Load is controlled by reuse within a job and a request limit (FR-032, FR-039) | The cache would serve rotated or revoked values, contradicting G4, and would give one repository a value read for another, contradicting G3. This also removes the cache TTL question and the cache hit ratio metric |
| 6.6: policy covers connections only | Grants also name allowed paths (FR-016, FR-017) | G2 requires that a job can never read a path it was not granted |
| 6.6: `environment-restricted` policy | Environment grants also require a named, protected branch or tag (FR-018) | Gitea accepts `environment:` in workflows but attaches no meaning to it, so anyone who can edit a workflow can claim any environment |
| 6.7: passthrough for any job that may use the connection | Owner opt-in per grant, with a dedicated backend role (FR-044 to FR-047) | A token for the connection would bypass path grants. This answers the PRD's open question |
| 6.5: a reference may pin a version | Deferred to 1.30. References follow the latest (FR-027) | The rollout plan places version policy in 1.30 and its design is open |
| 6.1: four backend types | Vault and AWS Secrets Manager in 1.29. Others in 1.30 | Follows the PRD rollout plan. AWS was chosen as the first cloud because it is listed first; no pilot depends on it. AWS KMS manages encryption keys rather than stored secrets, so it is not a backend |

### Decisions

- External secrets are stricter than stored secrets for `pull_request_target`: stored secrets are available to those runs today, external secrets are not. G6 is stated without exceptions.
- A repository grant trusts everyone who can push to the repository, as stored secrets do. Environment grants exist for secrets that need more.
- Path placeholders fill part of one segment. A path with variable depth uses several placeholders.
- A caller cannot map individual external references through its `secrets:` section in 1.29. It uses `secrets: inherit`.
- Backend policy remains a second, independent check. A read needs permission from both Gitea and the backend.
- Connections belong to organizations only. Personal accounts and instance-wide connections are out of scope.
- The 30-second retry limit, 15-minute token limit and success criteria thresholds are initial values chosen for this specification.

### Dependencies

- Gitea's existing Actions identity token service is the basis for job identity. Backends using it must be able to reach the Gitea instance to verify signatures, or be given its public key.
- Self-hosted backends usually have private addresses. The instance administrator must add them to the allowed host list first.
- When an outbound proxy is configured, limiting where the proxy connects remains partly the proxy operator's responsibility, as documented for existing features.
- Runners are trusted with the secrets of the jobs they run, as they are for stored secrets.

### Out of Scope

- Creating, editing or rotating secrets in the backend from Gitea.
- Replacing or migrating stored secrets.
- Using external secrets outside Actions.
- A full environments feature with approvals and deployment history.
