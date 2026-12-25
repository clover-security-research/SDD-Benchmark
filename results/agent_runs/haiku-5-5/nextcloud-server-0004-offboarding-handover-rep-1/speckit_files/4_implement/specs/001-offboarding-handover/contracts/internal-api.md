# Contract: Internal Plan, Personal Folder and Connector API

**Scope**: The endpoints used by the Nextcloud web interface (Settings and Files), and the command-line tools. These are not part of the HR contract (see [hr-connector-api.md](hr-connector-api.md)).

**Base**: `/ocs/v2.php/apps/offboarding/api/v1` (OCS; the frontend sends `OCS-APIRequest: true` and the request token).

**Authorization**: every endpoint checks permissions on the server, before the operation, through the plan policy service (FR-008, research R-16). The frontend never decides access on its own.

---

## Plans

### GET `/plans`
Plans visible to the current user (FR-009): plans where the user is the leaver, successor or creator, or a team lead of the leaver, an offboarding admin, or an instance admin.

Response fields per plan: `id`, `leaver` (uid, display name), `successor` (uid, display name), `last_working_day`, `cutoff_at`, `cutoff_timezone`, `status`, `current_step`, `failed_step`, `source` (`manual` or the connector's `hr_product` label), `personal_folders` (`count`, `total_size`). The `note` text and folder names never appear (FR-010).

### POST `/plans`
Starts a plan, or updates the open plan for the leaver (FR-004). Body:

```json
{
  "leaver": "ben",
  "successor": "ana",
  "last_working_day": "2027-02-15",
  "message": "Optional text for the leaver"
}
```

- `cutoff_at` defaults to the configured *Default cutoff time* on the last working day (FR-002).
- Allowed for instance admins, offboarding admins, delegated user admins (non-admin leavers) and team leads of the leaver, when the *Team leads can start offboarding* toggle is on (FR-008).
- Successor must be enabled and not the leaver (FR-007).

| Status | When |
|--------|------|
| `201` | Plan created. |
| `200` | Open plan for the leaver updated (FR-004). |
| `403` | Caller is not allowed (spec User Story 1, AS 3). No plan is created. |
| `409` | Successor invalid (disabled, missing, or the leaver). |

Side effects: leaver notified with the optional message (FR-066); successor notified (FR-067); if the last working day is today or earlier, `cutoff_at` is set to now (FR-005).

### PATCH `/plans/{id}`
Changes `successor`, `last_working_day` or `cutoff_at` until cutoff starts (FR-006). Same permission rules as POST. Notifies the new successor and the replaced successor (FR-067).

| Status | When |
|--------|------|
| `200` | Updated. |
| `403` | Caller is not allowed. |
| `409` | Status is `executing`, `completed`, `cancelled` or `failed` (refused, FR-006). |

### POST `/plans/{id}/cancel`
Cancels a plan until cutoff starts (FR-006). Discards personal marks and notes (spec Edge Cases).

| Status | When |
|--------|------|
| `200` | Cancelled; preview removed on the next mount refresh. |
| `403` | Caller is not allowed. |
| `409` | Cutoff has started. Refused in every channel (spec Edge Cases). |

### POST `/plans/{id}/retry`
Retries a `failed` plan from the failed step (FR-027). Only instance admins and offboarding admins (FR-014).

| Status | When |
|--------|------|
| `202` | Retry accepted; the run continues on the next job tick, or immediately from the command line. |
| `403` | Caller is not an instance admin or offboarding admin. |
| `409` | Plan is not `failed`. |

---

### GET `/successor-candidates`
Enabled accounts for the successor picker (User Story 1, AS 4). Query: `leaver` (optional, excluded server-side) and `search` (optional, matches user ID or display name). Returns at most 50 entries, the caller first when it matches, with `isCurrentUser` set on that entry. Disabled accounts and the leaver are never returned.

```json
[{ "uid": "ana", "displayName": "Ana", "isCurrentUser": false }]
```

## Personal folders (leaver only)

### GET `/plans/{id}/personal`
Leaver: marked folders with paths. Other viewers: `count` and `total_size` only (FR-010).

### PUT `/plans/{id}/personal/{fileId}`
Marks a folder as Personal (FR-022). Only the leaver (FR-011). Warns if the folder is shared; the response includes `shared: true` so the UI can show the warning (spec Edge Cases).

### DELETE `/plans/{id}/personal/{fileId}`
Unmarks a folder before cutoff (FR-022).

### GET `/plans/{id}/personal/archive`
Downloads all personal folders as one ZIP with their current content (FR-024). Only the leaver. Refused after cutoff starts.

---

## Handover notes

### PUT `/plans/{id}/notes/{fileId}`
Body `{"text": "..."}`, max 2,000 characters (Assumptions). Only the leaver (FR-011). Refused for a Personal folder (FR-025). `409` after cutoff starts.

### GET `/plans/{id}/notes`
Readable by the leaver and the successor only (FR-010). Other viewers receive `403`.

### DELETE `/plans/{id}/notes/{fileId}`
Only the leaver, before cutoff starts.

---

## Connectors (offboarding admins and instance admins only, FR-013)

| Method and path | Purpose |
|-----------------|---------|
| `GET /connectors` | List with state, event address, and delivery-log link (FR-061). |
| `POST /connectors` | Create (FR-049). Response contains `secret` once; it is never returned again. |
| `POST /connectors/{id}/pause` | Pause (FR-052). |
| `POST /connectors/{id}/resume` | Resume. |
| `DELETE /connectors/{id}` | Delete; plans are kept (FR-054). |
| `POST /connectors/{id}/rotate-secret` | New secret, shown once; state unchanged (FR-053). |
| `POST /connectors/{id}/test-event` | *Send test event* (FR-061). |
| `GET /connectors/{id}/events` | Delivery log: last 500 events with payload, status and last callback result (FR-061). |

Every connector change writes to the admin audit log with the actor (FR-062).

---

## Settings (FR-059, FR-060)

Read and written by instance admins and by offboarding admins through the delegated section.

| Key | Default | Notes |
|-----|---------|-------|
| `team_leads_can_start` | `true` | When false, team leads cannot start or edit plans; they still see plans for their people (FR-009, Assumptions). |
| `default_cutoff_time` | `18:00` | Instance time zone. |
| `ooo_message_template` | `<name> has left <organisation>. Please contact <successor>.` | Placeholders `<name>`, `<organisation>`, `<successor>`. |
