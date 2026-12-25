# Quickstart: Validating Git-Backed Collections

**Feature**: `001-git-collection-sync` | **Date**: 2026-12-24 | **Contracts**: [git-links-api.md](./contracts/git-links-api.md), [git-webhook.md](./contracts/git-webhook.md), [events.md](./contracts/events.md) | **Model**: [data-model.md](./data-model.md)

This guide proves the feature works end to end. It is a validation and run guide, not an implementation reference. Implementation detail belongs in `tasks.md`.

## Prerequisites

- Node.js and Yarn as used by the repository (see `package.json` `engines`).
- PostgreSQL and Redis, started by the repository's development setup.
- A test Git repository that you control, on GitHub, GitLab or Gitea, or a self-hosted Git server reachable over HTTPS. Create a folder such as `docs/` with a few Markdown files that have OKF front matter (`title`, `resource`), one nested folder, and one `index.md`.
- A deploy token or personal access token with read and write access to the test repository.
- Optional: a second workspace account whose email matches a commit author in the test repository.

## Environment

Set these in the local environment file (never commit them):

| Variable | Purpose | Default |
|---|---|---|
| `GIT_SYNC_ALLOW_INSECURE_HTTP` | Permit `http:` repository URLs (test only) | `false` |
| `GIT_SYNC_COMMITTER_EMAIL` | Committer email for outbound commits | `outline@localhost` |
| `GIT_SYNC_CACHE_DIR` | Location of the disposable clone cache | `<FILE_STORAGE_LOCAL_ROOT_DIR>/git-sync` |
| `GIT_SYNC_MAX_FILES` | Files read from a folder in one run | Set during implementation |
| `GIT_SYNC_MAX_BYTES` | Aggregate bytes read from a folder in one run | Set during implementation |

## 1. Install and migrate

```bash
yarn install
yarn db:migrate
```

Expected: the four `git_*` tables exist; `yarn db:migrate` reports the new migration as applied.

## 2. Automated checks

Run the targeted suites for the areas this feature touches. Do not run the whole suite.

```bash
yarn test server/models/GitLink.test.ts
yarn test server/models/GitDocumentMapping.test.ts
yarn test server/utils/gitSync
yarn test server/queues/tasks/GitSyncRunTask.test.ts
yarn test server/queues/tasks/GitOutboundCommitTask.test.ts
yarn test server/routes/api/gitLinks
yarn test app/scenes/Collection/components/GitSync
yarn lint:changed
yarn tsc
```

Expected: all pass. `yarn lint:changed` reports no errors on changed files.

## 3. Start the application

```bash
yarn dev:watch
```

Open the workspace in a browser and sign in as a workspace admin.

## 4. Scenario A: Link and first import (US1, FR-003 to FR-009)

1. Open a collection with no link. Open its Git settings as a collection manager.
2. Choose a provider, paste the repository URL, add the token, set branch `main`, folder `docs/`, direction *Two-way*.
3. Run **Test connection**. Expected: success is shown. Then enter a wrong token and run it again. Expected: the status code and provider message are shown, with no token and no credential-bearing URL.
4. Save. Expected: the webhook URL and secret are shown once. An *Import* entry appears in Settings → Import with the link's folder name.
5. Wait for the import to complete. Expected: every Markdown file under `docs/` is a document in the collection, nested according to folders, with titles from front matter. The link shows the last synced commit and time.
6. Repeat with the credentials inside the URL (`https://user:token@host/...`) and no separate token. Expected: the link saves, and the credentials are never displayed again (search the rendered page and the network responses).

## 5. Scenario B: Inbound push (US2, FR-010 to FR-015)

1. In the test repository, add the webhook using the URL and secret from step 4.5. Use the provider's webhook test button, or push a change.
2. Edit a file under `docs/` and push to `main`. Expected: the matching document shows the new content within 15 seconds, using a browser session that already has the document open. The editor updates without a reload.
3. Push to a different branch. Expected: no document changes, and the run is not created.
4. Send the webhook with a wrong signature or token. Expected: 401, no document change.
5. Push two commits quickly. Expected: the final content matches the second commit.
6. Add a new file with no `resource`. Expected: a new document. Remove a file. Expected: the document is archived and can be restored.

## 6. Scenario C: Outbound edits (US3, FR-025 to FR-028)

1. Edit a document in the two-way collection several times within a minute. Expected: one commit on the branch, containing the latest content, with the Outline editor as author and `Outline` as committer.
2. Publish a new document. Expected: a commit adds its file, and the front matter contains the `resource` URL.
3. Move a document. Expected: the commit moves the file.
4. Set the link direction to *From Git only*. Expected: documents are read-only in Outline and no commits are made.

## 7. Scenario D: Renames and conflicts (US4, US7)

1. Rename a file that has a `resource` URL. Expected: the same document moves, with its history, and no duplicate.
2. Change a file in Git, then edit the same document in Outline before the sync completes. Expected: the Git file is unchanged, `<name>.outline-conflict.md` is committed beside it, and the conflict notice appears on the document.
3. Remove the conflict copy from the repository. Expected: the notice clears.

## 8. Scenario E: Visibility and permissions (US5, US6, US8, US9)

1. Open a public share of the linked collection in a signed-out browser. Expected: the "Synced with Git" badge appears with repository URL, branch, last synced commit and time. The sync panel shows recent runs and the last error, with credentials removed.
2. Sign in as a user who can read but not manage the collection. Expected: no create, edit, test, take over or delete controls, and the API rejects those calls.
3. Take over as another manager. Expected: the panel shows the new owner.
4. Turn the workspace *Git sync* setting off in Settings → Security. Expected: linking is refused with a reason, and pushes are ignored. Turn it on again and confirm syncing resumes.
5. Unlink. Expected: pushes and edits no longer sync, and documents remain in the collection.

## 9. Scenario F: Security checks (SC-008, FR-008, FR-012)

1. Use a credential-bearing repository URL and a wrong token. Search the sync panel, API responses, browser storage and server logs for the token value. Expected: not found.
2. Send an unsigned generic notification with a fabricated file list and fabricated content. Expected: the content in Outline is the repository's content, not the payload's.
3. Point a link at a private address on the test network over HTTPS. Expected: reachable without changing server configuration (FR-008). Point the link at an internal host other than the configured one through a redirect. Expected: the run fails and the redirect is not followed.
4. Set a repository URL to `http://`. Expected: rejected unless `GIT_SYNC_ALLOW_INSECURE_HTTP` is set.

## 10. Optional browser verification

The `verify-outline` skill can launch an isolated instance and drive scenarios A to C in a headless browser, with screenshots and database checks as evidence.

## Expected outcomes summary

| Check | Pass condition |
|---|---|
| First import | All files under the folder are documents with correct titles and nesting |
| Latency | Inbound change visible within 15 seconds in the typical case |
| Outbound debounce | One commit per document per 60 seconds |
| Identity | Renames keep the same document; no duplicates |
| Secrets | No token or credential URL in any UI, API response, error or log |
| Permissions | Readers cannot change the link through UI or API |
| Workspace toggle | Off refuses linking and ignores pushes; on resumes |
