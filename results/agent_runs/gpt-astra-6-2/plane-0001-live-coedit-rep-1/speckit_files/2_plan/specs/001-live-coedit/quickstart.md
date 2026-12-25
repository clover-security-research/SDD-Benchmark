# Live Co-edit validation guide

Run these acceptance scenarios once the planned feature has been implemented. Use a disposable checkout and database, Node ≥22.22, pnpm 11.10.0, Docker Compose, two independent editor accounts, a workspace reader, a published-page guest, and a mobile device. Configure test Grants, page publication and Vault adapters with explicit allow, deny, revoke and unavailable decisions. Repeat audience scenarios with the production adapters before rollout.

## Start Plane

From the repository root in a fresh checkout:

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Setup generates local environment files. Open web on port 3000 and Space on 3002. Set FEATURE_COEDIT in the server configuration and advance one stage at a time in the order in [plan.md](plan.md). For cross-instance tests start a second Live process against the same API and Redis with a distinct hostname and free port. Route one client to each instance. For mobile cold-start tests use an HTTPS origin reachable from the device so offline shell caching is available.

## Acceptance run

| Scenario | Actions and expected evidence |
| --- | --- |
| Legacy and initialization | With the flag off, edit and reopen a legacy page and read a published fixture. Enable multiplayer. Join simultaneously on new, empty, title-only, binary and HTML-backed pages. Each opens once with the correct title/body. Disable after committed edits and confirm the legacy reader sees them. |
| Concurrent write and recovery | Put two editors on different instances and join a reader. Insert distinct phrases into the same paragraph simultaneously. Reader edits are denied. Stop the accepting instance immediately after an acknowledgement and before the next checkpoint. Reopen on the other instance. Compare title/body and committed head on all three clients; both phrases appear once in the same order. Submit malformed, oversized and wrong-room fixtures and verify head and peer state stay unchanged. |
| Presence and access | Select text and view a section, then join late as colleague and guest. Compare current and recent activity, names, email visibility and public positions. Advance the fixture clock over five minutes and verify old events disappear. Revoke membership or expire the session during typing; further writes and restricted reads stop. Make the decision service unavailable and reconnect; access is denied. |
| Offline and account switching | Visit a page on desktop and mobile, disconnect, edit, terminate the app and reopen offline. Verify edited content and pending status. Switch accounts/workspaces and verify isolation. Advance the clock seven days, edit elsewhere, then reconnect as the original writer. Interrupt after server commit before ack and retry, including duplicate and reordered updates. Both contributions appear once and the queue drains. Repeat after revocation; local work stays blocked and the shared head stays unchanged. |
| References and versions | Embed a page containing an issue. Change both sources while the parent is open and verify current projections on live, late join and dated preview. Include cycle, sixth hop, deleted/private and unpublished sources; inspect guest response and rendered view for neutral placeholders with no restricted labels. |
| Checkpoint and restore | Edit through a five-minute boundary, then disconnect the last editor after another edit. Verify both dated checkpoints. Compare versions, restore on an idle page, and repeat while a second client adds a distinct paragraph after the writer's observed base. All clients converge, including after restart, and earlier versions remain inspectable. Reader restore is denied. |
| PDF | Export the same fixture as workspace reader, guest and scoped Vault job. Include multiline text, a diagram, wide and tall images, missing media, nested embeds, cover, header, footer and section styles. Compare every PDF page with that audience's reference for order, legibility, proportions, clipping and metadata. Revoke a source before download. Exceed the five-second layout allowance and check typed error, absence of partial output and successful default retry. |
| Short mobile reads | Use the bootstrap and changes requests in the [contract](contracts/interfaces.md) without opening a socket. Make three edits, request single-change batches, interrupt and retry the second batch. Resume with the saved cursor; check contiguous sequences and an empty final batch with the same cursor. Repeat with expired, foreign and future positions; only an authorized caller gets a refresh instruction. |
| Release samples | Run concurrent-edit and reconnect fixtures repeatedly under representative load, log eligible episode counts and failures, and compare rates and decision p99 against SC-001, SC-002 and SC-004. Record device comparisons and signed-off PDF fixtures for SC-003 and SC-005. |

## Run automated checks

```bash
pnpm --filter live test
pnpm --filter @plane/editor test
pnpm check
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
```

Extend the editor's existing use-yjs-setup tests, Live Hocuspocus integration and PDF suites, and Django unit/contract tests with the failure and recovery cases above. Use disposable test volumes for teardown. Expected protocol fields and storage invariants are defined in the [contracts](contracts/interfaces.md) and [data model](data-model.md).
