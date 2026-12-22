# Change Events Validation

Run on a build containing the implementation and production schema migrations. Use the checkout's pinned Node and Go versions, SQLite for the smoke test, and an isolated Grafana data directory or disposable checkout. Use local test credentials. The provider scenarios require webhook fixtures or test installations for each native producer, and the Terraform scenario requires the matching provider build.

From the repository root:

```sh
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=changeEvents make run
```

In another terminal, run `pnpm start` if frontend assets are served by the development server. Sign in at `http://localhost:3000` as the local admin. Create two test orgs, a manager with rights in both, and an annotation reader without source write rights. Use the source administration page to create one source with a service and environment, add the target org, and send a test event. Follow the [interface contract](contracts/interfaces.md) for request shape and response codes.

| Scenario | Procedure and expected result |
|---|---|
| Connect and protect ingress | Send fixtures for all four formats to the same source setup, including a label override, an unsupported authenticated event, a bad signature, an invalid payload, an expired Generic timestamp and requests exceeding a lowered test rate limit. Accepted deliveries yield IDs and one event per healthy org. Ignored and rejected requests add no events or silences. |
| Investigate | Use a new service-variable dashboard, a linked dashboard or folder, and an existing unlinked dashboard. Check automatic defaults and editor overrides, time range, service/environment selections, wildcard service coverage, text and kind filters, and markers. In Explore run the Grafana Annotations query with tag `change` and enable the opt-in overlay. Open a rule with the service label and confirm its six-hour results. |
| Enrich and inspect | Send known public and approved private commits and a fixture that causes an upstream error. Check title, author, review and diff counts; changes stay visible on failure. Check repeated lookups and scope isolation. Compare raw bytes as owner writer, replay using separately supplied credentials, and confirm destination and annotation readers cannot inspect raw data. |
| Silence | Enable the window and send start, repeat start, then finish or fail for the same deployment ID. Check matching and nonmatching alerts in both orgs, expiry extension, origin links and immediate expiration. Repeat with a short window and omit completion to verify native expiry. Test a terminal event without a window and a start missing a deployment ID. |
| Manage and recover | Remove the creator's target membership and verify delivery continues. Attempt an unauthorized destination edit. Rotate and exercise both signing secrets within and outside the overlap using an injected clock in integration tests. Disable and check Gone. Delete an active source and send during retention, then restore with original settings and history. Disable a deleted source, restore it, and verify it remains disabled. Test quota counting, org deletion, purge and annotation expiry with controlled clocks. |
| Provision and release | Apply, update, disable, delete and restore a source through a provisioning file and the Terraform provider. Verify a provider refresh does not expose credentials and that two successive applies converge. Start Grafana with the preview toggle off to verify surfaces and processing are gated. |
| Load and recovery | Distribute signed fixture traffic across multiple sources within per-source limits. At 50 valid deliveries/s/instance measure request-to-ack and ack-to-visible in every healthy target. Require the thresholds in the [plan](plan.md). Restart workers after acceptance and fail a single target during processing. Confirm recovery creates one projection per target and check for duplicate silences after an ambiguous Alertmanager response. Verify counters, lag, window gauge, sanitized logs, audit entries and usage signals. |

After implementation, run targeted suites from the repository root:

```sh
go test ./pkg/services/changeevents/... ./pkg/services/annotations/...
pnpm exec jest --no-watch public/app/features/change-events public/app/features/dashboard-scene
```

Run the applicable Go database matrix suites with SQLite, PostgreSQL and MySQL and browser scenarios in the dashboard, Explore and alerting Playwright suites. Use preview test sessions for first-attempt onboarding. Evaluate GA adoption, comparable support ticket volume and IRM usage against the specification's success criteria.
