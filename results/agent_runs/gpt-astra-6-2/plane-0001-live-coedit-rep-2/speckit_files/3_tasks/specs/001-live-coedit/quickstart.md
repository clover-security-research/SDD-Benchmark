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
