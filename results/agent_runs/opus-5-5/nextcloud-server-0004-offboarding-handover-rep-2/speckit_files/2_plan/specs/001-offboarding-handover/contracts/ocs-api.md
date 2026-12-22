# Contract: Authenticated API (OCS + download routes)

**App**: `offboarding` | **Base (OCS)**: `/ocs/v2.php/apps/offboarding/api/v1` | **Format**: OCS JSON (`OCS-APIRequest: true`, `?format=json`)

All endpoints require a logged-in user (`#[NoAdminRequired]` unless stated) and run `PlanAuthorizer` **before** any read or write (FR-008). Mutating endpoints require CSRF or an app password, as for every OCS endpoint. The schemas below become `ResponseDefinitions.php` Psalm types and `apps/offboarding/openapi.json` (generated with `composer run openapi`).

## Types

```ts
type PlanStatus = 'scheduled' | 'in_handover' | 'executing' | 'completed' | 'cancelled' | 'failed'

interface OffboardingPlan {
  id: number
  leaver: { uid: string, displayName: string }
  successor: { uid: string, displayName: string }
  lastWorkingDay: string            // YYYY-MM-DD
  cutoffAt: number                  // UTC epoch seconds
  cutoffTime: string                // HH:MM, instance time zone
  status: PlanStatus
  source: { type: 'manual' } | { type: 'connector', label: string }
  creator: { type: 'user', uid: string, displayName: string } | { type: 'connector', label: string }
  message: string | null            // visible to leaver, creator, admins only
  currentStep: number | null        // 1..8
  steps: { step: number, status: 'pending'|'running'|'done'|'failed', attempts: number, error: string|null }[]
  failureReason: string | null
  summary: {
    filesToHandOver: { count: number, bytes: number }
    personal: { count: number, bytes: number }        // never names/paths for non-leavers (FR-025)
  }
  permissions: { canEdit: boolean, canCancel: boolean, canRetry: boolean, canClose: boolean }
  createdAt: number
  updatedAt: number
}
```

## Plans

| Method & path | Who (server-checked) | Request | Success | Errors |
|---|---|---|---|---|
| `GET /plans?status=&leaver=&limit=&offset=` | Anyone. Results are filtered to plans visible to the caller (FR-013) | – | `200 OffboardingPlan[]` | – |
| `GET /plans/{id}` | Visible-to rule (FR-013) | – | `200 OffboardingPlan` | `404` if not visible (never 403, so existence is not revealed) |
| `POST /plans` | Creator rules FR-009…FR-012 | `{leaver, successor, lastWorkingDay, cutoffTime?, message?, confirmImmediate?}` | `201 OffboardingPlan` (new) or `200` (open plan for this leaver updated, FR-003) | `400 invalid_successor\|invalid_date\|message_too_long`; `403 not_allowed`; `409 immediate_effect_requires_confirmation`; `409 open_plan_not_editable` (open plan exists but caller cannot edit it, or it is executing/failed) |
| `PUT /plans/{id}` | Same as create, for that leaver; plan in `scheduled\|in_handover` | any of `{successor, lastWorkingDay, cutoffTime, message, confirmImmediate}` | `200 OffboardingPlan` | as above + `409 plan_locked` (FR-005) |
| `PUT /plans/{id}` on a `failed` plan | Instance admin, offboarding admin; failed step ≤ 3 | `{successor}` only (R-02) | `200 OffboardingPlan` (still `failed`) | `403`; `409 plan_locked` for any other field or a later step |
| `DELETE /plans/{id}` (cancel) | Same as edit | – | `200 OffboardingPlan` (`cancelled`) | `409 plan_locked` |
| `POST /plans/{id}/retry` | Instance admin, offboarding admin (FR-014) | – | `200` (`executing`) | `403`, `409 not_failed` |
| `POST /plans/{id}/close` | Instance admin, offboarding admin | – | `200` (`cancelled`, closed) | `403`, `409 not_failed` |
| `GET /plans/candidates/{leaverUid}` | Any user who may create a plan for that leaver | – | `200 {canOffboard: boolean, reason?: string, openPlanId?: number}` used to enable the account-list action | – |

`#[PasswordConfirmationRequired]` applies to `POST /plans` and `PUT /plans/{id}` when the cutoff is immediate, and to retry and close.

## My offboarding (leaver)

| Method & path | Who | Request | Success | Errors |
|---|---|---|---|---|
| `GET /me` | Any user | – | `200 {plan: OffboardingPlan \| null, personalFolders: {fileId, path, bytes}[], notes: {fileId, path, note, updatedAt}[], trashVisibleNotice: true}`. Paths are returned to the leaver only | – |
| `PUT /me/personal/{fileId}` | Leaver of an open, non-executing plan | – | `200 {fileId}` | `400 not_markable` (root/share/external/team folder/file); `409 plan_locked` |
| `DELETE /me/personal/{fileId}` | Same | – | `200` | `404`, `409 plan_locked` |
| `PUT /me/notes/{fileId}` | Same; folder not personal and not inside a personal folder | `{note: string(1..2000)}` | `200 {fileId, note, updatedAt}` | `400 note_too_long\|not_notable`; `409 plan_locked` |
| `DELETE /me/notes/{fileId}` | Same | – | `200` | `404`, `409` |

Download route (plain, not OCS): `GET /index.php/apps/offboarding/me/personal.zip`. Only the leaver, while the plan is open and before cutoff, gets a streamed `application/zip`. Anyone else gets `403`/`404` (FR-026).

## Notes (successor read path)

| Method & path | Who | Success | Errors |
|---|---|---|---|
| `GET /notes/{fileId}` | Leaver or successor of a plan (not cancelled) whose note matches `fileId` | `200 {note, updatedAt, leaver: {uid, displayName}}` | `404` (no note or not allowed, indistinguishable) |

## Report

Plain route: `GET /index.php/apps/offboarding/plans/{id}/report.pdf` for a completed plan, for the creator (user), the successor, instance admins and offboarding admins. Returns `application/pdf` with `Content-Disposition: attachment`. Returns `404` otherwise. The JSON equivalent is `GET /plans/{id}/report` (OCS, same rule), using the fields in [data-model.md §8](../data-model.md#8-handover-report-derived-not-stored).

## Incoming share re-share (notification action)

| Method & path | Who | Success | Errors |
|---|---|---|---|
| `POST /incoming/{id}/reshare` | The sharer named in `offboarding_incoming.sharer_uid` who still owns or can reshare the node | `200 {shareId}`. Creates a user share to the successor with the leaver's former permissions, capped at what the sharer may grant | `404`, `409 already_resolved`, `400 share_failed` |
| `POST /incoming/{id}/dismiss` | Same sharer | `200` | `404`, `409` |

## Admin settings

| Method & path | Who | Request / Response |
|---|---|---|
| `GET /settings` | Instance admin / offboarding admin (`#[AuthorizedAdminSetting(settings: Admin::class)]`) | `{teamLeadsEnabled: bool, defaultCutoffTime: 'HH:MM', oooTemplate: string}` |
| `PUT /settings` | Same | Partial update; `400` on invalid time or template > 2,000 chars |

## HR connectors (admin)

All are `#[AuthorizedAdminSetting(settings: Admin::class)]` (FR-014, FR-054), and mutations use `#[PasswordConfirmationRequired]`.

| Method & path | Request | Response |
|---|---|---|
| `GET /connectors` | – | `Connector[]` (no secret) |
| `POST /connectors` | `{name, product, fieldMapping?, defaultCallbackUrl?, permittedHosts?: string[], allowInternal?: bool}` | `201 {connector: Connector, secret: string}`. The secret is shown **once** (FR-038) |
| `PUT /connectors/{id}` | Same fields except secret | `200 Connector` |
| `POST /connectors/{id}/rotate` | – | `200 {connector, secret}` (shown once; state unchanged) |
| `POST /connectors/{id}/pause` / `resume` | – | `200 Connector` |
| `DELETE /connectors/{id}` | – | `200` |
| `GET /connectors/{id}/events?limit=&offset=` | – | `HrEventLogEntry[]` (≤ 500, FR-052) |
| `POST /connectors/{id}/test` | `{payload: object}` | `200 HrEventLogEntry` (dry run: mapping + matching only, nothing changed) |
| `POST /connectors/{id}/events/{eventRowId}/confirm` | **Instance admin only** (checked in code, not delegable) | `200 HrEventLogEntry` (`needs_review` → `processed`) |
| `POST /connectors/{id}/events/{eventRowId}/reject` | Instance admin only | `200` |

```ts
interface Connector {
  id: number
  name: string
  product: 'successfactors'|'workday'|'personio'|'bamboohr'|'generic'
  fieldMapping: Record<string, string> & { typeValues?: Record<string, string> }
  state: 'setup'|'live'|'paused'
  eventUrl: string                // absolute URL incl. token (FR-039)
  statusUrlTemplate: string       // …/events/{eventId}
  defaultCallbackUrl: string|null
  permittedHosts: string[]
  allowInternal: boolean
  createdBy: string
  createdAt: number
  secretRotatedAt: number|null
}
interface HrEventLogEntry {
  id: number, eventId: string, type: string, receivedAt: number, sourceIp: string
  payload: string, signatureValid: boolean, dryRun: boolean
  status: 'received'|'processed'|'unmatched'|'duplicate'|'rejected'|'needs_review'
  match: { leaver: 'matched'|'none'|'multiple'|'not_eligible', successor: 'matched'|'none'|'multiple'|'not_eligible' }
  planId: number|null
  lastCallback: { at: number, httpStatus: number, responseExcerpt: string, blockedReason?: string } | null
}
```

## Permission matrix

The server enforces every cell (FR-008…FR-014). "TL" means team lead, i.e. a group admin who can access the leaver, with *Team leads can start offboarding* on.

| Action | Instance admin | Offboarding admin | Delegated account admin | TL | Successor | Leaver | Others |
|---|---|---|---|---|---|---|---|
| Create/edit/cancel, leaver is a regular user | ✓ | ✓ | ✓ | ✓ | only if also TL/admin | ✗ (FR-012) | ✗ |
| Create/edit/cancel, leaver is admin/delegated admin | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| View plan | ✓ | ✓ | if can access leaver | if can access leaver | ✓ | ✓ | creator ✓, else ✗ |
| Retry / close failed; change successor of failed plan | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Personal marks, notes, ZIP | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ (before cutoff) | ✗ |
| See personal names/paths | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ |
| Connectors, delivery log, settings | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Confirm held HR event | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |

## Files integration (DAV)

The preview is an ordinary mount. No new DAV endpoints exist. These are the expected WebDAV behaviours on `/remote.php/dav/files/<successor>/Handover from <Leaver>/…`:

| Operation | Result |
|---|---|
| `PROPFIND` | Lists `Files/` and `Deleted files/`. `oc:permissions` = `RS` / `S` (read + share only) |
| `GET` | Content of non-personal items |
| `PUT`, `MKCOL`, `MOVE`, `COPY` (into the preview), `DELETE`, `PROPPATCH` (tags/favorites excepted), version restore | `403` |
| Any path or file ID inside a personal folder, or a trash item that originated there | `404` |
| Non-successor accessing the path | `404` (no mount) |
