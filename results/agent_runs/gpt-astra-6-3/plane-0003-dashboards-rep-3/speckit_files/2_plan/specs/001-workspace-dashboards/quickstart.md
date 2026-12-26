# Dashboard validation after implementation

Use a disposable checkout with Docker Compose, Node ≥22.22.0, pnpm 11.10.0 and uv 0.12.21. Configure local API and Space origins, a capture-only SMTP server, a controlled JSON fixture server and a test clock for worker tests. Run from repository root.

```sh
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Check API on 8000, Web on 3000, Admin on 3001 and Space on 3002. Verify migrations, worker and Beat are ready. In another terminal run the following checks.

```sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit plane/tests/contract
pnpm --filter=@plane/blocks test
pnpm --filter=@plane/services test
pnpm --filter=@plane/i18n sync:check
pnpm check
docker compose -f docker-compose-test.yml down -v
```

Use [contract](contracts/http.md) for assertions and [state transitions](data-model.md) for concurrency and clock fixtures.

1. **Build.** Start empty. Give Lena projects A and B. Seed A with two high open items and one low, B with one urgent completed item. Add ten older low open items and set one overdue. Save EMEA Ops with high/urgent state bars, overdue number and oldest ten open rows. Expect 2 open and 1 completed in bars, matching drill-ins, one overdue and ten sorted rows. Move, resize and reopen. Race two additions at 23, expect one success and one conflict. Reject invalid grids and widget 25 without changes.
2. **Scope.** Invite A-only editor and guest viewer. Editor can select both projects for a completion line. Warm as Lena then verify guest sees only A across chart, table, drill-in, CSV and PNG. Change temporary priority, reopen and verify reset. Duplicate as guest and verify private independent ownership. Revoke A during presentation and verify empty data on five-minute refresh. Check unrelated admin management without private read, cross-workspace denial and stale-save warning.
3. **External.** Test controlled private source directly and via redirect before and after self-managed approval. Verify masked preview, unit, history and functioning copy. Simulate timeout, oversized response and nonnumeric path before and after success, then recover. Verify editor-only diagnostics, cross-origin header removal and 5/15/60-minute cadence. Disable instance external use and verify no polling or displayed samples.
4. **Email.** Schedule Monday 08:00 Europe/Warsaw to a member and external mailbox with duplicate address input. Compare individual messages, owner values, PNGs and limited CSVs within two minutes. Unsubscribe one and send now, checking unchanged next due time. Replay dispatch, skip February 31, exercise Warsaw 02:30 spring gap and autumn repeat, and delete before pending handoff. Expect one per subscribed address per occurrence and none after deletion.
5. **Publish.** Inspect anonymous HTML and responses directly and framed in Confluence, Notion and Google Sites. Expect table count 10 and no rows or identifying content. Remove a widget, rotate page only, alter and expire embed, disable and re-enable at each level. Confirm withdrawn credentials stay invalid. Remove owner, verify publication and delivery suspension, then transfer and verify new scope.
6. **Release evidence.** Run a staging browser workload with 300 simultaneous viewers, 12 widgets, mixed permissions and 20,000 recently opened boards. Record cold and Monday 09:00 warm navigation-to-render p95, embed p95, reuse and full refresh time against [plan targets](plan.md). Compare activity and metrics with fixture counts. Repeat Analytics and email export regression tests. Have ten leads independently build, share, schedule and explain the three audiences. Require at least eight successes and zero unauthorized results.
