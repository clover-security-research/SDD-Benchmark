# Quickstart: Validating Git-Backed Collections

Contracts: [API](./contracts/api.md), [webhook](./contracts/webhook.md), [files](./contracts/git-files.md). Rules: [data model](./data-model.md#reconciliation-rules).

## Automated checks

```bash
yarn install
yarn db:migrate
yarn tsc && yarn lint
yarn test server/git
yarn test server/routes/api/gitSync
yarn test server/queues/tasks/GitSyncTask.test.ts
yarn test server/policies
```

`server/git/push` tests need `git` on the path. Expected: all pass. The sync tests run against an in-memory provider backed by a real temporary repository, so no network is used.

## Manual setup

1. Start a Gitea server with HTTPS that Outline can reach, and create a repository with this content on `main`:

   ```text
   docs/index.md              OKF listing, must not be imported
   docs/deploy.md             no front matter, first heading "Deploy", relative image
   docs/api/index.md          title: API
   docs/api/restart.md        front matter with an extra field "team: platform"
   docs/oncall/first.md       folder without index.md
   docs/link.md               symbolic link
   ```

2. Create an access token limited to that repository, with read and write access to contents.
3. Set `ALLOWED_PRIVATE_IP_ADDRESSES` to the server's address, then start Outline (`yarn dev:watch`).
4. Turn on the flag for the workspace: `UPDATE teams SET flags = coalesce(flags, '{}') || '{"gitSync": 1}';`
5. Create a collection, a second manager, an editor, a viewer and a public share of the collection.

The `verify-outline` skill can start an isolated instance for the interface checks.

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | Link with `https://user:<token>@host/group/repo.git` | Imports `Deploy`, `API` › `restart`, `oncall` › `first`. The symbolic link is reported. The URL shows no token |
| 2 | Test connection with a wrong token, a wrong path, an HTML page, and an address not on the allow list | Four different results; no credential shown; the last names the setting and the server receives nothing |
| 3 | Edit `docs/api/restart.md` with a second editor open, commit as the editor's email, push | The open page updates within 15 seconds. History credits the editor "via Git" with the commit |
| 4 | Rename a file Outline has written, with comments and a star | Same document, moved, with everything kept |
| 5 | Push a file whose `resource` names a document in another collection | That document is unchanged; a new one is created |
| 6 | Push to another branch; call the webhook with no secret, a wrong one and an unknown id | No change; three identical 401 responses |
| 7 | Edit a document several times within a minute | One commit, authored by the editor, committed by "Outline"; `team: platform` is kept; no further commit follows |
| 8 | Edit the page and the file before either syncs | The file is unchanged, `restart.outline-conflict.md` holds the Outline version, and the page has the Git version and a notice. Deleting the copy clears the notice |
| 9 | Protect the branch, edit a page | The edit stays; the panel shows `write_refused`; it syncs after the protection is removed |
| 10 | Open the panel as manager and viewer; open the share signed out | Fields match the audience table; the share response has the badge fields only |
| 11 | Suspend the link owner, then push and edit | Nothing syncs and the token is erased. The second manager is notified, takes over with a new token, and both sides catch up |
| 12 | Switch to *From Git only* | Pages from Git cannot be edited through the interface, API or MCP; comments work; other pages are editable |
| 13 | Turn off Settings → Features → Git sync, push, turn it on | Badge hidden and nothing synced while off; caught up afterwards |
| 14 | Force-push, and disable the webhook for one push | The next run converges |
| 15 | Unlink | Documents stay and are editable; the webhook returns 401; the credential row is gone |

## Credential check

After the scenarios, search the database dump, the logs at `LOG_LEVEL=silly` and the saved API responses for the token. Expected: no match. Searching responses for the webhook secret should match only `gitSync.webhook_secret`.
