# Contract: Git-side file layout (OKF)

This is the format Outline reads from and writes to the linked folder. It
matches the existing OKF export (`server/models/helpers/OKFHelper.ts`,
`ExportDocumentTreeTask`). That way a folder produced by *Export → OKF* can be
committed and linked directly.

## Paths

Paths are relative to the linked `folder` (for example `docs/runbooks/`).

| Collection tree | File |
|---|---|
| Top-level leaf document "Failover" | `failover.md` |
| Document "db" with children | `db/index.md` |
| Child "Failover" of "db" | `db/failover.md` |
| Folder `ops/` with no `index.md` (inbound) | Placeholder document titled "ops" |

- File names come from the slugified title, using the same rules as the OKF
  export. Collisions get a `-<urlId>` suffix.
- `index.md` and `log.md` are reserved (`OKFHelper.reservedFileNames`). A
  document titled "index" is written as `index-<urlId>.md`.
- When a leaf gains its first published child, Outline moves `name.md` to
  `name/index.md` in one commit.
- Root `index.md` directly in the linked folder: inbound, it becomes the
  collection overview only if it has no `resource` that matches a document.
  Otherwise it is treated as a normal document. Outbound, Outline never writes
  a root `index.md` in v1.

## File content

```markdown
---
type: Document
title: Failover
description: How to fail over the primary database
resource: https://acme.getoutline.com/doc/failover-AbC123xYz
status: stable
generated:
  by: human:sam@example.com
  at: 2026-12-12T10:00:00.000Z
---

# Steps
…
```

| Key | Inbound | Outbound |
|---|---|---|
| `title` | Document title. Falls back to the file name without extension, or the folder name for `index.md`. | `document.displayTitle` |
| `resource` | Matched only when its origin is the workspace URL **and** its `urlId` identifies a document **in the linked collection** (FR-018, FR-019). Otherwise a warning is recorded and the file is matched by path or created. | Always written (FR-028) |
| `description`, `type`, `status`, `generated` | Ignored | Written, as in the OKF export |
| Unknown keys | Ignored, and not preserved on the next outbound write | — |

The body is CommonMark plus Outline's Markdown extensions, produced by
`DocumentHelper.toMarkdown(document, { commonMark: true })`, and parsed with
the existing Markdown parser.

## Images

- **Inbound relative** (`![](../img/a.png)`): resolved against the file's
  directory and read from the repository at the synced commit. The path must
  stay inside the repository root. It is stored as an Outline attachment.
- **Inbound absolute** (`https://…`): downloaded through the filtered fetch,
  with the existing attachment size limits. URLs that are already this
  instance's attachment URLs stay as they are.
- **Outbound**: image references are written as absolute Outline attachment
  URLs. Binary files are not committed in v1.

## Ignored or skipped (each recorded as a run warning)

Non-Markdown files that are not referenced images; files over 5 MB; Git LFS
pointer files; symbolic links (mode `120000`); submodules (mode `160000`);
paths containing `..`, absolute paths, or paths outside `folder`.

## Conflict copies

When the target file changed on the branch since the last sync, Outline writes
`<dir>/<name>.outline-conflict.md` (for example
`db/failover.outline-conflict.md`, or `db/index.outline-conflict.md`). It
contains Outline's full version. Inbound runs **ignore** `*.outline-conflict.md`
files, so they never become documents. The conflict clears when a later sync
reconciles the original file. Deleting the conflict file is the user's job in
Git.

## Commit metadata (outbound)

| Field | Value |
|---|---|
| Author | Outline editor's display name and account email (FR-029) |
| Committer | `Outline <GIT_SYNC_COMMITTER_EMAIL>` (on GitLab, the token's account; see research R3) |
| Message | `Update "<title>" from Outline` / `Move "<title>" from Outline` / `Archive "<title>" from Outline` / `Add conflict copy of "<title>" from Outline` |
