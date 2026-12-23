# OCS API Contract

All authenticated endpoints are provided by the `offboarding` app under its OCS API namespace. Responses use normal Nextcloud OCS envelopes and HTTP/OCS status conventions. Authorization is performed on every request in the app service layer before plan or file data is returned. Date values use ISO 8601 dates; cutoff timestamps are interpreted in the instance timezone and returned as UTC timestamps plus the configured timezone identifier.

## Plan API

| Method and path | Purpose | Access |
|---|---|---|
| POST `/ocs/v2.php/apps/offboarding/api/v1/plans` | Create or update the single open plan for the supplied leaver | Instance admin, delegated offboarding admin, or enabled team lead authorized for that leaver |
| GET `/ocs/v2.php/apps/offboarding/api/v1/plans` | List plans visible to the current user | Filtered to the caller's allowed plans |
| GET `/ocs/v2.php/apps/offboarding/api/v1/plans/{planId}` | Read plan and privacy-filtered summary | Leaver, successor, creator, eligible team lead, delegated admin, or instance admin |
| PUT `/ocs/v2.php/apps/offboarding/api/v1/plans/{planId}` | Change successor/date/cutoff before cutoff begins | Authorized plan manager |
| POST `/ocs/v2.php/apps/offboarding/api/v1/plans/{planId}/cancel` | Cancel before cutoff begins | Authorized plan manager |
| POST `/ocs/v2.php/apps/offboarding/api/v1/plans/{planId}/retry` | Retry failed cutoff from its recorded failed step | Instance admin or delegated offboarding admin |
| GET `/ocs/v2.php/apps/offboarding/api/v1/plans/{planId}/report` | Read report metadata and download link | Plan creator, successor, delegated admin, or instance admin |
| GET `/ocs/v2.php/apps/offboarding/api/v1/plans/{planId}/report.pdf` | Download PDF report | Plan creator or successor; administrators as authorized |

Create/update request fields: `leaverId` (required user ID), `successorId` (required user ID), `lastWorkingDay` (required YYYY-MM-DD), `cutoffTime` (optional HH:mm; instance default when omitted), and optional `sourceReference` for HR correlation. The API rejects self-successors, disabled successors, invalid dates, and unauthorized leavers. Repeated requests for a leaver with an open plan update that plan and return its existing plan ID.

Plan responses include plan ID, user IDs/display names permitted to the caller, date/time, status, source, creator, progress summary, and permitted aggregate counts. Personal folder names, paths, and contents are omitted for every caller except the leaver. An attempt to modify/cancel after cutoff starts returns a conflict response.

## Preparation API

| Method and path | Purpose | Access |
|---|---|---|
| PUT `/ocs/v2.php/apps/offboarding/api/v1/plans/{planId}/personal-folders/{fileId}` | Mark a folder personal | Leaver before cutoff |
| DELETE `/ocs/v2.php/apps/offboarding/api/v1/plans/{planId}/personal-folders/{fileId}` | Remove a personal designation | Leaver before cutoff |
| GET `/ocs/v2.php/apps/offboarding/api/v1/plans/{planId}/personal-folders` | List names and contents or aggregate count/size | Leaver receives details; other viewers receive aggregate only |
| GET `/ocs/v2.php/apps/offboarding/api/v1/plans/{planId}/personal-folders/archive` | Download all designated items in one ZIP | Leaver before cutoff |
| PUT `/ocs/v2.php/apps/offboarding/api/v1/plans/{planId}/notes/{fileId}` | Create/update a folder note | Leaver before cutoff |
| GET `/ocs/v2.php/apps/offboarding/api/v1/plans/{planId}/notes` | Read handover notes | Leaver and successor during handover; authorized administrators as policy permits |

File IDs are resolved through Files APIs and checked against the plan's leaver home storage. Cutoff-started plans reject preparation changes and archive downloads. The preview mount itself is exposed through Files/DAV integration and is not a raw file-ID API.

## Administration API

Administrator-only routes manage settings, connectors, failed work, and metrics.

| Method and path | Purpose | Access |
|---|---|---|
| GET/PUT `/ocs/v2.php/apps/offboarding/api/v1/admin/settings` | Read/update team-lead permission, default cutoff time, out-of-office template, delegated administrators, and callback host allowlist | Instance admin |
| GET/POST `/ocs/v2.php/apps/offboarding/api/v1/admin/connectors` | List/create connectors | Instance admin or delegated offboarding admin |
| GET/PUT/DELETE `/ocs/v2.php/apps/offboarding/api/v1/admin/connectors/{connectorId}` | Read/update/pause or soft-delete a connector | Instance admin or delegated offboarding admin |
| POST `/ocs/v2.php/apps/offboarding/api/v1/admin/connectors/{connectorId}/rotate-secret` | Rotate connector secret without changing lifecycle state | Instance admin or delegated offboarding admin |
| GET `/ocs/v2.php/apps/offboarding/api/v1/admin/connectors/{connectorId}/events` | List newest connector events and outcomes | Instance admin or delegated offboarding admin |
| GET `/ocs/v2.php/apps/offboarding/api/v1/admin/connectors/{connectorId}/events/{eventId}` | Inspect processing and latest callback result | Instance admin or delegated offboarding admin |
| GET `/ocs/v2.php/apps/offboarding/api/v1/admin/plans` | List plans for administration | Instance admin or delegated offboarding admin |
| GET `/ocs/v2.php/apps/offboarding/api/v1/admin/plans/{planId}/steps` | Inspect ordered cutoff steps and safe failure details | Instance admin or delegated offboarding admin |
| GET `/ocs/v2.php/apps/offboarding/api/v1/admin/metrics` | Read plan volume, HR-originated volume, time-to-cutoff, failures by step, and preview-use counts | Instance admin or delegated offboarding admin |

Secret creation and rotation return plaintext once only. Connector event listing returns no more than the newest 500 events. Sensitive payloads are available only to authorized connector administrators and are never written to general logs. The callback allowlist is checked both when saving a URL and immediately before delivery.

## Common errors

- 400: malformed request, invalid date/time, invalid field mapping, or invalid successor.
- 401/403: missing authentication or insufficient plan/connector authority.
- 404: plan, connector, or file not visible to the caller.
- 409: cutoff already started, state transition conflict, duplicate active-plan race not resolved by update, or unsupported operation state.
- 422: ambiguous/missing HR match or unsupported integration capability when returned through an administrator operation.

The exact Nextcloud attribute-based routes and response DTOs are finalized in implementation while preserving these resource, privacy, and state semantics.
