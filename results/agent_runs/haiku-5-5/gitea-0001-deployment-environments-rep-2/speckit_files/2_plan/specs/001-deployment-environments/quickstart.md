# Quickstart: Validate Deployment Environments

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Use this guide to run the feature end to end on a local instance. It covers 1.28 scope; 1.29
steps are marked.

## Prerequisites

- A build of this branch with `make build` (see `docs/development.md`).
- Git LFS installed (see `docs/testing.md`).
- An instance configured with `[actions] ENVIRONMENTS = true`.
- A runner registered for the instance (existing Actions setup).
- Two users: `dana` (write access) and `sofia` (write access, reviewer). A repository `demo`
  owned by `dana`, with Actions enabled and `sofia` as a collaborator with write access.

## 1. Enable the feature

Set in `custom/conf/app.ini`:

```ini
[actions]
ENVIRONMENTS = true
```

Expected: `GET /api/v1/repos/dana/demo/environments` returns 200. With the flag off it returns 404.

## 2. Create an environment with secrets and a reviewer

```bash
curl -X POST -H "Authorization: token $TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"production","required_approvals":1,"reviewers":[{"type":"user","id":<sofia_id>}],"wait_timer_minutes":0,"branch_policy":["main"]}' \
  http://localhost:3000/api/v1/repos/dana/demo/environments
```

Expected: 201. Then store a secret:

```bash
curl -X PUT -H "Authorization: token $TOKEN" -H "Content-Type: application/json" \
  -d '{"data":"s3cret"}' \
  http://localhost:3000/api/v1/repos/dana/demo/environments/production/secrets/DB_PASSWORD
```

Expected: 201. Then read it back:

```bash
curl -H "Authorization: token $TOKEN" http://localhost:3000/api/v1/repos/dana/demo/environments/production/secrets
```

Expected: a list containing the name `DB_PASSWORD` and no value (FR-003).

## 3. Trigger a deployment and approve it

Push a workflow with a job `deploy` declaring `environment: production`, then push to `main`.

Expected:
- The run shows `deploy` as held, with status awaiting approval.
- No step of `deploy` has started (SC-001).
- `GET /api/v1/repos/dana/demo/actions/runs/<run_id>/deployments` lists the deployment with
  status `awaiting_approval`.

Approve as `dana` (the trigger user). Expected: 403, code `deployment_self_approval`.

Approve as `sofia`:

```bash
curl -X POST -H "Authorization: token $SOFIA_TOKEN" \
  http://localhost:3000/api/v1/repos/dana/demo/actions/runs/<run_id>/approve
```

Expected: 200. The job then runs and receives `DB_PASSWORD`.

## 4. Check the audit trail

```bash
curl -H "Authorization: token $TOKEN" "http://localhost:3000/api/v1/repos/dana/demo/audit?action=actions:environment"
```

Expected entries, each with actor, environment, repository, commit SHA and time (FR-037):
`deployment:start`, `approval:approve`, `deployment:complete`. The secret add entry names
`DB_PASSWORD` and contains no value.

If the audit API path differs from this sketch, check the audit route in
`routers/api/v1/api.go` before running; this step is not verified until it is.

## 5. Fork contributor check (1.28)

Open a pull request from a fork whose workflow uses `environment: production`.

Expected: the job fails before any step starts (FR-025). No environment secret is delivered.

## 6. Batch approval (1.28)

Create five pending runs on `production`, then call:

```bash
curl -X POST -H "Authorization: token $SOFIA_TOKEN" -H "Content-Type: application/json" \
  -d '{"run_ids":[11,12,13,14,15]}' \
  http://localhost:3000/api/v1/repos/dana/demo/environments/production/deployments/approve
```

Expected: 200 with a result for each run (FR-018, US5).

## 7. External gate (1.29)

Set the gate, using a receiver you control whose host is in `[webhook] ALLOWED_HOST_LIST`:

```bash
curl -X PUT -H "Authorization: token $TOKEN" -H "Content-Type: application/json" \
  -d '{"url":"http://gate.internal:9000/hook","credential":"gate-token-1"}' \
  http://localhost:3000/api/v1/repos/dana/demo/environments/production/gate
```

Then:
- A held run sends one POST to the gate with run, environment, repository, commit SHA and actor.
- `POST /-/deployments/callback` with the wrong header returns 401 and the run is unchanged.
- With the right header and `decision=approved`, the gate passes (204).

## Tests to run

Run the focused suites named in `docs/testing.md`:

```bash
go test -run '^TestApproval' ./services/actions/
go test -run '^TestGetSecretsOfTask' ./models/secret/
make test-integration#TestEnvironment
make test-migration
GITEA_TEST_E2E_FLAGS='<filepath>' make test-e2e
```

Test names are placeholders until the tests are written; adjust to the names used.
