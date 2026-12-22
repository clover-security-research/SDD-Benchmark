# Quickstart: Validating Git-Backed Collections

**Feature**: `001-git-sync-collections` | Contracts: [contracts/](./contracts/) | Data model: [data-model.md](./data-model.md)

This guide shows how to prove the feature works end to end. It lists the scenarios to run and the results to expect. It does not contain the implementation.

## Prerequisites

- A working Outline development setup (Node per `package.json` `engines`, Yarn, PostgreSQL and Redis as in `docs/ARCHITECTURE.md`).
- `.env` with:
  ```bash
  GIT_SYNC_ENABLED=true
  # Only for the private-network scenarios (User Story 7):
  # ALLOWED_PRIVATE_IP_ADDRESSES=10.20.0.0/16
  ```
- For the manual end-to-end runs: a disposable Gitea instance (for example `docker run -p 3001:3000 gitea/gitea`) or a scratch GitHub or GitLab repository, and a personal or project access token with repository read/write.
- A workspace where an admin has turned on **Git sync** under Settings → Security.

## Setup

```bash
yarn install
yarn db:migrate            # creates git_links, git_sync_runs, git_sync_files and alters revisions/documents/collections
yarn dev:watch
```

## Automated validation

Run the collocated tests for the feature (prefer single files, per AGENTS.md):

```bash
yarn test plugins/git-sync/server/api/gitLinks.test.ts          # API contract, auth, FR-041 uniform not found
yarn test plugins/git-sync/server/api/webhook.test.ts           # signatures for each provider, uniform 404, rate limit
yarn test plugins/git-sync/server/tasks/GitSyncInboundTask.test.ts   # tree diff, resource scoping, ordering, archive
yarn test plugins/git-sync/server/tasks/GitSyncOutboundTask.test.ts  # debounce, author, conflict copy, loop guard
yarn test plugins/git-sync/server/utils/GitRedactor.test.ts     # token, secret and URL credential redaction
yarn test plugins/git-sync/server/utils/GitHttpClient.test.ts   # blocked addresses, redirects, body limits
yarn test server/models/GitLink.test.ts                         # URL parsing, state transitions
yarn test server/policies/document.test.ts                      # sourceControlled read-only abilities
yarn tsc && yarn lint
```

Expected: all pass. `yarn tsc` must also pass after `revisions.userId` and `documents.lastModifiedById` become nullable, which proves every reader handles a missing user.

## Manual end-to-end scenarios

Use the API (`POST /api/gitLinks.*`, see [contracts/api.md](./contracts/api.md)) or the collection's **Git sync** settings.

| # | Story | Steps | Expected outcome |
|---|---|---|---|
| 1 | US1 | Create a link to a repository whose `docs/` holds `runbooks/index.md`, `runbooks/db/failover.md` and `runbooks/db/backup.md` | The response holds the webhook URL and secret once. A run with `trigger: initial` succeeds. The tree is *Runbooks* → *db* → *Failover*, *Backup* |
| 2 | US1 | Create with `https://user:TOKEN@host/group/repo.git` and no token | `gitLinks.info.repositoryUrl` has no credentials. `TOKEN` does not appear in the DB `repositoryUrl`, the logs or the event `data` (`grep -r TOKEN` on the log output) |
| 3 | US1 | `gitLinks.test` with a wrong token | `ok: false`, `status: 401` and a short message. No token in the message |
| 4 | US1 | Same calls as a member with only Read or Edit | `gitLinks.create/update/takeOver/delete/test` → 403. `gitLinks.info` returns only the badge |
| 5 | US2 | Configure the webhook in the provider, push a commit that adds `docs/runbooks/db/restore.md` | *Restore* appears under *db* within about 15 s. A revision exists. An open editor updates without a reload |
| 6 | US2 | Rename `failover.md` → `failover-primary.md` in Git | The same document id is updated in place. Stars and comments are kept |
| 7 | US2 | Push a file whose `resource` points to a document in another collection | That document is unchanged. A new document is created. The run has a `resourceOutsideCollection` warning |
| 8 | US2 | `curl` the webhook with no or a wrong secret, and with an unknown id | Identical `404 {"ok":false}`. No run queued |
| 9 | US2 | Send a valid-signature payload whose `commits[].added` lists a file that is not in the commit | Only files actually present at the head change |
| 10 | US3 | Edit a published document three times within 60 s | Exactly one commit. Author = editor, committer = Outline |
| 11 | US3 | Change the file in Git, then edit the same document in Outline | The Git version stays. `<name>.outline-conflict.md` is committed. Editors see a conflict notice |
| 12 | US3 | Set the direction to `fromGit` | Documents are read-only with the "edited in Git" notice. Comments still work. No commits |
| 13 | US4 | Push an unsigned commit whose author email equals a member's email | The revision shows "Name via Git" with no user. No notification is sent as that member |
| 14 | US4 | Push a signed and verified commit by a member's provider account | The revision and "last edited by" show the member, labelled *via Git* |
| 15 | US5 | View as a reader, a manager, a public-share visitor and a non-member | Reader: badge and runs. Manager: also owner, webhook URL and full error. Share: badge only (private repositories only with `showOnPublicShares`). Non-member: `gitLinks.info` → not found |
| 16 | US6 | Suspend the owner, push, then `gitLinks.takeOver` as another manager | The push run is `paused` and nothing changes. After take-over, the catch-up run applies the paused pushes |
| 17 | US6 | `gitLinks.delete`, then replay the webhook | `404`. Documents remain. The `git_links` row (and its encrypted columns) is gone |
| 18 | US7 | Link to `https://10.20.0.5/…` without, then with, `ALLOWED_PRIVATE_IP_ADDRESSES` | Without it: `code: blockedAddress` and the generic message, nothing about the host. With it: test, import and commit work |
| 19 | US7 | Point the hostname to a public IP for save, then to `169.254.169.254` | The next run fails with `blockedAddress`. No request reaches the metadata address |

## Database checks

```sql
-- Credentials are only stored encrypted, and URLs are credential-free
SELECT "repositoryUrl", "accessToken" IS NOT NULL AS has_token FROM git_links;
-- The file map only references documents in the linked collection (must return 0 rows)
SELECT f.id FROM git_sync_files f
  JOIN git_links l ON l.id = f."gitLinkId"
  JOIN documents d ON d.id = f."documentId"
 WHERE d."collectionId" <> l."collectionId";
-- Unverified Git revisions carry no user
SELECT "userId", "sourceMetadata"->'git' FROM revisions WHERE "sourceMetadata" ? 'git' ORDER BY "createdAt" DESC LIMIT 5;
```

## UI verification

Use the `verify-outline` skill to start an isolated instance and capture screenshots of the collection Git settings dialog, the **Synced with Git** badge, the sync panel (reader and manager views), the "edited in Git" notice, and the conflict notice.
