# Validation Quickstart — Alert Response Actions

Run after implementation in a local or isolated staging environment. Use the versions pinned in `go.mod`, `.nvmrc` and `package.json`, GCC for SQLite, and test destinations under your control. For HA, use three Grafana replicas with one supported SQL database and independent evaluation enabled in the test org. Give replicas consistent link verification configuration and give Grafana an externally reachable test URL for notification links.

```bash
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=alertingResponseActions make run
# Run the frontend watcher in a second terminal.
pnpm start
```

Configure the controlled HTTP destination in the operator allowlist. Give a test Editor library write and rule write, a Viewer rule read, and three test users independently granted approval. Use the sandbox contact points and Grafana-managed rules. See the [interface contract](contracts/interfaces.md) and [data model](data-model.md) for expected shapes and states.

| Scenario | Exercise and expected result |
|---|---|
| Test and diagnose | Create an HTTP action with typed inputs and a secure header. Test a sample and a readable real instance. Submit a missing input and a missing label. Check actionable errors and no destination calls on invalid input. Return a long error body and an echoed credential. Check status, header names, at most 4 KiB response preview and redaction in detail, curl and logs. |
| HA episode | Attach an Automatic action and fire two instances. Observe at least ten evaluation slots across three replicas. Expect one run per instance and attachment for the episode. Resolve with behavior disabled, then enable resolve (also test Manual mode), fire again and resolve. Expect a new firing episode and exactly one eligible resolve run per instance. |
| Approval arbitration | Test each quorum from one to three with concurrent decisions routed to different replicas. Check self-vote denial and duplicate message after state transition. Race final vote with rejection and expiry and verify a single outcome. Check zero calls before quorum and on rejected or expired runs. |
| Attempts and quota | Return retryable failures from an explicitly safe destination. Check bounded backoff, shared attempt quota and stable run identity. Interrupt a worker during an unsafe invocation and check Outcome uncertain without repeating the effect. |
| Chat and notification | Deliver to Slack bot and webhook, Teams, HTML email and JSON webhook. Open or preview anonymously and check zero effects. Confirm Silence 4h twice and check one silence. Confirm a custom region matcher for eight hours and check scope. Confirm Acknowledge and find it on the timeline. Check altered, expired and revoked links and verify login and permissions for Run and decisions. |
| Permissions and history | Open the same run from all three surfaces as a Viewer with rule read. Check that launch, edits and credentials are inaccessible. Repeat with a different org. Detach or delete the action and check stale launches fail while history remains accessible. Check retention with shortened staging settings. |
| Provisioning | Import/export a Grafana-managed rule with attachments and an older rule with no attachment field. Check stable identities and mode/resolve round-trip. With a compatible provider build, apply an action and attachment, refresh and verify a subsequent plan shows zero drift. |
| Usability | Time first unassisted anonymous silence and missing-label diagnosis. Record completion against the 90% targets of one minute and two minutes respectively. |

Run the implemented targeted suites from the checkout root.

```bash
go test ./pkg/services/ngalert/responseactions/... ./pkg/services/ngalert/schedule/...
go test -run TestIntegration ./pkg/services/ngalert/store/...
pnpm exec jest --no-watch --runInBand public/app/features/alerting/unified/response-actions
pnpm e2e:playwright e2e-playwright/alerting-suite --grep 'Alert Response Actions'
```

Run concurrency/storage cases on SQLite, PostgreSQL and MySQL using the repository integration test environment. Use injectable clocks or `testing/synctest` for deadline and retry tests. Use the controlled destination's received-request count to verify effects independently of Grafana history.

## Implementation validation record

- The preview remains disabled by default. Attachment writes have a separate operator switch for mixed-writer deployments.
- The pinned notification library supports a preset silence ID through `UpsertSilence`. It constructs its template factory and receivers internally, so the request-scoped `responseLink` helper and named controls across the notification renderers require an upstream integration point.
- Provider CRUD and attachment acceptance require a compatible Grafana provider release. No compatible provider version or apply/refresh/no-drift result has been established in this workspace. A provider must document whether it supports write-only secure header inputs and how it protects any sensitive state it persists.
- The backend packages, generated Wire graph and TypeScript compiled. Ten response-action RTL/MSW cases and the 30 adjacent instance timeline cases passed.
- The targeted storage suite passed on SQLite, PostgreSQL 17.4, and MySQL 8.0.32. It exercised approval and rejection races, deadline expiry, concurrent scheduled observations, quota contention, retry and lost-lease recovery, capability revocation, acknowledgement replay, and stable silence reconciliation.
- Playwright discovered the guarded-run and invalid-link cases. The execution attempt timed out after 60 seconds while the harness was still building the backend, before the browser tests ran. The complete browser journey and notification contact-point matrix have not been verified.
- Grafana operations currently require a manual launch or a test. Automatic execution uses HTTP actions. The capability confirmation path uses the rule version as its rule-policy generation, so editing the rule invalidates its previously issued links.
- SC-001–005 require end-to-end workflow and staging validation. No first-attempt or usability results have been recorded.
