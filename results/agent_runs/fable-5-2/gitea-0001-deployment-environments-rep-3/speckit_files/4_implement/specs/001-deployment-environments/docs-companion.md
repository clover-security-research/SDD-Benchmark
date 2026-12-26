# Companion documentation change: Deployment environments

Text for the docs repository (task T097). User-facing; to be placed under the Actions usage section.

## Deployment environments

An environment is a named deployment target such as `staging` or `production`. It holds its own secrets and variables and can carry protection rules that a job must pass before it starts.

### Enabling

```ini
[audit]
RECORD_OUTPUT = database

[actions]
ENVIRONMENTS_ENABLED = true
```

Environments stay disabled unless audit events are recorded to the database: every approval, rejection, release and rule change is written to the audit log, and nothing is released without its entry. Set `[audit] RETENTION_DAYS` to cover the period your auditors need; removing old entries is itself recorded as `system:audit:prune`.

While disabled, the `environment` key of a workflow is ignored and jobs run as before.

### Using an environment in a workflow

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    steps:
      - run: ./deploy.sh
        env:
          TOKEN: ${{ secrets.DEPLOY_TOKEN }}
```

`environment` takes a name or `{name, url}`; expressions are allowed in the name. Names are not case-sensitive.

- Environments are created in the repository's or organization's Actions settings, never by a workflow. A job naming an environment that does not exist fails.
- A repository's environment takes precedence over an organization's environment of the same name.
- Environment secrets and variables take precedence over repository, organization and instance ones, and are only given to the job once its deployment is released.
- Jobs of pull requests from forks run without environment secrets and variables and do not create a deployment.

### Protection rules

| Rule | Effect |
|------|--------|
| Required reviewers | The job waits until the required number of distinct reviewers approve. Reviewers are users or teams and need write access to the repository. Whoever triggered the run or the re-run cannot review it. A rejection fails the job. |
| Wait timer | The job waits the given number of minutes after it was held. |
| Deployment branches and tags | Only runs on matching branches or tags may deploy; others fail immediately. Runs for pull requests never match. |
| External gate | Gitea asks an external service and waits for its decision. |

A held job is shown as "Awaiting approval". A deployment that is not decided within 30 days expires and its job fails.

Re-running a failed deployment job reuses its approvals for 24 hours when the commit and the environment's rules are unchanged and the approvers are still eligible. Any other re-run is held again.

Instance administrators can release a held deployment without its rules being satisfied by stating a reason ("break-glass"). The reviewers and repository administrators are notified, and the release is recorded as a break-glass release, not as an approval.

### External gate

When a deployment is held, Gitea sends one `POST` request to the gate URL:

- Header `X-Gitea-Event: deployment_protection_rule`, `X-Gitea-Delivery` with the delivery ID, and `X-Gitea-Signature` with the hex HMAC-SHA256 of the body, keyed with the signing secret shown once when the gate is saved.
- JSON body with `deployment` (`id`, `environment`, `sha`, `ref`), `run`, `repository`, `triggered_by`, `expires_at`, `callback_url` and `callback_token`. It never contains secret or variable values.

The service answers by calling the callback URL before `expires_at`:

```http
POST /api/v1/repos/{owner}/{repo}/actions/runs/{run}/deployment_protection_rule
X-Gitea-Gate-Token: <callback_token>
Content-Type: application/json

{"state": "approved"}
```

`state` is `approved` or `rejected`. The token is valid for one decision on that deployment only. Without a decision in time, the deployment fails.

The gate URL is subject to the same outbound restrictions as webhooks (`[webhook] ALLOWED_HOST_LIST`); redirects are not followed.

### API

Environments, their secrets and variables, pending deployments, reviews and the deployment history are available under `/repos/{owner}/{repo}/environments`, `/orgs/{org}/environments` and `/repos/{owner}/{repo}/actions/runs/{run}/pending_deployments`. See the API reference.
