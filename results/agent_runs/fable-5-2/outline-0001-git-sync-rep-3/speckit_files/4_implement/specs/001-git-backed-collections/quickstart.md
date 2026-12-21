# Quickstart: Validating Git-Backed Collections

How to prove the feature works once it is implemented. Interfaces are in [contracts/](./contracts/), entities in [data-model.md](./data-model.md).

## Prerequisites

- A development setup of this repository with PostgreSQL and Redis running, dependencies installed with `yarn install`, and migrations applied with `yarn db:migrate`.
- `GIT_SYNC_ENABLED=true` in `.env`.
- A Git server you control. The quickest is a local Gitea:

  ```bash
  docker run -d --name gitea -p 3001:3000 gitea/gitea:latest
  ```

  Because it is on a loopback or private address, add that address to `ALLOWED_PRIVATE_IP_ADDRESSES` in `.env`. Leave it out first to run scenario 8.
- A repository with `docs/getting-started.md`, `docs/db/index.md`, `docs/db/failover.md` (each with a `title` in front matter) and an image referenced by relative path, plus an access token that can read and write it.
- Three Outline users: an admin, a collection manager (Priya), and a member with edit access only (Sam). One collection, "Platform Runbooks", with a public share.

## Automated checks

Run the files that cover the feature, not the whole suite:

```bash
yarn test plugins/gitsync/server/api/gitLinks.test.ts
yarn test plugins/gitsync/server/api/webhooks.test.ts
yarn test plugins/gitsync/server/tasks/GitSyncTask.test.ts
yarn test plugins/gitsync/server/tasks/GitSyncOutboundTask.test.ts
yarn test plugins/gitsync/server/git/GitTransport.test.ts
yarn test plugins/gitsync/server/sync/InboundApplier.test.ts
yarn test server/models/GitLink.test.ts
yarn test server/presenters/gitLink.test.ts
yarn test server/policies/document.test.ts
yarn lint && yarn tsc
```

Tests that must exist, because they carry the specification's safety outcomes:

| Outcome | Test |
|---|---|
| SC-007 | Each provider: no header, wrong secret, another provider's header, unknown link — all `401` with identical bodies, and no run row is created. |
| SC-008 | A file whose `resource` names a document in another collection, another workspace, or a deleted document creates a new document; the named document's content, parent, collection and `updatedAt` are unchanged after reload. |
| SC-009 | Serialize every presenter output, event row, run row and captured log line for a link created from `https://user:token@host/repo.git`, and assert that the token does not occur. |
| SC-010 | Suspend the owner, deliver an authentic push, and assert that no document changed and no commit was attempted. |
| FR-009 | Test connection, fetch and image download against a private address are refused without the allow-list, including when a public address redirects to it; no response content is returned. |
| FR-012 | A request to an origin other than the stored repository's carries no `Authorization` header; a cross-origin redirect fails the run. |
| FR-020, FR-034 | The same notification twice, an older notification, and the notification for Outline's own commit create no revision. |
| FR-033 | Both sides changed: the Git file is unchanged, the conflict file exists, a revision holds the Outline version. |
| FR-045 | `gitLinks.info` as share visitor, reader and manager returns exactly the fields in the contract for each. |

## Manual scenarios

Start the app with `yarn dev:watch` and sign in as Priya unless stated.

1. **Link and import (User Story 1)**. Collection menu → settings → Git. Enter the repository URL as `https://user:TOKEN@localhost:3001/acme/handbook.git`, branch `main`, folder `docs`. Choose *Test connection*.
   *Expect*: an inline success. Save. The URL is shown as `https://localhost:3001/acme/handbook.git`; the webhook URL and secret are shown; the sync panel shows a run in progress and then *Getting started* and *db → Failover* appear, with the image displayed from an Outline attachment.

2. **Not a manager**. Sign in as Sam and open the same collection.
   *Expect*: no Git settings; calling `gitLinks.create`, `gitLinks.test` or `gitLinks.webhookSecret` directly answers `403`.

3. **Push updates the collection (User Story 2)**. Add the webhook in Gitea with the URL and secret from step 1. With *Failover* open in a second browser, push a commit that edits it, adds `docs/db/restore.md`, renames `getting-started.md` to `start-here.md` keeping its front matter, and deletes another file.
   *Expect*: within seconds the open editor shows the new text without a reload; *Restore* appears under *db*; the renamed document keeps its history and comments; the deleted file's document is archived.

4. **Forged notification**. Repeat the provider's delivery with `curl`, once without the signature header and once with a wrong one.
   *Expect*: `401` both times, the same body as for a random `linkId`, and no new run in the panel.

5. **Outline to Git (User Story 3)**. As Sam, edit *Failover* several times within a minute, create and publish a new document, and move a document under *db*.
   *Expect*: within about two minutes `git log` shows one commit per document with Sam as author and Outline as committer; the new file has a `resource` key; the move is one commit. No new revision appears in Outline when the notification for these commits arrives.

6. **Conflict**. Edit *Failover* in Outline and, before a minute passes, push a different edit to the same file.
   *Expect*: the pushed content is intact in Git, `failover.outline-conflict.md` exists beside it, the document shows a conflict notice, and the notice disappears after the conflict file is deleted in Git and pushed.

7. **Who sees what (User Story 4)**. Open the collection through its public share in a private window, then as Sam, then as Priya.
   *Expect*: visitor — badge only; Sam — badge and panel with owner, runs and error summary; Priya — also the webhook URL, secret reveal and rotate, and diagnostic detail. In the browser's network tab the visitor's and Sam's responses do not contain the fields they cannot see.

8. **Address not permitted**. Remove the Gitea address from `ALLOWED_PRIVATE_IP_ADDRESSES`, restart, and choose *Test connection*.
   *Expect*: a message that the address is not permitted and that the operator can allow it; no status code and no response excerpt.

9. **Authorship (User Story 5)**. Push one commit with an author email matching Sam's in different letter case, and one with an unknown email.
   *Expect*: history shows *Sam via Git* for the first and *Priya via Git* with the commit author's name for the second.

10. **Offboarding (User Story 6)**. As admin, suspend Priya. Push a commit.
    *Expect*: nothing is applied; the badge says syncing is paused and why; the other managers receive an email. Sign in as another manager, choose *Take over*, confirm the token.
    *Expect*: the link is active and the pushed change appears.

11. **From Git only**. Change the direction and open a document as Sam.
    *Expect*: the content cannot be edited, comments still work, and no commit is made.

12. **Workspace switch**. As admin, turn Git sync off in workspace settings.
    *Expect*: the Git section is unavailable in collection settings and pushes are not applied. Turn it on again and the pending changes arrive.

13. **Unlink**. Choose *Unlink*.
    *Expect*: documents remain, the badge is gone, the old webhook address answers `401`, and the `git_link_credentials` row no longer exists.

For browser-driven evidence of these scenarios, the repository's `verify-outline` skill launches an isolated instance from the current checkout.
