# Quickstart: Validating Deployment Environments

This guide shows how to prove the feature works end to end. Behaviour details are in [contracts/](contracts/) and [data-model.md](data-model.md).

## Prerequisites

- Build from source as described in [docs/build-setup.md](../../docs/build-setup.md) and [docs/development.md](../../docs/development.md). Git LFS is needed for integration tests.
- In `custom/conf/app.ini`:

  ```ini
  [actions]
  ENABLED = true
  ENABLE_ENVIRONMENTS = true
  [audit]
  RECORD_OUTPUT = database
  ```

- For manual runs: a registered runner (`gitea-runner`), plus three users: `ravi` (repo admin), `dana` (write), and `sofia` (read-only collaborator, or a member of a `release-managers` team with read access).

## Automated validation

Each command runs only the tests that cover one area.

| Area | Command | Proves |
|------|---------|--------|
| Parser keeps `environment` | `go test -run '^TestParseEnvironment' ./modules/actions/jobparser/` | Payload round-trip; scalar and mapping forms |
| Branch/tag policy matcher | `go test -run '^TestEnvironmentRefPolicy' ./services/actions/` | `refs/pull/*` and pull-request events never match; glob for tags (FR-022, FR-023) |
| Reviewer eligibility & self-review | `go test -run '^TestDeploymentReviewEligibility' ./services/actions/` | Listed-only, read access, triggering and rerun user excluded, re-check at release (FR-016, FR-017, FR-012) |
| Release exactly once | `go test -run '^TestReleaseDeploymentOnce' ./services/actions/` | Concurrent approvals → one `Blocked→Waiting` (FR-011) |
| Gate token | `go test -run '^TestDeploymentGateDecision' ./services/actions/` | Wrong, used, expired and cross-deployment tokens are refused (FR-028) |
| Validation | `go test -run '^TestValidateEnvironment' ./services/actions/` | Required count vs. reviewers, URL scheme, name rules (FR-015) |
| Migration | `make test-migration` | New tables are created |
| End-to-end gating with mock runner | `make 'test-integration#TestActionsEnvironment'` | Stories 1–3 and 8 |
| API | `make 'test-integration#TestAPIActionsEnvironment'` | Story 9, scopes and eligibility parity (FR-038) |
| Gate callback | `make 'test-integration#TestActionsDeploymentGate'` | Story 5 with an `httptest` receiver allowed by `ALLOWED_HOST_LIST = loopback` |
| Audit | `make 'test-integration#TestActionsEnvironmentAudit'` | `actions:environment` filter returns the full lifecycle (Story 4) |
| UI review panel | `GITEA_TEST_E2E_FLAGS='tests/e2e/actions-environments.test.ts' make test-e2e` | Approve from the run page in 2 clicks (SC-006) |

Lint after changes: `make fmt lint-go lint-js lint-templates`, `make generate-swagger swagger-check`.

## Manual scenarios

Use the workflow below in `.gitea/workflows/deploy.yml`:

```yaml
on: [push, workflow_dispatch]
jobs:
  build:     { runs-on: ubuntu-latest, steps: [ { run: "echo build" } ] }
  plain:     { runs-on: ubuntu-latest, steps: [ { run: 'echo "db=${{ secrets.DB_PASSWORD }}" | sha256sum' } ] }
  staging:   { needs: build, runs-on: ubuntu-latest, environment: staging,    steps: [ { run: 'echo "${{ secrets.DB_PASSWORD }}" | sha256sum' } ] }
  prod:      { needs: build, runs-on: ubuntu-latest, environment: production, steps: [ { run: 'echo "${{ secrets.DB_PASSWORD }}" | sha256sum' } ] }
```

1. **Secret isolation (Story 1)**: As `ravi`, create the `staging` (secret `DB_PASSWORD=s1`) and `production` (secret `DB_PASSWORD=p1`) environments. Leave production without rules. Push. **Expect** the hashes to differ: `staging` matches `sha256("s1\n")`, `prod` matches `sha256("p1\n")`, and `plain` gets the repository secret or an empty value. Rename one job's environment to `nope` and push again. **Expect** "Environment "nope" not found", and no environment named `nope` is created.
2. **Required reviewer (Story 2)**: Set production to 1 approval from `sofia`, with "Prevent self-review" on. Push as `dana`. **Expect** `prod` to show "Waiting for review: production", no runner to pick it up, and `sofia` to receive an email. As `dana`, the Approve button is missing and `POST …/pending_deployments` returns `skipped/self_review`. As `sofia`, open the email link and click Approve. **Expect** the job to start within 30 seconds and the deployment history to show sofia, the time and the SHA.
3. **Branch policy and timer (Story 3)**: Add policy `branch: main` and a 1-minute wait timer. Push to `feature/x`. **Expect** an immediate failure "Branch or tag refs/heads/feature/x is not allowed…" with no approval request. Push to `main` and approve straight away. **Expect** the start to come at least 60 seconds after the hold began.
4. **Rerun (Story 8)**: Make `prod` fail (`exit 1`), approve it, then rerun it. **Expect** it to be held again, with the review panel listing the earlier approval for the same commit.
5. **Audit (Story 4)**: Open Site Administration → Audit logs and filter by `actions:environment`. **Expect** create, secret add, hold, approve, start and complete entries, each with the actor, environment, repository, run, job and commit, and no secret values.
6. **Gate (Story 5)**: Set the gate URL to a local receiver (for example `python3 -m http.server`-style logger) allowed by `[security] ALLOWED_HOST_LIST`. Trigger a deploy and copy `decision.token` from the received body. Then:
   - `curl -X POST -H "Authorization: Bearer wrong" …/api/v1/actions/deployment-gates/decision -d '{"state":"approved"}'` → 404, and the job stays held.
   - The same request with the real token → 204, and the job proceeds.
   - Replaying the real token → 404.
   - Set a gate URL of `http://127.0.0.1:1/` without allowing it → saving is refused.
7. **Break-glass (Story 7)**: With a held deployment, log in as an instance admin. **Expect** "Bypass protection rules" to be visible. An empty reason is refused. With a reason, the job proceeds and the run page shows a red label. As `ravi`, who is not an instance admin, the button is not shown and the route returns 404.
8. **Feature off**: Set `ENABLE_ENVIRONMENTS = false` and restart. **Expect** the environment pages and API to return 404, and jobs with `environment:` to run without environment secrets.
