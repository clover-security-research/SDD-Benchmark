# Contract: REST API v1

Base path `/api/v1`. Field and path names follow GitHub's ruleset API where the concept exists; see [research.md](../research.md#r15-api-shape-prior-art) for the deviations. All list endpoints take `page` and `limit` and set `X-Total-Count`. Errors use the shared `#/responses/error` shape. When `[rulesets] ENABLED = false` every endpoint here answers `404`.

Request and response structs live in `modules/structs/ruleset.go` and are registered under `routers/api/v1/swagger/`.

## Access

| Level | Who |
|---|---|
| read | can read the repository's code (anonymous on public repositories) |
| member | organization member |
| party | pusher of the evaluation, reviewer of its ruleset who can read the repository, or repository admin |
| repo admin | `reqAdmin()` |
| org owner | `reqOrgOwnership()` |

Token scope: `repository` for `/repos/...`, `organization` for `/orgs/...`; write for mutating methods.

## Rulesets

| Method | Path | Access | Result |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/rulesets` | read | 200 `[Ruleset]`; `includes_parents` (default true) adds inherited organization rulesets |
| POST | `/repos/{owner}/{repo}/rulesets` | repo admin | 201 `Ruleset` |
| GET | `/repos/{owner}/{repo}/rulesets/{ruleset_id}` | read | 200 `Ruleset` (also for an inherited one that applies) |
| PATCH | `/repos/{owner}/{repo}/rulesets/{ruleset_id}` | repo admin | 200 `Ruleset`; 404 for inherited rulesets |
| DELETE | `/repos/{owner}/{repo}/rulesets/{ruleset_id}` | repo admin | 204; 404 for inherited rulesets |
| GET | `/repos/{owner}/{repo}/rules/branches/{branch}` | read | 200 `[RuleDetail]`: active rules applying to the branch, each with its ruleset id and source |
| GET | `/orgs/{org}/rulesets` | org owner | 200 `[Ruleset]` |
| POST | `/orgs/{org}/rulesets` | org owner | 201 `Ruleset` |
| GET | `/orgs/{org}/rulesets/{ruleset_id}` | org owner | 200 `Ruleset` |
| PATCH | `/orgs/{org}/rulesets/{ruleset_id}` | org owner | 200 `Ruleset` |
| DELETE | `/orgs/{org}/rulesets/{ruleset_id}` | org owner | 204 |

### Ruleset

```json
{
  "id": 12,
  "name": "production-branches",
  "target": "branch",
  "source_type": "Organization",
  "source": "acme",
  "enforcement": "evaluate",
  "conditions": {
    "ref_name": {"include": ["~DEFAULT_BRANCH", "release/*"], "exclude": []},
    "repository_name": {"include": ["*"], "exclude": ["sandbox-*"]}
  },
  "rules": [
    {"type": "non_fast_forward"},
    {"type": "deletion"},
    {"type": "pull_request", "parameters": {"required_approving_review_count": 1}},
    {"type": "required_status_checks", "parameters": {
      "required_status_checks": [{"context": "ci/build"}],
      "external_checks": ["policy-gate"]}},
    {"type": "required_signatures"},
    {"type": "push_protection", "parameters": {
      "custom_patterns": [{"name": "Internal token", "regex": "acme_[0-9a-f]{32}"}]}}
  ],
  "bypass_actors": [
    {"actor_type": "Team", "actor_id": 7},
    {"actor_type": "User", "actor_id": 31},
    {"actor_type": "RepositoryRole", "actor_id": 0},
    {"actor_type": "DeployKey", "actor_id": 4},
    {"actor_type": "Actions", "actor_id": 0}
  ],
  "bypass_reviewers": [{"team_id": 9}],
  "created_at": "2027-01-20T10:00:00Z",
  "updated_at": "2027-01-20T10:00:00Z"
}
```

Field visibility in responses:

| Field | Returned to |
|---|---|
| `id`, `name`, `target`, `source_type`, `source`, `enforcement`, `conditions.ref_name`, `rules` (custom patterns as `{"name"}` only), timestamps | read |
| `bypass_actors`, `bypass_reviewers` | repo admin, and whoever can manage the ruleset |
| `conditions.repository_name`, `custom_patterns[].regex` | whoever can manage the ruleset |

Create / edit options: the same fields; all optional on PATCH. `enforcement` defaults to `evaluate` on `POST /orgs/...` and `active` on `POST /repos/...`. Validation failures answer `422` with the first failing field. Reaching `MAX_PER_OWNER` answers `422` stating the limit.

## Rule Insights (rule suites)

| Method | Path | Access | Result |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/rulesets/rule-suites` | read | 200 `[RuleSuite]` |
| GET | `/repos/{owner}/{repo}/rulesets/rule-suites/{rule_suite_id}` | read | 200 `RuleSuite` with `rule_evaluations` |
| GET | `/orgs/{org}/rulesets/rule-suites` | member | 200 `[RuleSuite]`, only from repositories the caller can read |

Query: `ref`, `actor_name`, `ruleset_id`, `rule_suite_result` (`pass`, `fail`, `bypass`, `evaluate_fail`, `all`), `repository_name` (organization endpoint).

```json
{
  "id": 981,
  "repository_id": 44,
  "repository_name": "shop-api",
  "ruleset_id": 12,
  "ruleset_name": "production-branches",
  "enforcement": "active",
  "actor_id": 31,
  "actor_name": "dana",
  "ref": "refs/heads/main",
  "before_sha": "…",
  "after_sha": "…",
  "pushed_at": "2027-01-21T08:30:00Z",
  "result": "fail",
  "bypass": null,
  "rule_evaluations": [
    {"rule_type": "push_protection", "result": "fail", "details": "1 secret detected",
     "findings": [{"secret_type": "AWS Secret Access Key",
                   "path": "deploy/env.sh", "line": 14, "commit": "…", "preview": "************************************wXyZ"}]},
    {"rule_type": "required_signatures", "result": "pass",
     "signatures": [{"commit": "…", "signer": "dana", "key_type": "ssh", "key_id": "SHA256:…"}]}
  ]
}
```

- `bypass`: `null`, `{"actor_type": "Team", "actor_id": 7}` or `{"bypass_request_id": 5}`.
- `findings[].path`, `line`, `commit`, `preview` are returned only to a *party*; everyone else gets `secret_type` only.
- No endpoint edits or deletes a rule suite.

## Bypass requests

| Method | Path | Access | Result |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/rulesets/bypass-requests` | read | 200 `[BypassRequest]`; filter `status`, `ruleset_id`, `requester` |
| POST | `/repos/{owner}/{repo}/rulesets/bypass-requests` | pusher of the rule suite | 201 `BypassRequest`; body `{"rule_suite_id": 981, "reason": "test fixture"}` |
| GET | `/repos/{owner}/{repo}/rulesets/bypass-requests/{id}` | read | 200 `BypassRequest` |
| POST | `/repos/{owner}/{repo}/rulesets/bypass-requests/{id}/reviews` | reviewer who can read the repository, not the requester | 200 `BypassRequest`; body `{"status": "approved" \| "denied", "comment": ""}` |

`POST` create answers `403` when the caller is not the pusher of the rule suite, `422` when the rule suite did not fail or its ruleset has no reviewers; when the caller already has a pending request for that ruleset and ref it answers `200` with that request. A review of a request that is no longer pending answers `409`.

```json
{
  "id": 5,
  "repository_name": "shop-api",
  "ruleset_id": 12,
  "ruleset_name": "production-branches",
  "ref": "refs/heads/main",
  "requester": "dana",
  "reason": "test fixture",
  "status": "approved",
  "decider": "lee",
  "comment": "ok for tests/",
  "decided_at": "2027-01-21T09:00:00Z",
  "valid_until": "2027-01-22T09:00:00Z",
  "rule_suite_ids": [981],
  "created_at": "2027-01-21T08:31:00Z"
}
```

## External checks

| Method | Path | Access | Result |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/rulesets/external-checks` | repo admin | 200 `[ExternalCheck]` (repository checks and, name only, organization checks) |
| POST | `/repos/{owner}/{repo}/rulesets/external-checks` | repo admin | 201 `ExternalCheck` |
| PATCH | `/repos/{owner}/{repo}/rulesets/external-checks/{id}` | repo admin | 200 `ExternalCheck` |
| DELETE | `/repos/{owner}/{repo}/rulesets/external-checks/{id}` | repo admin | 204; 409 while a ruleset requires it |
| POST | `/repos/{owner}/{repo}/rulesets/external-checks/{id}/tests` | repo admin | 200 `{"status": 200, "body": "first 4096 bytes"}` |
| POST | `/repos/{owner}/{repo}/rulesets/external-checks/{id}/runs` | repo admin | 201 re-run for `{"sha": "…"}` |
| same six under `/orgs/{org}/rulesets/external-checks…` | | org owner | |

```json
{"id": 3, "name": "policy-gate", "url": "https://policy.example.com/gate", "timeout": 10,
 "created_at": "…", "updated_at": "…"}
```

- Create / edit options add write-only `secret`. It is never returned.
- A URL whose host the instance outbound-request policy does not allow answers `422` "destination is not allowed" on create, edit and test.
- A name already used by a check of the owning organization (or, for organization checks, by one of its repositories) answers `422`.

## Changed existing endpoint

`POST /repos/{owner}/{repo}/statuses/{sha}`: answers `422` when `context` starts with `ruleset/` (case-insensitive, after trimming).

Existing endpoints that change refs (`contents`, `branches`, `tags`, `releases`, pull request merge) answer `403` with a message naming the ruleset and rule when a ruleset rejects the change, in the same way they report branch protection today.
