# Plugin Hub validation guide

Run from the repository root after implementation. Use the versions in [plan.md](plan.md), a configured Go workspace, GCC, browser dependencies and disposable databases. The proposed Hub package, test providers and browser suite cases are implementation deliverables.

```bash
pnpm install --frozen-lockfile
go test ./pkg/services/pluginhub/... ./pkg/plugins/manager/... ./pkg/services/pluginsintegration/...
go test ./pkg/api -run PluginHub
pnpm exec jest --no-watch public/app/features/plugins/admin
```

Run TestIntegration cases against SQLite and repeat with the repository matrix using `make devenv sources=postgres_tests,mysql_tests`, `make test-go-integration-postgres` and `make test-go-integration-mysql`. Use synctest for renewal, retries and hourly reconciliation.

Start `make run` and `pnpm start` in separate terminals. For local preview enable pluginHub in the development feature toggle configuration and use a licensed test deployment or test-only entitlement provider. Run `pnpm e2e:playwright e2e-playwright/plugin-catalog-suite` against the local server. Have the Hub suite provision disposable account, signer, store, mock public distribution and target services. Use A with consenting stacks A1 and A2, opted-out A3, foreign B1 and separate admin, member, submitter, curator and A1 installer identities. Provide a queryable test source and unique sentinel credential.

## Acceptance runs

1. Toggle off, remove entitlement and disable enrollment separately. Verify hidden operations, no claims and unchanged unmanaged plugins. Enable as eligible admin. Try B1 and foreign entry IDs across reads and writes. Expect indistinguishable missing results. Check each role against the [contract](contracts/hub.md).
2. Submit private 1.0.0, verify first-review display and deny author approval. Approve as curator. Submit 1.1.0 with file and permission changes and verify the diff. Reject changed bytes under 1.0.0. Check public and private entries sharing an ID remain distinct. Install a separate approved public build on A1 and open it in a dashboard.
3. Approve a templated source while A2 is offline. Query on A1, restore and retry A2 twice. Expect one connection each and none on A3. Compare previews and inspect responses, Redux, logs, audit and telemetry for zero sentinel occurrences. Missing credentials must fail. Verify overrides survive updates and explicit replacement works.
4. Pin A1, approve compatible minor then major releases. Advance the test clock. Only A2 advances within its major. Unpin A1 and verify catch-up. Pause transfers and change pin, grant or approval before commit. Verify cancellation. Fail startup and configuration writes, restart between journal steps and verify [recovery invariants](data-model.md).
5. Exercise seven targets with two coordinator replicas. Expect at most five active deployments, queued excess and independent retry. Compare audit actors, pin counts and incomplete durations with fixture timestamps.
6. Run with denied external networking and recorded browser and server requests. Use only local sources and keys. Repeat submission through query with zero external attempts. Check off-source redirects and asset prefetch stop before contact. Rotate with overlapping keys, retire the old key and reload cached builds. Only the new key remains eligible.
7. Repeat fresh install, update and restart with unsigned internal IDs despite unsigned allowance, wrong authority or root, altered, extra, missing and unsafe archive files, and revoked pinned versions. Assert zero execution using a fixture startup marker, actionable errors and preservation of any eligible predecessor. Confirm running revoked versions are flagged.

## Implementation evidence and release gates

The OSS configuration has no deployment identity or workers. The API and background worker remain unavailable until an operator injects providers through `api.ServerOptions.PluginHub`. Keep the toggle off for ordinary OSS startup. A deployment needs all of the following before preview.

- Resolve membership, deployment entitlement, administrator status and stack-specific grants from authenticated identities. Validate service credentials through `WorkerAccess` on every lease operation. Implement `HubTarget` and preserve target markers through disablement.
- Supply the protected account signer and immutable private distribution store. Register custom source descriptors through the deployment's source registry. The connected catalog trusts the bundled Grafana key and keys provisioned independently by the operator.
- Connect the target runtime to staging, health checks, publication, restoration and protected configuration backups. Use a per-target directory outside discovery for durable journals. Target journals use atomic file replacement. Coordinator state and observations use SQL.
- Configure the Secrets Manager namespace mapping and decrypter, confidential version delivery and Grafana data source service. Verify the identity, organization, UID, template and lease at the delivery boundary.
- For isolated installations, run a local-only deployment with remote key retrieval, preinstall, update checks, analytics and CDN disabled. Keep egress restricted independently. The server rejects incompatible startup settings.

### Validation record

| Scenario | Evidence | Outstanding evidence |
|---|---|---|
| 1 | Disabled OSS providers, role and account checks, foreign stack and entry tests | Licensed deployment with live membership changes |
| 2 | SQL-backed multipart submission for apps, panels and data sources, attribution, replay, decision rollback, signed public archive and platform checks, browser source selection | Open the installed plugin in a live dashboard |
| 3 | Signed private data source, two consenting targets, A2 offline and restarted, A3 excluded, repeat worker runs, configuration readback, response and Redux sentinel assertions | First query using production confidential delivery and data source adapters |
| 4 | Virtual-time minor and major selection, generation fencing, pin and unpin, interrupted activation and lost-acknowledgment tests | Full process restart with real plugin and configuration backup |
| 5 | Two SQL store clients, seven targets, five initial leases, limit change, incomplete age and cancellation tests | Production load and reporting coverage |
| 6 | Local-only catalog denial, destination and redirect checks, rotation, overlap, immediate distrust, browser catalog interception | Whole-process browser and server egress capture in an isolated deployment |
| 7 | Archive and managed-directory rejection, trust and consent changes during work, revoked and superseded work, journal rollback | Restart and update with production target execution markers |

The four Playwright Hub cases ran with authenticated Grafana, a temporary local Chromium configuration and intercepted Hub API responses. They verify browser behavior. The Go integration tests use SQL-backed services, deterministic signer and distribution fixtures, and a target startup marker. Neither run establishes a production SC-006 result. The interrupted journal test restored an eligible predecessor and recognized a committed generation without starting it twice. A full operator backup and restore drill is pending.

### Rollout decisions

Keep private preview gated on production provider readiness, security review, an independently observed SC-006 run and the restore drill. No partner administrators were available for SC-005. Record zero trials and leave the success rate unknown until six administrators attempt preview, installation and a first query unaided. Require at least five successes. Enterprise general availability also requires the dashboards and operator guide. Enable Grafana Cloud in phases only after Enterprise validation.

At day 90, the deployment owner supplies eligible Enterprise accounts and paired unsigned-policy observations. The plugin management team reviews publication share, missing cohorts, installation median, update p90, outstanding ages and cancellations. Isolated operators review their reports locally. These ownership assignments are proposed and no day-90 outcomes have been collected.

### Reproduce the live fleet journey

Run `hub-fleet.spec.ts` only against a disposable test account. The test changes consent, installs builds, rotates keys, and retires a key. Set `GRAFANA_PLUGIN_HUB_FIXTURES` to a directory with `panel.zip`, `datasource.zip`, `minor.zip`, `major.zip` and `fleet.json`. Use three successive versions of the same data source, with a stable minor update and then a major update. In connected mode the panel ID must also have a public listing. The second public build must have a different ID.

Provide these JSON fields in `fleet.json`.

- `isolated` selects the network assertions. Run once per mode with fresh accounts.
- `dashboard` identifies a dashboard on A1 that uses the private panel. Set `panel` to its visible panel title.
- `destination` names the disposable HTTPS query service. Set `query` to the data source's query model. The service must accept the generated test token.
- `publicPlugin` identifies the separate compatible public fixture.

Point Playwright at A1 and authenticate a test administrator with submit, curate and A1–A3 installation rights. Begin with no consent or installations. Keep A2 offline until the initial data source query succeeds, then bring its worker online for retry. Capture server egress and worker execution markers in the deployment harness. The browser test blocks cross-origin requests in isolated mode. Role separation, server-side trust checks, archive rejection, failed activation, and recovery are covered separately in Go.

### Local checks

- Both frontend and backend development builds succeeded. Feature toggle generation, OSS Wire generation, translation extraction and the migration ID test succeeded. A fresh SQLite server returned HTTP 404 for an authenticated settings request with Hub disabled.
- The Hub, plugin manager and integration Go suites passed with the generated Graphite `node_modules` and `dist` directories temporarily outside the source fixture. Both directories were restored. With frontend dependencies installed, the legacy loader fixture follows pnpm symlinks outside the plugin directory.
- Ran `go test -p=1 -count=1 -run 'TestIntegration(PluginHub|FleetClaims|InterruptedActivation)' ./pkg/services/pluginhub ./pkg/api` with SQLite and with `GRAFANA_TEST_DB` set separately to MySQL and PostgreSQL. All three passed. This was the Hub subset of the database matrix.
- Plugin administration Jest checks, focused TypeScript and lint checks passed. The authenticated browser run used local Chromium and intercepted Hub responses. The separate live fleet case is skipped when `GRAFANA_PLUGIN_HUB_FIXTURES` is absent. No licensed test deployment or partner credentials were available in this checkout.
