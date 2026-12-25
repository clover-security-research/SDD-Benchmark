# Quickstart: Validate Deployment Environments

Contracts: [API](./contracts/api.md), [web](./contracts/web-ui.md), [workflow and config](./contracts/workflow-and-config.md), [audit](./contracts/audit-events.md), [gate](./contracts/external-gate.md). States and rules: [data-model.md](./data-model.md).

## Prerequisites

1. Build with `make build`.
2. Configure and start:

   ```ini
   [actions]
   ENVIRONMENTS = true
   [audit]
   RECORD_OUTPUT = database
   ```

3. Register a runner.
4. Create an organisation repository and these users:

   | User | Access |
   |---|---|
   | ravi | repository admin |
   | dana | write |
   | sofia | team `release`, write access to Actions only |
   | root | instance admin |

5. Add `.gitea/workflows/deploy.yml` on `main`:

   ```yaml
   on: [push, workflow_dispatch]
   jobs:
     build:
       runs-on: ubuntu-latest
       steps:
         - run: test -z "${{ secrets.DB_PASSWORD }}"
     production:
       needs: build
       runs-on: ubuntu-latest
       environment: production
       steps:
         - run: test -n "${{ secrets.DB_PASSWORD }}"
   ```

## Automated checks

```bash
go test ./models/actions/ ./models/audit/ ./models/secret/ ./services/actions/ ./services/audit/ ./modules/actions/jobparser/
make test-integration#TestActionsEnvironment
make test-integration#TestActionsDeployment
make test-integration#TestAPIRepoEnvironment
GITEA_TEST_E2E_FLAGS='tests/e2e/environments.test.ts' make test-e2e
make test-migration
make swagger-check lint-go lint-js lint-templates
```

Run the integration tests on PostgreSQL and MySQL as well for the concurrent decision cases.

## First release scenarios [1.28]

| # | Do | Expect |
|---|---|---|
| 1 | Push before `production` exists | `build` succeeds; `production` fails with the "does not exist" message; no environment appears |
| 2 | As ravi, create `production` with secret `DB_PASSWORD` and no rules | warning about missing rules |
| 3 | As dana, open the environment settings, then try the API | refused both times |
| 4 | As ravi, require one approval from `release`. As dana, push | `build` finishes; `production` waits for approval; sofia is notified; no task exists for the held job |
| 5 | As dana, try to approve (also after ravi adds dana as reviewer) | refused; as a reviewer, the attempt is in the audit log |
| 6 | As sofia, open the review page | commit, ref, initiator and workflow shown; no commit messages, because sofia cannot read code |
| 7 | As sofia, approve | job starts and passes; page shows sofia as approver |
| 8 | Push again; as sofia, reject | job fails without starting; a later approval has no effect |
| 9 | Start three runs, one dispatched by sofia; as sofia, select all three on the environment page or in the API, and approve | two released, one refused with `initiator` |
| 10 | Open a fork pull request that declares `production`; approve the fork run, then the deployment | the job sees an empty `DB_PASSWORD` |
| 11 | Allow only branch `main`; dispatch from `feature/x`, and from a tag named `main` | both fail at once; nobody is notified |
| 12 | Add a 2-minute timer; approve after 30 seconds; restart the server | job starts about 2 minutes after it was first held |
| 13 | Approve a deployment whose job fails; re-run only that job | starts without approval; audit log links the original approval |
| 14 | Re-run all jobs, or re-run after a rule change or a success | held again |
| 15 | Cancel a run with a held deployment | deployment is cancelled |
| 16 | Delete the run and sofia's account; filter the audit log by `actions:environment` | complete history with names |
| 17 | Set `ENVIRONMENTS = false` and restart; push | `production` fails; a repository without environments behaves as before |
| 18 | Set `RECORD_OUTPUT = disabled` with `ENVIRONMENTS = true` | startup error; feature shown as inactive |

### Audit chain

```bash
gitea admin audit verify        # exit 0, prints a checkpoint
```

On a copy of the database, change one `actions:environment` row, delete one from the middle, delete the newest one, and swap two sequence numbers. Each must give exit code 1 and name the position. Normal pruning must still give exit code 0.

## Second release scenarios [1.29]

| # | Do | Expect |
|---|---|---|
| 19 | Set a gate address in a blocked range | refused when saved |
| 20 | Answer with a wrong token, a token of another deployment, and a used token | `404` each time with the same body; deployment stays held |
| 21 | Answer correctly while a reviewer is still required | stays held |
| 22 | Stop the test service and trigger a deployment | failed delivery shown; never released |
| 23 | Break-glass as ravi, and as root without a reason | refused |
| 24 | Break-glass as root with a reason | only that deployment starts; shown as bypass; reviewers and repository admins notified |
| 25 | Define `production` in the organisation, then also in one repository | the repository uses only its own; the other repository inherits |

## Success criteria needing measurement

- **SC-005 and SC-007**: time a person who has not used the feature.
- **SC-006**: compare `released_unix` with the time the last rule was met, for at least 100 timer deployments.
- **SC-010**: `released_unix - held_unix` gives the time held.
