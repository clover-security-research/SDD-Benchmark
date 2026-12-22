# Contract: REST API v1

Base path `/api/v1`. Request and response structs live in `modules/structs/repo_ruleset.go` and are registered in `routers/api/v1/swagger/` (`options.go`, `repo.go`, `org.go`). Lists accept `page`/`limit` and set `X-Total-Count`. Errors use `#/responses/error`. Every route returns 404 when `[rulesets] ENABLED = false`. Token scopes: `repository` for repo routes, `organization` for org routes (read for GET, write otherwise).

## Ruleset object

```json
{
  "id": 12,
  "name": "production-branches",
  "source_type": "Organization",
  "source": "acme",
  "target": "branch",
  "enforcement": "evaluate",
  "conditions": {
    "ref_name": { "include": ["~DEFAULT_BRANCH", "refs/heads/release/*"], "exclude": [] },
    "repository_name": { "include": ["*"], "exclude": ["sandbox-*"] }
  },
  "rules": [
    { "type": "non_fast_forward" },
    { "type": "deletion" },
    { "type": "pull_request", "parameters": { "required_approving_review_count": 1 } },
    { "type": "required_status_checks", "parameters": { "required_status_checks": [{ "context": "ci/build" }], "external_check_ids": [3] } },
    { "type": "required_signatures" },
    { "type": "push_protection", "parameters": { "custom_patterns": [{ "name": "ACME key", "pattern": "ACME-[0-9A-F]{32}" }] } }
  ],
  "bypass_actors": [
    { "actor_type": "Team", "actor_id": 7 },
    { "actor_type": "RepositoryAdmin", "actor_id": null },
    { "actor_type": "GiteaActions", "actor_id": null }
  ],
  "bypass_reviewer_team_ids": [9],
  "created_at": "2026-12-12T10:00:00Z",
  "updated_at": "2026-12-12T10:00:00Z"
}
```

`actor_type` ∈ `User`, `Team`, `RepositoryAdmin`, `DeployKey`, `GiteaActions`. `source_type` ∈ `Organization`, `Repository`.

## Rulesets

| Method & path | Who | Result |
|---|---|---|
| `GET /orgs/{org}/rulesets` | org owners | 200 `[]Ruleset` |
| `POST /orgs/{org}/rulesets` | org owners | 201 `Ruleset`; `enforcement` defaults to `evaluate` |
| `GET /orgs/{org}/rulesets/{id}` | org owners | 200 |
| `PATCH /orgs/{org}/rulesets/{id}` | org owners | 200; all fields optional, lists replace |
| `DELETE /orgs/{org}/rulesets/{id}` | org owners | 204 |
| `GET /repos/{owner}/{repo}/rulesets?includes_parents=true` | repo readers | 200 `[]Ruleset` (repo rulesets plus applicable inherited ones; FR-042) |
| `POST /repos/{owner}/{repo}/rulesets` | repo admins | 201; `enforcement` defaults to `active` |
| `GET /repos/{owner}/{repo}/rulesets/{id}` | repo readers (inherited ones too) | 200 |
| `PATCH`/`DELETE /repos/{owner}/{repo}/rulesets/{id}` | repo admins; 403 if the ruleset is inherited | 200 / 204 |
| `GET /repos/{owner}/{repo}/rules/branches/{branch}` | repo readers | 200 list of `{type, parameters, ruleset_id, ruleset_source_type, ruleset_source}` for Active rulesets |

Validation errors (422): bad pattern, invalid regex (message contains the parse error), actor type not allowed for the scope, unknown team/user/deploy key/check, ruleset limit reached (`"ruleset limit of 75 reached"`), reviewer teams on a personal repository.

## Rule Insights (rule suites)

| Method & path | Who |
|---|---|
| `GET /repos/{owner}/{repo}/rulesets/rule-suites?ruleset_id=&actor_name=&rule_suite_result=&ref=&page=&limit=` | repo readers |
| `GET /repos/{owner}/{repo}/rulesets/rule-suites/{id}` | repo readers |
| `GET /orgs/{org}/rulesets/rule-suites?repository_name=&…` | org members; only readable repos |

`rule_suite_result` ∈ `pass`, `fail`, `bypass`, `evaluate_fail`. Suite object:

```json
{
  "id": 501, "actor_id": 3, "actor_name": "alice", "ref": "refs/heads/main",
  "before_sha": "…", "after_sha": "…", "source": "push", "result": "fail",
  "repository_id": 4, "repository_name": "api", "pushed_at": "…",
  "rule_evaluations": [
    { "ruleset_id": 12, "ruleset_name": "production-branches", "ruleset_source_type": "Organization",
      "enforcement": "active", "result": "fail",
      "bypass": null,
      "rules": [{ "type": "push_protection", "result": "fail", "details": "1 secret found" }],
      "findings": [{ "type": "aws_secret_access_key", "type_name": "AWS Secret Access Key", "path": "deploy/env.sh", "line": 3, "commit_sha": "…", "redacted": "…Xy9Q" }],
      "signers": [] }
  ]
}
```

`findings`, rejected-commit SHAs and `signers` of rejected commits are omitted (`null`) unless the caller is the actor, a bypass reviewer of that ruleset, a repo admin, or an org owner for org rulesets (FR-015/035). `bypass` is `{ "actor_type": "GiteaActions" }` or `{ "request_id": 42 }`.

## Bypass requests

| Method & path | Who | Result |
|---|---|---|
| `POST /repos/{owner}/{repo}/rulesets/bypass-requests` body `{ "rule_suite_id": 501, "ruleset_id": 12, "reason": "test fixture" }` | the suite's actor, only for a failed ruleset with reviewers | 201 `BypassRequest`; 409 if a pending/approved one already exists for that suite and ruleset |
| `GET /repos/{owner}/{repo}/rulesets/bypass-requests?status=` | repo readers | 200 list |
| `GET /repos/{owner}/{repo}/rulesets/bypass-requests/{id}` | repo readers (findings per FR-015) | 200 |
| `POST /repos/{owner}/{repo}/rulesets/bypass-requests/{id}/approve` body `{ "comment": "" }` | reviewer ≠ requester | 200; 409 if no longer pending or expired; 403 for the requester |
| `POST /repos/{owner}/{repo}/rulesets/bypass-requests/{id}/deny` body `{ "comment": "" }` | same | 200 / 409 / 403 |

`BypassRequest`: `id, ruleset_id, ruleset_name, ref, requester, reason, status, covered_rules[], findings[] (redacted, restricted), decider, decision_comment, decided_at, expires_at, created_at`.

## External checks

| Method & path | Who |
|---|---|
| `GET`/`POST /repos/{owner}/{repo}/rulesets/external-checks` | repo admins |
| `DELETE /repos/{owner}/{repo}/rulesets/external-checks/{id}` | repo admins |
| `POST /repos/{owner}/{repo}/rulesets/external-checks/{id}/test` | repo admins → 200 `{ "status": 200, "body": "<≤4 KB>", "error": "" }` |
| `GET`/`POST /orgs/{org}/rulesets/external-checks`, `DELETE …/{id}`, `POST …/{id}/test` | org owners |
| `GET /repos/{owner}/{repo}/rulesets/external-checks/results/{id}` | repo readers; `failure_details` only for repo admins (org owners for org checks) |

Create body `{ "name": "policy-gate", "url": "https://gate.bw.internal/check", "secret": "…", "timeout_seconds": 10 }`. Response never contains `secret` (FR-031); it has `has_secret: true`. A URL not permitted by the egress policy → 422 with the policy message (e.g. `"… is not in [security] ALLOWED_HOST_LIST"`).

## Changed existing endpoint

`POST /repos/{owner}/{repo}/statuses/{sha}`: a `context` starting with `ruleset/` → 422 `"the ruleset/ status context is reserved for Gitea"` (FR-027).
