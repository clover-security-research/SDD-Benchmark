# Scheduled Backups validation guide

Run these checks after implementing the plan. Use a disposable Outline instance with PostgreSQL, Redis, and a MinIO bucket reachable through an operator-approved endpoint. Use the Node and Yarn versions from package.json, configure the checkout’s development environment, and provision test admin, overlapping collection managers and collection reader accounts.

```sh
yarn install
yarn db:migrate
yarn build
yarn dev
```

For watch mode, use `yarn dev:watch`. Run the collocated scheduled backup and restore tests by filename using `yarn test <path-to-test>`, followed by `yarn lint` and `yarn tsc`.

| Scenario | Procedure and expected result |
|---|---|
| Destination | Connect MinIO and probe saved and draft settings. Confirm all four results and temporary object deletion. Remove one permission at a time and verify safe diagnostics and per-step timeouts. Cover credential masking, partial pairs, private endpoint policy and reference-protected deletion |
| Schedule | Configure local daily recurrence with retention of 2. Trigger two requests concurrently with a due cron poll. Expect one active run. Complete three distinct runs and verify only the oldest owned archive is pruned. Add a neighboring object and deny delete to verify isolation and cleanup retry |
| Workspace and calendar | Remove the creator and run again. Expect current private and public workspace collections and no personal content. Advance a controlled clock through DST gap, fold and a paused occurrence. Verify three consecutive failures notify eligible recipients once |
| Shared management | With overlapping managers, edit cadence and add a managed collection. Deny destination, retention and archived-scope access without full authority. Verify a reader sees the timestamp and cannot browse archives |
| Identity and undo | Back up 300 nested pages with attachments. Edit, trash, hard-delete and move selected pages, and add new pages. Restore in place with authority over moved pages. Verify original URLs, attachment links, revision undo, new pages, search and collaborative reopening |
| Archive verification | Modify a payload, remove required signature metadata, exceed an extraction bound and use unsafe paths. Verify every attempt fails before workspace content changes. Upload a compatible unsigned export and restore as new. Verify the origin notice and fresh identities |
| Rollout | Exercise self-hosted disable, Cloud beta workspace gate, Cloud GA plan access and Enterprise hourly restriction in deployment fixtures |
