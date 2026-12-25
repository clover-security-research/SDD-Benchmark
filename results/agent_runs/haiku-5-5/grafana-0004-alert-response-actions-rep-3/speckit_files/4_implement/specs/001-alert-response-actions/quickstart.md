# Quickstart: Validate Alert Response Actions

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data**: [data-model.md](./data-model.md)

This guide proves the feature end to end on a local Grafana. It does not repeat the contracts; follow the links for request and response shapes. Run it after the backend and frontend changes are both merged behind the toggle.

## Prerequisites

- Repository checkout at the feature branch, with dependencies installed (`pnpm install --frozen-lockfile`).
- Go toolchain matching `go.mod`, and GCC for SQLite (see `AGENTS.md`).
- Node version from `.nvmrc`. Run `pnpm` in a login shell so the pinned version is used.
- A local listener for HTTP action targets, for example `nc -lk 8089` in a spare terminal, which prints each request it receives.
- A chat test setup for Slack or Microsoft Teams is optional. Email can be checked through the local SMTP test container from `make devenv`.

## 1. Start Grafana with the feature enabled

Enable the toggle for this run only, without editing `conf/custom.ini`:

```bash
GF_FEATURE_TOGGLES_ENABLE=alerting.responseActions make run
```

Expected: Grafana starts on `http://localhost:3000` (login `admin` / `admin`). Startup logs show the toggle as enabled. With the toggle off (the 13.3 default), `GET /api/alerting/response-actions` returns 404.

Verify the toggle state:

```bash
curl -s -u admin:admin http://localhost:3000/api/alerting/response-actions
```

Expected: HTTP 200 with `{"items": [], "totalCount": 0}`.

## 2. Create an HTTP action (User Story 6)

Using the library UI at **Alerting → Response actions** (or the API in [contracts/response-actions-api.md](./contracts/response-actions-api.md)):

1. Name `Ping target`, type HTTP, method `POST`, URL `http://localhost:8089/hit?host={{ .Labels.host }}`, timeout 5 seconds, accepted codes `2xx`.
2. Add a secure header `Authorization: Bearer test-secret`.
3. Save.

Expected: the action appears in the library. The header value is shown as a marker and is never displayed again (SC-007).

Verify the secure value is not returned:

```bash
curl -s -u admin:admin http://localhost:3000/api/alerting/response-actions | grep -c "test-secret"
```

Expected output: `0`.

Validate the timeout rule: set the timeout to 61 seconds and save. Expected: the save is refused with "timeout must be at most 60 seconds" (User Story 6 scenario 5).

## 3. Test the action (FR-006)

Press **Test** with a sample instance labelled `host=web-1`.

Expected: the listener prints one request to `/hit?host=web-1`, with the `Authorization` header present. The UI shows the response status, headers and body. The run is recorded with trigger `test`.

## 4. Attach it to a rule in Automatic mode (User Story 2)

1. Create a Grafana-managed rule with a query that fires for one series labelled `host=web-1` (any test data source query that returns a value above the threshold is enough).
2. In the rule editor's **Response actions** step, choose `Ping target`, mode **Automatic**, leave **Run on resolve** off, and save.
3. Let the rule fire for several evaluation cycles.

Expected:
- The listener receives exactly one request for the firing episode, no matter how many evaluations happen while it keeps firing (SC-002).
- The run appears on the instance timeline and on the rule's **Runs** tab, with `trigger: automatic`, state `succeeded`, the request as sent, and the response status.
- Resolve the alert and fire it again. A second run appears for the new episode, and only one.

Multi-instance check (optional, where a second Grafana is available): run two instances against the same database. Fire the rule. Expected: still exactly one run (FR-045, Story 2 scenario 4).

## 5. Retry and failure behaviour (User Story 2, scenarios 6 and 7)

- Point the URL at a port with nothing listening (for example `http://localhost:8090/`). Expected: the run is retried twice with increasing delay, then marked `failed` with the network error.
- Point the URL at a listener that returns 500. Expected: two retries, then `failed`.
- Make the listener return 400. Expected: `failed` on the first attempt, no retry.
- Use a URL template with a missing label (`{{ .Labels.nope }}`). Expected: the run fails before any request is sent, and the error names the missing value (FR-031). The listener receives nothing.

## 6. Manual run with approval (User Story 3 and 4)

1. Edit the action: **Requires approval**, quorum `2`. Save.
2. As an Editor, open a firing alert instance, choose **Run action**, and confirm.

Expected: the run is `pending_approval`, the listener receives nothing, and the run record shows one requester.

3. As a user with the approver role, press **Approve**. Expected: the run stays pending and shows one approval.
4. Approve again as the same user. Expected: no error, and the page says "Already approved by you".
5. As the requester, try to approve. Expected: refused, nothing counted.
6. As a second, different approver, approve. Expected: the run executes once and the listener receives one request.

Expiry check (optional): leave a run pending past two hours (use an operator-set shorter `approval_expiry` in a test config, see data-model.md Settings). Expected: approving it returns "expired", and the listener receives nothing.

## 7. Response links without a Grafana login (User Story 1)

1. Make the rule notify a webhook contact point (Slack or email also works). Trigger the alert.
2. Copy the **Silence 4h** link from the payload's `responseLinks`, using a private browser window with no session.
3. Open the link. Expected: a confirmation page shows operation, alert, duration and scope. The alert is not silenced yet (FR-019).
4. Confirm. Expected: a silence matching the instance labels for 4 hours exists in the Alerting silences list, and the page reports success (Story 1 scenario 3).
5. Open the **Acknowledge** link as a GET only, for example with `curl -s`. Expected: no state change (Story 1 scenario 5).
6. Alter one character in the `p=` parameter and confirm. Expected: refused with "This link is not valid. Nothing was changed."

## 8. Organisation switch and deleted rule (edge cases)

- As an org admin, turn response buttons off in organisation settings. Follow an existing link: expected "response buttons are disabled", no change. Turn them back on.
- Delete the rule and follow one of its links. Expected: "The alert for this link no longer exists", no change.

## 9. Permissions (FR-039, FR-041, SC-006)

- As a Viewer on the rule's folder: open the library (read-only), open a run, and check that the Run action menu and the approve and reject controls are not available.
- Call `POST /api/alerting/response-actions` as the Viewer. Expected: 403.

## 10. Run history and curl (User Story 5)

- Open a run that sent a secure header. Expected: the header shows as masked in the run record.
- Press **Copy as curl**. Expected: the command shows the method, final URL, headers and body, with the secure value shown as `<secure>` (FR-038).

## 11. Automated checks

Backend unit tests for the new package (the path is set by the plan's structure):

```bash
go test -run TestResponseActions ./pkg/services/ngalert/responseactions/...
```

Database integration tests across the matrix (requires `make devenv sources=postgres_tests,mysql_tests`):

```bash
make test-go-integration
make test-go-integration-postgres
```

Migration coverage: the new migration IDs appear in `pkg/services/sqlstore/migrations/testdata/migration_ids.txt`, and the migration tests pass on each database.

Frontend unit tests for the feature folder:

```bash
pnpm exec jest --no-watch public/app/features/alerting/unified/response-actions
```

End-to-end tests for the confirmation page and run list:

```bash
pnpm e2e:playwright e2e-playwright/alerting-suite/response-actions.spec.ts
```

Lint and types:

```bash
make lint-go
pnpm lint
pnpm typecheck
```

## 12. Clean up

- Stop Grafana (`Ctrl+C` on `make run`).
- Stop the listener in the spare terminal.
- Remove test rules and actions if the instance is shared.

## Expected outcomes summary

| Scenario | Spec reference | Pass condition |
|----------|----------------|----------------|
| Toggle off returns 404 | FR-046 | Routes absent when toggle is off |
| Secure header never returned | FR-004, SC-007 | `grep` count is 0 |
| Automatic run once per episode | FR-008, SC-002 | One request per episode |
| Link GET does not change state | FR-019 | No silence or ack after GET |
| Link tampering refused | FR-018 | Refused, no state change |
| Approval quorum | FR-011 to FR-013, SC-003 | No request before quorum |
| Repeated approve no error | FR-014, SC-005 | "Already approved by you" |
| Viewer cannot act | FR-039, SC-006 | 403 and hidden controls |
| Recorded request matches sent request | FR-027, SC-004 | Run record and curl match the listener |
