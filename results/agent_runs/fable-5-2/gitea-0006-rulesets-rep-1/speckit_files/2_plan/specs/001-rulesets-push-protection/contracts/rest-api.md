# Contract: REST API (`/api/v1`)

All endpoints follow `docs/guidelines-backend.md`: list endpoints take `page` and `limit` and set `X-Total-Count`; request and response structs live in `modules/structs` and are registered under `routers/api/v1/swagger`. Every endpoint answers 404 when `[rulesets] ENABLED` is false. Token scope is `repository` for `/repos` paths, `organization` for `/orgs` paths and `user` for `/user` paths.

"Manager" below means a repository admin for repository objects and an organization owner for organization objects.

## Rulesets

| Method | Path | Who | Result |
|--------|------|-----|--------|
| GET | `/repos/{owner}/{repo}/rulesets` | code read access | 200, rulesets that apply to the repository, inherited ones included |
| POST | `/repos/{owner}/{repo}/rulesets` | repository admin | 201 `Ruleset` |
| GET | `/repos/{owner}/{repo}/rulesets/{id}` | code read access | 200 `Ruleset`; inherited rulesets are readable here too |
| PATCH | `/repos/{owner}/{repo}/rulesets/{id}` | repository admin | 200 `Ruleset`; 404 for an inherited ruleset |
| DELETE | `/repos/{owner}/{repo}/rulesets/{id}` | repository admin | 204; 404 for an inherited ruleset |
| GET | `/repos/{owner}/{repo}/rules/branches/{branch}` | code read access | 200, active rules for the branch with their ruleset |
| GET | `/orgs/{org}/rulesets` | organization owner | 200 |
| POST | `/orgs/{org}/rulesets` | organization owner | 201 `Ruleset` |
| GET, PATCH, DELETE | `/orgs/{org}/rulesets/{id}` | organization owner | 200, 200, 204 |

`Ruleset`:

```json
{
  "id": 12,
  "name": "production-branches",
  "source_type": "Organization",
  "source": "acme",
  "target": "branch",
  "enforcement": "active",
  "conditions": {
    "ref_name": {"include": ["~DEFAULT_BRANCH", "release/*"], "exclude": []},
    "repository_name": {"include": ["~ALL"], "exclude": ["sandbox-*"]}
  },
  "rules": [
    {"type": "pull_request", "parameters": {"required_approving_review_count": 1}},
    {"type": "non_fast_forward"},
    {"type": "deletion"},
    {"type": "required_status_checks", "parameters": {
      "required_status_checks": [{"context": "ci/build"}],
      "required_external_checks": [{"id": 3, "name": "policy-gate"}]}},
    {"type": "push_protection", "parameters": {"custom_patterns": [{"name": "internal-token", "pattern": "acme_[A-Za-z0-9]{32}"}]}}
  ],
  "bypass_actors": [
    {"actor_type": "Team", "actor_id": 7},
    {"actor_type": "DeployKey", "actor_id": 41},
    {"actor_type": "GiteaActions"}
  ],
  "bypass_reviewers": [{"team_id": 9}],
  "created_at": "2026-12-24T10:00:00Z",
  "updated_at": "2026-12-24T10:00:00Z"
}
```

- `enforcement`: `active`, `evaluate`, `disabled`. Omitted on create: `evaluate` for organization rulesets.
- `actor_type`: `User`, `Team`, `RepositoryRole`, `DeployKey`, `GiteaActions`.
- Rule `type`: `creation`, `deletion`, `non_fast_forward`, `pull_request`, `required_status_checks`, `required_signatures`, `push_protection`.
- **Redaction (FR-035)**: for a caller who is not a manager of the ruleset and not an admin of the repository, `bypass_actors`, `bypass_reviewers`, `conditions.repository_name` and `custom_patterns` are omitted and external checks carry `name` only.
- Validation failures answer 422 with the field at fault; the ruleset limit answers 422.

## Rule Insights

| Method | Path | Who | Result |
|--------|------|-----|--------|
| GET | `/repos/{owner}/{repo}/rulesets/rule-suites` | code read access | 200 `[]RuleSuite` |
| GET | `/repos/{owner}/{repo}/rulesets/rule-suites/{id}` | code read access | 200 `RuleSuite` with `rule_evaluations` |
| GET | `/orgs/{org}/rulesets/rule-suites` | organization member | 200, only repositories the caller can read |
| GET | `/orgs/{org}/rulesets/rule-suites/{id}` | organization member | 200; 404 if the caller cannot read the repository |

Query parameters of the lists: `ruleset_id`, `actor_name`, `rule_suite_result` (`pass`, `fail`, `bypass`, `evaluate-fail`, `all`), `ref`, `page`, `limit`.

`RuleSuite`:

```json
{
  "id": 981,
  "repository_id": 5,
  "repository_name": "acme/api",
  "actor_id": 3,
  "actor_name": "dev1",
  "ref": "refs/heads/main",
  "before_sha": "…",
  "after_sha": "…",
  "pushed_at": "2026-12-24T10:00:00Z",
  "ruleset": {"id": 12, "name": "production-branches", "source_type": "Organization"},
  "enforcement": "active",
  "result": "fail",
  "bypass": null,
  "rule_evaluations": [
    {"rule_type": "push_protection", "result": "fail", "details": "1 secret found", "findings": [
      {"secret_type": "aws_access_key_id", "path": "deploy/env.sh", "line": 4, "commit": "…", "preview": "AKIA************MPLE"}]},
    {"rule_type": "required_signatures", "result": "pass", "signers": [{"commit": "…", "user": "dev1"}]}
  ]
}
```

- `bypass` is `{"actor_type", "actor_id"}` or `{"request_id"}` when `result` is `bypass`.
- **Redaction (FR-017)**: `findings` is present only for the actor of the change, repository admins, organization owners and reviewers of the ruleset; others get `"findings_redacted": true`.
- There is no endpoint that modifies or deletes a rule suite.

## Bypass requests

| Method | Path | Who | Result |
|--------|------|-----|--------|
| GET | `/repos/{owner}/{repo}/bypass_requests` | code read access | 200 `[]BypassRequest`, without findings |
| POST | `/repos/{owner}/{repo}/bypass_requests` | actor of the referenced rule suite | 201 `BypassRequest`; 200 when an existing pending request was updated |
| GET | `/orgs/{org}/bypass_requests` | organization member | 200, only repositories the caller can read |
| GET | `/user/bypass_requests` | signed in | 200, requests the caller made (`role=requester`) or may decide (`role=reviewer`) |
| GET | `/user/bypass_requests/{id}` | requester, repository admin, organization owner, reviewer of the ruleset | 200 `BypassRequest` with findings |
| POST | `/user/bypass_requests/{id}/decision` | reviewer of the ruleset other than the requester | 200 `BypassRequest` |

Create body: `{"rule_suite_id": 981, "reason": "test fixture, not a live key"}`. Answers 422 when the ruleset has no reviewer teams, the rule suite did not fail, or it belongs to another user.

Decision body: `{"decision": "approved" | "denied", "comment": "…", "rule_suite_id": 981}`. Answers 403 for the requester, 409 when the request is no longer pending or now refers to another rule suite.

`BypassRequest`:

```json
{
  "id": 17,
  "repository_name": "acme/api",
  "ruleset": {"id": 12, "name": "production-branches"},
  "rule_suite_id": 981,
  "ref": "refs/heads/main",
  "rule_type": "push_protection",
  "requester": "dev1",
  "reason": "test fixture, not a live key",
  "status": "approved",
  "decided_by": "sec-lead",
  "decision_comment": "ok",
  "decided_at": "2026-12-24T11:00:00Z",
  "valid_until": "2026-12-25T11:00:00Z",
  "created_at": "2026-12-24T10:05:00Z",
  "findings": [{"secret_type": "aws_access_key_id", "path": "tests/fixtures/key.txt", "line": 1, "commit": "…", "preview": "AKIA************MPLE"}]
}
```

`status`: `pending`, `approved`, `denied`, `expired`.

## External checks

| Method | Path | Who | Result |
|--------|------|-----|--------|
| GET | `/repos/{owner}/{repo}/external_checks` | repository admin | 200 `[]ExternalCheck` |
| POST | `/repos/{owner}/{repo}/external_checks` | repository admin | 201 `ExternalCheck` |
| DELETE | `/repos/{owner}/{repo}/external_checks/{id}` | repository admin | 204 |
| POST | `/repos/{owner}/{repo}/external_checks/{id}/tests` | repository admin | 200 `ExternalCheckTestResult` |
| GET, POST | `/orgs/{org}/external_checks` | organization owner | 200, 201 |
| DELETE | `/orgs/{org}/external_checks/{id}` | organization owner | 204 |
| POST | `/orgs/{org}/external_checks/{id}/tests` | organization owner | 200 |

Create body: `{"name": "policy-gate", "url": "https://policy.example.com/check", "secret": "…", "timeout": 10}`.

`ExternalCheck`: `{"id", "name", "url", "timeout", "created_at"}`. The secret is never returned (FR-030).

`ExternalCheckTestResult`: `{"delivered": true, "status": 200, "body": "first 4 KB as text", "state": "success"}`. When the destination is refused by the outbound request policy: 422 with message `destination not allowed`, and no request is sent (FR-027).

## Changes to existing endpoints

- `POST /repos/{owner}/{repo}/statuses/{sha}`: 422 when `context` starts with `ruleset/`.
- Branch delete and rename, tag create and delete, release create and delete, file changes, pull request merge: answer 403 with the ruleset message when a ruleset rejects the change, as they do for branch protection.
