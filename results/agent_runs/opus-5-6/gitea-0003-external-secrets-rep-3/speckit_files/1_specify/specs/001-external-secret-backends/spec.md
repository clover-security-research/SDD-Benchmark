# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: `001-external-secret-backends`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: PRD "External Secret Backends & Rotation for Actions", Draft v0.5 (21 November 2026), target release 1.29. An organization connects an external secret backend once, workflows reference secrets by path, and Gitea resolves them when a job starts, with short-lived leases and honoring rotation, so that secrets are not duplicated into Gitea.

Where the PRD's functional sections conflict with its goals (G1–G7), this specification follows the goals. Each such decision is listed under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Use a backend secret in a workflow (Priority: P1)

Sofia, an org owner, connects the organization's Vault and grants a repository access to specific secret paths. Ravi, who maintains that repository, references a secret by connection, path and key. When the job starts, it receives the current value, masked in logs. Nobody copied the secret into Gitea.

**Why this priority**: This is the core value. The grant is part of the story because a connection without path-level limits would be unsafe to ship even as a first slice.

**Independent Test**: Connect a test backend, grant one repository one path, and run a job on a trusted branch that references a secret there. Check that the job gets the value and that the value is stored nowhere in Gitea.

**Acceptance Scenarios**:

1. **Given** a connection `vault-prod` and a grant for repository A on `secret/data/payments`, **When** a trusted job in A references key `password` at that path, **Then** the job receives the current backend value and it appears masked in logs.
2. **Given** the same grant, **When** a job in A references `secret/data/billing`, **Then** Gitea refuses without contacting the backend and the job fails before its first step.
3. **Given** no grant for repository B, **When** a job in B makes the same reference as A, **Then** the job fails before its first step, even if a job in A resolved that reference moments earlier.
4. **Given** a path built from an input, **When** the input expands to a path outside the grant or contains a traversal such as `../`, **Then** the reference is refused.
5. **Given** a newly created connection with no grants, **When** any job references it, **Then** the reference is refused.
6. **Given** a user who is not an org owner, **When** they try to view, create, change or delete a connection or grant through the UI or API, **Then** they are denied.

---

### User Story 2 - Keep secrets away from untrusted contributors (Priority: P1)

Eli, an external contributor, opens a pull request from a fork that edits a workflow to reference a production secret, or tries to steer an existing workflow through a title, branch name or comment. Eli obtains neither a secret nor a backend credential.

**Why this priority**: Leaking production credentials to outsiders is the worst outcome for this feature. It must never be released without this protection.

**Independent Test**: Trigger workflows containing valid, granted references from each untrusted trigger type and check that the backend receives no request.

**Acceptance Scenarios**:

1. **Given** a granted repository, **When** a fork pull request triggers a job with a reference, **Then** nothing is resolved, the backend is not contacted, and the job fails with an explanation.
2. **Given** the same fork pull request, **When** a maintainer approves the run or re-runs it, **Then** references are still refused.
3. **Given** a workflow using `pull_request_target`, **When** a fork pull request triggers it, **Then** references are refused, although Gitea's own stored secrets keep their existing behavior.
4. **Given** a workflow triggered by issues or comments, **When** a user without write access to the repository triggers it, **Then** references are refused.
5. **Given** an untrusted trigger, **When** the job requests passthrough, **Then** no backend token is issued.

---

### User Story 3 - Rotation and revocation take effect immediately (Priority: P1)

Dana, who runs the backend, rotates or revokes a secret. Every job that starts afterwards gets the new value, or fails if the secret was revoked. Dana does not need to do anything in Gitea.

**Why this priority**: Stale copies are the reason teams reject mirrored secrets.

**Independent Test**: Run a job, rotate the secret, immediately run another job and compare values. Repeat with the secret revoked.

**Acceptance Scenarios**:

1. **Given** a job just resolved a reference, **When** the secret is rotated and another job starts one second later, **Then** the second job receives the new value.
2. **Given** a job just resolved a reference, **When** the secret or the job's backend authorization is revoked, **Then** the next job fails and no earlier value is used.
3. **Given** the backend is unreachable, **When** a job starts, **Then** it fails with a clear error instead of using an older value.
4. **Given** a completed job, **When** it is re-run after a rotation or a grant change, **Then** policy is checked again and values are read again.

---

### User Story 4 - The backend sees who is reading (Priority: P1)

Dana writes backend policies that distinguish repositories and environments, and reads the backend's audit log to see which repository, environment and run read a secret. Even if Gitea's grants are too wide, the backend can still refuse.

**Why this priority**: Without it, every read appears as "Gitea" and one mistake in Gitea exposes everything the connection can reach. Adding it later would require every organization to rebuild its backend policies.

**Independent Test**: Allow only repository A in the backend, grant both A and B in Gitea, and run both. Only A succeeds, and the backend audit log names each repository.

**Acceptance Scenarios**:

1. **Given** two repositories using one connection, **When** each resolves a secret, **Then** the backend's audit records attribute each read to the right repository, environment (if any) and run.
2. **Given** the backend authorizes only repository A, **When** repository B, granted in Gitea, makes the same reference, **Then** the backend refuses and B's job fails.
3. **Given** a workflow that can request its own identity token, **When** it presents that token to the backend, **Then** the token cannot be mistaken for the identity Gitea uses for resolution.

---

### User Story 5 - Restrict production secrets to an environment (Priority: P2)

Sofia allows production paths only for jobs in the `production` environment, running from protected branches or tags she names. A developer who can push a feature branch cannot reach them by writing `environment: production`.

**Why this priority**: Separates production from everyday CI. Repository and path grants already deliver usable value without it.

**Independent Test**: Create an environment-restricted grant for a protected branch and run the same job from that branch and from a feature branch.

**Acceptance Scenarios**:

1. **Given** a grant for environment `production` from protected branch `main`, **When** a job declaring `production` runs on `main`, **Then** the reference resolves.
2. **Given** the same grant, **When** a job declaring `production` runs on another branch, **Then** the reference is refused.
3. **Given** the same grant, **When** a job on `main` does not declare `production`, **Then** the reference is refused.
4. **Given** the same grant, **When** `main` is no longer protected, **Then** the reference is refused.

---

### User Story 6 - Short-lived leased credentials (Priority: P2)

An SRE uses a backend that issues a fresh credential per request. Each job gets its own, which stays valid while the job runs and is revoked when the job ends.

**Why this priority**: A key driver for design partners, building on basic resolution.

**Independent Test**: Run a job longer than the initial lease, confirm the credential keeps working, then confirm that it stops working after the job ends.

**Acceptance Scenarios**:

1. **Given** a dynamic secret, **When** two jobs reference it, **Then** each gets a separate lease and credential.
2. **Given** a job that outlasts its lease period, **When** the lease is renewable, **Then** it is renewed until the job ends.
3. **Given** a job that succeeds, fails, is cancelled, times out or loses its runner, **When** Gitea marks it finished, **Then** its leases are released.
4. **Given** Gitea restarts while a job holds a lease, **When** it is back, **Then** renewal and release continue.
5. **Given** an org owner removes a grant or connection, **When** running jobs hold leases under it, **Then** those leases are revoked.

---

### User Story 7 - Operate and audit connections (Priority: P2)

Sofia sees whether each backend is reachable. Mina, a security reviewer, sees who changed connections and grants and which jobs resolved or were refused which references. Ravi sees what his job resolved.

**Why this priority**: Needed for operation and security review, though resolution works without the views.

**Independent Test**: Change a connection, run one permitted and one refused job, and check the records.

**Acceptance Scenarios**:

1. **Given** a connection or grant change, **When** Mina opens the organization audit log, **Then** it shows who changed what, without any credential.
2. **Given** a permitted and a refused reference, **When** she reviews resolution records, **Then** both appear with repository, run, job, connection, path, key and outcome, and no value.
3. **Given** a public repository, **When** an anonymous visitor opens a run, **Then** the list of resolved references is not shown.
4. **Given** a backend becomes unreachable, **When** the next health check completes, **Then** the connection shows as unreachable with the time of the check.

---

### User Story 8 - Let a tool talk to the backend itself (Priority: P3)

Ravi uses a deployment tool with its own backend support. Sofia enables passthrough on his repository's grant, and the job receives a short-lived backend token limited to the paths of that grant.

**Why this priority**: Serves fewer users, carries the most risk, and has a workable alternative in ordinary references.

**Independent Test**: Enable passthrough on one grant, use the token to read a granted and a non-granted path, then try it again after the job ends.

**Acceptance Scenarios**:

1. **Given** a grant without passthrough, **When** a job requests it, **Then** the request is refused.
2. **Given** a grant with passthrough, **When** the job uses its token, **Then** granted paths are readable and all others are refused by the backend.
3. **Given** the job has ended, **When** the token is used, **Then** the backend rejects it.

### Edge Cases

- **Part of a job's references fail**: the job fails before its first step, receives no values, and any lease already obtained is released.
- **Slow or unavailable backend**: attempts are bounded in time. Other jobs keep being picked up and started.
- **Secret rotated or revoked while a job is running**: the job keeps the value it was given, because a delivered value cannot be recalled. Lease-based credentials stop working when the backend revokes them.
- **Lease cannot be renewed**, for example at the backend's maximum lifetime: the job continues, and its log and the resolution record say so.
- **Lease release fails**: it is retried until it succeeds or the lease expires in the backend.
- **Job claimed but never delivered to a runner**: its leases are released, and the next attempt resolves again.
- **Repository renamed**: grants follow it. A new repository that takes a freed name inherits nothing.
- **Repository transferred out of the organization or deleted**: its grants are removed and are not restored if it returns.
- **Connection deleted and recreated under the same name**: the new one starts without grants.
- **Backend endpoint changed**: the credential must be entered again, so that a stored credential cannot be sent to a new destination.
- **Endpoint name later resolves to a disallowed address, or redirects to one**: the call is blocked at the time it is made.
- **`SECRET_KEY` changed or stored credential unreadable**: resolution fails and the connection shows that the credential must be re-entered.
- **Feature turned off while connections exist**: references fail with a clear message, configuration is kept, and outstanding leases are still released.
- **Reference used where Gitea evaluates the workflow before the job starts**, such as a job condition or runner selection: rejected as invalid.
- **Pull request from a branch of the same repository**: trusted, because pushing the branch requires write access. Environment-restricted grants still do not apply.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections

- **FR-001**: Org owners MUST be able to create, view, edit, test, disable and delete backend connections under Org → Actions → Secret backends and through equivalent endpoints under `/orgs/{org}/actions/secret-backends`.
- **FR-002**: A connection MUST have a type, an endpoint, an authentication method and a name that is unique in the organization and cannot be changed. The first release MUST support HashiCorp Vault and AWS Secrets Manager.
- **FR-003**: Only org owners, and site administrators acting with their existing powers, MUST be able to view or manage connections and grants. API access MUST also respect existing token scopes and restrictions.
- **FR-004**: Endpoints MUST use HTTPS with certificate verification. A connection MAY carry a custom certificate authority; there MUST be no option to skip verification.
- **FR-005**: Backend credentials held by Gitea MUST be encrypted at rest with `SECRET_KEY` and MUST NOT be returned by the UI or API, written to logs or audit records, or sent to a runner.
- **FR-006**: Changing a connection's type or endpoint MUST require entering its credential again.
- **FR-007**: Gitea MUST check each enabled connection's reachability periodically (every 5 minutes by default) without sending credentials, and show the last status and time. The backend's response content MUST NOT be shown. An unreachable status alone MUST NOT block resolution.

#### Network safety

- **FR-008**: Every call to a backend, including health checks, connection tests, authentication, reads, lease operations and redirects, MUST comply with the instance's outbound network policy for the address actually contacted at the time of the call, not only when the connection is saved.
- **FR-009**: Connection errors shown to org owners MUST NOT reveal response content from, or details about, disallowed network destinations.

#### Access policy

- **FR-010**: Access MUST be denied unless a grant allows it. A grant MUST name a connection, a repository scope (all repositories in the organization, or a selected list), and one or more allowed backend paths. It MAY be restricted to environments.
- **FR-011**: Allowed paths MUST be exact, or use wildcards an org owner enters explicitly. A grant without paths MUST be rejected. "All repositories" MUST state in the UI that it includes repositories created later.
- **FR-012**: Grants MUST be tied to the repository itself rather than its name, and MUST apply only while the repository belongs to the connection's organization.
- **FR-013**: An environment-restricted grant MUST name the environments and the branches or tags from which they may be used. It MUST apply only when the job declares that environment and runs from a matching ref that is currently protected. The declared name alone MUST NOT confer access.
- **FR-014**: Policy MUST be checked for every reference in every job attempt, against the policy in force at that moment, before any backend contact.

#### References

- **FR-015**: A workflow MUST be able to reference a secret as `secrets.ext('<connection>', '<path>', '<key>')` wherever a job can use stored secrets while running.
- **FR-016**: A path MAY include workflow inputs, configuration variables, matrix values, the repository, the ref, the commit and the environment name, through the embedded form shown in the PRD (`'secret/data/${{ inputs.service }}'`) or standard expression functions. Other values, including event payload text and stored secrets, MUST be rejected when used directly in a path. Substituted text MUST never be evaluated again as an expression.
- **FR-017**: Policy MUST be evaluated on the fully expanded path, which MUST be exactly the path sent to the backend. Paths with traversal segments, empty segments, encoded separators, control characters, or query or fragment parts MUST be refused.
- **FR-018**: The connection name and key MUST be written literally in the workflow, so that a reader can tell which backend a workflow uses.
- **FR-019**: References in a reusable workflow MUST be evaluated for the repository in which the run takes place, never the repository that hosts the workflow. They MUST resolve only when every caller in the chain passes `secrets: inherit`, consistent with stored secrets.
- **FR-020**: References MUST follow the latest version of a secret. An attempt to pin a version MUST produce a clear "not supported" error.

#### Untrusted triggers

- **FR-021**: Gitea MUST NOT contact a backend, resolve a reference or issue a token for a run that is untrusted. A run is untrusted if any of these is true:
  - its event concerns a pull request from a fork, or one created without pushing a branch to the repository (AGit), whatever the event type, including `pull_request_target`, comments and reviews;
  - it was triggered by a user who lacks write access to the repository's code, except for events Gitea generates itself, such as schedules;
  - it was started by another untrusted run;
  - its trust cannot be determined.
- **FR-022**: Approving or re-running an untrusted run MUST NOT make it trusted.

#### Resolution and identity

- **FR-023**: References MUST be resolved when a job is started by a runner, not when it is queued. Only references contained in that job MUST be resolved.
- **FR-024**: Every read MUST use a short-lived identity specific to the job. It MUST let the backend's own policy and audit distinguish the repository, the environment verified under FR-013, and the run.
- **FR-025**: A long-lived credential stored on a connection MUST be used only to obtain that per-job identity, limited to the paths the job is granted, and MUST NOT itself be used to read secrets. A connection whose backend configuration cannot provide this MUST fail its connection test and MUST NOT be usable.
- **FR-026**: The identity Gitea presents for resolution MUST be distinguishable by the backend from any identity token a job can request for itself, and MUST never be available to the job.
- **FR-027**: If any reference is refused or cannot be resolved, the job MUST fail before its first step. A reference MUST NOT silently become an empty value.
- **FR-028**: Failure messages visible in a run MUST identify the reference as written in the workflow and give a general reason. They MUST NOT include values, the expanded path or backend responses, and MUST NOT reveal whether an ungranted connection or path exists.
- **FR-029**: Temporary backend failures MUST be retried for at most 30 seconds in total per job. Waiting for a backend MUST NOT delay the start of jobs that do not use it.
- **FR-030**: A job MAY contain up to 100 distinct references, each value being at most 64 KiB. Exceeding a limit MUST fail the job with a message naming the limit.

#### Protection of values

- **FR-031**: Resolved values and passthrough tokens MUST be delivered only to the job attempt they were resolved for, and MUST NOT be stored by Gitea in its database, files, caches, queues or logs.
- **FR-032**: Resolved values and passthrough tokens MUST be masked in job logs like stored secrets, including each line of a multi-line value.
- **FR-033**: Resolved values MUST NOT be reused across jobs, attempts, repositories or environments. Identical references within one job MUST cause only one read.
- **FR-034**: Gitea MUST limit simultaneous requests per connection, so that a burst of jobs does not overload a backend.

#### Leases

- **FR-035**: For leased credentials, Gitea MUST obtain a separate lease per job, renew it while the job runs where the backend permits, and release it when the job ends for any reason, including cancellation, timeout, loss of the runner and failed delivery.
- **FR-036**: Renewal and release MUST survive a Gitea restart and MUST work when several Gitea processes share the workload. What is kept for this purpose MUST be protected like a credential, MUST NOT include the secret value, and MUST be removed once the lease has ended.
- **FR-037**: Disabling or deleting a connection, or removing a job's grant, MUST take effect for all new resolutions immediately and MUST trigger revocation of leases and passthrough tokens that running jobs hold under it.

#### Passthrough

- **FR-038**: Passthrough MUST be off by default and enabled per grant by an org owner. A job MUST request it explicitly, and all rules on policy, trust, identity and masking MUST apply.
- **FR-039**: A passthrough token MUST be read-only and limited by the backend to the paths of the job's passthrough-enabled grants. It MUST NOT be the connection's own credential, MUST NOT be able to outlive the job by more than 5 minutes even if release fails, and MUST be revoked when the job ends. If the backend cannot enforce these limits, passthrough MUST be unavailable for that connection.

#### Observability

- **FR-040**: Creation, change, test, disabling and deletion of connections and grants MUST be recorded in the organization's audit log with the acting user and without credentials.
- **FR-041**: Every resolution, refusal, lease event and passthrough issue MUST be recorded with time, repository, environment, run, job, connection, path, key, outcome and backend version where available, never with a value. Org owners MUST be able to view these records.
- **FR-042**: The job summary MUST list the references the job resolved, visible only to users with write access to the repository.
- **FR-043**: Site administrators MUST be able to see totals for organizations using backends, references resolved, refused and failed, backend response time, and active and unreleased leases, without secret names or paths.

#### Rollout

- **FR-044**: The feature MUST be off by default and controlled by `[actions] EXTERNAL_SECRETS`. While off, its pages and endpoints MUST be unavailable, references MUST fail clearly, and existing workflows and stored secrets MUST behave exactly as before.
- **FR-045**: User documentation MUST cover connecting each supported backend with least-privilege backend policies, grants and environments, untrusted triggers, and what rotation does and does not affect.

### Key Entities

- **Connection**: an organization's link to one backend. Has a name, type, endpoint, authentication method, protected credential (if any), enabled state and last health status.
- **Grant**: permission for repositories to use a connection. Has a repository scope, allowed paths, optional environment rules and a passthrough setting. A connection has many grants.
- **Environment rule**: part of a grant. Pairs an environment name with the branches or tags allowed to use it.
- **Secret reference**: a connection, path and key named in a workflow. It has no stored value.
- **Job identity**: the short-lived identity under which a job's secrets are read, carrying repository, verified environment and run.
- **Lease**: a time-limited credential or token issued to one job attempt. Has an expiry and a state (active, released, release pending, expired), never a value.
- **Resolution record**: the audit trail of one resolution, refusal, lease event or passthrough issue.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org owner with a prepared backend can connect it, grant a repository and see a job use the secret within 15 minutes, using only the documentation.
- **SC-002**: 100% of jobs that start after a rotation or revocation completes in the backend get the new value or fail. None get the old value.
- **SC-003**: In security testing across repositories, environments, paths and jobs, no job obtains a secret it was not granted.
- **SC-004**: In security testing across all supported trigger types, untrusted runs cause zero backend requests and receive zero secrets or tokens.
- **SC-005**: 100% of reads in the backend's audit log can be traced to a repository and run without consulting Gitea's records.
- **SC-006**: Searching Gitea's database, files and logs after a test run finds no resolved value or passthrough token.
- **SC-007**: With a healthy backend, 95% of jobs with up to 10 references start no more than 5 seconds later than the same job without them.
- **SC-008**: While one backend is unavailable, jobs not using it start as quickly as before.
- **SC-009**: At least 99% of leases are released within 1 minute of the job ending while the backend is reachable. None is renewed after its job ended.
- **SC-010**: Every attempt to direct a connection at a disallowed network destination, including by redirect or a later address change, is blocked.
- **SC-011**: The three pilot organizations (Aether Payments, Halvorsen Robotics, Beacon Health Co-op) each run a production workflow without mirroring the secrets it uses into Gitea.

## Assumptions

### Decisions that depart from the PRD

These need confirmation from Product, Actions and Security before release. The specification is complete without further input.

| PRD | Conflict or gap | Decision |
|-----|-----------------|----------|
| 6.4, 6.5: values cached for 60s by connection + path + key | A cached value can be served after rotation or revocation (G4), and to a repository the backend would refuse (G3, G5). | No reuse across jobs. Load is limited by one read per job and a per-connection request limit. This also answers the open question on the cache TTL, and removes the cache hit ratio metric. |
| 6.3: resolution uses the connection's identity | Every read looks the same to the backend (G5). | Per-job identity. Stored credentials such as Vault AppRole only bootstrap it. |
| 6.6: policy selects repositories and environments only | Any permitted repository could read every path the connection reaches (G2). | Grants must list allowed paths. |
| 6.6: `environment-restricted` | Gitea has no managed environments today. A job's `environment:` is free text, so anyone who can push could claim `production`. | Grants tie the environment name to protected branches or tags. A general environments feature is out of scope. |
| 6.7: passthrough for any job that may use the connection | Gives the job everything the connection can read (G2). | Opt-in per grant, limited to granted paths. This answers the open question on opt-in. |
| No requirement for G6 | The PRD states the goal but no behavior. Stored secrets are currently available to `pull_request_target` runs from forks. | References are stricter than stored secrets: refused for all untrusted runs. Stored secrets are unchanged. |
| 6.1: URL validated when saved | An address can change later (G7). | Network policy applies to every call. |
| 6.5 and 8: version pinning | Section 6.5 includes it, while the rollout plan puts version policy in 1.30. | Latest version only in 1.29. |
| 6.1: "AWS KMS/Secrets Manager" | KMS manages keys and does not store secrets by path. | AWS Secrets Manager is the 1.29 cloud backend. KMS, Azure Key Vault and GCP Secret Manager are out of scope for this release. |
| 6.5: re-resolve when a lease ends | A running job's values cannot be replaced. | Leases are renewed during the job. Values are read again only by a new job or attempt. |
| 6.8: job summary lists references | Runs in public repositories are visible to everyone, and paths reveal infrastructure. | List visible to users with write access only. |

### Other assumptions

- Connections belong to organizations only. Personal accounts, individual repositories and the whole instance cannot own one.
- Repository write access is the trust boundary: anyone who can push to a repository can use its grants that are not environment-restricted. The documentation will say so.
- A workflow that deliberately sends a secret elsewhere, or saves it in an artifact or job output, is outside what Gitea can prevent, as with stored secrets.
- Runners are trusted with the values of the jobs they run, as today.
- Passing an individual external reference through a reusable workflow's `secrets:` mapping is left for a later release.
- The backend is reachable from the Gitea server, and its administrators can configure it to trust Gitea and to define policies per repository.
- Backends are the authority on when a rotation or revocation has completed, including any replication delay of their own.
- Existing capabilities are reused: organization ownership, protected branches and tags, job identity tokens, the outbound network policy, secret encryption, log masking and the audit log.
- If a runner version cannot support external references, the job fails with a message that says so.
- Audit records follow the instance's existing audit retention. Limits and intervals given here are defaults chosen for this specification.
- Prior art: GitLab and GitHub both have jobs authenticate to Vault with a per-job identity token bound to claims such as the project or repository, and GitLab fails the job if a secret is missing. This specification follows both patterns.
- The security review scheduled for Q1 must be completed before the feature is enabled for pilot organizations.
