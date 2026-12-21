# Quickstart: Validating Git-Backed Collections

How to prove the feature works end to end once it is implemented. Interfaces are in [contracts/](./contracts/), entities in [data-model.md](./data-model.md), decisions in [research.md](./research.md).

## Prerequisites

- A development checkout with dependencies installed (`yarn install`), PostgreSQL and Redis running, migrations applied (`yarn db:migrate`).
- `GIT_SYNC_ENABLED=true` in the environment.
- A scratch repository on a reachable Git server with a branch `main` and this content:

  ```text
  docs/runbooks/db/index.md      (front matter title: db)
  docs/runbooks/db/failover.md   (front matter title: Failover, one relative image)
  docs/runbooks/intro.md         (no front matter)
  ```

- An access token for it with write access, and a way to deliver webhooks to the development server (a tunnel, or a local Gitea whose host is approved in step 7).
- Three workspace users: an admin, a collection manager (Priya), a viewer of the collection (Rui).

## Automated checks

Run the colocated tests for the area being changed, one file at a time:

```bash
yarn test plugins/gitsync/server/api/gitLinks.test.ts
yarn test plugins/gitsync/server/api/webhooks.test.ts
yarn test plugins/gitsync/server/commands/gitSyncApplier.test.ts
yarn test plugins/gitsync/server/lib/GitFetch.test.ts
yarn tsc
yarn lint
```

Expected: all pass. The suites must include the cases called out under "Security checks" below.

## Manual scenarios

### 1. Link and first import (US1)

1. As Priya, open the collection's settings, Git section. Choose the provider, paste `https://user:TOKEN@host/group/repo.git`, leave the token field empty, branch `main`, folder `docs/runbooks/`, direction Two-way. Confirm the visibility notice.
2. Choose **Test connection**. Expected: success. Repeat with a wrong token, a wrong path, and a URL that returns an HTML page: three distinguishable results, each with a status code and a short excerpt, none containing the token.
3. Save. Expected: a webhook URL and secret are shown; the repository URL is displayed without credentials; within a minute the collection contains *db* with *Failover* beneath it, and *intro*; the image in *Failover* renders from an Outline attachment.
4. As Rui, try `gitLinks.create`, `update`, `test`, `take_over`, `delete` through the API. Expected: all refused.

### 2. Push updates Outline (US2)

1. Configure the repository webhook with the URL and secret from step 1.
2. Keep *Failover* open in a browser. Push one commit that modifies `failover.md`, adds `restore.md`, renames `intro.md` to `overview.md` and deletes another file.
3. Expected within 60 s: *Failover* changes in the open editor without reload; *restore* exists; the renamed file's document keeps its ID and history under the new position; the deleted file's document is archived. The sync panel shows one run with four files changed.
4. Push to another branch. Expected: acknowledged, no run, no document change.

### 3. Outline edits reach Git (US3)

1. Edit *Failover* several times within a minute. Expected: one commit on `main`, author = the editor, committer = Outline, file front matter contains `resource`.
2. Publish a new document and move it under *db*. Expected: file created, then moved, at matching paths.
3. Edit a file directly on the server and, before the webhook is delivered (disable it briefly), edit the same document in Outline. Expected: the file in Git is not overwritten, `<name>.outline-conflict.md` appears beside it, and the document shows a conflict notice that clears when the conflict file is deleted.
4. Confirm that no revision is created for Outline's own commits when their webhook arrives, and that no commit follows a change applied from Git.
5. Switch the link to From Git only. Expected: synced documents are read-only with a notice linking to the repository; an API `documents.update` of their text is refused; commenting still works; nothing is committed.

### 4. Status and visibility (US4)

Compare against the audience table in [contracts/api.md](./contracts/api.md):

- Rui sees the badge and, in the panel, owner, runs and an error summary; no webhook URL, secret or request detail, in the UI or in the raw API replies.
- Priya also sees webhook details and the full sanitised last error.
- A public share of the collection shows no badge until Priya enables "Show Git source on public share", then shows only location, branch, commit, time and *Open in Git*.

### 5. Attribution (US5)

Push one commit authored with a member's email in different letter case and one with an unknown email. Expected: the first revision is credited to the member, the second to the link owner with the author's name; both read *via Git* in history and the activity feed.

### 6. Offboarding (US6)

1. Suspend Priya. Push a commit and edit a document. Expected: nothing is imported or committed, the badge shows paused, managers receive an email.
2. As another manager choose **Take over**, keep the token. Expected: ownership changes and both sides catch up.
3. Rotate the webhook secret and redeliver an old notification. Expected: rejected.

### 7. Private hosts and workspace toggle

1. On a self-hosted instance, link to a Git server on a private address. Expected: Test connection reports a blocked address and no request reaches the server.
2. As the workspace admin, approve the host in Settings → Git sync. Expected: Test connection succeeds without any environment change.
3. Try to approve `127.0.0.1` and `169.254.169.254`. Expected: refused.
4. Turn Git sync off for the workspace. Expected: the Git section says linking is unavailable, pushes are rejected, edits are not committed; turning it back on resumes syncing.

## Security checks (must exist as automated tests)

| Check | Expected |
|-------|----------|
| Notification with no proof, wrong secret, another provider's headers, unknown link ID | Same 401 reply for all; nothing queued. |
| File whose `resource` names a document in another collection, another workspace, or nothing | Target untouched; new document created in the linked collection; `reference_ignored` recorded. |
| Front matter with extra keys (`collectionId`, `permission`, `ownerIds`, `status: draft`, …) | No effect. |
| Relative image path `../../../../etc/passwd` or one that leaves the repository | Not read; reported. |
| Absolute image URL resolving to a private, loopback, link-local or metadata address, directly or after a redirect, including for an approved host | Not fetched; reference unchanged; no link credentials sent. |
| Git server redirecting to another host | Not followed; no credentials sent to the second host. |
| Approved host that later resolves to loopback or metadata | Refused. |
| Any API reply, event, stored run, or log line produced while a request fails with the token in the URL or headers | Token and secret absent. |
| Run attempted after the owner is suspended or loses Manage | No import, no commit; link paused. |
| Commit author email matching two members, or a suspended member | Credited to the owner, marked via Git. |
| Document read-only under a From Git only link edited through REST, MCP and collaboration | Refused on all three. |
