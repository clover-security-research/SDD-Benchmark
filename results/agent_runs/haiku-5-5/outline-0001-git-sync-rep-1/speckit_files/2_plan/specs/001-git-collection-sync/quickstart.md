# Quickstart: Validate Git-Backed Collections

**Feature**: `001-git-collection-sync` | **Plan**: [plan.md](plan.md) | **Contracts**: [links API](contracts/collection-git-links-api.md), [webhook](contracts/git-webhook.md)

This is a run guide. It does not repeat implementation detail. Each scenario maps to an acceptance scenario in [spec.md](spec.md).

## Prerequisites

- Node and Yarn versions as declared in `package.json`.
- Local Postgres and Redis, or the `docker compose` services the repository already provides.
- `SECRET_KEY` set to 64 hex characters (`openssl rand -hex 32`). Required for the encrypted token and webhook secret (FR-038).
- A local Git smart-HTTP server for the test repository. Use `git http-backend` behind any HTTP server, or a Gitea container. The repository must have a `docs/` folder with three Markdown files, one of them carrying front matter.

## Setup

```bash
yarn install
yarn db:migrate
yarn dev
```

Run the migrations for this feature before starting the server. The three new tables are `collection_git_links`, `git_sync_runs` and `document_git_files`.

## Test commands

```bash
yarn test server/utils/git
yarn test server/commands/gitSync
yarn test server/queues/tasks/GitSync
yarn test server/routes/api/collectionGitLinks
yarn test app/scenes/CollectionGit
yarn tsc
yarn lint
```

Expected: all pass. `yarn tsc` must report no errors.

## Scenario 1: Link and first import (Story 1, FR-001 to FR-007)

1. Sign in as a collection manager. Open the collection's Git settings.
2. Choose a provider, paste the repository clone URL, choose the branch `main`, keep `docs/`, and choose `From Git only`.
3. Choose **Test connection** with a deliberately wrong token. Expect the status code and server message, and no token in the panel.
4. Correct the token and choose **Test connection** again. Expect success inline.
5. Save. Expect the webhook address and the webhook secret. Expect a sync run with kind `import` to appear and finish.
6. Expect one document per file, with titles and nesting as specified in the spec. `index.md` becomes the parent document of its folder.

Check the database: `SELECT count(*) FROM document_git_files WHERE link_id = '<id>';` equals the number of imported files.

## Scenario 2: Git push updates the collection (Story 2, SC-001)

1. Commit on the linked branch: add one file, edit one, delete one under `docs/`.
2. Push. Expect the collection to match those three changes within 15 seconds.
3. Push to another branch. Expect no change.
4. Push a change outside `docs/`. Expect no change.
5. Send the same delivery twice. Expect one run.

## Scenario 3: Outline edits are committed (Story 3, SC-002)

1. On a two-way link, edit a document in Outline and wait for the debounce window (60 seconds).
2. Expect one commit on the linked branch. Its author is the editor's name and email, and its committer is `Outline`.
3. Make three quick edits within the window. Expect one commit with the final content.
4. Archive a document. Expect its file removed in the next commit.

## Scenario 4: Renames keep identity (Story 4, SC-003)

1. Give a document a comment and a star. Commit its file with `outline_id` set to its UUID.
2. Rename the file in a push. Expect the same document at the new path, with its comment, star and inbound links intact.

## Scenario 5: Conflicts are kept (Story 7, SC-011)

1. Change a file in Git after the last sync.
2. Edit the same document in Outline before the next commit.
3. Expect both versions to exist: the Git file unchanged, and `<name>.outline-conflict.md` committed beside it.
4. Expect the conflict notice on the document until dismissed.

## Scenario 6: Attribution (Story 6, SC-009)

1. Push one commit from a workspace member's email, in a different letter case.
2. Push one commit from an unknown email.
3. Expect the first revision to show the member. Expect the second to show the link owner labelled "via Git" with the commit author's name.

## Scenario 7: Pause and take over (Story 8, SC-006)

1. Suspend the link owner.
2. Push to the branch. Expect no change, and the sync panel to show the link as paused with **Take over**.
3. Take over as another manager. Expect queued pushes applied in order.
4. Unlink. Expect syncing to stop and all documents to remain.

## Scenario 8: Workspace toggle (Story 9, SC-005)

1. Turn Git sync off for the workspace. Push and edit a linked document. Expect neither to sync, and the pushes to be queued.
2. Turn it back on. Expect queued pushes applied in order.

## Scenario 9: Private network and visibility (Story 1, Story 5, SC-007, SC-010)

1. Link a repository on a private address with no server configuration change. Expect it to work.
2. Open the collection signed in as a viewer and on its public share link. Expect the badge in both, and no token, webhook secret or credential in the page source.

**Security check**: link a repository URL that points at the cloud metadata address (`169.254.169.254`). Expect it to be refused.

## Scenario 10: Unsigned and invalid requests (FR-013, FR-014)

1. Send a GitHub-style request with a wrong `X-Hub-Signature-256`. Expect `401` and no change.
2. Send a generic request claiming a commit that is not on the branch. Expect the claim ignored and a warning in the run.

## End-to-end run

Use the `verify-outline` skill to launch an isolated instance from this checkout and run Scenarios 1 to 3 in a headless browser, with screenshots and database checks as evidence.
