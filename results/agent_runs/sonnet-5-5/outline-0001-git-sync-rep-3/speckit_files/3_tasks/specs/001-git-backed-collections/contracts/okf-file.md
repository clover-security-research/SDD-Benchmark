# Contract: OKF file layout in the repository

```text
<folder>/
├── index.md                 # parent document of <folder> (optional)
├── runbooks/
│   ├── index.md             # parent document "Runbooks"
│   ├── restore.md           # child document
│   └── restore.outline-conflict.md   # conflict copy, never imported
└── images/diagram.png       # relative image, read at the same commit
```

Front matter (written by `OKFHelper.frontmatter`, read by the new parser):

```yaml
---
type: Document
title: Restore a database
resource: https://<outline-host>/doc/restore-a-database-AbC123
status: stable
---
```

Rules: `title` sets the title (falls back to the first heading, then file name); `resource` is honoured only when it identifies a document in the linked collection of the same workspace; non-Markdown non-image files are ignored; files above 1 MB or with malformed front matter are skipped and reported; paths are normalized and must remain under the linked folder (images: under the repository).
