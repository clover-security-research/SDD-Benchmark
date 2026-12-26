# Contract: REST API

Base path `/api/v1`. Structs go to `modules/structs/` and are registered under `routers/api/v1/swagger/`. Lists take `page` and `limit` and set `X-Total-Count`. Errors use the default error response. While `[ruleset] ENABLED` is false, all endpoints return 404.

Names follow GitHub's rulesets API where it has an equivalent, including `PUT` for updates with all fields optional. GitHub's `rule-suites` groups results per push. Insights here is per ruleset, so it is called `evaluations`.

## Rulesets

| Method | Path | Who | Result |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/rulesets` | Readers | Applicable rulesets. `includes_parents` (default true) adds inherited ones |
| POST | `/repos/{owner}/{repo}/rulesets` | Repository admins | 201 |
| GET | `/repos/{owner}/{repo}/rulesets/{id}` | Readers | 200, also for inherited |
| PUT, DELETE | `/repos/{owner}/{repo}/rulesets/{id}` | Repository admins | 200, 204. 403 for an inherited ruleset |
| GET, POST | `/orgs/{org}/rulesets` | Owners | 200, 201 |
| GET, PUT, DELETE | `/orgs/{org}/rulesets/{id}` | Owners | 200, 200, 204 |
| GET | `/orgs/{org}/rulesets/{id}/evaluate-repositories` | Owners | Repositories set to Evaluate |
| PUT, DELETE | `/orgs/{org}/rulesets/{id}/evaluate-repositories/{repo}` | Owners | 204 |

```json
{
  "id": 12,
  "name": "Protect releases",
  "source_type": "Organization",
  "source": "acme",
  "target": "branch",
  "enforcement": "active",
  "effective_enforcement": "evaluate",
  "evaluate_set_by_owner": true,
  "conditions": {
    "repository_name": {"include": ["*"], "exclude": ["sandbox-*"]},
    "ref_name": {"include": ["~DEFAULT_BRANCH", "release/**"], "exclude": []}
  },
  "rules": [
    {"type": "non_fast_forward"},
    {"type": "pull_request", "parameters": {"required_approving_review_count": 2}},
    {"type": "required_status_checks", "parameters": {"contexts": ["ci / build (pull_request)"], "external_check_ids": [3]}},
    {"type": "required_signatures", "parameters": {"require_signer_is_author": false}},
    {"type": "push_protection", "parameters": {"custom_patterns": [{"name": "Acme token", "pattern": "acme_[a-z0-9]{32}"}]}}
  ],
  "bypass_actors": [{"actor_type": "gitea_actions"}, {"actor_type": "team", "actor_id": 7}],
  "bypass_reviewer_team_ids": [9]
}
```

`effective_enforcement` and `evaluate_set_by_owner` appear only in repository responses. Viewers who are neither repository admin nor organization owner do not get `repository_name`, `bypass_actors`, `bypass_reviewer_team_ids` or `pattern`. The fields are absent, not empty. Validation errors and exceeding the limit return 422.

## Insights

| Method | Path | Who |
|---|---|---|
| GET | `/repos/{owner}/{repo}/rulesets/evaluations` | Readers |
| GET | `/repos/{owner}/{repo}/rulesets/evaluations/{id}` | Readers |
| GET | `/repos/{owner}/{repo}/rulesets/evaluations/{id}/commits` | Readers. Signers |
| GET | `/orgs/{org}/rulesets/evaluations` | Members, limited to repositories they can read |

Filters: `ruleset_id`, `actor`, `outcome` (`pass`, `fail`, `bypassed`, `evaluate-fail`), `ref`.

```json
{
  "id": 981, "created_at": "2026-12-26T10:00:00Z",
  "repository": "acme/shop", "actor": {"login": "sam"}, "operation": "update",
  "ref": "refs/heads/main", "old_commit": "…", "new_commit": "…",
  "ruleset": {"id": 12, "name": "Protect releases"},
  "outcome": "fail",
  "bypass": null,
  "rules": [{
    "type": "push_protection", "passed": false,
    "findings": [{"secret_type": "aws_access_key_id", "file": "deploy/env.sh", "line": 4, "commit": "…", "preview": "AKIA********"}],
    "not_scanned": ["assets/dump.bin"]
  }]
}
```

`bypass` is `{"type": "actor", "actor_type": "team", "name": "release"}` or `{"type": "request", "request_ids": [31]}`. `name` is absent if the viewer may not see the team. The finding identifier is never returned.

## Blocked pushes and bypass requests

| Method | Path | Who | Result |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/rulesets/blocked-pushes/{push_id}` | See FR-025 | Blocked evaluations. 404 for everyone else. Reviewers see only their rulesets |
| POST | `/repos/{owner}/{repo}/rulesets/blocked-pushes/{push_id}/bypass-requests` | The blocked user | 201 with one request per ruleset and ref, 200 if they already existed |
| GET | `/repos/{owner}/{repo}/rulesets/bypass-requests` | Readers | Filters `status`, `requester`, `ruleset_id` |
| GET | `/orgs/{org}/rulesets/bypass-requests` | Members, limited as above | |
| GET | `/repos/{owner}/{repo}/rulesets/bypass-requests/{id}` | Readers | |
| POST | `/repos/{owner}/{repo}/rulesets/bypass-requests/{id}/approve`, `/deny` | Current reviewers except the requester | 200. 403 for the requester or a non-reviewer, 409 if already decided or expired |

Submit body: `{"reason": "test fixture", "ruleset_ids": [12]}`. `reason` is required. Without `ruleset_ids`, all blocking rulesets with reviewers are included. Decide body: `{"comment": "…"}`, optional.

## External checks

| Method | Path | Who |
|---|---|---|
| GET, POST | `/repos/{owner}/{repo}/external-checks`, `/orgs/{org}/external-checks` | Repository admins, owners |
| GET, PATCH, DELETE | `…/external-checks/{id}` | Same. DELETE returns 409 while a ruleset requires the check |
| POST | `…/external-checks/{id}/test` | Same. 10 per user and minute, then 429 |
| GET | `/repos/{owner}/{repo}/external-check-runs?sha=` | Readers |
| POST | `/repos/{owner}/{repo}/external-check-runs/{id}/rerun` | Users with write access. 202 |

- Create body: `name`, `url`, `secret`, all required. Responses contain `id`, `name`, `url`, `has_secret`.
- Test response: `{"response_status": 200, "body": "first 4 KB", "error": ""}`.
- Runs contain `name`, `state`, `description`, `target_url`, `failure_reason`, `response_status`. `response_excerpt` is present only for those who can manage the check. The check URL is never included.

## Changed endpoints

- `POST /repos/{owner}/{repo}/statuses/{sha}` returns 422 for a context starting with `ruleset/`.
- Branch deletion, branch rename, tag and release endpoints return 403 with the rejection text when a ruleset blocks them.
- Repository edit and branch rename return 403 when an organization ruleset would lose coverage.
- Token scopes: `repository` for repository paths, `organization` for organization paths.
