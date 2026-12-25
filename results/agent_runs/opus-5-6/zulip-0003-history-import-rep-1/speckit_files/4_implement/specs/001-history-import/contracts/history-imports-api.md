# Contract: History import endpoints

Registered with `rest_path` (available under `/json` and `/api/v1`), and documented in `zulip.yaml`. All inputs use `typed_endpoint`.

## Common rules

- Every request checks, in order: the feature is on; the caller is an owner, or a non-guest member of `can_import_history_group`; the import belongs to the caller's organization; the caller may perform the action. A caller who fails the first two gets the same generic error whether or not an import exists.
- Secrets are write-only.
- An action not valid in the current state returns `HISTORY_IMPORT_WRONG_STATE` with the current `status` and, where relevant, who decided. A digest mismatch returns `HISTORY_IMPORT_PREVIEW_CHANGED`.

| Method and path | Who | Purpose |
|---|---|---|
| `GET /history_imports` | managers | list |
| `POST /history_imports` | managers | create: `source` |
| `GET /history_imports/{id}` | managers | details |
| `PATCH /history_imports/{id}` | own, or owner | change setup or schedule |
| `POST /history_imports/{id}/submit` | own, or owner | submit; for owners, confirm and approve |
| `POST /history_imports/{id}/approve` | owners | approve |
| `POST /history_imports/{id}/decline` | owners | decline |
| `POST /history_imports/{id}/cancel` | own until approved; owners until started | cancel |
| `POST /history_imports/{id}/resume` | own, or owner | resume a failed run |
| `GET /history_imports/{id}/files` | own, or owner | paginated files not imported |
| `GET /history_imports/messages/{message_id}` | owners | was this message imported? |

## `PATCH /history_imports/{id}`

| Parameter | Allowed | Notes |
|---|---|---|
| `archive_url` | until started; also `failed` | `https` only |
| `credentials` | until started; also `failed` | Slack: `bot_token`. Teams: `tenant_id`, `client_id`, `client_secret` |
| `excluded_channel_ids` | before submitting | source channel IDs; rebuilds the preview |
| `scheduled_for` | until started | timestamp or null; owners are notified if already approved |

The response states whether the archive was recognized as the same and whether approval was kept.

## `submit` and `approve`

| Parameter | Notes |
|---|---|
| `preview_digest` | required; the preview the person was shown |
| `confirmed_private_merges` | source channel IDs; each requires that the caller may add subscribers to the target channel |

Both are refused if there is a blocking warning. Approving after the scheduled time returns `starts_immediately: true`; the page shows this before confirmation, from `scheduled_for`.

## `GET /history_imports/{id}`

For the import's manager and owners:

```json
{
  "id": 12, "source": "slack", "status": "awaiting_approval", "status_reason": null,
  "import_manager_id": 9, "approver_id": null, "scheduled_for": 1806300000,
  "archive": {"kind": "link", "host": "exports.example.com", "expires_at": 1806200000},
  "has_credentials": true, "phase": null, "progress": null,
  "preview": {
    "digest": "…",
    "counts": {"channels_created": 40, "channels_merged": 6, "channels_separate": 2,
               "people_matched": 80, "accounts_active": 12, "accounts_deactivated": 7,
               "messages_estimate": 120000, "files": 4100, "file_bytes": 9000000000,
               "guests_gaining_access": 3},
    "date_range": {"start": 1600000000, "end": 1806000000},
    "role_changes": [{"user_id": 31, "full_name": "…", "current_role": 400, "new_role": 200}],
    "privileged_new_accounts": [{"full_name": "…", "email": "…", "role": 200}],
    "channels": [{"source_channel_id": "C1", "source_name": "layoffs", "action": "separate",
                  "reason": "private_into_public", "result_name": "layoffs (imported from Slack)"}],
    "private_merges": [{"source_channel_id": "C2", "stream_id": 55, "can_confirm": true,
                        "user_ids_gaining_access": [31], "existing_history_visible": false}],
    "warnings": [{"code": "retention", "blocking": false, "details": {}}]
  },
  "completion_summary": null
}
```

- **Hidden private channels**: if the viewer cannot see metadata of a matching private channel, it does not appear in `private_merges`. The channel entry has `action: "separate"` and `reason: "name_unavailable"`, with no other information. Counts are adjusted to match.
- **Other managers' imports**: a non-owner sees only `id`, `source`, `status`, `import_manager_id`, `phase` and dates.
- **Emails** follow the viewer's normal access to email addresses, except in `privileged_new_accounts` for owners.
- Warning codes: `licenses` (blocking), `storage`, `join_rules`, `retention`, `web_public_merge`, `file_hosts`, `link_expiry`, `already_imported`, `duplicate_people`.

## Upload

Uses the existing tus endpoint, with `history_import_id` in the upload metadata.

- `pre-create`: authenticated; same access rule as `PATCH`; size at most `MAX_WEB_DATA_IMPORT_SIZE_MB`; `0` refuses. Path: `import/history/<id>/<random>/archive.zip`.
- `pre-finish`: rechecks access and state, stores the path, deletes a previous upload and queues a preview. It creates no `Attachment`, so the archive is never served to anyone.

## Events

`history_import` events (`op: "update"`, with `history_import_id`, `status`, `phase`, `progress`) go only to the import's manager and owners. Clients fetch the details. Progress events are limited to one every five seconds.

## Notification Bot messages

| When | To |
|---|---|
| preview ready or failed | import manager |
| submitted by a non-owner | all active owners, with counts and a link |
| approved, declined or cancelled | import manager |
| schedule changed after approval | owners |
| approval void, archive unreachable | import manager and owners |
| completed or failed | import manager and owners |

Messages contain counts only: no names of private channels, file names or links to the archive. Links open `#organization/history-import/<id>` and change nothing by themselves.
