# Contract: OCS API

Base: `/ocs/v2.php/apps/offboarding/api/v1`. Session or app-password authentication, standard OCS envelope. Implemented with OpenAPI attributes; `apps/offboarding/openapi.json` is generated and becomes the detailed reference. HR endpoints are in [hr-connector-api.md](hr-connector-api.md).

## General rules

- `404` is returned alike for a missing account, a missing plan and missing permission (FR-007).
- **PC** marks endpoints that need password confirmation.
- Changes to a plan send `revision`. A stale value returns `409` with the current plan.
- Errors contain `{ "code": string, "message": string }`. Messages are translated and never name personal items.

## Plans

| Method and path | Who | Purpose |
|---|---|---|
| `GET /plans?role=&status=&limit=&offset=` | Signed in | Plans the person may see |
| `GET /plans/{id}` | FR-004 | One plan, reduced to the viewer's role |
| `GET /leavers/{uid}/plan` | May manage the leaver | Open plan, for the Accounts dialog |
| `GET /leavers/{uid}/checks?successor=` | May manage the leaver | Warnings: successor also leaving, no link sharing, encryption, space |
| `POST /plans` **PC** | FR-001 | Create |
| `PUT /plans/{id}` **PC** | FR-001, FR-013 | Change successor, date, time or message |
| `DELETE /plans/{id}` **PC** | FR-001 | Cancel |
| `POST /plans/{id}/retry` **PC** | Instance or offboarding admin | Retry from the failed step |
| `GET /successors?leaver=&search=` | May manage the leaver | Search; returns `uid`, `displayName`, and `email` if visible to the searcher |

`POST /plans` body:

| Field | Rules |
|---|---|
| `leaver`, `successor` | UIDs |
| `lastWorkingDay` | `YYYY-MM-DD` |
| `cutoffTime` | Optional `HH:MM` |
| `message` | Optional, at most 1000 characters |
| `confirmImmediate` | Must be `true` if the day is today or earlier |

| Status | Code | Meaning |
|---|---|---|
| `201` | | Created |
| `400` | `successor_invalid`, `date_invalid`, `message_too_long` | |
| `409` | `open_plan_exists` | Includes the open plan; the client confirms, then uses `PUT` |
| `409` | `cutoff_started` | Too late to change or cancel |
| `412` | `immediate_unconfirmed` | Ask for confirmation, then repeat |
| `422` | `last_admin` | Leaver is the last enabled instance admin |

`PUT` uses the same codes. It also accepts `confirmHrOverwrite`; without it an HR plan returns `412 hr_controlled`.

### Plan object

| Field | Visible to |
|---|---|
| `id`, `status`, `revision`, `leaver`, `successor`, `lastWorkingDay`, `cutoffAt`, `source` | All viewers |
| `message` | Leaver, managers |
| `createdBy`, `successorSetBy`, `connectorName`, `steps` | Managers, creator |
| `reviewEndsAt`, `reviewConfirmedAt` | Leaver, successor, managers |
| `personal: { count, size, share }` | All viewers (FR-030); never names or paths |
| `can: { change, cancel, retry, replaceSuccessor }` | All viewers, calculated for them |

## Leaver only

All return `404` for anyone else, including instance admins, and `409 cutoff_started` afterwards.

| Method and path | Purpose |
|---|---|
| `GET /me/plan` | Own open plan |
| `POST /me/plan/review` | Confirm the review |
| `GET /me/plan/marks` | Marked folders with current path and size |
| `POST /me/plan/marks` `{ fileId, confirmDeletion: true }` | Mark. `409 has_shares` lists the shares to remove |
| `DELETE /me/plan/marks/{fileId}` | Unmark |
| `PUT /me/plan/notes/{fileId}` `{ content }` | Add or edit a note |
| `DELETE /me/plan/notes/{fileId}` | Remove a note |

The ZIP is a normal page route, `GET /apps/offboarding/personal.zip`, always in ZIP format.

## Successor only

| Method and path | Purpose |
|---|---|
| `GET /plans/{id}/notes/{fileId}` | Read a note, also after cutoff |
| `GET /plans/{id}/grants?fileId=` | Colleagues with access |
| `POST /plans/{id}/grants` `{ fileId, recipient }` | Share read-only |
| `DELETE /plans/{id}/grants/{grantId}` | Stop sharing |

Hidden, foreign and unknown file IDs return the same `404`. Recipients are found with the server's existing sharee search, limited to accounts.

## Sharers

| Method and path | Purpose |
|---|---|
| `GET /sharer-items` | Own open items, with leaver and successor |
| `POST /sharer-items/{itemId}/reshare` | Re-share with the successor under current rights |
| `POST /sharer-items/{itemId}/dismiss` | Do nothing |

## Report

| Method and path | Who | Purpose |
|---|---|---|
| `GET /plans/{id}/report` | FR-047 | JSON; withheld group names only for administrators |
| `GET /apps/offboarding/plans/{id}/report.pdf` (page route) | FR-047 | PDF download |
| `POST /plans/{id}/withheld/{itemId}/grant` **PC** | Existing group rights (research R12) | Grant one withheld group |

## Administration

`#[AuthorizedAdminSetting(Admin::class)]`: instance and offboarding admins, unless noted.

| Method and path | Purpose |
|---|---|
| `GET /settings`, `PUT /settings` **PC** | `teamLeadsEnabled` and `reviewWindowHours` only by instance admins |
| `GET /connectors`, `GET /connectors/{id}` | Without secret |
| `POST /connectors` **PC** | Returns `secret` once |
| `PUT /connectors/{id}` **PC** | Name, product, mapping, default callback |
| `POST /connectors/{id}/rotate` **PC** | Returns the new `secret` once |
| `POST /connectors/{id}/pause`, `/resume` **PC** | |
| `DELETE /connectors/{id}` **PC** | |
| `POST /connectors/{id}/destinations` **PC** | Internal or `http` destinations start as `pending` |
| `POST /connectors/{id}/destinations/{destId}/approve` **PC** | Instance admin only |
| `DELETE /connectors/{id}/destinations/{destId}` **PC** | |
| `POST /connectors/{id}/test` | Test event; never affects a plan |
| `GET /connectors/{id}/deliveries?limit=&offset=` | Delivery log |
| `GET /attention` | Held and unmatched events |
| `POST /attention/{eventId}/confirm`, `/dismiss` **PC** | Events for `admin` members: instance admin only |
