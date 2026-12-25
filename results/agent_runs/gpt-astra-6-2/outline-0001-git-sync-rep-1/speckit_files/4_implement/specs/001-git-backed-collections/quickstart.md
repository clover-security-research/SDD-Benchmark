# Validate Git-backed collections

Run these checks against the implemented feature in an isolated development workspace. Use a manager, ordinary reader, second manager, a public collection share, two browser sessions and a contributor whose email has no workspace account. Prepare disposable HTTPS repositories and read-only/write tokens for GitHub, GitLab, Gitea and a generic smart HTTP host. Include one reachable private-network service with a trusted TLS certificate.

## Start Outline

Use the repository’s .nvmrc and Yarn version. Configure the normal development .env from .env.sample with a database, Redis, application secrets, local storage and a sign-in provider. Expose the development hook endpoint to the selected Git host or use a local provider fixture. From repository root on a fresh install run:

```sh
yarn install --immutable
docker compose up -d postgres redis
yarn db:create
yarn db:migrate
NODE_ENV=test yarn db:create
NODE_ENV=test yarn db:migrate
yarn dev:watch
```

Use the focused route, worker and collaboration test paths added during implementation with yarn test. Run the existing command and collaboration regressions as well:

```sh
yarn test server/commands/documentUpdater.test.ts server/commands/documentMover.test.ts server/collaboration/AuthenticationExtension.test.ts
yarn tsc --noEmit
yarn lint
```

## Rollout and measurements

Before general availability, set `GIT_SYNC_DOGFOOD_TEAM_IDS` to comma-separated workspace UUIDs for the GitHub cohort. From January 5, 2027, `GIT_SYNC_BETA_TEAM_IDS` admits the selected workspaces for every provider. `GIT_SYNC_PAUSED=true` pauses transfers across workspaces. The workspace’s explicit preference continues to apply after general availability.

The StatsD gauges `outline.git_sync.push_to_commit_ms` and `outline.git_sync.push_to_visible_ms` distinguish worker completion from the first observed update in an already-open foreground member editor. Compare `first_edit_ms` and `latest_edit_ms` to see the cost of the fixed outbound window. The browser observation starts from receipt of the webhook and includes acknowledgement transit time.

## Exercise the feature

1. In a checked-out fixture branch, create docs/ops/index.md, docs/ops/runbook.md with a front matter title and a relative image, and an out-of-folder Markdown file. Commit and push. Enable Git sync in Settings → Features. As manager, test and save a From Git only link using a credential-bearing clone URL. Expect a clean displayed URL, hook instructions, progress in Settings → Import and exactly the in-scope hierarchy. Open the page in the second browser. Verify comments still work and edits/moves fail via UI, API and existing collaboration sessions.
2. Configure the provider push webhook using its displayed secret, then edit the runbook and push as the external contributor. Check the open editor, revision, last editor, activity and notification for owner credit and Git author. Repeat with a workspace member’s email in a different case. Verify that the stored attachment still renders when its origin is unavailable. Repeat setup/import/update for each provider, using a headerless generic hint for Other.
3. Star and comment on the page. Put its canonical resource URL into front matter, move the file into another folder, commit and push. Confirm the same document ID, star, comment, history and inbound link. Replay the delivery twice and deliver an older push. Confirm stable content and revision count. Try duplicate resources and a resource in another collection. Expect a failed preflight and unchanged referenced documents.
4. Exercise incomplete changes, generic hints, a rewritten disposable branch and a missing image. Confirm removals require verified absence, failed runs retain the previous success and image retry reuses the document. Verify external images targeting private addresses fail and relative repository images still work. Reject wrong provider signatures/tokens even if the JSON resembles a generic hint.
5. Switch to Two-way with a write credential. Publish, edit twice inside a minute, then move a nested document. Inspect Git history with git log --format=fuller --name-status. Expect canonical resource, correct tree and latest editor credit, Outline committer, fixed batch deadline and no self-triggered revisions. With webhook delivery delayed, advance the same file in Git and edit in Outline. Expect both versions, a conflict notice and a distinct sibling on repeated conflict. Retry after a simulated lost push acknowledgement and verify a single commit.
6. Open a public collection share in a signed-out browser. Follow the badge to the source. Check the reader fields against the [interface contract](contracts/interfaces.md). Exercise an invalid token, bad host and proxy gateway error. Verify safe destination and actionable status/detail across panel, activity, logs and error reporting. Check that the webhook secret is manager-only and raw response text, credentials and private content never appear.
7. Suspend the owner, invalidate personal access and push another change. Check sync continues, historical owner remains visible and the former owner’s app/API credentials give no workspace access. Take over as another manager, rotate the token, change source folder, disable the workspace feature during queued work, edit both sides and resume. Confirm prior pages survive and reconciliation respects conflicts. Unlink during a pending batch and verify no transfers after acknowledgement and retained pages.
8. Capture push and edit timestamps, worker completion and reader-visible times across the cohort. Compare median inbound and total convergence against SC-001, distinct conflict copies per 1,000 runs against SC-002, and observed provider, identity, credit and diagnostic results against SC-003 through SC-005. Report first-edit window cost separately. Check run counts and daily distinct commits against the repository history and recorded gitSync events.

## Local acceptance observations, December 23, 2026

The production build ran in the slim Node image with PostgreSQL 16, Redis, and a disposable private HTTPS smart-HTTP repository. The test environment trusted the fixture TLS certificate.

| Criterion | Observation |
| --- | --- |
| SC-001 | One initial import completed in 841 ms. Two already-open Chromium editors displayed an external correction 196 ms after webhook dispatch. One local edit reached the successful outbound batch state in 60.254 seconds, including the fixed 60-second batch window. This exceeded the one-minute target by 254 ms. A second delivery appeared in two browsers after 372 ms and 376 ms. The first-reader median across these two local deliveries was 284 ms. The second delivery produced one deduplicated reader acknowledgement. |
| SC-002 | Two consecutive conflicts against the same independently edited file preserved the remote canonical content and both numbered local copies. A simulated lost acknowledgement reused the original commit. Production conflict frequency requires rollout traffic. |
| SC-003 | Private HTTPS setup and import passed for GitHub, GitLab, Gitea and Other. HTTP tests covered each webhook dialect. Each provider imported a subsequent correction credited to an external contributor. The two-editor browser correction used GitHub. |
| SC-004 | A two-author import matched a mixed-case member email and credited an external author through the link owner. A missing image rolled back a rename and retained the checkpoint. Retrying after the fix reused the stored image, kept the document ID and preserved the initialized Yjs state. Replay retained the revision count. Duplicate and foreign claims failed preflight. |
| SC-005 | A signed-out Chromium reader at a 390 × 844 viewport opened the source panel. API tests checked the last successful commit, 20-run history, share revocation and manager-secret exclusion. When the HTTPS fixture returned 401 and 502, the public panel displayed “Authentication required” and “Gateway unavailable” respectively, retaining the last success in both cases. A separate address probe reported “Host could not be resolved”. |

The rollout gate tests cover dogfood, beta, freeze, GA version eligibility, the operator pause and workspace opt-out. The outbound timing miss remains a release decision.

A direction change made both an open editable Chromium session and a fresh session read-only. An authenticated document write then returned HTTP 403. The Git history and stored runs agreed on three distinct inbound commits and one outbound commit. The migration passed two rollback and reapplication cycles.

Each provider continued importing a correction after owner suspension. A second manager took over, reconfigured the folder, imported the nested hierarchy and unlinked while preserving the previously imported page. Rename verification retained the original star and comment.

The final verification run passed all 144 tests across 15 focused and regression suites. The production build, TypeScript check and lint command completed successfully. Lint emitted warnings. The production rollout cohort was unavailable during local verification.
