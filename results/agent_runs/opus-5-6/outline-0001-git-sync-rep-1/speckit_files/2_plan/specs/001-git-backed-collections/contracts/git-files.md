# Repository File Contract

## Reading

- Files ending in `.md` or `.markdown` under the linked folder, up to 1,536,000 bytes each and valid UTF-8. A byte order mark and CRLF line endings are accepted.
- Not imported: the linked folder's own `index.md`, and names matching `*.outline-conflict.md` or `*.outline-conflict-<n>.md`.
- Skipped and reported: symbolic links, submodules, LFS pointers, and malformed, oversized or non-UTF-8 files. A skipped file is not a removal; its document is left alone.
- Front matter that is not valid YAML makes the file malformed.
- Per run: 10,000 Markdown files, 100 images per file, `FILE_STORAGE_UPLOAD_MAX_SIZE` per image, and `FILE_STORAGE_IMPORT_MAX_SIZE` in total. Exceeding a run limit fails the run before anything is archived.

**Title**: front matter `title`, then the first heading, then the file name, shortened to 100 characters. A leading H1 equal to the title is not repeated in the body.

**Nesting**: folder `foo` is the children of `foo/index.md`; otherwise of `foo.md` beside it; otherwise of a generated document named `foo`. Folders without Markdown files create nothing.

**`resource`**: used only if its host is the workspace's current or a previous host, and its document is published in the linked collection or was archived from it by this link. Otherwise it is ignored without comment, so the run does not reveal whether the document exists.

**Links** to files in the folder become links to their documents. **Relative images** are resolved from the file, or from the repository root if they start with `/`, and read at the same commit. **Absolute image URLs** are copied into Outline. References to Outline attachments outside the collection are removed.

Content goes through `DocumentConverter` and the editor schema like any other import.

## Writing

```markdown
---
type: Document
title: Restart the API
description: How to restart the API safely.
resource: https://acme.getoutline.com/doc/restart-the-api-hDYep1TPAM
status: stable
generated:
  by: human:sam@acme.com
  at: 2026-12-23T10:00:00.000Z
team: platform            # unknown fields and comments are kept as they are
---

# Restart the API

…
```

- New files are named `<title>.md` using `serializeFilename`, with ` (1)`, ` (2)` added when the name is taken. Uniqueness ignores case and Unicode form. `index.md`, `log.md` and conflict names are never chosen.
- The name is kept when the title changes. It changes only when the document moves and the name is taken in the new folder.
- Children of `foo.md` go in `foo/`; children of `foo/index.md` go in `foo/`.
- `title` is rewritten only if the document's title changed, so a title longer than 100 characters survives other edits.
- `generated` and `description` alone never cause a commit.
- Images of the document go to `attachments/<attachment id>.<ext>` in the linked folder and are referenced by relative path. An attachment is sent only if it is an accepted image whose `documentId` is a published document in the collection. Other references keep their Outline URL. An image Outline wrote is removed when nothing uses it.
- Links between documents in the collection become relative paths.

## Commits

- **Author**: name and email of the latest editor. **Committer**: `Outline <noreply@<workspace host>>`. Line breaks, control characters, `<` and `>` are removed from names and emails.
- **Message**: `Update docs/foo.md`, `Add …`, `Move … to …`, `Remove …`, or `Sync 40 documents from Outline`, followed by `Co-authored-by` lines for other editors.
- One commit per edited document. A move or removal of a subtree is one commit. When more than 20 documents are waiting, as after a first link or a pause, they are committed in groups of up to 100.
- Before a push, every path is checked to be inside the linked folder. The only reference updated is `refs/heads/<branch>`, with the expected old commit id. If the branch has moved, the run starts again from the new head.

## Conflict copies

`foo.md` → `foo.outline-conflict.md`, then `foo.outline-conflict-2.md`. A copy has the Outline version's front matter without `resource`, so renaming it into place cannot take over the document. Outline never changes or removes a copy. Deleting it in Git clears the notice.
