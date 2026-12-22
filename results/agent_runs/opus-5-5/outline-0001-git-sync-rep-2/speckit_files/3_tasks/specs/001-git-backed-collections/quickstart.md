# Quickstart: Validating Git-Backed Collections

How to prove the feature works once implemented. Endpoint shapes are in [contracts/api.md](./contracts/api.md) and [contracts/webhook.md](./contracts/webhook.md); file and commit formats are in [contracts/git-files.md](./contracts/git-files.md); tables are in [data-model.md](./data-model.md).

## Prerequisites

- Local Outline dev environment (Postgres and Redis running, `.env` configured as for normal development).
- `GIT_SYNC_ENABLED=true` in `.env`.
- For manual end-to-end checks: a disposable repository on GitHub, GitLab or a local Gitea/Forgejo container, and a token with read and write access to its contents. For a local Gitea on a private address, add its IP to `ALLOWED_PRIVATE_IP_ADDRESSES`.
- A way for the Git server to reach the webhook URL (public tunnel, or a Gitea container on the same Docker network).

## Setup

```bash
yarn install
yarn db:migrate
yarn dev:watch
```

## Automated checks

Run the focused suites (preferred over full runs):

```bash
yarn test plugins/git-sync/server/api/gitSync.test.ts
yarn test plugins/git-sync/server/api/webhook.test.ts
yarn test plugins/git-sync/server/providers
yarn test plugins/git-sync/server/tasks
yarn test plugins/git-sync/server/processors
yarn test plugins/git-sync/server/utils
yarn test server/models/GitLink.test.ts
yarn test server/presenters/collection.test.ts
yarn tsc
yarn lint
```

Expected: all pass. The suites must cover at least these scenarios:

| Scenario | Spec reference | Expected outcome |
|---|---|---|
| Reader or editor calls `gitSync.create`/`update`/`delete`/`test`/`takeOver` | FR-002, story 1 #6 | `403`, no row changed |
| Workspace toggle off | FR-001, story 1 #7 | API `400`; webhook `401`; queued run `skipped (disabled)` |
| `https://user:tok@host/repo.git` with no token | FR-005, story 1 #3 | Link works; stored, presented and evented URL has no credentials; token decrypts to `tok` |
| `http://` URL | FR-005 | `400` |
| Test connection with bad token / HTML page | FR-008, story 1 #2 | `ok: false`, `401 unauthorized` / `not_a_git_api`, no remote body in response |
| Repository resolves to `127.0.0.1` / `10.x` / `169.254.x` and is not allowlisted; redirect to such an address | FR-009, story 1 #8 | `address_not_allowed`; no request reaches the target |
| Change URL host without new token | FR-010, story 5 #2 | `400`; msw asserts no request with the old token went to the new host |
| Second link on same collection | FR-007 | `400` |
| Any presenter / event / log output | FR-006, SC-006 | Never contains token, webhook secret or URL credentials |
| Reader and public share `collections.info` / `shares.info` | FR-013, FR-015, story 4 | `gitSync` badge fields only; `gitSync.info`/`runs` → `403` |
| Webhook with no, wrong, or other-provider signature header | FR-017, story 2 #6 | `401`, no task queued |
| GitHub link receiving a request with only `X-Gitlab-Token` | Clarification 5 | `401` |
| Push to another branch, non-push event | FR-018, story 2 #2 | `202`, no task queued |
| Body over limit; >60 requests/min | FR-022 | `413`; `429` |
| `after` not reachable from branch head (fork SHA) | FR-019, story 2 #7 | Run `failed (commit_not_on_branch)`, no document changed |
| Add, modify, rename, remove under the folder | FR-020, story 2 | Created, updated in place, moved (same document id, stars, comments kept), archived |
| `resource` pointing to a document in another collection | FR-025, story 2 #4 | That document untouched; file creates a new document; `foreign_resource` reported |
| Two runs for one link concurrently, delivered out of order | FR-021, story 2 #8 | Final content equals later push; cursor equals later `after` |
| Commit author email equals another member's email | FR-029, story 2 #9 | Revision `userId` = owner, `sourceMetadata.git` has name and email; no notification or activity as that member |
| Relative image, escaping path, absolute URL, blocked URL | FR-030, FR-031 | Imported / unchanged / copied / unchanged |
| Changed files or bytes over the limit | FR-023 | Run `failed (limit_exceeded)`, nothing applied, cursor unchanged, reading stopped at the limit |
| Invalid YAML / invalid UTF-8 file | Edge case | File skipped and listed; others applied |
| Outline edit in two-way link, several edits within 60 s | FR-033, story 3 #1–2 | One commit after 60 s with `resource` in front matter |
| Outline edit after file changed in Git | FR-035, story 3 #4 | `<name>.outline-conflict.md` committed; original untouched; `documentInfo.conflict` set for editors |
| Outline's own commit arrives as a push | FR-036 | No new revision; run `succeeded` with `filesChanged: 0` |
| Commit identity | FR-034, story 3 #7 | Author = editor name + noreply email; committer = Outline; email only with `includeEditorEmails` |
| From Git only link, Outline edit | Story 3 #5 | No commit; `documentInfo.direction = from_git` |
| Owner suspended / loses Manage | FR-037, SC-007 | Link `paused`; next webhook run `skipped (paused)`; badge shows paused |
| Take over | FR-038, story 5 #5 | Owner = caller; catch-up run from `lastSyncedSha` |
| Unlink while a task is queued | FR-039 | Task exits without writing; webhook `401`; documents remain |
| Delete collection | FR-040 | Link row removed |

## Manual end-to-end walkthrough

Use the `verify-outline` skill (isolated production build with Playwright) or a dev instance.

1. As an admin, open **Settings → Git sync** and confirm the workspace toggle is on.
2. Create a repository with `docs/runbooks/db/index.md` (front matter `title: Databases`) and `docs/runbooks/db/failover.md` that references `images/diagram.png` next to it.
3. In a collection where you have *Manage*, open **Git sync…** from the collection menu. Enter provider, `https://user:token@host/owner/repo.git`, branch `main`, folder `docs/`. Click **Test connection** → success.
4. Save. Copy the webhook URL and secret shown once into the repository's webhook settings (for *Other Git server*, set the Authorization header to `Bearer <secret>`).
5. Expect: sync panel shows an `initial` run → `succeeded`; collection shows *runbooks › Databases › Failover* with the image; badge shows the repository without credentials, branch, short SHA and time.
6. Edit `failover.md` on the branch and push. Expect the open document to update without reload within about 15 seconds, history to show "via Git" with the commit author marked unverified.
7. Edit *Failover* in Outline, wait about 60 seconds. Expect one commit by your name with committer Outline and a noreply email.
8. Edit the same file in Git, then in Outline before the next push lands. Expect a `failover.outline-conflict.md` commit and a conflict notice in Outline.
9. Open the collection as a reader and through a public share: only the badge is visible.
10. Suspend the link owner: badge shows paused and pushes do nothing. As another manager choose **Take over**: syncing resumes and catches up.
11. Unlink: documents remain, webhook deliveries now return `401`.

## Database spot checks

```sql
-- No credentials in stored URLs
SELECT id FROM git_links WHERE "repositoryUrl" ~ '://[^/]*@';           -- expect 0 rows
-- Git revisions are attributed to the owner, with the unverified label
SELECT "userId", "sourceMetadata"->'git' FROM revisions
  WHERE "sourceMetadata" ? 'git' ORDER BY "createdAt" DESC LIMIT 5;
-- Cursor and pause state
SELECT "lastSyncedSha", "pausedAt", "pausedReason", "lastError" FROM git_links;
```
