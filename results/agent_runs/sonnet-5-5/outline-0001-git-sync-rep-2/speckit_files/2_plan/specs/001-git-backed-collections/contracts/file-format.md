# Contract: Git-side file format

## Document file

```markdown
---
type: Document
title: Restart the API
description: Optional one-line summary
resource: https://outline.example.com/doc/restart-the-api-aB3dE5fG
status: stable
generated:
  by: human:sam@example.com
  at: 2026-12-23T10:00:00.000Z
---

Markdown body…
```

- Written by `OKFHelper` with the existing keys. The `generated.by` value is the editor's email, or the placeholder address when `placeholderEmail` is set, so the real email is not written into files either.
- Read: unknown keys ignored. Missing `title` falls back to the first heading, then to the file name. Malformed YAML skips the file with a warning naming it.
- `resource` is honored only if it resolves to a document in the linked collection of the same workspace. Otherwise it is ignored and a warning is recorded. If two files carry the same `resource`, the first in path order wins.

## Paths

- Under the linked folder only. Folder structure mirrors the document tree. A document with children becomes `<slug>/index.md`, and children go inside that folder.
- Names are slugged from titles, with separators, `..`, reserved and control characters removed, capped length, and a numeric suffix for sibling duplicates. `index.md` and `log.md` are reserved.
- Only `.md` files and images are read. Other files, files over 1 MB, LFS pointers and submodules are skipped and counted.

## Conflict copy

`<name>.outline-conflict.md`, written next to the original, without `resource`. Never imported. The document shows a conflict notice until the conflict copy is gone from the folder, which is detected on the next reconcile.

## Commit metadata

- Author: editor name and email (or placeholder). Committer: `Outline`.
- Message: `Update <title>` with the trailer `Outline-Sync: <runId>`.
