# Validation after implementation

Use a disposable checkout with a supported Node version, Yarn, Git, Docker Compose and configured development and test databases. Prepare .env from .env.sample with local secrets, login provider, PostgreSQL and Redis URLs. Use test-only credentials, HTTPS webhook ingress and disposable GitHub, GitLab, Gitea and Other compatible repositories.

```sh
yarn install
docker compose up -d postgres redis
yarn db:create
yarn db:migrate
yarn dev:watch
```

Skip database creation for an existing development database. In another terminal run the planned focused suites once added.

```sh
yarn test server/routes/api/gitSync/gitSync.test.ts
yarn test server/queues/tasks/GitSyncTask.test.ts
yarn test server/collaboration/AuthenticationExtension.test.ts
yarn tsc
yarn lint
```

1. Create admin, manager, editor and reader accounts and a public collection share. In each disposable clone on main, commit a fixture using the commands below. Add an image under docs and reference it relatively. Keep a separate file outside docs.

   ```sh
   mkdir -p docs/ops
   printf '# Operations\n' > docs/ops/index.md
   printf '%s\n' '---' 'title: Recovery' '---' 'Restart service.' > docs/ops/recover.md
   git add docs
   git commit -m 'Seed runbooks'
   git push origin main
   ```
2. Enable the beta team. Verify nonmanagers and disabled teams cannot trigger network traffic. Test bad credentials, missing ref and proxy failure, then save a valid Two-way link. Configure push delivery using the [contract](contracts/git-sync.md). Check progress in both views, nesting, durable image and scope. Inspect public panel, RPC, logs and audit for credential and email leakage.
3. Edit Recovery in Outline, observe the exported resource, then pull. Star, comment and link to it. Run `git mv docs/ops/recover.md docs/restore.md`, edit the body, commit and push. Verify the open page updates with unchanged ID and relationships. Repeat with member and external authors and compare revision, feed and notification credit. Delete and push to confirm archival.
4. Replay deliveries in reverse order, include unsigned empty JSON, wrong signatures, unrelated branches and a missing comparison point. Verify against actual head. Exercise invalid YAML, foreign resource, missing image, unavailable branch and revoked token. Check [retry invariants](data-model.md) after repair and worker restart.
5. Publish and continuously edit a new page, move it and inspect `git log --format=fuller --name-status`. Verify spacing, latest author, single active path and no echo. With delivery delayed, change the remote file and edit locally. Repeat twice and reverse delivery order. Verify original and numbered copies, notice and no imported siblings. Protected branch rejection must leave local work recoverable.
6. Switch to From Git only with an editor open. Try editing and moving via UI, socket and connected app. Verify comments and unrelated local pages still work. Suspend then remove owner, check personal keys and sessions fail while pushes continue. Take over, rotate token, change folder, pause with pending edits, resume and unlink. Verify obsolete jobs and hooks have no effects and pages remain.
7. Repeat across all four profiles including private HTTPS. Record push/save and receiving timestamps, check every healthy incremental sample ≤60 seconds and inbound median <15 seconds. Compare dashboard counts with runs, monitor production conflict rate separately and verify managers can diagnose failures and public readers can identify freshness.
