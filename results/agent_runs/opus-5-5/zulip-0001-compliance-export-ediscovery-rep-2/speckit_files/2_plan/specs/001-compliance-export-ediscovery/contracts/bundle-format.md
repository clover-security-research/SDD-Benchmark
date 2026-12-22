# Contract: Compliance Export Bundle

**Feature**: `001-compliance-export-ediscovery`

A compliance bundle is a **standard Zulip export tarball**, in the same
format documented in `docs/production/export-and-import.md`. It can be
loaded with `./manage.py import <subdomain> <tarball>` (FR-018). The
differences from an ordinary realm export are listed below.

## Layout

```text
zulip-compliance-export-<realm>-<export_id>/
├── realm.json                    # config tables (compliance config, see R4)
├── messages-000001.json …        # in-scope zerver_message (+ usermessage) rows, incl. preserved deletions
├── attachment.json               # in-scope attachments only
├── uploads/ avatars/ emoji/ realm_icons/   # only files referenced by exported rows
├── migration_status.json
├── stats.json
└── compliance_manifest.json      # NEW — see below
```

The following are **never present**:

- `analytics.json`
- scheduled messages
- drafts
- saved snippets
- alert words
- mutes
- presence
- user activity
- push devices
- `RealmAuditLog`
- any `compliance` table
- any table in `NON_EXPORTED_TABLES`
- the `EXCLUDED_USER_PROFILE_FIELDS` columns (`api_key`, `password`,
  `uuid`)

## Secret-free guarantee (FR-017 / SC-004)

Before a job can reach `completed`, `assert_bundle_has_no_secrets()`
checks the bundle. The job fails if any of these are found:

- a table name that matches `otp_*`, `two_factor_*`, `social_auth_*`,
  `zerver_compliance*`, `django_session`, or `zerver_scimclient`
- any key in `zerver_userprofile` rows other than the allowlisted
  profile columns. An allowlist is used rather than a deny-list, so that
  a column added to `UserProfile` in the future fails closed.
- any string value matching `zcmp_[A-Za-z0-9_-]{40}`, or a value that
  equals any user's API key, checked by sampling every
  `zerver_userprofile` row against the database.

## Message rows

- Every live in-scope message has the standard columns, including
  `edit_history`, `last_edit_time`, `rendered_content`, `date_sent`,
  `sender`, `recipient`, and `subject`.
- Every in-scope `ArchivedMessage` (preserved deletion) is emitted with
  the same columns and the extra key `"compliance_deleted": true`. The
  importer pops that key before creating the `Message`. Its
  usermessages, reactions, submessages, and attachments come from the
  `Archived*` tables. IDs are kept, because `ArchivedMessage.id` is the
  original message ID, so links and edit history stay consistent.

## `compliance_manifest.json`

```json
{
  "format_version": 1,
  "export_id": 42,
  "realm": {"id": 2, "string_id": "acme", "host": "acme.zulipchat.com"},
  "matter": "LIT-2027-014",
  "authority": "compliance",                 // FR-014: never "consent"
  "generated_at": "2027-01-01T00:08:20Z",
  "zulip_version": "15.0",
  "scope": {
    "custodian_ids": [12, 13],
    "start": "2026-01-01T00:00:00Z", "end": "2027-01-01T00:00:00Z",
    "channel_ids": null, "include_direct_messages": true,
    "changed_since": null
  },
  "counts": {
    "messages": 100412,
    "preserved_deleted_messages": 37,
    "conversations": {"channels": 41, "channel_topics": 913, "direct_message_conversations": 58},
    "attachments": 2210,
    "users": 187,
    "reactions": 15022,
    "edits": 4120
  },
  "preserved_deleted_message_ids": [9001, 9017],
  "excluded_items": [
    {"type": "attachment", "id": 551, "path_id": "2/ab/…/report.pdf",
     "message_ids": [9120], "reason": "file_missing_from_storage"}
  ],
  "empty": false,
  "notes": ["Reactions added to unedited messages before changed_since are not included in incremental runs."]
}
```

Rules:

- `excluded_items` lists every in-scope item that is not in the bundle,
  with a machine-readable `reason`. The allowed reasons are
  `file_missing_from_storage` and `file_read_error` (FR-019). If an
  in-scope row is missing for any other reason, the job **fails**
  rather than completing silently.
- `empty: true` with zero counts is a successful export (spec edge
  case).
- `conversations.channel_topics` counts distinct `(channel, topic)`
  pairs, case-insensitive, which matches Zulip's topic semantics.
- The manifest is also stored in `ComplianceExport.manifest`, so it can
  be read without downloading the bundle.

## Encryption at rest

The tarball is stored only in encrypted form (R5):

- a header containing `magic`, `version`, `key_id`, the wrapped data
  key, and the nonce prefix
- 1 MiB AES-256-GCM frames, each authenticated with an AAD of the
  `(export_id, frame_index, is_final)` tuple, which detects truncation
  and reordering

Downloads and deliveries return the **decrypted** tarball over TLS.
