# Contract: Export bundle format

A bundle is a gzip-compressed tarball in the format written by
`zerver/lib/export.py` and read by `./manage.py import`
(`docs/production/export-and-import.md`), restricted to the job's scope, plus
one extra file. The importer ignores the extra file.

## Layout

```text
zulip-compliance-export-<random>/
├── realm.json                  # allowlisted tables, scoped rows
├── messages-000001.json …      # in-scope messages and their UserMessage rows
├── attachment.json             # attachments referenced by in-scope messages
├── uploads/ , avatars/ , emoji/  # files for the rows above, with records.json
├── analytics.json              # present for importer compatibility, empty tables
├── migration_status.json
├── stats.json
└── compliance_manifest.json    # scope and completeness statement (this feature)
```

## Scope rules

- **Messages**: exactly the set defined in research R4, from both live and
  held archived storage. Each message carries its metadata, `edit_history`,
  reactions, submessages, and attachment links.
- **Custodians**: full user record and settings, minus the excluded fields
  below; their custom profile field values; their subscriptions to in-scope
  channels.
- **Other participants** (anyone who sent an in-scope message or is a
  participant in an in-scope direct message conversation): a stub record
  sufficient to attribute messages (id, name, a non-deliverable placeholder
  email where the real one is not visible to everyone, avatar reference,
  bot/human flag, active flag). No settings, no profile field values, no
  subscriptions outside in-scope channels.
- **Channels**: only channels that contribute at least one message, with
  current name, description, and privacy.
- **Organization-level rows**: only what the importer needs to create a
  usable organization (the realm row with non-sensitive settings, system
  groups, custom emoji used by in-scope reactions and messages, custom
  profile field definitions used by custodians).
- **UserMessage rows**: only for exported users on in-scope messages.

## Tables never included

Enforced by allowlist: a table not explicitly allowed is not written.
Explicitly out, because the organization export does include them today:

| Table | Why |
|---|---|
| `zerver_service` | Outgoing webhook tokens |
| `zerver_botconfigdata`, `zerver_botstoragedata` | Integration credentials and state |
| `zerver_externalauthid` | Identity provider identifiers |
| `zerver_realmauthenticationmethod`, authentication settings on the realm row | Organization security configuration |
| `zerver_realmauditlog` | Organization-wide history, including this feature's records |
| `zerver_realmexport`, all `compliance*` tables | Other exports, holds, tokens, destination credentials |
| `zerver_scheduledmessage`, drafts, saved snippets, muted users, alert words, presence, user activity, user topics, navigation views | Not conversation content; other users' private data |
| Sessions, devices, push tokens, two-factor and social-auth tables | Already excluded by `NON_EXPORTED_TABLES` |

## Fields never included

For every user row, custodian or not: `password`, `api_key`, `uuid` (already
`EXCLUDED_USER_PROFILE_FIELDS`), and any session, device, or two-factor
data. Bots appear as participants without their API keys, service
definitions, or configuration.

Before the tarball is sealed, the worker scans every JSON file for a fixed
list of forbidden key names (`password`, `api_key`, `token`, `secret`, and
similar). A hit fails the job with `credential_check_failed`; no bundle is
stored (FR-019 takes precedence over completeness).

## `compliance_manifest.json`

```json
{
  "format_version": 1,
  "zulip_version": "15.0",
  "realm_id": 2,
  "realm_url": "https://example.zulipchat.com",
  "job_id": 41,
  "matter_reference": "LIT-2027-014",
  "generated_at": 1798762300,
  "scope": {
    "custodian_ids": [8, 9, 11],
    "channel_ids": [],
    "include_direct_messages": true,
    "date_range_start": 1796083200,
    "date_range_end": 1798761600
  },
  "counts": {
    "messages": 1840,
    "channel_messages": 1500,
    "direct_messages": 340,
    "attachments": 27
  },
  "deleted_message_ids": [100233, 100871],
  "out_of_scope_channel_ids": [],
  "not_included": [
    {"kind": "attachment", "id": 5521, "reason": "file_missing"}
  ],
  "empty": false
}
```

- `deleted_message_ids`: messages that end users can no longer see in
  production (deleted or expired) and that were available because of a hold.
  After import they appear as ordinary messages; this list is how a reviewer
  tells them apart.
- `not_included`: everything in scope that could not be written, so nothing
  is omitted silently (FR-018). The same list is in the job's `result`.
- The manifest contains ids and counts only, no message content and no
  credentials.

## Import behavior

- `./manage.py import <subdomain> <unpacked bundle>` on a clean server of the
  same or newer Zulip version creates an organization containing the
  in-scope conversations.
- No account in the imported organization has a password or API key.
  Custodian accounts regain access through that server's normal password
  reset; stub participants are inactive placeholders.
- An export that matched nothing is still a valid, importable bundle with
  `"empty": true`.

## Integrity

`sha256sum_hex` on the job, in the completion notice, and in the bucket
object metadata is the SHA-256 of the plaintext tarball.
