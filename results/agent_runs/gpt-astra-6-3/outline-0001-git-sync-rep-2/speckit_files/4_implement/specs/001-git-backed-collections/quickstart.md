# Git-backed collections acceptance guide

Run after implementation against disposable databases and repositories. Use a package.json-supported Node release, Yarn, PostgreSQL, Redis, configured attachment storage and a trusted HTTPS callback reachable by the providers. Configure development and test environments separately using .env.sample. Start PostgreSQL and Redis first.

```sh
yarn install --immutable
yarn db:create
yarn db:migrate
yarn build
yarn dev
```

Skip database creation for an existing development database. Run the following planned collocated suites in another terminal with isolated test data.

```sh
yarn test server/routes/api/gitSync.test.ts
yarn test server/queues/tasks/GitSyncTask.test.ts
yarn test server/utils/git/okf.test.ts
yarn test server/collaboration/AuthenticationExtension.test.ts
yarn tsc
yarn lint
```

Use the [interfaces](contracts/git.md) and [persistence invariants](data-model.md) to inspect results. Repeat with GitHub, private GitLab, Gitea and a compatible Other host. Prepare main and alternate branches, a manager, second manager, admin, viewer, accountless Git author and public collection share. In a disposable clone on main with configured author run

```sh
mkdir -p docs/ops
printf '# Operations\n' > docs/ops/index.md
printf 'Restart the service.\n' > docs/ops/restart.md
printf 'Outside scope\n' > unrelated.md
git add docs unrelated.md
git commit -m 'Seed runbooks'
git push origin main
```

1. Disable the feature and try setup as manager, then enable and try as viewer. Confirm zero provider calls. As manager test expired and read-only tokens, then valid credentials. Confirm no remote changes. Save main/docs in Two-way and configure push delivery. Check both import surfaces, hierarchy, unrelated-file exclusion and an existing Outline page remaining unpublished.
2. Open the page in a second browser. Push a body edit with a relative PNG and an absolute web image. Confirm live content, durable attachments and correct credit for verified viewer and unverified author. Repeat with a missing image, then restore it. Verify warning and retry. Check blocked destinations, oversized streams, redirects and malformed YAML with fixtures.
3. Edit in Outline to obtain a resource-bearing file, pull, star and comment on the page, then git mv the file under another folder, commit and push. Verify identical UUID, history, links and comments. Replay and reorder notifications. Confirm no duplicate revisions. Delete on alternate then main and confirm only one archive. Simulate incomplete listing, missing branch, duplicate resources and occupied targets. Verify protected pages and checkpoints remain intact.
4. Publish a fresh page, edit rapidly without leaving the editor and inspect git log --format=fuller and file contents. Verify one grouped commit with stable resource, latest author and Outline committer. Move the page. Test continuous edits with fake timers and check rolling spacing. Pause worker delivery, edit both copies and resume in each order. Verify both versions, numbered collision handling, no reimport and notice clearing on agreement. Crash after push before acknowledgment and retry without another commit.
5. Switch to From Git only. Try mapped edits and moves through an existing session, fresh browser, RPC and MCP. Verify denial, comments, reactions, Open in Git and unrelated-page editing. Check drafts and restricted pages never publish. Compare manager, public and revoked-share projections and inspect logs for secret or content leakage. Test invalid signatures and forged generic deletion claims.
6. Suspend owner, revoke Manage and remove membership in separate trials with queued work. Verify pause, no writes, fresh takeover credentials and missed-change recovery. Repeat with disable/re-enable, scope change and unlink. Confirm stale jobs and old hooks cannot mutate retained documents. Reload records after concurrent cancellation and late failure callbacks.
7. Timestamp push/edit through visible result on each host. Exclude initial imports. Require every healthy sample within 60 seconds and inbound median below 15 seconds. Audit daily commit totals and linked counts. Track ordinary beta conflict copies per 1,000 runs (below two), all induced versions preserved and zero unauthorized writes or leaks. Have four partner managers connect, diagnose and explain recovery independently. Require at least three successes and every partner reader identifying source and revision.

## Implementation verification notes

The deployment gate reads a comma-separated list of design-partner workspace UUIDs from `GIT_SYNC_BETA_TEAMS` beginning January 5, 2027 UTC. General availability also requires `GIT_SYNC_GA=true` on or after March 16, 2027 UTC. Leave this flag unset until acceptance evidence is approved. The workspace preference remains independent. For Other, the non-mutating capability request uses GET on the clone URL plus `/outline-capabilities?branch=<encoded branch>` and requires JSON with `canWrite` equal to true.

Local transport fixtures inject Git upload-pack and receive-pack for each provider configuration. They exercise an atomic move, a stale expected head and preservation of the accepted ref. The PostgreSQL tests use mocked Redis and queue scheduling. These runs do not measure live provider latency, beta conflict frequency, or partner workloads. No partner repositories or accounts were supplied. SC-001 through SC-005 remain unverified in live deployments.
