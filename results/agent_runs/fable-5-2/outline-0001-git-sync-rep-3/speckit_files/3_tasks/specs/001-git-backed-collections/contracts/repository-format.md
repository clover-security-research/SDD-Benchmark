# Contract: Files in the linked folder

What Outline reads from and writes to the repository. The format is OKF as produced by `server/models/helpers/OKFHelper.ts`: Markdown with YAML front matter.

## Layout

```text
{folder}/
├── index.md                     reserved (OKF bundle index); not a document
├── getting-started.md           document "Getting started"
├── db/
│   ├── index.md                 document "db", parent of the two below
│   ├── failover.md
│   └── failover.outline-conflict.md   conflict copy; not a document
└── images/diagram.png           read only when a synced document refers to it
```

| Rule | |
|---|---|
| Documents | Files ending in `.md` under the folder, at most 1 MB each. |
| Nesting | A directory's documents are children of that directory's parent document. |
| Parent document | `{dir}/index.md`; otherwise `{dir}.md` beside the directory; otherwise an empty document titled after the directory. |
| Reserved | `index.md` directly in the linked folder, and `log.md` anywhere. |
| Ignored | Files ending in `.outline-conflict.md`, non-Markdown files, symbolic links, submodules. |
| Order | Siblings are applied in path order. |

## Front matter

```yaml
---
type: Document
title: Database failover
description: How to fail over the primary.
resource: https://acme.getoutline.com/doc/database-failover-Xk2Lq9PzRt
status: stable
generated:
  by: human:sam@example.com
  at: 2027-01-12T09:30:00.000Z
---
```

| Key | Reading from Git | Writing to Git |
|---|---|---|
| `title` | Document title. Falls back to the file name, or the directory name for `index.md`. | Always written. |
| `resource` | Identifies an existing document only when its origin is this workspace's address and the document is in the linked collection. In every other case it is treated as absent and a new document is created (FR-022). | Always written, so later renames in Git keep the document (FR-032). |
| `type`, `description`, `status`, `generated` | Ignored. | Written as `OKFHelper` does. |
| Other keys | Ignored. | Kept as found when Outline rewrites the file. |

Invalid YAML: the file is skipped with a warning and the rest of the push is applied.

If two files name the same document, the first in path order updates it; each of the others creates a new document and a warning.

## Changes Outline applies from Git

| In Git | In Outline |
|---|---|
| File added | Document created and published in the linked collection. |
| File content changed | Document updated in place; open editors receive it; a revision marked *via Git* is created. |
| File moved or renamed, `resource` kept | Same document, moved to the matching place in the tree. |
| File removed | Document archived. |
| File added again with the `resource` of an archived document in the collection | Document restored and updated. |

## Changes Outline writes to Git (two-way links)

| In Outline | In Git |
|---|---|
| Document published | File created with front matter. |
| Content or title edited | File rewritten; path unchanged. |
| Document moved in the tree, or gains its first child | File moved in one commit. |
| Document archived, deleted or unpublished | File removed. |
| Draft | Nothing. |

One commit per document change, at most one per document per 60 seconds.

```text
Author:    {editor name} <{editor email}>
Committer: Outline <noreply@{workspace host}>
Message:   Update {title}        (or Create / Move / Remove)
```

## Conflicts

When a file changed in Git since the last sync and the document also changed in Outline:

- the file in Git is left as it is;
- the Outline version is committed as `{name}.outline-conflict.md` in the same directory, without a `resource` key;
- the document takes the Git content, and its previous Outline content is kept as a revision;
- the document shows a conflict notice until the conflict file is gone from the branch.

## Images

| Reference | Handling |
|---|---|
| Relative path | Read from the same commit when the path stays inside the repository, the entry is a regular file of an image type, and it is within the attachment size limit. Otherwise left as written, with a warning; nothing is fetched. |
| Absolute URL | Copied into Outline through the existing URL-upload path and its protections. |
| Written back to Git | Images that came from the repository keep their relative path. Images added in Outline are referred to by their Outline attachment address. |
