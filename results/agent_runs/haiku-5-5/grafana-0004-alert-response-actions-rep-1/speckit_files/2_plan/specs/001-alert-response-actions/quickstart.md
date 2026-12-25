# Quickstart: Alert Response Actions Validation

**Feature**: `001-alert-response-actions` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This guide runs the feature end to end and maps each check to a spec scenario. It does not repeat implementation detail; see [data-model.md](./data-model.md) and the contracts for that.

## Prerequisites

- Repository checkout with dependencies installed (`pnpm install --frozen-lockfile`) and Go toolchain per `go.mod`.
- A local Grafana (`make run`, `localhost:3000`, `admin`/`admin`). SQLite is enough for scenarios 1–6; use `make devenv sources=postgres_tests,mysql_tests` for the database matrix.
- The feature toggle enabled in `conf/custom.ini`:

  ```ini
  [feature_toggles]
  enable = alertingResponseActions
  ```

- A reachable HTTP test target. Use a local request bin or `python3 -m http.server` with a logging handler. Its URL must be allowed by the outbound HTTP settings of the instance.
- A second browser profile that is **not** logged in to Grafana (for the chat-only path).

## Scenario 1: Automatic run fires once per episode (US1, SC-001)

1. As Editor, create an HTTP action (`POST`, URL `http://<target>/job/{{ .Labels.host }}/launch`) under **Alerting → Response actions**.
2. Test it with a recent or sample instance (`host=ingest-07`). Expected: the response status, headers and body are shown; a run with trigger `test` appears in **Runs** (US5.5, US1.5).
3. Attach the action to a Grafana-managed rule in **Automatic** mode and make the rule fire for one instance over several evaluation cycles.
4. Expected: the target receives exactly one request with `ingest-07` substituted; one run record exists for that firing episode; no further runs while the instance stays firing (US1.1, US1.2).
5. Resolve and fire the instance again. Expected: a second run for the new episode (US1.3).
6. Make the target return HTTP 503. Expected: two retries with backoff, then the final outcome recorded (US1.4). Make it return HTTP 400: no retry (FR-013).

**Multi-replica check (SC-001)**: run three replicas against one database, evaluate the same rule for a 10-minute firing episode at a 10-second interval. Expected: exactly one run per instance and episode.

## Scenario 2: Chat-only silence (US2, SC-002)

1. Notify a Slack channel or a test webhook receiver for a rule with response actions. Confirm that **Acknowledge**, **Silence 1h**, **Silence 4h** and **Silence 24h** are present (FR-020). Check the webhook payload contains `responseLinks` with the matching keys (FR-021, `contracts/notification-payload.md`).
2. In the not-logged-in browser, open **Silence 4h**. Expected: the confirmation page appears and **no silence exists yet** (US2.1, FR-023).
3. Press **Confirm**. Expected: a silence exists for 4 hours with matchers equal to the instance labels (US2.2, FR-027). The timeline shows the responder's chat display name (FR-028).
4. Press the same link again. Expected: "already done"; no duplicate silence (US2.3).
5. Alter one character of the token and open it. Expected: refused with a 403 and no change (US2.4, FR-024).
6. Turn response buttons off for the org (FR-030). Press a link. Expected: refused with a clear message; no silence or run is created.

## Scenario 3: Manual run with approval quorum 2 (US3, SC-004)

1. Create an action with **Requires approval**, quorum 2. Attach it in **Manual** mode.
2. As the requester, trigger a run from the instance's **Run action** menu. Expected: state `pending_approval`; the target is not called (US3.1).
3. As the requester, approve. Expected: refused; run still pending (US3.2, FR-015).
4. As approver A, approve. Then approve again. Expected: second press shows "Already approved by you" (US3.3, FR-018).
5. As approver B (with the approve permission), approve. Expected: run executes in the same request and the result is shown (US3.4, FR-016).
6. Second run: leave it unapproved for two hours (use the test clock or a shortened interval in the integration test). Expected: state `expired`; target never called (US3.5).
7. As a user without the approve permission, approve. Expected: refused (US3.7).

## Scenario 4: Run history and curl (US4, SC-005, SC-006, SC-007)

1. As a Viewer with read access to the rule's folder, open the rule's **Runs** tab and **Response actions → Runs**. Expected: all runs of the rule are visible and their details open (US4.1, FR-035).
2. Open a run with a secure header. Expected: the header value is shown as `<secure>` (US4.2, SC-006).
3. Choose **Copy as curl**. Run the command in a terminal against the target. Expected: the same method, final URL, headers (secure ones as placeholder) and body as the run record (US4.3, SC-005).
4. Open a run that returned 400. Expected: the request and response appear side by side (US4.4).

## Scenario 5: Library permissions (US5, SC-007)

1. As Editor, create an action with a secure header. Read it back through the API and the UI. Expected: the value is never returned; only `secure: true` (US5.1).
2. As Viewer, open the library. Expected: can see actions and settings; create, edit, test and delete are not available (US5.2, FR-007).
3. Try to save an HTTP action with timeout 61. Expected: refused with a clear message (US5.3).
4. Try to delete an action that a rule uses. Expected: refused, and the rules that use it are listed (US5.5).

## Scenario 6: Notification template link (US6)

1. Add `responseLink` with `silence`, `scope=labels`, `matchers=region=<value>`, `duration=8h` to a template. Preview it. Expected: the link is rendered with sample data (FR-029).
2. Use an unknown operation. Expected: a visible error in the editor and the preview (US6.2, FR-026).
3. Send a notification and press the button. Expected: the silence uses the given matchers and lasts 8 hours (US6.3).

## Automated checks

Backend (targeted, per `AGENTS.md`):

```bash
go test -run TestResponseActions ./pkg/services/ngalert/responseactions/...
go test -run TestResponseActions ./pkg/services/ngalert/api/...
make test-go-integration-sqlite   # TestIntegration* for the dedupe and quorum rules
make test-go-integration-postgres # after: make devenv sources=postgres_tests
```

Frontend (single run, no watch, per `AGENTS.md`):

```bash
pnpm exec jest --no-watch public/app/features/alerting/unified/response-actions
pnpm exec jest --no-watch public/app/features/alerting/unified/rule-editor
pnpm typecheck
pnpm lint
```

Generation checks after the toggle and any API change:

```bash
make gen-feature-toggles
make swagger-gen
```

## Expected outcome

All scenarios pass with the toggle on. With the toggle off, the Response actions navigation, the rule step, the Runs tab, the `responseLink` function and the `/alerting/respond` routes are unavailable (FR-046).
