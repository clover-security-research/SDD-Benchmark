# Validate deployment environments

Run these scenarios against a build containing the corresponding milestone. Use a disposable local instance with SQLite, Git LFS, a trusted runner with label `ubuntu-latest`, and the Go and Node versions specified in the repository. See [build prerequisites](../../docs/build-setup.md) and [test conventions](../../docs/testing.md).

```sh
make help
make build
./gitea web
```

Finish local installation, create a repository, enable its Actions unit and register the runner through Actions settings. Use an administrator, a deployment writer, two other writers designated as reviewers, and an account with audit-log access. In `custom/conf/app.ini`, set `[actions] ENVIRONMENTS = true` and restart for the enabled scenarios. Configure the audit witness before the first deployment. Use a separate append-only destination and administrative identity, provision the instance audit key through the protected secret configuration, and verify the server can append and read back an acknowledged checkpoint. Exercise a witness outage during release and resume delivery. The job stays held until its release sequence is acknowledged. Use disposable marker strings as values.

## Repository pilot (1.28)

1. In **Settings → Environments**, create staging and production. Set secret `DEPLOY_MARKER` and variable `TARGET` to the literal `staging` in staging, `production` in production, and `repository` at repository scope. The secret list shows only names, including after replacement. Use these jobs in a push workflow under `.gitea/workflows/` (shell checks expose only pass/fail).

   ```yaml
   name: Environment isolation
   on: [push]
   jobs:
     staging:
       runs-on: ubuntu-latest
       environment: staging
       steps:
         - run: test "$MARKER" = staging && test "$TARGET" = staging
           env:
             MARKER: ${{ secrets.DEPLOY_MARKER }}
             TARGET: ${{ vars.TARGET }}
     build:
       runs-on: ubuntu-latest
       steps:
         - run: test "$MARKER" = repository && test "$TARGET" = repository
           env:
             MARKER: ${{ secrets.DEPLOY_MARKER }}
             TARGET: ${{ vars.TARGET }}
   ```

2. Push as the writer. Both checks pass. Repeat with a missing target, then with the instance flag disabled and Gitea restarted. Only the ordinary job runs successfully. Enable the flag again. Add a pull-request trigger and submit the targeted job from a fork. Approve fork CI using its normal run approval. The targeted job remains denied. In runner integration checks, inspect task assignment and returned secrets/variables for each case, including a different target with a unique marker and a runner polling during a hold. Assert zero disclosures to held, denied or unrelated jobs.
3. For production require two named reviewers, a ten-minute wait and a branch glob `release/*`. Change the staging job's target and marker checks to production and push `release/v1`. Inspect the first-deployment indication and exact commit. Confirm eligible reviewers receive an attempt link, the sibling completes and a held job has no runner task. A duplicate approval from a user in two designated teams counts once. Attempts by the initiator, retry requester or proposed change author cannot contribute to quorum. Approve from the two distinct reviewers after three minutes. Release occurs at the ten-minute deadline. In automated tests advance a controlled clock and trigger reconciliation. A same-named tag is denied before dispatch.
4. Push another release commit. Inspect the comparison to the previous successful SHA. Select inspected attempts in the environment pending list before triggering another arrival. Submit the selection and verify the new arrival remains undecided. Remove a voter's eligibility during a hold and check quorum again. Reject one attempt and send a later approval. The rejection remains terminal. Change policy or delete the target on other holds and verify stale review forms cannot release them.
5. Intentionally fail a released job with `exit 1`; rerun from the run page. Redeploy a prior successful revision. Both have a distinct attempt, current policy, new hold interval and empty review history. Cancel a fresh hold, then try its old inspection link. Repeat concurrent final decisions in an integration test and assert a single release. Simulate an audit write failure and verify no task or scoped values are returned.
6. Filter the audit log by `actions:environment`. Reconstruct configuration changes, unsuccessful and successful attempts, actors, decisions, workflow, commit, timestamps, hold duration and result from records alone, including after environment deletion. On a disposable audit fixture, alter a middle record and remove the final record separately. Verification against the independent checkpoint detects both.

## Shared environments (1.29)

1. Grant two member repositories access to an organization-owned production definition. Check that a repository admin cannot override its values or rules locally. Revoke a grant while a job is held and verify the attempt closes.
2. Configure the external gate to POST to an allowed test HTTPS receiver. Hold jobs in both repositories. Check the [wire contract](contracts/interfaces.md) against the captured request. Return a decision using the first request's service credential, exact identity and request ID. Only that job's external requirement clears. Test wrong credentials, expired requests, duplicate delivery, a callback addressed to the other attempt, a redirect to a forbidden destination and an unavailable receiver. Inspect the held reason and confirm no unintended release.
3. As instance admin, select the remaining eligible attempt, confirm and give an incident reason. Check paginated history for exact waived gates, actor, revision and outcome. Repeat as a repository admin and on a denied branch. Neither can release the job. Confirm audit permissions protect history even for readers who can view the workflow.

## Regression and acceptance

```sh
make test-integration#TestAPIActionsWorkflowRun
make test-integration#TestAPIActionsRerunWorkflowRun
make test-integration#TestAPIActionsRunner
make test-integration
make test-migration
make generate-swagger
make swagger-validate
```

The first three commands exercise existing Actions behavior. Include the new runner, review and external-gate scenarios in the integration suite. Use the supported database matrix for release races and migrations. Use deterministic runner polls and clock advancement for timer assertions.

For the pilot, divide production starts that passed a configured gate by all production starts in participating repositories (target at least 99%). Check every protected start for complete gate or override evidence and every held attempt for a measurable duration. Sample audit-only reconstructions must identify the change, people, times and result. Give five reviewers an unseen change and record how many independently identify it and decide the intended attempt. At least four must succeed.

## Witness configuration

Build the independent service with `go build ./contrib/environment-witness`. On the witness host, run the binary with `-listen`, `-cert`, `-key`, `-database` and `-token-file`. Give the service exclusive write access to its checkpoint database. Configure Gitea with the HTTPS base URL and a protected file containing the same bearer token. In the audit key directory, store at least 32 random bytes in a file named for the key version. Retain that file when rotating to a new version.

| Actions setting | Value |
| --- | --- |
| `ENVIRONMENTS` | Defaults to `false`. Drain older scheduler and runner-serving nodes before enabling. |
| `ENVIRONMENT_WITNESS_URL` | HTTPS base URL of the separately administered witness. |
| `ENVIRONMENT_WITNESS_TOKEN_FILE` | Path to the witness bearer token file. |
| `ENVIRONMENT_AUDIT_KEY_DIR` | Directory containing versioned authentication keys. |
| `ENVIRONMENT_AUDIT_KEY_VERSION` | Filename of the current key in that directory. |

## Pilot evidence status

The automated runner isolation test checks the marker in the ordinary sibling's payload and in the authorized deployment's payload. The review and window tests exercise approval independence, stale submissions, typed refs and the persisted deadline. The witness recovery test checks alteration, truncation and interrupted publication. These are controlled fixtures. No participating production repositories or human reviewers were available for measuring the SC-002 production proportion or the SC-005 five-person exercise.

| Acceptance check | Observed in the disposable instance |
| --- | --- |
| SC-001 | The ordinary runner payload contained the repository marker. The witnessed deployment received the environment marker. Polls during the witness outage and for the disabled and fork cases returned no deployment payload. |
| SC-002 | The inspection tests recorded distinct votes, refused self-approval and stale identities, and kept the job held below quorum. The override test recorded the administrator and reason. The production-start denominator requires participating repositories. |
| SC-003 | A ten-minute hold stayed closed at 599 seconds and released at 600 seconds. A policy change opened a fresh five-minute hold. |
| SC-004 | Repository-scoped export retained the deployment SHA, no-rule release, configuration operations and deletion after disablement. The marker value was absent. |
| SC-005 | The browser selected a frozen attempt while a second arrived and displayed the per-row result. A separate case compared a new revision with a runner-confirmed successful deployment. Five independent human decisions remain outstanding. |

The focused Actions browser suite passed all 15 cases across Chromium, Firefox and WebKit with a separately running HTTPS witness. Migration and Actions concurrency checks ran on SQLite, PostgreSQL, MySQL and SQL Server. PostgreSQL used the repository's MinIO configuration. The MySQL run used the database issue indexer and the SQL Server run used local attachment storage in disposable configurations.
