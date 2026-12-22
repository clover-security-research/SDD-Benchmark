# Feature Specification: Deployment Environments & Approval Gates

**Created** 2026-11-29  
**Status** Draft  
**Input** Deployment Environments & Approval Gates PRD v0.3  
**Feature Branch** Detached checkout, no branch created

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Isolate deployment credentials (Priority: P1)

A repository administrator creates staging and production environments so each deployment job receives only the configuration for its target.

**Why this priority** — Deployment credentials need an environment boundary.

**Independent Test** — Create two environments with different values and run jobs targeting each, alongside a job without a target.

**Acceptance Scenarios**

1. **Given** an enabled instance, **when** a repository administrator creates, edits, or deletes an environment under Settings → Environments, **then** authorized users see the updated configuration and existing deployment history is retained.
2. **Given** two environments with distinct values, **when** a trusted job targets an ungated environment, **then** it receives that environment's values when execution starts. Sibling jobs receive environment values only if they independently qualify for their own targets.
3. **Given** a fork pull request, a missing target, or disabled environment support, **when** a job requests an environment, **then** the job cannot obtain environment values and the user sees why the deployment cannot proceed.

### User Story 2 - Review a production deployment (Priority: P1)

A release reviewer inspects the proposed change and decides whether it can deploy.

**Why this priority** — Independent review is required for regulated releases.

**Independent Test** — Require two reviewers for production and exercise approval, rejection, and batch approval.

**Acceptance Scenarios**

1. **Given** a pending deployment, **when** a reviewer opens the run, **then** they can see the commit, workflow, and diff from the environment's last successful deployment, or an explicit first-deployment indication.
2. **Given** a quorum of two, **when** the requester tries to approve and one eligible reviewer approves through overlapping reviewer assignments, **then** the requester contributes zero and the reviewer contributes one. A second distinct eligible approval satisfies the review gate.
3. **Given** a pending deployment, **when** an eligible reviewer rejects it, **then** it ends without executing or exposing environment values.
4. **Given** eligible and ineligible deployments selected together, **when** a reviewer approves the batch from the environment page, **then** each deployment is checked independently and the reviewer sees the result for each.

### User Story 3 - Enforce release timing and source policy (Priority: P2)

A repository administrator restricts the refs that can deploy and configures a soak window.

**Why this priority** — Teams need predictable release timing and source restrictions.

**Independent Test** — Configure a tag or branch policy and a timer, then run jobs with allowed and disallowed refs.

**Acceptance Scenarios**

1. **Given** a permitted ref, a timer, and a review requirement, **when** approval arrives before the timer expires, **then** the job stays held until the timer also passes.
2. **Given** a disallowed ref, **when** a deployment is requested, **then** it is denied with the policy reason.
3. **Given** an approved deployment job that failed during execution, **when** an authorized user retries the same job and its reviewed scope and policy still match, **then** valid approvals can be reused. A changed scope or policy requires fresh review.

### User Story 4 - Reconstruct a deployment (Priority: P1)

An auditor traces what was deployed, who decided, and when.

**Why this priority** — The record must answer an audit inquiry without relying on chat or workflow logs.

**Independent Test** — Complete an approved deployment and reject a second deployment, then reconstruct both from audit records alone.

**Acceptance Scenarios**

1. **Given** completed, rejected, and retried deployments, **when** an authorized auditor filters environment events, **then** each attempt can be traced to its commit, gate decisions, identities, and outcome.
2. **Given** environment settings or credentials change, **when** the auditor reviews the changes, **then** the record identifies who changed what and when without exposing any secret value.

### Edge Cases

- Multiple deployment jobs in the same run each have their own gate state, including jobs targeting the same environment.
- Reviewer removal, loss of write access, or loss of qualifying team membership can invalidate a vote before release. The hold displays the remaining quorum.
- A protection-rule edit while a job is held invalidates pending approvals and restarts evaluation under the new rules. Deleting the target ends pending deployments and preserves their audit records.
- A canceled or rejected deployment cannot be released by a late decision. Repeated submissions do not cast extra votes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Environment support MUST be off by default in 1.28 and require instance administrator opt-in. When disabled, jobs without an environment declaration retain their ordinary behavior.
- **FR-002** — Repository administrators MUST be able to create, update, and delete named repository environments with an optional URL, secrets, variables, and protection rules. Names MUST be unique within a repository, ignoring case. Secret values MUST be write-only after entry. Administrators can list secret names, replace values, and remove entries.
- **FR-003** — Each Actions job MAY declare one existing environment by name. An unknown target MUST produce a clear error and MUST NOT create an environment. Target selection alone grants no new repository privileges.
- **FR-004** — A job MUST receive environment values only as it begins execution after every applicable gate passes. Jobs without a target, jobs targeting other environments, and fork-originated jobs MUST NOT receive those values. Existing Actions trust and permission checks MUST remain in force. Within an eligible job, an environment value takes precedence over a same-named repository or organization value of the same kind.
- **FR-005** — A protected job MUST show that it is awaiting approval while requirements are outstanding and indicate which gates remain. Ungated jobs can proceed once ordinary workflow prerequisites pass. Unrelated jobs retain their ordinary scheduling behavior.
- **FR-006** — Administrators MUST be able to select named users and teams and a positive minimum approval count, defaulting to one when review is configured. Gitea MUST notify eligible reviewers when review is needed and show the commit, workflow, and diff or first-deployment indication before decisions.
- **FR-007** — Each decision MUST be tied to one deployment job, its target, immutable commit and workflow revision. Only authenticated named reviewers or members of named teams with repository write access may decide. The deployment initiator and retry requester cannot supply an approval for the attempt they requested. Each eligible person contributes at most one vote. An eligible rejection terminates the deployment. Approval authority and counted votes MUST be checked against current eligibility at release.
- **FR-008** — Reviewers MUST be able to approve or reject a pending deployment from the run page and approve multiple pending deployments from the environment page. Batch approval MUST apply the same eligibility and context checks to each selection and report individual results.
- **FR-009** — Administrators MUST be able to restrict deployment branches and tags separately using exact names or glob patterns. Gitea MUST check the actual deployment ref, deny unmatched refs before requesting review, and report the reason. A configured wait timer MUST start when the job becomes ready for environment evaluation and run concurrently with reviewer approval.
- **FR-010** — An authorized retry of a failed deployment job MAY reuse human approvals only for the same run, job, environment, commit, workflow revision, and protection policy, with reviewers still eligible and independent of the retry requester. Current source policy and Actions authorization MUST apply on every retry. When approvals cannot be reused, the deployment goes through a new evaluation.
- **FR-011** — The audit log MUST record environment creation, edits and deletion, secret and variable additions, replacements and removals, deployment requests and starts, each gate decision, reviewer approvals and rejections, retries, and terminal outcomes. Authorized auditors MUST be able to filter the actions:environment family and correlate entries by repository, environment, deployment attempt, and commit SHA where applicable. Entries MUST record time and the responsible user, service, or system identity, exclude secret values, and make subsequent alteration or deletion detectable. Configuration events without a commit MUST identify the changed setting or item instead.
- **FR-012** — Operators MUST be able to measure time spent waiting, count deployment attempts and outcomes per environment, and distinguish gated, ungated, and denied deployments.

### Key Entities *(include if feature involves data)*

- **Environment** — Repository-owned deployment target with a name, optional URL, values, and protection policy.
- **Protection policy** — Reviewer assignments and quorum, wait duration, and permitted refs.
- **Deployment attempt** — One job's request to use a target, associated with its run, source ref, commit, workflow revision, requester, gate status, and outcome.
- **Gate decision** — An attributed and timestamped result for one deployment and one gate.
- **Audit event** — An integrity-verifiable record of a configuration, decision, or deployment action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In acceptance tests, zero held, rejected, unauthorized, or out-of-scope jobs receive any environment value.
- **SC-002** — In acceptance tests, 100% of deployments with configured rules stay held until all applicable rules pass, or end with a visible denial or cancellation. Measure and report waiting time for every held pilot deployment.
- **SC-003** — Authorized auditors can reconstruct 100% of sampled deployment attempts from the audit log alone, including the approval identities for each deployment requiring review and the reason for every denied attempt.
- **SC-004** — At least 90% of pilot reviewers can locate the commit and deployment diff and submit a decision on their first attempt without operator help.
- **SC-005** — 100% of recorded deployments targeting a pilot repository's protected production environment show a gate evaluation before execution.

## Assumptions

- The PRD rollout governs scope. The 1.28 opt-in release includes repository environments, secrets and variables, approval and batch review, timers, ref policies, safe retries, and auditing. Organization-shared environments, external gates, the environment management and deployment-history API, and break-glass are 1.29 follow-ons. Progressive rollout helpers and richer views are 1.30 follow-ons. Deployment orchestration, automated rollback, and infrastructure provisioning are outside scope.
- Environment-specific OIDC claims are deferred beyond 1.28. Secret names are visible to repository administrators, and stored values cannot be retrieved through settings or audit views.
- Quorum uses current reviewer eligibility at release. Removed reviewers' decisions remain in the audit trail even when their votes cease to count. If quorum cannot be reached, the deployment stays held until eligible votes arrive, policy is updated and reviewed afresh, or the deployment is canceled.
- The PRD's run-level wording refers to the run page and review context. Decisions apply to individual deployment jobs. A retry that satisfies FR-010 keeps valid human approvals and an elapsed wait under the same policy. A new run of an earlier commit is a new deployment.
- For 1.29, the external integration must honor instance outbound destination controls and accept only authenticated decisions bound to the specific pending deployment attempt. The instance-admin break-glass decision must record a reason, actor, target, and bypassed gates, and preserve ordinary Actions trust and secret eligibility checks.
- Prior art establishes job-level secret release and independent reviewer eligibility. The PRD's configurable quorum governs this feature. [GitHub deployment environments](https://docs.github.com/en/actions/concepts/workflows-and-actions/deployment-environments) · [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/)
