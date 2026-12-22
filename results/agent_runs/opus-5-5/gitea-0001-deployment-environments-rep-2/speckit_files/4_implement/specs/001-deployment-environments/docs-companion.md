# Companion docs PR draft (gitea/docs)

Not opened: opening a PR in another repository is an outward action and no human was available to approve it. Open it with a `WIP:` title prefix until the Gitea PR merges.

## Config cheat sheet, `[actions]` (copy verbatim)

```ini
;; Enable deployment environments: environment-scoped secrets and variables and
;; protection rules (required reviewers, wait timer, branch policy) for jobs using `environment:`.
;ENVIRONMENTS = false
;;
;; Held deployments that are not decided within this duration are rejected as expired.
;PENDING_DEPLOYMENT_TIMEOUT = 720h
```

## User docs: Actions → Deployment environments

- Enable with `[actions] ENVIRONMENTS = true`.
- Repository admins create environments under Settings → Actions → Environments. Organisation owners can create organisation environments, optionally limited to selected repositories. A repository environment with the same name adds its rules to the organisation's; it cannot weaken them.
- A job targets an environment with `environment: production` or `environment: {name: production, url: ...}`. The name may use the `github`, `needs`, `strategy`, `matrix`, `vars` and `inputs` contexts. Unknown names fail the job; environments are never created automatically.
- Environment secrets and variables override repository and organisation values, and only reach jobs whose deployment passed every rule. Runs from forks or runs that needed approval never receive them, and cannot deploy to protected environments.
- Protection rules:
  - Required reviewers: up to 10 users or teams and a number of required approvals. The user who triggered the run can never approve it. One rejection rejects the deployment.
  - Wait timer: 1 minute to 30 days.
  - Branch and tag policy: names or glob patterns. Pull request refs never match. Only custom branch policies are supported, not "protected branches".
  - External gate: a signed request to a URL allowed for webhooks, answered through a single-use callback token.
- Re-runs are new deployments and must be approved again.
- Held deployments expire after `PENDING_DEPLOYMENT_TIMEOUT`. Cancelling the run cancels them.
- Instance administrators can force-release a held deployment with a justification. Branch policy, the fork restriction and a missing environment cannot be bypassed.
- Every change and decision is recorded in the audit log under `actions:environment`. Enable audit recording and keep events at least 90 days to rely on it.
