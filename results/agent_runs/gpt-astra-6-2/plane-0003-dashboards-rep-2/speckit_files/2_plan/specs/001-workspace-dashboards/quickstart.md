# Dashboard validation guide

Run after implementation. Use Node ≥22.22, the root package.json pnpm version, Docker Compose, and the uv version pinned in apps/api/pyproject.toml. Use separate test inboxes or a local SMTP capture service configured through Plane instance email settings. Run the following from the repository root.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up --build -d
pnpm dev
```

Open web on port 3000 and instance admin on 3001. Confirm API availability on 8000 and that worker, beat-worker, broker, Redis, PostgreSQL and storage are healthy. Enable the workspace feature flag. For embed checks also run the deployed proxy/web configuration on a test hostname and use a separate HTTPS wiki page.

## End-to-end acceptance

1. Create workspace owner Lena, member Tomasz, a guest and an unaffiliated admin. Create projects A/B with three/five high-priority items. Give Lena both project memberships and the guest A only. Add a workspace-shared high-priority Number and Table over both projects. Reopen in separate browser profiles in both orders. Expect eight and three respectively, with matching rows, PNG, CSV and drill-in from a grouped chart. Remove the guest’s project access while logged in. The next result and export must be empty. Restore it for subsequent tests.
2. Switch to Private, make Tomasz editor, then select Specific people and grant the guest viewing. Verify visibility in listings at each step. Tomasz can pick both owner projects and sees only personal eligible results. Admin can manage grants without reading private report content. Reorder and resize, save defaults and reopen. Guest overrides affect only their session. In presentation check hidden navigation and a read at five minutes. Duplicate as guest, edit copy, verify independent ownership, private defaults and no collaborators/publication/digests. Transfer the original to Tomasz and verify changed picker and digest scope, then transfer back.
3. On self-managed, use a controlled non-loopback HTTPS JSON fixture returning a numeric reading. Approve its private host as workspace admin. Test once, select path/unit, add a sparkline and observe the selected refresh interval. Test a permitted redirect and verify the destination sees only authorized headers. Verify masked preview, retained credential after a unit edit and working independent duplicate. Change destination and verify replacement is required. Exercise timeout, invalid path, oversized body and removed approval. Expect last good value plus warning, editor-only bounded diagnostics, or unavailable before first success. Disable instance external metrics and confirm testing and scheduled fetch stop.
4. Schedule Monday 08:00 Europe/Warsaw to one member and one external inbox. Inspect the next due occurrence with a controlled worker clock. Scheduled delivery reaches both inboxes separately within two minutes. Compare inline numbers, light-mode PNG bytes and one CSV per Table. Figures must match Lena’s saved view and sender must match workspace settings. Unsubscribe from one inbox and use Send now. Exactly one new message and one manual send activity entry with count one should appear. Exercise monthly day 31 and both DST transitions with a frozen clock.
5. Create a ten-item Table and publish. Open the anchor and an iframe signed out. Inspect network payloads, accessible table views and decoded CSV/PNG against [the anonymous contract](contracts/dashboards.md). Remove a widget and repeat its old data URL. Rotate, then disable public access at each policy level independently. Immediately retry old page, embed, individual widget and download URLs, including warm hits. Expect no report data. Re-enable with fresh credentials, check 365-day expiry and confirm a prepared embed performs zero SQL reads. Test Redis unavailability and delayed pre-change preparation jobs.
6. Race two editors at the 24-widget and five-digest limits. Attempt a 21st external address. Verify the error identifies the limit and prior content remains intact. Inspect creation/deletion, sharing and public-access activity. Have design partners independently build, maintain, duplicate and embed the regional report using the help guidance. Record completion and any need for spreadsheets (SC-005).

## Automated checks and performance

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Include renderer fixtures, scoped queryset parity, DST, limits, expiry, source policy, cache fencing and duplicate task delivery in the new feature suites. Run frontend unit tests for grid placement, filter isolation, secret edit state and audience-specific actions using the Vitest package scripts introduced or extended during implementation.

In a production-shaped staging tenant, seed 20,000 active dashboards, 12 widgets each, varied owner and viewer memberships, plus inactive controls. Record machine/worker counts and cache state. Synchronize 300 separate browser sessions opening a 12-widget board and measure navigation to final populated widget. Repeat at the Monday 09:00 peak with preceding owner prewarm and with cold keys to report misses separately. Measure cache hits/eligible reads, widget compute median/p95, embed navigation to populated frame, and batch start to final completion. Pass at p95 <800 ms for the board, ≥90% peak reuse, embed p95 <300 ms and ≤5 minutes for the complete active set. Check inactive controls are skipped, independent external cadence holds, and digest delivery stays within two minutes during refresh load. Compare workspace telemetry against harness counts and measure external success/latency with controlled success and failure fixtures.
