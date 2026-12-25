# Contract: Authorization

Applies to every route of the app. Checks run on the server before the action. See [research.md](../research.md) R3–R5.

## Identities

| Identity | Established by | Reaches |
|---|---|---|
| Deal-team member | Nextcloud login + row in `dataroom_members` + account enabled | [internal API](./internal-api.md) |
| Folder owner | Nextcloud login + `folder_owner_uid`, or team folder manager | room existence, close, delete |
| Visitor | room session cookie | [visitor API](./visitor-api.md) |
| Admin / delegated admin | `#[AuthorizedAdminSetting]` | settings only, no room content |

An account and a visitor session in the same browser are never combined. Internal routes ignore the visitor cookie; visitor routes ignore the login.

## Internal routes

Each action declares one of `#[RoomRole(admin|editor|viewer|owner)]`, `#[RoomRole(admin, orFolderOwner: true)]` or `#[NoRoomRole]` (create, list own rooms). `RoomRoleMiddleware` refuses actions without a declaration.

| Situation | Answer |
|---|---|
| Room missing, or caller has no role in it | `404 {"error":"not_found"}` (identical) |
| Role too low | `403 {"error":"forbidden"}` |

Instance admins without a role get `404`.

## Visitor routes

Each action declares `#[VisitorStage(...)]`:

| Stage | Allowed for |
|---|---|
| `public` | anyone with the address: sign-in page, request and verify code |
| `signed_in` | after a valid code: choose group, sign out |
| `group_chosen` | read and accept the NDA |
| `content` | NDA accepted, folder available: everything else |
| `lead` | `content` and current role `lead`, read from the database for each request |

An action without a declaration answers `404`. A route parameter never names the bidder group; it comes from the session.

| Situation | Status and body |
|---|---|
| Unknown room token, sharing disabled | `404 {"error":"not_found"}` |
| Room not open | `403 {"error":"closed"}` or `{"error":"not_open"}` |
| No valid session | `401 {"error":"sign_in"}` |
| Group not chosen | `403 {"error":"choose_group"}` |
| Current NDA not accepted | `403 {"error":"nda"}` |
| Folder missing or overlap | `503 {"error":"unavailable"}` |
| Item ungranted, invented, or in another room | `404 {"error":"not_found"}`, same bytes and headers except `X-Request-Id` and nonces |
| Member calls a team route | `404 {"error":"not_found"}` |
| *View* grant, download requested | `403 {"error":"no_download"}` |

HTML requests show the matching page instead of JSON. The closed page names the room only for a visitor who had a valid session.

## Preview as group

`/preview/{groupId}` routes of the internal API need room admin. They build the same `RoomViewer` as a visitor of that group (same tree, ids, grants, numbers, download rules) with the admin's identity for watermarks, and with recording and webhooks off. They work in Draft, Open and Closed.
