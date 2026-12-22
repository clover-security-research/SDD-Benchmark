# Validation Quickstart | Git-Backed Collections

Run this guide after implementation against a disposable Outline workspace and repositories. Use a supported Node version, Yarn, Git, PostgreSQL, Redis, configured Outline attachment storage and a trusted HTTPS Git host. Configure the local environment from `.env.sample` with a working sign-in method. Give the worker network access to the Git host. Enable the workspace for beta and approve the exact private origin if applicable.

```sh
yarn install
yarn db:migrate
yarn dev:watch
```

Use a manager, an editor, a reader and a signed-out session. Create a repository with a writable branch and seed docs from a local clone. Replace `main` with the fixture branch if needed.

```sh
mkdir -p docs/runbooks
printf '# Runbooks\n' > docs/runbooks/index.md
printf '# Incident guide\n\nInitial instructions.\n' > docs/runbooks/incident.md
git add docs
git commit -m 'Seed documentation'
git push origin main
```

1. **Setup and first import.** Test a bad credential and confirm an inline sanitized failure. Connect the collection to `main` and `docs/` using a valid credential. Configure a provider webhook from the manager panel. Verify progress, nesting, titles, and preservation of an existing unmatched Outline document. Repeat with first-time design-partner managers and record first-attempt completion without assistance. Target at least 90%.
2. **Inbound and recovery.** Open an imported page in an editor. Seed a synced file with its canonical resource URL, attach a comment and star to the page, and push a rename with content edits. Add and remove other tracked paths in the same push. Verify the existing page ID, links, comments, stars and history survive, the editor refreshes, and only removed tracked pages are archived. Redeliver the event, deliver an older event, and send invalid signatures and wrong-branch events. Verify changes apply once and the cursor stays at the reconciled head. Simulate unavailable history and confirm a current-tree scan. Try inaccessible images and duplicate or foreign identity claims and confirm scoped errors and preservation of affected documents.
3. **Outbound and conflicts.** Edit a two-way page several times and move it within 60 seconds. Wait for the first-edit window and fetch the branch. Confirm the latest content, the new path, stable resource URL, captured editor author, and service committer. Then change the same file independently in Git and Outline before the next batch. Verify Git content remains at the primary path, the Outline version is in a distinct conflict file, and the notice identifies the copy. Repeat with a conflict copy already present and confirm both copies survive and neither becomes an Outline page. Reject a push using branch protection, restore access, and verify retry preserves pending content.
4. **Permissions and lifecycle.** Compare manager, reader and signed-out public share output. Check badge, branch, commit and time, and public Open in Git behavior while searching responses and logs for fixture credential values. Switch to From Git only and verify UI, RPC and collaborative edits or moves are rejected while comments and sharing follow existing policy. Suspend the owner with work queued, verify no stale changes, then take over and reconcile. Repeat with disable and unlink and confirm stale work cannot change either side after the operation acknowledges. Confirm existing documents remain readable.
5. **Measure.** Record authenticated notification receipt and when the result becomes visible. Measure outbound from the scheduled batch close to the confirmed push, and track first imports and recovery separately. Verify inbound median under 15 seconds and healthy conflict-free convergence within 60 seconds. During beta, count conflict copies per 1,000 completed syncs and verify fewer than two, with both versions recoverable in every exercised simultaneous-edit case.

Run `yarn test <collocated-test-path>` for the implemented provider, queue, mutation, and presenter tests, then run `yarn tsc --noEmit` and `yarn lint`. See the [external contracts](contracts/git-sync.md) and [data model](data-model.md) for expected states and request behavior.
