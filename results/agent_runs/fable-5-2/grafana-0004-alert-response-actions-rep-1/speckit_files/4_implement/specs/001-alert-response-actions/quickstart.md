# Quickstart: Validating Alert Response Actions

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to run the feature locally and prove each user story works. Contracts are in [contracts/](./contracts/); entities in [data-model.md](./data-model.md). This is a validation guide, not an implementation guide.

## Prerequisites

- Go and Node at the versions pinned in `go.mod` and `.nvmrc`; GCC for SQLite.
- `pnpm install --frozen-lockfile`
- A request receiver that shows what it gets. Any local HTTP echo server will do; the steps below call it `http://receiver.test:8080`. It must not be on a loopback address, because loopback is blocked by default; use the machine's LAN address or a container address, or list it in `allowed_destinations`.
- For stories 3 and 7: a build with the `github.com/grafana/alerting` version that contains the response-link provider (research R10), and a Slack, Teams, email or webhook contact point.

## Setup

`conf/custom.ini`:

```ini
[feature_toggles]
alertingResponseActions = true

[unified_alerting.response_actions]
enabled = true
```

```bash
make run          # backend, localhost:3000, admin/admin
pnpm start        # frontend dev server
```

Create a folder, a Grafana-managed alert rule with a 10 s evaluation interval whose instances carry a `host` label (the TestData data source works), an Editor user and a Viewer user.

## Automated checks

```bash
# Backend unit tests
go test ./pkg/services/ngalert/actions/...
go test -run 'ResponseAction|ResponseLink' ./pkg/services/ngalert/api/ ./pkg/services/ngalert/schedule/ ./pkg/services/ngalert/models/

# Stores and concurrency guarantees on every database
make devenv sources=postgres_tests,mysql_tests
go test -run 'TestIntegration.*ResponseAction' ./pkg/services/ngalert/actions/store/ ./pkg/tests/api/alerting/
make test-go-integration-postgres

# Frontend
pnpm exec jest --no-watch public/app/features/alerting/unified/components/response-actions
pnpm exec jest --no-watch public/app/features/alerting/unified/api/responseActionsApi
pnpm typecheck && pnpm lint

# Generated files are up to date
make gen-feature-toggles gen-go gen-cue gen-apps swagger-gen i18n-extract && git diff --exit-code
```

Tests that must exist and pass before the feature is called done:

| Guarantee | Test |
|---|---|
| Exactly one run per episode (FR-018, SC-002) | Integration test: N goroutines with separate sessions report the same firing transition; one run row. Repeated for resolve, and for fire → resolve → fire giving two runs |
| Quorum under concurrency (FR-026, SC-004) | Integration test: simultaneous approvals from different users, and repeated approvals from one user; the run executes once and never before quorum |
| Rate cap across replicas (FR-023) | Integration test: concurrent slot requests grant exactly the cap |
| Destination rules (FR-008) | Unit tests of `httpguard` against a local server: blocked address, name resolving to a blocked address, redirect to a blocked address, redirect limit, secure headers dropped on host change |
| Templating (FR-004) | Table tests of `render` with hostile label values in each URL position, in headers and with `toJson` |
| Masking (FR-046, SC-006) | Unit tests asserting no secure value in the stored run, the API answer or captured logs, including a receiver that echoes headers |
| Links (FR-036 – FR-038, SC-007) | Unit tests: every claim altered in turn, wrong `typ`, wrong key prefix, expired, issued before `links_valid_after`, duration above the maximum |
| Permissions (SC-008, SC-009) | API test matrix from the table in [contracts/configuration-and-permissions.md](./contracts/configuration-and-permissions.md) |
| Timers (retries, expiry, retention, stuck runs) | `testing/synctest`, no sleeps |

## Scenarios

### 1. HTTP action, test, automatic run (Story 1)

1. As Editor: **Alerting → Response actions → New action**, type HTTP request. `POST http://receiver.test:8080/launch`, body `{"host": {{ .Labels.host | toJson }}}`, add secure header `Authorization`.
2. Press **Test**, pick a recent instance.
3. Edit the rule, **Response actions** step: attach the action, mode Automatic. Make the rule fire and leave it firing for several evaluations.

Expected: the test shows status, headers and body from the receiver. The receiver gets exactly one request per instance, with the instance's `host` and an `X-Grafana-Action-Run-Id` header. `GET /api/v1/ngalert/response-actions/actions/<uid>` shows `"secureHeaders": {"Authorization": true}` and no value. Let the instance resolve and fire again: one more request.

### 2. Run history (Story 2)

1. Point the action at a path that answers 500 and fire the rule.
2. Open the run from the instance timeline, the rule's **Runs** tab and **Alerting → Response actions → Runs**.
3. Use **Copy as curl**.

Expected: three attempts in the run, state Failed. Request and response shown side by side; `Authorization` is `[REDACTED]` everywhere, and the curl command has a placeholder. As Viewer with access to the folder the run is visible; as a user without access, `GET .../runs/<uid>` answers 404 and the run is missing from the list.

### 3. Acknowledge and silence without login (Story 3)

1. Send a notification for the firing rule to the chat contact point.
2. In a private browser window, open **Silence 4h**; check that nothing has changed; enter a name and press **Confirm**.
3. Change one character of the token and open the link again.

Expected: the page states the alert, matchers and duration. After confirming, a 4 h silence exists that matches only that instance, created by `response link: <name> (unverified)`; the instance timeline shows it. The altered link is refused and offers **Continue in Grafana**. `curl -s -o /dev/null -w '%{http_code}' '<link>'` returns 200 and creates nothing. Confirming the same link again does not add a second silence.

### 4. Manual run (Story 4)

1. Attach an action in Manual mode. Fire the rule.
2. As Editor: **Run action** menu on the instance → choose → confirm.
3. As Viewer: confirm the menu is absent, then call `POST /api/v1/ngalert/response-actions/runs` directly.
4. As Editor, call the same endpoint with a `ruleUid` the action is not attached to.

Expected: step 2 creates one run with trigger `manual`. Step 3 answers 403, step 4 answers 404; no run is created in either.

### 5. Approval (Story 5)

1. Mark the action **Requires approval**, quorum 2. Request a manual run as Editor A.
2. As A (given the approver role), try to approve. As Admin B approve twice. As Admin C approve.
3. Request another run and, before approving, edit the action's body.
4. On an approval-required action press **Test**.

Expected: the run is Pending approval and the receiver gets nothing. A's approval is refused. B's second approval shows "Already approved by you". C's approval executes the action once and C sees the result. In step 3 the pending run becomes Cancelled with reason `action_changed`. In step 4 the rendered request is shown and nothing is sent. A pending run left for two hours becomes Expired (covered by the `synctest` test).

### 6. Grafana actions (Story 6)

1. As Editor create *Create silence*, *Add annotation* and *Pause rule* actions; attach each to a rule and fire it.
2. As Editor try to create a *Grafana API request* action.
3. As Admin create a *Grafana API request* action for `GET /api/admin/users`, attach and fire.

Expected: the silence, annotation and pause exist, and each is a run. Step 2 answers 403. Step 3's run fails and is recorded as refused. **Administration → Service accounts** shows `alerting-response-actions` with role None.

### 7. Custom buttons (Story 7)

1. In a notification template add the `responseLink` example from [contracts/response-links.md](./contracts/response-links.md). Preview it.
2. Send a notification; confirm the link without login.
3. Send to a webhook contact point and inspect the payload.

Expected: the preview link ends in `t=preview` and is refused. The real link creates a silence that matches the rule and the `region` value only. The payload's alerts carry `responseLinks` with `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h` and `run_<action uid>`.

### 8. Rollout and limits (Story 8)

1. Set `max_executions_per_minute = 2`, restart, fire a rule with five instances.
2. As Admin turn response buttons off in **Alerting → Settings**; open a link delivered earlier; turn them on again and open it once more.
3. Turn the feature toggle off and restart.

Expected: two runs execute, three are Failed with reason `rate_limited`. The earlier link is refused both times. With the toggle off there is no navigation entry, the API answers 404, notifications have no buttons and nothing runs. `curl -s localhost:3000/metrics | grep response_action` lists the metrics from [contracts/configuration-and-permissions.md](./contracts/configuration-and-permissions.md).

### 9. High availability (SC-002)

Start three Grafana instances on one PostgreSQL database (`make devenv sources=postgres_tests`, three `custom.ini` files with different `http_port`, HA peers configured), each evaluating rules. Run a rule that flaps for many instances with an automatic action pointing at the receiver, then compare the receiver's request count per `X-Grafana-Action-Run-Id` with the number of firing episodes in state history.

Expected: one request per episode, no run identifier seen twice, no episode without a run except those recorded as `rate_limited`.

## Rules while implementing

- Backend and frontend go in separate pull requests; nothing is pushed without human approval (`AGENTS.md`).
- Comments explain why, never link to anything.
- After changing service wiring, toggles, CUE kinds or API definitions, run the generators listed above.
- Read `contribute/backend/instrumentation.md` before registering the metrics.
