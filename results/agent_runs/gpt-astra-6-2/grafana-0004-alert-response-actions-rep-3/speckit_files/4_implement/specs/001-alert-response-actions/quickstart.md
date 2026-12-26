# Validation quickstart

Run against a build containing the implementation. Use the repository-pinned Go, Node and pnpm, GCC, a test org and a second isolated org. Prepare a folder Viewer, Editor/requester, two delegated approvers, Admin and an account-free browser. Use an operator-permitted recording HTTP receiver with two host aliases, programmable status/redirects and a request counter. Configure Slack bot and incoming-webhook contact points, Teams, HTML email and webhook capture. Use disposable credentials.

From the repository root, start the backend and frontend in separate terminals.

```sh
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=alertingResponseActions make run
```

```sh
pnpm start
```

Open localhost:3000. In Alerting create a folder and a Grafana-managed rule with two independently controllable worker series. Create a restart HTTP action with required host input, a secure header, templated host/reason and a receiver returning a job ID. Follow the [interface contracts](contracts/interfaces.md) for payloads and the [data model](data-model.md) for expected transitions.

| Exercise | Procedure and pass condition |
| --- | --- |
| SC-001, SC-005 — HA and destination | Use the three grafana1–3 services in `devenv/docker/ha-test-unified-alerting/docker-compose.yaml` with a local override selecting the feature image and enabling the toggle on all three. Run `docker compose -f docker-compose.yaml -f local-feature.yaml up -d grafana1 grafana2 grafana3` from that directory. Attach once in automatic mode, fire both workers, repeat evaluations, resolve and fire both again. Expect four logical firing runs and four successful calls, two per approved host. Enable onResolve and verify one separate recovery run per instance, including manual mode. Restart a replica during firing and verify stable counts. |
| SC-002 — quorum and edits | Repeat with quorum 1, 2 and 3 and sufficient distinct eligible accounts. Request rollback, including one request from Slack. Attempt self-approval and an ineligible vote. Submit one vote from chat and repeat in Grafana. Change target and credential while pending. Race final votes on separate replicas. Exactly one launch uses the reviewed revision, zero before quorum. Repeat a completing vote for the specified duplicate message. Reject a fresh proposal and advance the test clock by two hours on another. Late votes cause zero launches. Repeat approval gating on test, firing and recovery. |
| SC-003 — links | With two grouped instances, preview every default link while signed out in each delivery format, including both Slack modes. Receiver counts, timeline and silences stay unchanged on GET. Confirm once and check selected labels, channel outcome and exact durations. Try a custom eight-hour region silence, rule scope and acknowledgement. Verify webhook keys and sample preview. Change submitted parameters, disable org buttons, delete a referenced rule and try another org's session in separate cases. Each unauthorized effect is refused. Authenticated Run still requires folder execution authority. |
| SC-004 — investigation | Test a valid sample and real instance, then run with an optional host field empty in the job body. Return a diagnostic and echo the secure header in both response headers and body, including at the 4 KiB boundary. Inspect timeline, rule Runs and org history as Viewer. Confirm matching run IDs, empty host, error, safe body prefix and filters. Check exports, logs and curl for secret leakage. Replay curl against the receiver with a locally supplied credential. Remove folder access and verify lists, detail and export stop revealing the run. |
| Failure handling | Return two 503 responses then 200 on automatic launch. Verify three attempts with backoff on one run, and no retry for a rejected 4xx. Test a disallowed redirect, invalid template, missing required input and timeout. Drop a receiver response after accepting a job; inspect uncertainty and correlate attempts by run ID. Drive concurrent tests/retries above the org limit and check recorded refusals. Advance retention clock and verify expired history disappears without duplicating an ongoing firing episode. |
| Compatibility and rollout | Round-trip the same attachment through both rule API versions, legacy ruler, file provisioning and Terraform apply/import/plan on the coordinated provider. Check unchanged IDs, default resolve off, preserved secret and empty Terraform diff. Read and update an older rule without attachments. Disable each availability gate independently. Check usage aggregates, low-cardinality metrics and one informational terminal log per completed run. |

Run repository tests for the affected paths after implementation. SQL matrix cases should use the TestIntegration prefix. Use fake time for expiry, retention and backoff.

```sh
go test ./pkg/services/ngalert/responseactions/... ./pkg/services/ngalert/state ./pkg/services/provisioning/alerting
pnpm exec jest --no-watch --runInBand --testPathPatterns='features/alerting/.*(ResponseAction|RuleViewer|Settings)'
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql
```

## Implementation verification record

The SQLite, MySQL and PostgreSQL migration upgrade tests passed. The two-worker recording-receiver test produced four calls across two firing episodes. The HTTP redirect test checked cross-origin secret removal and response-body masking at the 4 KiB boundary. The quorum test exercised self-approval, an ineligible voter and a duplicate vote across entry points. The rule OpenAPI snapshot checks passed for both API versions.

The current notification dependency is `github.com/grafana/alerting v0.0.0-20261113222548-56ba26dfa050`. Coordinated channel delivery and Terraform compatibility remain unverified. No provider version was tested. The public grafana/grafana provider registry did not list a 13.3 version when checked.

| Planned gate | Verification outstanding |
| --- | --- |
| March 24, 2027, Grafana 13.3 preview | Verify shipped flag default off, provider apply/import/plan and coordinated notification dependency. |
| April 7, 2027, Grafana Cloud | Verify rollout and readiness of all evaluators before enabling automatic actions. |
| June 16, 2027, Grafana 13.5 GA | Verify flag default on and HA, notification, authorization and compatibility acceptance exercises on the release. |
