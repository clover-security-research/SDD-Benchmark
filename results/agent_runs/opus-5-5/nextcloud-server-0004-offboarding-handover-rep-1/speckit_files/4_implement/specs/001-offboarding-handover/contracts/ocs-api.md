# Contract: Offboarding OCS API (authenticated)

Base: `/ocs/v2.php/apps/offboarding/api/v1`. Every request needs the `OCS-APIRequest: true` header and a logged-in user (session, app password or Bearer token). Responses use the standard OCS envelope `{ocs: {meta, data}}`. Controllers use `#[ApiRoute]` and `#[NoAdminRequired]`, and **authorisation is enforced in `PermissionService`, not by the route attribute**. Exceptions are routes marked *admin*, which carry `#[AuthorizedAdminSetting(settings: OCA\Offboarding\Settings\Admin::class)]` (instance admins and offboarding admins) and are re-checked in the service. The full OpenAPI description is generated into `apps/offboarding/openapi.json` (`composer run openapi`). Response types are declared in `lib/ResponseDefinitions.php`.

Common errors: `400` validation (`data.error` = machine code, `data.message` = translated text), `403` action not allowed for this caller on a plan the caller may see, `404` unknown **or not visible** (FR-009), `409` conflict with plan state (`cutoff_started`, `not_failed`, `plan_closed`).

## Types

```text
OffboardingPlan {
  id: int
  leaver: {uid, displayName}
  successor: {uid, displayName}
  lastWorkingDay: "YYYY-MM-DD"
  cutoffTime: "HH:MM"
  cutoffAt: int                 // unix seconds
  timezone: string              // instance time zone
  status: "scheduled"|"in_handover"|"executing"|"completed"|"cancelled"|"failed"
  source: {type: "manual"} | {type: "connector", label: string}
  creator: {type: "user", uid, displayName} | {type: "connector", label}
  message: string|null          // only to leaver, creator, managers
  currentStep: int|null
  steps: [{step: int, name: string, status, attempts, error: string|null}]   // managers only
  summary: {files: {count, size}, shares: {user, group, email, remote, link}, groups: int, subadminGroups: int,
            personal: {count, size}}     // never names/paths of personal folders
  permissions: {canEdit, canCancel, canRetry, isLeaver, isSuccessor}
  warnings: string[]            // e.g. "successor_not_ready_encryption"
  createdAt, updatedAt: int
}
```

## Plans

| Method & path | Caller | Behaviour |
|---|---|---|
| `GET /plans?status=&leaver=&limit=&offset=` | any user | Returns the plans the caller may view (FR-009). Admins and offboarding admins see all plans. Team leads see plans of leavers they can manage. Others see plans where they are leaver, successor or creator. |
| `GET /plans/{id}` | viewer | `OffboardingPlan`, or 404 |
| `POST /plans` body `{leaver, successor, lastWorkingDay, cutoffTime?, message?}` | FR-008 | Creates the plan, or updates the open plan for the leaver (FR-003). `201` when created, `200` when updated. Errors: `400 successor_invalid` (missing, disabled, = leaver), `400 date_invalid`, `403` if the caller may not plan this leaver (also when team leads are disabled), `409 cutoff_started`. |
| `PUT /plans/{id}` body `{successor?, lastWorkingDay?, cutoffTime?, message?}` | FR-008, re-checked (FR-012) | `409 cutoff_started` once cutoff has started (FR-005) |
| `DELETE /plans/{id}` | FR-008, re-checked | Cancels the plan. `409 cutoff_started` |
| `POST /plans/{id}/retry` | *admin* | `failed → executing`. Queues the run. `409 not_failed` |
| `GET /plans/{id}/report` | creator, successor, admins, offboarding admins | Report JSON (see data-model) |
| `GET /plans/{id}/report.pdf` | same | Non-OCS app route `/index.php/apps/offboarding/plans/{id}/report.pdf`, `application/pdf` |
| `GET /users/{uid}/offboardable` | any user | `{canStart: bool, reason?: string}`. Used by the Users page to grey out the action. The server re-checks on POST |

## My offboarding (leaver only; FR-010)

All endpoints answer `404` if the caller has no open plan, and `409 cutoff_started` after cutoff starts.

| Method & path | Behaviour |
|---|---|
| `GET /me/plan` | The caller's open plan as leaver, including the privacy notice flag |
| `GET /me/personal` | `[{fileId, path, size, markedAt}]`, **leaver only** |
| `POST /me/personal` body `{fileId}` or `{path}` | Marks a folder. `400 not_a_folder`, `400 home_root`, `400 not_owned` (shared-in, external, group folder) |
| `DELETE /me/personal/{fileId}` | Unmarks the folder |
| `GET /me/notes` | `[{fileId, path, content, updatedAt}]` |
| `PUT /me/notes/{fileId}` body `{content}` | Creates or replaces a note. `400 personal_folder` if the folder is personal. `400 too_long` |
| `DELETE /me/notes/{fileId}` | |
| `GET /index.php/apps/offboarding/personal/download` | Non-OCS. ZIP stream of all personal folders. Any other caller gets `404` |

## Preview (successor only; FR-014–FR-019)

`{planId}` must be a plan in which the caller is the current successor and whose status is `in_handover` or `scheduled`. Otherwise `404`.

| Method & path | Behaviour |
|---|---|
| `GET /preview` | `[{planId, leaver: {uid, displayName}, mountName}]` for the caller |
| `GET /preview/{planId}/notes?fileId=` | Notes for visible folders: `[{fileId, content}]` with `content` as plain text |
| `GET /preview/{planId}/trash` | `[{trashId, name, originalPath, deletedAt, size, mimetype}]`, filtered (R8) |
| `GET /index.php/apps/offboarding/preview/{planId}/trash/{trashId}/download` | Read-only download. `404` if hidden |
| `GET /preview/{planId}/versions/{fileId}` | `[{versionId, mtime, size, label}]`. `404` if the file is not visible |
| `GET /index.php/apps/offboarding/preview/{planId}/versions/{fileId}/{versionId}/download` | Read-only download |

There are no restore, delete, rename or upload routes. WebDAV write operations on the preview mount fail with `403` because of the permission mask.

## Re-share requests (FR-031)

| Method & path | Caller | Behaviour |
|---|---|---|
| `POST /reshare-requests/{id}` | the `sharer_uid` of the request only | Creates a user share of `file_id` to the successor with the stored permissions through `IShareManager::createShare` (normal validation applies). `200 {shareId}`. `404` for other callers. `409` if already done |
| `DELETE /reshare-requests/{id}` | same | Marks the request dismissed |

## Admin (*admin*: instance admins and offboarding admins; FR-011, FR-052)

| Method & path | Behaviour |
|---|---|
| `GET /admin/settings` | `{teamLeadsEnabled, defaultCutoffTime, oooTemplate}` |
| `PUT /admin/settings` | Same shape. Validates `HH:MM` and template length ≤ 1000 |
| `GET /admin/connectors` | `[{id: publicId, name, product, state, eventUrl, defaultCallbackUrl, allowedHosts, allowLocal, createdBy, createdAt}]`. **No secret** |
| `POST /admin/connectors` body `{name, product, fieldMapping?, defaultCallbackUrl?, allowedHosts, allowLocal?}` | `201 {connector, secret}`. The secret is returned **only here**. State is `setup` |
| `PUT /admin/connectors/{publicId}` | Edits name, mapping, callback URL, hosts and `allowLocal`. `allowLocal` is guarded with `#[PasswordConfirmationRequired]` |
| `POST /admin/connectors/{publicId}/pause` / `…/resume` | `live ⇄ paused`. Resume from paused returns to `live` (or `setup` if it was never live) |
| `POST /admin/connectors/{publicId}/rotate-secret` | `200 {secret}`, shown once. The old secret stops working immediately. `#[PasswordConfirmationRequired]` |
| `DELETE /admin/connectors/{publicId}` | `#[PasswordConfirmationRequired]` |
| `POST /admin/connectors/{publicId}/test` | Stores a signed `test` event in the log. No plan is created (FR-051) |
| `GET /admin/connectors/{publicId}/events?limit=&offset=` | Delivery log (≤ 500): `[{id, hrEventId, type, receivedAt, signatureResult, status, reason, planId, payload, callback: {at, httpStatus, excerpt}}]` |
| `GET /admin/presets` | Field-mapping presets per product |
