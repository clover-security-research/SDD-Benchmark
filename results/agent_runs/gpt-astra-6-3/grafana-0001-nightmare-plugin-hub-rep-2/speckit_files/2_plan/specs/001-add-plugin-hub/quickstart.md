# Validate Plugin Hub after implementation

Use a disposable entitled Enterprise or Cloud test environment with the account adapter, envelope encryption, private HTTPS object store and configured stack identities. The OSS default denies activation. Follow [interfaces](contracts/hub.md) and [state transitions](data-model.md).

## Build and run

From the repository root with pinned Go and Node versions, pnpm and GCC, run after implementing the planned packages.

```bash
pnpm install --frozen-lockfile
make gen-feature-toggles
make gen-go
go test ./pkg/services/pluginhub/... ./pkg/services/pluginsintegration/pipeline
go test -run TestIntegration ./pkg/services/pluginhub/...
pnpm exec jest --no-watch --runInBand public/app/features/plugins/hub
```

Run the SQL integration suite against PostgreSQL and MySQL using the repository integration targets as well. Set `pluginHub = true` under `[feature_toggles]` in conf/custom.ini. Start `make run` and `pnpm start` in separate login shells for local development. Open Grafana on localhost port 3000. Use isolated runtimes for fleet checks.

## Acceptance walkthrough

1. Bind accounts A and B. Give A an admin, author, curator, reader and target installer with independent rights. Disable toggle and entitlement separately. Expect no Hub reads, writes or deliveries and unchanged ordinary plugin workflows. Restore both, activate and generate separate keys.
2. Submit a legacy panel for A with signing requested for its exact stack roots. Verify first review, account isolation and author approval denial. Fail signing on an internal ID and confirm no review or load. Approve as curator, then submit a changed version and inspect file and permission differences.
3. Submit and approve a data source with a test destination and unique dummy secret. Inspect reader responses, exports, audit, traces and errors before and after one-click install. Expect only configured indicators and a working dashboard query. Repeat the request and verify one connection. Try a conflicting local connection and denied destination. Verify no changes.
4. Exercise fixture archives with missing, extra or changed files, escaping paths, altered assets, disallowed redirects and cached sources removed from policy. Repeat startup with wrong root path, wrong-purpose key, retired key and local unsigned allowance. Expect zero invalid loads. Rotate with retention first to verify migration. Check that prefetch alone never registers a plugin.
5. Enroll six empty A stacks and leave another out. Approve a new release. Observe at most five concurrent jobs and no installation on the excluded stack or B. Pin one, manually install on the excluded stack, then approve a stable minor, prerelease and major. Trigger reconciliation with the test clock. Only unpinned installations advance to the stable minor. Verify a same-ID public candidate cannot replace the publisher.
6. Pause staging with a test barrier. Pin or revoke before commit and verify stale activation fails. Restart a pinned revoked copy and verify refusal. Interrupt another stack during cutover and verify prior configuration and version recover. Retry only failed targets. Confirm audit attribution, successful peers and unpin catch-up.
7. Disconnect public catalog access and verify private browsing. In custom-source mode inspect outbound requests during signing, installation, key maintenance and reporting. Expect only internal registered services. Remove trust and verify refusal.
8. Compare usage charts with seeded waiting and completed rollouts using the plan's thresholds. Have ten preview admins identify destination and auth mode and install unaided. Require at least nine successes and zero unauthorized changes, secret disclosures or unverified loads across trials. Record security review before GA.
