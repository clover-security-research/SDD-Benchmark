# Quickstart: Validate Git-Backed Collections

This guide proves the feature works end to end. It assumes the implementation exists. Contracts are in [contracts/git-sync-api.yaml](./contracts/git-sync-api.yaml) and the file format is in [contracts/okf-git-file.md](./contracts/okf-git-file.md).

## 1. Prerequisites

- Node.js and Yarn as used by the repository (`yarn install` from the repository root).
- PostgreSQL and Redis running locally, configured in `.env` as for any Outline development setup.
- A test repository on GitHub, GitLab or a Gitea instance, with a branch `main` and a folder `docs/` that contains:
  - `docs/index.md` with front matter `title: Docs`,
  - `docs/getting-started.md` with `title` in front matter,
  - `docs/runbooks/db/failover.md` (nested folders),
  - one file that is a Git LFS pointer or a submodule, to test skipping.
- A personal access token for the repository, with contents read and write permission.
- A workspace admin and a collection manager account in Outline.

## 2. Setup

```bash
yarn install
yarn db:migrate           # applies the git sync tables
yarn build                # `yarn dev` runs the compiled server in build/
yarn dev                  # API, collaboration, websockets, cron, worker services
```

Feature flag for the design-partner beta: `GIT_SYNC_ENABLED=true` (default). Workspace switch: Settings, Git sync, on by default.

## 3. Unit and integration tests

Run the feature's test files (names follow the colocated convention):

```bash
yarn test server/git/webhookVerifier.test.ts
yarn test server/git/okfFile.test.ts
yarn test server/git/treeDiff.test.ts
yarn test server/git/providers
yarn test server/commands/gitLinkCreator.test.ts
yarn test server/commands/gitSyncInbound.test.ts
yarn test server/commands/gitSyncOutbound.test.ts
yarn test server/queues/tasks/GitSyncInboundTask.test.ts
yarn test server/queues/tasks/GitSyncOutboundTask.test.ts
yarn test server/routes/api/gitLinks/gitLinks.test.ts
yarn test shared/utils/gitRepositoryUrl.test.ts
```

Lint and types:

```bash
yarn lint
yarn format
yarn tsc
```

Expected: all pass. Provider HTTP is mocked with MSW, so no test needs network access.

## 4. Scenario A: Link and first import (User Story 1)

1. Sign in as the collection manager. Open the collection, choose **Git sync** from its menu.
2. Choose GitHub. Paste the repository URL as the browser shows it. Leave the token empty when the URL embeds one, otherwise enter it. Branch `main`, folder `docs`.
3. Select **Test connection**.
   - With a wrong token: the panel shows the HTTP status code and the server's response text with no credential visible (SC-007).
   - With a correct token: the panel reports success.
4. Save. The panel shows the webhook URL and the webhook secret (GitHub).
5. Expected: the collection contains one document per Markdown file, titled from front matter, nested by folder. The badge shows the last synced commit and time. A sync run with trigger `first_import` appears in the sync panel.
6. Check the database: the link row's `accessToken` and `webhookSecret` are encrypted, and `repositoryUrl` has no credentials.

## 5. Scenario B: Push updates Outline (User Story 2)

1. In the repository, add `docs/new.md`, edit `docs/getting-started.md`, and delete `docs/runbooks/db/failover.md`. Commit and push to `main`.
2. GitHub sends the push to the webhook URL. Expected within 15 s: the new document exists, the edited one shows the new content, and the removed one is archived. The sync panel shows one run `succeeded` with `filesChanged: 3`.
3. Open `getting-started` in a second browser tab as an editor. Expected: the change appears without reload (FR-032).
4. Push to another branch, for example `feature/x`, that changes a file under `docs/`. Expected: nothing changes, and a run with status `ignored` is recorded.
5. Send a request with a wrong signature to the webhook URL, using `curl --form-string` only for non-file values. Expected: HTTP 401, no run applied (FR-018).
6. Send a generic request (no provider header) whose file list says a file under `docs/` was removed while it still exists at the target commit. Expected: the document is not archived (Edge Cases).

## 6. Scenario C: Edit in Outline reaches Git (User Story 3)

1. Open a two-way link. Edit `getting-started` and publish a new document under `docs`.
2. Expected within about 60 s: one commit per document on `main`. The author is the Outline editor, the committer is `Outline` (GitHub and Gitea; see plan.md for GitLab). The new file has `resource: urn:outline:document:<uuid>` in its front matter.
3. Edit the same document twice within 60 s. Expected: at most one commit for that window.
4. Move the document to another place in the collection. Expected: one commit that adds the new path and removes the old one.
5. Switch the link to **From Git only**. Expected: the document is read-only in Outline, and no commit is made for edits attempted from Outline.

## 7. Scenario D: Authorship (User Story 4)

1. Make a commit in Git with an author email that matches an active member. Expected: the revision and "last edited by" show that member.
2. Make a commit with an unknown email. Expected: the revision shows the link owner with the label "via Git" and the commit author's name.
3. Suspend the member whose email was matched and repeat step 1. Expected: the change is recorded as "via Git".

## 8. Scenario E: Renames keep identity (User Story 5)

1. Comment on and star a document that is committed to Git.
2. Rename and move its file in Git, keeping its front matter (with the `resource` URN). Push.
3. Expected: the same document, with the same comments, star and inbound links, is moved to the new location. No new document is created.

## 9. Scenario F: Conflict keeps both versions (User Story 6)

1. Edit `docs/getting-started.md` in Git and push. Before the next outbound commit (within 60 s), edit the same document in Outline and publish the change.
2. Expected: the Git file keeps the Git version. The repository gains `docs/getting-started.outline-conflict.md` with the Outline text. The document shows a conflict notice.
3. As a collection manager, dismiss the notice. Expected: the notice is removed and the conflict file stays in the repository.
4. Confirm the conflict copy is listed as skipped in the next inbound run, and is not imported as a document.

## 10. Scenario G: Visibility and permissions (User Stories 7 and 8)

1. Open the collection's public share as a visitor. Expected: the badge is visible with the repository URL (no credentials), branch, last commit, time and **Open in Git**. The webhook URL, the sync panel and error details are not shown.
2. Sign in as a reader who is not a manager. Expected: the sync panel shows runs and the owner, but no edit controls, and the test, create, update, takeover and delete actions are not available (FR-012).
3. Suspend the link owner. Push to the branch. Expected: no change is applied under the owner's name, the run shows `paused`, and managers are notified (SC-009).
4. As another manager, select **Take over**. Expected: the link resumes and the paused pushes are applied in order.
5. Turn the workspace Git sync setting off. Push. Expected: the webhook returns without change; links and settings are kept.

## 11. Scenario H: Large repository and rate limits

1. Link a folder with several hundred Markdown files. Expected: the first import runs in batches, the sync panel shows progress, and other workspace activity is not blocked.
2. Trigger provider rate limits (or simulate a 429 with MSW in tests). Expected: the run shows `waiting` with a backoff time, then completes without manual action.

## 12. Clean-up

- Unlink the collection from the settings. Expected: syncing stops, and all documents remain.
- Delete the test repository branch and the token.

## 13. Validation record (T087)

Recorded on the implementation checkout at the end of the Polish phase. No scenario was run against a live app, so no scenario outcome is claimed.

Environment found in this run:

- Docker daemon reachable, with no containers running.
- No PostgreSQL or Redis listening on the default ports, and no `psql`, `pg_isready` or `redis-cli` on the path.
- No provider test repository, branch or token is available, and the run has no network access to a provider.

Result per scenario:

| Scenario | Outcome | Reason |
|---|---|---|
| A. Link and first import | Not verified | Needs a running app, a database and a provider test repository with a token. |
| B. Push updates Outline | Not verified | Needs a provider that sends signed push webhooks to the running server. |
| C. Edit in Outline reaches Git | Not verified | Needs a provider repository to receive the commits, and a running outbound task. |
| D. Authorship | Not verified | Needs real commits from members with matching email addresses. |
| E. Renames keep identity | Not verified | Needs a provider repository for the rename and push. |
| F. Conflict keeps both versions | Not verified | Needs two edits racing within the debounce window on a real repository. |
| G. Visibility and permissions | Not verified | Needs a running app with a public share, reader and manager accounts, and a linked collection. |
| H. Large repository and rate limits | Not verified | Needs a 500-file repository for timing (see T086) and a rate-limited provider or a simulated 429 at runtime. |

Design-partner beta flag (`GIT_SYNC_ENABLED`): the default is `true` in server/env.ts. Its effect on the webhook and the tasks is covered by unit tests only, and was not checked at runtime.

Automated checks that did run here are recorded in tasks.md under T088. The `verify-outline` skill was not run, because the Docker daemon has no Outline containers and the scenarios need a provider.

Test files named in section 3 that do not exist yet: `server/queues/tasks/GitSyncInboundTask.test.ts`, `server/queues/tasks/GitSyncOutboundTask.test.ts` and `server/routes/api/gitLinks/gitLinks.test.ts`. The database paths of the commands and tasks are untested for the same reason (no database in this environment).
