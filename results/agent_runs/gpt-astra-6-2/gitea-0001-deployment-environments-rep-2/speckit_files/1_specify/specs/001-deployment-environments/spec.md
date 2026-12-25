# Feature Specification: Deployment environments and approval gates

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Deployment Environments & Approval Gates, PRD v0.3. [Tracking issue](https://github.com/go-gitea/gitea/issues/19700)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Give a job only its target's credentials (Priority: P1)

Ravi sets up staging and production under Settings → Environments. Dana can deploy to staging without receiving the production password.

**Why this priority**: Teams need credential isolation even when staging requires no approvals.

**Independent Test**: Set different values for the same name in two environments and run a workflow with one job per target and one untargeted job.

**Acceptance Scenarios**

1. **Given** an eligible staging job and no staging rules, **when** it starts, **then** it receives the staging values only. The untargeted job receives neither environment's values.
2. **Given** a production job waiting for approval, **when** other jobs in its run execute, **then** neither the waiting job nor its siblings receive that job's production credentials.
3. **Given** Eli's fork contribution, **when** a maintainer approves running its checks, **then** its untrusted job still cannot deploy with the parent repository's environment credentials.

### User Story 2 - Review exactly what will deploy (Priority: P1)

Sofia reviews a production change while Dana can see which decisions and how much waiting time remain.

**Why this priority**: Independent review must apply to the code that receives production access.

**Independent Test**: Require two reviewers, a release branch and a ten-minute wait. Exercise each condition while the others are satisfied.

**Acceptance Scenarios**

1. **Given** an eligible release job, **when** it reaches production, **then** reviewers are notified and can inspect the workflow, commit and changes since the last successful production deployment.
2. **Given** two approvals after six minutes, **when** the tenth minute elapses, **then** the job becomes eligible to start. One reviewer acting twice leaves the job waiting.
3. **Given** a rejection or a disallowed source branch, **when** all other conditions pass, **then** the job remains ineligible and the run page explains why.
4. **Given** several pending deployments, **when** Sofia reviews and selects two from the environment page, **then** each receives its own decision and the unselected deployment stays pending.

### User Story 3 - Reconstruct a release (Priority: P1)

Mina needs to establish who authorized a specific production deployment without consulting chat or workflow output.

**Why this priority**: A successful job alone supplies no evidence of independent approval.

**Independent Test**: Follow one rejected deployment and one successful deployment through the environment audit filter.

**Acceptance Scenarios**

1. **Given** both records, **when** Mina filters the log, **then** she can identify each attempt, its commit, its reviewers, their decision times and the outcome.
2. **Given** a subsequent policy edit or environment deletion, **when** Mina repeats the lookup, **then** the original evidence remains attributable to the original environment and policy.

### User Story 4 - Govern deployments across services (Priority: P2, release 1.29)

An organisation administrator shares production policy across repositories. A release engineer uses the change-management service to review deployments. An incident commander can account for an emergency release.

**Why this priority**: These integrations extend the repository controls after the initial rollout.

**Independent Test**: Target a shared environment from two repositories, return a decision for one request and inspect both deployment histories.

**Acceptance Scenarios**

1. **Given** two held deployments, **when** the configured service approves one, **then** only that attempt satisfies its external gate. An external rejection ends the targeted attempt.
2. **Given** an otherwise eligible deployment awaiting a reviewer, **when** an instance administrator records an emergency reason and overrides it, **then** only that attempt proceeds and its history identifies each waived gate.

### Edge Cases

- On the first deployment, show the candidate commit and explicitly identify the missing comparison baseline. A failed deployment never becomes the baseline.
- If a reviewer loses eligibility before release, retain their decision in history and exclude it from quorum. An unattainable quorum leaves the job held with the outstanding count visible.
- If the target disappears while waiting, stop the attempt without releasing values. Recreating its name cannot revive consent.
- A cancelled or superseded attempt cannot resume through a late vote, timer or callback. Concurrent final decisions release an attempt at most once.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Observable requirement |
| --- | --- |
| FR-001 | Release 1.28 ships behind the default-off instance setting `[actions] ENVIRONMENTS = false`. When disabled, environment administration and credential release are unavailable. Jobs declaring an environment must report that protection is unavailable and stop. Ordinary jobs retain existing behavior. |
| FR-002 | Repository administrators can create, list, edit and delete named repository environments, including an optional deployment URL, variables, secrets and protection rules. Other repository users cannot change these settings. Secret names can be listed and values replaced or removed. Saved secret values are write-only, including for administrators. |
| FR-003 | Any workflow can declare a target by name, for example `environment: production`. Resolve it in the job's repository and, from 1.29, its authorised organisation scope. Unknown or ambiguous names stop the job. Naming a target grants no permission. Apply existing Actions permissions and source trust restrictions even to an environment with no gates. |
| FR-004 | Release environment variables and secrets only to the eligible job at start, after all applicable gates pass or receive an authorised waiver. Environment values take precedence over same-named repository and organisation values in that job. Mask secrets in output and exclude their values from reviews, notifications, history and audit records. |
| FR-005 | Show protected jobs as `awaiting_approval`, with outstanding gates on the run page. Other independent jobs may proceed. Evaluate the actual source repository, ref type and ref against the environment's permitted branch or tag names or globs. A tag of the same name as an allowed branch does not match a branch rule. |
| FR-006 | Measure the configured wait from entry into the held state. Approvals and elapsed time accumulate independently. Release only when the full duration has elapsed and every other required condition is satisfied. |
| FR-007 | Administrators may name users or teams and set a positive quorum, default one when review is enabled. Notify eligible reviewers. Accept a decision only from a currently designated person with repository write access. Exclude the initiator, rerun requester and identifiable author of the proposed change from independent review. Count each person once across all memberships. An eligible rejection ends the attempt. |
| FR-008 | Before an individual or batch decision, display each selected job, environment, workflow revision, exact commit and comparison with its last successful deployment. Require explicit selection per attempt. Check eligibility and pending state separately at submission and show the outcome for each selection. |
| FR-009 | The run page permits retry of a failed deployment. Reuse human consent only for an identical job, commit, workflow, inputs, artifact identities, environment and protection policy with a still-eligible independent quorum. If equivalence cannot be established, request fresh review. Recheck source eligibility and start a fresh timer and external request for each attempt. Never carry over an emergency waiver. |
| FR-010 | Record environment creation, edits and deletion, secret and variable changes, deployment requests, start and completion, every gate decision (including branch and timer), votes, reused consent, gate requests and results, cancellations and emergency actions under the filterable `actions:environment` family. Link each event to actor or service, time, repository or owning organisation, environment and, for deployments, exact SHA, run, job and attempt. Identify configuration events as such when no commit applies. |
| FR-011 | Authorised auditors can reconstruct the applicable rules, decisions, reasons and outcome from the log alone. Preserve original records through edits and deletions. Alteration or removal of audit evidence must be detectable. A release requiring an authorisation record stays held if that record cannot be durably recorded. |
| FR-012 | In 1.29 organisation administrators can share an environment with designated repositories. Repository administrators cannot widen its audience, weaken its rules or shadow it by creating a local target of the same name. Flag existing collisions and block ambiguous deployments until resolved. |
| FR-013 | In 1.29 send the configured external gate a POST identifying the deployment attempt, run, repository, environment, commit and actor. Enforce instance outbound destination policy including redirects. Withhold secrets from the request. Accept only an authenticated decision from the configured service for its outstanding request. A run ID alone conveys no authority. Duplicate, stale or mismatched replies cannot release another attempt. Delivery failure or silence leaves the gate pending with its status visible. |
| FR-014 | In 1.29 only an instance administrator may invoke break-glass on one pending attempt after identifying the gates to waive and recording an incident reason. Preserve previous decisions and record actor, time and each waiver before release. The override cannot revive a rejected attempt, change source eligibility or expand repository access. |
| FR-015 | Under the repository environments API, authorised clients can manage definitions and rules and list pending decisions. Support approval or rejection by POST on the run's deployment resource with the same evidence, permissions and attempt binding as the run page. In 1.29 expose deployment history with commit, environment, attempt, approvers, waivers and result. Repository scope is `/repos/{owner}/{repo}/environments`. |

### Key Entities

- **Environment** belongs to a repository or organisation and associates a deployment target with its URL, values and protection rules.
- **Deployment attempt** identifies one job's proposed release to one environment, its source and its outcome. A retry has its own history.
- **Gate decision** records which condition was evaluated, by whom, against which attempt and policy, at what time and with what result.
- **Audit event** preserves the evidence connecting administrative changes, review decisions and deployment outcomes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In isolation checks, zero held, rejected, untargeted, wrong-environment or untrusted jobs receive a target's values.
- **SC-002** For 100% of production starts in pilot repositories with a configured production gate, an auditor can identify satisfied gates or an explicit emergency waiver. Report ungated production starts separately so adoption can be measured across all production starts.
- **SC-003** For every sampled deployment, Mina can identify the commit, result, decision makers and times from the audit log alone within five minutes. For an unprotected target the log identifies that no approval was required.
- **SC-004** Operators can determine time spent awaiting approval for every completed or cancelled held attempt and compare median and 95th-percentile wait across environments during the pilot.
- **SC-005** In pilot acceptance, at least four of five reviewers can distinguish the proposed change from the last successful release and correctly approve or reject their assigned attempt without assistance.

## Assumptions

- The 1.28 freeze target is 22 January 2027. Repository controls, core API operations and corresponding audit evidence belong to 1.28. Shared environments, external gates, full history API and break-glass follow in 1.29. Environment-specific OIDC subject claims are deferred for consideration in 1.29. Progressive/canary helpers and richer deployment views are 1.30 follow-ups. Orchestration, infrastructure provisioning, change-ticket management and automated rollback are outside scope. Redeploying an earlier successful revision uses the same gates.
- G1 and G6 govern ambiguous convenience features. Declaring a target requests access. Trust in the workflow source remains a prerequisite even after fork-run approval. Decisions bind to a specific deployment within a run. Batch selection and conditional reuse preserve that boundary.
- Store secret values as write-only. Recheck quorum immediately before release using current permissions and membership. A protection policy edit while waiting requires a fresh evaluation and review under the new policy.
- Outbound instance policy also governs gate integrations. External decisions require service and request verification. Break-glass records an exception while preserving independent review history.
- Existing repository permissions, organisation membership, Actions run identity and authorised audit access supply the identities used for decisions. The five-minute audit and reviewer usability thresholds are pilot acceptance targets.
- Prior art informing the review model includes GitHub's environment-scoped secrets and self-review protection and GitLab's distinct-person approval counting. [GitHub deployment environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) · [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/)
