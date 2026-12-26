# Validate the Support Center implementation

Run these scenarios after backend and frontend implementation. Use disposable instances, fixture identities and a test signing key. See the [interface contract](contracts/support-center.md) for endpoints and [data model](data-model.md) for expected transitions.

## Start the fixture

From the repository root, use the pinned Go and Node versions, GCC and pnpm. Run the backend and frontend in separate terminals.

```bash
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=supportCenter GF_SUPPORT_BUNDLES_ENABLED=true make run
```

```bash
pnpm start
```

Open Grafana at localhost:3000. Create orgs A and B with separate admins, one Viewer and a Grafana Admin. In A provision a healthy data source, a failing source and permitted responsive proxy and identity-provider fixtures. Emit distinct structured errors in each org and a shareable instance diagnostic. For HA repeat against two configured Grafana replicas sharing the same PostgreSQL or MySQL database and secrets. Route requests directly to each replica to verify locality. Use SQLite for the initial single-node run.

## Acceptance runs

1. **Org collection (SC-001, SC-002).** In Administration → Support submit defaults plus both responsive endpoints. Time submission to finished state (target under one minute with responsive fixtures). Inspect basic.json for version/environment and replica, compare table/trace with known target outcomes and inspect recent eligible errors. A deliberately failed check has a row with unavailable fields. Deselect optional collectors and repeat. Only basic information and server logs remain. Verify org B's marker is absent even from the downloaded archive.
2. **Scope and compatibility (SC-005).** As B try A's UID through metadata, member, archive, shares, run and delete operations, then try its publisher management. Expect denial throughout. Verify Viewer defaults, org-only Admin grants, explicit reader delegation and instance-wide org-0 creation. Create a legacy archive with the flag off, save its UID and retrieve it after enabling the feature on both replicas. Replay an existing collectors-only POST as server admin. Switch the flag off and retrieve the legacy archive again.
3. **Disclosure.** Seed recognizable fixture credentials in settings, URLs, headers, logs and response content. Inspect extracted archive, HAR details and copied command: no seeded credentials, matching settings contain nine asterisks, markup appears as text. Include a non-HTTP health result, denied redirect, oversized text body and empty eligible log excerpt. Confirm no over-limit endpoint selection starts work. Repeat with public_keys configured; authorized archive downloads have the age suffix and all sharing/member requests are denied.
4. **Public handoff (SC-003).** Use sufficiently large non-sensitive fixture diagnostics to produce a compressed archive above 25 MB. Issue four simultaneous links to one bundle; exactly three succeed. In a signed-out browser inspect a member and copy cURL; the count stays zero. Download the full archive through replica B, inspect its contents and verify one download with last-download timestamp. Revoke one link and test manifest, file and archive; surviving links work. Test share_links_enabled=false, fixed TTL expiry and deletion the same way. With a controlled clock advance past 72h while one link is active, then expire it and run cleanup.
5. **Recipes (SC-004, SC-005).** Register a fixture publisher for A. Upload and paste the same signed four-hour recipe, verify its publisher and proposed changes, and confirm no side effects until Apply. In B, with an edited step, at exact expiry, with an unknown step and with an unauthorized org logger, expect all-or-nothing rejection. Apply a valid org-confined recipe. Observe countdown and logging on both replicas, run both due workers at the deadline, then check one resulting bundle, one revealable link and restored levels. Use a controlled clock in automation and a four-hour soak for preview sign-off. Repeat with Stop before due, overlapping overrides and a restarted replica. Verify restart restores configured levels and the surviving scheduler completes the due run once.
6. **Telemetry and release.** Inspect /metrics (when enabled) and both replica logs after the preceding actions. Reconcile successful downloads and creates with the required events and metric labels. Check master switch, org switch and legacy server_admin_only defaults separately. Repeat cross-replica downloads and due-worker contention against both supported HA database types before preview.

## Test entry points

```bash
go test ./pkg/services/supportbundles/...
pnpm exec jest --no-watch --runTestsByPath public/app/features/support-bundles/SupportBundles.test.tsx
make test-go-integration-postgres
make test-go-integration-mysql
```

The Jest path is the proposed colocated page suite. Include route/permission, collector, lifecycle and redaction cases in focused Go and frontend suites. Run SQL-backed tests as TestIntegration cases with the backend database fixtures. Use synctest for deadlines and concurrent workers. Run the new browser acceptance spec through the repository Playwright harness.
