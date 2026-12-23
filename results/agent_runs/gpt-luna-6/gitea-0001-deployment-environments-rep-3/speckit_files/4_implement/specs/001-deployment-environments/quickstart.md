# Quickstart: Validate Deployment Environments

Use a disposable Gitea instance, repository, Actions runner, repository administrator, and two users with repository write access. Enable Actions and set `[actions] ENABLE_ENVIRONMENTS = true` in `app.ini`.

## Configure an environment

Open **Repository settings → Actions → Environments**. Create `staging`, then add an environment variable and a secret. The secret value is only accepted on the write form; the page and API list show its name and timestamps. Set `ENABLE_ENVIRONMENTS = false` to hide the page and disable the environment API and job gate.

For protection, enter reviewer principals one per line as `user:<id>` or `team:<id>`, set the required approval count, and set a wait timer in minutes. Enter ref rules one per line as `branch:<pattern>` or `tag:<pattern>`. A `*` matches characters within one path component; `**` can match across components.

## Gate a deployment job

Add `environment: staging` to a workflow job and run it on an allowed ref. An unprotected environment enters the runner queue immediately. Configure a protected environment and run a targeted job again; it should remain blocked without a runner task until its timer and required distinct reviews pass. Approve or reject from the workflow run page, or use the run-scoped pending-deployment API below. The initiator, non-reviewers, users without write access, and users removed from a configured team cannot approve. A rejected or disallowed deployment fails closed.

After release, the task receives that environment's secrets and variables. Environment variables override same-named repository, organization, or instance variables for that job. Fork pull requests do not receive environment secrets. A failed job rerun on the same commit and environment reuses its captured policy and approvals.

## API and audit

Repository administrators can manage environments at `/repos/{owner}/{repo}/environments`, including `/secrets` and `/variables` subroutes. Secret writes use a `value` field, but no read response contains the saved value. Pending deployments are listed and reviewed at `/repos/{owner}/{repo}/actions/runs/{run_id}/pending_deployments`.

In the repository audit log, filter action by `actions:environment`. Each event shows its integrity result. The chain is checked against the stored HMAC-SHA256 head; modifying or removing an event changes the result to failed verification. Environment audit events are retained after ordinary audit retention runs.

## Focused validation

Run the parser, migration, and ref-policy checks with:

```bash
go test -run '^TestEnvironmentTarget$' ./modules/actions/jobparser
go test -run '^TestAddActionEnvironments$' ./modelmigration/v29
go test -run '^TestEnvironmentSnapshotAllowsRef$' ./services/actions
```
