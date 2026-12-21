# Quickstart: Validating Git-Backed Collections

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to prove the feature works once it is implemented. Interfaces are described in [contracts/api.md](./contracts/api.md), [contracts/webhook.md](./contracts/webhook.md) and [contracts/files.md](./contracts/files.md); entities in [data-model.md](./data-model.md).

## Prerequisites

- A development environment for this repository with PostgreSQL and Redis running (see `docs/` and `.env.sample`).
- `GIT_SYNC_ENABLED=true` in `.env`.
- A test repository on one of the providers with a `docs/` folder, and an access token that can read and write repository contents.
- For a Git server on a private address (for example a local Gitea container), its address in `ALLOWED_PRIVATE_IP_ADDRESSES`. Without it the link is refused as *destination not permitted*, which is the intended behaviour.
- For webhook delivery from a hosted provider to a local machine, a public tunnel to the local server. Deliveries can also be sent by hand as shown below.

## Setup

```bash
yarn install
yarn db:migrate
yarn dev:watch
```

## Automated checks

Run the files that cover the area being changed, one at a time:

```bash
yarn test plugins/gitsync/server/api/gitSync.test.ts
yarn test plugins/gitsync/server/webhooks/verify.test.ts
yarn test plugins/gitsync/server/helpers/RepositoryUrlHelper.test.ts
yarn test plugins/gitsync/server/helpers/GitSyncPathHelper.test.ts
yarn test plugins/gitsync/server/helpers/RedactionHelper.test.ts
yarn test plugins/gitsync/server/providers/GitHttpClient.test.ts
yarn test plugins/gitsync/server/tasks/GitSyncInboundTask.test.ts
yarn test plugins/gitsync/server/tasks/GitSyncOutboundTask.test.ts
yarn test server/policies/document.test.ts
yarn lint
yarn tsc
```

Expected: all pass. Provider clients are tested against mocked HTTP responses; no test contacts a real Git server.

## Scenario 1: Link and import (US1)

1. In the test repository create `docs/runbooks/db/index.md`, `docs/runbooks/db/failover.md` and an image referenced by relative path from one of them.
2. As a member with *Manage* on a collection, open the collection menu, choose *Git sync…*, enter provider, HTTPS URL, token, branch and `docs/`, and choose *Test connection*.
3. Save.

Expected:

- The test shows success inline. With a wrong token it shows a status code and *authentication refused*; with a wrong repository, *not found*.
- After saving, the webhook URL and secret are shown.
- Within a minute the collection contains *runbooks* → *db* → *Failover*, and the image displays.
- Pasting `https://user:token@host/group/repo.git` with the token field empty works, and the badge shows the URL without `user:token@`.
- A member without *Manage* does not see the action, and `gitSync.create` returns `403` for them.

## Scenario 2: Push from Git (US2)

1. Configure the webhook URL and secret on the repository (or send deliveries by hand, below).
2. Open one synced document in the editor.
3. Push one commit that edits that document's file, adds a file, renames a file that Outline wrote, and deletes a file.

Expected: within 60 seconds the open editor shows the new content without a reload, the new document exists, the renamed file's document keeps its history and comments and is re-nested, and the deleted file's document is archived.

Sending a delivery by hand to a link whose provider is *Other Git server*:

```bash
BODY='{"ref":"refs/heads/main","before":"<old>","after":"<new>"}'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$WEBHOOK_SECRET" | awk '{print $NF}')
curl -i -X POST "$WEBHOOK_URL" \
  -H 'Content-Type: application/json' \
  -H "X-Outline-Signature-256: sha256=$SIG" \
  --data "$BODY"
```

Expected: `200`. Repeating the same command returns `200` and causes no second run. Each of the following returns the same `401` and queues nothing:

- the signature header removed;
- a wrong signature;
- a GitHub link sent only `X-Outline-Signature-256` or only `X-Gitlab-Token`;
- a made-up `webhookId`.

## Scenario 3: Isolation (SC-007)

1. Note the URL of a document in a different collection that the link owner can edit.
2. Push a file under the linked folder whose front matter `resource` is that URL.
3. Push a file listing a path such as `docs/../../secrets.md`, and a Markdown file referencing an image at `../../../etc/hosts`.

Expected: the other document is unchanged and still in its collection; a new document is created in the linked collection for the file in step 2; the paths in step 3 are skipped and reported on the run.

## Scenario 4: Edit in Outline (US3)

1. On a two-way link, edit a published document several times within a minute, publish a new document, and move a document under another parent.
2. Edit a file directly in Git, do not let the webhook deliver, then edit the same document in Outline.

Expected: one commit per document with the latest content, authored by the editor and committed by "Outline"; the new file's front matter contains `resource`; the moved document's file is at the new path. For step 2 the Git file is unchanged, `<name>.outline-conflict.md` appears beside it, and the document shows a conflict notice that disappears after the conflict file is deleted in Git.

Switch the link to *From Git only*: the document is read-only in the editor with a notice naming Git, comments still work, and edits through `documents.update` return `403`.

## Scenario 5: Status and visibility (US4)

Open the collection as a manager, as a reader, and through a public share.

Expected:

| Viewer | Badge | Sync panel |
|---|---|---|
| Manager | repository, branch, last commit and time, state, *Open in Git* | owner, runs, webhook URL, reveal and rotate secret, error detail |
| Reader | same badge | owner, runs with time and outcome, whether the last sync failed; no webhook URL, secret or error detail |
| Public share | none by default; repository, branch and *Open in Git* after a manager enables "Show repository on public shares" | not available |

Search the server log and the `events` table for the token and the secret: no matches.

## Scenario 6: Attribution (US5)

Push a commit whose author email equals a workspace admin's email.

Expected: the revision and activity entry read *via Git* with the commit's stated author name and link to the commit. The admin is not shown as the editor and receives no "you edited" style attribution.

## Scenario 7: Ownership (US6)

1. Suspend the link's owner. Push a commit and edit a document in Outline.
2. As another manager, choose *Take over*.
3. Change the repository URL without entering a token.
4. Unlink.

Expected: after step 1 the badge shows *paused*, managers receive an email, and nothing syncs in either direction. After step 2 the pushed commit is applied and the manager is the owner. Step 3 is refused until a token is entered. After step 4 the webhook URL returns `401`, the `git_syncs` and `git_sync_credentials` rows are gone, and the documents remain. The audit log shows `gitSync.created`, `gitSync.updated` (take-over), `gitSync.run` and `gitSync.deleted`.

## Scenario 8: Workspace switch and outbound protection

- As an admin turn Git sync off in Settings → Security: linking is unavailable, deliveries return `401`, nothing syncs. Turn it on again: the existing link resumes.
- Without `ALLOWED_PRIVATE_IP_ADDRESSES`, test a link to `https://127.0.0.1/…`, `https://169.254.169.254/…` and a host name that resolves to a private address: each fails with *destination not permitted* and no response content is shown.
