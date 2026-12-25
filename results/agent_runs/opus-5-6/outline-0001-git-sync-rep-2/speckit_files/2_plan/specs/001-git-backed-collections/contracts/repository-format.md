# Contract: Repository Format

What Outline reads from and writes to the linked folder. Paths below are relative to it.

## Reading

### Files

- `*.md` and `*.markdown` are documents. Other files are ignored unless an imported document references them as an image.
- Skipped: symbolic links, submodules, any path with a segment starting with `.`, and `*.outline-conflict.md`.
- Text must be valid UTF-8. A byte order mark and CRLF line endings are accepted.

### Nesting

| Repository | Outline |
|---|---|
| `guide.md` | Document at the top level |
| `guide/index.md` | Document "guide", parent of everything in `guide/` |
| `guide/` without `index.md`, with `guide.md` beside it | `guide.md` is the parent (today's OKF export writes this) |
| `guide/` without either | Empty parent document named "guide" |
| `guide.md` and `guide/index.md` | Two documents. `index.md` is the parent |
| `index.md` at the root with `okf_version` in its front matter | Bundle listing, ignored |
| Other `index.md` at the root | Ordinary top-level document |
| Folder without Markdown anywhere beneath it | Ignored |

### Front matter

| Key | Use |
|---|---|
| `title` | Title. Falls back to the first level 1 heading, then the file or folder name. Cut to 100 characters |
| `resource` | Identifies an existing document **in the linked collection** by the id in its path. Otherwise disregarded, with no report of whether the target exists |
| All others | No effect, and kept when Outline rewrites the file |

Front matter that is not a YAML mapping, is over 64 KB, or uses anchors or aliases makes the file skipped and reported.

### Matching a file to a document

In order: `resource`, the existing association for the path, then an exact rename (one removed path and one new path with the same content). Otherwise a new document. If two files claim one document, the one already associated keeps it, then the first by path. The other becomes a new document and a warning is recorded.

### Links and images

- A relative link to an imported file becomes a link to its document. Others are left as written.
- A relative image is read at the commit being synced. It may be outside the linked folder but not outside the repository. PNG, JPEG, GIF, WebP, AVIF and SVG are accepted, checked by content.
- An image at an absolute URL is downloaded into Outline.
- A reference to an Outline attachment that does not belong to the collection is removed and reported.

## Writing

Only for Two-way links, and only published documents.

### Paths

- A document without children is `<parent folder>/<name>.md`. A document with children is `<name>/index.md`.
- When a document gains its first child, its file moves to `index.md` in the same commit, unless it already uses the `guide.md` beside `guide/` form. It does not move back when it loses its children.
- **Changing a title does not rename the file.** Only moving a document moves its file.
- `<name>` comes from the title: normalized to NFC; control characters, `/ \ : * ? " < > | %` and leading or trailing dots and spaces removed or replaced with `-`; at most 100 bytes on a character boundary; "Untitled" if empty.
- `index`, `log`, Windows device names and names ending in `.outline-conflict` get a suffix.
- Paths equal without regard to case get ` (2)`, ` (3)`. A name once given is kept.
- Every path is checked against the linked folder again just before the commit.

### Content

```markdown
---
type: Document
title: Restart the queue
description: …
resource: https://wiki.example.com/doc/restart-the-queue-Ab12Cd34Ef
status: stable
generated:
  by: human:sam@example.com
  at: 2026-12-23T10:00:00.000Z
---

Body as CommonMark.
```

- These keys are replaced on every write. Other keys in the existing file are kept in their order.
- Links to documents with a file in the folder are relative. Other document links are absolute Outline URLs. When a file moves, files linking to it are rewritten in the same commit.
- Images are written to `assets/<first 8 characters of attachment id>-<name>`. Other attachments stay as Outline URLs.

### Commits

| Part | Value |
|---|---|
| Message | `Update <title>`, or `Update <n> documents from Outline`, on one line |
| Author | Last editor in the batch |
| `Co-authored-by` | Other editors in the batch |
| Committer | `Outline <noreply@<installation host>>`. On GitLab, the token's user |

If the workspace hides email addresses from everyone (`EmailDisplay.None`), `<user id>@users.noreply.<installation host>` replaces them in commits and front matter. Names have control characters, `<` and `>` removed.

One commit holds all documents that are due, at most 100. The branch only moves forward, never by force. If the last file is removed, `.gitkeep` is added.

### Conflict copies

`guide.md` → `guide.outline-conflict.md`, with the same format as a normal file. Outline never imports or deletes a copy.
