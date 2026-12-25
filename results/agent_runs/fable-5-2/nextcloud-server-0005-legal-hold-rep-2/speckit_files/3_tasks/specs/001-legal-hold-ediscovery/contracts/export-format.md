# Contract: Item reference and export archive

These formats are read by people, spreadsheets and review platforms; they are stable.

## Item reference

```text
<source>:<userId>:<itemId>
```

- Split at the **first two** colons. Everything after the second colon is `itemId`, which may contain colons.
- `source`: ID of an installed account-scoped source (`files`, `calendar`, `contacts`), lower-case.
- `userId`: a Nextcloud user ID (letters, digits, space and `_ . @ - '`; never a colon).
- `itemId`: non-empty, at most 1,024 bytes; the source's own ID (files: numeric file ID).
- Leading/trailing whitespace of a pasted line is trimmed; empty lines are ignored.
- Anything else is **malformed**.

Examples: `files:jdoe:48211`, `calendar:jdoe:personal:5f2c1e9a-…@example.org`.

A reference identifies an item; it grants nothing. It is honoured in a case only while the named account is a custodian of that case.

## Archive layout

```text
<export>.zip
├── <custodian>/<path>          originals, current version
├── loadfile.csv
├── omitted.csv
└── caselog.csv
```

### Paths of originals

| Item | Path |
|---|---|
| File (live or from a preserved copy) | `<userId>/<path below the user's files>` |
| Calendar item | `<userId>/_calendar/<name the source gives>` |
| Contact | `<userId>/_contacts/<name the source gives>` |

A live file and a preserved copy of the same path are kept apart by the uniqueness rule below; the `state` column of the load file says which is which.

Making a path safe, applied to every segment:
- `.` and `..` segments, empty segments and leading `/` are removed;
- control characters, `\`, `:`, `*`, `?`, `"`, `<`, `>`, `|` are replaced by `_`;
- segments are cut to 255 bytes, keeping the extension.

Uniqueness: if a path is already used in the archive, ` (<n>)` is inserted before the extension, `n` counting from 2 in list order. The path written to `loadfile.csv` is the final one.

### `loadfile.csv`

UTF-8, comma-separated, every field quoted, `"` doubled, CRLF line ends, header row. One row per exported item, in list order.

| Column | Content |
|---|---|
| `item_reference` | as above |
| `custodian` | user ID |
| `source` | |
| `path` | path inside the archive |
| `original_name` | name at the source |
| `size` | bytes of the exported file |
| `sha256` | lower-case hex, of the exported file's bytes |
| `created` | ISO 8601 UTC, empty if the source reports none |
| `modified` | ISO 8601 UTC |
| `review_tags` | this case's tags, `;`-separated |
| `state` | `live` or `preserved` |

### `omitted.csv`

Same CSV rules. Columns: `item_reference` (as requested), `reason`.

| Reason | Meaning |
|---|---|
| `malformed` | not a valid reference |
| `not_in_case` | account is not (or no longer) a custodian of this case — also used for accounts that do not exist |
| `unavailable` | neither live nor preserved |
| `read_error` | content could not be read |

`rows(loadfile) + rows(omitted)` = number of references requested.

### `caselog.csv`

Same CSV rules. Columns: `time` (ISO 8601 UTC), `actor`, `action`, `subject_type`, `subject`, `details`. The whole case log up to the moment the export was built.

### Spreadsheet safety

In all three files, a value beginning with `=`, `+`, `-`, `@`, tab or carriage return is prefixed with a single quote `'` so it is shown as text.
