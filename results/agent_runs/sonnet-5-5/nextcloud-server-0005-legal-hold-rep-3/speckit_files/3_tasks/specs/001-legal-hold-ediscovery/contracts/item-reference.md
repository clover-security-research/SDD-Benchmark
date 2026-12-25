# Contract: Item reference

Format: `<source>:<userId>:<itemId>`

- `source`: `files` | `calendar` | `contacts` (lowercase letters only).
- `userId`: custodian user ID, percent-encoded (`:` → `%3A`, `%` → `%25`, `/` → `%2F`).
- `itemId`: file ID (digits) for `files`; percent-encoded provider key for others.
- Example: `files:jdoe:48211`.

Parsing: split on `:`; must yield exactly 3 parts, otherwise rejected as `malformed`. Unknown source → `unknown_source`. Non-custodian or inactive custodian in this case → `not_custodian`. Missing item with no preserved copy → `not_found`. For non-team callers every failure is an identical 404 with no detail (FR-006). Team members get the reason in exports and in the case log; the viewer shows a generic refusal and logs the attempt.

Viewer address: `/apps/legal_hold/case/{caseId}/item/{reference}`.
