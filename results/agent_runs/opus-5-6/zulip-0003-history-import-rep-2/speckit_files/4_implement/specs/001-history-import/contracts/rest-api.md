# Contract: REST API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Endpoints use Zulip's usual conventions (`rest_path`, `typed_endpoint`, `/api/v1` and `/json`). Document them in `zerver/openapi/zulip.yaml`, with a changelog entry from `tools/create-api-changelog`.

## Who can do what

| Action | Owner | Import manager | Others |
|---|---|---|---|
| List and view imports | Yes | Yes, all in the organization | No |
| Create | Yes | Yes | No |
| Change, submit | Any import | Own imports | No |
| Decide a merge into a private channel | If they can add subscribers there | Same | No |
| Approve, decline, approve role increases | Yes | No | No |
| Cancel | Any, until it starts | Own, before approval | No |
| Find a message's import | Yes | No | No |

- Bots and guests are always refused.
- An import in another organization returns the same error as one that does not exist: `Invalid history import ID`.
- If the feature is unavailable, every endpoint returns `HISTORY_IMPORT_UNAVAILABLE`.

## Endpoints

### `GET /history_imports`

Lists the organization's imports, newest first. Returns `history_imports`: an array of [import objects](#import-object).

### `POST /history_imports`

Creates an import in `setup`.

| Parameter | Notes |
|---|---|
| `source` | `slack`, `mattermost` or `microsoft_teams` |
| `credentials` | Slack: `{bot_token}`. Teams: `{tenant_id, client_id, client_secret}`. Omit for Mattermost |
| `archive_url` | Optional `https` link. For an upload, create the import first, then upload |

Returns `id`. The preview starts once the archive and credentials are present.

### Uploading an archive

Uses the existing tus endpoint with `history_import_id` in the upload metadata. The `pre-create` and `pre-finish` hooks require a signed-in user who may change that import, a status before `running`, and a size within the server's import limit. Finishing an upload replaces any earlier archive and starts a new preview. The response contains no URL for the file.

### `GET /history_imports/{id}`

Returns one import object, including `preview` or `result` when available.

### `GET /history_imports/{id}/people` and `GET /history_imports/{id}/channels`

Paginated preview details (`after`, `limit` up to 500). `people` accepts `filter=role_increase|new_active|new_deactivated|matched`; `channels` accepts `filter=needs_decision|merge|create|excluded`. Responses have `people` or `channels`, and `next_after` to pass as `after`, or null at the end.

Person:

```json
{
  "source_id": "U024BE7LH",
  "name": "Amara Osei",
  "email": null,
  "user_id": null,
  "account": "existing",
  "current_role": 400,
  "proposed_role": 100,
  "needs_role_approval": true,
  "role_increase_approved": false,
  "reason": null
}
```

`email` and `user_id` are null unless the viewer may see that account's email address. Otherwise `name` is the source name.

Channel:

```json
{
  "source_id": "C061EG9SL",
  "name": "deals",
  "is_private": true,
  "estimated_messages": 18200,
  "excluded": false,
  "match": {"stream_id": 41, "privacy": "public"},
  "needs_decision": true,
  "can_decide": true,
  "merge_approved": false,
  "will_merge": false,
  "final_name": "deals (Slack)",
  "access_gained": {
    "to_imported_history": {"everyone_in_organization": true, "user_count": 212},
    "to_existing_history": {"user_ids": [], "new_account_names": [], "user_count": 0}
  }
}
```

If the viewer cannot see the matching channel, `match` and `access_gained` are null, `can_decide` is false, and only `final_name` shows that it will be renamed.

### `PATCH /history_imports/{id}`

Allowed before the run starts. Send only what changes.

| Parameter | Effect on approval |
|---|---|
| `scheduled_for` (UTC timestamp, or null for as soon as approved) | Kept |
| `archive_url`, `credentials` | Kept if the archive is the same; otherwise withdrawn and a new preview is built |
| `excluded_source_channel_ids` | Withdrawn |
| `merge_decisions`: `[{source_id, merge}]` | Withdrawn |

While a run is paused, only `archive_url` and `credentials` are accepted, and a different archive is refused.

The archive is checked in the background. The import shows `archive_check: "pending"` until it is done, and cannot start meanwhile.

### `POST /history_imports/{id}/submit`

| Parameter | Notes |
|---|---|
| `plan_hash` | The one displayed |
| `approved_role_increases` | Owners only: source IDs whose increase is approved |

A non-owner's submission moves to `awaiting_approval` and messages every owner. An owner's moves to `approved`.

### `POST /history_imports/{id}/approve`

Same parameters as `submit`. People not listed keep their role, or are created as Member (or Guest).

### `POST /history_imports/{id}/decline` and `POST /history_imports/{id}/cancel`

No parameters.

### `GET /messages/{message_id}/history_import`

Owners only, and only for messages they can access. Returns `history_import: {id, source, created_by, approved_by, date_started}`, or null if the message was not imported.

## Import object

```json
{
  "id": 7,
  "source": "slack",
  "source_workspace_name": "Northwind",
  "status": "awaiting_approval",
  "status_reason": null,
  "archive": {"kind": "link", "file_name": null, "size_bytes": 126701535232},
  "archive_check": "ok",
  "has_credentials": true,
  "created_by": 12,
  "submitted_by": 12,
  "approved_by": null,
  "date_created": 1798156800,
  "scheduled_for": 1798848000,
  "date_started": null,
  "date_finished": null,
  "plan_hash": "9f2c…",
  "phase": null,
  "progress": null,
  "preview": {
    "channels_created": 140,
    "channels_merged": 58,
    "people_matched": 310,
    "accounts_created_active": 1890,
    "accounts_created_deactivated": 100,
    "role_increases": 6,
    "decisions_needed": 4,
    "estimated_messages": 3100000,
    "files": 410000,
    "date_range": [1420070400, 1797984000],
    "file_hosts": [{"host": "files.slack.com", "allowed": true}],
    "warnings": [{"code": "retention", "days": 365, "estimated_messages": 900000}]
  },
  "result": null
}
```

- Links, credentials and storage paths are never returned, to anyone.
- `status_reason` is a code for a paused, blocked or failed import.
- `phase` is `downloading_archive`, `converting`, `downloading_files` or `writing`; `progress` is `{done, total}`.
- `result` has the counts in FR-052, `skipped` effects as `{code, name, count}`, and the first 100 `failed_files` as `{file_name, host, reason}`, with a total.
- Warning codes: `licenses_short`, `licenses_added`, `outside_signup_restrictions`, `retention`, `previously_imported`, `message_visibility_limit`.

## Error codes

| Code | When |
|---|---|
| `HISTORY_IMPORT_UNAVAILABLE` | Turned off, not enabled for this organization, or no outgoing proxy |
| `HISTORY_IMPORT_INVALID_STATE` | Not allowed in the current status |
| `HISTORY_IMPORT_PLAN_CHANGED` | `plan_hash` is out of date |
| `HISTORY_IMPORT_LINK_UNUSABLE` | The link is refused without contacting it. Includes `reason`: `not_https` or `invalid` |

Archives and links are only read in the background, so their other problems are never the response to a request. They are in `status_reason` of the import: `archive_corrupt`, `archive_encrypted`, `archive_wrong_type`, `archive_wrong_source`, `archive_unsafe`, `archive_too_large`, `link_no_range_support`, `link_expired`, `link_unreachable` or `link_not_allowed`. *(Changed during implementation: checking while the request waits would be slow, and its timing would reveal what is at an address.)*

A link to a disallowed address always gives `not_allowed`, with no detail about what is there.

## Changes to existing API

| Where | Change |
|---|---|
| Message objects | New `timestamp_us` |
| `POST /register`, `realm` events | New `realm_message_ordering` (`id` or `sent_time`), `realm_can_import_history_group`, `realm_history_import_available` |
| `PATCH /realm` | Accepts `can_import_history_group`; owners only |
| `GET /messages`, `POST /messages/flags/narrow` | In `sent_time` organizations, results and anchors follow sent time, then ID. Continue paging from the first or last message *returned*, not the lowest or highest ID |
| `GET /users/me/{stream_id}/topics`, recent direct messages in `POST /register` | In `sent_time` organizations, `max_id` is the latest message by sent time. New `max_timestamp_us` |

New event, sent to owners and import managers when an import changes:

```json
{"type": "history_imports", "op": "update", "history_import": {}}
```

It carries only the import object, not people or channels. Progress events are limited to one every 5 seconds per import.
