# Contract: REST API v1

Same permissions as the web interface. Errors use the standard `error` response. Lists take `page`/`limit` and set `X-Total-Count`. If `[ruleset] ENABLED = false`, all routes return 404. Token scopes: `organization` for `/orgs`, `repository` for `/repos`.

## Rulesets

| Method and path | Access | Success |
|---|---|---|
| `GET /orgs/{org}/rulesets` | org member | 200 |
| `POST /orgs/{org}/rulesets` | org owner | 201 |
| `GET /orgs/{org}/rulesets/{id}` | org member | 200 |
| `PUT /orgs/{org}/rulesets/{id}` | org owner | 200 |
| `DELETE /orgs/{org}/rulesets/{id}` | org owner | 204 |
| `GET /repos/{owner}/{repo}/rulesets` (`includes_parents`, default true) | code reader | 200 |
| `POST /repos/{owner}/{repo}/rulesets` | repo admin | 201 |
| `GET /repos/{owner}/{repo}/rulesets/{id}` | code reader | 200 |
| `PUT`, `DELETE /repos/{owner}/{repo}/rulesets/{id}` | repo admin; inherited rulesets: 403 | 200 / 204 |

An `{id}` belonging to another owner or repository is 404. `PUT` changes only the fields present; a present list or object replaces the old one.

```json
{
  "id": 7,
  "name": "Protect production",
  "target": "branch",
  "source_type": "Organization",
  "source": "acme",
  "enforcement": "evaluate",
  "conditions": {
    "ref_name": {"include": ["~DEFAULT_BRANCH", "release/**"], "exclude": []},
    "repository_name": {"include": ["*"], "exclude": ["sandbox-*"]}
  },
  "rules": [
    {"type": "creation"},
    {"type": "deletion"},
    {"type": "non_fast_forward"},
    {"type": "pull_request", "parameters": {"required_approving_review_count": 1, "dismiss_stale_reviews_on_push": true}},
    {"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": "ci / test (push)"}], "external_checks": ["policy-gate"]}},
    {"type": "required_signatures", "parameters": {"signer_must_match_author": false}},
    {"type": "push_protection", "parameters": {"custom_patterns": [{"name": "Acme token", "regex": "acme_[a-z0-9]{32}"}]}}
  ],
  "bypass_actors": [
    {"actor_type": "Team", "actor_id": 12},
    {"actor_type": "ActionsWorkflow", "workflows": ["release.yml"]}
  ],
  "bypass_reviewer_teams": [{"id": 14, "name": "security"}],
  "created_at": "2026-12-24T10:00:00Z",
  "updated_at": "2026-12-24T10:00:00Z"
}
```

- `actor_type`: `User`, `Team`, `RepositoryAdmin`, `DeployKey` (keys and tokens, `actor_id` required), `ActionsWorkflow`.
- `enforcement` is optional when creating an organization ruleset (default `evaluate`) and required for repository rulesets.
- Organization rulesets shown to viewers who are neither organization members nor repository admins omit `repository_name` and `bypass_actors`.
- Unknown rule types, actor types or parameters: 422. Limit reached: 422.

## Rule Insights

| Method and path | Access |
|---|---|
| `GET /repos/{owner}/{repo}/rulesets/rule-suites` | code reader |
| `GET /repos/{owner}/{repo}/rulesets/rule-suites/{id}` | code reader |
| `GET /orgs/{org}/rulesets/rule-suites` | org member; only repositories they can read |

Filters: `ruleset_id`, `actor_name`, `ref`, `rule_suite_result` (`pass`, `fail`, `bypass`, `evaluate-fail`, `all`). Newest first.

```json
{
  "id": 981,
  "push_id": "0d9c…",
  "ruleset": {"id": 7, "name": "Protect production", "enforcement": "active", "deleted": false},
  "actor_id": 5, "actor_name": "dana",
  "repository_id": 3, "repository_name": "api",
  "ref": "refs/heads/main", "before_sha": "…", "after_sha": "…",
  "pushed_at": "2026-12-24T10:00:00Z",
  "result": "fail",
  "applied": false,
  "incomplete": false,
  "bypass": null,
  "rule_evaluations": [
    {"rule_type": "push_protection", "result": "fail", "message": "1 credential found",
     "findings": [{"type": "aws_secret_access_key", "file": "deploy/env.sh", "line": 3, "commit": "…", "preview": "wJal"}]},
    {"rule_type": "required_signatures", "result": "pass",
     "signatures": [{"commit": "…", "signer": "dana", "key": "SHA256:…", "instance_signed": false,
                     "author": "Dana <dana@laptop.local>", "committer": "Dana <dana@laptop.local>"}]}
  ],
  "html_url": "…"
}
```

`findings` and unscanned files are omitted for viewers outside the FR-021 audience. Fingerprints are never returned.

## Bypass requests

| Method and path | Access | Success |
|---|---|---|
| `GET /repos/{owner}/{repo}/rulesets/bypass-requests` (`status`) | code reader | 200 |
| `GET /orgs/{org}/rulesets/bypass-requests` (`status`) | org member; readable repositories | 200 |
| `POST /repos/{owner}/{repo}/rulesets/bypass-requests` | the rejected user | 201 |
| `GET …/bypass-requests/{id}` | code reader | 200 |
| `POST …/bypass-requests/{id}/approve`, `…/deny` | reviewer, not the requester | 200 |

Create: `{"rule_suite_id": 981, "reason": "test fixture"}`. Decide: `{"comment": "…"}` (optional).

- 403: not the pusher, not a reviewer, or deciding one's own request.
- 409: a pending request exists, or the request is already decided or expired. The body's message names the existing decision.
- 422: missing reason, credential in the reason or comment, or no reviewers.

## External checks

| Method and path (`{scope}` = `/orgs/{org}` or `/repos/{owner}/{repo}`) | Access | Success |
|---|---|---|
| `GET`, `POST {scope}/ruleset-checks` | org owner / repo admin | 200 / 201 |
| `GET`, `PUT`, `DELETE {scope}/ruleset-checks/{id}` | same | 200 / 200 / 204 |
| `POST {scope}/ruleset-checks/{id}/test` | same; 429 when rate limited | 200 |
| `POST /repos/{owner}/{repo}/ruleset-check-runs/{id}/rerun` | code writer | 202 |

Body: `name`, `url`, `secret`, `timeout_seconds`. Responses never contain the secret, only `"has_secret": true`. Test returns `{"status": 200, "body": "<first 4 KB>"}` or a 422 naming the outbound policy.

## Changes to existing endpoints

- `POST /repos/{owner}/{repo}/statuses/{sha}`: 422 for contexts starting with `ruleset/`.
- `PATCH /repos/{owner}/{repo}` (`name`, `default_branch`), `POST …/transfer`, branch rename: 403 if an organization owner is required.
- Branch, tag, release, contents and merge endpoints: 403 or their existing push-rejected status, with the message from [git-and-web.md](git-and-web.md).
