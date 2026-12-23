# Browser API Contract: History Imports

This contract describes the authenticated JSON interface used by the organization settings UI. Proposed paths are realm-scoped and session-authenticated. Every endpoint checks feature availability and current authorization on the server; a hidden settings link is not an authorization boundary. These endpoints are not promised as public API methods by this feature. If public API support is added later, document it in `zerver/openapi/zulip.yaml` as a separately reviewed contract.

## Authorization

- Owners and members of the configured history-import permission group can list imports, create imports, view previews/status, update exclusions/schedules, and replace archive links before execution.
- Owners always retain access, regardless of the configured group.
- Only owners can approve or decline imports and cancel an approved import before it starts.
- The creator can cancel their own import while it is unapproved. An authorized manager can change a schedule before execution.
- A member who loses group membership loses access to future reads and mutations immediately. Detail and action endpoints must return the same not-found response for an import outside the member's realm or permission, so identifiers cannot be used to enumerate other organizations' imports.
- Realm owners receive approval and final outcome messages through the Notification Bot. Links require an authenticated owner session and recheck current state and authorization.

## Resource representation

List and detail responses expose safe fields only:

```json
{
  "id": 123,
  "source": "slack",
  "status": "ready",
  "created_by": {"user_id": 42, "full_name": "Import Manager"},
  "created_at": 1800000000,
  "scheduled_at": null,
  "approval": {"required": true, "decision": null, "approver_id": null, "decided_at": null},
  "preview": {
    "channel_merge_count": 3,
    "channel_create_count": 2,
    "people_match_count": 18,
    "people_create_count": 7,
    "unresolved_people_count": 0,
    "message_count": 12000,
    "file_count": 86,
    "date_range_start": 1700000000,
    "date_range_end": 1790000000,
    "channels": [],
    "people": []
  },
  "progress": {"phase": null, "completed": 0, "total": null},
  "outcome": null,
  "failure": null,
  "version": 4
}
```

`channels` identify source channels, merge/create action, destination name, counts, and exclusion state. `people` identify source account and match/create outcome, mapped role, and active state. Responses never include source credentials, signed archive URLs, raw source file URLs, temporary storage paths, or raw remote error bodies. Timestamps are Unix seconds, consistent with Zulip JSON APIs.

## Operations

### List imports

`GET /json/history_imports`

Returns `{"imports": [<resource>, ...]}` for the current realm. Only current owners and configured managers can call it. Terminal imports remain available as history.

### Create and prepare

`POST /json/history_imports`

Request fields:

- `source`: `slack`, `mattermost`, or `microsoft_teams`.
- Exactly one archive input: `upload_id` referencing an already completed upload within the existing upload limit, or `archive_url` using HTTPS.
- `source_credentials`: source-specific secret data if required. The server validates shape by source and encrypts it before persistence.

Returns `{"id": <id>, "status": "preparing", "version": <version>}`. Preparation runs asynchronously. The resource becomes `ready` only after the archive can be read, the preview is complete, and all source identities have usable emails. An invalid/unresolved import returns actionable errors without submitting it.

### Get current details and progress

`GET /json/history_imports/{id}`

Returns the resource representation. Clients poll while status is `preparing`, `awaiting_approval`, `approved`, `scheduled`, or `running`; `progress.phase` is one of `archive_transfer`, `conversion`, `file_retrieval`, or `writing_history` when applicable.

### Update reviewed selection, schedule, or archive link

`PATCH /json/history_imports/{id}`

Requires `version` and may include one or more of:

- `excluded_source_channel_ids`: subset of the preview's source channel IDs.
- `scheduled_at`: future Unix timestamp in seconds or `null` for immediate start after approval.
- `archive_url`: replacement HTTPS link, allowed before `running`.

The update is atomic and returns the new resource/version. A replacement URL whose fetched content fingerprint matches the reviewed archive preserves preview, exclusions, approval, and schedule. If the content differs, the response marks the preview invalid and the import returns to `preparing`/`ready` without approval; the manager must review and submit the new preview. A request using a stale version returns a conflict and current version.

### Submit reviewed import

`POST /json/history_imports/{id}/submit`

Requires `version`, a valid ready preview, zero unresolved people, and finalized channel exclusions. An owner-submitted import is approved directly. A non-owner submission enters `awaiting_approval`, sends each owner an approval DM, and queues no history writes until approved. The response returns the new status/version.

### Approve or decline

`POST /json/history_imports/{id}/approve` and `POST /json/history_imports/{id}/decline`

Owner-only. Requires the current `version`; decision actor/time are persisted. Approval queues an immediate import or leaves it `scheduled` until the chosen time. Decline is terminal. Repeated decisions against a terminal or changed state return a conflict.

### Cancel

`POST /json/history_imports/{id}/cancel`

The creator may cancel an import that has not been approved; an owner may cancel an approved or scheduled import before it starts. Running and terminal imports cannot be represented as cancelled. Returns the new status/version.

## State and error contract

The lifecycle is described in [data-model.md](../data-model.md). Only valid state transitions are accepted. Long-running work is asynchronous; a successful create/submit/approve response confirms that the transition was persisted, not that the import completed.

Expected error classes:

| Condition | Response behavior |
|---|---|
| Feature disabled | Feature-unavailable error; do not disclose existing import state. |
| User is not an owner or current manager | Forbidden for the collection; not-found for a specific inaccessible import. |
| Unsupported source, non-HTTPS URL, invalid upload, invalid exclusion, or unresolved identity | Validation error with a safe actionable message. |
| Stale `version`, invalid transition, changed archive fingerprint, or cancellation after start | Conflict with current safe status/version where authorized. |
| Upload exceeds existing upload limit | Existing upload-size error. |
| Archive/file fetch unavailable | Archive failures mark the import failed; individual attachment failures are counted and the import continues. |

## Operational and side-effect guarantees

- HTTPS archive/file fetches are bounded, redirect- and DNS-revalidated, and reject private/internal destinations unless an operator has explicitly allowlisted that destination for customer-hosted storage. A linked archive can exceed the upload limit, but is streamed into private temporary storage.
- Import credentials and URL secrets are encrypted at rest when persisted, never placed in queue payloads or responses, and erased after terminal processing.
- Re-delivered worker events and resumed batches do not duplicate already-applied source objects.
- Imported messages are inserted without notifications, mention creation, unread state, or edit-history entries. Normal Zulip messages may continue while the import is running.
- Excluded channel data produces no messages, attachments, or membership changes.
- The outcome is visible to the manager and owners and is sent by Notification Bot. No completion announcement is sent to the full organization.
- Each significant lifecycle transition creates a realm audit entry containing actor, import identity, and counts available at the time; secrets and message contents are excluded.
