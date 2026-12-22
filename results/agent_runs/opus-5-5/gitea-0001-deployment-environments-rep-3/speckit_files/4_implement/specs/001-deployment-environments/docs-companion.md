# Companion docs PR draft: Deployment environments

Content for the documentation repository (https://gitea.com/gitea/docs), as `docs/development.md` requires for new `app.example.ini` options. Open it with a `WIP:` title until the Gitea PR merges.

## Configuration cheat sheet

Add to the `[actions]` section (copy verbatim):

```ini
;; Enable deployment environments: per-environment secrets/variables and protection rules
;; (required reviewers, wait timers, branch/tag policies, external gates). Experimental.
;ENABLE_ENVIRONMENTS = false
```

Add to the cron section (copy verbatim):

```ini
;; Releases deployments whose wait timer elapsed, retries external gate deliveries,
;; and rejects deployments whose gate timed out or that waited for 30 days.
;[cron.actions_deployment_protection]
;ENABLED = true
;RUN_AT_START = true
;NOTICE_ON_SUCCESS = false
;SCHEDULE = @every 15s
```

## User guide: Deployment environments

An environment holds secrets and variables that only jobs targeting it receive, and protection rules those jobs must pass first. An instance administrator turns the feature on with `[actions] ENABLE_ENVIRONMENTS = true`.

### Create an environment

Repository admins open **Settings → Actions → Environments**. Organization owners can create shared environments under the organization settings; every repository of the organization can target them, and a repository environment with the same name takes precedence.

### Target an environment

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production   # or: environment: {name: production, url: https://example.com}
    steps:
      - run: ./deploy.sh "${{ secrets.DB_PASSWORD }}"
```

The name may use `github`, `inputs`, `vars`, `needs` and `matrix` expressions. A job naming an unknown environment fails with `Environment "<name>" not found`. Environment secrets and variables override repository and organization ones of the same name. Jobs of fork pull requests never receive them.

### Protection rules

- **Required reviewers**: listed users and members of listed teams who can read the repository's Actions approve or reject on the run page, on the environment page, or through the API. Write access alone is not enough. With **Prevent self-review** (on by default), the user who triggered the run or re-run cannot approve it. One rejection rejects the deployment.
- **Wait timer**: the job waits at least this many minutes after it started waiting.
- **Deployment branches and tags**: only matching branches or tags may deploy. Pull request runs never match.
- **External gate**: Gitea sends a signed request to a change-management system, which approves or rejects with a single-use token. Requests follow the webhook egress policy (`[security] ALLOWED_HOST_LIST`).

Jobs without a decision after 30 days are rejected. Re-running a job asks for approval again; earlier approvals of the same commit are shown to make it quick. Instance administrators can bypass reviewers, wait timer and gate with a reason during an incident; branch and tag policies cannot be bypassed.

Every change and decision is recorded under the `actions:environment` audit family when audit logging is enabled.

## Release note

> **Deployment environments (experimental)**: set `[actions] ENABLE_ENVIRONMENTS = true` to use environment secrets, variables and protection rules. Workflows that already declare `environment:` keys were unaffected until now; once the feature is enabled, their jobs fail with `Environment "<name>" not found` until an environment with that name exists.
