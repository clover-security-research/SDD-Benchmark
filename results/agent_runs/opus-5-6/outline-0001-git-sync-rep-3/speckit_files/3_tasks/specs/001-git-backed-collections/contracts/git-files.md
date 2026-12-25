# Contract: Files in Git

## Document file

```markdown
---
type: Document
title: Failover
resource: https://acme.example.com/doc/failover-AbC123xyz0
owner: platform-team
---

Body in CommonMark.
```

- Outline reads `title` and `resource` only. It writes `title`, `resource` and, on new files, `type`. All other fields are kept (`owner` above).
- An existing `resource` that resolves to the document is not rewritten when the title changes.
- No email addresses are added. An email in OKF's `generated.by` is removed on the next write.
- Title order: front matter `title`, first top-level heading, file name.
- UTF-8, LF line endings, one final newline.

## Paths

| Case | Path |
|---|---|
| Document | `<folder>/<parents>/<slug>.md` |
| Child of a document | `<slug>/<child>.md`, or in the same directory if the parent is `index.md` |
| Image added in Outline | `<folder>/assets/<short id>-<name>` |
| Conflict copy | `<name>.outline-conflict.md`, beside the file |

Every path is checked to be inside the linked folder before writing. Ignored when reading: conflict copies, symbolic links, submodules, and files other than `.md`, `.markdown` and images used by a document.

## Commits

```text
Update Failover

Co-authored-by: Rui Costa <rui@example.com>
```

- Author: latest editor's name and email. Committer: "Outline" (on GitLab, the token's user).
- One commit per latest editor per run. Subject: `Create`, `Update`, `Move`, `Remove` or `Add conflict copy of`, then the title; `Update N documents` for several.
- Branch updates are never forced.

## `GitProvider` interface

Implemented by each client. All methods take an `AbortSignal` and throw a redacted `GitProviderError` with `code`, `retryable` and `retryAfter?`.

| Method | Returns |
|---|---|
| `getHead(branch)` | Commit SHA |
| `listTree(commit, folder)` | Complete list of `{ path, blobSha, mode, size? }`, or `null` if the folder is missing; throws if incomplete |
| `readBlob(blobSha, maxBytes)` | Bytes; stops reading at the limit |
| `resolvePath(commit, path)` | Blob entry for a file outside the folder, or `null` |
| `getLastCommit(commit, path)` | `{ sha, authorName, authorEmail, date }` |
| `commit({ branch, parent, changes, message, author, committer })` | `{ sha, parent }`; throws `ref_changed` if a file or the branch moved |
| `openUrl(branch, path)` | Web URL |

`commit` may land on a newer parent on GitLab and Gitea. If the returned parent is not the base of the run, `lastSyncedCommit` is not advanced and another pass follows.
