# Validate deployment environments

Run this guide against an implementation of the indicated milestone. From the checkout root, install the toolchain in go.mod, pnpm, Git and Git LFS as described in [build setup](../../docs/build-setup.md). Use a disposable SQLite instance, a registered test runner and synthetic values. Provision the independently protected audit journal described in [the data model](data-model.md).

```sh
make help
make deps
make build
./gitea web
```

Complete local installation. Enable Actions for a test repository. Start with the environment switch at its default. Create a trusted push workflow with three independent jobs, two declaring literal targets (staging and production) and one without a target. Give the runner the labels requested by those jobs. Check values inside each job using assertions against disposable markers and output only pass/fail.

1. **Disabled and enabled.** Push once. The two declarations fail closed with a reason and the ordinary job executes. Set `ENVIRONMENTS = true` under `[actions]` in the instance's app.ini and restart. As repository admin create staging and production, set distinct values for the same secret and variable names, and add ordinary repository values for both names. Push again. Each job receives exactly its expected pair. Inspect API, settings, notifications, audit and runner logs for secret disclosure. Try a misspelled target, then a fork PR with ordinary CI approval. Neither may fetch upstream environment values.
2. **Review.** Set two approvals on production. Name one writer directly and through a team and add another independent writer. Push a change and inspect repository, target, ref, SHA and comparison. Confirm a first-deployment message on a fresh target. Approve twice as the first writer. One vote counts. Remove that writer's access before the second vote. The job stays held with an explanation. Restore an eligible quorum, collect valid approvals and observe exactly one release. Repeat with rejection and cancellation. Late votes never restart either attempt. In a batch with a stale item, verify one result per confirmed item and no change to unselected jobs.
3. **Ref, timer and retry.** Permit only a release branch glob. Push a matching branch and a tag of the same name. Only the branch can advance. Configure a ten-minute wait, approve at minute three and advance a controlled test clock to minutes nine and ten. Check the boundary, including after a scheduler restart. Fail the executing job deliberately and retry from the run page. Inspect a new attempt, fresh timer, and provenance for each reused approval. Change policy or reviewer eligibility and repeat. Fresh review is required.
4. **Evidence.** As a read-only auditor, filter on actions:environment. Reconstruct an ungated release, a gated failure and retry, a rejection and a cancellation from events alone. Rename and delete the target and recreate its name. Old evidence retains its identity. On a disposable copy, modify one event, then independently remove a final event. Verification must report each discrepancy. Make the evidence store unavailable while approving a pending job. Poll with the runner and confirm it receives no task for that job. Restore storage and verify one recorded release after recovery.
5. **1.29 controls.** Assign an organisation target to two repositories. Attempt a local collision and an inherited policy edit. Neither allows dispatch under weaker rules. Configure a test gate service and hold one attempt per repository. Return delivery success, then approve just one authenticated request. Replay it, try a mismatched attempt and send an expired decision. Only the matching outstanding request releases. Exercise a blocked destination and redirect, inspect delivery reasons, and retry an execution failure to verify a fresh external request. As instance admin confirm the exact outstanding gates and an incident reason on the other eligible attempt. Check reviewer notification and full history. Repeat against a source denial and as a non-admin. Both overrides must fail.
6. **Pilot measures.** Group production attempts by stable target and unique attempt ID. Report attempts using a protection gate divided by total production deployments (target ≥95%), separately identifying overrides. For each hold compute exit time minus held time, using current time for open holds. Every execution start must join to an ungated authorization, complete gate evidence or an authorized override. The unauthorized value count must be zero.

After implementing the feature, extend existing retry and runner tests with the new assertions and select the relevant suites. Run the migration suite across supported databases in CI, including upgrade with queued jobs. See [repository testing](../../docs/testing.md).

```sh
go test -run '^TestActionsRerun$' ./tests/integration/
make test-backend
make test-integration
make test-migration
make test-e2e
make fmt
make generate-swagger
make swagger-validate
make lint-go lint-templates lint-js
```

Use deterministic transition/claim checks for concurrent cancellation and release, including two simultaneous final votes. Compare the observable UI and API results against the [interface contract](contracts/interfaces.md).

## Operator configuration

Under `[actions]`, set `ENVIRONMENT_JOURNAL_PATH` to an absolute directory before enabling `ENVIRONMENTS`. Grant all Gitea instances write access to the same durable filesystem. It must support cross-instance file locking, hard links and directory fsync. Arrange independent record retention and read access for verifiers. Keep the journal when restoring or pruning the application database. An evidence outage holds deployment jobs until the independent records and database receipts agree.

The 1.28 milestone covers repository targets, reviews, ref rules, waits and audit export. The 1.29 milestone adds organization assignments, external decisions and emergency overrides. Provision the callback credential separately on the external service and use HTTPS for both endpoints. Target secret values are write-only in settings and the API.

## Acceptance sample

The runner, review, retry and override integration tests reconstruct authorization from verified journal events. Select one production attempt of each kind for the following five-attempt sample.

| Attempt | Evidence before execution | Execution |
| --- | --- | --- |
| Ungated production | Request and release for the same attempt and commit | Started |
| Human approval | Eligible reviewer and witnessed release | Started |
| Execution retry | New attempt, linked source approval and release | Started |
| Rejection | Reviewer and rejection, with no start | Withheld |
| Emergency override | Instance administrator, incident reason, waived wait and release | Started |

The isolation checks found zero environment values in ineligible runner payloads (SC-001). Four of the five selected production attempts used a gate, including one override. All three protected starts had authorization evidence (SC-002). The controlled wait measured 600 seconds from hold to release, and the cancellation stayed terminal after the deadline (SC-003). The five selected outcomes can be attributed to the recorded actor or ungated request and joined to the attempted commit (SC-004). The 80% gate-use fraction describes this deliberately selected sample. Calculate the 95% pilot adoption target from actual pilot traffic.
