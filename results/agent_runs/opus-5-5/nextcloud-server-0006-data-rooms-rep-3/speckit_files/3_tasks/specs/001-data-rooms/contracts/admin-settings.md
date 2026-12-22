# Contract: Administration → Data rooms

Section `OCA\DataRooms\Settings\AdminSection` (id `datarooms`), form `OCA\DataRooms\Settings\Admin`;
both registered in `info.xml` as `<admin>`/`<admin-section>` and `<admin-delegation>` /
`<admin-delegation-section>` so delegated admins can be given the section (FR-048).

## API

`/ocs/v2.php/apps/datarooms/api/v1/admin/settings` — `#[AuthorizedAdminSetting(settings: Admin::class)]`

| Method | Body | Response |
|---|---|---|
| `GET` | — | `DataRoomsAdminSettings` |
| `PUT` | partial `DataRoomsAdminSettings` | `200` updated settings; each changed key dispatches `CriticalActionPerformedEvent` (FR-048) |

`DataRoomsAdminSettings`:

| Key | Type | Default | Validation |
|---|---|---|---|
| `createGroups` | string[] (group ids) | `[]` = all accounts | existing groups |
| `defaultWatermark` | string | `{email} · {group} · {datetime}` | 1–255 chars, plain text |
| `defaultParticipantLimit` | int | 25 | 1 ≤ x ≤ `maxParticipantLimit` |
| `maxParticipantLimit` | int | 100 | ≥ default |
| `maxGroupsPerRoom` | int | 50 | 1–500 |
| `mailSenderName` | string | instance name (theming) | ≤ 255 |
| `webhookLocalAllowlist` | string[] hostnames/IPs | `[]` | valid host syntax |

## App enablement

`core/shipped.json` lists `datarooms` in `shippedApps` only, so the app is disabled after install
(US7-1). When disabled, no Files action, navigation entry, routes or jobs are registered.

## Capability / initial state

Authenticated pages receive initial state `datarooms.canCreate` (user in `createGroups` or list empty).
The Files action is not shown when false, and `POST /rooms` refuses (US7-2).
