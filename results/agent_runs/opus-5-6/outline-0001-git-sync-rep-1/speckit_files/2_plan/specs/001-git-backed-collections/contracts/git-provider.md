# Internal Contract: Git Provider Client

`server/git/providers/GitProvider.ts`. Implementations: `GitHubProvider`, `GitLabProvider`, `GiteaProvider` (also used for `other`).

| Method | Returns | GitHub | GitLab | Gitea |
|---|---|---|---|---|
| `getHead(branch)` | `{ commit, rootTree }` | `git/ref`, `git/commits` | `repository/branches` | `branches`, `git/commits` |
| `listTree(commit, path, recursive)` | `{ treeSha, entries: [{ path, mode, type, sha, size? }] }`, or throws `incomplete_listing` | `git/trees` | `repository/tree`, keyset pages | `git/trees`, pages |
| `readBlob(sha, maxSize)` | `Buffer` | `git/blobs`, raw media type | `repository/blobs/:sha/raw` | `git/blobs` |
| `listCommits(path, head, limit)` | `[{ sha, authorName, authorEmail, date }]` | `commits` | `repository/commits` | `commits` |
| `compare(base, head)` | `{ commits, renames, complete }` or null if the base is gone | `compare` | `repository/compare` | `compare`; renames may be absent |
| `webUrl(kind, ref, path)` | URL for *Open in Git* and commits | | | |
| `apiOrigin` | See research R5 | | | |

`GitPusher.push({ branch, expectedCommit, changes, author, committer, message })` returns the new commit id, or throws `branch_moved` or `write_refused`. `GitPusher.canWrite()` requests `info/refs?service=git-receive-pack` and writes nothing.

## Requirements for every request

1. Calls `GitLinkGuard.assert()` first. Test connection has no saved link to guard and uses the caller's own authorization.
2. Uses HTTPS and `Authorization` only, to the allowed origins, with `redirect: "manual"`.
3. Has a time limit of 10 seconds for metadata and 60 seconds for blobs and pushes, combined with the lock's abort signal, and a `size` limit enforced while reading.
4. Validates JSON with zod. A response of another shape is `not_git_provider`.
5. Throws only `GitSyncError { kind, operation, status, repositoryPath, providerMessage, retryAt }`. Logs contain the link id, provider, operation, kind and status.
6. Reads `Retry-After`, `X-RateLimit-Reset` and `RateLimit-Reset` into `retryAt`.

Requests run at most 5 at a time per link.
