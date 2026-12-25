# Quickstart: Validating Git-Backed Collections

Contracts: [API](./contracts/api.md), [webhooks](./contracts/webhooks.md), [files](./contracts/git-files.md), [UI](./contracts/ui.md). States: [data-model.md](./data-model.md).

## Prerequisites

- `yarn install`, PostgreSQL and Redis as for normal development, then `yarn db:migrate`.
- `GIT_SYNC_TEAMS=*` in the environment.
- A Git server reachable over HTTPS with a certificate Node trusts (`NODE_EXTRA_CA_CERTS` for a private CA). A local Gitea container behind a TLS proxy, on a private address that is not loopback, covers most scenarios. Loopback cannot be approved by design.
- A repository with `docs/runbooks/db/index.md`, `docs/runbooks/db/failover.md` and an image, and a token that can write.
- Test accounts: admin Dana, manager Priya, editor Sam, reader Rui.

## Automated checks

```bash
yarn test plugins/gitsync
yarn test server/policies/document.test.ts
yarn test server/utils/fetch.test.ts
yarn tsc && yarn lint
```

Provider clients are tested against recorded responses with `msw`. Engine tests use an in-memory `GitProvider`. For browser checks use the repository's `verify-outline` skill.

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | As Priya, test then save a link to the private server | Refused with the approval message and no address |
| 2 | As Dana, approve the server; as Priya, retry with a URL containing credentials | Link works, "Failover" is under "db", no credentials in any response |
| 3 | Push an edit, a rename and a deletion in one push | Within 15 s: same document renamed with its history, one document archived, open editors update live |
| 4 | Send the webhook with no secret, a wrong secret and an unknown ID | Identical `401`, no run recorded |
| 5 | Push a file whose `resource` names a document in another collection | That document is unchanged; a new document appears in the linked collection |
| 6 | As Sam, edit a document several times within a minute | One commit by Sam with committer "Outline"; its notification causes no revision |
| 7 | Edit in Outline and push to the same file before the sync | Git version shown, Outline version in history and in `failover.outline-conflict.md`, notice clears after the copy is deleted |
| 8 | Force push an older history | Collection matches the new head |
| 9 | Rename the folder on the branch | Run fails, nothing is archived |
| 10 | Suspend Priya, then push and edit | No sync, managers notified within 5 minutes; after Dana takes over with a new token both sides converge |
| 11 | Switch to *From Git only* with a document open in an editor | Editor becomes read-only; `documents.update` returns `403`; commenting works |
| 12 | Open the public share and call the API as Rui | Only the fields allowed by the contract |
| 13 | Turn Git sync off, push and edit, then turn it on | Nothing happens, then both changes sync |
| 14 | Kill the worker during an import | The sync resumes with no duplicates |

## Credential search (SC-007)

After scenarios 1–14, including a failed sync with a server that echoes the token, search for the token in raw, URL-encoded and Base64 form across logs, a database dump and saved API responses. Expect no match. Expect the webhook secret only in manager responses.

## Timing (SC-002)

Push 100 changed files. `finishedAt - requestedAt` in `git_sync_runs` should be under 15 s at the median and 60 s at the 95th percentile over repeated runs.
