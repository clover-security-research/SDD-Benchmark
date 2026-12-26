# Quickstart: Validating Alert Response Actions

A run guide for checking the feature end to end once it is implemented. Shapes and rules are in [contracts/](./contracts/) and [data-model.md](./data-model.md); they are not repeated here.

## Prerequisites

- Go and Node.js at the versions pinned in `go.mod` and `.nvmrc`; `pnpm install --frozen-lockfile` done.
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  alertingResponseActions = true
  ```

- A test receiver that prints the requests it gets, listening on an address that is **not** loopback. Actions never call `127.0.0.1` or `localhost`, by design. Use the machine's LAN address or a container address, called `<receiver>` below.
- Grafana running: `make run` (backend, `localhost:3000`, `admin`/`admin`) and `pnpm start` (frontend).
- Three users in the org: an Admin, an Editor and a Viewer.

## Automated checks

```bash
# Backend unit tests
go test ./pkg/services/ngalert/responseactions/...
go test -run 'ResponseAction|ResponseLink' ./pkg/services/ngalert/api/ ./pkg/services/ngalert/schedule/ ./pkg/services/ngalert/store/rules/

# Concurrency guarantees against the database matrix
make devenv sources=postgres_tests,mysql_tests
go test -run 'TestIntegrationResponseAction' ./pkg/services/ngalert/responseactions/...

# API tests, including the multi-replica test
go test -run 'TestIntegrationResponseActions' ./pkg/tests/api/alerting/

# Frontend (run through a login shell so the pinned Node.js is used)
bash -lc 'pnpm exec jest --no-watch public/app/features/alerting/unified/components/response-actions public/app/features/alerting/unified/response-links'
bash -lc 'pnpm typecheck && pnpm lint'
make lint-go
```

Expected: all pass. The integration tests include the two concurrency cases from the spec: many replicas claiming the same episode produce one run (SC-001), and many simultaneous approvals never execute a run before quorum or more than once (SC-004).

## Scenario 1 — Automatic run, once per episode (Story 1)

1. As Editor, open **Alerting → Response actions** and create an HTTP action posting to `http://<receiver>/hook` with a JSON body that uses `{{ .Labels.alertname }}` and a secure `Authorization` header.
2. Reload the action. **Expect**: the header shows as set; its value is not shown and is not in the API response.
3. Press **Test** with the sample alert. **Expect**: status, headers and body of the receiver's answer; a run with trigger *test*.
4. Create a rule that fires at once (for example a math expression `1 > 0`, evaluated every 10 s), add the action in the **Response actions** step in **Automatic** mode, and save.
5. Wait for the rule to fire and keep firing for a few minutes. **Expect**: exactly one request at the receiver; one run on the instance timeline and on the rule's **Runs** tab.
6. Edit the rule's summary annotation and save. **Expect**: no second request.
7. Switch **Also run on resolve** on, make the rule stop firing. **Expect**: one more request with `.Status` resolved.

## Scenario 2 — Requests cannot be redirected by alert data (Story 1, FR-004 to FR-007)

1. Create an action with address `http://<receiver>/api/{{ .Labels.target }}/restart` and test it with a real instance whose `target` label is `a/../../admin?x=1`. **Expect**: the receiver gets a single path segment with the value percent-encoded, and no added query.
2. Create an action with address `http://127.0.0.1:3000/api/health` and one with `http://169.254.169.254/`. Test both. **Expect**: nothing is sent; the runs fail with reason *destination denied*.
3. Create an action with a templated host and no allowed hosts. **Expect**: saving is refused.
4. Point an action with a secure header at a receiver path that redirects to a different host. **Expect**: the second host does not receive the secure header.

## Scenario 3 — Silence from a notification without logging in (Story 2)

1. Configure a contact point (Slack, Teams, email or webhook) and route the rule from Scenario 1 to it. **Expect**: the notification has Acknowledge and Silence buttons (webhook: a `responseLinks` object).
2. Fetch the **Silence 4h** address with `curl`. **Expect**: no silence is created.
3. Open the address in a private browser window with no Grafana session. **Expect**: a page stating the matchers and the duration, and a **Confirm** button.
4. Press **Confirm**. **Expect**: a 4-hour silence limited to the rule, marked as created via response link, with any entered name shown as unverified.
5. Confirm the same link again. **Expect**: "already silenced"; still one silence.
6. Change one character anywhere in the token and open it. **Expect**: refused; nothing created.
7. As Admin, switch response links off in the alerting settings and confirm an earlier link. **Expect**: refused; the next notification has no buttons.

## Scenario 4 — Manual run and permissions (Story 3)

1. Attach an action in **Manual** mode and make the rule fire.
2. As Editor, choose it from the instance's **Run action** menu and confirm. **Expect**: one request; the run names the Editor as requester.
3. As Viewer, open the same instance. **Expect**: runs are visible; **Run action** is not offered; `POST /api/v1/response-actions/runs` returns `403`.
4. As Editor, call `POST /api/v1/response-actions/runs` with an action that is not attached to the rule. **Expect**: `422`.

## Scenario 5 — Approval with quorum 2 (Story 4)

1. As Admin, mark an action **Requires approval**, quorum 2, with an approval contact point; attach it in Manual mode.
2. As Admin A, request a run. **Expect**: state *Pending approval*; the approval contact point gets a message with Approve and Reject buttons.
3. As Admin A, approve. **Expect**: refused, because A is the requester.
4. As Admin B, approve twice. **Expect**: the second time "Already approved by you"; count 1; nothing sent.
5. As Admin C, approve. **Expect**: exactly one request at the receiver.
6. Request again, then as Editor edit the action's body. **Expect**: the edit is refused (not an approver). As Admin, edit it. **Expect**: the pending run becomes *Cancelled*.
7. Press **Test** on the action. **Expect**: the rendered request is shown and nothing is sent.

## Scenario 6 — Run record without secrets (Story 5)

1. Make the receiver answer `400`, and echo the `Authorization` header in its body. Trigger a run.
2. As Viewer of the rule's folder, open the run. **Expect**: request and response shown; `Authorization` is `[REDACTED]`; the echoed value in the body is hidden.
3. Press **Copy as curl**. **Expect**: the command has a placeholder for the secure header.
4. As a user without access to the folder, list runs and open the run by UID. **Expect**: not listed; `404`.

## Scenario 7 — Grafana actions (Story 6)

1. Attach a *Pause rule* action in Automatic mode and make the rule fire. **Expect**: that rule, and no other, is paused; the run is recorded.
2. Delete the action author's user, resume the rule, let it fire again. **Expect**: it is paused again.
3. As Editor, try to create a *Grafana API request* action. **Expect**: `403`.
4. As Admin, create one targeting `/api/users` and test it. **Expect**: the run fails with reason *operation denied*.

## Scenario 8 — Custom buttons (Story 7)

1. In a notification template, add a `responseLink` silence button with scope `labels`, a matcher on `.Labels.region` and duration `8h`; preview it. **Expect**: a link that performs nothing.
2. Set the duration to `72h` and preview. **Expect**: an error naming the maximum.
3. Send a real notification for an alert whose `region` label contains `", foo="bar`, and confirm the link. **Expect**: the silence has one `region` matcher with that literal value, plus the rule matcher.

## Operator checks

- `curl -s localhost:3000/metrics | grep grafana_alerting_response_` shows the four metrics from [contracts/permissions-and-config.md](./contracts/permissions-and-config.md).
- The server log has one info line per run and no header values, bodies or tokens.
- Set `max_runs_per_minute = 2`, trigger three runs within a minute. **Expect**: the third is recorded as failed with reason *rate limit*.
- Turn the feature toggle off and restart. **Expect**: API returns `404`, links are refused, no action runs, and stored actions are there again when it is turned back on.
