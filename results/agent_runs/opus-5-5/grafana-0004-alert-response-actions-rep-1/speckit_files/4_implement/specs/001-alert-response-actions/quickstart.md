# Quickstart: Validating Alert Response Actions

**Feature**: `001-alert-response-actions` | **Plan**: [plan.md](./plan.md)

This guide lists runnable scenarios that show the feature working end to end. The shapes of the requests and responses used here are in [contracts/](./contracts/). Entities and states are in [data-model.md](./data-model.md).

## Prerequisites

- The toolchain pinned by the repo: Go from `go.mod`, Node from `.nvmrc`, `pnpm install --frozen-lockfile`.
- A `grafana/alerting` module version that includes the response-link provider (research R11). Until that version is released, use a local `replace` in `go.mod`.
- A test HTTP receiver that records requests and returns configurable status codes. Any echo server works, for example `docker run -p 8085:8080 mendhak/http-https-echo`, or a 30-line Go `httptest` server.
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  alertingResponseActions = true

  [unified_alerting.response_actions]
  enabled = true
  max_executions_per_minute = 60
  ```

Run:

```bash
make run          # backend on http://localhost:3000 (admin/admin)
pnpm start        # frontend dev server
```

## Automated test suites

| Area | Command | Covers |
|---|---|---|
| Domain, template rendering and escaping, signer | `go test ./pkg/services/ngalert/responseactions/... ./pkg/services/ngalert/models/...` | FR-003/004 escaping table tests; sign/verify/tamper (SC-007); redaction (SC-006) |
| Store, exactly-once, quorum | `go test -run 'TestIntegrationResponseActions' ./pkg/services/ngalert/store/responseactions/...` (SQLite), and `make devenv sources=postgres_tests,mysql_tests` + `make test-go-integration-postgres` / `-mysql` | Unique episode insert; concurrent approvals; CAS transitions (SC-002, SC-005) |
| API and authorization | `go test -run 'TestIntegrationResponseActions' ./pkg/tests/api/alerting/...` | Viewer vs Editor vs Admin; folder filtering; respond endpoint |
| Rule paths | `go test -run 'ResponseActions' ./pkg/services/ngalert/api/... ./pkg/services/provisioning/alerting/... ./pkg/registry/apps/alerting/rules/...` | Round-trip in ruler, provisioning, file, export/HCL and the app kind |
| HA | `go test -run 'TestIntegrationResponseActionsHA' ./pkg/services/ngalert/...` | 3 schedulers sharing one DB; 1,000 episodes; restarts injected (SC-002) |
| Frontend | `pnpm exec jest --no-watch public/app/features/alerting/unified/response-actions public/app/features/alerting/unified/components/rule-editor` | Library, editor step, run page, curl export, respond page |
| E2E | `pnpm e2e:playwright e2e-playwright/alerting-suite/response-actions.spec.ts` | Stories 1–4 golden paths |
| Lint | `make lint-go`, `pnpm lint`, `pnpm typecheck` | |

Go tests must use `testing/synctest` for backoff, expiry and sweeper timing, not sleeps (AGENTS.md).

## Manual validation scenarios

### S1 – Automatic HTTP action runs once per episode (Story 1, FR-014/015)
1. Create an HTTP action through **Alerting → Actions → New action**:
   - Set the URL to `http://localhost:8085/launch/{{ .Labels.host }}`.
   - Mark an `Authorization` header as secure.
   - Use the body `{"host":"{{ .Labels.host }}"}`.
2. Press **Test** with sample labels `host=ing-3`.
   - **Expect**: the rendered request is shown with `Authorization: [REDACTED]`, together with the receiver's response.
3. Attach the action in **Automatic** mode to a rule that fires for two `host` values.
   - **Expect**: the receiver gets exactly 2 requests. Each rule's **Runs** tab shows 2 `succeeded` runs with `trigger=automatic`.
4. Let the rule keep firing for 5 evaluations.
   - **Expect**: no new runs.
5. Resolve and re-fire one instance.
   - **Expect**: exactly one new run.
6. Set the receiver to return 503.
   - **Expect**: the run shows 3 attempts and `failed`.

### S2 – HA exactly-once (FR-015, SC-002)
1. Start 3 Grafana processes on one MySQL or Postgres database with `[unified_alerting] ha_peers` configured and `ha_single_node_evaluation = false`. Use the `devenv` HA blocks.
2. Repeat S1 step 3.
   - **Expect**: the receiver gets one request per instance.
   - **Expect**: `SELECT COUNT(*) FROM alert_action_run GROUP BY rule_uid, instance_fingerprint, episode_at` returns all 1s.

### S3 – Run record and redaction (Story 2, SC-006)
1. Make the receiver return 400 and trigger a run.
2. Open the run as an Editor, and again as a Viewer with folder read access.
   - **Expect**: both see the request, the status, the headers and at most 4 KiB of body.
3. Click **Copy as curl**.
   - **Expect**: the secure header shows a placeholder. The command reproduces the 400.
4. Search the server logs and `/metrics` for the secret value.
   - **Expect**: no matches.
5. As a user without access to the folder, call `GET /api/v1/ngalert/runs/{uid}`.
   - **Expect**: 404. The run is also missing from `/alerting/runs`.

### S4 – Approval quorum (Story 3, FR-019–025)
1. Create an action with **Requires approval**, quorum 2. Attach it in Manual mode.
2. As user A (Editor), choose **Run action** on the firing instance and confirm.
   - **Expect**: the run is `pending_approval` and nothing has been sent.
3. Approve as A.
   - **Expect**: 403 "requester cannot approve".
4. Approve as B, then approve as B again.
   - **Expect**: the second approval shows "Already approved by you", and the count stays at 1.
5. Approve as C.
   - **Expect**: the action executes once, and C sees the response.
6. Concurrency check: run two approvals in parallel with `curl` (users B and C) against two replicas.
   - **Expect**: exactly one execution.
7. Create another pending run, then edit the action.
   - **Expect**: the run moves to `expired` with reason `action_changed`.
8. Expiry: covered by the `synctest` test that advances time by 2h.

### S5 – Chat links without an account (Story 4, FR-027–034, SC-003/007)
1. Point a rule that has an attachment at a webhook contact point that targets the receiver.
   - **Expect**: each alert in the payload carries `responseLinks` with the keys from [contracts/response-links.md §2](./contracts/response-links.md).
2. Open `silence_4h` in a private window.
   - **Expect**: a confirmation page with the matchers, a 4h duration and an empty name field. **Nothing is created yet** (check `GET /api/alertmanager/grafana/api/v2/silences`).
3. Press **Confirm** with name "Jonas".
   - **Expect**: a silence exists, created by `via response link (unverified: Jonas)`.
4. Confirm again.
   - **Expect**: `silence_exists`, and still only one silence.
5. Tamper with any byte of the token, or decode it, change `duration` to `999h` and re-encode it.
   - **Expect**: `invalid_signature`.
6. Turn off **Response links** in the Alerting settings.
   - **Expect**: the old link is refused with `links_disabled`, and new notifications have no `responseLinks`.
7. Run a short loop of more than 10 POSTs from one IP.
   - **Expect**: 429.
8. Repeat step 1 with Slack (an incoming-webhook URL to a test workspace), Teams and email (use the `devenv` `smtp` block / MailHog).
   - **Expect**: the buttons are visible.

### S6 – Grafana actions and identity (Story 5, FR-007–009)
1. Attach *Create silence*, *Add annotation* and *Pause rule* actions to rule R1 and let it fire.
   - **Expect**: the silence matches only R1's instance, the annotation is on R1, and only R1 is paused. Each is attributed to `grafana-alerting-actions`.
2. Check **Administration → Service accounts**.
   - **Expect**: `grafana-alerting-actions` has role None.
3. As an Editor, try to create a *Grafana API request* action.
   - **Expect**: 403.
4. As an Admin, create one that calls `GET /api/folders`.
   - **Expect**: it fails with 403 from Grafana until the Admin grants the service account the Viewer role.
5. Delete the author of the R1 actions and re-fire R1.
   - **Expect**: the actions still run.

### S7 – Template button and limits (Stories 6–7)
1. Add `{{ responseLink . "silence" "scope" "labels" "matchers" (printf "region=%s" .Labels.region) "duration" "8h" }}` to a template and preview it.
   - **Expect**: a preview link that the respond page labels "cannot be used".
2. Change the matchers so they no longer match the alert.
   - **Expect**: `[invalid response link: ...]` is rendered.
3. Set `max_executions_per_minute = 2` and fire 5 instances.
   - **Expect**: 2 `succeeded` and 3 `failed` runs with reason `rate_limited`.
4. Create an action with the URL `http://169.254.169.254/latest/meta-data`.
   - **Expect**: Test fails with "destination not allowed".
5. Turn off the feature toggle.
   - **Expect**: no Actions or Runs navigation, the API returns 404, and rules keep their `responseActions` field in exports.

## Done when
- All automated suites above pass on SQLite, MySQL and Postgres.
- Scenarios S1–S7 behave as expected.
- SC-002 and SC-005 hold in the HA test, with no duplicate or early executions.

## Validation results

Recorded on 2026-12-12 from the automated equivalents of each scenario. Integration suites ran on SQLite only; MySQL and Postgres were not available in this environment.

| Scenario | Result | Evidence |
|----------|--------|----------|
| S1 – automatic run once per episode | Pass | `TestIntegrationResponseActionsRuns` (one run across repeated evaluations), `TestDispatcher_*` |
| S2 – HA exactly-once | Pass | `TestIntegrationResponseActionsHA`: 3 instances, 1,000 episodes, one restart; 0 duplicate and 0 missing runs |
| S3 – run record and redaction | Pass | `TestIntegrationResponseActionsRuns`, `TestIntegrationResponseActionsSecrets` (sentinel absent from API responses and `/metrics`), `TestExecutor_SecretsNeverReachLogsOrStoredRuns` |
| S4 – approval quorum | Pass | `TestIntegrationResponseActionsManualRuns`, `TestApprove_*`, `TestSweep_ExpiresPendingApprovals` |
| S5 – chat links without an account | Pass for the respond endpoint | `TestIntegrationResponseActionsRespond`, `respond/handler_test.go`. Buttons in Slack, Teams and email need the upstream `grafana/alerting` change (tasks T005/T095) |
| S6 – Grafana actions and identity | Pass | `TestIntegrationResponseActionsGrafanaOperations`, `grafanaops_test.go`, `TestIntegrationResponseActionsIdentity` |
| S7 – template button and limits | Steps 3–5 pass; steps 1–2 blocked | Rate cap: `TestExecutor_RateCapFailsExcessRuns`. Metadata IP: `httpexec` policy tests. Feature off: `TestIntegrationResponseActionsFeatureOff`. The `responseLink` template function needs T005 (tasks T116/T118) |

Known open item: `TestOSSMigrationIDsGolden` fails until a maintainer reviews the new migrations and regenerates `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` with `-update-golden`.
