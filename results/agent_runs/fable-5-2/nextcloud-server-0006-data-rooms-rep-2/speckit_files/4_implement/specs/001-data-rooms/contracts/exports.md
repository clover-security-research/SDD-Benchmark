# Contract: Exported files

## Room index (PDF, XLSX)

Requested from the room header; reflects the room at the moment of the request.

| Column | Deal team | Visitor |
|---|---|---|
| Index number | every document | granted documents only, same numbers |
| Path | relative to the room folder | relative to the room folder |
| Size | yes | yes |
| Upload date | yes | yes |

- The visitor's file is built from the same listing the visitor sees in the room, so it holds no name, path or count of anything else, and no uploader or account names (FR-054, FR-055).
- **XLSX**: one sheet, header row, every cell written as text, including index numbers and names that start with `=`, `+`, `-` or `@` (FR-056).
- **PDF**: header with room name and date with time zone, one line per document, pages consist of images; a visitor's file carries their watermark.
- File name: `<room name> - index.<ext>`, with characters unsafe for file names removed.

## Activity export (CSV, deal team only)

UTF-8 with byte order mark, comma separated, header row.

| Column | Content |
|---|---|
| `time` | ISO 8601 with offset |
| `event` | `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, `room.closed` |
| `bidder_group` | Name at the time of the event |
| `visitor` | Email address |
| `index_number` | Of the document, at the time of the event |
| `document` | Path relative to the room folder |
| `page` | For page views |
| `seconds` | Time spent, for page views |
| `nda_version` | For NDA acceptances |

A value that begins with `=`, `+`, `-`, `@`, a tab or a carriage return is written with a leading apostrophe; all values are quoted (FR-056).

## Watermarked download (PDF)

- For PDF and Office documents. One page per page of the document, each an image carrying the watermark of the person downloading (visitor: email, bidder group, date and time with time zone; deal team: account and email), following the room's template.
- File name: the document's name with the extension `.pdf`.
- If any page cannot be rendered or watermarked, no file is delivered.
