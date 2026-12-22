# Workspace Vault contracts

## Authenticated application API

Use the existing authenticated app API prefix with a workspace-relative base `/workspaces/{slug}/vault`. Use opaque UUIDs and workspace-filtered lookups. Return a stable sanitized error code, display detail and job ID when applicable. Cross-workspace resource IDs should resolve as missing.

| Operation under base | Request and result | Authorization and errors |
|---|---|---|
| POST /exports/ | Accept manual job; 202 with job ID and queued status | Workspace admin; 409 if active slot is held |
| GET /jobs/ and GET /jobs/{id}/ | Paginated workspace history or summary with kind, state, progress, timestamps, expiry and sanitized failure/delivery summaries | Restrict to current workspace members with applicable job access; configuration, approvals and detailed import outcomes require admin capabilities |
| POST /jobs/{id}/download-grants/ | Issue or renew a ten-minute session-bound grant with expiry and an application download path | Current membership and download capability; 409 if unfinished, 410 if expired |
| GET /jobs/{id}/download/ | Stream `.plane` ciphertext with Content-Disposition, Content-Length, Accept-Ranges and strong ETag; consistent Range returns 206 with Content-Range, invalid ranges return 416 | Requires current actor-bound grant and live authorization on each request; honor If-Range and prevent shared cache storage |
| GET/PUT /backup-schedule/ | Read or update UTC recurrence, retention, enabled state, and optional destination ID | Workspace backup admin |
| GET/POST /destinations/ and PATCH /destinations/{id}/ | List redacted configurations, create or update endpoint and write-only credentials | Workspace backup admin; reject disallowed destinations |
| POST /jobs/{id}/delivery-retries/ | 202 with new attempt ID | Workspace backup admin; 409 if already in flight, 410 after archive expiry |
| POST /imports/ | Admit migration with bound upload reference or approved HTTPS URL; return 202 and job ID | Target settings/admin capability before creating an upload slot, processing bytes or fetching; URL quota returns 429 and Retry-After |
| GET /imports/{id}/access-proposal/ and POST /imports/{id}/approval/ | Read versioned proposal and submit revision and selected assignments, including empty selection | Target admin; 409 for stale revision |

Clone uses creator-scoped upload, import, status, review and approval at `/vault/clones/` under the authenticated app prefix, with the initiating operator as the only pre-publication reviewer and workspace creation policy checked at admission and publication. Completed clone status includes the new workspace reference. For both restore modes, a bounded app-authorized upload slot is private, single-use and bound to operator and target scope; upload finalization and import admission verify that binding.

## Archive and delivery interoperability

- A `.plane` file contains a versioned envelope, authenticated source identity, manifest, transform definitions, typed record streams and binary attachments. The manifest declares entry type, relative path, covered size and digest, record schema and compatibility versions. Require exact entry coverage, including zero duplicate or extra entries, and verify the terminal commitment before processing. Runtime release documentation publishes the canonical wire schema, algorithms, chunk framing and test vectors alongside supported producer and consumer versions and processing limits.
- The transform contract is ordered declarative operations for enum maps, field renames, bounded numeric ordering, formatting, record-local lookups and approved slug, timestamp and ID helpers. Archive-defined helpers are bounded compositions of those operations. Field masks exclude authorization and storage destinations.
- Bucket adapters write one encrypted object at a destination-scoped archive key. HTTPS delivery uses authenticated PUT of ciphertext with stable delivery ID, length and digest; only a complete 2xx response counts as success. No automatic credential forwarding on redirects. URL restore uses bounded HTTPS GET through the same transfer policy.
- Completion audit payload contains event ID, job ID, workspace ID, actor where applicable, timestamp, event type and outcome. Audit dispatch is retried independently of job outcome.

## Wire format revision 1

The only supported combination is envelope revision 1, manifest revision 1 and record schema 1. A deployed source and target must use the same schema revision. The consumer rejects any other combination, including a future revision. For migration across instances, schema compatibility and an approved key handoff are both required.

Integers in the framing are unsigned and big-endian.

| Order | Bytes | Value |
|---|---:|---|
| 1 | 6 | Magic `50 4c 41 4e 45 01` |
| 2 | 4 | Header length |
| 3 | Header length | UTF-8 JSON with sorted keys, no separator spaces, and non-ASCII characters escaped as in Python's default JSON encoding |
| 4 | 8 | Random nonce prefix |
| 5 | Repeated | Frame type (u8), plaintext length (u32), and AES-256-GCM ciphertext followed by a 16-byte tag |

The application header has exactly `archive`, `workspace`, `instance`, `revision`, `key_revision` and `wrapped_key`. The first two values are canonical UUID strings. `instance` is the deployment's identifier. `revision` is the integer 1. The `key_revision` is an ASCII key version. `wrapped_key` is standard base64 of a 12-byte nonce followed by a 32-byte AES-GCM ciphertext and its 16-byte tag. Its associated data is the canonical JSON of the header with `wrapped_key` omitted. The wrapping key belongs to the header workspace. Generate a new random archive key for each export.

For frame index `i` starting at zero, the 12-byte nonce is the nonce prefix followed by u32(i). The associated data is SHA-256 of rows 1–4 in the table, followed by u32(i), the frame type and the u32 plaintext length. Type 0 contains 1–1,048,576 bytes of bundle data. The last frame is type 1 and contains exactly the 32-byte SHA-256 digest of the concatenated type-0 plaintext. A correct terminal frame must be followed by EOF.

An interoperable framing vector uses a key of bytes `00` through `1f`, a prefix of bytes `00` through `07`, header `{"revision":1}`, and plaintext `vault`. This abbreviated header exercises framing independently of the application header schema. The expected envelope in hex is:

```text
504c414e45010000000e7b227265766973696f6e223a317d0001020304050607
00000000055f65230806a4aa0f52b04761ae9a81b62ce08a9785
0100000020061a0b9422797961290b1fd123d33286e4be449eb69fc73308becc6019cb6b2cf8a08e55b15bac498cccb4f0fdbc54bc
```

## Bundle schema and limits

The plaintext is a ZIP64-compatible ZIP with uncompressed entries. It contains one `manifest.json`, one JSON Lines entry `records/<Entity>.jsonl` for each entity registered in `snapshot.py`, and one `assets/<Entity>/<UUID>` entry for each exported FileAsset or legacy IssueAttachment. Each record has an `id`, the schema-1 concrete model field names including foreign-key `_id` columns, and conditional asset path and access-principal fields. UUIDs and datetimes are strings and binary record fields are hex strings. The manifest has exactly `revision`, `schema`, `entries` and `transforms`. Each member of `entries` has `path`, `kind` (`records` or `asset`), `bytes` and lowercase hex `sha256`. It lists every entry except itself exactly once.

An empty transform definition is `[]`. A populated definition is `{"entities":{...},"helpers":{...}}`. Each entity maps to its ordered operation list. Each named helper maps to an operation list. An operation has `op`, `field` and the following operand keys.

| Operation | Additional operands | Result |
|---|---|---|
| `enum` | `map` | Map the current value using its string key |
| `rename` | `source` | Move an existing field to an absent destination |
| `order` | `factor`, `offset` | Scale and offset a finite number with absolute output at most 10¹² |
| `format` | `prefix`, `suffix` | Concatenate strings |
| `lookup` | `source`, `map` | Use the string key from another field in the same record |
| `slug`, `timestamp`, `id` | None | Normalize a slug, ISO timestamp or UUID |

A helper call is the single-key object `{"call":"helperName"}`. Field masks are enumerated in `transforms.py`. The expanded list is limited to 64 operations per entity, helper nesting to four levels and string output to 4,096 characters.

| Bound | Revision 1 |
|---|---|
| Header | 16 KiB |
| Data frames | 65,536, each at most 1 MiB |
| Ciphertext intake and total bundle entry bytes | 64 GiB each |
| ZIP directory and manifest | 64 MiB each |
| Declared bundle entries | 200,000, plus the manifest |
| Record line and count | 16 MiB per line and 5,000,000 data records |
| Individual binary asset | 2 GiB |
| Access assignments | 10,000 |
| Bucket adapter single PUT | 5 GiB |
| HTTPS transfer | 20-second socket timeout and one-hour transfer ceiling |
| Upload slot | Two hours and three concurrent reservations per operator and scope |
| Approval window | Two days |
| URL restore | One active and five accepted per workspace over a rolling hour |

## Deployment and approval

- Set `VAULT_ENABLED=1` and list enabled capabilities in `VAULT_ENABLED_CAPABILITIES`. Capability names are `export`, `backup`, `clone`, `migration_upload`, `migration_url` and `cross_instance`. Workspace capabilities also require an eligible policy row with the corresponding capabilities. Creator-scoped clone additionally uses the instance's workspace creation policy.
- Use a dedicated private `VAULT_ARCHIVE_BUCKET`, separate from Plane's regular asset bucket. Configure a stable, unique `VAULT_INSTANCE_ID`. Set `VAULT_WRAPPING_KEY_REVISION` and one `VAULT_WRAPPING_KEY_<UPPERCASE_WORKSPACE_UUID_HEX>_<REVISION>` variable per enabled workspace and key revision. The value is base64 of 32 random bytes. Retain old revisions until their corresponding archive and recovery obligations end.
- Keep the archive and asset buckets private at the operator level. Storage lifecycle should expire abandoned multipart uploads and unreferenced objects under the dedicated intake prefix. Service archive expiry is enforced before physical deletion, with failed deletions left eligible for retry. Customer copies follow customer retention.
- Add exact `hostname:port` entries to `VAULT_TRANSFER_ORIGINS` for approved HTTPS sources and receivers. Self-managed operators can additionally provide `VAULT_PRIVATE_TRANSFER_CIDRS`, a JSON object keyed by approved origin with arrays of CIDR strings. Hard-denied metadata networks remain blocked. Redirect responses fail. URL restore can use a signed query on an approved origin. The source URL stays out of job status and audit payloads. Cloud SDKs sign an exact destination URL locally, then the Vault transport connects to a validated IP and verifies the configured TLS hostname.
- A destination credential reference is write-only. Provision `VAULT_DESTINATION_SECRET_<UPPERCASE_WORKSPACE_UUID_HEX>_<UPPERCASE_DESTINATION_UUID_HEX>_<REFERENCE>` as JSON with `endpoint`, `kind`, `scope` and `credentials`. These first three fields must match the approved revision. HTTPS uses a `token`, S3 uses `access_key` and `secret_key` with optional `region` and `session_token`, and GCS uses a service account key document. Changing the endpoint, kind, or scope requires a dedicated reference. Enable the `vault` event setting on a workspace webhook to receive completion audit events.
- Approve each cross-instance case on both source and target by setting `VAULT_RECOVERY_CASE_<CASE>`. It contains `approved`, `archive`, `source`, `source_workspace`, `target`, `target_workspace`, `scope`, `expires_at` and the authenticated `target_public_key` (source) or `source_public_key` (target). The source uses `VAULT_HANDOFF_SIGNING_KEY` (Ed25519 PEM), and the target uses `VAULT_HANDOFF_RECIPIENT_KEY` (RSA PEM, at least 3072 bits). Issue with `manage.py vault_issue_handoff ARCHIVE_ID CASE`. The token wraps only that archive key in RSA-OAEP SHA-256 and signs the case-bound ciphertext and metadata with Ed25519. The OAEP label and signature input use the bytes of `plane-vault-key-handoff-v1` followed by canonical JSON. The label excludes `key` and `signature`. The signature input excludes only `signature`. Case issuance and successful use create redacted recovery audit records.
