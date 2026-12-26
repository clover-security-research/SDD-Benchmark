# Contract: `.plane` archive, format 1.0

Reasons for these choices: [research.md](../research.md) D1, D2, D3, D17.

## Container

All integers are big-endian.

```text
"PLANEVLT"                    8 bytes
container version             u16 = 1
header length                 u32, at most 64 KiB
header                        canonical JSON (UTF-8, sorted keys, no spaces)
chunk 0 … chunk n             1 MiB plaintext each except the last, plus 16-byte tag
slots length                  u32, at most 256 KiB
slots                         canonical JSON
signature                     64 bytes, Ed25519
trailer length                u32, slots length field to signature inclusive
"PLANEEND"                    8 bytes
```

**Header**: `archive_id`, `format_version`, `created_at`, `source_instance_id`, `source_workspace_id`, `signing_key_id`, `chunk_size`. The header is readable without a key, so it contains no names or addresses.

**Payload encryption**
- `payload_key = HKDF-SHA256(archive_key, salt=archive_id, info="plane-vault/payload/v1")`
- AES-256-GCM; nonce = 11-byte chunk counter followed by `0x01` for the last chunk, otherwise `0x00`
- Additional data = SHA-256 of all bytes before chunk 0

**Signature**
- `body_digest` = SHA-256 of all bytes before the slots length field
- Signed message = `"plane-vault/signature/v1" || body_digest || SHA-256(slots)`

Storing `body_digest` lets the instance add a key slot and sign again without rereading the archive.

## Key slots

| Kind | Seals | Method |
|---|---|---|
| `workspace` | archive key | AES-256-GCM with the workspace key; records key version |
| `transfer` | archive key | X25519 sealed box to the transfer public key |
| `recovery_a`, `recovery_b` | one XOR share each | X25519 sealed box, one slot per custodian key |
| `transfer_split` | one recovery share each | X25519 sealed box to a transfer key, added by recovery |

Sealed box: ephemeral X25519, HKDF-SHA256 over the shared secret with both public keys in the salt, AES-256-GCM. Additional data for every slot: kind, `archive_id` and key id, so a slot cannot be moved to another archive.

## Transfer key text

`plane-tk1_` followed by base64url of: scope (1 byte), key id (16), archive or schedule id (16), X25519 private key (32), Ed25519 public key of the issuing instance (32), checksum (4).

The importer requires the archive to be signed by the public key in the transfer key. For archive scope it also requires the same `archive_id`.

## Reader rules

1. Check total size, magic values and lengths.
2. Find the trusted signing key: this instance's own keys if `signing_key_id` is one of them, otherwise the one in the transfer key.
3. Verify the signature over the **whole** file. Until this succeeds, nothing beyond the header, slots and framing is interpreted.
4. Authorize opening: own signature **and** the caller is a current admin of `source_workspace_id` → `workspace` slot; or a valid transfer key → `transfer` slot. Otherwise refuse with `archive_not_openable`, whatever the cause.
5. Refuse unsupported format versions, then decrypt.

## Payload

Uncompressed USTAR, in this order:

```text
records/<type>/<00001…>.jsonl.gz      at most 64 MiB of JSON lines per file
attachments/<asset id>                original bytes
manifest.json                         last entry, at most 64 MiB
```

The manifest is last because counts and hashes are known only at the end. A reader therefore makes one structural pass, which ends with the manifest, before it processes any record.

Only these names, only regular files. Rejected: absolute paths, `..`, links, devices, extension headers, duplicates, data after the end marker.

### Manifest

```json
{
  "format_version": "1.0",
  "product_version": "1.5.0",
  "source": { "instance_id": "…", "workspace_id": "…", "workspace_name": "…", "workspace_slug": "…" },
  "created_at": "2026-12-26T02:00:00Z",
  "identity_issuers": { "gitlab": "gitlab.example.com" },
  "counts": { "issue": 1200, "issue_comment": 5400 },
  "files": [{ "name": "records/issue/00001.jsonl.gz", "size": 1048576, "sha256": "…", "records": 1200 }],
  "attachments": [{ "asset_id": "…", "name": "plan.pdf", "type": "application/pdf", "size": 1024 }],
  "sequences": { "<project id>": 1312 },
  "warnings": [{ "code": "attachment_missing", "asset_id": "…", "name": "old.png" }],
  "helpers": [],
  "adjustments": []
}
```

Attachments are matched by `asset_id` only. Any path-like value is ignored. Hashes detect faults in producing the archive; protection against alteration comes from the signature.

### Records

One JSON object per line with the fields listed for that type in the registry. References are identifiers; people are referenced by their record key. An unknown field causes rejection. A `deleted_at` value causes the record to be skipped and reported.

## Versions

`MAJOR.MINOR`. An instance reads its own version and the two previous minor versions; newer or older ones are refused with `unsupported_version` and both version numbers.

## Adjustments

Applied in order to one record at a time, before validation.

| `op` | Parameters | Effect |
|---|---|---|
| `remap_value` | `entity`, `field`, `map` | Replaces listed values; others unchanged |
| `rename_field` | `entity`, `from`, `to` | Moves a value to another adjustable field |
| `set_order` | `entity`, `field`, `start`, `step` | `start + step × position` |
| `template` | `entity`, `field`, `template`, `args` | `{0}`, `{1}` … replaced by plain field values |
| `lookup` | `entity`, `field`, `path` | Copies a value from the same record; at most 5 plain keys |
| `call_helper` | `entity`, `field`, `helper`, `args` | Calls a built-in or declared helper |

Built-in helpers: `slugify`, `now`, `new_id`. A declared helper is `{ "name": "…", "steps": […] }`, using the operations above without `call_helper` to another declared helper. Names of built-ins cannot be reused.

Rules:
- `entity` and `field` must be adjustable in the registry. Never adjustable: identifiers, references, workspace, authorship, visibility, deletion markers, people, roles.
- Unknown operations, parameters, braces other than `{digits}`, or path elements beginning with `_` are refused.
- Output at most 64 KiB per value; 5 minutes in total.
- All adjustments and helpers are validated before the first is applied. Errors give the position and name, for example `adjustments[3] (template)`.
