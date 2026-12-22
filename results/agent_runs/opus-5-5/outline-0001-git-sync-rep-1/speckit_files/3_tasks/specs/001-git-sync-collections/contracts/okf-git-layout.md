# Contract: OKF files in the linked folder

**Feature**: `001-git-sync-collections` | Rationale: [../research.md](../research.md) R8, R11, R13

This is the format Outline reads from and writes to the linked folder. It is the OKF bundle produced by `OKFHelper` (`server/models/helpers/OKFHelper.ts`), with the directory rules below.

## File selection (inbound)

- Only paths under `GitLink.folder` at the branch head are considered.
- Only `*.md` files (case-insensitive) are documents. Images are read only when Markdown refers to them.
- Skipped with a warning: files over 1 MB, Git LFS pointer files (first line `version https://git-lfs.github.com/spec/v1`), invalid UTF-8 and invalid front matter.
- Silently ignored: other file types, submodule entries, symlinks, and `*.outline-conflict.md` files (conflict copies are never imported back).
- `log.md` at any level is ignored (reserved by OKF). Root `index.md` with `okf_version` front matter and no other content is treated as the bundle index and not imported as a document.

## Tree mapping

| Repository path (folder = `docs/`) | Collection tree |
|---|---|
| `docs/a.md` | top-level document *a* |
| `docs/a/index.md` | document *a* (content from `index.md`) |
| `docs/a.md` + `docs/a/` without `index.md` | document *a* from `a.md` (compatible with Outline OKF exports) |
| `docs/a/` with no `index.md` and no `a.md` | empty parent document titled `a` (`deserializeFilename`) |
| `docs/a/b.md` | *b* nested under *a* |

Sibling order follows path order (byte-wise). Outline does not write ordering back to Git.

## Front matter

```yaml
---
type: Document
title: Failover
description: How to fail over the primary database.
resource: https://acme.getoutline.com/doc/failover-AbC123xYz
status: stable
generated:
  by: human:priya@acme.com
  at: 2027-01-05T10:00:00.000Z
---
```

| Key | Inbound | Outbound |
|---|---|---|
| `title` | Sets the title. Falls back to a leading H1, then the file name | Always written |
| `resource` | Matches an existing document **only if** the origin equals the workspace URL origin and the document is in the linked collection (FR-019). Otherwise there is a warning and a new document | Written on the first commit and every later commit (FR-027) |
| `description`, `status`, `type`, `generated` | Ignored | Written as `OKFHelper.frontmatter` does today. `generated.by` uses the no-reply address when the editor hides their email (FR-026) |
| unknown keys | Ignored and preserved on outbound commits of the same file | Kept |

Parsing uses the YAML JSON schema (no custom tags or anchors that expand to large objects). Documents larger than 1 MB are rejected before parsing.

## Body

- Inbound: Markdown converted by `DocumentConverter` (the same converter as Markdown/OKF import).
- Outbound: `DocumentHelper.toMarkdown(document, { commonMark: true })`. Attachments are written as absolute Outline attachment redirect URLs.
- Relative image paths are resolved from the file's directory. Paths outside the repository root are ignored (edge case "path traversal"). In-repo images are uploaded as attachments read at the same commit.

## Outbound file naming

- Leaf document: `<parent dir>/<serializeFilename(title)>.md`. A document with children: `<parent dir>/<serializeFilename(title)>/index.md`.
- Collisions: ` (1)`, ` (2)` …. Reserved names (`index.md`, `log.md`) are never used for a leaf.
- An existing mapped path is kept until the document is renamed or moved in Outline.
- Conflict copy: `<dir>/<basename without .md>.outline-conflict.md` (FR-028). If it already exists, it is overwritten (it is Outline's own file).

## Commit metadata (outbound)

| Field | Value |
|---|---|
| Author | `<editor name> <editor Outline email>`, or `<editor name> <userId@users.noreply.<host>>` when the email is hidden (FR-026) |
| Committer | `Outline <noreply@<host>>` (on GitLab: the token's account, see research R4) |
| Message | `Update "<title>" from Outline` / `Create …` / `Move … to <path>` / `Archive …` / `Conflict copy of "<title>" from Outline`, plus an `Outline-Document: <document URL>` trailer |
