# Contract: Administration, Commands and Audit

## Settings API

OCS base: `/ocs/v2.php/apps/data_rooms/api/v1/admin`

| Method and path | Who | Content |
|---|---|---|
| `GET /settings` | Instance admin or delegated | All delegated settings; approved hosts only for instance admins |
| `PUT /settings` | Instance admin or delegated | Keys marked "Delegated" in the [data model](../data-model.md#instance-settings); any other key is 400 |
| `PUT /webhook-hosts` | Instance admin only | `hosts`: `host` or `host:port`, no wildcards or address ranges |
| `GET /stats` | Instance admin or delegated | Rooms by state, visitors per room (median, maximum), time to first page (median, 95th percentile), share of rooms with a webhook |

Writes need password confirmation. `IDelegatedSettings::getAuthorizedAppConfig()` returns an empty list (research R22).

## Commands

| Command | Purpose |
|---|---|
| `occ data_rooms:list` | Rooms with owner, folder id and state |
| `occ data_rooms:end <uid> [--release]` | End a room for the folder owner, for example for team folders |
| `occ data_rooms:stats [--output=json]` | Same figures as `GET /stats` |

## Setup check

Warns if Imagick lacks PDF support, no Office converter is available, or FreeType is missing.

## Audit log

Events are sent as `CriticalActionPerformedEvent` with the operation below. Each has the acting account, or the visitor's email for actions by leads, and the room uid and name. Secrets, codes and tokens never appear.

| Operation | Further details |
|---|---|
| `data_rooms.room.created`, `.deleted`, `.opened`, `.closed` | Folder id; reason for closing |
| `data_rooms.room.ended`, `.released` | By the folder owner or a command |
| `data_rooms.owner.changed` | Old and new owner; whether automatic |
| `data_rooms.member.added`, `.changed`, `.removed` | Account, role |
| `data_rooms.group.created`, `.deleted` | Group |
| `data_rooms.grant.changed` | Group, folder, old and new level |
| `data_rooms.nda.replaced` | Version |
| `data_rooms.participant.invited`, `.changed`, `.removed` | Email, group, role |
| `data_rooms.webhook.changed`, `.removed` | Address without query string; whether a secret is set |
| `data_rooms.setting.changed` | Key, old and new value |
