# Contract: Administration → Data rooms

Admin settings section `datarooms`, delegable to groups (spec FR-054, FR-055). The section and its endpoints exist only while the app is enabled.

## Access

Instance admins and members of groups the section is delegated to (`#[AuthorizedAdminSetting]`). Everyone else: 403 on the endpoints, section not shown.

## Endpoints

Base: `/ocs/v2.php/apps/datarooms/api/v1/settings`

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | All settings |
| PUT | `/` | Update one or more settings; validates each; writes one audit entry per changed setting |

## Settings

| Field | Type | Default | Validation | Effect |
|---|---|---|---|---|
| `creatorGroups` | string[] | `[]` (all accounts) | Existing group IDs | Who sees *Turn into data room* and may create rooms |
| `defaultWatermarkTemplate` | string | `{email} · {group} · {datetime}` | Contains `{email}`; only `{email}`, `{group}`, `{datetime}`, `{room}`; max 255 | Template of new rooms |
| `defaultParticipantLimit` | int | 25 | 1–1000 | Participants per bidder group in new rooms |
| `maxGroupsPerRoom` | int | 50 | 1–500 | Checked when a group is created |
| `codeSenderName` | string | instance name | Max 100, no line breaks | Sender name of sign-in code emails |
| `webhookInternalDestinations` | string[] | `[]` | Each `host` or `host:port`; no scheme, path or wildcard | Internal destinations room webhooks may call, also over `http` |

Lowering a limit below current use keeps existing groups and participants and blocks new ones.

## Audit

Each change dispatches an audit event `datarooms.settings.changed` with the acting user, the setting, the old and the new value. Room-level audit operations (FR-056) follow the form `datarooms.<entity>.<action>`:

`room.created`, `room.deleted`, `room.opened`, `room.closed`, `room.owner_changed`, `team.added`, `team.changed`, `team.removed`, `group.created`, `group.deleted`, `grant.changed`, `participant.invited`, `participant.role_changed`, `participant.removed`, `nda.replaced`, `webhook.changed`.

Each carries the acting account or, for lead actions, the lead's email address. Secrets, codes and NDA text are never included.

## Setup checks

Shown in the admin overview while the app is enabled:

- background jobs are not run by cron or a worker (sign-in codes and webhooks would be delayed);
- no mail server configured;
- Imagick or its PDF support is missing (PDFs show as file cards);
- no provider converts Office documents to PDF (Office documents show as file cards).
