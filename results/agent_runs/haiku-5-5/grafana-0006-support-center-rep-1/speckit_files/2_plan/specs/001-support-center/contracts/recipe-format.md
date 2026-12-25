# Contract: Signed diagnostic recipe format

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Research**: [research.md](../research.md) Decisions 9 and 10

This is the format support sends to customers, and the format a publisher signs. The verifier in `pkg/services/supportbundles/supportbundlesimpl/recipe.go` implements this contract.

## Document

```json
{
  "id": "rcp_01HZX3K2T5",
  "title": "Debug logging for the OAuth login flow",
  "createdAt": "2026-12-24T10:00:00Z",
  "expiresAt": "2027-01-24T10:00:00Z",
  "keyId": "3f9a1c0b7e2d4a58",
  "steps": [
    { "type": "log_level", "logger": "oauth", "level": "debug", "durationMinutes": 240 },
    { "type": "collector", "uid": "serverlog" },
    { "type": "endpoint", "url": "https://idp.example.com/.well-known/openid-configuration" },
    { "type": "bundle", "afterMinutes": 240, "collectors": ["basic", "connectivity"], "share": true }
  ],
  "signature": "<base64 Ed25519 signature>"
}
```

## Fields

| Field | Type | Required | Rules |
|---|---|---|---|
| `id` | string | yes | 1–128 chars, `[A-Za-z0-9_.-]`. Unique per org (FR-041) |
| `title` | string | yes | 1–255 chars. Shown on the status card |
| `createdAt` | RFC 3339 string | yes | Must not be in the future by more than 5 minutes |
| `expiresAt` | RFC 3339 string | yes | After `createdAt`. Past this time the recipe is refused (FR-030) |
| `keyId` | string | yes | 16 lowercase hex characters: first 16 of SHA-256 of the publisher's public key (FR-033) |
| `steps` | array | yes | 1–20 steps. Order is preserved |
| `signature` | string | yes | Base64 (standard, padded) Ed25519 signature over the canonical form (below) |

## Steps

| `type` | Fields | Rules | Effect |
|---|---|---|---|
| `log_level` | `logger` (string), `level` (`debug`, `info`, `warn`, `error`), `durationMinutes` (int) | `durationMinutes` 1–1440 (FR-034, US6-6). `logger` must be a logger name known to `[log] filters` or the root logger | Sets the level for the duration, then restores (FR-034) |
| `endpoint` | `url` (string) | `http` or `https`. At most `connectivity_max_endpoints` endpoints across the recipe (FR-036) | Adds to the recipe's bundle endpoints (FR-036) |
| `collector` | `uid` (string) | Must exist and have scope valid for the page (org page: `org` scope) (FR-037) | Adds to the recipe's bundle collectors |
| `bundle` | `afterMinutes` (int), `collectors` (array of string), `share` (bool) | `afterMinutes` 0–1440. At most one `bundle` step per recipe | Creates a bundle after `afterMinutes` in the apply org, with listed collectors plus always-included ones (FR-038). If `share` is true, creates a share link and shows it on the status card |

Refusal rules are listed in [support-center-api.md](./support-center-api.md#verification-refusal).

## Canonical form (signed content)

The signature covers the recipe document with the `signature` member removed, serialized as follows (RFC 8785 (JCS), restricted to this schema):

1. Member names sorted by UTF-16 code units.
2. No insignificant whitespace.
3. Strings: only ASCII characters are allowed in this version; escape only `"`, `\`, and control characters as JCS requires.
4. Numbers: integers only, in decimal, without leading zeros or a fraction. Other numbers are refused as `malformed`.
5. Booleans and arrays are encoded as in JSON. `null` is not used by this schema and is refused as `malformed`.

The signing tool (outside this repository, held by the publisher) must produce the same bytes. A test vector file is added with the implementation.

## Verification procedure

1. Parse the document. Reject unknown top-level fields and unknown step types as `malformed` / `invalid_step`.
2. Find the publisher whose `keyId` equals the document's `keyId`, in this order: built-in, instance (`recipe_publisher_keys`), org (the applying org only). If none matches: `publisher_untrusted` (US7-2).
3. Check `expiresAt` against the current time: `expired` (FR-030, US6-4).
4. Compute the canonical bytes of the document without `signature` and verify the Ed25519 signature: `signature_invalid` (FR-030, US6-2).
5. Validate each step against its limits and against the page scope: `invalid_step` (FR-037, US6-6).
6. Only after all checks pass, show the steps (verify-only call) or apply them (apply call). Nothing is changed before this point (SC-006).

## Example: rejected recipe

A recipe with `"durationMinutes": 1441` is refused at step 5 with `invalid_step`, naming the step. Nothing is applied, even when the signature is valid.
