# Validate Support Center after implementation

Use a disposable checkout/database with the toolchains pinned by `go.mod` and `.nvmrc`, GCC, pnpm and a browser. Prepare two orgs, an org Admin in each, a server admin, a Viewer, identifiable org-specific data sources and logs. Provide a responsive HTTP data source, a failing test service, a configured proxy and an approved HTTP redirect fixture. Use a test publisher keypair and a signed envelope matching [the contract](contracts/support-center.md). Use the real support trust anchor only for release verification.

## Start and run focused tests

From the repository root, install dependencies and launch the backend and frontend in separate login shells.

```sh
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=supportCenter make run
```

```sh
pnpm start
```

```sh
go test ./pkg/services/supportbundles/... ./pkg/infra/log/...
pnpm exec jest --no-watch --runInBand public/app/features/support-bundles
```

For the storage matrix use `make devenv sources=postgres_tests,mysql_tests`, followed by `make test-go-integration-postgres` and the matching MySQL integration target. Exercise deterministic clock advances in Go tests for deadlines and retention. Run browser scenarios on SQLite and repeat scope, retention, issuing and scheduled work against two Grafana processes with the same database, configuration and signing trust, distinct ports and instance identities.

## Acceptance runs

1. **Collect and diagnose (SC-01/02).** Open Administration → Support in org A. Time a default submission until Complete on the responsive fixture; expect under 60 seconds. Inspect basic.json for version and replica, recent ordered log lines for a known error, and summary for org A targets. Add the failing identity endpoint and retry. Check every redirect, a failed target with missing fields and a successful target in the same bundle. Compare both viewers' Copy as cURL to the sanitized request observed by the fixture. Seed test-only credentials and HTML response text; inspect all extracted files, UI and clipboard for masking and inert rendering. Test 11 endpoints, an unsupported scheme and an out-of-policy redirect; invalid selections must fail before work, and disallowed hops must receive no request.
2. **Scope and upgrade (SC-05).** Before upgrade save an instance download URL and archive. After upgrade compare its bytes and check instance/0 in the server admin list. Submit the historical request with the authorized server admin's local credentials:
   
   ```sh
   curl --user admin -H 'Content-Type: application/json' \
     --data '{"collectors":["basic"]}' http://localhost:3000/api/support-bundles
   ```
   
   Expect 201, a pending UID and an eventual download at the original API shape. Try org B's UID from org A on status, file, download, share, revoke and delete. Check storage and worker outputs for org A data only. Verify Viewer denial, delegated read-only access and both values of server_admin_only. Turn the flag off and repeat the two legacy operations.
3. **Public grant and retention (SC-03).** Create an unencrypted archive over 25 MB. Issue two labeled links, browse one in a signed-out window, then download it through the other replica. Check count and timestamp only on that link. Interrupt a transfer and confirm the count stays fixed. Race two requests for the last slot and expect one success. Revoke one grant while keeping another open; repeat file and archive requests. Test deletion, unknown token, share disablement and expiry for identical denials. Advance the test clock beyond hour 72 with a valid link, then beyond its fixed deadline. Downloads must never postpone removal. Repeat with an age recipient configured; authorized download should decrypt with the fixture identity, while viewer and share operations are denied.
4. **Trusted recipes (SC-04).** Paste or upload a valid four-hour internal recipe in org A. Verify it fails before enrollment, succeeds after enrollment and remains untrusted in org B. Check the preview's publisher, instance-wide logger impact, endpoints, deadline, collectors and sharing choice. Remove the key between preview and Apply and expect zero work. Repeat with tampered, expired, overlong, mixed valid/unknown-step and sharing-disabled fixtures. Restore trust, apply successfully and inspect both replicas' effective log levels, countdowns and status card. After four hours expect prior levels and exactly one org bundle plus the requested active link. Repeat with early stop and with overlapping runs; stopping the latest must reveal the prior active level. Restart a replica during the trial and confirm it starts with baseline levels and an empty ring. Kill the claiming worker during follow-up and confirm another publishes one result.
5. **Observability and rollout.** Inspect Grafana's metrics endpoint and usage report after these runs. Verify the histogram by scope, successful public-download counter, bounded usage dimensions and one structured service info event per specified action. Inspect logs and traces for unintended tokens. With mixed versions first leave the new feature disabled; complete an old pending job and download it on upgrade. Enable only after all serving replicas support the contract.

Record elapsed collection time, tested replica identities, observed access decisions and failures against the [data-model invariants](data-model.md).

## Implementation verification, 2026-12-25

Two local Grafana processes used the same PostgreSQL database with distinct replica identities. A default org collection completed on replica-b. Submission through signed-out download took 1.789 seconds for 576 bytes, with no configured data sources. The archive contained basic.json, connectivity/summary.json, folders.json, plugins.json and server-logs.txt. The other replica served the archive and returned 404 after revocation. An administrator of a second org received 404 for foreign status, manifest, download and link inventory, 400 for a forged org ID and 201 for collection in their own org.

Targeted integration tests ran on SQLite, PostgreSQL and MySQL. All five Support Center Jest suites passed (seven tests). The frontend and backend builds succeeded during implementation. These checks cover parts of SC-01–05. The large-transfer, mixed-version, browser and live worker-failure scenarios still need qualification.

A real four-hour recipe was applied at 12:54:10 UTC using a disposable org publisher, with follow-up due at 16:54:10 UTC. At the time of recording, completion had not been observed. The accelerated follow-up retry and early-stop integration test passed independently.

Production publisher enrollment requires the authenticated Grafana Labs Support public key from the release process. The implementation has no fixture fallback. Nightly remains disabled. Preview and GA rollout are pending their release gates.
