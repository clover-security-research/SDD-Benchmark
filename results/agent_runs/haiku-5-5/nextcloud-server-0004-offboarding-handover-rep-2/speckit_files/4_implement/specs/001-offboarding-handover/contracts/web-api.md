# Contract: Web API (OCS) for the offboarding UI

**Feature**: `001-offboarding-handover` | **Covers**: US1 to US8 | **Plan**: [../plan.md](../plan.md)

These OCS routes serve the Vue frontend (Personal settings "My offboarding", the Offboarding admin section, the leaver's and successor's views). They follow the repository's OCS controller convention (OCS v2, `OCSController`, `#[ApiRoute]`). Each route runs its permission check before any read of protected data or any write (AGENTS.md).

Base: `/ocs/v2.php/apps/offboarding/api/v1`

## Plans

| Method | Path | Who | Purpose |
|---|---|---|---|
| `POST` | `/plans` | Instance admin, offboarding admin, delegated user admin (non-admin leavers), team lead if the setting "Team leads can start offboarding" is on and they administer a group containing the leaver (FR-008) | Start a plan, or update the open plan for the leaver (FR-003) |
| `PUT` | `/plans/{id}` | Same as start, for the plan's leaver | Edit successor, last working day, cutoff time, message. Refused after cutoff starts (FR-006) |
| `DELETE` | `/plans/{id}` | Same as start | Cancel before cutoff starts (FR-006) |
| `GET` | `/plans` | Admins and offboarding admins see all; team leads see plans for their groups | List with status |
| `GET` | `/plans/{id}` | Leaver sees own plan; successor sees the plan they are named on; team lead, offboarding admin and admins see plan details. Personal folders shown only as count and size (FR-018) | Plan details, current step, step results |
| `POST` | `/plans/{id}/retry` | Instance admin or offboarding admin (FR-029) | Resume a `failed` plan from the failed step |
| `POST` | `/plans/{id}/confirm-cutoff` | Instance admin only | Confirm the cutoff of a plan whose HR connector is in Setup (spec assumption "Unsigned events in Setup"). Cleared again when the plan changes |
| `GET` | `/plans/{id}/report` | Creator and successor (FR-033) | Report JSON |
| `GET` | `/plans/{id}/report.pdf` | Creator and successor | PDF download. Delivered in a later PR (research R10) |

### Request body for `POST /plans` and `PUT /plans/{id}`

```json
{
  "leaver": "jdoe",
  "successor": "asmith",
  "last_working_day": "2027-03-31",
  "cutoff_time": "18:00",
  "message_to_leaver": "Thanks for everything."
}
```

`cutoff_time` defaults to the configured value (default `18:00`). `message_to_leaver` is optional and at most 2000 characters.

### Errors

| Status | When |
|---|---|
| `403` | Caller may not start or edit this plan (checked before any change, FR-008) |
| `404` | Plan or user does not exist. Returned the same way for a user the caller cannot see, to avoid leaking account existence |
| `409` | Plan is executing, completed or cancelled and the change is refused (FR-006) |
| `422` | Successor is the leaver or disabled (FR-007), or a date is invalid |

## Leaver's personal folders

| Method | Path | Who | Purpose |
|---|---|---|---|
| `GET` | `/plans/{id}/personal` | Leaver: names and sizes. Creator, team lead, offboarding admin, successor: count and total size only (FR-018) | List personal folders or summary |
| `PUT` | `/plans/{id}/personal/{fileId}` | Leaver only, before cutoff starts | Mark folder as personal (FR-016) |
| `DELETE` | `/plans/{id}/personal/{fileId}` | Leaver only, before cutoff starts | Unmark (FR-016) |
| `GET` | `/plans/{id}/personal.zip` | Leaver only, before cutoff starts | ZIP of all personal folders (FR-019) |
| `PUT` | `/plans/{id}/notes/{fileId}` | Leaver only, before cutoff starts | Add or update a note on a folder (FR-021) |

## Handover preview

| Method | Path | Who | Purpose |
|---|---|---|---|
| `GET` | `/handover` | Successor of at least one open plan | List open handovers for the caller (drives the preview mount and sidebar) |
| `GET` | `/handover/{planId}/notes` | Successor of that plan | Notes for folders in the preview (FR-014) |
| `POST` | `/incoming-shares/{shareId}/reshare` | Only the sharer of the share, and only while the share's recipient is a leaver with an open plan (checked before any change). Moves the share to the successor | Re-share with successor, from the "Re-share with successor" notification action (FR-026) |

The preview itself is a mount in Files, not an OCS resource (research R2). These routes only supply plan metadata and notes.

## Administration

| Method | Path | Who | Purpose |
|---|---|---|---|
| `GET` | `/admin/settings` | Instance admin, members of the Offboarding delegated section | Read the four settings (FR-047) |
| `PUT` | `/admin/settings` | Same | Write the four settings |
| `GET` | `/admin/connectors` | Same | List connectors and state |
| `POST` | `/admin/connectors` | Same | Create a connector. Response includes the secret once (FR-043) |
| `PUT` | `/admin/connectors/{id}/state` | Same | Move between Setup, Live, Paused (FR-042) |
| `POST` | `/admin/connectors/{id}/rotate-secret` | Same | Rotate secret; connector stays Live (FR-042). Response includes the new secret once |
| `DELETE` | `/admin/connectors/{id}` | Same | Delete connector (FR-042) |
| `POST` | `/admin/connectors/{id}/test-event` | Same | Send a test event through the same path as real events; marked `is_test` (US8 scenario 3) |
| `GET` | `/admin/connectors/{id}/events` | Same | Delivery log, most recent 500 events with payload, status and last callback result (FR-049) |

### Settings body (FR-047)

```json
{
  "team_leads_can_start": true,
  "default_cutoff_time": "18:00",
  "out_of_office_template": "<name> has left <organisation>. Please contact <successor>."
}
```

The administration view shows a warning whenever a connector is in Setup (spec assumption "Unsigned events in Setup"). That warning is UI only and needs no setting.

## Events

Plan actions emit typed events for other apps (FR-053). These are server-side event classes, not HTTP. Each carries plan ID, leaver and successor. Event names: `PlanCreated`, `PlanUpdated`, `PlanCancelled`, `CutoffStarted`, `CutoffCompleted`.
