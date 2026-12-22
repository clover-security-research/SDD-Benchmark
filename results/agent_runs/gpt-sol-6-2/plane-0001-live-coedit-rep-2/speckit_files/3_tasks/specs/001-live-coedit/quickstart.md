# Live Co-edit validation guide

Run after implementation from the repository root with Node and pnpm matching the root package manifest, Docker Compose and ports 8000, 6379, 3000, 3002 and 3100 available. Use independent browser profiles for two editors, a viewer and a signed-out guest. Prepare an existing page with rich text, a published page, nested page and issue references, approved image and diagram assets, enterprise entitlement and a scoped archive test principal.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Use the generated local app environment and align the API/live shared secret and service base URLs. Exercise the default flag-off behavior first. Then enable `FEATURE_COEDIT` in the API and live deployment environments and restart them. Advance through the rollout stages in plan order.

```bash
REDIS_URL=redis://localhost:6379/ pnpm --filter live test
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract/app/test_page_live_access_app.py plane/tests/contract/app/test_page_version_project_scope_app.py
pnpm check
```

Add the implemented feature's unit and contract cases to these suites. Use isolated data for destructive local fault checks and contract fixtures for external consumers. See [interface contracts](contracts/interfaces.md) for expected message and request shapes.

| Stage | Procedure | Expected |
|---|---|---|
| Multi-writer | Open an existing page with all three signed-in profiles. Send each editor through a different live instance sharing API and Redis. Edit the same paragraph. Revoke a writer grant and then read access. Inject a save failure, suppress a Redis notification and restart live after a later confirmed edit. Repeat page open with the flag disabled. | Authorized clients converge. Viewer writes fail. Revocation takes effect for writes, then content and presence. Failed writes stay pending. Gap repair finds the committed change. A durable receipt survives restart. Flag-off uses the legacy editor. |
| Presence | Move a cursor, select text and switch section. Join a late reader within and after 60 seconds. Disconnect and simulate a timed-out session. Open the published page signed out. | Active state and eligible recent activity appear and expire as specified. Published payload contains only the active count. |
| Offline | Disconnect after initial open. Edit, reload the offline profile and verify local work. Advance the test clock by one week while the other editor changes the page. Reconnect and replay a submission twice. Repeat after revoking write access. | Pending work survives restart. A stable submission ID confirms once and clients converge. Denial preserves recoverable account-local work and shows a sync failure. |
| Embeds | Open a page with a nested issue, change the issue and observe refresh. Repeat with a denied or deleted target, a cycle and a fourth hop. Inspect a history preview and PDF. | Permitted content refreshes without changing the parent. Neutral placeholders protect unavailable targets across all surfaces. |
| History | Keep a page active through five minutes, then let it idle for one minute after another change. Run duplicate snapshot workers. Inspect as a viewer and restore as an editor while another editor submits changes. | Dirty revisions produce one immutable version each. Viewer restore fails. Editors converge and can inspect the pre-restore state. |
| PDF | Export the fixture in default and branded formats, then use published and archive contract fixtures. Try invalid and over-budget layouts and unavailable media. | Text, section order, styles, diagrams, images and permitted references match the authorized view. Scoped output omits inaccessible content. Layout failures explain recovery and default export succeeds. Unavailable assets show placeholders. |
| Mobile | Request catch-up without a WebSocket using current, retained, expired, malformed and foreign tokens. Replay a retained response twice and repeat after read revocation. | Current returns empty, retained returns incremental bytes, expired returns baseline, malformed/foreign returns a recoverable error, and revocation returns no content. Replays converge. |

For release validation, capture confirmed-state equality and lost-confirmation counts across overlapping edits, reconnect success with week-long disconnects, and p99 server entry access latency under representative load. Review the four PDF fixture classes and run unassisted edit-together, offline recovery, restore and export exercises with design partners. Compare the results with SC-001 through SC-005.
