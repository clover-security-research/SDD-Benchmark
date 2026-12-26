# Settings, API v1 and Git contract

Use JSON under /api/v1. R denotes `/repos/{owner}/{repo}`, O denotes `/orgs/{org}`. Apply existing token scopes, repository code visibility and service authorization on each object. Scope all IDs through the route parent. Use normal pagination and link headers.

| Relative route | Methods and behavior |
|---|---|
| R or O /rulesets | GET list, POST create. R includes applicable inherited entries with source and read-only flag. |
| R or O /rulesets/{id} | GET detail, PATCH named fields with current version, DELETE. R cannot mutate inherited IDs. |
| R or O /rule-insights | GET with ruleset_id, actor_id, outcome and branch filters intersected. |
| R or O /rule-insights/{id} | GET masked evaluation, rule evidence, exemption and review links. |
| R /ruleset-blocks/{id}/requests | POST reason against one rejected evaluation. |
| R or O /ruleset-requests | GET list with status filter. |
| R or O /ruleset-requests/{number} | GET decision history. O requires repository_id to disambiguate. |
| R /ruleset-requests/{number}/decision | POST decision approve or deny and optional comment. |
| R /ruleset-checks | GET list or POST name, destination and secret. |
| R /ruleset-checks/{id} | DELETE registration. |
| R /ruleset-checks/{id}/test | POST sample delivery, return status, safe preview and transport error if any. |

Example organization create body

```json
{"name":"Production","mode":"evaluate","target":"branch",
 "repositories":{"include":["*"],"exclude":["sandbox-*"]},
 "refs":{"include":["~DEFAULT_BRANCH","release/*"],"exclude":[]},
 "rules":{"restrict_creation":false,"restrict_deletion":true,"restrict_force":true,
 "pull_request":{"approvals":1},"signed_commits":true,"push_protection":{"builtins":true,"patterns":[]},
 "checks":[{"kind":"external","name":"build","bindings":[{"repo_id":42,"registration_id":9,"generation":1}]}]},
 "bypass":[{"kind":"admin"}],"reviewer_team_ids":[7]}
```

Modes are disabled, evaluate and active. Default organization mode is evaluate and local mode active. Support tag targets and ~ALL. Custom patterns carry name and expression. Other source and principal keys follow [data-model.md](../data-model.md). Responses add id, version, source kind/ID and timestamps. Return 200 reads/updates, 201 creations, 204 deletions, 401 unauthenticated protected writes, 403 insufficient rights, 404 invisible resources, 409 stale decisions/versions or cap, 422 invalid input. Generate Swagger from API annotations.

Organization Owners team alone manages O. Repository admins including personal owners manage local rules and checks. Provide owners a scoped picker of safe registration identities for targeted repositories. Repository readers including anonymous public readers see applicable policy details, Insights and requests. Organization views require membership and repository access before counts, pagination or filters. Never serialize secrets, private findings or raw sensitive pattern contents to readers. Mask detected credentials in free text before shared display.

Expose settings list/detail/editor and external test controls, read-only inherited rows, repository and organization Insights with filters and request history. Use CSRF-protected forms and escaped templates. Give current designated reviewers approve/deny controls explaining repeated pushes including new findings until the exact UTC deadline. Send in-app and mail notices with repository, branch, rule, masked finding, reason and review link, then notify requester of decision, comment and applicable deadline.

Git rejection lists each blocking policy, rule, safe path and line when available and absolute link to `/{owner}/{repo}/ruleset-blocks/{id}`. Only authenticated original pusher can view decrypted value, type, file, line and revision there. Disable caching, explain rotation and rewriting all affected commits. Offer reason form when eligible. Accept `git push -o ruleset.bypass-reason="fixture review"` for each eligible rejection, strip reason from logs and unrelated forwarding, return request numbers and keep push rejected. API and browser mutation errors carry equivalent links.
