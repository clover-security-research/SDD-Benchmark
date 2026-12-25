# Contract: Item reference

Form: `<provider>:<uid>:<itemId>` (FR-020), for example `files:jdoe:48211`.

- `provider` matches `[a-z][a-z0-9_-]*` and contains no `:`.
- `uid` and `itemId` are percent-encoded for `%` and `:` only (`:`→`%3A`, `%`→`%25`), so splitting on `:` gives exactly three parts.
- Parsing is strict: exactly three segments, decode once, reject anything else as malformed.
- Stable: files use the file ID, calendars use `<calendarId>~<objectUri>` (encoded), and contacts use `<addressbookId>~<cardUri>`.
- Round-trip property is tested with separators and `%` in uids and item IDs.
- Resolution is independent of result sets. Authorisation order is described in research R6.
