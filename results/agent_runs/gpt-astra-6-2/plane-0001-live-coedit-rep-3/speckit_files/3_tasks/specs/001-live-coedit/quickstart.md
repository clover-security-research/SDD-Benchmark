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
