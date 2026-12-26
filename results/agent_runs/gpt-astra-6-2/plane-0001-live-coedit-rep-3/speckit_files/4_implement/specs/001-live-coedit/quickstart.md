# Validate Live Co-edit after implementation

Use Node 22.22, the repository pnpm version, Docker Compose and three isolated browser profiles. From the repository root run:

```sh
./setup.sh
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Use Admin on localhost:3001 to initialize the instance and Web on localhost:3000 to create a workspace, project and formatted page. Start with FEATURE_COEDIT disabled in the API configuration. Verify ordinary edits, reopening and publishing. Enable the gate and required stages for the fixture workspace and restart the API/workers and development services with their updated configuration. For cross-instance tests run a second Live process in another terminal:

```sh
PORT=3101 HOSTNAME=live-b pnpm --filter live dev
```

Point one test provider at each Live port (3100 and 3101), using the same session origin, API, Redis and PostgreSQL. Create two writers, a read-only viewer, an explicit publication, a public guest and a separately scoped archive audience. Use an allowed and a restricted source, an image, a diagram, a table spanning two PDF pages and labeled reference paragraphs.

| Trial | Actions and pass condition |
|---|---|
| Durable multi-writer | Open the legacy formatted page on both instances. Insert distinct tokens at the same cursor simultaneously. Compare ordered text, title, formatting and sequence on both writers and the viewer. Stop both Live processes after an acknowledgement and before scheduled capture. Restart and reopen. Both insertions survive. Submit a read-only edit and invalid/oversize fixture messages. Verify unchanged head and continued editing by the other writer. |
| Revocation and awareness | Move a selection across a named section. Join late as viewer and Portal guest. Both can identify the passage. Inspect projected fields for restricted emails and anonymous guests. Leave and advance the test clock five minutes. Recent activity expires. Downgrade one writer and revoke one reader across instances while sending changes. After the barrier the former can only follow, the latter receives no more updates. |
| Offline and restart | Load the page, disconnect one writer and edit. Restart its browser or device offline, advance fixture time seven days, then sign in to another account and verify isolation. Edit a different section online. Reconnect the original writer, interrupt a replay and reconnect twice, including duplicate and reordered submissions. Both sections converge with one receipt per change. Repeat after removing write access. The offline view identifies denied work and the shared page remains unchanged. |
| Embeds | Insert an issue and page, including a nested reference. Change each source and follow the update live and on a late join. Test a cycle, deleted source, denied source and sixth level. Check current page, revision preview, restored view and export for the same generic block with no source label or content. Adjacent permitted blocks remain readable. |
| Revisions | Keep editing for five simulated minutes, then edit once and idle for one minute. Check dated captures. Restore as a writer against an observed base while a second writer inserts a paragraph. Confirm both clients converge on restored content plus that paragraph, and inspect the immediate pre-restore and new restore versions. Repeat without concurrent edits and check exact selected host content. A viewer's restore is denied. |
| PDF | Download the same revision as member, public guest and archive job. Compare extracted labels and visually inspect headers, footers, cover, fields, headings, lists, tables, diagrams, image aspect ratios, nested embed text and page breaks. Verify each audience's restricted blocks, and a placeholder for failed media. Try an unsupported field and an over-budget layout. Expect actionable errors without a partial file. |
| Mobile catch-up | Save a baseline and position. Disconnect, make three successive edits, then request changes with limit one. Make a fourth edit between batches. Collect the first three through the frozen upper bound, resume for the fourth, then poll for an empty result. Retry a batch and compare sequences. Try expired, future and foreign positions, then baseline recovery with pending work. Follow the [HTTP contract](contracts/coedit.md). |
| Rollback | Disable the gate while a client has pending work. Open the page in the legacy editor, edit and publish. Enable again, reconnect the pending writer and verify all accepted and pending content converges. |

Run focused checks from the repository root:

```sh
pnpm --filter live test
pnpm --filter @plane/editor exec vitest run
pnpm check
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
```

For release qualification, repeat multi-instance and restart trials under representative concurrency. Record divergent or manually repaired sessions divided by completed multi-writer sessions (below 0.1%) and fully acknowledged exactly-once replays divided by eligible reconnect attempts (above 99.5%). Measure primary Grants decision latency including cold and warm page lookups, and report p99 below 10 ms separately from total socket setup. Keep fixtures and telemetry free of document text and profile fields. Require every labeled PDF item and all three selection-visibility trials to pass. Run the mobile adapter against real native storage and the archive contract against the actual Vault consumer during integration.

## Running the repository fixtures

Set `FEATURE_COEDIT=1` and `COEDIT_COHORTS='{"trial":"mobile"}'` in the isolated API. Set the same private `COEDIT_SERVICE_TOKEN` for the API and both Live processes. The archive snapshot endpoint uses a separate `COEDIT_ARCHIVE_TOKEN`. Enterprise layouts require the workspace UUID in `COEDIT_ENTERPRISE_WORKSPACES`. Keep the fixture credentials in a temporary directory outside the worktree.

With the migrated test API and two Live instances running, create the shared trial page and three sessions. Set `COEDIT_PORT_A`, `COEDIT_PORT_B` and `API_BASE_URL` to the fixture addresses.

```sh
export COEDIT_ROOM_FIXTURE="$(mktemp -d)/room.json"
(cd apps/api && DJANGO_SETTINGS_MODULE=plane.settings.test uv run python manage.py shell < plane/tests/integration/seed_coedit.py)
pnpm --filter live exec vitest run --maxWorkers=1 tests/coedit-room.test.ts tests/coedit-replay.test.ts
```

Set `COEDIT_REVIEW_PDF` to an output path when running `tests/coedit-export-render.test.ts` to retain the rendered acceptance document. The media fixture serves an approved attachment from a local HTTP server.

For the concurrent replay trial set `COEDIT_LOAD_CLIENTS=12`. For rollback, seed a second page with a different fixture path, set `COEDIT_ROLLOUT_FIXTURE` to that path and set `COEDIT_LEGACY_API` to an API process sharing the database and Redis with the gate disabled. Run `tests/coedit-rollout.test.ts` in the same Live package. Wait for both Live listeners and their Redis subscriptions before starting the tests.

## Qualification record

The repository trial used PostgreSQL 15, Valkey 7, two independently running Live processes, two API processes with opposite gate settings, and the built Web and Space clients. The fixture used two member writers, a project guest with read-only access, an anonymous publication reader and a time-limited archive job.

| Criterion | Observed result |
|---|---|
| SC-001 convergence | Twelve clients across both Live processes submitted distinct changes to the same page. All twelve reached the same committed sequence and identical content. Every marker appeared once. A separate two-writer trial reopened from persisted state and denied the viewer's write. No manual repair was needed in these trials. |
| SC-002 replay | All 12 eligible clients received the same receipt on retry. There were 12 distinct committed sequences. HTTP-to-WebSocket retries also returned one receipt. With the origin disconnected, Chromium reopened the saved page, edited a passage, closed the tab, and reopened the pending edit offline. Restoring connectivity replayed it into the primary database at sequence 43. Browser-device and SQLite adapter tests also exercised isolation and interrupted writes. These sample sizes do not establish production failure rates. |
| SC-003 admission | Four independent API workers with established primary connections measured 400 distinct active pages, then repeated those 400 lookups. Earlier query plans produced cold/warm p99 of 12.29/7.29 ms and 27.35/8.50 ms. Constraining the host lookup before joining membership reduced the first measured cold/warm p99 to 3.84/3.21 ms. A repeat under concurrent browser and service activity returned 9.62/15.79 ms. That warm run exceeded the 10 ms target. The checked-in benchmark subsequently measured 5.95/4.73 ms. The interval includes the policy lock and primary access decision and excludes transport setup. |
| SC-004 PDF | Member, publication and archive downloads produced PDF files. The eight-page acceptance document preserved its labeled sections, 100 table rows, proportional image, diagram labels, nested reference, failed-media placeholder, cover, header and footer. Checked extracted text and rendered page images. |
| SC-005 selections | Three isolated Chromium profiles opened the built Web and Space routes. Both the read-only Web editor and the Portal reader highlighted the same three characters selected in a heading. The member editor highlighted the five-character passage selected by the anonymous guest. A paragraph typed in the Web editor appeared in both other clients. The protocol trial also checked the approved display name and rejection of client-supplied profile fields. |
| Rollback and compatibility | With the gate disabled, the legacy project publication endpoint returned 200. A legacy edit and title change survived reactivation alongside an offline edit made before rollback. Replaying the pending change twice returned the same receipt. |
| Release dependencies | The native mobile application and the Vault consumer are outside this checkout. The SQLite storage fixture, restartable catch-up adapter and authenticated archive HTTP fixture exercise the repository contracts. End-to-end runs in both consuming applications remain required before enabling their stages. |

To repeat the four-worker latency trial with the fixture environment exported, run `(cd apps/api && uv run python -m plane.tests.integration.measure_coedit_grants)`. It seeds and removes 400 isolated page records. Measure deployment traffic before promoting the cohort.

The full Docker API run passed 1,718 of 1,719 tests. The cycle-owner contract failed with the instance base URL unset, reproduced on the original checkout, and passed when rerun with `APP_BASE_URL` and `WEB_URL` configured. The final focused API run passed all 32 tests, including concurrent commits, publication, archive and rollback. The configured two-instance Live suite passed all 89 tests. The editor and services suites passed 30 tests each. Migration drift and locale-key checks passed.
