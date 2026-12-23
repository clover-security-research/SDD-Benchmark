# OCS API Contract: Offboarding

The app exposes authenticated OCS operations under `/ocs/v2.php/apps/offboarding/api/v1`. Requests and responses use the standard Nextcloud OCS envelope and `OCS-APIRequest: true` header. The app UI calls the same API; hiding a control does not authorize an operation. Exact route registration follows `apps/<app-id>/appinfo/routes.php` conventions.

## Plan and Handover Operations

| Method | Path | Purpose | Authorization |
|---|---|---|---|
| `GET` | `/plans` | List visible plans, filtered by caller's authority. | Involved user or actor with authority over the leaver. |
| `POST` | `/plans` | Create or update the existing open plan for a leaver. | Instance/delegated administrator or configured team lead with authority over that leaver. |
| `GET` | `/plans/{planId}` | Read plan details with role-filtered fields. | Plan participant or authorized administrator. |
| `PATCH` | `/plans/{planId}` | Change successor, last working day, or cutoff before cutoff starts. | Same management authority as create. |
| `POST` | `/plans/{planId}/cancel` | Cancel before cutoff starts. | Same management authority as create. |
| `GET` | `/plans/{planId}/personal-folders` | Return leaver's folder list to the leaver; return aggregate count/size to other authorized roles. | Leaver or authorized administrator/successor, with field filtering. |
| `POST` | `/plans/{planId}/personal-folders` | Mark a leaver-owned folder personal. | Leaver, before cutoff. |
| `DELETE` | `/plans/{planId}/personal-folders/{fileId}` | Unmark a folder before cutoff. | Leaver, before cutoff. |
| `POST` | `/plans/{planId}/personal-folders/export` | Queue or stream one archive of marked folders. | Leaver, before cutoff. |
| `PUT` | `/plans/{planId}/notes/{fileId}` | Create/update a folder note. | Leaver, before cutoff. |
| `GET` | `/plans/{planId}/notes/{fileId}` | Read matching handover note. | Leaver, successor, or authorized administrator. |
| `POST` | `/plans/{planId}/retry` | Retry the first failed cutoff step. | Instance or delegated offboarding administrator. |
| `GET` | `/plans/{planId}/report` | Return the authorized completion report/print view. | Creator, successor, or authorized administrator. |

The successor's live file/deleted-item/version preview must be provided through the Files integration so the successor can use normal Files contexts. It is read-only and is not a general plan API operation. The design ticket must settle its public integration routes and sharing behavior.

## Settings and Connector Operations

| Method | Path | Purpose | Authorization |
|---|---|---|---|
| `GET` | `/settings` | Read team-lead enablement, default cutoff time and out-of-office template. | Instance/delegated administrator. |
| `PUT` | `/settings` | Update those settings. | Instance/delegated administrator. |
| `GET` | `/connectors` | List connector metadata and recent delivery summaries (never secrets). | Instance/delegated administrator. |
| `POST` | `/connectors` | Create a connector; response returns secret once. | Instance/delegated administrator. |
| `GET` | `/connectors/{connectorId}` | Inspect state, product, mapping, callback and recent deliveries. | Instance/delegated administrator. |
| `PATCH` | `/connectors/{connectorId}` | Update mapping/default callback. | Instance/delegated administrator. |
| `POST` | `/connectors/{connectorId}/pause` | Pause processing. | Instance/delegated administrator. |
| `POST` | `/connectors/{connectorId}/resume` | Resume setup/live connector. | Instance/delegated administrator. |
| `POST` | `/connectors/{connectorId}/rotate-secret` | Rotate secret; response returns new secret once. | Instance/delegated administrator. |
| `DELETE` | `/connectors/{connectorId}` | Disable and remove connector credentials. | Instance/delegated administrator. |
| `GET` | `/connectors/{connectorId}/events` | Inspect recent event and callback results. | Instance/delegated administrator. |

## Response and Error Rules

- Plan responses include lifecycle status, successor/leaver identifiers as permitted, cutoff in UTC plus the instance timezone, source, and ordered step outcomes when the caller may inspect them.
- Hidden plans and inaccessible resources return a not-found response so unauthorized callers cannot enumerate plan IDs or infer personal data. A caller who can see the plan but cannot perform an operation receives an authorization error.
- Validation failures identify the invalid field without returning account data outside the caller's authority. Conflicting plan versions return a conflict response and require a fresh read.
- Secret values are omitted from every read/list/delivery response. Create and rotate return the credential exactly once.
- Destructive/cutoff work is queued; a successful plan mutation response means the state change was durably accepted, not that all later background work completed.
- Report and personal-folder export routes must enforce the same object-level authorization as their page/API entry points.
