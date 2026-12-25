# Contract: REST API v1

All routes are under `/api/v1`, documented with swagger comments, with request and response structs in `modules/structs/ruleset.go`. Lists take `page` and `limit` and set `X-Total-Count`. Errors use the default error response. All routes answer 404 when `[rulesets] ENABLED = false`. Token scopes follow the surrounding route groups (`repository` for `/repos`, `organization` for `/orgs`).

Permissions are the same as in the UI (FR-039) and are enforced in the service layer.

## Rulesets

| Method and path | Permission | Result |
|---|---|---|
| `GET /repos/{owner}/{repo}/rulesets?includes_parents=true` | read code | 200 list; with `includes_parents` (default true) inherited organization rulesets are included, marked `source_type: "Organization"` |
| `POST /repos/{owner}/{repo}/rulesets` | repo admin | 201 ruleset |
| `GET /repos/{owner}/{repo}/rulesets/{id}` | read code | 200 ruleset (own or inherited) |
| `PATCH /repos/{owner}/{repo}/rulesets/{id}` | repo admin; 403 for inherited | 200 ruleset |
| `DELETE /repos/{owner}/{repo}/rulesets/{id}` | repo admin; 403 for inherited | 204 |
| `GET /orgs/{org}/rulesets` | org owner | 200 list |
| `POST /orgs/{org}/rulesets` | org owner | 201 ruleset |
| `GET /orgs/{org}/rulesets/{id}` | org owner | 200 ruleset |
| `PATCH /orgs/{org}/rulesets/{id}` | org owner | 200 ruleset |
| `DELETE /orgs/{org}/rulesets/{id}` | org owner | 204 |

**Ruleset**

```json
{
  "id": 12,
  "name": "production-branches",
  "target": "branch",
  "source_type": "Organization",
  "source": "acme",
  "enforcement": "active",
  "conditions": {
    "ref_name": {"include": ["~DEFAULT_BRANCH", "refs/heads/release/*"], "exclude": []},
    "repository_name": {"include": ["~ALL"], "exclude": ["sandbox-*"]}
  },
  "rules": [
    {"type": "deletion"},
    {"type": "creation"},
    {"type": "non_fast_forward"},
    {"type": "pull_request", "parameters": {"required_approving_review_count": 1}},
    {"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": "ci/build"}], "external_checks": [{"id": 4, "name": "policy-gate"}]}},
    {"type": "required_signatures", "parameters": {"signer_must_be_committer": false}},
    {"type": "push_protection", "parameters": {"custom_patterns": [{"name": "internal-token", "pattern": "acme_[0-9a-f]{32}"}]}}
  ],
  "bypass_actors": [
    {"actor_type": "Team", "actor_id": 7},
    {"actor_type": "RepositoryRole", "actor_id": null},
    {"actor_type": "DeployKey", "actor_id": 3},
    {"actor_type": "User", "actor_id": 42},
    {"actor_type": "Actions", "actor_id": null}
  ],
  "bypass_reviewer_teams": [9],
  "created_at": "...",
  "updated_at": "..."
}
```

- `enforcement`: `disabled`, `evaluate`, `active`. Omitted on create: `evaluate` for organizations, `active` for repositories.
- `repository_name` only on organization rulesets.
- `bypass_actors` and `bypass_reviewer_teams` are returned only to callers allowed to see the teams; others get counts (`bypass_actor_count`, `bypass_reviewer_team_count`).
- Validation failures answer 422 with the reason (for example an invalid or too broad custom pattern, the ruleset limit, an external check of the wrong scope).

## Rule Insights

| Method and path | Permission | Result |
|---|---|---|
| `GET /repos/{owner}/{repo}/rulesets/rule-suites` | read code | 200 list of evaluations |
| `GET /repos/{owner}/{repo}/rulesets/rule-suites/{id}` | read code | 200 evaluation |
| `GET /orgs/{org}/rulesets/rule-suites` | org member | 200 list, limited to repositories the caller can read |

Filters: `ruleset_id`, `actor_name`, `rule_suite_result` (`pass`, `fail`, `bypassed`, `evaluate_fail`), `ref`.

**Evaluation**

```json
{
  "id": 501,
  "repository": "acme/shop",
  "actor": {"id": 42, "login": "dana"},
  "actor_details": {"workflow": "release.yml", "triggered_by": "dana"},
  "ref": "refs/heads/main",
  "before_sha": "...",
  "after_sha": "...",
  "ruleset": {"id": 12, "name": "production-branches", "source_type": "Organization"},
  "result": "fail",
  "bypass_request": null,
  "rule_evaluations": [
    {"type": "push_protection", "result": "fail",
     "findings": [{"secret_type": "aws_secret_access_key", "commit": "...", "path": "config/dev.env", "line": 4, "preview": "wJal********EY"}]},
    {"type": "required_signatures", "result": "pass", "signers": [{"commit": "...", "signer": "dana"}]}
  ],
  "pushed_at": "..."
}
```

`commit`, `path`, `line` and `preview` of a finding are present only for the pusher, bypass reviewers of that ruleset and repository admins; other callers receive `secret_type` only. No response contains a secret value or a fingerprint.

## Bypass requests

| Method and path | Permission | Result |
|---|---|---|
| `GET /repos/{owner}/{repo}/rulesets/bypass-requests` | read code | 200 list (`status` filter) |
| `GET /repos/{owner}/{repo}/rulesets/bypass-requests/{index}` | read code | 200 request |
| `POST /repos/{owner}/{repo}/rulesets/bypass-requests` | write code, and the caller is the pusher of the rejected evaluation | 201 request, or 200 with the existing open request |
| `POST /repos/{owner}/{repo}/rulesets/bypass-requests/{index}/decision` | bypass reviewer of the ruleset, not the requester | 200 request; 409 when already decided or expired |

Create body: `{"rule_suite_id": 501, "reason": "test fixture"}`. Decision body: `{"decision": "approved" | "denied", "comment": "..."}`.

A 422 is returned when the ruleset has no bypass reviewers or the evaluation was not a rejection.

**Bypass request**: `number`, `ruleset`, `ref`, `rule_types`, `secret_types`, `requester`, `reason`, `status` (`pending`, `approved`, `denied`, `expired`, `closed`), `decider`, `comment`, `decided_at`, `valid_until`, `created_at`. Finding locations follow the same visibility as in evaluations.

## External checks

| Method and path | Permission | Result |
|---|---|---|
| `GET /repos/{owner}/{repo}/external_checks` | repo admin | 200 list |
| `POST /repos/{owner}/{repo}/external_checks` | repo admin | 201 check |
| `PATCH /repos/{owner}/{repo}/external_checks/{id}` | repo admin | 200 check |
| `DELETE /repos/{owner}/{repo}/external_checks/{id}` | repo admin | 204; 409 while a ruleset requires it |
| `POST /repos/{owner}/{repo}/external_checks/{id}/tests` | repo admin | 200 `{ "status": 200, "body": "<first 4 KB>" }`; 422 when the destination is not allowed |
| same five under `/orgs/{org}/external_checks` | org owner | |

**External check**: `id`, `name`, `url`, `timeout`, `has_secret`, `created_at`, `updated_at`. Create and edit accept `secret`; no response ever contains it.

Results of runs appear as commit statuses `ruleset/<name>` in the existing status endpoints. The response excerpt of a failed run is included (`details`) only for repository admins.

## Changed existing endpoint

`POST /repos/{owner}/{repo}/statuses/{sha}` answers 422 when `context` starts with `ruleset/` (case-insensitive).

Existing endpoints that change refs (file contents, branches, tags, releases, merges) answer 403 or 409 as they do for branch protection today, with a message naming ruleset and rule.
