# Contract: Bundle Format

Format version 1. A bundle is one `.tar.gz` split into parts of at most 512 MiB, named
`zulip-compliance-<job_id>.tar.gz.001`, `.002` and so on. Concatenate them in order to restore the archive.

```text
manifest.json                  Scope, counts, exceptions, integrity values
migration_status.json          Existing format; used for import version checks
realm.json                     Existing format; allowlisted fields only
messages-000001.json ...       Existing format; live and deleted messages together
attachment.json                Existing format
uploads/  emoji/               Files for responsive messages, each with records.json
compliance/deletions.jsonl     Message ID, removal time, cause, and why it is still available
compliance/removed_reactions.jsonl
compliance/custodians.json     Account records, profile, settings and memberships
compliance/access.jsonl        Why each message is responsive: sent, received, conversation or channel history
```

## Manifest

| Field | Meaning |
|---|---|
| `format_version`, `zulip_version` | |
| `job_id`, `matter_id` | |
| `requested_by` | Name, email and user ID; token or schedule if used |
| `organization` | Name and URL |
| `scope` | Fully resolved, including defaults and any change window |
| `snapshot_time` | The point in time the content represents |
| `status` | `complete` or `complete_with_exceptions` |
| `counts` | By type: messages sent, received, deleted, edited; attachments; reactions; users; channels |
| `files` | Path, size and SHA-256 of every other file |
| `custodian_bots` | Bots owned by custodians and not included |
| `withheld_by_design` | Categories in FR-023 |
| `limitations` | Known limits, such as content removed before a hold |
| `exceptions` | `type`, `id`, `message_ids` and `reason` for each missing item |

An empty result still has a manifest, with zero counts. Each bundle part's SHA-256 is available from the API and
webhook; the manifest cannot contain the hash of its own archive.

## Rules

- Rows come from `COMPLIANCE_EXPORT_FIELDS`. Unlisted tables and fields are never written.
- Third parties appear with only ID, name, email, role, bot status and account status.
- Every user is written as deactivated; original status is in `compliance/custodians.json`.
- Message text is unaltered, so secrets people typed into messages remain. The manifest says so.
- Exceptions use the reasons `file_missing`, `file_unreadable`, `size_mismatch`, `subscription_history_missing`.
- `manage.py import` takes an unpacked directory, as today. It treats one containing this `manifest.json` as a review
  import and refuses
  to run without `--reviewer-email` ([R18](../research.md#r18-importing-a-bundle-for-review)).
