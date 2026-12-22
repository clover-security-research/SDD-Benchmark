# Quickstart: Validating Git-Backed Collections

**Feature**: `001-git-backed-collections` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. It describes scenarios and
expected outcomes. For endpoint shapes see [contracts/api.md](./contracts/api.md)
and [contracts/webhook.md](./contracts/webhook.md). For file layout see
[contracts/git-files.md](./contracts/git-files.md). For tables see
[data-model.md](./data-model.md).

## Prerequisites

- Node and Yarn as pinned by the repository (`.nvmrc`, `package.json`
  `engines`). Docker is needed for Postgres, Redis and a local Gitea.
- Dependencies installed and migrations applied:

  ```bash
  yarn install
  yarn db:migrate
  ```

- In `.env`:

  ```bash
  GIT_SYNC_ENABLED=true
  # Allow the local Gitea container (private address) for testing only
  ALLOWED_PRIVATE_IP_ADDRESSES=172.16.0.0/12
  ```

- A local Gitea for the provider round-trip:

  ```bash
  docker run -d --name gitea-test -p 3001:3000 gitea/gitea:latest
  ```

  Create a user, a repository `ops/runbooks` with branch `main`, and a
  personal access token with repository read and write scope. Commit this
  fixture:

  ```text
  docs/runbooks/db/index.md        (front matter title: "db")
  docs/runbooks/db/failover.md     (front matter title: "Failover")
  docs/runbooks/ops/restart.md     (no front matter, folder has no index.md)
  docs/runbooks/notes.pdf          (unsupported → warning)
  ```

  Gitea is used because it covers HMAC webhooks and the multi-file contents
  API locally. GitHub and GitLab adapters are covered by the mocked-HTTP unit
  tests below.

## Automated checks

Run the focused test files. Avoid running the whole suite.

```bash
yarn test server/models/GitLink.test.ts
yarn test server/policies/gitLink.test.ts
yarn test plugins/git-sync/server/helpers/GitUrlHelper.test.ts
yarn test plugins/git-sync/server/helpers/GitRedactor.test.ts
yarn test plugins/git-sync/server/helpers/GitPathHelper.test.ts
yarn test plugins/git-sync/server/api/gitSync.test.ts
yarn test plugins/git-sync/server/api/webhook.test.ts
yarn test plugins/git-sync/server/providers/GitHubProvider.test.ts
yarn test plugins/git-sync/server/providers/GitLabProvider.test.ts
yarn test plugins/git-sync/server/providers/GiteaProvider.test.ts
yarn test plugins/git-sync/server/providers/GenericGitProvider.test.ts
yarn test plugins/git-sync/server/tasks/GitSyncRunTask.test.ts
yarn test plugins/git-sync/server/tasks/GitSyncOutboundTask.test.ts
yarn test plugins/git-sync/server/processors/GitSyncDocumentProcessor.test.ts
yarn test plugins/git-sync/server/processors/GitSyncOwnerProcessor.test.ts
yarn tsc && yarn lint
```

Expected: all pass. The security assertions listed in
[research.md R18](./research.md) are part of these files.

## Manual end-to-end scenarios

Start the app (`yarn dev:watch`), or use the `verify-outline` skill to launch
an isolated production build and capture screenshots and traces as evidence.

| # | Scenario (spec ref) | Steps | Expected outcome |
|---|---|---|---|
| 1 | Test connection: success (US1-1) | Collection → *Git sync* → Gitea, URL `https://<gitea>/ops/runbooks.git`, token, branch `main`, folder `docs/runbooks` → *Test connection* | Inline success naming `ops/runbooks` and `main` |
| 2 | Test connection: bad token (US1-2) | Change the token → *Test* | Inline failure with `401` and an excerpt of 500 characters or fewer. The token string is absent from the UI, the network response and the server logs (`grep <token> logs` finds nothing). |
| 3 | URL credentials (US1-3) | Paste `https://user:<token>@<gitea>/ops/runbooks.git` with an empty token field → *Save* | The link is saved. `gitSync.info` and the UI show the URL without `user:<token>@`. The `git_links.repositoryUrl` column has no credentials. |
| 4 | Webhook details and first import (US1-4, US1-5, FR-017) | After saving | The webhook URL and secret are shown once. The panel shows an `initial_import` run that succeeds or is partial. The collection contains *db* → *Failover*, and *ops* (placeholder) → *restart*. The run has a warning for `notes.pdf`. |
| 5 | Permissions (US1-6, FR-003) | As a member without *Manage*, call `gitSync.create`, `gitSync.update`, `gitSync.test` and `gitSync.delete` | `403` each time |
| 6 | Workspace off (US1-7, FR-002) | Admin: Settings → API & Access → turn *Git sync* off. Push a change. | The link form is unavailable. The webhook returns `202 ignored`. No run is created. The link is kept. Turning it back on resumes syncing on the next push. |
| 7 | Push sync (US2-1, US2-10) | Configure the Gitea webhook (URL and secret from step 4). Open *Failover* in a second browser. Push an edit to `db/failover.md`. | Within seconds the open editor shows the new text without a reload. `lastSyncedCommit` equals the branch head. History shows "*{author}* via Git · `<sha>`", recorded as the owner. |
| 8 | Other branch (US2-2) | Push to `feature/x` | `202 ignored`, no run |
| 9 | Forged requests (US2-3, US2-4, FR-012) | `curl` the webhook with a bad `X-Gitea-Signature`. Then send it with no event header. Then send it with `X-GitHub-Event: push` to the Gitea link. | `401` with the same body each time. No run is created. |
| 10 | Rename keeps identity (US2-6, FR-018, SC-005) | Add a comment and a star on *Failover*. `git mv db/failover.md ops/failover.md` and push. | Same document id, now under *ops*. The comment, star and history are kept. |
| 11 | Forged `resource` (US2-7, FR-019) | Create a document in a **different** collection. Push a file whose `resource` is that document's URL. | The other document is unchanged. A new document is created in the linked collection. The run shows a `resource_out_of_scope` warning. |
| 12 | Delete archives (US2-8, FR-023) | `git rm ops/restart.md` and push | *restart* is archived and can be restored from Archive |
| 13 | Ordering (US2-9, FR-016) | Push two commits about 1 s apart | The runs process one at a time. The collection ends at the second head. A coalesced run shows `superseded`. |
| 14 | Outbound commit (US3-1 to US3-3, FR-027 to FR-029) | Two-way link: edit *Failover* three times within 30 s | After about 60 s, exactly **one** commit updates the file. Its front matter includes `resource:`. Author: the editor's name and email. Committer: `Outline`. |
| 15 | Outbound move (US3-4) | Move *Failover* under *db* in the sidebar | One commit moves the file. Nothing is left at the old path. |
| 16 | Conflict (US3-5, FR-030) | Edit `db/failover.md` in Gitea's web UI, but block the webhook (disable it), then edit the document in Outline | `db/failover.outline-conflict.md` is committed. The original file is unchanged. Editors see the conflict notice. |
| 17 | No echo (US3-8) | After step 7, wait 2 minutes | No commit authored by Outline appears for the inbound change |
| 18 | From Git only (US3-6, FR-031) | Switch the direction to *From Git only* | Documents are read-only for everyone, with a notice and an *Open in Git* link. No commits happen. *New doc* is disabled in the collection. |
| 19 | Drafts (US3-7) | Create a draft in the collection | No commit |
| 20 | Badge visibility (US4-1, US4-2, FR-034, FR-035) | View the collection as a manager, as a read-only member, and as an anonymous visitor of a public collection share. Inspect the `gitSync.info` responses. | All three see the badge (clean URL, branch, commit, time, status, *Open in Git*). Only the manager response contains `webhookUrl`, `owner` and `lastError`. Neither response ever contains `webhookSecret` or `accessToken`. |
| 21 | Redacted errors (US4-3, FR-036) | Revoke the Gitea token and push | The panel shows the provider, `GET`, a clean URL, `401` and an excerpt with no token. The server log line has the link id and provider and no token. |
| 22 | Rotate secret (US4-4) | Panel → *Rotate secret* | The new secret is shown once. The old secret is rejected (`401`). Updating Gitea to the new one works. |
| 23 | Repository change needs token (US5-2, FR-007) | `gitSync.update` with a new `repositoryUrl` and no `accessToken` | `400` with *A new access token is required…*. The stored token is not used against the new host (check the mock or the Gitea access log). |
| 24 | Owner suspended (US5-3, FR-039, SC-007) | Suspend the link owner. Push, and edit a document. | Nothing syncs. The panel shows *Paused – owner no longer has access* |
| 25 | Take over (US5-4) | Another manager → *Take over* (confirm the token) | Owner changed, status active. The queued manual run syncs. This takes under 1 minute. |
| 26 | Unlink (US5-5, FR-038) | Panel → *Unlink*, then replay a captured webhook | Documents remain. The `git_links` row is gone. The webhook returns `401`. |
| 27 | SSRF (FR-009) | Remove `ALLOWED_PRIVATE_IP_ADDRESSES`, then *Test connection* to `https://127.0.0.1/…` and `https://169.254.169.254/…` | `ok:false` with *address is not allowed* and operator guidance. No request reaches the target. |
| 28 | Path safety (edge case) | Push a symlink, a `../` relative image, an LFS pointer and a 6 MB `.md` | Each is skipped with a matching warning code. The rest of the run applies. |

## Database spot checks

```sql
SELECT "repositoryUrl", status, "lastSyncedCommit" FROM git_links;
SELECT direction, trigger, status, "changedCount", "skippedCount" FROM git_sync_runs ORDER BY "createdAt" DESC LIMIT 5;
SELECT path, "isPlaceholder", "conflictPath" FROM git_synced_documents;
SELECT name, "modelId" FROM events WHERE name LIKE 'gitLinks.%' ORDER BY "createdAt" DESC;
```

Expected: no credentials in `repositoryUrl`. `accessToken` and
`webhookSecret` are encrypted bytes. The audit events listed in FR-033 are
present.
