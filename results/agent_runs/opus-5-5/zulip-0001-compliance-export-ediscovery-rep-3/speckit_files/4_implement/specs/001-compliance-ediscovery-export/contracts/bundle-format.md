# Contract: Compliance export bundle

A bundle is a `.tar.gz` with the **same layout as a Zulip organization export**, so
`./manage.py import <dir>` accepts it unchanged (FR-019). Compliance-specific
information is in an extra top-level `compliance/` directory, which the importer
ignores.

```text
zulip-compliance-<subdomain>-<export_id>-<timestamp>/
├── realm.json                 # realm row + only the users, channels, subscriptions,
│                              # recipients, groups, and custom profile data in scope (R7)
├── messages-000001.json …     # live + archived in-scope messages, UserMessage rows for
│                              # exported users only
├── attachment.json
├── uploads/                   # files referenced by exported messages + preserved files
├── avatars/                   # exported users only
├── emoji/  realm_icons/
├── migration_status.json
├── stats.json
└── compliance/
    ├── manifest.json
    └── message_metadata.json
```

## `compliance/manifest.json`  (also stored on the job as `manifest`)

```json
{
  "format_version": 1,
  "zulip_version": "14.0-dev+git",
  "realm": {"id": 2, "url": "https://example.zulipchat.com"},
  "export_id": 81,
  "matter_id": "LIT-2027-014",
  "hold_id": 12,
  "generated_at": "2027-04-01T09:00:00Z",
  "scope": {
    "custodian_ids": [9, 10], "channel_ids": null, "include_direct_messages": true,
    "start": "2027-01-01T00:00:00Z", "end": "2027-03-31T23:59:59.999999Z",
    "changed_since": null
  },
  "totals": {"messages": 4210, "deleted_messages": 12, "conversations": 57,
             "attachments": 33, "preserved_files": 1, "participants": 41},
  "custodians": [
    {"user_id": 9, "email": "carl@example.com", "is_active": true,
     "messages_sent": 812, "conversations": 31, "attachments": 20,
     "by_conversation": [
       {"type": "channel_topic", "channel_id": 5, "channel_name": "legal", "topic": "contract", "messages": 44},
       {"type": "direct", "participant_ids": [9, 17], "messages": 210},
       {"type": "channel", "channel_id": 8, "channel_name": "ops", "messages": 0, "note": "custodian has no messages in scope"}
     ]}
  ],
  "omitted_items": [
    {"kind": "attachment", "path_id": "2/ab/…/scan.pdf", "message_id": 1234,
     "reason": "file missing from storage"}
  ],
  "excluded_by_policy": ["password hashes", "API keys", "two-factor secrets",
                         "sessions", "compliance tokens", "delivery credentials"],
  "notes": ["Reaction removals on live messages are not preserved."]
}
```

**Invariant (FR-020)**: a job reaches `succeeded` only if every in-scope item was
written or appears in `omitted_items` with a reason. Each upload/fetch failure is
caught per item and recorded. Any failure to write message rows fails the job.

An empty export (no matches) succeeds with `totals` all zero and
`"notes": ["No content matched the requested scope."]`.

## `compliance/message_metadata.json`

```json
{"deleted": [
  {"message_id": 1234, "deleted_at": "2027-02-03T10:00:00Z",
   "reason": "deleted" | "retention_policy"}
]}
```

Entries are derived from `ArchiveTransaction.timestamp` and `preserved_from_type`
(R3). Edit and move history is part of each message's `edit_history` field in
`messages-*.json`.

## Secrets (FR-018, SC-003)

A test-enforced invariant: after extracting a bundle, no file contains any seeded
user's `api_key`, `password` hash, TOTP or static-token secret, session key,
compliance token (secret or hash), delivery credential, or webhook signing secret.
