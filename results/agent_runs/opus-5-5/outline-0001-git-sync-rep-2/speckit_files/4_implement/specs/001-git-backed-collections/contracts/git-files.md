# Contract: Files and Commits in the Linked Folder

What Outline reads from and writes to the repository. Paths are relative to the link's `folder`.

## Files Outline reads (inbound, FR-024)

| Path pattern | Meaning |
|---|---|
| `**/*.md`, `**/*.markdown` | One document each. |
| `<dir>/index.md` | Parent document for `<dir>/`. |
| `<name>.md` next to `<name>/` | Also accepted as the parent of `<name>/` (layout written by Outline's OKF export). |
| `<dir>/` with neither | A generated parent document titled `<dir>`. |
| `index.md` at the folder root whose front matter has `okf_version` and no `title` | OKF bundle listing, ignored. |
| `**/*.outline-conflict.md` | Outline's conflict copies, ignored. |
| `**/*.{png,jpg,jpeg,gif,webp,svg,…}` | Read only when referenced by a document (types from `AttachmentValidation.imageContentTypes`). |
| Anything else, dotfiles, submodules, LFS pointers | Ignored. |

## Document file format (OKF)

```markdown
---
type: Document
title: Failover
resource: https://wiki.example.com/doc/failover-AbCdEf1234
status: stable
generated:
  by: human:Sam Lee
  at: 2026-12-12T10:00:00.000Z
---

Markdown body…
```

**Inbound**: Front matter is parsed with the YAML JSON schema. Only `title` (string, ≤ `DocumentValidation.maxTitleLength`) and `resource` (string) are used. All other keys, including `type`, `status`, `generated`, `author`, `collection` and permissions, are ignored (spec edge case). No front matter is fine; title falls back to the file name without extension. Body goes through `DocumentConverter` (same as Markdown import).

**`resource` matching (FR-025)**: Used only if the URL's origin is the workspace URL, its path is `/doc/<slug>`, and the resolved document's `collectionId` is the linked collection. Otherwise treated as absent and reported as `foreign_resource`.

**Outbound (FR-033, FR-034)**: Written with `OKFHelper.frontmatter`. `generated.by` is `human:<editor name>`, or `human:<editor email>` only when the link has `includeEditorEmails` on. `resource` is always included, so new documents carry it from their first commit. Body from `DocumentHelper.toMarkdown`. Images stay as absolute Outline attachment URLs.

## Images (FR-030, FR-031)

| Reference in Markdown | Handling |
|---|---|
| `images/diagram.png`, `./x.png`, `../shared/x.png` | Normalized against the file's directory. Imported from the same commit if inside the linked folder and a supported image type, within the attachment size limit. Otherwise unchanged. |
| `../../.env`, `/etc/passwd`, anything resolving outside the folder | Unchanged, reported as `image_outside_folder`. |
| `https://host/img.png` | Copied as an attachment if it is an absolute `http(s)` URL with a hostname, passes address filtering, is an image, and is within the size limit. Otherwise unchanged. |
| This workspace's attachment URLs (signed or redirect) | Stored as the stable attachment redirect, not downloaded. |
| `data:` URLs, relative paths that do not exist at the commit | Unchanged. |

## Outbound paths

| Situation | Path |
|---|---|
| Document already mapped | Mapped path (title changes do not rename). |
| New top-level document | `<serializeFilename(title)>.md` |
| New child of a parent stored as `<dir>/index.md` | `<dir>/<serializeFilename(title)>.md` |
| New child of a parent stored as `<name>.md` | `<name>/<serializeFilename(title)>.md` |
| Name taken or reserved (`index.md`, `log.md`) | ` (1)`, ` (2)`, … suffix |
| Moved in Outline | Same base name under the new parent's directory |

## Commits Outline makes

| Field | Value |
|---|---|
| Author name | Editor's display name |
| Author email | `<userId>@users.noreply.<workspace host>`; editor's email only with `includeEditorEmails` |
| Committer | `Outline <noreply@<workspace host>>` |
| Message | `Update runbooks/db/failover.md from Outline` (or `Add …`, `Move … to …`, `Add conflict copy of …`) followed by a blank line and `Outline-Document: <document URL>` |
| Files | One document per commit. A move is a single commit that deletes the old path and adds the new one. |

## Conflict copy (FR-035)

If the file's blob SHA at the branch head differs from the last synced blob SHA, Outline commits its version to `<dir>/<name>.outline-conflict.md` (overwriting a previous conflict copy for the same file) and leaves `<name>.md` untouched. The document shows a conflict notice to people who can edit it until a newer Git version is applied or a manager dismisses it.
