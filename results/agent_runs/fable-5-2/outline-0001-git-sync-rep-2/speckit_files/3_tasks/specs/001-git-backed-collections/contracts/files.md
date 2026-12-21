# Contract: Repository files and commits

**Feature**: [spec.md](../spec.md) | **Research**: [research.md](../research.md) (R8, R9, R11)

What Outline reads from and writes to the linked folder. This is the interface that people editing in Git, and tools that generate documentation, rely on.

## Files that are processed

| File | Treatment |
|---|---|
| `*.md` under the linked folder | a document |
| `<dir>/index.md` | the document for `<dir>`, parent of the other files in `<dir>` |
| `index.md` directly in the linked folder | an ordinary document at the collection root, unless its front matter contains `okf_version` (the bundle index of an OKF export), in which case it is ignored |
| `log.md` | ignored (reserved by OKF) |
| `*.outline-conflict.md` | never a document; its presence keeps a conflict notice, its removal clears it |
| images referenced by a processed Markdown file | stored as attachments |
| everything else | skipped and reported on the run |

Git LFS pointers and submodules are not followed.

## File format read from Git

```markdown
---
title: Database failover
resource: https://docs.example.com/doc/database-failover-Ab3dEf9hIj
---

Body in Markdown.
```

| Front matter key | Effect |
|---|---|
| `title` | document title. When absent, the title is the file name without `.md` (for `index.md`, the directory name) |
| `resource` | identifies an existing document. Honoured only when that document is in the linked collection and is not archived or deleted. Otherwise ignored, and the file is matched by path or creates a new document |
| any other key | ignored. No key can change permissions, ownership, sharing, collection membership or any other setting |

- Front matter is optional. A file with invalid front matter is skipped and reported.
- The body is converted and sanitised exactly as in the existing Markdown and OKF imports.
- Files larger than 1 MB are skipped and reported.

## Nesting

| Path under the linked folder | Document | Parent |
|---|---|---|
| `a.md` | *a* | collection root |
| `a/index.md` | *a* | collection root |
| `a/b.md` | *b* | *a* |
| `a/b.md` with no `a/index.md` | *b* | a placeholder document titled `a` |

Moving or renaming a file that carries `resource` updates and re-nests the same document. A file without `resource` that moves is seen as one removal and one addition.

## Images

- A relative path is resolved against the file's directory, must stay inside the repository, and is read at the same commit.
- An absolute `http` or `https` URL is fetched without any credentials, under the installation's outbound request rules.
- Only image content is accepted, up to the installation's document attachment size limit.
- When an image is refused or cannot be read, the original reference is left in the document and the file is still applied.

## Removal

A removed file archives its document. The document can be restored in Outline as usual; on a two-way link restoring it writes the file again.

## Files written by Outline (two-way links)

- One file per published document. Drafts are not written.
- Front matter is the existing OKF export front matter (`type`, `title`, `description`, `resource`, `status`, `generated`), always including `resource` from the first commit of a document (FR-027). When the link's author email option is *non-personal*, `generated.by` uses the member's id and not their email address.
- A new document is written to `<parent directory>/<slug of title>.md`. If that path exists, the document's short id is appended.
- A document that has children is written as `<slug>/index.md`.
- Re-parenting a document moves its file and the files of its descendants. Retitling changes `title` only; the path does not change.
- Archiving, deleting, unpublishing or moving a document out of the collection removes its file.
- Images are referenced by their Outline URLs; image binaries are not committed.

## Commits made by Outline

| Field | Value |
|---|---|
| Author name | the name of the member who last edited the document |
| Author email | that member's email, or `<member id>@users.noreply.<workspace host>` when the link uses a non-personal address |
| Committer | `Outline <noreply@<workspace host>>` |
| Message | `Add <path>`, `Update <path>`, `Move <old path> to <path>` or `Remove <path>` |
| Frequency | at most one commit per document per 60 seconds |
| Branch | the linked branch only; never force-pushed |

Outline does not re-import its own commits, and does not commit changes that arrived from Git.

## Conflicts

When a file changed in Git since it was last synced and the document also changed in Outline:

- the file in Git is left as it is;
- the Outline version is committed next to it as `<name>.outline-conflict.md`;
- the document shows a conflict notice until `<name>.outline-conflict.md` is removed from the repository.

## Path safety

Paths from notifications, comparisons and Markdown references are normalised before use. Absolute paths, backslashes, NUL bytes and any path that resolves outside the linked folder (documents) or outside the repository (images) are rejected, and nothing is read for them.
