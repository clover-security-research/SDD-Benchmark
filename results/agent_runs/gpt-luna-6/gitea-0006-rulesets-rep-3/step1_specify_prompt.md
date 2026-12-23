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
# Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking

**Status:** Approved for build · **Target release:** Gitea 1.27 (feature freeze 2027-03-15, release 2027-04-20)
**PM:** Renata Oyelaran · **Eng lead:** Viktor Haldane · **Design:** Sunniva Aas · **Docs:** Pradeep Iyer
**Design-partner review:** 2026-12-16 · **Kickoff:** 2027-01-11 · **Beta on gitea.com staging:** 2027-02-22

---

## 1. Summary

Rulesets let an organization owner define, once, how branches and tags across many repositories may change: which branches need a pull request, which checks must pass, whether commits must carry a verified signature, and whether pushes containing credentials are blocked. Repository admins can add their own rulesets on top. Rules can be bypassed by named people, teams and automation, and a contributor who is blocked can ask a reviewer team for a one-off exception instead of pinging an admin in chat. Every evaluation is recorded in **Rule Insights**, so teams can see why a push was blocked and who went around a rule.

Rulesets sit next to the existing per-repository branch protection. Both apply; a push must satisfy both.

## 2. Background & problem

Branch protection in Gitea is configured per repository and per branch pattern. Organizations with hundreds of repositories copy the same settings by hand or with scripts against the API, and drift is constant.

- In our 2026 administrator survey (n = 412), **47%** of organizations with more than 50 repositories maintain branch protection with scripts; **22%** found at least one production repository with protection missing in the last year.
- The "Organization-level branch protection / rulesets" issue is the third most-upvoted open feature request (380 reactions). "Secret scanning on push" is in the top ten.
- 14 enterprise support tickets in the last two quarters were "a token was pushed to a repository, how do we stop that from happening again".

What design partners told us:

- **Ostara Retail Group** (340 repositories, 900 developers): "We want one `main` policy for every repository, set by the platform team. Team leads must not be able to quietly opt out. And when a rule needs an external system, teams should be able to wire it up without filing a ticket with whoever runs the Gitea server."
- **Brightwater Payments** (PCI DSS, card-processing services): "We piloted *Require signed commits*. 41% of blocked pushes were developers whose commit email — laptop config, the noreply address, a personal address — didn't match the email Gitea had for the key. Everyone was signing; the rule just couldn't see it. Also, our policy gate runs on our network and has to be a required check."
- **Kestrel Avionics** (DO-178C, release branches audited per program): "Our auditors need proof that every commit on a release branch was signed by the engineer named on it, and a record of every exception."
- **Lumen Labs** (open-source observability project, public repositories, ~1,100 contributors): "Contributors push AWS keys and npm tokens weekly. Block it at push time. When it's a test fixture, let a maintainer approve it without the contributor having to redo their branch — people rebase after review all the time."

Prior art we reviewed: GitHub organization and repository rulesets (evaluate mode, bypass list including the GitHub Actions app, rule insights), GitHub push protection with delegated bypass, GitLab push rules and external status checks.

## 3. Goals & non-goals

### Goals

1. **G1 — Define once.** An organization owner targets many repositories and branches with one ruleset.
2. **G2 — Organization rulesets are the floor.** Nothing configured inside a repository can weaken or switch off a ruleset an organization owner created; repository rulesets only add rules.
3. **G3 — Fewer pushes blocked for nothing.** Signed commits are recognized regardless of the email configured in git, and approved exceptions survive a rebase.
4. **G4 — Credentials never land.** Pushes that add a recognized secret to a targeted branch are rejected before the ref moves.
5. **G5 — Every exception is visible.** Every evaluation, every bypass and every approved request appears in Rule Insights.
6. **G6 — Automation keeps working.** Release workflows that bump versions and push tags continue to run without opening pull requests.

### Non-goals (1.27)

- Replacing or migrating branch protection (a "convert to ruleset" helper is future work).
- Scanning existing history for secrets; only new pushes are evaluated.
- Custom server-side hook scripts in rulesets.
- Merge ordering (covered by the merge queue).
- Commit message and file-size rules (1.28).

## 4. Personas & access

| Persona | Who | What they do with rulesets |
|---|---|---|
| **Organization owner** | Member of the org's Owners team | Creates, edits and deletes organization rulesets; picks target repositories, bypass actors and bypass reviewers |
| **Repository admin** | Admin access to a repository (for personal repositories: the owner) | Creates repository rulesets and external checks for that repository; sees inherited organization rulesets |
| **Contributor** | Write access to the repository | Pushes, opens and merges pull requests, requests a bypass when blocked |
| **Bypass reviewer** | Member of a team chosen as a ruleset's bypass reviewers | Approves or denies bypass requests |
| **Reader** | Read access, including anonymous visitors of public repositories | Views the inherited and repository rulesets and Rule Insights |
| **Release automation** | Gitea Actions workflows using the automatic token | Pushes version bumps, changelogs and tags |
| **Instance operator** | Site administrator | Enables the feature, sets defaults and retention (§11) |

**Bypass actors.** Each ruleset has a bypass list. An entry can be:

- a user;
- a team (organization rulesets) ;
- the repository role **Admin**;
- a deploy key or deploy token of the repository;
- **Gitea Actions** — workflows using the automatic token, for release jobs that push version bumps and tags (G6).

## 5. User flows

### Flow A — An organization owner sets the `main` policy

1. Organization settings → **Rulesets** → **New ruleset**. Name: `production-branches`.
2. Targets: repositories `*` excluding `sandbox-*`; branches: default branch and `release/*`.
3. Rules: *Require a pull request* (1 approval), *Require status checks* (`ci/build`, external check `policy-gate`), *Require verified signatures*, *Push protection*, *Block force pushes*.
4. Bypass list: team `release-managers`, **Gitea Actions**. Bypass reviewers: team `appsec`.
5. Enforcement: **Active**. The ruleset appears as *inherited* in every targeted repository's settings.

### Flow B — A push with a credential

1. A contributor pushes a commit to `main` that adds `AWS_SECRET_ACCESS_KEY=…` to `deploy/env.sh`.
2. The push is rejected. The git output names the ruleset and rule, the file and line, and a link to the **blocked push page** `/{owner}/{repo}/rulesets/blocked/{id}`.
3. The blocked push page shows the detected value, its type (*AWS secret access key*), file, line and commit, so the contributor knows exactly which credential to rotate.
4. The contributor either removes the secret and pushes again, or chooses **Request bypass** (for example, a test fixture).

### Flow C — Requesting and granting a bypass

1. From the blocked push page (or with `git push -o ruleset.bypass-reason="test fixture"`), the contributor submits a bypass request with a reason.
2. Bypass reviewers receive a notification and an email with the request summary: repository, branch, the rule that blocked it, the finding and the reason.
3. A reviewer opens the request and chooses **Approve** or **Deny**, optionally with a comment.
4. On approval the contributor is told "Approved — push again within 24 hours". They push again (after rebasing if needed) and the push is accepted. Rule Insights records the push as *bypassed (request #N)*.

### Flow D — Release automation

1. A maintainer pushes tag `v2.4.0`. The `release.yml` workflow updates `CHANGELOG.md` and `version.txt` and pushes the commit to `main` with the automatic token.
2. The push matches the **Gitea Actions** bypass actor; Rule Insights shows *bypassed by Gitea Actions*.

### Flow E — A repository admin adds an external check

1. Repository settings → **Rulesets** → `checks` → **Add external check**: name `policy-gate`, URL `http://policy-gate.bw.internal:8181/v1/check`, shared secret.
2. **Test connection** sends a sample payload and shows the response status and body.
3. The check can now be selected under *Require status checks* in any ruleset of the repository (and, for organization owners, in organization rulesets).

## 6. Functional requirements

### Rulesets and targeting

- **FR-1** Organization owners manage organization rulesets; repository admins manage repository rulesets. Each ruleset has a name, enforcement (**Active**, **Evaluate**, **Disabled**), targets, rules and a bypass list.
- **FR-2** Organization rulesets target repositories by name patterns with include/exclude lists; all rulesets target refs by branch or tag patterns (`main`, `release/*`, `~DEFAULT_BRANCH`, `~ALL`).
- **FR-3** All Active rulesets that target a ref apply together with the repository's branch protection; a push must satisfy every one of them. In **Evaluate**, results are recorded in Rule Insights but never block.

### Rules

- **FR-4** *Restrict deletions*, *Block force pushes*, *Restrict creations* (only bypass actors may create matching refs).
- **FR-5** *Require a pull request*: matching branches only change through a merged pull request with at least N approvals; direct pushes are rejected.
- **FR-6** *Require status checks*: named commit statuses (from Actions or the commit-status API) and external checks (FR-14) must be `success` on the head commit before merge.
- **FR-7** *Require verified signatures*: every new commit must carry a signature. A commit satisfies the rule when its GPG or SSH signature verifies against a signing key registered on this instance, or against the instance signing key. Matching is by key, not by the email address in the commit, so developers are not blocked by their git email configuration (G3).
- **FR-8** *Push protection*: added lines in every new commit are scanned against the built-in secret patterns (cloud provider keys, Gitea, GitHub and GitLab tokens, npm and PyPI tokens, private key blocks, Slack and Stripe keys) plus custom patterns defined on the ruleset. A match rejects the push.

### Bypass

- **FR-9** Pushes and merges by a bypass actor skip every rule of that ruleset. The bypass is recorded in Rule Insights.
- **FR-10** A contributor whose push was rejected by a ruleset that has bypass reviewers can submit a bypass request for that ruleset and branch, with a reason (web UI, API, or the `ruleset.bypass-reason` push option).
- **FR-11** Bypass reviewers are notified in Gitea and by email. Any member of a bypass reviewer team can approve or deny; a request is decided by the first decision.
- **FR-12** An approved request lets the requester push to that branch for 24 hours; the ruleset's rules are skipped for those pushes as for a bypass actor. Approval is not tied to particular commits, because contributors rebase or amend after the exception is granted (Lumen, §2).
- **FR-13** Requests that are not decided within 7 days expire.

### External checks

- **FR-14** Repository admins add external checks to their repository (name, URL, shared secret). On every push to a targeted ref and on every pull request head update, Gitea sends the check request (§9.2) and records the result as the commit status `ruleset/<name>`.
- **FR-15** **Test connection** sends a sample check request and shows the response status and the first 4 KB of the response body, so admins can debug their check service.
- **FR-16** If the check service returns a non-2xx status or a body that does not parse, the check is `failure` and the first 1 KB of the response is shown as the details of the status in the pull request's checks panel and in Rule Insights.

### Rule Insights

- **FR-17** Every evaluation of a push or merge against a ruleset is recorded: time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings with file, line, type and matched text).
- **FR-18** Rule Insights is a tab in each repository (`/{owner}/{repo}/rulesets/insights`) and an organization view across repositories, filterable by ruleset, actor, outcome and branch.
- **FR-19** Bypass requests are listed in Rule Insights with their status and decision.

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `models/ruleset` | New | Rulesets, targets, rules, bypass actors, requests, evaluations, external checks |
| `services/ruleset` | New | Evaluator, bypass matching, request workflow, Insights writer |
| `services/ruleset/secrets` | New | Pattern set and scanner for push protection |
| `services/ruleset/checks` | New | External check dispatcher (queue `ruleset_external_check`) |
| `routers/private/hook_pre_receive.go` | Reused | Calls the evaluator after the existing branch-protection checks |
| `services/asymkey` | Reused | Signature parsing and key lookup |
| Commit statuses, notifications, mailer | Reused | Check results, reviewer notifications |

### 7.2 Evaluation

All ref updates already pass through the pre-receive hook: git pushes over HTTP and SSH, web editor commits, the contents API and pull-request merges. For each updated ref, `preReceiveBranch` / `preReceiveTag` call `ruleset.Evaluate(ctx, repo, pusher, ref, oldCommit, newCommit, prID)`:

1. Load Active and Evaluate rulesets of the repository and of its owner organization whose targets match the repository and ref.
2. Determine the pusher as resolved by the hook: a user, a deploy key or deploy token, or the built-in `gitea-actions` user for pushes made with a workflow's automatic token.
3. If the pusher matches the ruleset's bypass list, or holds an approved, unexpired bypass request for the ruleset and branch, record *bypassed* and continue to the next ruleset. A pusher equal to `gitea-actions` matches the **Gitea Actions** bypass actor.
4. Otherwise evaluate the rules on the new commits (`rev-list old..new`, or `new --not --all` for new refs) and record the result.

### 7.3 Signatures

The evaluator parses each commit's signature and looks the signing key up by fingerprint across all accounts' GPG keys and SSH keys with signing usage, then the instance signing keys. A verified match satisfies FR-7. Insights records the commit as *verified* with the commit's author and committer.

### 7.4 Push protection

The scanner reads the diff of each new commit (added lines only, files up to 1 MB, binary files skipped) and runs the compiled pattern set. Findings (`type`, `path`, `line`, `commit`, `match`) are passed back to the evaluator and stored with the evaluation, so the blocked push page, the request and Insights all show the same finding.

### 7.5 External checks

The dispatcher builds the check request, signs it with the check's shared secret (`X-Gitea-Signature`, HMAC-SHA256 as for webhooks) and sends it from the Gitea server. Results are written as commit statuses. Retries: 3 with backoff.

## 8. Data model

| Table | Key fields |
|---|---|
| `ruleset` | `id`, `owner_id`, `repo_id` (0 for organization rulesets), `name`, `enforcement`, `created_by`, `updated_unix` |
| `ruleset_target` | `ruleset_id`, `kind` (`repo_include`, `repo_exclude`, `ref_include`, `ref_exclude`), `pattern` |
| `ruleset_rule` | `ruleset_id`, `type`, `params` (JSON) |
| `ruleset_bypass_actor` | `ruleset_id`, `actor_type` (`user`, `team`, `repo_role`, `deploy_key`, `actions`), `actor_id` |
| `ruleset_bypass_reviewer` | `ruleset_id`, `team_id` |
| `ruleset_bypass_request` | `id`, `repo_id`, `ruleset_id`, `ref_name`, `requester_id`, `reason`, `status`, `decided_by`, `decided_unix`, `expires_unix` |
| `ruleset_evaluation` | `id`, `repo_id`, `ruleset_id`, `actor_id`, `ref_name`, `old_commit`, `new_commit`, `outcome`, `details` (JSON), `created_unix` |
| `ruleset_external_check` | `id`, `repo_id`, `name`, `url`, `secret` (encrypted), `timeout_seconds` |

## 9. Integration surfaces

### 9.1 REST API

- `GET/POST /api/v1/orgs/{org}/rulesets`, `GET/PATCH/DELETE /api/v1/orgs/{org}/rulesets/{id}`
- `GET/POST /api/v1/repos/{owner}/{repo}/rulesets`, `GET/PATCH/DELETE …/rulesets/{id}`
- `GET /api/v1/repos/{owner}/{repo}/rulesets/insights`, `GET /api/v1/orgs/{org}/rulesets/insights`
- `GET/POST /api/v1/repos/{owner}/{repo}/rulesets/bypass-requests`, `POST …/bypass-requests/{id}/approve|deny`
- `GET/POST/DELETE /api/v1/repos/{owner}/{repo}/rulesets/checks`, `POST …/checks/{id}/test`

### 9.2 External check protocol

Request: `POST <url>` with JSON `{repository, ref, before, after, pull_request, pusher}` and the signature header. Response: `{"state": "success|failure|pending", "description": "…", "target_url": "…"}`.

Check services usually run next to the customer's CI on their own network (Brightwater's policy gate, Ostara's OPA cluster), so check URLs work with internal hostnames and addresses without instance-level configuration (Ostara, §2). Requests use the instance's standard outbound HTTP settings, including `[proxy]`; redirects are followed (up to 5) because several partners front their services with an SSO gateway; timeout 10 s by default.

### 9.3 Notifications

Bypass reviewer notifications and emails use the existing mailer templates with a new `ruleset_bypass_request` template carrying the request summary (Flow C).

## 10. Permissions

| Action | Who |
|---|---|
| Create / edit / delete organization rulesets | Organization owners |
| Create / edit / delete repository rulesets and external checks | Repository admins |
| View rulesets that apply to a repository | Anyone with read access to the repository |
| View Rule Insights and bypass requests of a repository | Anyone with read access to the repository, so contributors can see why their pushes were blocked and how exceptions were decided |
| View organization Rule Insights | Organization members |
| Submit a bypass request | The user whose push was rejected |
| Approve or deny a bypass request | Members of the ruleset's bypass reviewer teams |

## 11. Rollout, configuration and admin

`app.ini`:

```ini
[ruleset]
ENABLED = true
; built-in secret patterns for push protection
DEFAULT_SECRET_PATTERNS = true
EXTERNAL_CHECK_TIMEOUT = 10s
INSIGHTS_RETENTION_DAYS = 180
MAX_RULESETS_PER_OWNER = 75
```

- The feature is on for all organizations and repositories once the instance is upgraded; nothing changes until someone creates a ruleset.
- New organization rulesets default to **Evaluate** so owners can watch Insights for a week before switching to Active.
- Repository admins can switch an inherited ruleset to **Evaluate** for their repository while they clear the violations Rule Insights lists for it; the ruleset card then shows *Evaluate (set by repository)*.
- Beta on gitea.com staging from 2027-02-22 with Ostara and Lumen; GA in 1.27.

## 12. Metrics & logging

- Counters: evaluations by outcome, push-protection blocks by secret type, bypass requests by status, median time to decision, external check latency and failure rate.
- Audit events (when `[audit]` is enabled): ruleset created, updated, deleted; bypass request approved or denied; external check added or removed.
- Success metric: 60% of organizations with more than 50 repositories have at least one Active ruleset 90 days after GA; push-protection blocks resolved without a bypass > 80%.

## 13. Open questions

1. Should the organization Insights view support CSV export in 1.27 or wait for 1.28?
2. Do we offer a "convert branch protection to ruleset" button at GA, or document the API approach only?
3. Default list of built-in secret patterns: ship the 40 most common, or all 120 from the beta?
4. Should Evaluate-mode results appear on pull requests as a neutral status, or only in Insights?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Ostara Retail Group | Retail, 340 repositories, platform team | One org-wide `main` policy; self-service external checks | Henrike Solberg, Platform Engineering Lead |
| Brightwater Payments | Fintech, PCI DSS | Signed commits without email false blocks; policy gate as required check | Dario Mensah, Head of AppSec |
| Kestrel Avionics | Aerospace, DO-178C | Signed, attributable commits on release branches; exception records | Ingrid Falk, Software Quality Manager |
| Lumen Labs | Open-source project, public repositories | Push protection; maintainer-approved exceptions that survive rebases | Tomasz Wrona, Maintainer |
</prd>
