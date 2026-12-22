# Quickstart — validate Alert Response Actions

Run this guide after implementation. Use a development org, a Grafana-managed Alertmanager, an operator-authorized HTTP fixture, and test-only credentials. Prepare a folder Editor, three eligible approvers, a Viewer with rule access, a Viewer without access and a user in another org. Configure test Slack bot, Slack webhook, Teams, default HTML email and webhook destinations.

## Start Grafana

Use the toolchain pinned in `.nvmrc`, `package.json` and `go.mod` and install frontend dependencies. Run the backend and frontend in separate terminals.

```sh
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=alertingResponseActions make run
pnpm start
```

Use SQLite for single-node checks. For HA, start three Grafana processes using the same PostgreSQL or MySQL DB, with separate HTTP ports and data directories, shared signing and encryption configuration, and the same alert rules. Drive alert input through the existing test data source or an evaluation fixture. Use an HTTP fixture that counts calls by run UID, can return an identified 5xx or close the connection, and can echo the test credential. Configure the fixture through the outbound destination policy.

## Exercise the flows

| Scenario | Steps and expected outcome |
|---|---|
| Action library and test | Create an HTTP action with typed input, templated instance host and a secure header. Test with a sample and an accessible instance. Verify rendered requests at the fixture, run locations, accepted status, and response metadata. Test missing input and denied redirect and verify no request reaches an unauthorized destination. Repeat with scoped Grafana silence, annotation, pause and registered request operations. |
| HA and retry | Attach an Automatic action to a rule producing 100 distinct instances. Evaluate repeatedly on three replicas, then return to Normal and re-fire. Count exactly 100 runs per phase per opted-in attachment per episode. Include a Manual attachment opted in for resolution. Force 5xx and network failures and verify at most three attempts in one logical run with backoff and quota counting. Restart a worker during dispatch and check the ambiguous result. |
| Approval | Exercise quorums one through three on manual, test, automatic and resolution runs. Verify the requester is excluded, repeats count once across channels, and concurrent final approvals schedule one execution. Reject, expire, delete and revoke permissions on pending runs and verify no dispatch. Use injected time in automated expiry tests. |
| Notifications | Deliver grouped alerts through each supported destination. Verify the four default responses and named Run links bind to the selected instance. Open a 4h link from a browser with no session and simulate preview GETs. Verify no mutation until confirmation, then confirm twice and see the same silence. Verify default, rule and region matcher scopes, acknowledgement timeline, login for Run and decisions, inert sample preview, altered token refusal and revocation of previously delivered links through org settings. |
| History and evidence | Trigger a rendering failure, a destination rejection, a network failure and a response exceeding 4 KiB. Compare timeline, Runs tab and central Runs detail by UID. Confirm filter behavior, empty response fields for network failure, truncation and redaction including echoed credentials and curl export. Check rule readers can view evidence and unauthorized and cross-org actors cannot inspect or mutate it. |
| Settings and telemetry | Verify flag-off upgrade and rule round trip, instance setting disablement, short configured retention and low attempt quota. Confirm expired history is pruned, metrics and usage counts reflect eligible runs and the info log includes required identifiers without evidence. |
| External release checks | Round-trip definitions and rule attachments with both rule interfaces, file provisioning and the preview Terraform provider. With Terraform, run init, plan, apply and a repeat plan and verify no diff. Import the action, rotate a secure header and explicitly remove attachments. Verify clean plan/state/output and exercise the documented provider examples with authorized endpoints. |
| Usability | Ask representative preview participants to confirm a routine silence from a delivered notification with no login session. Record first-attempt success and elapsed time from link open. Pass when at least 90% confirm within one minute on their first attempt. |

## Run automated checks

```sh
go test ./pkg/services/ngalert/... ./pkg/services/provisioning/alerting/... ./pkg/services/sqlstore/migrations/...
go test -race ./pkg/services/ngalert/responseactions/...
pnpm exec jest --no-watch --runInBand public/app/features/alerting/unified
pnpm e2e:playwright e2e-playwright/alerting-suite
```

Run SQL-backed concurrency cases against both supported HA database backends in the integration matrix. Use `testing/synctest` for Go timing-sensitive unit tests, and MSW plus Grafana role and OpenFeature test helpers for frontend behavior. Run notifier integration fixtures against the pinned receiver module and the Terraform checks in the provider repository. See the [management contract](contracts/management-api.md), [link contract](contracts/response-links.md) and [data model](data-model.md) for expected behavior.
