# Repository Environments REST Contract

These routes describe the planned automation interface. Web handlers use the same service operations, permission checks, validation, gate evaluation, and audit recording.

## Authorization and feature behavior

- Routes require the repository Actions unit and the Actions environment feature setting to be enabled.
- Reads of environment configuration and deployment status require repository read access.
- Environment, policy, secret, and variable mutations require repository administration permission.
- A reviewer decision additionally requires that the actor is a currently configured reviewer with repository write access and is not the deployment initiator.
- Secret responses never include plaintext or encrypted data.
- Unknown or disabled environment targets fail closed at job dispatch and return no environment values.
- Existing Actions permissions and fork protections are evaluated independently and cannot be bypassed by an environment approval.
- List endpoints use Gitea pagination and total-count conventions.

## Resource shapes

Environment:

~~~json
{
  "id": 17,
  "name": "production",
  "url": "https://deploy.example.test",
  "wait_timer": 15,
  "reviewers": [
    {"type": "user", "id": 42},
    {"type": "team", "id": 7}
  ],
  "required_approvals": 2,
  "allowed_branches": ["main", "release/*"],
  "allowed_tags": ["v*"],
  "policy_revision": 3
}
~~~

Pending deployment:

~~~json
{
  "id": 81,
  "environment_id": 17,
  "environment": "production",
  "run_id": 302,
  "job_id": 914,
  "workflow": ".gitea/workflows/deploy.yml",
  "commit_sha": "0123456789abcdef",
  "ref": "refs/heads/main",
  "initiator_id": 15,
  "state": "pending",
  "previous_successful_commit": "fedcba9876543210",
  "comparison_base": "fedcba9876543210",
  "comparison_url": "/owner/repo/compare/fedcba9876543210...0123456789abcdef",
  "outstanding": {
    "approvals": 1,
    "wait_until": "2026-12-22T12:15:00Z",
    "ref_allowed": true
  }
}
~~~

Review request:

~~~json
{
  "decision": "approved",
  "comment": "Release reviewed"
}
~~~

## Routes

| Method and path | Purpose | Authorization |
| --- | --- | --- |
| GET /repos/{owner}/{repo}/environments | List repository environments | Repository read |
| POST /repos/{owner}/{repo}/environments | Create an environment | Repository admin |
| GET /repos/{owner}/{repo}/environments/{environment_name} | Read configuration | Repository read |
| PATCH /repos/{owner}/{repo}/environments/{environment_name} | Update URL and protection policy | Repository admin |
| DELETE /repos/{owner}/{repo}/environments/{environment_name} | Delete configuration and deny pending attempts | Repository admin |
| GET /repos/{owner}/{repo}/environments/{environment_name}/secrets | List secret metadata | Repository admin |
| PUT /repos/{owner}/{repo}/environments/{environment_name}/secrets/{secret_name} | Create or replace a secret | Repository admin |
| DELETE /repos/{owner}/{repo}/environments/{environment_name}/secrets/{secret_name} | Remove a secret | Repository admin |
| GET /repos/{owner}/{repo}/environments/{environment_name}/variables | List variables | Repository admin |
| POST /repos/{owner}/{repo}/environments/{environment_name}/variables | Create a variable | Repository admin |
| GET /repos/{owner}/{repo}/environments/{environment_name}/variables/{variable_name} | Read a variable | Repository admin |
| PATCH /repos/{owner}/{repo}/environments/{environment_name}/variables/{variable_name} | Update a variable | Repository admin |
| DELETE /repos/{owner}/{repo}/environments/{environment_name}/variables/{variable_name} | Remove a variable | Repository admin |
| GET /repos/{owner}/{repo}/environments/{environment_name}/pending_deployments | List pending deployments and outstanding gates | Repository read |
| POST /repos/{owner}/{repo}/actions/deployments/{deployment_id}/reviews | Approve or reject one deployment attempt | Eligible reviewer |
| GET /repos/{owner}/{repo}/actions/deployments/{deployment_id} | Read deployment decision and history | Repository read |

The environment update body may replace URL, reviewer principals, required approval count, wait timer, and branch/tag patterns. Required approval count defaults to one when reviewers are configured. Policy writes increment policy_revision. The wait_timer is an integer number of minutes from 0 to 43,200. Environment names are case-insensitive and at most 255 characters. A configured quorum is not reduced automatically when current eligible membership drops below it. If no successful deployment baseline exists, comparison_base is the repository default branch.

## Responses and failure cases

- Successful create returns 201 with the environment.
- Successful read/update returns 200; successful delete or secret deletion returns 204.
- Malformed names, invalid patterns, negative durations, or invalid decision values return 422.
- Missing environment or deployment returns 404.
- An unauthorized management request returns 403.
- A duplicate reviewer decision returns 409 and does not increment the quorum.
- A rejected deployment returns a persisted terminal decision; it does not create a runner task.
- When the feature setting is disabled, management routes are unavailable and an Actions job naming an environment is denied before runner task creation.
- Review and policy changes emit distinct audit events; batch UI actions submit a separate decision for each deployment ID.
