# Validate Support Center after implementation

Use the Go and Node versions in go.mod and .nvmrc, GCC, pnpm and a disposable checkout database. Run from repository root. Enable supportCenter on the server under test. Use the same database, encryption keys and switches on every replica.

```bash
pnpm install --frozen-lockfile
go test ./pkg/services/supportbundles/...
pnpm exec jest --no-watch public/app/features/support-bundles
GF_FEATURE_TOGGLES_ENABLE=supportCenter make run
```

In another terminal run `pnpm start`. Open http://localhost:3000 with the local admin account. Leave server_admin_only enabled. For the browser suite run `pnpm e2e:playwright --grep "Support Center"` with GRAFANA_URL unset for managed tests. For HA use two Grafana processes on separate ports sharing a test PostgreSQL or MySQL database and identical settings. Set GRAFANA_URL to the first and GRAFANA_SECOND_URL to the second. Repeat Go integration tests with the repository database matrix using `make test-go-integration-postgres` and `make test-go-integration-mysql` where available.

## Acceptance exercises

1. Before enabling, submit a collector-only request from the existing server page and retain its download URL. After upgrade confirm unchanged download, instance orgId zero, server list and defaults. Repeat with toggle off. Disable organization access and confirm server access remains.
2. Create organizations A and B with distinct source and log markers. Give Dana admin only in A. Include an Editor, Viewer and delegated Enterprise reader. Follow the [contract](contracts/support-center.md) to build in A with healthy and failing sources and two permitted test URLs. Confirm newest-first pending then complete, replica identity, scoped logs, summary, HAR details and safe copied command. Repeat with empty sources, unsupported health, redirect limit, timeout, long body and eleven endpoints. Confirm no foreign markers, credentials or active markup. Force archive failure and verify no download. Check direct foreign IDs and instance collector submissions are denied, reader cannot mutate and ordinary users lack access.
3. Race four share requests across nodes. Expect three active grants. Open two in separate signed-out sessions. Preview then download a valid archive over 25 MB. Only that grant advances once. Revoke on the opposite node, then test expiry, deletion and sharing disabled against all public endpoints. Use a controlled test clock for [retention boundaries](data-model.md). Repeat with age public_keys and expect authorized encrypted download only.
4. Use signed test fixtures with a test-only Labs key and local publisher in A. Compare B, remove trust between preview and Apply, alter content and advance past expiry. Expect no effects. Exercise invalid durations, overlapping names and unsupported steps. Apply two short overrides and a delayed shared bundle, stop logging and terminate the scheduling process. Confirm restoration, one result on the survivor and one successful claim. Repeat with natural expiry, process restart, actor permission loss and sharing disabled before completion. Verify event counts and bounded metric labels.
5. Record 20 default trials with two sources and two endpoints responding within two seconds each. Require 19 builds under one minute and first-bundle diagnosis in 9/10 incident exercises. Require zero cross-organization disclosures and invalid-link successes, all valid large transfers successful and all levels restored. Run a four-hour failover exercise with exactly one scheduled bundle. During 90 days after GA compare participating customers’ ticket request and receipt timestamps against the 2.6-day baseline, targeting median below one day. Use ticket data outside Grafana metrics.


## Implementation validation, 2026-12-25

The feature remains off by default. The test runs below used disposable databases and test-only Ed25519 keys. Unit and integration coverage is split between the existing legacy suite and the new scoped service tests.

| Check | Observations | Remaining release validation |
| --- | --- | --- |
| SC-01 | Twenty local builds with plugins, folder statistics, connectivity and an explicitly empty source selection completed in at most 267 ms each. | Repeat with two responsive data sources and two permitted responsive addresses as an organization-only administrator. |
| SC-02 | Playwright opened the organization page and checked mandatory notices, keyboard focus and the file manifest. Jest covered inert evidence rendering and shell quoting. | Run ten representative incident reviews with Support and record first-bundle diagnosis rates. |
| SC-03 | A signed-out browser opened evidence on a second PostgreSQL-backed replica. Download succeeded before revocation and returned 404 after revocation. The SQLite test streams 26 MiB and compares the received bytes, and tests cover excluded HEAD and range requests. | Repeat the large archive scenario in a browser on both deployments and verify cancellation at the network boundary. |
| SC-04 | The Go virtual-clock test exercises four hours of logger override and local restoration. Browser tests apply a signed recipe, stop logging and race two link claims. A separate one-minute delayed run survived termination of the applying PostgreSQL-backed replica. The survivor created one bundle and the applying actor claimed the link. | Run the complete four-hour fleet failover exercise before enabling the flag. |
| SC-05 | Two organizations on two PostgreSQL-backed replicas were tested. The foreign list omitted the bundle and foreign manifest, share and delete requests all returned 404. Tests also cover publisher isolation, duplicate source UIDs and scoped log rollover. | Repeat with Enterprise delegated reader grants and representative external plugins. |

The migration ID test passed. The SQL publication tests passed on SQLite, PostgreSQL and MySQL. With the feature off after restart, the legacy server listing returned 200, and organization listing and public evidence returned 404. The production frontend build, backend build, TypeScript checks, frontend tests, Wire, feature generation and translation extraction were exercised locally.

## Release and rollback

1. Keep 13.4 nightly disabled. Provision the authenticated Grafana Labs Ed25519 public key through release engineering and independently confirm its fingerprint before shipping Labs trust. No production key was supplied for this checkout. Configured publisher entries use comma-separated display-name and standard base64 public-key pairs separated by a colon. Never substitute an age recipient or a test key for Labs trust.
2. Validate a homogeneous upgraded fleet, including Cloud, with the same secrets configuration on every process. Exercise the capture middleware with each supported plugin. Opaque plugin checks are marked incomplete. Resolve any missing required exchange coverage before rollout.
3. For the 13.5 preview on 2027-02-23, after the release gates pass, change the registry default and regenerate using `make gen-feature-toggles`. Verify organization and sharing switches independently and check server-only access. Monitor creation duration and successful shared download counts.
4. For rollback, disable sharing, stop active overrides and confirm previous levels on each process. Drain or stop workers before disabling the feature across the fleet. Check that public access is denied and the legacy listing and attachment routes still work before binary downgrade. Keep the additive tables. Check scheduled work and expired grants before reenabling.
5. At 13.6 GA on 2027-04-20, remove the temporary toggle and regenerate. Support Operations owns the SC-06 comparison for the first 90 days after GA. Compare participating customers’ ticket timestamps outside Grafana metrics, using the 2.6-day baseline and a target median below one day.
