# Proposed web, Git and REST contracts

Mount under /api/v1. R means /repos/{owner}/{repo}, O means /orgs/{org}. Use Gitea JSON errors, token scopes plus live resource permissions, page and limit pagination and Link headers. Return 200 for reads and updates, 201 for creation, 204 for deletion, 401 for missing required authentication, 403 for forbidden writes, 404 for invisible resources, 409 for stale revision, duplicate decision or capacity conflict and 422 for invalid input.

| Route | Contract |
| --- | --- |
| O or R /rulesets | GET list, POST create. R includes applicable inherited policies with scope, inherited and editable flags. O management requires Owners team, R management requires repository admin. |
| O or R /rulesets/{id} | GET detail, PUT full replacement with revision, DELETE. R cannot mutate inherited IDs. Readers see effective policy and safe actor labels, never credential material or inaccessible repository bindings. |
| O or R /rulesets/{id}/bindings/{repo_id}/{slot} | PUT with service_id or DELETE by policy manager. Validate targeted repository and slot. Provide Owners a safe selector of service IDs and names for targeted repositories. Removal leaves a required slot unbound. |
| R /ruleset-checks | Admin GET list and POST with name, url, secret. Return id, name and sanitized URL. DELETE /{id} retires. POST /{id}/test sends a sample and returns status, error category and inert preview only. |
| O or R /rule-insights | GET with optional policy_id, actor_id, outcome and branch combined by AND. Sort newest first with ID tie-break. GET /{id} returns decision, per-rule evidence, bypass source and publication state. |
| R /ruleset-requests | GET list, GET /{number} detail, POST with evaluation_id and nonblank reason. Require authenticated original rejected actor, blocking Active branch policy and configured reviewers. |
| R /ruleset-requests/{number}/decision | POST with decision approve or deny and optional comment. Only a current designated reviewer can win. Return status, reviewer, decided_at and valid_until when approved. |

Example organization creation body. Omit repositories for local policies.

```json
{
  "name":"Production",
  "mode":"evaluate",
  "repositories":{"include":["~ALL"],"exclude":["sandbox-*"]},
  "branches":{"include":["~DEFAULT_BRANCH","release/*"],"exclude":[]},
  "tags":{"include":[],"exclude":[]},
  "rules":{"pull_request":true,"minimum_approvals":1,"signatures":true,
    "restrict_create":false,"restrict_delete":true,"restrict_force":true,
    "statuses":["ci"],"external_slots":[],"builtins":true,"patterns":[]},
  "bypass":[],"reviewer_team_ids":[]
}
```

Modes are disabled, evaluate and active. Empty includes match nothing. Require at least one ref include. Exclusion wins. Accept ~DEFAULT_BRANCH only for branches. Patterns are name/expression objects. Bypass kinds are user, team, admin, deploy_key, token and actions with subject_id and repo_id where applicable. Outcomes are pass, fail, evaluate-fail and bypassed.

## User surfaces

Expose policy editors in organization and repository settings and check administration in repository settings. Show read-only inherited policy details to code readers. Repository Rule Insights and requests support anonymous public access. Organization Insights requires membership. Restrict rows, counts, filter choices, detail links and request evidence by repository read access before pagination. Escape all text. Render verified signer separately from author and committer.

Git rejection and web/API write errors identify each blocking policy and rule, commit, sanitized path and line plus a repository-relative blocked page /{owner}/{repo}/rule-insights/{id} rendered as an absolute URL for Git. The page offers the eligible actor a reason form. Accept the same reason via push option ruleset.bypass-reason on rejection for each eligible blocking evaluation. Never echo push options. Show reviewers that repeated changed pushes qualify for 24 hours. Send in-app and email notices with repository, branch, rule, masked finding, reason and link. Notify requester of decision, comment and approval deadline.

Use identical fixed masking for findings everywhere. Sanitize free text, paths, remote descriptions, previews and errors before persistence or notification, including configured matches and known secrets. Exclude request bodies, Git content, option values and response bodies from logging. Evaluate violations appear only in Insights.
