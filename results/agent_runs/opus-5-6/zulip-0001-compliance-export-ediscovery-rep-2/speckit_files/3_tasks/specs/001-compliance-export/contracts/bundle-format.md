# Contract: Export Bundle

A bundle is a `.tar.gz` in the standard Zulip export format, readable by `manage.py import`, with an added `compliance/` directory. Reasons for the format are in [research R8](../research.md#r8-building-the-bundle).

## Layout

```text
zulip-compliance-export-<job id>/
├── realm.json                    # Minimal organization, users, channels, memberships
├── messages-000001.json ...      # Responsive messages, including deleted ones
├── attachment.json
├── uploads/  avatars/  emoji/    # Files, each with records.json
├── migration_status.json
└── compliance/
    ├── manifest.json
    ├── deleted_messages.json     # Message id, when and how removed, if known
    ├── removed_reactions.json    # Reactions removed while on hold
    ├── custodians.json           # User record, profile, settings, bots owned
    └── SHA256SUMS                # Every file except itself
```

Other files the importer requires, such as empty analytics tables, are written with no rows.

## Rules

- **Allowlist**: only fields classified as exportable are written. A test fails if a field on an exported model is unclassified.
- **Other people**: users who are not custodians have only id, name, email, bot flag and avatar. All other fields have default values.
- **Users are inactive** and the organization is deactivated. One synthetic inactive owner is added because the importer requires an owner.
- **Read state**: only custodians' `UserMessage` rows are included.
- **Deleted messages** appear in the message files like any other, and are identified in `deleted_messages.json`.
- **Never included**: other matters, holds, exports, compliance settings, unrelated users or channels.

## manifest.json

```json
{
  "format_version": 1,
  "job_id": 31,
  "matter_id": "LIT-2027-014",
  "requested_by": {"user_id": 9, "name": "Vera", "email": "vera@example.com", "token_name": null},
  "cutoff_time": "2026-12-25T10:00:00+00:00",
  "scope": {
    "custodians": [{"user_id": 12, "name": "...", "email": "..."}],
    "start_time": "2026-01-01T00:00:00+00:00",
    "end_time": null,
    "time_zone": "UTC",
    "channels": null,
    "direct_messages_included": true
  },
  "incremental": null,
  "member_consent_applied": false,
  "counts": {
    "messages": 48211,
    "deleted_messages": 312,
    "reactions": 9120,
    "removed_reactions": 14,
    "attachments": 1804,
    "attachment_files": 1803,
    "by_custodian": {"12": {"messages": 30110, "sent": 8123}}
  },
  "channels_without_responsive_content": [],
  "custodian_bots": [{"user_id": 40, "name": "...", "owner_id": 12}],
  "excluded_categories": [
    "password_data", "api_keys", "bot_and_integration_tokens", "login_links",
    "two_factor_secrets", "session_data", "destination_secrets"
  ],
  "synthetic_records": [{"type": "user", "id": 900, "reason": "import_requires_owner"}],
  "exceptions": [
    {"type": "missing_file", "path_id": "2/ab/x.pdf", "message_ids": [5512]}
  ],
  "files": {"realm.json": {"size": 18233, "sha256": "..."}}
}
```

- `by_custodian` counts overlap, because one message can be responsive for several custodians.
- `incremental`, for scheduled runs, gives `schedule_id`, `previous_cutoff_time`, and counts of new and changed messages.
- **Exception types**: `missing_file`, `file_removed_during_export`, `incomplete_membership_history`.
- The manifest does not reveal whether a hold exists. `deleted_messages.json` records removal, not why the content was kept.

The bundle's own SHA-256 cannot be inside the bundle. It is in the API response and in the separate manifest used for storage delivery.

## Completion rule

A job becomes `completed` only if the written files, re-read from disk, match the expected ids, counts and checksums, and every difference appears under `exceptions`. Otherwise it is `failed` and no bundle is stored.
