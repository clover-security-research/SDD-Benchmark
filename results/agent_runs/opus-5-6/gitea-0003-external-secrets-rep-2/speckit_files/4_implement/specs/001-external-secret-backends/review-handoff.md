# Review Handoff: External Secret Backends

For the security review and the PR description.

## Read first

- [spec.md](spec.md), "Deviations from the PRD"
- [plan.md](plan.md), "Spec Interpretations"
- [tasks.md](tasks.md), "Decisions made while writing the tasks"

## Decisions made while implementing

| Topic | Decision |
|---|---|
| Role for tokens with a stored credential | Refused by the service and not offered in the form, because a stored credential has no role to choose |
| Invalid settings in the API | 422, like the other validation errors of the contract |
| Run page | Lists reads, tokens and failed renewals. Successful renewals and releases are only in the connection's activity |
| Tests of T009 and T054 | In `external_secrets_test.go` and `grant_test.go`, next to the tests they extend |

## Results

| Check | Result |
|---|---|
| Leak review of errors, logs, events and audit entries (T086) | Errors hold a fixed reason, the operation and the HTTP status. No backend content |
| SQLite, PostgreSQL 14, MySQL, MSSQL 2019 (T087) | Feature and migration tests pass. MySQL and MSSQL ran with the database issue indexer and local storage instead of Elasticsearch and Azurite |
| SC-007, SQLite, 50 ms per backend request | 95th percentile of the delivery: 0.22 s without references, 1.39 s with 20 |
| SC-009, 200 jobs on one connection | All delivered, at most 8 requests at once |
| Manual scenarios 1-16 with Vault 2.2.3 and the `gitea/runner` image | Pass, except as noted below |
| Search for stored values | None found |

## Not verified

- **AWS**: only tested with the imitation backend. A test with a real account is still needed before release.
- **Scenario 14, disabled connection**: with real Vault, the job ended before the lease was checked. The integration test covers it while the job runs.
- **Multi-line masking**: done by the runner. The current `gitea/runner` image masks each line, `gitea/act_runner` v0.6.1 does not.
