# Contract: Files in the linked folder

What Outline reads from and writes to the repository. The format is the Open Knowledge Format as produced by the existing export (`server/models/helpers/OKFHelper.ts`).

## File shape

```text
---
type: Document
title: Failover
description: How to fail the primary over.
resource: https://acme.example.com/doc/failover-Xk29dLmQ1z
status: stable
generated:
  by: human:sam@example.com
  at: 2027-01-12T09:30:00.000Z
---

Markdown body…
```

## Reading (Git → Outline)

| Input | Behaviour |
|-------|-----------|
| `*.md` under the linked folder | One document each. Other file types, Git LFS pointers, submodules and symlinks are ignored. |
| `*.outline-conflict.md` | Never imported. |
| `title` | Document title; a leading emoji becomes the icon. Missing or empty: the file name without extension (for `index.md`, the folder name). Truncated to the maximum title length. |
| `resource` | Honoured only when its origin is this workspace's URL and it names a document that is in the linked collection. Then that document is updated in place and moved to match the file's position. Otherwise ignored, the file creates a new document, and the run records `reference_ignored`. Two files naming the same document: the first in path order wins, the rest are new documents (`duplicate_reference`). |
| Any other front matter key (`type`, `description`, `status`, `generated`, unknown keys) | Ignored. Nothing in front matter can change permissions, sharing, ownership, collection or workspace. |
| No front matter | Title from a leading H1 if present, else the file name. |
| Invalid YAML, not UTF-8 text, over the size limit, too deep, or beyond the file limit | Skipped and reported; other files still apply. |
| Folder `x/` with `x/index.md` | `index.md` is the parent document of everything in `x/`. |
| Folder `x/` with sibling `x.md` and no `x/index.md` | `x.md` is the parent (the existing export layout). |
| Folder `x/` with neither | An empty parent document titled from the folder name. |
| Image with a relative path | Read from the same repository at the same commit; must resolve inside the repository; stored as an attachment. |
| Image with an absolute `http(s)` URL | Copied to an attachment when it can be fetched safely; otherwise the reference is left as written. |
| File removed | Its document is archived. |
| File moved or renamed | Paired with its document by `resource`, then by identical content; the document is moved and keeps its history. |

## Writing (Outline → Git, two-way links only)

| Case | Result |
|------|--------|
| Published document in the linked collection | One file with the front matter above; `resource` is always written. |
| Draft, or document outside the collection | Never written. |
| First write of a new document | `<folder>/<parent directory>/<slug-of-title>.md`, made unique with the document's URL ID; never `index.md`, `log.md` or a conflict name. |
| Retitle | File content changes; the path does not. |
| Move within the collection | File (and its children's folder) moves to the matching path in one commit. |
| Archive, delete, unpublish, or move out of the collection | File removed. |
| File changed in Git since the last sync | The file is left as is; Outline's version is written to `<name>.outline-conflict.md` beside it. |
| Attachments | Not written in v1; image references are the document's attachment URLs. |
| Comments, reactions, permissions | Never written. |

## Commits made by Outline

- Author: the member who made the edit, with their email or, when the link uses non-personal addresses, `<userId>@users.noreply.<workspace host>`.
- Committer: "Outline". On GitLab the committer is the access token's account (research D7).
- Message: `Update <title>` / `Add <title>` / `Move <title>` / `Remove <title>`, with a trailer naming the Outline document URL.
- Always a fast-forward of the linked branch; never a force push.
