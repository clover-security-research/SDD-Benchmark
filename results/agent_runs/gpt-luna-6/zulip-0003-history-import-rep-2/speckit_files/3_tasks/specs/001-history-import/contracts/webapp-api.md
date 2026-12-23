# Internal Webapp Contract: History Imports

This is a browser-to-server JSON contract for the organization settings UI. It is not a public Zulip API commitment and should not be added to OpenAPI unless a separate product requirement defines external clients. Route names below are proposed and should follow the repository's `/json/` route conventions.

## Common behavior

- Every operation is scoped to the authenticated user's current organization and checks `HISTORY_IMPORTS_ENABLED` on the server.
- A member of the configured `can_manage_history_imports_group` may create and manage their own imports. Organization owners may view and manage every import, approve/decline non-owner submissions, update schedules/archive links, and cancel imports before they start.
- Members without the required access cannot list, retrieve, or infer import records. Cross-realm IDs return the same not-found behavior as unknown IDs.
- Provider tokens, archive URLs, signed query strings, file download URLs, and local staging paths are never returned in import status responses or push events.
- State-changing requests are validated against the current persisted state and are idempotent when safely repeatable. Illegal or stale transitions return a standard JSON error and do not enqueue work.
- Every scheduled/import worker event contains only an import identifier and work type/checkpoint reference; credentials are read from protected storage and never placed in RabbitMQ payloads.

## Operations

| Operation | Request | Success response | Authorization and state |
|-----------|---------|------------------|-------------------------|
| Create / prepare preview | `POST /json/history_imports` with source, uploaded archive reference or HTTPS archive URL, required provider credentials, and optional options | `{ "id": number, "status": "previewing" }`; a subsequent status response supplies the completed preview | Configured import manager or owner. Validate provider/source compatibility and archive limits. Credentials accepted only over authenticated HTTPS and not echoed. |
| Get import / preview | `GET /json/history_imports/{id}` | Status, phase/progress, preview counts/date range/channel merge candidates, exclusions, submitter/approver/schedule, and safe result summary | Own import manager or owner. |
| List imports | `GET /json/history_imports` | Authorized import summaries ordered newest first | Import managers see their own imports; owners see all imports. |
| Update excluded channels | `PATCH /json/history_imports/{id}` with `excluded_source_channel_ids` | Updated preview summary and import status | Creator with import permission or owner; only before submission. Unknown channel IDs rejected. |
| Submit / choose schedule | `POST /json/history_imports/{id}/submit` with optional `scheduled_start` | `{ "status": "awaiting_approval" | "approved" | "scheduled" }` | Creator with import permission or owner. Non-owner submissions await owner approval; owner submissions proceed without separate approval. Validate preview digest and permissions. |
| Approve / decline | `POST /json/history_imports/{id}/approve` or `/decline` | Updated lifecycle status and approver identity | Owner only; valid only while awaiting approval. Notify every owner of the request and its preview summary. |
| Refresh archive link | `POST /json/history_imports/{id}/refresh_archive` with replacement HTTPS URL and provider credential if needed | Updated status; preview/approval/schedule preserved only after archive checksum match | Creator or owner before processing. If checksum differs, reset preview and approval and require a fresh submission. |
| Change schedule | `POST /json/history_imports/{id}/schedule` with immediate or future time | Updated status and schedule | Owner for any not-started import; creator for their own import before start. |
| Cancel | `POST /json/history_imports/{id}/cancel` | `cancelled` status | Owner for any not-started import; creator may cancel their own import while awaiting approval. No completed-import rollback. |
| Explicit announcement | `POST /json/history_imports/{id}/announce` with user-authored announcement content | Success/error only | Owner or authorized import manager; no announcement is sent automatically. |

## Status response shape

```json
{
  "id": 42,
  "source": "slack",
  "status": "processing",
  "phase": "file_retrieval",
  "created_by": {"user_id": 17, "full_name": "Alex Example"},
  "approved_by": {"user_id": 8, "full_name": "Sam Example"},
  "scheduled_start": null,
  "preview": {
    "channels_to_create": 3,
    "channels_to_merge": 2,
    "matched_people": 40,
    "new_people": 5,
    "estimated_messages": 1000000,
    "estimated_files": 12000,
    "date_range": {"start": "2020-01-01T00:00:00Z", "end": "2025-12-31T23:59:59Z"},
    "channels": [{"source_channel_id": "C123", "source_name": "engineering", "action": "merge", "target_channel_name": "Engineering", "excluded": false}]
  },
  "progress": {"completed": 3000, "total": 12000},
  "result_summary": null
}
```

The response must not contain credentials, raw signed archive URLs, source access tokens, raw file URLs with secrets, server filesystem paths, or unredacted exception strings. Progress counts should be monotonic and may initially be estimates.

## Notifications and events

- Owner approval requests include the submitter, source, schedule, and safe preview summary; credentials and archive links are omitted.
- Completion/failure notices go to the import manager and all organization owners and include created/matched channels and accounts, imported messages/files, unavailable files, and safe partial results.
- Webapp state updates may use Zulip's event system, but every recipient is authorized for the import. No imported message events are emitted as ordinary message sends.

## Error cases

- Feature disabled: stable “history imports are unavailable” error; worker also refuses to start if disabled after enqueue.
- Invalid source/archive/credentials: field-level validation error; no import is queued.
- Invalid, private, or redirecting archive destination: reject before download, with a user-safe explanation.
- Stale checksum, mapping, schedule, or state: reject or return the current status; do not silently submit against changed data.
- Permission denied or cross-realm identifier: generic permission/not-found response without record details.
- Individual file download failure: not an operation error; leave source link and report per-file result in the final summary.
- Import processing failure: status becomes `failed`, persisted partial progress and available summary remain visible to authorized users, credentials are cleared when no retry is possible.
