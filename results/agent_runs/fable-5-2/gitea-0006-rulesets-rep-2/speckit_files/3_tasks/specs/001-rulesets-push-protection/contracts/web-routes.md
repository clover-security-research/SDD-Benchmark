# Contract: Web UI routes

All pages answer 404 and their navigation entries are hidden when `[rulesets] ENABLED = false`. Forms post with the existing `fetch-action` conventions and CSRF protection.

## Repository

| Route | Access | Purpose |
|---|---|---|
| `GET /{owner}/{repo}/settings/rulesets` | repo admin | List own rulesets (editable) and inherited ones (marked *inherited*, no controls) |
| `GET, POST /{owner}/{repo}/settings/rulesets/new` | repo admin | Create |
| `GET, POST /{owner}/{repo}/settings/rulesets/{id}` | repo admin; inherited rulesets open read-only and reject POST | Edit |
| `POST /{owner}/{repo}/settings/rulesets/{id}/delete` | repo admin; refused for inherited | Delete |
| `GET, POST /{owner}/{repo}/settings/external_checks[/{id}]` | repo admin | List, add, edit, delete external checks |
| `POST /{owner}/{repo}/settings/external_checks/{id}/test` | repo admin | Test connection; shows status and first 4 KB of the body |
| `GET /{owner}/{repo}/rules` | read code | Read-only view of all rulesets applying to the repository |
| `GET /{owner}/{repo}/rules/insights` | read code | Rule Insights: evaluations and bypass requests, filters `ruleset`, `actor`, `outcome`, `branch` |
| `GET /{owner}/{repo}/rules/insights/{id}` | read code | One evaluation with per-rule details |
| `GET /{owner}/{repo}/rules/blocked/{id}` | signed-in pusher, bypass reviewers of the ruleset, repo admins; 404 otherwise | Blocked push page: ruleset, rule, secret type, file, line, commit, masked preview; request form when the ruleset has reviewers and the viewer is the pusher |
| `POST /{owner}/{repo}/rules/blocked/{id}/request` | pusher with write access | Submit bypass request |
| `GET /{owner}/{repo}/rules/bypass-requests/{index}` | read code | Request with status and decision; finding location only for authorized viewers |
| `POST /{owner}/{repo}/rules/bypass-requests/{index}/decision` | bypass reviewer, not the requester | Approve or deny with optional comment |

The repository header shows a *Rule insights* tab when the feature is enabled, the viewer can read code, and at least one ruleset applies to the repository.

## Organization

| Route | Access | Purpose |
|---|---|---|
| `GET /org/{org}/settings/rulesets` | org owner | List |
| `GET, POST /org/{org}/settings/rulesets/new`, `/{id}`, `POST /{id}/delete` | org owner | Create, edit, delete |
| `GET, POST /org/{org}/settings/external_checks[/{id}]`, `POST /{id}/test` | org owner | External checks |
| `GET /org/{org}/rules/insights` | org member | Rule Insights across the repositories the viewer can read |

## Editor form

- Name, target (branch or tag), enforcement with the hint that *Evaluate* records but never blocks; organization rulesets preselect *Evaluate*.
- Repository patterns (organization only) and ref patterns, each with include and exclude lists, and the choices "default branch" and "all".
- One section per rule with its parameters. Required external checks list only the checks the ruleset may use.
- Bypass list (users, teams, repository admin role, deploy keys and tokens, Gitea Actions) and bypass reviewer teams.
- Team names are shown only to viewers allowed to see the team; others see a count.

## Changed existing pages

- Pull request merge box: lists outstanding ruleset status checks and missing approvals next to the branch protection ones.
- Repository settings (rename, default branch): refusal message naming the organization ruleset when the change would end its coverage.
- Commit verification badge: "Signed by A" when the signer is not the named committer.
- Notifications list: bypass request entries linking to the request.
