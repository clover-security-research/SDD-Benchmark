# Contract: REST API (`/api/v1`)

Covers FR-046–FR-048. Paths and field names follow GitHub's environments API where one exists
([research.md §2](../research.md#2-prior-art-github-gitlab)). Request and response structs go in
`modules/structs/` and are registered under `routers/api/v1/swagger/`; the generated spec under
`templates/swagger/` is refreshed with `make generate-swagger`.

## Common rules

- Every route answers `404` while `[actions] ENVIRONMENTS` is off or Actions is disabled for the repository.
- Token scope: `repository` for `/repos/…`, `organization` for `/orgs/…` (existing group middleware).
- **Read** = may read the repository's Actions unit (`reqRepoReader(unit.TypeActions)`), i.e. whoever may view its runs (FR-048, US9 scenario 4).
- **Admin** = repository admin (`reqRepoAdmin()`); **Owner** = organisation owner (`reqOrgOwnership()`); **Site admin** = `reqSiteAdmin()`.
- Every mutating route additionally rejects a doer that is not an individual user, so workflow job tokens are refused with `403` (FR-020).
- Lists take `page` and `limit` and set `X-Total-Count`.
- Secret values, the gate secret and gate tokens are never returned (FR-047).
- Errors use the standard `#/responses/error` body.

## Environments

| Method | Path | Access | Success |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/environments` | Read | `200` `EnvironmentList` |
| GET | `/repos/{owner}/{repo}/environments/{environment_name}` | Read | `200` `Environment` |
| PUT | `/repos/{owner}/{repo}/environments/{environment_name}` | Admin | `200` `Environment` (created or updated) |
| DELETE | `/repos/{owner}/{repo}/environments/{environment_name}` | Admin | `204` |
| GET, PUT, DELETE | `/orgs/{org}/environments[/{environment_name}]` | Owner (GET: member) | as above |

`{environment_name}` is matched ignoring case. Repository routes return and change only the repository's
own environments; a shared organisation environment is visible there read-only through deployments.

**`CreateOrUpdateEnvironmentOption`** (PUT body; all fields optional, omitted fields keep their value)

| Field | Type | Notes |
|---|---|---|
| `url` | string | |
| `wait_timer` | integer | Minutes, 0–43200 |
| `reviewers` | array of `{type: "User"\|"Team", id: integer}` | `null` or `[]` removes all |
| `required_approvals` | integer | Defaults to 1 when reviewers are first set |
| `deployment_ref_patterns` | array of string | `[]` allows any branch or tag |
| `gate` | `{url: string, secret: string, timeout: integer}` or `null` | `null` removes the gate; `secret` is write-only; `timeout` in minutes |

`422` when the name is invalid, a pattern does not compile, the gate URL is not http(s), a reviewer does
not exist, or `required_approvals` exceeds the number of eligible reviewers.

**`Environment`**

```json
{
  "id": 7,
  "name": "production",
  "url": "https://example.com",
  "html_url": "https://gitea.example/org/app/actions/environments/production",
  "created_at": "2026-12-25T10:00:00Z",
  "updated_at": "2026-12-25T10:00:00Z",
  "wait_timer": 10,
  "reviewers": [
    {"type": "User", "reviewer": {"id": 3, "login": "sofia"}},
    {"type": "Team", "reviewer": {"id": 12, "name": "release-managers"}}
  ],
  "required_approvals": 2,
  "deployment_ref_patterns": ["main", "release/*"],
  "gate": {"url": "https://change.example/hook", "timeout": 60}
}
```

## Environment secrets and variables

Same shapes and status codes as the existing repository secrets and variables API
(`modules/structs/secret.go`, `variable.go`), one level deeper.

| Method | Path | Access | Success |
|---|---|---|---|
| GET | `…/environments/{environment_name}/secrets` | Admin | `200` `SecretList` (name, description, timestamps) |
| PUT | `…/environments/{environment_name}/secrets/{secretname}` | Admin | `201` created, `204` updated |
| DELETE | `…/environments/{environment_name}/secrets/{secretname}` | Admin | `204` |
| GET | `…/environments/{environment_name}/variables` | Admin | `200` `VariableList` |
| GET | `…/environments/{environment_name}/variables/{variablename}` | Admin | `200` `ActionVariable` |
| POST | `…/environments/{environment_name}/variables/{variablename}` | Admin | `201` |
| PUT | `…/environments/{environment_name}/variables/{variablename}` | Admin | `204` |
| DELETE | `…/environments/{environment_name}/variables/{variablename}` | Admin | `204` |

`…` is `/repos/{owner}/{repo}` or `/orgs/{org}` (Owner instead of Admin).

## Deployments

| Method | Path | Access | Success |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/environments/{environment_name}/deployments` | Read | `200` `DeploymentList` |
| GET | `/repos/{owner}/{repo}/environments/{environment_name}/deployments/{id}` | Read | `200` `Deployment` |
| POST | `/repos/{owner}/{repo}/environments/{environment_name}/deployments/{id}/reviews` | Signed in; eligibility decided by the service | `201` `DeploymentReview` |
| POST | `/repos/{owner}/{repo}/environments/{environment_name}/deployments/{id}/bypass` | Site admin | `200` `Deployment` |
| POST | `/repos/{owner}/{repo}/environments/{environment_name}/deployments/{id}/gate` | Gate token only | `204` — see [external-gate.md](./external-gate.md) |

Here `{environment_name}` resolves as it does for a job: the repository's environment, else the
organisation's. Deployments are always those of `{owner}/{repo}`.

List query: `status` (one of the state names; `awaiting_approval` gives the pending deployments), `page`, `limit`. Newest first.

**`Deployment`**

```json
{
  "id": 41,
  "environment": "production",
  "status": "awaiting_approval",
  "sha": "5f3c…",
  "ref": "refs/heads/main",
  "run_id": 120,
  "run_attempt": 1,
  "job_id": 311,
  "job_name": "deploy",
  "html_url": "https://gitea.example/org/app/actions/runs/120/jobs/311",
  "creator": {"id": 5, "login": "dana"},
  "created_at": "2026-12-25T10:00:00Z",
  "wait_timer_ends_at": "2026-12-25T10:10:00Z",
  "expires_at": "2027-01-24T10:00:00Z",
  "required_approvals": 2,
  "reviews": [
    {"state": "approved", "user": {"id": 3, "login": "sofia"}, "comment": "ok", "created_at": "…", "counted": true}
  ],
  "gate_state": "pending",
  "current_user_can_review": false,
  "release_reason": "",
  "reject_reason": "",
  "carried_over_from": 0,
  "bypassed_by": null,
  "bypass_reason": "",
  "released_at": null,
  "finished_at": null
}
```

`counted` is false for an approval whose author is no longer an eligible reviewer.

**`CreateDeploymentReviewOption`** — `state` (`approved` | `rejected`, required), `comment` (optional).

| Status | When |
|---|---|
| `201` | Review recorded. The deployment may still be `awaiting_approval` |
| `403` | Not an eligible reviewer; reviewing a deployment one triggered; workflow job token |
| `409` | Deployment is not `awaiting_approval`, or this person already reviewed it |

**`BypassDeploymentOption`** — `reason` (string, required, non-empty). `409` when the deployment is not `awaiting_approval`.

## Unchanged

Existing run and job endpoints keep their shapes. A held job reports its existing status `blocked`.
