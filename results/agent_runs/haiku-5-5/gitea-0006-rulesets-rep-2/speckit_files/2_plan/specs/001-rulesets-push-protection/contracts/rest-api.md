# Contract: REST API (v1)

Endpoints for rulesets, bypass requests, external checks and Rule Insights. Shapes follow the API conventions in `docs/guidelines-backend.md`: GitHub-compatible naming where a GitHub equivalent exists, request and response bodies defined as structs in `modules/structs/ruleset.go` and registered in `routers/api/v1/swagger/options.go`, pagination with `page` and `limit`, and `X-Total-Count` on lists.

Paths use the `{owner}` and `{repo}` pattern of the existing API. Organization endpoints live under `/orgs/{org}`.

## Organization rulesets

Owners only (FR-037).

| Method | Path | Success | Notes |
|---|---|---|---|
| GET | `/orgs/{org}/rulesets` | 200 list | Filter by `enforcement`. Paginated |
| POST | `/orgs/{org}/rulesets` | 201 ruleset | Creates in `evaluate` mode unless `enforcement` is given (FR-008). 422 when the owner is at the limit (spec edge case) |
| GET | `/orgs/{org}/rulesets/{id}` | 200 ruleset | |
| PATCH | `/orgs/{org}/rulesets/{id}` | 200 ruleset | All fields optional (`docs/guidelines-backend.md`) |
| DELETE | `/orgs/{org}/rulesets/{id}` | 204 | Closes pending and approved bypass requests |

## Repository rulesets

Repository admins only for writes. Anyone with read access may read (FR-038).

| Method | Path | Success | Notes |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/rulesets` | 200 list | Includes inherited organization rulesets, marked `source: "organization"`. `?includes_parents=false` returns only the repository's own |
| POST | `/repos/{owner}/{repo}/rulesets` | 201 ruleset | |
| GET | `/repos/{owner}/{repo}/rulesets/{id}` | 200 ruleset | Organization rulesets are readable here, not writable |
| PATCH | `/repos/{owner}/{repo}/rulesets/{id}` | 200 ruleset | Repository rulesets only |
| DELETE | `/repos/{owner}/{repo}/rulesets/{id}` | 204 | Repository rulesets only |
| PUT | `/orgs/{org}/rulesets/{id}/overrides/{repo}` | 204 | Owners only. Evaluate override for one repository (FR-005) |
| DELETE | `/orgs/{org}/rulesets/{id}/overrides/{repo}` | 204 | Owners only |

Ruleset object (fields):

```json
{
  "id": 7,
  "name": "release-branches",
  "enforcement": "active | evaluate | disabled",
  "source": "organization | repository",
  "targets": {
    "repositories": {"include": ["*"], "exclude": ["sandbox-*"]},
    "refs": {"include": ["default", "release/*"], "exclude": []}
  },
  "rules": [
    {"type": "block_force_pushes"},
    {"type": "require_pull_request", "required_approvals": 1},
    {"type": "require_status_checks", "contexts": ["ci/build", "ruleset/policy-gate"]},
    {"type": "require_verified_signatures"},
    {"type": "push_protection", "builtin_secret_patterns": true, "custom_patterns": [{"name": "Internal token", "regex": "int_[A-Za-z0-9]{32}"}]}
  ],
  "bypass": [
    {"type": "user", "id": 3},
    {"type": "team", "id": 12},
    {"type": "repo_admin"},
    {"type": "deploy_key", "id": 5},
    {"type": "gitea_actions"}
  ],
  "bypass_reviewer_team_id": 12,
  "repository_override": {"set_by": "owner-username", "enforcement": "evaluate"},
  "creator": "username",
  "updated_at": "2026-12-24T10:00:00Z"
}
```

- `repositories` appears only for organization rulesets. `repository_override` appears only in a repository's view of an inherited ruleset (FR-005).
- `bypass` entries of type `team` are rejected on repository rulesets (FR-017).
- Rule types are the FR-010 to FR-014 set. External checks are required through `require_status_checks` by their `ruleset/<name>` context (FR-012, FR-025).

## Bypass requests

| Method | Path | Success | Who |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/rulesets/bypass-requests` | 200 list | Read access. Filter by `status`, `ruleset`, `branch` |
| POST | `/repos/{owner}/{repo}/rulesets/bypass-requests` | 201 request | The rejected pusher only (FR-040). Body: `ruleset_id`, `branch`, `reason` |
| GET | `/repos/{owner}/{repo}/rulesets/bypass-requests/{id}` | 200 request | Read access |
| POST | `/repos/{owner}/{repo}/rulesets/bypass-requests/{id}/approve` | 200 request | Reviewer team members, not the requester (FR-021) |
| POST | `/repos/{owner}/{repo}/rulesets/bypass-requests/{id}/deny` | 200 request | Same as approve |

A decided request returns 409 to a second decision. Request object: `id`, `ruleset`, `branch`, `requester`, `reason`, `status`, `rule_type`, `finding` (masked), `decider`, `decided_at`, `expires_at`.

## External checks

Repository admins only (FR-024). The shared secret is write-only.

| Method | Path | Success | Notes |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/rulesets/external-checks` | 200 list | No secret |
| POST | `/repos/{owner}/{repo}/rulesets/external-checks` | 201 check | Body: `name`, `url`, `secret` |
| DELETE | `/repos/{owner}/{repo}/rulesets/external-checks/{name}` | 204 | |
| POST | `/repos/{owner}/{repo}/rulesets/external-checks/{name}/test` | 200 result | Returns `status` and the first 4 KB of `body` (FR-026) |

## Rule Insights

| Method | Path | Success | Notes |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/rulesets/evaluations` | 200 list | Filters: `ruleset`, `actor`, `outcome`, `branch`, `since`, `until`. Read access. Findings are masked |
| GET | `/orgs/{org}/rulesets/evaluations` | 200 list | Organization members only (FR-039). Same filters, plus `repo` |

Evaluation object: `id`, `created_at`, `actor`, `ref`, `old_commit`, `new_commit`, `ruleset`, `outcome` (`pass`, `fail`, `bypassed`, `evaluate-fail`), `bypass_request`, `rules` (per-rule details).

## Errors

- 403 for a caller without the permission named in the table. The response body uses the existing API error shape.
- 404 for a repository or organization the caller cannot read, so private rulesets are not revealed (existing Gitea behavior).
- 422 for validation errors (invalid regex, unknown rule type, limit reached) with a message naming the field.
- Feature disabled by the operator (`[ruleset] ENABLED = false`): 404 on all endpoints in this document.

## Audit

With audit logging enabled, these calls record: ruleset created, updated and deleted; bypass request approved or denied; external check added or removed (FR-041).
