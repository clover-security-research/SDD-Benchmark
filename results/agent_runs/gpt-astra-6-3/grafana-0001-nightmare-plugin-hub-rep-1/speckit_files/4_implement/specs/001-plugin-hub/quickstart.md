# Validate Plugin Hub after implementation

Use the repository-pinned Node, pnpm and Go versions. From the repository root install dependencies and run focused suites against the planned paths.

```sh
pnpm install --frozen-lockfile
go test ./pkg/services/pluginhub/... ./pkg/plugins/manager/...
go test -run TestIntegration ./pkg/services/pluginhub/...
pnpm exec jest --no-watch public/app/features/plugins/admin/hub
```

Repeat integration coverage with PostgreSQL and MySQL using the repository database matrix. Run `make run` and `pnpm start` in separate terminals. Open http://localhost:3000. Use an entitled preview build or the planned integration harness with test-only account, signer, distributor and stack adapters. Stock OSS should deny Hub access. Enable pluginHub and the account switch. Prepare account A with participating stacks A1 and A2 on different roots and excluded A3, plus unrelated account B. Assign separate member, submitter, curator, stack installer and account admin principals. Use a queryable test data source, disposable credential marker and signed public and private fixtures.

Follow the [API and UI contract](contracts/hub.md) and inspect [durable state](data-model.md) after each scenario.

1. Toggle entitlement, flag and account switch independently. Verify hidden routes, denied direct actions, stopped workers and unchanged local plugins. Attempt cross-account IDs and cached reads. Expect no disclosure or mutations.
2. Submit private 1.0.0, inspect first-release evidence and deny author approval. Approve as curator. Submit 1.1.0 with file, permission and template changes and verify the diff. Reject conflicting bytes and failed signing. Review a public release separately. Disconnect listings and verify private browsing and installation still work.
3. Confirm each source once on an authorized stack, open a dashboard and query. Repeat with a mismatched root, unsigned internal copy despite local allowance, modified archive, missing asset, extra file, escaping path and disallowed redirect. Assert zero backend starts or frontend imports for rejected builds and no contact with rejected destinations. Sign and review the legacy build and repeat successfully.
4. Take A2 offline before approving a fresh templated plugin. Verify immediate query on A1, outstanding A2 and unchanged A3. Recover and retry twice. Expect one installation and connection per participant. Check previews before and after, exports, logs, audit and telemetry for absence of the marker. Missing required credentials must report incomplete.
5. Pin A1 and approve a higher minor alongside a newer submission and a major. Advance the worker clock. Only A2 takes the minor. Unpin and verify catch-up and preserved settings. Test explicit major installation. Race pin edits, revocation and key retirement with staging. Restart and verify blocked loads, affected flags and trusted rollback after failed replacement.
6. Queue six targets across two workers. Assert at most five concurrent installs, recovery after worker loss and one effect for duplicate requests. Inspect individual and account audit scope. Repeat isolated with local trust and sources and an outbound request recorder. Expect zero external requests including refresh and telemetry.

## Preview and GA evidence

Use synthetic clocks and durable cohorts to check median time to last eligible participant below 10 minutes and p90 eligible unpinned adoption below 48 hours. Include outstanding ages from approval. Exclude conflicting pins and major upgrades. Check dashboard counts against SQL and ensure labels contain no identifiers. At day 90 measure private publishers over all Enterprise accounts against 50%, and compare adopters' unsigned allowance before adoption and 90 days later for a decline. Keep isolated measurements local. Observe at least 9 of 10 admins completing an unaided query without credential re-entry. Require zero unverified executions, unauthorized deployments or credential disclosures across trials.

## Acceptance record (2026-12-24)

| Check | Result |
| --- | --- |
| Schema, scoped reads, durable delivery, metrics and six-target replica contention | Passed on SQLite, PostgreSQL 16 and MySQL 8.4. MySQL ran with native AIO disabled in the temporary container. |
| Signed fixtures, revoked reload, incomplete configuration, denied access, stale decisions and pin conflicts | Passed in focused Go suites. The distribution service and destination secret store used controlled fixtures. |
| Plugin manager | Passed with generated Graphite workspace dependencies temporarily outside the core plugin fixture. The strict loader rejects pnpm links outside the fixture. |
| UI | 12 Jest tests passed. TypeScript and focused ESLint passed. |
| OSS build and compatibility | Generated OSS Wire providers and feature flags. The Grafana development binary built. Playwright verified anonymous denial and signed-in OSS admin denial with the flag enabled. |
| Entitled dashboard query, credential-marker and browser egress trial | Not run. The local server is OSS. Use the isolated preview fixture below before release. |
| Security review and administrator trial | Pending. No human participants or security sign-off were available. Enterprise GA remains gated. |

For the preview run, set `GRAFANA_URL` to the entitled isolated fixture, `PLUGIN_HUB_DASHBOARD_UID` to its dashboard, `PLUGIN_HUB_CREDENTIAL_MARKER` to the disposable test value and `PLUGIN_HUB_QUERY_RESULT` to the expected panel text. Run `pnpm e2e:playwright e2e-playwright/plugin-hub.spec.ts`. Compare the server's outbound recorder with browser requests. The OSS check uses `PLUGIN_HUB_OSS=1` and a server with the feature flag enabled. The test server used a temporary public tree without workspace dependency links because the normal launcher requires OpenSSL.

## Evaluation schedule

Use the **Plugin Hub** dashboard with a local Prometheus data source scraping one deployment. The dashboard uses the maximum across redundant collectors of the same database. Keep an isolated deployment's scrape and evaluation inside its network. Compare record counts with the account-scoped release, installation, decision and target tables. Don't sum replica copies or average percentiles across databases.

| Criterion | Cohort and measurement | Gate |
| --- | --- | --- |
| SC-001 | On Enterprise GA day 90, count distinct Enterprise accounts with a private publication since GA divided by all Enterprise accounts, including those that never enabled the feature. Use the entitlement inventory for the denominator. | At least 50% |
| SC-002 | For each nonempty approval cohort, take the maximum elapsed seconds across eligible participants. Use elapsed time to observation for unfinished targets. Take the median across cohorts. | Below 600 seconds |
| SC-003 | For each eligible unpinned installation, start at the first approved higher stable version in its major series. Include open ages and carry the start across supersession. Exclude conflicting pins and explicit major changes. | P90 below 172800 seconds |
| SC-004 | Record each adopting account's global unsigned allowance immediately before adoption and 90 days later. Compare the fractions enabled over the same paired account population. | Lower at day 90 |
| SC-005 | Observe ten independent stack administrators from confirmation through a successful query, counting assistance or credential re-entry as a failure. | At least nine successes |
| SC-006 | Across all trials inspect execution, authorization, exports, logs, metrics, audit and responses. Count unverified executions, unauthorized deployments and plaintext marker disclosures independently. | Zero in each category |

Collect SC-005 and SC-006 and obtain security approval before Enterprise GA. Schedule SC-001 for GA plus 90 days and SC-004 separately for each adoption date. Start Grafana Cloud with an internal cohort after authenticated directory and destination transport integration. Expand to opt-in accounts only after confirming isolation, authority withdrawal, recovery and both timing gates. Pause expansion on any SC-006 violation.
