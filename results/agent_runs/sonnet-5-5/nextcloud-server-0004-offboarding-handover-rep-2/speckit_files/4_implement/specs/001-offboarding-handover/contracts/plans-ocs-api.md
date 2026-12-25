# Contract: Plans OCS API (`/ocs/v2.php/apps/offboarding/api/v1`)

All routes require an authenticated user; authorisation is checked before any change (see `PlanPermissionService`). Responses are standard OCS envelopes.

| Method & path | Who | Purpose |
|---|---|---|
| POST `/plans` `{leaver, successor, lastWorkingDay, cutoffTime?, message?}` | admins, offboarding admins, delegated user admins, team leads (if enabled) | Create or update the open plan (FR-002) |
| GET `/plans` / `/plans/{id}` | visible-to roles only (FR-007) | List/read; personal data shown as count+size only |
| GET `/plans/mine` | leaver | "My offboarding" summary |
| PUT `/plans/{id}` | as create, before cutoff | Change successor/date/time |
| DELETE `/plans/{id}` | as create, before cutoff | Cancel |
| POST `/plans/{id}/retry` | admins, offboarding admins | Resume failed plan |
| POST `/plans/{id}/confirm` | admins, offboarding admins | Release held plan |
| PUT/DELETE `/plans/{id}/markers/{fileId}` | leaver | Mark/unmark personal folder |
| GET `/plans/{id}/personal.zip` | leaver | Download personal folders as ZIP |
| PUT `/plans/{id}/notes/{fileId}`; GET `/notes/{fileId}` | leaver writes; successor/leaver read | Notes |
| POST `/reshare/{token}` | the notified sharer | One-click "Re-share with successor" |
| GET `/plans/{id}/report`, `/report.pdf` | report recipients, admins | Handover report |
| GET/POST/PUT/DELETE `/connectors`, POST `/connectors/{id}/rotate`, `/pause`, `/test-event`; GET `/connectors/{id}/events` | admins, offboarding admins (`AuthorizedAdminSetting`) | Connector management & delivery log |
| PUT `/settings` | admins, offboarding admins | team-lead permission, default cutoff time, OOO template |

Errors: 400 validation (disabled/self successor, chain), 403 not permitted, 404 not visible/unknown, 409 cutoff started.
