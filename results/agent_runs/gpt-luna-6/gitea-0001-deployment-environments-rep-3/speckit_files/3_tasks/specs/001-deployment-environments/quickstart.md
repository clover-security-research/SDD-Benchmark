# Quickstart: Validate Deployment Environments

This guide validates the feature in a disposable development instance after implementation. It covers an open environment, a protected environment, review authorization, environment values, and audit records. Model fields and rules are defined in [data-model.md](data-model.md); HTTP routes are defined in [contracts/actions-environments-api.md](contracts/actions-environments-api.md).

## Prerequisites

- A local Gitea development setup and a registered Actions runner.
- A disposable repository with one repository administrator, two users with write access, and a team for reviewer membership checks.
- A secret and a variable with non-production test values.

Build and start the development server using the repository's normal setup. In `app.ini`, leave the instance Actions setting enabled and set:

```ini
[actions]
ENABLED = true
ENABLE_ENVIRONMENTS = true
```

## Configure and Resolve an Open Environment

1. As repository administrator, create `staging` in the repository Actions environment settings.
2. Add `DEPLOY_TOKEN` as an environment secret and `TARGET_HOST` as an environment variable. Save and reopen the secret settings; confirm only the secret name and metadata are shown.
3. Add a workflow job targeting `staging` and map the two values to step environment variables.
4. Run the workflow from an allowed source ref.

Expected result: the job enters the runner queue without review, receives the `staging` values in its task payload, and does not expose the secret value in settings, API responses, logs, or audit records. A repository or organization value with the same name remains available to non-targeted jobs; the environment-scoped value takes precedence only in the targeted job after release.

## Validate the Approval Gate

1. Configure `production` with two eligible reviewers, a required approval count of two, a one-minute wait timer, and a branch rule that allows only `main`.
2. Start a production-targeted job on a disallowed branch. Confirm it fails before a runner receives it and no environment value is available.
3. Start another production-targeted job on `main`. Confirm it remains pending and has no runner task while approvals or the timer are outstanding.
4. Attempt approval as the initiator and as a user without write access; both decisions must be refused.
5. Approve once as an eligible direct reviewer and once as an eligible current team member. Re-submit the first reviewer's approval and confirm it still counts once.
6. Wait for the displayed eligibility time. The job should become runnable only after both the timer and approval count are satisfied.
7. Repeat with a rejection. Confirm the job fails and no environment values are sent.

Expected result: approvals are attributed to distinct users; changing reviewer configuration while the job is pending does not alter its captured requirements; a user removed from a configured team before deciding cannot approve. An approved failed job rerun on the same commit and environment reuses that approval; a new run or changed commit creates a fresh review.

## Validate APIs and Automation Permissions

Use an API token belonging to the repository administrator for environment and value management. Verify `GET`, `PUT`, and `DELETE` against the routes in the contract. The secret value must be absent from every response. Repeat with a non-admin token and confirm configuration mutations are denied.

Use an eligible non-initiator reviewer token to list and approve a pending deployment through the run-scoped pending deployments route. Verify a non-reviewer, initiator, user without write permission, and removed team member are denied. Confirm reviewer API actions record the authenticated actor.

## Validate Audit Integrity and Filtering

Create and update an environment, add/replace/remove a secret, start and complete a deployment, submit approval and rejection decisions, and evaluate a branch rule. Open the repository audit log and filter by `actions:environment`; confirm each event includes repository, environment, actor/system, timestamp, commit when applicable, and result. Confirm no secret value appears. Run the audit integrity verifier and confirm it detects a modified, missing, reordered, or truncated event.

## Automated Validation

Run the focused unit and integration tests created for gate evaluation, distinct approvals, secret withholding, and API permissions. Also run the migration suite and the relevant UI tests. Repository commands are:

```bash
make test-backend
make test-integration
make test-migration
pnpm exec vitest web_src/js/features/repo-actions.test.ts
GITEA_TEST_E2E_FLAGS='tests/e2e/actions.test.ts' make test-e2e
```
