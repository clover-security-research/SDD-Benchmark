# Quickstart: Validate Git-Backed Collections

This guide describes end-to-end validation after the implementation is present. It is a test/run guide; implementation details are in [plan.md](plan.md), [data-model.md](data-model.md), and [contracts/git-sync-api.md](contracts/git-sync-api.md).

## Prerequisites

- Node.js version allowed by `package.json` and Yarn 4.
- Outline configured with PostgreSQL, Redis, file storage, and the worker service enabled.
- A test workspace with a collection manager and at least one non-manager reader.
- A disposable HTTPS GitHub, GitLab, or Gitea repository with a `main` branch and a `docs/` folder. Configure a least-privilege token that can read and write repository contents for two-way scenarios.
- For a private/self-hosted Git host, configure its hostname in the deployment Git host allowlist before running connection tests. Public provider hosts use the normal outbound HTTPS policy.
- The application host must be reachable by the repository provider for webhook delivery.

Install dependencies and apply migrations:

```bash
yarn install
yarn db:migrate
```

Start the API, worker, and frontend using the repository's configured development environment (for example, `yarn dev:watch`). Configure the webhook URL in the Git provider using the URL returned by Outline. Store the one-time webhook secret in the provider's webhook configuration and send push events only.

## Automated validation

Run the focused server tests added with implementation:

```bash
yarn test server/models/GitLink.test.ts
yarn test server/routes/api/gitLinks/gitLinks.test.ts
yarn test server/routes/webhooks/gitSync.test.ts
yarn test server/queues/tasks/GitSyncTask.test.ts
yarn test server/queues/tasks/GitOutboundTask.test.ts
yarn test server/commands/gitSyncReconciler.test.ts
```

Run the focused client coverage for link status, forms, and read-only behavior:

```bash
yarn test app/models/GitLink.test.ts
yarn test app/scenes/Collection/components/GitSyncPanel.test.tsx
yarn test app/components/Collection/GitLinkDialog.test.tsx
```

The file names above describe the intended test boundaries and may be adjusted to the final module split. The tests should cover provider payload/signature verification, secret redaction, permissions, path/resource reconciliation, branch ordering, importer rollback on incomplete responses, relative image resolution at a pinned commit, live collaborative document updates, outbound debounce, conflict preservation, read-only enforcement, owner takeover, feature disablement, and unlink cancellation.

## Manual end-to-end scenarios

### 1. Test and create a link

1. Sign in as a collection manager and open the collection's Git sync panel.
2. Enter the provider, HTTPS repository URL, token, `main`, and `docs/`; test the connection.
3. Verify success displays repository, branch, and folder without echoing the token. Try an invalid token and an invalid URL; verify sanitized provider details are shown and the secret does not appear in UI, API responses, logs, or stored run details.
4. Create the link and verify the manager receives a webhook URL, provider secret, and initial run status. Confirm the secret is shown only in the creation/rotation response and never to readers.
5. Verify the initial import creates the repository documents in the linked Outline collection and reports progress/errors in the panel.

### 2. Verify inbound reconciliation and stable identity

1. Push a new Markdown/OKF file, edit its title and body, move/rename it while retaining its `resource` URL, and remove another tracked file.
2. Verify the same Outline document ID survives the move, its history/comments/stars/references remain, and the removed document is archived rather than permanently deleted.
3. Add a nested directory with `index.md` and a child document. Verify the index maps to the directory's parent document.
4. Push a commit to a different branch and verify no collection change occurs. Send duplicate and out-of-order webhook deliveries; verify final collection state matches the current configured branch and an older notification cannot roll back the link cursor.
5. Add a relative image and an absolute external image. Verify the relative image comes from the same Git commit as its document and the external image is copied into Outline attachments.
6. Keep a document open in a second browser session while pushing a change. Verify the content updates live and creates history/activity attribution for the matched workspace Git author, or the link owner plus Git author label when no email matches.

### 3. Verify outbound edits and conflicts

1. In a two-way link, publish, edit, create, and move documents in Outline. Wait for the configured 60-second debounce and verify the branch receives OKF files at the expected paths with an Outline `resource` URL.
2. Verify Git author is the Outline editor and Git committer is identified as Outline. Make several rapid edits to one document and verify they coalesce into at most one commit within the debounce window.
3. Edit the same file directly in Git before the pending Outline job runs. Verify the original Git file is preserved, the Outline version is written as a sibling conflict copy, the document shows a conflict notice, and replaying the task does not create duplicate conflict files.
4. Switch the link to From Git only. Verify the editor is read-only and direct document mutation requests are rejected server-side, while incoming Git changes continue to update the collection.

### 4. Verify permissions, lifecycle, and metrics

1. Sign in as a non-manager. Verify the collection badge and read-only sync history are visible, but link creation, settings, token rotation, takeover, and unlink are denied.
2. Suspend/offboard the link owner, then take over as another collection manager. Verify inbound and outbound synchronization continues and the former owner cannot manage the link or regain workspace access through it.
3. Disable Git sync as a workspace administrator. Verify no new links or sync work are accepted, queued jobs stop before mutation, and existing documents/mappings remain. Re-enable and verify a reconciliation resumes from the recorded cursor.
4. Unlink the collection during queued work. Verify webhook authentication is invalidated and no later job changes the collection; confirm all documents remain.
5. Inspect metrics for linked collections, inbound/outbound commits, push latency, conflict count, duration, provider, and file count. Verify tags contain no link/workspace/document IDs, repository credentials, or webhook secrets.

## Expected outcomes

- Median successful push-to-visible latency is below 15 seconds and at least 95% complete within 60 seconds (SC-001 and SC-002).
- Valid resource URLs preserve document identity through moves/renames; removals archive content and dependent history.
- Two-way edits reach Git with expected authorship, debounce, and conflict preservation; From-Git-only documents reject Outline content writes.
- Public collection status shows repository, branch, last successful commit/time, and open-in-Git link. Visible activity and diagnostics never expose secrets.
- Workspace disablement, ownership takeover, and unlink have the lifecycle behavior defined in the contract and feature requirements.

