# Contract: Web UI routes and visibility

All pages are server-rendered Go templates. Routes are registered in `routers/web/web.go`; everything returns 404 when `[rulesets] ENABLED = false`.

## Repository

| Route | Access | Purpose |
|---|---|---|
| `/{owner}/{repo}/settings/rulesets` | repo admin | List repository rulesets (editable) and inherited organization rulesets (read-only, labelled *Inherited from {org}*). Navbar entry under *Branches*. |
| `/{owner}/{repo}/settings/rulesets/new?target=branch\|tag`, `/{id}` (GET/POST), `/{id}/delete` (POST) | repo admin | Create/edit/delete. An inherited ID renders read-only; POST returns 403. |
| `/{owner}/{repo}/settings/rulesets/external-checks` (+ `/new`, `/{id}/delete`, `/{id}/test`) | repo admin | Manage checks; Test connection shows status and ≤ 4 KB body. |
| `/{owner}/{repo}/rules` | repo reader | Read-only list of applicable rulesets (FR-042). |
| `/{owner}/{repo}/rules/insights` | repo reader | Evaluations with filters `ruleset`, `actor`, `outcome`, `ref`; paginated. |
| `/{owner}/{repo}/rules/insights/{suite_id}` | repo reader (details restricted) | Blocked push page: per ruleset, rules, findings, signer records, *Request bypass* form. |
| `/{owner}/{repo}/rules/bypass-requests` (+ `/{id}`, `/{id}/approve`, `/{id}/deny`) | repo reader to list; reviewer ≠ requester to decide | Requests with status, requester, reason, decider, time, comment. |
| `/{owner}/{repo}/rules/checks/{result_id}` | repo reader (details: repo admin; org owner for org checks) | External check result. |

## Organization

| Route | Access | Purpose |
|---|---|---|
| `/org/{org}/settings/rulesets` (+ `/new`, `/{id}`, `/{id}/delete`) | org owner | Org ruleset CRUD; new rulesets preselect *Evaluate*. |
| `/org/{org}/settings/rulesets/external-checks` (+ CRUD, test) | org owner | Org-level checks. |
| `/{org}/-/rules/insights` | org member | Cross-repo Insights, only repos the viewer can read, extra `repository` filter. |

## Restricted details (FR-015, FR-035)

Finding details (type, path, line, redacted value) and rejected commit details are rendered only for:

1. the suite's actor (pusher/merger),
2. members of a reviewer team of that ruleset,
3. repository admins,
4. organization owners, for organization rulesets.

Everyone else sees ruleset, rule, outcome and `N findings (details hidden)`. The full secret is never rendered or sent to the browser.

## Ruleset form

Fields: name; enforcement (Active / Evaluate / Disabled radio); target type; ref include/exclude pattern rows with presets *Default branch* and *All branches/tags*; repository include/exclude rows (org only); rule checkboxes with parameters (approvals count, status contexts as a list, external check multi-select, custom pattern rows); bypass list (user/team search dropdowns, *Repository admin*, deploy key dropdown (repo only), *Gitea Actions*); reviewer team dropdown (organization-owned only). Pattern rows use `web_src/js/features/repo-settings-ruleset.ts` (vanilla TS); the rest is plain form submission.

## Merge box and web editor

- The PR merge box lists failing ruleset rules (missing approvals, missing or failing checks with names) alongside branch protection messages.
- The web editor offers only *Create a new branch and start a pull request* when *Require a pull request* applies to the branch and the user is not a bypass actor.
