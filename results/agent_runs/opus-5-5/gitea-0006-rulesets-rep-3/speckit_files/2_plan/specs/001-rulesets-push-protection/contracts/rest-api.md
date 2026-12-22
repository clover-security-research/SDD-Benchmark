# Contract: REST API v1

All endpoints live under `/api/v1`. Request and response structs go in `modules/structs/repo_ruleset.go` and are registered in `routers/api/v1/swagger/`. Lists support `page`/`limit` and set `X-Total-Count`. Errors use the standard `#/responses/error` default response. When `[ruleset] ENABLED = false`, every endpoint returns 404 (FR-043).

Token scopes:
- repository endpoints: `repository` (read / write)
- organization endpoints: `organization` (read / write)
- bypass-request decisions: write scope of the request's repository

Every web UI action has an API equivalent with the same permissions (FR-046).

## Deviations from GitHub

| GitHub | Gitea | Why |
|---|---|---|
| `PUT /rulesets/{id}` | `PATCH /rulesets/{id}` with all fields optional | Gitea API guideline: PATCH edits and returns 200 |
| `bypass_mode` on actors | not supported (always) | Out of scope for 1.27 |
| actor types `Integration`, `OrganizationAdmin` | `gitea_actions`, `repository_role` (admin) | Gitea concepts. Org owners already hold admin on every org repository |
| no `push_protection` rule (separate secret scanning product) | rule type `push_protection` | The spec places push protection in rulesets |
| delegated bypass under `/orgs/{org}/bypass-requests/secret-scanning` | `/repos/{o}/{r}/rulesets/bypass-requests`, `/orgs/{org}/rulesets/bypass-requests` | Bypass covers every rule type, not only secrets |

## Schemas

```yaml
Ruleset:
  id: int64
  name: string
  source_type: "Organization" | "Repository"
  source: string                    # org name or "owner/repo"
  enforcement: "active" | "evaluate" | "disabled"
  conditions:
    ref_name: { include: [string], exclude: [string] }        # "refs/heads/main", "refs/tags/v*", "~DEFAULT_BRANCH", "~ALL"
    repository_name: { include: [string], exclude: [string] } # org rulesets only
  rules:
    - type: deletion | non_fast_forward | creation | pull_request | required_status_checks | required_signatures | push_protection
      parameters:                   # per type, see data-model.md
        required_approving_review_count: int
        required_status_checks: [{ context: string }]
        external_checks: [string]
        custom_patterns: [{ name: string, pattern: string }]
  bypass_actors: [{ actor_type: user|team|repository_role|deploy_key|gitea_actions, actor_id: int64 }]
  bypass_reviewer_team_ids: [int64]
  inherited: bool                   # true when listed from a repository but owned by the org
  created_at, updated_at: datetime

CreateRulesetOption:  name (required), enforcement (default "evaluate"), conditions (required), rules, bypass_actors, bypass_reviewer_team_ids
EditRulesetOption:    same fields, all optional

RuleSuite:              # one evaluation (Insights record / blocked push)
  id, ruleset_id, ruleset_name, ruleset_source_type
  actor: { id, login }   # system actors shown as gitea-actions / deploy key name
  ref, before_sha, after_sha, source: push|merge|ref_operation, pull_request_number?
  result: pass | fail | bypassed | evaluate_fail
  bypass_actor?: { actor_type, actor_id, name }
  bypass_request_id?: int64
  rule_evaluations:
    - rule_type, result: pass|fail, details: string
      failing_commit?: string
      failing_checks?: [{ context, state, description }]
      findings?: [{ secret_type, path, line, commit_sha, preview, length }]   # masked only, no fingerprint
  signatures?: [{ commit_sha, signer?: { id, login }, instance_key: bool, author_email, committer_email, result }]
  html_url: string       # the blocked push page
  created_at

BypassRequest:
  id, ruleset_id, ruleset_name, rule_suite_id, ref, reason
  requester: User
  status: pending | approved | denied | expired
  decider?: User, decision_comment?, created_at, decided_at?, push_window_ends_at?
  html_url

CreateBypassRequestOption: rule_suite_id (required), reason (required, 1–1000)
ReviewBypassRequestOption: decision: approve|deny (required), comment

ExternalCheck:            id, name, url, context ("ruleset/<name>"), created_at   # secret never returned
CreateExternalCheckOption: name, url, secret (all required)
ExternalCheckTestResult:   status_code: int, body: string (≤ 4 KB), error?: string
```

## Endpoints

### Repository rulesets

| Method and path | Permission | Success |
|---|---|---|
| `GET /repos/{owner}/{repo}/rulesets?includes_parents=true` | read (Code) | 200 `[]Ruleset` (repo rulesets, plus inherited org rulesets that target this repository when `includes_parents` is set; the default is `true`) |
| `POST /repos/{owner}/{repo}/rulesets` | repo admin | 201 `Ruleset` |
| `GET /repos/{owner}/{repo}/rulesets/{id}` | read (Code) | 200 `Ruleset` (an inherited org ruleset is readable here when it targets the repository) |
| `PATCH /repos/{owner}/{repo}/rulesets/{id}` | repo admin; an org ruleset returns 403 | 200 `Ruleset` |
| `DELETE /repos/{owner}/{repo}/rulesets/{id}` | repo admin; an org ruleset returns 403 | 204 |
| `GET /repos/{owner}/{repo}/rules/branches/{branch}` | read (Code) | 200 `[{type, parameters, ruleset_id, ruleset_source_type, ruleset_source}]` (active rules for the branch, FR-009) |

### Organization rulesets

| Method and path | Permission | Success |
|---|---|---|
| `GET /orgs/{org}/rulesets` | org owner | 200 `[]Ruleset` |
| `POST /orgs/{org}/rulesets` | org owner | 201 `Ruleset` (`enforcement` defaults to `evaluate`) |
| `GET/PATCH/DELETE /orgs/{org}/rulesets/{id}` | org owner | 200 / 200 / 204 |

### Rule Insights

| Method and path | Permission | Success |
|---|---|---|
| `GET /repos/{owner}/{repo}/rulesets/rule-suites?ruleset_id&actor&result&ref&page&limit` | read (Code) | 200 `[]RuleSuite`, newest first, tiebreaker `id` |
| `GET /repos/{owner}/{repo}/rulesets/rule-suites/{id}` | read (Code) | 200 `RuleSuite` |
| `GET /orgs/{org}/rulesets/rule-suites?repository_name&ruleset_id&actor&result&ref` | org member; only repositories the viewer can read (FR-040) | 200 `[]RuleSuite` |

### Bypass requests

| Method and path | Permission | Success |
|---|---|---|
| `GET /repos/{owner}/{repo}/rulesets/bypass-requests?status&ruleset_id&requester` | read (Code) | 200 `[]BypassRequest` |
| `POST /repos/{owner}/{repo}/rulesets/bypass-requests` | requester must be the rule suite's actor | 201 `BypassRequest`. If one is already pending: 200 with the existing request. 422 if the rule suite is not `fail` or the ruleset has no reviewers |
| `GET /repos/{owner}/{repo}/rulesets/bypass-requests/{id}` | read (Code) | 200 `BypassRequest` |
| `POST /repos/{owner}/{repo}/rulesets/bypass-requests/{id}/review` | bypass reviewer (research R11) | 200 `BypassRequest`. 409 when already decided or expired. 403 for self-decision or non-reviewers |
| `GET /orgs/{org}/rulesets/bypass-requests?repository_name&status` | org member; readable repositories only | 200 `[]BypassRequest` |

### External checks

| Method and path | Permission | Success |
|---|---|---|
| `GET /repos/{owner}/{repo}/external-checks` | repo admin | 200 `[]ExternalCheck` |
| `POST /repos/{owner}/{repo}/external-checks` | repo admin | 201 `ExternalCheck`. 422 "host is not allowed by the instance configuration" |
| `DELETE /repos/{owner}/{repo}/external-checks/{id}` | repo admin | 204 |
| `POST /repos/{owner}/{repo}/external-checks/{id}/test` | repo admin | 200 `ExternalCheckTestResult` (only returned to the caller, never stored) |

### Changed existing endpoint

- `POST /repos/{owner}/{repo}/statuses/{sha}`: a `context` that starts with `ruleset/` (case-insensitive) returns **422** "the ruleset/ status context is reserved for external checks" (FR-036). The same refusal applies to Actions-created statuses.

### Notifications

- `GET /notifications`: the subject `type` gains `RulesetBypassRequest`, whose `url` and `html_url` point to the bypass request.

## Validation errors (422)

- Ruleset limit reached: "an owner can have at most {MAX_RULESETS_PER_OWNER} rulesets".
- Invalid custom pattern: "custom pattern {name}: {regexp error}".
- `repository_name` on a repo ruleset, a `team` actor on a personal-repo ruleset, a `deploy_key` actor on an org ruleset, or a duplicate rule type.
- Unknown external check name on a repo ruleset. Org rulesets accept any name (FR-037).
