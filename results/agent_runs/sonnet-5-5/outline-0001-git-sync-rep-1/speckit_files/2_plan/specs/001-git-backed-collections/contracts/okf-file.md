# Contract: Repository file format

- Files: `*.md` under the linked folder. Folder nesting maps to document nesting; `index.md` in a folder is the parent document. Other file types except images are ignored; LFS pointers and submodules ignored.
- Front matter (YAML, safe schema): `title` (string), `resource` (document URL; honoured only when it resolves to a document in the linked collection), plus OKF fields written by `OKFHelper` (`type`, `description`, `status`, `generated`).
- Outbound writes: front matter + Markdown body only; no permissions, comments or secrets. New documents get `resource` on first commit.
- Paths: no `..`, absolute paths, backslashes or NULs; relative images resolve inside the repository at the same commit and must have image extensions; absolute image URLs go through the standard attachment download path.
- Conflicts: `<name>.outline-conflict.md` beside the original, never overwriting.
- Malformed front matter or non-UTF-8 content: file skipped, per-file error recorded, run continues.
- Duplicate `resource` claims: first path in sorted order wins, others reported.
