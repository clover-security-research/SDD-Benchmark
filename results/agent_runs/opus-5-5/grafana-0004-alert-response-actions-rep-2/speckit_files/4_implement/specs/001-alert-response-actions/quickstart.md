# Quickstart: Validating Alert Response Actions

**Feature**: `001-alert-response-actions` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. It runs each user story's independent test against a local build. Request and response shapes are in [contracts/](./contracts/), and fields are in [data-model.md](./data-model.md). This guide does not repeat them.

## Prerequisites

- Go (version from `go.mod`), Node (version from `.nvmrc`) and pnpm, as described in `AGENTS.md`.
- `pnpm install --frozen-lockfile`.
- A throwaway HTTP echo target that records requests, for example `docker run --rm -p 8099:8080 mendhak/http-https-echo`. Any echo server works.
- A second org user for approvals. Create users `editor1` (Editor), `viewer1` (Viewer), `lead1` and `lead2` (Editor plus the `fixed:alerting.actions:approver` role).

## Setup

1. Enable the feature in `conf/custom.ini`:

   ```ini
   [feature_toggles]
   alertingResponseActions = true

   [unified_alerting.response_actions]
   # the echo target runs on localhost, which the default destination policy blocks
   outbound_allowed_cidrs = 127.0.0.1/32
   max_executions_per_minute = 60
   ```

2. Start the backend and the frontend: `make run` and `pnpm start`. Open `http://localhost:3000` and log in as admin/admin.
3. Create a test rule that you can make fire on demand. For example, use a TestData query in the folder *Ops* with condition `A > 0` and `for: 0s`, labels `host=ingest-07`, and annotation `summary=lag`.

## Scenario 1: Automatic HTTP action, exactly once (US1, FR-011)

1. **Alerting → Response actions → New action → HTTP request**:
   - Method `POST`.
   - URL `http://127.0.0.1:8099/launch/{{ .Labels.host }}`.
   - A secure header `Authorization: Bearer test-secret`.
   - JSON body `{"target_host":"{{ .Labels.host }}","summary":"{{ .Annotations.summary }}"}`.
2. Press **Test** and pick the test rule's instance. **Expected**: the status, headers and body from the echo server. The echo log shows `/launch/ingest-07` and the JSON body.
3. Reload the action, or call `GET /api/v1/alerting/response-actions/actions/{uid}`. **Expected**: `Authorization` shows `"secure": true` and no value.
4. Edit the rule → **Response actions** step → add the action in **Automatic** mode → save.
5. Make the rule fire. **Expected**: exactly one request at the echo server per instance. The run appears on the instance timeline and on the rule's **Runs** tab with state `succeeded`.
6. Wait several more evaluations. **Expected**: no additional requests.
7. Resolve the rule, then make it fire again. **Expected**: one new run.

**HA check (SC-001)**: run the automated HA test:

```bash
go test -run TestResponseActions_HA_ExactlyOnce ./pkg/services/ngalert/responseactions/...
```

It runs 3 schedulers against one database for 1,000 episodes. **Expected**: PASS, with 0 duplicates and 0 misses.

## Scenario 2: Silence from a notification without an account (US2)

1. Create a **Webhook** contact point pointing at the echo server (`http://127.0.0.1:8099/hook`) and route the test rule to it.
2. Make the rule fire. **Expected**: the webhook payload's `alerts[0].responseLinks` contains `acknowledge`, `silence_1h`, `silence_4h` and `silence_24h` ([contracts/notification-payloads.md](./contracts/notification-payloads.md)).
3. Open the `silence_4h` URL in a private browser window (not logged in). **Expected**: a confirmation page. No silence exists yet.
4. Enter the name "Jonas" and press **Confirm**. **Expected**: "Silenced until …". **Alerting → Silences** shows a 4-hour silence matching the instance labels, created by `response-link`, with "name (unverified): Jonas" in the comment.
5. Open the same link again and confirm. **Expected**: "already silenced" with the same silence ID. No second silence is created.
6. Tamper test: change one character of the token's payload segment and open it. **Expected**: "This link is no longer valid".
7. As org admin, turn response links off (**Alerting → Settings → Response actions**). Open any link. **Expected**: refused ("turned off for this organization"). New notifications carry no `responseLinks`.

## Scenario 3: Manual run and permission boundary (US3)

1. Attach a second action in **Manual** mode, with URL `http://127.0.0.1:8099/drain/{{ .Labels.service }}`.
2. As `editor1`, open the firing instance and choose **Run action → Drain**. **Expected**: a run with trigger `manual` and requester `editor1`.
3. As `viewer1`, open the same instance. **Expected**: past runs are visible and **Run action** is absent. Calling `POST /api/v1/alerting/response-actions/runs` directly returns `403`.

## Scenario 4: Two-person approval (US4)

1. Edit the manual action: **Requires approval**, quorum **2**.
2. As `editor1`, run it. **Expected**: the state is `pending_approval` and the echo server receives nothing.
3. As `editor1`, approve. **Expected**: `403` (self-approval).
4. As `lead1`, approve, and then approve again. **Expected**: "1 of 2", then "Already approved by you". The count stays at 1.
5. Edit the action's URL while the run is pending.
6. As `lead2`, approve. **Expected**: the run executes once, against the **original** URL. The result is shown on `lead2`'s page.
7. Concurrency check:

   ```bash
   go test -run 'TestIntegrationResponseActionApprovals_Concurrent' ./pkg/services/ngalert/store/...
   ```

   **Expected**: PASS on SQLite. With `make devenv sources=postgres_tests,mysql_tests`, also run `make test-go-integration-postgres` and the MySQL equivalent.
8. Expiry is covered by a `synctest`-based unit test:

   ```bash
   go test -run TestApprovalExpiry ./pkg/services/ngalert/responseactions/...
   ```

## Scenario 5: Debugging a failed run (US5)

1. Point an action at `http://127.0.0.1:8099/status/400` (or any path your echo server answers with 400). Run it.
2. Open the run as `editor1` and as `viewer1`. **Expected**: the method, final URL, headers (`Authorization: [REDACTED]`), body, response status 400, response headers, response body (≤ 4 KiB, with a truncation marker when longer), duration and error.
3. **Copy as curl**. **Expected**: the command contains `$GRAFANA_SECURE_AUTHORIZATION` instead of the secret. Running it with that variable exported reproduces the request.
4. Search the server log for `test-secret`. **Expected**: no matches.

## Scenario 6: Grafana actions identity (US6)

1. As admin, create a **Grafana → Add annotation** action and attach it in Automatic mode.
2. Fire the rule. **Expected**: an annotation exists, and it was created by the *Alerting actions* service identity.
3. As `editor1` (not admin), try to create a **Grafana API request** action. **Expected**: `403`.
4. As admin, create a Grafana API request action for `POST /api/serviceaccounts` and test it. **Expected**: the run fails with `operation_restricted`.

## Scenario 7: Operator controls (US7)

- Set `max_executions_per_minute = 1` and fire two instances in the same minute. **Expected**: the second run is `failed` with `rate_limited`.
- Remove `outbound_allowed_cidrs` and test the action that targets `127.0.0.1`. **Expected**: `destination not allowed`, and the echo server receives nothing.
- Turn off the feature toggle and restart. **Expected**: no Response actions nav, rule-editor step or buttons. Response-actions API routes return `404`. Rule exports still contain `response_actions`.

## Automated suites

```bash
# Backend unit tests (renderer, policy, signer, masking, retries, quorum)
go test ./pkg/services/ngalert/responseactions/...
# Store and migration integration tests (SQL matrix in CI)
go test -run 'TestIntegrationResponseAction' ./pkg/services/ngalert/store/...
# API permission and redaction tests
go test -run 'TestIntegrationResponseActions' ./pkg/tests/api/alerting/...
# Round-trip of attachments through every rule format
go test -run 'ResponseActions' ./pkg/services/ngalert/api/... ./pkg/services/provisioning/alerting/...
# Frontend
pnpm exec jest --no-watch public/app/features/alerting/unified/components/response-actions public/app/features/alerting/unified/components/rule-editor/ResponseActionsStep
# E2E
pnpm e2e:playwright e2e-playwright/alerting-suite/response-actions.spec.ts
# Lint and typecheck
make lint-go && pnpm lint && pnpm typecheck
```

**Expected**: everything passes. Any failure blocks the corresponding PR.

## Deviations recorded during implementation

The scenarios were validated through the automated suites above rather than a manual walk-through
against a running build. The following deviations from this guide apply:

- **Scenario 2 (notification buttons)**: response buttons and the `responseLink` template function
  depend on changes to the external `github.com/grafana/alerting` module (tasks T063–T066), which
  cannot be made in this repository. The Grafana side is complete: the `__response_actions__`
  annotation is added to alerts, `links.Provider` builds buttons and signs links (it is exposed as
  `AlertNG.ResponseLinkProvider`), and the public `inspect`/`confirm` endpoints and the
  `/alerting/respond` page work with any signed token. Until the module is bumped and the provider is
  passed into the Alertmanager options (T077) and the email templates render `.ResponseButtons`
  (T083), notifications do not contain response buttons. `TestIntegrationResponseLinksAPI` signs
  tokens with the provider directly to cover the rest of the flow.
- **Scenario 1 (exactly once)**: covered by `TestIntegrationResponseActions_HA_ExactlyOnce`
  (three replicas sharing one database, 1,000 episodes), named `TestIntegration*` because it needs
  the SQL store.
- **Scenario 6 (identity)**: the identity is a per-org service account named
  `extsvc-grafana-alerting-actions`, created through `serviceaccounts.Service` with its role managed
  by `accesscontrol.Service.SaveExternalServiceRole`, instead of
  `ExtSvcAccountsService.ManageExtSvcAccount`, which is only available behind the
  `externalServiceAccounts` toggle. Built-in operations run with an in-process requester that carries
  the identity's permissions; Grafana API requests use a short-lived token of that service account.
- **Scenario 6 (redirects)**: Grafana API request actions do not follow redirects, because a redirect
  target would bypass the API path deny list.
- **Local test runs**: the API tests in `pkg/tests/api/alerting` fail to start Grafana when the
  `node_modules` folders of the graphite and testdata plugin workspaces exist, because the plugin
  loader refuses their pnpm symlinks. Move those folders aside while running the Go API tests.
