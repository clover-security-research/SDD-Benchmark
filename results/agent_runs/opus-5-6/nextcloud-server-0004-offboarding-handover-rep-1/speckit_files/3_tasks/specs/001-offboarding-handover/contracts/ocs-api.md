# Contract: Internal OCS API

Used by the web interface. Base: `/ocs/v2.php/apps/offboarding/api/v1`. Described in `apps/offboarding/openapi.json`,
generated from the controllers with `composer run openapi` (never edited by hand).

**Conventions**

- 🔑 = `#[PasswordConfirmationRequired]`.
- A plan the caller may not see answers `404`, exactly like one that does not exist.
- Changes send the `version` last read. A stale version or a started cutoff gives `409` with `error` `stale` or `too_late`.
- *Manager* is a plan manager under FR-006, *Admin* an instance or offboarding admin. The administrator-leaver rule applies on top.
- Controllers that serve non-admins use `#[NoAdminRequired]`; the service checks the caller before doing anything.

## Plans

| Method and path | Who | Purpose |
|---|---|---|
| `GET /plans?status=&cursor=` | any | plans visible to the caller |
| `GET /plans/{id}` | visible | details, fields by role (below) |
| `GET /candidates/{leaverUid}` | Manager | may a plan be started; existing plan; warnings; default time |
| `GET /successors?search=&cursor=` | may start a plan | enabled accounts: id, display name, *Me* first |
| `POST /plans` 🔑 | Manager | create; `409 exists` with the open plan |
| `PUT /plans/{id}` 🔑 | Manager | change date, time, successor, message |
| `DELETE /plans/{id}` 🔑 | Manager | cancel |
| `POST /plans/{id}/retry` 🔑 | Admin | retry, optional `successor` if nothing was transferred |
| `PUT /plans/{id}/roles/{roleId}` 🔑 | instance or user admin | `{"decision": "confirm"\|"decline"}` |
| `GET /plans/{id}/report` | creator, successor, Admin | report data; the web page makes the PDF |

`POST /plans` body: `leaver`, `successor`, `lastWorkingDay`, optional `cutoffTime` (`HH:MM`), `message`, and
`confirmImmediate`. If cutoff would start at once and `confirmImmediate` is not true: `422 immediate_cutoff`.

**Fields by role**

| Field | Leaver | Successor | Manager, creator | Admin |
|---|---|---|---|---|
| leaver, successor, date, status | ✓ | ✓ | ✓ | ✓ |
| message | ✓ | – | ✓ | ✓ |
| number and size of Personal folders | ✓ | ✓ | ✓ | ✓ |
| names of Personal folders | ✓ | – | – | – |
| roles, steps, failure | – | – | ✓ | ✓ |
| warnings | – | – | ✓ | ✓ |

## Leaver (`/me`)

Always acts on the caller's own open plan; `404` if there is none.

| Method and path | Purpose |
|---|---|
| `GET /me` | plan, summary of what is handed over, marks, notes, withheld deleted items |
| `POST /me/personal` `{fileId}` · `DELETE /me/personal/{fileId}` | mark, unmark; the answer includes `sharesEnding` |
| `POST /me/confirm` | personal folders are set aside; opens the preview |
| `GET /me/personal.zip` | streamed ZIP (plain route `/apps/offboarding/me/personal.zip`) |
| `PUT /me/notes/{fileId}` `{text}` · `DELETE /me/notes/{fileId}` | notes |

Marks after cutoff has started: `409 too_late`. Invalid folder: `422 not_markable`.

## Successor

| Method and path | Purpose |
|---|---|
| `GET /notes/{fileId}` | note on a folder in the preview or the transferred folder; `404` if none or personal |
| `GET /plans/{id}/grants` · `POST` `{fileId, helper}` · `DELETE /plans/{id}/grants/{grantId}` | helpers, successor only |

## Sharers

| Method and path | Purpose |
|---|---|
| `POST /reshare-offers/{planId}` | re-share the caller's own offered items with the successor; answers a result per item |

Only items whose sharer is the caller are considered. Repeating is harmless.

## Administration

`#[AuthorizedAdminSetting(settings: Admin::class)]` on all.

| Method and path | Purpose |
|---|---|
| `GET /settings` · `PUT /settings` 🔑 | settings; `setAsideHours` by instance admins only |
| `GET /connectors` · `POST` 🔑 | list; create (answer contains the secret, once) |
| `GET`, `PUT` 🔑, `DELETE` 🔑 `/connectors/{id}` | read, change, delete; the secret is never returned |
| `POST /connectors/{id}/pause`, `/resume`, `/rotate-secret` 🔑 | rotation answers the new secret, once |
| `POST /connectors/{id}/capture` 🔑 · `GET /connectors/{id}/samples` | mapping capture |
| `POST /connectors/{id}/destinations` 🔑 · `DELETE …/{destinationId}` 🔑 | `allowLocal`, `allowHttp` by instance admins only |
| `POST /connectors/{id}/test` 🔑 | test event |
| `GET /connectors/{id}/events` | delivery log |
| `POST /events/{id}/release` 🔑 | release a held event, instance admins only |
