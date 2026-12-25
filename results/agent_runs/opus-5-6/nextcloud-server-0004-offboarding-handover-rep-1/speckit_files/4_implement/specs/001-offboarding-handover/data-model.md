# Data Model: Offboarding and Handover

**Plan**: [plan.md](./plan.md) | **Reasons**: [research.md](./research.md)

Table names are shown without the instance prefix. All tables have an auto-increment `id` unless noted. Times are Unix
timestamps in UTC. Users and groups are referenced by id, without foreign keys, as elsewhere in Nextcloud. Table names
have at most 23 characters, because Oracle derives the sequence of `id` from them, and text that can be empty is nullable,
because Oracle stores an empty text as null.

## Overview

```text
plans 1─* plan_steps       connectors 1─* targets
      1─* personal 1─* paths              1─* events 1─* callbacks
      1─* notes                           1─* event_ids
      1─* grants                          1─* samples
      1─* roles
      1─* transfers
plans *─0..1 connectors
```

## `offboarding_plans`

| Column | Type | Notes |
|---|---|---|
| `leaver_uid`, `successor_uid` | string 64 | must differ |
| `open_key` | string 64, null | leaver uid while open, else `NULL`; **unique** |
| `last_working_day` | string 10 | `YYYY-MM-DD` |
| `cutoff_at` | bigint | computed from day and time in instance time |
| `preview_opens_at` | bigint | creation time plus set-aside window |
| `set_aside_confirmed_at` | bigint, null | |
| `status` | string 16 | see below |
| `source` | string 8 | `manual`, `hr` |
| `connector_id` | bigint, null | last connector that created or updated the plan |
| `creator_uid` | string 64, null | null for HR |
| `authority_type` | string 24 | `instance_admin`, `offboarding_admin`, `user_admin`, `team_lead`, `connector` |
| `authority_id` | string 64, null | uid or connector id of whoever last set the successor |
| `message` | text, null | plain text, at most 2000 characters |
| `failure_code`, `failure_message` | string, null | never contain personal names |
| `closed_reason` | string 32, null | e.g. `cancelled`, `leaver_deleted` |
| `target_file_id` | bigint, null | transferred folder; "files transferred" means a transfer item is `done` |
| `run_token`, `heartbeat_at` | string 32 / bigint, null | current run |
| `reminder_sent_at`, `preview_first_opened_at` | bigint, null | |
| `warnings` | text | JSON list of warning codes |
| `report` | text, null | JSON snapshot, written in step 9 |
| `version` | int | increased on every change |
| `created_at`, `updated_at`, `finished_at` | bigint | |

**Indexes**: unique `open_key`; `(status, cutoff_at)`; `(successor_uid, status)`; `leaver_uid`.

**Validation**: leaver exists; successor exists, is enabled and is not the leaver (FR-010); actor is not the leaver;
the leaver is not the last enabled instance admin; a leaver with administration rights requires an instance admin.

### States

```text
             preview opens              cutoff claimed           all steps done
 scheduled ───────────────► in_handover ──────────► executing ───────────────► completed
     │  └──────────── cutoff claimed ──────────────────▲  │ step failed / interrupted
     │                         │                 retry │  ▼
     └──────► cancelled ◄──────┘                       failed
```

| From | To | Who | Condition |
|---|---|---|---|
| – | `scheduled` | plan manager, HR | no open plan |
| `scheduled` | `in_handover` | leaver, system | confirmed, or `preview_opens_at` reached |
| `scheduled`, `in_handover` | `executing` | system | `cutoff_at` reached; conditional update |
| `scheduled`, `in_handover` | `cancelled` | plan manager, HR, system | conditional update on `version` |
| `executing` | `completed`, `failed` | current run | `run_token` matches |
| `failed` | `executing` | instance or offboarding admin | FR-008 |
| `failed` | `cancelled` | system | only if the leaver's account was deleted |

`cancelled` and `completed` are final. While `failed`, only the successor may change, and only before any item was
transferred.

**When the successor changes**: write the new authority, delete grants, void role confirmations and recompute roles,
refresh mounts of the former successor and helpers, notify both.

**When a plan is cancelled**: delete marks, former paths, notes and grants; clear `open_key`.

## `offboarding_plan_steps`

`plan_id`, `step`, `state` (`pending`, `running`, `done`, `failed`, `skipped`), `attempts`, `started_at`,
`finished_at`, `counts` (JSON), `error_code`. **Unique** `(plan_id, step)`.

Steps in order: `disable`, `precheck`, `delete_personal`, `transfer_files`, `outgoing_shares`, `incoming_shares`,
`roles`, `out_of_office`, `report`. A run starts at the first step that is not `done`. `precheck` is repeated on every
retry until `transfer_files` is done.

## `offboarding_personal`

`plan_id`, `file_id`, `created_at`. **Unique** `(plan_id, file_id)`.

- The item must be a folder in the leaver's own home storage below `files/`, not `files` itself.
- Only the leaver can read or write it, and only while the plan is `scheduled` or `in_handover`.
- Nested marks are allowed. Count and size use the outermost folders only.
- Rows are deleted at the end of `delete_personal`. Count and size are kept in the step's `counts`.

## `offboarding_paths`

`personal_id`, `path` (text, relative to `files/`), `valid_from` (null = always), `valid_until` (null = still valid).
Former paths of marked folders, used to attribute deleted items. Deleted with the mark. Never logged or returned by
any API.

## `offboarding_notes`

`plan_id`, `file_id`, `text` (plain text, at most 4000 characters), `updated_at`. **Unique** `(plan_id, file_id)`.
Written by the leaver on folders they own. Hidden while inside a Personal folder and deleted with it. File ids are
kept by the transfer; if one changes, `transfer_files` updates the note.

## `offboarding_grants`

`plan_id`, `file_id`, `helper_uid`, `granted_by`, `share_id` (set once converted), `created_at`.
**Unique** `(plan_id, file_id, helper_uid)`; index `helper_uid`. Helper is an enabled account other than leaver and
successor. The item is a work file or folder visible in the preview.

## `offboarding_roles`

| Column | Notes |
|---|---|
| `plan_id`, `kind`, `group_id` | `kind` is `member` or `group_admin`; **unique** together |
| `outcome` | `planned`, `granted`, `awaiting`, `confirmed`, `declined`, `excluded`, `not_possible` |
| `decided_by`, `decided_at` | for `confirmed` and `declined` |

`awaiting` → `confirmed` or `declined`. `planned` and `confirmed` → `granted` at cutoff, or at once if the plan is
completed. `excluded` is final and cannot be confirmed (FR-041). Rows are recomputed from the leaver's current groups
at cutoff, keeping decisions for groups that still apply.

## `offboarding_transfers`

Work list and record for steps 4–6.

| Column | Notes |
|---|---|
| `plan_id`, `kind`, `ref` | `kind`: `file`, `outgoing_share`, `reshare`, `incoming_share`, `grant`; `ref`: file, share or grant id; **unique** together |
| `file_id`, `relative_path` | path below the handover folder; never set for personal items |
| `other_uid` | sharer or item owner to be told |
| `permissions` | original permissions of incoming shares |
| `state` | `pending`, `done`, `partial`, `skipped`, `offered`, `reshared` |
| `error_code` | |

Index `(plan_id, kind, state)` and `(other_uid, state)`.

## `offboarding_connectors`

| Column | Notes |
|---|---|
| `public_id` | string 32, random, used in the address; **unique** |
| `name`, `product` | string 128 |
| `state` | `setup`, `live` |
| `paused` | bool; separate from `state`, so resuming never returns a Live connector to Setup |
| `secret` | text, encrypted |
| `mapping` | text, JSON: event field → dotted path; default is the identity |
| `default_callback_url` | string 2000, null; must match an approved destination |
| `capture_until` | bigint, null; at most 60 minutes ahead, only in `setup` |
| `created_by`, `created_at`, `updated_at` | |

`setup` → `live` on the first validly signed event (conditional update); there is no way back. Going Live deletes
samples and ends capture. Deleting a connector deletes its rows in all tables below; its plans continue, and roles based
on its authority then await confirmation.

## `offboarding_targets`

`connector_id`, `origin` (scheme, host, port; normalised), `path_prefix`, `allow_local`, `allow_http`, `approved_by`,
`approved_at`. **Unique** `(connector_id, origin, path_prefix)`. Only an instance admin can set either flag.

## `offboarding_events`

`connector_id`, `event_id` (string 128), `type`, `payload` (text), `signature_ok`, `result` (`received`, `applied`,
`unmatched`, `held`, `ignored`, `rejected`, `test`), `reason`, `plan_id`, `callback_url`, `is_test`, `signed_at`,
`received_at`, `released_by`. Index `(connector_id, received_at)`, `(connector_id, event_id)`, `plan_id`. Trimmed to
the latest 500 per connector; `received`, `held` and events with pending callbacks are kept until settled. Rejected
requests are stored without account lookup.

## `offboarding_event_ids`

`connector_id`, `event_hash` (SHA-256 of the event id), `created_at`. **Unique** `(connector_id, event_hash)`. Never
trimmed. Removed only for `unmatched` events, so that they can be redelivered, and with the connector.

## `offboarding_callbacks`

`event_row_id`, `plan_id`, `url`, `body`, `state` (`pending`, `delivered`, `gave_up`, `refused`), `attempts`,
`next_attempt_at`, `expires_at`, `last_attempt_at`, `response_status`, `response_excerpt` (2 KB). Index
`(state, next_attempt_at)`.

## `offboarding_samples`

`connector_id`, `payload`, `received_at`. At most 10 per connector. Deleted when the connector goes Live, and one day
after capture ends.

## Settings (app config, declared in a config lexicon)

| Key | Default | Changed by |
|---|---|---|
| `team_leads_enabled` | `true` | instance and offboarding admins |
| `default_cutoff_time` | `18:00` | instance and offboarding admins |
| `set_aside_hours` | `24` (0–720) | instance admins only (FR-021) |
| `out_of_office_template` | localised default with `{name}`, `{organisation}`, `{successor}` | instance and offboarding admins |

`set_aside_hours` is not listed in `getAuthorizedAppConfig()` and is checked again in the settings service.

## Retention

| Event | Effect |
|---|---|
| Leaver deleted | open plan is cancelled with a reason; plans and reports about them are removed |
| Successor deleted | open plan gets a warning; completed plans remain |
| Helper deleted | grants removed |
| Group deleted | role rows for it removed from open plans |
