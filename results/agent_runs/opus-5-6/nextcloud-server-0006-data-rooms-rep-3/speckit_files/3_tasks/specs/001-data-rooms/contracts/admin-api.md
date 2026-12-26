# Contract: Administration

Section **Data rooms** (`IIconSection`, ID `datarooms`), OCS base `/ocs/v2.php/apps/datarooms/api/v1/admin`.

| Method and path | Access | Body |
|-----------------|--------|------|
| `GET /settings` | instance or delegated admin | |
| `PUT /settings` | instance or delegated admin, `#[AuthorizedAdminSetting(Admin::class)]` | Any of the keys below except the hosts; unknown keys are refused |
| `PUT /webhook-hosts` | **instance admin only**, `#[PasswordConfirmationRequired]` | `{hosts: ["crm.intern.example:8443"]}` |
| `GET /metrics` | instance or delegated admin | |

## App config keys (`ConfigLexicon`)

| Key | Type | Default | Limits |
|-----|------|---------|--------|
| `create_groups` | array | `[]` = all accounts | Existing group IDs |
| `default_watermark` | string | `{email} · {group} · {datetime}` | Must contain `{email}` and `{datetime}` |
| `default_participant_limit` | int | 25 | 1–1000 |
| `max_groups_per_room` | int | 50 | 1–500 |
| `code_sender_name` | string | empty = instance name | No line breaks |
| `webhook_allowed_hosts` | array | `[]` | `host:port`, exact, no wildcards; port required |
| `max_parallel_renders` | int | 4 | Via `occ` only |

`Admin::getAuthorizedAppConfig()` returns `[]` (research R18). A test asserts that a delegated admin cannot change `webhook_allowed_hosts` through the provisioning API either.

Lower limits apply to new groups and invitations; nobody is removed.

## Metrics

OpenMetrics family `datarooms` and the admin page: rooms created, visitors per room (distribution), time to first page (median, p95), share of rooms with webhook. No names, IDs or addresses.

## Setup checks

Poppler missing; no Office converter; mail not configured; app restricted to groups; per-user encryption keys in use.

## Audit operations

`datarooms.room.create|delete|open|close|transfer`, `datarooms.team.change`, `datarooms.group.create|delete`, `datarooms.grant.change`, `datarooms.participant.invite|change|remove`, `datarooms.nda.change`, `datarooms.webhook.change`, `datarooms.settings.change`. Changes by visitors name the participant's address as actor. Codes, secrets and webhook credentials never appear; webhooks are logged with host and port.
