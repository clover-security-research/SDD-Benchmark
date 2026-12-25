# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Deployment Environments & Approval Gates (Draft v0.3). Named deployment targets for Actions workflows that carry their own secrets, variables and protection rules (required reviewers, wait timers, branch policies, external gates), with a complete audit trail, an API, and an administrator break-glass control."

## User Scenarios & Testing *(mandatory)*

Terms used below: a **deployment** is one job's attempt to run against one environment at one commit. A deployment is **held** while its environment's protection rules are not yet satisfied (shown to users as `awaiting_approval`), and **released** when they all are.

### User Story 1 - Environment-scoped secrets (Priority: P1)

Ravi, a repository admin, creates `staging` and `production` environments and attaches the production database password to `production` only. Dana's workflow has one job that declares `environment: staging` and another that declares `environment: production`. Each job receives only the secrets and variables of the environment it declares, and only once that environment's protection rules are satisfied.

**Why this priority**: Per-environment secret isolation is the most common audit finding among design partners and the foundation every other story builds on.

**Independent Test**: Create two environments with differently valued secrets of the same name, run a workflow with one job per environment plus one job with no environment, and confirm each job sees exactly its own environment's values and the third job sees neither.

**Acceptance Scenarios**:

1. **Given** a `production` environment with a secret and no protection rules, **When** a job declaring `environment: production` runs, **Then** the job can read that secret and a deployment is recorded.
2. **Given** the same repository, **When** a job that declares `staging` or no environment runs in the same workflow run, **Then** it cannot read any `production` secret or variable.
3. **Given** a `production` environment with protection rules, **When** a job declaring it is held, **Then** no `production` secret or variable is available to anything in the run until the deployment is released.
4. **Given** a pull request from a fork, **When** its workflow declares `environment: production`, **Then** the job does not run against the environment, receives no environment secrets or variables, and no reviewer is asked to approve it.
5. **Given** a user with write access but no admin rights, **When** they try to create, edit or delete an environment, its rules, secrets or variables, **Then** the action is refused.
6. **Given** an existing environment secret, **When** a repository admin opens the environment's settings, **Then** they see the secret's name but never its value.

---

### User Story 2 - Required-reviewer approval (Priority: P1)

Ravi configures `production` to require approval from Sofia and the release-managers team, with a minimum of two approvals. When Dana's run reaches the production job, the deployment is held, the reviewers are notified, and Sofia sees the commit, the workflow, and what changed since the last successful production deployment before approving or rejecting.

**Why this priority**: "Who approved this deploy" is the question auditors ask; a named-human approval is the core gate.

**Independent Test**: Configure an environment with two required approvals, trigger a deployment, and confirm it stays held after one approval, is released after a second approval from a different reviewer, and that the person who triggered it cannot contribute an approval.

**Acceptance Scenarios**:

1. **Given** `production` requires 2 approvals, **When** one eligible reviewer approves, **Then** the deployment stays held and shows 1 of 2 approvals.
2. **Given** 1 of 2 approvals, **When** a second, different eligible reviewer approves, **Then** the deployment is released and the job starts with the environment's secrets.
3. **Given** a held deployment, **When** the same reviewer approves twice, or is a member of two named teams, **Then** it counts as one approval.
4. **Given** Dana triggered the run and is also a named reviewer, **When** she tries to approve her own deployment, **Then** the approval is refused with an explanation.
5. **Given** a held deployment, **When** a user with write access who is not a configured reviewer tries to approve or reject, **Then** the action is refused.
6. **Given** a held deployment, **When** an eligible reviewer rejects it, **Then** the job does not run, the deployment is marked rejected, and the person who triggered it is notified.
7. **Given** a run with jobs targeting `staging` and `production`, **When** the `staging` deployment is approved, **Then** the `production` deployment remains held.
8. **Given** several held deployments for one environment, **When** a reviewer selects them on the environment's page and approves, **Then** each is evaluated and recorded individually, and any the reviewer is not allowed to approve (for example their own) are left held and reported.
9. **Given** a workflow job using its automatically issued job credentials, **When** it attempts to approve or reject a deployment, **Then** the action is refused.

---

### User Story 3 - Audit trail (Priority: P1)

Mina, an auditor, opens the audit log, filters to environment events, and for any production deployment can read who triggered it, which commit it deployed, who approved or rejected it and when, which gates were evaluated with what result, and how it ended — without opening any other page.

**Why this priority**: The audit trail is an explicit goal and the reason two pilot partners are adopting the feature.

**Independent Test**: Perform one of each environment action (create, change rules, add secret, deploy, approve, reject) and confirm each appears in the audit log with actor, environment, repository, commit where applicable, and time, and that the set can be retrieved with a single filter.

**Acceptance Scenarios**:

1. **Given** a completed production deployment, **When** Mina filters the audit log by the environment event family, **Then** she finds its start, every approval, every gate result, and its completion, each with actor, environment, repository, commit and timestamp.
2. **Given** a repository admin removes a required reviewer or lowers the approval count, **When** Mina reviews the log, **Then** the change is recorded with what was changed and by whom.
3. **Given** a secret is added, replaced or removed, **When** the entry is viewed, **Then** it names the secret but never contains its value.
4. **Given** any released deployment, **When** its audit entries are examined, **Then** there is a matching record explaining why it was released: no rules, reviewer approvals, carried-over approval from an earlier attempt, or break-glass.

---

### User Story 4 - Wait timers and branch policies (Priority: P2)

Ravi sets `production` to accept deployments only from `main` and `release/*`, and to wait ten minutes before proceeding. A deployment from a feature branch is refused outright; a deployment from `main` is held until both the timer has elapsed and reviewers have approved.

**Why this priority**: Part of the first release and needed by two pilot partners, but the feature is already valuable without it.

**Independent Test**: Configure a branch pattern and a short timer, trigger deployments from an allowed and a disallowed branch, and observe the refusal and the timed release.

**Acceptance Scenarios**:

1. **Given** `production` allows only `main` and `release/*`, **When** a run on `feature/x` reaches a production job, **Then** the deployment is refused immediately, the job fails with an explanation, no reviewer is notified, and no secrets are released.
2. **Given** a 10-minute wait timer and no other rules, **When** a deployment starts, **Then** it is held for 10 minutes and then released automatically.
3. **Given** a wait timer and required reviewers, **When** reviewers approve before the timer elapses, **Then** the deployment stays held until the timer elapses.
4. **Given** a tag pattern `v*`, **When** a run for tag `v1.2.0` reaches the job, **Then** the branch policy is satisfied.

---

### User Story 5 - Re-running a failed deployment (Priority: P2)

A production deployment that Sofia approved fails on a flaky step. Dana re-runs the failed job shortly afterwards and it proceeds without waking Sofia again. A week later, someone re-runs an old successful production deployment to roll back; that deployment goes through the gates afresh.

**Why this priority**: Avoids approval fatigue for the common flaky-step case while keeping approvals meaningful.

**Independent Test**: Approve a deployment, make its job fail, re-run it and confirm it proceeds without new approval; then change the environment's rules and re-run again and confirm a new approval is required.

**Acceptance Scenarios**:

1. **Given** an approved deployment whose job failed, **When** the failed job is re-run within the carry-over window and the environment's rules are unchanged, **Then** it proceeds without new approval and the audit log records that the earlier approval was carried over and who re-ran it.
2. **Given** an approved deployment whose job failed, **When** the environment's protection rules have changed since the approval, **Then** a re-run is held and evaluated against the current rules.
3. **Given** a deployment that completed successfully, **When** it is re-run, **Then** it is treated as a new deployment and held for all gates.
4. **Given** a deployment that was rejected or expired, **When** it is re-run, **Then** it is held for all gates.
5. **Given** any re-run, **When** the environment's branch policy no longer allows the run's branch, **Then** the deployment is refused.

---

### User Story 6 - External approval gate (Priority: P3)

Ravi connects `production` to the company's change-management system. When a deployment starts, Gitea notifies that system and holds the deployment; the system later reports approved or rejected, and the deployment proceeds or stops accordingly.

**Why this priority**: Scheduled for the second release; required by one pilot partner.

**Independent Test**: Configure a gate pointing at a test receiver, trigger a deployment, confirm the receiver gets the request, send back a decision using the credentials from that request, and confirm the deployment is released or rejected; confirm a decision sent without those credentials is refused.

**Acceptance Scenarios**:

1. **Given** an external gate is configured, **When** a deployment starts, **Then** the external system receives a request identifying the run, environment, commit and actor, and the deployment is held.
2. **Given** a held deployment, **When** the external system reports "approved" with the single-use credential issued for that deployment, **Then** the external-gate rule is satisfied; other rules (reviewers, timer) still apply.
3. **Given** a held deployment, **When** anyone reports a decision knowing only the run identifier, or with a credential issued for a different deployment, or with one already used or expired, **Then** the decision is refused and the attempt is recorded.
4. **Given** a held deployment, **When** the external system reports "rejected", **Then** the deployment is rejected and the job does not run.
5. **Given** the external system cannot be reached or never answers, **When** the response deadline passes, **Then** the deployment is rejected, not released.
6. **Given** an instance that restricts which hosts outbound requests may reach, **When** a gate address points to a host outside those limits, **Then** the request is not sent and the deployment is not released.

---

### User Story 7 - Organisation-level shared environments (Priority: P3)

An organisation owner defines a `production` environment once, with reviewers and secrets, and every repository in the organisation can deploy to it under those rules.

**Why this priority**: Scheduled for the second release; convenience for multi-repository organisations.

**Independent Test**: Define an organisation environment with a reviewer, target it from a repository that has no environment of that name, and confirm the organisation's rules and secrets apply.

**Acceptance Scenarios**:

1. **Given** an organisation environment `production` and a repository with no environment of that name, **When** a job declares `environment: production`, **Then** the organisation environment's rules gate the job and its secrets are provided after release.
2. **Given** a repository admin who is not an organisation owner, **When** they try to change the organisation environment's rules, reviewers or secrets, **Then** the action is refused.
3. **Given** a repository that defines its own `production`, **When** a job declares `environment: production`, **Then** the repository's environment is used and none of the organisation environment's secrets or variables are provided.

---

### User Story 8 - Break-glass during an incident (Priority: P3)

During an outage the approvers are unreachable. An instance administrator forces a held production deployment to proceed, giving a reason. The bypass is prominently recorded and the reviewers are told.

**Why this priority**: Scheduled for the second release; rare but critical when needed.

**Independent Test**: Hold a deployment, have an instance administrator force it with a reason, and confirm it proceeds, that a distinct audit entry exists, and that a repository admin cannot do the same.

**Acceptance Scenarios**:

1. **Given** a held deployment, **When** an instance administrator uses break-glass and enters a reason, **Then** that deployment is released immediately and an audit entry records the administrator, the reason, and which gates were bypassed.
2. **Given** a held deployment, **When** a repository admin or organisation owner who is not an instance administrator attempts break-glass, **Then** it is refused.
3. **Given** a run with held deployments to two environments, **When** break-glass is used on one, **Then** the other stays held.
4. **Given** break-glass was used, **When** it completes, **Then** the environment's reviewers and the repository's admins are notified.

---

### User Story 9 - Automation through the API (Priority: P3)

A platform team scripts environment setup across repositories and builds a dashboard of deployment history. An approver approves a pending deployment from a chat-ops tool acting with their own credentials.

**Why this priority**: Everything is usable from the web interface first; the API extends reach.

**Independent Test**: Using the API alone, create an environment with rules, list pending deployments, approve one as an eligible reviewer, and read the deployment history.

**Acceptance Scenarios**:

1. **Given** a repository admin's credentials, **When** they manage environments and rules through the API, **Then** the result is identical to using the settings pages.
2. **Given** an eligible reviewer's credentials, **When** they approve or reject a pending deployment through the API, **Then** the same eligibility rules, counting and audit entries apply as in the web interface.
3. **Given** any credentials, **When** environments or deployment history are read through the API, **Then** secret values are never returned.
4. **Given** a user who cannot view the repository's Actions runs, **When** they request environments or deployment history, **Then** the request is refused.

---

### Edge Cases

- **Environment name does not exist**: the job fails with a clear message naming the missing environment; it does not run ungated.
- **Names differing only by letter case** (`Production` vs `production`): treated as the same environment, so a look-alike cannot be created beside a protected one.
- **Approval count can never be met** (N larger than the number of distinct eligible reviewers): refused when saving the rules. If it happens later because people left, held deployments show that they cannot currently be approved and who can fix it.
- **The only reviewer triggers the deployment**: it is held; the page explains that another reviewer must approve.
- **Reviewer removed, or loses repository access, after approving but before release**: their approval no longer counts.
- **Protection rules change while a deployment is held**: the deployment is evaluated against the rules in force when it is released.
- **Environment deleted while deployments are held**: those deployments are rejected and its secrets and variables are removed.
- **Run cancelled while held**: the deployment is recorded as cancelled; nothing is released.
- **Nobody acts on a held deployment**: it expires as rejected after the pending limit.
- **External system reports twice or reports after expiry**: the first valid decision stands; later ones are refused and recorded.
- **Several jobs in one run target the same environment** (for example a matrix): each is its own deployment and needs its own release; batch approval covers the convenience.
- **Feature switched off after environments exist**: nothing is released; environment secrets are never provided to any job, and definitions are kept for when it is switched on again.

## Requirements *(mandatory)*

### Functional Requirements

**Environments and their contents**

- **FR-001**: Repository admins MUST be able to create, edit and delete environments for a repository from the repository's settings, each with a name, an optional URL, secrets, variables and protection rules. No one else may change them.
- **FR-002**: Environment names MUST be unique within a repository without regard to letter case, and MUST NOT be changeable after creation.
- **FR-003**: Environment secret values MUST be write-only: after saving, no one can read a value back through any interface; names and last-updated times remain visible to admins.
- **FR-004**: An environment's secrets and variables MUST be provided only to a job that declares that environment, and only after that job's deployment has been released. They MUST NOT be provided to other jobs in the same run or to anything that runs while the deployment is held.
- **FR-005**: When a job declares an environment, an environment value MUST take precedence over a repository- or organisation-level secret or variable of the same name.
- **FR-006**: Environment secret values MUST be masked in job logs in the same way as existing Actions secrets.
- **FR-007**: Runs triggered by pull requests from forks MUST NOT receive any environment's secrets or variables, MUST NOT create approvable deployments, and MUST NOT cause reviewers to be notified; a job in such a run that declares an environment fails with an explanation.

**Targeting and gating**

- **FR-008**: A job MUST be able to target one environment by name in its workflow definition. Any workflow in the repository may name any of the repository's environments; protection rules, not the workflow's identity, decide whether it proceeds.
- **FR-009**: If the named environment does not exist, the job MUST fail with a clear message and MUST NOT run.
- **FR-010**: If the environment has no protection rules, the job MUST proceed and a deployment MUST be recorded.
- **FR-011**: If the environment has protection rules, the deployment MUST be held (`awaiting_approval`) until every configured rule is satisfied. Gating applies to the individual job and environment; other jobs in the run are unaffected, and each deployment in a run is decided separately.
- **FR-012**: A release decision MUST apply only to the exact deployment it was made for: the same job, environment, commit and workflow content. It MUST NOT release any other deployment.
- **FR-013**: Held deployments MUST be evaluated against the environment's rules as they stand at the moment of release.
- **FR-014**: A held deployment that is not released within the pending limit MUST expire as rejected.

**Required reviewers**

- **FR-015**: An environment MUST be able to require approval from a set of reviewers (named users and/or teams) with a minimum approval count N (default 1). Saving a configuration in which N exceeds the number of distinct eligible reviewers MUST be refused.
- **FR-016**: Only a configured reviewer — a named user or a member of a named team — who has write access to the repository at the time they act may approve or reject. Write access alone MUST NOT be sufficient.
- **FR-017**: A deployment MUST be released by this rule only when it has approvals from N distinct people who are each still eligible at the moment of release.
- **FR-018**: The person who triggered the run, or who triggered the re-run that created the deployment, MUST NOT be able to approve that deployment.
- **FR-019**: A single rejection from an eligible reviewer MUST reject the deployment. Reviewers MUST be able to add a comment to an approval or rejection.
- **FR-020**: Approvals and rejections MUST only be accepted from a person acting with their own sign-in or personal credentials. Credentials issued automatically to workflow jobs MUST NOT be able to approve, reject, bypass, or change environments.
- **FR-021**: When a deployment becomes held, the configured reviewers MUST be notified; when it is released, rejected or expired, the person who triggered it MUST be notified.
- **FR-022**: Before deciding, a reviewer MUST be able to see the commit, the workflow, who triggered the run, and the changes since the last successful deployment to that environment.
- **FR-023**: Reviewers MUST be able to approve or reject several held deployments at once from the environment's page. Each one MUST be checked and recorded individually, and those the reviewer may not decide MUST be left untouched and reported.

**Wait timers and branch policies**

- **FR-024**: An environment MUST be able to require a wait of a configured duration, measured from when the deployment became held, before it can be released. The timer is an additional condition; it never shortens or replaces other rules.
- **FR-025**: An environment MUST be able to restrict which branches or tags may deploy to it, by exact name or pattern. The restriction is checked against the branch or tag the run is for; a run that is not for a branch or tag matching the policy is refused.
- **FR-026**: A deployment refused by branch policy MUST fail immediately with an explanation, without notifying reviewers, contacting an external gate, or releasing secrets. Branch policy MUST be checked on every attempt, including re-runs.

**Re-runs**

- **FR-027**: Re-running a failed deployment job MUST proceed without new approval only when all of the following hold: the original deployment was released by its gates; the re-run is for the same commit, workflow content and environment; the environment's protection rules have not changed since that release; and the re-run happens within the carry-over window of that release.
- **FR-028**: Every other re-run — of a successful, rejected, expired or cancelled deployment, after the window, or after a rule change — MUST be held and gated as a new deployment.
- **FR-029**: A carried-over release MUST be recorded as such, naming the original approvers and the person who re-ran.

**External gates**

- **FR-030**: An environment MUST be able to declare an external gate. When a deployment starts, the system MUST send the external system a request identifying the run, environment, repository, commit and actor, and hold the deployment. The request MUST NOT contain secret values.
- **FR-031**: Each gate request MUST carry a single-use, unguessable credential tied to that one deployment, and MUST be verifiable by the receiver as genuinely coming from this instance.
- **FR-032**: A decision reported by the external system MUST be accepted only when it presents the valid, unexpired, unused credential for that deployment. Knowing the run identifier alone MUST NOT be enough. Refused attempts MUST be recorded.
- **FR-033**: An "approved" decision MUST satisfy only the external-gate rule; reviewer, timer and branch rules continue to apply. A "rejected" decision MUST reject the deployment. The first valid decision is final.
- **FR-034**: If the gate request cannot be delivered or no decision arrives before the response deadline, the deployment MUST be rejected. A gate failure MUST never release a deployment.
- **FR-035**: Gate requests MUST obey the same outbound-destination restrictions the instance applies to webhooks. A destination those restrictions forbid MUST NOT be contacted.

**Organisation-level environments**

- **FR-036**: Organisation owners MUST be able to define shared environments that the organisation's repositories can target. Only organisation owners may change their rules, reviewers, secrets and variables.
- **FR-037**: A name is resolved to the repository's own environment first, then to the organisation's. Secrets and variables come only from the environment that was resolved and are released only under that environment's rules.

**Audit**

- **FR-038**: The audit log MUST record: environment create, update (including what changed in the protection rules) and delete; secret and variable add, replace and remove; deployment start; each approval and rejection; branch-policy refusal; wait-timer completion; gate request; gate result (including refused decision attempts); carried-over release; break-glass; expiry; cancellation; and deployment completion with its result.
- **FR-039**: Each entry MUST record the actor (a person, the external gate, or the system), the environment, the repository, the commit where one applies, and the time. Entries MUST NOT contain secret values or gate credentials.
- **FR-040**: All such entries MUST be retrievable together by filtering on the `actions:environment` event family.
- **FR-041**: Environment audit entries MUST have the same protections as the rest of the audit log; no environment feature may let a repository admin, organisation owner or reviewer alter or remove them.
- **FR-042**: For every released deployment the log MUST contain a record of why it was released (no rules, approvals, carried-over approval, or break-glass).

**Break-glass**

- **FR-043**: Instance administrators — and no one else — MUST be able to force a specific held deployment to proceed, bypassing its pending reviewer, timer and external-gate rules. A reason MUST be given.
- **FR-044**: Break-glass MUST act on one deployment at a time and MUST NOT release other held deployments in the same run. It MUST NOT apply to deployments refused by branch policy, rejected, or expired.
- **FR-045**: Each use of break-glass MUST produce a distinct audit entry with the administrator, the reason and the gates bypassed, and MUST notify the environment's reviewers and the repository's admins.

**API**

- **FR-046**: Environments, protection rules, pending deployments and deployment history MUST be available through the API under the repository's `environments` resource, and pending deployments MUST be approvable and rejectable through the API.
- **FR-047**: Every API operation MUST enforce the same permissions and rules as the equivalent web action, and MUST never return secret values.
- **FR-048**: Deployment history MUST show, per deployment, the commit, the environment, who triggered it, the approvers (or the bypass), and the result, to anyone who may view the repository's Actions runs.

**Availability**

- **FR-049**: The feature MUST be controlled by an instance setting (`[actions] ENVIRONMENTS`), off by default. While off, environment settings, pages and API are unavailable, workflows behave as they do today, and no environment secret or variable is ever provided to a job.

### Key Entities

- **Environment**: A named deployment target belonging to a repository or an organisation; has an optional URL, secrets, variables and protection rules.
- **Environment secret / variable**: A named value attached to one environment; secrets are write-only.
- **Protection rules**: The conditions for release — required reviewers with a minimum count, wait duration, allowed branch/tag patterns, external gate.
- **Deployment**: One job's attempt to run against one environment at one commit; has a state (held, released, rejected, expired, cancelled, succeeded, failed), the triggering person, and the reason it was released.
- **Review decision**: An approval or rejection by one reviewer for one deployment, with optional comment and time.
- **Gate request**: One notification to an external system for one deployment, with its single-use credential, deadline and resulting decision.
- **Audit entry**: A record of one environment event with actor, environment, repository, commit and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In testing, 0 jobs can read an environment's secret unless they declare that environment and their deployment was released.
- **SC-002**: 100% of released deployments to an environment with protection rules have a matching audit record of approvals, carried-over approval, or break-glass.
- **SC-003**: An auditor can answer "who approved this deployment, when, and which commit did it deploy" from the audit log alone in under 2 minutes.
- **SC-004**: A repository admin can set up a `production` environment with one secret and one required reviewer in under 3 minutes.
- **SC-005**: A reviewer can go from notification to an approve/reject decision in under 1 minute, with the commit and changes visible on the same page.
- **SC-006**: 0 deployments are released by an approval from the person who triggered them, by someone who is not a configured reviewer, or by an external decision lacking that deployment's credential.
- **SC-007**: For repositories that define a protected `production`, the share of production deployments passing through its gates approaches 100%, with every exception attributable to a recorded break-glass.
- **SC-008**: Median time a deployment spends held is observable per environment, so teams can spot approval fatigue.
- **SC-009**: With the feature switched off, existing workflows run exactly as before.

## Assumptions

**Decisions where the PRD was open or ambiguous**

- **Scope**: This spec covers what the PRD schedules for 1.28 and 1.29. Stories 1–5 are the 1.28 scope; stories 6–9 are 1.29 (the API for environments, rules and approvals ships with 1.28, full deployment history with 1.29). The 1.30 items (progressive/canary helpers, richer deployment views) are out of scope.
- **Secrets are write-only** (PRD open question), matching existing Actions secrets.
- **Per-environment OIDC subject claims** (PRD open question) are deferred and out of scope.
- **Reviewer removed mid-approval** (PRD open question): an approval counts only while its author is still an eligible reviewer at the moment of release; already-released deployments are unaffected.
- **Who may approve**: "Any reviewer with write access" is read as "a configured reviewer who also has write access", not "anyone with write access", because G2 asks for named people.
- **Gating is per job**: The PRD says the run enters `awaiting_approval`; this spec holds the individual job and records approvals per deployment, since a run may target several environments.
- **Unknown environment names fail** rather than creating an environment on the fly (as GitHub does), so a typo or a deleted environment cannot silently produce an ungated deployment and only admins create environments.
- **Environment names are case-insensitive and immutable**, following GitHub.
- **Defaults**: wait timer up to 30 days; held deployments expire after 30 days; external gates must answer within 24 hours unless the environment sets a shorter deadline; the re-run carry-over window is 24 hours. Planning may make these configurable.
- **Organisation environments**: a repository's own environment wins a name clash, and never receives the organisation environment's secrets.

**Deliberate departures from the PRD text, made to satisfy its goals G1 and G6**

Nobody was available to confirm these; each should be reviewed by Product and by the scheduled Security review.

- **Self-approval is not allowed** (FR-018). The PRD only says "N approvals"; G6 requires approvals to be independent review. Small teams need at least one reviewer other than the person deploying.
- **Workflow job credentials cannot approve** (FR-020). Otherwise a workflow could approve its own deployment.
- **Fork pull requests get no environment access** (FR-007). The PRD says any job that can run in the repository may target any environment "exactly as any job may use the repository's secrets today"; fork pull request jobs do not receive repository secrets today, and the same holds here.
- **Re-runs skip approval only in the narrow flaky-step case** (FR-027, FR-028). The PRD says a re-run of an approved run proceeds without approval. Taken literally, anyone with write access could redeploy any previously approved commit to production at any later time, with current secrets, with no review. Rollback by re-running an earlier successful deployment remains possible but is gated.
- **External gate decisions require a per-deployment credential** (FR-031, FR-032). The PRD's callback identifies the deployment by run ID and decision only; run IDs are guessable, so anyone could approve any deployment. The PRD's callback address can be kept, with the credential added.
- **External gate approval does not replace reviewer approval** (FR-033); all configured rules must be satisfied.
- **Gate requests obey the instance's outbound restrictions** (FR-035). The PRD exempts the gate URL from the outbound host allow-list. The URL is set by repository admins, not instance operators, so exempting it would let any repository admin make the server send requests to internal addresses the operator has blocked. It is treated like a webhook. Operators whose change-management system is internal add its host to the instance's allowed-host list, as they do for webhooks.
- **Break-glass targets one deployment, needs a reason, and is audited and notified** (FR-043–FR-045). The PRD says it "acts on the run directly and clears its pending gates"; acting per deployment avoids releasing unrelated environments in the same run.

**Dependencies**

- The existing audit log, Actions secrets and variables, notifications, repository and team permissions, and the instance's outbound request restrictions are reused.
- Runners need no change to honour gating; a held job is simply not handed to a runner.
