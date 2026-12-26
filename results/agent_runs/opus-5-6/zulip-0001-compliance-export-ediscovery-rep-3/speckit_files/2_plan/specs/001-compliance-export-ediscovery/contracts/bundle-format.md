# Contract: Bundle Format

File name: `zulip-compliance-<export id>-<UTC time>.tar.gz`. It contains no matter or custodian. The archive has one top-level directory.

## Files read by `manage.py import`

| File | Content |
|---|---|
| `realm.json` | Organization, channels, participants, recipients, subscriptions, reactions, polls, custom profile fields and custodians' values, subscription history |
| `messages-NNNNNN.json` | Messages with edit history, and custodians' `UserMessage` rows |
| `attachment.json`, `uploads/` | Files and `records.json` |
| `avatars/`, `emoji/` | Participants' uploaded avatars; custom emoji used in scope |
| `migration_status.json` | Version compatibility |

An attachment that could not be read is left out of `attachment.json` so the import still succeeds, and is listed as an exception.

## Files for reviewers and auditors

### `compliance/manifest.json`

```json
{
  "format_version": 1,
  "export_id": 31,
  "matter_id": "LIT-2027-014",
  "requested_by": {"user_id": 15, "full_name": "…", "email": "…"},
  "requested_via": "session",
  "organization": {"name": "…", "url": "…"},
  "server_version": "14.0",
  "scope": {
    "custodians": [{"user_id": 41, "full_name": "…", "email": "…"}],
    "start": "2026-01-01T00:00:00Z", "end": null,
    "channels": "all",
    "direct_messages": "included",
    "mode": "full"
  },
  "cutoff_time": "2026-12-26T04:01:00Z",
  "incremental": null,
  "counts": {
    "messages": 1200, "messages_live": 1186, "messages_deleted": 14,
    "messages_edited": 73, "direct_messages": 410, "channel_messages": 790,
    "reactions": 300, "reactions_removed": 4, "submessages": 12,
    "attachments": 88, "participants": 57
  },
  "files": [{"path": "realm.json", "size": 81234, "sha256": "…"}],
  "withheld": [{"category": "account_credentials", "description": "Password hashes and API keys"}],
  "not_covered": ["drafts", "unsent_scheduled_messages", "uploads_never_attached"],
  "methodology": "How responsive messages were identified, and the limits of subscription history.",
  "exceptions": [
    {"type": "attachment", "id": 911, "message_ids": [5021], "file_name": "plan.pdf", "reason": "file_missing"}
  ]
}
```

- `scope.channels` is `"all"` or a list of `{id, name, was_archived}`. `direct_messages` is `"included"` or `"excluded"`.
- `incremental` is `{"schedule_id", "covers_since", "messages_no_longer_available": [ids]}` for incremental runs.
- `files` covers every file in the archive except the manifest itself. The SHA-256 of the whole archive is in the job status and the `.sha256` delivery object.
- Exception reasons: `file_missing`, `file_unreadable`, `file_size_mismatch`, `destroyed_during_export`.
- Withheld categories: `account_credentials`, `compliance_tokens`, `bot_and_integration_credentials`, `sessions_and_sign_in`, `two_factor`, `push_tokens`, `invitation_and_reset_links`, `delivery_credentials`, `unreviewed_data`.

### `compliance/messages.jsonl`

One line per message with information the import format has no place for:

```json
{"message_id": 5021, "responsive_because": ["sent", "direct_message"], "custodian_ids": [41],
 "channel_at_send": null, "deleted": {"at": "2026-10-02T09:00:00Z", "by_user_id": 52, "how": "manual"},
 "removed_reactions": [], "removed_attachment_paths": ["2/ab/cd/plan.pdf"], "edited_after_cutoff": false}
```

`deleted` is `null` for live messages. `by_user_id` is `null` when unknown or automatic. `how` is `manual` or `retention_policy`.

### `compliance/custodians.json`

Each custodian's profile, role, settings, group memberships, subscriptions, subscription history, and earlier names and emails.

## Guarantees

1. Every ID in the stored in-scope set appears in `messages.jsonl` or `exceptions`.
2. No message outside the scope appears.
3. No account can sign in after import, and import sends nothing to anyone in the bundle.
4. Non-custodians have only ID, name, email, avatar and account type. No settings, subscriptions beyond shared direct message groups, presence, status or activity.
