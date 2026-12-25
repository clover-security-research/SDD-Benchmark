# Contract: REST API

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md)

Routes live under the existing `/api/v1` tree. Every web action has an equivalent route with the same
permissions (FR-038). Routes are documented in Swagger (`make generate-swagger` after changes).

Authentication and scopes follow the existing repository and organization routes. Anonymous reads are allowed
only where the repository is public (FR-008, FR-034).

## Repository rulesets

| Method | Path | Who | Notes |
| --- | --- | --- | --- |
| GET | `/repos/{owner}/{repo}/rulesets` | read access | Lists repository rulesets and inherited organization rulesets, marked `inherited: true` |
| POST | `/repos/{owner}/{repo}/rulesets` | repo admin | Creates a repository ruleset; org rulesets refused |
| GET | `/repos/{owner}/{repo}/rulesets/{id}` | read access | |
| PATCH | `/repos/{owner}/{repo}/rulesets/{id}` | repo admin | Refused for inherited rulesets (FR-007) |
| DELETE | `/repos/{owner}/{repo}/rulesets/{id}` | repo admin | Refused for inherited rulesets |

## Organization rulesets

| Method | Path | Who | Notes |
| --- | --- | --- | --- |
| GET | `/orgs/{org}/rulesets` | org member | |
| POST | `/orgs/{org}/rulesets` | org owner | Default mode `evaluate` (FR-006). Refused at the per-owner limit (FR-041) |
| GET, PATCH, DELETE | `/orgs/{org}/rulesets/{id}` | read: org member; write: org owner | |

## Request body (ruleset create and update)

```json
{
  "name": "protect-default",
  "mode": "evaluate",
  "targets": [
    {"kind": "repository", "pattern": "*", "exclude": false},
    {"kind": "repository", "pattern": "sandbox-*", "exclude": true},
    {"kind": "ref", "pattern": "default-branch", "exclude": false},
    {"kind": "ref", "pattern": "release/*", "exclude": false}
  ],
  "rules": [
    {"type": "require_pull_request", "params": {"approvals": 1}},
    {"type": "push_protection", "params": {"custom_patterns": []}}
  ],
  "bypass_actors": [
    {"type": "gitea_actions"},
    {"type": "repo_admin"}
  ],
  "reviewer_team_id": 12
}
```

Response: the stored ruleset with IDs. `mode` is one of `active`, `evaluate`, `disabled`.

## Evaluations and Insights

| Method | Path | Who | Notes |
| --- | --- | --- | --- |
| GET | `/repos/{owner}/{repo}/rules/insights` | read access (incl. anonymous on public repos) | Query: `ruleset`, `actor`, `outcome`, `branch`, `page`, `limit` |
| GET | `/orgs/{org}/rules/insights` | org member | Same filters across the org's repositories; adds `repo` field |
| GET | `/repos/{owner}/{repo}/rules/insights/{id}` | read access | Findings show masked values only |

Entries older than the retention period are not returned (FR-035).

## Bypass requests

| Method | Path | Who | Notes |
| --- | --- | --- | --- |
| POST | `/repos/{owner}/{repo}/rules/bypass_requests` | the pusher of the blocked push only | Body: `{"evaluation_id": 123, "reason": "..."}`. Anonymous refused |
| GET | `/repos/{owner}/{repo}/rules/bypass_requests` | read access | Status and decision shown (FR-034) |
| POST | `/repos/{owner}/{repo}/rules/bypass_requests/{id}/approve` | reviewer team member, not the requester | Sets `approved_until` to now + 24 h |
| POST | `/repos/{owner}/{repo}/rules/bypass_requests/{id}/deny` | reviewer team member, not the requester | |

Responses for approve and deny return the request. Errors:

- `403` when the caller is the requester, or not on the reviewer team.
- `409` when the request is no longer pending (already decided, expired or closed). The body carries the existing decision.

## External checks

| Method | Path | Who | Notes |
| --- | --- | --- | --- |
| GET | `/repos/{owner}/{repo}/external_checks` | repo admin | Secret never returned |
| POST | `/repos/{owner}/{repo}/external_checks` | repo admin | Body: `{"name", "url", "secret", "timeout_seconds"}` |
| DELETE | `/repos/{owner}/{repo}/external_checks/{name}` | repo admin | |
| POST | `/repos/{owner}/{repo}/external_checks/{name}/test` | repo admin | Returns `{"status": 200, "body": "first 4 KB"}`. Writes no commit status (FR-031) |

## Audit

Create, update and delete of rulesets, bypass decisions and external checks write audit events when audit is
enabled (FR-039). Secret values are never written to the audit log.
