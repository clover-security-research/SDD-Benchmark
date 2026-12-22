# Contract: CLI commands

Covers FR-002, FR-003, FR-007, FR-008, FR-032, Story 6. `@Extension` subclasses of `hudson.cli.CLICommand` in
`jenkins.promotion.cli`, using args4j like existing commands (`GetJobCommand`, `CreateJobCommand`). Authentication is the
normal CLI authentication; permissions are identical to the HTTP contract ([http-api.md](./http-api.md)).
Passphrases are never accepted as arguments (R-24). Exit codes follow `CLICommand` conventions: `0` ok, `3` bad
argument, `6` permission denied, `1` other error; plus `4` = "promotion request created instead of applying".

| Command | Arguments / options | stdin | stdout | Permission |
|---------|---------------------|-------|--------|------------|
| `export-bundle ITEM` | ITEM = job or folder full name | first line = passphrase | bundle bytes | Item/ExtendedRead (secrets where Item/Configure); stderr lists omitted secrets |
| `import-bundle FOLDER` | FOLDER = destination full name (`/` = root, admin); `-apply` (apply after preview); `-preview-format text\|json` | first line = passphrase, then bundle bytes | preview (text or JSON); with `-apply`: per-item outcome, or request id (exit 4) | as HTTP import; protected ⇒ request |
| `bundle-inspect` | `-passphrase` (if set, read passphrase line first and verify integrity / show secret names, never values) ; `-format text\|json` | [passphrase line] + bundle bytes | manifest, item list, omitted secrets, integrity status | none beyond Overall/Read (operates only on supplied bytes) |
| `list-promotion-requests FOLDER` | `-state open\|approved\|…\|all` ; `-format text\|json` | — | `id state requester created items` | Item/Read on folder |
| `approve-promotion-request FOLDER ID` | `-fingerprint FP` (optional: fail if content differs) | — | outcome (`APPLIED`, `REOPENED`, `FAILED: reason`) | Item/Configure on protected folder, not requester |

Without `-apply`, `import-bundle` stages the bundle for the CLI user and prints the staged id and the preview URL
(`<folder>/promotion/staged/<id>/`), so the user can apply interactively.
