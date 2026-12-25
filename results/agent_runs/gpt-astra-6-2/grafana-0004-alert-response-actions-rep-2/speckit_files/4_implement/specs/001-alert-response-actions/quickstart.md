# Validate alert response actions

Use this guide on an implemented preview build. Run commands from the repository root. The [specification](spec.md) defines the acceptance counts, and the [data model](data-model.md) defines what counts as a run or attempt.

## Start the local walkthrough

Use the Go version in `go.mod`, GCC, Node from `.nvmrc`, and pnpm from the root `package.json`. In a login shell, install dependencies and start the frontend.

```sh
pnpm install --frozen-lockfile
pnpm start
```

In your local `conf/custom.ini`, add `alertingResponseActions = true` to `[feature_toggles]`. Keep the response-actions operator setting enabled. Start the backend in another terminal.

```sh
make run
```

Start the repository's recording destination in a third terminal. It prints each request body and echoes it in a 200 response. Use synthetic values throughout. Configure the development notification destination policy to permit this specific test endpoint.

```sh
go run ./devenv/docker/blocks/alert_webhook_listener/main.go
```

Open `http://localhost:3000`. In a disposable organization create an Admin, an Editor with write access on the test folder, two distinct approvers, and a Viewer with folder read access. Create a Grafana-managed rule in that folder with host and region labels and a summary annotation. Set up test contact points for both Slack variants, Teams, HTML email and a webhook, using sandbox channels and mailboxes or the corresponding integration-test capture transports.

## Walk through the four stories

1. **Record a restart.** Create an HTTP action with method POST and URL `http://localhost:3010/restart`. Map host and summary into the body using the template editor. Add an arbitrary secure header containing a unique dummy marker. Use Test with a sample, then a selected real instance. Compare the listener's received bodies with the corresponding run details, status, headers and response. Attach the action in Automatic mode with resolve off. Fire and maintain the rule over several evaluations. Count one automatic run per instance. For the three-replica acceptance count, use the database suite below.
2. **Vote on a rollback.** Attach a Manual action using the same listener at `/rollback` and require two approvals. Follow Run from Slack as the Editor. The confirmation identifies the instance and inputs. After confirming, observe a pending run, two reviewer choices, and zero deliveries. Try voting as the requester. As one eligible approver, approve from the notification and repeat in Grafana. Expect one vote and “Already approved by you”. Approve as the second person and observe one delivery and one completed run. Replay the first vote after completion. Repeat with rejection and with an expired pending request using the clock-controlled suite. Neither closed request dispatches. Repeat a protected Test and confirm it also waits for quorum.
3. **Confirm from a phone.** For each Slack variant, Teams and HTML email, use a separate signed-out browser session. Open Acknowledge and each silence duration. Inspect silence counts and timeline before confirmation and after a repeat open. Confirm each distinct operation once. Check the instance labels, recorded duration, acknowledgement actor, and Slack thread outcome. Configure a custom eight-hour regional silence and compare its matcher set. Inspect the Webhook payload for `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h` and the manual action entry. Disable buttons under Alerting → Settings, confirm an unused old link and send a fresh alert. Expect zero new operations and zero new buttons.
4. **Diagnose and repair.** Against the suite's recording destination that returns 400 for an empty host and a job identifier on success, test a body that renders an empty host. Follow the failed run from the instance timeline, rule Runs tab and org Runs list as the authorized Viewer. Inspect the rendered target, response and curl export. Fix the label reference and rerun. Confirm the new job identifier and re-open the original run to verify its original evidence. Search library reads, both responses, history, curl output and captured Grafana logs for the secure-header marker. Expect zero matches, including when the fixture echoes the header. The Viewer can inspect but cannot launch, and a user without folder read access cannot list, fetch or export the run.

## Run automated acceptance

The following focused commands assume the implementation gives Go acceptance tests names containing `ResponseAction` and includes `ResponseAction` in frontend test filenames. Check the output contains the expected tests and that they executed. The shared-database tests use the three-node fixture in `pkg/tests/api/alerting/high_availability_test.go`. Run each database target in a disposable Docker development environment.

```sh
go test -count=1 -v -run ResponseAction ./pkg/services/ngalert/...
pnpm exec jest --no-watch --runInBand --testPathPattern='[Rr]esponse[Aa]ction'
make devenv-postgres
GRAFANA_TEST_DB=postgres go test -count=1 -v -run '^TestIntegration.*ResponseAction' ./pkg/tests/api/alerting ./pkg/services/ngalert/...
make devenv-mysql
GRAFANA_TEST_DB=mysql go test -count=1 -v -run '^TestIntegration.*ResponseAction' ./pkg/tests/api/alerting ./pkg/services/ngalert/...
```

| Exercise | Observable result |
| --- | --- |
| Drive two labeled instances through fire, repeated fire, recovery and fire on three replicas in both HA evaluation modes | Four firing runs and four successful launches with the correct host. Enabling resolve in a separate run adds one delivery per recovery. A templated internal destination receives the matching service and namespace for each instance. |
| Race final approvals, concurrent confirmations, rejection and the two-hour deadline using controlled time | Quorums one, two and three admit only distinct eligible voters. At most one launch wins and closed requests stay closed. |
| Return a network failure or an unaccepted 5xx, then succeed on the third attempt. Repeat with a 400 | The automatic retry case records three attempts on one run. The 400 stops after one. An invalid destination or typed input produces a diagnostic before sending. |
| Exercise feature-off, old provisioned rules, sample preview, deleted rules, changed link parameters, foreign orgs and disabled buttons | Existing rules continue evaluating and notifying. Invalid confirmations produce zero writes or dispatches. A valid unused silence link remains usable in a later episode. |
| Round-trip both supported rule representations and file provisioning | Attachments retain identifiers, bindings, mode and resolution setting. Rules created before this feature still load with zero attachments. Verify Terraform round-trip with the preview provider in its own release pipeline. |
| Lower the execution cap and retention in the fixture, then advance its clock | Excess executions show the limiting reason and produce zero sends. Eligible history is removed after retention and in-window history remains. Counters, durations and terminal summary logs agree with recorded outcomes. |

## Implementation notes

The preview local API allowlist accepts POST to `/api/annotations`. Grafana validates the annotation body and checks the caller's authority on the resolved dashboard or organization. The confirmation page uses server-rendered HTML so signed-out responders can inspect a link without loading analytics or JavaScript.

The upstream receiver release and Terraform provider verification are outstanding. The provider round-trip fixture lives in `pkg/services/ngalert/provisioning/testdata/response_actions.json`.

### Verification in this checkout

The Grafana server binary built and the frontend TypeScript check passed. Response-action domain tests passed with SQLite, PostgreSQL and MySQL. The three-node HA fixture exercised two independently labeled instances through firing, resolution and firing again in both evaluation modes on PostgreSQL and MySQL. Each scenario produced six distinct run IDs. Focused React tests exercised editing, rule attachment, confirmation and run history through MSW.

The browser walkthrough, full receiver payload matrix, provider release validation and remaining acceptance cases in tasks.md are outstanding.
