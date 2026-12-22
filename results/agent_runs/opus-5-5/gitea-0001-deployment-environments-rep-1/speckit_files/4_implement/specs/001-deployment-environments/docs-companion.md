# Docs companion PR draft (gitea/docs)

Title: `WIP: docs: deployment environments and ENABLE_ENVIRONMENTS`

## Config cheat sheet, `[actions]` section

- `ENABLE_ENVIRONMENTS`: **false**: Enable deployment environments with their own secrets, variables and approval rules.

## Usage page: Actions → Deployment environments

Environments are named deployment targets, such as `staging` or `production`, defined by a repository or shared by an organization. A job deploys to one with:

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production   # or {name: production, url: ...}
```

- Manage environments under repository or organization **Settings → Actions → Environments**, or with the `/repos/{owner}/{repo}/environments` and `/orgs/{org}/environments` API.
- Environment secrets and variables are only given to jobs deploying to that environment, and override repository and organization values of the same name.
- A repository environment takes precedence over an organization environment with the same name.
- A job naming an environment that does not exist fails. Fork pull requests cannot deploy to environments.
- Protection rules hold the job until they are satisfied:
  - **Required reviewers**: users or teams who must approve. The user who triggered the run cannot approve it, and a re-run needs a new approval.
  - **Wait timer**: minutes to wait before the job may start.
  - **Deployment branches and tags**: only matching refs may deploy; others fail at once.
  - **External gate**: a signed request asks a change-management service to approve or reject, it answers through `POST /api/v1/actions/deployment-gates/callback` with the one-time token it received. The webhook outbound request policy applies.
- Reviewers approve or reject from the run page, from **Actions → Environments**, or through the pending deployments API. Held deployments expire after 30 days.
- Site administrators can release a held deployment during an incident with a required justification (break-glass). The ref policy cannot be bypassed.
- Every environment change and deployment decision is written to the audit log under `actions:environment`. Enable `[audit] RECORD_OUTPUT` and keep `RETENTION_DAYS` long enough for your audits.
