# Validation after implementation

Use repository-pinned Go, Node and pnpm, SQLite for local smoke tests and shared PostgreSQL or MySQL for HA. Prepare two organizations, a Viewer, an Editor, two delegated leads and an Admin, a recording HTTP fixture with programmable replies and test Slack, Teams, webhook and email destinations. Use synthetic credentials only.

From the repository root install dependencies and start backend and frontend in separate terminals.

```bash
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=alertingResponseActions GF_UNIFIED_ALERTING_RESPONSE_ACTIONS_ENABLED=true make run
pnpm start
```

Open localhost:3000. Use the proposed [interfaces](contracts/interfaces.md) and [state model](data-model.md). Run focused checks after adding the planned packages and tests.

```bash
go test ./pkg/services/ngalert/responseactions/... ./pkg/services/ngalert/state ./pkg/services/ngalert/api ./pkg/services/ngalert/store -run 'ResponseAction|ResponseLink'
pnpm exec jest --no-watch --runInBand public/app/features/alerting/unified -t 'Response actions'
make test-go-integration-postgres
make test-go-integration-mysql
```

1. Create a restart POST with a secure sentinel header and host label. Test a recent worker against a 201 fixture and verify job ID and test history. Round-trip attachments through ruler, rules app, file and provider import/refresh. Verify omitted fields and explicit clearing. Exercise both service/namespace destinations and allowed and denied redirects.
2. For SC-01 run three evaluators sharing a database and signing configuration. Fire two workers for ten ticks, resolve one and refire it. Count two initial jobs and one new firing. Repeat to 100 distinct episodes with resolution enabled, pacing below quota. Expect 100 firing and 100 resolution jobs. Repeat across evaluation modes with notifications muted and a replica restart.
3. For SC-02 request manual rollback from Slack. Race duplicate chat/UI votes, self-votes and final votes for quorum 1–3. Verify zero early sends and one at quorum. Repeat with rejection, simulated two-hour expiry, edits and deletion. Cover tests and automatic resolution. Verify repeat acknowledgement and lead result access.
4. Inspect grouped messages across all channels. Fetch links without confirmation and verify no mutation. Confirm signed out for 4h instance, 8h region, rule scope and acknowledgement. Verify matchers, timeline and thread updates. Try altered parameters, repeated confirmation, preview and disabled organization links. Verify isolation and reuse after refiring. For SC-03 time ten phone users and require nine correct unaided responses within 30 seconds.
5. Return 400 with empty optional host and echoed sentinel. For SC-04 require eight of ten responders to identify the cause within two minutes and rate evidence sufficient. Compare all three views and replay curl after substitution. For SC-05 inspect storage projections, exports, logs and UI for zero disclosures. Check role and tenant matrix including deleted rules and sample-only tests.
6. Submit 61 concurrent distinct requests in a fresh organization. Verify at most 60 starts, visible failure and independent second tenant. Force network errors and 503 then success, expecting three automatic attempts and one manual attempt. Check counters, duration, one terminal summary and aggregate reports. Advance test clock past retention and verify cleanup. Disable instance and toggle independently and verify no dispatch.

## Implementation verification on 2026-12-24

The preview flag remains off. The implementation uses revisioned SQL documents with votes and attempts embedded in the run. API handlers coordinate the worker and storage. The confirmation page uses standalone JavaScript so signed-out users can load it without bootstrapping the Grafana application.

- Focused Go tests passed across the action, API, notifier, storage and managed rule packages. Role snapshots and model copy tests passed. The response action integration tests in the store and API packages passed on SQLite, PostgreSQL and MySQL.
- Four Jest suites passed with 52 tests. TypeScript and focused ESLint checks passed. Swagger validated the merged API as Swagger 2.0 with warnings. Generated changes unrelated to the feature were excluded.
- Chromium at 375 pixels with mocked endpoints performed a lookup on open, cleared the fragment and submitted once on confirmation. This check does not establish SC-03 or SC-04.
- The pinned notification dependency lacks the required native builders. The preview exposes signed annotation links and email buttons. Native grouped chat actions, identity callbacks, thread updates, the webhook schema and full template parameter support still require work. The provider fixture records expectations only.
- Open tasks include broader concurrency, authorization and browser coverage, alternate evaluation paths, link reuse and cleanup, usage aggregates, external releases and rollout rehearsal. No production deployment, provider validation or participant study was performed. Keep the feature disabled by default.
