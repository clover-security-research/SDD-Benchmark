# Validation after implementation

Use a disposable Gitea development instance, the toolchain in [development](../../docs/development.md), SQLite, a registered isolated runner labelled ubuntu-latest, and test-only values. From the repository root run

~~~sh
pnpm install --frozen-lockfile
make build
make test-migration
make test-integration
make test-frontend
make test-e2e
~~~

Start with `./gitea web`, complete setup and enable Actions. Create a private repository, administrator, writer/requester, two independent writers, team containing one reviewer, read-only user and authorized auditor. Configure a separate audit key file and durable checkpoint directory using proposed [actions] options ENVIRONMENT_AUDIT_KEY_FILE and ENVIRONMENT_AUDIT_CHECKPOINT_DIR. Keep them outside the database backup. Restart after configuration changes.

## Repository pilot

1. Push a workflow under .gitea/workflows with three independent ubuntu-latest jobs on push. Give two jobs the [declarations](contracts/interfaces.md) for staging and production and omit the third declaration. With ENVIRONMENTS absent verify only the ordinary job runs and settings are hidden.
2. Set ENVIRONMENTS = true and restart. Create both targets as admin. Reject blank and case-duplicate names and writer edits. Give each target distinct test values for the same secret and variable keys with repository defaults. In each job compare inputs to expected test fixtures, emitting only pass/fail. Check masking with a disposable sentinel and inspect logs, API, notifications and audit for leaks. Try a typo and approved fork. Neither may dispatch a deployment.
3. Restrict production to branch release/*, require two people and 600 seconds. Push release/test and a same-name tag. Only the branch requests review. Verify first-release disclosure, notifications, author and requester exclusions and that a team member counts once. Approve twice with distinct people at minute three. Restart and confirm seven minutes remain. Verify only one claim succeeds after expiry.
4. Repeat with two production jobs. Withdraw reviewer access during the wait, verify invalidation, then reject one hold. Batch-confirm a stale row and two live rows and inspect individual results. Race cancellation against final approval. Check one ordered outcome. Change a secret, edit rules, delete a target and disable the feature on separate holds. Each cancels the affected pending work.
5. Retry failed and successful jobs after moving the branch. Verify unchanged SHA, fresh gates, prior evidence and comparison against the last success. Exercise [REST permissions](contracts/interfaces.md) with admin, reviewer and reader credentials. Simulate audit insert and checkpoint failures and verify no unauthorized dispatch.
6. Filter actions:environment after deletion. Run `./gitea actions verify-environment-audit`. On separate database copies alter an event, remove a middle record and truncate a published tail. Require nonzero results for each against the original checkpoints.

## 1.29 pilot

Grant two repositories access and exclude a third. Test collisions, revocation during wait and denied history. Use a controlled HTTPS receiver to test approved, rejected, silent, repeated, mismatched and stale decisions plus denied redirects. Confirm only one of two holds is affected. Verify mandatory reason, instance-admin restriction, stale confirmation refusal and distinct waiver history.

## Acceptance

- Group production starts by stable target ID and rules snapshot. Divide gated starts by all production starts (≥99%). Separate unrestricted, cleared and emergency counts. Match every protected start to complete decisions or waivers (100%). Require zero early starts and zero unauthorized value deliveries.
- For 100 holds reconstruct every duration using [intervals](data-model.md). At least 95% of cleared attempts must reach runnable within 60 seconds of the last satisfied condition.
- Time reconstruction of 20 attempts from audit alone, each under five minutes. Require every injected discrepancy detected. Observe five reviewers independently, with at least four identifying changes, deciding and explaining remaining gates.

## Implementation verification

The build, Go and frontend checks, focused repository and shared-environment integration tests, and disabled-feature browser test passed. The migration tests passed on SQLite, PostgreSQL 16 and MySQL 8.4. This checkout already registered migrations through 369, so both additions follow that sequence as 370 and 371.

The automated tests use disposable keys, a local HTTPS receiver and a simulated deadline. They do not establish production adoption, live runner timing or reviewer usability. Keep rollout disabled pending the two pilots, including the twenty timed audit reconstructions and five independent reviewer observations. The working tree contains both milestones.

In 100 repetitions of the controlled runner test, all 100 remained held one simulated second before the deadline and cleared at the deadline. All 100 reconstructed a 60-second hold, delivered the scoped value only after clearance and refused a second claim. These are simulated waits. Live scheduling latency remains unmeasured.
