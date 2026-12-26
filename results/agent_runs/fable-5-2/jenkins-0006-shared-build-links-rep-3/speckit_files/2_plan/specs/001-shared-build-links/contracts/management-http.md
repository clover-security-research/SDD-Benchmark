# Contract: Management HTTP interface (signed-in users)

All paths are relative to the Jenkins root URL. Every state-changing method is POST-only and subject to the normal crumb / API-token rules. Every method first requires a real signed-in user; `anonymous` and `SYSTEM` are refused with 403 whatever permissions they hold. When the feature is unavailable or disabled these endpoints return 404 (revocation and the settings page remain available to administrators while disabled).

"Create permission" = signed-in user with `Item.READ` on the job (plus `Run.SHARE` when restriction is on), sharing allowed for the job, feature enabled.

## Build: `job/<job>/<n>/share/`

| Method | Path | Who | Behaviour |
|---|---|---|---|
| GET | `share/` | create permission | Page with the build's live links (label, sections, sharer, expiry, views, downloads used, delivery failure). Destinations shown only to the sharer, `Item.CONFIGURE` holders and administrators. Never shows a link address. |
| GET | `share/dialog` | create permission | Dialog content: each section with enabled/disabled state and one-line reason, lifetime choices capped by the maximum, download limits, changeable-parameter candidates, delivery options actually available, the caller's own recent webhook addresses. |
| POST | `share/create` | create permission | Fields below. `200` JSON `{"reference": "…", "url": "<base>share/<id>/", "expiresAt": "…"}` — the only response that ever contains the address. `400` with a field error list on validation failure; `403` when a requested section is not permitted to the caller. |
| POST | `share/testDelivery` | create permission | Field `webhook`. Posts a sample message. `200` JSON `{"status": 200, "body": "<first 1,000 characters, text>"}`; `400` when the destination is not allowed (no connection made); `429` after 10 tests in a minute. |
| POST | `share/link/<reference>/revoke` | sharer of that link, or `Item.CONFIGURE`, or administrator | Irreversible. Records who and when. |
| POST | `share/link/<reference>/extend` | sharer of that link only | Field `days` or `expires`. Re-validates every section on the link against the sharer's current permissions; refreshes the related scope. `403` if any section can no longer be granted. |
| POST | `share/link/<reference>/shareAgain` | create permission | Same fields as create except sections/limits default to the source link's; validated as a new link for the caller. Returns the same JSON as create. |
| GET | `share/api/json` | create permission | The list as JSON; same visibility rules; no ids or addresses. |

### Create fields (form-encoded or the standard `json` form parameter)

| Field | Required | Rules |
|---|---|---|
| `label` | yes | 1–100 characters |
| `sections` | no | Any of `console`, `tests`, `artifacts`, `related`, `rerun`; each must be available, applicable and permitted to the caller |
| `days` or `expires` | yes (one) | `days` ≥ 1; `expires` an ISO date; both must fall within the maximum lifetime |
| `downloadLimit` | no | 1, 3, 5 or 10; requires `artifacts` |
| `changeableParameters` | no | Names of text/choice parameters; requires `rerun` |
| `emails` | no | At most 10 addresses; only when email delivery is available |
| `webhook` | no | Must be an allowed chat destination; only when chat delivery is on |
| `sendWhenFinished` | no | Only when the build is running |

Unknown fields are ignored. A request that fails any rule creates nothing and contacts nothing.

## Job: `job/<job>/shared-links/` — requires `Item.CONFIGURE`

| Method | Path | Behaviour |
|---|---|---|
| GET | `shared-links/` | Tab listing every live link of the job (build, label, sections, sharer, expiry, delivery state) with Revoke, and the "Allow sharing builds of this job" switch. |
| POST | `shared-links/setSharingAllowed` | Field `allowed`. Takes effect on the next holder request. |
| POST | `shared-links/revoke` | Field `reference` (repeatable). |

The same page and methods exist on any folder (`<folder>/shared-links/`), covering every job beneath it.

## Controller: `manage/shared-build-links/` — requires `Jenkins.ADMINISTER`

| Method | Path | Behaviour |
|---|---|---|
| GET | `shared-build-links/` | Settings and the table of all links. Query filters: `job`, `sharer`, `expiresBefore`, `state` (`live` default, `all`). |
| POST | `shared-build-links/configSubmit` | Saves settings ([data-model.md](../data-model.md)). Lowering the maximum lifetime clamps live links before the response is sent. |
| POST | `shared-build-links/revoke` | Field `reference` (repeatable) — bulk revoke. |

## What lists and JSON may contain

Reference, job, build number, label, sections, sharer, created/expiry times, views, downloads used/limit, runs used, revocation (who, when), delivery type/status and — for permitted viewers — destination (webhook as host only unless the viewer entered it). Never: the id, its hash, or the link address.
