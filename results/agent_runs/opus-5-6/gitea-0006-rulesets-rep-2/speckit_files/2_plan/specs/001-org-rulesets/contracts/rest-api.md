# Contract: REST API

Base path `/api/v1`. Every endpoint returns 404 when `[ruleset] ENABLED = false`. Lists accept `page` and `limit` and set `X-Total-Count`. Errors use the standard `error` response.

## Permissions

| Endpoint | Who |
|---|---|
| `/orgs/{org}/rulesets`, `/orgs/{org}/rulesets/{id}`, `/orgs/{org}/rulesets/checks…` | Organization owners |
| `GET /orgs/{org}/rulesets/insights` | Organization members; unreadable repositories are left out |
| `GET /repos/{owner}/{repo}/rulesets`, `GET …/rulesets/{id}` | Anyone who can read code; includes inherited rulesets |
| `POST`, `PATCH`, `DELETE` on repository rulesets | Repository admins; inherited rulesets return 403 |
| `GET …/rulesets/insights`, `GET …/rulesets/bypass-requests` | Anyone who can read code; fields redacted |
| `POST …/bypass-requests` | The user whose update was rejected |
| `POST …/bypass-requests/{id}/approve`, `/deny` | Eligible reviewers |
| `…/rulesets/checks…` on a repository | Repository admins |

Token scopes are `organization` and `repository`, as for neighboring endpoints. Tokens limited to public resources cannot use the write endpoints.

## Endpoints

| Method and path | Success | Notes |
|---|---|---|
| `GET /orgs/{org}/rulesets` | 200 `[]Ruleset` | |
| `POST /orgs/{org}/rulesets` | 201 `Ruleset` | `enforcement` defaults to `evaluate` |
| `GET /orgs/{org}/rulesets/{id}` | 200 `Ruleset` | |
| `PATCH /orgs/{org}/rulesets/{id}` | 200 `Ruleset` | All fields optional; lists are replaced |
| `DELETE /orgs/{org}/rulesets/{id}` | 204 | |
| `GET /orgs/{org}/rulesets/insights` | 200 `[]Evaluation` | |
| Same six under `/repos/{owner}/{repo}/rulesets` | as above | `enforcement` defaults to `active` |
| `GET /repos/{owner}/{repo}/rulesets/bypass-requests` | 200 `[]BypassRequest` | Filter `status` |
| `POST /repos/{owner}/{repo}/rulesets/bypass-requests` | 201 `BypassRequest` | Body `{evaluation_id, reason}`; 200 with the existing request if identical and pending |
| `POST …/bypass-requests/{id}/approve` | 200 `BypassRequest` | Optional `{comment}`; 409 if already decided or expired |
| `POST …/bypass-requests/{id}/deny` | 200 `BypassRequest` | As above |
| `GET …/rulesets/checks` | 200 `[]Check` | Organization and repository |
| `POST …/rulesets/checks` | 201 `Check` | Body `{name, url, secret}` |
| `DELETE …/rulesets/checks/{id}` | 204 | 409 naming the rulesets that require it |
| `POST …/rulesets/checks/{id}/test` | 200 `CheckTestResult` | |

Fixed paths (`insights`, `checks`, `bypass-requests`) are registered before `{id}`.

**Insights filters**: `ruleset_id`, `actor`, `outcome`, `branch`.

**Validation errors** return 422 with a message naming the field: invalid pattern, ruleset limit, duplicate name, disallowed actor type, check from another owner, address refused by the outbound policy.

`POST /repos/{owner}/{repo}/statuses/{sha}` now returns 422 when `context` begins with `ruleset/`.

## Types

`Ruleset`:

```json
{
  "id": 12,
  "name": "protect-main",
  "source_type": "Organization",
  "source": "acme",
  "target": "branch",
  "enforcement": "active",
  "effective_enforcement": "evaluate",
  "conditions": {
    "repository_name": {"include": ["*"], "exclude": ["sandbox-*"]},
    "ref_name": {"include": ["~DEFAULT_BRANCH", "release/*"], "exclude": []}
  },
  "rules": [
    {"type": "deletion"},
    {"type": "non_fast_forward"},
    {"type": "creation"},
    {"type": "pull_request", "parameters": {"required_approving_review_count": 1}},
    {"type": "required_status_checks", "parameters": {"required_status_checks": [
      {"context": "ci/build"}, {"check_id": 3, "context": "ruleset/policy-gate"}]}},
    {"type": "required_signatures", "parameters": {"require_signer_identity": false}},
    {"type": "push_protection", "parameters": {"custom_patterns": [{"name": "acme-token", "regex": "acme_[a-z0-9]{32}"}]}}
  ],
  "bypass_actors": [
    {"actor_type": "Team", "actor_id": 7},
    {"actor_type": "GiteaActions"}
  ],
  "bypass_reviewer_team_ids": [9],
  "repository_exceptions": ["legacy-app"],
  "created_at": "2026-12-25T10:00:00Z",
  "updated_at": "2026-12-25T10:00:00Z"
}
```

- `actor_type`: `User`, `Team`, `RepositoryAdmin`, `DeployKey`, `GiteaActions`.
- `effective_enforcement` appears on repository endpoints and reflects an exception.
- `bypass_actors` and `conditions.repository_name` are omitted unless the viewer is a repository admin or organization owner.
- `repository_exceptions` is returned and accepted only on organization endpoints.

`Evaluation`:

```json
{
  "id": 501,
  "created_at": "2026-12-25T10:05:00Z",
  "repository": "acme/payments",
  "ruleset": {"id": 12, "name": "protect-main"},
  "actor": {"login": "dana"},
  "ref": "refs/heads/main",
  "before": "…",
  "after": "…",
  "outcome": "fail",
  "bypass": null,
  "rules": [{"type": "push_protection", "passed": false, "message": "1 secret found"}],
  "findings": [{"secret_type": "aws_secret_key", "path": "deploy/env.sh", "line": 4, "commit": "…", "preview": "••••wxyz"}],
  "not_scanned": [{"path": "logo.png", "commit": "…", "reason": "binary"}],
  "signatures": [{"commit": "…", "verified_identity": {"login": "dana", "key": "SHA256:…"},
                  "claimed_author": "Dana <d@example.org>", "claimed_committer": "Dana <d@example.org>"}]
}
```

- `findings`, `not_scanned` and commit-specific messages are omitted for viewers who may not see finding details.
- `bypass` is `{actor_type, name, request_id, workflow, run_id, triggered_by}`. Which entry matched is visible to all readers; the full bypass list is not.

`BypassRequest`: `id`, `repository`, `ruleset`, `ref`, `requester`, `reason`, `status`, `violations` (redacted like findings), `scope` (`reusable_24h`, `single_use` or `mixed`), `decided_by`, `decision_comment`, `created_at`, `decided_at`, `expires_at`, `evaluation_ids` of the updates that used it.

`Check`: `id`, `name`, `url`, `has_secret`, `created_at`. The secret is never returned.

`CheckTestResult`: `status_code`, `body` (first 4 KB), `error`.
