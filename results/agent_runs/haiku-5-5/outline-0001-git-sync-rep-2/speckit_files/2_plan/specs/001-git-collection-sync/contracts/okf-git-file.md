# Contract: Repository File Format for Git-Backed Collections

This contract defines the files that the sync reads from and writes to a linked repository folder. It is the interface between Outline and people or tools that edit the repository directly. It builds on the Open Knowledge Format (OKF) already written by `server/models/helpers/OKFHelper.ts`.

## 1. Files in scope

| File | Read by inbound sync | Written by outbound sync |
|---|---|---|
| `*.md` under the folder | Yes, as documents (FR-031) | Yes |
| `index.md` under the folder | Yes, as the parent of the documents in its directory (FR-026) | Yes, for documents that have children |
| `log.md` (reserved by OKF) | No; listed as skipped | No; a document titled `log` is written as `log-document.md` |
| `*.outline-conflict.md` | No; listed as skipped with reason `conflict copy` | Yes, for conflicts (FR-041) |
| Images (`png`, `jpg`, `jpeg`, `gif`, `webp`, `svg`) | Relative references are read at the same commit; absolute URLs are copied into attachments (FR-030) | Not committed in v1 (see research §17) |
| Anything else, Git LFS pointers (`version https://git-lfs.github.com/spec/v1`), submodules | No; listed as skipped (FR-031) | No |

## 2. Layout

```text
<folder>/
├── index.md                    # parent of documents directly in <folder>/ (optional)
├── getting-started.md          # leaf document
└── runbooks/
    ├── index.md                # the document "Runbooks"; parent of the files below
    ├── db/
    │   ├── index.md            # the document "Database", parent of db/*.md
    │   └── failover.md         # leaf document
    └── deploy.md
```

- A document with children is written as `<dir>/<slug>/index.md`. A leaf is written as `<dir>/<slug>.md`.
- The file name is the document's slug. Reserved names are renamed with the `-document` suffix.
- When `index.md` is missing for a directory, its documents attach to the nearest existing ancestor document, or to the collection root.
- Directory and file names are case-sensitive in Git. Matching for identity is by URN, then by path, both exact.

## 3. Front matter

Every file written by Outline starts with YAML front matter between `---` lines, followed by a blank line and the Markdown body.

```yaml
---
type: Document
title: Failover procedure
resource: urn:outline:document:7c1e2a52-0a7a-4d0a-9d7f-2f5a1b6c9e10
description: How to fail over the primary database.   # optional, single line
status: stable                                        # draft | stable | deprecated
---
```

| Key | Required | Written by Outline | Read by inbound sync |
|---|---|---|---|
| `type` | Yes | `Document` (OKF concept type) | Ignored if absent or different |
| `title` | No (Outline writes it) | Document title | Sets the document title (FR-025) |
| `resource` | Yes for Outline identity | `urn:outline:document:<uuid>` (FR-029, FR-039) | Identity: the UUID selects an existing document of this collection (FR-027) |
| `description` | No | Summary, single line | Stored as the document summary when present |
| `status` | No | Mapped from the document: archived → `deprecated`, unpublished → `draft`, otherwise `stable` | Ignored |

Rules for readers (inbound):
1. `title` from front matter. If missing or blank, the first Markdown heading (`# ...`) is used. If there is no heading, the file name without extension is used (FR-025). Each fallback adds a warning to the run (Edge Cases: invalid or missing front matter).
2. Invalid YAML: the file is applied with the body only and a warning is recorded.
3. A `resource` value that is not a UUID URN is ignored for identity and recorded as a warning. Other OKF `resource` values (for example URLs written by the OKF export) are not identity; the file is matched by path or treated as new.
4. Unknown front matter keys are ignored and are not written back.

## 4. Identity rules

Applied in this order for each inbound file:

1. `resource` URN matches an active `GitSyncedDocument` of this link: update that document and move it to the file's location (FR-027, Story 5.1).
2. `resource` URN matches a document in this collection without a `GitSyncedDocument` row: adopt the document and update it.
3. No valid URN, and a `GitSyncedDocument` or document exists at the same path: update it and let the next outbound commit add its URN (Story 5.3, FR-028).
4. Otherwise: create a new document (FR-028).

If two files claim the same document, the second file is treated as new and a warning is recorded (Edge Cases).

## 5. Outbound commit rules

- One commit per document per debounce window (60 s), containing that document's file only, except that a move also removes the old path in the same commit (FR-037, Story 3.3).
- Author: the Outline editor's name and email. Committer: `Outline` (FR-038). On GitLab the committer is the token user, see plan.md Complexity Tracking.
- Archive or delete removes the file in one commit (Story 3.4).
- The commit message is `Update <title>` for edits, `Add <title>` for new files, `Move <title>` for moves, `Remove <title>` for removals, and `Outline: <title>` for conflict copies.
- If the file's remote blob SHA differs from the stored `lastBlobSha`, no change is made to the original file. The Outline version is committed as `<name>.outline-conflict.md` beside it and a conflict notice is opened on the document (FR-041, SC-008).

## 6. Limits

- Each file is read only up to the per-file limit; larger files are skipped with a warning.
- The tree listing has an entry-count limit and an aggregate byte limit; exceeding either stops the run with a recorded error and no partial application beyond files already checkpointed.
- A run that exceeds the limits is not retried in a loop; the error is shown in the sync panel.

## 7. Examples

Inbound file adopted by URN:

```markdown
---
type: Document
title: Failover procedure (revised)
resource: urn:outline:document:7c1e2a52-0a7a-4d0a-9d7f-2f5a1b6c9e10
---

Updated steps for the failover.
```

Inbound file without identity, at a new path:

```markdown
---
title: Onboarding checklist
---

- [ ] Request laptop
```

Conflict copy (ignored by inbound sync, committed by outbound sync):

```text
runbooks/db/failover.outline-conflict.md
```
