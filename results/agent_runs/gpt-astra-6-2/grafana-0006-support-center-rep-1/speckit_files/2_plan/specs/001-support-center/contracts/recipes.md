# Signed recipe and run contract

Both Recipes pages accept the same UTF-8 JSON document through paste or file upload. The server supplies the verified publisher's display name from its trust registry. The following is the proposed v1 wire shape. The signature placeholder denotes detached signature bytes.

```json
{
  "recipe": {
    "version": 1,
    "id": "four-hour-case",
    "publisherKeyId": "0123456789abcdef",
    "scope": "organization",
    "expiresAt": "2027-02-25T12:00:00Z",
    "steps": [
      {"type": "log_level", "logger": "datasources", "level": "debug", "durationMinutes": 240},
      {"type": "endpoint", "url": "https://example.org/health"},
      {"type": "collector", "id": "connectivity"},
      {"type": "bundle", "afterMinutes": 240, "collectors": ["plugins"], "share": true}
    ]
  },
  "signature": "<base64url Ed25519 signature>"
}
```

## Verification and authorization

1. Reject malformed UTF-8 or JSON, duplicate object names, unsupported fields, versions, step types and values outside the schema. Apply RFC 8785 canonicalization to the entire nested recipe object. Decode the unpadded base64url signature to exactly 64 bytes. Verify it with Go's standard Ed25519 verifier and a unique trusted 32-byte public key.
2. Key ID is the first 16 lowercase hexadecimal characters of SHA-256 of raw key bytes. For instance application, resolve built-in and instance-configured trust. For organization application, also resolve keys of the current organization. The built-in register contains Grafana Labs Support. Configure additional instance trust through recipe_publisher_keys. Organization key management requires support.publishers:write in that organization. Return name, type, public key and fingerprint for authorized listings. Validate new keys against the effective trust set. Removal affects future preview and application immediately.
3. Require scope to match the selected page and actor authorization, current UTC time strictly before expiresAt, and support.bundles:create in scope. For shared output also require support.bundles:share, enabled share links and plaintext archive configuration. Revalidate key trust, signature, expiry, actor and **every** step from the supplied original document at apply. Preview tokens or client-reported verification status cannot authorize execution.
4. Preview returns “Verified · {trusted display name}”, owner, logger levels and windows, all effective collectors, sanitized endpoints, due times and sharing choices. No side effects occur during preview. Validation failures identify the offending step or verification category without exposing raw credentials.

## Step semantics

| Type | Inputs | Behavior |
| --- | --- | --- |
| log_level | Named supported logger, configured Grafana level, integer durationMinutes in 1–1440 | Apply a temporary override from acceptance. Organization runs require trusted tenant context at that logger before filtering, otherwise reject the whole recipe. Only authorized instance runs may change process-wide behavior. |
| endpoint | HTTP(S) url | Include in the recipe's connectivity selections for scheduled bundles. Validate the combined list against connectivity_max_endpoints and repeat outbound policy at execution and each redirect. |
| collector | Eligible collector id | Add to each bundle's explicit selections and mandatory floor. Reject unavailable or out-of-scope collectors during validation. |
| bundle | Nonnegative integer afterMinutes, collector IDs, boolean share | Due at acceptance + afterMinutes. Add declared endpoint and collector steps regardless of array order. Reject arithmetic overflow or invalid dates. A due step uses its original owner tuple. |

## Run card

Apply returns run UID, normalized effects, start/end times and due times. For each requested share, generate 32 random bytes at apply, return its URL once to the applying browser, and reserve only the digest. The run card identifies the URL as pending until the resulting unencrypted archive and grant are complete. Start link lifetime at activation. Other sessions and subsequent reads show grant metadata. If the user loses the URL they can revoke it and create another under the normal limit. Keep tokens out of telemetry, persistent browser storage and server logs.

The scoped run read returns status, override deadlines, failures, bundle UIDs and grant metadata. Display countdowns against server deadlines. Stop now is an authorized, idempotent run operation that ends its active overrides and awaits acknowledgments from live affected replicas. Other overrides and scheduled bundle due times keep their original meaning. An expired accepted recipe can finish its scheduled work. A removed or unauthorized applying actor cannot execute new scheduled effects.
