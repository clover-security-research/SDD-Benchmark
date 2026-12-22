# Contract: Authenticated OCS API

Base: `/ocs/v2.php/apps/offboarding/api/v1`. All endpoints require login (`OCS-APIRequest: true`) unless stated otherwise. They return OCS envelopes (`ocs.meta`, `ocs.data`) and are described in the generated `apps/offboarding/openapi.json` with types in `lib/ResponseDefinitions.php`.

**Permission column**: the server-side check `PlanPermissionService` runs **before** the operation (research R-2). "Refused" responses never reveal whether the target exists to a caller who could not see it (`404` for unreadable, `403` for readable but not allowed).

Common error codes: `400` validation, `403` forbidden, `404` not found or not visible, `409` state conflict (for example cutoff started, or an executing or failed plan exists), `423` locked (run in progress).

## Types

```ts
type PlanStatus = 'scheduled' | 'in_handover' | 'executing' | 'completed' | 'cancelled' | 'failed'
type StepKey = 'disable' | 'delete_personal' | 'transfer_files' | 'transfer_shares'
             | 'incoming_shares' | 'role_handover' | 'out_of_office' | 'report'

interface OffboardingPlan {
  id: number
  leaver: { uid: string, displayName: string }
  successor: { uid: string, displayName: string }
  lastWorkingDay: string        // Y-m-d
  cutoffTime: string            // HH:MM instance time
  cutoffAt: number              // unix UTC
  timezone: string
  status: PlanStatus
  source: 'manual' | 'connector'
  sourceLabel: string           // "Manual" or "From HR (<product>)"
  creator: { type: 'user' | 'connector', id: string, displayName: string }
  message: string | null        // only to leaver, creator, admins
  currentStep: StepKey | null
  failureMessage: string | null // only to creator, offboarding admins, admins
  steps: { step: StepKey, status: string, attempts: number, finishedAt: number | null }[]
  personalSummary: { count: number, totalSize: number }   // everyone who can view
  permissions: { edit: boolean, cancel: boolean, retry: boolean }
  createdAt: number
  updatedAt: number
}
```

## Plans

| Method & path | Body / query | Response | Permission (checked first) | FR |
|---|---|---|---|---|
| `GET /plans` | `?status=&leaver=&limit=&offset=` | `OffboardingPlan[]` | Returns only plans the caller may view | FR-006 |
| `GET /plans/{id}` | | `OffboardingPlan` | view | FR-006 |
| `GET /plans/by-leaver/{uid}` | | `OffboardingPlan` (open) or `404` | view | |
| `POST /plans` | `{leaver, successor, lastWorkingDay, cutoffTime?, message?}` | `201 OffboardingPlan` (new) or `200` (updated open plan) | create/edit for leaver; not self; admin leaver → instance admin only | FR-001–FR-006 |
| `PUT /plans/{id}` | `{successor?, lastWorkingDay?, cutoffTime?, message?}` | `OffboardingPlan` | edit; status `scheduled`/`in_handover` (successor only also in `failed`) else `409` | FR-004 |
| `POST /plans/{id}/cancel` | | `OffboardingPlan` | cancel; status `scheduled`/`in_handover` else `409` | FR-004, FR-021 |
| `POST /plans/{id}/retry` | | `202 OffboardingPlan` | instance or offboarding admin; status `failed` else `409` | FR-020 |
| `GET /plans/{id}/report` | | report JSON (see data-model) | creator, successor, offboarding admins, admins; status `completed` or partial for `failed` | FR-025 |
| `GET /plans/{id}/report.pdf` | | `application/pdf` (or `text/html` print view, research R-14) | same as above | FR-025 |
| `GET /successors/search` | `?search=` | `{uid, displayName, isSelf}[]`, enabled accounts, *Me* first | any user who could create a plan for at least one leaver | US1 |

Validation errors (`400`) use `ocs.data.error` keys: `successor_is_leaver`, `successor_disabled`, `successor_not_found`, `invalid_date`, `invalid_time`, `self_offboarding`, `message_too_long`.

## Personal folders (leaver only)

All endpoints: the caller must be the plan's leaver and the plan must be `scheduled`/`in_handover`, otherwise `403`/`409` (FR-015, US2.6).

| Method & path | Body | Response |
|---|---|---|
| `GET /me/plan` | | `OffboardingPlan` + `personalFolders: {fileId, path, size, markedAt}[]` (leaver view only) |
| `POST /me/personal` | `{fileId}` | `201 {fileId, path, size}`. `400 not_owned_home_folder` if it is not a folder in the leaver's home mount |
| `DELETE /me/personal/{fileId}` | | `200` |
| `GET /me/personal.zip` | | streamed `application/zip` of all personal folders (`OCP\AppFramework\Http\ZipResponse`). Plain controller route `/apps/offboarding/personal.zip`, `#[NoAdminRequired]`, CSRF-protected link |

## Notes

| Method & path | Body | Response | Permission |
|---|---|---|---|
| `GET /notes/{fileId}` | | `{fileId, note, updatedAt}` or `404` | leaver of an open plan owning the folder, or the current successor of that plan (FR-013) |
| `PUT /notes/{fileId}` | `{note}` (≤ 10,000 characters, plain text) | `{fileId, note, updatedAt}` | leaver only, before cutoff, non-personal owned home folder (FR-018) |
| `DELETE /notes/{fileId}` | | `200` | leaver only, before cutoff |

## Preview

| Method & path | Body | Response | Permission |
|---|---|---|---|
| `GET /preview` | | `{planId, leaver, mountPath, deletedFilesPath, cutoffAt}[]` for the caller as successor | current successor |
| `POST /preview/{planId}/opened` | | `200` (idempotent; sets `preview_opened_at` once) | current successor |

Preview content is reached through the regular Files/WebDAV APIs (`/remote.php/dav/files/<successor>/Handover from <name>/…`). Expected WebDAV behaviour:

| Operation in preview | Result |
|---|---|
| `PROPFIND` | lists non-personal content. `oc:permissions` = `RS` (read + share) for files and folders, `R` in *Deleted files* |
| `GET`, thumbnails (`/core/preview`) | allowed for non-personal items. `404` for personal paths |
| `PUT`, `MKCOL`, `MOVE`, `COPY` (as target), `DELETE`, `PROPPATCH`, version restore, trash restore | `403` (FR-011) |
| `SEARCH` / unified search | personal items never returned (FR-010) |
| OCS share create from preview (`/ocs/v2.php/apps/files_sharing/api/v1/shares`) | `shareType` 0 (user) or 1 (group) → created and recorded. Other types → `403` with message "Only internal shares are allowed from a handover preview". Folder containing a personal folder → `403` (research R-6) |

## Re-share with successor

| Method & path | Response | Permission |
|---|---|---|
| `POST /reshare/{shareId}` | `201 {shareId}` of the new share to the successor | caller is the original share's `sharedBy`. The plan is `completed`. Normal share-creation checks apply (FR-019.5, US5) |

## HR connectors (administration)

Permission for all endpoints: instance admins or offboarding admins (`#[AuthorizedAdminSetting(settings: Admin::class)]` + service check). Secrets appear **only** in the create and rotate responses.

| Method & path | Body | Response |
|---|---|---|
| `GET /connectors` | | `Connector[]` (`{id, publicId, name, product, state, eventUrl, defaultCallbackUrl, callbackAllowlist, allowLocal, allowHttp, createdAt, lastEventAt}`) |
| `POST /connectors` | `{name, product, fieldMapping?, defaultCallbackUrl?, callbackAllowlist?, allowLocal?, allowHttp?}` | `201 Connector & {secret}` |
| `PUT /connectors/{id}` | same fields (no secret) | `Connector` |
| `POST /connectors/{id}/pause` / `…/resume` | | `Connector` |
| `POST /connectors/{id}/rotate-secret` | | `Connector & {secret}` (state unchanged) |
| `DELETE /connectors/{id}` | | `200` |
| `GET /connectors/{id}/events` | `?limit=&offset=` | `{id, eventId, type, status, statusReason, signatureValid, receivedAt, matchedLeaver, matchedSuccessor, planId, callbackUrl, callbackLastAt, callbackLastStatus, callbackLastExcerpt, payload}[]` (max 500 kept) |
| `POST /connectors/{id}/test-event` | `{type, payload?}` | sends a sample **signed** event to its own endpoint for `employee@example.invalid` → stored as `unmatched`, no plan change |
| `GET /connectors/presets` | | field-mapping presets per product |

## Settings

| Method & path | Body | Permission |
|---|---|---|
| `GET /settings` | | instance or offboarding admin |
| `PUT /settings` | `{teamLeadsCanStart?, defaultCutoffTime?, oooTemplate?}` | instance or offboarding admin |
