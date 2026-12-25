# Contract: Scan to me

Base `/ocs/v2.php/apps/service_accounts/api/v1/scan`, authenticated with a service token whose scope includes `service_accounts:scan`. Each operation checks, in order: feature on, account has Scan to me, token scope, receiver allowed. All refusals (unknown person, ambiguous badge, not allowed, off, scope) return an identical `403`.

- `POST /scan/{person}` — `person` is a username or `badge:<number>`; multipart upload `file` (name from `filename`). 201 `{id, name, size, time}`. Never overwrites (`name (2).pdf`). 507 quota, 409/422 unusable folder (error text the device can show).
- `GET /scan/{person}` — up to 5 latest scans delivered by this account: `[{id, name, size, time, thumbnail}]` (thumbnail is a base64 PNG, 128 px).
- `GET /scan/{person}/{id}` — file bytes if the id is in `service_account_scans` for this account and person; otherwise 403.

Activity "«Display name» scanned «file» to your Scans folder" is emitted to the person. Requirements: FR-029 to FR-031, US4.
