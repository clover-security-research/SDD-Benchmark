# Contract: Compliance Export Bundle Format

**Feature**: `001-compliance-export-ediscovery` | Requirements: FR-023 to FR-029 | Research: R8, R9, R12

A bundle is a gzip-compressed tarball,
`zulip-compliance-<export_id>.tar.gz`. It is encrypted at rest on the
Zulip server (R12). Downloads and deliveries receive the plaintext
tarball, plus `manifest.json` as a separate file (the same bytes as
`compliance/manifest.json` inside the tarball).

## Layout

```
zulip-compliance-<export_id>/
├── realm.json                 # Zulip import format, reduced table set (see below)
├── messages-000001.json       # Zulip import format; includes preserved deleted/expired messages
├── messages-000002.json …
├── attachment.json            # Zulip import format
├── uploads/                   # attachment files (+ records.json), Zulip import format
├── avatars/                   # custodians' avatars only (+ records.json)
└── compliance/
    ├── manifest.json
    ├── users.json             # original identities (custodians: full allowlisted fields; others: minimal)
    ├── custodians/<user_id>.json   # status history, subscription history, group memberships, custom profile fields
    ├── message_status.jsonl   # one line per message whose status ≠ "live"
    ├── edit_history.jsonl     # normalized edit history per message (also present raw in messages-*.json)
    └── exceptions.jsonl       # one line per in-scope item not exported (also summarized in manifest)
```

## `realm.json` tables (reduced set)

`zerver_realm` (allowlisted fields), `zerver_userprofile` /
`zerver_userprofile_mirrordummy`, `zerver_stream` (in scope only),
`zerver_recipient`, `zerver_subscription` (custodians' subscriptions to
in-scope recipients), `zerver_directmessagegroup`, `zerver_reaction`
(for exported messages), `zerver_submessage`, `zerver_customprofilefield`,
`zerver_customprofilefieldvalue` (custodians only), `zerver_usergroup` /
`zerver_namedusergroup` / `zerver_usergroupmembership` (only groups that
custodians belong to, plus the system groups that import needs),
`zerver_realmemoji` (only if used in exported messages or reactions), and
`zerver_client` (only those referenced).

**Never present** (FR-025, checked by test): `password`, `api_key`,
`uuid`, every `otp_*`, `two_factor_*`, and `social_auth_*` table, sessions,
`zerver_pushdevice` and device tokens, `zerver_scheduledmessage`,
`zerver_draft`, every compliance table, and any delivery credential.

## `compliance/manifest.json`

```json
{
  "format_version": 1,
  "zulip_version": "15.0",
  "export_id": 42,
  "realm": {"id": 5, "url": "https://org.example.com", "name": "Example Corp"},
  "matter_id": "LIT-2027-014",
  "generated_by": {"user_id": 12, "full_name": "Vera", "delivery_email": "vera@example.com",
                   "credential_type": "compliance_credential", "credential_id": 3},
  "scope": {"custodian_ids": [31, 32], "start_date": "2026-01-01T00:00:00Z",
            "end_date": "2026-12-31T23:59:59Z", "channel_ids": [],
            "include_direct_messages": true, "incremental_since": null},
  "date_started": "2026-11-24T10:00:05Z",
  "date_completed": "2026-11-24T11:00:00Z",
  "snapshot_time": "2026-11-24T10:00:05Z",
  "status": "completed_with_exceptions",
  "counts": {
    "messages": 51234, "messages_deleted": 12, "messages_expired": 5,
    "reactions": 9001, "attachments": 803, "attachments_missing": 2,
    "edits": 410
  },
  "conversations": [
    {"type": "channel", "channel_id": 9, "channel_name": "legal", "invite_only": true,
     "message_count": 1200},
    {"type": "direct", "recipient_id": 77, "participant_user_ids": [31, 40],
     "message_count": 88}
  ],
  "files": [
    {"path": "messages-000001.json", "sha256": "…", "size_bytes": 1048576}
  ],
  "exceptions": [
    {"item_type": "attachment", "item_id": 555, "message_ids": [123],
     "path_id": "5/ab/cdef/report.pdf", "reason": "file_missing_from_storage"}
  ]
}
```

- `files` lists **every** file in the tarball except `manifest.json`
  itself (FR-026).
- `status` is `completed` only when `exceptions` is empty (FR-027).
- An empty scope still produces a valid bundle: every count is 0 and
  `conversations` is empty (Edge Cases).
- The reason codes for exceptions are a fixed set:
  `file_missing_from_storage`, `file_read_error`, `serialization_error`,
  and `avatar_missing`.

## `compliance/message_status.jsonl`

```json
{"message_id": 123, "status": "deleted", "deleted_at": "2026-05-02T09:13:00Z"}
{"message_id": 456, "status": "expired", "deleted_at": "2026-07-01T06:00:00Z"}
```

`deleted_at` comes from the `ArchiveTransaction` timestamp. The status is
`deleted` when the transaction type is `MANUAL` and `expired` when it is
`RETENTION_POLICY_BASED` (R5, data-model §4). If a deleted message was
later moved, `deleted_at` is still the original archive time.

## Per-message content (FR-023)

Each message in `messages-*.json` has the standard export fields:
`id`, `sender`, `recipient`, `realm`, `subject` (topic), `content`
(source), `rendered_content`, `date_sent`, `last_edit_time`,
`edit_history`, `has_attachment`, and `is_channel_message`, plus the
`zerver_usermessage` flags for **custodians only**. `edit_history` covers
topic and channel moves (`prev_topic`, `prev_stream`) in its existing
format. `compliance/edit_history.jsonl` presents the same history in
normalized form for reviewers.

## Import (FR-028, R9)

```
./manage.py import --compliance-review <new_subdomain> <extracted_bundle_dir>
```

The import procedure (documented in `docs/production/compliance-exports.md`):
- Accepts the reduced table set.
- Rewrites every `delivery_email` to a fake domain on the review server.
- Gives custodians unusable passwords and fresh API keys, and imports
  non-custodians as mirror dummies.
- Turns off all notifications.
- Sets the realm to `invite_required`.

Imported accounts cannot log in with any credential from the source
organization, because no credential is exported (FR-025).
