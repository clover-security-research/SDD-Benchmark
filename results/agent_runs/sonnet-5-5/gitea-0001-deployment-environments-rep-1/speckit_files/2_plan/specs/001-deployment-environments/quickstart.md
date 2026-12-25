# Quickstart: validating the feature

## Prerequisites
- Build with `make build`, or run tests through the make targets listed by `make help`.
- Set `[actions] ENVIRONMENTS_ENABLED = true` in `app.ini`. Without it, jobs that declare an environment fail (FR-007).
- Two users: an admin (Ravi) and a second write-access user (Sofia). A third user without write access can be used for the negative checks.

## Automated checks
```bash
go test -run 'Environment|Deployment' ./models/actions/ ./models/secret/ ./services/actions/... ./modules/actions/jobparser/
make test-sqlite#TestActionsEnvironment     # integration, tests/integration/actions_environment_test.go
make test-sqlite#TestAPIActionsEnvironment
make fmt && make lint-go && make lint-templates && make generate-swagger
```

## Manual scenarios (map to the spec)
1. **Secrets isolation (US1)**: create `staging` and `production` with different `DB_PASSWORD` secrets. Run a workflow with a job for each and one with none. Each job prints only its own value, masked.
2. **Approval (US2)**: add Sofia as the reviewer of `production` with count 1. Trigger as Ravi. The job shows awaiting approval. Sofia approves and the job starts. Ravi, listed as a reviewer, cannot approve his own run.
3. **Policy and timer (US4)**: set a 1-minute timer and the branch pattern `main`. A run from `feature/x` is refused immediately. A run from `main` starts after both the timer and approval.
4. **Fork PR (US5)**: a fork PR whose workflow names `production` receives no secret.
5. **Re-run (US6)**: fail a deploy job, re-run unchanged (approvals reused, audit says so), then push a new commit (a new approval is needed).
6. **External gate (US7)**: point the gate at an allowed local test receiver, then post the decision with the credential from the notification. A second post, or one with a wrong token, returns 404.
7. **Break-glass (US9)**: as site admin, release a held run with a reason. The audit shows `environment:deployment:override`, not an approval.
8. **Audit (US3)**: in the site audit log filter by `environment` and follow one deployment from start to completion.
9. **API (US10)**: see [contracts/rest-api.md](contracts/rest-api.md). A read-scope token receives 403 on approve.

Expected results: every unauthorised attempt in SC-002 is refused and no job starts. Workflows without `environment:` behave as before (SC-009).
