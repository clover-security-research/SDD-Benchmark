# Validate Support Center after implementation

Use the Go and Node versions in go.mod and .nvmrc, GCC, pnpm and a disposable checkout database. Run from repository root. These are future acceptance checks. The plan step does not install the feature.

```bash
pnpm install --frozen-lockfile
go test ./pkg/services/supportbundles/...
pnpm exec jest --no-watch public/app/features/support-bundles
GF_FEATURE_TOGGLES_ENABLE=supportCenter make run
```

In another terminal run `pnpm start`. Open http://localhost:3000 with the local admin account. Leave server_admin_only enabled. For the planned browser suite run `pnpm e2e:playwright --grep "Support Center"` with GRAFANA_URL unset for managed tests. For HA use two Grafana processes on separate ports sharing a test PostgreSQL or MySQL database and identical settings. Set GRAFANA_URL to the first and direct cross-node requests to the second. Repeat Go integration tests with the repository database matrix using `make test-go-integration-postgres` and `make test-go-integration-mysql` where available.

## Acceptance exercises

1. Before enabling, submit a collector-only request from the existing server page and retain its download URL. After upgrade confirm unchanged download, instance orgId zero, server list and defaults. Repeat with toggle off. Disable organization access and confirm server access remains.
2. Create organizations A and B with distinct source and log markers. Give Dana admin only in A. Include an Editor, Viewer and delegated Enterprise reader. Follow the [contract](contracts/support-center.md) to build in A with healthy and failing sources and two permitted test URLs. Confirm newest-first pending then complete, replica identity, scoped logs, summary, HAR details and safe copied command. Repeat with empty sources, unsupported health, redirect limit, timeout, long body and eleven endpoints. Confirm no foreign markers, credentials or active markup. Force archive failure and verify no download. Check direct foreign IDs and instance collector submissions are denied, reader cannot mutate and ordinary users lack access.
3. Race four share requests across nodes. Expect three active grants. Open two in separate signed-out sessions. Preview then download a valid archive over 25 MB. Only that grant advances once. Revoke on the opposite node, then test expiry, deletion and sharing disabled against all public endpoints. Use a controlled test clock for [retention boundaries](data-model.md). Repeat with age public_keys and expect authorized encrypted download only.
4. Use signed test fixtures with a test-only Labs key and local publisher in A. Compare B, remove trust between preview and Apply, alter content and advance past expiry. Expect no effects. Exercise invalid durations, overlapping names and unsupported steps. Apply two short overrides and a delayed shared bundle, stop logging and terminate the scheduling process. Confirm restoration, one result on the survivor and one successful claim. Repeat with natural expiry, process restart, actor permission loss and sharing disabled before completion. Verify event counts and bounded metric labels.
5. Record 20 default trials with two sources and two endpoints responding within two seconds each. Require 19 builds under one minute and first-bundle diagnosis in 9/10 incident exercises. Require zero cross-organization disclosures and invalid-link successes, all valid large transfers successful and all levels restored. Run a four-hour failover exercise with exactly one scheduled bundle. During 90 days after GA compare participating customers’ ticket request and receipt timestamps against the 2.6-day baseline, targeting median below one day. Use ticket data outside Grafana metrics.
