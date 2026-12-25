# Quickstart for Live Co-edit

Use this guide on the implementation build. It exercises one existing rich-text page through independent participant sessions. Read the [interface contracts](contracts/interfaces.md) for message shapes and the [data model](data-model.md) for version and receipt semantics.

## Start a local acceptance environment

Use a disposable checkout with Node 22.22 or newer, Corepack, Docker and Docker Compose v2. Run the setup script once in a fresh environment. It copies the example environment files over local files and installs the pinned pnpm dependencies.

```sh
./setup.sh
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Sign in through the web app on port 3000. Django listens on 8000 and Live on 3100. Once the initial live build completes, start a second Live process in another terminal against the same API, database and Redis.

```sh
PORT=3101 pnpm --filter live start
```

Pin one writer's WebSocket to each Live port using the test client's provider URL. Confirm the connection on each server. Create two writers, a page reader who lacks access to a nested source, a user with no page access and a signed-out published-page guest. Create a separate workspace and an enterprise layout. Seed a page with paragraphs, a formatted list, a diagram, an image and a deliberately unavailable image. Publish it and then add a distinctive draft-only line. Provide recipient-scoped Portal, Vault and publication fixtures alongside the two web profiles. Use a mobile browser with persistent site storage for the disconnected restart test and the HTTP mobile contract harness for interrupted catch-up.

## Automated checks

From the repository root run the affected package suites and the isolated backend suite. Run the scenarios below against the same build. Passing existing baseline suites alone does not demonstrate feature acceptance.

```sh
pnpm --filter live test
pnpm --filter @plane/editor test
pnpm check:types
pnpm check:lint
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
```

## Acceptance run

1. **Flag and migration.** With `FEATURE_COEDIT` off, edit and publish the seeded page through the existing UI. Enable the stages in order on the test workspace: multi-writer, presence, offline sync, embeds, version history, export, mobile catch-up. At each boundary exercise its scenario and confirm the following stage is still unavailable. Compare the initial document to its original content and formatting.
2. **Multi-writer and presence.** Insert distinct text simultaneously at the same position from the two Live servers. Compare both documents, the reader and a late joiner for identical order and exactly one copy of each insertion. Reject a reader edit, a malformed or over-limit update and an unauthorized private join. Other participants continue editing. Check cursor, selection, section, name, avatar and permitted email in active and late-join presence. Change profile visibility and rejoin within 60 seconds, then again after expiry. The guest sees only permitted public profiles and published sections. Revoke a connected writer and expire a reader's grant. Verify downgrade or disconnect and fresh decisions on rejoin. After an acknowledged edit but before a scheduled snapshot, disconnect everyone, restart both Live processes and compare a fresh join with the last acknowledged document.
3. **Disconnected writes.** Open the page on web and mobile before disconnecting. Edit offline, close the app, reopen offline and check surviving content and pending status. Use a controlled clock or a retained week-old queue while a colleague edits another paragraph online. Replay with duplicate and out-of-order delivery and a disconnect immediately after the durable commit. Verify both contributions, a single receipt per edit and synced status after confirmation. Switch account and workspace and verify isolation. Repeat after revoking write access. The author's edits remain locally visible as unsynced and a fresh authorized reader sees the unchanged server state.
4. **References.** Embed a page block and an issue, including a nested source. Change the source while the parent is open. Compare current and late-arrival views without editing the parent. Remove source access while the reader is connected. Compare live, reopened, history and exported output for authorized and restricted readers, including restricted titles. A deleted source, circular branch or sixth hop yields a placeholder and its readable sibling survives. Verify a guest sees only published, readable sources.
5. **History.** Edit continuously for five minutes, then make another change and idle for one minute. Check dated snapshots at both boundaries and no redundant idle snapshot. Preview each as a reader. From a writer, restore the older snapshot while the other writer inserts into a separate section. Verify convergence, restore attribution, retained concurrent text, inspectable pre-restore state and current access filtering of historical references. Attempt restore as reader and confirm the version stays unchanged.
6. **PDF.** Export the multi-page fixture from the workspace, Portal guest download and Vault archive fixture with different recipient access. Compare each PDF page visually against its readable editor or published view for text, block order, formatting, diagrams, images, nested sources, page breaks and clipping. Check the cover, header, footer and section styles plus title, date and author. The unavailable image shows a placeholder. Use the integration media stub to verify blocked private destinations and absent external credentials. Exercise an unsupported field and templates beyond five seconds or 64 MiB. Confirm an actionable failure, no complete download and successful retry with the standard layout.
7. **Mobile catch-up.** Record the confirmed version, make three distinct edits, then request subsequent changes. Interrupt after a confirmed batch and resume from its ending version. Retry that batch and compare the final document with a live copy at the stated endpoint. Request again at the head and expect an empty set. Try an obsolete, unknown or different page's version with pending local edits. Verify an authorized refresh retains the queue. Revoke read access between batches and confirm the next request discloses no page data.

## Release evidence

Record counts of divergent or manually repaired sessions divided by completed multi-writer sessions (target below 0.1%), and successful unassisted syncs divided by reconnections with pending edits and valid write grants (above 99.5%). Record sample sizes and repeat under cross-server reconnects and restarts. Time authorization from receipt to decision, including cache misses and invalidation, and report the 99th percentile (below 10 ms). Retain persona results and per-recipient PDF comparisons. Every reference PDF must pass visual review and each persona must complete its permitted story unaided with all restricted material withheld.

### Local implementation verification, 2026-12-25

| Criterion | Observation | Release assessment |
|---|---|---|
| SC-001, convergence | Across two completed two-process rollback runs, 0/2 sessions diverged or needed manual repair. Both sockets received the writes. A fresh reader after both processes restarted saw each insertion once. Disabling coedit, editing the title through the legacy API, and re-enrolling on both replicas retained the title and both contributions. | Functional sample only. A production-frequency estimate needs more sessions. |
| SC-002, reconnection | 1/1 simulated reconnect with pending changes, an independent edit and a lost receipt synced automatically. A controlled week-old base recovered through a differential. Desktop Chromium and Pixel 7 emulation both reopened and retained local edits after an offline reload (2/2 profiles). | Replay and browser persistence passed separately. The browser fixture primes production assets and scoped local state. |
| SC-003, authorization | Timing started at Live's authorization call and included the Django round trip on misses. With 10 invalidations and 90 hits, the final p99 was 104.99 ms. The preceding two-node run measured 97.89 ms. Separate samples gave 99.69 ms and 109.70 ms with colocated services. | Misses exceed the 10 ms target. Hold rollout. |
| SC-004, PDF | Compared three four-page PDFs generated from the Django workspace, Portal and Vault projections. Workspace included the restricted source and draft ending. Portal omitted both. Vault omitted the source and retained the ending. Reviewed layout and page bounds on all twelve pages. A separate media test verified a permitted raster and the unavailable-image fallback. | Local recipient fixtures passed. Production consumer verification is outstanding. |
| SC-005, personas | Automated fixtures exercised two writers, restricted reader, denied user, published guest and distinct export recipients. Revocation, grant expiry and publication withdrawal were exercised before delivery. | Zero human participants were available. An unassisted completion rate cannot be estimated. |

The implementation uses cumulative stages. The journal retains at least 4,096 recent deltas, compacts in batches of 128, and keeps receipts and a checkpoint for older replicas. Enterprise layouts use a workspace allowlist. Portal and Vault use separately authenticated, preprovisioned grants. External Grants, Portal, Vault and native mobile deployments were unavailable for this run.

To reproduce the socket test, build Live, start a flagged Django API and an unflagged API against the same disposable database, and point both at the test Redis service. The test starts and restarts its own Live processes on ports 3100 and 3101. From `apps/api`, generate a fixture at a new private path:

```sh
uv run python manage.py shell -c "from plane.tests.fixtures.coedit_live import seed_live_fixture; seed_live_fixture('/tmp/coedit-sessions.json')"
```

Export `COEDIT_TEST_FIXTURE` with that path, `API_BASE_URL` with the flagged API origin, `COEDIT_LEGACY_API_URL` with the unflagged origin, and the matching `REDIS_URL` and `LIVE_SERVER_SECRET_KEY`. Run `pnpm --filter live test` from the root. The fixture contains session cookies and should be deleted after the test. Run `pnpm --filter @plane/services test` for the mobile client. After a production web build, run `pnpm --filter web test:coedit` with Playwright Chromium installed.
