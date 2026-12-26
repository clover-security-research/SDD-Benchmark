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

## Implementation evidence, 2026-12-25 to 2026-12-26 UTC

This run used the local Compose services, PostgreSQL, Redis, RabbitMQ and Django's capture-only mail backend. No staging credentials, external wiki accounts, release calendar or evaluation participants were available. There is no release approval from this exercise.

### Environment and automated checks

- Used uv 0.12.21, pnpm 11.10.0 and the installed Node 22.20.0. React Router warned about the older Node version. Web, Admin, Space and API returned HTTP 200 on ports 3000, 3001, 3002 and 8000 respectively after rebuilding shared packages and restarting the dev servers. The worker registered all five dashboard tasks and received minute dispatches. The local API initially reported its MinIO endpoint as unreachable during setup.
- Applied generated migrations 0126 and 0127. The migration consistency check reported no changes. The lock check and Ruff checks passed. No dashboard data is seeded.
- The repository check passed all 56 tasks. Production builds passed for all three clients. Blocks passed 391 tests and Services passed 29. Locale synchronization passed for all 22 locales. The dashboard actions, help articles and audience notices use translated keys. Some secondary labels, messages and field names still contain English text.
- The serial Docker run was superseded by parallel coverage. A pre-existing test module generates different UUIDs during worker collection, so it ran separately. The parallel Docker run passed 1,705 tests. A single-worker run passed all 33 tests in the identity and dashboard modules, including the additional delivery and rollback scenario. The runs overlap. An initial direct host run could not reach the Compose-only RabbitMQ hostname. With the in-memory broker, all 1,705 parallel tests and all 18 separately collected identity tests passed. The final focused run included Analytics project scope, export history, mail notification and email utility regressions and passed 40 tests.

```sh
docker compose -f docker-compose-test.yml run --rm api-tests pytest -n 12 -q --ignore=plane/tests/contract/app/test_deploy_board_identity_readonly_app.py plane/tests/unit plane/tests/contract
docker compose -f docker-compose-test.yml run --rm api-tests pytest -n 1 -q plane/tests/contract/app/test_deploy_board_identity_readonly_app.py plane/tests/contract/test_dashboard.py
```

### Scenario results

1. Building passed API tests for 24 widgets, rejecting 25, rollback on overlap and out-of-bounds coordinates, ordered replacement and stale revisions. Manual pointer and keyboard trials and the concurrent two-writer browser race remain unverified.
2. Scope tests passed for reader-specific results and downloads, immediate removal of project visibility, guest copies, cross-workspace denial, management without read, owner suspension and transfer. Copying originally rejected UUID objects from the internal detail projection. Normalizing them before matching fixed the regression.
3. External tests used controlled DNS and JSON responses. They covered private approval, credential masking across the preview boundary, re-encrypted copies without readings, polling and permanent header removal across redirects. Live private endpoints and a full wall-clock cadence trial were not exercised.
4. Capture-only delivery tests passed for deduplication, repeated dispatch, individual envelopes with identical PNGs and ordered limited CSVs, skipped monthly dates, gap and fold handling, suppression and unchanged manual cadence. Disabling the workspace and draining a pending occurrence sent no further messages. Signed opt-out remained usable and the saved schedule was still present after recovery. No live SMTP delivery time was measured.
5. Publication tests passed for purpose isolation, independent page rotation, withdrawal across re-enable and anonymous projection. Space responses showed no-store and no-referrer. Only the embed route permitted cross-origin framing. A rate-limited response exposed the request path in Django logs during the first local exercise. Redacting it after URL resolution fixed that path. Host-specific framing in Confluence, Notion and Google Sites is unverified.

### Capacity and release gates

Run the optional capacity exercise explicitly in an isolated test stack with PostgreSQL configured for more than 300 connections. It uses a synchronized in-process Django test client per viewer and one number-widget definition repeated across the layout. It checks each returned value against two disjoint permission groups. It does not measure browser navigation.

```sh
cd apps/api
uv run pytest plane/tests/contract/dashboard_load.py -s
```

| Gate | Local evidence | Release status |
|---|---|---|
| SC-001 | 300 concurrent readers, 12 widgets. Initial cold p95 23,841 ms. After sharing equivalent calculations and coalescing open timestamps, cold p95 10,475 ms, warm 11,159 ms, measured reuse 90%. The 24-widget p95 was 10,315 ms. | Above 800 ms. Monday 09:00 browser trial outstanding. |
| SC-002 | 20 embed API reads had p95 425 ms. The 20,000-board selection and mocked dispatch took 0.41 s. The initial 100-read loop hit the default anonymous rate limit. The harness now isolates rate counters and samples 20 reads. | Above 300 ms. No actual 20,000-board calculation cycle measured. |
| SC-003 | Two distinct envelopes, identical report attachments, one actual-count event with count two. Suppression and disabled delivery verified locally. | Live two-minute delivery gate outstanding. |
| SC-004 | Automated scoped and anonymous cases passed. The load exercise returned the expected project-restricted values across all 900 result requests. | Staging review and wiki trials outstanding. |
| SC-005 | No participants available. No lead outcomes or success percentage recorded. | Ten independent lead evaluations outstanding. |

Local Compose uses a separate refresh queue with two refresh processes and four default worker processes. Production deployments can select the queue with DASHBOARD_REFRESH_QUEUE. Measure queue lag, refresh-cycle duration and throughput under representative staging data before sizing or setting rollout dates. The measured local scan excludes broker and calculation cost. Staging, limited rollout and general release dates remain unassigned.
