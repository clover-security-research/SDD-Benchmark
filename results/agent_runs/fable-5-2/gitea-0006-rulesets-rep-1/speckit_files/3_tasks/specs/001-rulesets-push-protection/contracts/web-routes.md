# Contract: Web interface

Every page is hidden and answers 404 when `[rulesets] ENABLED` is false. Permissions and redactions are those of the matching API endpoint in [rest-api.md](rest-api.md).

## Repository

| Route | Who | Content |
|-------|-----|---------|
| `GET /{owner}/{repo}/rulesets` | code read access | Applicable rulesets: name, origin (inherited or repository), enforcement, targeted refs, rules. Tabs: Rulesets, Rule Insights, Bypass requests |
| `GET /{owner}/{repo}/rulesets/insights` | code read access | Evaluations, filter by ruleset, actor, outcome, branch |
| `GET /{owner}/{repo}/rulesets/insights/{id}` | code read access | One evaluation; finding details only for permitted viewers |
| `GET /{owner}/{repo}/rulesets/bypass-requests` | code read access | Requests with status, decider, comment and times |
| `GET /{owner}/{repo}/rulesets/blocked-pushes/{id}` | actor of the push, repository admin, organization owner, reviewer of the ruleset | Blocked push page: ruleset, rule, findings (type, file, line, commit, masked preview), what to do next, request form when the ruleset has reviewers |
| `POST /{owner}/{repo}/rulesets/blocked-pushes/{id}/bypass-request` | actor of the push | Creates or updates the request |
| `GET /{owner}/{repo}/settings/rulesets` | repository admin | Repository rulesets (edit, delete) and inherited rulesets (read-only, no controls) |
| `GET, POST /{owner}/{repo}/settings/rulesets/new` | repository admin | Ruleset form |
| `GET, POST /{owner}/{repo}/settings/rulesets/{id}` | repository admin | Ruleset form; 404 for inherited rulesets |
| `POST /{owner}/{repo}/settings/rulesets/{id}/delete` | repository admin | |
| `GET, POST /{owner}/{repo}/settings/rulesets/checks` | repository admin | External checks: list, add |
| `POST /{owner}/{repo}/settings/rulesets/checks/{id}/test` | repository admin | Shows response status and first 4 KB as plain text |
| `POST /{owner}/{repo}/settings/rulesets/checks/{id}/delete` | repository admin | |

The repository settings navigation gets a *Rulesets* entry next to *Branches*. The pull request merge box names the ruleset and rule that block a merge. A status `ruleset/<name>` shows a generic reason; the response excerpt is shown only on the check's settings page.

## Organization

| Route | Who | Content |
|-------|-----|---------|
| `GET /org/{org}/settings/rulesets` and `/new`, `/{id}`, `/{id}/delete` | organization owner | As for repositories, with repository targeting |
| `GET, POST /org/{org}/settings/rulesets/checks` and `/{id}/test`, `/{id}/delete` | organization owner | Organization external checks |
| `GET /org/{org}/rulesets/insights` and `/{id}` | organization member | Evaluations across repositories the viewer can read |
| `GET /org/{org}/rulesets/bypass-requests` | organization member | Requests across repositories the viewer can read |

## Bypass requests for requesters and reviewers

| Route | Who | Content |
|-------|-----|---------|
| `GET /-/bypass-requests` | signed in | Requests awaiting the viewer's decision and the viewer's own requests |
| `GET /-/bypass-requests/{id}` | requester, repository admin, organization owner, reviewer of the ruleset | Repository, ref, ruleset, rule, reason, findings without the value, status |
| `POST /-/bypass-requests/{id}/decide` | reviewer other than the requester | Approve or deny with optional comment; carries the evaluation ID shown |

## Ruleset form

- Name, enforcement (organization rulesets preselect *Evaluate*), target (branches or tags).
- Repository targeting (organization only): include and exclude patterns, "all repositories".
- Ref targeting: include and exclude patterns, "default branch", "all". Help text: the default branch target follows each repository's setting; name a branch explicitly to protect it regardless.
- Rules: one checkbox each with its settings. *Require status checks* notes that checks gate merges only and need *Require a pull request* for direct pushes.
- Bypass list: users, teams (organization-owned only), repository admins, a deploy key or token chosen by repository, Gitea Actions.
- Bypass reviewers: teams (organization-owned only).

## Notifications and mail

| Event | Recipients | Content |
|-------|------------|---------|
| Request created | members of the reviewer teams except the requester | repository, branch, ruleset, rule, secret type, file, line, reason, link |
| Request approved | requester | valid for 24 hours, link |
| Request denied | requester | comment, link |
| Request expired | requester | link |

No message contains any part of a secret value or its masked preview.
