# Contract: Exports (room index and activity)

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Research**: [R7](../research.md), [R8](../research.md)

## Room index: columns

Used by both formats. Rows are in index order (depth-first by position).

| Column | Content |
|---|---|
| `Index` | Room-wide index number, for example `4.2.7`. Folders and documents both have one |
| `Path` | Room-relative path, for example `/4 Financials/2 Audits/7 Q3 report.pdf` |
| `Type` | `folder` or `document` |
| `Size` | Bytes for documents; empty for folders |
| `Uploaded` | Upload date, `YYYY-MM-DD` in the room owner's time zone |

Index page counts are not included in this release (spec Q1).

Scope:
- Deal-team roles (owner, admin, editor, viewer): every item in the room (US4 scenario 4).
- Visitors: only documents with a grant for their group, plus the folders needed to show their path. Numbers are the room-wide numbers, never renumbered (FR-027, US4 scenario 3).

## Room index: PDF

- Title line: room name, scope ("All documents" or the visitor's group name), generated date and time with time zone.
- One table with the five columns above, paginated. Header row repeats on each page.
- Built with the PDF writer chosen in R7. Format and dependency are not yet verified (R7 gate).
- File name: `<room-name>-index.pdf` (sanitised, no path separators).

## Room index: XLSX

- One worksheet named `Index`.
- Row 1 is the header. Values are typed: `Size` is a number, `Uploaded` is a date cell, `Index` and `Path` are text (so `4.2.7` is never read as a number or date).
- Written as OOXML with `ZipArchive`: `[Content_Types].xml`, `_rels/.rels`, `xl/workbook.xml`, `xl/_rels/workbook.xml.rels`, `xl/worksheets/sheet1.xml`, `xl/styles.xml`. No shared strings required; inline strings are used.
- File name: `<room-name>-index.xlsx`.

## Caching and regeneration

- Generated files are stored in the app data folder under a key built from the scope and a hash of the rows (R8). A change to contents, order or grants gives a new key, so the next download is regenerated (FR-028).
- Old files for a room are removed when a room is deleted (FR-005).

## Activity: CSV

- UTF-8 with a byte order mark so that spreadsheet tools open it correctly. Separator `,`, quoted where needed, `\n` line endings.
- Header row, then one row per event in the selected scope (US5 scenario 2):

| Column | Content |
|---|---|
| `Time` | ISO 8601 UTC, for example `2026-12-24T10:15:30Z` |
| `Group` | Bidder group name, with its id in `GroupId` |
| `GroupId` | Bidder group id |
| `Visitor` | Email address |
| `Event` | Event name, as in [webhook-events.md](webhook-events.md) |
| `DocumentIndex` | Index number, empty when not applicable |
| `Pages` | `pageFrom-pageTo` for views, empty otherwise |
| `DurationSeconds` | For views, empty otherwise |

- Scope filters: `groupId`, `participantId`, `from`, `to`. The CSV and the on-screen view use the same query.
- Values beginning with `=`, `+`, `-` or `@` are prefixed with a single quote to prevent spreadsheet formula injection. This applies to names, emails and paths.
- Streamed row by row so large rooms do not exhaust memory.

## Validation

- Round-trip test: the number of CSV rows equals the number of on-screen events for the same filter (SC-007).
- XLSX opened in a spreadsheet application without repair prompts (manual check, quickstart).
- Visitor index contains no document outside the visitor's grants (negative test, FR-010).
