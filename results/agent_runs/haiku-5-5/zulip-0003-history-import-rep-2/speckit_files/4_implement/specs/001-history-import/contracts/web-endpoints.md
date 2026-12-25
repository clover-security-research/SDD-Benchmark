# Contract: Import history web endpoints

These are internal endpoints used by the Organization settings page, following
the convention for other settings pages. They are not part of the public API,
so they are not documented in `zerver/openapi/zulip.yaml` and need no API
changelog entry. Revisit if a public API is added (`docs/processes/api-design.md`).

All endpoints require an authenticated user and a realm with
`history_import_enabled`. A user who is neither an organization owner nor in
`can_import_history_group` gets a 403 on every endpoint (FR-006). Routes are
registered in `zproject/urls.py` under `/json/`, with views in
`zerver/views/history_import.py`.

## Endpoints

| Method | Path | Purpose | Requirements |
|--------|------|---------|--------------|
| GET | `/json/history_imports` | List this organization's imports with status, phase, and counts. | FR-001, FR-040 |
| POST | `/json/history_imports` | Create an import in `setup`: source, archive kind, archive link or upload reference, optional source credentials. Starts the preview job. | FR-002, FR-003, FR-004, FR-007 |
| GET | `/json/history_imports/{id}` | One import: status, phase and counts, preview summary when ready, completion summary when done, failure reason. | FR-008, FR-040, FR-041, FR-042 |
| PATCH | `/json/history_imports/{id}` | `excluded_source_channels` while `previewed` (FR-009). Before the run starts, update `archive_link` (FR-005) or `scheduled_start` (FR-014) in `setup`, `previewing`, `previewed`, `awaiting_approval`, or `approved`. A retry PATCH of `archive_link` on `failed` returns the import to `approved` without new approval, only when it had been approved before (tasks.md D8). Preview and approval are kept (FR-005). | FR-005, FR-009, FR-014 |
| POST | `/json/history_imports/{id}/submit` | Submit with the channel exclusions (FR-009). Non-owner submissions notify owners (FR-010). Owner submissions go straight to `approved` (FR-011). | FR-009, FR-010, FR-011 |
| POST | `/json/history_imports/{id}/approve` | Owner approves an `awaiting_approval` import. Records approver and time (FR-016). | FR-010, FR-013, FR-016 |
| POST | `/json/history_imports/{id}/decline` | Owner declines an `awaiting_approval` import (FR-015). | FR-015, FR-016 |
| POST | `/json/history_imports/{id}/cancel` | Owner cancels an `approved` import before it starts (FR-014). | FR-014 |

## Request and response shape (summary)

Responses are JSON objects with `result: "success"` and `msg: ""` on success,
following the existing convention. Errors use `result: "error"` with a `msg`.
Request parameters use `typed_endpoint` with validators, the same way other
settings endpoints do. Exact field names are fixed in the tasks phase, using
these names:

- `source`: one of `slack`, `mattermost`, `microsoft_teams`
- `archive_kind`: one of `upload`, `link`
- `archive_link`: HTTPS URL, required when `archive_kind` is `link`
- `excluded_source_channels`: list of source channel keys, set only on submit
- `scheduled_start`: ISO 8601 datetime, or `null` for "as soon as approved"

## Error cases

| Situation | Response |
|-----------|----------|
| User not allowed | 403, `msg` says the user cannot import history. |
| Import not in an allowed state for the action | 400, `msg` names the current status. |
| Archive link is not HTTPS | 400 (validation). |
| Upload larger than `MAX_FILE_UPLOAD_SIZE` | 400, `msg` states the limit and suggests an archive link (FR-047, spec edge case). |
| Concurrent run limit reached | Not an error. The import stays `approved` and runs when a slot is free (FR-050). |

## Tests

Each endpoint gets at least one test in `zerver/tests/test_history_import_views.py`
covering: the permission rules (FR-006), the allowed and disallowed states,
and the response shape. Shape is checked with the existing
`zerver.lib.test_classes` helpers.
