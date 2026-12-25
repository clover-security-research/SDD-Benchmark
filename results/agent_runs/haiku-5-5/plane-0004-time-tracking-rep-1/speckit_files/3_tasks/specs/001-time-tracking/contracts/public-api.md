# Contract: Public API (desktop timer and integrations)

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **App contract**: [app-api.md](./app-api.md)

Mounted in `apps/api/plane/api/urls/time_entry.py` and registered in `plane/api/urls/__init__.py`, under the public API prefix used by the other endpoints there (`v1/workspaces/<slug>/...`). Authentication uses the existing API token mechanism. Requirement: FR-007. Behaviour is the same as the app API (the same services, validation and error codes, see app-api.md). The public API never returns rates, costs, values or margins (FR-037). Rate fields are not in these schemas at all.

## Rules that apply to every endpoint

- The caller is the token's user. Members and guests act only on their own entries. Project admins may act for another user through `user_id` (FR-004).
- Error body: `{"error_code": "...", "error": "..."}`. Codes match app-api.md.
- Durations are integer `duration_minutes` in responses; requests accept `duration` text or `duration_minutes` integer. Sending both is `ENTRY_LENGTH_INVALID`.
- Rate limiting follows the existing public API throttles (`plane/throttles`).

## Endpoints

### `GET v1/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/`

List entries on a work item, newest first. Visible to anyone who can open the work item.

**Response 200**

```json
{
  "count": 2,
  "results": [
    {
      "id": "uuid",
      "issue": "uuid",
      "user": "uuid",
      "entry_date": "2026-12-22",
      "duration_minutes": 90,
      "description": "Reviewed spec",
      "is_billable": true,
      "source": "timer",
      "week_status": "submitted",
      "created_at": "2026-12-22T17:30:00Z",
      "updated_at": "2026-12-22T17:30:00Z"
    }
  ]
}
```

### `POST v1/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/`

Create an entry. Source is `api`.

**Request**

```json
{"entry_date": "2026-12-22", "duration": "1h 30m", "description": "Reviewed spec", "is_billable": true}
```

**Response 201**: the entry. **Errors**: `TIME_TRACKING_DISABLED` (403), `ENTRY_LENGTH_INVALID` (400), `DESCRIPTION_TOO_LONG` (400), `WEEK_APPROVED` (409), `PERMISSION_DENIED` (403), `WORK_ITEM_NOT_FOUND` (404).

### `PATCH v1/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/{entry_id}/`

Update `entry_date`, `duration`, `description`, `is_billable`. **Errors**: `WEEK_APPROVED` (409), `PERMISSION_DENIED` (403), `ENTRY_LENGTH_INVALID` (400).

### `DELETE v1/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/{entry_id}/`

Soft delete. **Response 204**. **Errors**: `WEEK_APPROVED` (409), `PERMISSION_DENIED` (403).

### `POST v1/workspaces/{slug}/time-tracking/timer/start/`

Desktop timer: start a timer on a work item. Stops and saves any running timer first (FR-002).

**Request**: `{"issue_id": "uuid"}`

**Response 201**: the running timer, with `stopped_entry` when a previous timer was saved.

### `POST v1/workspaces/{slug}/time-tracking/timer/stop/`

Desktop timer: stop and save the running timer as an entry (source `timer`).

**Request**: `{"description": "optional", "is_billable": true}`

**Response 200**: the saved entry. **Errors**: `TIME_TRACKING_DISABLED` (403), `TIMER_STOP_FAILED` (409).

### `GET v1/workspaces/{slug}/time-tracking/timer/`

The running timer, or `{"running": null}`. Used by the desktop timer to resume after restart.

## Idempotency and concurrency

- `POST` create is not idempotent; the desktop timer must not retry a `start` after a timeout without reading `GET timer/` first. This is documented for client authors.
- Timer start and stop are serialized per user (R3), so two devices cannot leave two running timers.

## Compatibility

- Adds new endpoints only. No existing endpoint changes shape.
- Versioning follows the existing `v1` prefix; breaking changes would need a new version, per the repository's API versioning practice.
