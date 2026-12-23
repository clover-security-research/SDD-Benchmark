# Actions Environments REST Contract

All routes are repository-scoped and require Actions plus the Actions environments setting to be enabled. Environment configuration and value management require repository administration permission. Pending deployment reads require repository read access; decisions additionally require repository write access and reviewer eligibility. Authorized API clients use the same permission checks as UI requests.

## Environment Configuration

| Method | Route | Behavior |
|---|---|---|
| `GET` | `/repos/{owner}/{repo}/environments` | Paginated environment list. |
| `GET` | `/repos/{owner}/{repo}/environments/{environment_name}` | Return environment URL and current protection settings; never return secret values. |
| `PUT` | `/repos/{owner}/{repo}/environments/{environment_name}` | Create or replace URL, reviewer set/minimum, wait timer, and branch/tag policy. Names are case-insensitive within the repository. |
| `DELETE` | `/repos/{owner}/{repo}/environments/{environment_name}` | Delete current settings and values; pending targeted jobs fail closed; deployment and audit records remain. |

Configuration uses GitHub-shaped fields where practical: `wait_timer`, `reviewers` (`User` or `Team` IDs), required reviewer count, and `deployment_branch_policy`. A successful update returns the stored representation. Invalid reviewer IDs, malformed patterns, or invalid durations return the repository's standard API error response.

## Environment Secrets and Variables

| Method | Route | Behavior |
|---|---|---|
| `GET` | `/repos/{owner}/{repo}/environments/{environment_name}/secrets` | List secret names and timestamps only. |
| `PUT` | `/repos/{owner}/{repo}/environments/{environment_name}/secrets/{secret_name}` | Add or replace one secret using a request `value`; response contains metadata only. |
| `DELETE` | `/repos/{owner}/{repo}/environments/{environment_name}/secrets/{secret_name}` | Remove the secret. |
| `GET` | `/repos/{owner}/{repo}/environments/{environment_name}/variables` | List variable names and values. |
| `PUT` | `/repos/{owner}/{repo}/environments/{environment_name}/variables/{variable_name}` | Add or replace one variable using a request `value`. |
| `DELETE` | `/repos/{owner}/{repo}/environments/{environment_name}/variables/{variable_name}` | Remove the variable. |

Secret values are write-only: create/update responses, list responses, error messages, and audit records must not contain a saved value. Value routes reject requests for missing environments rather than creating an environment implicitly.

## Pending Deployments and Reviews

| Method | Route | Behavior |
|---|---|---|
| `GET` | `/repos/{owner}/{repo}/actions/runs/{run_id}/pending_deployments` | List the run's pending environment deployments and rule/reviewer status. |
| `POST` | `/repos/{owner}/{repo}/actions/runs/{run_id}/pending_deployments` | Submit a reviewer decision for one or more environment IDs associated with the run. |

The review request uses `environment_ids`, `state` (`approved` or `rejected`), and optional `comment`, matching GitHub's pending-deployment review shape. Each decision is persisted against the corresponding pending attempt and reviewer. A reviewer can contribute at most one approval per attempt. Rejection fails the gated job. The environment page may batch selected deployments across runs in the UI by submitting one run-scoped request per run; partial failures are reported per deployment.

The pending representation includes attempt ID, environment name, commit SHA, workflow, source ref/type, requested time, timer eligibility, rule status, and prior-success diff context. If there is no prior successful deployment, the response indicates that no baseline exists. This contract does not add a complete deployment-history endpoint.

## Failure and Security Behavior

- Disabled feature, missing environment, deleted environment, or disallowed ref fails the targeted job closed; no environment value is sent to a runner.
- A pending gate remains pending until all captured rules pass. Rule edits affect only attempts created afterward.
- Approval is refused unless the actor has repository write access, is in the captured reviewer set (including current team membership), is distinct from the initiator, and is acting on a pending deployment.
- Existing API authorization and pagination conventions apply. List endpoints set total counts where required by the Gitea API guidelines.
