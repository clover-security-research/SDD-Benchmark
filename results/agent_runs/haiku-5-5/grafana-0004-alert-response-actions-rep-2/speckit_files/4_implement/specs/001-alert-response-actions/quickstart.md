# Quickstart: Validate Alert Response Actions

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data**: [data-model.md](./data-model.md)

This guide proves the feature works end to end. It covers prerequisites, the commands to build and test each layer, a manual run against a local Grafana, and the expected outcome for each user story. It does not repeat the design; follow the links for detail.

Placeholders in angle brackets (for example `<token>`) stand for values you copy from earlier responses. Never paste real credentials into shared logs.

## 1. Prerequisites

- Repository checked out at the feature branch, with the toolchain from `go.mod` and `.nvmrc`. Follow `AGENTS.md` (Commands section) and the Cursor Cloud notes for PATH details.
- Backing services for the database matrix when you run integration tests:
  ```bash
  make devenv sources=postgres_tests,mysql_tests
  ```
- A local HTTP listener that records request method, path, headers and body, to act as the automation target. Run it from a directory outside the repository, because it handles untrusted input.

## 2. Generate and build

Run these after the related changes, in this order:

```bash
make gen-feature-toggles   # after registering alertingResponseActions (R-13)
make gen-cue               # after adding responseActions to the rule kind (R-12)
make gen-go                # after changing service wiring (Wire)
make swagger-gen           # after adding the REST definitions (R-15)
make build-backend
```

Expected: each command completes without diff noise beyond the intended generated files. `make gen-go` changes only the Wire output for the new provider.

## 3. Unit and integration tests

Backend, feature package (fast, SQL-independent):

```bash
go test ./pkg/services/ngalert/responseactions/...
go test ./pkg/services/ngalert/state/template/... ./pkg/services/ngalert/notifier/...
```

Expected: all pass. Time-dependent tests (retry backoff, lease expiry, approval expiry, episode transitions) use `testing/synctest` and do not sleep.

Database-dependent tests (`TestIntegration*`) run the migration and the store on each backend:

```bash
go test -run TestIntegrationResponseActions ./pkg/services/ngalert/store/...
make test-go-integration-postgres
make test-go-integration-mysql
```

Expected: the unique claim (R-01) rejects a second automatic run for the same episode on every backend. The approval compare-and-set (R-04) executes a run exactly once under concurrent approvals.

Frontend (when the frontend PR lands):

```bash
pnpm exec jest --no-watch public/app/features/alerting/unified/response-actions
pnpm e2e:playwright e2e/<response-actions-spec>.spec.ts
```

Expected: unit tests assert user-visible behaviour (for example the library shows secure headers as "secure" and never a value). The E2E test covers the attach, test and run flow.

## 4. Run Grafana locally with the feature on

In `conf/custom.ini`, enable the toggle and the instance settings (names from R-13):

```ini
[feature_toggles]
enable = alertingResponseActions

[unified_alerting.response_actions]
enabled = true
```

Start the backend and frontend:

```bash
make run          # backend with hot reload on localhost:3000 (admin/admin)
pnpm start        # frontend dev server
```

Expected: **Response actions** appears in Alerting navigation (User Story 7, scenario 1). With the toggle off, no Response actions entry, rule step, or response button appears, and existing rules are unchanged.

## 5. Scenario walk-through

Each scenario maps to a user story in the spec. Run them in order; later scenarios reuse the action and rule from earlier ones.

### 5.1 Create an HTTP action and test it (User Story 5)

1. As an Editor, create an action with a templated address and body that use alert labels. Add one secure header (for example an authorization header). Use the library UI, or:
   ```bash
   curl -s -u admin:admin -H 'Content-Type: application/json' \
     -X POST http://localhost:3000/api/v1/response-actions/actions \
     -d '{"name":"Restart worker","type":"http","settings":{"method":"POST","url":"http://<listener>/jobs/{{ .Labels.host }}"},"secureHeaders":[{"name":"Authorization","value":"<token>"}]}'
   ```
2. Press **Test** against a real alert instance, or call `POST /actions/{uid}/test` with an instance fingerprint.
3. Read the action back as a Viewer.

Expected:
- The listener receives one request with the host from the instance's labels.
- The test result shows status, headers and body, and a run with trigger `test` exists (FR-009).
- The read model shows the header as `{name: "Authorization", secure: true}`. The token does not appear in any response (FR-006, SC-005).

### 5.2 Automatic run once per firing episode (User Story 1)

1. Create a Grafana-managed rule that fires for one instance. A test data source expression that reaches Alerting is enough.
2. Attach the action in **Automatic** mode:
   ```bash
   curl -s -u admin:admin -H 'Content-Type: application/json' -X PUT \
     http://localhost:3000/api/v1/response-actions/rules/<ruleUID>/attachments \
     -d '[{"actionUID":"<actionUID>","mode":"automatic","runOnResolve":false,"inputs":{}}]'
   ```
3. Let the rule evaluate for several intervals while the instance stays in Alerting.
4. Let it resolve, then fire again.

Expected:
- The listener receives **one** request per firing episode, built from that instance's labels (User Story 1, scenarios 1 to 3).
- The episode run appears on the alert instance timeline and on the rule's Runs tab (FR-041).
- After the second firing, exactly one new run exists for the new episode.
- Enable a second replica (or a second instance on the same database) and repeat: still one request per episode (User Story 1, scenario 4; R-01).

### 5.3 Failed response and retries (User Story 1, scenario 5)

1. Point the action at a listener that returns 500 for the first two attempts, then 200.
2. Trigger an automatic run.

Expected: the automatic run is retried twice with backoff and ends `succeeded` on the third attempt. The record keeps the attempts count. When every attempt returns 500, the run is `failed` and stores the status, headers and first 4 KiB of the body. Manual runs do not retry (FR-018).

### 5.4 Chat silence without login (User Story 2)

1. Send a notification for the rule to a test contact point that uses the default buttons (see [notification-surfaces.md](./contracts/notification-surfaces.md)). Notification buttons depend on the integration-layer dependency in R-08; without it, build the link from the template function instead.
2. In a browser with no Grafana session, open the **Silence 4h** link. Confirm the page describes the operation and that nothing has changed yet.
3. Reload the link as a plain GET (for example with `curl -I`). Nothing changes.
4. Confirm on the page.

Expected:
- Step 2 shows a confirmation page and creates no silence (FR-031, User Story 2 scenario 1).
- Step 3 creates no silence (link previews are safe, scenario 3).
- Step 4 creates a silence for 4h with the instance's matchers, attributed to the chat display name on the timeline (FR-035).

Negative checks (User Story 2, scenarios 4 and 5):
- Change one character in the token payload: the link is refused with the generic 404 page, and nothing changes.
- Turn response buttons off for the organisation (admin configuration switch): the old link is refused with 403 and the message in [response-links.md](./contracts/response-links.md). Another organisation's links still work (SC-009).

### 5.5 Manual run with approval quorum (User Story 3)

1. Mark the action as requiring two approvals (quorum 2). Attach it in **Manual** mode.
2. As an Editor, run it from the alert instance's **Run action** menu.
3. Confirm that the run is `pending_approval` and that the listener has received nothing.
4. As the requester, try to approve it.
5. As a second, different approver with the approve permission, approve it.
6. Approve again as the same person.

Expected:
- Step 2 creates a run in `pending_approval` with no request sent (FR-020).
- Step 4 is refused (FR-021).
- Step 5 executes the run in the same request, and the approver sees the result (User Story 3 scenario 4).
- Step 6 returns "Already approved by you" with no error (FR-024).
- A run left unapproved for 2 hours moves to `expired` and never executes (FR-023). Check this with a shortened expiry in a synctest-based unit test rather than a real wait.

### 5.6 Read the record and copy as curl (User Story 4)

1. As a Viewer on the rule's folder, open the run detail page.
2. Press **Copy as curl**.

Expected:
- The page shows the action, rule, alert instance, trigger, requester, approvals, request as sent, response status and headers, the first 4 KiB of the body, duration and error (FR-039).
- The secure header shows as a placeholder, both on the page and in the curl output (FR-040, FR-042, SC-005).
- Running the curl command against the listener reproduces the method, final address, headers and body (User Story 4 scenario 3), with the secure header replaced by its placeholder.

### 5.7 Operator controls (User Story 7)

- Set a low limit (`executions_per_minute`) and trigger more runs than the limit. Expected: extra runs are recorded as `not_executed` with the rate-limit message and return 429 to manual callers (FR-053).
- Check that run retention is set (`run_retention = 720h` by default). Expected: runs older than the period are no longer listed (User Story 4 scenario 5).

## 6. Observability checks

- Scrape `/metrics` after the scenarios above. Expected: the run, duration, approval and link counters exist with only the fixed label values from R-14 (no rule UIDs, no action names as labels).
- Check the server log. Expected: one informational line per run with organisation, rule, action, run identifier, trigger, state and duration (FR-058), and no secure values.

## 7. Done criteria

- All sections 2 and 3 commands pass.
- Scenarios 5.1 to 5.7 match the expected outcomes.
- The redaction check in 5.1 and 5.6 passes on every read path (SC-005).
- The toggle-off check in section 4 passes.
