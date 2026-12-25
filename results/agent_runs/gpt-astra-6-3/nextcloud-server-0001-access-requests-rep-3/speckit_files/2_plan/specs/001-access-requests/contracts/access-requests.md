<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Proposed HTTP and UI contracts

Use app routes under /apps/files_sharing/access-requests for HTML and OCS v2 JSON under /ocs/v2.php/apps/files_sharing/api/v1/access-requests for data. Paths below are relative to the relevant base. Document typed response shapes in ResponseDefinitions.php and regenerate app OpenAPI during implementation. Use standard OCS data/meta envelopes, localized UI strings and stable machine error codes.

| Method and path | Authority and payload | Result |
|---|---|---|
| GET /item/{fileId} (HTML), GET /items/{fileId} | Session or enabled public option | Card with availability, allowed types and levels. Optional authorized name, icon, owner name/avatar, relative containing path, size, modified time and protected 256 px preview URL. |
| POST /items/{fileId}/requests | Session derives UID, optional own share ID. Public requires type email or federated, name and identifier. Both send level and optional message. | 201 reference, state, status access, delivery availability and optional proof instructions. Only verified automatic email success may include a same-tab share URL. |
| GET /items/{fileId}/requests | Current decider | Paged pending entries with reference, item, profile, identity, message, requested level, allowed decisions and creation time. |
| POST /{ref}/decision | Current decider session or exact email capability. Action approve with level or decline with optional note. | 200 outcome and actor. Already answered returns 409 with actual actor name for authorized readers. |
| GET /{ref}/status | Owning local session or status capability | State, requested and decided levels, notified display names, requester display snapshot including message and avatar, note if declined, expiry and withdrawal availability. |
| POST /{ref}/withdraw | Owning session or dedicated withdrawal capability | 200 withdrawn receipt. |
| POST /{ref}/verify | Exact mailbox proof | Record proof and re-evaluate pending request. Return status and permitted automatic email destination. |
| GET, POST /items/{folderId}/rules | Current folder decider. POST takes kind group or domain and value. | Active rules with IDs, creator and scope, or 201 created rule. |
| DELETE /items/{folderId}/rules/{id} | Current decider of defining folder | 204 removed. |
| GET, PUT /settings | Sharing administrator only | enabled, automation, email, federation booleans and expiryDays integer 1–90. Return effective provider availability separately. |

HTML GET /status/{ref}, /answer/{ref} and /verify/{ref} render inert shells. Carry secrets in URL fragments, strip immediately and send in dedicated headers over HTTPS. Status mail includes separate withdrawal authority. Never include secrets in logs, analytics, redirects or referrers. Use no-store, no-referrer, same-origin requests and standard CSRF checks for browser writes. Direct mail POST requires a supported explicit user-action transport with scoped bearer authentication independent of cookies. Never mutate on GET. Restrict public routes individually. Validate capability scope before returning any protected data.

Levels are view, edit and edit_share. Reject malformed fields or invalid level with 400, missing authentication with 401, disabled or forbidden with 403, unknown target or invalid capability with generic 404, stale, busy or closed with 409, expired action with 410, rate limit with 429 and Retry-After, retryable provider failure with 503. Redact actor receipts for invalid or superseded links.

## Presentation

Keep normal /f/{fileid} success. Login offers “Don't have an account here? Request access” only for a validated local destination. Missing or trashed items show “This item no longer exists” and unsupported mounts show “Ask the folder administrator”. Both suppress submission. Protected cards retain the form without metadata. Use type icon and generic avatar fallbacks. Show “Request sent. We'll let you know.” with pending status and replace/withdraw controls where authorized.

Own share offers “Request edit access” for strict increases. Requests defaults to the requested level when allowed and offers valid lower levels only. Notifications and mail offer requested approval, meaningful View approval and decline. Render “Already answered by [name]” on later valid attempts. Rules appear within Requests on folders. Use keyboard-accessible forms, translated feedback and mobile layouts. Existing public share pages and embedded contexts retain their existing permissions and expose no review controls without authenticated eligibility.
