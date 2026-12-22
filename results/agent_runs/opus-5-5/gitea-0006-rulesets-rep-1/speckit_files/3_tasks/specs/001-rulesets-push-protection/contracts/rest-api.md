# Contract: REST API v1 — Rulesets

Base `/api/v1`. All routes require `[rulesets] ENABLED = true` (else `404`). Request/response structs live
in `modules/structs/repo_ruleset.go`, registered in `routers/api/v1/swagger/{options,repo,org}.go`;
regenerate with `make generate-swagger`. Lists support `page`/`limit` and set `X-Total-Count`.
Errors use `#/responses/error` (`default`). Field names follow GitHub rulesets where they exist.

## Permissions

| Scope | Read | Write |
|---|---|---|
| Repo rulesets, repo external checks | repo admin (`reqToken, reqAdmin`) | repo admin |
| Org rulesets, org external checks | org owner (`reqOrgOwnership`) | org owner |
| Repo evaluations & bypass requests | `reqRepoReader(unit.TypeCode)` (details filtered, see data-model) | create request: the rejected pusher; decide: reviewer ≠ requester |
| Org evaluations & bypass requests | org member; rows filtered to readable repos | — |

Token scopes: `repository` for repo routes, `organization` for org routes.

## Ruleset

```jsonc
// Ruleset (response)
{
  "id": 12,
  "name": "main-guard",
  "source_type": "Repository" | "Organization",
  "source": "acme/payments-api" | "acme",
  "enforcement": "active" | "evaluate" | "disabled",
  "conditions": {
    "ref_name": { "include": ["~DEFAULT_BRANCH", "refs/heads/release/*"], "exclude": [] },
    "repository_name": { "include": ["~ALL"], "exclude": ["sandbox-*"] }   // org only
  },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    { "type": "creation" },
    { "type": "pull_request", "parameters": { "required_approving_review_count": 1 } },
    { "type": "required_status_checks", "parameters": { "required_status_checks": [{ "context": "ci/build" }, { "context": "ruleset/policy-gate" }] } },
    { "type": "required_signatures" },
    { "type": "push_protection", "parameters": { "custom_patterns": [{ "name": "ACME key", "pattern": "ACME-[0-9A-F]{32}" }] } }
  ],
  "bypass_actors": [
    { "actor_type": "Team", "actor_id": 7, "actor_name": "release-managers" },
    { "actor_type": "RepositoryRole", "actor_id": 1, "actor_name": "admin" },
    { "actor_type": "DeployKey", "actor_id": 3, "actor_name": "ci-deploy" },
    { "actor_type": "GiteaActions", "actor_id": 0 },
    { "actor_type": "User", "actor_id": 2, "actor_name": "alice" }
  ],
  "bypass_reviewer_teams": [{ "id": 9, "name": "appsec" }],
  "current_user_can_bypass": "always" | "never",
  "created_at": "…", "updated_at": "…"
}
```

`CreateRulesetOption`: `name` (required), `enforcement` (default `evaluate` for org, `active` for repo),
`conditions` (required), `rules`, `bypass_actors` (`actor_type`, `actor_id`), `bypass_reviewer_team_ids`.
`EditRulesetOption`: same fields, all optional; arrays replace wholesale.

| Method & path | Success | Notes |
|---|---|---|
| `GET /repos/{owner}/{repo}/rulesets?includes_parents=true` | 200 `[]Ruleset` | `includes_parents` (default true) adds inherited org rulesets (read-only) |
| `POST /repos/{owner}/{repo}/rulesets` | 201 `Ruleset` | 422 validation; 422 "ruleset limit reached" |
| `GET /repos/{owner}/{repo}/rulesets/{id}` | 200 | inherited org ruleset readable here; id of another repo → 404 |
| `PATCH /repos/{owner}/{repo}/rulesets/{id}` | 200 | inherited org ruleset → 403 (FR-005) |
| `DELETE /repos/{owner}/{repo}/rulesets/{id}` | 204 | inherited → 403 |
| `GET/POST /orgs/{org}/rulesets` | 200 / 201 | |
| `GET/PATCH/DELETE /orgs/{org}/rulesets/{id}` | 200 / 200 / 204 | |

## External checks

```jsonc
// RulesetExternalCheck (response) — secret never returned
{ "id": 4, "name": "policy-gate", "url": "https://policy.internal/check", "timeout": 10,
  "has_secret": true, "source_type": "Repository" | "Organization", "status_context": "ruleset/policy-gate",
  "created_at": "…", "updated_at": "…" }
```

`CreateRulesetExternalCheckOption{name, url, secret, timeout}` (name, url, secret required);
`EditRulesetExternalCheckOption` (all optional; omitted/empty `secret` keeps the stored one).

| Method & path | Success | Notes |
|---|---|---|
| `GET/POST /repos/{owner}/{repo}/rulesets/external-checks` | 200 `[]` / 201 | list includes owner-org checks with `source_type: Organization` (read-only) |
| `GET/PATCH/DELETE /repos/{owner}/{repo}/rulesets/external-checks/{id}` | 200/200/204 | org check via repo path → 403 for write |
| `POST /repos/{owner}/{repo}/rulesets/external-checks/{id}/test` | 200 `RulesetExternalCheckTestResult` | |
| `GET/POST /orgs/{org}/rulesets/external-checks` and `/{id}`, `/{id}/test` | same | |

`RulesetExternalCheckTestResult{status_code int, body string (≤ 4096 bytes), error string}`.
Disallowed host → 422 `host not allowed by instance configuration` (on create, edit, test).
Delete of a check required by a ruleset → 409 with the ruleset names.

## Evaluations (Rule Insights)

```jsonc
// RulesetEvaluation
{ "id": 991, "push_id": "6f0c…", "repository": { "id": 5, "full_name": "acme/payments-api" },
  "ruleset_id": 12, "ruleset_name": "main-guard", "ruleset_source_type": "Organization",
  "enforcement": "active", "actor": { "id": 3, "login": "bob" } | null, "actor_name": "Gitea Actions",
  "ref": "refs/heads/main", "before_sha": "…", "after_sha": "…", "pull_request_id": 0,
  "result": "pass" | "fail" | "bypass" | "evaluate_fail",
  "bypass_actor_type": "Team", "bypass_request_id": 17,
  "rule_evaluations": [
    { "rule_type": "push_protection", "result": "fail", "details": "1 secret found",
      "findings": [{ "secret_type": "AWS secret access key", "path": "deploy/env.sh", "line": 12,
                     "commit_sha": "…", "redacted": "…AbCd" }],
      "commits": [], "checks": [] }
  ],
  "created_at": "…" }
```

`findings[].path/line/redacted` and commit author/committer emails are omitted for viewers without the
detail permission (FR-034). Fingerprints are never returned.

| Method & path | Success | Query filters |
|---|---|---|
| `GET /repos/{owner}/{repo}/rulesets/evaluations` | 200 `[]RulesetEvaluation` | `ruleset_id`, `actor` (login), `result`, `ref`, `push_id`, `page`, `limit` |
| `GET /repos/{owner}/{repo}/rulesets/evaluations/{id}` | 200 | |
| `GET /orgs/{org}/rulesets/evaluations` | 200 | same + `repo` (name); only readable repos |

## Bypass requests

```jsonc
// RulesetBypassRequest
{ "id": 17, "repository": {…}, "ruleset_id": 12, "ruleset_name": "main-guard", "ref": "refs/heads/main",
  "requester": {…user}, "reason": "test fixture", "status": "pending" | "approved" | "denied" | "expired",
  "covered_rules": ["push_protection"], "evaluation_id": 991, "push_id": "6f0c…",
  "decider": {…user} | null, "decision_comment": "", "decided_at": null, "expires_at": "…",
  "created_at": "…" }
```

| Method & path | Success | Notes |
|---|---|---|
| `GET /repos/{owner}/{repo}/bypass-requests` | 200 `[]` | filters `status`, `ruleset_id`, `requester`, `ref` |
| `POST /repos/{owner}/{repo}/bypass-requests` | 201 | body `CreateBypassRequestOption{push_id (required), ruleset_id (required), reason (required, ≤1000)}`; 403 if caller is not the pusher; 422 if ruleset has no reviewer teams or evaluation did not fail; existing pending request → 200 with it |
| `GET /repos/{owner}/{repo}/bypass-requests/{id}` | 200 | |
| `POST /repos/{owner}/{repo}/bypass-requests/{id}/decision` | 200 | body `BypassRequestDecisionOption{decision: "approve"\|"deny" (required), comment}`; 403 not a reviewer or self-approval; 409 already decided or expired |
| `GET /orgs/{org}/bypass-requests` | 200 | org-wide, readable repos only |

## Commit status (changed)

`POST /repos/{owner}/{repo}/statuses/{sha}` with `context` starting with `ruleset/` → **422**
`context prefix "ruleset/" is reserved` (FR-030). Applies to every non-dispatcher creator, including
Actions.
