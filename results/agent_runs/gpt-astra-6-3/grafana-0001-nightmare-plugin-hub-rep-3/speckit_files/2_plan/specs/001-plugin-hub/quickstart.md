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
