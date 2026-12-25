# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Deployment Environments & Approval Gates (tracking issue go-gitea/gitea#19700) — named deployment targets for Actions workflows with environment-scoped secrets and variables, required-reviewer approval, wait timers, branch policies, external gates, a complete audit trail, break-glass, and an API."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Environment-scoped secrets (Priority: P1)

Ravi, a repository admin, creates `staging` and `production` environments, each with its own secrets and variables. A job that declares `environment: production` receives the production secrets, only once that environment's gates have passed. A job targeting `staging` never sees production values, and a job with no environment sees neither.

**Why this priority**: Secret isolation is the main driver for the design partners and the foundation every other story builds on.

**Independent Test**: Define the same secret name with different values in two environments plus a repository secret, run one job per target, and confirm each job sees only its own value.

**Acceptance Scenarios**:

1. **Given** `production` has secret `DB_PASSWORD` and `staging` has none, **When** a job targeting `staging` runs, **Then** `DB_PASSWORD` is not available to it.
2. **Given** an environment with no protection rules, **When** a job targets it, **Then** the job proceeds and receives that environment's secrets and variables.
3. **Given** an environment with protection rules, **When** a job targets it, **Then** no environment secret is exposed until every rule is satisfied.
4. **Given** an environment secret is stored, **When** any user (including a repository admin) views the environment, **Then** the value is never shown; it can only be replaced or removed.

---

### User Story 2 - Required-reviewer approval (Priority: P1)

Sofia is named as a required reviewer for `production`. When Dana's workflow reaches a production job, the run pauses and Sofia is notified. She sees the commit, the workflow, and the changes since the last successful production deployment, then approves or rejects. Once the required number of approvals is reached, the job runs.

**Why this priority**: Gives the named, recorded human approval auditors ask for.

**Independent Test**: Configure one reviewer, trigger a run, verify it pauses, approve as the reviewer, verify it proceeds; repeat with rejection.

**Acceptance Scenarios**:

1. **Given** `production` requires 1 approval, **When** a run reaches it, **Then** the run is held awaiting approval and configured reviewers are notified.
2. **Given** `production` requires 2 approvals, **When** one reviewer approves, **Then** the run remains held until a second distinct reviewer approves.
3. **Given** a pending run, **When** a reviewer rejects it, **Then** the run does not proceed and the rejection is recorded with the reviewer and time.
4. **Given** Dana triggered the run and is also a listed reviewer, **When** she tries to approve it, **Then** the approval is refused; her approval never counts toward the required number.
5. **Given** a person who is a listed reviewer but lacks write access to the repository, **When** they try to approve, **Then** it is refused.
6. **Given** several runs are pending for an environment, **When** a reviewer selects multiple from the environment's page and approves, **Then** each is approved individually and recorded individually, and the reviewer sees each run's commit and changes before confirming.

---

### User Story 3 - Complete audit trail (Priority: P1)

Mina, an auditor, filters the audit log by the environment event family and, from the log alone, determines for any deployment who approved it, when, which commit it deployed, and which gates were passed.

**Why this priority**: Auditable approval is a primary goal and the reason several partners are piloting.

**Independent Test**: Perform a full lifecycle (create environment, add secret, run, approve, complete, delete), then confirm every step appears in the log with actor, environment, repository, commit (where applicable) and time.

**Acceptance Scenarios**:

1. **Given** any environment or deployment event listed in FR-030, **When** it happens, **Then** an audit entry is written with actor, environment, repository, commit SHA (for deployment events) and timestamp.
2. **Given** a deployment finished, **When** Mina reads the log, **Then** she can see the approvers, any gate results, any break-glass use, and the exact commit, without consulting anything else.
3. **Given** an approval, rejection, gate decision or break-glass action, **When** it is performed, **Then** its audit entry is created in the same operation, so the action cannot succeed without a record.
4. **Given** an audit entry exists, **When** any user, including an administrator, uses the product's interfaces, **Then** there is no way to edit or delete it individually.

---

### User Story 4 - Wait timers and branch policies (Priority: P2)

Ravi configures `production` with a 10-minute soak and restricts it to `main` and `release/*`. Runs from other branches or tags never reach the approval stage; runs from allowed branches wait out the timer before proceeding.

**Why this priority**: Commonly requested, but each is a smaller increment over the core gate.

**Independent Test**: Set a short timer and a branch rule; run from an allowed and a disallowed branch.

**Acceptance Scenarios**:

1. **Given** a wait timer of N minutes, **When** a run reaches the environment, **Then** it does not proceed before N minutes have elapsed, even if all approvals are in.
2. **Given** a branch policy allowing `main` and `release/*`, **When** a run from `feature/x` targets the environment, **Then** it is refused with a clear reason and no secrets are exposed.
3. **Given** a branch policy, **When** a run from a matching tag or glob match targets it, **Then** it is evaluated normally.

---

### User Story 5 - Safe re-runs (Priority: P2)

A deploy step fails for a transient reason. Dana re-runs it without waking Sofia, provided the re-run is for the exact same approved commit and workflow content. If anything differs, or the approval is no longer valid, approval is requested again.

**Why this priority**: Reduces approval fatigue, but must not become a way around the gate.

**Independent Test**: Approve a run, fail it, re-run unchanged (proceeds), then re-run after the workflow content or commit differs (held again).

**Acceptance Scenarios**:

1. **Given** an approved run whose job failed, **When** it is re-run for the same commit and unchanged workflow definition within the approval's validity window, **Then** it proceeds without new approval and the re-run is audited, linked to the original approvals.
2. **Given** an approved run, **When** a re-run would use a different commit, a changed workflow definition, or a different environment, **Then** new approval is required.
3. **Given** an approved run, **When** the environment's rules were tightened since the approval, **Then** the re-run is evaluated against the current rules.

---

### User Story 6 - External approval gate (Priority: P2)

Aether Payments' environment has a gate URL pointing at their change-management service. When a run reaches the environment, Gitea notifies that service and holds the run. The service later reports approved or rejected, which releases or rejects the run.

**Why this priority**: Key for one partner segment; ships after the core gates (rollout 1.29).

**Independent Test**: Point the gate at a test receiver, verify notification contents, report a decision using the issued credential, and verify forged or replayed decisions are refused.

**Acceptance Scenarios**:

1. **Given** an environment with a gate URL, **When** a run reaches it, **Then** Gitea sends a notification containing run, environment, commit, and actor, and holds the run.
2. **Given** a held run, **When** the external system reports a decision using the credential issued for that specific run and gate, **Then** the run is released or rejected and the result is audited.
3. **Given** a decision report with a missing, wrong, expired, or other-run credential, **When** it is received, **Then** it is refused, the run is unaffected, and the attempt is audited.
4. **Given** a decision was already recorded for a run's gate, **When** another is reported, **Then** it is refused.
5. **Given** a gate URL that points to an address the instance's outbound restrictions forbid (e.g. internal network addresses), **When** the run reaches the environment, **Then** no request is made and the gate fails closed (the run is not released); the failure is audited and visible.
6. **Given** the external system never responds, **When** the gate's response deadline passes, **Then** the run is rejected as timed out.

---

### User Story 7 - Organisation-shared environments (Priority: P3)

An organisation defines a shared `eu-prod` environment that its repositories inherit, so 40 repositories don't each configure it.

**Why this priority**: Convenience for large organisations (rollout 1.29).

**Independent Test**: Define an org environment; target it from a repository with no local definition.

**Acceptance Scenarios**:

1. **Given** an org environment and no repository environment of that name, **When** a job targets the name, **Then** the org definition (secrets, rules) applies.
2. **Given** both exist with the same name, **When** a job targets it, **Then** the repository's definition is used.
3. **Given** an org environment with required reviewers, **When** a repository inherits it, **Then** reviewers must still hold write access to that repository to approve there.

---

### User Story 8 - Break-glass (Priority: P3)

During an incident, an instance administrator forces a held deployment to proceed because approvers are unreachable. The action requires a stated reason, is clearly marked as a bypass in the run and in the audit log, and notifies the environment's reviewers.

**Why this priority**: Operationally necessary only for incidents (rollout 1.29), but must be accountable.

**Independent Test**: As admin, break-glass a held run with a reason; confirm it proceeds and the audit shows actor, reason, and which gates were bypassed. Confirm non-admins cannot.

**Acceptance Scenarios**:

1. **Given** a held run, **When** a non-admin (including a repository admin) attempts break-glass, **Then** it is refused.
2. **Given** a held run, **When** an instance admin invokes break-glass with a reason, **Then** the run proceeds, and each bypassed gate is listed in the audit entry together with the reason.
3. **Given** a break-glass without a reason, **Then** it is refused.
4. **Given** a break-glass has occurred, **Then** the deployment history displays it distinctly from a normal approval, and reviewers are notified.

---

### User Story 9 - API access (Priority: P3)

Automation and auditors' tooling can list environments and their rules, list pending deployments, approve or reject them, and read deployment history (commit, environment, approvers, result), subject to the same permissions and restrictions as the web UI.

**Independent Test**: Exercise each endpoint with admin, write, read, and unauthenticated identities.

**Acceptance Scenarios**:

1. **Given** a user who could not approve through the UI, **When** they attempt through the API, **Then** it is refused identically.
2. **Given** deployment history, **When** it is read, **Then** each deployment lists commit, environment, approvers, break-glass use if any, and result.
3. **Given** environment secrets, **When** read through the API, **Then** only names and metadata are returned, never values.

---

### Edge Cases

- **Fork pull requests (Eli)**: Runs from forks by contributors without write access never receive environment secrets and cannot target a protected environment; the existing fork-approval step does not substitute for environment approval.
- **Untrusted triggers**: A workflow change on a branch or pull request cannot gain access to an environment the branch policy forbids; environment resolution never relaxes existing restrictions on what a run may access.
- **Any workflow may name any environment**: Naming a protected environment never bypasses its rules; only the environment's own rules decide, regardless of who authored the workflow or which workflow file names it.
- **Environment not found**: A job naming a nonexistent environment fails with a clear message rather than silently running without isolation. [Assumption A2]
- **Environment deleted or renamed while runs are pending**: Pending runs are rejected, not released; audited.
- **Reviewer removed mid-approval**: Approvals already given stay valid and recorded; the removed person can no longer approve. If remaining eligible reviewers cannot meet N, the environment admin is warned at configuration time and the run stays held until rules are changed or the run is cancelled.
- **Rules changed while a run is pending**: Pending runs are re-evaluated against current rules; a loosened rule never retroactively approves silently without an audit entry.
- **Approval after the commit changes**: Approvals apply to a specific commit and workflow content; they do not carry over to different content.
- **Concurrent decisions**: Two approvals racing to reach N result in a single release; duplicate approvals by the same person count once.
- **Approver is a member of several listed teams and also listed individually**: Counted once.
- **Run cancelled while held**: Gates are abandoned, the cancellation is audited, and any later gate callback is refused.
- **Gate notification fails (network error or non-success)**: Fails closed and is visible to reviewers and admins; may be retried by a repository admin.
- **Feature disabled**: With the feature flag off, the `environment:` key behaves as before and no environment secrets are injected. [Assumption A1]
- **Audit unavailable**: If the audit record for a gate-affecting action cannot be written, the action fails rather than proceeding unrecorded.
- **Wait timer plus approvals**: Both must be satisfied, independent of order.

## Requirements *(mandatory)*

### Functional Requirements

**Environments and secrets**

- **FR-001**: Repository admins MUST be able to create, edit, and delete environments, each with a unique name within its scope, an optional URL, secrets, variables, and protection rules.
- **FR-002**: Organisation owners MUST be able to define environments that all repositories in the organisation inherit; a repository-level environment of the same name takes precedence.
- **FR-003**: Environment secrets MUST be available only to jobs that declare that environment and only after all its protection rules are satisfied.
- **FR-004**: Environment secrets MUST be write-only for all users, including admins and the API. [Assumption A5]
- **FR-005**: Environment secrets and variables MUST take precedence over repository- and organisation-level secrets and variables of the same name for jobs targeting that environment.
- **FR-006**: A job naming an environment that cannot be resolved MUST fail with a clear message.

**Gating**

- **FR-010**: A job declaring `environment: <name>` MUST resolve the environment by name (repository first, then organisation); with no protection rules it proceeds; with rules it is held until all rules are satisfied.
- **FR-011**: Naming an environment MUST NOT in itself grant access; each run's eligibility is decided by that environment's rules, never by who authored or which file declares the workflow.
- **FR-012**: Runs that do not already have access to repository secrets (e.g. fork pull requests from users without write access) MUST NOT receive environment secrets or approve-bypass.
- **FR-013**: Branch and tag policies MUST be evaluated before approval is requested; a non-matching run MUST be refused with a clear reason. An environment with no branch policy allows all refs.
- **FR-014**: A wait timer MUST hold the run for the configured duration, and be satisfied in addition to (not instead of) other rules.
- **FR-015**: All of an environment's rules MUST be satisfied before secrets are injected; release by any single rule MUST NOT bypass the others (except break-glass, FR-040).

**Approvals**

- **FR-020**: An environment MAY list required reviewers (named users and/or teams) and a minimum approval count N (default 1, between 1 and 6).
- **FR-021**: Only a listed reviewer (directly or by team) who holds write access to the repository MAY approve or reject.
- **FR-022**: The person who triggered the run MUST NOT be able to approve it, and the same person MUST count at most once toward N. If this makes N unattainable for a given trigger, the run remains held. [Assumption A3]
- **FR-023**: Approvals and rejections MUST be bound to the specific run, commit, and workflow content they were given for. A single rejection ends the run.
- **FR-024**: The approval view MUST show the commit, workflow, and the changes since the last successful deployment to that environment.
- **FR-025**: Reviewers MUST be notified when a run awaits their approval.
- **FR-026**: Bulk approval from the environment page MUST apply the same rules, evidence, and recording as individual approval, per run.
- **FR-027**: Removing a reviewer MUST NOT invalidate approvals already given; removed reviewers cannot approve further.
- **FR-028**: A held run MUST be bounded: if no decision is made within 30 days it is rejected as expired. [Assumption A6]

**Audit**

- **FR-030**: The system MUST write an audit entry for: environment create/update/delete, secret add/update/remove, variable changes, protection-rule changes, deployment start, approval, rejection, gate request, gate result (including refused callbacks), re-run release, expiry, cancellation, break-glass, and deployment completion.
- **FR-031**: Each entry MUST include actor (or the external system identity), environment, repository, commit SHA where relevant, outcome, and time; entries MUST be filterable by an environment event family.
- **FR-032**: Audit entries for gate-affecting actions MUST be recorded atomically with the action (see Edge Cases: Audit unavailable).
- **FR-033**: Audit entries MUST NOT contain secret values or gate credentials.
- **FR-034**: Audit entries MUST NOT be editable or deletable through any product interface; they MUST follow the existing audit log's integrity and retention behaviour.

**Re-runs**

- **FR-035**: Re-running a failed job whose run was approved MAY proceed without new approval only if the commit, workflow content, and environment are unchanged and the approval is within 24 hours. Otherwise normal gating applies. [Assumption A4]
- **FR-036**: Re-run releases MUST be audited and linked to the original approvals.

**External gates**

- **FR-050**: An environment MAY define one external gate URL; on reaching the environment Gitea MUST send a notification (run, environment, commit, actor) and hold the run.
- **FR-051**: The gate request MUST be subject to the instance's outbound request restrictions (host allow/block rules), no less strictly than webhooks; it MUST NOT reach addresses those restrictions forbid.
- **FR-052**: Each held gate MUST issue an unguessable, single-purpose credential bound to that run and gate; the external system MUST present it to report a decision. Run IDs alone MUST NOT suffice.
- **FR-053**: Credentials MUST expire, be single-use, and be invalidated when the run is cancelled, rejected, or released.
- **FR-054**: Decision reports MUST be accepted only for runs currently held at that gate; all other reports MUST be refused and audited.
- **FR-055**: A gate that does not respond within its deadline (default 7 days, admin configurable) MUST reject the run.
- **FR-056**: Gate failures MUST fail closed.

**Break-glass**

- **FR-040**: Only instance administrators MAY force-release a held run, and MUST supply a reason.
- **FR-041**: Break-glass MUST list the gates it bypasses in the run record and audit entry, mark the deployment as bypassed in history, and notify the environment's reviewers.
- **FR-042**: Break-glass MUST NOT reveal secrets, nor bypass the branch policy of the environment. [Assumption A7]

**API**

- **FR-060**: The API MUST expose environments, protection rules, pending deployments, approve/reject, and deployment history (commit, environment, approvers, break-glass, result), authorised identically to the UI.
- **FR-061**: API responses MUST never include secret values or gate credentials.

**Availability**

- **FR-070**: The whole feature MUST be controlled by an instance-level setting, off by default. [Assumption A1]
- **FR-071**: Delivery MAY be phased (core gating first; external gates, org environments, history API, and break-glass next), but no phase may expose a less-restricted version of a rule introduced later.

### Key Entities

- **Environment**: Named deployment target within a repository or organisation; has URL, secrets, variables, protection rules.
- **Protection Rules**: Required reviewers and count, wait timer, branch/tag policy, optional external gate.
- **Environment Secret / Variable**: Name-value pair scoped to one environment; secret values are write-only.
- **Deployment**: One run's attempt to target an environment; commit, workflow content identity, requester, state, result.
- **Approval / Rejection**: A reviewer's recorded decision on a specific deployment, with actor and time.
- **Gate Request / Result**: Notification sent to the external system, its credential, and the reported decision.
- **Break-glass Record**: Admin override with reason and bypassed gates.
- **Audit Entry**: Immutable record of an event in the environment family.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In testing, 100% of jobs targeting an environment see only that environment's secrets; 0 secrets from another environment are ever exposed.
- **SC-002**: 100% of deployments to an environment with required reviewers have a matching recorded approval (or break-glass record) by a person other than the requester.
- **SC-003**: An auditor can answer "who approved this deployment, when, and which commit" for any deployment in under 2 minutes using only the audit log.
- **SC-004**: 0 environment-scoped actions can succeed without a corresponding audit entry.
- **SC-005**: 100% of unauthorised attempts (non-reviewers, requesters, forks, forged/replayed gate decisions, non-admin break-glass) are refused and, for gate-related attempts, recorded.
- **SC-006**: A repository admin can set up a production environment with a reviewer, a secret, and a branch rule in under 10 minutes.
- **SC-007**: A reviewer can approve a pending deployment, with its changes visible, in under 1 minute; a batch of 10 in under 5 minutes.
- **SC-008**: Releases occur within 1 minute of the last rule being satisfied (excluding configured wait time).
- **SC-009**: Among pilot teams, the share of production deployments passing through a gate approaches 100% for repositories defining `production`.

## Assumptions

- **A1**: Controlled by an instance setting that defaults to off in the first release; with it off, behaviour is unchanged.
- **A2**: Unresolved environment names fail the job rather than running unscoped, to avoid silently running without intended isolation.
- **A3**: Self-approval is blocked because G6 requires genuine independent review; a single-person team must add a second reviewer or use break-glass.
- **A4**: Re-run approval validity window is 24 hours and tied to identical commit and workflow content, chosen to satisfy the PRD's re-run goal without letting a stale approval authorise changed code.
- **A5**: Open question on secret visibility resolved as write-only (least exposure).
- **A6**: Held runs expire after 30 days to avoid permanent pending state; both this and the gate deadline are defaults.
- **A7**: Break-glass bypasses approvals, timers, and external gates, but not branch policy, and is a last resort that is always attributable.
- **A8**: Per-environment OIDC subject claims are out of scope; deferred.
- **A9**: Reviewer removal semantics (PRD open question): existing approvals stand; see Edge Cases.
- **A10**: The PRD's stance that any workflow may name any environment is retained for naming, but naming grants nothing; gating is enforced by environment rules (FR-011, FR-012).
- **A11**: The PRD's exemption of gate URLs from outbound restrictions is not adopted (FR-051); instances that need internal gate hosts add them to the existing allow-list.
- **A12**: Deployment orchestration, rollback automation, a change-management product, infrastructure provisioning, and canary helpers are out of scope.
- **A13**: Existing audit log, notification, permission, team, and fork-approval capabilities are reused.
- **A14**: Approvals are bulk-capable but never anonymous or blanket: each run's approval is individually recorded.
