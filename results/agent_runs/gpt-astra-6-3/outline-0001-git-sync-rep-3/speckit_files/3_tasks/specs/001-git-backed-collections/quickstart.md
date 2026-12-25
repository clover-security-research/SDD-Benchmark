# Validation guide

Run after implementation on a disposable development workspace with supported Node, Yarn, Git, configured .env, PostgreSQL, Redis, attachment storage and a reachable HTTPS webhook endpoint. Use isolated test repositories and secrets entered only through the form.

```sh
yarn install --immutable
yarn db:migrate
yarn dev:watch
```

In a separate shell create a fixture in an empty clone on main.

```sh
mkdir -p docs/ops sibling
printf '%s\n' '---' 'title: Restart' '---' 'Initial steps' > docs/ops/restart.md
printf '%s\n' 'Outside' > sibling/private.md
git add docs sibling
git commit -m 'Seed runbooks'
git push -u origin main
```

1. Create an admin, manager, editor and reader. Confirm editor setup fails before network access. Test read-only credentials in both directions. Connect with write access and install the [provider hook](contracts/git-sync.md). Check both progress views, Ops parent and Restart page. Verify no sibling import and no export of pre-existing pages.
2. Comment, star and open Restart. Edit in Outline, save twice within one minute and inspect the single resulting commit with git pull --ff-only and git log -1 --format=fuller. Check latest author and canonical resource. Keep the resource intact for this move.

```sh
mkdir -p docs/oncall
git mv docs/ops/restart.md docs/oncall/restart.md
printf '\nUpdated steps\n' >> docs/oncall/restart.md
git commit -am 'Move runbook'
git push
```

3. Verify live content, parent, old URL, comments, star and history. Redeliver the push twice. Expect no additional revision. Repeat on all four adapters. Test verified and unmatched authors. Remove the file in a later commit and verify a single archive.
4. On a fresh mapped page save locally and push competing content before the deadline. Verify Git original, linked conflict copy and numbered repeat. Delay the hook and repeat. Test malformed YAML, missing image, duplicate and foreign resources, changed image alone and a partial retry against [checkpoint invariants](data-model.md). Verify no unrelated changes. Delete or rewrite a disposable branch and expect pause.
5. Switch to From Git only with an editor connected. Check API, live editing, move and delete refusal, comments and unmapped edits. Test disable/re-enable, suspension, takeover, scope replacement and unlink with queued work. Check no stale writes, invalidated hook and retained pages. Inspect public share, revoked share, logs and manager diagnostics for disclosure using synthetic markers.
6. Run focused planned suites and static checks from the Outline root.

```sh
yarn test server/commands/gitSync.test.ts server/routes/api/gitSync/gitSync.test.ts
yarn test server/policies/document.test.ts server/commands/documentCollaborativeUpdater.test.ts
yarn tsc
yarn lint
yarn format:check
```

Use fake timers for batching and separate transactions for ownership, crash recovery and concurrent edits. Mock provider responses including invalid signatures, blocked destinations, redirects and oversized streams. Measure SC-001 from push or save through observed delivery, report all misses including batching overhead. Verify SC-002 through SC-004 against beta counters and fixture assertions. Observe five first-time managers and five readers independently. Require four successes per group for SC-005.
