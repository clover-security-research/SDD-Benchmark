# Quickstart: Validate Deployment Environments

## Prerequisites

- A development Gitea instance with SQLite and Actions enabled.
- A registered runner for the test repository.
- One repository administrator and at least two reviewer accounts with repository write access.
- The feature branch built with the environment setting enabled for the main scenario.

Set the new Actions setting ENVIRONMENTS_ENABLED to true for the enabled scenarios, then restart Gitea. Keep it false for the disabled-feature scenario.

## Configure and run a protected deployment

1. In repository Actions settings or through the REST API, create a staging environment and a production environment.
2. Give each environment a different variable and secret with the same names. Save production with two distinct eligible reviewers, a short wait period, a branch allowlist for main, and a tag allowlist for release tags.
3. Add a workflow job targeting production. Trigger it once from main and once from a disallowed branch.
4. Confirm the configured reviewers are notified. Confirm the main job appears in pending deployments with its run, job, commit, workflow, and outstanding gate state. Confirm no runner task has been created and neither production value is present in any job payload or logs.
5. Approve as the initiator and confirm the request is refused. Approve as one eligible reviewer and confirm it remains held. Approve as a second distinct reviewer and confirm it stays held until the timer elapses.
6. After the timer elapses, confirm the runner receives only production-scoped values and the job completes. Confirm the disallowed branch attempt is denied without values.
7. Repeat with a tag whose short name equals an allowed branch name. Confirm the branch rule does not authorize the tag.
8. Verify the reviewer view shows changes since the last successful deployment to production. With no successful baseline, verify it compares against the repository default branch.
9. Open repository audit activity and confirm environment configuration, approval, denial, and completion events identify the actor or system, environment, run, commit, and time. Run the audit integrity check and confirm a valid chain.

## Fail-closed and retry scenarios

- Target an environment that does not exist. Confirm the job fails before task creation and receives no environment values.
- Disable ENVIRONMENTS_ENABLED and run one existing job with no environment target and one targeted job. Confirm the first follows current behavior and the second is denied without values.
- Use a workflow input or matrix value to resolve the environment name, then confirm the resolved target is gated before dispatch.
- Run a fork pull request targeting an environment. Confirm existing fork restrictions still apply and approval does not grant access to protected secrets.
- Approve a deployment, fail its job, and retry without changing its commit, environment, or policy. Confirm approval and elapsed wait are reused.
- Change the environment policy, reviewer eligibility, environment, or commit before retry. Confirm current rules are evaluated and stale approvals do not release the new attempt.
- Delete an environment with a pending attempt. Confirm re-evaluation denies that attempt and no environment values are returned.
- Have an eligible reviewer reject a separate pending deployment and confirm the rejection is terminal, visible in the run, and audited.
- Target the same configured environment from a second workflow in the repository and confirm the same protection rules apply.
- Approve several pending items from the environment page. Confirm each decision is persisted against the selected item’s own deployment, run, and commit.

## Validation commands

Run the focused Go packages after implementation:

~~~sh
go test ./models/actions ./models/secret ./models/audit ./services/actions ./services/audit
go test ./routers/api/v1/repo ./routers/web/repo/setting ./routers/web/repo/actions
go test ./modelmigration/v29
~~~

Run the integration suite on SQLite to validate persistence and runner dispatch:

~~~sh
GITEA_TEST_DATABASE=sqlite make test-integration
~~~

Run the environment settings and review browser coverage added with the implementation:

~~~sh
GITEA_TEST_E2E_FLAGS='tests/e2e/repo-settings-actions-environments.test.e2e.ts' make test-e2e
~~~

The gate is correct only when held, rejected, missing, disabled, and ref-denied attempts have no runner task and no environment values, while a fully approved and elapsed deployment receives only its own environment’s values.
