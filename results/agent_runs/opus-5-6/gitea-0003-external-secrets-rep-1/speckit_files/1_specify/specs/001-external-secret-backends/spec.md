# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: `001-external-secret-backends`

**Created**: 2026-12-24

**Status**: Draft

**Input**: PRD "External Secret Backends & Rotation for Actions" (Draft v0.5, 21 November 2026). An organization connects an external secret manager once, workflows reference secrets by path, and Gitea resolves them at job time with short-lived leases, honoring rotation, without copying the values into Gitea.

Where the PRD's detailed requirements conflict with its own goals (G1–G7), this specification follows the goals. Each such decision is listed under [Deviations from the PRD](#deviations-from-the-prd).

## User Scenarios & Testing *(mandatory)*

Terms used throughout:

- **Grant**: permission for named repositories, optionally limited to an environment, to read named paths through a connection.
- **Environment rule**: an environment name plus the branches and tags allowed to use it, defined by an org owner on the connection.
- **Untrusted run**: a run that a fork contributor can influence, as defined in FR-030.

### User Story 1 - Use a backend secret in a workflow (Priority: P1)

Sofia, an org owner, connects the organization's Vault and grants one repository access to one path. Ravi, a maintainer of that repository, references the secret in a workflow. When the job starts it receives the current value, masked in logs, and nothing is copied into Gitea's secret store.

**Why this priority**: This is the core value of the feature. It must include the grant and per-repository identity from the start, because access without them is unsafe to ship.

**Independent Test**: Connect a test Vault, grant one repository one path, and run a workflow that uses the reference. The job gets the value, the log shows a mask, and Gitea's stored data does not contain the value.

**Acceptance Scenarios**:

1. **Given** a connection and a grant for repository A on path P, **When** a trusted job in A references P, **Then** the job receives the backend's current value and the value is masked in its log.
2. **Given** the same connection, **When** a job in A references path Q that is not granted, **Then** the job fails before any step runs, the message names the connection and the denial, and the backend is not asked for Q.
3. **Given** a connection with no grants, **When** any job references it, **Then** the reference is denied.
4. **Given** a reusable workflow whose path includes `${{ inputs.service }}`, **When** it runs with two different services, **Then** each run resolves its own path and each final path is checked against the grants.
5. **Given** an input value of `../other-team`, **When** it is substituted into a path, **Then** the reference is rejected.
6. **Given** a completed read, **When** Dana inspects the backend's audit log, **Then** the read is attributed to the acting repository, and to its environment if one applied.
7. **Given** a user who is not an org owner, **When** they try to view or change connections, **Then** access is refused in both the web interface and the API.

---

### User Story 2 - Keep secrets away from untrusted contributors (Priority: P1)

Eli, an external contributor, opens a pull request from a fork that adds or alters a reference. The job cannot obtain a secret value, a backend token, or any other backend credential, whichever event started it.

**Why this priority**: A single leak of production secrets to a fork defeats the feature. It is a release condition for Story 1.

**Independent Test**: From a fork, trigger each event type that a fork contributor can cause and confirm that the backend receives no request.

**Acceptance Scenarios**:

1. **Given** a fork pull request, **When** its workflow references an external secret, **Then** the reference is denied and the backend is not contacted.
2. **Given** a maintainer has approved the fork's run, **When** it runs or is re-run, **Then** the reference is still denied.
3. **Given** a workflow triggered by `pull_request_target` for a fork pull request, **When** it references an external secret, **Then** the reference is denied, even though stored secrets are available to that event today.
4. **Given** a workflow started by the completion of an untrusted run, **When** it references an external secret, **Then** the reference is denied.
5. **Given** a pull request pushed through the AGit flow, **When** its workflow references an external secret, **Then** it is treated the same as a fork pull request.

---

### User Story 3 - Rotation and revocation take effect at once (Priority: P1)

Dana rotates or revokes a secret in the backend, or Sofia removes a grant. The next job to resolve that reference sees the change. No old value is served from a cache.

**Why this priority**: Pilot organizations named this as the reason to adopt the feature, and it constrains how caching may work.

**Independent Test**: Resolve a secret, rotate it, and immediately start another job. The second job gets the new value. Repeat with revocation and with grant removal; both must fail.

**Acceptance Scenarios**:

1. **Given** a value was cached moments ago, **When** it is rotated and a new job resolves it, **Then** the new job receives the new value.
2. **Given** a value was cached moments ago, **When** the backend deletes it or revokes the repository's access, **Then** the next resolution fails and the cached value is not used.
3. **Given** a cached value read by repository A, **When** repository B references the same path, **Then** B never receives A's cached value and is authorized separately.
4. **Given** the backend cannot be reached to confirm a cached value, **When** a job references it, **Then** the job fails and the cached value is not used.
5. **Given** a job was queued before a grant was removed, **When** the job starts afterwards, **Then** the reference is denied.

---

### User Story 4 - Restrict production secrets to an environment (Priority: P2)

Sofia limits a grant to the `production` environment and defines that only the protected `main` branch may use it. A job on a feature branch cannot gain access simply by declaring `environment: production`.

**Why this priority**: It separates production secrets from everything else a repository can read. Repository-level grants are usable without it.

**Independent Test**: Run the same job, declaring the same environment, on `main` and on a feature branch. Only the first resolves.

**Acceptance Scenarios**:

1. **Given** a grant limited to `production` with `main` allowed, **When** a job on `main` declares `production`, **Then** the reference resolves.
2. **Given** the same grant, **When** a job on another branch declares `production`, **Then** the reference is denied.
3. **Given** the same grant, **When** a job on `main` declares no environment, **Then** the reference is denied.
4. **Given** an environment rule with no allowed branches or tags, **When** Sofia saves it, **Then** it is rejected with an explanation.

---

### User Story 5 - Use leased credentials (Priority: P2)

A job references a dynamic credential, such as a temporary database login. Gitea obtains a lease for that job alone, renews it while the job runs, and releases it when the job ends for any reason.

**Why this priority**: Short-lived credentials are a main driver for pilots, but static secrets already deliver value.

**Independent Test**: Run a job longer than the initial lease period and confirm the credential keeps working, then confirm that the backend shows it revoked after the job ends.

**Acceptance Scenarios**:

1. **Given** a job that outlives the initial lease, **When** renewal is due, **Then** the lease is renewed and the credential remains valid.
2. **Given** a job that succeeds, fails, is cancelled, times out, or loses its runner, **When** Gitea marks it finished, **Then** its leases are released.
3. **Given** two jobs that reference the same dynamic credential, **When** both run, **Then** each receives its own credential.
4. **Given** Gitea restarts while a job holds a lease, **When** it comes back, **Then** the lease is still renewed and eventually released.

---

### User Story 6 - Operate and audit connections (Priority: P2)

Sofia sees whether each connection is healthy, and can disable or remove one in an incident. Mina reviews which jobs resolved which references and who changed what.

**Why this priority**: Needed to run the feature in production and pass the security review.

**Independent Test**: Make a backend unreachable, then disable its connection, and check the reported health, the effect on jobs, and the recorded events.

**Acceptance Scenarios**:

1. **Given** a backend that stops responding, **When** the next health check runs, **Then** the connection shows as unreachable with the time of the check and a general reason.
2. **Given** a connection in use, **When** Sofia disables or deletes it, **Then** new resolutions fail and Gitea releases its outstanding leases and passthrough tokens.
3. **Given** a job that used three references, **When** Ravi opens its summary, **Then** he sees each connection, path, and key, but no values.
4. **Given** audit recording is enabled, **When** a connection or grant changes or a reference is allowed or denied, **Then** an audit event is recorded without any secret material.

---

### User Story 7 - Let a tool talk to the backend directly (Priority: P3)

A tool in Ravi's job needs to read the backend itself. Sofia has enabled passthrough on the connection, so the job can request a short-lived token limited to what it was already granted.

**Why this priority**: It serves a narrower set of tools and hands a credential to the job, so it follows the safer mechanism.

**Independent Test**: Request passthrough in a job, read a granted path with the token, confirm an ungranted path is refused by the backend, and confirm the token stops working after the job.

**Acceptance Scenarios**:

1. **Given** passthrough is not enabled on a connection, **When** a job requests it, **Then** the request is denied.
2. **Given** passthrough is enabled, **When** a permitted job requests it, **Then** it receives a masked token limited to that job's granted paths.
3. **Given** a job holding a token, **When** the job ends, **Then** the token is revoked.
4. **Given** an untrusted run, **When** it requests passthrough, **Then** the request is denied.

### Edge Cases

- **Backend down, slow, or missing the path or key**: the job fails with a clear message. It never continues with an empty value and is not returned to the queue to retry forever. Other jobs keep being assigned.
- **Some references resolve and one fails**: the job fails, and leases already obtained for it are released.
- **Feature disabled on the instance**: references fail with a message saying so. Outstanding leases and tokens are released.
- **Repository renamed**: grants keep applying to it. A different repository that later takes the old name gains nothing.
- **Repository transferred or deleted**: its grants are removed, and it loses access under any "all repositories" grant.
- **Organization deleted**: its connections are deleted and their leases released.
- **Endpoint edited**: the stored credential must be entered again, so it cannot be redirected to another host.
- **Release or renewal fails**: Gitea retries. The lease expires by itself because lease periods are short.
- **Job re-run**: every check and resolution is performed again.
- **Reusable workflow from another repository**: grants of the calling repository apply, and only if the caller passes its secrets on (FR-012).
- **Rotation while a job runs**: a static value already delivered cannot be recalled. It is not refreshed within the job.
- **Backend returns a multi-line or oversized value**: every line is masked. Values over the size limit for stored secrets are rejected.
- **`SECRET_KEY` changed**: the connection reports that its credential cannot be read and must be entered again. References fail.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections

- **FR-001**: Org owners MUST be able to create, view, edit, disable, and delete connections under Org → Actions → Secret backends. Each has a name unique within the organization, a type, an endpoint, and an authentication method.
- **FR-002**: The first release MUST support HashiCorp Vault and AWS Secrets Manager.
- **FR-003**: Backend credentials MUST be encrypted at rest with the instance `SECRET_KEY`. They MUST be write-only: no page, API response, log, or error may return them.
- **FR-004**: Changing a connection's type or endpoint MUST require its credential to be entered again.
- **FR-005**: A connection MUST NOT use the Gitea server's own cloud or host identity. Only credentials or trust set up for that connection may be used.
- **FR-006**: The system MUST check each enabled connection's status endpoint periodically and on demand, and show the result and time. It MUST show only a general reason for failure, never the backend's response body.
- **FR-007**: Disabling or deleting a connection MUST block new resolutions immediately, discard its cached values, and start releasing its leases and passthrough tokens.

#### References

- **FR-008**: Workflows MUST be able to reference a secret by connection, path, and key in the form `secrets.ext('connection', 'path', 'key')`, wherever stored secrets can be used within a job.
- **FR-009**: The path MUST accept workflow context and inputs known before the job starts, including the `${{ … }}` form inside the path shown in the PRD. References to values known only while the job runs, or to other secrets, MUST be rejected with a clear message. The connection and key MUST be literal text.
- **FR-010**: Each substituted value MUST occupy exactly one path segment. The system MUST reject empty values, separators (including encoded ones), `.` and `..` segments, wildcards, and control characters.
- **FR-011**: Authorization MUST be decided on the final path, exactly as it will be sent to the backend.
- **FR-012**: A reference in a reusable or scoped workflow MUST be authorized as the repository in which the run takes place. A called workflow may use references directly only if every caller in the chain passes `secrets: inherit`. Otherwise a caller MUST be able to map a reference to a named secret explicitly.
- **FR-013**: Existing stored secrets and workflows that do not use external references MUST behave exactly as before.

#### Authorization and identity

- **FR-014**: Access MUST be denied by default. A reference is allowed only if a grant on that connection covers the repository, the environment (if limited), and the final path.
- **FR-015**: A grant MUST name its repositories (a selected list or all in the organization), its paths (exact, or everything below a prefix), and the backend role to use. It MAY be limited to one environment rule.
- **FR-016**: Creating a grant without a path MUST be rejected. A grant for all repositories MUST warn that it includes repositories created later.
- **FR-017**: Grants MUST follow the repository itself and not its name, and MUST be removed when it is deleted or leaves the organization.
- **FR-018**: An environment rule MUST list the allowed branches or tags, optionally requiring them to be protected. The system MUST check these against its own record of the run. Declaring an environment in a workflow MUST NOT be sufficient for access.
- **FR-019**: Every backend read MUST use a short-lived backend session specific to the acting repository and environment, so that the backend can both authorize and audit that identity. The identity MUST include a stable repository identifier.
- **FR-020**: A connection's Gitea-held credential MAY be used only to obtain such sessions, never to read secrets for a job. A connection whose authentication method cannot provide distinct sessions MUST NOT be enabled.
- **FR-021**: Grants and trust MUST be evaluated when the job starts, not when it is queued, and again for every re-run.
- **FR-022**: Only org owners, and site administrators under existing rules, may manage connections and grants. A job's own token MUST NOT be able to.

#### Resolution, caching, and rotation

- **FR-023**: References MUST be resolved when a job is assigned to a runner and before any step runs. Values MUST be delivered only to that job, using the existing secret delivery and masking so that current runners work unmodified.
- **FR-024**: If any reference cannot be resolved, the job MUST fail with a message identifying the reference and the general cause. The system MUST NOT substitute an empty or older value.
- **FR-025**: Backend calls MUST have a time limit, and a slow or failing backend MUST NOT delay the assignment of jobs that do not use it.
- **FR-026**: Resolved values and passthrough tokens MUST NOT be written to persistent storage, shared caches, logs, traces, or error messages.
- **FR-027**: The system MAY cache a static value in memory for at most the configured cache time (default 60 seconds, 0 disables caching). An entry MUST be usable only for the same connection, repository, environment, backend role, path, and key.
- **FR-028**: A cached value MUST be served only after the backend confirms, for the acting identity, that access is still allowed and the value is still current. If that cannot be confirmed, the value MUST be read again. If the backend is unreachable, the job MUST fail.
- **FR-029**: References MUST follow the latest version of a secret in the first release.

#### Untrusted runs

- **FR-030**: The system MUST treat a run as untrusted if it was caused by a fork pull request, an AGit pull request, or activity on such a pull request (including comments, reviews, and labels), or was started by another untrusted run. `pull_request_target` runs for such pull requests are included. If the origin cannot be determined, the run MUST be treated as untrusted.
- **FR-031**: Untrusted runs MUST be denied external secrets, leases, and passthrough before any backend contact. Approval or re-run by a trusted user MUST NOT change this.

#### Leases and passthrough

- **FR-032**: For dynamic credentials, the system MUST obtain a separate lease for each job, never cache or share it, and renew it only while the job is active and its grant and connection remain valid.
- **FR-033**: The system MUST release a job's leases and passthrough tokens when the job reaches any final state, retry failed releases, and continue this after a restart. Any stored lease identifier that could be used as a credential MUST be encrypted.
- **FR-034**: Removing a grant MUST stop renewal, and start release, of leases and tokens that depended on it.
- **FR-035**: Passthrough MUST be off by default and enabled per connection by an org owner. A job MUST request it explicitly.
- **FR-036**: A passthrough token MUST be limited by the backend to the job's granted paths, carry the identity in FR-019, be short-lived, and be masked. If the backend cannot enforce that limit, passthrough MUST be unavailable. The connection's own credential MUST never be given to a job.

#### Outbound calls

- **FR-037**: All backend traffic, including health checks, sign-in, renewal, and release, MUST obey the instance's outbound network policy and proxy settings. The policy MUST be applied to the actual destination on every connection, not only when the endpoint is saved.
- **FR-038**: Endpoints MUST use HTTPS with certificate verification, and MUST NOT contain embedded credentials. A private certificate authority may be supplied. Redirects to a different host MUST NOT be followed.

#### Observability, API, and rollout

- **FR-039**: The job summary MUST list each reference's connection, path, key, and outcome (read, cache hit, leased, passthrough, or denied). Paths MUST be shown only to users with write access to the repository's Actions.
- **FR-040**: Changes to connections and grants, and every resolution, denial, lease, and passthrough event, MUST go to Gitea's existing audit log when it is enabled. Events MUST identify the repository, job, connection, and path, and contain no secret material.
- **FR-041**: The API MUST offer the same management functions as the web interface under `/orgs/{org}/actions/secret-backends`, with the same permissions.
- **FR-042**: The feature MUST be off by default and controlled by `[actions] EXTERNAL_SECRETS`. When it is off, management is unavailable and references fail clearly.
- **FR-043**: The system MUST expose aggregate measures of connections in use, resolutions by outcome, cache hits, active leases, and failed releases, without paths or repository names.
- **FR-044**: User documentation MUST cover backend setup, grants, environment rules, and these limits: anyone who can run a workflow in a granted repository can use its grants, and a job can misuse a value it has received.

### Key Entities

- **Connection**: an organization's link to one backend. Has a name, type, endpoint, authentication method, encrypted credential, enabled state, passthrough setting, and latest health result.
- **Grant**: belongs to a connection. Names repositories, paths, a backend role, and optionally an environment rule.
- **Environment rule**: belongs to a connection. Has a name and the allowed branches or tags.
- **Reference**: a connection, path, and key written in a workflow. It becomes a final path when a job starts.
- **Lease**: a backend credential or passthrough token held for one job, with an expiry and a release state. The secret value is not part of the record.
- **Resolution record**: what a job asked for and the outcome, without the value. Kept as long as the job's run.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org owner with backend details at hand can create a connection and grant, and see a first job use a secret, in under 15 minutes using only the documentation.
- **SC-002**: In security testing, 100% of attempts to read an ungranted path, another repository's value, or a restricted environment's secret are denied.
- **SC-003**: Across every event type a fork contributor can cause, no secret values or backend credentials are obtained and no backend requests are made.
- **SC-004**: Every job that starts after a rotation or revocation completes in the backend sees the change; zero jobs receive a superseded value.
- **SC-005**: Every backend read made for a job can be matched to its repository, and environment where one applied, from the backend's own audit log.
- **SC-006**: With a healthy backend, external references add less than 2 seconds to job start for 95% of jobs with up to 10 references.
- **SC-007**: 99% of leases are released within 1 minute of the job ending. The rest expire without action within their lease period.
- **SC-008**: With a backend unavailable, jobs that do not use it start as quickly as before, and jobs that do fail with an actionable message within 1 minute.
- **SC-009**: Searches of Gitea's stored data, logs, and backups after a test run find no resolved values.
- **SC-010**: All three pilot organizations run at least one production workflow with no secrets copied into Gitea, and report no cross-repository, scope, or rotation incidents.

## Assumptions

### Deviations from the PRD

These need confirmation from Product and the security reviewer.

| PRD text | Decision | Reason |
|----------|----------|--------|
| 6.3: resolution uses the connection's identity, which may read whatever it is authorized to | Reads use a session specific to the repository and environment (FR-019, FR-020) | A shared identity contradicts G2 and G5. GitLab and GitHub both document per-job identity for Vault |
| 6.6: policy covers repositories and environments only | Grants also name paths and deny by default (FR-014, FR-015) | G2 requires that a job can never read a path it was not granted |
| 6.4: cache keyed by connection, path, and key; a hit skips the backend | Entries are kept separate per repository, environment, and role, and confirmed with the backend before use (FR-027, FR-028) | The PRD's key bypasses backend authorization between repositories (G3), and an unconfirmed hit can serve a revoked value for 60 seconds (G4). A hit now saves reading the value, not the whole call |
| 6.7: passthrough for any job that may use the connection | Off by default, and limited to the job's granted paths (FR-035, FR-036) | An unrestricted token bypasses G2. This also settles the PRD's open question |
| 6.1: URL validated when saved | Also enforced on every connection (FR-037) | A host can resolve to a different address later (G7) |
| 6.5 and 8: version pinning appears in both 1.29 and 1.30 | Latest only in 1.29, pinning in 1.30 (FR-029) | Its user experience is still an open question, and a pinned old version weakens rotation |
| 6.1: "AWS KMS/Secrets Manager" | Secrets Manager only | KMS manages keys and does not store secrets to be read by path |

### Other assumptions

- **Environments**: Gitea accepts the `environment` key in workflows but has no managed environments or protection rules. This feature therefore defines rules on the connection, and does not introduce general deployment environments.
- **Fork policy**: `pull_request_target` can receive stored secrets today. External secrets are deliberately stricter, with no opt-out in 1.29.
- **First cloud backend**: AWS Secrets Manager is chosen as the "one cloud backend". No pilot organization names a specific cloud backend in the PRD, so this should be checked with them. Azure Key Vault and GCP Secret Manager follow in 1.30.
- **Cache time**: 60 seconds is kept as the default, set by the instance administrator. Because hits are confirmed, this affects backend load and not rotation latency.
- **Ownership**: only organizations can have connections. Repositories owned by individual users and instance-wide connections are out of scope.
- **Trust within a repository**: anyone able to push a workflow to a granted repository can use its unrestricted grants. Environment rules with protected branches are the control for sensitive secrets.
- **Running jobs**: revocation cannot recall a static value that a job already holds. Backends with dynamic credentials close this gap.
- **Backend setup**: Dana configures roles, policies, and trust in the backend. Where a backend trusts Gitea's identity statements, it must be able to reach the Gitea instance or be given its public keys.
- **Proxy**: when an outbound proxy is configured, restricting the final destination is the proxy's responsibility, as it is elsewhere in Gitea.
- **Audit**: the audit log is off by default in Gitea. Resolution records in the job summary are kept regardless.
- **Dependencies**: existing Actions secret delivery and masking, workflow identity tokens, the outbound network policy, the audit log, and organization ownership checks.
- **Out of scope**: managing or writing secrets in a backend, replacing stored secrets, and use outside Actions.
- **Schedule**: feature freeze for 1.29 is 5 February 2027, and the security review is planned for the first quarter. Stories 1, 2, and 3 must ship together; the others may follow separately.
