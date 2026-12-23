# Account Move Bundle Contract

## Container

- Container: ZIP archive, streamed by producer and consumer.
- Maximum compressed upload size: destination-configured limit, default 200 MiB.
- The destination independently caps archive entries, total expanded bytes, per-entry bytes, nested/unsupported archive content, and processing duration. The archive must not contain executable content or path traversal entries.
- Entry names are normalized POSIX relative paths. Absolute paths, `..` segments, duplicate names, symlinks, and unlisted entries are rejected.
- The archive root contains exactly one `manifest.json`, a `sections/` directory with one JSON file per included section, and optional `media/` image entries.

## Manifest

Illustrative shape; field names are stable contract identifiers, not a promise to expose database columns:

```json
{
  "format": "cal.diy.account-move",
  "formatVersion": 1,
  "source": {
    "product": "cal.diy",
    "instanceUrl": "https://source.example",
    "createdAt": "2026-12-21T12:00:00.000Z",
    "signingKeyId": "account-move-2026-01"
  },
  "sections": {
    "profile": { "path": "sections/profile.json", "count": 1, "sha256": "..." },
    "schedules": { "path": "sections/schedules.json", "count": 2, "sha256": "..." },
    "eventTypes": { "path": "sections/event-types.json", "count": 3, "sha256": "..." },
    "apps": { "path": "sections/apps.json", "count": 1, "sha256": "..." },
    "bookings": { "path": "sections/bookings.json", "count": 4, "sha256": "..." },
    "webhooks": { "path": "sections/webhooks.json", "count": 1, "sha256": "..." }
  },
  "claims": {
    "emailVerified": true,
    "role": "USER",
    "locked": false
  },
  "signature": {
    "algorithm": "Ed25519",
    "value": "base64url-signature-over-canonical-manifest-with-signature-omitted"
  }
}
```

The signature is optional for data import, but only a valid server signature can establish trustworthy source email verification or admin-import role/locked claims. The key ID resolves through the Account Move public key document served by the source instance over HTTPS. If the proof is absent or cannot be validated, the importer treats those claims as untrusted and uses normal email confirmation/default account role behavior.

Each section file contains versioned records with source-stable identifiers and references to other source identifiers. The source schema uses an explicit allow-list and must omit passwords, session state, two-factor secrets, backup codes, delivery logs, API keys, payment transactions, team records, and unsupported identity data. Credential material allowed for compatible personal apps is sensitive bundle content and must never be exposed through preview/report contracts.

Media entries are content-addressed by manifest path/hash. Only supported image content types are accepted; declared MIME types are verified against file bytes.

## Compatibility

- `formatVersion` is a positive integer. Unknown major versions fail before application; additive fields within a supported version may be ignored only where marked optional.
- A syntactically valid subset of supported sections is valid. A bundle may omit a section or the user may select a subset during import.
- All entries and hashes are validated before preview reports counts and conflicts. No destination records are changed during validation or preview.
- Unknown section names are rejected unless a later format version explicitly permits extensions.
- Import matching uses source keys and explicit mappings; numeric database IDs are never treated as globally meaningful.
- Stable booking `uid` values are retained when safe. A collision with an unrelated destination booking is reported and never overwrites that booking.

## Source Key Discovery Contract

`GET /.well-known/account-move-keys.json` returns a public key set for source-signed manifests:

```json
{
  "format": "cal.diy.account-move-keys",
  "keys": [
    { "keyId": "account-move-2026-01", "algorithm": "Ed25519", "publicKey": "base64url-raw-public-key" }
  ]
}
```

The document contains public keys only. The destination verifies the HTTPS host matches the signed `source.instanceUrl`, validates the signature over canonical manifest bytes and section digests, and applies a bounded fetch policy. Key-fetch/signature failure does not fail ordinary import; it disables trust-dependent signup bypass and privilege claims.
