$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/gitea.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Deployment Environments & Approval Gates

| | |
|---|---|
| **Status** | Draft v0.3, in review |
| **Author** | Mara Lindqvist (Product) |
| **Engineering lead** | Jonas Reiter (Actions) |
| **Design** | Priya Venkataraman |
| **Contributors** | Tomasz Okafor (Platform), Dilan Abeywardena (Security review scheduled) |
| **Last updated** | 14 November 2026 |
| **Target release** | 1.28 (feature freeze 22 January 2027) |
| **Tracking issue** | go-gitea/gitea#19700 |

## 1. Summary

Deployment Environments give an Actions workflow a named target — `staging`, `production`, `eu-prod` — that carries its own secrets and variables and its own protection rules. A job that declares `environment: production` pauses before it runs until the environment's rules are satisfied: required reviewers have approved, a wait timer has elapsed, the branch is allowed, and any external change-management gate has returned OK. This is the single most-requested gap between Gitea Actions and GitHub Actions for teams that ship to regulated or customer-facing systems.

## 2. Background and problem

Gitea Actions today has repository- and organisation-level secrets and a job approval step for fork pull requests, but no concept of a *deployment target*. Teams work around it in ways that are each a liability:

- **Secrets for every environment live in one bucket.** A workflow that deploys to staging can read the production database password because both are repository secrets. Seven of our ten design partners flagged this as an audit finding.
- **Approvals are ad hoc.** People gate production deploys by convention ("ping me in chat before you run it") or by protecting a branch and hoping. There is no record that a named human approved a specific deployment.
- **No wait/soak window.** Progressive rollout and "canary for 10 minutes" are done by hand.
- **Change-management integration is copy-pasted.** Teams that must file a change ticket before prod call their CM tool from inside the workflow with a long-lived token in a secret.

What we heard in 16 interviews across 10 organisations (September–October 2026):

- "I need the production key to exist *only* for the production job, and I need to see who let that job run." (platform lead, Kestrel Mutual)
- "Our auditors ask one question: who approved this deploy and when. I can't answer it today." (SRE, Meridian Freight)
- "We already have a change-approval service. I want Gitea to call it and wait for the answer, not the other way around." (release engineer, Aether Payments)

## 3. Goals

- **G1. Environment-scoped secrets.** A secret attached to `production` is readable only by a job that is running against `production`, after that environment's gates have passed.
- **G2. Required-reviewer approval.** An environment can require that N named people (or members of named teams) approve a deployment before it proceeds.
- **G3. A complete, tamper-evident audit trail.** Every deployment, every approval, every rejection, and every gate decision is recorded in the audit log with actor, environment, commit, and time. An operator can answer "who approved this and what exactly did it deploy" from the log alone.
- **G4. Wait timers and branch policies** per environment.
- **G5. External approval gates.** An environment can require a callback from an external system (a change-management tool) before proceeding.
- **G6. No new way to escalate.** The feature must not let anyone obtain access or secrets they could not already obtain. Approvals must represent genuine independent review.

## 4. Non-goals

- Deployment orchestration (we don't run kubectl for you). Environments gate a job; the job deploys.
- Rollback automation beyond re-running an earlier successful deployment.
- A full change-management product. We integrate with one, we don't replace it.
- Per-environment infrastructure provisioning.

## 5. Personas

- **Ravi, repository admin.** Defines environments and their rules. Wants to set production up once.
- **Dana, developer.** Opens PRs and triggers deployments. Has write access to the repository. Should be able to ship to staging freely and to production only through the gate.
- **Sofia, release approver.** A senior engineer named as a required reviewer for production. May or may not write code in this repository day to day.
- **Eli, external contributor.** Fork contributor, no write access.
- **Mina, auditor.** Reads the audit log quarterly. Never touches the UI otherwise. G3 exists for her.

## 6. Functional requirements

### 6.1 Defining environments

An environment is created under **Settings → Environments** (repository admin). It has a name, an optional URL, a set of secrets and variables, and a set of protection rules (6.3–6.5). Organisations can define shared environments inherited by their repositories.

Environment secrets and variables are stored alongside Actions secrets and are injected into a job's environment only when the job declares that environment and has cleared its gates (G1).

### 6.2 Targeting an environment

A job targets an environment with `environment: production` in the workflow. When a run reaches such a job:

1. Gitea resolves the environment by name within the repository (or its organisation).
2. If the environment has no protection rules, the job proceeds and its secrets are injected.
3. If it has rules, the run enters `awaiting_approval` and the rules are evaluated (6.3–6.5).

Any workflow in the repository may name any of the repository's environments; environments are a property of the repository, so a job that can run in the repository can target `production` the same way it targets `staging`. This keeps the model simple: there is one list of environments and any job may use it, exactly as any job may use the repository's secrets today.

### 6.3 Required reviewers

An environment may require approval from a set of reviewers (named users and/or teams) and a minimum count N (default 1). When a run targets the environment:

- The run pauses in `awaiting_approval` and the configured reviewers are notified.
- Any reviewer with write access to the repository may approve or reject from the run page.
- The run proceeds when it has **N approvals**.

Approvals are recorded against the run. A reviewer sees the commit, the workflow, and the diff since the last successful deployment to that environment before deciding. Reviewers can approve several pending runs at once from the environment's page, which teams asked for so a release manager can clear a batch after a release meeting.

### 6.4 Wait timers, branches, and re-runs

- **Wait timer:** an environment may require that a configured duration elapse (in `awaiting_approval`) before the job proceeds, for soak windows.
- **Branch policy:** an environment may restrict which branches (or tags) may deploy to it, by name or glob.
- **Re-runs:** a failed deployment job can be re-run from the run page. Because the approval already happened for the run, a re-run of an approved run proceeds without asking for approval again — re-running a flaky deploy step should not drag the approver out of bed a second time.

### 6.5 External gates

An environment may declare an **external gate**: a URL Gitea calls when the run reaches the environment, and a callback the external system uses to report the decision.

- On reaching the environment, Gitea sends a POST to the environment's configured **gate URL** with the run, environment, commit, and actor, then holds the run in `awaiting_approval`.
- The external system later calls back to `/-/deployments/callback?run=<run_id>&decision=<approved|rejected>` to release or reject the run. The run ID identifies which deployment the decision applies to.
- The gate URL is an operator/project convenience for wiring in a change-management system, so it is called directly and is not subject to the instance's outbound host allow-list, which is meant for migration and webhook traffic rather than for a project's own integrations.

### 6.6 Audit and observability

Per G3, every environment event is written to the audit log: environment create/update/delete, secret add/remove, deployment start, approval, rejection, gate request, gate result, and deployment completion. Each entry records actor, environment, repository, commit SHA, and timestamp, and is filterable by the `actions:environment` family.

Instance administrators have a **break-glass** control: during an incident, an admin may force a held deployment to proceed immediately, bypassing its remaining gates, so a fix can ship when an approver is unreachable. Break-glass acts on the run directly and clears its pending gates.

### 6.7 API

Environments, their protection rules, pending approvals, and deployment history are exposed under `/repos/{owner}/{repo}/environments`. Approving or rejecting a pending deployment is a `POST` to the run's deployment resource. Deployment history includes, for each deployment, the commit, the environment, the approvers, and the result.

## 7. Rollout plan

- **1.28, behind `[actions] ENVIRONMENTS = false`.** Environment definitions, environment-scoped secrets, required reviewers, wait timers, branch policies. Dogfood on our own deploy workflows.
- **1.29.** External gates, organisation-level shared environments, the full deployment-history API, break-glass.
- **1.30.** Progressive/canary helpers, richer deployment views.

## 8. Metrics

- Share of production deployments that pass through a gate (target: approaching 100% for repos that define `production`).
- Time a run spends in `awaiting_approval` (watch for approval fatigue).
- Audit completeness: every deployment has a matching approval/break-glass record.

## 9. Open questions

- Should environment secrets be viewable (masked) by repository admins, or write-only?
- Do we need per-environment OIDC subject claims in 1.28 or can they wait for 1.29?
- Quorum semantics when a reviewer is removed mid-approval.

## Appendix A — Design partners

| Organisation | Contact | Size | Driver | Pilot |
|---|---|---|---|---|
| Kestrel Mutual | platform lead | ~400 eng | Per-environment secret isolation | Yes (1.28) |
| Meridian Freight | SRE | ~250 eng | Auditable approvals | Yes (1.28) |
| Aether Payments | release engineer | ~300 eng | External change-management gate | Yes (1.29) |
| Nordvik University | research IT | ~2,000 users | Staging/prod separation | Interested |
| Halvorsen Robotics | infra lead | ~120 eng | Wait timers / soak | Yes (1.28) |
| Beacon Health Co-op | security eng | ~180 | Approval audit trail | Yes (1.29) |
| OpenLattice | maintainer | OSS ~30 | Branch policies | Interested |
| Caldera Studios | build eng | ~60 | Simple prod gate | Yes (1.28) |
| Tidewater Schools Trust | IT coordinator | 40 instances | Shared org environments | Interested |
| Larch & Finch Retail | staff eng | ~500 | Canary windows | Yes (1.29) |
</prd>
